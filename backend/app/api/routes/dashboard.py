from __future__ import annotations

from collections import Counter, defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.application import Application, ApplicationStatus
from app.models.job import Job
from app.models.user import User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/metrics")
def metrics(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> dict:
    jobs_found = db.scalar(select(func.count(Job.id))) or 0
    apps = list(db.scalars(select(Application).where(Application.user_id == user.id)))
    jobs_applied = len(apps)
    avg_match = (
        round(sum(a.match_score or 0 for a in apps) / jobs_applied, 1)
        if jobs_applied
        else 0.0
    )
    status_counts = Counter(a.status.value for a in apps)
    return {
        "jobs_found": jobs_found,
        "jobs_applied": jobs_applied,
        "average_match_score": avg_match,
        "interviews": status_counts.get(ApplicationStatus.interview.value, 0),
        "offers": status_counts.get(ApplicationStatus.offer.value, 0),
        "shortlisted": status_counts.get(ApplicationStatus.shortlisted.value, 0),
        "status_breakdown": dict(status_counts),
    }


@router.get("/charts")
def charts(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> dict:
    apps = list(db.scalars(select(Application).where(Application.user_id == user.id)))

    # applications per ISO week
    per_week: dict[str, int] = defaultdict(int)
    for a in apps:
        per_week[a.applied_at.strftime("%Y-W%U")] += 1

    # match score distribution buckets
    buckets = {"<60": 0, "60-69": 0, "70-79": 0, "80-89": 0, "90-100": 0}
    for a in apps:
        s = a.match_score or 0
        if s < 60:
            buckets["<60"] += 1
        elif s < 70:
            buckets["60-69"] += 1
        elif s < 80:
            buckets["70-79"] += 1
        elif s < 90:
            buckets["80-89"] += 1
        else:
            buckets["90-100"] += 1

    # source-wise performance (applied count per source)
    source_perf: dict[str, int] = defaultdict(int)
    for a in apps:
        if a.job:
            source_perf[a.job.source.value] += 1

    return {
        "applications_per_week": dict(sorted(per_week.items())),
        "match_score_distribution": buckets,
        "source_performance": dict(source_perf),
    }
