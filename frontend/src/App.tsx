import { useEffect, useState } from "react";
import AuthForm from "./AuthForm";
import DatasetPanel from "./DatasetPanel";
import { getHealth } from "./api";

type HealthState =
  | { kind: "loading" }
  | { kind: "ok" }
  | { kind: "error"; message: string };

export default function App() {
  const [health, setHealth] = useState<HealthState>({ kind: "loading" });
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    getHealth()
      .then((data) => {
        setHealth(data.status === "ok" ? { kind: "ok" } : { kind: "error", message: data.status });
      })
      .catch((err: Error) => {
        setHealth({ kind: "error", message: err.message });
      });
  }, []);

  return (
    <main>
      <h1>DataPilot AI</h1>
      <p className="muted">
        {health.kind === "loading" && "Checking backend..."}
        {health.kind === "ok" && "Backend status: ok"}
        {health.kind === "error" && `Backend unreachable: ${health.message}`}
      </p>
      {token === null ? (
        <AuthForm onLoggedIn={setToken} />
      ) : (
        <>
          <button type="button" onClick={() => setToken(null)}>
            Log out
          </button>
          <DatasetPanel token={token} />
        </>
      )}
    </main>
  );
}