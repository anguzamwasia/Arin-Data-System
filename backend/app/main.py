"""ARIN Climate DSS v2 — FastAPI application entry point."""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import health, documents, chat, media, blogs, analytics, kobo

logging.basicConfig(level="INFO", format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

app = FastAPI(
    title="ARIN Climate DSS API v2",
    description=(
        "AI-Driven Climate Data Processing Pipeline — Africa Research and Impact Network. "
        "Integrates RAG chatbot, Whisper transcription, Kobo field data, and interactive analytics."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in [health.router, documents.router, chat.router, media.router,
               blogs.router, analytics.router, kobo.router]:
    app.include_router(router)
