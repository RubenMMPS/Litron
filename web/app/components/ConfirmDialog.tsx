import { useEffect, useRef } from "react";
import { btn, btnPrimary } from "../lib/ui";

type Props = {
  summary: string;
  onAnswer: (allow: boolean) => void;
};

export function ConfirmDialog({ summary, onAnswer }: Props) {
  const allowRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    allowRef.current?.focus();
  }, []);

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/60 p-4" role="presentation">
      <div
        className="grid max-h-[90dvh] w-full max-w-lg gap-3 overflow-auto rounded-2xl border border-warn bg-panel p-5 shadow-2xl"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="confirm-title"
      >
        <h2 id="confirm-title" className="text-lg font-semibold">
          Litron quiere modificar tus notas
        </h2>
        <pre className="m-0 max-h-[40dvh] overflow-auto whitespace-pre-wrap break-words rounded-xl border border-line bg-bg p-3 font-mono text-sm">
          {summary}
        </pre>
        <p className="m-0 text-sm text-muted">Si no respondes en un par de minutos se deniega.</p>
        <div className="flex justify-end gap-2.5">
          <button className={btn} onClick={() => onAnswer(false)}>
            Denegar
          </button>
          <button className={btnPrimary} ref={allowRef} onClick={() => onAnswer(true)}>
            Permitir
          </button>
        </div>
      </div>
    </div>
  );
}
