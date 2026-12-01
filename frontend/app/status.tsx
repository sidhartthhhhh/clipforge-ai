"use client";
import { useEffect, useState } from "react";
import { get, type Health, type SystemStatus } from "../lib/api";
export default function Status({ detailed = false }: { detailed?: boolean }) {
  const [live, setLive] = useState("Checking…");
  const [ready, setReady] = useState("Checking…");
  const [system, setSystem] = useState<SystemStatus | null>(null);
  const [error, setError] = useState("");
  const [theme, setTheme] = useState("auto");
  useEffect(() => {
    let active = true;
    const refresh = () => {
      get<Health>("/api/v1/health/live/")
        .then((v) => active && setLive(v.status))
        .catch(() => active && setLive("Unreachable"));
      get<Health>("/api/v1/health/ready/")
        .then((v) => active && setReady(v.status))
        .catch(() => active && setReady("Unavailable"));
      if (detailed)
        get<SystemStatus>("/api/v1/system/status/")
          .then((v) => {
            if (active) {
              setSystem(v);
              setError("");
            }
          })
          .catch((e) => {
            if (active) {
              setSystem(null);
              setError(e.message);
            }
          });
    };
    refresh();
    const timer = setInterval(refresh, 30000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [detailed]);
  return (
    <>
      <div className="toolbar">
        <span>Refreshes every 30 seconds</span>
        <button
          onClick={() => {
            const next = theme === "dark" ? "light" : "dark";
            setTheme(next);
            document.documentElement.dataset.theme = next;
          }}
          aria-label="Toggle light and dark theme"
        >
          Theme: {theme}
        </button>
      </div>
      <div className="cards" aria-live="polite">
        <article className="panel">
          <p className="label">API CONNECTIVITY</p>
          <h2>{live}</h2>
          <p>Backend liveness</p>
        </article>
        <article className="panel">
          <p className="label">INFRASTRUCTURE</p>
          <h2>{ready}</h2>
          <p>Database and Redis readiness</p>
        </article>
        <article className="panel">
          <p className="label">WORKERS</p>
          <h2>{system?.workers ?? "Unknown"}</h2>
          <p>{system ? "Live worker probe" : "Requires staff system access"}</p>
        </article>
      </div>
      {detailed && (
        <section className="panel">
          <h2>Operational details</h2>
          {error && <p role="alert">{error}</p>}
          {system ? (
            <dl>
              <dt>PostgreSQL</dt>
              <dd>
                {system.dependencies.database ? "Healthy" : "Unavailable"}
              </dd>
              <dt>Redis</dt>
              <dd>{system.dependencies.redis ? "Healthy" : "Unavailable"}</dd>
            </dl>
          ) : (
            <p>
              No authorized operational data available. Public readiness remains
              visible above.
            </p>
          )}
        </section>
      )}
    </>
  );
}
