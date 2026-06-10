"""Media upload and transcript report router."""
import json
import os
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.orm import MediaRecord
from app.schemas.schemas import MediaReportOut, TranscriptSegment
from app.services.transcriber import transcribe_community_audio
from app.services.sentiment import analyse_transcript
from app.config import get_settings

router = APIRouter(prefix="/media", tags=["Media"])


@router.post("/upload", response_model=MediaReportOut, status_code=201)
async def upload_media(
    file: UploadFile = File(...),
    country: str = Form(""),
    db: Session = Depends(get_db),
):
    """
    Upload an MP3/MP4 interview file.
    Runs Whisper transcription + sentiment analysis and stores the structured report.
    """
    settings = get_settings()
    os.makedirs(settings.upload_dir, exist_ok=True)

    allowed = {".mp3", ".mp4", ".wav", ".m4a"}
    ext = os.path.splitext(file.filename or "")[-1].lower()
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    dest = os.path.join(settings.upload_dir, file.filename)
    with open(dest, "wb") as f:
        f.write(await file.read())

    # --- Transcription ---
    result = transcribe_community_audio(file.filename)
    transcript_text = result.get("text", "")
    segments = result.get("segments", [])

    # --- NLP analysis ---
    analysis = analyse_transcript(transcript_text)

    record = MediaRecord(
        filename=file.filename,
        transcript=transcript_text,
        sentiment_positive=analysis["sentiment"]["positive"],
        sentiment_negative=analysis["sentiment"]["negative"],
        sentiment_neutral=analysis["sentiment"]["neutral"],
        themes=json.dumps(analysis["themes"]),
        key_quotes=json.dumps(analysis["key_quotes"]),
        confidence=analysis["confidence"],
        country=country or None,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return _to_report(record, segments)


@router.get("/{media_id}/report", response_model=MediaReportOut)
def get_report(media_id: int, db: Session = Depends(get_db)):
    """Retrieve a structured transcript report by ID."""
    record = db.get(MediaRecord, media_id)
    if not record:
        raise HTTPException(status_code=404, detail="Media record not found")
    return _to_report(record, [])


def _to_report(record: MediaRecord, segments: list) -> MediaReportOut:
    """Convert ORM record + raw segments into the output schema."""
    return MediaReportOut(
        id=record.id,
        filename=record.filename,
        transcript=record.transcript,
        segments=[TranscriptSegment(**s) for s in segments],
        sentiment={
            "positive": record.sentiment_positive or 0.0,
            "negative": record.sentiment_negative or 0.0,
            "neutral": record.sentiment_neutral or 0.0,
        },
        themes=json.loads(record.themes or "[]"),
        key_quotes=json.loads(record.key_quotes or "[]"),
        confidence=record.confidence or "HIGH",
        source_citation=f"[Interview] {record.filename} — {record.country or 'Unknown'}",
        country=record.country,
        created_at=record.created_at,
    )
