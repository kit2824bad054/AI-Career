import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Cpu,
  DollarSign,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  ApiError,
  fetchMyRecommendations,
  formatSalaryRange,
  type RecommendationListResponse,
} from "../services/api";

function demandBadgeClass(trend: string): string {
  const low = trend.toLowerCase();
  if (low.includes("very high")) {
    return "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300";
  }
  if (low.includes("high")) {
    return "bg-sky-50 text-sky-700 dark:bg-sky-500/15 dark:text-sky-300";
  }
  return "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300";
}

function ScoreBar({ label, score, weightPct }: { label: string; score: number; weightPct: number }) {
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-[11px]">
        <span className="font-medium text-slate-600 dark:text-slate-400">
          {label} <span className="text-slate-400">({weightPct}%)</span>
        </span>
        <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">
          {score.toFixed(0)}%
        </span>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
        <div
          className="h-full rounded-full bg-gradient-to-r from-indigo-600 to-sky-500 transition-all duration-300"
          style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
        />
      </div>
    </div>
  );
}

export function RecommendationsPage() {
  const { token, profile } = useAuth();
  const [data, setData] = useState<RecommendationListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const hasProfileSignal = Boolean(
    (profile?.skills && profile.skills.length > 0) ||
      (profile?.interests && profile.interests.length > 0) ||
      profile?.career_goals,
  );

  const loadRecommendations = useCallback(
    async (signal?: AbortSignal) => {
      if (!token) return;
      setLoading(true);
      setError(null);
      try {
        const res = await fetchMyRecommendations(token, 5, signal);
        setData(res);
      } catch (err) {
        if (!signal?.aborted) {
          setError(
            err instanceof ApiError
              ? err.message
              : "Could not load career recommendations right now.",
          );
        }
      } finally {
        if (!signal?.aborted) {
          setLoading(false);
        }
      }
    },
    [token],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadRecommendations(controller.signal);
    return () => controller.abort();
  }, [loadRecommendations]);

  return (
    <div className="space-y-8">
      {/* Header */}
      <section className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Explainable Top 5 Matches
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Your Career Recommendations
          </h1>
          <p className="max-w-2xl text-sm text-slate-600 sm:text-base dark:text-slate-400">
            Ranked strictly using your skills, interests, academic background, and goals — never
            gender, religion, caste, or location.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadRecommendations()}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
            Refresh
          </button>
          <Link
            to="/onboarding"
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700 dark:bg-indigo-500 dark:hover:bg-indigo-400"
          >
            Update Profile
          </Link>
        </div>
      </section>

      {/* Scoring Weights & Engine Bar */}
      {data && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-3.5 text-xs shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
          <div className="flex flex-wrap items-center gap-3 text-slate-600 dark:text-slate-300">
            <span className="font-semibold text-slate-900 dark:text-white">Formula:</span>
            <span>Skills {Math.round((data.weights.skills ?? 0.5) * 100)}%</span>
            <span>·</span>
            <span>Interests {Math.round((data.weights.interests ?? 0.25) * 100)}%</span>
            <span>·</span>
            <span>Academics {Math.round((data.weights.academics ?? 0.15) * 100)}%</span>
            <span>·</span>
            <span>Goals {Math.round((data.weights.goals ?? 0.1) * 100)}%</span>
          </div>
          <div className="flex items-center gap-3 text-slate-500 dark:text-slate-400">
            <span className="inline-flex items-center gap-1">
              <Cpu className="h-3.5 w-3.5 text-indigo-500" aria-hidden="true" />
              {data.engine_used}
            </span>
            <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              {data.cache_hit ? "Cached vectors" : `${data.total_careers_evaluated} careers scored`}
            </span>
          </div>
        </div>
      )}

      {!hasProfileSignal && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200">
          Your profile is still sparse.{" "}
          <Link to="/onboarding" className="font-semibold underline">
            Complete onboarding
          </Link>{" "}
          with your skills, interests, and goals for sharply tailored career matches.
        </div>
      )}

      {loading && (
        <div className="flex min-h-[240px] flex-col items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900/60">
          <Loader2 className="h-6 w-6 animate-spin text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Computing semantic matches across all careers...
          </p>
        </div>
      )}

      {error && !loading && (
        <div className="flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {!loading && !error && data && (
        <div className="space-y-5">
          {data.recommendations.map((rec) => {
            const weights = rec.score_breakdown.weights;
            return (
              <article
                key={rec.career_slug}
                className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm transition-shadow hover:shadow-md dark:border-slate-800 dark:bg-slate-900/70"
              >
                <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
                  {/* Left Info */}
                  <div className="flex-1 space-y-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex items-center gap-3">
                        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-sm font-bold text-white shadow-sm dark:bg-indigo-500">
                          #{rec.rank}
                        </span>
                        <div>
                          <p className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
                            {rec.domain}
                          </p>
                          <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                            {rec.career_title}
                          </h2>
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        <span className="rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-600 px-3.5 py-1.5 font-mono text-sm font-bold text-white shadow-sm">
                          {rec.match_score.toFixed(1)}% match
                        </span>
                      </div>
                    </div>

                    {/* One-line Why This? */}
                    <p className="rounded-xl border border-indigo-100 bg-indigo-50/70 px-4 py-2.5 text-sm font-medium text-indigo-900 dark:border-indigo-500/25 dark:bg-indigo-500/10 dark:text-indigo-200">
                      <span className="mr-1.5 font-bold">Why this?</span>
                      {rec.why_this}
                    </p>

                    {/* Demand & Salary metadata */}
                    <div className="flex flex-wrap items-center gap-3 text-xs font-medium">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-3 py-1 ${demandBadgeClass(rec.demand_trend)}`}
                      >
                        <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                        {rec.demand_trend}
                      </span>
                      <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-3 py-1 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                        <DollarSign className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
                        {formatSalaryRange(rec.salary_min, rec.salary_max, rec.salary_currency)} / yr
                      </span>
                    </div>

                    {/* Strengths */}
                    {rec.strengths.length > 0 && (
                      <ul className="grid gap-1.5 sm:grid-cols-2">
                        {rec.strengths.slice(0, 4).map((strength) => (
                          <li
                            key={strength}
                            className="flex items-start gap-2 text-xs text-slate-600 dark:text-slate-300"
                          >
                            <CheckCircle2
                              className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400"
                              aria-hidden="true"
                            />
                            <span>{strength}</span>
                          </li>
                        ))}
                      </ul>
                    )}

                    {/* Matched skills & interests */}
                    <div className="flex flex-wrap gap-1.5">
                      {rec.matched_skills.slice(0, 5).map((skill) => (
                        <span
                          key={skill.slug}
                          className="rounded-lg bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300"
                        >
                          ✓ {skill.name}
                        </span>
                      ))}
                      {rec.matching_interests.slice(0, 3).map((interest) => (
                        <span
                          key={interest}
                          className="rounded-lg bg-sky-50 px-2.5 py-1 text-[11px] font-medium capitalize text-sky-700 dark:bg-sky-500/10 dark:text-sky-300"
                        >
                          ★ {interest}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Right Breakdown & CTA */}
                  <div className="flex w-full flex-col justify-between gap-4 rounded-2xl border border-slate-100 bg-slate-50/80 p-4 lg:w-64 dark:border-slate-800 dark:bg-slate-800/40">
                    <div className="space-y-2.5">
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                        Score Breakdown
                      </p>
                      <ScoreBar
                        label="Skills"
                        score={rec.score_breakdown.skills_score}
                        weightPct={Math.round((weights.skills ?? 0.5) * 100)}
                      />
                      <ScoreBar
                        label="Interests"
                        score={rec.score_breakdown.interests_score}
                        weightPct={Math.round((weights.interests ?? 0.25) * 100)}
                      />
                      <ScoreBar
                        label="Academics"
                        score={rec.score_breakdown.academics_score}
                        weightPct={Math.round((weights.academics ?? 0.15) * 100)}
                      />
                      <ScoreBar
                        label="Goals"
                        score={rec.score_breakdown.goals_score}
                        weightPct={Math.round((weights.goals ?? 0.1) * 100)}
                      />
                    </div>

                    <div className="space-y-2">
                      <Link
                        to={`/skill-gap/${rec.career_slug}`}
                        className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-indigo-700 dark:bg-indigo-500 dark:hover:bg-indigo-400"
                      >
                        Analyze Skill Gap
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                      <Link
                        to={`/careers/${rec.career_slug}`}
                        className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
                      >
                        View Career Details
                      </Link>
                    </div>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
