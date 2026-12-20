"""Application configuration loaded from environment variables."""

from __future__ import annotations

import json
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve the monorepo root `.env` so config works whether started from `/` or `/backend`.
_REPO_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_ENV_FILE = _REPO_ROOT / ".env"


class Settings(BaseSettings):
    """Typed application settings backed by environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=(_DEFAULT_ENV_FILE, ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application metadata
    app_name: str = Field(default="CareerCompass AI", description="Display name of the API.")
    app_env: Literal["development", "staging", "production", "test"] = Field(
        default="development",
        description="Current runtime environment.",
    )
    app_version: str = Field(default="0.1.0", description="Semantic version of the service.")
    debug: bool = Field(default=True, description="Enable debug-mode behaviors.")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Root log level.",
    )

    # Server
    backend_host: str = Field(default="0.0.0.0", description="Bind host for Uvicorn.")
    backend_port: int = Field(default=8000, ge=1, le=65535, description="Bind port for Uvicorn.")
    api_v1_prefix: str = Field(default="/api/v1", description="URL prefix for versioned routes.")

    # CORS (stored as raw string to support both comma-separated and JSON list env values)
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        description="Allowed CORS origins as a comma-separated string or JSON list.",
    )

    # Database
    database_url: str = Field(
        default="sqlite:///./careercompass.db",
        description="SQLAlchemy database URL (SQLite for dev, PostgreSQL for prod).",
    )

    # Authentication & JWT (never hardcode secrets; require explicit env var in production)
    jwt_secret_key: SecretStr = Field(
        default_factory=lambda: SecretStr(secrets.token_urlsafe(48)),
        description="Signing key for JWT access tokens; must be set via JWT_SECRET_KEY in production.",
    )
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = Field(
        default="HS256",
        description="JWT signing algorithm.",
    )
    access_token_expire_minutes: int = Field(
        default=120,
        ge=5,
        le=10080,
        description="Access token lifetime in minutes.",
    )

    # LLM settings (provider-agnostic; secrets stored as SecretStr)
    llm_provider: Literal["anthropic", "mock"] = Field(
        default="anthropic",
        description="Active LLM backend provider.",
    )
    anthropic_api_key: SecretStr | None = Field(
        default=None,
        description="API key for Anthropic Claude, read strictly from environment.",
    )
    anthropic_model: str = Field(
        default="claude-3-5-sonnet-20241022",
        description="Default Claude model identifier.",
    )
    llm_timeout_seconds: int = Field(
        default=30,
        ge=1,
        le=120,
        description="HTTP timeout for LLM API requests.",
    )
    llm_max_retries: int = Field(
        default=2,
        ge=0,
        le=5,
        description="Number of retry attempts on transient or invalid-JSON LLM responses.",
    )
    roadmap_rate_limit_per_minute: int = Field(
        default=5,
        ge=1,
        le=120,
        description="Maximum POST /roadmap/generate requests per user per minute.",
    )

    # ML / embeddings
    embedding_backend: Literal["auto", "tfidf", "sentence_transformers"] = Field(
        default="auto",
        description="Similarity backend ('auto' prefers sentence-transformers when installed, else TF-IDF).",
    )
    embedding_model_name: str = Field(
        default="all-MiniLM-L6-v2",
        description="Sentence-transformers model identifier.",
    )
    embedding_cache_dir: str = Field(
        default=".cache/embeddings",
        description="Relative (under backend/) or absolute directory for cached embeddings.",
    )

    # Configurable career recommendation weights (must sum to 1.0)
    rec_weight_skills: float = Field(default=0.50, ge=0.0, le=1.0)
    rec_weight_interests: float = Field(default=0.25, ge=0.0, le=1.0)
    rec_weight_academics: float = Field(default=0.15, ge=0.0, le=1.0)
    rec_weight_goals: float = Field(default=0.10, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_settings(self) -> Settings:
        """Fail fast on missing production secrets or invalid recommendation weights."""
        if self.app_env == "production" and not self.jwt_secret_key.get_secret_value().strip():
            raise ValueError("JWT_SECRET_KEY must be set in production.")
        weight_sum = (
            self.rec_weight_skills
            + self.rec_weight_interests
            + self.rec_weight_academics
            + self.rec_weight_goals
        )
        if abs(weight_sum - 1.0) > 1e-6:
            raise ValueError(
                f"Recommendation weights must sum to 1.0 (got {weight_sum:.4f})."
            )
        return self

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: str) -> str:
        """Normalize log level strings to uppercase."""
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("app_env", mode="before")
    @classmethod
    def _normalize_app_env(cls, value: str) -> str:
        """Normalize environment names to lowercase."""
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse configured CORS origins into a deduplicated list of URLs."""
        raw = self.cors_origins.strip()
        if not raw:
            return []

        if raw.startswith("["):
            parsed = json.loads(raw)
            if not isinstance(parsed, list):
                raise ValueError("CORS_ORIGINS JSON value must be a list of strings.")
            items = [str(origin).strip() for origin in parsed]
        else:
            items = [origin.strip() for origin in raw.split(",")]

        return [origin for origin in items if origin]

    @property
    def is_production(self) -> bool:
        """Return True when running in production mode."""
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings singleton."""
    return Settings()
