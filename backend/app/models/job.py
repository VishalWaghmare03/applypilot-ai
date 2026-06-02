from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    Float,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class JobSource(str, enum.Enum):
    naukri = "naukri"
    linkedin = "linkedin"
    indeed = "indeed"
    instahyre = "instahyre"
    hirist = "hirist"
    wellfound = "wellfound"
    other = "other"


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_job_source_external"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[JobSource] = mapped_column(Enum(JobSource), index=True)
    external_id: Mapped[str] = mapped_column(String(255), index=True)
    url: Mapped[str] = mapped_column(String(1024))

    title: Mapped[str] = mapped_column(String(512), index=True)
    company: Mapped[str] = mapped_column(String(512), index=True)
    location: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)

    min_experience: Mapped[int | None] = mapped_column(Integer)
    max_experience: Mapped[int | None] = mapped_column(Integer)
    min_salary_lpa: Mapped[float | None] = mapped_column(Float)
    max_salary_lpa: Mapped[float | None] = mapped_column(Float)
    skills: Mapped[list | None] = mapped_column(JSON)

    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    # AI matching results
    match_score: Mapped[float | None] = mapped_column(Float, index=True)
    match_breakdown: Mapped[dict | None] = mapped_column(JSON)
    embedding_id: Mapped[str | None] = mapped_column(String(128))

    notified: Mapped[bool] = mapped_column(default=False)
    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    applications: Mapped[list["Application"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
