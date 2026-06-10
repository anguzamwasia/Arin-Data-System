"""RAG pipeline — LangChain + pgvector + OpenAI with Ollama fallback."""
import logging
from app.config import get_settings
from app.schemas.schemas import ChatResponse, SourceCitation

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an expert climate policy analyst for the Africa Research and Impact Network (ARIN). "
    "Answer questions based ONLY on the provided context. "
    "Cite sources with numbered references like [1]. "
    "If you cannot verify a fact from context, prefix your answer with [LOW CONFIDENCE - VERIFY SOURCE]. "
    "Be concise and policy-focused."
)


def _build_retriever():
    """Build a pgvector retriever from the documents table. Returns None if unavailable."""
    try:
        from langchain_community.vectorstores import PGVector
        from langchain_openai import OpenAIEmbeddings
        settings = get_settings()
        store = PGVector(
            connection_string=settings.database_url,
            embedding_function=OpenAIEmbeddings(api_key=settings.openai_api_key),
            collection_name="arin_documents",
        )
        return store.as_retriever(search_kwargs={"k": 5})
    except Exception as exc:
        logger.warning("pgvector retriever unavailable: %s", exc)
        return None


async def _openai_chat(question: str, context: str, sources: list[SourceCitation]) -> ChatResponse:
    """Call OpenAI GPT-4o-mini for RAG generation."""
    from openai import AsyncOpenAI
    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
    ]
    resp = await client.chat.completions.create(model="gpt-4o-mini", messages=messages, max_tokens=800)
    answer = resp.choices[0].message.content or ""
    return ChatResponse(answer=answer, sources=sources, confidence="HIGH")


async def _ollama_chat(question: str, context: str, sources: list[SourceCitation]) -> ChatResponse:
    """Fallback to local Ollama model."""
    import httpx
    settings = get_settings()
    payload = {
        "model": settings.ollama_model,
        "prompt": f"{SYSTEM_PROMPT}\n\nContext:\n{context}\n\nQuestion: {question}",
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(f"{settings.ollama_base_url}/api/generate", json=payload)
        resp.raise_for_status()
        answer = resp.json().get("response", "")
    return ChatResponse(answer=answer, sources=sources, confidence="MEDIUM")


async def rag_query(question: str, country: str | None = None) -> ChatResponse:
    """Main RAG entry point — retrieves context then calls LLM with OpenAI→Ollama fallback."""
    retriever = _build_retriever()
    context = ""
    sources: list[SourceCitation] = []

    if retriever:
        docs = retriever.get_relevant_documents(question)
        if country:
            docs = [d for d in docs if country.lower() in (d.metadata.get("country", "")).lower()] or docs
        for i, doc in enumerate(docs, 1):
            context += f"[{i}] {doc.page_content}\n"
            sources.append(SourceCitation(
                index=i,
                title=doc.metadata.get("title", f"Document {i}"),
                url=doc.metadata.get("url"),
            ))
    else:
        context = "No documents currently indexed."

    settings = get_settings()
    try:
        if settings.openai_api_key:
            return await _openai_chat(question, context, sources)
        raise ValueError("No OpenAI key configured")
    except Exception as exc:
        logger.warning("OpenAI failed (%s), falling back to Ollama", exc)
        try:
            return await _ollama_chat(question, context, sources)
        except Exception as ollama_exc:
            logger.error("Ollama also failed: %s", ollama_exc)
            return ChatResponse(
                answer="[LOW CONFIDENCE - VERIFY SOURCE] Both AI backends are unavailable. Please try again later.",
                sources=sources,
                confidence="LOW CONFIDENCE - VERIFY SOURCE",
            )


async def generate_blog_draft(topic: str, country: str | None = None) -> dict:
    """Generate a blog post draft using the RAG pipeline."""
    prompt = (
        f"Write a 400-word blog post for ARIN's website about: {topic}. "
        f"{'Focus on ' + country + '. ' if country else ''}"
        "Include an engaging title, clear structure, and cite sources with [1] notation. "
        "End with a call to action for policymakers."
    )
    result = await rag_query(prompt, country=country)
    lines = result.answer.strip().split("\n", 1)
    title = lines[0].lstrip("#").strip() if lines else topic
    body = lines[1].strip() if len(lines) > 1 else result.answer
    return {
        "title": title,
        "body": body,
        "sources": [s.url or s.title for s in result.sources],
    }
