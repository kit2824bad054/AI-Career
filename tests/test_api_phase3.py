"""Integration tests for Phase 3 APIs: Auth (bcrypt/JWT), Profile, Account Deletion, Catalog, and Recommendations."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.database import Base, create_db_engine, get_db
from app.core.security import hash_password, verify_password
from app.main import create_app
from app.scripts.seed import seed_database

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture()
def api_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    """Provide a TestClient bound to an isolated, freshly seeded SQLite database."""
    db_file = tmp_path / "phase3_test.db"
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


def _register_and_header(client: TestClient, email: str = "aarav@example.edu") -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Aarav Mehta",
            "password": "StrongPassword123!",
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_bcrypt_hashing_roundtrip() -> None:
    """Passwords are stored as salted bcrypt digests and verified correctly."""
    digest = hash_password("MySecurePass!99")
    assert digest.startswith("$2")
    assert verify_password("MySecurePass!99", digest) is True
    assert verify_password("WrongPass!99", digest) is False


def test_auth_register_login_and_me(api_client: TestClient) -> None:
    """Register creates account + profile, prevents duplicates, validates login, and protects /me."""
    unauth = api_client.get("/api/v1/auth/me")
    assert unauth.status_code == 401
    assert unauth.json()["error"]["code"] == "UNAUTHORIZED"

    headers = _register_and_header(api_client)

    dup = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "AARAV@example.edu",
            "full_name": "Duplicate User",
            "password": "AnotherPassword123!",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"

    bad_login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "aarav@example.edu", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["error"]["code"] == "INVALID_CREDENTIALS"

    good_login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "aarav@example.edu", "password": "StrongPassword123!"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["token_type"] == "bearer"

    me = api_client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "aarav@example.edu"
    assert body["profile"] is not None
    assert body["profile"]["skills"] == []


def test_profile_rated_skills_projects_and_fairness(api_client: TestClient) -> None:
    """Profile updates store rated skills (1-5), projects, work style, and block demographics."""
    headers = _register_and_header(api_client, email="meera@example.edu")

    # Reject forbidden demographic fields
    rejected = api_client.put(
        "/api/v1/profile",
        headers=headers,
        json={"skills": [], "gender": "female", "location": "Chennai"},
    )
    assert rejected.status_code == 422
    assert rejected.json()["error"]["code"] == "VALIDATION_ERROR"

    # Reject out-of-range skill rating (> 5)
    bad_rating = api_client.put(
        "/api/v1/profile",
        headers=headers,
        json={"skills": [{"name": "Python", "level": 6}]},
    )
    assert bad_rating.status_code == 422

    updated = api_client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "education_level": "Undergraduate (B.Tech / B.E. / B.Sc / BCA)",
            "branch": "AI & Data Science",
            "graduation_year": 2027,
            "gpa": 8.9,
            "marks_percentage": 89.0,
            "skills": [
                {"name": "JS", "level": 4},
                {"name": "py", "level": 5},
                {"name": "k8s", "level": 2},
                {"name": "sklearn", "level": 4},
                {"name": "Custom Lab Tool", "level": 3},
            ],
            "projects": [
                {
                    "title": "CareerCompass Prototype",
                    "description": "Built a student skill matcher API.",
                    "tech_stack": ["Python", "FastAPI", "React"],
                    "url": "https://github.com/example/careercompass",
                }
            ],
            "interests": ["AI", "analytics"],
            "work_style": ["Analytical & data-driven", "Hands-on building"],
            "preferred_domains": ["AI & Machine Learning"],
            "career_goals": "Build reliable ML systems in production.",
            "hours_per_week": 12,
        },
    )
    assert updated.status_code == 200, updated.text
    profile = updated.json()
    assert profile["branch"] == "AI & Data Science"
    assert profile["marks_percentage"] == 89.0
    assert profile["work_style"] == ["Analytical & data-driven", "Hands-on building"]
    assert len(profile["projects"]) == 1

    by_name = {item["name"]: item for item in profile["skills"]}
    assert by_name["JavaScript"]["slug"] == "javascript"
    assert by_name["JavaScript"]["level"] == 4
    assert by_name["Python"]["level"] == 5
    assert by_name["Kubernetes"]["slug"] == "kubernetes"
    assert by_name["scikit-learn"]["slug"] == "scikit-learn"
    assert by_name["Custom Lab Tool"]["slug"] is None

    # Verify GET /profile returns persisted data
    fetched = api_client.get("/api/v1/profile", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["branch"] == "AI & Data Science"


def test_delete_account_removes_user_and_cascades(api_client: TestClient) -> None:
    """DELETE /api/v1/account permanently removes the user and invalidates existing tokens."""
    headers = _register_and_header(api_client, email="delete_me@example.edu")
    api_client.put(
        "/api/v1/profile",
        headers=headers,
        json={"branch": "Computer Science", "skills": [{"name": "Python", "level": 4}]},
    )

    deleted = api_client.delete("/api/v1/account", headers=headers)
    assert deleted.status_code == 200
    assert "deleted" in deleted.json()["message"].lower()

    after_me = api_client.get("/api/v1/auth/me", headers=headers)
    assert after_me.status_code == 401

    login_after = api_client.post(
        "/api/v1/auth/login",
        json={"email": "delete_me@example.edu", "password": "StrongPassword123!"},
    )
    assert login_after.status_code == 401


def test_catalog_skills_and_careers_endpoints(api_client: TestClient) -> None:
    """Catalog supports skill search, alias normalization, career filtering, and detail view."""
    all_skills = api_client.get("/api/v1/skills")
    assert all_skills.status_code == 200
    assert len(all_skills.json()) >= 150

    k8s_search = api_client.get("/api/v1/skills", params={"q": "k8s"})
    assert k8s_search.status_code == 200
    assert any(item["slug"] == "kubernetes" for item in k8s_search.json())

    norm = api_client.get(
        "/api/v1/skills/normalize",
        params=[("skills", "JS"), ("skills", "postgres"), ("skills", "unknown-xyz")],
    )
    assert norm.status_code == 200
    assert norm.json()["normalized_slugs"] == ["javascript", "postgresql"]
    assert norm.json()["unmatched_inputs"] == ["unknown-xyz"]

    careers = api_client.get("/api/v1/careers", params={"domain": "Cybersecurity"})
    assert careers.status_code == 200
    assert "cybersecurity-analyst" in {item["slug"] for item in careers.json()}

    detail = api_client.get("/api/v1/careers/data-scientist")
    assert detail.status_code == 200
    assert detail.json()["required_skills"][0]["importance"] == "Critical"

    missing = api_client.get("/api/v1/careers/non-existent-role")
    assert missing.status_code == 404


def test_recommendations_and_skill_gap_with_rated_skills(api_client: TestClient) -> None:
    """Recommender consumes rated skill objects from saved profile cleanly."""
    headers = _register_and_header(api_client, email="ds_student@example.edu")
    api_client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "branch": "Data Science",
            "skills": [
                {"name": "py", "level": 5},
                {"name": "SQL", "level": 4},
                {"name": "stats", "level": 4},
                {"name": "sklearn", "level": 4},
                {"name": "pandas", "level": 4},
                {"name": "ml", "level": 4},
            ],
            "interests": ["modeling", "statistics", "AI"],
            "preferred_domains": ["Data & Analytics"],
            "career_goals": "Become a Data Scientist solving analytical problems.",
        },
    )

    recs_resp = api_client.get("/api/v1/recommendations/me", headers=headers, params={"top_k": 5})
    assert recs_resp.status_code == 200, recs_resp.text
    recs_body = recs_resp.json()
    top_slugs = [item["career_slug"] for item in recs_body["recommendations"][:3]]
    assert "data-scientist" in top_slugs

    ds_rec = next(item for item in recs_body["recommendations"] if item["career_slug"] == "data-scientist")
    gap_resp = api_client.get("/api/v1/recommendations/skill-gap/data-scientist", headers=headers)
    assert gap_resp.status_code == 200
    assert gap_resp.json()["match_score"] == ds_rec["match_score"]
