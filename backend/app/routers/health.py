"""Health and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.schemas.health import HealthResponse
from app.services.health_service import HealthService

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check API health",
    description="Returns service liveness, version, environment, and uptime metadata.",
)
async def get_health(request: Request) -> HealthResponse:
    """Return the current health snapshot for the backend service."""
    health_service: HealthService = request.app.state.health_service
    return health_service.get_status()
