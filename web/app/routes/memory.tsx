import { Link, useSearchParams } from "react-router";
import type { Route } from "./+types/memory";
import { Markdown } from "../components/Markdown";
import { Notifications } from "../components/Notifications";
import { ApiError, api } from "../lib/api";

export async function clientLoader({ request }: Route.ClientLoaderArgs) {
  const name = new URL(request.url).searchParams.get("n");
  const [notes, projects, tools, reminders] = await Promise.all([api.notes(), api.projects(), api.tools(), api.reminders()]);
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
  return { notes, projects: projects.summary, tools, reminders, note, missing };
}

export default function Memory({ loaderData }: Route.ComponentProps) {
  const { notes, projects, tools, reminders, note, missing } = loaderData;
  const [params] = useSearchParams();
  const selected = params.get("n");

  return (
    <div className="mx-auto grid min-h-0 w-full max-w-5xl flex-1 content-start gap-7 overflow-y-auto px-4 pb-8 pt-5">
      <Notifications reminders={reminders} />
      <section className="grid gap-3">
        <h2 className="text-xl font-semibold">Notas</h2>
        <div className="grid gap-4 md:grid-cols-[14rem_minmax(0,1fr)]">
          <ul className="m-0 grid max-h-[50dvh] list-none content-start gap-0.5 overflow-y-auto p-0 max-md:max-h-[30dvh]">
            {notes.map((name) => (
              <li key={name}>
                <Link
                  className={`block break-words rounded-lg px-2.5 py-1.5 text-fg no-underline hover:bg-accent-soft ${name === selected ? "bg-accent-soft" : ""}`}
                  to={`/memoria?n=${encodeURIComponent(name)}`}
                  data-testid="note-link"
                >
                  {name}
                </Link>
              </li>
            ))}
          </ul>
          <div className="min-w-0 rounded-2xl border border-line bg-panel px-4 py-3.5" data-testid="note-view">
            {note ? (
              <>
                <h3 className="mb-2 font-semibold">{note.name}</h3>
                <Markdown text={note.content} />
              </>
            ) : missing ? (
              <p className="m-0 text-sm text-muted">Esa nota no existe.</p>
            ) : (
              <p className="m-0 text-sm text-muted">
                Elige una nota para leerla. Son de solo lectura: Litron las modifica con tu permiso.
              </p>
            )}
          </div>
        </div>
      </section>
      <section className="grid gap-3">
        <h2 className="text-xl font-semibold">Proyectos</h2>
        <pre className="m-0 overflow-x-auto whitespace-pre-wrap break-words rounded-2xl border border-line bg-panel px-4 py-3.5 font-mono text-sm">
          {projects}
        </pre>
      </section>
      <section className="grid gap-3">
        <h2 className="text-xl font-semibold">Herramientas</h2>
        <ul className="m-0 grid list-none gap-2 p-0">
          {tools.map((tool) => (
            <li className="grid gap-0.5 rounded-xl border border-line bg-panel px-3.5 py-2.5" key={tool.name}>
              <code className="font-mono text-sm" data-testid="tool-name">
                {tool.name}
              </code>
              <span className="text-sm text-muted">{tool.description}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
