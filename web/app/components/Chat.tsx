import { useEffect, useRef, useState } from "react";
import { useNavigate, useRevalidator } from "react-router";
import { ApiError, api, chatStream, type AgentEvent, type Failure, type HistoryTurn } from "../lib/api";
import { shortModel, toolDetail, toolLabel } from "../lib/format";
import { chip, chipModel, chipWarn } from "../lib/ui";
import { ConfirmDialog } from "./ConfirmDialog";
import { Mark } from "./Mark";
import { Markdown } from "./Markdown";

type Item =
  | { id: string; role: "user"; text: string }
  | { id: string; role: "assistant"; text: string; model?: string | null; tools?: string[]; failures?: Failure[] }
  | { id: string; role: "error"; text: string };

type Step = { name: string; detail: string; state: "running" | "ok" | "failed" };
type Live = { phase: "queued" | "thinking" | "tool" | "confirm"; steps: Step[]; notices: string[]; fallbacks: Failure[] };

let counter = 0;
const nextId = () => `i${++counter}`;

function fromHistory(history: HistoryTurn[]): Item[] {
  return history.flatMap((turn): Item[] => [
    { id: nextId(), role: "user", text: turn.user },
    { id: nextId(), role: "assistant", text: turn.reply, model: turn.model, tools: turn.tools ?? [] },
  ]);
}

const PHASE_LABEL: Record<Live["phase"], string> = {
  queued: "Esperando turno: Litron está atendiendo otra conversación",
  thinking: "Pensando",
  tool: "Trabajando",
  confirm: "Esperando tu confirmación",
};

export function Chat({ sessionId, history }: { sessionId: string | null; history: HistoryTurn[] }) {
  const navigate = useNavigate();
  const revalidator = useRevalidator();
  const [items, setItems] = useState<Item[]>(() => fromHistory(history));
  const [live, setLive] = useState<Live | null>(null);
  const [confirm, setConfirm] = useState<{ id: string; summary: string } | null>(null);
  const [draft, setDraft] = useState("");
  const abortRef = useRef<AbortController | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const running = live !== null;

  useEffect(() => () => abortRef.current?.abort(), []);

  useEffect(() => {
    const box = scrollRef.current;
    if (box) box.scrollTo({ top: box.scrollHeight });
  }, [items, live]);

  useEffect(() => {
    const input = inputRef.current;
    if (!input) return;
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 180)}px`;
  }, [draft]);

  function push(item: Item) {
    setItems((current) => [...current, item]);
  }

  function patchLive(change: (current: Live) => Live) {
    setLive((current) => (current ? change(current) : current));
  }

  async function send(text: string) {
    const controller = new AbortController();
    abortRef.current = controller;
    let session = sessionId;
    let finished = false;
    push({ id: nextId(), role: "user", text });
    setLive({ phase: "thinking", steps: [], notices: [], fallbacks: [] });

    function handle(event: AgentEvent) {
      switch (event.type) {
        case "session":
          session = event.id;
          break;
        case "queued":
          patchLive((l) => ({ ...l, phase: "queued" }));
          break;
        case "tool.start":
          patchLive((l) => ({
            ...l,
            phase: "tool",
            steps: [...l.steps, { name: event.name, detail: toolDetail(event.args), state: "running" }],
          }));
          break;
        case "tool.end":
          patchLive((l) => {
            const steps = [...l.steps];
            const index = steps.findLastIndex((s) => s.name === event.name && s.state === "running");
            if (index >= 0) steps[index] = { ...steps[index], state: event.ok ? "ok" : "failed" };
            return { ...l, phase: "thinking", steps };
          });
          break;
        case "fallback":
          patchLive((l) => ({ ...l, fallbacks: [...l.fallbacks, { model: event.model, reason: event.reason }] }));
          break;
        case "notice":
          patchLive((l) => ({ ...l, notices: [...l.notices, event.text] }));
          break;
        case "confirm.request":
          setConfirm({ id: event.id, summary: event.summary });
          patchLive((l) => ({ ...l, phase: "confirm" }));
          break;
        case "confirm.resolved":
          setConfirm(null);
          patchLive((l) => ({ ...l, phase: "thinking" }));
          break;
        case "message":
          push({ id: nextId(), role: "assistant", text: event.text });
          break;
        case "done":
          finished = true;
          setItems((current) => {
            const copy = [...current];
            const last = copy.findLastIndex((item) => item.role === "assistant");
            if (last >= 0) {
              copy[last] = { ...copy[last], model: event.model, tools: event.tools, failures: event.failures } as Item;
            }
            return copy;
          });
          break;
        case "error":
          finished = true;
          push({ id: nextId(), role: "error", text: event.message });
          break;
      }
    }

    try {
      for await (const event of chatStream({ message: text, session }, controller.signal)) handle(event);
      if (!finished) {
        push({
          id: nextId(),
          role: "error",
          text: "Se perdió la conexión antes de terminar. La respuesta puede haberse guardado: recarga la conversación.",
        });
      }
    } catch (error) {
      if (controller.signal.aborted) return;
      if (error instanceof ApiError && error.status === 401) {
        navigate("/login");
        return;
      }
      push({ id: nextId(), role: "error", text: error instanceof Error ? error.message : "Error desconocido" });
    }
    setLive(null);
    setConfirm(null);
    if (!sessionId && session) {
      navigate(`/c/${session}`, { replace: true });
    } else {
      revalidator.revalidate();
    }
  }

  function submit() {
    const text = draft.trim();
    if (!text || running) return;
    setDraft("");
    void send(text);
  }

  async function answer(allow: boolean) {
    if (!confirm) return;
    const { id } = confirm;
    setConfirm(null);
    try {
      await api.confirm(id, allow);
    } catch {}
  }

  const empty = items.length === 0 && !running;

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div
        className="mx-auto flex min-h-0 w-full max-w-3xl flex-1 flex-col gap-3.5 overflow-y-auto px-4 py-5"
        ref={scrollRef}
        aria-live="polite"
      >
        {empty && (
          <div className="m-auto grid justify-items-center gap-2.5 text-center text-muted">
            <Mark />
            <h1 className="text-2xl font-semibold text-fg">¿En qué te ayudo?</h1>
            <p className="m-0 max-w-[34ch]">Pregúntame por tus proyectos, tus notas o cualquier duda de programación.</p>
          </div>
        )}
        {items.map((item) => (
          <Message key={item.id} item={item} />
        ))}
        {live && <Activity live={live} />}
      </div>
      <form
        className="mx-auto flex w-full max-w-3xl items-end gap-2 px-4 pb-[max(1rem,env(safe-area-inset-bottom))] pt-2"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <textarea
          ref={inputRef}
          rows={1}
          value={draft}
          placeholder="Escribe a Litron…"
          aria-label="Mensaje"
          enterKeyHint="send"
          className="max-h-44 flex-1 resize-none rounded-2xl border border-line bg-panel px-3.5 py-2.5 leading-snug text-fg placeholder:text-muted"
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              submit();
            }
          }}
        />
        <button className="inline-grid size-11 shrink-0 cursor-pointer place-items-center rounded-xl border border-accent bg-accent text-xl font-semibold text-accent-ink transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-45" type="submit" disabled={running || !draft.trim()} aria-label="Enviar">
          ↑
        </button>
      </form>
      {confirm && <ConfirmDialog summary={confirm.summary} onAnswer={answer} />}
    </div>
  );
}

function Message({ item }: { item: Item }) {
  if (item.role === "user") {
    return (
      <div className="flex justify-end">
        <div
          className="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl border border-accent bg-accent-soft px-3.5 py-2.5"
          data-role="user"
        >
          {item.text}
        </div>
      </div>
    );
  }
  if (item.role === "error") {
    return (
      <div className="flex">
        <div className="max-w-full break-words rounded-2xl border border-danger bg-panel px-3.5 py-2.5 text-danger" data-role="error">
          {item.text}
        </div>
      </div>
    );
  }
  const fallback = item.failures?.[0];
  const tools = item.tools ?? [];
  return (
    <div className="flex">
      <div className="min-w-0 max-w-full break-words rounded-2xl border border-line bg-panel px-3.5 py-2.5" data-role="assistant">
        <Markdown text={item.text} />
        {(item.model || tools.length > 0 || fallback) && (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {item.model && (
              <span className={chipModel} data-testid="model-chip">
                {shortModel(item.model)}
              </span>
            )}
            {tools.map((tool) => (
              <span className={chip} key={tool} data-testid="tool-chip">
                {tool}
              </span>
            ))}
            {fallback && (
              <span className={chipWarn} title={fallback.reason} data-testid="fallback-chip">
                {shortModel(fallback.model)} no disponible
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

const STEP_ICON: Record<Step["state"], string> = { running: "…", ok: "✓", failed: "✗" };
const STEP_COLOR: Record<Step["state"], string> = { running: "text-muted", ok: "text-ok", failed: "text-danger" };

function Activity({ live }: { live: Live }) {
  return (
    <div className="flex">
      <div
        className="grid min-w-56 gap-1.5 rounded-2xl border border-dashed border-accent bg-accent-soft px-3.5 py-2.5 text-sm"
        role="status"
        data-testid="activity"
      >
        <div className="flex items-center gap-2 font-semibold text-accent" data-testid="phase">
          <span className="size-2 animate-pulse rounded-full bg-accent motion-reduce:animate-none" aria-hidden="true" />
          {PHASE_LABEL[live.phase]}
        </div>
        {live.steps.map((step, index) => (
          <div className="flex flex-wrap items-center gap-2 text-muted" key={index} data-testid="step" data-state={step.state}>
            <span className={`w-4 text-center font-bold ${STEP_COLOR[step.state]}`} aria-hidden="true">
              {STEP_ICON[step.state]}
            </span>
            <span>{toolLabel(step.name)}</span>
            {step.detail && <code className="rounded-md bg-bg px-1.5 font-mono text-xs">{step.detail}</code>}
          </div>
        ))}
        {live.fallbacks.map((fallback, index) => (
          <div className="flex items-center gap-2 text-muted" key={`f${index}`} title={fallback.reason} data-testid="fallback-step">
            <span className="w-4 text-center font-bold text-warn" aria-hidden="true">!</span>
            <span>{shortModel(fallback.model)} no respondió, probando otro modelo</span>
          </div>
        ))}
        {live.notices.map((notice, index) => (
          <div className="flex items-center gap-2 text-muted" key={`n${index}`}>
            <span className="w-4 text-center font-bold" aria-hidden="true">i</span>
            <span>{notice}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
