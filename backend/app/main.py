"""FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    applications,
    auth,
    credentials,
    dashboard,
    insights,
    jobs,
    resumes,
)
from app.core.config import settings
from app.core.logging import configure_logging, logger


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    logger.info("Starting {} ({})", settings.APP_NAME, settings.ENVIRONMENT)
    yield
    logger.info("Shutting down {}", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="AI-powered Job Application Automation Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.ENVIRONMENT}


_p = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=_p)
app.include_router(resumes.router, prefix=_p)
app.include_router(jobs.router, prefix=_p)
app.include_router(applications.router, prefix=_p)
app.include_router(dashboard.router, prefix=_p)
app.include_router(insights.router, prefix=_p)
app.include_router(credentials.router, prefix=_p)
