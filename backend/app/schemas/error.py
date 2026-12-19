"""Standardized API error response schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Structured error body returned by global exception handlers."""

    code: str = Field(..., description="Machine-readable error identifier.")
    message: str = Field(..., description="Human-readable error description.")
    details: Any | None = Field(
        default=None,
        description="Optional validation or diagnostic metadata.",
    )
    request_id: str = Field(..., description="Correlation ID for the failing request.")


class ErrorResponse(BaseModel):
    """Top-level error envelope returned by all failed API requests."""

    error: ErrorDetail
