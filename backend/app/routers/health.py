"""Health check router."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Returns API and database health status."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected", "version": "2.0.0"}
