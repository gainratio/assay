"""Shared metric vectors: the cross-language ANSWER contract.

``testdata/vectors/metrics.json`` is replayed here against the Python face and, file
for file and case for case, by ``ts/src/metricVectors.test.ts`` against
the TypeScript consumer. Python delegates to ``trec_eval`` (through ``ir_measures``) and
scikit-learn; TypeScript counts the same quantities out against their definitions.
Two implementations of one rule is exactly the arrangement that drifts, so the two
are pinned to a single set of hand-computed answers and a divergence fails CI in
both languages.

Every number here was computed from the metric's definition (the ``hand`` field on
each case carries the arithmetic) and never read back out of the code under test.

*How the confusion cells are pinned.* ``assay.metrics`` on this branch returns
rates, not named cells, so the four cells cannot be asserted against a Python
function directly. They do not need to be: the number of actual positives is
countable straight off ``y_true``, and scikit-learn's recall and accuracy then
determine all four cells uniquely. This file re-derives them from those two sklearn
outputs and requires the result to equal the cells the TypeScript suite asserts. If
either language's cells drift, the derivation stops matching and this test goes red.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import astuple
from pathlib import Path

import pytest

from assay.errors import AssayError, InvalidRankingRequest, InvalidScoreRequest
from assay.metrics import binary_scores, confusion_counts
from assay.ranking import (
    average_precision,
    binary_judgments,
    f1_at_k,
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


def _read_number(pairs: dict[str, object]) -> object:
    """JSON cannot hold NaN or Infinity; the vectors write ``{"$number": "NaN"}``."""
    return float(str(pairs["$number"])) if "$number" in pairs else pairs


_VECTORS = json.loads(
    Path("testdata/vectors/metrics.json").read_text(encoding="utf-8"), object_hook=_read_number
)
_ITEMS, _DEEPEST_K, _HIGHEST_GAIN = (
    _VECTORS["limits"][name] for name in ("items", "ranking_k", "relevance_gain")
)
# A refusal about the cut-off says nothing about the metrics that have none.
_LIST_REFUSALS = [c for c in _VECTORS["ranking_refusals"] if not c["name"].startswith("k_is_")]

# The two languages reach the ranking numbers by different routes (a C++ trec_eval binary
# on one side, integer counting on the other), so those are compared with a tolerance far
# tighter than any real disagreement and far looser than double-rounding noise. The
# classification rates are one division each, so those are compared exactly.
_TOL = 1e-12


def _approx(value: float) -> object:
    return pytest.approx(value, abs=_TOL, rel=_TOL)


def _judgments(case: dict) -> dict[str, float]:
    """A list in a vector holds ids without gains."""
    relevant = case["relevant"]
    return binary_judgments(relevant) if isinstance(relevant, list) else relevant


def _raised_code(case: dict, call: object) -> str:
    """Run a refusing call and return the coded error it raised."""
    with pytest.raises(AssayError) as caught:
        call()  # type: ignore[operator]
    assert caught.value.code == case["code"]
    return caught.value.code


@pytest.mark.parametrize("case", _VECTORS["ranking"], ids=lambda c: c["name"])
def test_ranking_vector_replays_to_the_hand_computed_answer(case: dict) -> None:
    # Given one shared ranking vector
    relevant, ranked, k = case["relevant"], case["ranked"], case["k"]
    want = case["expected"]
    # When the Python ranking face scores it
    # Then every metric equals the hand-computed number the TypeScript suite also asserts
    assert precision_at_k(relevant, ranked, k) == _approx(want["precision_at_k"])
    assert recall_at_k(relevant, ranked, k) == _approx(want["recall_at_k"])
    assert f1_at_k(relevant, ranked, k) == _approx(want["f1_at_k"])
    assert mrr(relevant, ranked) == _approx(want["reciprocal_rank"])


@pytest.mark.parametrize("metric", [precision_at_k, recall_at_k, f1_at_k, ndcg_at_k])
@pytest.mark.parametrize("case", _VECTORS["ranking_refusals"], ids=lambda c: c["name"])
def test_ranking_refusal_vector_refuses_with_the_shared_code(
    case: dict, metric: Callable[..., float]
) -> None:
    # Given a shared vector describing an input that must be refused
    # When the Python face is asked to score it
    # Then it refuses with the same coded error the TypeScript face raises
    _raised_code(case, lambda: metric(_judgments(case), case["ranked"], case["k"]))


@pytest.mark.parametrize("metric", [mrr, average_precision])
@pytest.mark.parametrize("case", _LIST_REFUSALS, ids=lambda c: c["name"])
def test_ranking_refusal_vector_refuses_metrics_without_a_cut_off(
    case: dict, metric: Callable[..., float]
) -> None:
    # Given a refused ranked list or judgment, whatever the cut-off is
    # When a metric that reads the whole list is asked to score it
    # Then it refuses with the same code
    _raised_code(case, lambda: metric(_judgments(case), case["ranked"]))


def test_ranking_scores_a_request_exactly_at_every_limit() -> None:
    # Given a million documents, a million positions and the highest gain
    ids = [f"d{number}" for number in range(_ITEMS)]
    # When they are scored
    # Then the limits themselves are allowed
    assert mrr(binary_judgments(ids), ids) == 1.0
    assert precision_at_k({"d": _HIGHEST_GAIN}, ["d"], _DEEPEST_K) == _approx(1 / _DEEPEST_K)


def test_ranking_refuses_one_past_every_limit() -> None:
    # Given one document, one position or one unit of gain more than the limits allow
    ids = [f"d{number}" for number in range(_ITEMS + 1)]
    requests = (
        ({"d0": 1}, ids, 1),
        (binary_judgments(ids), ["d0"], 1),
        ({"d": 1}, ["d"], _DEEPEST_K + 1),
        ({"d": _HIGHEST_GAIN + 1}, ["d"], 1),
    )
    # When each is scored
    # Then each is refused
    for relevant, ranked, k in requests:
        with pytest.raises(InvalidRankingRequest):
            precision_at_k(relevant, ranked, k)


def _cells_from_sklearn(case: dict) -> dict[str, int]:
    """Re-derive the four confusion cells from scikit-learn's own outputs.

    ``y_true`` gives the actual-positive and actual-negative counts by counting.
    Recall then fixes ``tp`` (and so ``fn``), and accuracy fixes ``tn`` (and so ``fp``).
    Nothing here reads an assay confusion-count implementation, which is the point:
    this is scikit-learn's answer, expressed as cells."""
    y_true = case["y_true"]
    scores = binary_scores(y_true, case["y_score"], **_threshold_kwargs(case))
    positives, total = sum(y_true), len(y_true)
    true_positives = round(scores.recall * positives)
    true_negatives = round(scores.accuracy * total) - true_positives
    return {
        "true_positives": true_positives,
        "false_negatives": positives - true_positives,
        "true_negatives": true_negatives,
        "false_positives": (total - positives) - true_negatives,
    }


def _threshold_kwargs(case: dict) -> dict[str, float]:
    """A null threshold in the vector means "call it the way a caller with no opinion
    would", so the documented default of 0.5 is exercised rather than restated."""
    threshold = case["threshold"]
    return {} if threshold is None else {"threshold": threshold}


@pytest.mark.parametrize("case", _VECTORS["classification"], ids=lambda c: c["name"])
def test_classification_vector_replays_to_the_hand_computed_rates(case: dict) -> None:
    # Given one shared classification vector
    want = case["expected"]
    # When scikit-learn scores it through assay's Python face
    scores = binary_scores(case["y_true"], case["y_score"], **_threshold_kwargs(case))
    # Then every threshold rate equals the hand-computed number TypeScript also asserts
    assert scores.accuracy == want["accuracy"]
    assert scores.precision == want["precision"]
    assert scores.recall == want["recall"]
    assert scores.f1 == want["f1"]


@pytest.mark.parametrize("case", _VECTORS["classification"], ids=lambda c: c["name"])
def test_classification_vector_cells_are_the_ones_sklearn_implies(case: dict) -> None:
    # Given one shared classification vector and the cells TypeScript asserts
    want = case["expected"]
    # When the cells are re-derived from scikit-learn's recall and accuracy
    cells = _cells_from_sklearn(case)
    # Then they are the same four numbers, so a transposed cell fails in both languages
    for cell, count in cells.items():
        assert count == want[cell], f"{case['name']}: {cell}"
    assert sum(cells.values()) == len(case["y_true"])


@pytest.mark.parametrize("case", _VECTORS["classification"], ids=lambda c: c["name"])
def test_classification_vector_rates_follow_from_its_cells(case: dict) -> None:
    # Given the cells and rates one shared vector carries
    want = case["expected"]
    positives = want["true_positives"] + want["false_negatives"]
    negatives = want["false_positives"] + want["true_negatives"]
    # When the two rates scikit-learn does not return are computed from the cells
    # Then they are the ones recorded, so FPR and FNR cannot drift from the counts
    assert want["false_positive_rate"] == want["false_positives"] / negatives
    assert want["false_negative_rate"] == want["false_negatives"] / positives
    # and FNR is the miss rate, which is where a sign flip would show
    assert want["false_negative_rate"] == _approx(1.0 - want["recall"])


@pytest.mark.parametrize("case", _VECTORS["classification_refusals"], ids=lambda c: c["name"])
def test_classification_refusal_vector_is_refused(case: dict) -> None:
    # Given a shared vector describing an input that must be refused. Unlike the scored
    # cases, a null threshold here is what the caller passed.
    threshold = {"threshold": case["threshold"]} if "threshold" in case else {}

    def call() -> object:
        return binary_scores(case["y_true"], case["y_score"], **threshold)

    # When the Python face is asked to score it, it refuses with the TypeScript code.
    _raised_code(case, call)


def test_classification_scores_exactly_the_limit_and_refuses_one_more() -> None:
    # Given a million scored examples, and a million and one
    labels = [number % 2 for number in range(_ITEMS + 1)]
    scores = [0.5] * (_ITEMS + 1)
    # When each set is counted
    # Then the first is scored in full and the second is refused
    assert sum(astuple(confusion_counts(labels[:-1], scores[:-1]))) == _ITEMS
    with pytest.raises(InvalidScoreRequest):
        confusion_counts(labels, scores)
