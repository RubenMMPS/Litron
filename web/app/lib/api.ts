const BASE: string = import.meta.env.VITE_API_URL ?? "";
const TOKEN_KEY = "litron.token";

export type Status = {
  models: string[];
  active: string;
  mcp: Record<string, string>;
  busy: boolean;
};
export type Session = { id: string; title: string; turns: number; updated: string };
export type HistoryTurn = {
  time: string | null;
  user: string;
  reply: string;
  model: string | null;
  tools: string[] | null;
};
export type SessionDetail = Session & { summarized: boolean; history: HistoryTurn[] };
export type SearchHit = { id: string; title: string; snippet: string };
export type Briefing = {
  greeting: string;
  date: string;
  summary: string;
  spoken: string;
  sections: { title: string; items: string[] }[];
};
export type Reminder = { when: string; text: string };
export type ToolInfo = { name: string; description: string };
export type Failure = { model: string; reason: string };

export type AgentEvent =
  | { type: "session"; id: string }
  | { type: "queued" }
  | { type: "tool.start"; name: string; args: Record<string, unknown> }
  | { type: "tool.end"; name: string; ok: boolean }
  | { type: "fallback"; model: string; reason: string }
  | { type: "notice"; text: string }
  | { type: "confirm.request"; id: string; summary: string }
  | { type: "confirm.resolved"; id: string; allow: boolean; timeout: boolean }
  | { type: "message"; text: string }
  | { type: "done"; model: string | null; tools: string[]; failures: Failure[] }
  | { type: "error"; code: string; message: string };

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string) {
  try {
    localStorage.setItem(TOKEN_KEY, token);
  } catch {}
}

export function clearToken() {
  try {
    localStorage.removeItem(TOKEN_KEY);
  } catch {}
}

function headers(json = false): HeadersInit {
  const result: Record<string, string> = { Authorization: `Bearer ${getToken() ?? ""}` };
  if (json) result["Content-Type"] = "application/json";
  return result;
}

async function fail(response: Response): Promise<never> {
  let message = response.statusText;
  try {
    const body = await response.json();
    if (typeof body.detail === "string") message = body.detail;
  } catch {}
  throw new ApiError(response.status, message);
}

async function request<T>(path: string, init: RequestInit = {}, json = false): Promise<T> {
  if (!getToken()) throw new ApiError(401, "Sin token");
  let response: Response;
  try {
    response = await fetch(BASE + path, { ...init, headers: { ...headers(json), ...(init.headers ?? {}) } });
  } catch {
    throw new ApiError(0, "No se puede conectar con Litron");
  }
  if (!response.ok) await fail(response);
  return response.json() as Promise<T>;
}

async function binary(path: string, init: RequestInit): Promise<Response> {
  if (!getToken()) throw new ApiError(401, "Sin token");
  let response: Response;
  try {
    response = await fetch(BASE + path, { ...init, headers: { ...headers(), ...(init.headers ?? {}) } });
  } catch {
    throw new ApiError(0, "No se puede conectar con Litron");
  }
  if (!response.ok) await fail(response);
  return response;
}

export const api = {
  status: () => request<Status>("/status"),
  sessions: () => request<Session[]>("/sessions"),
  session: (id: string) => request<SessionDetail>(`/sessions/${encodeURIComponent(id)}`),
  search: (query: string) => request<SearchHit[]>(`/sessions/search?q=${encodeURIComponent(query)}`),
  rename: (id: string, title: string) =>
    request<{ ok: true }>(`/sessions/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify({ title }) }, true),
  remove: (id: string) => request<{ ok: true }>(`/sessions/${encodeURIComponent(id)}`, { method: "DELETE" }),
  notes: () => request<string[]>("/notes"),
  note: (name: string) => request<{ name: string; content: string }>(`/notes/${name.split("/").map(encodeURIComponent).join("/")}`),
  projects: () => request<{ summary: string }>("/projects"),
  tools: () => request<ToolInfo[]>("/tools"),
  briefing: () => request<Briefing>("/briefing"),
  reminders: () => request<Reminder[]>("/reminders"),
  pushKey: () => request<{ key: string }>("/push/key"),
  pushSubscribe: (subscription: PushSubscriptionJSON) =>
    request<{ ok: true }>("/push/subscribe", { method: "POST", body: JSON.stringify(subscription) }, true),
  pushUnsubscribe: (endpoint: string) =>
    request<{ ok: true }>("/push/unsubscribe", { method: "POST", body: JSON.stringify({ endpoint }) }, true),
  pushTest: () => request<{ sent: number }>("/push/test", { method: "POST" }),
  voiceStatus: () => request<{ available: boolean }>("/voice/status"),
  transcribe: async (audio: Blob): Promise<string> => {
    const response = await binary("/voice/transcribe", {
      method: "POST",
      body: audio,
      headers: { "Content-Type": audio.type || "application/octet-stream" },
    });
    return ((await response.json()) as { text: string }).text;
  },
  speak: async (text: string): Promise<Blob | null> => {
    const response = await binary("/voice/speak", {
      method: "POST",
      body: JSON.stringify({ text }),
      headers: { "Content-Type": "application/json" },
    });
    return response.status === 204 ? null : response.blob();
  },
  confirm: (id: string, allow: boolean) =>
    request<{ ok: true }>(`/confirm/${encodeURIComponent(id)}`, { method: "POST", body: JSON.stringify({ allow }) }, true),
};

export async function* chatStream(
  body: { message: string; session: string | null; voice?: boolean },
  signal: AbortSignal,
): AsyncGenerator<AgentEvent> {
  let response: Response;
  try {
    response = await fetch(BASE + "/chat", {
      method: "POST",
      headers: headers(true),
      body: JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError(0, "No se puede conectar con Litron");
  }
  if (!response.ok) await fail(response);
  if (!response.body) throw new ApiError(0, "El navegador no admite streaming");
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let cut = buffer.indexOf("\n\n");
    while (cut !== -1) {
      const block = buffer.slice(0, cut);
      buffer = buffer.slice(cut + 2);
      const data = block
        .split("\n")
        .filter((line) => line.startsWith("data: "))
        .map((line) => line.slice(6))
        .join("\n");
      if (data) yield JSON.parse(data) as AgentEvent;
      cut = buffer.indexOf("\n\n");
    }
  }
}
