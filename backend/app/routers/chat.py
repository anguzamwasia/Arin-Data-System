"""RAG-powered chat router with citation support and Ollama fallback."""
from fastapi import APIRouter
from app.schemas.schemas import ChatRequest, ChatResponse, SourceCitation
from app.services.rag import rag_query

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Query the RAG pipeline. Returns an answer with numbered source citations.
    Falls back to Ollama if OpenAI is unavailable.
    """
    return await rag_query(request.question, country=request.country)
