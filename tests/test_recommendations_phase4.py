"""Tests for Phase 4: 4-factor explainable recommendation engine and embedding caching."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.database import Base, create_db_engine, get_db
from app.main import create_app
from app.scripts.seed import seed_database
from app.services.embedding_cache import EmbeddingCache

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


class _CountingFakeModel:
    """Deterministic fake encoder tracking how many texts were actually embedded."""

    def __init__(self) -> None:
        self.encoded_texts: list[str] = []

    def encode(self, texts: list[str], normalize_embeddings: bool = True) -> np.ndarray:
        self.encoded_texts.extend(texts)
        rows = []
        for text in texts:
            vec = np.array([float(len(text) % 13 + 1), float(text.count("a") + 1), 1.0], dtype=np.float32)
            if normalize_embeddings:
                vec = vec / np.linalg.norm(vec)
            rows.append(vec)
        return np.vstack(rows)


@pytest.fixture()
def rec_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase4_test.db"
    cache_dir = tmp_path / "emb_cache"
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
        embedding_cache_dir=str(cache_dir),
    )
    app = create_app(settings=settings)

    def _override_get_db() -> Generator[Session, None, None]:
        with session_local() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    engine.dispose()


def test_recommendation_weights_must_sum_to_one() -> None:
    """Settings rejects recommendation weight configurations that do not sum to 1.0."""
    valid = Settings(
        rec_weight_skills=0.50,
        rec_weight_interests=0.25,
        rec_weight_academics=0.15,
        rec_weight_goals=0.10,
    )
    assert valid.rec_weight_skills == 0.50

    with pytest.raises(ValidationError):
        Settings(
            rec_weight_skills=0.60,
            rec_weight_interests=0.30,
            rec_weight_academics=0.20,
            rec_weight_goals=0.10,
        )


def test_dense_embedding_disk_and_memory_cache(tmp_path: Path) -> None:
    """EmbeddingCache encodes each text once and serves repeats from memory or disk."""
    settings = Settings(embedding_cache_dir=str(tmp_path / "cache"))
    cache1 = EmbeddingCache(settings)
    fake_model = _CountingFakeModel()

    texts = ["Python machine learning", "Figma wireframing UX"]
    vecs_first, hits_first = cache1.encode_texts(texts, model=fake_model, model_key="fake-v1")
    assert hits_first == 0
    assert len(fake_model.encoded_texts) == 2
    assert vecs_first.shape == (2, 3)

    # Repeat on same instance hits memory cache
    _, hits_mem = cache1.encode_texts(texts, model=fake_model, model_key="fake-v1")
    assert hits_mem == 2
    assert len(fake_model.encoded_texts) == 2

    # Fresh cache instance hits disk .npy cache
    cache2 = EmbeddingCache(settings)
    vecs_disk, hits_disk = cache2.encode_texts(texts, model=fake_model, model_key="fake-v1")
    assert hits_disk == 2
    assert len(fake_model.encoded_texts) == 2
    assert np.allclose(vecs_first, vecs_disk)


def test_get_recommendations_top5_explainability_and_caching(rec_client: TestClient) -> None:
    """GET /api/v1/recommendations returns Top 5 with full explainability and hits cache on repeat."""
    reg = rec_client.post(
        "/api/v1/auth/register",
        json={"email": "ml_student@example.edu", "full_name": "Riya Patel", "password": "Password123!"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    rec_client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "education_level": "Undergraduate (B.Tech / B.E. / B.Sc / BCA)",
            "branch": "Data Science",
            "gpa": 9.1,
            "skills": [
                {"name": "Python", "level": 5},
                {"name": "SQL", "level": 4},
                {"name": "Statistics", "level": 4},
                {"name": "scikit-learn", "level": 4},
                {"name": "Machine Learning", "level": 4},
            ],
            "interests": ["modeling", "statistics", "AI"],
            "preferred_domains": ["Data & Analytics"],
            "career_goals": "Become a Data Scientist building predictive models.",
            "hours_per_week": 12,
        },
    )

    first = rec_client.get("/api/v1/recommendations", headers=headers)
    assert first.status_code == 200, first.text
    first_body = first.json()
    assert len(first_body["recommendations"]) == 5
    assert first_body["weights"] == {
        "skills": 0.5,
        "interests": 0.25,
        "academics": 0.15,
        "goals": 0.1,
    }
    assert first_body["cache_hit"] is False

    top = first_body["recommendations"][0]
    assert top["rank"] == 1
    assert 0.0 <= top["match_score"] <= 100.0
    assert top["why_this"]
    assert len(top["strengths"]) > 0
    assert len(top["matched_skills"]) > 0
    assert len(top["matching_interests"]) > 0
    assert top["salary_max"] >= top["salary_min"]
    assert top["demand_trend"]

    # Second call should serve corpus embeddings from cache
    second = rec_client.get("/api/v1/recommendations", headers=headers)
    assert second.status_code == 200
    assert second.json()["cache_hit"] is True
    assert second.json()["recommendations"][0]["match_score"] == top["match_score"]

    # Skill-gap endpoint returns identical match score for same career
    gap = rec_client.get(
        f"/api/v1/recommendations/skill-gap/{top['career_slug']}",
        headers=headers,
    )
    assert gap.status_code == 200
    assert gap.json()["match_score"] == top["match_score"]


def test_distinct_profiles_produce_distinct_sensible_top5(rec_client: TestClient) -> None:
    """Different student profiles produce clearly different, domain-accurate Top 5 recommendations."""
    profiles = {
        "data": {
            "degree_major": "Data Science",
            "skills": ["Python", "SQL", "Statistics", "Machine Learning", "scikit-learn", "Pandas"],
            "interests": ["modeling", "statistics", "experimentation"],
            "preferred_domains": ["Data & Analytics"],
            "career_goals": "Work as a Data Scientist analyzing datasets.",
        },
        "security": {
            "degree_major": "Cybersecurity",
            "skills": ["Network Security", "SIEM", "Incident Response", "Linux", "OWASP Top 10", "Penetration Testing"],
            "interests": ["security", "defense", "ethical hacking"],
            "preferred_domains": ["Cybersecurity"],
            "career_goals": "Protect cloud and enterprise networks from threats.",
        },
        "design": {
            "degree_major": "Interaction Design",
            "skills": ["Figma", "UI Design", "Wireframing", "Prototyping", "UX Research", "Design Systems"],
            "interests": ["design", "accessibility", "user empathy"],
            "preferred_domains": ["Design & Product"],
            "career_goals": "Design intuitive digital products as a UI/UX Designer.",
        },
        "devops": {
            "degree_major": "Computer Science",
            "skills": ["Docker", "Kubernetes", "CI/CD", "Terraform", "AWS", "Linux", "GitHub Actions"],
            "interests": ["automation", "cloud", "reliability"],
            "preferred_domains": ["Cloud & Infrastructure"],
            "career_goals": "Automate deployments and scalable cloud infrastructure.",
        },
    }

    top_slugs_by_persona: dict[str, set[str]] = {}
    for persona, payload in profiles.items():
        resp = rec_client.post("/api/v1/recommendations", json=payload)
        assert resp.status_code == 200, resp.text
        top_slugs_by_persona[persona] = {
            item["career_slug"] for item in resp.json()["recommendations"][:3]
        }

    assert "data-scientist" in top_slugs_by_persona["data"]
    assert "cybersecurity-analyst" in top_slugs_by_persona["security"]
    assert "ui-ux-designer" in top_slugs_by_persona["design"]
    assert "devops-engineer" in top_slugs_by_persona["devops"]

    # Confirm Top 3 sets are mutually distinct across all 4 personas
    assert top_slugs_by_persona["data"].isdisjoint(top_slugs_by_persona["security"])
    assert top_slugs_by_persona["data"].isdisjoint(top_slugs_by_persona["design"])
    assert top_slugs_by_persona["security"].isdisjoint(top_slugs_by_persona["design"])
    assert top_slugs_by_persona["design"].isdisjoint(top_slugs_by_persona["devops"])
