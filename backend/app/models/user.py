"""User account and student profile ORM models."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.analysis import ChatMessage, ResumeAnalysis
    from app.models.roadmap import Roadmap


class User(TimestampMixin, Base):
    """Registered platform user account."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('student', 'admin')", name="valid_user_role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="student", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    profile: Mapped[StudentProfile | None] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    roadmaps: Mapped[list[Roadmap]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    resume_analyses: Mapped[list[ResumeAnalysis]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    chat_messages: Mapped[list[ChatMessage]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class StudentProfile(TimestampMixin, Base):
    """Student academic, skill, and interest profile used for career ranking.

    Fairness policy: demographic attributes (gender, religion, caste, location)
    are intentionally excluded from this table and all ranking pipelines.
    """

    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint("gpa IS NULL OR (gpa >= 0.0 AND gpa <= 10.0)", name="valid_gpa_range"),
        CheckConstraint(
            "marks_percentage IS NULL OR (marks_percentage >= 0.0 AND marks_percentage <= 100.0)",
            name="valid_marks_percentage",
        ),
        CheckConstraint(
            "hours_per_week IS NULL OR (hours_per_week >= 1 AND hours_per_week <= 80)",
            name="valid_hours_per_week",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    education_level: Mapped[str | None] = mapped_column(String(80), nullable=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    degree_major: Mapped[str | None] = mapped_column(String(120), nullable=True)
    graduation_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    marks_percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    experience_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    skills: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    projects: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    interests: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    work_style: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_domains: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    career_goals: Mapped[str | None] = mapped_column(Text, nullable=True)
    hours_per_week: Mapped[int | None] = mapped_column(Integer, nullable=True)

    user: Mapped[User] = relationship(back_populates="profile")
