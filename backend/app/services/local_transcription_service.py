"""
Local transcription service: FunASR + WeSpeaker pipeline run in background thread.
"""
import json
import logging
import threading
import time
import traceback
import uuid
from datetime import datetime

from app.database import SessionLocal
from app.utils.logger import get_engine_logger

logger = get_engine_logger()


def _remove_non_bmp(text: str) -> str:
    return "".join(
        c for c in text
        if (0x0000 <= ord(c) <= 0xD7FF) or (0xE000 <= ord(c) <= 0xFFFF)
    )


class LocalTranscriptionService:
    """Handle the local transcription pipeline in a background thread."""

    @staticmethod
    def submit(
        transcription_id: str,
        file_id: str,
        audio_path: str,
        voiceprint_ids: list[str],
        owner_id: int,
    ) -> str:
        """Create a Job record and start background processing.

        Call this from the main request thread. Returns the job_id.
        """
        db = SessionLocal()
        try:
            from app.models import Job, JobStatus, JobType, Transcription

            job_id = f"job_{uuid.uuid4().hex[:12]}"
            job = Job(
                id=job_id,
                job_type=JobType.transcription,
                status=JobStatus.processing,
                progress=0,
                message="本地引擎初始化中...",
                related_id=transcription_id,
                owner_id=owner_id,
            )
            db.add(job)

            transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
            if transcription:
                transcription.job_id = job_id

            db.commit()
        finally:
            db.close()

        thread = threading.Thread(
            target=_run_pipeline,
            args=(transcription_id, file_id, audio_path, voiceprint_ids, owner_id, job_id),
            daemon=True,
        )
        thread.start()
        return job_id


def _run_pipeline(
    transcription_id: str,
    file_id: str,
    audio_path: str,
    voiceprint_ids: list[str],
    owner_id: int,
    job_id: str,
):
    """Run the full local pipeline in a background thread."""
    t_pipeline_start = time.time()
    db = SessionLocal()
    try:
        from app.models import (
            Transcription, TranscriptionSegment, TranscriptionStatus,
            Voiceprint, Job, JobStatus,
        )
        from app.engines import (
            init as engine_init,
            recognize,
            sync_voiceprints_to_json,
            identify_segments,
        )

        # Ensure engine is loaded
        engine_init()

        # ── Audio info for diagnostics ────────────────────────────────
        import os
        import soundfile as sf
        file_size_mb = round(os.path.getsize(audio_path) / (1024 * 1024), 1) if os.path.exists(audio_path) else 0
        try:
            info = sf.info(audio_path)
            audio_duration = info.duration
            audio_sr = info.samplerate
            audio_channels = info.channels
            audio_format = info.format
        except Exception:
            audio_duration, audio_sr, audio_channels, audio_format = 0, 0, 0, "?"

        logger.info(
            "Pipeline start | id=%s | file=%s | format=%s | sr=%d | ch=%d | dur=%ds | size=%dMB",
            transcription_id, os.path.basename(audio_path),
            audio_format, audio_sr, audio_channels, int(audio_duration), int(file_size_mb),
        )

        # --- Update job: transcribing ---
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.progress = 10
            job.message = "正在本地转写..."
            if audio_duration > 0:
                job.estimated_seconds_remaining = int(audio_duration * 0.15)
            db.commit()

        # --- 1. Recognize (transcribe + diarize + align) ---
        t_recognize_start = time.time()
        result = recognize(audio_path)
        t_recognize = time.time() - t_recognize_start

        sentences = result["sentences"]
        segments = result["segments"]
        aligned = result["aligned"]

        if not sentences:
            logger.warning("Pipeline no-speech | id=%s | dur=%ds | recognize_time=%.1fs",
                           transcription_id, int(audio_duration), t_recognize)
            transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
            if transcription:
                transcription.status = TranscriptionStatus.failed
                transcription.error_message = "未检测到语音内容"
            if job:
                job.status = JobStatus.failed
                job.message = "未检测到语音内容"
            db.commit()
            return

        # --- Update job: identifying speakers ---
        if job:
            job.progress = 60
            job.message = "正在识别说话人..."
            seg_count = len(segments)
            if seg_count > 0:
                job.estimated_seconds_remaining = seg_count * 2
            db.commit()

        # --- 2. Sync voiceprints from MySQL → JSON ---
        vp_map_by_name = {}
        if voiceprint_ids:
            t_vp_sync = time.time()
            vps = db.query(Voiceprint).filter(
                Voiceprint.id.in_(voiceprint_ids),
                Voiceprint.owner_id == owner_id,
                Voiceprint.embedding.isnot(None),
            ).all()
            vp_data = [
                {"speaker_name": vp.speaker_name, "embedding": json.loads(vp.embedding)}
                for vp in vps
            ]
            vp_map_by_name = {vp.speaker_name: vp.id for vp in vps}
            sync_voiceprints_to_json(vp_data)
            logger.info("Pipeline voiceprint-sync | id=%s | %d vps loaded | %.2fs",
                        transcription_id, len(vps), time.time() - t_vp_sync)

        # --- 3. Identify speakers per segment ---
        label_map = {}
        if voiceprint_ids and segments:
            t_identify = time.time()
            label_map = identify_segments(audio_path, segments)
            # Attach voiceprint_id by looking up matched speaker_name
            for label, info in label_map.items():
                matched_name = info.get("name", "")
                vp_id = vp_map_by_name.get(matched_name)
                if vp_id:
                    info["matched_voiceprint_id"] = vp_id

            matched_count = sum(1 for v in label_map.values() if v.get("matched_voiceprint_id"))
            unknown_count = len(label_map) - matched_count
            logger.info("Pipeline speaker-identify | id=%s | %d segments vs %d vps | %d matched / %d unknown | %.2fs",
                        transcription_id, len(segments), len(voiceprint_ids),
                        matched_count, unknown_count, time.time() - t_identify)

        # --- 4. Build segments ---
        if job:
            job.progress = 80
            job.message = "正在保存结果..."
            job.estimated_seconds_remaining = 5
            db.commit()

        transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
        if not transcription:
            return

        seg_dicts = []
        for i, item in enumerate(aligned):
            spk_label = item["spk"]
            speaker_info = label_map.get(spk_label, {"name": spk_label, "confidence": 0.0})
            seg_dicts.append({
                "id": f"seg_{uuid.uuid4().hex[:12]}",
                "transcription_id": transcription_id,
                "speaker_label": spk_label,
                "speaker_name": speaker_info.get("name", spk_label),
                "matched_voiceprint_id": speaker_info.get("matched_voiceprint_id"),
                "time_start": item["start"],
                "time_end": item["end"],
                "text": _remove_non_bmp(item["text"]),
                "confidence": speaker_info.get("confidence", 0.0),
                "sort_order": i,
            })

        db.bulk_insert_mappings(TranscriptionSegment, seg_dicts)

        # --- 5. Build full_text ---
        full_text = _build_full_text(seg_dicts)
        transcription.full_text = full_text
        transcription.status = TranscriptionStatus.completed
        transcription.completed_at = datetime.now()

        if job:
            job.status = JobStatus.completed
            job.progress = 100
            job.message = "本地转写完成"
            job.estimated_seconds_remaining = 0
            job.completed_at = datetime.now()

        db.commit()

        t_total = time.time() - t_pipeline_start
        realtime_ratio = t_recognize / audio_duration if audio_duration > 0 else 0
        logger.info(
            "Pipeline done | id=%s | dur=%ds | total=%.1fs | recognize=%.1fs (%.2fx realtime) | %d segs | %d speakers",
            transcription_id, int(audio_duration), t_total, t_recognize, realtime_ratio,
            len(seg_dicts), len(label_map),
        )

    except Exception:
        t_fail = time.time() - t_pipeline_start
        logger.exception(
            "Pipeline failed | id=%s | elapsed=%.1fs | audio=%s",
            transcription_id, t_fail, audio_path,
        )
        try:
            transcription = db.query(Transcription).filter(Transcription.id == transcription_id).first()
            if transcription:
                transcription.status = TranscriptionStatus.failed
                transcription.error_message = traceback.format_exc()[-500:]
            job = db.query(Job).filter(Job.id == job_id).first()
            if job:
                job.status = JobStatus.failed
                job.message = "本地转写失败"
            db.commit()
        except Exception:
            logger.exception("Pipeline failed to update failure status for %s", transcription_id)
    finally:
        db.close()


def _build_full_text(segments: list) -> str:
    lines = []
    current_speaker = None
    for seg in segments:
        speaker = seg.get("speaker_name") or seg.get("speaker_label")
        text = seg.get("text")
        if speaker != current_speaker:
            lines.append(f"{speaker}：{text}")
            current_speaker = speaker
        else:
            lines[-1] += text
    return _remove_non_bmp("\n".join(lines))
