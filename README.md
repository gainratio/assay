# Assay

A Python and TypeScript library that combines several measurements into one score and shows exactly how it got there.

[![CI](https://github.com/gainratio/assay/actions/workflows/dagger.yml/badge.svg)](https://github.com/gainratio/assay/actions/workflows/dagger.yml)
[![License](https://img.shields.io/github/license/gainratio/assay)](https://github.com/gainratio/assay/blob/main/LICENSE)
[![Version](https://img.shields.io/github/v/tag/gainratio/assay?include_prereleases&sort=semver&label=version)](https://github.com/gainratio/assay/blob/main/CHANGELOG.md)

**[Quickstart](https://github.com/gainratio/assay/blob/main/QUICKSTART.md)** · **[How it works](https://github.com/gainratio/assay/blob/main/docs/ARCHITECTURE.md)** · **[The three ways to combine numbers](https://github.com/gainratio/assay/blob/main/docs/METHODS.md)**

Say your app ranks laptops. Battery life is in hours, price is in dollars, and weight is in
kilograms. More hours is good, but more dollars is bad. Somewhere in your code a few lines of
arithmetic mix all of that into one number. Then a customer asks why this laptop only got 0.66,
and nobody can say without reading the code.

Assay does that arithmetic for you and shows its work. You tell it the worst and best value for
each measurement, and how much each one matters. You get back the score and what each
measurement added to it. The Python and TypeScript versions give the same numbers, so your
server and your web page will agree.

## Try it

You need Python 3.13 or newer.

1. Install it:

```bash
pip install assay-engine
```

2. Save this as `laptop.py`. Battery life and price count twice as much as weight.

```python
from assay import compose, parse_request

def measure(name, value, worst, best, importance):
    direction = "higher_is_better" if best > worst else "lower_is_better"
    scale = {"minimum": min(worst, best), "maximum": max(worst, best), "direction": direction}
    return {"id": name, "label": name, "value": value, "scale": scale, "interval": None, "weight": importance}

laptop = [measure("battery_hours", 10, worst=0, best=20, importance=2),
          measure("price_usd", 900, worst=2400, best=400, importance=2),
          measure("weight_kg", 1.4, worst=3.0, best=1.0, importance=1)]
result = compose(parse_request({"method": "weighted_mean", "method_version": "laptop.v1",
                                "clamp": "reject", "components": laptop}))
for row in result.components:
    print(f"{row.id:<14}{row.raw:>5g} -> {row.normalized:.2f} of best × {row.coefficient:.0%} share = {row.contribution:.2f}")
print(f"score: {result.score:.2f} out of 1")
print(result.inputs_hash)
```

3. Run `python laptop.py`. Real output:

```text
battery_hours    10 -> 0.50 of best × 40% share = 0.20
price_usd       900 -> 0.75 of best × 40% share = 0.30
weight_kg       1.4 -> 0.80 of best × 20% share = 0.16
score: 0.66 out of 1
sha256:e73545373ecea6c81c9e21d70965e29c13a777378cc3e2ad1e917e399766f2c5
```

Ten hours of battery is halfway between the worst value (0) and the best (20), so it scores 0.50.
Battery counts for 40% of the total, so it adds 0.20. The last line is a fingerprint of the
input. Save it with the score, and you can check later that you are looking at the same input.

The npm package is `@gainratio/assay`. Here is
[the same laptop in JavaScript](https://github.com/gainratio/assay/blob/main/QUICKSTART.md#the-same-score-in-javascript).

## When to use it

Use Assay when people will ask how you got a score, or when the same score has to come out of
both Python and TypeScript.

You don't need it for a tiny formula nobody will question, or if people do the scoring by hand in
a spreadsheet. If you want the weights learned from data, use a machine-learning library.

## What it does not do

- It doesn't decide what is fair or what counts as a pass. You choose the measurements and how
  much each one matters.
- It doesn't check that your numbers are true. It does refuse numbers outside the range you gave,
  missing values, and misspelled fields.
- The fingerprint can't prove who made a score, because anyone can compute one.
- Results include your raw numbers, so treat a saved result as carefully as the data behind it.
- It makes no network calls and stores nothing.
- This is a prerelease (0.5.0.dev6 on PyPI, 0.5.0-dev.6 on npm), so the API may still change.
- Assay only computes scores. Sealing evidence about a result is a separate project, Avow, and neither package imports or requires the other.

## Learn more

- [Quickstart](https://github.com/gainratio/assay/blob/main/QUICKSTART.md): JavaScript, the command line, and the optional extras.
- [Methods](https://github.com/gainratio/assay/blob/main/docs/METHODS.md): the exact math, and what every field in a result means.
- [How it works](https://github.com/gainratio/assay/blob/main/docs/ARCHITECTURE.md), with an
  [interactive architecture map](https://github.com/gainratio/assay/blob/main/docs/architecture/index.html).
- [Operations](https://github.com/gainratio/assay/blob/main/docs/OPERATIONS.md): size limits, files, and releases.
- [TypeScript package](https://github.com/gainratio/assay/blob/main/ts/README.md).
- [Work on Assay itself](https://github.com/gainratio/assay/blob/main/docs/GETTING_STARTED.md),
  [contribute](https://github.com/gainratio/assay/blob/main/CONTRIBUTING.md), or read the
  [changelog](https://github.com/gainratio/assay/blob/main/CHANGELOG.md).
- [Report a security problem](https://github.com/gainratio/assay/blob/main/SECURITY.md) or
  [ask a question](https://github.com/gainratio/assay/issues).

MIT licensed. See [LICENSE](https://github.com/gainratio/assay/blob/main/LICENSE).
