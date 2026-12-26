import { useEffect, useState } from "react";
import { api, type Briefing as BriefingData } from "../lib/api";
import { chip } from "../lib/ui";

type Props = {
  canSpeak: boolean;
  speaking: "loading" | "playing" | null;
  onSpeak: (text: string) => void;
};

export function Briefing({ canSpeak, speaking, onSpeak }: Props) {
  const [data, setData] = useState<BriefingData | null>(null);

  useEffect(() => {
    let alive = true;
    api
      .briefing()
      .then((next) => alive && setData(next))
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, []);

  if (!data || data.sections.length === 0) return null;

  return (
    <section
      className="grid w-full max-w-md gap-3 rounded-2xl border border-line bg-panel px-4 py-3.5 text-left"
      aria-label="Resumen del día"
      data-testid="briefing"
    >
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="m-0 text-base font-semibold text-fg">Tu día</h2>
          <p className="m-0 text-xs text-muted first-letter:uppercase">{data.date}</p>
        </div>
        {canSpeak && (
          <button
            type="button"
            className={`${chip} inline-flex cursor-pointer items-center gap-1 hover:border-accent hover:text-fg`}
            aria-label={speaking === "playing" ? "Parar audio" : "Escuchar el resumen"}
            data-testid="briefing-speak"
            data-state={speaking ?? "idle"}
            onClick={() => onSpeak(data.spoken)}
          >
            {speaking === "loading" ? "…" : speaking === "playing" ? "■" : "▶"}
            <span>{speaking === "playing" ? "Parar" : "Escuchar"}</span>
          </button>
        )}
      </div>
      {data.sections.map((section) => (
        <div className="grid gap-1" key={section.title} data-testid="briefing-section">
          <h3 className="m-0 text-xs font-semibold uppercase tracking-wide text-muted">{section.title}</h3>
          <ul className="m-0 grid list-none gap-0.5 p-0 text-sm text-fg">
            {section.items.map((item) => (
              <li className="flex gap-2" key={item}>
                <span className="text-accent" aria-hidden="true">
                  •
                </span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  );
}
