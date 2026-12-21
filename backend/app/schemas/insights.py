"""Pydantic v2 schemas for career market insights."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SalaryPercentiles(BaseModel):
    """Annual compensation distribution for a career."""

    min: int = Field(..., ge=0)
    p25: int = Field(..., ge=0)
    median: int = Field(..., ge=0)
    p75: int = Field(..., ge=0)
    max: int = Field(..., ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)


class TrendingSkillItem(BaseModel):
    """In-demand skill with estimated market share and growth rate."""

    skill_slug: str
    name: str
    category: str
    importance: str
    job_posting_share_pct: float = Field(..., ge=0.0, le=100.0)
    growth_pct: float


class DemandTrendPoint(BaseModel):
    """Single historical/projected period data point for demand and salary charts."""

    period: str
    demand_index: float = Field(..., ge=0.0, le=100.0)
    median_salary: int = Field(..., ge=0)


class IndustryShareItem(BaseModel):
    """Estimated hiring distribution across industries."""

    industry: str
    share_pct: float = Field(..., ge=0.0, le=100.0)


class CareerInsightsResponse(BaseModel):
    """Market intelligence snapshot returned by GET /api/v1/insights/{career_id}."""

    career_id: int
    career_slug: str
    career_title: str
    domain: str
    demand_level: str
    demand_index: float = Field(..., ge=0.0, le=100.0)
    yoy_growth_pct: float
    salary_range: SalaryPercentiles
    trending_skills: list[TrendingSkillItem]
    demand_history: list[DemandTrendPoint]
    top_industries: list[IndustryShareItem]
    data_source: str
    last_updated: str
    disclaimer: str
