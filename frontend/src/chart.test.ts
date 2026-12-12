import { describe, expect, it } from "vitest";
import { chartFromResult } from "./chart";

describe("chartFromResult", () => {
  it("builds a bar chart from a label column and a numeric column", () => {
    const spec = chartFromResult(["record_type", "records"], [["order", 40], ["product", 10]]);

    expect(spec).toEqual({
      labels: ["order", "product"],
      values: [40, 10],
      xTitle: "record_type",
      yTitle: "records",
    });
  });

  it("draws nothing for a single row", () => {
    expect(chartFromResult(["category", "avg"], [["Computers", 5.6]])).toBeNull();
  });

  it("draws nothing when there are not exactly two columns", () => {
    expect(chartFromResult(["a", "b", "c"], [["x", 1, 2], ["y", 3, 4]])).toBeNull();
  });

  it("draws nothing when the second column is not numeric", () => {
    expect(chartFromResult(["a", "b"], [["x", "p"], ["y", "q"]])).toBeNull();
  });

  it("labels a missing category", () => {
    const spec = chartFromResult(["city", "n"], [[null, 3], ["Pune", 5]]);

    expect(spec?.labels).toEqual(["(missing)", "Pune"]);
  });

  it("draws nothing for more than 30 bars", () => {
    const rows = Array.from({ length: 31 }, (_, index) => [`item ${index}`, index]);

    expect(chartFromResult(["item", "n"], rows)).toBeNull();
  });
});