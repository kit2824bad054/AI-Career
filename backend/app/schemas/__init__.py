"""Pydantic v2 request and response schemas."""

from app.schemas.error import ErrorDetail, ErrorResponse
from app.schemas.health import HealthResponse

__all__ = ["ErrorDetail", "ErrorResponse", "HealthResponse"]
