import { ArrowRight, Briefcase, DollarSign, Loader2, Search, TrendingUp } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { fetchCareers, formatSalaryRange, type CareerSummary } from "../services/api";

export function ExplorePage() {
  const [careers, setCareers] = useState<CareerSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [selectedDomain, setSelectedDomain] = useState("All");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    fetchCareers({}, controller.signal)
      .then((items) => setCareers(items))
      .catch(() => {
        if (!controller.signal.aborted) {
          setError("Could not load career catalog. Make sure the backend API is running.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);

  const domains = useMemo(() => {
    const unique = Array.from(new Set(careers.map((c) => c.domain))).sort();
    return ["All", ...unique];
  }, [careers]);

  const filtered = useMemo(() => {
    const term = query.trim().toLowerCase();
    return careers.filter((career) => {
      const matchesDomain = selectedDomain === "All" || career.domain === selectedDomain;
      const matchesQuery =
        !term ||
        career.title.toLowerCase().includes(term) ||
        career.domain.toLowerCase().includes(term) ||
        career.description.toLowerCase().includes(term) ||
        career.related_interests.some((item) => item.toLowerCase().includes(term));
      return matchesDomain && matchesQuery;
    });
  }, [careers, query, selectedDomain]);

  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-3 py-1 text-xs font-medium text-sky-700 dark:bg-sky-500/10 dark:text-sky-300">
          <Briefcase className="h-3.5 w-3.5" aria-hidden="true" />
          Curated Catalog · {careers.length} Careers
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          Explore Career Paths
        </h1>
        <p className="max-w-2xl text-sm text-slate-600 sm:text-base dark:text-slate-400">
          Browse every role in CareerCompass AI with salary bands, growth trends, and weighted
          skill expectations. Select any career to inspect full details.
        </p>
      </div>

      {/* Filters */}
      <div className="space-y-4">
        <div className="relative max-w-md">
          <Search
            className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
            aria-hidden="true"
          />
          <input
            type="text"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search roles, domains, or interests..."
            className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900 shadow-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {domains.map((domain) => (
            <button
              key={domain}
              type="button"
              onClick={() => setSelectedDomain(domain)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors ${
                selectedDomain === domain
                  ? "bg-indigo-600 text-white dark:bg-indigo-500"
                  : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
              }`}
            >
              {domain}
            </button>
          ))}
        </div>
      </div>

      {loading && (
        <div className="flex items-center justify-center gap-2 py-16 text-sm text-slate-500">
          <Loader2 className="h-5 w-5 animate-spin text-indigo-600" aria-hidden="true" />
          Loading career catalog...
        </div>
      )}

      {error && !loading && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {!loading && !error && (
        <div className="grid gap-5 md:grid-cols-2">
          {filtered.map((career) => (
            <article
              key={career.slug}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition-shadow hover:shadow-md dark:border-slate-800 dark:bg-slate-900/70"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
                      {career.domain}
                    </p>
                    <h2 className="mt-0.5 text-lg font-semibold text-slate-900 dark:text-white">
                      {career.title}
                    </h2>
                  </div>
                  <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300">
                    <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                    {career.demand_trend}
                  </span>
                </div>

                <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                  {career.description}
                </p>
              </div>

              <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4 text-xs dark:border-slate-800">
                <div className="flex items-center gap-3 text-slate-600 dark:text-slate-300">
                  <span className="inline-flex items-center gap-1 font-medium">
                    <DollarSign className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
                    {formatSalaryRange(career.salary_min, career.salary_max, career.salary_currency)}
                  </span>
                  <span className="text-slate-400">{career.required_skill_count} skills</span>
                </div>

                <Link
                  to={`/careers/${career.slug}`}
                  className="inline-flex items-center gap-1 font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
                >
                  Details
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
