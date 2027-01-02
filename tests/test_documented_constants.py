"""Literals the docs promise, pinned to the literal — not to themselves.

A constant asserted only against its own source is unguarded: ``assert
settings.ranking_k == AssaySettings().ranking_k`` holds at every value, and a test
shaped that way stays green through the exact change it exists to catch. Every
assertion here writes the number the documentation states out loud, so changing the
default without changing the docs fails here.

These sit apart from ``test_settings.py`` on purpose: that file tests the settings
mechanism (defaults exist, env overrides win), this one tests that specific published
promises are still true.
"""

from __future__ import annotations

import json
from pathlib import Path

from assay import ScoreResult
from assay.measurement import parse_measurement_json
from assay.settings import AssaySettings

_METRICS = Path("testdata/vectors/metrics.json")

# docs/METHODS.md, optional metrics section: "metrics.json holds 54 cases: 9 ranking and
# 21 ranking refusals, 7 classification and 17 classification refusals".
_DOCUMENTED_METRIC_CASES = {
    "ranking": 9,
    "ranking_refusals": 21,
    "classification": 7,
    "classification_refusals": 17,
}
_DOCUMENTED_METRIC_TOTAL = 54

# docs/OPERATIONS.md, "Optional calculator limits". Both replay suites build their
# largest requests from these, so the two languages cannot drift from the page or apart.
_DOCUMENTED_LIMITS = {"items": 1_000_000, "ranking_k": 1_000_000, "relevance_gain": 1_000_000}

# docs/OPERATIONS.md, "Failure model": the numbers `assay measure` fills in.
_LEFT_OUT = "`threshold` is then 0.5, `k` is 10, and a judgment's `gain` is 1"

# Why a result can have no range. `assay explain` prints the same words.
_NO_RANGE = "there were no ranges, or they made no difference"
_NOT_CERTAIN = "does not mean the score is certain"

# src/assay/ranking.py: "10 is the conventional 'first page' depth".
_DOCUMENTED_RANKING_K = 10


def _words(path: str) -> str:
    """A file's text without its line breaks, so that a sentence can be found in it."""
    return " ".join(Path(path).read_text(encoding="utf-8").split())


def test_should_match_documented_metric_vector_counts() -> None:
    # Given the shared metric vectors both language suites replay
    metrics = json.loads(_METRICS.read_text(encoding="utf-8"))
    # When each section is counted
    # Then the counts are exactly the ones the README states. The sibling assertions in
    # the two replay suites are `>= 6` and `>= 5` — loose bounds on shape, which stay
    # green while a case quietly goes missing from one language's coverage.
    for section, documented in _DOCUMENTED_METRIC_CASES.items():
        assert len(metrics[section]) == documented, section
    assert sum(len(metrics[s]) for s in _DOCUMENTED_METRIC_CASES) == _DOCUMENTED_METRIC_TOTAL


def test_should_match_documented_calculator_limits() -> None:
    # Given the shared metric vectors both language suites replay
    metrics = json.loads(_METRICS.read_text(encoding="utf-8"))
    # Then the sizes they test are the ones the operations page promises
    assert metrics["limits"] == _DOCUMENTED_LIMITS


def test_should_match_documented_default_ranking_cutoff() -> None:
    # Given settings with no ASSAY_* overrides
    settings = AssaySettings()
    # When the ranking cut-off is read
    # Then it is the documented first-page depth, written here as the literal 10 so the
    # default cannot drift away from the sentence that explains it.
    assert settings.ranking_k == _DOCUMENTED_RANKING_K


def test_should_fill_in_the_documented_numbers_a_request_leaves_out() -> None:
    # Given requests without a threshold, a k or a gain
    binary = parse_measurement_json(
        '{"metric": "binary", "metric_version": "v1", "y_true": [1, 0], "y_score": [0.9, 0.1]}'
    )
    ranking = parse_measurement_json(
        '{"metric": "ranking", "metric_version": "v1", "queries":'
        ' [{"query": "red shoes", "ranked": ["a"], "judgments": [{"doc_id": "a"}]}]}'
    )
    # When each is read
    # Then it holds the numbers the operations page promises
    assert binary.threshold == 0.5
    assert ranking.k == 10
    assert ranking.queries[0].judgments[0].gain == 1
    assert _LEFT_OUT in _words("docs/OPERATIONS.md")


def test_should_give_both_reasons_for_no_range_wherever_it_is_described() -> None:
    # Given both docs pages and the field's own description in each language
    pages = ("docs/METHODS.md", "docs/OPERATIONS.md")
    described = {name: _words(name) for name in (*pages, "ts/src/contracts.ts")}
    described["ScoreResult.interval"] = ScoreResult.model_fields["interval"].description or ""
    # When each is read
    # Then none of them says that no range means a certain score, and both pages rule it out
    for place, text in described.items():
        assert _NO_RANGE in text, place
    assert all(_NOT_CERTAIN in described[page] for page in pages)
