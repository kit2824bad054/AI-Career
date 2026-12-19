"""Phase 5 skill-gap analysis endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User
from app.schemas.skill_gap import DetailedSkillGapResponse
from app.services.profile_service import ProfileService
from app.services.skill_gap_service import SkillGapService

router = APIRouter(prefix="/skill-gap", tags=["Skill Gap"])


@router.get(
    "/{career_id}",
    response_model=DetailedSkillGapResponse,
    summary="Compare student skills against a career's required skills",
)
def get_skill_gap(
    career_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DetailedSkillGapResponse:
    """Return weighted readiness (0-100), matched/weak/missing lists, and priority order.

    Accepts either the numeric career ID (e.g. `2`) or career slug (e.g. `data-scientist`).
    """
    profile = ProfileService(db).get_or_create_profile(current_user)
    return SkillGapService(db).analyze(career_id, list(profile.skills or []))
