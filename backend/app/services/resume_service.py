"""PDF resume extraction, ATS audit, skill matching, scoring, and profile auto-fill service."""

from __future__ import annotations

import io
import logging
import re
from typing import Any

import pdfplumber
from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.exceptions import AppException
from app.models import Career, CareerSkill, ResumeAnalysis, Skill, User
from app.schemas.resume import (
    RESUME_AI_LABEL,
    ApplyResumeSkillsResponse,
    ATSCheckItem,
    MissingKeywordItem,
    ResumeAnalysisResponse,
    ResumeExtractedSkill,
    ResumeHistoryItem,
    ResumeScoreBreakdown,
)
from app.services.llm_service import LLMService
from app.services.profile_service import ProfileService
from app.services.recommendation_service import RecommendationService
from app.schemas.recommendation import RecommendationProfileInput

logger = logging.getLogger(__name__)

MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB

_SECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "Summary": re.compile(r"\b(summary|objective|profile|about\s+me)\b", re.IGNORECASE),
    "Education": re.compile(r"\b(education|academic|university|college|b\.?tech|b\.?sc|m\.?sc|degree)\b", re.IGNORECASE),
    "Skills": re.compile(r"\b(skills|technical\s+skills|technologies|tech\s+stack|tools)\b", re.IGNORECASE),
    "Experience": re.compile(r"\b(experience|employment|internship|internships|work\s+history)\b", re.IGNORECASE),
    "Projects": re.compile(r"\b(projects|academic\s+projects|personal\s+projects|portfolio)\b", re.IGNORECASE),
    "Certifications": re.compile(r"\b(certifications|certificates|licenses|courses)\b", re.IGNORECASE),
    "Achievements": re.compile(r"\b(achievements|awards|honors|publications|hackathons)\b", re.IGNORECASE),
}

_REQUIRED_CORE_SECTIONS = ("Education", "Skills", "Experience", "Projects")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-().]{7,}\d)")
_LINK_RE = re.compile(r"(?:github\.com|linkedin\.com|https?://)", re.IGNORECASE)
_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|x|k|m|ms|s|users|records|models|projects|hours|days|\+)\b", re.IGNORECASE)
_ACTION_VERB_RE = re.compile(
    r"\b(built|designed|developed|engineered|deployed|implemented|automated|analyzed|optimized|"
    r"created|led|improved|reduced|increased|trained|integrated|launched|architected)\b",
    re.IGNORECASE,
)

_IMPORTANCE_ORDER = {"Critical": 0, "Important": 1, "Nice-to-have": 2}
_SHORT_SENSITIVE_TOKENS = frozenset({"c", "r", "go", "js", "ts", "py", "ml", "dl", "ai", "bi", "cv", "rl", "rn", "ia"})


def _score_label(score: float) -> str:
    if score >= 85.0:
        return "Excellent"
    if score >= 70.0:
        return "Strong"
    if score >= 50.0:
        return "Needs Polish"
    return "Early Draft"


def _token_pattern(token: str) -> re.Pattern[str]:
    low = token.strip().lower()
    escaped = re.escape(token.strip())
    if len(low) == 1:
        # Single-letter skills like "C" or "R" match uppercase standalone tokens only.
        return re.compile(rf"(?<![A-Za-z0-9]){re.escape(token.strip().upper())}(?![A-Za-z0-9])")
    flags = 0 if low in _SHORT_SENSITIVE_TOKENS and len(low) == 2 and token.isupper() else re.IGNORECASE
    return re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", flags)


def extract_skills_from_text(text: str, skills: list[Skill]) -> list[ResumeExtractedSkill]:
    """Match normalized taxonomy skills and aliases safely against extracted resume text."""
    if not text.strip():
        return []
    found: dict[str, ResumeExtractedSkill] = {}
    for skill in skills:
        candidates = [skill.name, *(skill.aliases or [])]
        matched = False
        for token in candidates:
            cleaned = token.strip()
            if not cleaned:
                continue
            if _token_pattern(cleaned).search(text):
                matched = True
                break
        if matched:
            found[skill.slug] = ResumeExtractedSkill(
                slug=skill.slug,
                name=skill.name,
                category=skill.category,
            )
    return sorted(found.values(), key=lambda item: (item.category, item.name))


def detect_sections(text: str) -> tuple[list[str], list[str]]:
    """Detect standard resume sections present and missing."""
    detected: list[str] = []
    for label, pattern in _SECTION_PATTERNS.items():
        if pattern.search(text):
            detected.append(label)
    missing = [label for label in _REQUIRED_CORE_SECTIONS if label not in detected]
    return detected, missing


def run_ats_checks(
    *,
    text: str,
    page_count: int,
    word_count: int,
    table_count: int,
    sections_detected: list[str],
    sections_missing: list[str],
) -> tuple[list[ATSCheckItem], float, float, bool]:
    """Run ATS-friendliness and impact checks.

    Returns `(checks, ats_formatting_score, impact_clarity_score, has_metrics)`.
    """
    checks: list[ATSCheckItem] = []
    fmt_points = 0.0
    fmt_total = 5.0

    # 1. Contact details
    has_email = bool(_EMAIL_RE.search(text))
    has_phone = bool(_PHONE_RE.search(text))
    if has_email and has_phone:
        fmt_points += 1.0
        checks.append(ATSCheckItem(check="Contact details", status="pass", detail="Email and phone number detected."))
    elif has_email or has_phone:
        fmt_points += 0.5
        checks.append(ATSCheckItem(check="Contact details", status="warn", detail="Include both a valid email address and phone number."))
    else:
        checks.append(ATSCheckItem(check="Contact details", status="fail", detail="No email address or phone number detected."))

    # 2. Length (pages)
    if 1 <= page_count <= 2:
        fmt_points += 1.0
        checks.append(ATSCheckItem(check="Page count", status="pass", detail=f"{page_count} page(s) — ideal for student and early-career resumes."))
    else:
        fmt_points += 0.4
        checks.append(ATSCheckItem(check="Page count", status="warn", detail=f"{page_count} pages detected; aim for 1–2 concise pages."))

    # 3. Word count
    if 180 <= word_count <= 950:
        fmt_points += 1.0
        checks.append(ATSCheckItem(check="Content length", status="pass", detail=f"{word_count} words — readable and well-balanced."))
    elif word_count < 180:
        fmt_points += 0.35
        checks.append(ATSCheckItem(check="Content length", status="warn", detail=f"Only {word_count} words detected; expand project impact and skills."))
    else:
        fmt_points += 0.6
        checks.append(ATSCheckItem(check="Content length", status="warn", detail=f"{word_count} words may be dense; tighten bullet points."))

    # 4. Tables / layout complexity
    if table_count == 0:
        fmt_points += 1.0
        checks.append(ATSCheckItem(check="Layout simplicity", status="pass", detail="No complex tables detected — ATS parsers read linear layouts best."))
    else:
        fmt_points += 0.5
        checks.append(ATSCheckItem(check="Layout simplicity", status="warn", detail=f"{table_count} table structure(s) detected; complex tables can scramble ATS text order."))

    # 5. Links / portfolio
    if _LINK_RE.search(text):
        fmt_points += 1.0
        checks.append(ATSCheckItem(check="Portfolio links", status="pass", detail="GitHub, LinkedIn, or portfolio URL detected."))
    else:
        fmt_points += 0.4
        checks.append(ATSCheckItem(check="Portfolio links", status="warn", detail="Add a GitHub, LinkedIn, or portfolio link to reinforce credibility."))

    # Core sections summary check
    if not sections_missing:
        checks.append(ATSCheckItem(check="Core sections", status="pass", detail="All core sections (Education, Skills, Experience, Projects) detected."))
    else:
        checks.append(
            ATSCheckItem(
                check="Core sections",
                status="fail" if len(sections_missing) >= 2 else "warn",
                detail=f"Missing recommended section heading(s): {', '.join(sections_missing)}.",
            )
        )

    # Impact & clarity scoring (metrics + action verbs + Summary/Extras)
    metrics_found = len(_METRIC_RE.findall(text))
    verbs_found = len({m.group(0).lower() for m in _ACTION_VERB_RE.finditer(text)})
    has_metrics = metrics_found >= 1

    metric_score = min(1.0, metrics_found / 3.0)
    verb_score = min(1.0, verbs_found / 5.0)
    bonus_score = 1.0 if ("Summary" in sections_detected or "Certifications" in sections_detected or "Achievements" in sections_detected) else 0.4
    impact_score = round((0.45 * metric_score + 0.40 * verb_score + 0.15 * bonus_score) * 100.0, 1)

    if has_metrics:
        checks.append(ATSCheckItem(check="Quantified impact", status="pass", detail=f"Found {metrics_found} measurable outcome indicator(s)."))
    else:
        checks.append(ATSCheckItem(check="Quantified impact", status="warn", detail="No numeric outcomes (%, ms, users, +x) found; quantify achievements."))

    if verbs_found >= 3:
        checks.append(ATSCheckItem(check="Action verbs", status="pass", detail=f"Used {verbs_found} distinct action verb(s)."))
    else:
        checks.append(ATSCheckItem(check="Action verbs", status="warn", detail="Start bullets with stronger action verbs (Built, Designed, Automated, Analyzed)."))

    ats_score = round((fmt_points / fmt_total) * 100.0, 1)
    return checks, ats_score, impact_score, has_metrics


def extract_pdf_content(pdf_bytes: bytes) -> tuple[str, int, int]:
    """Extract text, page count, and table count from raw PDF bytes using pdfplumber."""
    if not pdf_bytes:
        raise AppException(
            "Uploaded PDF file is empty.",
            code="EMPTY_FILE",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if len(pdf_bytes) > MAX_RESUME_BYTES:
        raise AppException(
            "PDF file exceeds the 5 MB upload limit.",
            code="FILE_TOO_LARGE",
            status_code=status.HTTP_413_CONTENT_TOO_LARGE
            if hasattr(status, "HTTP_413_CONTENT_TOO_LARGE")
            else 413,
        )
    if not pdf_bytes.lstrip().startswith(b"%PDF-"):
        raise AppException(
            "Uploaded file does not appear to be a valid PDF document.",
            code="INVALID_PDF",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    text_chunks: list[str] = []
    table_count = 0
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            page_count = len(pdf.pages)
            if page_count == 0:
                raise AppException(
                    "The PDF contains no pages.",
                    code="EMPTY_PDF",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_chunks.append(page_text)
                tables = page.extract_tables() or []
                table_count += len(tables)
    except AppException:
        raise
    except Exception as exc:
        logger.warning("Failed to parse PDF with pdfplumber: %s", exc)
        raise AppException(
            "Could not parse the uploaded PDF. Ensure it is not encrypted or corrupted.",
            code="PDF_PARSE_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc

    full_text = "\n\n".join(text_chunks).strip()
    if not full_text:
        raise AppException(
            "No selectable text was found in this PDF. Upload a text-based PDF rather than a scanned image.",
            code="SCANNED_PDF_UNSUPPORTED",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT
            if hasattr(status, "HTTP_422_UNPROCESSABLE_CONTENT")
            else 422,
        )
    return full_text, page_count, table_count


class ResumeService:
    """Orchestrates PDF analysis, scoring, persistence, and profile skill merging."""

    def __init__(
        self,
        db: Session,
        settings: Settings,
        llm_service: LLMService | None = None,
    ) -> None:
        self._db = db
        self._settings = settings
        self._llm = llm_service or LLMService(settings)

    def _resolve_target_career(self, target_career: str | None) -> Career | None:
        if not target_career or not target_career.strip():
            return None
        raw = target_career.strip()
        stmt = select(Career).options(
            selectinload(Career.skill_links).selectinload(CareerSkill.skill)
        )
        if raw.isdigit():
            stmt = stmt.where(Career.id == int(raw))
        else:
            stmt = stmt.where(Career.slug == raw.lower())
        career = self._db.scalar(stmt)
        if career is None:
            raise AppException(
                f"Target career '{target_career}' was not found.",
                code="CAREER_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return career

    def _merge_skills_into_profile(self, user: User, skills: list[ResumeExtractedSkill]) -> tuple[list[str], int]:
        profile = ProfileService(self._db).get_or_create_profile(user)
        existing_list = list(profile.skills or [])
        existing_keys: set[str] = set()
        normalized_existing: list[dict[str, Any]] = []

        for item in existing_list:
            if isinstance(item, dict):
                slug = str(item.get("slug") or "").strip().lower()
                name = str(item.get("name") or "").strip()
                lvl = item.get("level", 3)
                if slug:
                    existing_keys.add(slug)
                if name:
                    existing_keys.add(name.lower())
                normalized_existing.append({"slug": item.get("slug"), "name": name, "level": lvl})
            elif isinstance(item, str) and item.strip():
                existing_keys.add(item.strip().lower())
                normalized_existing.append({"slug": None, "name": item.strip(), "level": 3})

        added: list[str] = []
        for skill in skills:
            if skill.slug.lower() in existing_keys or skill.name.lower() in existing_keys:
                continue
            existing_keys.add(skill.slug.lower())
            existing_keys.add(skill.name.lower())
            normalized_existing.append({"slug": skill.slug, "name": skill.name, "level": 3})
            added.append(skill.name)

        if added:
            profile.skills = normalized_existing
            self._db.commit()
            self._db.refresh(profile)
        return added, len(normalized_existing)

    def analyze_resume(
        self,
        *,
        user: User,
        filename: str,
        pdf_bytes: bytes,
        target_career: str | None = None,
        auto_fill_skills: bool = False,
    ) -> ResumeAnalysisResponse:
        """Parse a PDF resume, score ATS & role alignment, suggest fixes, and persist."""
        if not filename.lower().endswith(".pdf"):
            raise AppException(
                "Only PDF (.pdf) resume files are supported.",
                code="UNSUPPORTED_FILE_TYPE",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        career = self._resolve_target_career(target_career)
        full_text, page_count, table_count = extract_pdf_content(pdf_bytes)
        word_count = len(full_text.split())

        all_skills = list(self._db.scalars(select(Skill)).all())
        extracted_skills = extract_skills_from_text(full_text, all_skills)
        extracted_slugs = {skill.slug for skill in extracted_skills}

        sections_detected, sections_missing = detect_sections(full_text)
        ats_checks, ats_score, impact_score, has_metrics = run_ats_checks(
            text=full_text,
            page_count=page_count,
            word_count=word_count,
            table_count=table_count,
            sections_detected=sections_detected,
            sections_missing=sections_missing,
        )

        sections_score = round(
            100.0 * (len(_REQUIRED_CORE_SECTIONS) - len(sections_missing)) / len(_REQUIRED_CORE_SECTIONS),
            1,
        )

        # Missing keywords & role keyword alignment score
        missing_keywords: list[MissingKeywordItem] = []
        if career is not None:
            total_w = 0.0
            matched_w = 0.0
            for link in career.skill_links:
                total_w += link.weight
                if link.skill.slug in extracted_slugs:
                    matched_w += link.weight
                else:
                    missing_keywords.append(
                        MissingKeywordItem(
                            slug=link.skill.slug,
                            name=link.skill.name,
                            category=link.skill.category,
                            importance=link.importance,
                            weight=link.weight,
                        )
                    )
            missing_keywords.sort(
                key=lambda item: (_IMPORTANCE_ORDER.get(item.importance, 9), -item.weight, item.name)
            )
            keyword_score = round((100.0 * matched_w / total_w) if total_w > 0 else 0.0, 1)
        else:
            keyword_score = round(min(100.0, (len(extracted_skills) / 10.0) * 100.0), 1)

        weights = {
            "sections": 0.25,
            "ats_formatting": 0.25,
            "impact_clarity": 0.20,
            "keyword_alignment": 0.30,
        }
        overall_score = round(
            weights["sections"] * sections_score
            + weights["ats_formatting"] * ats_score
            + weights["impact_clarity"] * impact_score
            + weights["keyword_alignment"] * keyword_score,
            1,
        )
        overall_score = max(0.0, min(100.0, overall_score))
        label = _score_label(overall_score)

        # Suggest top matching careers from extracted skills
        suggested_slugs: list[str] = []
        if extracted_skills:
            rec_resp = RecommendationService(self._db, self._settings).recommend(
                RecommendationProfileInput(
                    skills=[s.slug for s in extracted_skills],
                    experience_summary=full_text[:1200],
                    top_k=3,
                )
            )
            suggested_slugs = [item.career_slug for item in rec_resp.recommendations]

        ats_issues = [item.detail for item in ats_checks if item.status in ("warn", "fail")]
        suggestions, provider, model_name, fallback_used = self._llm.generate_resume_suggestions(
            target_career_title=career.title if career else None,
            overall_score=overall_score,
            sections_missing=sections_missing,
            ats_issues=ats_issues,
            missing_keywords=[item.name for item in missing_keywords],
            has_metrics=has_metrics,
            extracted_skill_count=len(extracted_skills),
        )

        summary = (
            f"Resume scored {overall_score:.1f}/100 ({label}) across {page_count} page(s) and "
            f"{word_count} words, with {len(extracted_skills)} normalized skill(s) extracted."
        )

        skills_added_count = 0
        if auto_fill_skills and extracted_skills:
            added, _ = self._merge_skills_into_profile(user, extracted_skills)
            skills_added_count = len(added)

        breakdown = ResumeScoreBreakdown(
            sections_score=sections_score,
            ats_formatting_score=ats_score,
            impact_clarity_score=impact_score,
            keyword_alignment_score=keyword_score,
            weights=weights,
        )

        metadata: dict[str, Any] = {
            "target_career_slug": career.slug if career else None,
            "target_career_title": career.title if career else None,
            "overall_score": overall_score,
            "score_label": label,
            "score_breakdown": breakdown.model_dump(),
            "page_count": page_count,
            "word_count": word_count,
            "table_count": table_count,
            "sections_detected": sections_detected,
            "sections_missing": sections_missing,
            "ats_checks": [item.model_dump() for item in ats_checks],
            "extracted_skill_details": [item.model_dump() for item in extracted_skills],
            "missing_keywords": [item.model_dump() for item in missing_keywords],
            "improvement_suggestions": suggestions,
            "skills_auto_filled": auto_fill_skills,
            "skills_added_count": skills_added_count,
            "provider": provider,
            "model_name": model_name,
            "fallback_used": fallback_used,
        }

        record = ResumeAnalysis(
            user_id=user.id,
            filename=filename[:255],
            extracted_text=full_text,
            extracted_skills=[skill.slug for skill in extracted_skills],
            suggested_career_slugs=suggested_slugs,
            summary=summary,
            analysis_metadata=metadata,
        )
        self._db.add(record)
        self._db.commit()
        self._db.refresh(record)

        return ResumeAnalysisResponse(
            id=record.id,
            filename=record.filename,
            target_career_slug=career.slug if career else None,
            target_career_title=career.title if career else None,
            overall_score=overall_score,
            score_label=label,
            score_breakdown=breakdown,
            page_count=page_count,
            word_count=word_count,
            table_count=table_count,
            sections_detected=sections_detected,
            sections_missing=sections_missing,
            ats_checks=ats_checks,
            extracted_skills=extracted_skills,
            missing_keywords=missing_keywords,
            suggested_career_slugs=suggested_slugs,
            improvement_suggestions=suggestions,
            summary=summary,
            skills_auto_filled=auto_fill_skills,
            skills_added_count=skills_added_count,
            is_ai_generated=True,
            ai_label=RESUME_AI_LABEL,
            provider=provider,
            model_name=model_name,
            fallback_used=fallback_used,
            created_at=record.created_at,
        )

    def apply_skills_to_profile(self, user: User, analysis_id: int) -> ApplyResumeSkillsResponse:
        """Merge extracted skills from a saved ResumeAnalysis into the student's profile."""
        record = self._db.scalar(
            select(ResumeAnalysis).where(
                ResumeAnalysis.id == analysis_id,
                ResumeAnalysis.user_id == user.id,
            )
        )
        if record is None:
            raise AppException(
                f"Resume analysis '{analysis_id}' was not found.",
                code="RESUME_ANALYSIS_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        raw_details = (record.analysis_metadata or {}).get("extracted_skill_details", [])
        skills = [ResumeExtractedSkill.model_validate(item) for item in raw_details]
        added, total = self._merge_skills_into_profile(user, skills)
        return ApplyResumeSkillsResponse(
            analysis_id=record.id,
            added_skills=added,
            total_profile_skills=total,
            message=(
                f"Added {len(added)} new skill(s) to your profile."
                if added
                else "All extracted skills are already in your profile."
            ),
        )

    def list_history(self, user: User) -> list[ResumeHistoryItem]:
        """Return compact history of past resume analyses for the authenticated student."""
        rows = list(
            self._db.scalars(
                select(ResumeAnalysis)
                .where(ResumeAnalysis.user_id == user.id)
                .order_by(ResumeAnalysis.created_at.desc(), ResumeAnalysis.id.desc())
                .limit(20)
            ).all()
        )
        items: list[ResumeHistoryItem] = []
        for row in rows:
            meta = row.analysis_metadata or {}
            items.append(
                ResumeHistoryItem(
                    id=row.id,
                    filename=row.filename,
                    overall_score=float(meta.get("overall_score", 0.0)),
                    target_career_slug=meta.get("target_career_slug"),
                    extracted_skill_count=len(row.extracted_skills or []),
                    page_count=int(meta.get("page_count", 1)),
                    word_count=int(meta.get("word_count", 0)),
                    created_at=row.created_at,
                )
            )
        return items
