"""Unit and integration tests for Phase 6: LLMService, caching, retries, rate limit, and roadmap API."""

from __future__ import annotations

import json
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.database import Base, create_db_engine, get_db
from app.main import create_app
from app.scripts.seed import seed_database
from app.services.llm_service import LLMProvider, LLMService
from app.services.skill_gap_service import SkillRequirementSpec, compute_skill_gap

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


class _ScriptedFakeProvider(LLMProvider):
    """Fake LLM provider returning scripted responses to test retries, fencing, and fallback."""

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.call_count = 0

    @property
    def provider_name(self) -> str:
        return "fake-llm"

    @property
    def model_name(self) -> str:
        return "fake-model-1"

    def is_configured(self) -> bool:
        return True

    def complete_json(self, *, system_prompt: str, user_prompt: str, timeout_seconds: int) -> str:
        idx = min(self.call_count, len(self._responses) - 1)
        self.call_count += 1
        return self._responses[idx]


def _sample_priority_skills():
    reqs = [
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
    ]
    return compute_skill_gap(reqs, {"python": 2}).priority_order


def _valid_llm_json() -> str:
    payload = {
        "title": "2-Month Data Analyst Roadmap",
        "summary": "Focused progression across Python and SQL fundamentals.",
        "steps": [
            {
                "month_number": 1,
                "week_number": 1,
                "phase": "Month 1 · Core SQL",
                "skill_slug": "sql",
                "topic": "Master SQL Joins and Window Functions",
                "why_it_matters": "SQL powers daily extraction and cohort reporting for analysts.",
                "description": "Write analytical queries on relational tables.",
                "resources": [
                    {
                        "title": "Paid SQL Mastery Course",
                        "url": "https://example.com/paid-sql",
                        "resource_type": "Course",
                        "is_free": False,
                    },
                    {
                        "title": "SQLBolt Free Interactive",
                        "url": "https://sqlbolt.com/",
                        "resource_type": "Interactive",
                        "is_free": True,
                    },
                ],
                "mini_project": "Analyze a mock e-commerce schema with retention and revenue queries.",
                "estimated_hours": 10.0,
            }
        ],
    }
    return f"```json\n{json.dumps(payload)}\n```"


def test_llm_service_retries_invalid_json_then_caches() -> None:
    """Invalid JSON triggers a retry; valid fenced JSON succeeds, sorts free-first, and caches."""
    LLMService.clear_cache()
    settings = Settings(app_env="test", llm_max_retries=2)
    fake = _ScriptedFakeProvider(["not valid json at all", _valid_llm_json()])
    service = LLMService(settings, provider=fake)
    skills = _sample_priority_skills()

    first = service.generate_roadmap_plan(
        career_title="Data Analyst",
        domain="Data & Analytics",
        priority_skills=skills,
        student_level="Intermediate",
        weekly_hours=10,
        target_duration_months=2,
    )
    assert fake.call_count == 2
    assert first.fallback_used is False
    assert first.provider == "fake-llm"
    assert first.cache_hit is False
    # Verify free resource sorted before paid resource
    assert first.plan.steps[0].resources[0].is_free is True
    assert first.plan.steps[0].resources[1].is_free is False

    # Identical call serves from cache without calling provider again
    second = service.generate_roadmap_plan(
        career_title="Data Analyst",
        domain="Data & Analytics",
        priority_skills=skills,
        student_level="Intermediate",
        weekly_hours=10,
        target_duration_months=2,
    )
    assert fake.call_count == 2
    assert second.cache_hit is True


def test_llm_service_falls_back_gracefully_after_exhausted_retries() -> None:
    """Persistent invalid JSON falls back cleanly to a curated skill-gap roadmap."""
    LLMService.clear_cache()
    settings = Settings(app_env="test", llm_max_retries=1)
    fake = _ScriptedFakeProvider(["{broken json", "{still broken"])
    service = LLMService(settings, provider=fake)

    result = service.generate_roadmap_plan(
        career_title="Data Scientist",
        domain="Data & Analytics",
        priority_skills=_sample_priority_skills(),
        student_level="Beginner",
        weekly_hours=8,
        target_duration_months=3,
    )
    assert fake.call_count == 2
    assert result.fallback_used is True
    assert result.provider == "fallback"
    assert len(result.plan.steps) >= 2
    assert result.plan.steps[0].resources[0].is_free is True


@pytest.fixture()
def roadmap_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    LLMService.clear_cache()
    db_file = tmp_path / "phase6_test.db"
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
        llm_provider="mock",
        roadmap_rate_limit_per_minute=2,
    )
    app = create_app(settings=settings)

    def _override_get_db() -> Generator[Session, None, None]:
        with session_local() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    engine.dispose()


def _auth_header(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Test Learner", "password": "Password123!"},
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_roadmap_generate_track_ownership_and_rate_limit(roadmap_client: TestClient) -> None:
    """Full roadmap flow: auth, generate, persist, step completion, owner isolation, and 429 limit."""
    assert roadmap_client.get("/api/v1/roadmap").status_code == 401
    assert roadmap_client.post(
        "/api/v1/roadmap/generate",
        json={"career_id": "data-scientist"},
    ).status_code == 401

    headers_a = _auth_header(roadmap_client, "learner_a@example.edu")
    headers_b = _auth_header(roadmap_client, "learner_b@example.edu")

    roadmap_client.put(
        "/api/v1/profile",
        headers=headers_a,
        json={"skills": [{"name": "Python", "level": 3}], "hours_per_week": 8},
    )

    gen = roadmap_client.post(
        "/api/v1/roadmap/generate",
        headers=headers_a,
        json={
            "career_id": "data-scientist",
            "student_level": "Intermediate",
            "weekly_hours": 10,
            "target_duration_months": 2,
        },
    )
    assert gen.status_code == 201, gen.text
    roadmap = gen.json()
    assert roadmap["is_ai_generated"] is True
    assert "AI-generated" in roadmap["ai_label"]
    assert roadmap["total_steps"] >= 2
    assert roadmap["progress_pct"] == 0.0

    # Saved roadmap appears in GET /api/v1/roadmap
    listed = roadmap_client.get("/api/v1/roadmap", headers=headers_a)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    # User B cannot toggle User A's step
    first_step_id = roadmap["steps"][0]["id"]
    forbidden = roadmap_client.patch(
        f"/api/v1/roadmap/steps/{first_step_id}",
        headers=headers_b,
        json={"is_completed": True},
    )
    assert forbidden.status_code == 404

    # Toggle all steps complete -> parent roadmap becomes completed (100%)
    last_body: dict[str, object] = {}
    for step in roadmap["steps"]:
        toggle = roadmap_client.patch(
            f"/api/v1/roadmap/steps/{step['id']}",
            headers=headers_a,
            json={"is_completed": True},
        )
        assert toggle.status_code == 200
        last_body = toggle.json()
    assert last_body["progress_pct"] == 100.0
    assert last_body["roadmap_status"] == "completed"

    # Uncheck first step -> status reverts to active
    uncheck = roadmap_client.patch(
        f"/api/v1/roadmap/steps/{first_step_id}",
        headers=headers_a,
        json={"is_completed": False},
    )
    assert uncheck.status_code == 200
    assert uncheck.json()["roadmap_status"] == "active"

    # Second generate within 1 minute succeeds (limit=2); third returns 429
    second_gen = roadmap_client.post(
        "/api/v1/roadmap/generate",
        headers=headers_a,
        json={"career_id": "backend-developer", "target_duration_months": 2},
    )
    assert second_gen.status_code == 201

    third_gen = roadmap_client.post(
        "/api/v1/roadmap/generate",
        headers=headers_a,
        json={"career_id": "cloud-engineer", "target_duration_months": 2},
    )
    assert third_gen.status_code == 429
    assert third_gen.json()["error"]["code"] == "RATE_LIMITED"
