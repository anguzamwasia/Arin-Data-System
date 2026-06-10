"""Whisper transcription service — returns structured transcript with segments."""
import os
import logging
from app.services.audio_processor import compress_to_whisper_spec
from app.config import get_settings

logger = logging.getLogger(__name__)


def transcribe_community_audio(filename: str) -> dict:
    """
    Transcribe an audio/video file using the local Whisper 'base' model.

    Returns:
        dict with keys: text (str), segments (list[dict])
    """
    import whisper  # lazy import so tests can mock without installing whisper

    settings = get_settings()
    os.makedirs(settings.upload_dir, exist_ok=True)
    input_path = os.path.join(settings.upload_dir, filename)

    if not os.path.exists(input_path):
        raise FileNotFoundError(f"File '{filename}' not found in {settings.upload_dir}")

    processed = compress_to_whisper_spec(input_path)
    try:
        model = whisper.load_model("base")
        result = model.transcribe(processed, language="en", temperature=0.0)
        logger.info("Transcription complete: %s", filename)
        return {
            "text": result.get("text", "").strip(),
            "segments": [
                {"start": s["start"], "end": s["end"], "text": s["text"].strip()}
                for s in result.get("segments", [])
            ],
        }
    except Exception as exc:
        logger.error("Whisper error: %s", exc)
        raise RuntimeError(f"Transcription failed: {exc}") from exc
    finally:
        if processed != input_path and os.path.exists(processed):
            os.remove(processed)
