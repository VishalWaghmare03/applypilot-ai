from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import recruiter_outreach
from app.agents.auto_apply import AutoApplyAgent
from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.logging import logger
from app.models.application import Application, ApplicationStatus
from app.models.audit import AuditLog
from app.models.job import Job
from app.models.resume import Resume
from app.models.user import User
from app.schemas.job import (
    ApplicationOut,
    ApplicationStatusUpdate,
    ApplyRequest,
)
from app.services import cover_letter, resume_tailor, vector_store

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[Application]:
    return list(
        db.scalars(
            select(Application)
            .where(Application.user_id == user.id)
            .order_by(Application.applied_at.desc())
        )
    )


def _select_resume(db: Session, user: User, job: Job, requested_id: int | None) -> Resume:
    if requested_id:
        resume = db.get(Resume, requested_id)
        if not resume or resume.user_id != user.id:
            raise HTTPException(404, "Resume not found")
        return resume
    # auto-select best resume via vector similarity to the job
    from app.services import llm
    from app.services.matching import job_embedding_text

    job_emb = llm.embed_one(job_embedding_text(job))
    matches = vector_store.query_resumes(job_emb, n=5)
    user_resumes = {
        r.embedding_id: r
        for r in db.scalars(
            select(Resume).where(Resume.user_id == user.id, Resume.is_generated.is_(False))
        )
        if r.embedding_id
    }
    for m in matches:
        if m["id"] in user_resumes:
            return user_resumes[m["id"]]
    # fall back to default or any
    default = db.scalar(
        select(Resume).where(Resume.user_id == user.id, Resume.is_default.is_(True))
    )
    any_resume = default or db.scalar(select(Resume).where(Resume.user_id == user.id))
    if not any_resume:
        raise HTTPException(400, "No resume available; upload one first")
    return any_resume


@router.post("/jobs/{job_id}/apply", response_model=ApplicationOut, status_code=201)
def one_click_apply(
    job_id: int,
    payload: ApplyRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Application:
    """Prepare (and optionally submit) an application for a job.

    Generates a tailored resume + cover letter + recruiter message. Submission
    is only attempted when `auto_submit=True`; otherwise the artifacts are saved
    and the user submits manually on the portal.
    """
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if (job.match_score or 0) < settings.MATCH_SCORE_NOTIFY_THRESHOLD:
        raise HTTPException(400, "Job match score is below the apply threshold")
    existing = db.scalar(
        select(Application).where(Application.user_id == user.id, Application.job_id == job.id)
    )
    if existing is not None:
        raise HTTPException(409, "Already applied to this job")

    resume = _select_resume(db, user, job, payload.resume_id)

    # Tailored resume + cover letter + recruiter message (the agents)
    tailored = resume_tailor.tailor(resume, job)
    tailored_path = resume_tailor.save_tailored(user.id, job, tailored)
    letter = cover_letter.generate(resume, job)
    recruiter_msg = recruiter_outreach.generate_message(resume, job)

    application = Application(
        user_id=user.id,
        job_id=job.id,
        resume_id=resume.id,
        status=ApplicationStatus.applied,
        match_score=job.match_score,
        cover_letter=letter,
        tailored_resume_path=tailored_path,
        recruiter_message=recruiter_msg,
    )
    db.add(application)

    submit_note = "prepared (manual submit)"
    if payload.auto_submit:
        agent = AutoApplyAgent()
        result = asyncio.run(
            agent.apply(
                job_url=job.url,
                resume_path=resume.file_path,
                cover_letter=letter,
            )
        )
        submit_note = result.reason
        if result.needs_human:
            application.notes = f"Auto-submit deferred to human: {result.reason}"
        logger.info("Auto-apply job={} submitted={}", job.id, result.submitted)

    db.add(
        AuditLog(
            user_id=user.id,
            action="application.create",
            entity="job",
            entity_id=str(job.id),
            detail={"auto_submit": payload.auto_submit, "result": submit_note},
        )
    )
    db.commit()
    db.refresh(application)
    return application


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Application:
    application = db.get(Application, application_id)
    if not application or application.user_id != user.id:
        raise HTTPException(404, "Application not found")
    application.status = payload.status
    if payload.notes is not None:
        application.notes = payload.notes
    db.add(
        AuditLog(
            user_id=user.id,
            action="application.status_update",
            entity="application",
            entity_id=str(application.id),
            detail={"status": payload.status.value},
        )
    )
    db.commit()
    db.refresh(application)
    return application
