import { type FormEvent, useState } from "react";
import { type AskResult, type Dataset, askQuestion, errorMessage } from "./api";
import { chartFromResult } from "./chart";
import ResultChart from "./ResultChart";

type Props = {
  token: string;
  dataset: Dataset | null;
  onAsked?: () => void;
};

function ResultView({ result }: { result: AskResult }) {
  if (result.status === "ok") {
    const spec = chartFromResult(result.columns, result.rows);
    return (
      <>
        <p className="muted">{result.row_count} row(s)</p>
        {spec !== null && <ResultChart spec={spec} />}
        <table>
          <thead>
            <tr>
              {result.columns.map((column) => (
                <th key={column}>{column}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {result.rows.map((row, rowIndex) => (
              <tr key={rowIndex}>
                {row.map((cell, cellIndex) => (
                  <td key={cellIndex}>{cell === null ? "" : String(cell)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <details>
          <summary>How this was computed</summary>
          <pre>{JSON.stringify(result.plan, null, 2)}</pre>
        </details>
      </>
    );
  }
  if (result.status === "rejected") {
    return (
      <>
        <p className="error">The plan was rejected, so nothing was run:</p>
        <ul>
          {result.errors.map((message) => (
            <li key={message}>{message}</li>
          ))}
        </ul>
      </>
    );
  }
  return <p>{result.message}</p>;
}

export default function AskPanel({ token, dataset, onAsked }: Props) {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<AskResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (dataset === null) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setResult(await askQuestion(token, dataset.id, question));
      onAsked?.();
    } catch (err) {
      setResult(null);
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (dataset === null) {
    return (
      <section className="card">
        <h2>Ask a question</h2>
        <p className="muted">Choose a dataset above to ask a question.</p>
      </section>
    );
  }

  return (
    <section className="card">
      <h2>Ask a question</h2>
      <p className="muted">Dataset: {dataset.original_filename}</p>
      <form onSubmit={(event) => void handleSubmit(event)}>
        <label>
          Your question
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            minLength={3}
            maxLength={500}
            required
          />
        </label>
        <button type="submit" disabled={busy}>
          Ask
        </button>
      </form>
      {busy && <p className="muted">Working...</p>}
      {error && <p className="error">{error}</p>}
      {result && <ResultView result={result} />}
    </section>
  );
}