import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import DatasetPanel from "./DatasetPanel";

const DATASET = {
  id: "d1",
  original_filename: "sales.csv",
  size_bytes: 2048,
  created_at: "2026-12-06T00:00:00Z",
};

function stubApi(): string[] {
  let datasets = [DATASET];
  const calls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn((url: string, init?: RequestInit) => {
      const method = init?.method ?? "GET";
      calls.push(`${method} ${url}`);
      if (method === "DELETE") {
        datasets = [];
        return Promise.resolve(new Response(null, { status: 204 }));
      }
      return Promise.resolve(new Response(JSON.stringify(datasets), { status: 200 }));
    }),
  );
  return calls;
}

describe("DatasetPanel delete", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("deletes a dataset after the user confirms", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const calls = stubApi();
    const onDeleted = vi.fn();
    render(<DatasetPanel token="t" selectedId={null} onSelect={vi.fn()} onDeleted={onDeleted} />);

    fireEvent.click(await screen.findByRole("button", { name: "Delete" }));

    await waitFor(() => expect(onDeleted).toHaveBeenCalledWith("d1"));
    expect(calls).toContain("DELETE http://127.0.0.1:8000/api/v1/datasets/d1");
    expect(await screen.findByText("No datasets yet.")).toBeInTheDocument();
  });

  it("does nothing when the user cancels", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(false);
    const calls = stubApi();
    render(<DatasetPanel token="t" selectedId={null} onSelect={vi.fn()} />);

    fireEvent.click(await screen.findByRole("button", { name: "Delete" }));

    expect(calls.some((call) => call.startsWith("DELETE"))).toBe(false);
  });
});