from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ParsedResume(BaseModel):
    skills: list[str] = []
    experience: list[dict] = []
    projects: list[dict] = []
    education: list[dict] = []
    certifications: list[str] = []
    summary: str | None = None
    total_experience_years: float | None = None


class ResumeOut(BaseModel):
    id: int
    label: str
    file_path: str
    parsed: dict | None = None
    embedding_id: str | None = None
    is_default: bool
    is_generated: bool
    created_at: datetime

    model_config = {"from_attributes": True}
