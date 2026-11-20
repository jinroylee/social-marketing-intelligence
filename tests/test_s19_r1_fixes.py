"""S19 round-1 corrections: regression and proof tests (real PostgreSQL, simulated I/O only)."""

import pytest

from smi_monitoring.recent import live_page_sample
from smi_monitoring.recent.sample import receipt_projection
from live_x_support import DETECTION_END, posts_in, save_live_window
from test_recent_monitoring import OPERATOR, READER, no_external_io as recent_no_external_io
from test_s19_live_windows import live_store, tamper

no_external_io = recent_no_external_io
OUT_OF_RANGE = [('elapsed_seconds', 10**400), ('elapsed_seconds', -10**400),
                ('retrieved_at', '9999-12-31T23:59:59-05:00'), ('retrieved_at', '0001-01-01T00:00:00+05:00')]
AFFECTED = {'elapsed_seconds': 'retrieval_bound_seconds', 'retrieved_at': 'metrics_retrieved_at'}
LIVE_ACQUISITION = {'route': 'x-recent-search', 'pagination_remaining': False,
                    'retrieved_at': '2026-10-28T10:01:00+00:00', 'elapsed_seconds': 0.25}


# --- S19-R1-C1: out-of-range stored receipt values are unrecorded, never an exception ---------

@pytest.mark.parametrize('field, value', OUT_OF_RANGE)
def test_r1_c1_out_of_range_receipt_values_read_as_unrecorded(stack, tmp_path, field, value):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    tamper(recent, window_id, lambda a: a.__setitem__(field, value))
    window = recent.read_window(window_id, READER)
    assert window[AFFECTED[field]] is None
    assert live_page_sample(window) == 'incomplete'
    with recent.db.connect() as connection:
        assert recent.read_window_in_transaction(connection, window_id, READER)[AFFECTED[field]] is None
    other = 'retrieval_bound_seconds' if field == 'retrieved_at' else 'metrics_retrieved_at'
    assert window[other] is not None and window['collection_saturated'] is False


@pytest.mark.parametrize('field, value', OUT_OF_RANGE)
def test_r1_c1_receipt_projection_is_total_for_out_of_range_values(field, value):
    projection = receipt_projection({**LIVE_ACQUISITION, field: value})
    assert projection[AFFECTED[field]] is None
    expected = receipt_projection(LIVE_ACQUISITION)
    assert {k: v for k, v in projection.items() if k != AFFECTED[field]} == {k: v for k, v in expected.items() if k != AFFECTED[field]}


@pytest.mark.parametrize('field, value, expected', [
    ('elapsed_seconds', 20, 20), ('elapsed_seconds', 0, 0), ('elapsed_seconds', 10**20, None),
    ('retrieved_at', '9999-12-31T23:59:59+00:00', '9999-12-31T23:59:59+00:00'),
    ('retrieved_at', '0001-01-01T00:00:00+00:00', '0001-01-01T00:00:00+00:00'),
    ('retrieved_at', '9999-12-31T18:59:59-05:00', '9999-12-31T23:59:59+00:00')])
def test_r1_c1_in_range_values_keep_their_previous_projection(field, value, expected):
    assert receipt_projection({**LIVE_ACQUISITION, field: value})[AFFECTED[field]] == expected
