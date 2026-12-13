import { useEffect, useState } from "react";
import { Outlet, redirect, useMatch, useNavigate, useRevalidator } from "react-router";
import type { Route } from "./+types/shell";
import { Sidebar } from "../components/Sidebar";
import { ApiError, api, clearToken, getToken, type Status } from "../lib/api";
import { ThemeToggle } from "../components/ThemeToggle";
import { shortModel } from "../lib/format";
import { chip, chipModel, iconBtn } from "../lib/ui";
import { useMedia } from "../lib/useMedia";

export async function clientLoader() {
  if (!getToken()) throw redirect("/login");
  try {
    const [status, sessions] = await Promise.all([api.status(), api.sessions()]);
    return { status, sessions };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      clearToken();
      throw redirect("/login");
    }
    throw error;
  }
}

export function shouldRevalidate() {
  return true;
}

export default function Shell({ loaderData }: Route.ComponentProps) {
  const navigate = useNavigate();
  const revalidator = useRevalidator();
  const match = useMatch("/c/:id");
  const [open, setOpen] = useState(false);
  const [status, setStatus] = useState<Status>(loaderData.status);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    setStatus(loaderData.status);
  }, [loaderData.status]);

  useEffect(() => {
    const timer = setInterval(() => {
      api
        .status()
        .then((next) => {
          setStatus(next);
          setOffline(false);
        })
        .catch(() => setOffline(true));
    }, 8000);
    return () => clearInterval(timer);
  }, []);

  function logout() {
    clearToken();
    navigate("/login", { replace: true });
  }

  const desktop = useMedia("(min-width: 768px)");
  const primary = shortModel(status.models[0]);
  const mcp = Object.values(status.mcp);
  const dot = offline ? "bg-danger" : status.busy ? "animate-pulse bg-warn motion-reduce:animate-none" : "bg-ok";

  return (
    <div className="grid h-dvh grid-cols-1 md:grid-cols-[18.5rem_minmax(0,1fr)]" data-open={open}>
      <Sidebar
        sessions={loaderData.sessions}
        activeId={match?.params.id}
        open={open}
        inert={!desktop && !open}
        onNavigate={() => setOpen(false)}
        onLogout={logout}
        onChanged={() => revalidator.revalidate()}
      />
      {open && <div className="fixed inset-0 z-30 bg-black/50 md:hidden" data-testid="scrim" onClick={() => setOpen(false)} />}
      <main className="flex h-dvh min-h-0 min-w-0 flex-col">
        <header className="flex min-h-14 items-center gap-2 border-b border-line bg-panel px-4 pb-2 pt-[max(0.5rem,env(safe-area-inset-top))]">
          <button className={`${iconBtn} md:hidden`} aria-label="Abrir menú" onClick={() => setOpen(true)}>
            ☰
          </button>
          <div className="flex-1 font-semibold">Litron</div>
          <div className="flex items-center gap-2 text-sm text-muted" role="status" data-testid="status">
            <span className={`size-2.5 rounded-full ${dot}`} aria-hidden="true" />
            <span className="hidden sm:inline">{offline ? "Sin conexión" : status.busy ? "Ocupado" : "Listo"}</span>
            <span className={`${chipModel} max-w-32 sm:max-w-none`} title={status.models.join(" → ")} data-testid="model-chip">
              {primary}
            </span>
            {mcp.length > 0 && <span className={`${chip} hidden sm:inline-block`}>{mcp.length} MCP</span>}
          </div>
          <ThemeToggle />
        </header>
        <Outlet />
      </main>
    </div>
  );
}
