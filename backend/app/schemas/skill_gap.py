"""Pydantic v2 schemas for detailed Phase 5 skill-gap analysis."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SkillGapStatus = Literal["matched", "weak", "missing"]
SkillImportance = Literal["Critical", "Important", "Nice-to-have"]


class DetailedSkillGapItem(BaseModel):
    """Comparison of a single career skill requirement against the student's level."""

    skill_id: int
    slug: str
    name: str
    category: str
    importance: SkillImportance
    weight: float = Field(..., gt=0)
    required_level: int = Field(..., ge=1, le=5)
    current_level: int = Field(..., ge=0, le=5)
    gap: int = Field(..., ge=0, le=5)
    status: SkillGapStatus
    priority_score: float = Field(..., ge=0.0)


class DetailedSkillGapResponse(BaseModel):
    """Full skill-gap report returned by GET /api/v1/skill-gap/{career_id}."""

    career_id: int
    career_slug: str
    career_title: str
    domain: str
    readiness_score: float = Field(..., ge=0.0, le=100.0)
    readiness_label: str
    total_required_skills: int = Field(..., ge=0)
    matched_skills: list[DetailedSkillGapItem]
    weak_skills: list[DetailedSkillGapItem]
    missing_skills: list[DetailedSkillGapItem]
    priority_order: list[DetailedSkillGapItem]
    all_skills: list[DetailedSkillGapItem]
    explanation: str
