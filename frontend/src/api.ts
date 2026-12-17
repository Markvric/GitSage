import type { Issue, IssuePage, SyncResult } from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api/v1").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.headers || {})
    }
  });

  const raw = await response.text();
  let payload: unknown = null;
  try {
    payload = raw ? JSON.parse(raw) : null;
  } catch {
    payload = raw;
  }

  if (!response.ok) {
    const detail =
      typeof payload === "object" && payload !== null && "detail" in payload
        ? String((payload as { detail: unknown }).detail)
        : `Request failed (${response.status})`;
    throw new Error(detail);
  }

  return payload as T;
}

function normalizeIssuePage(payload: unknown): IssuePage {
  if (Array.isArray(payload)) {
    return { items: payload as Issue[], total: payload.length };
  }

  if (typeof payload === "object" && payload !== null) {
    const data = payload as Record<string, unknown>;
    const candidates = [data.items, data.issues, data.results, data.data];
    const items = candidates.find(Array.isArray) as Issue[] | undefined;
    const totalValue = data.total ?? data.count ?? data.total_count;
    return {
      items: items || [],
      total: typeof totalValue === "number" ? totalValue : (items || []).length
    };
  }

  return { items: [], total: 0 };
}

export async function fetchIssues(skip = 0, limit = 100): Promise<IssuePage> {
  const payload = await request<unknown>(`/issues/?skip=${skip}&limit=${limit}`);
  return normalizeIssuePage(payload);
}

export async function syncRepository(
  owner: string,
  repo: string,
  state: string,
  maxPages: number
): Promise<SyncResult> {
  return request<SyncResult>(
    `/github/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/sync?state=${encodeURIComponent(state)}&max_pages=${maxPages}`,
    { method: "POST" }
  );
}

export async function checkHealth(): Promise<boolean> {
  try {
    const response = await fetch("/health");
    return response.ok;
  } catch {
    return false;
  }
}
