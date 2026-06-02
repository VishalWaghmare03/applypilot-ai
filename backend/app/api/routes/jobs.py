from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.application import Application
from app.models.job import Job, JobSource
from app.models.user import User
from app.schemas.job import JobOut

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
def list_jobs(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    min_score: float = Query(
        default=settings.MATCH_SCORE_NOTIFY_THRESHOLD, ge=0, le=100
    ),
    source: JobSource | None = None,
    applied: bool | None = Query(default=None, description="Filter by application existence"),
    limit: int = Query(default=100, le=500),
) -> list[Job]:
    stmt = select(Job).where(Job.match_score >= min_score)
    if source:
        stmt = stmt.where(Job.source == source)
    stmt = stmt.order_by(Job.match_score.desc(), Job.discovered_at.desc()).limit(limit)
    jobs = list(db.scalars(stmt))
    if applied is not None:
        applied_job_ids = set(
            db.scalars(select(Application.job_id).where(Application.user_id == user.id))
        )
        jobs = [j for j in jobs if (j.id in applied_job_ids) == applied]
    return jobs


@router.get("/{job_id}", response_model=JobOut)
def get_job(
    job_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
) -> Job:
    from fastapi import HTTPException

    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.post("/discover", status_code=202)
def trigger_discovery(_user: User = Depends(get_current_user)) -> dict:
    """Manually trigger a discovery + scoring run (normally on a 2h schedule)."""
    from app.workers.tasks import discover_and_score

    task = discover_and_score.delay(_user.id)
    return {"task_id": task.id, "status": "queued"}
