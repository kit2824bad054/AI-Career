"""Unit and integration tests for Phase 5 skill-gap scoring and GET /api/v1/skill-gap/{career_id}."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.database import Base, create_db_engine, get_db
from app.main import create_app
from app.scripts.seed import seed_database
from app.services.skill_gap_service import SkillRequirementSpec, compute_skill_gap

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _sample_requirements() -> list[SkillRequirementSpec]:
    return [
        SkillRequirementSpec(
            skill_id=1,
            slug="python",
            name="Python",
            category="Programming Languages",
            importance="Critical",
            weight=3.0,
        ),
        SkillRequirementSpec(
            skill_id=2,
            slug="sql",
            name="SQL",
            category="Programming Languages",
            importance="Important",
            weight=2.0,
        ),
        SkillRequirementSpec(
            skill_id=3,
            slug="tableau",
            name="Tableau",
            category="Data Science & Analytics",
            importance="Nice-to-have",
            weight=1.0,
        ),
    ]


# --- Pure unit tests for scoring logic ---


def test_empty_profile_scores_zero_and_marks_all_missing() -> None:
    result = compute_skill_gap(_sample_requirements(), {})
    assert result.readiness_score == 0.0
    assert result.readiness_label == "Foundational"
    assert len(result.matched_skills) == 0
    assert len(result.weak_skills) == 0
    assert len(result.missing_skills) == 3
    # Priority order: Critical (3*4=12) > Important (2*3=6) > Nice-to-have (1*2=2)
    assert [item.slug for item in result.priority_order] == ["python", "sql", "tableau"]
    assert [item.priority_score for item in result.priority_order] == [12.0, 6.0, 2.0]


def test_full_proficiency_scores_hundred_and_matches_all() -> None:
    result = compute_skill_gap(
        _sample_requirements(),
        {"python": 5, "sql": 3, "tableau": 2},
    )
    assert result.readiness_score == 100.0
    assert result.readiness_label == "Career Ready"
    assert len(result.matched_skills) == 3
    assert len(result.weak_skills) == 0
    assert len(result.missing_skills) == 0
    assert result.priority_order == []


def test_weighted_partial_and_weak_upgrade_increases_readiness() -> None:
    reqs = _sample_requirements()
    # Python Critical(w=3, req=4), level=2 => credit 0.5 * 3 = 1.5
    # SQL Important(w=2, req=3), level=3 => credit 1.0 * 2 = 2.0
    # Tableau Nice(w=1, req=2), missing => 0
    # Total = 3.5 / 6.0 = 58.3%
    initial = compute_skill_gap(reqs, {"python": 2, "sql": 3})
    assert initial.readiness_score == pytest.approx(58.3, abs=0.1)
    assert [item.slug for item in initial.matched_skills] == ["sql"]
    assert [item.slug for item in initial.weak_skills] == ["python"]
    assert [item.slug for item in initial.missing_skills] == ["tableau"]
    # Weak Critical gap (3*2=6.0) beats missing Nice-to-have (1*2=2.0)
    assert [item.slug for item in initial.priority_order] == ["python", "tableau"]

    upgraded = compute_skill_gap(reqs, {"python": 4, "sql": 3})
    # Total = 5.0 / 6.0 = 83.3%
    assert upgraded.readiness_score == pytest.approx(83.3, abs=0.1)
    assert upgraded.readiness_score > initial.readiness_score
    assert len(upgraded.matched_skills) == 2
    assert len(upgraded.weak_skills) == 0


def test_missing_critical_hurts_more_than_missing_nice_to_have() -> None:
    reqs = _sample_requirements()
    missing_critical = compute_skill_gap(reqs, {"sql": 3, "tableau": 2})
    missing_nice = compute_skill_gap(reqs, {"python": 4, "sql": 3})
    assert missing_critical.readiness_score < missing_nice.readiness_score


def test_empty_requirements_returns_zero() -> None:
    result = compute_skill_gap([], {"python": 5})
    assert result.readiness_score == 0.0
    assert result.all_skills == []


# --- API integration tests ---


@pytest.fixture()
def gap_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase5_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    engine = create_db_engine(db_url)
    Base.metadata.create_all(bind=engine)
    session_local = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        class_=Session,
    )
    with session_local() as session:
        seed_database(session, data_dir=DATA_DIR)

    settings = Settings(
        app_env="test",
        debug=False,
        log_level="WARNING",
        database_url=db_url,
        embedding_backend="tfidf",
    )
    app = create_app(settings=settings)

    def _override_get_db() -> Generator[Session, None, None]:
        with session_local() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    engine.dispose()


def test_skill_gap_endpoint_updates_with_profile_and_accepts_id_or_slug(
    gap_client: TestClient,
) -> None:
    # Unauthenticated rejected
    assert gap_client.get("/api/v1/skill-gap/data-scientist").status_code == 401

    reg = gap_client.post(
        "/api/v1/auth/register",
        json={"email": "gap_user@example.edu", "full_name": "Kiran Das", "password": "Password123!"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Initial empty profile -> readiness 0
    empty_gap = gap_client.get("/api/v1/skill-gap/data-scientist", headers=headers)
    assert empty_gap.status_code == 200
    empty_body = empty_gap.json()
    assert empty_body["readiness_score"] == 0.0
    assert empty_body["matched_skills"] == []
    assert empty_body["weak_skills"] == []
    assert len(empty_body["missing_skills"]) == empty_body["total_required_skills"]

    # Lookup by numeric career_id returns identical result
    career_id = empty_body["career_id"]
    by_id = gap_client.get(f"/api/v1/skill-gap/{career_id}", headers=headers)
    assert by_id.status_code == 200
    assert by_id.json()["career_slug"] == "data-scientist"
    assert by_id.json()["readiness_score"] == 0.0

    # Save profile with aliases: "py" (level 2 -> weak Critical), "SQL" (level 4 -> matched Critical)
    gap_client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "skills": [
                {"name": "py", "level": 2},
                {"name": "SQL", "level": 4},
            ]
        },
    )
    mid_gap = gap_client.get(f"/api/v1/skill-gap/{career_id}", headers=headers).json()
    assert mid_gap["readiness_score"] > empty_body["readiness_score"]
    assert any(item["slug"] == "sql" for item in mid_gap["matched_skills"])
    assert any(item["slug"] == "python" for item in mid_gap["weak_skills"])

    # Upgrade Python to 5 and add Machine Learning & Statistics at 4
    gap_client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "skills": [
                {"name": "Python", "level": 5},
                {"name": "SQL", "level": 4},
                {"name": "Machine Learning", "level": 4},
                {"name": "Statistics", "level": 4},
                {"name": "scikit-learn", "level": 4},
            ]
        },
    )
    high_gap = gap_client.get("/api/v1/skill-gap/data-scientist", headers=headers).json()
    assert high_gap["readiness_score"] > mid_gap["readiness_score"]
    assert any(item["slug"] == "python" for item in high_gap["matched_skills"])
    assert not any(item["slug"] == "python" for item in high_gap["weak_skills"])

    # Unknown career returns 404
    missing = gap_client.get("/api/v1/skill-gap/not-a-real-career", headers=headers)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "CAREER_NOT_FOUND"
