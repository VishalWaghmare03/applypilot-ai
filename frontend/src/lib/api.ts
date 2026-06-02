export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

export type User = {
  id: number;
  email: string;
  full_name: string | null;
  is_active: boolean;
  current_salary_lpa: number;
  min_experience_years: number;
  max_experience_years: number;
};

export type Metrics = {
  jobs_found: number;
  jobs_applied: number;
  average_match_score: number;
  interviews: number;
  offers: number;
  shortlisted: number;
  status_breakdown: Record<string, number>;
};

export type Charts = {
  applications_per_week: Record<string, number>;
  match_score_distribution: Record<string, number>;
  source_performance: Record<string, number>;
};

export type Job = {
  id: number;
  source: string;
  external_id: string;
  url: string;
  title: string;
  company: string;
  location: string | null;
  description: string | null;
  min_experience: number | null;
  max_experience: number | null;
  min_salary_lpa: number | null;
  max_salary_lpa: number | null;
  skills: string[] | null;
  posted_at: string | null;
  match_score: number | null;
  match_breakdown: Record<string, unknown> | null;
  discovered_at: string;
};

export type Resume = {
  id: number;
  label: string;
  file_path: string;
  parsed: Record<string, unknown> | null;
  embedding_id: string | null;
  is_default: boolean;
  is_generated: boolean;
  created_at: string;
};

export type Application = {
  id: number;
  job_id: number;
  resume_id: number | null;
  status: string;
  match_score: number | null;
  cover_letter: string | null;
  tailored_resume_path: string | null;
  recruiter_message: string | null;
  notes: string | null;
  applied_at: string;
};

export type Credential = {
  id: number;
  portal: string;
  username: string;
};

type ApiOptions = RequestInit & {
  token?: string | null;
};

async function parseResponse<T>(response: Response): Promise<T> {
  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const data = text ? JSON.parse(text) : null;

  if (!response.ok) {
    const detail = data?.detail || response.statusText;
    throw new Error(typeof detail === "string" ? detail : "Request failed");
  }

  return data as T;
}

export async function api<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.token) {
    headers.set("Authorization", `Bearer ${options.token}`);
  }
  if (!(options.body instanceof FormData) && options.body) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers
  });
  return parseResponse<T>(response);
}

export async function login(email: string, password: string) {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);

  return api<{ access_token: string; token_type: string }>("/auth/login", {
    method: "POST",
    body: form,
    headers: {
      "Content-Type": "application/x-www-form-urlencoded"
    }
  });
}

export async function register(email: string, password: string, fullName: string) {
  return api<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify({
      email,
      password,
      full_name: fullName || null
    })
  });
}
