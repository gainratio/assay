# Assay methods and result contract

This page gives the exact math for the three ways Assay can combine measurements
(`weighted_mean`, `additive`, and `minimum`), and says what every field in a result means,
including [a result without a range](#a-result-without-a-range).

## Shared request rules

- All numeric inputs must be finite IEEE-754 binary64 values. Both languages canonicalize
  negative zero to positive zero.
- IDs are nonempty stable identifiers, at most 128 characters, beginning with a lowercase
  letter and continuing with lowercase letters, digits, or single `.`, `_`, or `-`
  separators. IDs must be unique within a request.
- Labels are Unicode-scalar text of at most 256 characters, and at least one of them must
  not be a space. Python and JavaScript disagree about six characters. From the release
  after `0.5.0-dev.6`, both languages count all six as spaces here.
- A native scale requires `maximum > minimum` and an explicit direction.
- An interval requires `low < high` and must contain its point value. A value with
  no range uses `interval: null`; a zero-width interval is invalid.
- Request and result parsers reject extra fields. They do not silently discard metadata.
- A field that appears twice is refused when the parser gets the text itself, through
  `parse_request_json` in Python or `parseRequestJson` in TypeScript. `json.loads` and
  `JSON.parse` keep the last copy and say nothing, and so does the npm package up to
  `0.5.0-dev.6`.
- Arithmetic follows declaration order using strict finite IEEE-754 binary64 operations.
  Intermediate or final nonfinite values fail rather than being serialized.

For `higher_is_better`, normalization is:

```text
(value - minimum) / (maximum - minimum)
```

For `lower_is_better`, normalization is:

```text
(maximum - value) / (maximum - minimum)
```

The `reject` policy refuses point or interval values outside the native scale. The
`clamp` policy applies the formula first, then bounds its normalized result to 0–1.
Every normalized endpoint uses the same direction and policy as its point value.

## `weighted_mean`

Normalize each component. Every component must declare a strictly positive `weight`.
Add weights in declaration order to produce `weight_total`, divide each declared weight
by that total to produce its `coefficient`, multiply normalized value by coefficient,
and add contributions in declaration order.

```text
coefficient  = declared_weight / weight_total
contribution = normalized × coefficient
score        = contribution[0] + contribution[1] + ...   # stops at 1
```

Rounding can carry the sum of a perfect score just past 1, to `1.0000000000000002`. From
the release after `0.5.0-dev.6`, the score and both ends of the result interval stop at 1,
so one score can be a 0–1 measurement in another request. Rounding can also leave a
perfect score just below 1, and that number is kept: six equal weights give
`0.9999999999999999`. To see whether a score is perfect, compare it with a number slightly
below 1, not with 1 itself.

A result saved by `0.5.0-dev.6` or an earlier version can hold `1.0000000000000002`. It
still reads, and keeps the number it was saved with. Those versions refuse a score that
stopped at 1, with `assay.invalid_result`, so update the programs that read results before
the ones that save them.

Weighted-mean intervals propagate through the same monotone normalization and positive
coefficient.

## `additive`

Do not normalize additive terms. Start at the finite `intercept`, which is `0` when you
leave it out. `null` is refused, in the npm package from the release after `0.5.0-dev.6`.
Then compute each pre-operation `contribution` as `raw × coefficient`, and apply its
explicit `add` or `subtract` operation from left to right. Coefficients must be
nonnegative; subtraction is represented only by the operation, never by a negative
coefficient.

```text
contribution = raw × coefficient
running      = running + contribution   # operation: add
running      = running - contribution   # operation: subtract
```

Apply the optional final boundary only after all terms. `clamp: "clamp"` bounds the
final point and interval to 0–1. `clamp: "reject"` requires the final point and interval
to already be inside 0–1. `clamp: null` leaves the finite final value unbounded.

Intervals preserve the declared sign: addition advances low by low and high by high;
subtraction advances low by high and high by low.

## `minimum`

Normalize every component and choose the first lowest normalized value. Equal values
preserve declaration order; IDs are never sorted to break a tie. Each row has
`coefficient: 1`, and its normalized value is also its contribution. The chosen row's
ID becomes `selected_component_id` and its normalized value becomes `score`.

When intervals exist, result low is the minimum of all normalized lows and result high
is the minimum of all normalized highs.

## A result without a range

`interval: null` in a result means there were no ranges, or they made no difference. For
example:

- With `clamp`, a range of 120–180 on a 0–100 scale counts as 1 at both ends.
- With `minimum`, a range on a component that stays above the lowest one cannot move the
  score.

So `null` does not mean the score is certain. The result does not keep the ranges you
gave; the request shows whether there were any.

## Result fields

| Field | Exact meaning |
|---|---|
| `schema` | Result schema literal `assay.result/v1`. |
| `method.id` | `weighted_mean`, `additive`, or `minimum`. |
| `method.version` | Stable caller-declared formula provenance. |
| `score` | Final finite binary64 point value, from 0 to 1. Only `additive` with `clamp: null` can go outside that range. |
| `interval` | Propagated `{low, high}` bounds, or `null`: there were no ranges, or they made no difference. |
| `clamp` | `reject`, `clamp`, or additive-only `null`. |
| `intercept` | Additive starting value; otherwise `null`. |
| `weight_total` | Weighted-mean declared weight sum; otherwise `null`. |
| `components` | Ordered, nonempty explanation rows. |
| `id` | The source component or term identifier. |
| `raw` | Original point value retained from the request. |
| `normalized` | Normalized 0–1 point, or `null` for additive. |
| `declared_weight` | Original weighted-mean weight, or `null`. |
| `operation` | `add` or `subtract`; normalized methods use `add`. |
| `coefficient` | Effective nonnegative multiplier. |
| `contribution` | Pre-operation row product; `operation` controls how it changes the additive running total. |
| `contribution_interval` | Propagated row bounds, or `null`: this input had no range, or its range made no difference. |
| `inputs_hash` | SHA-256-prefixed, order-preserving request fingerprint. |
| `selected_component_id` | First limiting minimum row, otherwise `null`. |

`inputs_hash` fingerprints the complete validated scoring request, including method,
version, order, labels, values, scales, intervals, weights or coefficients, operations,
intercept, and boundary policy. It uses a deterministic typed binary encoding rather
than language-native JSON bytes. It is useful for replay comparison, but it is not
authentication or tamper evidence.

Method versions are caller-declared provenance. They do not prove that a methodology
is correct, fair, complete, current, or suitable.

## Cross-language parity

Python and TypeScript replay shared vectors for `weighted_mean`, `additive`, and
`minimum`. Parity covers exact field sets, JSON scalar kinds, field and component order,
IEEE-754 binary64 values, and exact `inputs_hash`. It does not promise byte-identical
language-native JSON serialization.

Python's optional metric surface is broader than TypeScript's; complete optional-metric
parity is not claimed. `metrics.json` holds 54 cases: 9 ranking successes, 21 ranking
refusals, 7 classification successes, and 17 classification refusals. The documented
default ranking cutoff is 10.

The two languages treat these inputs differently:

- Labels that are all the same: Python's `confusion_counts` counts them. TypeScript's
  `confusionCounts` refuses them.
- Labels written as `true` and `false`: Python's functions count them as 1 and 0.
  TypeScript refuses them, and so does `assay measure`.
- A ranking depth of `2.0`: Python refuses it. JavaScript cannot tell it from `2`.
- A file that starts with a byte order mark, which some Windows programs add: the `assay`
  commands skip the mark. In text, `parseRequestJson` and Python's `parse_request_json`
  refuse it. Node's `readFileSync(path, "utf8")` leaves the mark in the text;
  `new TextDecoder().decode(readFileSync(path))` takes it out.

## Application-owned policy and limits

Assay does not prove input truth, completeness, fairness, freshness, authenticity,
policy compliance, or decision quality. Application bands, thresholds, hard gates,
fairness review, abstention, decisions, and evidence integrity remain application-owned.
Results retain raw values and may be sensitive.

Core composition has no fixed component-count ceiling. The resource limits in
[Operations](OPERATIONS.md) apply to optional calculators or the command-line adapter,
not to direct composition calls.
