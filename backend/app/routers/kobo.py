"""Kobo webhook router — receives form submissions and triggers transcription."""
from fastapi import APIRouter, BackgroundTasks, status
from pydantic import BaseModel, Field
from typing import Optional
from app.services.transcriber import transcribe_community_audio
from app.config import get_settings
import httpx
import asyncio
import logging
import os

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/kobo", tags=["Kobo"])


class KoboPayload(BaseModel):
    form_id: Optional[str] = Field(None, alias="_xform_id_string")
    submission_id: int = Field(..., alias="_id")
    attachments: list = Field(default=[])

    model_config = {"populate_by_name": True, "extra": "allow"}


async def _download(url: str, filename: str) -> bool:
    settings = get_settings()
    dest = os.path.join(settings.upload_dir, filename)
    headers = {"User-Agent": "ARIN-DSS/2.0"}
    if settings.kobo_api_token:
        headers["Authorization"] = f"Token {settings.kobo_api_token}"
    try:
        async with httpx.AsyncClient(timeout=120, follow_redirects=True) as client:
            async with client.stream("GET", url, headers=headers) as resp:
                if resp.status_code != 200:
                    return False
                with open(dest, "wb") as f:
                    async for chunk in resp.aiter_bytes(8192):
                        f.write(chunk)
        return True
    except Exception as exc:
        logger.error("Download failed: %s", exc)
        return False


def _background_pipeline(url: str, filename: str, sub_id: int):
    ok = asyncio.run(_download(url, filename))
    if ok:
        transcribe_community_audio(filename)
        logger.info("Transcript done for submission #%s", sub_id)


@router.post("/webhook", status_code=status.HTTP_202_ACCEPTED)
async def kobo_webhook(payload: KoboPayload, bg: BackgroundTasks):
    """Accept a Kobo form submission webhook and queue transcription."""
    for att in payload.attachments:
        url = att.get("download_url")
        fname = att.get("filename", "")
        if url and fname.lower().endswith((".mp3", ".mp4", ".wav", ".m4a")):
            safe_name = f"kobo_{payload.submission_id}_{fname}"
            bg.add_task(_background_pipeline, url, safe_name, payload.submission_id)
            return {"status": "queued", "file": safe_name}
    return {"status": "ignored", "reason": "No audio/video attachment"}
