import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Loader2,
  Map,
  Target,
  XCircle,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import {
  ApiError,
  fetchCareers,
  fetchDetailedSkillGap,
  fetchMyRecommendations,
  type CareerSummary,
  type DetailedSkillGapItem,
  type DetailedSkillGapResponse,
} from "../services/api";

const IMPORTANCE_BADGE: Record<string, string> = {
  Critical: "bg-rose-100 text-rose-700 dark:bg-rose-500/20 dark:text-rose-300",
  Important: "bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300",
  "Nice-to-have": "bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200",
};

function readinessColor(score: number): string {
  if (score >= 85) return "#10b981"; // emerald-500
  if (score >= 65) return "#0ea5e9"; // sky-500
  if (score >= 40) return "#f59e0b"; // amber-500
  return "#ef4444"; // red-500
}

function ReadinessGauge({ score, label }: { score: number; label: string }) {
  const radius = 84;
  const strokeWidth = 16;
  const circumference = Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const dashOffset = circumference * (1 - clamped / 100);
  const strokeColor = readinessColor(clamped);

  return (
    <div className="flex flex-col items-center">
      <svg
        viewBox="0 0 210 120"
        className="w-full max-w-[240px]"
        role="img"
        aria-label={`Readiness score ${clamped.toFixed(1)} percent, ${label}`}
      >
        <path
          d="M 21 105 A 84 84 0 0 1 189 105"
          fill="none"
          stroke="currentColor"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          className="text-slate-200 dark:text-slate-800"
        />
        <path
          d="M 21 105 A 84 84 0 0 1 189 105"
          fill="none"
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          style={{ transition: "stroke-dashoffset 600ms ease-out" }}
        />
        <text
          x="105"
          y="88"
          textAnchor="middle"
          className="fill-slate-900 font-mono text-4xl font-bold dark:fill-white"
        >
          {clamped.toFixed(0)}%
        </text>
        <text
          x="105"
          y="110"
          textAnchor="middle"
          className="fill-slate-500 text-xs font-semibold uppercase tracking-wider dark:fill-slate-400"
        >
          {label}
        </text>
      </svg>
    </div>
  );
}

function SkillListCard({
  title,
  items,
  emptyText,
  tone,
}: {
  title: string;
  items: DetailedSkillGapItem[];
  emptyText: string;
  tone: "matched" | "weak" | "missing";
}) {
  const styles = {
    matched: {
      border: "border-emerald-200 dark:border-emerald-500/30",
      headerBg: "bg-emerald-50 dark:bg-emerald-500/10",
      titleText: "text-emerald-900 dark:text-emerald-200",
      Icon: CheckCircle2,
      iconColor: "text-emerald-600 dark:text-emerald-400",
    },
    weak: {
      border: "border-amber-200 dark:border-amber-500/30",
      headerBg: "bg-amber-50 dark:bg-amber-500/10",
      titleText: "text-amber-900 dark:text-amber-200",
      Icon: AlertTriangle,
      iconColor: "text-amber-600 dark:text-amber-400",
    },
    missing: {
      border: "border-rose-200 dark:border-rose-500/30",
      headerBg: "bg-rose-50 dark:bg-rose-500/10",
      titleText: "text-rose-900 dark:text-rose-200",
      Icon: XCircle,
      iconColor: "text-rose-600 dark:text-rose-400",
    },
  }[tone];

  const Icon = styles.Icon;

  return (
    <section
      className={`overflow-hidden rounded-2xl border bg-white shadow-sm dark:bg-slate-900/70 ${styles.border}`}
    >
      <div className={`flex items-center justify-between px-4 py-3 ${styles.headerBg}`}>
        <h3 className={`flex items-center gap-2 text-sm font-semibold ${styles.titleText}`}>
          <Icon className={`h-4 w-4 ${styles.iconColor}`} aria-hidden="true" />
          {title}
        </h3>
        <span className={`font-mono text-xs font-bold ${styles.titleText}`}>
          {items.length}
        </span>
      </div>

      {items.length === 0 ? (
        <p className="px-4 py-6 text-center text-xs text-slate-500 dark:text-slate-400">
          {emptyText}
        </p>
      ) : (
        <ul className="divide-y divide-slate-100 dark:divide-slate-800">
          {items.map((item) => (
            <li key={item.slug} className="space-y-1.5 px-4 py-3">
              <div className="flex items-start justify-between gap-2">
                <span className="text-sm font-medium text-slate-900 dark:text-white">
                  {item.name}
                </span>
                <span
                  className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${IMPORTANCE_BADGE[item.importance]}`}
                >
                  {item.importance}
                </span>
              </div>
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>
                  Current <strong className="font-mono text-slate-700 dark:text-slate-200">{item.current_level}</strong> / Target{" "}
                  <strong className="font-mono text-slate-700 dark:text-slate-200">{item.required_level}</strong>
                </span>
                {item.gap > 0 && (
                  <span className="font-medium text-amber-700 dark:text-amber-300">
                    +{item.gap} level{item.gap > 1 ? "s" : ""} needed
                  </span>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function SkillGapPage() {
  const { careerId } = useParams<{ careerId?: string }>();
  const { token } = useAuth();
  const { theme } = useTheme();
  const navigate = useNavigate();

  const [careers, setCareers] = useState<CareerSummary[]>([]);
  const [selectedSlug, setSelectedSlug] = useState<string>(careerId || "");
  const [report, setReport] = useState<DetailedSkillGapResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Load careers catalog + default selection (route param or student's #1 match)
  useEffect(() => {
    const controller = new AbortController();
    fetchCareers({}, controller.signal)
      .then(async (list) => {
        setCareers(list);
        if (careerId) {
          setSelectedSlug(careerId);
          return;
        }
        if (token) {
          try {
            const recs = await fetchMyRecommendations(token, 1, controller.signal);
            if (recs.recommendations.length > 0) {
              setSelectedSlug(recs.recommendations[0].career_slug);
              return;
            }
          } catch {
            // Fall back to first catalog career.
          }
        }
        if (list.length > 0) {
          setSelectedSlug(list[0].slug);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setError("Could not load careers for skill-gap analysis.");
        }
      });
    return () => controller.abort();
  }, [careerId, token]);

  // Fetch detailed gap report whenever selected career changes
  useEffect(() => {
    if (!token || !selectedSlug) {
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    fetchDetailedSkillGap(token, selectedSlug, controller.signal)
      .then((res) => setReport(res))
      .catch((err) => {
        if (!controller.signal.aborted) {
          setReport(null);
          setError(
            err instanceof ApiError ? err.message : "Failed to compute skill-gap analysis.",
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [token, selectedSlug]);

  const chartData = useMemo(() => {
    if (!report) return [];
    return report.all_skills.map((item) => ({
      name: item.name.length > 14 ? `${item.name.slice(0, 12)}…` : item.name,
      fullName: item.name,
      Required: item.required_level,
      Current: item.current_level,
      importance: item.importance,
    }));
  }, [report]);

  const isDark = theme === "dark";
  const gridColor = isDark ? "#334155" : "#e2e8f0";
  const tickColor = isDark ? "#94a3b8" : "#475569";

  const handleCareerChange = (nextSlug: string) => {
    setSelectedSlug(nextSlug);
    navigate(`/skill-gap/${nextSlug}`, { replace: true });
  };

  return (
    <div className="space-y-8">
      {/* Header & Career Picker */}
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
            <BarChart3 className="h-3.5 w-3.5" aria-hidden="true" />
            Readiness &amp; Gap Analysis
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Skill Gap Analysis
          </h1>
          <p className="max-w-2xl text-sm text-slate-600 sm:text-base dark:text-slate-400">
            Compare your self-rated skills against target proficiency levels weighted by Critical,
            Important, and Nice-to-have tiers.
          </p>
        </div>

        <div className="w-full sm:w-72">
          <label
            htmlFor="skill-gap-career"
            className="block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
          >
            Target Career
          </label>
          <select
            id="skill-gap-career"
            value={report?.career_slug || selectedSlug}
            onChange={(event) => handleCareerChange(event.target.value)}
            className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-900 shadow-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          >
            {careers.map((career) => (
              <option key={career.slug} value={career.slug}>
                {career.title} ({career.domain})
              </option>
            ))}
          </select>
        </div>
      </section>

      {loading && (
        <div className="flex min-h-[260px] flex-col items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900/60">
          <Loader2 className="h-6 w-6 animate-spin text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Calculating weighted readiness score...
          </p>
        </div>
      )}

      {error && !loading && (
        <div className="flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {!loading && !error && report && (
        <>
          {/* Top Overview: Gauge + Summary + CTA */}
          <section className="grid gap-6 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:grid-cols-3 lg:items-center dark:border-slate-800 dark:bg-slate-900/70">
            <ReadinessGauge score={report.readiness_score} label={report.readiness_label} />

            <div className="space-y-4 lg:col-span-2">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-indigo-600 dark:text-indigo-400">
                  {report.domain}
                </p>
                <h2 className="mt-0.5 text-2xl font-bold text-slate-900 dark:text-white">
                  {report.career_title}
                </h2>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">
                  {report.explanation}
                </p>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div className="rounded-xl bg-emerald-50 p-3 text-center dark:bg-emerald-500/10">
                  <p className="font-mono text-2xl font-bold text-emerald-700 dark:text-emerald-300">
                    {report.matched_skills.length}
                  </p>
                  <p className="text-xs font-medium text-emerald-800 dark:text-emerald-200">
                    Matched
                  </p>
                </div>
                <div className="rounded-xl bg-amber-50 p-3 text-center dark:bg-amber-500/10">
                  <p className="font-mono text-2xl font-bold text-amber-700 dark:text-amber-300">
                    {report.weak_skills.length}
                  </p>
                  <p className="text-xs font-medium text-amber-800 dark:text-amber-200">
                    Weak
                  </p>
                </div>
                <div className="rounded-xl bg-rose-50 p-3 text-center dark:bg-rose-500/10">
                  <p className="font-mono text-2xl font-bold text-rose-700 dark:text-rose-300">
                    {report.missing_skills.length}
                  </p>
                  <p className="text-xs font-medium text-rose-800 dark:text-rose-200">
                    Missing
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button
                  type="button"
                  onClick={() => navigate(`/roadmap?career=${encodeURIComponent(report.career_slug)}`)}
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-indigo-700 dark:bg-indigo-500 dark:hover:bg-indigo-400"
                >
                  <Map className="h-4 w-4" aria-hidden="true" />
                  Generate my roadmap
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </button>
                <Link
                  to="/onboarding"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
                >
                  Update my skills
                </Link>
              </div>
            </div>
          </section>

          {/* Priority Queue */}
          {report.priority_order.length > 0 && (
            <section className="rounded-2xl border border-indigo-200 bg-indigo-50/60 p-5 dark:border-indigo-500/30 dark:bg-indigo-500/10">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-indigo-950 dark:text-indigo-200">
                <Target className="h-4 w-4 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
                Highest-Priority Skills to Learn First
              </h3>
              <div className="mt-3 flex flex-wrap gap-2">
                {report.priority_order.slice(0, 6).map((item, idx) => (
                  <span
                    key={item.slug}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 shadow-sm dark:border-indigo-500/30 dark:bg-slate-900 dark:text-slate-200"
                  >
                    <span className="font-mono font-bold text-indigo-600 dark:text-indigo-400">
                      #{idx + 1}
                    </span>
                    {item.name}
                    <span className="text-[10px] text-slate-400">
                      ({item.importance} · +{item.gap})
                    </span>
                  </span>
                ))}
              </div>
            </section>
          )}

          {/* Recharts Bar Chart: Required vs Current Level */}
          <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
            <div className="mb-4">
              <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
                Required vs. Current Skill Level (0–5)
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Target expectations: Critical = 4, Important = 3, Nice-to-have = 2
              </p>
            </div>

            <div className="h-[340px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={chartData}
                  margin={{ top: 10, right: 20, left: 0, bottom: 56 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                  <XAxis
                    dataKey="name"
                    angle={-35}
                    textAnchor="end"
                    interval={0}
                    tick={{ fill: tickColor, fontSize: 11 }}
                    height={64}
                  />
                  <YAxis
                    domain={[0, 5]}
                    ticks={[0, 1, 2, 3, 4, 5]}
                    tick={{ fill: tickColor, fontSize: 11 }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: isDark ? "#0f172a" : "#ffffff",
                      borderColor: isDark ? "#334155" : "#e2e8f0",
                      borderRadius: "12px",
                      fontSize: "12px",
                      color: isDark ? "#f8fafc" : "#0f172a",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Bar
                    dataKey="Required"
                    fill={isDark ? "#64748b" : "#cbd5e1"}
                    radius={[6, 6, 0, 0]}
                  />
                  <Bar
                    dataKey="Current"
                    fill={isDark ? "#818cf8" : "#4f46e5"}
                    radius={[6, 6, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>

          {/* Color-coded Matched / Weak / Missing Lists */}
          <div className="grid gap-5 lg:grid-cols-3">
            <SkillListCard
              title="Matched Skills"
              items={report.matched_skills}
              emptyText="No skills currently meet target proficiency yet."
              tone="matched"
            />
            <SkillListCard
              title="Weak Skills"
              items={report.weak_skills}
              emptyText="No partially covered skills below target level."
              tone="weak"
            />
            <SkillListCard
              title="Missing Skills"
              items={report.missing_skills}
              emptyText="Amazing — no required skills are missing!"
              tone="missing"
            />
          </div>
        </>
      )}
    </div>
  );
}
