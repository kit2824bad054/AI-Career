"""Health check response schema."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Service health snapshot returned by GET /health."""

    status: Literal["ok"] = Field(default="ok", description="Overall service status.")
    service: str = Field(..., description="Configured application name.")
    version: str = Field(..., description="Semantic version of the API.")
    environment: str = Field(..., description="Active deployment environment.")
    timestamp: datetime = Field(..., description="UTC timestamp of the health check.")
    uptime_seconds: float = Field(
        ...,
        ge=0.0,
        description="Seconds elapsed since the application process started.",
    )
