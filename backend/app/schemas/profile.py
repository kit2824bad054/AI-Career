"""Pydantic v2 schemas for student profiles.

Fairness policy: `extra="forbid"` rejects demographic fields (gender, religion,
caste, location) so they cannot be stored or passed into ranking pipelines.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_string_list(values: list[str]) -> list[str]:
    """Trim whitespace, remove empties, and preserve insertion order while deduplicating."""
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in values:
        item = raw.strip()
        if not item:
            continue
        key = item.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(item)
    return cleaned


class RatedSkillItem(BaseModel):
    """Student skill with a self-rated proficiency level from 1 (beginner) to 5 (expert)."""

    model_config = ConfigDict(extra="forbid")

    slug: str | None = Field(default=None, max_length=100)
    name: str = Field(..., min_length=1, max_length=120)
    level: int = Field(default=3, ge=1, le=5, description="Self-rated proficiency (1-5).")

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Skill name cannot be blank.")
        return cleaned


class StudentProjectItem(BaseModel):
    """Academic, personal, or hackathon project listed on a student's profile."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=2, max_length=160)
    description: str = Field(default="", max_length=1000)
    tech_stack: list[str] = Field(default_factory=list, max_length=20)
    url: str | None = Field(default=None, max_length=300)

    @field_validator("title", "description")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("tech_stack")
    @classmethod
    def _clean_stack(cls, values: list[str]) -> list[str]:
        return _clean_string_list(values)

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
            raise ValueError("Project URL must start with http:// or https://.")
        return cleaned


class StudentProfileUpdate(BaseModel):
    """Payload to update the authenticated student's merit and interest profile."""

    model_config = ConfigDict(extra="forbid")

    education_level: str | None = Field(default=None, max_length=80)
    branch: str | None = Field(default=None, max_length=120)
    degree_major: str | None = Field(default=None, max_length=120)
    graduation_year: int | None = Field(default=None, ge=1990, le=2040)
    gpa: float | None = Field(default=None, ge=0.0, le=10.0)
    marks_percentage: float | None = Field(default=None, ge=0.0, le=100.0)
    experience_summary: str | None = Field(default=None, max_length=3000)
    skills: list[RatedSkillItem | str] = Field(default_factory=list, max_length=100)
    projects: list[StudentProjectItem] = Field(default_factory=list, max_length=20)
    interests: list[str] = Field(default_factory=list, max_length=50)
    work_style: list[str] = Field(default_factory=list, max_length=15)
    preferred_domains: list[str] = Field(default_factory=list, max_length=20)
    career_goals: str | None = Field(default=None, max_length=1500)
    hours_per_week: int | None = Field(default=None, ge=1, le=80)

    @field_validator("interests", "work_style", "preferred_domains")
    @classmethod
    def _clean_lists(cls, values: list[str]) -> list[str]:
        return _clean_string_list(values)


class StudentProfileResponse(BaseModel):
    """Serialized student profile returned by profile and identity endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    education_level: str | None
    branch: str | None
    degree_major: str | None
    graduation_year: int | None
    gpa: float | None
    marks_percentage: float | None
    experience_summary: str | None
    skills: list[dict[str, Any] | str]
    projects: list[dict[str, Any]]
    interests: list[str]
    work_style: list[str]
    preferred_domains: list[str]
    career_goals: str | None
    hours_per_week: int | None
    created_at: datetime
    updated_at: datetime


class UserWithProfileResponse(BaseModel):
    """Authenticated user record paired with their student profile."""

    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    profile: StudentProfileResponse | None


class AccountDeleteResponse(BaseModel):
    """Confirmation message returned after deleting a user account and all data."""

    message: str
