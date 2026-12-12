import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import AskPanel from "./AskPanel";
import HistoryPanel from "./HistoryPanel";

const DATASET = {
  id: "d1",
  original_filename: "sales.csv",
  size_bytes: 100,
  created_at: "2026-12-06T00:00:00Z",
};

describe("history auto-refresh", () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it("loads the history again when refreshKey changes", async () => {
    const fetchMock = vi.fn(() => Promise.resolve(new Response("[]", { status: 200 })));
    vi.stubGlobal("fetch", fetchMock);
    const { rerender } = render(<HistoryPanel token="t" dataset={DATASET} refreshKey={0} />);
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));

    rerender(<HistoryPanel token="t" dataset={DATASET} refreshKey={1} />);

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
  });

  it("tells the parent when a question has been answered", async () => {
    const answer = { status: "unsupported", message: "No weather data." };
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(new Response(JSON.stringify(answer), { status: 200 }))),
    );
    const onAsked = vi.fn();
    render(<AskPanel token="t" dataset={DATASET} onAsked={onAsked} />);

    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "what is the weather?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));

    await waitFor(() => expect(onAsked).toHaveBeenCalledTimes(1));
  });
});