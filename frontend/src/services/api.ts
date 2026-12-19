export interface HealthStatus {
  status: "ok";
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  uptime_seconds: number;
}

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details: unknown;
    request_id: string;
  };
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId?: string;

  constructor(message: string, status: number, code = "API_ERROR", requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

async function requestJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers: {
      Accept: "application/json",
    },
    signal,
  });

  if (!response.ok) {
    let code = `HTTP_${response.status}`;
    let message = `Request failed with status ${response.status}.`;
    let requestId: string | undefined;

    try {
      const errorBody = (await response.json()) as Partial<ApiErrorEnvelope>;
      if (errorBody.error) {
        code = errorBody.error.code || code;
        message = errorBody.error.message || message;
        requestId = errorBody.error.request_id;
      }
    } catch {
      // Keep fallback message when error response is non-JSON.
    }

    throw new ApiError(message, response.status, code, requestId);
  }

  return (await response.json()) as T;
}

export function fetchHealth(signal?: AbortSignal): Promise<HealthStatus> {
  return requestJson<HealthStatus>("/health", signal);
}
