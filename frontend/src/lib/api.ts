const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8101/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("ledgeros_access");
}

export function setTokens(access: string, refresh: string): void {
  window.localStorage.setItem("ledgeros_access", access);
  window.localStorage.setItem("ledgeros_refresh", refresh);
}

export function clearTokens(): void {
  window.localStorage.removeItem("ledgeros_access");
  window.localStorage.removeItem("ledgeros_refresh");
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getAccessToken();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 204) return undefined as T;

  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("text/csv")) {
    return (await res.text()) as T;
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg =
      data.detail ||
      (typeof data === "object" ? Object.values(data).flat().join(" ") : "") ||
      `Request failed (${res.status})`;
    throw new ApiError(res.status, msg);
  }
  return data as T;
}
