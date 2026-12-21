"""Provider-agnostic LLM service with Anthropic Claude default, retries, timeouts, and caching."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import httpx
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.roadmap import (
    GeneratedRoadmapPlan,
    GeneratedStepDraft,
    RoadmapResource,
    StudentLevel,
)
from app.schemas.skill_gap import DetailedSkillGapItem

logger = logging.getLogger(__name__)

_CACHE_LOCK = threading.Lock()
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)

# Curated verified free-first resources by skill slug for grounded plans & fallback.
_SKILL_RESOURCES: dict[str, list[dict[str, Any]]] = {
    "python": [
        {"title": "Official Python Tutorial", "url": "https://docs.python.org/3/tutorial/", "resource_type": "Docs", "is_free": True},
        {"title": "CS50's Introduction to Programming with Python", "url": "https://cs50.harvard.edu/python/", "resource_type": "Course", "is_free": True},
    ],
    "sql": [
        {"title": "SQLBolt Interactive Lessons", "url": "https://sqlbolt.com/", "resource_type": "Interactive", "is_free": True},
        {"title": "PostgreSQL Documentation", "url": "https://www.postgresql.org/docs/current/tutorial.html", "resource_type": "Docs", "is_free": True},
    ],
    "postgresql": [
        {"title": "PostgreSQL Official Tutorial", "url": "https://www.postgresql.org/docs/current/tutorial.html", "resource_type": "Docs", "is_free": True},
        {"title": "Use The Index, Luke", "url": "https://use-the-index-luke.com/", "resource_type": "Guide", "is_free": True},
    ],
    "javascript": [
        {"title": "MDN JavaScript Guide", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "resource_type": "Docs", "is_free": True},
        {"title": "The Modern JavaScript Tutorial", "url": "https://javascript.info/", "resource_type": "Guide", "is_free": True},
    ],
    "typescript": [
        {"title": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/handbook/intro.html", "resource_type": "Docs", "is_free": True},
        {"title": "Total TypeScript Beginners Tutorial", "url": "https://www.totaltypescript.com/tutorials/beginners-typescript", "resource_type": "Tutorial", "is_free": True},
    ],
    "react": [
        {"title": "React Official Quick Start", "url": "https://react.dev/learn", "resource_type": "Docs", "is_free": True},
        {"title": "Full Stack Open (React)", "url": "https://fullstackopen.com/en/", "resource_type": "Course", "is_free": True},
    ],
    "fastapi": [
        {"title": "FastAPI Official User Guide", "url": "https://fastapi.tiangolo.com/tutorial/", "resource_type": "Docs", "is_free": True},
    ],
    "machine-learning": [
        {"title": "Google Machine Learning Crash Course", "url": "https://developers.google.com/machine-learning/crash-course", "resource_type": "Course", "is_free": True},
        {"title": "Hands-On Machine Learning (O'Reilly Book)", "url": "https://www.oreilly.com/library/view/hands-on-machine-learning/9781098125967/", "resource_type": "Book", "is_free": False},
    ],
    "scikit-learn": [
        {"title": "scikit-learn User Guide", "url": "https://scikit-learn.org/stable/user_guide.html", "resource_type": "Docs", "is_free": True},
    ],
    "pytorch": [
        {"title": "PyTorch Official Tutorials", "url": "https://pytorch.org/tutorials/", "resource_type": "Docs", "is_free": True},
    ],
    "statistics": [
        {"title": "Khan Academy Statistics & Probability", "url": "https://www.khanacademy.org/math/statistics-probability", "resource_type": "Course", "is_free": True},
        {"title": "StatQuest with Josh Starmer", "url": "https://statquest.org/", "resource_type": "Videos", "is_free": True},
    ],
    "docker": [
        {"title": "Docker Official Get Started Guide", "url": "https://docs.docker.com/get-started/", "resource_type": "Docs", "is_free": True},
    ],
    "kubernetes": [
        {"title": "Kubernetes Official Basics Tutorial", "url": "https://kubernetes.io/docs/tutorials/kubernetes-basics/", "resource_type": "Docs", "is_free": True},
    ],
    "terraform": [
        {"title": "HashiCorp Terraform Tutorials", "url": "https://developer.hashicorp.com/terraform/tutorials", "resource_type": "Docs", "is_free": True},
    ],
    "aws": [
        {"title": "AWS Skill Builder Free Tier", "url": "https://skillbuilder.aws/", "resource_type": "Course", "is_free": True},
    ],
    "figma": [
        {"title": "Figma Learn Design Basics", "url": "https://help.figma.com/hc/en-us/categories/360002051613", "resource_type": "Docs", "is_free": True},
    ],
    "owasp": [
        {"title": "OWASP Top Ten Project", "url": "https://owasp.org/www-project-top-ten/", "resource_type": "Docs", "is_free": True},
    ],
    "pandas": [
        {"title": "Pandas Getting Started Tutorials", "url": "https://pandas.pydata.org/docs/getting_started/intro_tutorials/index.html", "resource_type": "Docs", "is_free": True},
    ],
    "git": [
        {"title": "Pro Git Book (Free)", "url": "https://git-scm.com/book/en/v2", "resource_type": "Book", "is_free": True},
    ],
    "linux": [
        {"title": "Linux Journey Interactive Guide", "url": "https://linuxjourney.com/", "resource_type": "Interactive", "is_free": True},
    ],
}


@dataclass(frozen=True)
class LLMResult:
    """Validated roadmap output with provider attribution and cache metadata."""

    plan: GeneratedRoadmapPlan
    provider: str
    model_name: str
    cache_hit: bool
    fallback_used: bool


class LLMProviderError(Exception):
    """Raised when an external LLM provider call fails."""


class LLMProvider(ABC):
    """Abstract interface allowing pluggable LLM providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @property
    @abstractmethod
    def model_name(self) -> str: ...

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def complete_json(self, *, system_prompt: str, user_prompt: str, timeout_seconds: int) -> str: ...


class AnthropicClaudeProvider(LLMProvider):
    """Anthropic Claude Messages API client using httpx and env-only credentials."""

    _API_URL = "https://api.anthropic.com/v1/messages"
    _ANTHROPIC_VERSION = "2023-06-01"

    def __init__(self, settings: Settings) -> None:
        self._api_key = (
            settings.anthropic_api_key.get_secret_value().strip()
            if settings.anthropic_api_key is not None
            else ""
        )
        self._model = settings.anthropic_model

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def model_name(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def complete_json(self, *, system_prompt: str, user_prompt: str, timeout_seconds: int) -> str:
        if not self._api_key:
            raise LLMProviderError("ANTHROPIC_API_KEY is not configured.")
        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": self._ANTHROPIC_VERSION,
            "content-type": "application/json",
        }
        body = {
            "model": self._model,
            "max_tokens": 4096,
            "temperature": 0.3,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        try:
            response = httpx.post(
                self._API_URL,
                headers=headers,
                json=body,
                timeout=float(timeout_seconds),
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"Anthropic request failed: {exc}") from exc
        except ValueError as exc:
            raise LLMProviderError(f"Anthropic returned non-JSON payload: {exc}") from exc

        blocks = data.get("content", [])
        text_parts = [
            str(block.get("text", ""))
            for block in blocks
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        combined = "\n".join(text_parts).strip()
        if not combined:
            raise LLMProviderError("Anthropic returned an empty text response.")
        return combined


def extract_json_object(raw_text: str) -> str:
    """Extract JSON content from a raw string, stripping optional markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = _FENCE_RE.search(cleaned)
    if fence_match:
        return fence_match.group(1).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


def _resources_for_skill(skill: DetailedSkillGapItem) -> list[RoadmapResource]:
    curated = _SKILL_RESOURCES.get(skill.slug)
    if curated:
        items = [RoadmapResource(**entry) for entry in curated]
    else:
        query = skill.name.replace(" ", "+")
        items = [
            RoadmapResource(
                title=f"Official / Free {skill.name} Learning Hub",
                url=f"https://developer.mozilla.org/en-US/search?q={query}"
                if "Web" in skill.category
                else f"https://www.google.com/search?q={query}+official+documentation+tutorial",
                resource_type="Docs",
                is_free=True,
            ),
            RoadmapResource(
                title=f"freeCodeCamp — {skill.name} Guides",
                url=f"https://www.freecodecamp.org/news/search/?query={query}",
                resource_type="Guide",
                is_free=True,
            ),
        ]
    return sorted(items, key=lambda r: (0 if r.is_free else 1, r.title.lower()))


def build_fallback_roadmap(
    *,
    career_title: str,
    priority_skills: list[DetailedSkillGapItem],
    student_level: StudentLevel,
    weekly_hours: int,
    target_duration_months: int,
) -> GeneratedRoadmapPlan:
    """Build a realistic, skill-gap-grounded month-by-month roadmap without external LLM calls."""
    total_weeks = target_duration_months * 4
    selected = list(priority_skills)

    # Ensure we always produce a meaningful multi-step plan even when all skills are matched.
    if not selected:
        steps = [
            GeneratedStepDraft(
                month_number=1,
                week_number=1,
                phase="Month 1 · Mastery & Capstone",
                skill_slug=None,
                topic=f"Capstone Architecture & Real-World {career_title} Project",
                why_it_matters=f"You already meet tracked skill targets for {career_title}; a portfolio-grade capstone proves applied readiness.",
                description=f"Design, build, test, and document an end-to-end {career_title} portfolio project with clear metrics.",
                resources=[
                    RoadmapResource(
                        title="GitHub Portfolio & README Guide",
                        url="https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes",
                        resource_type="Guide",
                        is_free=True,
                    )
                ],
                mini_project=f"Ship one deployed {career_title} capstone repository with automated tests, benchmarks, and a concise technical write-up.",
                estimated_hours=float(min(40, weekly_hours * 2)),
            ),
            GeneratedStepDraft(
                month_number=min(target_duration_months, 2),
                week_number=min(total_weeks, 5),
                phase="Portfolio & Interview Prep",
                skill_slug=None,
                topic=f"{career_title} System Trade-offs & Mock Interviews",
                why_it_matters="Explaining design choices clearly differentiates strong candidates during hiring loops.",
                description="Practice case studies, trade-off analyses, and peer code/design reviews.",
                resources=[
                    RoadmapResource(
                        title="Tech Interview Handbook (Free)",
                        url="https://www.techinterviewhandbook.org/",
                        resource_type="Guide",
                        is_free=True,
                    )
                ],
                mini_project="Record two 20-minute walkthroughs of your capstone explaining architecture decisions and lessons learned.",
                estimated_hours=float(min(24, weekly_hours)),
            ),
        ]
        return GeneratedRoadmapPlan(
            title=f"{target_duration_months}-Month {career_title} Mastery Plan",
            summary=f"Tailored for {student_level} level at {weekly_hours} hrs/week to turn your strong foundations into interview-ready impact.",
            steps=steps,
        )

    max_steps = min(len(selected), max(3, target_duration_months * 3))
    chosen = selected[:max_steps]
    hours_per_step_budget = max(
        4.0,
        round((weekly_hours * total_weeks) / max(1, len(chosen)), 1),
    )

    steps: list[GeneratedStepDraft] = []
    for idx, skill in enumerate(chosen):
        month_num = min(target_duration_months, (idx * target_duration_months) // len(chosen) + 1)
        week_num = min(total_weeks, max(1, int((idx * total_weeks) / len(chosen)) + 1))
        if month_num == 1:
            phase = f"Month {month_num} · Foundations"
        elif month_num == target_duration_months:
            phase = f"Month {month_num} · Portfolio & Readiness"
        else:
            phase = f"Month {month_num} · Applied Practice"

        gap_desc = (
            f"Close a +{skill.gap} level gap (current {skill.current_level}/5 → target {skill.required_level}/5)."
            if skill.gap > 0
            else f"Strengthen {skill.name} to production readiness."
        )
        action = "Build core fundamentals in" if skill.current_level == 0 else "Deepen applied mastery of"
        project_prompt = (
            f"Create a focused {career_title}-relevant mini-project applying {skill.name}: "
            f"implement a small working artifact, add concise documentation, and write 3 key takeaways."
        )

        steps.append(
            GeneratedStepDraft(
                month_number=month_num,
                week_number=week_num,
                phase=phase,
                skill_slug=skill.slug,
                topic=f"{action} {skill.name}",
                why_it_matters=(
                    f"{skill.name} is rated {skill.importance} for {career_title}. {gap_desc}"
                ),
                description=(
                    f"Study core concepts, complete hands-on exercises, and apply {skill.name} "
                    f"at a {student_level.lower()} pace ({weekly_hours} hrs/week budget)."
                ),
                resources=_resources_for_skill(skill),
                mini_project=project_prompt,
                estimated_hours=min(60.0, hours_per_step_budget),
            )
        )

    return GeneratedRoadmapPlan(
        title=f"{target_duration_months}-Month {career_title} Roadmap",
        summary=(
            f"Personalized {student_level.lower()}-level roadmap targeting {career_title} at "
            f"{weekly_hours} hrs/week, ordered to close your highest-priority skill gaps first."
        ),
        steps=steps,
    )


def _build_prompts(
    *,
    career_title: str,
    domain: str,
    priority_skills: list[DetailedSkillGapItem],
    student_level: StudentLevel,
    weekly_hours: int,
    target_duration_months: int,
) -> tuple[str, str]:
    system_prompt = (
        "You are an expert career mentor and curriculum architect. "
        "Return ONLY valid JSON matching the requested schema — no prose or markdown outside JSON. "
        "Always list free resources first (is_free: true before is_free: false). "
        "Never include demographic assumptions (gender, religion, caste, or location)."
    )
    skill_summary = [
        {
            "slug": item.slug,
            "name": item.name,
            "importance": item.importance,
            "current_level": item.current_level,
            "required_level": item.required_level,
            "gap": item.gap,
        }
        for item in priority_skills[:12]
    ]
    user_prompt = json.dumps(
        {
            "task": "Generate a practical month-by-month learning roadmap.",
            "target_career": career_title,
            "domain": domain,
            "student_level": student_level,
            "weekly_hours": weekly_hours,
            "target_duration_months": target_duration_months,
            "priority_skill_gaps": skill_summary,
            "required_json_schema": {
                "title": "string",
                "summary": "string",
                "steps": [
                    {
                        "month_number": f"int (1..{target_duration_months})",
                        "week_number": f"int (1..{target_duration_months * 4})",
                        "phase": "string",
                        "skill_slug": "string or null",
                        "topic": "string",
                        "why_it_matters": "string",
                        "description": "string",
                        "resources": [
                            {
                                "title": "string",
                                "url": "https://...",
                                "resource_type": "Docs|Course|Guide|Video|Book",
                                "is_free": True,
                            }
                        ],
                        "mini_project": "string",
                        "estimated_hours": "float > 0",
                    }
                ],
            },
        },
        indent=2,
    )
    return system_prompt, user_prompt


_RESPONSE_CACHE: dict[str, LLMResult] = {}


class LLMService:
    """Orchestrates provider calls, JSON schema validation, retries, caching, and fallback."""

    def __init__(self, settings: Settings, provider: LLMProvider | None = None) -> None:
        self._settings = settings
        self._provider = provider if provider is not None else self._build_default_provider(settings)

    @staticmethod
    def _build_default_provider(settings: Settings) -> LLMProvider:
        # Provider-agnostic hook: Claude is default; additional providers can register here.
        return AnthropicClaudeProvider(settings)

    @staticmethod
    def clear_cache() -> None:
        """Clear cached LLM roadmap responses (used in tests)."""
        with _CACHE_LOCK:
            _RESPONSE_CACHE.clear()

    def _cache_key(
        self,
        *,
        career_title: str,
        priority_skills: list[DetailedSkillGapItem],
        student_level: StudentLevel,
        weekly_hours: int,
        target_duration_months: int,
    ) -> str:
        payload = json.dumps(
            {
                "provider": self._provider.provider_name,
                "model": self._provider.model_name,
                "configured": self._provider.is_configured(),
                "career": career_title,
                "skills": [(s.slug, s.current_level, s.required_level) for s in priority_skills],
                "level": student_level,
                "hours": weekly_hours,
                "months": target_duration_months,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def generate_roadmap_plan(
        self,
        *,
        career_title: str,
        domain: str,
        priority_skills: list[DetailedSkillGapItem],
        student_level: StudentLevel,
        weekly_hours: int,
        target_duration_months: int,
    ) -> LLMResult:
        """Generate a validated roadmap plan with retries, caching, and graceful fallback."""
        key = self._cache_key(
            career_title=career_title,
            priority_skills=priority_skills,
            student_level=student_level,
            weekly_hours=weekly_hours,
            target_duration_months=target_duration_months,
        )
        with _CACHE_LOCK:
            cached = _RESPONSE_CACHE.get(key)
            if cached is not None:
                return LLMResult(
                    plan=cached.plan,
                    provider=cached.provider,
                    model_name=cached.model_name,
                    cache_hit=True,
                    fallback_used=cached.fallback_used,
                )

        result: LLMResult | None = None
        if self._settings.llm_provider != "mock" and self._provider.is_configured():
            system_prompt, user_prompt = _build_prompts(
                career_title=career_title,
                domain=domain,
                priority_skills=priority_skills,
                student_level=student_level,
                weekly_hours=weekly_hours,
                target_duration_months=target_duration_months,
            )
            max_attempts = self._settings.llm_max_retries + 1
            feedback = ""
            for attempt in range(1, max_attempts + 1):
                try:
                    attempt_prompt = (
                        user_prompt
                        if not feedback
                        else f"{user_prompt}\n\nPREVIOUS_ERROR: {feedback}\nFix it and return ONLY valid JSON."
                    )
                    raw = self._provider.complete_json(
                        system_prompt=system_prompt,
                        user_prompt=attempt_prompt,
                        timeout_seconds=self._settings.llm_timeout_seconds,
                    )
                    extracted = extract_json_object(raw)
                    parsed_dict = json.loads(extracted)
                    validated = GeneratedRoadmapPlan.model_validate(parsed_dict)
                    result = LLMResult(
                        plan=validated,
                        provider=self._provider.provider_name,
                        model_name=self._provider.model_name,
                        cache_hit=False,
                        fallback_used=False,
                    )
                    break
                except (LLMProviderError, json.JSONDecodeError, ValidationError) as exc:
                    feedback = str(exc)[:300]
                    logger.warning(
                        "LLM roadmap attempt %d/%d failed (%s): %s",
                        attempt,
                        max_attempts,
                        self._provider.provider_name,
                        feedback,
                    )
                    if attempt < max_attempts:
                        time.sleep(0.05 * attempt)

        if result is None:
            fallback_plan = build_fallback_roadmap(
                career_title=career_title,
                priority_skills=priority_skills,
                student_level=student_level,
                weekly_hours=weekly_hours,
                target_duration_months=target_duration_months,
            )
            result = LLMResult(
                plan=fallback_plan,
                provider="fallback",
                model_name="curated-skill-gap-planner-v1",
                cache_hit=False,
                fallback_used=True,
            )

        with _CACHE_LOCK:
            _RESPONSE_CACHE[key] = result
        return result

    def generate_resume_suggestions(
        self,
        *,
        target_career_title: str | None,
        overall_score: float,
        sections_missing: list[str],
        ats_issues: list[str],
        missing_keywords: list[str],
        has_metrics: bool,
        extracted_skill_count: int,
    ) -> tuple[list[str], str, str, bool]:
        """Generate actionable resume improvement suggestions with retries and fallback.

        Returns `(suggestions, provider, model_name, fallback_used)`.
        """
        cache_payload = json.dumps(
            {
                "kind": "resume_suggestions",
                "provider": self._provider.provider_name,
                "model": self._provider.model_name,
                "configured": self._provider.is_configured(),
                "career": target_career_title,
                "score": round(overall_score, 1),
                "sections_missing": sections_missing,
                "ats_issues": ats_issues,
                "missing_keywords": missing_keywords[:8],
                "has_metrics": has_metrics,
                "skill_count": extracted_skill_count,
            },
            sort_keys=True,
        )
        key = hashlib.sha256(cache_payload.encode("utf-8")).hexdigest()

        with _CACHE_LOCK:
            cached = _SUGGESTION_CACHE.get(key)
            if cached is not None:
                return cached

        if self._settings.llm_provider != "mock" and self._provider.is_configured():
            system_prompt = (
                "You are a concise technical resume reviewer. Return ONLY valid JSON: "
                '{"suggestions": ["actionable bullet 1", "..."]} with 4-6 specific improvements. '
                "Never comment on gender, religion, caste, location, or photos."
            )
            user_prompt = json.dumps(
                {
                    "target_career": target_career_title or "General software/data roles",
                    "current_score": round(overall_score, 1),
                    "sections_missing": sections_missing,
                    "ats_issues": ats_issues,
                    "missing_keywords": missing_keywords[:8],
                    "has_quantified_metrics": has_metrics,
                    "extracted_skill_count": extracted_skill_count,
                },
                indent=2,
            )
            max_attempts = self._settings.llm_max_retries + 1
            for attempt in range(1, max_attempts + 1):
                try:
                    raw = self._provider.complete_json(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        timeout_seconds=self._settings.llm_timeout_seconds,
                    )
                    parsed = json.loads(extract_json_object(raw))
                    raw_items = parsed.get("suggestions", [])
                    cleaned = [
                        item.strip()
                        for item in raw_items
                        if isinstance(item, str) and len(item.strip()) >= 10
                    ][:6]
                    if cleaned:
                        out = (cleaned, self._provider.provider_name, self._provider.model_name, False)
                        with _CACHE_LOCK:
                            _SUGGESTION_CACHE[key] = out
                        return out
                except (LLMProviderError, json.JSONDecodeError, ValueError) as exc:
                    logger.warning(
                        "LLM resume suggestion attempt %d/%d failed: %s",
                        attempt,
                        max_attempts,
                        exc,
                    )
                    if attempt < max_attempts:
                        time.sleep(0.05 * attempt)

        # Deterministic, specific fallback suggestions grounded in real audit findings.
        suggestions: list[str] = []
        if sections_missing:
            suggestions.append(
                f"Add clearly labeled section heading(s) for {', '.join(sections_missing[:3])} so ATS parsers index your background reliably."
            )
        if missing_keywords:
            role_label = target_career_title or "your target role"
            suggestions.append(
                f"Incorporate missing {role_label} keywords where you have real experience: {', '.join(missing_keywords[:5])}."
            )
        if not has_metrics:
            suggestions.append(
                "Quantify at least 3 bullet points with concrete metrics (e.g., latency reduced by 30%, accuracy improved to 92%, users served)."
            )
        for issue in ats_issues[:2]:
            suggestions.append(f"Address ATS formatting check: {issue}")
        if extracted_skill_count < 6:
            suggestions.append(
                "Expand your Technical Skills section by grouping languages, frameworks, data tools, and cloud/DevOps skills for quick scanning."
            )
        suggestions.append(
            "Start project and experience bullets with strong action verbs (Built, Designed, Deployed, Automated, Analyzed) and link live demos or GitHub repos."
        )
        out = (suggestions[:6], "fallback", "curated-resume-reviewer-v1", True)
        with _CACHE_LOCK:
            _SUGGESTION_CACHE[key] = out
        return out


_SUGGESTION_CACHE: dict[str, tuple[list[str], str, str, bool]] = {}
