"""Phase 6 LLM-powered learning roadmap endpoints with per-user rate limiting."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.dependencies import get_app_settings, get_current_user
from app.core.rate_limiter import SlidingWindowRateLimiter
from app.models import User
from app.schemas.roadmap import (
    RoadmapGenerateRequest,
    RoadmapResponse,
    RoadmapStepToggleResponse,
    RoadmapStepUpdateRequest,
)
from app.services.roadmap_service import RoadmapService

router = APIRouter(prefix="/roadmap", tags=["Roadmap"])


@router.post(
    "/generate",
    response_model=RoadmapResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate and save a personalized AI learning roadmap",
)
def generate_roadmap(
    payload: RoadmapGenerateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> RoadmapResponse:
    """Generate a month-by-month AI roadmap from the student's real skill gap (rate-limited)."""
    limiter: SlidingWindowRateLimiter = request.app.state.roadmap_rate_limiter
    limiter.check(f"roadmap:user:{current_user.id}")
    return RoadmapService(db, settings).generate(current_user, payload)


@router.get(
    "",
    response_model=list[RoadmapResponse],
    summary="Get saved learning roadmaps for the authenticated student",
)
def list_roadmaps(
    career_slug: str | None = Query(default=None, description="Optional career slug filter."),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> list[RoadmapResponse]:
    """Return active and completed roadmaps owned by the authenticated student."""
    return RoadmapService(db, settings).list_roadmaps(current_user, career_slug=career_slug)


@router.patch(
    "/steps/{step_id}",
    response_model=RoadmapStepToggleResponse,
    summary="Mark a roadmap step complete or incomplete",
)
def update_roadmap_step(
    step_id: int,
    payload: RoadmapStepUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> RoadmapStepToggleResponse:
    """Toggle completion status for a step owned by the authenticated student."""
    return RoadmapService(db, settings).toggle_step(current_user, step_id, payload.is_completed)
