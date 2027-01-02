/**
 * The largest requests the calculators accept: the same numbers as Python's
 * `assay.limits` and the table in `docs/OPERATIONS.md`. The shared vectors in
 * `testdata/vectors/metrics.json` hold both languages to them.
 */

/** Scored examples, ranked positions, or judged documents in one call. */
export const MAX_ITEMS = 1_000_000;

/** The deepest ranking cut-off, `k`. */
export const MAX_RANKING_K = 1_000_000;

/** The highest relevance gain. */
export const MAX_RELEVANCE_GAIN = 1_000_000;
