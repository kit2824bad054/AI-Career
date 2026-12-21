"""FastAPI application factory and entrypoint for CareerCompass AI."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging, request_id_ctx
from app.core.rate_limiter import SlidingWindowRateLimiter
from app.routers.auth import router as auth_router
from app.routers.catalog import router as catalog_router
from app.routers.health import router as health_router
from app.routers.insights import router as insights_router
from app.routers.profile import router as profile_router
from app.routers.recommendations import router as recommendations_router
from app.routers.resume import router as resume_router
from app.routers.roadmap import router as roadmap_router
from app.routers.skill_gap import router as skill_gap_router
from app.services.health_service import HealthService

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct and configure a FastAPI application instance."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
        logger.info(
            "Starting %s v%s (env=%s)",
            resolved_settings.app_name,
            resolved_settings.app_version,
            resolved_settings.app_env,
        )
        yield
        logger.info("Shutting down %s", resolved_settings.app_name)

    app = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description=(
            "AI Career Intelligence Platform for students — personalized career "
            "recommendations, explainable skill-gap analysis, and learning roadmaps."
        ),
        debug=resolved_settings.debug,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Shared application state
    app.state.settings = resolved_settings
    app.state.health_service = HealthService(resolved_settings)
    app.state.roadmap_rate_limiter = SlidingWindowRateLimiter(
        max_requests=resolved_settings.roadmap_rate_limit_per_minute,
        window_seconds=60,
    )

    # Request correlation ID and latency logging middleware
    @app.middleware("http")
    async def request_logging_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        incoming_id = request.headers.get("X-Request-ID")
        request_id = incoming_id.strip() if incoming_id else uuid.uuid4().hex
        request.state.request_id = request_id
        token = request_id_ctx.set(request_id)
        started = time.perf_counter()

        try:
            response = await call_next(request)
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            request_id_ctx.reset(token)

        response.headers["X-Request-ID"] = request_id
        logger.info(
            "%s %s -> %d (%.1f ms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    # CORS configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Centralized error handling
    register_exception_handlers(app)

    # Route registration
    app.include_router(health_router)
    api_prefix = resolved_settings.api_v1_prefix.rstrip("/")
    app.include_router(auth_router, prefix=api_prefix)
    app.include_router(profile_router, prefix=api_prefix)
    app.include_router(catalog_router, prefix=api_prefix)
    app.include_router(recommendations_router, prefix=api_prefix)
    app.include_router(skill_gap_router, prefix=api_prefix)
    app.include_router(roadmap_router, prefix=api_prefix)
    app.include_router(resume_router, prefix=api_prefix)
    app.include_router(insights_router, prefix=api_prefix)

    return app


app = create_app()
