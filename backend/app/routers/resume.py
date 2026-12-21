"""Phase 7 PDF resume analysis and skill auto-fill endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.dependencies import get_app_settings, get_current_user
from app.models import User
from app.schemas.resume import (
    ApplyResumeSkillsResponse,
    ResumeAnalysisResponse,
    ResumeHistoryItem,
)
from app.services.resume_service import ResumeService

router = APIRouter(prefix="/resume", tags=["Resume Analyzer"])


@router.post(
    "/analyze",
    response_model=ResumeAnalysisResponse,
    summary="Upload and analyze a PDF resume for ATS score, skills, and improvements",
)
async def analyze_resume(
    file: UploadFile = File(..., description="PDF resume file (max 5 MB)."),
    target_career: str | None = Form(
        default=None,
        description="Optional target career ID or slug for missing keyword analysis.",
    ),
    auto_fill_skills: bool = Form(
        default=False,
        description="When true, automatically merge extracted skills into the student profile.",
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> ResumeAnalysisResponse:
    """Extract PDF text with pdfplumber, score ATS-friendliness, and return actionable feedback."""
    pdf_bytes = await file.read()
    return ResumeService(db, settings).analyze_resume(
        user=current_user,
        filename=file.filename or "resume.pdf",
        pdf_bytes=pdf_bytes,
        target_career=target_career,
        auto_fill_skills=auto_fill_skills,
    )


@router.get(
    "/history",
    response_model=list[ResumeHistoryItem],
    summary="List recent resume analyses for the authenticated student",
)
def list_resume_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> list[ResumeHistoryItem]:
    """Return the user's most recent resume analysis summaries."""
    return ResumeService(db, settings).list_history(current_user)


@router.post(
    "/{analysis_id}/apply-skills",
    response_model=ApplyResumeSkillsResponse,
    summary="Auto-fill profile skills from a saved resume analysis",
)
def apply_resume_skills(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> ApplyResumeSkillsResponse:
    """Merge extracted skills from the analysis into the authenticated student's profile."""
    return ResumeService(db, settings).apply_skills_to_profile(current_user, analysis_id)
