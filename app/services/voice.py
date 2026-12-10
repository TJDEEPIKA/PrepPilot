"""Local CPU speech transcription and speaking-stat helpers."""
from functools import lru_cache
from pathlib import Path
import re
import tempfile

@lru_cache(maxsize=1)
def _load_model():
    """Load the small CPU model once; model weights download on first use."""
    from faster_whisper import WhisperModel
    return WhisperModel("small", device="cpu", compute_type="int8")

def speech_stats(transcript: str, duration_seconds: float) -> dict:
    """Count spoken words, filler terms, and estimated speaking pace."""
    words = re.findall(r"\b[\w']+\b", transcript)
    filler_pattern = re.compile(r"\b(um+|uh+|erm|like|you know|basically|actually)\b", re.I)
    duration = max(0.0, float(duration_seconds))
    return {"text": transcript, "duration_seconds": round(duration, 1),
            "words_per_minute": round(len(words) * 60 / duration) if duration > 0 else 0,
            "word_count": len(words), "filler_count": len(filler_pattern.findall(transcript))}

def transcribe_audio(audio_bytes: bytes) -> dict:
    """Transcribe recorded WAV bytes locally and return transcript/pacing stats."""
    if not audio_bytes:
        raise ValueError("The microphone recording was empty.")
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as audio_file:
            audio_file.write(audio_bytes)
            temp_path = Path(audio_file.name)
        segments, _ = _load_model().transcribe(str(temp_path), beam_size=5, vad_filter=True)
        segment_rows = list(segments)
        transcript = " ".join(item.text.strip() for item in segment_rows).strip()
        duration = max((item.end for item in segment_rows), default=0.0)
        return speech_stats(transcript, duration)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
