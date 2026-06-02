# Architecture

## Flow

1. User registers and uploads one or more resumes.
2. Resume parser extracts skills, experience, projects, education, certifications, and summary.
3. Embeddings are generated and stored in ChromaDB.
4. Celery beat runs discovery every 2 hours for active users.
5. Portal scrapers search target roles and locations within the last 72 hours.
6. Jobs are filtered by experience and salary preferences.
7. AI matching scores jobs using semantic similarity plus a structured LLM rubric.
8. Jobs at or above `MATCH_SCORE_NOTIFY_THRESHOLD` trigger Telegram notifications.
9. User opens the dashboard and clicks Prepare.
10. The backend selects the best resume, generates tailored resume text, cover letter, and recruiter message.
11. Application status is tracked from Applied through Offer.

## Services

- `backend/app/scrapers`: portal-specific discovery adapters
- `backend/app/services/resume_parser.py`: structured resume extraction
- `backend/app/services/matching.py`: embedding and LLM match scoring
- `backend/app/services/resume_tailor.py`: ATS-friendly resume tailoring
- `backend/app/services/cover_letter.py`: personalized cover letter generation
- `backend/app/agents/recruiter_outreach.py`: recruiter message generation
- `backend/app/agents/auto_apply.py`: explicit-only browser automation
- `backend/app/workers/tasks.py`: scheduled discovery, scoring, notification, insights

## Database

Alembic migration `20260602_0001_initial_schema.py` creates:

- `users`
- `resumes`
- `jobs`
- `applications`
- `portal_credentials`
- `audit_logs`

Applications are unique per `(user_id, job_id)`.
