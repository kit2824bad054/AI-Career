"""Student profile service with alias-based skill normalization and account deletion."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import StudentProfile, User
from app.schemas.profile import (
    AccountDeleteResponse,
    RatedSkillItem,
    StudentProfileResponse,
    StudentProfileUpdate,
    UserWithProfileResponse,
)
from app.services.catalog_service import CatalogService


class ProfileService:
    """Reads, updates, and manages student merit/interest profiles."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._catalog = CatalogService(db)

    def get_or_create_profile(self, user: User) -> StudentProfile:
        """Fetch a user's StudentProfile, creating an empty record if missing."""
        profile = self._db.scalar(
            select(StudentProfile).where(StudentProfile.user_id == user.id)
        )
        if profile is None:
            profile = StudentProfile(
                user_id=user.id,
                skills=[],
                projects=[],
                interests=[],
                work_style=[],
                preferred_domains=[],
            )
            self._db.add(profile)
            self._db.commit()
            self._db.refresh(profile)
        return profile

    def get_profile_response(self, user: User) -> StudentProfileResponse:
        """Return the serialized StudentProfile for the authenticated user."""
        profile = self.get_or_create_profile(user)
        return StudentProfileResponse.model_validate(profile)

    def get_user_with_profile(self, user: User) -> UserWithProfileResponse:
        """Return the user's account fields paired with their StudentProfile."""
        profile = self.get_or_create_profile(user)
        return UserWithProfileResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at,
            profile=StudentProfileResponse.model_validate(profile),
        )

    def _normalize_rated_skills(
        self,
        raw_skills: list[RatedSkillItem | str],
    ) -> list[dict[str, Any]]:
        """Normalize incoming string or rated skill entries into canonical `{slug, name, level}` dicts."""
        lookup, _ = self._catalog.build_alias_lookup()
        deduped: dict[str, dict[str, Any]] = {}

        for entry in raw_skills:
            if isinstance(entry, str):
                raw_name = entry.strip()
                raw_slug = None
                level = 3
            else:
                raw_name = entry.name.strip()
                raw_slug = entry.slug.strip() if entry.slug else None
                level = entry.level

            if not raw_name and not raw_slug:
                continue

            matched = None
            if raw_slug:
                matched = lookup.get(raw_slug.lower())
            if matched is None and raw_name:
                matched = lookup.get(raw_name.lower())

            if matched is not None:
                key = matched.slug
                record = {"slug": matched.slug, "name": matched.name, "level": level}
            else:
                fallback_name = raw_name or (raw_slug or "")
                key = f"custom:{fallback_name.lower()}"
                record = {"slug": None, "name": fallback_name, "level": level}

            # If duplicated, preserve the highest self-rated level.
            if key in deduped:
                deduped[key]["level"] = max(int(deduped[key]["level"]), level)
            else:
                deduped[key] = record

        return list(deduped.values())

    def update_profile(self, user: User, payload: StudentProfileUpdate) -> StudentProfileResponse:
        """Update profile fields, normalizing recognized skills via taxonomy aliases."""
        profile = self.get_or_create_profile(user)
        normalized_skills = self._normalize_rated_skills(payload.skills)

        profile.education_level = payload.education_level
        profile.branch = payload.branch
        profile.degree_major = payload.degree_major or payload.branch
        profile.graduation_year = payload.graduation_year
        profile.gpa = payload.gpa
        profile.marks_percentage = payload.marks_percentage
        profile.experience_summary = payload.experience_summary
        profile.skills = normalized_skills
        profile.projects = [proj.model_dump() for proj in payload.projects]
        profile.interests = payload.interests
        profile.work_style = payload.work_style
        profile.preferred_domains = payload.preferred_domains
        profile.career_goals = payload.career_goals
        profile.hours_per_week = payload.hours_per_week

        self._db.commit()
        self._db.refresh(profile)
        return StudentProfileResponse.model_validate(profile)

    def delete_account(self, user: User) -> AccountDeleteResponse:
        """Permanently delete the user account and cascade all associated records."""
        self._db.delete(user)
        self._db.commit()
        return AccountDeleteResponse(
            message="Account and all associated data deleted permanently."
        )
