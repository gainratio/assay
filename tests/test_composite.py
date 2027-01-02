from __future__ import annotations

import math
from dataclasses import replace

import pytest

from assay.composite import SubScore, composite
from assay.errors import InvalidScoreRequest


def _three_subscores() -> list[SubScore]:
    return [
        SubScore("accuracy", 0.9, 0.85, 0.95, 0.0, 1.0, 1.0),
        SubScore("latency", 80.0, 70.0, 90.0, 0.0, 100.0, 1.0),
        SubScore("rating", 4.0, 3.5, 4.5, 1.0, 5.0, 2.0),
    ]


def test_should_combine_multi_scale_subscores_with_propagated_interval() -> None:
    # Given three sub-scores on [0,1], [0,100] and [1,5] scales with weights 1,1,2
    subscores = _three_subscores()
    # When composited
    result = composite(subscores)
    # Then the normalized weighted value and propagated bounds are exact
    assert result.value == pytest.approx(0.8)
    assert result.low == pytest.approx(0.7)
    assert result.high == pytest.approx(0.9)
    assert result.low < result.value < result.high
    assert len(result.parts) == 3


def test_should_reject_fewer_than_three_subscores() -> None:
    # Given only two sub-scores
    subscores = _three_subscores()[:2]
    # When composited
    # Then it is rejected (v0 requires >= 3 different scales)
    with pytest.raises(InvalidScoreRequest):
        composite(subscores)


def test_should_reject_a_negative_individual_weight() -> None:
    # Given three valid-scale sub-scores where one weight is negative but the
    # weights still sum to a positive value (1 - 1 + 1 = 1)
    subs = [
        SubScore("a", 0.5, 0.4, 0.6, 0.0, 1.0, -1.0),
        SubScore("b", 0.5, 0.4, 0.6, 0.0, 1.0, 1.0),
        SubScore("c", 0.5, 0.4, 0.6, 0.0, 1.0, 1.0),
    ]
    # When composited
    # Then it is rejected — a negative weight inverts a sub-score and can push the
    # composite (and its interval) out of [0,1], never producing a signed score
    with pytest.raises(InvalidScoreRequest):
        composite(subs)


def test_should_reject_non_increasing_scale() -> None:
    # Given a sub-score whose scale_max <= scale_min
    bad = [SubScore("x", 1.0, 1.0, 1.0, 5.0, 5.0, 1.0), *_three_subscores()[:2]]
    # When composited
    # Then it is rejected
    with pytest.raises(InvalidScoreRequest):
        composite(bad)


@pytest.mark.parametrize(
    "change",
    [
        {"scale_min": math.nan},
        {"scale_min": -math.inf},
        {"scale_max": math.nan},
        {"scale_max": math.inf},
        {"scale_min": -1.7e308, "scale_max": 1.7e308},
        {"weight": math.nan},
        {"weight": math.inf},
        {"value": -math.inf, "low": -math.inf},
        {"value": math.inf, "high": math.inf},
    ],
    ids=str,
)
def test_should_refuse_a_number_that_cannot_be_calculated_with(change: dict[str, float]) -> None:
    # Given a good sub-score in which one number became NaN or infinite, or whose scale became
    # too wide for a float
    first, *others = _three_subscores()
    # When composited
    # Then it is refused. Numbers like these made the sub-score count as 0 or 1, and the
    # composite still looked real
    with pytest.raises(InvalidScoreRequest):
        composite([replace(first, **change), *others])


def test_should_refuse_weights_that_are_too_large_to_add_up() -> None:
    # Given three sub-scores halfway up their scales, with weights whose sum is infinite
    heavy = SubScore("x", 0.5, 0.4, 0.6, 0.0, 1.0, 1e308)
    # When composited
    # Then it is refused. Dividing by that sum made the composite 0
    with pytest.raises(InvalidScoreRequest):
        composite([heavy, heavy, heavy])


def test_should_reject_an_inverted_subscore_interval() -> None:
    # Given a sub-score whose interval is inverted (low=0.9 > high=0.1)
    bad = [SubScore("x", 0.5, 0.9, 0.1, 0.0, 1.0, 1.0), *_three_subscores()[:2]]
    # When composited
    # Then it is rejected — an inverted interval would propagate a low > high
    # composite bound, which is not a real uncertainty interval
    with pytest.raises(InvalidScoreRequest):
        composite(bad)
