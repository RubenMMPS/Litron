import { Link, useSearchParams } from "react-router";
import type { Route } from "./+types/memory";
import { Markdown } from "../components/Markdown";
import { ApiError, api } from "../lib/api";

export async function clientLoader({ request }: Route.ClientLoaderArgs) {
  const name = new URL(request.url).searchParams.get("n");
  const [notes, projects, tools] = await Promise.all([api.notes(), api.projects(), api.tools()]);
  let note: { name: string; content: string } | null = null;
  let missing = false;
  if (name) {
    try {
      note = await api.note(name);
    } catch (error) {
      if (error instanceof ApiError && (error.status === 404 || error.status === 400)) missing = true;
      else throw error;
    }
  }
  return { notes, projects: projects.summary, tools, note, missing };
}

export default function Memory({ loaderData }: Route.ComponentProps) {
  const { notes, projects, tools, note, missing } = loaderData;
  const [params] = useSearchParams();
  const selected = params.get("n");

  return (
    <div className="page">
      <section>
        <h2>Notas</h2>
        <div className="note-grid">
          <ul className="note-list">
            {notes.map((name) => (
              <li key={name}>
                <Link className={name === selected ? "active" : ""} to={`/memoria?n=${encodeURIComponent(name)}`}>
                  {name}
                </Link>
              </li>
            ))}
          </ul>
          <div className="note-view">
            {note ? (
              <>
                <h3>{note.name}</h3>
                <Markdown text={note.content} />
              </>
            ) : missing ? (
              <p className="hint">Esa nota no existe.</p>
            ) : (
              <p className="hint">Elige una nota para leerla. Son de solo lectura: Litron las modifica con tu permiso.</p>
            )}
          </div>
        </div>
      </section>
      <section>
        <h2>Proyectos</h2>
        <pre className="plain">{projects}</pre>
      </section>
      <section>
        <h2>Herramientas</h2>
        <ul className="tool-list">
          {tools.map((tool) => (
            <li key={tool.name}>
              <code>{tool.name}</code>
              <span>{tool.description}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
