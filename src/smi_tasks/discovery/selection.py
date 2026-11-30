"""Operator-owned selection policy for bounded discovery samples."""

from dataclasses import asdict, dataclass
from typing import Any

from smi_ingestion.adapters import selection


@dataclass(frozen=True)
class SelectionPolicy:
    """Versioned ordering of the candidates inside one finite source sample.

    Every key is required; there are no defaults. ``validate`` applies the ingestion
    owner's single rule and raises ``invalid_selection_policy``. A policy never widens a
    request: it orders candidates that the installed scope match already selected.
    """

    version: str
    method: str
    recency_rule: str
    recency_bucket_days: int
    engagement_rule: str
    trend_baseline: str
    unknown_disposition: str

    def validate(self) -> None:
        """Reject any value outside the installed closed sets and the 1-366 day bucket range."""
        selection.validate_policy(asdict(self))

    def document(self) -> dict[str, Any]:
        """Return the seven-key policy document that task scope pins."""
        return selection.validate_policy(asdict(self))
