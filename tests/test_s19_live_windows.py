"""S19 window projections, the shared live-page sample rule and the live-shaped builder.

Real PostgreSQL, simulated HTTPS only. No live provider call.
"""

import io
import json
from datetime import datetime, timedelta
from urllib.request import OpenerDirector

import pytest
from psycopg.types.json import Jsonb

from smi_costs import CostScope, UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.polling import RecentPolling
from smi_monitoring.recent import live_page_sample
from support.clock import BASE, Clock
from live_x_support import (BASELINE_END, CLOCK, DETECTION_END, NEXT_TOKEN, SYNTHETIC_CONFIG, live_reply, posts_in,
                            save_live_window, x_post)
from test_recent_monitoring import OPERATOR, READER, RECORD, SETTINGS, configured, fixture_route, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
WORKER = ActorContext('local', 'x-worker', 'automation')
PROJECTIONS = ('collection_saturated', 'metrics_retrieved_at', 'retrieval_bound_seconds')


def live_store(stack, tmp_path, **settings):
    """Standard topic with the contract clock; optional settings make revision 2."""
    recent = configured(stack, tmp_path)
    if settings:
        recent.configure('cushion', {**SETTINGS, **settings}, OPERATOR, expected_version=1, request_id='s19-settings')
    recent.clock = Clock(CLOCK)
    return recent


def tamper(recent, window_id, change):
    """Rewrite one stored acquisition document (test-only SQL)."""
    with recent.db.connect() as connection:
        row = connection.execute('SELECT acquisition FROM monitoring_windows WHERE id=%s', (window_id,)).fetchone()
        acquisition = dict(row['acquisition'])
        change(acquisition)
        connection.execute('UPDATE monitoring_windows SET acquisition=%s WHERE id=%s', (Jsonb(acquisition), window_id))


def classify(recent, window_id):
    return live_page_sample(recent.read_window(window_id, READER))


def cost_period():
    start = min(CLOCK, BASE) - timedelta(days=30)
    end = max(CLOCK, BASE) + timedelta(days=365)
    return start.isoformat(), end.isoformat()


def polling(recent):
    """Install shared accounting and the gated live poller with simulated authority."""
    costs = UsageAccounting(recent.db)
    costs.migrate()
    start, end = cost_period()
    costs.configure_scope(CostScope('recent-x', 'x', 'recent-search', 'metered', 'USD', start, end,
        unit='declared-post-bound', unit_rate='0.005', rate_version='test-only', measurement_basis='provider_reported'), OPERATOR)
    costs.configure_route('x-recent-search', 'recent-x', OPERATOR, max_units=10)
    costs.configure_ceiling('recent-x', OPERATOR, amount='10', currency='USD', period_start=start, period_end=end)
    poller = RecentPolling(recent, config=SYNTHETIC_CONFIG, workers=frozenset({WORKER.actor_id}))
    poller.migrate()
    return poller


def simulate(monkeypatch, replies):
    """Serve each HTTPS request from the next simulated reply; return the sent requests."""
    sent = []

    def send(opener, request, data=None, timeout=None):
        sent.append(request)
        status, body, headers = replies.pop(0)
        response = io.BytesIO(body)
        response.status, response.headers = status, headers
        return response
    monkeypatch.setattr(OpenerDirector, 'open', send)
    return sent


def poll_live(poller, monkeypatch, window_end, reply, request_id, *, topic_key='cushion', expected_topic_version=1):
    """Activate one interval, run it through the real `run_due`, then deactivate.

    The trusted clock moves 3 seconds first: the installed shared source cooldown
    spaces dispatches at least 2 seconds apart.
    """
    poller.recent.clock.advance(seconds=3)
    poller.activate(topic_key, OPERATOR, expected_topic_version=expected_topic_version, first_window_end=window_end, request_id=request_id)
    sent = simulate(monkeypatch, [reply])
    result = poller.run_due(WORKER)
    poller.deactivate(topic_key, OPERATOR)
    assert result['status'] == 'collected', result
    return result['window_id'], sent


def table_text(recent, tables):
    with recent.db.connect() as connection:
        return {table: [row['t'] for row in connection.execute(f'SELECT t::text AS t FROM {table} t ORDER BY 1').fetchall()]
                for table in tables}


# --- AC1 / AC2 / AC3 projections -------------------------------------------------

def test_r46_r47_live_window_projects_stored_receipt_without_capture_time(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    unsaturated = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2))
    window = recent.read_window(unsaturated, READER)
    assert window['collection_saturated'] is False
    assert window['metrics_retrieved_at'] == '2026-10-28T10:01:00+00:00'
    assert window['retrieval_bound_seconds'] == 0.25
    assert window['acquisition']['retrieved_at'] == '2026-10-28T10:01:00+00:00'
    assert all(o['captured_at'] is None and o['metric_measured_at'] is None for o in window['observations'])
    assert window['coverage']['collection_status'] == 'partial'
    saturated = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 3, first=20), pagination_remaining=True)
    window = recent.read_window(saturated, READER)
    assert window['collection_saturated'] is True
    assert NEXT_TOKEN not in json.dumps(window)
    assert NEXT_TOKEN not in json.dumps(recent.timeline('cushion', READER))


def test_r48_offline_windows_report_all_three_projections_unrecorded(stack, tmp_path):
    recent = configured(stack, tmp_path)
    for coverage, end in (('complete', '2026-10-28T12:00:00Z'), ('partial', '2026-10-28T10:00:00Z')):
        published = datetime.fromisoformat(end.replace('Z', '+00:00')) - timedelta(minutes=30)
        recent.route = fixture_route(tmp_path, [{**RECORD, 'published_at': published.isoformat(),
                                                 'captured_at': (published + timedelta(minutes=5)).isoformat(),
                                                 'metric_measured_at': None}], coverage)
        window = recent.read_window(recent.poll('cushion', end, OPERATOR)['window_id'], READER)
        assert {k: window[k] for k in PROJECTIONS} == dict.fromkeys(PROJECTIONS)
        assert live_page_sample(window) == 'not_live'


def test_r41_window_reads_gain_only_the_three_projection_keys(stack, tmp_path):
    recent = configured(stack, tmp_path)
    window_id = recent.poll('cushion', '2026-10-28T12:00:00Z', OPERATOR)['window_id']
    window = recent.read_window(window_id, READER)
    installed = {'current_permissions', 'support_permitted', 'window_id', 'topic_key', 'topic_revision_id', 'configuration',
                 'window_start', 'window_end', 'coverage', 'acquisition', 'collected_by', 'imported_at', 'observations'}
    assert set(window) == installed | set(PROJECTIONS)
    with recent.db.connect() as connection:
        assert recent.read_window_in_transaction(connection, window_id, READER, purpose='process').keys() == window.keys()


@pytest.mark.parametrize('value', [1e30, -1, -0.5, 20.5, 20.000001, True, False, '0.25', None, [0.25], {'s': 1}])
def test_r16_r17_r78_out_of_range_or_wrong_type_bounds_are_unrecorded(stack, tmp_path, value):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    tamper(recent, window_id, lambda a: a.__setitem__('elapsed_seconds', value))
    assert recent.read_window(window_id, READER)['retrieval_bound_seconds'] is None
    assert classify(recent, window_id) == 'incomplete'


@pytest.mark.parametrize('value', [0.0, 0, 20, 20.0, 0.25, 19.999])
def test_r78_bounds_from_zero_to_twenty_inclusive_are_kept(stack, tmp_path, value):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    tamper(recent, window_id, lambda a: a.__setitem__('elapsed_seconds', value))
    bound = recent.read_window(window_id, READER)['retrieval_bound_seconds']
    assert bound is not None and bound == value and type(bound) is not bool
    assert classify(recent, window_id) == 'complete_sample'


def test_r78_builder_elapsed_boundaries_come_from_the_real_route(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    for elapsed, end in ((0.0, BASELINE_END), (20, DETECTION_END)):
        window_id = save_live_window(recent, OPERATOR, end, posts_in(end, 1), elapsed_seconds=elapsed)
        assert recent.read_window(window_id, READER)['retrieval_bound_seconds'] == elapsed
        assert classify(recent, window_id) == 'complete_sample'


@pytest.mark.parametrize('stored, expected', [
    ('2026-10-28T10:01:00Z', '2026-10-28T10:01:00+00:00'),
    ('2026-10-28T19:01:00+09:00', '2026-10-28T10:01:00+00:00'),
    ('2026-10-28T10:01:00.250000+00:00', '2026-10-28T10:01:00.250000+00:00'),
    ('2026-10-28T05:01:00-05:00', '2026-10-28T10:01:00+00:00'),
    ('2026-10-28', None), ('2026-10-28T10:01:00', None), ('yesterday', None), ('', None),
    (17, None), (17.5, None), (True, None), (None, None), (['2026-10-28T10:01:00Z'], None)])
def test_r22_r79_receipt_time_is_normalized_or_unrecorded(stack, tmp_path, stored, expected):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    tamper(recent, window_id, lambda a: a.__setitem__('retrieved_at', stored))
    window = recent.read_window(window_id, READER)
    assert window['metrics_retrieved_at'] == expected
    assert classify(recent, window_id) == ('complete_sample' if expected else 'incomplete')


@pytest.mark.parametrize('stored', ['true', 'false', 1, 0, None, [], {'next': True}])
def test_r21_r79_non_boolean_pagination_is_unrecorded_and_incomplete(stack, tmp_path, stored):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    tamper(recent, window_id, lambda a: a.__setitem__('pagination_remaining', stored))
    assert recent.read_window(window_id, READER)['collection_saturated'] is None
    assert classify(recent, window_id) == 'incomplete'


def test_r20_legacy_live_window_without_receipt_is_never_assigned_a_time(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    before = recent.read_window(window_id, READER)
    tamper(recent, window_id, lambda a: a.pop('retrieved_at'))
    window = recent.read_window(window_id, READER)
    assert window['metrics_retrieved_at'] is None
    assert window['imported_at'] == before['imported_at']
    assert 'retrieved_at' not in window['acquisition']
    assert classify(recent, window_id) == 'incomplete'
    tamper(recent, window_id, lambda a: (a.pop('elapsed_seconds'), a.pop('pagination_remaining')))
    window = recent.read_window(window_id, READER)
    assert {k: window[k] for k in PROJECTIONS} == dict.fromkeys(PROJECTIONS)


def test_projection_route_must_be_the_live_route(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    tamper(recent, window_id, lambda a: a.__setitem__('route', 'offline-x-json'))
    window = recent.read_window(window_id, READER)
    assert {k: window[k] for k in PROJECTIONS} == dict.fromkeys(PROJECTIONS)
    assert live_page_sample(window) == 'not_live'


def test_r3_r45_reads_write_nothing_and_schema_is_unchanged(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 3), pagination_remaining=True)
    tables = ('monitoring_windows', 'recent_x_observations', 'monitoring_window_members', 'monitoring_topics', 'monitoring_topic_revisions')
    with recent.db.connect() as connection:
        columns = connection.execute("SELECT table_name, column_name, data_type FROM information_schema.columns WHERE table_schema=current_schema() ORDER BY 1, 2").fetchall()
    before = table_text(recent, tables)
    window = recent.read_window(window_id, READER)
    recent.timeline('cushion', READER)
    recent.read_topic('cushion', READER)
    live_page_sample(window)
    assert table_text(recent, tables) == before
    recent.migrate()
    with recent.db.connect() as connection:
        assert connection.execute("SELECT table_name, column_name, data_type FROM information_schema.columns WHERE table_schema=current_schema() ORDER BY 1, 2").fetchall() == columns
        stored = connection.execute('SELECT coverage, acquisition FROM monitoring_windows WHERE id=%s', (window_id,)).fetchone()
    assert stored['coverage'] == window['coverage'] and stored['acquisition'] == window['acquisition']
    assert not set(PROJECTIONS) & (set(stored['coverage']) | set(stored['acquisition']))


# --- AC4 sample rule -----------------------------------------------------------

def test_r23_empty_unsaturated_page_is_a_complete_sample(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, [])
    window = recent.read_window(window_id, READER)
    assert window['coverage']['selected_records'] == 0 and window['observations'] == []
    assert all(window[k] is not None for k in PROJECTIONS)
    assert live_page_sample(window) == 'complete_sample'


def test_r4_records_outside_the_window_are_not_members_and_keep_the_class(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    records = [x_post(i, '2026-10-28T07:30:00Z', f'cushion early {i}') for i in range(1, 5)]
    records += [x_post(i, '2026-10-28T09:30:00Z', f'cushion inside {i}') for i in range(5, 11)]
    window = recent.read_window(save_live_window(recent, OPERATOR, DETECTION_END, records), READER)
    assert window['coverage']['scanned_records'] == 10
    assert window['coverage']['selected_records'] == 6
    assert window['coverage']['record_limit_reached'] is False
    assert live_page_sample(window) == 'complete_sample'


def test_r67_records_without_the_literal_query_are_not_members_and_keep_the_class(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    records = [x_post(1, '2026-10-28T09:30:00Z', 'cushion one'), x_post(2, '2026-10-28T09:31:00Z', 'CUSHION two'),
               x_post(3, '2026-10-28T09:32:00Z', 'cush ion compact')]
    window = recent.read_window(save_live_window(recent, OPERATOR, DETECTION_END, records), READER)
    assert (window['coverage']['scanned_records'], window['coverage']['selected_records'], window['coverage']['unassessable_records']) == (3, 2, 0)
    assert {o['native_id'] for o in window['observations']} == {'1', '2'}
    assert live_page_sample(window) == 'complete_sample'


def test_r77_publication_window_is_half_open(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    records = [x_post(1, '2026-10-28T08:00:00Z', 'cushion at start'), x_post(2, '2026-10-28T10:00:00Z', 'cushion at end')]
    window = recent.read_window(save_live_window(recent, OPERATOR, DETECTION_END, records), READER)
    assert (window['coverage']['scanned_records'], window['coverage']['selected_records']) == (2, 1)
    assert [o['native_id'] for o in window['observations']] == ['1']
    assert live_page_sample(window) == 'complete_sample'


def test_r3_r76_record_limit_needs_strictly_more_members_than_the_cap(stack, tmp_path):
    recent = live_store(stack, tmp_path, max_records=5)
    ends = ['2026-10-28T06:00:00+00:00', BASELINE_END, DETECTION_END, '2026-10-28T04:00:00+00:00']
    cases = [(5, False, False, 'complete_sample'), (6, False, True, 'incomplete'),
             (5, True, False, 'saturated_sample'), (10, False, True, 'incomplete')]
    for end, (count, saturated, limited, expected) in zip(ends, cases):
        window = recent.read_window(save_live_window(recent, OPERATOR, end, posts_in(end, count), pagination_remaining=saturated), READER)
        assert window['coverage']['record_limit_reached'] is limited
        assert window['coverage']['selected_records'] == min(count, 5)
        assert live_page_sample(window) == expected


def test_r49_withdrawal_before_save_is_counted_and_incomplete(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    recent.withdraw('2', OPERATOR)
    window = recent.read_window(save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 3)), READER)
    assert window['coverage']['withdrawn_records'] == 1
    assert live_page_sample(window) == 'incomplete'


def test_r89_r82_withdrawal_after_save_keeps_the_stored_class(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    complete = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 3))
    saturated = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 3, first=10), pagination_remaining=True)
    recent.withdraw('2', OPERATOR)
    recent.withdraw('11', OPERATOR)
    for window_id, expected in ((complete, 'complete_sample'), (saturated, 'saturated_sample')):
        window = recent.read_window(window_id, READER)
        assert window['coverage']['withdrawn_records'] == 0
        assert any(o['body'] is None for o in window['observations'])
        assert live_page_sample(window) == expected


def test_r50_unassessable_records_make_the_page_incomplete(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    for end, record in ((BASELINE_END, x_post(1, None, 'cushion no time')), (DETECTION_END, x_post(2, '2026-10-28T09:30:00Z', None))):
        record = {k: v for k, v in record.items() if v is not None}
        window = recent.read_window(save_live_window(recent, OPERATOR, end, [record] + posts_in(end, 1, first=50 + len(end))), READER)
        assert window['coverage']['unassessable_records'] == 1
        assert live_page_sample(window) == 'incomplete'


def test_r51_withheld_records_make_the_page_incomplete(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    records = [x_post(1, '2026-10-28T09:30:00Z', 'cushion shown'), x_post(2, '2026-10-28T09:31:00Z', 'cushion withheld', withheld={'copyright': True})]
    window = recent.read_window(save_live_window(recent, OPERATOR, DETECTION_END, records), READER)
    assert window['acquisition']['returned_records'] == 2 and window['coverage']['scanned_records'] == 1
    assert live_page_sample(window) == 'incomplete'


def test_r75_saturated_page_with_a_withheld_record_is_incomplete(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    records = posts_in(DETECTION_END, 9) + [x_post(99, '2026-10-28T09:31:00Z', 'cushion withheld', withheld={'country_codes': ['KR']})]
    window = recent.read_window(save_live_window(recent, OPERATOR, DETECTION_END, records, pagination_remaining=True), READER)
    assert window['collection_saturated'] is True
    assert live_page_sample(window) == 'incomplete'


@pytest.mark.parametrize('field, value', [
    ('version', 'x-recent-search-v2'), ('synthetic', True), ('synthetic', None), ('declared_coverage', 'complete'),
    ('returned_records', 99), ('returned_records', None)])
def test_ac4_each_acquisition_condition_is_required(stack, tmp_path, field, value):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    assert classify(recent, window_id) == 'complete_sample'
    tamper(recent, window_id, lambda a: a.__setitem__(field, value))
    assert classify(recent, window_id) == 'incomplete'


@pytest.mark.parametrize('field, value', [
    ('collection_status', 'complete'), ('collection_status', 'missing'), ('withdrawn_records', 1), ('withdrawn_records', False),
    ('unassessable_records', 2), ('record_limit_reached', True), ('record_limit_reached', 0), ('scanned_records', 3)])
def test_ac4_each_coverage_condition_is_required(stack, tmp_path, field, value):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    with recent.db.connect() as connection:
        coverage = dict(connection.execute('SELECT coverage FROM monitoring_windows WHERE id=%s', (window_id,)).fetchone()['coverage'])
        coverage[field] = value
        connection.execute('UPDATE monitoring_windows SET coverage=%s WHERE id=%s', (Jsonb(coverage), window_id))
    assert classify(recent, window_id) == 'incomplete'


def test_ac4_class_ignores_read_time_permission_changes(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2), pagination_remaining=True)
    recent.set_policy({'context_id': 'offline-x', 'can_process': False, 'can_display': False, 'can_retain': True,
                       'expires_at': None, 'revoked': False}, OPERATOR, expected_version=1)
    window = recent.read_window(window_id, READER)
    assert window['support_permitted'] is False
    assert live_page_sample(window) == 'saturated_sample'


# --- AC10 builder and AC11 one page -----------------------------------------------------

def test_r8_builder_rejects_more_than_one_page_of_records(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    with pytest.raises(EvidenceError) as error:
        save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 11))
    assert str(error.value) == 'live_x_response_record_limit'
    assert recent.read_topic('cushion', READER)['windows'] == []


def test_r80_null_next_token_is_not_saturation(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    reply = live_reply(posts_in(DETECTION_END, 2), meta={'next_token': None})
    window = recent.read_window(save_live_window(recent, OPERATOR, DETECTION_END, reply=reply), READER)
    assert window['acquisition']['pagination_remaining'] is False
    assert window['collection_saturated'] is False
    assert live_page_sample(window) == 'complete_sample'


def test_r61_builder_receipt_matches_run_due_except_operation_id(stack, tmp_path, monkeypatch):
    recent = live_store(stack, tmp_path)
    recent.configure('cushion-twin', SETTINGS, OPERATOR, expected_version=0, request_id='twin')
    poller = polling(recent)
    with recent.db.connect() as connection:
        cost_rows = connection.execute('SELECT count(*) AS n FROM cost_operations').fetchone()['n']
    for saturated in (False, True):
        end = DETECTION_END if saturated else BASELINE_END
        reply = live_reply(posts_in(end, 3), pagination_remaining=saturated, headers={'x-rate-limit-remaining': '100'})
        built = recent.read_window(save_live_window(recent, OPERATOR, end, reply=reply, topic_key='cushion-twin'), READER)
        with recent.db.connect() as connection:
            assert connection.execute('SELECT count(*) AS n FROM cost_operations').fetchone()['n'] == cost_rows
        polled_id, sent = poll_live(poller, monkeypatch, end, reply, f'parity-{saturated}')
        with recent.db.connect() as connection:
            cost_rows = connection.execute('SELECT count(*) AS n FROM cost_operations').fetchone()['n']
        polled = recent.read_window(polled_id, READER)
        assert len(sent) == 1
        assert 'operation_id' not in built['acquisition'] and 'operation_id' in polled['acquisition']
        assert set(built['acquisition']) == set(polled['acquisition']) - {'operation_id'}
        for key in ('declared_coverage', 'synthetic', 'sampling', 'version', 'route', 'pagination_remaining', 'returned_records', 'bounds'):
            assert built['acquisition'][key] == polled['acquisition'][key]
        assert built['coverage'] == polled['coverage']
        assert live_page_sample(built) == live_page_sample(polled) == ('saturated_sample' if saturated else 'complete_sample')
        assert all(o['captured_at'] is None for o in built['observations'])


def test_r47_r62_saturated_poll_sends_one_request_and_never_keeps_the_token(stack, tmp_path, monkeypatch):
    recent = live_store(stack, tmp_path)
    poller = polling(recent)
    token = 'opaque-token-S19'
    window_id, sent = poll_live(poller, monkeypatch, DETECTION_END,
                                live_reply(posts_in(DETECTION_END, 3), pagination_remaining=True, next_token=token), 'token-1')
    assert len(sent) == 1
    assert 'next_token' not in sent[0].full_url and token not in sent[0].full_url
    window = recent.read_window(window_id, READER)
    assert window['collection_saturated'] is True
    tables = ('monitoring_windows', 'monitoring_poll_occurrences', 'recent_x_observations')
    assert token not in json.dumps(table_text(recent, tables))
    outputs = [window, recent.timeline('cushion', READER), poller.read('cushion', READER)]
    assert token not in json.dumps(outputs, default=str)
