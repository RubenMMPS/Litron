import { useEffect, useState } from "react";
import { Outlet, redirect, useMatch, useNavigate, useRevalidator } from "react-router";
import type { Route } from "./+types/shell";
import { Sidebar } from "../components/Sidebar";
import { ApiError, api, clearToken, getToken, type Status } from "../lib/api";
import { shortModel } from "../lib/format";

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

  const primary = shortModel(status.models[0]);
  const mcp = Object.values(status.mcp);

  return (
    <div className={`shell${open ? " open" : ""}`}>
      <Sidebar
        sessions={loaderData.sessions}
        activeId={match?.params.id}
        onNavigate={() => setOpen(false)}
        onLogout={logout}
        onChanged={() => revalidator.revalidate()}
      />
      <div className="scrim" onClick={() => setOpen(false)} />
      <main className="main">
        <header className="topbar">
          <button className="icon-btn menu" aria-label="Abrir menú" onClick={() => setOpen(true)}>
            ☰
          </button>
          <div className="topbar-title">Litron</div>
          <div className="status" role="status">
            <span className={`dot ${offline ? "off" : status.busy ? "busy" : "ok"}`} aria-hidden="true" />
            <span>{offline ? "Sin conexión" : status.busy ? "Ocupado" : "Listo"}</span>
            <span className="chip model" title={status.models.join(" → ")}>
              {primary}
            </span>
            {mcp.length > 0 && <span className="chip">{mcp.length} MCP</span>}
          </div>
        </header>
        <Outlet />
      </main>
    </div>
  );
}
