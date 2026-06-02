FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps for Playwright + builds
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl wget gnupg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Playwright browsers + OS deps (chromium only to keep image lean)
RUN playwright install --with-deps chromium

COPY . .

RUN mkdir -p /app/storage/resumes /app/storage/generated

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
