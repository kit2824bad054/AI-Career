"""Pydantic v2 request and response schemas."""

from app.schemas.auth import (
    AuthTokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.schemas.catalog import (
    CareerDetailResponse,
    CareerSkillRequirementResponse,
    CareerSummaryResponse,
    SkillNormalizeResponse,
    SkillResponse,
)
from app.schemas.error import ErrorDetail, ErrorResponse
from app.schemas.health import HealthResponse
from app.schemas.profile import (
    AccountDeleteResponse,
    RatedSkillItem,
    StudentProfileResponse,
    StudentProfileUpdate,
    StudentProjectItem,
    UserWithProfileResponse,
)
from app.schemas.recommendation import (
    CareerRecommendationItem,
    RecommendationListResponse,
    RecommendationProfileInput,
    ScoreBreakdown,
    SkillGapAnalysisResponse,
    SkillMatchItem,
)
from app.schemas.skill_gap import DetailedSkillGapItem, DetailedSkillGapResponse

__all__ = [
    "AccountDeleteResponse",
    "AuthTokenResponse",
    "CareerDetailResponse",
    "CareerRecommendationItem",
    "CareerSkillRequirementResponse",
    "CareerSummaryResponse",
    "DetailedSkillGapItem",
    "DetailedSkillGapResponse",
    "ErrorDetail",
    "ErrorResponse",
    "HealthResponse",
    "RatedSkillItem",
    "RecommendationListResponse",
    "RecommendationProfileInput",
    "ScoreBreakdown",
    "SkillGapAnalysisResponse",
    "SkillMatchItem",
    "SkillNormalizeResponse",
    "SkillResponse",
    "StudentProfileResponse",
    "StudentProfileUpdate",
    "StudentProjectItem",
    "UserLoginRequest",
    "UserRegisterRequest",
    "UserResponse",
    "UserWithProfileResponse",
]
