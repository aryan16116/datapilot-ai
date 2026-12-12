import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import HistoryPanel from "./HistoryPanel";

const DATASET = {
  id: "d1",
  original_filename: "sales.csv",
  size_bytes: 100,
  created_at: "2026-12-06T00:00:00Z",
};

function stubFetch(body: unknown, status = 200) {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status }))),
  );
}

describe("HistoryPanel", () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it("renders nothing when no dataset is selected", () => {
    const { container } = render(<HistoryPanel token="t" dataset={null} />);

    expect(container).toBeEmptyDOMElement();
  });

  it("lists past questions with their status", async () => {
    stubFetch([
      {
        id: "r1",
        question: "how many rows",
        status: "ok",
        plan_json: {},
        row_count: 3,
        latency_ms: 120,
        message: null,
        created_at: "2026-12-10T10:00:00Z",
      },
      {
        id: "r2",
        question: "what is the weather",
        status: "unsupported",
        plan_json: null,
        row_count: null,
        latency_ms: 80,
        message: "No weather data",
        created_at: "2026-12-10T10:01:00Z",
      },
    ]);
    render(<HistoryPanel token="t" dataset={DATASET} />);

    expect(await screen.findByText("how many rows")).toBeInTheDocument();
    expect(screen.getByText("ok")).toBeInTheDocument();
    expect(screen.getByText("unsupported")).toBeInTheDocument();
  });

  it("says so when nothing has been asked yet", async () => {
    stubFetch([]);
    render(<HistoryPanel token="t" dataset={DATASET} />);

    expect(await screen.findByText("No questions asked yet.")).toBeInTheDocument();
  });

  it("shows the server's message when loading fails", async () => {
    stubFetch({ detail: "Dataset not found" }, 404);
    render(<HistoryPanel token="t" dataset={DATASET} />);

    expect(await screen.findByText("Dataset not found")).toBeInTheDocument();
  });
});