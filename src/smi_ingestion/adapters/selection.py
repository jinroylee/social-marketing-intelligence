"""Bounded deterministic ordering of discovery candidates inside one finite source sample.

The task owner pins a selection policy document in immutable scope; discovery collectors
apply it here before they emit the first record. Ordering never adds a record, never
changes a request and never invents a trend: trend is always unknown because no route has
a supported baseline. Rank inputs are source values and stay on governed observations;
the run checkpoint keeps only source positions and omission codes.
"""

from __future__ import annotations

from datetime import datetime, UTC
from typing import Any, NamedTuple
from collections.abc import Iterable

from ..evidence import EvidenceError
from .capabilities import canonical_digest

METHOD = 'bounded-recency-engagement-v1'
INVALID_SELECTION_POLICY = 'invalid_selection_policy'
TREND_UNKNOWN = 'unknown_no_supported_baseline'
PRIORITY = 'selection_policy'
OUTSIDE_QUERY_SCOPE = 'outside_query_scope'
NOT_COLLECTED_RUN_LIMIT = 'not_collected_run_limit'
NOT_COLLECTED_RUN_FAILED = 'not_collected_run_failed'
OMISSION_REASONS = (OUTSIDE_QUERY_SCOPE, NOT_COLLECTED_RUN_LIMIT, NOT_COLLECTED_RUN_FAILED)
POLICY_KEYS = ('version', 'method', 'recency_rule', 'recency_bucket_days', 'engagement_rule', 'trend_baseline',
               'unknown_disposition')
_CLOSED = {'method': METHOD, 'recency_rule': 'published_at_desc', 'engagement_rule': 'route_primary_metric_desc',
           'trend_baseline': 'none', 'unknown_disposition': 'after_known'}


def validate_policy(document: Any) -> dict[str, Any]:
    """Return the exact seven-key policy or raise ``invalid_selection_policy``; there are no defaults."""
    if not isinstance(document, dict) or set(document) != set(POLICY_KEYS):
        raise EvidenceError(INVALID_SELECTION_POLICY)
    version, days = document['version'], document['recency_bucket_days']
    if (not isinstance(version, str) or not version.strip() or len(version) > 100
            or any(ord(char) < 32 for char in version)
            or type(days) is not int or not 1 <= days <= 366
            or any(document[key] != value or type(document[key]) is not str for key, value in _CLOSED.items())):
        raise EvidenceError(INVALID_SELECTION_POLICY)
    return {key: document[key] for key in POLICY_KEYS}


def policy_digest(document: dict[str, Any]) -> str:
    """Return the policy digest: SHA-256 of the canonical JSON of the seven-key policy."""
    return canonical_digest(validate_policy(document))


class Candidate(NamedTuple):
    """One sample record that the installed scope match did not reject."""

    source_position: int
    matched: bool
    published_at: datetime | None
    engagement: int | None


def count(value: Any) -> int | None:
    """Return a non-negative integer metric value, or None for anything else (including booleans)."""
    return value if type(value) is int and value >= 0 else None


def bucket(published_at: datetime, days: int) -> int:
    """Return floor(epoch seconds / bucket width) for a timezone-aware time."""
    return int(published_at.timestamp()) // (days * 86400)


def rank(candidates: Iterable[Candidate], policy: dict[str, Any]) -> list[Candidate]:
    """Known candidates by recency bucket, engagement and source position; then unknown ones in source order."""
    days = validate_policy(policy)['recency_bucket_days']
    known: list[Candidate] = []
    unknown: list[Candidate] = []
    for item in candidates:
        (known if item.matched and item.published_at is not None and item.engagement is not None else unknown).append(item)
    known.sort(key=lambda item: _known_key(item, days))
    unknown.sort(key=lambda item: item.source_position)
    return known + unknown


def _known_key(item: Candidate, days: int) -> tuple[int, int, int]:
    """Sort key of a known candidate: newest bucket, highest engagement, then source position."""
    if item.published_at is None or item.engagement is None:
        raise EvidenceError(INVALID_SELECTION_POLICY)
    return (-bucket(item.published_at, days), -item.engagement, item.source_position)


def rank_inputs(item: Candidate, policy: dict[str, Any], metric: str) -> dict[str, Any]:
    """Return the recorded rank inputs: present inputs are kept, missing ones are listed as unknown."""
    days = validate_policy(policy)['recency_bucket_days']
    published = item.published_at.astimezone(UTC) if item.published_at is not None else None
    unknowns = [name for name, value in (('engagement', item.engagement), ('published_at', published)) if value is None]
    return {'published_at': published.isoformat() if published else None,
            'recency_bucket': bucket(published, days) if published else None,
            'engagement': {'metric': metric, 'value': item.engagement} if item.engagement is not None else None,
            'trend': TREND_UNKNOWN, 'unknowns': unknowns}


def coverage(policy: dict[str, Any], selection_rank: int, inputs: dict[str, Any]) -> dict[str, Any]:
    """Return the discovery coverage keys of one ranked observation."""
    return {'priority': PRIORITY, 'selection_policy': {'version': policy['version'], 'method': policy['method'],
                                                       'policy_digest': policy_digest(policy)},
            'selection_rank': selection_rank, 'rank_inputs': inputs}


def checkpoint(policy: dict[str, Any], ranked: list[Candidate], omitted: list[tuple[int, str]]) -> dict[str, Any]:
    """Return the source-free checkpoint selection: positions and omission codes only."""
    return {'policy_digest': policy_digest(policy), 'ranked': [item.source_position for item in ranked],
            'omitted': [[position, reason] for position, reason in omitted]}
