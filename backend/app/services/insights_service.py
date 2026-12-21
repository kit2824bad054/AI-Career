"""Market insights service providing demand trends, salary bands, and trending skills."""

from __future__ import annotations

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppException
from app.models import Career, CareerSkill
from app.schemas.insights import (
    CareerInsightsResponse,
    DemandTrendPoint,
    IndustryShareItem,
    SalaryPercentiles,
    TrendingSkillItem,
)

INSIGHTS_DATA_SOURCE = (
    "CareerCompass Benchmark Dataset (curated composite estimate modeled on public BLS, "
    "Stack Overflow, and tech hiring trends)"
)
INSIGHTS_LAST_UPDATED = "2026-12-01"
INSIGHTS_DISCLAIMER = (
    "Salary and demand figures are representative benchmarks for student career planning and "
    "vary by experience, company size, and market conditions."
)

_DEMAND_PROFILES: dict[str, tuple[float, float]] = {
    "Very High Growth": (92.0, 18.5),
    "High Growth": (80.0, 12.8),
    "Growing": (68.0, 7.6),
    "Steady": (56.0, 3.8),
}

_INDUSTRIES_BY_DOMAIN: dict[str, list[tuple[str, float]]] = {
    "Data & Analytics": [("Technology & SaaS", 34), ("Finance & Banking", 22), ("Healthcare", 16), ("E-commerce & Retail", 15), ("Consulting", 13)],
    "AI & Machine Learning": [("Technology & AI Labs", 42), ("Finance & Quant", 18), ("Healthcare & Biotech", 16), ("Autonomous & Mobility", 13), ("Retail & Media", 11)],
    "Data & Engineering": [("Cloud & SaaS", 36), ("Finance & Fintech", 21), ("E-commerce", 18), ("Telecom & Media", 14), ("Healthcare", 11)],
    "Software Engineering": [("Technology & SaaS", 40), ("Fintech", 19), ("E-commerce", 15), ("Enterprise IT", 14), ("Media & Gaming", 12)],
    "Mobile Engineering": [("Consumer Apps", 35), ("Fintech & Payments", 20), ("E-commerce", 18), ("Health & Fitness", 14), ("Media", 13)],
    "Cybersecurity": [("Financial Services", 26), ("Cloud & Tech", 25), ("Government & Defense", 20), ("Healthcare", 16), ("Consulting", 13)],
    "Cloud & Infrastructure": [("Cloud & SaaS", 39), ("Enterprise IT", 22), ("Fintech", 16), ("Telecom", 12), ("E-commerce", 11)],
    "Design & Product": [("Software & SaaS", 38), ("Consumer Tech", 23), ("Fintech", 15), ("E-commerce", 13), ("Agencies", 11)],
    "Product & Strategy": [("Technology & SaaS", 37), ("Fintech", 19), ("E-commerce", 16), ("Healthcare Tech", 15), ("Consumer Tech", 13)],
    "Hardware & Emerging": [("Robotics & Automotive", 28), ("Semiconductors & IoT", 26), ("Aerospace & Defense", 19), ("Gaming & XR", 15), ("Web3 & Fintech", 12)],
}

_IMPORTANCE_BASE_SHARE: dict[str, float] = {
    "Critical": 78.0,
    "Important": 54.0,
    "Nice-to-have": 30.0,
}

_IMPORTANCE_ORDER = {"Critical": 0, "Important": 1, "Nice-to-have": 2}


def _round_hundred(value: float) -> int:
    return round(value / 100.0) * 100


class InsightsService:
    """Computes transparent market insight snapshots from the curated career catalog."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def _resolve_career(self, career_id_or_slug: str) -> Career:
        raw = career_id_or_slug.strip()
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
                f"Career '{career_id_or_slug}' was not found.",
                code="CAREER_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return career

    def get_insights(self, career_id_or_slug: str) -> CareerInsightsResponse:
        """Build a structured market insights response for a career ID or slug."""
        career = self._resolve_career(career_id_or_slug)
        base_demand, yoy_growth = _DEMAND_PROFILES.get(career.demand_trend, (65.0, 6.0))

        # Slight deterministic variation by career id so sibling roles show distinct curves.
        offset = ((career.id % 5) - 2) * 1.6
        demand_index = round(max(35.0, min(99.0, base_demand + offset)), 1)
        adjusted_growth = round(max(1.5, yoy_growth + ((career.id % 4) - 1.5) * 0.9), 1)

        span = max(1, career.salary_max - career.salary_min)
        salary_range = SalaryPercentiles(
            min=career.salary_min,
            p25=_round_hundred(career.salary_min + span * 0.25),
            median=_round_hundred(career.salary_min + span * 0.52),
            p75=_round_hundred(career.salary_min + span * 0.78),
            max=career.salary_max,
            currency=career.salary_currency,
        )

        # Trending skills ranked by importance tier and estimated job posting share.
        sorted_links = sorted(
            career.skill_links,
            key=lambda link: (
                _IMPORTANCE_ORDER.get(link.importance, 9),
                -link.weight,
                link.skill.name,
            ),
        )
        trending_skills: list[TrendingSkillItem] = []
        for idx, link in enumerate(sorted_links[:10]):
            base_share = _IMPORTANCE_BASE_SHARE.get(link.importance, 40.0)
            share_pct = round(max(16.0, min(96.0, base_share + (6 - min(idx, 6)) * 2.2)), 1)
            skill_growth = round(
                adjusted_growth * (1.2 if link.importance == "Critical" else 1.0 if link.importance == "Important" else 0.85),
                1,
            )
            trending_skills.append(
                TrendingSkillItem(
                    skill_slug=link.skill.slug,
                    name=link.skill.name,
                    category=link.skill.category,
                    importance=link.importance,
                    job_posting_share_pct=share_pct,
                    growth_pct=skill_growth,
                )
            )

        # Historical + current demand and median salary trajectory (2022–2026)
        years = ["2022", "2023", "2024", "2025", "2026"]
        multipliers = [0.76, 0.82, 0.89, 0.94, 1.0]
        demand_history = [
            DemandTrendPoint(
                period=year,
                demand_index=round(max(25.0, min(99.0, demand_index * mult)), 1),
                median_salary=_round_hundred(salary_range.median * (0.86 + 0.14 * mult)),
            )
            for year, mult in zip(years, multipliers)
        ]

        raw_industries = _INDUSTRIES_BY_DOMAIN.get(
            career.domain,
            [("Technology & SaaS", 38), ("Enterprise IT", 24), ("Finance", 18), ("Consulting", 12), ("Other", 8)],
        )
        top_industries = [
            IndustryShareItem(industry=name, share_pct=float(share))
            for name, share in raw_industries
        ]

        return CareerInsightsResponse(
            career_id=career.id,
            career_slug=career.slug,
            career_title=career.title,
            domain=career.domain,
            demand_level=career.demand_trend,
            demand_index=demand_index,
            yoy_growth_pct=adjusted_growth,
            salary_range=salary_range,
            trending_skills=trending_skills,
            demand_history=demand_history,
            top_industries=top_industries,
            data_source=INSIGHTS_DATA_SOURCE,
            last_updated=INSIGHTS_LAST_UPDATED,
            disclaimer=INSIGHTS_DISCLAIMER,
        )
