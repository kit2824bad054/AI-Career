import {
  AlertCircle,
  ArrowRight,
  BarChart3,
  Calendar,
  Database,
  DollarSign,
  Loader2,
  TrendingUp,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useTheme } from "../context/ThemeContext";
import {
  ApiError,
  fetchCareerInsights,
  fetchCareers,
  formatSalaryRange,
  type CareerInsights,
  type CareerSummary,
} from "../services/api";

export function InsightsPage() {
  const { careerId } = useParams<{ careerId?: string }>();
  const { theme } = useTheme();
  const navigate = useNavigate();

  const [careers, setCareers] = useState<CareerSummary[]>([]);
  const [selectedSlug, setSelectedSlug] = useState(careerId || "");
  const [insights, setInsights] = useState<CareerInsights | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchCareers({}, controller.signal)
      .then((list) => {
        setCareers(list);
        if (careerId) {
          setSelectedSlug(careerId);
        } else if (list.length > 0) {
          const preferred = list.find((c) => c.slug === "data-scientist") || list[0];
          setSelectedSlug(preferred.slug);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setError("Could not load career catalog.");
        }
      });
    return () => controller.abort();
  }, [careerId]);

  useEffect(() => {
    if (!selectedSlug) return;
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    fetchCareerInsights(selectedSlug, controller.signal)
      .then((data) => setInsights(data))
      .catch((err) => {
        if (!controller.signal.aborted) {
          setInsights(null);
          setError(
            err instanceof ApiError ? err.message : "Failed to load market insights.",
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [selectedSlug]);

  const isDark = theme === "dark";
  const gridColor = isDark ? "#334155" : "#e2e8f0";
  const tickColor = isDark ? "#94a3b8" : "#475569";

  return (
    <div className="space-y-8">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">
            <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
            Market Intelligence
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Career Market Insights
          </h1>
          <p className="max-w-2xl text-sm text-slate-600 sm:text-base dark:text-slate-400">
            Explore hiring demand trajectories, compensation percentiles, trending skills, and top
            employing industries.
          </p>
        </div>

        <div className="w-full sm:w-72">
          <label
            htmlFor="insights-career"
            className="block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
          >
            Career
          </label>
          <select
            id="insights-career"
            value={insights?.career_slug || selectedSlug}
            onChange={(event) => {
              const slug = event.target.value;
              setSelectedSlug(slug);
              navigate(`/insights/${slug}`, { replace: true });
            }}
            className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-900 shadow-sm dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          >
            {careers.map((career) => (
              <option key={career.slug} value={career.slug}>
                {career.title}
              </option>
            ))}
          </select>
        </div>
      </section>

      {loading && (
        <div className="flex min-h-[260px] flex-col items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900/60">
          <Loader2 className="h-6 w-6 animate-spin text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <p className="text-sm text-slate-500 dark:text-slate-400">Loading market benchmarks...</p>
        </div>
      )}

      {error && !loading && (
        <div className="flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {!loading && !error && insights && (
        <>
          {/* KPI Row */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Demand Level</p>
              <p className="mt-1 text-xl font-bold text-emerald-600 dark:text-emerald-400">
                {insights.demand_level}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Index: {insights.demand_index}/100
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Median Salary</p>
              <p className="mt-1 font-mono text-xl font-bold text-slate-900 dark:text-white">
                {formatSalaryRange(insights.salary_range.median, insights.salary_range.median, insights.salary_range.currency).split(" – ")[0]}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Range: {formatSalaryRange(insights.salary_range.min, insights.salary_range.max, insights.salary_range.currency)}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Est. YoY Growth</p>
              <p className="mt-1 font-mono text-xl font-bold text-sky-600 dark:text-sky-400">
                +{insights.yoy_growth_pct}%
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{insights.domain}</p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Top Skills Tracked</p>
              <p className="mt-1 font-mono text-xl font-bold text-indigo-600 dark:text-indigo-400">
                {insights.trending_skills.length}
              </p>
              <Link
                to={`/skill-gap/${insights.career_slug}`}
                className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
              >
                Check my gap <ArrowRight className="h-3 w-3" aria-hidden="true" />
              </Link>
            </div>
          </div>

          {/* Data Source & Last Updated Banner */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-slate-50 px-5 py-3 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-900/50 dark:text-slate-300">
            <span className="inline-flex items-center gap-1.5">
              <Database className="h-3.5 w-3.5 text-indigo-500" aria-hidden="true" />
              <strong>Source:</strong> {insights.data_source}
            </span>
            <span className="inline-flex items-center gap-1.5 font-medium">
              <Calendar className="h-3.5 w-3.5 text-emerald-500" aria-hidden="true" />
              Last updated: {insights.last_updated}
            </span>
          </div>

          {/* Charts Grid */}
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Demand Trend Area Chart */}
            <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
                <TrendingUp className="h-4 w-4 text-emerald-500" aria-hidden="true" />
                Demand Index Trajectory (2022–2026)
              </h2>
              <div className="mt-4 h-[260px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={insights.demand_history} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                    <defs>
                      <linearGradient id="demandGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#4f46e5" stopOpacity={0.35} />
                        <stop offset="95%" stopColor="#4f46e5" stopOpacity={0.02} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                    <XAxis dataKey="period" tick={{ fill: tickColor, fontSize: 12 }} />
                    <YAxis domain={[0, 100]} tick={{ fill: tickColor, fontSize: 12 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: isDark ? "#0f172a" : "#ffffff",
                        borderColor: isDark ? "#334155" : "#e2e8f0",
                        borderRadius: "12px",
                        fontSize: "12px",
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="demand_index"
                      name="Demand Index"
                      stroke="#4f46e5"
                      strokeWidth={2.5}
                      fill="url(#demandGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </section>

            {/* Trending Skills Share Bar Chart */}
            <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
                <BarChart3 className="h-4 w-4 text-indigo-500" aria-hidden="true" />
                Trending Skills (% of Job Postings)
              </h2>
              <div className="mt-4 h-[260px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={insights.trending_skills.slice(0, 7)}
                    layout="vertical"
                    margin={{ top: 5, right: 20, left: 10, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke={gridColor} horizontal={false} />
                    <XAxis type="number" domain={[0, 100]} tick={{ fill: tickColor, fontSize: 11 }} />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={110}
                      tick={{ fill: tickColor, fontSize: 11 }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: isDark ? "#0f172a" : "#ffffff",
                        borderColor: isDark ? "#334155" : "#e2e8f0",
                        borderRadius: "12px",
                        fontSize: "12px",
                      }}
                    />
                    <Bar
                      dataKey="job_posting_share_pct"
                      name="Posting Share %"
                      fill={isDark ? "#818cf8" : "#4f46e5"}
                      radius={[0, 6, 6, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            {/* Top Hiring Industries */}
            <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                Top Hiring Industries (% Share)
              </h2>
              <div className="mt-4 h-[240px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={insights.top_industries} margin={{ top: 10, right: 16, left: -12, bottom: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                    <XAxis
                      dataKey="industry"
                      angle={-18}
                      textAnchor="end"
                      interval={0}
                      tick={{ fill: tickColor, fontSize: 10 }}
                    />
                    <YAxis domain={[0, 50]} tick={{ fill: tickColor, fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: isDark ? "#0f172a" : "#ffffff",
                        borderColor: isDark ? "#334155" : "#e2e8f0",
                        borderRadius: "12px",
                        fontSize: "12px",
                      }}
                    />
                    <Bar
                      dataKey="share_pct"
                      name="Industry Share %"
                      fill={isDark ? "#34d399" : "#10b981"}
                      radius={[6, 6, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            {/* Salary Percentile Card */}
            <section className="flex flex-col justify-between rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <div>
                <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
                  <DollarSign className="h-4 w-4 text-emerald-500" aria-hidden="true" />
                  Annual Compensation Distribution ({insights.salary_range.currency})
                </h2>
                <div className="mt-6 space-y-4">
                  {[
                    { label: "Entry / Min", val: insights.salary_range.min, pct: 20 },
                    { label: "25th Percentile", val: insights.salary_range.p25, pct: 40 },
                    { label: "Median", val: insights.salary_range.median, pct: 62 },
                    { label: "75th Percentile", val: insights.salary_range.p75, pct: 82 },
                    { label: "Upper Range / Max", val: insights.salary_range.max, pct: 100 },
                  ].map((row) => (
                    <div key={row.label} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="font-medium text-slate-600 dark:text-slate-300">
                          {row.label}
                        </span>
                        <span className="font-mono font-bold text-slate-900 dark:text-white">
                          {formatSalaryRange(row.val, row.val, insights.salary_range.currency).split(" – ")[0]}
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-sky-500 to-emerald-500"
                          style={{ width: `${row.pct}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <p className="mt-6 text-[11px] text-slate-500 dark:text-slate-400">
                {insights.disclaimer}
              </p>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
