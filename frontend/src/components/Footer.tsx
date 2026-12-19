import { ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";

export function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
        <div className="space-y-1">
          <p className="text-sm font-medium text-slate-900 dark:text-slate-100">
            CareerCompass AI
          </p>
          <p className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
            Fairness-first ranking: gender, religion, caste, and location are never used as features.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-5 text-xs text-slate-500 dark:text-slate-400">
          <Link to="/" className="hover:text-slate-900 dark:hover:text-white">
            Overview
          </Link>
          <Link to="/explore" className="hover:text-slate-900 dark:hover:text-white">
            Explore
          </Link>
          <Link to="/roadmap" className="hover:text-slate-900 dark:hover:text-white">
            Roadmap
          </Link>
          <span>© {year} CareerCompass AI</span>
        </div>
      </div>
    </footer>
  );
}
