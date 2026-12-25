export const API_URL: string = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export type Dataset = {
  id: string;
  original_filename: string;
  size_bytes: number;
  created_at: string;
};

export type Cell = string | number | boolean | null;

export type AskResult =
  | { status: "ok"; plan: unknown; columns: string[]; rows: Cell[][]; row_count: number }
  | { status: "rejected"; errors: string[] }
  | { status: "unsupported" | "needs_clarification" | "invalid_plan"; message: string };

export type HistoryRun = {
  id: string;
  question: string;
  status: string;
  plan_json: unknown;
  row_count: number | null;
  latency_ms: number;
  message: string | null;
  created_at: string;
};

export function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : "Something went wrong";
}

async function readError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    const detail = body.detail;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => {
          if (typeof item === "string") {
            return item;
          }
          return typeof item === "object" && item !== null && "msg" in item ? item.msg : undefined;
        })
        .filter((message): message is string => typeof message === "string");
      if (messages.length > 0) {
        return messages.join("; ");
      }
    }
  } catch {
    // The response body was not JSON.
  }
  return `Request failed (${response.status})`;
}

async function request<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(init.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const response = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!response.ok) {
    throw new Error(await readError(response));
  }
  if (response.status === 204) {
    // "No Content": the server succeeded and sent no body, so there is nothing to parse.
    return undefined as T;
  }
  return (await response.json()) as T;
}

function jsonPost(body: unknown): RequestInit {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

export function getHealth(): Promise<{ status: string }> {
  return request("/health");
}

export async function register(email: string, password: string): Promise<void> {
  await request("/api/v1/auth/register", jsonPost({ email, password }));
}

export async function login(email: string, password: string): Promise<string> {
  const data = await request<{ access_token: string }>("/api/v1/auth/login", jsonPost({ email, password }));
  return data.access_token;
}

export function listDatasets(token: string): Promise<Dataset[]> {
  return request("/api/v1/datasets", {}, token);
}

export function uploadDataset(token: string, file: File): Promise<Dataset> {
  const form = new FormData();
  form.append("file", file);
  return request("/api/v1/datasets", { method: "POST", body: form }, token);
}

export function askQuestion(token: string, datasetId: string, question: string): Promise<AskResult> {
  return request(`/api/v1/datasets/${datasetId}/ask`, jsonPost({ question }), token);
}

export function getHistory(token: string, datasetId: string): Promise<HistoryRun[]> {
  return request(`/api/v1/datasets/${datasetId}/history`, {}, token);
}

export async function deleteDataset(token: string, datasetId: string): Promise<void> {
  await request<void>(`/api/v1/datasets/${datasetId}`, { method: "DELETE" }, token);
}