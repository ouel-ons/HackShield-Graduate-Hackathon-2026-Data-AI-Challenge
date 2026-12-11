
import type {
  Claim,
  Health,
  ProcessingResult,
  BatchResponse,
} from "@/types/api";

async function request<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`/backend${endpoint}`, {
    ...options,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    signal: options.signal ?? AbortSignal.timeout(60000),
  });

  if (!response.ok) {
    throw new Error(
      `Backend request failed: HTTP ${response.status}`,
    );
  }

  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<Health>("/health"),

  claims: () => request<Claim[]>("/claims"),

  claim: (id: string) =>
    request<Claim>(`/claims/${encodeURIComponent(id)}`),

  analyze: (id: string) =>
    request<ProcessingResult>(
      `/claims/${encodeURIComponent(id)}/analyze`,
      { method: "POST" },
    ),

  analyzeBatch: (ids: string[] = []) =>
    request<BatchResponse>("/analyze/batch", {
      method: "POST",
      body: JSON.stringify({ claim_ids: ids }),
    }),
};
