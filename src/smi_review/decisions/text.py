"""The text cut of the decision reads: the shared excerpt rule at the bounds of these reads."""

from __future__ import annotations

from typing import Any

from ..workspace import excerpt

SOURCE_FREE_CUT = 2_000
GOVERNED_CUT = 500


def cut(value: Any, limit: int = SOURCE_FREE_CUT) -> Any:
    """Cut each human or source text value to ``limit`` code points and mark it in ``truncated_fields``.

    IDs, codes, enum values and dates are never cut (the excerpt rule of ``smi_review.workspace``).
    """
    return excerpt(value, limit)
