import type { Analysis, Selection } from "./types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export async function runAnalysis(input: {
  home_odds: number; draw_odds: number; away_odds: number;
  selection: Selection; model_probability: number;
  bankroll: number; kelly_fraction: number;
}): Promise<Analysis> {
  const response = await fetch(`${BASE_URL}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail?.[0]?.msg ?? body?.detail ?? "Analysis request failed");
  }
  return response.json();
}
