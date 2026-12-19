import {
  ArrowRight,
  BarChart3,
  Map,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Link } from "react-router-dom";
import { HealthStatusCard } from "../components/HealthStatusCard";

const CAPABILITIES = [
  {
    icon: Sparkles,
    title: "Explainable Recommendations",
    description:
      "Semantic matching connects your coursework, projects, and interests to best-fit careers with clear rationales.",
  },
  {
    icon: BarChart3,
    title: "Skill-Gap Analysis",
    description:
      "Compare your current strengths against role expectations to pinpoint high-leverage technical and core skills.",
  },
  {
    icon: Map,
    title: "Personalized Roadmaps",
    description:
      "Turn identified gaps into a sequenced, week-by-week plan featuring curated resources and portfolio projects.",
  },
];

export function HomePage() {
  return (
    <div className="space-y-12">
      <section className="relative overflow-hidden rounded-3xl border border-slate-200/80 bg-white px-6 py-12 shadow-sm sm:px-10 sm:py-16 dark:border-slate-800 dark:bg-slate-900/70">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-indigo-500/10 blur-3xl dark:bg-indigo-500/15"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 -left-24 h-72 w-72 rounded-full bg-sky-500/10 blur-3xl dark:bg-sky-500/15"
        />

        <div className="relative max-w-2xl space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:border-indigo-500/30 dark:bg-indigo-500/10 dark:text-indigo-300">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Merit-based, explainable career intelligence
          </div>

          <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-5xl dark:text-white">
            Navigate your next step with{" "}
            <span className="bg-gradient-to-r from-indigo-600 to-sky-500 bg-clip-text text-transparent dark:from-indigo-400 dark:to-sky-400">
              CareerCompass AI
            </span>
          </h1>

          <p className="text-base leading-relaxed text-slate-600 sm:text-lg dark:text-slate-300">
            An AI-powered career platform built for students. Understand which roles fit
            your strengths, uncover exact skill gaps, and follow a structured roadmap toward
            career readiness.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              to="/explore"
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-indigo-700 dark:bg-indigo-500 dark:hover:bg-indigo-400"
            >
              Explore Careers
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              to="/roadmap"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
            >
              Preview Roadmap
            </Link>
          </div>
        </div>
      </section>

      <HealthStatusCard />

      <section aria-labelledby="capabilities-heading" className="space-y-5">
        <div className="space-y-1">
          <h2
            id="capabilities-heading"
            className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white"
          >
            Platform Pillars
          </h2>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Built with transparent ML scoring, structured skill taxonomies, and fair ranking principles.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-3">
          {CAPABILITIES.map((item) => {
            const Icon = item.icon;
            return (
              <article
                key={item.title}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition-shadow hover:shadow-md dark:border-slate-800 dark:bg-slate-900/70"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-500/15 dark:text-indigo-400">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="mt-4 text-base font-semibold text-slate-900 dark:text-white">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                  {item.description}
                </p>
              </article>
            );
          })}
        </div>
      </section>
    </div>
  );
}
