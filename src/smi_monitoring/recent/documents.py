"""The public documents of one stored capture and one stored window; pure projections of a loaded row.

A row that a marked cursor loaded can hold `DAMAGED` in place of a value. The document then
holds the same marker, and the reader shows that field as unreadable. A row of a text cursor
holds text in that place, for the older reads that the English pages show.
"""

import re
from collections.abc import Callable
from typing import Any

from smi_ingestion.stored_json import DAMAGED, bounded

from .route import METRICS
from .rules import policy_readable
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


# The capture times of a document; the recent owner writes `imported_at` and `retain_until` for each capture.
_CAPTURE_TIMES = ('captured_at', 'published_at', 'metric_measured_at', 'imported_at', 'retain_until')
_NATIVE_ID = re.compile(r'[0-9]{1,24}')
_MAX_METRIC = 10**15


def capture_readable(capture: dict) -> bool:
    """Return whether each stored value of one capture document has the form that this owner writes (S22).

    `capture` is a document of `observation_document` from a marked cursor. `native_id` has 1 to
    24 digits and `source_reference` is the X status address of that ID. `body` is null (a purge
    or a denied purpose) or an object with a string `text` and an object `metrics` of the four
    installed names, each an integer from 0 to 10^15. `acquisition` is an object with a string
    `route` and a boolean `synthetic`; another value inside it does not count. `missing_fields`
    is a list of strings. Each time is null or a time that Python can hold, and `imported_at`
    and `retain_until` are not null.
    """
    native_id, body, acquisition, missing = capture['native_id'], capture['body'], capture['acquisition'], capture['missing_fields']
    if not (isinstance(native_id, str) and _NATIVE_ID.fullmatch(native_id) and capture['source_reference'] == 'https://x.com/i/status/' + native_id):
        return False
    if body is not None:
        metrics = body.get('metrics') if isinstance(body, dict) else None
        if not (body_readable(body) and isinstance(metrics, dict) and set(metrics) <= set(METRICS)
                and all(type(value) is int and 0 <= value <= _MAX_METRIC for value in metrics.values())):
            return False
    if not (isinstance(acquisition, dict) and isinstance(acquisition.get('route'), str) and type(acquisition.get('synthetic')) is bool):
        return False
    if not (isinstance(missing, list) and all(isinstance(name, str) for name in missing)):
        return False
    times = [capture[name] for name in _CAPTURE_TIMES]
    return all(time is None or isinstance(time, str) for time in times) and capture['imported_at'] is not None and capture['retain_until'] is not None


def window_damaged(window: dict, policy: Callable[[Any], dict | None]) -> bool:
    """Return whether a window is damaged (S22-D2): the one damage rule of the reads and commands that need its values.

    `window` is a `RecentSnapshot.window` document with every member, from a marked cursor. `policy`
    gives the stored policy row of a context ID (`RecentSnapshot.policy`). The window is damaged when
    `window_readable(recorded_window(window))` is false (a damaged topic configuration, window time,
    `coverage.collection_status`, whole `configuration`, `coverage` or `acquisition` document, member
    time or body), when the policy of the window or of one capture cannot be read, or when one capture
    is not `capture_readable`. A policy reference that is not text (for example `{}` or `[]` in place of
    `source_policy_id`) is a policy that cannot be read; the check reads it before it builds the set of
    references, so no stored value raises here (S22-R1 C2). A single damaged number inside `coverage` or
    `acquisition` of the window does not count (`recorded_window` drops it).
    """
    configuration = window['configuration']
    references = [configuration.get('source_policy_id') if isinstance(configuration, dict) else None,
                  *(capture['policy_context_id'] for capture in window['observations'])]
    if not all(reference is None or isinstance(reference, str) for reference in references):
        return True
    for context in set(references):
        row = policy(context)
        if row is None or not policy_readable(row['document'], row['context_id']):
            return True
    return not window_readable(recorded_window(window)) or not all(capture_readable(capture) for capture in window['observations'])
