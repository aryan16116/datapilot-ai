import type { Cell } from "./api";

export type ChartSpec = {
  labels: string[];
  values: number[];
  xTitle: string;
  yTitle: string;
};

const MAX_BARS = 30;

/** A bar chart is only drawn for one label column plus one numeric column, 2 to 30 rows. */
export function chartFromResult(columns: string[], rows: Cell[][]): ChartSpec | null {
  if (columns.length !== 2 || rows.length < 2 || rows.length > MAX_BARS) {
    return null;
  }
  const labels: string[] = [];
  const values: number[] = [];
  for (const row of rows) {
    const [label, value] = row;
    if (typeof value !== "number" || !Number.isFinite(value)) {
      return null;
    }
    labels.push(label === null ? "(missing)" : String(label));
    values.push(value);
  }
  return { labels, values, xTitle: columns[0], yTitle: columns[1] };
}