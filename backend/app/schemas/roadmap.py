"""Pydantic v2 schemas for LLM-powered personalized learning roadmaps."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

StudentLevel = Literal["Beginner", "Intermediate", "Advanced"]
AI_GENERATED_LABEL = (
    "AI-generated learning plan — verify external links and adapt pacing to your schedule."
)


class RoadmapResource(BaseModel):
    """Learning resource attached to a roadmap step (free resources sorted first)."""

    title: str = Field(..., min_length=2, max_length=200)
    url: str = Field(..., min_length=8, max_length=400)
    resource_type: str = Field(default="Course", max_length=40)
    is_free: bool = Field(default=True)

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("Resource URL must start with http:// or https://.")
        return cleaned


class GeneratedStepDraft(BaseModel):
    """Strict schema validating each month-by-month step returned by an LLM."""

    model_config = ConfigDict(extra="ignore")

    month_number: int = Field(..., ge=1, le=12)
    week_number: int = Field(..., ge=1, le=52)
    phase: str = Field(..., min_length=2, max_length=80)
    skill_slug: str | None = Field(default=None, max_length=100)
    topic: str = Field(..., min_length=3, max_length=200)
    why_it_matters: str = Field(..., min_length=10, max_length=800)
    description: str = Field(default="", max_length=1000)
    resources: list[RoadmapResource] = Field(default_factory=list, min_length=1, max_length=6)
    mini_project: str = Field(..., min_length=10, max_length=800)
    estimated_hours: float = Field(..., gt=0, le=120)

    @field_validator("resources")
    @classmethod
    def _sort_free_first(cls, values: list[RoadmapResource]) -> list[RoadmapResource]:
        return sorted(values, key=lambda res: (0 if res.is_free else 1, res.title.lower()))


class GeneratedRoadmapPlan(BaseModel):
    """Structured month-by-month plan validated strictly before persistence."""

    model_config = ConfigDict(extra="ignore")

    title: str = Field(..., min_length=4, max_length=200)
    summary: str = Field(..., min_length=10, max_length=1200)
    steps: list[GeneratedStepDraft] = Field(..., min_length=1, max_length=36)


class RoadmapGenerateRequest(BaseModel):
    """Input payload for POST /api/v1/roadmap/generate."""

    model_config = ConfigDict(extra="forbid")

    career_id: str | int = Field(
        ...,
        description="Target career ID or slug (e.g., 'data-scientist' or 2).",
    )
    student_level: StudentLevel = Field(default="Intermediate")
    weekly_hours: int | None = Field(
        default=None,
        ge=1,
        le=60,
        description="Available learning hours per week (defaults to profile hours_per_week or 10).",
    )
    target_duration_months: int = Field(
        default=3,
        ge=1,
        le=12,
        description="Target plan length in months.",
    )


class RoadmapStepUpdateRequest(BaseModel):
    """Input payload for PATCH /api/v1/roadmap/steps/{step_id}."""

    model_config = ConfigDict(extra="forbid")

    is_completed: bool


class RoadmapStepResponse(BaseModel):
    """Serialized roadmap step returned to clients."""

    id: int
    roadmap_id: int
    skill_id: int | None
    step_order: int
    month_number: int
    week_number: int
    phase: str
    title: str
    description: str
    why_it_matters: str | None
    mini_project: str | None
    estimated_hours: float
    resources: list[RoadmapResource]
    is_completed: bool
    completed_at: datetime | None


class RoadmapResponse(BaseModel):
    """Full personalized roadmap including progress metrics and AI attribution."""

    id: int
    career_id: int
    career_slug: str
    career_title: str
    domain: str
    title: str
    summary: str | None
    total_weeks: int
    status: str
    is_ai_generated: bool
    ai_label: str = Field(default=AI_GENERATED_LABEL)
    provider: str | None
    model_name: str | None
    fallback_used: bool
    cache_hit: bool = False
    completed_steps: int
    total_steps: int
    progress_pct: float
    created_at: datetime
    updated_at: datetime
    steps: list[RoadmapStepResponse]


class RoadmapStepToggleResponse(BaseModel):
    """Updated step plus refreshed parent roadmap completion stats."""

    step: RoadmapStepResponse
    roadmap_id: int
    roadmap_status: str
    completed_steps: int
    total_steps: int
    progress_pct: float
