"""Pydantic v2 schemas for PDF resume analysis and ATS scoring."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

RESUME_AI_LABEL = (
    "AI-generated improvement suggestions — review carefully and tailor claims to your real experience."
)


class ATSCheckItem(BaseModel):
    """Individual ATS-friendliness or formatting audit check."""

    check: str
    status: Literal["pass", "warn", "fail"]
    detail: str


class ResumeExtractedSkill(BaseModel):
    """Normalized skill extracted from resume text."""

    slug: str
    name: str
    category: str


class MissingKeywordItem(BaseModel):
    """Required skill keyword missing from the resume for a target career."""

    slug: str
    name: str
    category: str
    importance: str
    weight: float


class ResumeScoreBreakdown(BaseModel):
    """Transparent component breakdown for the 0-100 resume score."""

    sections_score: float = Field(..., ge=0.0, le=100.0)
    ats_formatting_score: float = Field(..., ge=0.0, le=100.0)
    impact_clarity_score: float = Field(..., ge=0.0, le=100.0)
    keyword_alignment_score: float = Field(..., ge=0.0, le=100.0)
    weights: dict[str, float]


class ResumeAnalysisResponse(BaseModel):
    """Full resume analysis report returned by POST /api/v1/resume/analyze."""

    id: int
    filename: str
    target_career_slug: str | None
    target_career_title: str | None
    overall_score: float = Field(..., ge=0.0, le=100.0)
    score_label: str
    score_breakdown: ResumeScoreBreakdown
    page_count: int
    word_count: int
    table_count: int
    sections_detected: list[str]
    sections_missing: list[str]
    ats_checks: list[ATSCheckItem]
    extracted_skills: list[ResumeExtractedSkill]
    missing_keywords: list[MissingKeywordItem]
    suggested_career_slugs: list[str]
    improvement_suggestions: list[str]
    summary: str
    skills_auto_filled: bool
    skills_added_count: int
    is_ai_generated: bool = True
    ai_label: str = Field(default=RESUME_AI_LABEL)
    provider: str
    model_name: str
    fallback_used: bool
    created_at: datetime


class ResumeHistoryItem(BaseModel):
    """Compact summary entry for past resume analyses."""

    id: int
    filename: str
    overall_score: float
    target_career_slug: str | None
    extracted_skill_count: int
    page_count: int
    word_count: int
    created_at: datetime


class ApplyResumeSkillsResponse(BaseModel):
    """Confirmation returned after merging extracted resume skills into profile."""

    analysis_id: int
    added_skills: list[str]
    total_profile_skills: int
    message: str
