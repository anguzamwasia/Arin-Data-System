"""Pydantic schemas for API request/response validation."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


# ── Documents ────────────────────────────────────────────────────────────────

class DocumentOut(BaseModel):
    id: int
    title: Optional[str] = None
    url: Optional[str] = None
    date: Optional[str] = None
    type: Optional[str] = None
    body: Optional[str] = None
    file_url: Optional[str] = None
    source: Optional[str] = None
    country: Optional[str] = None
    scraped_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ── Chat / RAG ────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question: str
    country: Optional[str] = None   # Optional scope filter


class SourceCitation(BaseModel):
    index: int
    title: str
    url: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceCitation] = []
    confidence: str = "HIGH"


# ── Media / Transcript Reports ────────────────────────────────────────────────

class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str


class MediaReportOut(BaseModel):
    id: int
    filename: str
    transcript: Optional[str] = None
    segments: list[TranscriptSegment] = []
    sentiment: dict = {}
    themes: list[str] = []
    key_quotes: list[str] = []
    confidence: str = "HIGH"
    source_citation: Optional[str] = None
    country: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ── Blog Posts ────────────────────────────────────────────────────────────────

class BlogPostOut(BaseModel):
    id: int
    title: str
    body: str
    status: str
    reviewer_comment: Optional[str] = None
    country: Optional[str] = None
    sources: list[str] = []
    created_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class BlogGenerateRequest(BaseModel):
    topic: str
    country: Optional[str] = None


class BlogReviewRequest(BaseModel):
    comment: Optional[str] = None


# ── Analytics ─────────────────────────────────────────────────────────────────

class CountryKpi(BaseModel):
    country_code: str
    country_name: str
    doc_count: int
    submission_count: int
    vulnerability_index: float   # 0.0–1.0 for choropleth colouring


class ContinentOverview(BaseModel):
    total_documents: int
    total_submissions: int
    total_audio_hours: float
    countries: list[CountryKpi]


class TimeSeriesPoint(BaseModel):
    year: int
    value: float
    label: str


class TimeSeriesOut(BaseModel):
    indicator: str
    country: Optional[str] = None
    data: list[TimeSeriesPoint]
