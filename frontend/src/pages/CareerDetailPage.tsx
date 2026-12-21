import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  DollarSign,
  GraduationCap,
  Loader2,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  ApiError,
  fetchCareerDetail,
  fetchSkillGap,
  formatSalaryRange,
  type CareerDetail,
  type SkillGapAnalysisResponse,
} from "../services/api";

const IMPORTANCE_STYLES: Record<string, string> = {
  Critical: "bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:text-rose-300 dark:border-rose-500/30",
  Important: "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-500/30",
  "Nice-to-have": "bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700",
};

export function CareerDetailPage() {
  const { slug = "" } = useParams<{ slug: string }>();
  const { token, isAuthenticated } = useAuth();

  const [career, setCareer] = useState<CareerDetail | null>(null);
  const [gap, setGap] = useState<SkillGapAnalysisResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    Promise.all([
      fetchCareerDetail(slug, controller.signal),
      isAuthenticated && token
        ? fetchSkillGap(token, slug, controller.signal).catch(() => null)
        : Promise.resolve(null),
    ])
      .then(([detail, skillGap]) => {
        setCareer(detail);
        setGap(skillGap);
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setError(
            err instanceof ApiError ? err.message : "Could not load career details.",
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [slug, token, isAuthenticated]);

  if (loading) {
    return (
      <div className="flex min-h-[45vh] flex-col items-center justify-center gap-3">
        <Loader2 className="h-6 w-6 animate-spin text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
        <p className="text-sm text-slate-500 dark:text-slate-400">Loading career profile...</p>
      </div>
    );
  }

  if (error || !career) {
    return (
      <div className="space-y-4 rounded-3xl border border-rose-200 bg-rose-50 p-8 text-center dark:border-rose-500/30 dark:bg-rose-500/10">
        <AlertCircle className="mx-auto h-8 w-8 text-rose-600 dark:text-rose-400" aria-hidden="true" />
        <h1 className="text-xl font-bold text-rose-900 dark:text-rose-200">
          Career not found
        </h1>
        <p className="text-sm text-rose-800/80 dark:text-rose-300/80">{error}</p>
        <Link
          to="/explore"
          className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 dark:bg-indigo-500"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to Explore
        </Link>
      </div>
    );
  }

  const matchedSlugs = new Set((gap?.matched_skills || []).map((s) => s.slug));
  const grouped = {
    Critical: career.required_skills.filter((s) => s.importance === "Critical"),
    Important: career.required_skills.filter((s) => s.importance === "Important"),
    "Nice-to-have": career.required_skills.filter((s) => s.importance === "Nice-to-have"),
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <Link
          to={isAuthenticated ? "/recommendations" : "/explore"}
          className="inline-flex items-center gap-1.5 font-medium text-slate-600 hover:text-indigo-600 dark:text-slate-300 dark:hover:text-indigo-400"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          {isAuthenticated ? "Back to Recommendations" : "Back to Explore"}
        </Link>
      </div>

      {/* Hero Header */}
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8 dark:border-slate-800 dark:bg-slate-900/70">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-indigo-600 dark:text-indigo-400">
              {career.domain}
            </p>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl dark:text-white">
              {career.title}
            </h1>
            <p className="text-base leading-relaxed text-slate-600 dark:text-slate-300">
              {career.description}
            </p>
          </div>

          <div className="flex flex-col items-stretch gap-2.5 sm:items-end">
            {gap && (
              <div className="rounded-2xl bg-gradient-to-br from-indigo-600 to-sky-500 px-5 py-4 text-center text-white shadow-sm">
                <p className="text-xs font-medium uppercase tracking-wide opacity-90">Your Match</p>
                <p className="mt-0.5 font-mono text-3xl font-bold">{gap.match_score.toFixed(1)}%</p>
                <p className="mt-1 text-[11px] opacity-90">
                  {gap.matched_count}/{gap.matched_count + gap.missing_count} skills matched
                </p>
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              <Link
                to={`/skill-gap/${career.slug}`}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-slate-700 dark:bg-indigo-500 dark:hover:bg-indigo-400"
              >
                <Target className="h-3.5 w-3.5" aria-hidden="true" />
                Analyze Skill Gap
              </Link>
              <Link
                to={`/insights/${career.slug}`}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                Market Insights
              </Link>
            </div>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap gap-3 text-sm font-medium">
          <span className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-50 px-3.5 py-2 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">
            <TrendingUp className="h-4 w-4" aria-hidden="true" />
            {career.demand_trend}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-xl bg-slate-100 px-3.5 py-2 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
            <DollarSign className="h-4 w-4 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
            {formatSalaryRange(career.salary_min, career.salary_max, career.salary_currency)} / yr
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-xl bg-slate-100 px-3.5 py-2 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
            <GraduationCap className="h-4 w-4 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
            {career.typical_education}
          </span>
        </div>
      </section>

      {/* Personalized Explainability Card */}
      {gap ? (
        <section className="rounded-2xl border border-indigo-200 bg-indigo-50/60 p-6 dark:border-indigo-500/30 dark:bg-indigo-500/10">
          <h2 className="flex items-center gap-2 text-lg font-semibold text-indigo-950 dark:text-indigo-200">
            <Sparkles className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
            Why This Career Fits You
          </h2>
          <p className="mt-2 text-sm font-medium text-indigo-900 dark:text-indigo-100">
            {gap.why_this}
          </p>

          <div className="mt-5 grid gap-3 sm:grid-cols-4">
            {[
              { label: "Skills (50%)", val: gap.score_breakdown.skills_score },
              { label: "Interests (25%)", val: gap.score_breakdown.interests_score },
              { label: "Academics (15%)", val: gap.score_breakdown.academics_score },
              { label: "Goals (10%)", val: gap.score_breakdown.goals_score },
            ].map((item) => (
              <div
                key={item.label}
                className="rounded-xl border border-white/70 bg-white/80 p-3 dark:border-slate-700 dark:bg-slate-900/70"
              >
                <p className="text-xs text-slate-500 dark:text-slate-400">{item.label}</p>
                <p className="mt-1 font-mono text-xl font-bold text-slate-900 dark:text-white">
                  {item.val.toFixed(0)}%
                </p>
              </div>
            ))}
          </div>

          {gap.strengths.length > 0 && (
            <div className="mt-5">
              <p className="text-xs font-semibold uppercase tracking-wide text-indigo-800 dark:text-indigo-300">
                Your Strengths for This Role
              </p>
              <ul className="mt-2 grid gap-2 sm:grid-cols-2">
                {gap.strengths.map((strength) => (
                  <li
                    key={strength}
                    className="flex items-start gap-2 text-sm text-indigo-950 dark:text-indigo-100"
                  >
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400"
                      aria-hidden="true"
                    />
                    <span>{strength}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {gap.next_priority_skills.length > 0 && (
            <div className="mt-5 border-t border-indigo-200/70 pt-4 dark:border-indigo-500/20">
              <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-indigo-800 dark:text-indigo-300">
                <Target className="h-3.5 w-3.5" aria-hidden="true" />
                Top Skills to Learn Next
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                {gap.next_priority_skills.map((skill) => (
                  <span
                    key={skill.slug}
                    className="rounded-lg border border-amber-200 bg-white px-2.5 py-1 text-xs font-medium text-amber-800 dark:border-amber-500/30 dark:bg-slate-900 dark:text-amber-300"
                  >
                    {skill.name} ({skill.importance})
                  </span>
                ))}
              </div>
            </div>
          )}
        </section>
      ) : (
        !isAuthenticated && (
          <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-indigo-200 bg-indigo-50/70 p-5 dark:border-indigo-500/30 dark:bg-indigo-500/10">
            <p className="text-sm text-indigo-900 dark:text-indigo-200">
              Sign in to see your personal match percentage, strengths, and exact skill-gap analysis for{" "}
              <strong>{career.title}</strong>.
            </p>
            <Link
              to="/login"
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 dark:bg-indigo-500"
            >
              Sign in
            </Link>
          </section>
        )
      )}

      {/* Required Skills by Importance */}
      <section className="space-y-5">
        <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
          Required Skills ({career.required_skill_count})
        </h2>
        <div className="grid gap-5 md:grid-cols-3">
          {(["Critical", "Important", "Nice-to-have"] as const).map((tier) => (
            <div
              key={tier}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/70"
            >
              <span
                className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${IMPORTANCE_STYLES[tier]}`}
              >
                {tier}
              </span>
              <ul className="mt-4 space-y-2.5">
                {grouped[tier].map((skill) => {
                  const hasSkill = matchedSlugs.has(skill.skill_slug);
                  return (
                    <li
                      key={skill.skill_slug}
                      className="flex items-center justify-between gap-2 text-sm"
                    >
                      <span
                        className={
                          hasSkill
                            ? "font-medium text-emerald-700 dark:text-emerald-300"
                            : "text-slate-700 dark:text-slate-300"
                        }
                      >
                        {hasSkill ? "✓ " : ""}
                        {skill.skill_name}
                      </span>
                      <span className="text-[11px] text-slate-400">{skill.category}</span>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {/* Related Interests */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Related Interests
        </h2>
        <div className="mt-3 flex flex-wrap gap-2">
          {career.related_interests.map((interest) => {
            const matched = gap?.matching_interests.some(
              (m) => m.toLowerCase() === interest.toLowerCase(),
            );
            return (
              <span
                key={interest}
                className={`rounded-full px-3 py-1 text-xs font-medium capitalize ${
                  matched
                    ? "bg-sky-600 text-white dark:bg-sky-500"
                    : "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                }`}
              >
                {matched ? "★ " : ""}
                {interest}
              </span>
            );
          })}
        </div>
      </section>
    </div>
  );
}
