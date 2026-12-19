"""Read-only catalog endpoints for skills taxonomy and curated careers."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.catalog import (
    CareerDetailResponse,
    CareerSummaryResponse,
    SkillNormalizeResponse,
    SkillResponse,
)
from app.services.catalog_service import CatalogService

router = APIRouter(tags=["Catalog"])


@router.get(
    "/skills",
    response_model=list[SkillResponse],
    summary="List and search normalized skills",
)
def list_skills(
    category: str | None = Query(default=None, description="Filter by exact skill category."),
    q: str | None = Query(default=None, description="Search skill names, slugs, or aliases."),
    db: Session = Depends(get_db),
) -> list[SkillResponse]:
    """Return skills from the normalized taxonomy with optional filters."""
    return CatalogService(db).list_skills(category=category, query=q)


@router.get(
    "/skills/normalize",
    response_model=SkillNormalizeResponse,
    summary="Normalize skill names or aliases",
)
def normalize_skills(
    skills: list[str] = Query(..., description="Raw skill strings (e.g. ?skills=JS&skills=k8s)."),
    db: Session = Depends(get_db),
) -> SkillNormalizeResponse:
    """Resolve raw skill labels or aliases into canonical taxonomy slugs."""
    return CatalogService(db).normalize_skills(skills)


@router.get(
    "/careers",
    response_model=list[CareerSummaryResponse],
    summary="List and filter curated careers",
)
def list_careers(
    domain: str | None = Query(default=None, description="Filter by career domain."),
    demand_trend: str | None = Query(default=None, description="Filter by demand trend."),
    q: str | None = Query(default=None, description="Search titles, descriptions, interests, or skills."),
    db: Session = Depends(get_db),
) -> list[CareerSummaryResponse]:
    """Return curated careers matching optional search and category filters."""
    return CatalogService(db).list_careers(domain=domain, demand_trend=demand_trend, query=q)


@router.get(
    "/careers/{slug}",
    response_model=CareerDetailResponse,
    summary="Get career detail with weighted skills",
)
def get_career_detail(
    slug: str,
    db: Session = Depends(get_db),
) -> CareerDetailResponse:
    """Return full details and prioritized skill requirements for a career slug."""
    return CatalogService(db).get_career_detail(slug)
