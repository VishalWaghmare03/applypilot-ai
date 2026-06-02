"""Cover letter generation agent."""
from __future__ import annotations

from app.models.job import Job
from app.models.resume import Resume
from app.services import llm

_SYSTEM = (
    "You write concise, professional cover letters for a senior AI engineer. "
    "Constraints: company-specific, role-specific, professional tone, "
    "MAXIMUM 200 words, no fluff, no placeholders like [Your Name], "
    "open with a strong hook tied to the role, close with a clear call to action."
)


def generate(resume: Resume, job: Job) -> str:
    parsed = resume.parsed or {}
    user = (
        f"COMPANY: {job.company}\n"
        f"ROLE: {job.title}\n"
        f"JOB DESCRIPTION:\n{(job.description or '')[:4000]}\n\n"
        f"CANDIDATE SUMMARY: {parsed.get('summary', '')}\n"
        f"KEY SKILLS: {', '.join(parsed.get('skills', [])[:25])}\n"
        f"NOTABLE PROJECTS: "
        + "; ".join(p.get("name", "") for p in parsed.get("projects", [])[:4])
    )
    return llm.chat(_SYSTEM, user, temperature=0.5, max_tokens=400).strip()
