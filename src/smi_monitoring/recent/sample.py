"""Read-time projections of a stored live X receipt and the shared live-page sample rule.

Both functions read only the stored window `coverage` and `acquisition` JSON. They
never write, never raise for legacy or malformed values, and never substitute an
import or source time for a missing receipt value (`None` means unrecorded).
"""

import math

from smi_ingestion.evidence import EvidenceError

from .route import instant

LIVE_ROUTE = 'x-recent-search'
LIVE_VERSION = 'x-recent-search-v1'
MAX_RETRIEVAL_SECONDS = 20
SAMPLE_CLASSES = ('complete_sample', 'saturated_sample', 'incomplete', 'not_live')


def receipt_projection(acquisition):
    """Return `collection_saturated`, `metrics_retrieved_at` and `retrieval_bound_seconds`.

    For a live window: the stored boolean `pagination_remaining`; the stored
    timezone-aware `retrieved_at` normalized to UTC ISO-8601; and the stored finite
    `elapsed_seconds` from 0 to 20 inclusive. Any other value (including an
    integer too large for a float or a time outside the UTC date range), and every
    offline window, gives `None`; the function never raises.
    `metrics_retrieved_at` is an upper bound on the provider's capture and
    metric-measurement times only; `retrieval_bound_seconds` is the duration of
    the one request and is not a lower bound on either time.
    """
    unrecorded = {'collection_saturated': None, 'metrics_retrieved_at': None, 'retrieval_bound_seconds': None}
    if not isinstance(acquisition, dict) or acquisition.get('route') != LIVE_ROUTE:
        return unrecorded
    saturated = acquisition.get('pagination_remaining')
    retrieved = acquisition.get('retrieved_at')
    try:
        retrieved = instant(retrieved).isoformat() if isinstance(retrieved, str) else None
    except (EvidenceError, OverflowError):
        # A timezone-aware value outside the UTC date range is unrecorded, not an error.
        retrieved = None
    bound = acquisition.get('elapsed_seconds')
    try:
        bounded = (type(bound) in (int, float) and math.isfinite(bound) and 0 <= bound <= MAX_RETRIEVAL_SECONDS)
    except OverflowError:
        # An integer too large for a float is out of range, so it is unrecorded.
        bounded = False
    return {'collection_saturated': saturated if type(saturated) is bool else None,
            'metrics_retrieved_at': retrieved, 'retrieval_bound_seconds': bound if bounded else None}


def _zero(value):
    return type(value) is int and value == 0


def live_page_sample(window):
    """Classify a read window as `complete_sample`, `saturated_sample`, `incomplete` or `not_live`.

    This is the one live-page eligibility rule for every live-page method version.
    The class comes only from stored `coverage` and `acquisition`; withdrawal,
    expiry or a permission change after save does not change it. A live page is a
    sample only when its receipt is fully recorded and no returned record was
    withheld, unassessable, withdrawn before save or cut by the record limit.
    Only `pagination_remaining: true` makes it `saturated_sample`.
    """
    acquisition, coverage = window.get('acquisition'), window.get('coverage')
    if not isinstance(acquisition, dict) or acquisition.get('route') != LIVE_ROUTE:
        return 'not_live'
    projection = receipt_projection(acquisition)
    complete = (isinstance(coverage, dict)
        and acquisition.get('version') == LIVE_VERSION and acquisition.get('synthetic') is False
        and acquisition.get('declared_coverage') == 'partial' and coverage.get('collection_status') == 'partial'
        and all(value is not None for value in projection.values())
        and _zero(coverage.get('withdrawn_records')) and _zero(coverage.get('unassessable_records'))
        and coverage.get('record_limit_reached') is False
        and type(acquisition.get('returned_records')) is int and type(coverage.get('scanned_records')) is int
        and acquisition['returned_records'] == coverage['scanned_records'])
    if not complete:
        return 'incomplete'
    return 'saturated_sample' if projection['collection_saturated'] else 'complete_sample'
