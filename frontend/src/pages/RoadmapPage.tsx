import {
  AlertCircle,
  BookOpen,
  Bot,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  ExternalLink,
  Hammer,
  Layers,
  Loader2,
  Sparkles,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  ApiError,
  fetchCareers,
  fetchRoadmaps,
  generateRoadmap,
  toggleRoadmapStep,
  type CareerSummary,
  type RoadmapItem,
  type RoadmapStep,
} from "../services/api";

type StudentLevel = "Beginner" | "Intermediate" | "Advanced";

export function RoadmapPage() {
  const { isAuthenticated, token, profile } = useAuth();
  const [searchParams] = useSearchParams();
  const queryCareer = searchParams.get("career") || "";

  const [careers, setCareers] = useState<CareerSummary[]>([]);
  const [roadmaps, setRoadmaps] = useState<RoadmapItem[]>([]);
  const [activeRoadmapId, setActiveRoadmapId] = useState<number | null>(null);

  const [selectedCareer, setSelectedCareer] = useState(queryCareer);
  const [studentLevel, setStudentLevel] = useState<StudentLevel>("Intermediate");
  const [weeklyHours, setWeeklyHours] = useState<number>(profile?.hours_per_week || 10);
  const [durationMonths, setDurationMonths] = useState<number>(3);

  const [expandedSteps, setExpandedSteps] = useState<Record<number, boolean>>({});
  const [togglingStepId, setTogglingStepId] = useState<number | null>(null);
  const [loadingList, setLoadingList] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (profile?.hours_per_week) {
      setWeeklyHours(profile.hours_per_week);
    }
  }, [profile?.hours_per_week]);

  useEffect(() => {
    if (!isAuthenticated || !token) {
      return;
    }
    const controller = new AbortController();
    setLoadingList(true);
    Promise.all([
      fetchCareers({}, controller.signal),
      fetchRoadmaps(token, undefined, controller.signal),
    ])
      .then(([careerList, savedRoadmaps]) => {
        setCareers(careerList);
        setRoadmaps(savedRoadmaps);
        if (queryCareer) {
          setSelectedCareer(queryCareer);
          const match = savedRoadmaps.find((r) => r.career_slug === queryCareer);
          setActiveRoadmapId(match ? match.id : savedRoadmaps[0]?.id ?? null);
        } else {
          if (savedRoadmaps.length > 0) {
            setActiveRoadmapId(savedRoadmaps[0].id);
            setSelectedCareer(savedRoadmaps[0].career_slug);
          } else if (careerList.length > 0) {
            setSelectedCareer(careerList[0].slug);
          }
        }
        // Auto-expand the first incomplete step of the active roadmap
        const firstMap =
          (queryCareer && savedRoadmaps.find((r) => r.career_slug === queryCareer)) ||
          savedRoadmaps[0];
        if (firstMap) {
          const firstOpen = firstMap.steps.find((s) => !s.is_completed) || firstMap.steps[0];
          if (firstOpen) {
            setExpandedSteps({ [firstOpen.id]: true });
          }
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setError("Could not load saved roadmaps. Ensure the backend API is running.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoadingList(false);
        }
      });
    return () => controller.abort();
  }, [isAuthenticated, token, queryCareer]);

  const activeRoadmap = useMemo(
    () => roadmaps.find((r) => r.id === activeRoadmapId) || roadmaps[0] || null,
    [roadmaps, activeRoadmapId],
  );

  const stepsByMonth = useMemo(() => {
    if (!activeRoadmap) return [];
    const grouped = new Map<number, RoadmapStep[]>();
    for (const step of activeRoadmap.steps) {
      const list = grouped.get(step.month_number) || [];
      list.push(step);
      grouped.set(step.month_number, list);
    }
    return Array.from(grouped.entries()).sort(([a], [b]) => a - b);
  }, [activeRoadmap]);

  const handleGenerate = async () => {
    if (!token || !selectedCareer) {
      setError("Please select a target career first.");
      return;
    }
    setGenerating(true);
    setError(null);
    try {
      const created = await generateRoadmap(token, {
        career_id: selectedCareer,
        student_level: studentLevel,
        weekly_hours: weeklyHours,
        target_duration_months: durationMonths,
      });
      setRoadmaps((prev) => [
        created,
        ...prev.filter((item) => item.career_slug !== created.career_slug && item.id !== created.id),
      ]);
      setActiveRoadmapId(created.id);
      if (created.steps[0]) {
        setExpandedSteps({ [created.steps[0].id]: true });
      }
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not generate your roadmap right now. Please try again.",
      );
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleStep = async (step: RoadmapStep) => {
    if (!token) return;
    setTogglingStepId(step.id);
    setError(null);
    try {
      const updated = await toggleRoadmapStep(token, step.id, !step.is_completed);
      setRoadmaps((prev) =>
        prev.map((map) =>
          map.id !== updated.roadmap_id
            ? map
            : {
                ...map,
                status: updated.roadmap_status,
                completed_steps: updated.completed_steps,
                total_steps: updated.total_steps,
                progress_pct: updated.progress_pct,
                steps: map.steps.map((s) => (s.id === updated.step.id ? updated.step : s)),
              },
        ),
      );
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not update step completion status.",
      );
    } finally {
      setTogglingStepId(null);
    }
  };

  const toggleExpand = (stepId: number) => {
    setExpandedSteps((prev) => ({ ...prev, [stepId]: !prev[stepId] }));
  };

  if (!isAuthenticated) {
    return (
      <div className="mx-auto max-w-2xl space-y-6 rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
        <span className="mx-auto inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600 dark:bg-indigo-500/15 dark:text-indigo-400">
          <Layers className="h-6 w-6" aria-hidden="true" />
        </span>
        <div className="space-y-2">
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Personalized AI Learning Roadmap
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Sign in to generate a month-by-month learning plan built directly from your skill gaps,
            with free-first resources, mini-projects, and step tracking.
          </p>
        </div>
        <div className="flex justify-center gap-3">
          <Link
            to="/login"
            className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 dark:bg-indigo-500"
          >
            Sign in
          </Link>
          <Link
            to="/register"
            className="rounded-xl border border-slate-200 px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            Create account
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
          <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
          AI-Powered Roadmap Generator
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          Your Learning Roadmap
        </h1>
        <p className="max-w-2xl text-sm text-slate-600 sm:text-base dark:text-slate-400">
          Turn your prioritized skill gaps into an actionable month-by-month plan with free-first
          resources, hands-on mini-projects, and progress checkboxes.
        </p>
      </div>

      {/* Generator Panel */}
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
          <div className="lg:col-span-2">
            <label
              htmlFor="rm-career"
              className="block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
            >
              Target Career
            </label>
            <select
              id="rm-career"
              value={selectedCareer}
              onChange={(event) => setSelectedCareer(event.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            >
              {careers.map((career) => (
                <option key={career.slug} value={career.slug}>
                  {career.title}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="rm-level"
              className="block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
            >
              Current Level
            </label>
            <select
              id="rm-level"
              value={studentLevel}
              onChange={(event) => setStudentLevel(event.target.value as StudentLevel)}
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            >
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="rm-hours"
              className="block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
            >
              Hours / Week
            </label>
            <input
              id="rm-hours"
              type="number"
              min={1}
              max={60}
              value={weeklyHours}
              onChange={(event) => setWeeklyHours(Math.max(1, Math.min(60, Number(event.target.value) || 10)))}
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
          </div>

          <div>
            <label
              htmlFor="rm-duration"
              className="block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
            >
              Duration
            </label>
            <select
              id="rm-duration"
              value={durationMonths}
              onChange={(event) => setDurationMonths(Number(event.target.value))}
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            >
              {[1, 2, 3, 4, 5, 6].map((m) => (
                <option key={m} value={m}>
                  {m} month{m > 1 ? "s" : ""}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Uses your live skill-gap report from your saved profile. Rate-limited for reliability.
          </p>
          <button
            type="button"
            onClick={() => void handleGenerate()}
            disabled={generating || !selectedCareer}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-indigo-500 dark:hover:bg-indigo-400"
          >
            {generating ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            ) : (
              <Sparkles className="h-4 w-4" aria-hidden="true" />
            )}
            {generating ? "Generating roadmap..." : activeRoadmap?.career_slug === selectedCareer ? "Regenerate Roadmap" : "Generate Roadmap"}
          </button>
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {generating && (
        <div className="flex flex-col items-center justify-center gap-3 rounded-3xl border border-indigo-200 bg-indigo-50/60 py-14 text-center dark:border-indigo-500/30 dark:bg-indigo-500/10">
          <Loader2 className="h-8 w-8 animate-spin text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <p className="text-sm font-semibold text-indigo-950 dark:text-indigo-100">
            Designing your month-by-month learning plan...
          </p>
          <p className="max-w-md text-xs text-indigo-800/80 dark:text-indigo-200/80">
            Analyzing your priority skill gaps, pacing hours weekly, and selecting free-first
            resources and mini-projects.
          </p>
        </div>
      )}

      {/* Saved Roadmap Switcher */}
      {!loadingList && roadmaps.length > 1 && (
        <div className="flex flex-wrap gap-2">
          {roadmaps.map((map) => (
            <button
              key={map.id}
              type="button"
              onClick={() => {
                setActiveRoadmapId(map.id);
                setSelectedCareer(map.career_slug);
              }}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                map.id === activeRoadmap?.id
                  ? "bg-slate-900 text-white dark:bg-indigo-500"
                  : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
              }`}
            >
              {map.career_title} · {map.progress_pct.toFixed(0)}%
            </button>
          ))}
        </div>
      )}

      {loadingList && !generating && (
        <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
          <Loader2 className="h-5 w-5 animate-spin text-indigo-600" aria-hidden="true" />
          Loading your roadmaps...
        </div>
      )}

      {!loadingList && !generating && !activeRoadmap && (
        <section className="rounded-3xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900/50">
          <Layers className="mx-auto h-10 w-10 text-slate-400" aria-hidden="true" />
          <h2 className="mt-3 text-lg font-semibold text-slate-900 dark:text-white">
            No roadmap saved yet
          </h2>
          <p className="mx-auto mt-1.5 max-w-md text-sm text-slate-500 dark:text-slate-400">
            Pick a target career above and click <strong>Generate Roadmap</strong> to build your
            personalized timeline.
          </p>
        </section>
      )}

      {/* Active Roadmap Timeline */}
      {!generating && activeRoadmap && (
        <div className="space-y-6">
          {/* Summary + Progress + AI Label */}
          <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
                    <Bot className="h-3.5 w-3.5" aria-hidden="true" />
                    AI-Generated ({activeRoadmap.provider || "ai"})
                  </span>
                  {activeRoadmap.status === "completed" && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      Completed
                    </span>
                  )}
                  {activeRoadmap.cache_hit && (
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      Cached
                    </span>
                  )}
                </div>
                <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
                  {activeRoadmap.title}
                </h2>
                {activeRoadmap.summary && (
                  <p className="max-w-2xl text-sm text-slate-600 dark:text-slate-300">
                    {activeRoadmap.summary}
                  </p>
                )}
              </div>

              <div className="min-w-[160px] rounded-2xl bg-slate-50 p-3.5 text-center dark:bg-slate-800/60">
                <p className="font-mono text-2xl font-bold text-indigo-600 dark:text-indigo-400">
                  {activeRoadmap.progress_pct.toFixed(0)}%
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {activeRoadmap.completed_steps} of {activeRoadmap.total_steps} steps done
                </p>
              </div>
            </div>

            <div className="mt-4 h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
              <div
                className="h-full rounded-full bg-gradient-to-r from-indigo-600 to-emerald-500 transition-all duration-300"
                style={{ width: `${activeRoadmap.progress_pct}%` }}
              />
            </div>

            <p className="mt-3 text-[11px] text-slate-500 dark:text-slate-400">
              {activeRoadmap.ai_label}
              {activeRoadmap.fallback_used &&
                " (Generated with curated skill-gap planner because no external LLM API key is configured.)"}
            </p>
          </section>

          {/* Month-by-Month Timeline */}
          <div className="space-y-8">
            {stepsByMonth.map(([monthNumber, monthSteps]) => (
              <section key={monthNumber} className="space-y-4">
                <h3 className="flex items-center gap-2 text-lg font-bold text-slate-900 dark:text-white">
                  <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-600 font-mono text-xs font-bold text-white dark:bg-indigo-500">
                    M{monthNumber}
                  </span>
                  Month {monthNumber}
                </h3>

                <ol className="relative space-y-4 border-l-2 border-slate-200 pl-6 dark:border-slate-800">
                  {monthSteps.map((step) => {
                    const isOpen = Boolean(expandedSteps[step.id]);
                    const isBusy = togglingStepId === step.id;
                    return (
                      <li key={step.id} className="relative">
                        {/* Timeline node */}
                        <span
                          className={`absolute -left-[33px] top-5 flex h-4 w-4 items-center justify-center rounded-full border-2 ${
                            step.is_completed
                              ? "border-emerald-500 bg-emerald-500 text-white"
                              : "border-indigo-500 bg-white dark:bg-slate-950"
                          }`}
                        >
                          {step.is_completed && <Check className="h-2.5 w-2.5" aria-hidden="true" />}
                        </span>

                        <div
                          className={`rounded-2xl border bg-white shadow-sm transition-colors dark:bg-slate-900/70 ${
                            step.is_completed
                              ? "border-emerald-200 dark:border-emerald-500/30"
                              : "border-slate-200 dark:border-slate-800"
                          }`}
                        >
                          {/* Accordion Header */}
                          <div className="flex items-start gap-3 p-4 sm:p-5">
                            <button
                              type="button"
                              onClick={() => void handleToggleStep(step)}
                              disabled={isBusy}
                              aria-label={
                                step.is_completed
                                  ? `Mark ${step.title} incomplete`
                                  : `Mark ${step.title} complete`
                              }
                              aria-pressed={step.is_completed}
                              className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition-colors ${
                                step.is_completed
                                  ? "border-emerald-600 bg-emerald-600 text-white"
                                  : "border-slate-300 bg-white hover:border-indigo-500 dark:border-slate-600 dark:bg-slate-950"
                              }`}
                            >
                              {isBusy ? (
                                <Loader2 className="h-3 w-3 animate-spin" aria-hidden="true" />
                              ) : step.is_completed ? (
                                <Check className="h-3.5 w-3.5" aria-hidden="true" />
                              ) : null}
                            </button>

                            <button
                              type="button"
                              onClick={() => toggleExpand(step.id)}
                              className="flex flex-1 items-start justify-between gap-3 text-left"
                            >
                              <div>
                                <p
                                  className={`text-sm font-semibold sm:text-base ${
                                    step.is_completed
                                      ? "text-slate-500 line-through dark:text-slate-400"
                                      : "text-slate-900 dark:text-white"
                                  }`}
                                >
                                  {step.title}
                                </p>
                                <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                                  <span>Week {step.week_number}</span>
                                  <span>·</span>
                                  <span className="inline-flex items-center gap-1">
                                    <Clock className="h-3 w-3" aria-hidden="true" />
                                    {step.estimated_hours} hrs
                                  </span>
                                  <span>·</span>
                                  <span>{step.phase}</span>
                                </div>
                              </div>
                              {isOpen ? (
                                <ChevronUp className="mt-1 h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
                              ) : (
                                <ChevronDown className="mt-1 h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
                              )}
                            </button>
                          </div>

                          {/* Expanded Step Details */}
                          {isOpen && (
                            <div className="space-y-4 border-t border-slate-100 px-5 pb-5 pt-4 text-sm dark:border-slate-800">
                              {step.why_it_matters && (
                                <div>
                                  <h4 className="text-xs font-semibold uppercase tracking-wide text-indigo-600 dark:text-indigo-400">
                                    Why it matters
                                  </h4>
                                  <p className="mt-1 text-slate-600 dark:text-slate-300">
                                    {step.why_it_matters}
                                  </p>
                                </div>
                              )}

                              {step.resources.length > 0 && (
                                <div>
                                  <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                                    <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />
                                    Resources (free first)
                                  </h4>
                                  <ul className="mt-2 space-y-1.5">
                                    {step.resources.map((res) => (
                                      <li key={res.url} className="flex items-center gap-2">
                                        <span
                                          className={`rounded-md px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                                            res.is_free
                                              ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300"
                                              : "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300"
                                          }`}
                                        >
                                          {res.is_free ? "Free" : "Paid"}
                                        </span>
                                        <a
                                          href={res.url}
                                          target="_blank"
                                          rel="noreferrer"
                                          className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                                        >
                                          {res.title}
                                          <ExternalLink className="h-3 w-3" aria-hidden="true" />
                                        </a>
                                        <span className="text-[11px] text-slate-400">
                                          ({res.resource_type})
                                        </span>
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}

                              {step.mini_project && (
                                <div className="rounded-xl border border-indigo-100 bg-indigo-50/60 p-3.5 dark:border-indigo-500/20 dark:bg-indigo-500/10">
                                  <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-indigo-800 dark:text-indigo-300">
                                    <Hammer className="h-3.5 w-3.5" aria-hidden="true" />
                                    Hands-on Mini-Project
                                  </h4>
                                  <p className="mt-1 text-xs leading-relaxed text-indigo-950 dark:text-indigo-100">
                                    {step.mini_project}
                                  </p>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      </li>
                    );
                  })}
                </ol>
              </section>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
