"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # App
    APP_NAME: str = "ApplyPilot AI"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_CORS_ORIGINS: str = "http://localhost:3000"
    LOG_LEVEL: str = "INFO"

    # Security
    SECRET_KEY: str = "change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080
    CREDENTIAL_ENCRYPTION_KEY: str = ""

    # Database
    DATABASE_URL: str = "postgresql+psycopg://papp:papp_password@localhost:5432/papp"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"

    # ChromaDB
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    CHROMA_COLLECTION: str = "resume_job_embeddings"

    # LLM
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIM: int = 1536

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    # Discovery
    DISCOVERY_INTERVAL_HOURS: int = 2
    MATCH_SCORE_NOTIFY_THRESHOLD: int = 85
    TARGET_LOCATIONS: str = "Pune,Bangalore,Hyderabad,Remote"
    TARGET_TITLES: str = (
        "AI Engineer,Senior AI Engineer,GenAI Engineer,Applied AI Engineer,"
        "Machine Learning Engineer,LLM Engineer,RAG Engineer,AI Solutions Engineer"
    )
    MIN_EXPERIENCE_YEARS: int = 3
    MAX_EXPERIENCE_YEARS: int = 8
    CURRENT_SALARY_LPA: float = 0.0

    # Playwright
    PLAYWRIGHT_HEADLESS: bool = True
    HUMAN_DELAY_MIN_MS: int = 800
    HUMAN_DELAY_MAX_MS: int = 2600

    # Storage
    STORAGE_DIR: str = "storage"

    @field_validator("BACKEND_CORS_ORIGINS")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.BACKEND_CORS_ORIGINS.split(",") if o.strip()]

    @property
    def target_locations(self) -> list[str]:
        return [s.strip() for s in self.TARGET_LOCATIONS.split(",") if s.strip()]

    @property
    def target_titles(self) -> list[str]:
        return [s.strip() for s in self.TARGET_TITLES.split(",") if s.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
