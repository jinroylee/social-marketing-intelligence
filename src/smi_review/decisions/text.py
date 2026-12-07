"""The S12 text cut: the S10 excerpt rule at the S12 bounds (AC8, S12-Q9)."""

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
