/**
 * Requests that both languages must refuse with the same code.
 *
 * `testdata/vectors/refusals.json` is replayed here and by `tests/test_refusal_vectors.py`. Each
 * request is kept as text, so a case can hold what a parsed object cannot.
 */

import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

import { parseRequest, parseRequestJson } from "./index.js";

interface Refusal {
  readonly name: string;
  readonly code: string;
  readonly request: string;
}

interface Refusals {
  readonly spaces: ReadonlyArray<string>;
  readonly not_spaces: ReadonlyArray<string>;
  readonly requests: ReadonlyArray<Refusal>;
}

const LAST_CHARACTER = 0x10ffff;
const VECTORS = JSON.parse(
  readFileSync(
    new URL("../../testdata/vectors/refusals.json", import.meta.url),
    "utf8",
  ),
) as Refusals;

function labelled(label: string): unknown {
  return {
    method: "minimum",
    method_version: "v1",
    components: [
      {
        id: "price",
        label,
        value: 0.5,
        scale: { minimum: 0, maximum: 1, direction: "higher_is_better" },
      },
    ],
    clamp: "reject",
  };
}

describe("requests both languages refuse", () => {
  for (const { name, code, request } of VECTORS.requests) {
    it(`refuses ${name}`, () => {
      expect(() => parseRequestJson(request)).toThrow(code);
    });
  }

  it("lists every character JavaScript counts as a space", () => {
    const listed = new Set(VECTORS.spaces);
    for (let point = 0; point <= LAST_CHARACTER; point += 1) {
      const character = String.fromCodePoint(point);
      if (character.trim() === "") expect(listed).toContain(character);
    }
  });

  for (const space of VECTORS.spaces) {
    it(`refuses a label made of ${JSON.stringify(space)}`, () => {
      expect(() => parseRequest(labelled(space))).toThrow(
        "assay.invalid_label",
      );
    });
  }

  for (const character of VECTORS.not_spaces) {
    it(`keeps the label ${JSON.stringify(character)}`, () => {
      expect(parseRequest(labelled(character))).toMatchObject({
        components: [{ label: character }],
      });
    });
  }
});
