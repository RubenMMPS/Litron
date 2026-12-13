import { useEffect, useRef, useState } from "react";
import { useNavigate, useRevalidator } from "react-router";
import { ApiError, api, chatStream, type AgentEvent, type Failure, type HistoryTurn } from "../lib/api";
import { shortModel, toolDetail, toolLabel } from "../lib/format";
import { ConfirmDialog } from "./ConfirmDialog";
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
    <div className="chat">
      <div className="messages" ref={scrollRef} aria-live="polite">
        {empty && (
          <div className="empty">
            <div className="empty-mark" aria-hidden="true">L</div>
            <h1>¿En qué te ayudo?</h1>
            <p>Pregúntame por tus proyectos, tus notas o cualquier duda de programación.</p>
          </div>
        )}
        {items.map((item) => (
          <Message key={item.id} item={item} />
        ))}
        {live && <Activity live={live} />}
      </div>
      <form
        className="composer"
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
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              submit();
            }
          }}
        />
        <button className="btn primary send" type="submit" disabled={running || !draft.trim()} aria-label="Enviar">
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
      <div className="msg user">
        <div className="bubble">{item.text}</div>
      </div>
    );
  }
  if (item.role === "error") {
    return (
      <div className="msg">
        <div className="bubble error">{item.text}</div>
      </div>
    );
  }
  const fallback = item.failures?.[0];
  return (
    <div className="msg">
      <div className="bubble">
        <Markdown text={item.text} />
        <div className="meta">
          {item.model && <span className="chip model">{shortModel(item.model)}</span>}
          {(item.tools ?? []).map((tool) => (
            <span className="chip" key={tool}>
              {tool}
            </span>
          ))}
          {fallback && (
            <span className="chip warn" title={fallback.reason}>
              {shortModel(fallback.model)} no disponible
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

function Activity({ live }: { live: Live }) {
  return (
    <div className="msg">
      <div className="activity" role="status">
        <div className="phase">
          <span className="pulse" aria-hidden="true" />
          {PHASE_LABEL[live.phase]}
        </div>
        {live.steps.map((step, index) => (
          <div className={`step ${step.state}`} key={index}>
            <span className="step-icon" aria-hidden="true">
              {step.state === "running" ? "…" : step.state === "ok" ? "✓" : "✗"}
            </span>
            <span>{toolLabel(step.name)}</span>
            {step.detail && <code>{step.detail}</code>}
          </div>
        ))}
        {live.fallbacks.map((fallback, index) => (
          <div className="step warn" key={`f${index}`} title={fallback.reason}>
            <span className="step-icon" aria-hidden="true">!</span>
            <span>{shortModel(fallback.model)} no respondió, probando otro modelo</span>
          </div>
        ))}
        {live.notices.map((notice, index) => (
          <div className="step" key={`n${index}`}>
            <span className="step-icon" aria-hidden="true">i</span>
            <span>{notice}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
