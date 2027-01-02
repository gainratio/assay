# Assay quickstart

This page is for running Assay from a clone of the repository. One command builds the
Python and TypeScript packages, scores the same example with both, and checks that they
agree. To just use the library, `pip install assay-engine` and follow the
[README](README.md#try-it) instead.

You need [uv](https://docs.astral.sh/uv/) and Node 22.13 or newer. `uv` fetches Python 3.13 if you
don't have it.

## First result

```bash
bash examples/run_composite.sh
```

Expected first and last lines:

```text
Release review score: 0.92
Parity: Python and TypeScript fields and values match
```

The example turns seven review marks for a software release into one score. "Parity" means both
packages gave the same result.

The script builds the real Python wheel and npm tarball, installs them in a temporary folder
outside the repository, compares both results with the expected answer stored in the
repository, and cleans up after itself. You can also run it from another folder with its full
path, such as `bash /path/to/assay/examples/run_composite.sh`.

## Python checkout

Install the local project with the `assay` command:

```bash
uv sync --extra cli
uv run assay compose --request examples/release_review.json
```

Add the optional calculators only when you need `assay measure`:

```bash
uv sync --extra cli --extra metrics
uv run assay --help
```

The three commands are:

- `assay compose --request REQUEST [--out RESULT]` checks a request and computes its score.
- `assay measure --request REQUEST [--out REPORT]` runs one of the optional calculators. The
  request names it: `"metric": "binary"` for yes-or-no classification, `"ranking"`, or
  `"agreement"`. [A complete request](#a-complete-measurement-request) is below.
- `assay explain --result RESULT [--out TEXT]` reads a saved result, checks that its numbers
  add up, and prints the arithmetic. Except for `additive`, it can't check the raw numbers,
  because the result doesn't keep your scales.

Without `--out`, the result is printed to the terminal. With `--out`, the file appears only
once it is complete. Inputs must be ordinary files of at most 1 MiB, and the input and output
can't be the same file. See [the file rules](docs/OPERATIONS.md#command-line-files).

### A complete measurement request

`examples/spam_filter.json` asks how good a spam filter is, from eight emails:

```json
{
  "metric": "binary",
  "metric_version": "spam-filter.v1",
  "y_true": [1, 1, 1, 1, 0, 0, 0, 0],
  "y_score": [0.9, 0.9, 0.9, 0.2, 0.9, 0.2, 0.2, 0.2]
}
```

`y_true` holds the right answers: 1 for spam, 0 for not spam. `y_score` holds how sure the filter
was that each email is spam, from 0 to 1, in the same order. `metric_version` is your own name for
this way of measuring, and the report repeats it. A score of 0.5 or more counts as spam; add
`"threshold": 0.8` to move that line.

```bash
uv run assay measure --request examples/spam_filter.json
```

It prints this, on one line:

```json
{
  "schema": "assay.measurement/v1",
  "metric": "binary",
  "metric_version": "spam-filter.v1",
  "controls": {
    "threshold": 0.5, "min_samples": 30, "bootstrap_resamples": 9999,
    "confidence_level": 0.95, "ece_bins": 15, "bootstrap_seed": 12345
  },
  "report": {
    "classification": {
      "accuracy": 0.75, "precision": 0.75, "recall": 0.75, "f1": 0.75,
      "pr_auc": 0.6875, "roc_auc": 0.75,
      "counts": {
        "true_positives": 3, "false_positives": 1, "true_negatives": 3, "false_negatives": 1
      },
      "false_negative_rate": 0.25
    },
    "calibration": {
      "ece": 0.1, "brier": 0.2,
      "bins": [
        {"mean_predicted": 0.2, "fraction_positive": 0.25, "count": 4},
        {"mean_predicted": 0.9, "fraction_positive": 0.75, "count": 4}
      ]
    },
    "accuracy_interval": {
      "kind": "abstention", "reason": "sample count below floor",
      "n_samples": 8, "min_samples": 30
    }
  }
}
```

The filter found three of the four spam emails, so `recall` is 0.75. `accuracy_interval` gives no
range for the accuracy, because that takes at least 30 emails.

The other two calculators need these fields instead of `y_true` and `y_score`:

- `ranking`, for search results:
  `"queries": [{"query": "red shoes", "ranked": ["b", "a"], "judgments": [{"doc_id": "a", "gain": 1}]}]`.
  `ranked` is what the search returned, best first. `judgments` lists the right documents, with a
  higher `gain` for a better one.
- `agreement`, for two people who rated the same things:
  `"scale": ["weak", "strong"]`, from lowest to highest, and
  `"ratings": [{"item": "1", "rater_a": "weak", "rater_b": "strong"}]`.

## TypeScript checkout

Install the exact tool versions, run the full TypeScript check, then build the package:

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

The two version lines must print `v22.13.0` and `11.5.0`.

Install that tarball into a Node 22 application. The package root exports
`parseRequest()` and `compose()`:

```typescript
import { compose, parseRequest } from "@gainratio/assay";

const request = parseRequest({
  method: "additive",
  method_version: "ranking.v1",
  terms: [
    {
      id: "relevance",
      label: "Relevance",
      value: 0.8,
      coefficient: 1,
      operation: "add",
      interval: null,
    },
  ],
  clamp: null,
  intercept: 0,
});

console.log(compose(request).score);
```

If the request is a file, pass its text to `parseRequestJson()` instead. From the release
after `0.5.0-dev.6` it refuses a field that appears twice. `JSON.parse` keeps the last copy
and says nothing.

## Run all the checks

First [set up the tools](docs/GETTING_STARTED.md#2-clone-and-install), because the Python tests also
build the TypeScript package. Then run both checks from the repository root, not from `ts/`:

```bash
uv run poe gate
npx --yes --package=node@22.13.0 --package=corepack@0.34.0 \
  -c 'cd ts && corepack pnpm gate'
```

The Python command checks formatting, lint, types, code complexity, test coverage, and the
tests. The TypeScript command does the same for `ts/` and also builds the package.

Read [Methods](docs/METHODS.md) for exact arithmetic and fields,
[Architecture](docs/ARCHITECTURE.md) for package boundaries, and
[Operations](docs/OPERATIONS.md) before handling sensitive inputs.

## Install the published packages

> **Status:** prerelease. The current versions are `assay-engine` 0.5.0.dev6 on PyPI and `@gainratio/assay` 0.5.0-dev.6 on npm. There is no stable release yet.

```bash
pip install assay-engine==0.5.0.dev6
npm install @gainratio/assay@0.5.0-dev.6
```

On PyPI the package is called `assay-engine`, but you import it as `assay`. Installing without a
version number gets the same prereleases today, because no stable version exists. Once one does,
npm prereleases move to the `@next` tag.

There are two optional extras for Python:

- `pip install "assay-engine[cli]"` adds the `assay` command. Without it, the command prints
  `FAIL: assay.cli_extra_missing`.
- `pip install "assay-engine[metrics]"` adds calculators for classification, ranking,
  calibration, and agreement reports.

## The same score in JavaScript

You need Node 22.13 or newer.

```bash
npm install @gainratio/assay
```

Save this as `laptop.mjs` and run `node laptop.mjs`:

```javascript
import { compose, parseRequest } from "@gainratio/assay";

const measure = (name, value, worst, best, importance) => ({
  id: name, label: name, value, weight: importance,
  scale: { minimum: Math.min(worst, best), maximum: Math.max(worst, best),
           direction: best > worst ? "higher_is_better" : "lower_is_better" },
});
const result = compose(parseRequest({
  method: "weighted_mean", method_version: "laptop.v1", clamp: "reject",
  components: [measure("battery_hours", 10, 0, 20, 2),
               measure("price_usd", 900, 2400, 400, 2),
               measure("weight_kg", 1.4, 3.0, 1.0, 1)],
}));
console.log(`score: ${result.score.toFixed(2)} out of 1`);
console.log(result.inputs_hash);
```

It prints the same score and fingerprint as the Python example in the
[README](README.md#try-it):

```text
score: 0.66 out of 1
sha256:e73545373ecea6c81c9e21d70965e29c13a777378cc3e2ad1e917e399766f2c5
```

For a request with seven measurements, look in the [examples folder](examples/).
