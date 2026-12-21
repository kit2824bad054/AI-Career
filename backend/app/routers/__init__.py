"""FastAPI route modules."""

from app.routers.auth import router as auth_router
from app.routers.catalog import router as catalog_router
from app.routers.health import router as health_router
from app.routers.insights import router as insights_router
from app.routers.profile import router as profile_router
from app.routers.recommendations import router as recommendations_router
from app.routers.resume import router as resume_router
from app.routers.roadmap import router as roadmap_router
from app.routers.skill_gap import router as skill_gap_router

__all__ = [
    "auth_router",
    "catalog_router",
    "health_router",
    "insights_router",
    "profile_router",
    "recommendations_router",
    "resume_router",
    "roadmap_router",
    "skill_gap_router",
]
