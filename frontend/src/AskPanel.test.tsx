import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import AskPanel from "./AskPanel";

vi.mock("plotly.js-dist-min", () => ({
  default: { newPlot: vi.fn(() => Promise.resolve()), purge: vi.fn() },
}));

const DATASET = {
  id: "d1",
  original_filename: "sales.csv",
  size_bytes: 100,
  created_at: "2026-12-06T00:00:00Z",
};

function stubAsk(body: unknown) {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status: 200 }))),
  );
}

function ask(question: string) {
  fireEvent.change(screen.getByLabelText("Your question"), { target: { value: question } });
  fireEvent.click(screen.getByRole("button", { name: "Ask" }));
}

describe("AskPanel", () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it("asks the user to choose a dataset first", () => {
    render(<AskPanel token="t" dataset={null} />);

    expect(screen.getByText("Choose a dataset above to ask a question.")).toBeInTheDocument();
  });

  it("shows computed rows and the plan for an ok answer", async () => {
    stubAsk({
      status: "ok",
      plan: { measures: [{ agg: "count", alias: "records" }] },
      columns: ["record_type", "records"],
      rows: [["order", 40]],
      row_count: 1,
    });
    render(<AskPanel token="t" dataset={DATASET} />);

    ask("how many records per type?");

    expect(await screen.findByText("order")).toBeInTheDocument();
    expect(screen.getByText("40")).toBeInTheDocument();
    expect(screen.getByText("How this was computed")).toBeInTheDocument();
  });

  it("draws a chart when the result has a label and a number per row", async () => {
    stubAsk({
      status: "ok",
      plan: {},
      columns: ["record_type", "records"],
      rows: [["order", 40], ["product", 10]],
      row_count: 2,
    });
    render(<AskPanel token="t" dataset={DATASET} />);

    ask("how many records per type?");

    expect(await screen.findByLabelText("Bar chart of records by record_type")).toBeInTheDocument();
    const { default: Plotly } = await import("plotly.js-dist-min");
    await waitFor(() => expect(Plotly.newPlot).toHaveBeenCalled());
  });

  it("shows the message for an unsupported question", async () => {
    stubAsk({ status: "unsupported", message: "The dataset does not contain that." });
    render(<AskPanel token="t" dataset={DATASET} />);

    ask("what is the weather?");

    expect(await screen.findByText("The dataset does not contain that.")).toBeInTheDocument();
  });

  it("lists the reasons when a plan is rejected", async () => {
    stubAsk({ status: "rejected", errors: ["Unknown column 'profit' in group_by"] });
    render(<AskPanel token="t" dataset={DATASET} />);

    ask("show profit by month");

    expect(await screen.findByText("Unknown column 'profit' in group_by")).toBeInTheDocument();
  });
});