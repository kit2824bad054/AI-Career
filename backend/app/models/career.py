"""Career catalog, normalized skill taxonomy, and weighted requirement models."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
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
    from app.models.roadmap import Roadmap, RoadmapStep


class Skill(TimestampMixin, Base):
    """Normalized skill taxonomy entry with optional aliases for matching."""

    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    aliases: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    career_links: Mapped[list[CareerSkill]] = relationship(
        back_populates="skill",
        cascade="all, delete-orphan",
    )
    roadmap_steps: Mapped[list[RoadmapStep]] = relationship(back_populates="skill")


class Career(TimestampMixin, Base):
    """Curated career profile containing skills, interests, salary, and demand metadata."""

    __tablename__ = "careers"
    __table_args__ = (
        CheckConstraint("salary_min >= 0", name="salary_min_non_negative"),
        CheckConstraint("salary_max >= salary_min", name="salary_max_gte_min"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    related_interests: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    typical_education: Mapped[str] = mapped_column(String(255), nullable=False)
    salary_min: Mapped[int] = mapped_column(Integer, nullable=False)
    salary_max: Mapped[int] = mapped_column(Integer, nullable=False)
    salary_currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    demand_trend: Mapped[str] = mapped_column(String(40), index=True, nullable=False)

    skill_links: Mapped[list[CareerSkill]] = relationship(
        back_populates="career",
        cascade="all, delete-orphan",
    )
    roadmaps: Mapped[list[Roadmap]] = relationship(
        back_populates="career",
        cascade="all, delete-orphan",
    )


class CareerSkill(Base):
    """Association between a career and a required skill with importance weight."""

    __tablename__ = "career_skills"
    __table_args__ = (
        UniqueConstraint("career_id", "skill_id", name="career_skill_unique"),
        CheckConstraint(
            "importance IN ('Critical', 'Important', 'Nice-to-have')",
            name="valid_skill_importance",
        ),
        CheckConstraint("weight > 0", name="positive_skill_weight"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    career_id: Mapped[int] = mapped_column(
        ForeignKey("careers.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[int] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    importance: Mapped[str] = mapped_column(String(20), nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False)

    career: Mapped[Career] = relationship(back_populates="skill_links")
    skill: Mapped[Skill] = relationship(back_populates="career_links")
