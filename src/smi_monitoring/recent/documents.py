"""The public documents of one stored capture and one stored window; pure projections of a loaded row.

A row that a marked cursor loaded can hold `DAMAGED` in place of a value. The document then
holds the same marker, and the reader shows that field as unreadable. A row of a text cursor
holds text in that place, for the older reads that the English pages show.
"""

from typing import Any

from smi_ingestion.stored_json import DAMAGED, bounded

from .route import METRICS
from .sample import receipt_projection

# The limits sentence that a collection stores, for the offline file and for the live page.
OFFLINE_LIMITS = 'Only the supplied synthetic fixture; no complete market or trend claim.'
LIVE_PAGE_LIMITS = 'One bounded recent-search page; pagination is not followed. Market coverage is unknown.'

# The settings that make two windows comparable.
_CONFIGURATION = ('query', 'cadence_minutes', 'max_records', 'source_policy_id')


def iso(value: Any) -> Any:
    """Return the ISO text of a stored time, None, `DAMAGED`, or the stored text of a time that Python cannot hold."""
    return value if value is None or value is DAMAGED or isinstance(value, str) else value.isoformat()


def observation_document(row: dict, permitted: bool) -> dict:
    """Return one capture; the body needs a retained copy and the caller's current permission."""
    available = row['body'] is not None and permitted
    return {'observation_id': str(row['id']), 'capture_id': row['capture_id'], 'native_id': row['native_id'], 'source_reference': row['source_reference'],
            **{k: iso(row[k]) for k in ('captured_at', 'published_at', 'metric_measured_at', 'imported_at', 'retain_until')},
            'policy_context_id': row['policy_context_id'], 'body': row['body'] if available else None,
            'state': 'available' if available else row['purged_reason'] or 'permission_denied',
            'missing_fields': row['missing_fields'], 'metric_definitions': dict(METRICS), 'acquisition': row['acquisition']}


def window_document(row: dict, observations: list[dict], permissions: dict[str, bool], purpose: str) -> dict:
    """Return one window with its receipt projections (`None` = unrecorded) and its current permissions."""
    return {'current_permissions': permissions, 'support_permitted': permissions[purpose] and permissions['retain'], 'window_id': str(row['id']), 'topic_key': row['topic_key'], 'topic_revision_id': str(row['revision_id']), 'configuration': row['configuration'],
            'window_start': iso(row['window_start']), 'window_end': iso(row['window_end']),
            'coverage': row['coverage'], 'acquisition': row['acquisition'], 'collected_by': row['collected_by'], 'imported_at': iso(row['imported_at']), 'observations': observations,
            **receipt_projection(row['acquisition'])}


def window_readable(window: dict) -> bool:
    """Return whether every stored value of a window document that an assessment reads has its written type."""
    configuration, coverage, acquisition = window['configuration'], window['coverage'], window['acquisition']
    if not all(isinstance(value, dict) and bounded(value) for value in (configuration, coverage, acquisition)):
        return False
    if not set(_CONFIGURATION) <= set(configuration) or not isinstance(coverage.get('collection_status'), str):
        return False
    if DAMAGED in (window['window_start'], window['window_end'], window['imported_at']):
        return False
    if any(DAMAGED in (row['captured_at'], row['published_at'], row['imported_at']) for row in window['observations']):
        return False
    return all(row['body'] is None or body_readable(row['body']) for row in window['observations'])


def recorded_window(window: dict) -> dict:
    """Return the window without the top-level coverage and acquisition values that cannot be read.

    An assessment takes such a value as unrecorded (S19), so one damaged number of a receipt makes
    a live page `incomplete` and does not stop the assessment. A whole document that cannot be
    read stays in place, and `window_readable` is then false.
    """
    return {**window, **{name: {key: value for key, value in window[name].items() if value is not DAMAGED}
                         for name in ('coverage', 'acquisition') if isinstance(window[name], dict)}}


def body_readable(body: Any) -> bool:
    """Return whether a stored capture body has a readable text."""
    return isinstance(body, dict) and bounded(body) and isinstance(body.get('text'), str)
