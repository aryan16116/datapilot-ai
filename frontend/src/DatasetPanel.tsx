import { type ChangeEvent, useCallback, useEffect, useState } from "react";
import { type Dataset, deleteDataset, errorMessage, listDatasets, uploadDataset } from "./api";

type Props = {
  token: string;
  selectedId: string | null;
  onSelect: (dataset: Dataset) => void;
  onDeleted?: (datasetId: string) => void;
};

export default function DatasetPanel({ token, selectedId, onSelect, onDeleted }: Props) {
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

  useEffect(() => {
    // Pick the newest dataset automatically so the ask box is ready to use.
    if (selectedId === null && datasets.length > 0) {
      onSelect(datasets[0]);
    }
  }, [datasets, selectedId, onSelect]);

  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    setUploading(true);
    try {
      const created = await uploadDataset(token, file);
      await refresh();
      onSelect(created);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(dataset: Dataset) {
    const confirmed = window.confirm(
      `Delete "${dataset.original_filename}" and its question history? This cannot be undone.`,
    );
    if (!confirmed) {
      return;
    }
    try {
      await deleteDataset(token, dataset.id);
      onDeleted?.(dataset.id);
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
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
              <th></th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {datasets.map((dataset) => (
              <tr key={dataset.id} className={dataset.id === selectedId ? "selected" : undefined}>
                <td>{dataset.original_filename}</td>
                <td>{Math.max(1, Math.round(dataset.size_bytes / 1024))} KB</td>
                <td>{new Date(dataset.created_at).toLocaleString()}</td>
                <td>
                  {dataset.id === selectedId ? (
                    "Selected"
                  ) : (
                    <button type="button" onClick={() => onSelect(dataset)}>
                      Use
                    </button>
                  )}
                </td>
                <td>
                  <button type="button" onClick={() => void handleDelete(dataset)}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}