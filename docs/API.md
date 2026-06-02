# API Design

All application routes are prefixed with `/api/v1`.

## Auth

- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`

## Resumes

- `GET /resumes`
- `POST /resumes`
- `DELETE /resumes/{resume_id}`

Uploads parse resumes, generate structured JSON, create embeddings, and store vectors in ChromaDB.

## Jobs

- `GET /jobs?min_score=85`
- `GET /jobs/{job_id}`
- `POST /jobs/discover`

Scheduled discovery is handled by Celery beat. Manual discovery queues the same scoring task.

## Applications

- `GET /applications`
- `POST /applications/jobs/{job_id}/apply`
- `PATCH /applications/{application_id}`

The apply endpoint prepares a tailored resume, cover letter, and recruiter outreach message. It only attempts browser submission when explicitly called with `auto_submit=true`; the frontend uses `false`.

## Dashboard

- `GET /dashboard/metrics`
- `GET /dashboard/charts`

## Credentials

- `GET /credentials`
- `PUT /credentials`
- `DELETE /credentials/{portal}`

Supported portals: `naukri`, `linkedin`, `indeed`, `instahyre`, `hirist`, `wellfound`.

## Insights

- `GET /insights/weekly`
