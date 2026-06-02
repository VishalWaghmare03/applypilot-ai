# ApplyPilot AI

AI-powered job discovery, scoring, and one-click application preparation for experienced AI engineers.

The platform intentionally does not auto-apply on a schedule. Celery beat discovers jobs every 2 hours, scores them against your resume, sends Telegram alerts for high matches, and leaves final application preparation to a user click.

## Stack

- Backend: FastAPI, SQLAlchemy, Alembic
- Frontend: Next.js
- Database: PostgreSQL
- Vector DB: ChromaDB
- Queue: Redis, Celery worker, Celery beat
- Automation: Playwright
- AI: OpenAI-compatible chat and embedding APIs
- Deployment: Docker Compose, suitable for AWS EC2

## Quick Start

1. Copy `.env.example` to `.env`.
2. Fill `SECRET_KEY`, `CREDENTIAL_ENCRYPTION_KEY`, `OPENAI_API_KEY`, and Telegram settings.
3. Start the stack:

```bash
docker compose up --build
```

4. Open `http://localhost:3000`.
5. Register, upload a resume, save portal credentials, and run discovery.

## Safety Rules

- Scheduled jobs only discover, score, store, and notify.
- Dashboard defaults to jobs with match score `85+`.
- One-click apply prepares artifacts with `auto_submit=false`.
- Backend rejects one-click apply for jobs below `MATCH_SCORE_NOTIFY_THRESHOLD`.
- Portal passwords are encrypted with Fernet before database storage.

## Required Environment

See `.env.example` for all settings. Production deployments should use strong generated values:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## Operations

- Backend API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Frontend: `http://localhost:3000`
- ChromaDB: `http://localhost:8001`
- Discovery schedule: `DISCOVERY_INTERVAL_HOURS`, default `2`
- High-match threshold: `MATCH_SCORE_NOTIFY_THRESHOLD`, default `85`

## AWS EC2 Notes

Install Docker and Docker Compose, copy the repository and `.env`, then run `docker compose up -d --build`. Put Nginx or an AWS load balancer in front of ports `3000` and `8000` for public access, and keep Postgres, Redis, and Chroma private to the host.
