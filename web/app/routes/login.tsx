import { useState } from "react";
import { redirect, useNavigate } from "react-router";
import { Mark } from "../components/Mark";
import { ThemeToggle } from "../components/ThemeToggle";
import { ApiError, api, clearToken, getToken, setToken } from "../lib/api";
import { btnPrimary, field } from "../lib/ui";

export async function clientLoader() {
  if (!getToken()) return null;
  try {
    await api.status();
  } catch {
    return null;
  }
  throw redirect("/");
}

export default function Login() {
  const navigate = useNavigate();
  const [token, setValue] = useState("");
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setChecking(true);
    setError("");
    setToken(token.trim());
    try {
      await api.status();
      navigate("/", { replace: true });
    } catch (failure) {
      clearToken();
      setError(
        failure instanceof ApiError && failure.status === 401
          ? "Token incorrecto"
          : failure instanceof Error
            ? failure.message
            : "Error desconocido",
      );
    }
    setChecking(false);
  }

  return (
    <div className="grid min-h-dvh place-items-center p-4">
      <ThemeToggle className="fixed right-4 top-4" />
      <form className="grid w-full max-w-sm justify-items-center gap-3.5 rounded-2xl border border-line bg-panel p-7 text-center" onSubmit={submit}>
        <Mark />
        <h1 className="text-2xl font-semibold">Litron</h1>
        <p className="m-0 text-sm text-muted">Pega el token de acceso (LITRON_TOKEN de tu archivo .env).</p>
        <input
          className={field}
          type="password"
          autoComplete="current-password"
          placeholder="Token"
          aria-label="Token de acceso"
          value={token}
          onChange={(event) => setValue(event.target.value)}
          autoFocus
        />
        {error && (
          <p className="m-0 text-sm text-danger" role="alert">
            {error}
          </p>
        )}
        <button className={`${btnPrimary} w-full`} type="submit" disabled={!token.trim() || checking}>
          {checking ? "Comprobando…" : "Entrar"}
        </button>
      </form>
    </div>
  );
}
