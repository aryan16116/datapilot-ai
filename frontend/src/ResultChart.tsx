import { useEffect, useRef, useState } from "react";
import type { ChartSpec } from "./chart";

type Props = {
  spec: ChartSpec;
};

export default function ResultChart({ spec }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const element = container.current;
    if (element === null) {
      return;
    }
    let cancelled = false;
    let plotly: { purge: (target: HTMLElement) => void } | null = null;

    void (async () => {
      try {
        const loaded = await import("plotly.js-dist-min");
        if (cancelled) {
          return;
        }
        plotly = loaded.default;
        const textColor = getComputedStyle(element).color;
        await loaded.default.newPlot(
          element,
          [{ type: "bar", x: spec.labels, y: spec.values }],
          {
            margin: { t: 20, r: 20, b: 80, l: 60 },
            xaxis: { title: { text: spec.xTitle } },
            yaxis: { title: { text: spec.yTitle } },
            paper_bgcolor: "rgba(0,0,0,0)",
            plot_bgcolor: "rgba(0,0,0,0)",
            font: { color: textColor },
          },
          { responsive: true, displayModeBar: false },
        );
      } catch {
        if (!cancelled) {
          setFailed(true);
        }
      }
    })();

    return () => {
      cancelled = true;
      if (plotly !== null) {
        plotly.purge(element);
      }
    };
  }, [spec]);

  if (failed) {
    return <p className="muted">The chart could not be drawn. The table above has the same data.</p>;
  }
  return <div ref={container} className="chart" aria-label={`Bar chart of ${spec.yTitle} by ${spec.xTitle}`} />;
}