import type { AnalysisResult, Catalog, RunSummary } from "./types";

const API = "/api/backend";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export function getCatalog(): Promise<Catalog> {
  return request<Catalog>("/catalog");
}

export async function getRuns(): Promise<RunSummary[]> {
  const payload = await request<{ runs: RunSummary[] }>("/runs?limit=12");
  return payload.runs;
}

export function getRun(runId: string): Promise<AnalysisResult> {
  return request<AnalysisResult>(`/runs/${encodeURIComponent(runId)}`);
}

export function analyzeChange(changeDescription: string, signal?: AbortSignal): Promise<AnalysisResult> {
  return request<AnalysisResult>("/analyze", {
    method: "POST",
    body: JSON.stringify({ change_description: changeDescription, allow_external_tts: false }),
    signal,
  });
}
