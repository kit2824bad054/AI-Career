"""Catalog service for skills taxonomy lookup, normalization, and career browsing."""

from __future__ import annotations

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppException
from app.models import Career, CareerSkill, Skill
from app.schemas.catalog import (
    CareerDetailResponse,
    CareerSkillRequirementResponse,
    CareerSummaryResponse,
    SkillNormalizeResponse,
    SkillResponse,
)

_IMPORTANCE_ORDER = {"Critical": 0, "Important": 1, "Nice-to-have": 2}


class CatalogService:
    """Provides read and normalization operations over skills and careers."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_skills(self, *, category: str | None = None, query: str | None = None) -> list[SkillResponse]:
        """List taxonomy skills filtered optionally by category and search term (name, slug, or alias)."""
        stmt = select(Skill).order_by(Skill.category, Skill.name)
        if category:
            stmt = stmt.where(Skill.category.ilike(category.strip()))

        skills = list(self._db.scalars(stmt).all())
        if query:
            term = query.strip().lower()
            skills = [
                skill
                for skill in skills
                if term in skill.name.lower()
                or term in skill.slug.lower()
                or any(term in alias.lower() for alias in (skill.aliases or []))
            ]

        return [SkillResponse.model_validate(skill) for skill in skills]

    def build_alias_lookup(self) -> tuple[dict[str, Skill], dict[str, Skill]]:
        """Return `(lookup_map, by_slug_map)` resolving skill slugs, names, and aliases."""
        skills = list(self._db.scalars(select(Skill)).all())
        by_slug: dict[str, Skill] = {}
        lookup: dict[str, Skill] = {}

        for skill in skills:
            by_slug[skill.slug] = skill
            lookup[skill.slug.lower()] = skill
            lookup[skill.name.lower()] = skill
            for alias in skill.aliases or []:
                norm = alias.strip().lower()
                if norm and norm not in lookup:
                    lookup[norm] = skill

        return lookup, by_slug

    def normalize_skills(self, raw_skills: list[str]) -> SkillNormalizeResponse:
        """Map raw skill strings (names, slugs, aliases) to normalized Skill records."""
        lookup, _ = self.build_alias_lookup()
        seen_slugs: set[str] = set()
        matched_skills: list[SkillResponse] = []
        normalized_slugs: list[str] = []
        unmatched: list[str] = []

        for raw in raw_skills:
            cleaned = raw.strip()
            if not cleaned:
                continue
            skill = lookup.get(cleaned.lower())
            if skill is None:
                unmatched.append(cleaned)
                continue
            if skill.slug not in seen_slugs:
                seen_slugs.add(skill.slug)
                normalized_slugs.append(skill.slug)
                matched_skills.append(SkillResponse.model_validate(skill))

        return SkillNormalizeResponse(
            normalized_slugs=normalized_slugs,
            matched_skills=matched_skills,
            unmatched_inputs=unmatched,
        )

    def list_careers(
        self,
        *,
        domain: str | None = None,
        demand_trend: str | None = None,
        query: str | None = None,
    ) -> list[CareerSummaryResponse]:
        """List careers filtered optionally by domain, demand trend, and text search."""
        stmt = (
            select(Career)
            .options(selectinload(Career.skill_links).selectinload(CareerSkill.skill))
            .order_by(Career.domain, Career.title)
        )
        if domain:
            stmt = stmt.where(Career.domain.ilike(domain.strip()))
        if demand_trend:
            stmt = stmt.where(Career.demand_trend.ilike(demand_trend.strip()))

        careers = list(self._db.scalars(stmt).all())
        if query:
            term = query.strip().lower()
            careers = [
                career
                for career in careers
                if term in career.title.lower()
                or term in career.domain.lower()
                or term in career.description.lower()
                or any(term in interest.lower() for interest in (career.related_interests or []))
                or any(term in link.skill.name.lower() for link in career.skill_links)
            ]

        return [
            CareerSummaryResponse(
                id=career.id,
                slug=career.slug,
                title=career.title,
                domain=career.domain,
                description=career.description,
                related_interests=list(career.related_interests or []),
                typical_education=career.typical_education,
                salary_min=career.salary_min,
                salary_max=career.salary_max,
                salary_currency=career.salary_currency,
                demand_trend=career.demand_trend,
                required_skill_count=len(career.skill_links),
            )
            for career in careers
        ]

    def get_career_detail(self, slug: str) -> CareerDetailResponse:
        """Fetch a single career with skill requirements ordered by importance and weight."""
        stmt = (
            select(Career)
            .options(selectinload(Career.skill_links).selectinload(CareerSkill.skill))
            .where(Career.slug == slug.strip().lower())
        )
        career = self._db.scalar(stmt)
        if career is None:
            raise AppException(
                f"Career '{slug}' was not found.",
                code="CAREER_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        sorted_links = sorted(
            career.skill_links,
            key=lambda link: (
                _IMPORTANCE_ORDER.get(link.importance, 9),
                -link.weight,
                link.skill.name,
            ),
        )
        requirements = [
            CareerSkillRequirementResponse(
                skill_slug=link.skill.slug,
                skill_name=link.skill.name,
                category=link.skill.category,
                importance=link.importance,
                weight=link.weight,
            )
            for link in sorted_links
        ]
        return CareerDetailResponse(
            id=career.id,
            slug=career.slug,
            title=career.title,
            domain=career.domain,
            description=career.description,
            related_interests=list(career.related_interests or []),
            typical_education=career.typical_education,
            salary_min=career.salary_min,
            salary_max=career.salary_max,
            salary_currency=career.salary_currency,
            demand_trend=career.demand_trend,
            required_skill_count=len(requirements),
            required_skills=requirements,
        )
