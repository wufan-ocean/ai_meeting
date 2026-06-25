import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Transcription, TranscriptionSegment, Voiceprint, TranscriptionStatus
from app.services.transcription_service import TranscriptionService
from app.utils.response import success, error

router = APIRouter()


def _remove_non_bmp(text: str) -> str:
    """移除 MySQL 无法存储的字符：非BMP字符、代理对（Surrogates）"""
    return "".join(
        c for c in text
        if (0x0000 <= ord(c) <= 0xD7FF) or (0xE000 <= ord(c) <= 0xFFFF)
    )


def _build_full_text(segments: list) -> str:
    lines = []
    current_speaker = None
    for seg in sorted(segments, key=lambda s: s.get("time_start", 0)):
        speaker = seg.get("speaker_name") or seg.get("speaker_label")
        text = _remove_non_bmp(seg.get("text", ""))
        if speaker != current_speaker:
            lines.append(f"{speaker}：{text}")
            current_speaker = speaker
        else:
            if lines:
                lines[-1] += text
    return "\n".join(lines)


@router.get("/xunfei")
def xunfei_transcription_callback(
    orderId: str = Query(..., description="讯飞订单ID"),
    status: int = Query(..., description="订单状态：1=成功，-1=失败"),
):
    db = next(get_db())
    transcription = None
    try:
        transcription = db.query(Transcription).filter(
            Transcription.xunfei_task_id == orderId
        ).first()
        if not transcription:
            return error(404004, "转写任务不存在")

        if status == -1:
            transcription.status = TranscriptionStatus.failed
            transcription.error_message = "讯飞转写失败"
            db.commit()
            return success(message="已记录转写失败")

        if status != 1:
            return success(message="收到非完成状态回调，已忽略")

        content = TranscriptionService.query_result(orderId)
        segments = TranscriptionService.parse_result(content)

        feature_ids = json.loads(transcription.feature_ids or "[]")
        if feature_ids:
            voiceprints = db.query(Voiceprint).filter(
                Voiceprint.xunfei_feature_id.in_(feature_ids),
                Voiceprint.owner_id == transcription.owner_id,
            ).all()
            vp_map = {vp.xunfei_feature_id: vp for vp in voiceprints}
            for seg in segments:
                role_str = seg["speaker_label"].replace("speaker_", "")
                if role_str in vp_map:
                    vp = vp_map[role_str]
                    seg["speaker_name"] = vp.speaker_name
                    seg["matched_voiceprint_id"] = vp.id
                else:
                    seg["speaker_name"] = f"未知说话人_{role_str}"

        full_text = _build_full_text(segments)

        for i, seg_data in enumerate(segments):
            seg = TranscriptionSegment(
                id=f"seg_{uuid.uuid4().hex[:12]}",
                transcription_id=transcription.id,
                speaker_label=seg_data.get("speaker_label"),
                speaker_name=seg_data.get("speaker_name"),
                matched_voiceprint_id=seg_data.get("matched_voiceprint_id"),
                time_start=seg_data["time_start"],
                time_end=seg_data["time_end"],
                text=_remove_non_bmp(seg_data["text"] or ""),
                confidence=seg_data.get("confidence", 0.9),
                sort_order=i,
            )
            db.add(seg)

        transcription.status = TranscriptionStatus.completed
        transcription.full_text = full_text
        transcription.completed_at = datetime.now()
        db.commit()

        return success(message="转写回调处理完成")
    except Exception as e:
        if transcription:
            transcription.status = TranscriptionStatus.failed
            transcription.error_message = str(e)
            db.commit()
        return error(500001, f"回调处理失败: {str(e)}")
    finally:
        db.close()
