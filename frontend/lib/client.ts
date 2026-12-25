import type { components } from "./api-types";

export type Schemas = components["schemas"];

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

export async function api<T>(path: string, params?: URLSearchParams, signal?: AbortSignal, method = "GET"): Promise<T> {
  const query = params?.toString();
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}${query ? `?${query}` : ""}`, { method, signal });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(0, "unreachable", "Il server dell'Osservatorio non risponde.");
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { code?: string; message?: string; detail?: string } | null;
    const code = body?.code ?? (response.status >= 500 && !body ? "unreachable" : "http_error");
    throw new ApiError(response.status, code, body?.message ?? body?.detail ?? `Errore ${response.status}`);
  }
  return (await response.json()) as T;
}
