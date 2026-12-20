"""Personalized learning roadmap and milestone step ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.career import Career, Skill
    from app.models.user import User


class Roadmap(TimestampMixin, Base):
    """Personalized learning roadmap generated for a student targeting a career."""

    __tablename__ = "roadmaps"
    __table_args__ = (
        CheckConstraint("total_weeks > 0", name="positive_total_weeks"),
        CheckConstraint(
            "status IN ('draft', 'active', 'completed', 'archived')",
            name="valid_roadmap_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    career_id: Mapped[int] = mapped_column(
        ForeignKey("careers.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    provider: Mapped[str | None] = mapped_column(String(40), nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fallback_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped[User] = relationship(back_populates="roadmaps")
    career: Mapped[Career] = relationship(back_populates="roadmaps")
    steps: Mapped[list[RoadmapStep]] = relationship(
        back_populates="roadmap",
        order_by="RoadmapStep.step_order",
        cascade="all, delete-orphan",
    )


class RoadmapStep(TimestampMixin, Base):
    """Ordered learning milestone belonging to a personalized roadmap."""

    __tablename__ = "roadmap_steps"
    __table_args__ = (
        UniqueConstraint("roadmap_id", "step_order", name="roadmap_step_order_unique"),
        CheckConstraint("step_order >= 1", name="positive_step_order"),
        CheckConstraint("month_number >= 1", name="positive_month_number"),
        CheckConstraint("week_number >= 1", name="positive_week_number"),
        CheckConstraint("estimated_hours > 0", name="positive_estimated_hours"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    roadmap_id: Mapped[int] = mapped_column(
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[int | None] = mapped_column(
        ForeignKey("skills.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    month_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    phase: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    why_it_matters: Mapped[str | None] = mapped_column(Text, nullable=True)
    mini_project: Mapped[str | None] = mapped_column(Text, nullable=True)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_hours: Mapped[float] = mapped_column(Float, nullable=False)
    resources: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    roadmap: Mapped[Roadmap] = relationship(back_populates="steps")
    skill: Mapped[Skill | None] = relationship(back_populates="roadmap_steps")
