export type ConfidenceTier = "high" | "medium" | "low";
export type AirRiskTier =
  | "good"
  | "moderate"
  | "sensitive_caution"
  | "unhealthy"
  | "hazardous";

export interface HourlySlot {
  hour_label: string;
  us_aqi: number;
  pm2_5: number;
  risk_tier: AirRiskTier;
}

export interface PracticeWindow {
  start_hour: string;
  end_hour: string;
  avg_aqi: number;
  max_aqi: int_like;
  risk_tier: AirRiskTier;
}

type int_like = number;

export interface GroundEvaluation {
  ground_id: string;
  name: string;
  city: string;
  station_name: string;
  station_distance_km: number;
  staleness_minutes: number;
  last_reported_label: string;
  data_source: "open_meteo_live" | "winter_smog_fallback";
  reported_aqi: number;
  pm2_5: number;
  pm10: number;
  confidence_score: number;
  confidence_tier: ConfidenceTier;
  estimated_aqi_low: number;
  estimated_aqi_high: number;
  effective_risk_score: number;
  risk_tier: AirRiskTier;
  reliability_warning: string | null;
  best_window: PracticeWindow | null;
  hourly_slots: HourlySlot[];
}

export interface GroundCreateInput {
  name: string;
  city: string;
  latitude: number;
  longitude: number;
  station_name: string;
  station_distance_km: number;
  staleness_minutes: number;
}

export interface CaptainNote {
  note_id: string;
  ground_id: string;
  note: string;
  created_at: string;
}

export interface AgentTraceStep {
  agent_name: string;
  role: string;
  status: "completed" | "fallback";
  duration_ms: number;
  detail: string;
}

export interface PracticeAdviceResponse {
  question: string;
  provider_used: "gemini" | "mock_fallback";
  model_id: string;
  fallback_reason: string | null;
  recommended_ground_name: string;
  recommended_time_window: string;
  headline: string;
  verified_reasoning: string[];
  uncertainty_caveats: string[];
  safety_actions: string[];
  execution_trace: AgentTraceStep[];
}

export interface HealthStatus {
  status: string;
  service: string;
  llm_provider: string;
  storage: string;
}

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    let detail = `API error (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      // keep default detail
    }
    throw new Error(detail);
  }

  return response.json() as Promise<T>;
}

export function fetchHealth(): Promise<HealthStatus> {
  return apiRequest<HealthStatus>("/health");
}

export function fetchGrounds(staleTrap: boolean): Promise<GroundEvaluation[]> {
  return apiRequest<GroundEvaluation[]>(`/api/grounds?stale_trap=${staleTrap}`);
}

export function createGround(payload: GroundCreateInput) {
  return apiRequest("/api/grounds", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchNotes(): Promise<CaptainNote[]> {
  return apiRequest<CaptainNote[]>("/api/notes");
}

export function createNote(groundId: string, note: string): Promise<CaptainNote> {
  return apiRequest<CaptainNote>("/api/notes", {
    method: "POST",
    body: JSON.stringify({ ground_id: groundId, note }),
  });
}

export function requestPracticeAdvice(
  question: string,
  staleTrapMode: boolean
): Promise<PracticeAdviceResponse> {
  return apiRequest<PracticeAdviceResponse>("/api/advisor/recommend", {
    method: "POST",
    body: JSON.stringify({ question, stale_trap_mode: staleTrapMode }),
  });
}
