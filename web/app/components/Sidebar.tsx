import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router";
import { api, type SearchHit, type Session } from "../lib/api";
import { relativeDate } from "../lib/format";
import { btnPrimary, field, iconBtn } from "../lib/ui";
import { Mark } from "./Mark";

type Props = {
  sessions: Session[];
  activeId: string | undefined;
  open: boolean;
  inert: boolean;
  onNavigate: () => void;
  onLogout: () => void;
  onChanged: () => void;
};

const footLink =
  "w-full cursor-pointer rounded-lg border-0 bg-transparent p-2.5 text-left text-muted no-underline transition-colors hover:bg-panel-2 hover:text-fg";

export function Sidebar({ sessions, activeId, open, inert, onNavigate, onLogout, onChanged }: Props) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<SearchHit[] | null>(null);

  useEffect(() => {
    const text = query.trim();
    if (!text) {
      setHits(null);
      return;
    }
    const timer = setTimeout(() => {
      api
        .search(text)
        .then(setHits)
        .catch(() => setHits([]));
    }, 250);
    return () => clearTimeout(timer);
  }, [query]);

  async function rename(session: Session) {
    const title = window.prompt("Nuevo título", session.title)?.trim();
    if (!title || title === session.title) return;
    await api.rename(session.id, title);
    onChanged();
  }

  async function remove(session: Session) {
    if (!window.confirm(`¿Borrar «${session.title}» para siempre?`)) return;
    await api.remove(session.id);
    if (session.id === activeId) navigate("/", { replace: true });
    onChanged();
  }

  return (
    <aside
      inert={inert}
      data-testid="sidebar"
      className={`fixed inset-y-0 left-0 z-40 flex min-h-0 w-[min(20rem,86vw)] flex-col gap-3 border-r border-line bg-panel px-3 pb-3 pt-[max(1rem,env(safe-area-inset-top))] transition-transform duration-200 motion-reduce:transition-none md:static md:w-auto md:translate-x-0 ${
        open ? "translate-x-0" : "-translate-x-full"
      }`}
    >
      <div className="flex items-center gap-2.5 px-1 text-lg font-bold">
        <Mark size="sm" />
        <span>Litron</span>
      </div>
      <Link className={`${btnPrimary} w-full`} to="/" onClick={onNavigate}>
        + Nueva conversación
      </Link>
      <input
        className={field}
        type="search"
        placeholder="Buscar en el historial"
        aria-label="Buscar en el historial"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <nav className="flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto" aria-label="Conversaciones">
        {hits !== null ? (
          hits.length === 0 ? (
            <p className="m-0 px-3 py-2 text-sm text-muted">Sin resultados</p>
          ) : (
            hits.map((hit) => (
              <Link
                className="grid min-w-0 gap-0.5 rounded-lg px-2.5 py-2 text-fg no-underline hover:bg-panel-2"
                key={hit.id}
                to={`/c/${hit.id}`}
                onClick={onNavigate}
                data-testid="session-link"
              >
                <span className="truncate" data-testid="session-title">
                  {hit.title}
                </span>
                <span className="truncate text-xs text-muted" data-testid="session-snippet">
                  {hit.snippet}
                </span>
              </Link>
            ))
          )
        ) : sessions.length === 0 ? (
          <p className="m-0 px-3 py-2 text-sm text-muted">Aún no hay conversaciones</p>
        ) : (
          sessions.map((session) => (
            <div className="group grid grid-cols-[minmax(0,1fr)_auto_auto] items-center" key={session.id}>
              <NavLink
                className={({ isActive }) =>
                  `grid min-w-0 gap-0.5 rounded-lg px-2.5 py-2 text-fg no-underline hover:bg-panel-2 ${isActive ? "bg-accent-soft" : ""}`
                }
                to={`/c/${session.id}`}
                onClick={onNavigate}
                data-testid="session-link"
              >
                <span className="truncate" data-testid="session-title">
                  {session.title}
                </span>
                <span className="text-xs text-muted">{relativeDate(session.updated)}</span>
              </NavLink>
              <button
                className={`${iconBtn} opacity-0 focus-visible:opacity-100 group-focus-within:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100`}
                aria-label={`Renombrar ${session.title}`}
                onClick={() => rename(session)}
              >
                ✎
              </button>
              <button
                className={`${iconBtn} opacity-0 focus-visible:opacity-100 group-focus-within:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100`}
                aria-label={`Borrar ${session.title}`}
                onClick={() => remove(session)}
              >
                🗑
              </button>
            </div>
          ))
        )}
      </nav>
      <div className="grid gap-0.5 border-t border-line pb-[env(safe-area-inset-bottom)] pt-2">
        <NavLink className={({ isActive }) => `${footLink} ${isActive ? "bg-panel-2 text-fg" : ""}`} to="/memoria" onClick={onNavigate}>
          Memoria y herramientas
        </NavLink>
        <button className={footLink} onClick={onLogout}>
          Cerrar sesión
        </button>
      </div>
    </aside>
  );
}
