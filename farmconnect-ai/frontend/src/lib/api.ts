export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export class ApiError extends Error {
  code: string;
  messages: Record<string, string>;
  nextStep?: string;
  status: number;

  constructor(
    status: number,
    code: string,
    message: string,
    messages?: Record<string, string>,
    nextStep?: string
  ) {
    super(message);
    this.status = status;
    this.code = code;
    this.messages = messages ?? { en: message, kn: message, hi: message };
    this.nextStep = nextStep;
  }
}

interface QueuedAction {
  id: string;
  path: string;
  method: string;
  body?: unknown;
  createdAt: number;
}

const OFFLINE_QUEUE_KEY = "farmconnect_offline_queue";

export function getOfflineQueue(): QueuedAction[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(OFFLINE_QUEUE_KEY) || "[]");
  } catch {
    return [];
  }
}

export function enqueueOfflineAction(path: string, method: string, body?: unknown): void {
  if (typeof window === "undefined") return;
  const q = getOfflineQueue();
  q.push({ id: `${Date.now()}`, path, method, body, createdAt: Date.now() });
  localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(q));
}

export async function flushOfflineQueue(token?: string | null): Promise<number> {
  if (typeof window === "undefined" || !navigator.onLine) return 0;
  const q = getOfflineQueue();
  if (!q.length) return 0;
  const remaining: QueuedAction[] = [];
  let flushed = 0;
  for (const item of q) {
    try {
      await apiFetch(item.path, {
        method: item.method,
        body: item.body ? JSON.stringify(item.body) : undefined,
        token
      });
      flushed += 1;
    } catch {
      remaining.push(item);
    }
  }
  localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(remaining));
  return flushed;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit & { token?: string | null; lang?: string; retries?: number } = {}
): Promise<T> {
  const { token, lang = "kn", retries = 1, ...init } = options;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "Accept-Language": lang,
    ...(init.headers as Record<string, string> | undefined)
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let lastErr: unknown;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const res = await fetch(`${API_BASE_URL}${path}`, {
        ...init,
        headers
      });
      const text = await res.text();
      const parsed = text ? JSON.parse(text) : {};
      if (!res.ok) {
        const err = parsed?.error;
        throw new ApiError(
          res.status,
          err?.code || "API_ERROR",
          err?.message || res.statusText,
          err?.messages,
          err?.next_step
        );
      }
      return parsed as T;
    } catch (e) {
      lastErr = e;
      if (e instanceof ApiError && e.status < 500) {
        throw e;
      }
      if (attempt < retries) {
        await new Promise((r) => setTimeout(r, 350 * (attempt + 1)));
      }
    }
  }
  throw lastErr;
}
