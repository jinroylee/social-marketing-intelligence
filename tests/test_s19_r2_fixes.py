"""S19 round-2 correction: stored JSON integers beyond the interpreter's digit limit (real PostgreSQL)."""

import pytest

from smi_monitoring.recent import live_page_sample
from live_x_support import DETECTION_END, posts_in, save_live_window
from test_recent_monitoring import OPERATOR, READER, no_external_io as recent_no_external_io
from test_s19_live_windows import live_store

no_external_io = recent_no_external_io


def tamper_sql(recent, window_id, expression):
    """Set `acquisition.elapsed_seconds` from an SQL expression (Python cannot serialize such integers)."""
    with recent.db.connect() as connection:
        connection.execute("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition, '{elapsed_seconds}', (" + expression + ")::text::jsonb) WHERE id=%s",
                           (window_id,))


def saved(stack, tmp_path, expression):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    tamper_sql(recent, window_id, expression)
    return recent, window_id


@pytest.mark.parametrize('expression', ["repeat('9',5000)", "('-'||repeat('9',5000))", "repeat('9',4301)", "('1'||repeat('0',100000))"])
def test_r2_c1_integer_beyond_the_digit_limit_reads_as_unrecorded(stack, tmp_path, expression):
    recent, window_id = saved(stack, tmp_path, expression)
    window = recent.read_window(window_id, READER)
    assert window['retrieval_bound_seconds'] is None
    assert window['metrics_retrieved_at'] is not None
    assert window['collection_saturated'] is False
    assert live_page_sample(window) == 'incomplete'
    with recent.db.connect() as connection:
        in_transaction = recent.read_window_in_transaction(connection, window_id, READER)
        assert in_transaction['retrieval_bound_seconds'] is None and live_page_sample(in_transaction) == 'incomplete'
        # The caller's connection keeps its installed JSON decoding after the read.
        assert connection.execute("SELECT '{\"n\": 12}'::jsonb AS j").fetchone()['j'] == {'n': 12}
        with pytest.raises(ValueError):
            connection.execute("SELECT ('{\"n\": ' || repeat('9',5000) || '}')::jsonb AS j").fetchone()


@pytest.mark.parametrize('expression, expected', [("repeat('9',4300)", None), ("'20'", 20), ("'0'", 0), ("'-1'", None), ("'21'", None)])
def test_r2_c1_integers_within_the_digit_limit_read_exactly_as_before(stack, tmp_path, expression, expected):
    recent, window_id = saved(stack, tmp_path, expression)
    window = recent.read_window(window_id, READER)
    assert window['retrieval_bound_seconds'] == expected
    assert type(window['acquisition']['elapsed_seconds']) is int
    if expression == "repeat('9',4300)":
        assert window['acquisition']['elapsed_seconds'] == int('9' * 4300)
    assert live_page_sample(window) == ('complete_sample' if expected is not None else 'incomplete')


def test_r2_c1_huge_integer_window_still_assesses_without_exception(stack, tmp_path):
    from test_s19_live_volume import LIVE, alerts
    recent, window_id = saved(stack, tmp_path, "repeat('9',5000)")
    baseline = save_live_window(recent, OPERATOR, '2026-10-28T08:00:00+00:00', posts_in('2026-10-28T08:00:00+00:00', 2, first=50))
    result = alerts(recent, LIVE).detect(window_id, baseline, OPERATOR, request_id='huge')
    assert (result['outcome'], result['limitations']) == ('not_assessable', ['collection_incomplete'])
