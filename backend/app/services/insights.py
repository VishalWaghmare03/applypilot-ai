"""Weekly AI insights: market skill trends, gaps, and high-paying roles."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.resume import Resume
from app.services import llm

_INSIGHT_SYSTEM = (
    "You are a job-market analyst for AI engineering roles in India. "
    "Given aggregated job-market data and the candidate's current skills, "
    "produce concise, actionable insights. Return ONLY JSON:\n"
    "{\n"
    '  "top_demanded_skills": [str],\n'
    '  "missing_skills": [str],\n'
    '  "highest_paying_roles": [str],\n'
    '  "emerging_trends": [str],\n'
    '  "recommendations": [str]\n'
    "}"
)


def weekly_analysis(db: Session, user_id: int) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=7)
    jobs = list(db.scalars(select(Job).where(Job.discovered_at >= since)))

    skill_counter: Counter[str] = Counter()
    salary_by_title: dict[str, list[float]] = {}
    for j in jobs:
        for s in j.skills or []:
            skill_counter[s] += 1
        if j.max_salary_lpa:
            salary_by_title.setdefault(j.title, []).append(j.max_salary_lpa)

    top_skills = [s for s, _ in skill_counter.most_common(20)]

    # candidate skills
    resume = db.scalars(
        select(Resume).where(Resume.user_id == user_id, Resume.is_generated.is_(False))
    ).first()
    candidate_skills = (resume.parsed or {}).get("skills", []) if resume else []

    top_salaries = sorted(
        ((t, max(v)) for t, v in salary_by_title.items()),
        key=lambda x: x[1],
        reverse=True,
    )[:10]

    payload = {
        "jobs_analyzed": len(jobs),
        "top_demanded_skills_raw": top_skills,
        "candidate_skills": candidate_skills,
        "salary_leaders": top_salaries,
    }
    ai = llm.chat_json(_INSIGHT_SYSTEM, str(payload))
    return {"generated_at": datetime.now(timezone.utc).isoformat(), "stats": payload, **ai}
