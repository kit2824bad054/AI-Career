import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { API_BASE_URL, fetchHealth, type HealthStatus } from "../services/api";

type StatusState =
  | { kind: "loading" }
  | { kind: "healthy"; data: HealthStatus; latencyMs: number }
  | { kind: "error"; message: string };

export function HealthStatusCard() {
  const [state, setState] = useState<StatusState>({ kind: "loading" });

  const checkHealth = useCallback(async (signal?: AbortSignal) => {
    setState({ kind: "loading" });
    const started = performance.now();
    try {
      const data = await fetchHealth(signal);
      const latencyMs = Math.round(performance.now() - started);
      setState({ kind: "healthy", data, latencyMs });
    } catch (error) {
      if (signal?.aborted) {
        return;
      }
      const message =
        error instanceof Error
          ? error.message
          : "Unable to reach the backend health endpoint.";
      setState({ kind: "error", message });
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void checkHealth(controller.signal);
    return () => controller.abort();
  }, [checkHealth]);

  return (
    <section
      aria-label="Backend API health status"
      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70"
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
            <Activity className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Backend API Connectivity
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Live check against <code className="font-mono">{API_BASE_URL}/health</code>
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => void checkHealth()}
          disabled={state.kind === "loading"}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${state.kind === "loading" ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          Recheck
        </button>
      </div>

      <div className="mt-5">
        {state.kind === "loading" && (
          <div className="flex items-center gap-2.5 rounded-xl bg-slate-50 px-4 py-3 text-sm text-slate-600 dark:bg-slate-800/60 dark:text-slate-300">
            <Loader2 className="h-4 w-4 animate-spin text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
            Checking backend health endpoint...
          </div>
        )}

        {state.kind === "healthy" && (
          <div className="space-y-4">
            <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm font-medium text-emerald-800 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              Connected to {state.data.service} ({state.latencyMs} ms)
            </div>

            <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/50">
                <dt className="text-xs text-slate-500 dark:text-slate-400">Status</dt>
                <dd className="mt-0.5 text-sm font-semibold uppercase text-emerald-700 dark:text-emerald-400">
                  {state.data.status}
                </dd>
              </div>
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/50">
                <dt className="text-xs text-slate-500 dark:text-slate-400">Version</dt>
                <dd className="mt-0.5 font-mono text-sm font-semibold text-slate-900 dark:text-white">
                  v{state.data.version}
                </dd>
              </div>
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/50">
                <dt className="text-xs text-slate-500 dark:text-slate-400">Environment</dt>
                <dd className="mt-0.5 text-sm font-semibold capitalize text-slate-900 dark:text-white">
                  {state.data.environment}
                </dd>
              </div>
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/50">
                <dt className="text-xs text-slate-500 dark:text-slate-400">Uptime</dt>
                <dd className="mt-0.5 font-mono text-sm font-semibold text-slate-900 dark:text-white">
                  {state.data.uptime_seconds.toFixed(1)}s
                </dd>
              </div>
            </dl>
          </div>
        )}

        {state.kind === "error" && (
          <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <div>
              <p className="font-medium">Backend unreachable</p>
              <p className="mt-0.5 text-xs opacity-90">
                {state.message} Ensure FastAPI is running on {API_BASE_URL}.
              </p>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
