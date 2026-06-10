"""Documents router — list and retrieve ingested policy documents."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.schemas.schemas import DocumentOut

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=list[DocumentOut])
def list_documents(
    source: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    doc_type: Optional[str] = Query(None, alias="type"),
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """List documents with optional filters by source, country, and type."""
    filters, params = [], {"limit": limit, "offset": offset}
    if source:
        filters.append("source = :source"); params["source"] = source
    if country:
        filters.append("country ILIKE :country"); params["country"] = f"%{country}%"
    if doc_type:
        filters.append("type ILIKE :type"); params["type"] = f"%{doc_type}%"

    where = ("WHERE " + " AND ".join(filters)) if filters else ""
    sql = text(f"SELECT * FROM documents {where} ORDER BY scraped_at DESC LIMIT :limit OFFSET :offset")
    rows = db.execute(sql, params).mappings().all()
    return [dict(r) for r in rows]


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    """Retrieve a single document by ID."""
    row = db.execute(text("SELECT * FROM documents WHERE id = :id"), {"id": doc_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Document not found")
    return dict(row)
