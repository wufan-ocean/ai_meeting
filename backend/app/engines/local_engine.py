"""
Local ASR + Voiceprint engine wrapping voiceTrans modules.

Models loaded once as singletons (thread-safe for inference).
Bridges voiceprint_db.json <-> MySQL for speaker identification.
"""
import json
import logging
import os
import sys
import threading
import time
import types

# ── torchaudio backward compatibility for s3prl / wespeaker ──────────────
# torchaudio >= 2.7 默认用 torchcodec（需 FFmpeg 共享 DLL），用 soundfile 代替
import os as _os
_os.environ.setdefault("TORCHAUDIO_BACKEND", "soundfile")

import torch
import torchaudio

# ── monkey-patch torchaudio.load / save → soundfile ─────────────────────
# torchaudio >= 2.7 dropped all backends except torchcodec.
# torchcodec needs FFmpeg shared DLLs (unavailable on this system).
# Use soundfile for .wav/.flac and subprocess ffmpeg for other formats.
import subprocess as _subprocess
import tempfile as _tempfile
import numpy as _np
import soundfile as _sf

def _ta_load(
    uri,
    frame_offset: int = 0,
    num_frames: int = -1,
    normalize: bool = True,
    channels_first: bool = True,
    *,
    backend=None,
    buffer_size=4096,
    format=None,
    buffer=None,
):
    """Drop-in replacement for torchaudio.load using soundfile / ffmpeg."""
    import io as _io
    try:
        if buffer is not None:
            data, sr = _sf.read(_io.BytesIO(buffer), dtype="float32" if normalize else "int16")
        elif isinstance(uri, str) and uri.lower().endswith((".wav", ".flac", ".ogg")):
            data, sr = _sf.read(uri, dtype="float32" if normalize else "int16")
        else:
            # Use ffmpeg to decode → temp WAV → soundfile
            fd, tmp = _tempfile.mkstemp(suffix=".wav")
            _os.close(fd)
            try:
                _subprocess.run(
                    ["ffmpeg", "-y", "-i", uri, "-f", "wav", tmp],
                    capture_output=True, check=True,
                )
                data, sr = _sf.read(tmp, dtype="float32" if normalize else "int16")
            finally:
                try:
                    _os.unlink(tmp)
                except OSError:
                    pass
    except Exception:
        raise ImportError(
            "torchaudio.load: soundfile + ffmpeg fallback failed for %r" % uri
        )

    if num_frames > 0:
        data = data[frame_offset : frame_offset + num_frames]
    elif frame_offset > 0:
        data = data[frame_offset:]

    if data.ndim == 1:
        tensor = torch.from_numpy(data).float().unsqueeze(0 if channels_first else 1)
    else:
        tensor = torch.from_numpy(data.T.copy() if channels_first else data.copy()).float()

    return tensor, sr


def _ta_save(
    uri,
    src,
    sample_rate,
    channels_first: bool = True,
    format=None,
    encoding=None,
    bits_per_sample=None,
    buffer_size=4096,
    backend=None,
    compression=None,
):
    """Drop-in replacement for torchaudio.save using soundfile."""
    if channels_first:
        data = src.detach().cpu().numpy().T  # (C, N) → (N, C)
    else:
        data = src.detach().cpu().numpy()
    if data.ndim == 2 and data.shape[1] == 1:
        data = data.squeeze(1)
    _sf.write(uri, data, sample_rate)


# Override both the public API and the internal torchcodec shims
torchaudio.load = _ta_load
torchaudio.save = _ta_save
if hasattr(torchaudio, "load_with_torchcodec"):
    torchaudio.load_with_torchcodec = _ta_load
if hasattr(torchaudio, "save_with_torchcodec"):
    torchaudio.save_with_torchcodec = _ta_save

if not hasattr(torchaudio, "set_audio_backend"):
    torchaudio.set_audio_backend = lambda _x: None

if "torchaudio.sox_effects" not in sys.modules:
    _sox = types.ModuleType("torchaudio.sox_effects")
    _sox.apply_effects_tensor = lambda x, sr, effects, **kw: (x, sr)  # type: ignore[arg-type]
    _sox.apply_effects_file = lambda path, effects, **kw: (torch.zeros(1, 0), 16000)  # type: ignore[arg-type]
    sys.modules["torchaudio.sox_effects"] = _sox
    torchaudio.sox_effects = _sox

if "torchaudio.backend" not in sys.modules:
    _backend = types.ModuleType("torchaudio.backend")
    _backend.common = types.ModuleType("torchaudio.backend.common")
    _backend.common.AudioMetaData = type("AudioMetaData", (), {})  # type: ignore[arg-type]
    _backend.common.SoxBackend = type("SoxBackend", (), {})  # type: ignore[arg-type]
    sys.modules["torchaudio.backend"] = _backend
    sys.modules["torchaudio.backend.common"] = _backend.common

from .speech import Transcriber, SpeakerEngine, align, DB_PATH as VP_DB_PATH

from app.utils.logger import get_engine_logger

logger = get_engine_logger()

# -- module-level singletons --
_transcriber: Transcriber | None = None
_speaker_engine: SpeakerEngine | None = None
_inference_lock = threading.RLock()


def init(device: str = "auto", threshold: float = 0.6, ncpu: int = 4) -> None:
    """Load ASR and speaker models once. Idempotent — safe to call repeatedly."""
    global _transcriber, _speaker_engine
    if _transcriber is None:
        logger.info("Loading FunASR Transcriber (device=%s, ncpu=%d)...", device, ncpu)
        _transcriber = Transcriber(device=device, ncpu=ncpu)
        logger.info("FunASR Transcriber loaded.")
    if _speaker_engine is None:
        logger.info("Loading WeSpeaker SpeakerEngine (threshold=%.2f)...", threshold)
        _speaker_engine = SpeakerEngine(threshold=threshold, device=device)
        logger.info("WeSpeaker SpeakerEngine loaded.")


def is_initialized() -> bool:
    return _transcriber is not None and _speaker_engine is not None


# =========================================================================
#  Transcription
# =========================================================================

def transcribe(audio_path: str) -> list:
    """Run FunASR transcription.

    Returns:
        [{"text": str, "start": int_ms, "end": int_ms}, ...]
        Empty list if no speech detected.
    """
    if _transcriber is None:
        raise RuntimeError("Engine not initialized. Call init() first.")
    with _inference_lock:
        return _transcriber.transcribe(audio_path)


# =========================================================================
#  Speaker diarization
# =========================================================================

def diarize(audio_path: str) -> list:
    """Run speaker diarization.

    Returns:
        [{"begin": float_s, "end": float_s, "label": "spk0"}, ...]
    """
    if _speaker_engine is None:
        raise RuntimeError("Engine not initialized. Call init() first.")
    with _inference_lock:
        return _speaker_engine.diarize(audio_path)


# =========================================================================
#  Full pipeline: transcribe + diarize + align
# =========================================================================

def recognize(audio_path: str) -> dict:
    """Run the full pipeline: transcribe + diarize + align.

    Does NOT include voiceprint identification — the caller should sync
    voiceprints from MySQL and call identify_segments() separately if needed.

    Returns:
        {
            "sentences": [{"text", "start": int_ms, "end": int_ms}, ...],
            "segments": [{"begin": float_s, "end": float_s, "label": str}, ...],
            "aligned": [{"text", "spk", "start": float_s, "end": float_s}, ...],
        }
    """
    if _transcriber is None or _speaker_engine is None:
        raise RuntimeError("Engine not initialized. Call init() first.")

    with _inference_lock:
        t0 = time.time()

        # 1. Transcription
        logger.info("ASR transcribe start | %s", audio_path)
        t1 = time.time()
        sentences = _transcriber.transcribe(audio_path)
        t_transcribe = time.time() - t1
        logger.info("ASR transcribe done | %d sentences | %.1fs", len(sentences), t_transcribe)
        if not sentences:
            return {"sentences": [], "segments": [], "aligned": []}

        # 2. Diarization
        logger.info("Speaker diarization start")
        t2 = time.time()
        segments = _speaker_engine.diarize(audio_path)
        t_diarize = time.time() - t2
        logger.info("Speaker diarization done | %d segments | %.1fs", len(segments), t_diarize)
        if not segments:
            aligned = [
                {
                    "text": s["text"],
                    "spk": "spk0",
                    "start": s["start"] / 1000.0,
                    "end": s["end"] / 1000.0,
                }
                for s in sentences
            ]
            return {"sentences": sentences, "segments": [], "aligned": aligned}

        # 3. Align sentences to speaker segments
        t3 = time.time()
        aligned = align(sentences, segments)
        t_align = time.time() - t3
        logger.info(
            "Alignment done | %d utterances | %.2fs | total %.1fs (trans %.1fs / diar %.1fs / align %.2fs)",
            len(aligned), t_align, time.time() - t0, t_transcribe, t_diarize, t_align,
        )
        return {"sentences": sentences, "segments": segments, "aligned": aligned}


# =========================================================================
#  Voiceprint management (with JSON file bridge)
# =========================================================================

def extract_embedding(audio_path: str) -> list:
    """Extract voiceprint embedding from audio.

    Returns:
        List of floats (192-dim for campplus model).
    """
    if _speaker_engine is None:
        raise RuntimeError("Engine not initialized. Call init() first.")
    with _inference_lock:
        embedding = _speaker_engine.model.extract_embedding(audio_path)
    if embedding is None:
        raise ValueError(f"Failed to extract embedding from {audio_path}")
    return embedding.detach().cpu().numpy().tolist()


def register_voiceprint(name: str, audio_path: str) -> list:
    """Register a voiceprint: extract embedding + write to voiceprint_db.json.

    Returns the embedding list for MySQL storage.

    Returns:
        Embedding as list of floats (192-dim).
    """
    if _speaker_engine is None:
        raise RuntimeError("Engine not initialized. Call init() first.")

    emb_list = extract_embedding(audio_path)

    # Also write to JSON file so SpeakerEngine can use it for matching
    db = _speaker_engine._load_db()
    db[name] = emb_list
    _speaker_engine._save_db(db)

    return emb_list


def sync_voiceprints_to_json(voiceprints: list[dict]) -> None:
    """Write MySQL voiceprints into voiceprint_db.json for SpeakerEngine.

    Call this before identify_segments() when using MySQL-stored embeddings.

    Args:
        voiceprints: [{"speaker_name": str, "embedding": list[float]}, ...]
    """
    db = {}
    for vp in voiceprints:
        name = vp.get("speaker_name")
        emb = vp.get("embedding")
        if name and emb:
            db[name] = emb

    os.makedirs(os.path.dirname(VP_DB_PATH), exist_ok=True)
    with open(VP_DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    logger.info("Synced %d voiceprints to %s", len(db), VP_DB_PATH)


def identify_segments(audio_path: str, segments: list) -> dict:
    """Identify speakers for each diarization segment.

    Prerequisite: sync_voiceprints_to_json() must be called first if using
    MySQL-stored voiceprints (otherwise voiceprint_db.json is used as-is).

    Args:
        audio_path: path to audio file
        segments: diarization output [{"begin", "end", "label"}, ...]

    Returns:
        {label: {"name": str, "confidence": float}, ...}
    """
    if _speaker_engine is None:
        raise RuntimeError("Engine not initialized. Call init() first.")
    with _inference_lock:
        return _speaker_engine.identify_segments(audio_path, segments)


def remove_voiceprint(name: str) -> bool:
    """Remove a voiceprint from voiceprint_db.json. Returns True if found."""
    if _speaker_engine is None:
        raise RuntimeError("Engine not initialized. Call init() first.")
    return _speaker_engine.remove_speaker(name)
