"""Pure, weight-aware skill-gap scoring logic and database-backed service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppException
from app.models import Career, CareerSkill, Skill
from app.schemas.skill_gap import (
    DetailedSkillGapItem,
    DetailedSkillGapResponse,
    SkillImportance,
)

# Target proficiency level (1-5) expected per importance tier.
REQUIRED_LEVEL_BY_IMPORTANCE: dict[str, int] = {
    "Critical": 4,
    "Important": 3,
    "Nice-to-have": 2,
}

_IMPORTANCE_ORDER: dict[str, int] = {
    "Critical": 0,
    "Important": 1,
    "Nice-to-have": 2,
}


@dataclass(frozen=True)
class SkillRequirementSpec:
    """Plain dataclass representation of a career's skill requirement for pure unit testing."""

    skill_id: int
    slug: str
    name: str
    category: str
    importance: SkillImportance
    weight: float


@dataclass(frozen=True)
class ComputedSkillGap:
    """Pure scoring result computed independently of SQLAlchemy or FastAPI."""

    readiness_score: float
    readiness_label: str
    matched_skills: list[DetailedSkillGapItem]
    weak_skills: list[DetailedSkillGapItem]
    missing_skills: list[DetailedSkillGapItem]
    priority_order: list[DetailedSkillGapItem]
    all_skills: list[DetailedSkillGapItem]
    explanation: str


def _coerce_importance(value: str) -> SkillImportance:
    if value == "Critical":
        return "Critical"
    if value == "Important":
        return "Important"
    return "Nice-to-have"


def _readiness_label(score: float) -> str:
    if score >= 85.0:
        return "Career Ready"
    if score >= 65.0:
        return "Job-Ready Soon"
    if score >= 40.0:
        return "Developing"
    return "Foundational"


def _build_gap_explanation(
    *,
    readiness_score: float,
    matched: list[DetailedSkillGapItem],
    weak: list[DetailedSkillGapItem],
    missing: list[DetailedSkillGapItem],
    priority_order: list[DetailedSkillGapItem],
) -> str:
    parts = [
        f"Readiness is {readiness_score:.1f}% ({len(matched)} matched, {len(weak)} weak, {len(missing)} missing)."
    ]
    if priority_order:
        top_names = ", ".join(item.name for item in priority_order[:3])
        parts.append(f"Prioritize learning {top_names} first for the largest readiness boost.")
    else:
        parts.append("All tracked required skills meet or exceed target proficiency levels.")
    return " ".join(parts)


def compute_skill_gap(
    requirements: list[SkillRequirementSpec],
    student_levels_by_slug: dict[str, int],
) -> ComputedSkillGap:
    """Compute weighted readiness (0-100), status buckets, and priority order.

    For each required skill with importance weight `w` and target level `r`:
      - credit = min(current_level, r) / r
      - readiness_score = 100 * sum(w * credit) / sum(w)
      - priority_score = w * max(0, r - current_level)
    """
    matched: list[DetailedSkillGapItem] = []
    weak: list[DetailedSkillGapItem] = []
    missing: list[DetailedSkillGapItem] = []
    all_items: list[DetailedSkillGapItem] = []

    total_weight = 0.0
    weighted_credit = 0.0

    for req in requirements:
        required_level = REQUIRED_LEVEL_BY_IMPORTANCE.get(req.importance, 3)
        raw_current = student_levels_by_slug.get(req.slug, 0)
        current_level = max(0, min(5, raw_current))
        gap = max(0, required_level - current_level)

        if current_level == 0:
            item_status = "missing"
        elif current_level < required_level:
            item_status = "weak"
        else:
            item_status = "matched"

        priority_score = round(req.weight * gap, 2)
        credit = min(current_level, required_level) / required_level
        total_weight += req.weight
        weighted_credit += req.weight * credit

        item = DetailedSkillGapItem(
            skill_id=req.skill_id,
            slug=req.slug,
            name=req.name,
            category=req.category,
            importance=req.importance,
            weight=req.weight,
            required_level=required_level,
            current_level=current_level,
            gap=gap,
            status=item_status,
            priority_score=priority_score,
        )
        all_items.append(item)
        if item_status == "matched":
            matched.append(item)
        elif item_status == "weak":
            weak.append(item)
        else:
            missing.append(item)

    readiness_score = round(
        (100.0 * weighted_credit / total_weight) if total_weight > 0 else 0.0,
        1,
    )
    readiness_score = max(0.0, min(100.0, readiness_score))

    tier_key = lambda entry: (
        _IMPORTANCE_ORDER.get(entry.importance, 9),
        -entry.priority_score,
        entry.name,
    )
    priority_key = lambda entry: (
        -entry.priority_score,
        _IMPORTANCE_ORDER.get(entry.importance, 9),
        -entry.gap,
        entry.name,
    )

    matched.sort(key=tier_key)
    weak.sort(key=priority_key)
    missing.sort(key=priority_key)
    priority_order = sorted([*missing, *weak], key=priority_key)
    all_items.sort(key=tier_key)

    label = _readiness_label(readiness_score)
    explanation = _build_gap_explanation(
        readiness_score=readiness_score,
        matched=matched,
        weak=weak,
        missing=missing,
        priority_order=priority_order,
    )
    return ComputedSkillGap(
        readiness_score=readiness_score,
        readiness_label=label,
        matched_skills=matched,
        weak_skills=weak,
        missing_skills=missing,
        priority_order=priority_order,
        all_skills=all_items,
        explanation=explanation,
    )


class SkillGapService:
    """Loads career requirements and normalized student skill levels from the DB."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def _build_alias_to_slug(self) -> dict[str, str]:
        skills = list(self._db.scalars(select(Skill)).all())
        lookup: dict[str, str] = {}
        for skill in skills:
            lookup[skill.slug.lower()] = skill.slug
            lookup[skill.name.lower()] = skill.slug
            for alias in skill.aliases or []:
                norm = alias.strip().lower()
                if norm and norm not in lookup:
                    lookup[norm] = skill.slug
        return lookup

    def _extract_student_levels(self, raw_skills: list[Any]) -> dict[str, int]:
        lookup = self._build_alias_to_slug()
        levels: dict[str, int] = {}
        for entry in raw_skills:
            if isinstance(entry, dict):
                raw_slug = str(entry.get("slug") or "").strip().lower()
                raw_name = str(entry.get("name") or "").strip().lower()
                raw_lvl = entry.get("level", 3)
                level = raw_lvl if isinstance(raw_lvl, int) else 3
                slug = lookup.get(raw_slug) or lookup.get(raw_name)
            elif isinstance(entry, str):
                slug = lookup.get(entry.strip().lower())
                level = 3
            else:
                continue

            if slug is not None:
                clamped = max(1, min(5, level))
                levels[slug] = max(levels.get(slug, 0), clamped)
        return levels

    def _resolve_career(self, career_id_or_slug: str) -> Career:
        raw = career_id_or_slug.strip()
        stmt = select(Career).options(
            selectinload(Career.skill_links).selectinload(CareerSkill.skill)
        )
        if raw.isdigit():
            stmt = stmt.where(Career.id == int(raw))
        else:
            stmt = stmt.where(Career.slug == raw.lower())
        career = self._db.scalar(stmt)
        if career is None:
            raise AppException(
                f"Career '{career_id_or_slug}' was not found.",
                code="CAREER_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return career

    def analyze(self, career_id_or_slug: str, raw_student_skills: list[Any]) -> DetailedSkillGapResponse:
        """Analyze student readiness and prioritized skill gaps for a career ID or slug."""
        career = self._resolve_career(career_id_or_slug)
        student_levels = self._extract_student_levels(raw_student_skills)
        requirements = [
            SkillRequirementSpec(
                skill_id=link.skill.id,
                slug=link.skill.slug,
                name=link.skill.name,
                category=link.skill.category,
                importance=_coerce_importance(link.importance),
                weight=link.weight,
            )
            for link in career.skill_links
        ]
        result = compute_skill_gap(requirements, student_levels)
        return DetailedSkillGapResponse(
            career_id=career.id,
            career_slug=career.slug,
            career_title=career.title,
            domain=career.domain,
            readiness_score=result.readiness_score,
            readiness_label=result.readiness_label,
            total_required_skills=len(result.all_skills),
            matched_skills=result.matched_skills,
            weak_skills=result.weak_skills,
            missing_skills=result.missing_skills,
            priority_order=result.priority_order,
            all_skills=result.all_skills,
            explanation=result.explanation,
        )
