"""Student profile and account management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User
from app.schemas.profile import (
    AccountDeleteResponse,
    StudentProfileResponse,
    StudentProfileUpdate,
)
from app.services.profile_service import ProfileService

router = APIRouter(tags=["Student Profile"])


@router.get(
    "/profile",
    response_model=StudentProfileResponse,
    summary="Get the current student's profile",
)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProfileResponse:
    """Fetch the authenticated student's merit and interest profile."""
    return ProfileService(db).get_profile_response(current_user)


@router.put(
    "/profile",
    response_model=StudentProfileResponse,
    summary="Update the current student's profile",
)
def update_profile(
    payload: StudentProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProfileResponse:
    """Save profile updates and normalize recognized skills via taxonomy aliases."""
    return ProfileService(db).update_profile(current_user, payload)


@router.delete(
    "/account",
    response_model=AccountDeleteResponse,
    summary="Delete the current user account and all associated data",
)
def delete_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccountDeleteResponse:
    """Permanently delete the authenticated user and cascade-delete all owned records."""
    return ProfileService(db).delete_account(current_user)
