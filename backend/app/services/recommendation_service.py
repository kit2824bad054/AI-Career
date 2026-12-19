"""Explainable 4-factor embedding-based career recommendation and skill-gap engine.

Final score formula (configurable via Settings; default sums to 1.0):
    score = skills (50%) + interests (25%) + academics (15%) + goals (10%)

Embeddings are computed once via EmbeddingCache (sentence-transformers
`all-MiniLM-L6-v2` when installed, with cached scikit-learn TF-IDF cosine
similarity fallback) and never recomputed on repeated requests.

Fairness policy: gender, religion, caste, and location are strictly excluded.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
import re

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.exceptions import AppException
from app.models import Career, CareerSkill, StudentProfile
from app.schemas.recommendation import (
    CareerRecommendationItem,
    RecommendationListResponse,
    RecommendationProfileInput,
    ScoreBreakdown,
    SkillGapAnalysisResponse,
    SkillMatchItem,
)
from app.services.catalog_service import CatalogService
from app.services.embedding_cache import EmbeddingCache, get_embedding_cache

logger = logging.getLogger(__name__)

_IMPORTANCE_ORDER = {"Critical": 0, "Important": 1, "Nice-to-have": 2}
_STOP_WORDS = frozenset({
    "and", "or", "in", "of", "the", "a", "an", "to", "for", "with", "on", "strong",
    "related", "field", "equivalent", "degree", "bachelor", "bachelors", "master", "masters",
    "bachelor's", "master's", "phd", "science", "engineering", "technology",
})


@dataclass(frozen=True)
class _EvaluatedCareer:
    """Internal typed evaluation result for a single career."""

    career: Career
    match_score: float
    weighted_cov_pct: float
    breakdown: ScoreBreakdown
    matched: list[SkillMatchItem]
    missing: list[SkillMatchItem]
    matching_interests: list[str]
    strengths: list[str]
    why_this: str
    explanation: str


def _tokenize_meaningful(text: str) -> set[str]:
    tokens = {
        tok
        for tok in re.findall(r"[a-z0-9\+\#]+", text.lower())
        if len(tok) > 1 and tok not in _STOP_WORDS
    }
    return tokens


def _education_tier(text: str | None) -> int:
    if not text:
        return 0
    low = text.lower()
    if any(k in low for k in ("phd", "doctorate", "research scholar")):
        return 4
    if any(k in low for k in ("master", "postgraduate", "m.tech", "m.sc", "mca", "mba", "ms ")):
        return 3
    if any(k in low for k in ("bachelor", "undergraduate", "b.tech", "b.e", "b.sc", "bca")):
        return 2
    if any(k in low for k in ("diploma", "bootcamp", "self-taught")):
        return 1
    return 1


def _build_skill_corpus_doc(career: Career) -> str:
    return " ".join(
        f"{link.skill.name} {link.skill.category}"
        for link in career.skill_links
    )


def _build_interest_corpus_doc(career: Career) -> str:
    return " ".join([
        career.title,
        career.domain,
        " ".join(career.related_interests or []),
        career.description,
    ])


def _build_goal_corpus_doc(career: Career) -> str:
    return " ".join([career.title, career.domain, career.description])


def _score_skills_factor(
    career: Career,
    normalized_skill_set: set[str],
    level_by_slug: dict[str, int],
    skill_semantic_sim: float,
) -> tuple[float, float, list[SkillMatchItem], list[SkillMatchItem]]:
    """Return `(factor_ratio, weighted_coverage_ratio, matched, missing)`."""
    matched: list[SkillMatchItem] = []
    missing: list[SkillMatchItem] = []
    total_weight = 0.0
    coverage_weight = 0.0
    proficiency_weight = 0.0

    for link in career.skill_links:
        slug = link.skill.slug
        student_level = level_by_slug.get(slug)
        item = SkillMatchItem(
            slug=slug,
            name=link.skill.name,
            category=link.skill.category,
            importance=link.importance,
            weight=link.weight,
            student_level=student_level,
        )
        total_weight += link.weight
        if slug in normalized_skill_set:
            matched.append(item)
            coverage_weight += link.weight
            # Self-rated level lightly refines credit (level 1 -> 0.72 ... level 5 -> 1.00)
            lvl = student_level if student_level is not None else 3
            multiplier = 0.65 + 0.07 * lvl
            proficiency_weight += link.weight * multiplier
        else:
            missing.append(item)

    sort_key = lambda entry: (_IMPORTANCE_ORDER.get(entry.importance, 9), -entry.weight, entry.name)
    matched.sort(key=sort_key)
    missing.sort(key=sort_key)

    if total_weight <= 0:
        return 0.0, 0.0, matched, missing

    raw_coverage = coverage_weight / total_weight
    proficiency_coverage = min(1.0, proficiency_weight / total_weight)
    # Blend weighted skill proficiency coverage (75%) with semantic skill similarity (25%).
    factor_ratio = 0.75 * proficiency_coverage + 0.25 * skill_semantic_sim
    return min(1.0, max(0.0, factor_ratio)), raw_coverage, matched, missing


def _score_interests_factor(
    career: Career,
    interests: list[str],
    preferred_domains: list[str],
    work_style: list[str],
    interest_semantic_sim: float,
) -> tuple[float, list[str]]:
    """Return `(factor_ratio, matching_interest_labels)`."""
    matching_labels: list[str] = []
    seen_lower: set[str] = set()

    student_interests = [item.strip() for item in interests if item.strip()]
    career_interests = [item.strip() for item in (career.related_interests or []) if item.strip()]
    student_domains = [item.strip() for item in preferred_domains if item.strip()]
    career_domain_low = career.domain.strip().lower()

    for c_int in career_interests:
        c_low = c_int.lower()
        for s_int in student_interests:
            s_low = s_int.lower()
            if s_low in c_low or c_low in s_low:
                if c_low not in seen_lower:
                    seen_lower.add(c_low)
                    matching_labels.append(c_int)
                break

    domain_match = False
    for domain in student_domains:
        d_low = domain.lower()
        if d_low in career_domain_low or career_domain_low in d_low:
            domain_match = True
            if career_domain_low not in seen_lower:
                seen_lower.add(career_domain_low)
                matching_labels.append(career.domain)
            break

    has_signal = bool(student_interests or student_domains or work_style)
    if not has_signal:
        return 0.0, matching_labels

    direct_interest_ratio = 0.0
    if student_interests and career_interests:
        denom = max(1, min(len(student_interests), len(career_interests)))
        direct_interest_ratio = min(1.0, len([m for m in matching_labels if m != career.domain]) / denom)

    domain_ratio = 1.0 if domain_match else 0.0
    # Blend semantic similarity (45%), direct interest overlap (35%), domain match (20%).
    ratio = 0.45 * interest_semantic_sim + 0.35 * direct_interest_ratio + 0.20 * domain_ratio
    return min(1.0, max(0.0, ratio)), matching_labels


def _score_academics_factor(
    career: Career,
    *,
    degree_major: str | None,
    education_level: str | None,
    gpa: float | None,
    marks_percentage: float | None,
) -> tuple[float, list[str]]:
    """Score non-demographic academic alignment with a career."""
    notes: list[str] = []
    if not any([degree_major, education_level, gpa is not None, marks_percentage is not None]):
        return 0.0, notes

    # Branch / major relevance (50% of academics score)
    major_score = 0.0
    if degree_major and degree_major.strip():
        major_tokens = _tokenize_meaningful(degree_major)
        edu_tokens = _tokenize_meaningful(
            f"{career.typical_education} {career.domain} {career.title}"
        )
        if major_tokens and edu_tokens:
            overlap = major_tokens.intersection(edu_tokens)
            if overlap:
                major_score = min(1.0, 0.55 + 0.25 * len(overlap))
                notes.append(f"Your {degree_major.strip()} background aligns directly with {career.domain}")
            elif any(tok in career.description.lower() for tok in major_tokens):
                major_score = 0.55
            else:
                major_score = 0.25

    # Education level fit (25% of academics score)
    edu_score = 0.5 if not education_level else 0.4
    if education_level:
        student_tier = _education_tier(education_level)
        career_req_tier = _education_tier(career.typical_education)
        if student_tier >= career_req_tier:
            edu_score = 1.0
        elif student_tier == career_req_tier - 1:
            edu_score = 0.75
        else:
            edu_score = 0.45

    # Academic performance readiness (25% of academics score; neutral 0.6 if omitted)
    perf_score = 0.6
    if gpa is not None:
        perf_score = min(1.0, max(0.3, gpa / 10.0))
    elif marks_percentage is not None:
        perf_score = min(1.0, max(0.3, marks_percentage / 100.0))

    total = 0.50 * major_score + 0.25 * edu_score + 0.25 * perf_score
    return min(1.0, max(0.0, total)), notes


def _build_strengths(
    *,
    career: Career,
    matched_skills: list[SkillMatchItem],
    matching_interests: list[str],
    academic_notes: list[str],
    goals_score_pct: float,
) -> list[str]:
    """Assemble clear, student-facing strength bullets for explainability."""
    strengths: list[str] = []
    critical_total = sum(1 for link in career.skill_links if link.importance == "Critical")
    critical_matched = sum(1 for item in matched_skills if item.importance == "Critical")
    if critical_total > 0 and critical_matched > 0:
        strengths.append(f"Covers {critical_matched} of {critical_total} Critical skills")

    strong_rated = [
        item.name
        for item in matched_skills
        if item.student_level is not None and item.student_level >= 4
    ]
    if strong_rated:
        strengths.append(f"Strong self-rated proficiency in {', '.join(strong_rated[:3])}")
    elif matched_skills:
        strengths.append(f"Existing foundation in {', '.join(item.name for item in matched_skills[:3])}")

    if matching_interests:
        strengths.append(f"Matches your interest in {', '.join(matching_interests[:3])}")

    strengths.extend(academic_notes[:1])

    if goals_score_pct >= 30.0:
        strengths.append("Aligns with your stated career goals and projects")

    return strengths[:5]


def _build_why_this(
    *,
    career: Career,
    matched_skills: list[SkillMatchItem],
    matching_interests: list[str],
    goals_score_pct: float,
) -> str:
    """Create a concise, one-line 'Why this?' reason for the career card."""
    if matched_skills and matching_interests:
        top_skills = ", ".join(item.name for item in matched_skills[:2])
        return f"Strong match combining your {top_skills} skills with your interest in {matching_interests[0]}."
    if matched_skills:
        top_skills = ", ".join(item.name for item in matched_skills[:3])
        return f"Directly builds on your strengths in {top_skills}."
    if matching_interests:
        return f"Matches your interest in {', '.join(matching_interests[:2])} and offers {career.demand_trend.lower()} demand."
    if goals_score_pct >= 25.0:
        return f"Closely matches the direction described in your career goals and projects."
    return f"Promising growth path in {career.domain} where your core fundamentals can transfer."


def _build_explanation(
    *,
    career: Career,
    matched_skills: list[SkillMatchItem],
    missing_skills: list[SkillMatchItem],
    weighted_coverage_pct: float,
    matching_interests: list[str],
) -> str:
    parts: list[str] = []
    if matched_skills:
        top_names = ", ".join(item.name for item in matched_skills[:4])
        parts.append(
            f"Matches {len(matched_skills)} required skill(s) ({weighted_coverage_pct:.0f}% weighted coverage), including {top_names}."
        )
    else:
        parts.append("No direct required-skill overlap yet from your listed profile.")
    if matching_interests:
        parts.append(f"Aligns with your interests in {', '.join(matching_interests[:3])}.")
    if missing_skills:
        gaps = ", ".join(item.name for item in missing_skills[:3])
        parts.append(f"Top skills to build next for {career.title}: {gaps}.")
    return " ".join(parts)


class RecommendationService:
    """Ranks best-fit careers with cached embeddings and transparent 4-factor scoring."""

    def __init__(
        self,
        db: Session,
        settings: Settings,
        cache: EmbeddingCache | None = None,
    ) -> None:
        self._db = db
        self._settings = settings
        self._catalog = CatalogService(db)
        self._cache = cache or get_embedding_cache(settings)

    @property
    def active_weights(self) -> dict[str, float]:
        """Return the configured 4-factor scoring weights."""
        return {
            "skills": self._settings.rec_weight_skills,
            "interests": self._settings.rec_weight_interests,
            "academics": self._settings.rec_weight_academics,
            "goals": self._settings.rec_weight_goals,
        }

    def _load_careers(self) -> list[Career]:
        stmt = (
            select(Career)
            .options(selectinload(Career.skill_links).selectinload(CareerSkill.skill))
            .order_by(Career.slug)
        )
        return list(self._db.scalars(stmt).all())

    @staticmethod
    def profile_to_input(profile: StudentProfile, *, top_k: int = 5) -> RecommendationProfileInput:
        """Convert a persisted StudentProfile ORM record into recommendation input."""
        skill_tokens: list[str] = []
        skill_levels: dict[str, int] = {}
        for entry in profile.skills or []:
            if isinstance(entry, dict):
                token = str(entry.get("slug") or entry.get("name") or "").strip()
                if token:
                    skill_tokens.append(token)
                    raw_lvl = entry.get("level")
                    if isinstance(raw_lvl, int) and 1 <= raw_lvl <= 5:
                        skill_levels[token.lower()] = raw_lvl
                    if entry.get("name"):
                        name_tok = str(entry["name"]).strip().lower()
                        if isinstance(raw_lvl, int) and 1 <= raw_lvl <= 5:
                            skill_levels[name_tok] = raw_lvl
            elif isinstance(entry, str) and entry.strip():
                skill_tokens.append(entry.strip())

        project_text = " ".join(
            f"{proj.get('title', '')} {proj.get('description', '')} {' '.join(proj.get('tech_stack', []))}"
            for proj in (profile.projects or [])
            if isinstance(proj, dict)
        ).strip()
        combined_experience = " ".join(
            part for part in [profile.experience_summary or "", project_text] if part.strip()
        ) or None

        return RecommendationProfileInput(
            skills=skill_tokens,
            skill_levels=skill_levels,
            interests=list(profile.interests or []),
            work_style=list(profile.work_style or []),
            preferred_domains=list(profile.preferred_domains or []),
            education_level=profile.education_level,
            degree_major=profile.branch or profile.degree_major,
            gpa=profile.gpa,
            marks_percentage=profile.marks_percentage,
            experience_summary=combined_experience,
            career_goals=profile.career_goals,
            top_k=top_k,
        )

    def _score_all_careers(
        self,
        careers: list[Career],
        payload: RecommendationProfileInput,
    ) -> tuple[
        list[_EvaluatedCareer],
        list[str],
        list[str],
        str,
        bool,
    ]:
        normalized = self._catalog.normalize_skills(payload.skills)
        normalized_set = set(normalized.normalized_slugs)

        # Map normalized skill slug -> self-rated level (if provided)
        lookup, _ = self._catalog.build_alias_lookup()
        level_by_slug: dict[str, int] = {}
        for raw_key, lvl in payload.skill_levels.items():
            matched_skill = lookup.get(raw_key.strip().lower())
            if matched_skill is not None and 1 <= lvl <= 5:
                level_by_slug[matched_skill.slug] = max(
                    level_by_slug.get(matched_skill.slug, 1),
                    lvl,
                )

        # 3 cached semantic similarity passes (skills, interests, goals)
        student_skills_text = " ".join(
            [*(s.name for s in normalized.matched_skills), *normalized.unmatched_inputs]
        )
        student_interests_text = " ".join(
            [*payload.interests, *payload.preferred_domains, *payload.work_style]
        )
        student_goals_text = " ".join(
            part for part in [payload.career_goals or "", payload.experience_summary or ""] if part.strip()
        )

        skill_sims, eng_s, hit_s = self._cache.similarity_matrix(
            student_skills_text,
            [_build_skill_corpus_doc(c) for c in careers],
            namespace="career_skills",
        )
        interest_sims, eng_i, hit_i = self._cache.similarity_matrix(
            student_interests_text,
            [_build_interest_corpus_doc(c) for c in careers],
            namespace="career_interests",
        )
        goal_sims, eng_g, hit_g = self._cache.similarity_matrix(
            student_goals_text,
            [_build_goal_corpus_doc(c) for c in careers],
            namespace="career_goals",
        )

        engine_used = (
            "sentence-transformers"
            if "sentence-transformers" in (eng_s, eng_i, eng_g)
            else "tfidf"
        )
        cache_hit = hit_s and hit_i and hit_g
        weights = self.active_weights

        evaluated: list[_EvaluatedCareer] = []
        for idx, career in enumerate(careers):
            skills_ratio, weighted_cov, matched, missing = _score_skills_factor(
                career,
                normalized_set,
                level_by_slug,
                skill_sims[idx],
            )
            interests_ratio, matching_interests = _score_interests_factor(
                career,
                payload.interests,
                payload.preferred_domains,
                payload.work_style,
                interest_sims[idx],
            )
            academics_ratio, academic_notes = _score_academics_factor(
                career,
                degree_major=payload.degree_major,
                education_level=payload.education_level,
                gpa=payload.gpa,
                marks_percentage=payload.marks_percentage,
            )
            goals_ratio = goal_sims[idx]

            final_ratio = (
                weights["skills"] * skills_ratio
                + weights["interests"] * interests_ratio
                + weights["academics"] * academics_ratio
                + weights["goals"] * goals_ratio
            )
            match_score = round(min(100.0, max(0.0, final_ratio * 100.0)), 1)
            skills_pct = round(skills_ratio * 100.0, 1)
            interests_pct = round(interests_ratio * 100.0, 1)
            academics_pct = round(academics_ratio * 100.0, 1)
            goals_pct = round(goals_ratio * 100.0, 1)
            weighted_cov_pct = round(weighted_cov * 100.0, 1)

            breakdown = ScoreBreakdown(
                skills_score=skills_pct,
                interests_score=interests_pct,
                academics_score=academics_pct,
                goals_score=goals_pct,
                weights=dict(weights),
            )
            strengths = _build_strengths(
                career=career,
                matched_skills=matched,
                matching_interests=matching_interests,
                academic_notes=academic_notes,
                goals_score_pct=goals_pct,
            )
            why_this = _build_why_this(
                career=career,
                matched_skills=matched,
                matching_interests=matching_interests,
                goals_score_pct=goals_pct,
            )
            explanation = _build_explanation(
                career=career,
                matched_skills=matched,
                missing_skills=missing,
                weighted_coverage_pct=weighted_cov_pct,
                matching_interests=matching_interests,
            )
            evaluated.append(
                _EvaluatedCareer(
                    career=career,
                    match_score=match_score,
                    weighted_cov_pct=weighted_cov_pct,
                    breakdown=breakdown,
                    matched=matched,
                    missing=missing,
                    matching_interests=matching_interests,
                    strengths=strengths,
                    why_this=why_this,
                    explanation=explanation,
                )
            )

        return (
            evaluated,
            normalized.normalized_slugs,
            normalized.unmatched_inputs,
            engine_used,
            cache_hit,
        )

    def recommend(self, payload: RecommendationProfileInput) -> RecommendationListResponse:
        """Rank all catalog careers and return the Top K best-fit matches with explainability."""
        careers = self._load_careers()
        if not careers:
            raise AppException(
                "No careers are available in the database. Run the seed script first.",
                code="CAREER_CATALOG_EMPTY",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        evaluated, norm_skills, unmatched, engine_used, cache_hit = self._score_all_careers(
            careers,
            payload,
        )
        evaluated.sort(
            key=lambda row: (-row.match_score, -row.breakdown.skills_score, row.career.title)
        )
        top_rows = evaluated[: payload.top_k]

        items = [
            CareerRecommendationItem(
                rank=idx + 1,
                career_slug=row.career.slug,
                career_title=row.career.title,
                domain=row.career.domain,
                description=row.career.description,
                typical_education=row.career.typical_education,
                salary_min=row.career.salary_min,
                salary_max=row.career.salary_max,
                salary_currency=row.career.salary_currency,
                demand_trend=row.career.demand_trend,
                match_score=row.match_score,
                score_breakdown=row.breakdown,
                matched_skills=row.matched,
                missing_skills=row.missing,
                matching_interests=row.matching_interests,
                strengths=row.strengths,
                why_this=row.why_this,
                explanation=row.explanation,
            )
            for idx, row in enumerate(top_rows)
        ]

        resolved_engine = (
            "sentence-transformers" if engine_used == "sentence-transformers" else "tfidf"
        )
        return RecommendationListResponse(
            engine_used=resolved_engine,
            cache_hit=cache_hit,
            weights=self.active_weights,
            normalized_input_skills=norm_skills,
            unmatched_input_skills=unmatched,
            total_careers_evaluated=len(careers),
            recommendations=items,
        )

    def analyze_skill_gap(
        self,
        career_slug: str,
        payload: RecommendationProfileInput,
    ) -> SkillGapAnalysisResponse:
        """Compute a detailed skill-gap report for a target career using consistent catalog scores."""
        target_slug = career_slug.strip().lower()
        careers = self._load_careers()
        if not any(career.slug == target_slug for career in careers):
            raise AppException(
                f"Career '{career_slug}' was not found.",
                code="CAREER_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        evaluated, norm_skills, unmatched, engine_used, cache_hit = self._score_all_careers(
            careers,
            payload,
        )
        row = next(item for item in evaluated if item.career.slug == target_slug)
        resolved_engine = (
            "sentence-transformers" if engine_used == "sentence-transformers" else "tfidf"
        )

        return SkillGapAnalysisResponse(
            career_slug=row.career.slug,
            career_title=row.career.title,
            domain=row.career.domain,
            match_score=row.match_score,
            weighted_skill_coverage_pct=row.weighted_cov_pct,
            score_breakdown=row.breakdown,
            matched_count=len(row.matched),
            missing_count=len(row.missing),
            matched_skills=row.matched,
            missing_skills=row.missing,
            matching_interests=row.matching_interests,
            strengths=row.strengths,
            why_this=row.why_this,
            next_priority_skills=row.missing[:5],
            explanation=row.explanation,
            normalized_input_skills=norm_skills,
            unmatched_input_skills=unmatched,
            engine_used=resolved_engine,
            cache_hit=cache_hit,
        )
