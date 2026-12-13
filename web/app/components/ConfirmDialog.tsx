import { useEffect, useRef } from "react";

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
    <div className="overlay" role="presentation">
      <div className="dialog" role="alertdialog" aria-modal="true" aria-labelledby="confirm-title">
        <h2 id="confirm-title">Litron quiere modificar tus notas</h2>
        <pre className="diff">{summary}</pre>
        <p className="hint">Si no respondes en un par de minutos se deniega.</p>
        <div className="dialog-actions">
          <button className="btn" onClick={() => onAnswer(false)}>
            Denegar
          </button>
          <button className="btn primary" ref={allowRef} onClick={() => onAnswer(true)}>
            Permitir
          </button>
        </div>
      </div>
    </div>
  );
}
