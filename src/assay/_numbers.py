"""One check, shared by the calculators: can this value be calculated with?"""

from __future__ import annotations

import math
from typing import SupportsFloat, cast


def is_finite(value: object) -> bool:
    """Whether ``value`` is a number other than NaN or infinity.

    ``math.isfinite`` answers a missing value or text with a bare ``TypeError``, and a whole
    number too large for a float with ``OverflowError``. A calculator needs a plain "no", so
    that it can refuse with its own stable code."""
    try:
        return math.isfinite(cast(SupportsFloat, value))
    except (TypeError, ValueError, OverflowError):
        return False
