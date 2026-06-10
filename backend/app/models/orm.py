"""SQLAlchemy ORM models for ARIN Climate DSS."""
from datetime import datetime
from sqlalchemy import String, Text, Integer, Float, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str | None] = mapped_column(String(512))
    url: Mapped[str | None] = mapped_column(Text)
    date: Mapped[str | None] = mapped_column(String(64))
    type: Mapped[str | None] = mapped_column(String(128))
    body: Mapped[str | None] = mapped_column(Text)
    file_url: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(String(128))
    country: Mapped[str | None] = mapped_column(String(128))
    scraped_at: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now())


class MediaRecord(Base):
    __tablename__ = "media_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(256))
    submission_id: Mapped[int | None] = mapped_column(Integer)
    transcript: Mapped[str | None] = mapped_column(Text)
    sentiment_positive: Mapped[float | None] = mapped_column(Float)
    sentiment_negative: Mapped[float | None] = mapped_column(Float)
    sentiment_neutral: Mapped[float | None] = mapped_column(Float)
    themes: Mapped[str | None] = mapped_column(Text)           # JSON list as string
    key_quotes: Mapped[str | None] = mapped_column(Text)       # JSON list as string
    confidence: Mapped[str | None] = mapped_column(String(32))
    country: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now())


class BlogPost(Base):
    __tablename__ = "blog_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(512))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="draft")  # draft/approved/rejected
    reviewer_comment: Mapped[str | None] = mapped_column(Text)
    country: Mapped[str | None] = mapped_column(String(128))
    sources: Mapped[str | None] = mapped_column(Text)          # JSON citation list
    created_at: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
