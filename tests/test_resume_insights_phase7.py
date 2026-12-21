"""Tests for Phase 7: PDF resume analyzer (pdfplumber), auto-fill skills, and market insights."""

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

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _build_minimal_pdf(lines: list[str]) -> bytes:
    """Generate a valid single-page text-based PDF in pure Python for pdfplumber tests."""
    def _escape(text: str) -> str:
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    content_ops = ["BT", "/F1 11 Tf", "50 760 Td", "15 TL"]
    for idx, line in enumerate(lines):
        if idx == 0:
            content_ops.append(f"({_escape(line)}) Tj")
        else:
            content_ops.append(f"T* ({_escape(line)}) Tj")
    content_ops.append("ET")
    stream = "\n".join(content_ops).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n"
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\n"
            b"endobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream\nendobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(pdf)


def _sample_resume_pdf() -> bytes:
    lines = [
        "Ananya Rao",
        "ananya.rao@example.edu | +91 98765 43210 | github.com/ananyarao",
        "Summary",
        "Final-year Data Science student passionate about applied machine learning and analytics.",
        "Education",
        "B.Tech in Artificial Intelligence and Data Science, GPA 8.9/10",
        "Technical Skills",
        "Python, SQL, Pandas, scikit-learn, JS, Docker, Git, Statistics",
        "Experience",
        "Data Analytics Intern - Built automated ETL pipelines and dashboards serving 500+ users.",
        "Optimized SQL queries reducing report latency by 35% across 4 teams.",
        "Projects",
        "Student Retention Predictor - Trained classification models achieving 91% accuracy.",
        "Deployed REST API with Docker and automated testing for rapid iteration.",
    ]
    return _build_minimal_pdf(lines)


@pytest.fixture()
def phase7_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase7_test.db"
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
    )
    app = create_app(settings=settings)

    def _override_get_db() -> Generator[Session, None, None]:
        with session_local() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    engine.dispose()


def _auth_header(client: TestClient, email: str = "resume_user@example.edu") -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Ananya Rao", "password": "Password123!"},
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_resume_analyze_extracts_skills_scores_and_autofills(phase7_client: TestClient) -> None:
    headers = _auth_header(phase7_client)

    # Pre-seed Python at level 5 to verify auto-fill preserves existing higher ratings
    phase7_client.put(
        "/api/v1/profile",
        headers=headers,
        json={"skills": [{"name": "Python", "level": 5}]},
    )

    resp = phase7_client.post(
        "/api/v1/resume/analyze",
        headers=headers,
        data={"target_career": "data-scientist", "auto_fill_skills": "false"},
        files={"file": ("ananya_resume.pdf", _sample_resume_pdf(), "application/pdf")},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert 0.0 <= body["overall_score"] <= 100.0
    assert body["page_count"] == 1
    assert body["word_count"] > 50
    assert body["target_career_slug"] == "data-scientist"
    assert body["is_ai_generated"] is True
    assert "AI-generated" in body["ai_label"]
    assert len(body["improvement_suggestions"]) >= 1
    assert len(body["ats_checks"]) >= 5

    # Core sections detected
    assert "Education" in body["sections_detected"]
    assert "Skills" in body["sections_detected"]
    assert "Experience" in body["sections_detected"]
    assert "Projects" in body["sections_detected"]

    # Normalized skill extraction (including alias "JS" -> "javascript")
    slugs = {item["slug"] for item in body["extracted_skills"]}
    assert {"python", "sql", "pandas", "scikit-learn", "javascript", "docker", "git", "statistics"}.issubset(slugs)
    # Single-letter "c" / "r" should not false-match inside prose
    assert "c" not in slugs
    assert "r" not in slugs

    # Missing keywords present for Data Scientist
    assert len(body["missing_keywords"]) > 0

    # History contains the saved analysis
    hist = phase7_client.get("/api/v1/resume/history", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 1
    assert hist.json()[0]["id"] == body["id"]

    # Apply extracted skills to profile and verify Python stayed level 5
    apply_resp = phase7_client.post(
        f"/api/v1/resume/{body['id']}/apply-skills",
        headers=headers,
    )
    assert apply_resp.status_code == 200
    assert len(apply_resp.json()["added_skills"]) >= 5

    profile = phase7_client.get("/api/v1/profile", headers=headers).json()
    by_slug = {item["slug"]: item["level"] for item in profile["skills"] if item.get("slug")}
    assert by_slug["python"] == 5
    assert "sql" in by_slug
    assert "javascript" in by_slug


def test_resume_analyze_rejects_invalid_files(phase7_client: TestClient) -> None:
    headers = _auth_header(phase7_client, email="invalid_pdf@example.edu")

    assert phase7_client.post(
        "/api/v1/resume/analyze",
        files={"file": ("resume.pdf", _sample_resume_pdf(), "application/pdf")},
    ).status_code == 401

    wrong_ext = phase7_client.post(
        "/api/v1/resume/analyze",
        headers=headers,
        files={"file": ("resume.txt", b"hello world", "text/plain")},
    )
    assert wrong_ext.status_code == 400
    assert wrong_ext.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"

    fake_pdf = phase7_client.post(
        "/api/v1/resume/analyze",
        headers=headers,
        files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
    )
    assert fake_pdf.status_code == 400
    assert fake_pdf.json()["error"]["code"] == "INVALID_PDF"

    empty_pdf = phase7_client.post(
        "/api/v1/resume/analyze",
        headers=headers,
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert empty_pdf.status_code == 400
    assert empty_pdf.json()["error"]["code"] == "EMPTY_FILE"


def test_market_insights_endpoint_by_slug_and_id(phase7_client: TestClient) -> None:
    resp = phase7_client.get("/api/v1/insights/data-scientist")
    assert resp.status_code == 200, resp.text
    data = resp.json()

    assert data["career_slug"] == "data-scientist"
    assert data["demand_level"]
    assert 0.0 <= data["demand_index"] <= 100.0
    assert data["data_source"]
    assert data["last_updated"]

    sal = data["salary_range"]
    assert sal["min"] <= sal["p25"] <= sal["median"] <= sal["p75"] <= sal["max"]
    assert len(data["trending_skills"]) >= 5
    assert len(data["demand_history"]) == 5
    assert len(data["top_industries"]) >= 3

    by_id = phase7_client.get(f"/api/v1/insights/{data['career_id']}")
    assert by_id.status_code == 200
    assert by_id.json()["career_slug"] == "data-scientist"

    missing = phase7_client.get("/api/v1/insights/no-such-career")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "CAREER_NOT_FOUND"
