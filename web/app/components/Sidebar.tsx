import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router";
import { api, type SearchHit, type Session } from "../lib/api";
import { relativeDate } from "../lib/format";

type Props = {
  sessions: Session[];
  activeId: string | undefined;
  onNavigate: () => void;
  onLogout: () => void;
  onChanged: () => void;
};

export function Sidebar({ sessions, activeId, onNavigate, onLogout, onChanged }: Props) {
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
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark" aria-hidden="true">L</span>
        <span>Litron</span>
      </div>
      <Link className="btn primary wide" to="/" onClick={onNavigate}>
        + Nueva conversación
      </Link>
      <input
        className="field"
        type="search"
        placeholder="Buscar en el historial"
        aria-label="Buscar en el historial"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <nav className="sessions" aria-label="Conversaciones">
        {hits !== null ? (
          hits.length === 0 ? (
            <p className="hint pad">Sin resultados</p>
          ) : (
            hits.map((hit) => (
              <Link className="session" key={hit.id} to={`/c/${hit.id}`} onClick={onNavigate}>
                <span className="session-title">{hit.title}</span>
                <span className="session-snippet">{hit.snippet}</span>
              </Link>
            ))
          )
        ) : sessions.length === 0 ? (
          <p className="hint pad">Aún no hay conversaciones</p>
        ) : (
          sessions.map((session) => (
            <div className="session-row" key={session.id}>
              <NavLink className="session" to={`/c/${session.id}`} onClick={onNavigate}>
                <span className="session-title">{session.title}</span>
                <span className="session-date">{relativeDate(session.updated)}</span>
              </NavLink>
              <button className="icon-btn" aria-label={`Renombrar ${session.title}`} onClick={() => rename(session)}>
                ✎
              </button>
              <button className="icon-btn" aria-label={`Borrar ${session.title}`} onClick={() => remove(session)}>
                🗑
              </button>
            </div>
          ))
        )}
      </nav>
      <div className="sidebar-foot">
        <NavLink className="foot-link" to="/memoria" onClick={onNavigate}>
          Memoria y herramientas
        </NavLink>
        <button className="foot-link" onClick={onLogout}>
          Cerrar sesión
        </button>
      </div>
    </aside>
  );
}
