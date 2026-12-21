"""Phase 7 market insights endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.insights import CareerInsightsResponse
from app.services.insights_service import InsightsService

router = APIRouter(prefix="/insights", tags=["Market Insights"])


@router.get(
    "/{career_id}",
    response_model=CareerInsightsResponse,
    summary="Get market demand, salary percentiles, and trending skills for a career",
)
def get_career_insights(
    career_id: str,
    db: Session = Depends(get_db),
) -> CareerInsightsResponse:
    """Return curated market benchmark insights for a numeric career ID or slug."""
    return InsightsService(db).get_insights(career_id)
