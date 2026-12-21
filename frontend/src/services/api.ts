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
  readonly details?: unknown;
  readonly requestId?: string;

  constructor(
    message: string,
    status: number,
    code = "API_ERROR",
    details?: unknown,
    requestId?: string,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
  }
}

export interface SkillItem {
  id: number;
  slug: string;
  name: string;
  category: string;
  aliases: string[];
}

export interface RatedSkill {
  slug: string | null;
  name: string;
  level: number;
}

export interface StudentProject {
  title: string;
  description: string;
  tech_stack: string[];
  url: string | null;
}

export interface UserAccount {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface StudentProfile {
  id: number;
  user_id: number;
  education_level: string | null;
  branch: string | null;
  degree_major: string | null;
  graduation_year: number | null;
  gpa: number | null;
  marks_percentage: number | null;
  experience_summary: string | null;
  skills: Array<RatedSkill | string>;
  projects: StudentProject[];
  interests: string[];
  work_style: string[];
  preferred_domains: string[];
  career_goals: string | null;
  hours_per_week: number | null;
  created_at: string;
  updated_at: string;
}

export interface StudentProfilePayload {
  education_level: string | null;
  branch: string | null;
  degree_major: string | null;
  graduation_year: number | null;
  gpa: number | null;
  marks_percentage: number | null;
  experience_summary: string | null;
  skills: RatedSkill[];
  projects: StudentProject[];
  interests: string[];
  work_style: string[];
  preferred_domains: string[];
  career_goals: string | null;
  hours_per_week: number | null;
}

export interface UserWithProfile extends UserAccount {
  profile: StudentProfile | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserAccount;
}

export interface SkillMatchItem {
  slug: string;
  name: string;
  category: string;
  importance: string;
  weight: number;
  student_level: number | null;
}

export interface ScoreBreakdown {
  skills_score: number;
  interests_score: number;
  academics_score: number;
  goals_score: number;
  weights: Record<string, number>;
}

export interface RecommendationItem {
  rank: number;
  career_slug: string;
  career_title: string;
  domain: string;
  description: string;
  typical_education: string;
  salary_min: number;
  salary_max: number;
  salary_currency: string;
  demand_trend: string;
  match_score: number;
  score_breakdown: ScoreBreakdown;
  matched_skills: SkillMatchItem[];
  missing_skills: SkillMatchItem[];
  matching_interests: string[];
  strengths: string[];
  why_this: string;
  explanation: string;
}

export interface RecommendationListResponse {
  engine_used: string;
  cache_hit: boolean;
  weights: Record<string, number>;
  fairness_note: string;
  normalized_input_skills: string[];
  unmatched_input_skills: string[];
  total_careers_evaluated: number;
  recommendations: RecommendationItem[];
}

export interface SkillGapAnalysisResponse {
  career_slug: string;
  career_title: string;
  domain: string;
  match_score: number;
  weighted_skill_coverage_pct: number;
  score_breakdown: ScoreBreakdown;
  matched_count: number;
  missing_count: number;
  matched_skills: SkillMatchItem[];
  missing_skills: SkillMatchItem[];
  matching_interests: string[];
  strengths: string[];
  why_this: string;
  next_priority_skills: SkillMatchItem[];
  explanation: string;
  engine_used: string;
  cache_hit: boolean;
}

export interface DetailedSkillGapItem {
  skill_id: number;
  slug: string;
  name: string;
  category: string;
  importance: "Critical" | "Important" | "Nice-to-have";
  weight: number;
  required_level: number;
  current_level: number;
  gap: number;
  status: "matched" | "weak" | "missing";
  priority_score: number;
}

export interface DetailedSkillGapResponse {
  career_id: number;
  career_slug: string;
  career_title: string;
  domain: string;
  readiness_score: number;
  readiness_label: string;
  total_required_skills: number;
  matched_skills: DetailedSkillGapItem[];
  weak_skills: DetailedSkillGapItem[];
  missing_skills: DetailedSkillGapItem[];
  priority_order: DetailedSkillGapItem[];
  all_skills: DetailedSkillGapItem[];
  explanation: string;
}

export interface CareerSummary {
  id: number;
  slug: string;
  title: string;
  domain: string;
  description: string;
  related_interests: string[];
  typical_education: string;
  salary_min: number;
  salary_max: number;
  salary_currency: string;
  demand_trend: string;
  required_skill_count: number;
}

export interface CareerSkillRequirement {
  skill_slug: string;
  skill_name: string;
  category: string;
  importance: string;
  weight: number;
}

export interface CareerDetail extends CareerSummary {
  required_skills: CareerSkillRequirement[];
}

export interface RoadmapResource {
  title: string;
  url: string;
  resource_type: string;
  is_free: boolean;
}

export interface RoadmapStep {
  id: number;
  roadmap_id: number;
  skill_id: number | null;
  step_order: number;
  month_number: number;
  week_number: number;
  phase: string;
  title: string;
  description: string;
  why_it_matters: string | null;
  mini_project: string | null;
  estimated_hours: number;
  resources: RoadmapResource[];
  is_completed: boolean;
  completed_at: string | null;
}

export interface RoadmapItem {
  id: number;
  career_id: number;
  career_slug: string;
  career_title: string;
  domain: string;
  title: string;
  summary: string | null;
  total_weeks: number;
  status: string;
  is_ai_generated: boolean;
  ai_label: string;
  provider: string | null;
  model_name: string | null;
  fallback_used: boolean;
  cache_hit: boolean;
  completed_steps: number;
  total_steps: number;
  progress_pct: number;
  created_at: string;
  updated_at: string;
  steps: RoadmapStep[];
}

export interface RoadmapStepToggleResponse {
  step: RoadmapStep;
  roadmap_id: number;
  roadmap_status: string;
  completed_steps: number;
  total_steps: number;
  progress_pct: number;
}

export interface ATSCheckItem {
  check: string;
  status: "pass" | "warn" | "fail";
  detail: string;
}

export interface ResumeExtractedSkill {
  slug: string;
  name: string;
  category: string;
}

export interface MissingKeywordItem {
  slug: string;
  name: string;
  category: string;
  importance: string;
  weight: number;
}

export interface ResumeScoreBreakdown {
  sections_score: number;
  ats_formatting_score: number;
  impact_clarity_score: number;
  keyword_alignment_score: number;
  weights: Record<string, number>;
}

export interface ResumeAnalysis {
  id: number;
  filename: string;
  target_career_slug: string | null;
  target_career_title: string | null;
  overall_score: number;
  score_label: string;
  score_breakdown: ResumeScoreBreakdown;
  page_count: number;
  word_count: number;
  table_count: number;
  sections_detected: string[];
  sections_missing: string[];
  ats_checks: ATSCheckItem[];
  extracted_skills: ResumeExtractedSkill[];
  missing_keywords: MissingKeywordItem[];
  suggested_career_slugs: string[];
  improvement_suggestions: string[];
  summary: string;
  skills_auto_filled: boolean;
  skills_added_count: number;
  is_ai_generated: boolean;
  ai_label: string;
  provider: string;
  model_name: string;
  fallback_used: boolean;
  created_at: string;
}

export interface ResumeHistoryItem {
  id: number;
  filename: string;
  overall_score: number;
  target_career_slug: string | null;
  extracted_skill_count: number;
  page_count: number;
  word_count: number;
  created_at: string;
}

export interface ApplyResumeSkillsResponse {
  analysis_id: number;
  added_skills: string[];
  total_profile_skills: number;
  message: string;
}

export interface CareerInsights {
  career_id: number;
  career_slug: string;
  career_title: string;
  domain: string;
  demand_level: string;
  demand_index: number;
  yoy_growth_pct: number;
  salary_range: {
    min: number;
    p25: number;
    median: number;
    p75: number;
    max: number;
    currency: string;
  };
  trending_skills: Array<{
    skill_slug: string;
    name: string;
    category: string;
    importance: string;
    job_posting_share_pct: number;
    growth_pct: number;
  }>;
  demand_history: Array<{
    period: string;
    demand_index: number;
    median_salary: number;
  }>;
  top_industries: Array<{
    industry: string;
    share_pct: number;
  }>;
  data_source: string;
  last_updated: string;
  disclaimer: string;
}

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  token?: string | null;
  signal?: AbortSignal;
}

async function requestJson<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, token, signal } = options;
  const headers: Record<string, string> = {
    Accept: "application/json",
  };
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal,
  });

  if (!response.ok) {
    let code = `HTTP_${response.status}`;
    let message = `Request failed with status ${response.status}.`;
    let details: unknown;
    let requestId: string | undefined;

    try {
      const errorBody = (await response.json()) as Partial<ApiErrorEnvelope>;
      if (errorBody.error) {
        code = errorBody.error.code || code;
        message = errorBody.error.message || message;
        details = errorBody.error.details;
        requestId = errorBody.error.request_id;
      }
    } catch {
      // Keep fallback message when error response is non-JSON.
    }

    throw new ApiError(message, response.status, code, details, requestId);
  }

  return (await response.json()) as T;
}

export function formatSalaryRange(min: number, max: number, currency = "USD"): string {
  const fmt = (val: number) =>
    new Intl.NumberFormat("en-US", {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(val);
  return `${fmt(min)} – ${fmt(max)}`;
}

export function fetchHealth(signal?: AbortSignal): Promise<HealthStatus> {
  return requestJson<HealthStatus>("/health", { signal });
}

export function registerUser(payload: {
  email: string;
  full_name: string;
  password: string;
}): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/api/v1/auth/register", {
    method: "POST",
    body: payload,
  });
}

export function loginUser(payload: {
  email: string;
  password: string;
}): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/api/v1/auth/login", {
    method: "POST",
    body: payload,
  });
}

export function fetchCurrentUser(token: string, signal?: AbortSignal): Promise<UserWithProfile> {
  return requestJson<UserWithProfile>("/api/v1/auth/me", { token, signal });
}

export function updateProfile(
  token: string,
  payload: StudentProfilePayload,
): Promise<StudentProfile> {
  return requestJson<StudentProfile>("/api/v1/profile", {
    method: "PUT",
    token,
    body: payload,
  });
}

export function deleteAccount(token: string): Promise<{ message: string }> {
  return requestJson<{ message: string }>("/api/v1/account", {
    method: "DELETE",
    token,
  });
}

export function searchSkills(query: string, signal?: AbortSignal): Promise<SkillItem[]> {
  const params = new URLSearchParams();
  if (query.trim()) {
    params.set("q", query.trim());
  }
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return requestJson<SkillItem[]>(`/api/v1/skills${suffix}`, { signal });
}

export function fetchCareers(
  params: { domain?: string; demandTrend?: string; query?: string } = {},
  signal?: AbortSignal,
): Promise<CareerSummary[]> {
  const search = new URLSearchParams();
  if (params.domain) search.set("domain", params.domain);
  if (params.demandTrend) search.set("demand_trend", params.demandTrend);
  if (params.query?.trim()) search.set("q", params.query.trim());
  const suffix = search.toString() ? `?${search.toString()}` : "";
  return requestJson<CareerSummary[]>(`/api/v1/careers${suffix}`, { signal });
}

export function fetchCareerDetail(slug: string, signal?: AbortSignal): Promise<CareerDetail> {
  return requestJson<CareerDetail>(`/api/v1/careers/${encodeURIComponent(slug)}`, { signal });
}

export function fetchMyRecommendations(
  token: string,
  topK = 5,
  signal?: AbortSignal,
): Promise<RecommendationListResponse> {
  return requestJson<RecommendationListResponse>(`/api/v1/recommendations?top_k=${topK}`, {
    token,
    signal,
  });
}

export function fetchSkillGap(
  token: string,
  careerSlug: string,
  signal?: AbortSignal,
): Promise<SkillGapAnalysisResponse> {
  return requestJson<SkillGapAnalysisResponse>(
    `/api/v1/recommendations/skill-gap/${encodeURIComponent(careerSlug)}`,
    { token, signal },
  );
}

export function fetchDetailedSkillGap(
  token: string,
  careerIdOrSlug: string | number,
  signal?: AbortSignal,
): Promise<DetailedSkillGapResponse> {
  return requestJson<DetailedSkillGapResponse>(
    `/api/v1/skill-gap/${encodeURIComponent(String(careerIdOrSlug))}`,
    { token, signal },
  );
}

export function fetchRoadmaps(
  token: string,
  careerSlug?: string,
  signal?: AbortSignal,
): Promise<RoadmapItem[]> {
  const suffix = careerSlug ? `?career_slug=${encodeURIComponent(careerSlug)}` : "";
  return requestJson<RoadmapItem[]>(`/api/v1/roadmap${suffix}`, { token, signal });
}

export function generateRoadmap(
  token: string,
  payload: {
    career_id: string | number;
    student_level: "Beginner" | "Intermediate" | "Advanced";
    weekly_hours: number;
    target_duration_months: number;
  },
): Promise<RoadmapItem> {
  return requestJson<RoadmapItem>("/api/v1/roadmap/generate", {
    method: "POST",
    token,
    body: payload,
  });
}

export function toggleRoadmapStep(
  token: string,
  stepId: number,
  isCompleted: boolean,
): Promise<RoadmapStepToggleResponse> {
  return requestJson<RoadmapStepToggleResponse>(`/api/v1/roadmap/steps/${stepId}`, {
    method: "PATCH",
    token,
    body: { is_completed: isCompleted },
  });
}

export async function analyzeResume(
  token: string,
  file: File,
  options: { targetCareer?: string; autoFillSkills?: boolean } = {},
): Promise<ResumeAnalysis> {
  const formData = new FormData();
  formData.append("file", file);
  if (options.targetCareer) {
    formData.append("target_career", options.targetCareer);
  }
  formData.append("auto_fill_skills", options.autoFillSkills ? "true" : "false");

  const response = await fetch(`${API_BASE_URL}/api/v1/resume/analyze`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
    },
    body: formData,
  });

  if (!response.ok) {
    let code = `HTTP_${response.status}`;
    let message = `Upload failed with status ${response.status}.`;
    try {
      const errorBody = (await response.json()) as Partial<ApiErrorEnvelope>;
      if (errorBody.error) {
        code = errorBody.error.code || code;
        message = errorBody.error.message || message;
      }
    } catch {
      // Keep fallback message for non-JSON errors.
    }
    throw new ApiError(message, response.status, code);
  }

  return (await response.json()) as ResumeAnalysis;
}

export function fetchResumeHistory(
  token: string,
  signal?: AbortSignal,
): Promise<ResumeHistoryItem[]> {
  return requestJson<ResumeHistoryItem[]>("/api/v1/resume/history", { token, signal });
}

export function applyResumeSkills(
  token: string,
  analysisId: number,
): Promise<ApplyResumeSkillsResponse> {
  return requestJson<ApplyResumeSkillsResponse>(`/api/v1/resume/${analysisId}/apply-skills`, {
    method: "POST",
    token,
  });
}

export function fetchCareerInsights(
  careerIdOrSlug: string | number,
  signal?: AbortSignal,
): Promise<CareerInsights> {
  return requestJson<CareerInsights>(
    `/api/v1/insights/${encodeURIComponent(String(careerIdOrSlug))}`,
    { signal },
  );
}
