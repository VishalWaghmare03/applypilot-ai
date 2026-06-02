"""Resume tailoring agent: produce an ATS-friendly tailored resume copy."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from app.core.config import settings
from app.models.job import Job
from app.models.resume import Resume
from app.services import llm

_SYSTEM = (
    "You are an expert ATS resume writer. Rewrite the candidate's resume to "
    "maximize match with the target job while remaining 100% truthful. "
    "Rules:\n"
    "- Reorder and emphasize skills/experience relevant to the job.\n"
    "- Mirror the job's keywords naturally (ATS optimization).\n"
    "- Never fabricate experience, employers, or dates.\n"
    "- Output clean plain-text resume (no markdown tables), ATS-parseable.\n"
    "- Keep standard sections: Summary, Skills, Experience, Projects, Education, Certifications."
)


def tailor(resume: Resume, job: Job) -> str:
    """Return tailored plain-text resume content."""
    parsed = resume.parsed or {}
    user = (
        f"TARGET JOB:\nTitle: {job.title}\nCompany: {job.company}\n"
        f"Description:\n{(job.description or '')[:5000]}\n\n"
        f"CANDIDATE STRUCTURED RESUME:\n{parsed}\n\n"
        f"ORIGINAL RESUME TEXT:\n{(resume.raw_text or '')[:6000]}"
    )
    return llm.chat(_SYSTEM, user, temperature=0.4, max_tokens=2000).strip()


def save_tailored(user_id: int, job: Job, content: str) -> str:
    """Persist tailored resume to storage and return its path."""
    out_dir = Path(settings.STORAGE_DIR) / "generated"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    safe_company = "".join(c for c in job.company if c.isalnum())[:30]
    fname = f"user{user_id}_{safe_company}_{job.id}_{stamp}.txt"
    path = out_dir / fname
    path.write_text(content, encoding="utf-8")
    return str(path)
