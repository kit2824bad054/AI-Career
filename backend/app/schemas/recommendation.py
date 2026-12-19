"""Pydantic v2 schemas for 4-factor explainable recommendations and skill-gap analysis."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.profile import _clean_string_list


class RecommendationProfileInput(BaseModel):
    """Ad-hoc student profile input for stateless recommendation requests.

    Uses `extra="forbid"` to block forbidden demographic attributes
    (gender, religion, caste, location).
    """

    model_config = ConfigDict(extra="forbid")

    skills: list[str] = Field(default_factory=list, max_length=100)
    skill_levels: dict[str, int] = Field(
        default_factory=dict,
        description="Optional map of skill name/slug to self-rated proficiency (1-5).",
    )
    interests: list[str] = Field(default_factory=list, max_length=50)
    work_style: list[str] = Field(default_factory=list, max_length=15)
    preferred_domains: list[str] = Field(default_factory=list, max_length=20)
    education_level: str | None = Field(default=None, max_length=80)
    degree_major: str | None = Field(default=None, max_length=120)
    gpa: float | None = Field(default=None, ge=0.0, le=10.0)
    marks_percentage: float | None = Field(default=None, ge=0.0, le=100.0)
    experience_summary: str | None = Field(default=None, max_length=3000)
    career_goals: str | None = Field(default=None, max_length=1500)
    top_k: int = Field(default=5, ge=1, le=20, description="Maximum number of careers to return.")

    @field_validator("skills", "interests", "work_style", "preferred_domains")
    @classmethod
    def _clean_lists(cls, values: list[str]) -> list[str]:
        return _clean_string_list(values)


class SkillMatchItem(BaseModel):
    """Single skill entry in a matched or missing skill-gap list."""

    slug: str
    name: str
    category: str
    importance: str
    weight: float
    student_level: int | None = Field(default=None, ge=1, le=5)


class ScoreBreakdown(BaseModel):
    """Transparent 4-factor component breakdown contributing to a career match percentage."""

    skills_score: float = Field(..., ge=0.0, le=100.0)
    interests_score: float = Field(..., ge=0.0, le=100.0)
    academics_score: float = Field(..., ge=0.0, le=100.0)
    goals_score: float = Field(..., ge=0.0, le=100.0)
    weights: dict[str, float]


class SkillGapAnalysisResponse(BaseModel):
    """Detailed skill-gap report comparing a student profile against a target career."""

    career_slug: str
    career_title: str
    domain: str
    match_score: float = Field(..., ge=0.0, le=100.0)
    weighted_skill_coverage_pct: float = Field(..., ge=0.0, le=100.0)
    score_breakdown: ScoreBreakdown
    matched_count: int = Field(..., ge=0)
    missing_count: int = Field(..., ge=0)
    matched_skills: list[SkillMatchItem]
    missing_skills: list[SkillMatchItem]
    matching_interests: list[str]
    strengths: list[str]
    why_this: str
    next_priority_skills: list[SkillMatchItem]
    explanation: str
    normalized_input_skills: list[str]
    unmatched_input_skills: list[str]
    engine_used: Literal["tfidf", "sentence-transformers"]
    cache_hit: bool = False


class CareerRecommendationItem(BaseModel):
    """Ranked career recommendation with transparent 4-factor scoring and explainability."""

    rank: int = Field(..., ge=1)
    career_slug: str
    career_title: str
    domain: str
    description: str
    typical_education: str
    salary_min: int
    salary_max: int
    salary_currency: str
    demand_trend: str
    match_score: float = Field(..., ge=0.0, le=100.0)
    score_breakdown: ScoreBreakdown
    matched_skills: list[SkillMatchItem]
    missing_skills: list[SkillMatchItem]
    matching_interests: list[str]
    strengths: list[str]
    why_this: str
    explanation: str


class RecommendationListResponse(BaseModel):
    """Top-K ranked career recommendations returned by the recommendation engine."""

    engine_used: Literal["tfidf", "sentence-transformers"]
    cache_hit: bool = Field(
        default=False,
        description="True when career corpus embeddings were served from cache.",
    )
    weights: dict[str, float]
    fairness_note: str = Field(
        default="Ranking uses only skills, interests, academics, and goals. Gender, religion, caste, and location are excluded.",
    )
    normalized_input_skills: list[str]
    unmatched_input_skills: list[str]
    total_careers_evaluated: int = Field(..., ge=0)
    recommendations: list[CareerRecommendationItem]
