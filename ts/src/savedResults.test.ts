import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

import { parseScoreResult, parseScoreResultJson } from "./index.js";

/** What published versions wrote, byte for byte; `tests/test_saved_results.py` says how. */
const RANGED = "npm-0.5.0-dev.6-score-and-range-above-one.json";
const FILES = [
  "npm-0.5.0-dev.6-score-above-one.json",
  RANGED,
  "pypi-0.5.0.dev6-score-above-one.json",
  "pypi-0.5.0.dev6-score-and-range-above-one.json",
] as const;
const ABOVE_ONE = 1.0000000000000002;

function saved(name: string): string {
  const path = new URL(`../../testdata/saved-results/${name}`, import.meta.url);
  return readFileSync(path, "utf8");
}

function withTop(score: number, top: number): unknown {
  const result = parseScoreResultJson(saved(RANGED));
  return { ...result, score, interval: { ...result.interval, high: top } };
}

describe("results saved by published versions", () => {
  it.each(FILES)("reads %s without changing a number", (name) => {
    const text = saved(name);
    const result = parseScoreResultJson(text);

    expect(result.score).toBe(ABOVE_ONE);
    expect(JSON.stringify(result)).toBe(JSON.stringify(JSON.parse(text)));
  });

  it("refuses a saved result with a second score put in front", () => {
    const doctored = saved(RANGED).replace('"score":', '"score":0.05,"score":');

    expect(() => parseScoreResultJson(doctored)).toThrow(
      "assay.duplicate_field",
    );
  });

  it("reads what today's version writes for the same request", () => {
    expect(parseScoreResult(withTop(1, 1))).toMatchObject({
      score: 1,
      interval: { low: 0.9846153846153847, high: 1 },
    });
  });

  it.each([
    [1, ABOVE_ONE],
    [ABOVE_ONE, 1],
    [1.0000000000000004, ABOVE_ONE],
    [1, 0.9999999999999999],
  ])("refuses score %d with a range up to %d", (score, top) => {
    expect(() => parseScoreResult(withTop(score, top))).toThrow(
      "assay.invalid_result",
    );
  });
});
