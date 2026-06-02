"""Recruiter outreach agent: generate a personalized message after applying."""
from __future__ import annotations

from app.models.job import Job
from app.models.resume import Resume
from app.services import llm

_SYSTEM = (
    "You write short, warm, professional LinkedIn/portal messages to recruiters "
    "after a candidate applies to a role. Constraints: under 80 words, no emojis, "
    "mention the specific role, highlight 3-4 strengths relevant to the job, end "
    "with a polite request to connect/discuss. No placeholders."
)


def generate_message(resume: Resume, job: Job) -> str:
    parsed = resume.parsed or {}
    skills = ", ".join(parsed.get("skills", [])[:10])
    user = (
        f"ROLE: {job.title} at {job.company}\n"
        f"CANDIDATE STRENGTHS / SKILLS: {skills}\n"
        f"JOB SUMMARY: {(job.description or '')[:1500]}"
    )
    return llm.chat(_SYSTEM, user, temperature=0.5, max_tokens=200).strip()
