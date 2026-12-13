import { useState } from "react";
import { redirect, useNavigate } from "react-router";
import { ApiError, api, clearToken, getToken, setToken } from "../lib/api";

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
    <div className="boot">
      <form className="card" onSubmit={submit}>
        <div className="empty-mark" aria-hidden="true">L</div>
        <h1>Litron</h1>
        <p className="hint">Pega el token de acceso (LITRON_TOKEN de tu archivo .env).</p>
        <input
          className="field"
          type="password"
          autoComplete="current-password"
          placeholder="Token"
          aria-label="Token de acceso"
          value={token}
          onChange={(event) => setValue(event.target.value)}
          autoFocus
        />
        {error && <p className="form-error">{error}</p>}
        <button className="btn primary wide" type="submit" disabled={!token.trim() || checking}>
          {checking ? "Comprobando…" : "Entrar"}
        </button>
      </form>
    </div>
  );
}
