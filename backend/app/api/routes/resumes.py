from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.logging import logger
from app.models.resume import Resume
from app.models.user import User
from app.schemas.resume import ResumeOut
from app.services import llm, resume_parser, vector_store

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.get("", response_model=list[ResumeOut])
def list_resumes(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[Resume]:
    return list(
        db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc()))
    )


@router.post("", response_model=ResumeOut, status_code=201)
async def upload_resume(
    label: str = Form(...),
    is_default: bool = Form(False),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Resume:
    suffix = Path(file.filename or "resume.pdf").suffix.lower()
    if suffix not in (".pdf", ".docx", ".doc", ".txt", ".md"):
        raise HTTPException(400, f"Unsupported file type: {suffix}")

    storage = Path(settings.STORAGE_DIR) / "resumes"
    storage.mkdir(parents=True, exist_ok=True)
    dest = storage / f"user{user.id}_{uuid.uuid4().hex}{suffix}"
    dest.write_bytes(await file.read())

    # Parse + embed
    raw_text = resume_parser.extract_text(str(dest))
    parsed = resume_parser.parse(raw_text)
    embed_text = resume_parser.embedding_text(parsed, raw_text)
    embedding = llm.embed_one(embed_text)
    embedding_id = f"resume-{uuid.uuid4().hex}"
    vector_store.upsert(
        embedding_id,
        embedding,
        {"kind": "resume", "user_id": user.id, "label": label},
        embed_text,
    )

    if is_default:
        for r in db.scalars(select(Resume).where(Resume.user_id == user.id, Resume.is_default.is_(True))):
            r.is_default = False

    resume = Resume(
        user_id=user.id,
        label=label,
        file_path=str(dest),
        raw_text=raw_text,
        parsed=parsed,
        embedding_id=embedding_id,
        is_default=is_default,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    logger.info("Resume {} uploaded for user {}", resume.id, user.id)
    return resume


@router.delete("/{resume_id}", status_code=204)
def delete_resume(
    resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> None:
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    if resume.embedding_id:
        vector_store.delete(resume.embedding_id)
    db.delete(resume)
    db.commit()
