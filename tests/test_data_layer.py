"""Tests for Phase 2 data layer: JSON datasets, Alembic migrations, seeding, and ORM models."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import create_db_engine
from app.models import (
    Career,
    CareerSkill,
    ChatMessage,
    ResumeAnalysis,
    Roadmap,
    RoadmapStep,
    Skill,
    StudentProfile,
    User,
)
from app.scripts.seed import FORBIDDEN_DEMOGRAPHIC_KEYS, seed_database

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
DATA_DIR = REPO_ROOT / "data"


def _run_alembic(db_url: str, *args: str) -> None:
    """Invoke Alembic CLI against an isolated temporary database URL."""
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"db_url={db_url}", *args],
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"Alembic failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"


def test_skills_json_taxonomy_integrity() -> None:
    """data/skills.json has 150+ unique skills with categories and unambiguous aliases."""
    payload = json.loads((DATA_DIR / "skills.json").read_text(encoding="utf-8"))
    skills = payload["skills"]

    assert len(skills) >= 150
    slugs = set()
    names = set()
    alias_owners: dict[str, str] = {}

    for entry in skills:
        slug = entry["slug"]
        name = entry["name"]
        category = entry["category"]
        assert slug and name and category
        assert slug not in slugs, f"Duplicate slug: {slug}"
        assert name.lower() not in names, f"Duplicate name: {name}"
        slugs.add(slug)
        names.add(name.lower())

        for alias in entry.get("aliases", []):
            norm = alias.strip().lower()
            assert norm
            assert norm not in alias_owners or alias_owners[norm] == slug, (
                f"Alias '{alias}' collides between {alias_owners[norm]} and {slug}"
            )
            alias_owners[norm] = slug


def test_careers_json_integrity_and_fairness() -> None:
    """data/careers.json has 30+ valid careers referencing known skills without demographic keys."""
    skills_payload = json.loads((DATA_DIR / "skills.json").read_text(encoding="utf-8"))
    skill_slugs = {entry["slug"] for entry in skills_payload["skills"]}

    careers_payload = json.loads((DATA_DIR / "careers.json").read_text(encoding="utf-8"))
    careers = careers_payload["careers"]

    assert len(careers) >= 30
    valid_importance = {"Critical", "Important", "Nice-to-have"}
    seen_career_slugs = set()

    for career in careers:
        assert not FORBIDDEN_DEMOGRAPHIC_KEYS.intersection(career.keys())
        slug = career["slug"]
        assert slug not in seen_career_slugs
        seen_career_slugs.add(slug)

        assert career["title"]
        assert career["domain"]
        assert career["description"]
        assert career["typical_education"]
        assert career["salary_min"] >= 0
        assert career["salary_max"] >= career["salary_min"]
        assert len(career["salary_currency"]) == 3
        assert career["demand_trend"]
        assert career["related_interests"]
        assert len(career["required_skills"]) >= 5

        for req in career["required_skills"]:
            assert req["skill"] in skill_slugs
            assert req["importance"] in valid_importance


def test_alembic_migrations_seed_idempotency_and_relationships(tmp_path: Path) -> None:
    """Migrations run upgrade/downgrade/upgrade cleanly, seeding is idempotent, and cascades work."""
    db_file = tmp_path / "test_careercompass.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    # Verify full migration round-trip
    _run_alembic(db_url, "upgrade", "head")
    _run_alembic(db_url, "downgrade", "base")
    _run_alembic(db_url, "upgrade", "head")

    engine = create_db_engine(db_url)
    expected_tables = {
        "users",
        "student_profiles",
        "skills",
        "careers",
        "career_skills",
        "roadmaps",
        "roadmap_steps",
        "resume_analyses",
        "chat_messages",
    }
    actual_tables = set(inspect(engine).get_table_names())
    assert expected_tables.issubset(actual_tables)

    # Confirm StudentProfile omits forbidden demographic columns
    profile_cols = {col["name"] for col in inspect(engine).get_columns("student_profiles")}
    assert FORBIDDEN_DEMOGRAPHIC_KEYS.isdisjoint(profile_cols)

    with Session(engine) as session:
        first_seed = seed_database(session, data_dir=DATA_DIR)
        assert first_seed.skills_created >= 150
        assert first_seed.careers_created >= 30
        assert first_seed.career_skills_total > 0

        # Re-run seed to confirm idempotency
        second_seed = seed_database(session, data_dir=DATA_DIR)
        assert second_seed.skills_created == 0
        assert second_seed.skills_updated == 0
        assert second_seed.careers_created == 0
        assert second_seed.careers_updated == 0
        assert second_seed.career_skills_total == first_seed.career_skills_total

        skill_count = session.scalar(select(func.count()).select_from(Skill))
        career_count = session.scalar(select(func.count()).select_from(Career))
        link_count = session.scalar(select(func.count()).select_from(CareerSkill))
        assert skill_count == first_seed.skills_created
        assert career_count == first_seed.careers_created
        assert link_count == first_seed.career_skills_total

        # Exercise remaining ORM models and foreign key relationships
        user = User(
            email="student@example.edu",
            full_name="Ananya Rao",
            hashed_password="hashed-password-value",
            role="student",
        )
        profile = StudentProfile(
            user=user,
            education_level="Undergraduate",
            degree_major="Data Science",
            graduation_year=2027,
            gpa=8.8,
            skills=["python", "sql"],
            interests=["analytics", "AI"],
            preferred_domains=["Data & Analytics"],
            hours_per_week=10,
        )
        target_career = session.scalar(select(Career).where(Career.slug == "data-scientist"))
        sql_skill = session.scalar(select(Skill).where(Skill.slug == "sql"))
        assert target_career is not None
        assert sql_skill is not None

        roadmap = Roadmap(
            user=user,
            career=target_career,
            title="10-Week Data Scientist Readiness Plan",
            summary="Focused progression across modeling, evaluation, and deployment.",
            total_weeks=10,
            status="active",
        )
        step = RoadmapStep(
            roadmap=roadmap,
            skill=sql_skill,
            step_order=1,
            phase="Foundations",
            title="Master SQL Window Functions",
            description="Practice ranking, rolling aggregates, and cohort queries.",
            week_number=1,
            estimated_hours=6.0,
            resources=[{"title": "PostgreSQL Window Functions Docs", "url": "https://www.postgresql.org/docs/"}],
        )
        resume = ResumeAnalysis(
            user=user,
            filename="ananya_resume.pdf",
            extracted_text="B.Sc Data Science student experienced with Python and SQL.",
            extracted_skills=["python", "sql"],
            suggested_career_slugs=["data-analyst", "data-scientist"],
            summary="Strong analytics fundamentals.",
            analysis_metadata={"pages": 1},
        )
        message = ChatMessage(
            user=user,
            session_id="session-001",
            role="user",
            content="Which skills should I prioritize for Data Science?",
            provider="mock",
            model_name="none",
        )
        session.add_all([user, profile, roadmap, step, resume, message])
        session.commit()

        # Verify cascading delete removes user-owned records
        session.delete(user)
        session.commit()
        assert session.scalar(select(func.count()).select_from(StudentProfile)) == 0
        assert session.scalar(select(func.count()).select_from(Roadmap)) == 0
        assert session.scalar(select(func.count()).select_from(RoadmapStep)) == 0
        assert session.scalar(select(func.count()).select_from(ResumeAnalysis)) == 0
        assert session.scalar(select(func.count()).select_from(ChatMessage)) == 0

        # Verify CheckConstraint enforcement on invalid salary range
        bad_career = Career(
            slug="invalid-salary",
            title="Invalid Career",
            domain="Test",
            description="Invalid salary range test.",
            related_interests=[],
            typical_education="N/A",
            salary_min=100000,
            salary_max=50000,
            salary_currency="USD",
            demand_trend="Steady",
        )
        session.add(bad_career)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
    engine.dispose()
