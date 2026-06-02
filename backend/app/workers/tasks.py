"""Celery tasks: job discovery, scoring, notification, insights."""
from __future__ import annotations

import asyncio

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import logger
from app.core.security import decrypt_secret
from app.models.credential import PortalCredential
from app.models.job import Job
from app.models.resume import Resume
from app.models.user import User
from app.schemas.job import ScrapedJob
from app.scrapers import SCRAPERS
from app.services import matching, telegram, vector_store
from app.workers.celery_app import celery_app


# --------------------------------------------------------------------------- #
#  Discovery
# --------------------------------------------------------------------------- #
@celery_app.task(name="app.workers.tasks.discover_all_users")
def discover_all_users() -> dict:
    db: Session = SessionLocal()
    try:
        users = list(db.scalars(select(User).where(User.is_active.is_(True))))
        for user in users:
            discover_and_score.delay(user.id)
        return {"queued_users": len(users)}
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.discover_and_score")
def discover_and_score(user_id: int) -> dict:
    db: Session = SessionLocal()
    try:
        user = db.get(User, user_id)
        if not user:
            return {"error": "user not found"}

        resume = _primary_resume(db, user_id)
        if not resume:
            logger.warning("User {} has no resume; skipping scoring", user_id)
            return {"error": "no resume"}

        creds = _credentials(db, user_id)
        scraped = asyncio.run(_run_scrapers(creds))
        logger.info("Discovered {} raw jobs for user {}", len(scraped), user_id)

        new_jobs = _persist_new_jobs(db, scraped, user)
        logger.info("{} new jobs after dedupe", len(new_jobs))

        notified = 0
        for job in new_jobs:
            try:
                breakdown, job_emb = matching.score(resume, job)
                job.match_score = breakdown["score"]
                job.match_breakdown = breakdown
                job.embedding_id = f"job-{job.source.value}-{job.external_id}"
                vector_store.upsert(
                    job.embedding_id,
                    job_emb,
                    {
                        "kind": "job",
                        "source": job.source.value,
                        "company": job.company,
                        "title": job.title,
                    },
                    matching.job_embedding_text(job),
                )
                db.commit()
                if (
                    job.match_score >= settings.MATCH_SCORE_NOTIFY_THRESHOLD
                    and not job.notified
                ):
                    apply_url = _apply_deeplink(job.id)
                    if telegram.notify_job_match(job, apply_url):
                        job.notified = True
                        notified += 1
                        db.commit()
            except Exception as exc:  # noqa: BLE001
                logger.exception("Scoring failed for job {}: {}", job.id, exc)
                db.rollback()

        return {"new_jobs": len(new_jobs), "notified": notified}
    finally:
        db.close()


# --------------------------------------------------------------------------- #
#  Insights
# --------------------------------------------------------------------------- #
@celery_app.task(name="app.workers.tasks.generate_weekly_insights")
def generate_weekly_insights() -> dict:
    from app.services import insights

    db: Session = SessionLocal()
    try:
        users = list(db.scalars(select(User).where(User.is_active.is_(True))))
        for user in users:
            try:
                report = insights.weekly_analysis(db, user.id)
                top = ", ".join(report.get("top_demanded_skills", [])[:5])
                missing = ", ".join(report.get("missing_skills", [])[:5])
                telegram.send_message(
                    f"📊 <b>Weekly AI Job Market Insights</b>\n\n"
                    f"🔥 Top skills: {top}\n"
                    f"🧭 Skills to add: {missing}\n"
                    f"📈 Jobs analyzed: {report.get('stats', {}).get('jobs_analyzed', 0)}"
                )
            except Exception as exc:  # noqa: BLE001
                logger.exception("Insights failed for user {}: {}", user.id, exc)
        return {"users": len(users)}
    finally:
        db.close()


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
def _primary_resume(db: Session, user_id: int) -> Resume | None:
    return db.scalar(
        select(Resume)
        .where(Resume.user_id == user_id, Resume.is_generated.is_(False))
        .order_by(Resume.is_default.desc(), Resume.created_at.desc())
    )


def _credentials(db: Session, user_id: int) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for c in db.scalars(select(PortalCredential).where(PortalCredential.user_id == user_id)):
        try:
            out[c.portal] = {
                "username": c.username,
                "password": decrypt_secret(c.encrypted_password),
            }
        except Exception:  # noqa: BLE001
            logger.warning("Could not decrypt credential for {}", c.portal)
    return out


async def _run_scrapers(creds: dict[str, dict]) -> list[ScrapedJob]:
    titles = settings.target_titles
    locations = settings.target_locations
    tasks = []
    for portal, scraper_cls in SCRAPERS.items():
        scraper = scraper_cls(credentials=creds.get(portal))
        for title in titles:
            tasks.append(scraper.safe_search(title, locations, max_age_hours=72))
    results = await asyncio.gather(*tasks, return_exceptions=True)
    jobs: list[ScrapedJob] = []
    for r in results:
        if isinstance(r, list):
            jobs.extend(r)
    return jobs


def _persist_new_jobs(db: Session, scraped: list[ScrapedJob], user: User) -> list[Job]:
    new_jobs: list[Job] = []
    seen: set[tuple[str, str]] = set()
    for s in scraped:
        if not _matches_user_filters(s, user):
            continue
        key = (s.source.value if hasattr(s.source, "value") else str(s.source), s.external_id)
        if key in seen:
            continue
        seen.add(key)
        exists = db.scalar(
            select(Job).where(Job.source == s.source, Job.external_id == s.external_id)
        )
        if exists:
            continue
        job = Job(
            source=s.source,
            external_id=s.external_id,
            url=s.url,
            title=s.title,
            company=s.company,
            location=s.location,
            description=s.description,
            min_experience=s.min_experience,
            max_experience=s.max_experience,
            min_salary_lpa=s.min_salary_lpa,
            max_salary_lpa=s.max_salary_lpa,
            skills=s.skills,
            posted_at=s.posted_at,
        )
        db.add(job)
        new_jobs.append(job)
    db.commit()
    for j in new_jobs:
        db.refresh(j)
    return new_jobs


def _matches_user_filters(job: ScrapedJob, user: User) -> bool:
    if job.max_experience is not None and job.max_experience < user.min_experience_years:
        return False
    if job.min_experience is not None and job.min_experience > user.max_experience_years:
        return False
    if user.current_salary_lpa > 0:
        best_salary = job.max_salary_lpa or job.min_salary_lpa
        if best_salary is not None and best_salary <= user.current_salary_lpa:
            return False
    return True


def _apply_deeplink(job_id: int) -> str:
    base = settings.cors_origins[0] if settings.cors_origins else "http://localhost:3000"
    return f"{base}/?apply={job_id}"
