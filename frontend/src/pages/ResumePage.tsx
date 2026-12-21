import {
  AlertCircle,
  AlertTriangle,
  Bot,
  CheckCircle2,
  FileText,
  History,
  Loader2,
  PlusCircle,
  Sparkles,
  UploadCloud,
  XCircle,
} from "lucide-react";
import { useEffect, useRef, useState, type DragEvent } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  ApiError,
  analyzeResume,
  applyResumeSkills,
  fetchCareers,
  fetchResumeHistory,
  type CareerSummary,
  type ResumeAnalysis,
  type ResumeHistoryItem,
} from "../services/api";

function scoreColor(score: number): string {
  if (score >= 85) return "#10b981";
  if (score >= 70) return "#0ea5e9";
  if (score >= 50) return "#f59e0b";
  return "#ef4444";
}

function ResumeScoreGauge({ score, label }: { score: number; label: string }) {
  const radius = 78;
  const strokeWidth = 14;
  const circumference = Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference * (1 - clamped / 100);

  return (
    <svg
      viewBox="0 0 200 116"
      className="mx-auto w-full max-w-[220px]"
      role="img"
      aria-label={`Resume score ${clamped.toFixed(0)} out of 100, ${label}`}
    >
      <path
        d="M 22 98 A 78 78 0 0 1 178 98"
        fill="none"
        stroke="currentColor"
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        className="text-slate-200 dark:text-slate-800"
      />
      <path
        d="M 22 98 A 78 78 0 0 1 178 98"
        fill="none"
        stroke={scoreColor(clamped)}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={offset}
        style={{ transition: "stroke-dashoffset 600ms ease-out" }}
      />
      <text
        x="100"
        y="82"
        textAnchor="middle"
        className="fill-slate-900 font-mono text-4xl font-bold dark:fill-white"
      >
        {clamped.toFixed(0)}
      </text>
      <text
        x="100"
        y="104"
        textAnchor="middle"
        className="fill-slate-500 text-[11px] font-semibold uppercase tracking-wider dark:fill-slate-400"
      >
        {label}
      </text>
    </svg>
  );
}

export function ResumePage() {
  const { token, refreshUser } = useAuth();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [careers, setCareers] = useState<CareerSummary[]>([]);
  const [history, setHistory] = useState<ResumeHistoryItem[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [targetCareer, setTargetCareer] = useState<string>("");
  const [autoFill, setAutoFill] = useState(false);

  const [analysis, setAnalysis] = useState<ResumeAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [applying, setApplying] = useState(false);
  const [applyMessage, setApplyMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetchCareers({}, controller.signal)
      .then((list) => setCareers(list))
      .catch(() => undefined);
    if (token) {
      fetchResumeHistory(token, controller.signal)
        .then((items) => setHistory(items))
        .catch(() => undefined);
    }
    return () => controller.abort();
  }, [token]);

  const validateAndSelectFile = (file: File | null) => {
    setError(null);
    setApplyMessage(null);
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please upload a PDF (.pdf) resume file.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("Resume PDF must be 5 MB or smaller.");
      return;
    }
    setSelectedFile(file);
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragActive(false);
    const file = event.dataTransfer.files?.[0] || null;
    validateAndSelectFile(file);
  };

  const handleAnalyze = async () => {
    if (!token || !selectedFile) {
      setError("Please choose a PDF resume file first.");
      return;
    }
    setAnalyzing(true);
    setError(null);
    setApplyMessage(null);
    try {
      const result = await analyzeResume(token, selectedFile, {
        targetCareer: targetCareer || undefined,
        autoFillSkills: autoFill,
      });
      setAnalysis(result);
      if (autoFill && result.skills_added_count > 0) {
        await refreshUser();
        setApplyMessage(`Auto-filled ${result.skills_added_count} new skill(s) into your profile.`);
      }
      const nextHistory = await fetchResumeHistory(token);
      setHistory(nextHistory);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not analyze this resume PDF. Please try another file.",
      );
    } finally {
      setAnalyzing(false);
    }
  };

  const handleApplySkills = async () => {
    if (!token || !analysis) return;
    setApplying(true);
    setApplyMessage(null);
    setError(null);
    try {
      const res = await applyResumeSkills(token, analysis.id);
      setApplyMessage(res.message);
      await refreshUser();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to update profile skills.",
      );
    } finally {
      setApplying(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
          <FileText className="h-3.5 w-3.5" aria-hidden="true" />
          ATS &amp; Skill Extractor
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          Resume Analyzer
        </h1>
        <p className="max-w-2xl text-sm text-slate-600 sm:text-base dark:text-slate-400">
          Upload a text-based PDF resume for an instant 0–100 score, ATS-friendliness checks,
          missing role keywords, and AI-generated improvement suggestions.
        </p>
      </div>

      {/* Upload Panel */}
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
        <div
          onDragOver={(event) => {
            event.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              fileInputRef.current?.click();
            }
          }}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors ${
            dragActive
              ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-500/10"
              : "border-slate-300 bg-slate-50 hover:border-indigo-400 dark:border-slate-700 dark:bg-slate-950/50 dark:hover:border-indigo-500/60"
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,application/pdf"
            className="hidden"
            onChange={(event) => validateAndSelectFile(event.target.files?.[0] || null)}
          />
          <UploadCloud className="h-10 w-10 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <p className="mt-3 text-sm font-semibold text-slate-900 dark:text-white">
            {selectedFile ? selectedFile.name : "Drop your PDF resume here, or click to browse"}
          </p>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            {selectedFile
              ? `${(selectedFile.size / 1024).toFixed(1)} KB · Ready to analyze`
              : "Text-based PDF only · Max 5 MB"}
          </p>
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-2 sm:items-end">
          <div>
            <label
              htmlFor="resume-target-career"
              className="block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
            >
              Target Role (optional for keyword check)
            </label>
            <select
              id="resume-target-career"
              value={targetCareer}
              onChange={(event) => setTargetCareer(event.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            >
              <option value="">General tech / data roles</option>
              {careers.map((career) => (
                <option key={career.slug} value={career.slug}>
                  {career.title}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={autoFill}
                onChange={(event) => setAutoFill(event.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
              />
              Auto-fill profile skills
            </label>

            <button
              type="button"
              onClick={() => void handleAnalyze()}
              disabled={analyzing || !selectedFile}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-indigo-500 dark:hover:bg-indigo-400"
            >
              {analyzing ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Sparkles className="h-4 w-4" aria-hidden="true" />
              )}
              {analyzing ? "Analyzing PDF..." : "Analyze Resume"}
            </button>
          </div>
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

      {applyMessage && (
        <div className="flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-medium text-emerald-800 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{applyMessage}</span>
          <Link to="/profile" className="ml-auto text-xs underline">
            View Profile
          </Link>
        </div>
      )}

      {/* Results */}
      {analysis && (
        <div className="space-y-6">
          <section className="grid gap-6 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:grid-cols-3 lg:items-center dark:border-slate-800 dark:bg-slate-900/70">
            <div>
              <ResumeScoreGauge score={analysis.overall_score} label={analysis.score_label} />
              <p className="mt-1 text-center text-xs text-slate-500 dark:text-slate-400">
                {analysis.page_count} page(s) · {analysis.word_count} words
              </p>
            </div>

            <div className="space-y-4 lg:col-span-2">
              <div className="grid gap-3 sm:grid-cols-2">
                {[
                  { label: "Sections (25%)", val: analysis.score_breakdown.sections_score },
                  { label: "ATS Formatting (25%)", val: analysis.score_breakdown.ats_formatting_score },
                  { label: "Impact & Clarity (20%)", val: analysis.score_breakdown.impact_clarity_score },
                  { label: "Role Keywords (30%)", val: analysis.score_breakdown.keyword_alignment_score },
                ].map((metric) => (
                  <div key={metric.label} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="font-medium text-slate-600 dark:text-slate-300">
                        {metric.label}
                      </span>
                      <span className="font-mono font-bold text-slate-900 dark:text-white">
                        {metric.val.toFixed(0)}%
                      </span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-indigo-600 to-sky-500"
                        style={{ width: `${metric.val}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button
                  type="button"
                  onClick={() => void handleApplySkills()}
                  disabled={applying || analysis.extracted_skills.length === 0}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
                >
                  {applying ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                  ) : (
                    <PlusCircle className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                  Add {analysis.extracted_skills.length} extracted skills to profile
                </button>
              </div>
            </div>
          </section>

          <div className="grid gap-6 lg:grid-cols-2">
            {/* ATS Checks */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                ATS-Friendliness Audit
              </h2>
              <ul className="mt-4 space-y-3">
                {analysis.ats_checks.map((item) => (
                  <li key={item.check} className="flex items-start gap-2.5 text-sm">
                    {item.status === "pass" ? (
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
                    ) : item.status === "warn" ? (
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" aria-hidden="true" />
                    ) : (
                      <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" aria-hidden="true" />
                    )}
                    <div>
                      <p className="font-medium text-slate-900 dark:text-white">{item.check}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{item.detail}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </section>

            {/* AI Suggestions */}
            <section className="rounded-2xl border border-indigo-200 bg-indigo-50/50 p-6 shadow-sm dark:border-indigo-500/30 dark:bg-indigo-500/10">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 text-base font-semibold text-indigo-950 dark:text-indigo-200">
                  <Bot className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
                  Improvement Suggestions
                </h2>
                <span className="rounded-full bg-white/80 px-2.5 py-0.5 text-[10px] font-semibold text-indigo-700 dark:bg-slate-900 dark:text-indigo-300">
                  AI-Generated ({analysis.provider})
                </span>
              </div>
              <ul className="mt-4 space-y-2.5">
                {analysis.improvement_suggestions.map((tip) => (
                  <li
                    key={tip}
                    className="rounded-xl border border-indigo-100 bg-white/90 px-3.5 py-2.5 text-sm text-slate-700 dark:border-indigo-500/20 dark:bg-slate-900/70 dark:text-slate-200"
                  >
                    {tip}
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-[11px] text-indigo-900/70 dark:text-indigo-200/70">
                {analysis.ai_label}
              </p>
            </section>

            {/* Extracted Skills & Sections */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                Extracted Skills ({analysis.extracted_skills.length})
              </h2>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {analysis.extracted_skills.length === 0 ? (
                  <p className="text-xs text-slate-500">No taxonomy skills recognized.</p>
                ) : (
                  analysis.extracted_skills.map((skill) => (
                    <span
                      key={skill.slug}
                      className="rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300"
                    >
                      {skill.name}
                    </span>
                  ))
                )}
              </div>

              <div className="mt-5 border-t border-slate-100 pt-4 dark:border-slate-800">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  Sections Detected
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {analysis.sections_detected.map((sec) => (
                    <span
                      key={sec}
                      className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                    >
                      ✓ {sec}
                    </span>
                  ))}
                  {analysis.sections_missing.map((sec) => (
                    <span
                      key={sec}
                      className="rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700 dark:bg-rose-500/15 dark:text-rose-300"
                    >
                      Missing: {sec}
                    </span>
                  ))}
                </div>
              </div>
            </section>

            {/* Missing Keywords */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                {analysis.target_career_title
                  ? `Missing Keywords for ${analysis.target_career_title}`
                  : "Missing Keywords"}
              </h2>
              {analysis.target_career_slug ? (
                analysis.missing_keywords.length === 0 ? (
                  <p className="mt-3 text-sm text-emerald-700 dark:text-emerald-300">
                    All tracked keywords for {analysis.target_career_title} were found!
                  </p>
                ) : (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {analysis.missing_keywords.map((kw) => (
                      <span
                        key={kw.slug}
                        className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                          kw.importance === "Critical"
                            ? "bg-rose-50 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300"
                            : kw.importance === "Important"
                              ? "bg-amber-50 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300"
                              : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                        }`}
                      >
                        {kw.name} ({kw.importance})
                      </span>
                    ))}
                  </div>
                )
              ) : (
                <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">
                  Select a target role above before analyzing to see missing role-specific keywords.
                </p>
              )}
            </section>
          </div>
        </div>
      )}

      {/* Recent History */}
      {history.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
            <History className="h-4 w-4 text-slate-500" aria-hidden="true" />
            Recent Analyses
          </h2>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-100 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                <tr>
                  <th className="py-2 pr-4 font-semibold">File</th>
                  <th className="py-2 pr-4 font-semibold">Score</th>
                  <th className="py-2 pr-4 font-semibold">Target</th>
                  <th className="py-2 pr-4 font-semibold">Skills</th>
                  <th className="py-2 font-semibold">Length</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {history.slice(0, 6).map((item) => (
                  <tr key={item.id} className="text-slate-700 dark:text-slate-300">
                    <td className="py-2.5 pr-4 font-medium">{item.filename}</td>
                    <td className="py-2.5 pr-4 font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                      {item.overall_score.toFixed(0)}/100
                    </td>
                    <td className="py-2.5 pr-4 capitalize">
                      {item.target_career_slug?.replace(/-/g, " ") || "General"}
                    </td>
                    <td className="py-2.5 pr-4">{item.extracted_skill_count}</td>
                    <td className="py-2.5">
                      {item.page_count}p · {item.word_count}w
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
