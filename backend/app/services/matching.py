"""AI job matching: combine semantic similarity with a structured rubric.

Final score (0-100) is a weighted blend of:
  - semantic similarity between resume and job embeddings (40%)
  - LLM rubric: skill / experience / domain / project / location (60%)
"""
from __future__ import annotations

from app.core.config import settings
from app.core.logging import logger
from app.models.job import Job
from app.models.resume import Resume
from app.services import llm, vector_store

SEMANTIC_WEIGHT = 0.40
RUBRIC_WEIGHT = 0.60

_RUBRIC_SYSTEM = (
    "You are a precise technical hiring rubric. Given a candidate resume profile "
    "and a job description, score the fit. Return ONLY JSON:\n"
    "{\n"
    '  "skill_match": 0-100,\n'
    '  "experience_match": 0-100,\n'
    '  "domain_match": 0-100,\n'
    '  "project_relevance": 0-100,\n'
    '  "location_preference": 0-100,\n'
    '  "reasoning": str (<=60 words),\n'
    '  "missing_skills": [str]\n'
    "}\n"
    "Be strict. Do not inflate scores."
)


def job_embedding_text(job: Job) -> str:
    skills = ", ".join(job.skills or [])
    return (
        f"Title: {job.title}\nCompany: {job.company}\n"
        f"Location: {job.location}\nSkills: {skills}\n"
        f"Description: {(job.description or '')[:6000]}"
    )


def _rubric_score(resume: Resume, job: Job) -> dict:
    profile = {
        "skills": (resume.parsed or {}).get("skills", []),
        "total_experience_years": (resume.parsed or {}).get("total_experience_years"),
        "summary": (resume.parsed or {}).get("summary", ""),
        "projects": [p.get("name") for p in (resume.parsed or {}).get("projects", [])],
    }
    user = (
        f"CANDIDATE PROFILE:\n{profile}\n\n"
        f"PREFERRED LOCATIONS: {settings.target_locations}\n\n"
        f"JOB:\nTitle: {job.title}\nLocation: {job.location}\n"
        f"Experience required: {job.min_experience}-{job.max_experience} yrs\n"
        f"Description:\n{(job.description or '')[:6000]}"
    )
    return llm.chat_json(_RUBRIC_SYSTEM, user)


def score(resume: Resume, job: Job, *, resume_embedding: list[float] | None = None) -> dict:
    """Compute the match score for a resume/job pair.

    Returns a breakdown dict including the final `score` (0-100).
    """
    # 1) semantic similarity
    job_emb = llm.embed_one(job_embedding_text(job))
    if resume_embedding is None and resume.embedding_id:
        # fall back to stored vector via similarity query
        sims = vector_store.query_resumes(job_emb, n=5)
        sem = next((s["similarity"] for s in sims if s["id"] == resume.embedding_id), None)
        semantic = sem if sem is not None else 0.0
    elif resume_embedding is not None:
        semantic = vector_store.similarity(resume_embedding, job_emb)
    else:
        semantic = 0.0
    semantic_100 = round(semantic * 100, 1)

    # 2) LLM rubric
    rubric = _rubric_score(resume, job)
    rubric_keys = [
        "skill_match",
        "experience_match",
        "domain_match",
        "project_relevance",
        "location_preference",
    ]
    rubric_vals = [float(rubric.get(k, 0) or 0) for k in rubric_keys]
    rubric_avg = sum(rubric_vals) / len(rubric_vals) if rubric_vals else 0.0

    final = round(SEMANTIC_WEIGHT * semantic_100 + RUBRIC_WEIGHT * rubric_avg, 1)

    breakdown = {
        "score": final,
        "semantic_similarity": semantic_100,
        **{k: rubric.get(k) for k in rubric_keys},
        "reasoning": rubric.get("reasoning"),
        "missing_skills": rubric.get("missing_skills", []),
    }
    logger.info("Match job={} score={} (sem={}, rubric={})", job.id, final, semantic_100, round(rubric_avg, 1))
    return breakdown, job_emb
