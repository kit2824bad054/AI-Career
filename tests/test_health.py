"""Tests for the Phase 1 FastAPI skeleton: health, CORS, config, and error handling."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import AppException
from app.main import create_app


def _make_test_client(cors_origins: str = "http://localhost:5173") -> TestClient:
    """Create a TestClient backed by isolated test settings."""
    settings = Settings(
        app_env="test",
        debug=False,
        log_level="WARNING",
        cors_origins=cors_origins,
    )
    app = create_app(settings=settings)
    return TestClient(app, raise_server_exceptions=False)


def test_health_endpoint_returns_ok_payload() -> None:
    """GET /health returns 200 with typed metadata and a request correlation header."""
    client = _make_test_client()
    response = client.get("/health", headers={"X-Request-ID": "req-health-1"})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "req-health-1"

    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "CareerCompass AI"
    assert data["environment"] == "test"
    assert isinstance(data["version"], str)
    assert isinstance(data["timestamp"], str)
    assert data["uptime_seconds"] >= 0.0


def test_cors_allows_configured_frontend_origin() -> None:
    """Preflight and normal requests from the configured frontend origin pass CORS."""
    client = _make_test_client(cors_origins="http://localhost:5173,http://127.0.0.1:5173")
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_not_found_returns_standard_error_envelope() -> None:
    """Unknown routes return the unified JSON error format with request_id."""
    client = _make_test_client()
    response = client.get("/does-not-exist", headers={"X-Request-ID": "req-404"})

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["request_id"] == "req-404"
    assert isinstance(body["error"]["message"], str)


def test_app_exception_and_unexpected_exception_handlers() -> None:
    """Global exception handlers format AppException and unhandled errors uniformly."""
    settings = Settings(app_env="test", debug=False, log_level="CRITICAL")
    app = create_app(settings=settings)

    @app.get("/_test/app-error")
    async def raise_app_error() -> None:
        raise AppException(
            "Invalid career filter supplied.",
            code="INVALID_FILTER",
            status_code=400,
            details={"field": "career_id"},
        )

    @app.get("/_test/boom")
    async def raise_boom() -> None:
        raise RuntimeError("Simulated unexpected crash")

    client = TestClient(app, raise_server_exceptions=False)

    app_err_resp = client.get("/_test/app-error", headers={"X-Request-ID": "req-app"})
    assert app_err_resp.status_code == 400
    assert app_err_resp.json()["error"] == {
        "code": "INVALID_FILTER",
        "message": "Invalid career filter supplied.",
        "details": {"field": "career_id"},
        "request_id": "req-app",
    }

    boom_resp = client.get("/_test/boom", headers={"X-Request-ID": "req-boom"})
    assert boom_resp.status_code == 500
    boom_error = boom_resp.json()["error"]
    assert boom_error["code"] == "INTERNAL_SERVER_ERROR"
    assert boom_error["message"] == "An unexpected internal error occurred."
    assert boom_error["request_id"] == "req-boom"


def test_cors_origins_parses_json_array_and_csv() -> None:
    """Settings.cors_origins_list handles both comma-separated strings and JSON arrays."""
    csv_settings = Settings(cors_origins="http://localhost:5173, http://127.0.0.1:5173 ")
    assert csv_settings.cors_origins_list == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    json_settings = Settings(cors_origins='["http://localhost:5173", "https://example.edu"]')
    assert json_settings.cors_origins_list == [
        "http://localhost:5173",
        "https://example.edu",
    ]
