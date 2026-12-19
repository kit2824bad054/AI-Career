"""Career recommendation and explainable skill-gap analysis endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.dependencies import get_app_settings, get_current_user
from app.models import User
from app.schemas.recommendation import (
    RecommendationListResponse,
    RecommendationProfileInput,
    SkillGapAnalysisResponse,
)
from app.services.profile_service import ProfileService
from app.services.recommendation_service import RecommendationService

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.get(
    "",
    response_model=RecommendationListResponse,
    summary="Get Top 5 explainable career recommendations for the authenticated student",
)
@router.get(
    "/me",
    response_model=RecommendationListResponse,
    summary="Alias for GET /recommendations",
)
def recommend_for_current_user(
    top_k: int = Query(default=5, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> RecommendationListResponse:
    """Rank best-fit careers using the authenticated student's saved profile."""
    profile = ProfileService(db).get_or_create_profile(current_user)
    service = RecommendationService(db, settings)
    payload = service.profile_to_input(profile, top_k=top_k)
    return service.recommend(payload)


@router.post(
    "",
    response_model=RecommendationListResponse,
    summary="Generate career recommendations for a submitted profile",
)
def recommend_careers(
    payload: RecommendationProfileInput,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> RecommendationListResponse:
    """Rank best-fit careers for a stateless profile payload without demographic features."""
    return RecommendationService(db, settings).recommend(payload)


@router.get(
    "/skill-gap/{career_slug}",
    response_model=SkillGapAnalysisResponse,
    summary="Analyze skill gaps for the authenticated student against a career",
)
def skill_gap_for_current_user(
    career_slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> SkillGapAnalysisResponse:
    """Compare the authenticated student's saved skills against a target career."""
    profile = ProfileService(db).get_or_create_profile(current_user)
    service = RecommendationService(db, settings)
    payload = service.profile_to_input(profile)
    return service.analyze_skill_gap(career_slug, payload)


@router.post(
    "/skill-gap/{career_slug}",
    response_model=SkillGapAnalysisResponse,
    summary="Analyze skill gaps for a submitted profile against a career",
)
def skill_gap_for_profile(
    career_slug: str,
    payload: RecommendationProfileInput,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> SkillGapAnalysisResponse:
    """Compare an ad-hoc profile payload against a target career's weighted requirements."""
    return RecommendationService(db, settings).analyze_skill_gap(career_slug, payload)
