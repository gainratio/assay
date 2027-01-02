"""Requests that both languages must refuse with the same code.

``testdata/vectors/refusals.json`` is replayed here and by ``ts/src/refusalVectors.test.ts``. Each
request is kept as text, so a case can hold what a parsed object cannot.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from assay import Component, ContractValidationError, NativeScale, parse_request_json

_VECTORS = json.loads(Path("testdata/vectors/refusals.json").read_text(encoding="utf-8"))
_SCALE = NativeScale(minimum=0, maximum=1, direction="higher_is_better")


@pytest.mark.parametrize("case", _VECTORS["requests"], ids=lambda case: case["name"])
def test_should_refuse_the_request_with_the_shared_code(case: dict[str, str]) -> None:
    # Given a request that neither language may score
    # When it is read from text
    with pytest.raises(ContractValidationError) as caught:
        parse_request_json(case["request"])
    # Then it is refused with the code both languages give
    assert caught.value.code == case["code"]


def test_should_list_every_character_python_counts_as_a_space() -> None:
    # Given every character Python's own text rules call a space
    known = {chr(point) for point in range(sys.maxunicode + 1) if chr(point).isspace()}
    # When it is compared with the shared list
    # Then the list leaves none out
    assert known <= set(_VECTORS["spaces"])


@pytest.mark.parametrize("space", _VECTORS["spaces"], ids=ascii)
def test_should_refuse_a_label_made_of_spaces(space: str) -> None:
    # Given a label with nothing to read in it
    # When a measurement uses it
    with pytest.raises(ContractValidationError) as caught:
        Component(id="price", label=space, value=0.5, scale=_SCALE)
    # Then the measurement is refused
    assert caught.value.code == "assay.invalid_label"


@pytest.mark.parametrize("character", _VECTORS["not_spaces"], ids=ascii)
def test_should_keep_a_label_neither_language_calls_blank(character: str) -> None:
    # Given a character that neither language counts as a space
    # When a measurement uses it as its label
    measurement = Component(id="price", label=character, value=0.5, scale=_SCALE)
    # Then the label is kept as it is
    assert measurement.label == character
