"""Service providing runtime health diagnostics."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from app.core.config import Settings
from app.schemas.health import HealthResponse


class HealthService:
    """Computes API liveness and metadata snapshots."""

    def __init__(self, settings: Settings, start_monotonic: float | None = None) -> None:
        self._settings = settings
        self._start_monotonic = (
            start_monotonic if start_monotonic is not None else time.monotonic()
        )

    def get_status(self) -> HealthResponse:
        """Build a current HealthResponse snapshot."""
        uptime = max(0.0, round(time.monotonic() - self._start_monotonic, 2))
        return HealthResponse(
            status="ok",
            service=self._settings.app_name,
            version=self._settings.app_version,
            environment=self._settings.app_env,
            timestamp=datetime.now(timezone.utc),
            uptime_seconds=uptime,
        )
