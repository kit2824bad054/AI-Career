"""Service orchestrating skill-gap roadmap generation, persistence, and progress tracking."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.exceptions import AppException
from app.models import Career, Roadmap, RoadmapStep, Skill, User
from app.schemas.roadmap import (
    AI_GENERATED_LABEL,
    RoadmapGenerateRequest,
    RoadmapResource,
    RoadmapResponse,
    RoadmapStepResponse,
    RoadmapStepToggleResponse,
)
from app.services.llm_service import LLMService
from app.services.profile_service import ProfileService
from app.services.skill_gap_service import SkillGapService


class RoadmapService:
    """Generates, persists, retrieves, and updates personalized learning roadmaps."""

    def __init__(
        self,
        db: Session,
        settings: Settings,
        llm_service: LLMService | None = None,
    ) -> None:
        self._db = db
        self._settings = settings
        self._llm = llm_service or LLMService(settings)

    @staticmethod
    def _serialize_step(step: RoadmapStep) -> RoadmapStepResponse:
        resources = [RoadmapResource.model_validate(item) for item in (step.resources or [])]
        resources.sort(key=lambda r: (0 if r.is_free else 1, r.title.lower()))
        return RoadmapStepResponse(
            id=step.id,
            roadmap_id=step.roadmap_id,
            skill_id=step.skill_id,
            step_order=step.step_order,
            month_number=step.month_number,
            week_number=step.week_number,
            phase=step.phase,
            title=step.title,
            description=step.description,
            why_it_matters=step.why_it_matters,
            mini_project=step.mini_project,
            estimated_hours=step.estimated_hours,
            resources=resources,
            is_completed=step.is_completed,
            completed_at=step.completed_at,
        )

    @classmethod
    def _serialize_roadmap(cls, roadmap: Roadmap, *, cache_hit: bool = False) -> RoadmapResponse:
        sorted_steps = sorted(roadmap.steps, key=lambda s: s.step_order)
        total_steps = len(sorted_steps)
        completed_steps = sum(1 for s in sorted_steps if s.is_completed)
        progress_pct = round((100.0 * completed_steps / total_steps), 1) if total_steps > 0 else 0.0
        return RoadmapResponse(
            id=roadmap.id,
            career_id=roadmap.career_id,
            career_slug=roadmap.career.slug,
            career_title=roadmap.career.title,
            domain=roadmap.career.domain,
            title=roadmap.title,
            summary=roadmap.summary,
            total_weeks=roadmap.total_weeks,
            status=roadmap.status,
            is_ai_generated=roadmap.is_ai_generated,
            ai_label=AI_GENERATED_LABEL,
            provider=roadmap.provider,
            model_name=roadmap.model_name,
            fallback_used=roadmap.fallback_used,
            cache_hit=cache_hit,
            completed_steps=completed_steps,
            total_steps=total_steps,
            progress_pct=progress_pct,
            created_at=roadmap.created_at,
            updated_at=roadmap.updated_at,
            steps=[cls._serialize_step(step) for step in sorted_steps],
        )

    def generate(self, user: User, payload: RoadmapGenerateRequest) -> RoadmapResponse:
        """Compute skill gap, call LLMService, archive prior active plan for career, and persist."""
        profile = ProfileService(self._db).get_or_create_profile(user)
        gap = SkillGapService(self._db).analyze(str(payload.career_id), list(profile.skills or []))
        weekly_hours = payload.weekly_hours or profile.hours_per_week or 10

        llm_result = self._llm.generate_roadmap_plan(
            career_title=gap.career_title,
            domain=gap.domain,
            priority_skills=gap.priority_order,
            student_level=payload.student_level,
            weekly_hours=weekly_hours,
            target_duration_months=payload.target_duration_months,
        )

        # Archive any prior active roadmap for the same user + career.
        prior_active = list(
            self._db.scalars(
                select(Roadmap).where(
                    Roadmap.user_id == user.id,
                    Roadmap.career_id == gap.career_id,
                    Roadmap.status == "active",
                )
            ).all()
        )
        for old in prior_active:
            old.status = "archived"

        skill_id_by_slug = {
            skill.slug: skill.id for skill in self._db.scalars(select(Skill)).all()
        }

        plan = llm_result.plan
        roadmap = Roadmap(
            user_id=user.id,
            career_id=gap.career_id,
            title=plan.title,
            summary=plan.summary,
            total_weeks=payload.target_duration_months * 4,
            status="active",
            is_ai_generated=True,
            provider=llm_result.provider,
            model_name=llm_result.model_name,
            fallback_used=llm_result.fallback_used,
        )
        self._db.add(roadmap)
        self._db.flush()

        for idx, step_draft in enumerate(plan.steps, start=1):
            skill_id = skill_id_by_slug.get(step_draft.skill_slug) if step_draft.skill_slug else None
            self._db.add(
                RoadmapStep(
                    roadmap_id=roadmap.id,
                    skill_id=skill_id,
                    step_order=idx,
                    month_number=min(step_draft.month_number, payload.target_duration_months),
                    week_number=step_draft.week_number,
                    phase=step_draft.phase,
                    title=step_draft.topic,
                    description=step_draft.description or step_draft.why_it_matters,
                    why_it_matters=step_draft.why_it_matters,
                    mini_project=step_draft.mini_project,
                    estimated_hours=step_draft.estimated_hours,
                    resources=[res.model_dump() for res in step_draft.resources],
                    is_completed=False,
                )
            )

        self._db.commit()

        loaded = self._db.scalar(
            select(Roadmap)
            .options(selectinload(Roadmap.career), selectinload(Roadmap.steps))
            .where(Roadmap.id == roadmap.id)
        )
        assert loaded is not None
        return self._serialize_roadmap(loaded, cache_hit=llm_result.cache_hit)

    def list_roadmaps(self, user: User, *, career_slug: str | None = None) -> list[RoadmapResponse]:
        """Return non-archived roadmaps for the authenticated user, newest first."""
        stmt = (
            select(Roadmap)
            .options(selectinload(Roadmap.career), selectinload(Roadmap.steps))
            .where(Roadmap.user_id == user.id, Roadmap.status != "archived")
            .order_by(Roadmap.created_at.desc(), Roadmap.id.desc())
        )
        if career_slug:
            stmt = stmt.join(Career, Roadmap.career_id == Career.id).where(
                Career.slug == career_slug.strip().lower()
            )
        roadmaps = list(self._db.scalars(stmt).all())
        return [self._serialize_roadmap(item) for item in roadmaps]

    def toggle_step(self, user: User, step_id: int, is_completed: bool) -> RoadmapStepToggleResponse:
        """Mark a user-owned roadmap step complete/incomplete and refresh parent status."""
        step = self._db.scalar(
            select(RoadmapStep)
            .join(Roadmap, RoadmapStep.roadmap_id == Roadmap.id)
            .options(selectinload(RoadmapStep.roadmap).selectinload(Roadmap.steps))
            .where(RoadmapStep.id == step_id, Roadmap.user_id == user.id)
        )
        if step is None:
            raise AppException(
                f"Roadmap step '{step_id}' was not found.",
                code="ROADMAP_STEP_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        step.is_completed = is_completed
        step.completed_at = datetime.now(timezone.utc) if is_completed else None

        roadmap = step.roadmap
        total_steps = len(roadmap.steps)
        completed_steps = sum(1 for item in roadmap.steps if item.is_completed)
        if total_steps > 0 and completed_steps == total_steps:
            roadmap.status = "completed"
        elif roadmap.status == "completed":
            roadmap.status = "active"

        self._db.commit()
        self._db.refresh(step)
        self._db.refresh(roadmap)

        progress_pct = round((100.0 * completed_steps / total_steps), 1) if total_steps > 0 else 0.0
        return RoadmapStepToggleResponse(
            step=self._serialize_step(step),
            roadmap_id=roadmap.id,
            roadmap_status=roadmap.status,
            completed_steps=completed_steps,
            total_steps=total_steps,
            progress_pct=progress_pct,
        )
