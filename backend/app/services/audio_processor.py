"""Audio preprocessing service — compresses large files before Whisper."""
import os
import subprocess
import logging

logger = logging.getLogger(__name__)
MAX_BYTES = 24.5 * 1024 * 1024  # 24.5 MB


def is_ffmpeg_installed() -> bool:
    """Return True if ffmpeg is available on PATH."""
    try:
        subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False


def compress_to_whisper_spec(input_path: str) -> str:
    """
    Compress audio/video to mono 16kHz 32kbps MP3 if it exceeds 24.5 MB.
    Returns the path to the file that should be sent to Whisper.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"File not found: {input_path}")

    if os.path.getsize(input_path) <= MAX_BYTES:
        return input_path

    if not is_ffmpeg_installed():
        raise RuntimeError("FFmpeg is required to compress files >24.5 MB")

    stem = os.path.splitext(os.path.basename(input_path))[0]
    out = os.path.join(os.path.dirname(input_path), f"{stem}_compressed.mp3")
    cmd = ["ffmpeg", "-y", "-i", input_path, "-vn", "-ac", "1", "-b:a", "32k", "-ar", "16000", out]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {result.stderr}")
    logger.info("Compressed %s → %s", os.path.basename(input_path), os.path.basename(out))
    return out
