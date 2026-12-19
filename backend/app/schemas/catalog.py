"""Pydantic v2 schemas for skills and careers catalog endpoints."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SkillResponse(BaseModel):
    """Normalized taxonomy skill entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    category: str
    aliases: list[str]


class SkillNormalizeResponse(BaseModel):
    """Result of normalizing arbitrary skill labels against taxonomy aliases."""

    normalized_slugs: list[str]
    matched_skills: list[SkillResponse]
    unmatched_inputs: list[str]


class CareerSkillRequirementResponse(BaseModel):
    """Weighted skill requirement for a career."""

    skill_slug: str
    skill_name: str
    category: str
    importance: str
    weight: float


class CareerSummaryResponse(BaseModel):
    """Compact career listing item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    domain: str
    description: str
    related_interests: list[str]
    typical_education: str
    salary_min: int
    salary_max: int
    salary_currency: str
    demand_trend: str
    required_skill_count: int = Field(..., ge=0)


class CareerDetailResponse(CareerSummaryResponse):
    """Full career profile including weighted skill requirements."""

    required_skills: list[CareerSkillRequirementResponse]
