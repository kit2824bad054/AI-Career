import { Briefcase, TrendingUp } from "lucide-react";

interface SampleCareer {
  title: string;
  domain: string;
  matchScore: number;
  summary: string;
  keySkills: string[];
}

const SAMPLE_CAREERS: SampleCareer[] = [
  {
    title: "Data Scientist",
    domain: "Data & Analytics",
    matchScore: 91,
    summary:
      "Applies statistical modeling and machine learning to extract actionable insights from complex datasets.",
    keySkills: ["Python", "SQL", "Statistics", "scikit-learn"],
  },
  {
    title: "Machine Learning Engineer",
    domain: "AI Engineering",
    matchScore: 87,
    summary:
      "Builds, deploys, and monitors reliable ML pipelines and inference services in production environments.",
    keySkills: ["Python", "PyTorch", "Docker", "APIs"],
  },
  {
    title: "Product Analyst",
    domain: "Product & Strategy",
    matchScore: 84,
    summary:
      "Partners with product teams to design experiments, track metrics, and guide roadmap decisions with evidence.",
    keySkills: ["SQL", "A/B Testing", "Visualization", "Communication"],
  },
  {
    title: "Full-Stack Software Engineer",
    domain: "Software Engineering",
    matchScore: 82,
    summary:
      "Develops responsive web interfaces alongside scalable backend APIs and relational data stores.",
    keySkills: ["TypeScript", "React", "FastAPI", "PostgreSQL"],
  },
];

export function ExplorePage() {
  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-3 py-1 text-xs font-medium text-sky-700 dark:bg-sky-500/10 dark:text-sky-300">
          <Briefcase className="h-3.5 w-3.5" aria-hidden="true" />
          Sample Career Preview
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          Explore Career Paths
        </h1>
        <p className="max-w-2xl text-sm text-slate-600 sm:text-base dark:text-slate-400">
          Representative sample roles illustrating how CareerCompass AI organizes domains,
          core skill expectations, and transparent fit scores once your student profile is connected.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {SAMPLE_CAREERS.map((career) => (
          <article
            key={career.title}
            className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70"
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
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300">
                  <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                  {career.matchScore}% fit
                </span>
              </div>

              <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                {career.summary}
              </p>
            </div>

            <div className="mt-5 flex flex-wrap gap-2">
              {career.keySkills.map((skill) => (
                <span
                  key={skill}
                  className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                >
                  {skill}
                </span>
              ))}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
