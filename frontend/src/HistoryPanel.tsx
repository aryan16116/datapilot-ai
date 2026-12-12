import { useCallback, useEffect, useState } from "react";
import { type Dataset, type HistoryRun, errorMessage, getHistory } from "./api";

type Props = {
  token: string;
  dataset: Dataset | null;
  refreshKey?: number;
};

export default function HistoryPanel({ token, dataset, refreshKey = 0 }: Props) {
  const [runs, setRuns] = useState<HistoryRun[]>([]);
  const [error, setError] = useState<string | null>(null);
  const datasetId = dataset?.id ?? null;

  const refresh = useCallback(async () => {
    if (datasetId === null) {
      setRuns([]);
      return;
    }
    try {
      setRuns(await getHistory(token, datasetId));
      setError(null);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, [token, datasetId]);

  useEffect(() => {
    void refresh();
  }, [refresh, refreshKey]);

  if (dataset === null) {
    return null;
  }

  return (
    <section className="card">
      <h2>History</h2>
      <button type="button" onClick={() => void refresh()}>
        Refresh
      </button>
      {error && <p className="error">{error}</p>}
      {runs.length === 0 ? (
        <p className="muted">No questions asked yet.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Question</th>
              <th>Status</th>
              <th>Rows</th>
              <th>Time (ms)</th>
              <th>When</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.id}>
                <td>{run.question}</td>
                <td>{run.status}</td>
                <td>{run.row_count ?? ""}</td>
                <td>{run.latency_ms}</td>
                <td>{new Date(run.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}