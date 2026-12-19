"""Pydantic v2 schemas for authentication and user identity endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserRegisterRequest(BaseModel):
    """Request payload for student account registration."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=5, max_length=255, description="Unique email address.")
    full_name: str = Field(..., min_length=2, max_length=160, description="Student display name.")
    password: str = Field(
        ...,
        min_length=8,
        max_length=72,
        description="Password (8 to 72 characters).",
    )

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        local, sep, domain = normalized.partition("@")
        if not sep or not local or "." not in domain or " " in normalized:
            raise ValueError("Must be a valid email address.")
        return normalized

    @field_validator("full_name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 non-space characters.")
        return cleaned


class UserLoginRequest(BaseModel):
    """Request payload for email/password login."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserResponse(BaseModel):
    """Safe public representation of a registered user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class AuthTokenResponse(BaseModel):
    """JWT access token response returned on register and login."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Token lifetime in seconds.")
    user: UserResponse
