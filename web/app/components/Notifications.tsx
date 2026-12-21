import { useEffect, useState } from "react";
import { useRevalidator } from "react-router";
import { ApiError, api, type Reminder } from "../lib/api";
import { btn, btnPrimary } from "../lib/ui";

type State = "loading" | "unsupported" | "unavailable" | "denied" | "off" | "on";

function keyBytes(key: string): Uint8Array<ArrayBuffer> {
  const padded = key.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (key.length % 4)) % 4);
  const raw = atob(padded);
  const bytes = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return bytes;
}

function supported() {
  return "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
}

async function registration() {
  return (await navigator.serviceWorker.getRegistration()) ?? null;
}

export function Notifications({ reminders }: { reminders: Reminder[] }) {
  const revalidator = useRevalidator();
  const [state, setState] = useState<State>("loading");
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let alive = true;
    async function check() {
      if (!supported()) return setState("unsupported");
      const reg = await registration();
      if (!reg) return setState("unavailable");
      try {
        await api.pushKey();
      } catch (error) {
        return setState(error instanceof ApiError && error.status === 503 ? "unavailable" : "off");
      }
      if (Notification.permission === "denied") return setState("denied");
      const existing = await reg.pushManager.getSubscription();
      if (existing) {
        await api.pushSubscribe(existing.toJSON()).catch(() => {});
        return setState("on");
      }
      setState("off");
    }
    check().catch(() => {
      if (alive) setState("unavailable");
    });
    return () => {
      alive = false;
    };
  }, []);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setMessage(null);
    try {
      await action();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "No se pudo completar la acción");
    }
    setBusy(false);
  }

  const enable = () =>
    run(async () => {
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        setState("denied");
        return;
      }
      const reg = await navigator.serviceWorker.ready;
      const { key } = await api.pushKey();
      const subscription = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) });
      await api.pushSubscribe(subscription.toJSON());
      setState("on");
      revalidator.revalidate();
    });

  const disable = () =>
    run(async () => {
      const reg = await registration();
      const subscription = await reg?.pushManager.getSubscription();
      if (subscription) {
        await api.pushUnsubscribe(subscription.endpoint).catch(() => {});
        await subscription.unsubscribe();
      }
      setState("off");
    });

  const test = () =>
    run(async () => {
      const result = await api.pushTest();
      setMessage(result.sent > 0 ? "Enviada. Debería llegarte en unos segundos." : "No se pudo entregar la notificación.");
    });

  const info: Partial<Record<State, string>> = {
    unsupported: "Este navegador no admite notificaciones. En iPhone, instala Litron en la pantalla de inicio y ábrelo desde ahí.",
    unavailable: "Las notificaciones no están disponibles: faltan en el servidor o la web no está instalada como app compilada.",
    denied: "Las notificaciones están bloqueadas para este sitio. Actívalas en los ajustes del navegador o del sistema.",
  };

  return (
    <section className="grid gap-3" data-testid="reminders-section">
      <h2 className="text-xl font-semibold">Recordatorios</h2>
      <div className="grid gap-3 rounded-2xl border border-line bg-panel px-4 py-3.5">
        {reminders.length === 0 ? (
          <p className="m-0 text-sm text-muted">No hay recordatorios pendientes. Pídeselo a Litron: «recuérdame mañana a las 9 llamar a Marco».</p>
        ) : (
          <ul className="m-0 grid list-none gap-1.5 p-0">
            {reminders.map((reminder) => (
              <li className="flex flex-wrap gap-x-3" key={`${reminder.when}-${reminder.text}`} data-testid="reminder">
                <time className="font-mono text-sm text-accent">{reminder.when}</time>
                <span>{reminder.text}</span>
              </li>
            ))}
          </ul>
        )}
        <div className="flex flex-wrap items-center gap-2 border-t border-line pt-3" data-testid="push-state" data-state={state}>
          {state === "off" && (
            <button className={btnPrimary} disabled={busy} onClick={() => void enable()}>
              Activar notificaciones
            </button>
          )}
          {state === "on" && (
            <>
              <span className="mr-auto text-sm text-ok">Notificaciones activadas en este dispositivo</span>
              <button className={btn} disabled={busy} onClick={() => void test()}>
                Enviar prueba
              </button>
              <button className={btn} disabled={busy} onClick={() => void disable()}>
                Desactivar
              </button>
            </>
          )}
          {info[state] && <p className="m-0 text-sm text-muted">{info[state]}</p>}
          {state === "loading" && <p className="m-0 text-sm text-muted">Comprobando…</p>}
        </div>
        {message && (
          <p className="m-0 text-sm text-muted" role="status" data-testid="push-message">
            {message}
          </p>
        )}
      </div>
    </section>
  );
}
