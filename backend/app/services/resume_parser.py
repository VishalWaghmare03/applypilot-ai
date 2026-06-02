"""Resume parsing: extract raw text from PDF/DOCX and structure it via LLM."""
from __future__ import annotations

from pathlib import Path

from app.core.logging import logger
from app.services import llm

_PARSE_SYSTEM = (
    "You are an expert technical recruiter and resume parser. "
    "Extract structured data from the resume text. "
    "Return ONLY valid JSON with this exact shape:\n"
    "{\n"
    '  "summary": str,\n'
    '  "total_experience_years": number,\n'
    '  "skills": [str],\n'
    '  "experience": [{"company": str, "title": str, "duration": str, "highlights": [str]}],\n'
    '  "projects": [{"name": str, "description": str, "tech": [str]}],\n'
    '  "education": [{"degree": str, "institution": str, "year": str}],\n'
    '  "certifications": [str]\n'
    "}\n"
    "Normalize skills to canonical names (e.g. 'pytorch' -> 'PyTorch'). "
    "Be exhaustive on skills."
)


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(path)
    if suffix in (".docx", ".doc"):
        return _extract_docx(path)
    if suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore")
    raise ValueError(f"Unsupported resume format: {suffix}")


def _extract_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_docx(path: Path) -> str:
    import docx

    doc = docx.Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs)


def parse(raw_text: str) -> dict:
    """Structure raw resume text into JSON via the LLM."""
    if not raw_text.strip():
        return {}
    logger.info("Parsing resume text via LLM ({} chars)", len(raw_text))
    return llm.chat_json(_PARSE_SYSTEM, raw_text[:16000])


def embedding_text(parsed: dict, raw_text: str) -> str:
    """Build a compact, skill-dense string used for embedding the resume."""
    skills = ", ".join(parsed.get("skills", []))
    summary = parsed.get("summary", "")
    projects = " ".join(p.get("description", "") for p in parsed.get("projects", []))
    exp = " ".join(
        f"{e.get('title', '')} at {e.get('company', '')}: "
        + " ".join(e.get("highlights", []))
        for e in parsed.get("experience", [])
    )
    composed = f"Summary: {summary}\nSkills: {skills}\nExperience: {exp}\nProjects: {projects}"
    return composed if composed.strip() else raw_text[:8000]
