import json
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.main import get_current_user
from app.models import User, AudioFile, Transcription, TranscriptionSegment, Voiceprint, TranscriptionStatus
from app.schemas.transcription import TranscriptionCreate, TranscriptionExternalCreate, TranscriptionSegmentUpdate
from app.services.transcription_service import TranscriptionService
from app.services.local_transcription_service import LocalTranscriptionService
from config.xunfei_transcription import ROLE_TYPE_GENERAL, ROLE_TYPE_VOICEPRINT
from app.utils.response import success, success_list, error, file_not_found, no_permission, xunfei_api_error

router = APIRouter()
settings = get_settings()


def _remove_non_bmp(text: str) -> str:
    """移除 MySQL 无法存储的字符：非BMP字符、代理对（Surrogates）"""
    return "".join(
        c for c in text
        if (0x0000 <= ord(c) <= 0xD7FF) or (0xE000 <= ord(c) <= 0xFFFF)
    )


def _build_full_text(segments: list) -> str:
    def _get_field(seg, field):
        return seg.get(field) if isinstance(seg, dict) else getattr(seg, field)

    lines = []
    current_speaker = None
    for seg in sorted(segments, key=lambda s: _get_field(s, "time_start")):
        speaker = _get_field(seg, "speaker_name") or _get_field(seg, "speaker_label")
        text = _get_field(seg, "text")
        if speaker != current_speaker:
            lines.append(f"{speaker}：{text}")
            current_speaker = speaker
        else:
            lines[-1] += text
    return _remove_non_bmp("\n".join(lines))


def _upload_to_xunfei(
    transcription_id: str,
    audio_path: str,
    file_name: str,
    duration_ms: int,
    role_type: int,
    feature_ids: list,
    callback_url: str,
    job_id: str,
):
    """Background thread: upload audio to xunfei, update transcription on result."""
    import traceback
    from app.database import SessionLocal
    from app.utils.logger import get_engine_logger
    logger = get_engine_logger()
    db = SessionLocal()
    try:
        order_id = TranscriptionService.upload_audio(
            file_path=audio_path,
            file_name=file_name,
            duration_ms=duration_ms,
            role_type=role_type,
            feature_ids=feature_ids,
            callback_url=callback_url,
        )
        logger.info("Xunfei upload OK | id=%s | order_id=%s | dur=%dms", transcription_id, order_id, duration_ms)
        transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
        if transcription:
            transcription.xunfei_task_id = order_id
            transcription.status = TranscriptionStatus.processing
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            from app.models import JobStatus
            job.progress = 10
            job.message = "已提交讯飞，等待转写完成..."
            job.status = JobStatus.processing
        db.commit()
    except Exception:
        logger.exception("Xunfei upload failed | id=%s | file=%s | dur=%dms",
                         transcription_id, file_name, duration_ms)
        transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
        if transcription:
            transcription.status = TranscriptionStatus.failed
            transcription.error_message = traceback.format_exc()[-500:]
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            from app.models import JobStatus
            job.status = JobStatus.failed
            job.message = "讯飞上传失败"
        db.commit()
    finally:
        db.close()


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "转写任务已提交",
                        "data": {
                            "transcription_id": "tr_abc123def456",
                            "file_id": "file_abc123def456",
                            "job_id": "job_abc123def456",
                            "status": "pending",
                            "created_at": "2026-05-07T15:54:25.531196+08:00"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def create_transcription(
    request: TranscriptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    audio_file = db.query(AudioFile).filter(AudioFile.id == request.file_id).first()
    if not audio_file:
        return file_not_found()

    if audio_file.owner_id != current_user.id:
        return no_permission()

    voiceprint_ids = request.voiceprint_ids or []

    transcription_id = f"trans_{uuid.uuid4().hex[:12]}"
    engine = request.engine

    # ── Local engine path ───────────────────────────────────────────
    if engine == "local":
        if not settings.local_engine_enabled:
            return error(400006, "本地引擎未启用")

        transcription = Transcription(
            id=transcription_id,
            file_id=request.file_id,
            status=TranscriptionStatus.processing,
            engine="local",
            enable_speaker_diarization=1 if request.enable_speaker_diarization else 0,
            language=request.language,
            owner_id=current_user.id,
        )
        db.add(transcription)
        db.commit()

        job_id = LocalTranscriptionService.submit(
            transcription_id=transcription_id,
            file_id=request.file_id,
            audio_path=audio_file.storage_path,
            voiceprint_ids=voiceprint_ids,
            owner_id=current_user.id,
        )

        return success(
            data={
                "transcription_id": transcription_id,
                "file_id": request.file_id,
                "job_id": job_id,
                "engine": "local",
                "status": "processing",
                "created_at": transcription.created_at.isoformat() if transcription.created_at else None,
            },
            message="本地转写任务已提交",
            code=200,
        )

    # ── Xunfei engine path ──────────────────────────────────────────
    if request.voiceprint_ids:
        voiceprints = db.query(Voiceprint).filter(
            Voiceprint.id.in_(request.voiceprint_ids),
            Voiceprint.owner_id == current_user.id,
        ).all()
    else:
        voiceprints = db.query(Voiceprint).filter(
            Voiceprint.owner_id == current_user.id,
            Voiceprint.status == "registered",
        ).all()

    feature_ids = [vp.xunfei_feature_id for vp in voiceprints if vp.xunfei_feature_id]
    role_type = ROLE_TYPE_VOICEPRINT if feature_ids else ROLE_TYPE_GENERAL

    job_id = f"job_{uuid.uuid4().hex[:12]}"
    callback_url = f"{settings.api_base_url}{settings.api_v1_prefix}/callbacks/xunfei"

    from app.models import Job, JobStatus, JobType

    job = Job(
        id=job_id,
        job_type=JobType.transcription,
        status=JobStatus.processing,
        progress=0,
        message="正在上传音频到讯飞...",
        related_id=transcription_id,
        owner_id=current_user.id,
    )
    db.add(job)

    transcription = Transcription(
        id=transcription_id,
        file_id=request.file_id,
        job_id=job_id,
        status=TranscriptionStatus.pending,
        engine="xunfei",
        feature_ids=json.dumps(feature_ids),
        enable_speaker_diarization=1 if request.enable_speaker_diarization else 0,
        language=request.language,
        owner_id=current_user.id,
    )
    db.add(transcription)
    db.commit()

    # Background thread: upload to xunfei (can be slow for large files)
    import threading
    thread = threading.Thread(
        target=_upload_to_xunfei,
        args=(transcription_id, audio_file.storage_path, audio_file.original_name,
              (audio_file.duration_seconds or 0) * 1000, role_type, feature_ids,
              callback_url, job_id),
        daemon=True,
    )
    thread.start()

    return success(
        data={
            "transcription_id": transcription_id,
            "file_id": request.file_id,
            "job_id": job_id,
            "engine": "xunfei",
            "status": "pending",
            "created_at": transcription.created_at.isoformat() if transcription.created_at else None,
        },
        message="转写任务已提交",
        code=200,
    )


@router.post(
    "/external",
    status_code=status.HTTP_201_CREATED,
)
def create_transcription_external(
    request: TranscriptionExternalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    file_id = f"file_{uuid.uuid4().hex[:12]}"
    audio_file = AudioFile(
        id=file_id,
        original_name=request.original_name,
        storage_path=None,
        file_size=request.file_size,
        duration_seconds=request.duration_seconds,
        format=request.format,
        meeting_title=request.meeting_title,
        meeting_date=request.meeting_date,
        owner_id=current_user.id,
    )
    db.add(audio_file)

    feature_ids = request.feature_ids or []

    transcription_id = f"trans_{uuid.uuid4().hex[:12]}"
    transcription = Transcription(
        id=transcription_id,
        file_id=file_id,
        status=TranscriptionStatus.processing,
        xunfei_task_id=request.xunfei_order_id,
        feature_ids=json.dumps(feature_ids),
        enable_speaker_diarization=1 if request.enable_speaker_diarization else 0,
        language=request.language,
        owner_id=current_user.id,
    )
    db.add(transcription)
    db.commit()

    return success(
        data={
            "transcription_id": transcription_id,
            "file_id": file_id,
            "engine": "xunfei",
            "status": transcription.status.value,
            "created_at": transcription.created_at.isoformat() if transcription.created_at else None,
        },
        message="外部转写任务已创建",
        code=200,
    )


@router.get(
    "/{transcription_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "transcription_id": "tr_abc123def456",
                            "file_id": "file_abc123def456",
                            "status": "completed",
                            "progress": 100,
                            "job_id": "job_abc123def456",
                            "created_at": "2026-05-07T15:54:25.531196+08:00",
                            "updated_at": "2026-05-07T16:00:00.531196+08:00",
                            "segments": [
                                {
                                    "segment_id": "seg_abc123",
                                    "speaker_label": "speaker_001",
                                    "speaker_name": "张三",
                                    "matched_voiceprint_id": "vp_abc123def456",
                                    "time_start": 0.0,
                                    "time_end": 10.5,
                                    "text": "好的，那我们开始今天的会议。",
                                    "confidence": 0.95
                                }
                            ],
                            "full_text": "张三：好的，那我们开始今天的会议。...",
                            "duration_seconds": 3600,
                            "completed_at": "2026-05-07T16:00:00.531196+08:00"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def get_transcription(
    transcription_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
    if not transcription:
        return error(404004, "转写任务不存在")
    if transcription.owner_id != current_user.id:
        return no_permission()

    segments = []
    if transcription.status == TranscriptionStatus.completed:
        segs = db.query(TranscriptionSegment).filter(
            TranscriptionSegment.transcription_id == transcription_id
        ).order_by(TranscriptionSegment.time_start).all()
        segments = [
            {
                "segment_id": s.id,
                "speaker_label": s.speaker_label,
                "speaker_name": s.speaker_name,
                "matched_voiceprint_id": s.matched_voiceprint_id,
                "time_start": s.time_start,
                "time_end": s.time_end,
                "text": s.text,
                "confidence": s.confidence,
            }
            for s in segs
        ]

    return success(
        data={
            "transcription_id": transcription.id,
            "file_id": transcription.file_id,
            "status": transcription.status.value,
            "progress": transcription.progress,
            "engine": transcription.engine,
            "job_id": transcription.job_id,
            "created_at": transcription.created_at.isoformat() if transcription.created_at else None,
            "updated_at": transcription.updated_at.isoformat() if transcription.updated_at else None,
            "segments": segments or None,
            "full_text": transcription.full_text,
            "duration_seconds": transcription.audio_file.duration_seconds if transcription.audio_file else None,
            "completed_at": transcription.completed_at.isoformat() if transcription.completed_at else None,
        },
        message="success",
        code=200,
    )


@router.get(
    "/",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "items": [
                                {
                                    "transcription_id": "tr_abc123def456",
                                    "file_id": "file_abc123def456",
                                    "meeting_title": "产品评审会",
                                    "status": "completed",
                                    "progress": 100,
                                    "created_at": "2026-05-07T15:54:25.531196+08:00",
                                    "completed_at": "2026-05-07T16:00:00.531196+08:00"
                                }
                            ],
                            "total": 1,
                            "page": 1,
                            "page_size": 20,
                            "total_pages": 1
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def list_transcriptions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    file_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Transcription).filter(Transcription.owner_id == current_user.id)
    if status:
        query = query.filter(Transcription.status == status)
    if file_id:
        query = query.filter(Transcription.file_id == file_id)

    total = query.count()
    items_db = query.order_by(Transcription.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = [
        {
            "transcription_id": t.id,
            "file_id": t.file_id,
            "meeting_title": t.audio_file.meeting_title if t.audio_file else None,
            "status": t.status.value,
            "progress": t.progress,
            "engine": t.engine,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        }
        for t in items_db
    ]
    return success_list(items=items, total=total, page=page, page_size=page_size)


@router.patch(
    "/{transcription_id}/segments/{segment_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "转写片段已更新",
                        "data": {
                            "segment_id": "seg_abc123",
                            "text": "好的，那我们正式开始今天的会议。",
                            "speaker_name": "张三",
                            "updated_at": "2026-05-07T16:30:00.531196+08:00"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def update_segment(
    transcription_id: str,
    segment_id: str,
    request: TranscriptionSegmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
    if not transcription:
        return error(404004, "转写任务不存在")
    if transcription.owner_id != current_user.id:
        return no_permission()

    segment = db.query(TranscriptionSegment).filter(
        TranscriptionSegment.id == segment_id,
        TranscriptionSegment.transcription_id == transcription_id,
    ).first()
    if not segment:
        return error(404004, "片段不存在")

    if request.text is not None:
        segment.text = _remove_non_bmp(request.text)
    if request.speaker_name is not None:
        segment.speaker_name = request.speaker_name
    if request.speaker_label is not None:
        segment.speaker_label = request.speaker_label

    # 重新生成 full_text，保持与 segments 同步
    all_segments = db.query(TranscriptionSegment).filter(
        TranscriptionSegment.transcription_id == transcription_id
    ).order_by(TranscriptionSegment.time_start).all()
    transcription.full_text = _build_full_text(all_segments)

    db.commit()
    return success(
        data={
            "segment_id": segment.id,
            "text": segment.text,
            "speaker_name": segment.speaker_name,
            "updated_at": segment.updated_at.isoformat() if segment.updated_at else None,
        },
        message="转写片段已更新",
        code=200,
    )


@router.post(
    "/{transcription_id}/sync",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "转写结果已同步",
                        "data": {
                            "status": "completed",
                            "xunfei_status": 4
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def sync_transcription(
    transcription_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """手动同步讯飞转写结果（回调兜底）"""
    transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
    if not transcription:
        return error(404004, "转写任务不存在")
    if transcription.owner_id != current_user.id:
        return no_permission()
    if transcription.engine == "local":
        return error(400005, "本地转写无需同步，请直接查询转写状态")
    if not transcription.xunfei_task_id:
        return error(400005, "该任务未提交到讯飞")

    try:
        content = TranscriptionService.query_result(transcription.xunfei_task_id)
    except Exception as e:
        return error(500001, f"查询讯飞失败: {str(e)}")

    order_info = content.get("orderInfo", {})
    xunfei_status = order_info.get("status")

    if xunfei_status == -1:
        transcription.status = TranscriptionStatus.failed
        transcription.error_message = f"讯飞转写失败, failType={order_info.get('failType', 'unknown')}"
        db.commit()
        return success(
            data={"status": "failed", "xunfei_status": -1},
            message="讯飞转写失败",
        )

    if xunfei_status != 4:
        return success(
            data={
                "status": transcription.status.value,
                "xunfei_status": xunfei_status,
            },
            message=f"订单状态: {xunfei_status}，尚未完成",
        )

    # 已完成，处理结果（逻辑同 callbacks.py）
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

    return success(
        data={"status": "completed", "xunfei_status": 4},
        message="转写结果已同步",
    )


@router.delete(
    "/{transcription_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "转写任务已删除",
                        "data": None,
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def delete_transcription(
    transcription_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
    if not transcription:
        return error(404004, "转写任务不存在")
    if transcription.owner_id != current_user.id:
        return no_permission()

    db.query(TranscriptionSegment).filter(
        TranscriptionSegment.transcription_id == transcription_id
    ).delete()

    from app.models import MeetingMinutes, MinutesSection, Task

    meeting_minutes_ids = db.query(MeetingMinutes.id).filter(
        MeetingMinutes.transcription_id == transcription_id
    ).all()
    meeting_minutes_ids = [m[0] for m in meeting_minutes_ids]

    if meeting_minutes_ids:
        db.query(Task).filter(Task.minutes_id.in_(meeting_minutes_ids)).delete()
        db.query(MinutesSection).filter(MinutesSection.minutes_id.in_(meeting_minutes_ids)).delete()
        db.query(MeetingMinutes).filter(MeetingMinutes.transcription_id == transcription_id).delete()

    db.delete(transcription)
    db.commit()
    return success(data=None, message="转写任务已删除", code=200)