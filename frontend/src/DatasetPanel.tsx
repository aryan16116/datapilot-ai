import { type ChangeEvent, useCallback, useEffect, useState } from "react";
import { type Dataset, errorMessage, listDatasets, uploadDataset } from "./api";

type Props = {
  token: string;
};

export default function DatasetPanel({ token }: Props) {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const refresh = useCallback(async () => {
    try {
      setDatasets(await listDatasets(token));
      setError(null);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, [token]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    setUploading(true);
    try {
      await uploadDataset(token, file);
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setUploading(false);
    }
  }

  return (
    <section className="card">
      <h2>Your datasets</h2>
      <label>
        Upload a CSV file
        <input type="file" accept=".csv" onChange={(event) => void handleFile(event)} disabled={uploading} />
      </label>
      {uploading && <p className="muted">Uploading...</p>}
      {error && <p className="error">{error}</p>}
      {datasets.length === 0 ? (
        <p className="muted">No datasets yet.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>File</th>
              <th>Size</th>
              <th>Uploaded</th>
            </tr>
          </thead>
          <tbody>
            {datasets.map((dataset) => (
              <tr key={dataset.id}>
                <td>{dataset.original_filename}</td>
                <td>{Math.max(1, Math.round(dataset.size_bytes / 1024))} KB</td>
                <td>{new Date(dataset.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}