"""
Speech processing pipeline: FunASR transcription + WeSpeaker diarization/voiceprint.
"""
import json
import os

import numpy as np
import torch
import torchaudio
import wespeaker
from funasr import AutoModel


DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voiceprint_db.json")


# =========================================================================
#  Timestamp alignment
# =========================================================================

def align(sentences, segments):
    """Align each transcribed sentence to the most overlapping speaker segment.

    Args:
        sentences: [{"text": str, "start": int_ms, "end": int_ms}, ...]
        segments:  [{"begin": s, "end": s, "label": "spk0"}, ...]

    Returns:
        [{"text": str, "spk": str, "start": s, "end": s}, ...]
    """
    if not sentences:
        return []

    results = []

    for sent in sentences:
        sent_start = sent["start"] / 1000.0
        sent_end = sent["end"] / 1000.0

        best_spk = "unknown"
        best_overlap = 0.0

        for seg in segments:
            overlap = _overlap(sent_start, sent_end, seg["begin"], seg["end"])
            if overlap > best_overlap:
                best_overlap = overlap
                best_spk = seg["label"]

        results.append({
            "text": sent["text"],
            "spk": best_spk,
            "start": sent_start,
            "end": sent_end,
        })

    return results


def _overlap(a_start, a_end, b_start, b_end):
    """Return the overlap duration (seconds) of two intervals."""
    return max(0.0, min(a_end, b_end) - max(a_start, b_start))


# =========================================================================
#  FunASR Transcriber
# =========================================================================

class Transcriber:
    """Chinese ASR transcriber powered by FunASR paraformer-zh."""

    def __init__(self, device: str = "auto", ncpu: int = 4):
        if device == "auto":
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.device = device

        self.model = AutoModel(
            model="paraformer-zh",
            vad_model="fsmn-vad",
            punc_model="ct-punc",
            device=device,
            ncpu=ncpu,
            disable_pbar=False,
        )

    def transcribe(self, audio_path: str):
        """Transcribe an audio file, returning sentence-level results with timestamps.
        Returns list of {"text": str, "start": int_ms, "end": int_ms}."""
        result = self.model.generate(
            input=audio_path,
            sentence_timestamp=True,
        )

        if not result or len(result) == 0:
            return []

        sentences = []
        sentence_info = result[0].get("sentence_info", [])

        for sent in sentence_info:
            sentences.append({
                "text": sent["text"].strip(),
                "start": sent.get("start", 0),
                "end": sent.get("end", 0),
            })

        return sentences


# =========================================================================
#  WeSpeaker SpeakerEngine
# =========================================================================

class SpeakerEngine:
    """Speaker diarization and voiceprint management using WeSpeaker campplus."""

    def __init__(self, threshold: float = 0.6, device: str = "auto"):
        self.model = wespeaker.load_model("chinese")
        if device == "auto":
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.device = device
        self.model.set_device(device)
        # Wrap the underlying nn.Module to auto-move CPU inputs to GPU.
        # compute_features must stay on CPU (subsegment uses numpy ops),
        # so we only move tensors at the model's forward entry-point.
        _nn_model = self.model.model
        class _DeviceBridge:
            def __init__(_self, nn, dev):
                _self._nn = nn
                _self._dev = dev
            def __call__(_self, *args, **kwargs):
                args = tuple(a.to(_self._dev) if isinstance(a, torch.Tensor) else a for a in args)
                return _self._nn(*args, **kwargs)
            def __getattr__(_self, name):
                return getattr(_self._nn, name)
        self.model.model = _DeviceBridge(_nn_model, device)
        self.threshold = threshold

    # -- voiceprint DB ----------------------------------------------------

    def _load_db(self):
        if not os.path.exists(DB_PATH):
            return {}
        with open(DB_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_db(self, db):
        with open(DB_PATH, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)

    # -- speaker diarization ----------------------------------------------

    def diarize(self, audio_path: str):
        """Run speaker diarization, return [{begin_s, end_s, label}, ...]."""
        raw = self.model.diarize(audio_path)

        segments = []
        if not raw:
            return segments

        if isinstance(raw, list):
            for item in raw:
                _, begin, end, label = item
                if begin is None or end is None:
                    continue
                segments.append({
                    "begin": begin,
                    "end": end,
                    "label": "spk{}".format(label),
                })
        elif isinstance(raw, dict):
            for _utt, segs in raw.items():
                for seg in segs:
                    begin, end, label = seg
                    if begin is None or end is None:
                        continue
                    segments.append({
                        "begin": begin,
                        "end": end,
                        "label": "spk{}".format(label),
                    })

        return segments

    # -- voiceprint registration ------------------------------------------

    def register(self, name: str, audio_path: str):
        """Register a speaker voiceprint from an audio sample."""
        embedding = self.model.extract_embedding(audio_path)
        if embedding is None:
            raise ValueError("Failed to extract embedding from {}".format(audio_path))

        emb_list = embedding.detach().cpu().numpy().tolist()
        db = self._load_db()
        db[name] = emb_list
        self._save_db(db)

    # -- voiceprint identification ----------------------------------------

    def identify_speaker(self, audio_path: str):
        """Identify which registered speaker is in the audio.
        Returns {"name": str, "confidence": float}.
        Returns "unknown" when confidence is below threshold.
        """
        embedding = self.model.extract_embedding(audio_path)
        if embedding is None:
            return {"name": "unknown", "confidence": 0.0}
        return self._match_embedding(embedding)

    def identify_from_pcm(self, pcm, sample_rate: int):
        """Identify speaker from raw PCM tensor."""
        embedding = self.model.extract_embedding_from_pcm(pcm, sample_rate)
        if embedding is None:
            return {"name": "unknown", "confidence": 0.0}
        return self._match_embedding(embedding)

    def _match_embedding(self, embedding):
        db = self._load_db()
        if not db:
            return {"name": "unknown", "confidence": 0.0}

        embedding_cpu = embedding.detach().cpu()

        best_name = "unknown"
        best_score = 0.0

        for name, emb_list in db.items():
            registered_emb = torch.tensor(emb_list)
            score = self.model.cosine_similarity(embedding_cpu, registered_emb)
            if score > best_score:
                best_score = score
                best_name = name

        if best_score < self.threshold:
            return {"name": "unknown", "confidence": round(best_score, 4)}

        return {"name": best_name, "confidence": round(best_score, 4)}

    # -- segment-level speaker identification ------------------------------

    def identify_segments(self, audio_path: str, segments):
        """Map diarization speaker labels to registered names.

        For each unique label, crops the longest segment and matches against
        the voiceprint DB. Unmatched speakers are renumbered sequentially.
        Returns {label: {name, confidence}}.
        """
        labels = sorted(set(s["label"] for s in segments))

        pcm, sample_rate = torchaudio.load(audio_path, normalize=False)

        label_map = {}

        for label in labels:
            best_seg = None
            best_dur = 0.0
            for seg in segments:
                if seg["label"] == label:
                    dur = seg["end"] - seg["begin"]
                    if dur > best_dur:
                        best_dur = dur
                        best_seg = seg

            if best_seg is None:
                label_map[label] = {"name": "unknown", "confidence": 0.0}
                continue

            begin_sample = int(best_seg["begin"] * sample_rate)
            end_sample = int(best_seg["end"] * sample_rate)
            segment_pcm = pcm[:, begin_sample:end_sample]

            result = self.identify_from_pcm(segment_pcm, sample_rate)
            label_map[label] = result

        # Renumber unknown speakers
        unknown_idx = 0
        for label in labels:
            if label_map[label]["name"] == "unknown":
                unknown_idx += 1
                label_map[label]["name"] = "\u672a\u77e5\u8bf4\u8bdd\u4eba{}".format(unknown_idx)

        return label_map

    # -- voiceprint DB management -----------------------------------------

    def list_speakers(self):
        """Return sorted list of registered speaker names."""
        return sorted(self._load_db().keys())

    def remove_speaker(self, name: str):
        """Remove a speaker. Returns True if found."""
        db = self._load_db()
        if name not in db:
            return False
        del db[name]
        self._save_db(db)
        return True

    # -- pairwise comparison ----------------------------------------------

    def compare(self, audio_path1: str, audio_path2: str):
        """Return similarity score in [0,1] between two audio files."""
        return self.model.compute_similarity(audio_path1, audio_path2)