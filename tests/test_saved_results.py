"""Results saved by published versions must still read, with every number unchanged.

Each file holds the exact bytes a published version wrote: ``assay compose`` from PyPI (0.5.0.dev2,
0.5.0.dev3 and 0.5.0.dev6 wrote the same bytes) and ``compose`` from npm 0.5.0-dev.6. Their four
perfect measurements add up to 1.0000000000000002. Today's version writes 1 for the same request.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from assay import ContractValidationError, ScoreResult, cli
from assay.errors import ContractCode

_FOLDER = Path("testdata/saved-results")
_RANGED = "pypi-0.5.0.dev6-score-and-range-above-one.json"
_FILES = (
    "npm-0.5.0-dev.6-score-above-one.json",
    "npm-0.5.0-dev.6-score-and-range-above-one.json",
    "pypi-0.5.0.dev6-score-above-one.json",
    _RANGED,
)
_ABOVE_ONE = 1.0000000000000002


def _with(score: float, top: float) -> dict[str, object]:
    saved = json.loads((_FOLDER / _RANGED).read_text(encoding="utf-8"))
    assert isinstance(saved, dict)
    return {**saved, "score": score, "interval": {**saved["interval"], "high": top}}


@pytest.mark.parametrize("name", _FILES)
def test_should_read_a_saved_result_without_changing_a_number(name: str) -> None:
    # Given a file that a published version wrote
    text = (_FOLDER / name).read_text(encoding="utf-8")
    assert json.loads(text)["score"] == _ABOVE_ONE
    # When today's version reads it
    result = ScoreResult.model_validate_json(text)
    # Then it holds the same numbers, the score above 1 included
    assert result.model_dump(mode="json") == json.loads(text)


def test_should_explain_a_saved_result_with_the_score_it_holds(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    # Given the same kind of file on the command line
    monkeypatch.setattr("sys.argv", ["assay", "explain", "--result", str(_FOLDER / _RANGED)])
    # When it is explained
    status = cli.main()
    # Then the command succeeds and prints what was saved
    assert status == 0
    assert "Score: 1.0000000000000002\n" in capfd.readouterr().out


def test_should_read_the_result_today_s_version_writes_for_the_same_request() -> None:
    # Given the saved result with its score and the top of its range at 1
    today = _with(1.0, 1.0)
    # When it is read
    result = ScoreResult.model_validate(today)
    # Then it is accepted as it is
    assert result.model_dump(mode="json") == today


@pytest.mark.parametrize(
    ("score", "top"),
    [
        (1.0, _ABOVE_ONE),
        (_ABOVE_ONE, 1.0),
        (1.0000000000000004, _ABOVE_ONE),
        (1.0, 0.9999999999999999),
    ],
)
def test_should_refuse_a_score_and_range_that_no_version_writes(score: float, top: float) -> None:
    # Given a score and a range top that no version writes together
    payload = _with(score, top)
    # When the result is read
    with pytest.raises(ContractValidationError) as caught:
        ScoreResult.model_validate(payload)
    # Then it is refused like any other changed result
    assert caught.value.code == ContractCode.INVALID_RESULT.value
