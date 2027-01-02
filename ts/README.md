# Assay

A Python and TypeScript library that combines several measurements into one score and shows exactly how it got there.

You tell it the worst and best value for each measurement, and how much each one matters. You
get back the score and how each measurement counted. This is the npm package. The Python
package, `assay-engine`, gives the same numbers, so your server and your web page will agree.

> **Status:** prerelease. The current version is 0.5.0-dev.6, and the API may still change.

Install it with `npm install @gainratio/assay@0.5.0-dev.6`. It needs Node 22.13 or newer and
installs nothing else. It is ESM-only: load it with `import`, not `require`.

## Build the tarball

You only need this to build the package from a checkout yourself.

```bash
cd ts
NODE22=$(npx --yes --package=node@22.13.0 -c 'command -v node')
COREPACK=$(npx --yes --package=corepack@0.34.0 -c 'command -v corepack')
export PATH="$(dirname "$NODE22"):$(dirname "$COREPACK"):$PATH"
node --version
corepack pnpm --version
corepack pnpm install --frozen-lockfile
corepack pnpm gate
mkdir -p "${TMPDIR:-/tmp}/assay-pack"
corepack pnpm pack --pack-destination "${TMPDIR:-/tmp}/assay-pack"
node scripts/normalize-package-archive.mjs \
  "${TMPDIR:-/tmp}/assay-pack/gainratio-assay-0.5.0-dev.6.tgz"
```

The version lines must print `v22.13.0` and `11.5.0`. The final command produces
`gainratio-assay-0.5.0-dev.6.tgz` under `${TMPDIR:-/tmp}/assay-pack`. Install that file
in a separate Node 22 application, then import only from the package root.

## Compose a typed score

```typescript
import { compose, parseRequest } from "@gainratio/assay";

const request = parseRequest({
  method: "weighted_mean",
  method_version: "quality.v1",
  components: [
    {
      id: "quality",
      label: "Quality",
      value: 8,
      scale: { minimum: 0, maximum: 10, direction: "higher_is_better" },
      interval: null,
      weight: 3,
    },
    {
      id: "latency",
      label: "Latency",
      value: 20,
      scale: { minimum: 0, maximum: 100, direction: "lower_is_better" },
      interval: null,
      weight: 1,
    },
  ],
  clamp: "reject",
});

const result = compose(request);
console.log(result.score); // 0.8
```

`parseRequest()` accepts `unknown`, rejects extra fields and invalid values, and returns
the closed `ScoreRequest` union. `compose()` dispatches only `weighted_mean`, `additive`,
or `minimum`. See the repository's
[method reference](https://github.com/gainratio/assay/blob/main/docs/METHODS.md) for every
request rule and result field.

When the request is text, such as a file, call `parseRequestJson(text)`. If a field appears
twice, `JSON.parse` keeps the last copy and says nothing. From the release after
`0.5.0-dev.6`, `parseRequestJson()` throws `assay.duplicate_field` instead, as Python does.
Read a saved result the same way, with `parseScoreResultJson(text)`.

## Parity boundary

The shared vectors require Python and TypeScript to agree on typed field/value
structure, field and component order, finite IEEE-754 binary64 values, the three
composition methods, and exact `inputs_hash` values. They do not require byte-identical
language-native JSON serialization.

The TypeScript package also exposes small binary and ranking calculators. From the release
after `0.5.0-dev.6` they throw if a score is missing, text, `NaN` or infinite, as Python
does. Until then they go on as if the model had answered. Python's optional metric surface
is broader; complete optional-metric parity is not claimed. The method reference lists
[what the two languages treat differently](https://github.com/gainratio/assay/blob/main/docs/METHODS.md#cross-language-parity).
Application bands, thresholds, hard gates, and decisions remain outside this package.

Return to the checkout root and run the repository-wide realistic parity demo:

```bash
bash examples/run_composite.sh
```

## Optional integration

Assay computes scores; Avow seals evidence. They are separate products and neither requires the other.
