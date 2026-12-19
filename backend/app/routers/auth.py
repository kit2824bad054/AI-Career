"""Authentication endpoints: register, login, and current user lookup."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.dependencies import get_app_settings, get_current_user
from app.models import User
from app.schemas.auth import AuthTokenResponse, UserLoginRequest, UserRegisterRequest
from app.schemas.profile import UserWithProfileResponse
from app.services.auth_service import AuthService
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AuthTokenResponse:
    """Create a student account, initialize an empty profile, and return a JWT token."""
    return AuthService(db, settings).register(payload)


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    summary="Authenticate and obtain a JWT token",
)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AuthTokenResponse:
    """Verify email/password credentials and return a signed JWT access token."""
    return AuthService(db, settings).login(payload)


@router.get(
    "/me",
    response_model=UserWithProfileResponse,
    summary="Get the authenticated user and profile",
)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserWithProfileResponse:
    """Return the currently authenticated user alongside their StudentProfile."""
    return ProfileService(db).get_user_with_profile(current_user)
