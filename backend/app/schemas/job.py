from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.models.application import ApplicationStatus
from app.models.job import JobSource


class JobOut(BaseModel):
    id: int
    source: JobSource
    external_id: str
    url: str
    title: str
    company: str
    location: str | None = None
    description: str | None = None
    min_experience: int | None = None
    max_experience: int | None = None
    min_salary_lpa: float | None = None
    max_salary_lpa: float | None = None
    skills: list | None = None
    posted_at: datetime | None = None
    match_score: float | None = None
    match_breakdown: dict | None = None
    discovered_at: datetime

    model_config = {"from_attributes": True}


class ScrapedJob(BaseModel):
    """Normalized job emitted by a scraper."""

    source: JobSource
    external_id: str
    url: str
    title: str
    company: str
    location: str | None = None
    description: str | None = None
    min_experience: int | None = None
    max_experience: int | None = None
    min_salary_lpa: float | None = None
    max_salary_lpa: float | None = None
    skills: list[str] = []
    posted_at: datetime | None = None


class ApplicationOut(BaseModel):
    id: int
    job_id: int
    resume_id: int | None = None
    status: ApplicationStatus
    match_score: float | None = None
    cover_letter: str | None = None
    tailored_resume_path: str | None = None
    recruiter_message: str | None = None
    notes: str | None = None
    applied_at: datetime

    model_config = {"from_attributes": True}


class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStatus
    notes: str | None = None


class ApplyRequest(BaseModel):
    """One-click apply: prepare tailored resume + cover letter for a job."""

    resume_id: int | None = None  # if None, best resume is auto-selected
    auto_submit: bool = False  # if True, attempt Playwright auto-apply
