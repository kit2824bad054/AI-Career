"""Idempotent seed script loading skills and careers JSON datasets into the database."""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import create_db_engine
from app.core.logging_config import configure_logging
from app.models import Career, CareerSkill, Skill

logger = logging.getLogger(__name__)

# Resolve repo root `/data` directory regardless of current working directory.
_REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATA_DIR = _REPO_ROOT / "data"

IMPORTANCE_WEIGHTS: dict[str, float] = {
    "Critical": 3.0,
    "Important": 2.0,
    "Nice-to-have": 1.0,
}

FORBIDDEN_DEMOGRAPHIC_KEYS = frozenset({"gender", "religion", "caste", "location"})


@dataclass(frozen=True)
class SeedSummary:
    """Summary of records created or updated by a seed run."""

    skills_created: int
    skills_updated: int
    careers_created: int
    careers_updated: int
    career_skills_total: int


def _load_json(path: Path) -> dict[str, Any]:
    """Read and parse a UTF-8 JSON dataset file."""
    if not path.is_file():
        raise FileNotFoundError(f"Seed data file not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return data


def _validate_datasets(
    skills_payload: list[dict[str, Any]],
    careers_payload: list[dict[str, Any]],
) -> None:
    """Validate dataset integrity, alias uniqueness, and fairness constraints."""
    seen_slugs: set[str] = set()
    seen_names: set[str] = set()
    alias_owner: dict[str, str] = {}

    for entry in skills_payload:
        slug = str(entry["slug"]).strip()
        name = str(entry["name"]).strip()
        if not slug or not name:
            raise ValueError(f"Skill entry missing slug or name: {entry}")
        if slug in seen_slugs:
            raise ValueError(f"Duplicate skill slug: {slug}")
        if name.lower() in seen_names:
            raise ValueError(f"Duplicate skill name: {name}")
        seen_slugs.add(slug)
        seen_names.add(name.lower())

        for alias in entry.get("aliases", []):
            norm_alias = str(alias).strip().lower()
            if not norm_alias:
                continue
            if norm_alias in alias_owner and alias_owner[norm_alias] != slug:
                raise ValueError(
                    f"Ambiguous alias '{alias}' shared by '{alias_owner[norm_alias]}' and '{slug}'"
                )
            alias_owner[norm_alias] = slug

    seen_career_slugs: set[str] = set()
    for entry in careers_payload:
        forbidden = FORBIDDEN_DEMOGRAPHIC_KEYS.intersection(entry.keys())
        if forbidden:
            raise ValueError(
                f"Career '{entry.get('slug')}' contains forbidden demographic keys: {sorted(forbidden)}"
            )

        c_slug = str(entry["slug"]).strip()
        if c_slug in seen_career_slugs:
            raise ValueError(f"Duplicate career slug: {c_slug}")
        seen_career_slugs.add(c_slug)

        if int(entry["salary_max"]) < int(entry["salary_min"]):
            raise ValueError(f"Career '{c_slug}' has salary_max < salary_min")

        seen_req_skills: set[str] = set()
        for req in entry.get("required_skills", []):
            s_slug = str(req["skill"]).strip()
            importance = str(req["importance"]).strip()
            if s_slug not in seen_slugs:
                raise ValueError(f"Career '{c_slug}' references unknown skill slug '{s_slug}'")
            if importance not in IMPORTANCE_WEIGHTS:
                raise ValueError(f"Career '{c_slug}' has invalid importance '{importance}'")
            if s_slug in seen_req_skills:
                raise ValueError(f"Career '{c_slug}' lists duplicate required skill '{s_slug}'")
            seen_req_skills.add(s_slug)


def seed_database(session: Session, data_dir: Path = DEFAULT_DATA_DIR) -> SeedSummary:
    """Idempotently upsert skills, careers, and weighted career-skill links."""
    skills_doc = _load_json(data_dir / "skills.json")
    careers_doc = _load_json(data_dir / "careers.json")

    skills_payload: list[dict[str, Any]] = skills_doc.get("skills", [])
    careers_payload: list[dict[str, Any]] = careers_doc.get("careers", [])
    _validate_datasets(skills_payload, careers_payload)

    # Upsert normalized skills
    existing_skills = {
        skill.slug: skill for skill in session.scalars(select(Skill)).all()
    }
    skills_created = 0
    skills_updated = 0

    for entry in skills_payload:
        slug = str(entry["slug"]).strip()
        name = str(entry["name"]).strip()
        category = str(entry["category"]).strip()
        aliases = [str(alias).strip() for alias in entry.get("aliases", []) if str(alias).strip()]

        skill = existing_skills.get(slug)
        if skill is None:
            skill = Skill(slug=slug, name=name, category=category, aliases=aliases)
            session.add(skill)
            existing_skills[slug] = skill
            skills_created += 1
        elif skill.name != name or skill.category != category or skill.aliases != aliases:
            skill.name = name
            skill.category = category
            skill.aliases = aliases
            skills_updated += 1

    session.flush()

    # Upsert careers and synchronize CareerSkill links
    existing_careers = {
        career.slug: career for career in session.scalars(select(Career)).all()
    }
    careers_created = 0
    careers_updated = 0
    total_links = 0

    for entry in careers_payload:
        slug = str(entry["slug"]).strip()
        title = str(entry["title"]).strip()
        domain = str(entry["domain"]).strip()
        description = str(entry["description"]).strip()
        interests = [str(item).strip() for item in entry.get("related_interests", []) if str(item).strip()]
        education = str(entry["typical_education"]).strip()
        salary_min = int(entry["salary_min"])
        salary_max = int(entry["salary_max"])
        salary_currency = str(entry.get("salary_currency", "USD")).strip().upper()
        demand_trend = str(entry["demand_trend"]).strip()

        career = existing_careers.get(slug)
        if career is None:
            career = Career(
                slug=slug,
                title=title,
                domain=domain,
                description=description,
                related_interests=interests,
                typical_education=education,
                salary_min=salary_min,
                salary_max=salary_max,
                salary_currency=salary_currency,
                demand_trend=demand_trend,
            )
            session.add(career)
            session.flush()
            existing_careers[slug] = career
            careers_created += 1
        else:
            changed = (
                career.title != title
                or career.domain != domain
                or career.description != description
                or career.related_interests != interests
                or career.typical_education != education
                or career.salary_min != salary_min
                or career.salary_max != salary_max
                or career.salary_currency != salary_currency
                or career.demand_trend != demand_trend
            )
            if changed:
                career.title = title
                career.domain = domain
                career.description = description
                career.related_interests = interests
                career.typical_education = education
                career.salary_min = salary_min
                career.salary_max = salary_max
                career.salary_currency = salary_currency
                career.demand_trend = demand_trend
                careers_updated += 1

        # Synchronize CareerSkill association rows
        existing_links = {
            link.skill_id: link
            for link in session.scalars(
                select(CareerSkill).where(CareerSkill.career_id == career.id)
            ).all()
        }
        desired_skill_ids: set[int] = set()

        for req in entry.get("required_skills", []):
            skill = existing_skills[str(req["skill"]).strip()]
            importance = str(req["importance"]).strip()
            weight = float(req.get("weight", IMPORTANCE_WEIGHTS[importance]))
            desired_skill_ids.add(skill.id)

            link = existing_links.get(skill.id)
            if link is None:
                session.add(
                    CareerSkill(
                        career_id=career.id,
                        skill_id=skill.id,
                        importance=importance,
                        weight=weight,
                    )
                )
            elif link.importance != importance or link.weight != weight:
                link.importance = importance
                link.weight = weight

            total_links += 1

        for stale_skill_id, stale_link in existing_links.items():
            if stale_skill_id not in desired_skill_ids:
                session.delete(stale_link)

    session.commit()

    return SeedSummary(
        skills_created=skills_created,
        skills_updated=skills_updated,
        careers_created=careers_created,
        careers_updated=careers_updated,
        career_skills_total=total_links,
    )


def main() -> None:
    """CLI entrypoint for seeding CareerCompass AI reference datasets."""
    parser = argparse.ArgumentParser(description="Seed skills and careers into the database.")
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional SQLAlchemy database URL override (defaults to DATABASE_URL setting).",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory containing skills.json and careers.json.",
    )
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(settings.log_level)
    db_url = args.database_url or settings.database_url

    engine = create_db_engine(db_url)
    with Session(engine) as session:
        summary = seed_database(session, data_dir=args.data_dir)

    logger.info(
        "Seed complete: skills(+%d/~%d), careers(+%d/~%d), career_skill_links=%d",
        summary.skills_created,
        summary.skills_updated,
        summary.careers_created,
        summary.careers_updated,
        summary.career_skills_total,
    )


if __name__ == "__main__":
    main()
