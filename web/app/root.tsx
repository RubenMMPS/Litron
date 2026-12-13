import { useEffect } from "react";
import { isRouteErrorResponse, Links, Meta, Outlet, Scripts, ScrollRestoration } from "react-router";
import type { Route } from "./+types/root";
import { Mark } from "./components/Mark";
import { THEME_SCRIPT } from "./lib/theme";
import { btnPrimary } from "./lib/ui";
import "./app.css";

export const links: Route.LinksFunction = () => [
  { rel: "manifest", href: "/manifest.webmanifest" },
  { rel: "icon", href: "/icon.svg", type: "image/svg+xml" },
  { rel: "apple-touch-icon", href: "/litron_pequeno.png" },
];

export function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
        <meta name="theme-color" content="#0a0e14" suppressHydrationWarning />
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-title" content="Litron" />
        <title>Litron</title>
        <Meta />
        <Links />
      </head>
      <body>
        {children}
        <ScrollRestoration />
        <Scripts />
      </body>
    </html>
  );
}

export default function App() {
  useEffect(() => {
    if (import.meta.env.PROD && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
  }, []);
  return <Outlet />;
}

export function HydrateFallback() {
  return (
    <div className="grid min-h-dvh place-items-center p-4">
      <Mark />
    </div>
  );
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
  const message = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`
    : error instanceof Error
      ? error.message
      : "Error desconocido";
  return (
    <div className="grid min-h-dvh place-items-center p-4">
      <div className="grid w-full max-w-sm justify-items-center gap-3.5 rounded-2xl border border-line bg-panel p-7 text-center">
        <h1 className="text-xl font-semibold">Algo ha fallado</h1>
        <p className="m-0 text-sm text-muted">{message}</p>
        <a className={btnPrimary} href="/">
          Volver al inicio
        </a>
      </div>
    </div>
  );
}
