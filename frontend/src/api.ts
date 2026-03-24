import type { AskResponse, HealthResponse } from "./types";

const BASE = "http://localhost:8000";

export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetch(`${BASE}/health`);
  if (!res.ok) throw new Error("Health check failed");
  return res.json();
}

export async function askQuestion(
  question: string,
  topK?: number
): Promise<AskResponse> {
  const res = await fetch(`${BASE}/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, top_k: topK }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json();
}

export async function triggerIngest(): Promise<Record<string, unknown>> {
  const res = await fetch(`${BASE}/ingest`, { method: "POST" });
  if (!res.ok) throw new Error("Ingestion failed");
  return res.json();
}
