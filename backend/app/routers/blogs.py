"""Blog post router — AI generation, CRUD, and human approval workflow."""
import json
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.orm import BlogPost
from app.schemas.schemas import BlogPostOut, BlogGenerateRequest, BlogReviewRequest
from app.services.rag import generate_blog_draft

router = APIRouter(prefix="/blogs", tags=["Blog"])


def _serialise(post: BlogPost) -> BlogPostOut:
    return BlogPostOut(
        id=post.id,
        title=post.title,
        body=post.body,
        status=post.status,
        reviewer_comment=post.reviewer_comment,
        country=post.country,
        sources=json.loads(post.sources or "[]"),
        created_at=post.created_at,
        reviewed_at=post.reviewed_at,
    )


@router.get("", response_model=list[BlogPostOut])
def list_blogs(
    status: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """List blog posts with optional status and country filters."""
    q = db.query(BlogPost)
    if status:
        q = q.filter(BlogPost.status == status)
    if country:
        q = q.filter(BlogPost.country.ilike(f"%{country}%"))
    posts = q.order_by(BlogPost.created_at.desc()).offset(offset).limit(limit).all()
    return [_serialise(p) for p in posts]


@router.post("/generate", response_model=BlogPostOut, status_code=201)
async def generate_blog(req: BlogGenerateRequest, db: Session = Depends(get_db)):
    """Use the RAG pipeline to generate a draft blog post. Marked [DRAFT - PENDING REVIEW]."""
    draft = await generate_blog_draft(req.topic, country=req.country)
    post = BlogPost(
        title=draft["title"],
        body=f"[DRAFT - PENDING REVIEW]\n\n{draft['body']}",
        status="draft",
        country=req.country,
        sources=json.dumps(draft.get("sources", [])),
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return _serialise(post)


@router.patch("/{post_id}/approve", response_model=BlogPostOut)
def approve_blog(post_id: int, req: BlogReviewRequest, db: Session = Depends(get_db)):
    """ARIN reviewer approves a blog post, making it public."""
    post = db.get(BlogPost, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Blog post not found")
    post.status = "approved"
    post.body = post.body.replace("[DRAFT - PENDING REVIEW]\n\n", "")
    post.reviewer_comment = req.comment
    post.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(post)
    return _serialise(post)


@router.patch("/{post_id}/reject", response_model=BlogPostOut)
def reject_blog(post_id: int, req: BlogReviewRequest, db: Session = Depends(get_db)):
    """ARIN reviewer rejects a blog post with an optional comment."""
    post = db.get(BlogPost, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Blog post not found")
    post.status = "rejected"
    post.reviewer_comment = req.comment
    post.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(post)
    return _serialise(post)


@router.get("/{post_id}", response_model=BlogPostOut)
def get_blog(post_id: int, db: Session = Depends(get_db)):
    post = db.get(BlogPost, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Blog post not found")
    return _serialise(post)
