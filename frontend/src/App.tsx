import { useEffect, useState } from "react";
import AskPanel from "./AskPanel";
import AuthForm from "./AuthForm";
import DatasetPanel from "./DatasetPanel";
import HistoryPanel from "./HistoryPanel";
import { type Dataset, getHealth } from "./api";

type HealthState =
  | { kind: "loading" }
  | { kind: "ok" }
  | { kind: "error"; message: string };

export default function App() {
  const [health, setHealth] = useState<HealthState>({ kind: "loading" });
  const [token, setToken] = useState<string | null>(null);
  const [selected, setSelected] = useState<Dataset | null>(null);
  const [historyTick, setHistoryTick] = useState(0);

  useEffect(() => {
    getHealth()
      .then((data) => {
        setHealth(data.status === "ok" ? { kind: "ok" } : { kind: "error", message: data.status });
      })
      .catch((err: Error) => {
        setHealth({ kind: "error", message: err.message });
      });
  }, []);

  function logOut() {
    setToken(null);
    setSelected(null);
  }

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
          <button type="button" onClick={logOut}>
            Log out
          </button>
            <DatasetPanel
            token={token}
            selectedId={selected?.id ?? null}
            onSelect={setSelected}
            onDeleted={(id) => setSelected((current) => (current?.id === id ? null : current))}
          />
          <AskPanel token={token} dataset={selected} onAsked={() => setHistoryTick((count) => count + 1)} />
          <HistoryPanel token={token} dataset={selected} refreshKey={historyTick} />
        </>
      )}
    </main>
  );
}