"""Authentication service handling registration, login, and JWT issuance."""

from __future__ import annotations

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppException
from app.core.security import create_access_token, hash_password, verify_password
from app.models import StudentProfile, User
from app.schemas.auth import (
    AuthTokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)


class AuthService:
    """Manages account registration, credential verification, and JWT issuance."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self._db = db
        self._settings = settings

    def register(self, payload: UserRegisterRequest) -> AuthTokenResponse:
        """Register a new student account with an initial empty StudentProfile."""
        existing = self._db.scalar(select(User).where(User.email == payload.email))
        if existing is not None:
            raise AppException(
                "An account with this email already exists.",
                code="EMAIL_ALREADY_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            )

        user = User(
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
            role="student",
            is_active=True,
        )
        profile = StudentProfile(user=user, skills=[], interests=[], preferred_domains=[])
        self._db.add_all([user, profile])
        self._db.commit()
        self._db.refresh(user)

        return self._issue_token(user)

    def login(self, payload: UserLoginRequest) -> AuthTokenResponse:
        """Authenticate an existing user by email and password."""
        user = self._db.scalar(select(User).where(User.email == payload.email))
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise AppException(
                "Invalid email or password.",
                code="INVALID_CREDENTIALS",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            raise AppException(
                "This account is inactive.",
                code="ACCOUNT_INACTIVE",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        return self._issue_token(user)

    def _issue_token(self, user: User) -> AuthTokenResponse:
        token, expires_in = create_access_token(
            subject=str(user.id),
            email=user.email,
            role=user.role,
            settings=self._settings,
        )
        return AuthTokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=expires_in,
            user=UserResponse.model_validate(user),
        )
