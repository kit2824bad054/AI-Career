import { BookOpenCheck, Clock, Layers } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";

interface SampleStage {
  phase: string;
  weeks: string;
  focus: string;
  milestones: string[];
}

const SAMPLE_STAGES: SampleStage[] = [
  {
    phase: "Stage 1 · Foundations",
    weeks: "Weeks 1–3",
    focus: "Close core analytical and programming fundamentals.",
    milestones: [
      "Complete SQL joins, window functions, and aggregation drills",
      "Refresh probability distributions and hypothesis testing basics",
      "Structure a reproducible Python analysis repository with pytest",
    ],
  },
  {
    phase: "Stage 2 · Applied Modeling",
    weeks: "Weeks 4–7",
    focus: "Build end-to-end modeling intuition with real datasets.",
    milestones: [
      "Train baseline classification and regression models with scikit-learn",
      "Evaluate precision/recall trade-offs and cross-validation splits",
      "Publish an exploratory notebook with clear stakeholder takeaways",
    ],
  },
  {
    phase: "Stage 3 · Portfolio & Readiness",
    weeks: "Weeks 8–10",
    focus: "Demonstrate production thinking and communicate impact.",
    milestones: [
      "Package a trained model behind a typed FastAPI prediction endpoint",
      "Add README documentation, evaluation plots, and error analysis",
      "Practice explaining project trade-offs in mock technical interviews",
    ],
  },
];

export function RoadmapPage() {
  const [searchParams] = useSearchParams();
  const targetCareer = searchParams.get("career");

  return (
    <div className="space-y-8">
      {targetCareer && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-indigo-200 bg-indigo-50/70 px-5 py-3.5 text-sm text-indigo-950 dark:border-indigo-500/30 dark:bg-indigo-500/10 dark:text-indigo-200">
          <span>
            Target career selected:{" "}
            <strong className="font-semibold">{targetCareer.replace(/-/g, " ")}</strong>. Personalized
            AI roadmap generation will connect here next.
          </span>
          <Link
            to={`/skill-gap/${encodeURIComponent(targetCareer)}`}
            className="text-xs font-semibold text-indigo-700 underline dark:text-indigo-300"
          >
            Back to Skill Gap
          </Link>
        </div>
      )}
      <div className="space-y-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-300">
          <Layers className="h-3.5 w-3.5" aria-hidden="true" />
          Sample 10-Week Plan
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          Learning Roadmap
        </h1>
        <p className="max-w-2xl text-sm text-slate-600 sm:text-base dark:text-slate-400">
          Preview of the staged roadmap layout for a target Data Scientist track. Personalized
          plans adapt automatically to each student&apos;s verified skill gaps.
        </p>
      </div>

      <ol className="space-y-5">
        {SAMPLE_STAGES.map((stage) => (
          <li
            key={stage.phase}
            className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
                {stage.phase}
              </h2>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                {stage.weeks}
              </span>
            </div>

            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              {stage.focus}
            </p>

            <ul className="mt-4 space-y-2.5">
              {stage.milestones.map((milestone) => (
                <li
                  key={milestone}
                  className="flex items-start gap-2.5 text-sm text-slate-700 dark:text-slate-300"
                >
                  <BookOpenCheck
                    className="mt-0.5 h-4 w-4 shrink-0 text-indigo-600 dark:text-indigo-400"
                    aria-hidden="true"
                  />
                  <span>{milestone}</span>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </div>
  );
}
