import type { components } from "./api-types";

export type Schemas = components["schemas"];

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

type ErrorBody = { code?: string; message?: string; detail?: string | { msg: string }[] };

export async function api<T>(
  path: string,
  params?: URLSearchParams,
  signal?: AbortSignal,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const query = params?.toString();
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}${query ? `?${query}` : ""}`, {
      method,
      signal,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(0, "unreachable", "Il server dell'Osservatorio non risponde.");
  }
  if (!response.ok) {
    const error = (await response.json().catch(() => null)) as ErrorBody | null;
    const code = error?.code ?? (response.status >= 500 && !error ? "unreachable" : "http_error");
    const detail = Array.isArray(error?.detail) ? error.detail.map((d) => d.msg).join("; ") : error?.detail;
    throw new ApiError(response.status, code, error?.message ?? detail ?? `Errore ${response.status}`);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export const send = <T,>(method: "POST" | "PATCH" | "PUT" | "DELETE", path: string, body?: unknown) =>
  api<T>(path, undefined, undefined, method, body);
