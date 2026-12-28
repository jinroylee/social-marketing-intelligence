"""S19 live-page volume method, version pinning and v1 preservation (real PostgreSQL).

Simulated HTTPS only. W02 is accepted (S20): `ReviewApp` selects the live-page
version. The other owners in this file are trusted test construction.
"""

import ast
import json
from datetime import timedelta
from pathlib import Path

import pytest
from psycopg.types.json import Jsonb

from smi_ingestion.evidence import EvidenceError
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.recent import live_page_sample
from smi_monitoring.recent.route import instant
from live_x_support import BASELINE_END, CLOCK, DETECTION_END, live_reply, posts_in, save_live_window
from test_recent_monitoring import OPERATOR, READER, RECORD, fixture_route, no_external_io as recent_no_external_io
from test_s19_live_windows import live_store, poll_live, polling, table_text

no_external_io = recent_no_external_io
V1 = 'distinct-post-volume-v1'
LIVE = 'distinct-post-volume-live-page-v1'
THRESHOLD = VolumeThreshold(minimum_baseline_posts=2, minimum_increase_posts=3, minimum_ratio=2)
LIVE_UNCERTAINTY = 'Sample only: one recent-search page or a synthetic fixture; not independent statistical proof or complete market coverage.'
V1_METHOD = {'name': 'distinct_native_post_volume', 'version': 'distinct-post-volume-v1',
             'metric': 'Distinct native X posts published within the scoped window; repeated captures count once.',
             'configuration': {'minimum_baseline_posts': 2, 'minimum_increase_posts': 3, 'minimum_ratio': 2},
             'significance': 'configured_threshold_signal',
             'uncertainty': 'Synthetic fixture sample only; not independent statistical proof or complete market coverage.'}
FALLBACK = 'Retained X volume alert. Current support unavailable; no current quantitative claim.'


def alerts(recent, version=None, threshold=THRESHOLD):
    kwargs = {} if version is None else {'method_version': version}
    owner = QuantitativeAlerts(recent, threshold=threshold, clock=lambda: CLOCK, **kwargs)
    owner.migrate()
    return owner


class Slots:
    """Distinct comparable (baseline end, detection end) pairs inside the last seven days."""

    def __init__(self):
        self.k = 0

    def next(self):
        detection = instant(DETECTION_END) - timedelta(hours=4 * self.k)
        self.k += 1
        return (detection - timedelta(hours=2)).isoformat(), detection.isoformat()


def live_pair(recent, slots, b, d, *, b_saturated=False, d_saturated=False):
    """Save B and D live windows with b/d distinct matching posts; return their IDs."""
    b_end, d_end = slots.next()
    first = 1000 * slots.k
    baseline = save_live_window(recent, OPERATOR, b_end, posts_in(b_end, b, first=first), pagination_remaining=b_saturated)
    detection = save_live_window(recent, OPERATOR, d_end, posts_in(d_end, d, first=first + 100), pagination_remaining=d_saturated)
    return baseline, detection


def offline_window(recent, tmp_path, end, count, first, coverage='complete'):
    published = (instant(end) - timedelta(minutes=30))
    records = [{**RECORD, 'capture_id': f'offline-{i}', 'native_id': str(i), 'text': f'cushion offline {i}',
                'published_at': published.isoformat(), 'captured_at': (published + timedelta(minutes=5)).isoformat(),
                'metric_measured_at': None, 'metrics': {}} for i in range(first, first + count)]
    recent.route = fixture_route(tmp_path, records, coverage)
    return recent.poll('cushion', end, OPERATOR)['window_id']


@pytest.fixture
def live(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    return recent, Slots()


def assess(owner, detection, baseline, request_id):
    return owner.detect(detection, baseline, OPERATOR, request_id=request_id)


# --- AC5 / AC6 unsaturated and v1 preservation -----------------------------------------

def test_r1_v1_owner_keeps_live_windows_not_assessable(live):
    recent, slots = live
    baseline, detection = live_pair(recent, slots, 2, 5)
    result = assess(alerts(recent), detection, baseline, 'v1-live')
    assert result['outcome'] == 'not_assessable'
    assert result['limitations'] == ['collection_incomplete']
    assert result['method'] == V1_METHOD and result['comparison'] is None and result['alert_id'] is None


@pytest.mark.parametrize('b, d, outcome, comparison', [
    (2, 5, 'significant_change', {'baseline_posts': 2, 'detection_posts': 5, 'increase_posts': 3, 'ratio': 2.5}),
    (2, 3, 'no_change', {'baseline_posts': 2, 'detection_posts': 3, 'increase_posts': 1, 'ratio': 1.5}),
    (3, 6, 'significant_change', {'baseline_posts': 3, 'detection_posts': 6, 'increase_posts': 3, 'ratio': 2.0}),
    (4, 7, 'no_change', {'baseline_posts': 4, 'detection_posts': 7, 'increase_posts': 3, 'ratio': 1.75}),
    (2, 0, 'no_change', {'baseline_posts': 2, 'detection_posts': 0, 'increase_posts': -2, 'ratio': 0.0})])
def test_r6_r88_complete_live_pairs_use_the_installed_threshold_rule(live, b, d, outcome, comparison):
    recent, slots = live
    baseline, detection = live_pair(recent, slots, b, d)
    result = assess(alerts(recent, LIVE), detection, baseline, f'live-{b}-{d}')
    assert (result['outcome'], result['limitations']) == (outcome, [])
    assert result['comparison'] == {**comparison, 'detection_count_bound': 'exact'}
    assert bool(result['alert_id']) is (outcome == 'significant_change')
    assert result['method']['version'] == LIVE and result['method']['uncertainty'] == LIVE_UNCERTAINTY


def test_r88_empty_complete_baseline_is_below_minimum(live):
    recent, slots = live
    baseline, detection = live_pair(recent, slots, 0, 5)
    result = assess(alerts(recent, LIVE), detection, baseline, 'empty-baseline')
    assert (result['outcome'], result['limitations'], result['comparison']) == ('not_assessable', ['baseline_below_minimum'], None)


def test_r7_offline_pair_matches_v1_with_exact_bound_and_synthetic_wording(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    baseline = offline_window(recent, tmp_path, BASELINE_END, 2, 1)
    detection = offline_window(recent, tmp_path, DETECTION_END, 5, 100)
    old, new = alerts(recent), alerts(recent, LIVE)
    first, second = assess(old, detection, baseline, 'offline-v1'), assess(new, detection, baseline, 'offline-live')
    assert first['outcome'] == second['outcome'] == 'significant_change'
    assert first['limitations'] == second['limitations'] == []
    assert first['comparison'] == {'baseline_posts': 2, 'detection_posts': 5, 'increase_posts': 3, 'ratio': 2.5}
    assert second['comparison'] == {**first['comparison'], 'detection_count_bound': 'exact'}
    assert first['assessment_id'] != second['assessment_id']
    assert (first['method']['version'], second['method']['version']) == (V1, LIVE)
    message = 'Synthetic sample volume threshold crossed: 2 → 5 distinct X posts. Market coverage is unknown.'
    assert [n['message'] for n in new.notifications(READER)] == [message, message]


@pytest.mark.parametrize('coverage', ['partial', 'missing'])
def test_offline_incomplete_pair_under_live_version_equals_v1(stack, tmp_path, coverage):
    recent = live_store(stack, tmp_path)
    baseline = offline_window(recent, tmp_path, BASELINE_END, 2, 1)
    detection = offline_window(recent, tmp_path, DETECTION_END, 0 if coverage == 'missing' else 5, 100, coverage)
    first, second = assess(alerts(recent), detection, baseline, 'v1'), assess(alerts(recent, LIVE), detection, baseline, 'live')
    assert first['outcome'] == second['outcome'] == 'not_assessable'
    assert first['limitations'] == second['limitations'] == ['collection_incomplete']


def test_r2_live_detection_over_offline_baseline_is_incomparable(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    baseline = offline_window(recent, tmp_path, BASELINE_END, 2, 1)
    detection = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 5, first=100))
    result = assess(alerts(recent, LIVE), detection, baseline, 'mixed')
    assert result['outcome'] == 'not_assessable'
    assert {'route_incomparable', 'version_incomparable', 'synthetic_incomparable', 'sampling_incomparable'} <= set(result['limitations'])
    assert 'collection_incomplete' not in result['limitations']


def test_r84_v1_on_saturated_live_window_never_lists_saturation(live):
    recent, slots = live
    baseline, detection = live_pair(recent, slots, 2, 10, d_saturated=True)
    result = assess(alerts(recent), detection, baseline, 'v1-saturated')
    assert (result['outcome'], result['limitations'], result['comparison']) == ('not_assessable', ['collection_incomplete'], None)
    assert result['windows']['detection']['collection_saturated'] is True


# --- AC7 saturation -------------------------------------------------------------------

@pytest.mark.parametrize('d, outcome', [(5, 'significant_change'), (10, 'significant_change'), (4, 'not_assessable'), (3, 'not_assessable')])
def test_r5_r52_r53_saturated_detection_crosses_only_as_a_lower_bound(live, d, outcome):
    recent, slots = live
    owner = alerts(recent, LIVE)
    baseline, detection = live_pair(recent, slots, 2, d, d_saturated=True)
    result = assess(owner, detection, baseline, f'sat-{d}')
    assert result['outcome'] == outcome
    assert result['limitations'] == ['collection_saturated']
    if outcome == 'significant_change':
        assert result['comparison'] == {'baseline_posts': 2, 'detection_posts': d, 'increase_posts': d - 2, 'ratio': d / 2,
                                        'detection_count_bound': 'lower_bound'}
        assert result['alert_id']
    else:
        assert result['comparison'] is None and result['alert_id'] is None
    unsaturated_baseline, unsaturated = live_pair(recent, slots, 2, d)
    plain = assess(owner, unsaturated, unsaturated_baseline, f'unsat-{d}')
    # Metamorphic: saturation never turns a non-crossing into a crossing.
    assert outcome != 'significant_change' or plain['outcome'] == 'significant_change'


@pytest.mark.parametrize('b, d, d_saturated', [(10, 5, False), (10, 10, True), (1, 5, False), (2, 20 // 2, False)])
def test_r9_r74_r87_saturated_baseline_is_rejected_before_the_minimum_check(live, b, d, d_saturated):
    recent, slots = live
    baseline, detection = live_pair(recent, slots, b, d, b_saturated=True, d_saturated=d_saturated)
    result = assess(alerts(recent, LIVE), detection, baseline, f'sat-baseline-{b}-{d}')
    assert (result['outcome'], result['limitations'], result['comparison'], result['alert_id']) == ('not_assessable', ['collection_saturated'], None, None)


def test_r10_exact_low_baseline_under_saturated_detection(live):
    recent, slots = live
    baseline, detection = live_pair(recent, slots, 1, 10, d_saturated=True)
    result = assess(alerts(recent, LIVE), detection, baseline, 'low-baseline')
    assert (result['outcome'], result['limitations']) == ('not_assessable', ['baseline_below_minimum', 'collection_saturated'])


def test_r54_missing_baseline_with_saturated_detection(live):
    recent, slots = live
    _, detection = live_pair(recent, slots, 0, 10, d_saturated=True)
    result = assess(alerts(recent, LIVE), detection, None, 'no-baseline')
    assert (result['outcome'], result['limitations']) == ('not_assessable', ['baseline_missing', 'collection_saturated'])


def test_r81_saturated_window_without_members(live):
    recent, slots = live
    owner = alerts(recent, LIVE)
    b_end, d_end = slots.next()
    outside = [{'id': '9001', 'text': 'cushion old', 'created_at': '2026-10-21T10:00:00Z', 'public_metrics': {}}]
    baseline = save_live_window(recent, OPERATOR, b_end, posts_in(b_end, 2, first=1))
    empty = save_live_window(recent, OPERATOR, d_end, outside, pagination_remaining=True)
    assert live_page_sample(recent.read_window(empty, READER)) == 'saturated_sample'
    as_detection = assess(owner, empty, baseline, 'empty-detection')
    assert (as_detection['outcome'], as_detection['limitations'], as_detection['comparison']) == ('not_assessable', ['collection_saturated'], None)
    b2_end, d2_end = slots.next()
    empty_baseline = save_live_window(recent, OPERATOR, b2_end, [{**outside[0], 'id': '9002'}], pagination_remaining=True)
    detection = save_live_window(recent, OPERATOR, d2_end, posts_in(d2_end, 5, first=300))
    as_baseline = assess(owner, detection, empty_baseline, 'empty-baseline')
    assert (as_baseline['outcome'], as_baseline['limitations']) == ('not_assessable', ['collection_saturated'])


def test_r75_incomplete_saturated_detection_lists_only_collection_incomplete(live):
    recent, slots = live
    b_end, d_end = slots.next()
    baseline = save_live_window(recent, OPERATOR, b_end, posts_in(b_end, 2, first=1))
    records = posts_in(d_end, 9, first=50) + [{'id': '99', 'text': 'cushion withheld', 'withheld': {'copyright': True}, 'public_metrics': {}}]
    detection = save_live_window(recent, OPERATOR, d_end, records, pagination_remaining=True)
    result = assess(alerts(recent, LIVE), detection, baseline, 'withheld')
    assert (result['outcome'], result['limitations'], result['alert_id']) == ('not_assessable', ['collection_incomplete'], None)
    assert result['windows']['detection']['collection_saturated'] is True


def test_r3_truncated_live_window_is_collection_incomplete(stack, tmp_path):
    recent = live_store(stack, tmp_path, max_records=5)
    baseline = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2))
    detection = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100))
    result = assess(alerts(recent, LIVE), detection, baseline, 'truncated')
    assert result['windows']['detection']['coverage']['record_limit_reached'] is True
    assert (result['outcome'], result['limitations']) == ('not_assessable', ['collection_incomplete'])


def test_r82_r89_withdrawal_after_save_gives_source_support_unavailable(live):
    recent, slots = live
    owner = alerts(recent, LIVE)
    baseline, saturated = live_pair(recent, slots, 2, 3, d_saturated=True)
    baseline2, complete = live_pair(recent, slots, 2, 5)
    recent.withdraw(recent.read_window(saturated, READER)['observations'][0]['native_id'], OPERATOR)
    recent.withdraw(recent.read_window(complete, READER)['observations'][0]['native_id'], OPERATOR)
    first = assess(owner, saturated, baseline, 'withdrawn-saturated')
    assert (first['outcome'], first['limitations'], first['alert_id']) == ('not_assessable', ['collection_saturated', 'source_support_unavailable'], None)
    second = assess(owner, complete, baseline2, 'withdrawn-complete')
    assert (second['outcome'], second['limitations'], second['alert_id']) == ('not_assessable', ['source_support_unavailable'], None)


def test_r13_changed_query_revision_is_incomparable(stack, tmp_path):
    from test_recent_monitoring import SETTINGS
    recent = live_store(stack, tmp_path)
    baseline = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2, text='cushion pad'))
    recent.configure('cushion', {**SETTINGS, 'query': 'cushion pad'}, OPERATOR, expected_version=1, request_id='pad')
    detection = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 5, first=100, text='cushion pad'))
    result = assess(alerts(recent, LIVE), detection, baseline, 'query-change')
    assert result['outcome'] == 'not_assessable' and 'query_incomparable' in result['limitations']


# --- notifications and strings ---------------------------------------------------------

def test_r36_r37_r38_volume_notification_strings(live):
    recent, slots = live
    live_owner, v1_owner = alerts(recent, LIVE), alerts(recent)
    exact = assess(live_owner, *reversed(live_pair(recent, slots, 2, 5)), 'n-exact')
    lower = assess(live_owner, *reversed(live_pair(recent, slots, 2, 10, d_saturated=True)), 'n-lower')
    messages = {n['alert_id']: n['message'] for n in v1_owner.notifications(READER)}
    assert messages[exact['alert_id']] == 'X recent-search sample volume threshold crossed: 2 → 5 distinct X posts. Market coverage is unknown.'
    assert messages[lower['alert_id']] == ('X recent-search sample volume threshold crossed: 2 → at least 10 distinct X posts '
                                           '(lower bound; more provider results were not collected). Market coverage is unknown.')
    for message in messages.values():
        assert 'Synthetic' not in message and 'fresh' not in message.lower()


def test_r38_v1_notification_message_is_unchanged(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    baseline = offline_window(recent, tmp_path, BASELINE_END, 2, 1)
    detection = offline_window(recent, tmp_path, DETECTION_END, 6, 100)
    result = assess(alerts(recent), detection, baseline, 'v1-message')
    assert [n['message'] for n in alerts(recent).notifications(READER)] == [
        'Synthetic sample volume threshold crossed: 2 → 6 distinct X posts. Market coverage is unknown.']
    assert result['comparison'] == {'baseline_posts': 2, 'detection_posts': 6, 'increase_posts': 4, 'ratio': 3.0}


# --- AC9 selection and pinning -------------------------------------------------------------

class NoDatabase:
    def connect(self):
        raise AssertionError('database connection opened')


class Unconnected:
    db, workspace_id = NoDatabase(), 'local'


@pytest.mark.parametrize('value', ['bounded-quality-controversy-v1', None, ' distinct-post-volume-live-page-v1',
    'DISTINCT-POST-VOLUME-V1', 'distinct-post-volume-v1 ', 1, '', 'distinct-post-volume-v2', 'distinct-post-volume-live-page-v2',
    {'v': {'v': {'v': LIVE}}}, [LIVE], b'distinct-post-volume-v1', True])
def test_r14_r18_r91_unsupported_volume_versions_raise_in_the_constructor(value):
    with pytest.raises(EvidenceError) as error:
        QuantitativeAlerts(Unconnected(), threshold=THRESHOLD, method_version=value)
    assert str(error.value) == 'unsupported_volume_method_version'


def test_r91_omitted_and_exact_versions_construct_without_a_connection():
    assert QuantitativeAlerts(Unconnected()).method_version == V1
    assert QuantitativeAlerts(Unconnected(), method_version=V1).method_version == V1
    assert QuantitativeAlerts(Unconnected(), method_version=LIVE).method_version == LIVE


def test_r11_live_owner_without_threshold_is_unconfigured(live):
    recent, slots = live
    baseline, detection = live_pair(recent, slots, 2, 5)
    owner = QuantitativeAlerts(recent, method_version=LIVE)
    with pytest.raises(EvidenceError) as error:
        owner.detect(detection, baseline, OPERATOR, request_id='no-threshold')
    assert str(error.value) == 'volume_threshold_unconfigured'


def test_r43_r44_v1_method_literal_retries_and_cross_version_request_conflict(live):
    recent, slots = live
    baseline, detection = live_pair(recent, slots, 2, 5)
    v1_owner, live_owner = alerts(recent), alerts(recent, LIVE)
    first = assess(v1_owner, detection, baseline, 'r43')
    assert first['method'] == V1_METHOD
    assert assess(v1_owner, detection, baseline, 'r43') == first
    assert assess(v1_owner, detection, baseline, 'r43-new')['assessment_id'] == first['assessment_id']
    with pytest.raises(EvidenceError) as error:
        assess(live_owner, detection, baseline, 'r43')
    assert str(error.value) == 'detection_request_conflict'
    assert assess(live_owner, detection, baseline, 'r43-live')['assessment_id'] != first['assessment_id']


def test_r85_v1_owner_reads_live_rows_by_their_stored_version(live):
    recent, slots = live
    live_owner = alerts(recent, LIVE)
    lower = assess(live_owner, *reversed(live_pair(recent, slots, 2, 10, d_saturated=True)), 'r85-lower')
    v1_row = assess(alerts(recent), *reversed(live_pair(recent, slots, 2, 5)), 'r85-v1')
    reader = alerts(recent)
    for record in (reader.read_assessment(lower['assessment_id'], READER), reader.read_alert(lower['alert_id'], READER)):
        assert record['limitations'] == ['collection_saturated']
        assert record['method']['version'] == LIVE and record['method']['uncertainty'] == LIVE_UNCERTAINTY
        assert record['comparison']['detection_count_bound'] == 'lower_bound'
    old = reader.read_assessment(v1_row['assessment_id'], READER)
    assert old == v1_row and old['limitations'] == ['collection_incomplete'] and old['method'] == V1_METHOD
    assert {r['method']['version'] for r in reader.history(READER)} == {V1, LIVE}
    assert [n['message'] for n in reader.notifications(READER)] == [
        'X recent-search sample volume threshold crossed: 2 → at least 10 distinct X posts (lower bound; more provider results were not collected). Market coverage is unknown.']


def test_r39_r90_unknown_stored_version_reads_with_fallback_and_writes_nothing(live):
    recent, slots = live
    owner = alerts(recent, LIVE)
    crossed = assess(owner, *reversed(live_pair(recent, slots, 2, 5)), 'r90')
    other = assess(owner, *reversed(live_pair(recent, slots, 2, 3)), 'r90-other')
    with recent.db.connect() as connection:
        connection.execute("UPDATE monitoring_volume_assessments SET method=jsonb_set(method, '{version}', '\"distinct-post-volume-v9\"') WHERE id=%s", (crossed['assessment_id'],))
    before = table_text(recent, ('monitoring_volume_assessments', 'monitoring_alerts', 'monitoring_detection_requests'))
    for reader in (owner, alerts(recent)):
        record = reader.read_assessment(crossed['assessment_id'], READER)
        assert record['outcome'] == 'significant_change' and record['comparison'] is None
        assert record['current_support'] == 'unavailable' and 'method_version_unsupported' in record['limitations']
        assert reader.read_alert(crossed['alert_id'], READER)['comparison'] is None
        assert [n['message'] for n in reader.notifications(READER)] == [FALLBACK]
        assert {r['assessment_id'] for r in reader.history(READER)} == {crossed['assessment_id'], other['assessment_id']}
    assert table_text(recent, ('monitoring_volume_assessments', 'monitoring_alerts', 'monitoring_detection_requests')) == before


@pytest.mark.parametrize('stored', [None, 7, ['distinct-post-volume-v1']])
def test_r39_non_string_stored_version_reads_without_exception(live, stored):
    recent, slots = live
    owner = alerts(recent, LIVE)
    row = assess(owner, *reversed(live_pair(recent, slots, 2, 3)), 'r39')
    with recent.db.connect() as connection:
        connection.execute("UPDATE monitoring_volume_assessments SET method=jsonb_set(method, '{version}', %s) WHERE id=%s", (Jsonb(stored), row['assessment_id']))
    record = owner.read_assessment(row['assessment_id'], READER)
    assert record['outcome'] == 'no_change' and record['comparison'] is None and 'method_version_unsupported' in record['limitations']


# --- R68 real poll path ------------------------------------------------------------------

def test_r68_real_poll_path_for_complete_and_saturated_samples(stack, tmp_path, monkeypatch):
    recent = live_store(stack, tmp_path)
    poller = polling(recent)
    v1_owner, live_owner = alerts(recent), alerts(recent, LIVE)
    ends = [('2026-10-28T04:00:00+00:00', '2026-10-28T06:00:00+00:00'), (BASELINE_END, DETECTION_END)]
    for saturated, (b_end, d_end) in zip((False, True), ends):
        first = 500 if saturated else 1
        baseline, sent_b = poll_live(poller, monkeypatch, b_end, live_reply(posts_in(b_end, 2, first=first)), f'b-{saturated}')
        detection, sent_d = poll_live(poller, monkeypatch, d_end,
            live_reply(posts_in(d_end, 5, first=first + 100), pagination_remaining=saturated), f'd-{saturated}')
        assert len(sent_b) == len(sent_d) == 1
        assert live_page_sample(recent.read_window(baseline, READER)) == 'complete_sample'
        assert live_page_sample(recent.read_window(detection, READER)) == ('saturated_sample' if saturated else 'complete_sample')
        result = assess(live_owner, detection, baseline, f'r68-{saturated}')
        assert result['outcome'] == 'significant_change'
        assert result['limitations'] == (['collection_saturated'] if saturated else [])
        assert result['comparison']['detection_count_bound'] == ('lower_bound' if saturated else 'exact')
        if not saturated:
            old = assess(v1_owner, detection, baseline, 'r68-v1')
            assert (old['outcome'], old['limitations']) == ('not_assessable', ['collection_incomplete'])


def test_r62_token_is_absent_from_volume_assessment_rows_and_reads(stack, tmp_path, monkeypatch):
    recent = live_store(stack, tmp_path)
    poller = polling(recent)
    token = 'opaque-token-S19'
    baseline, _ = poll_live(poller, monkeypatch, BASELINE_END, live_reply(posts_in(BASELINE_END, 2)), 't-b')
    detection, sent = poll_live(poller, monkeypatch, DETECTION_END,
        live_reply(posts_in(DETECTION_END, 6, first=100), pagination_remaining=True, next_token=token), 't-d')
    assert len(sent) == 1
    owner = alerts(recent, LIVE)
    result = assess(owner, detection, baseline, 'token')
    assert result['outcome'] == 'significant_change'
    outputs = [owner.read_assessment(result['assessment_id'], READER), owner.history(READER), owner.notifications(READER),
               recent.read_window(detection, READER), recent.timeline('cushion', READER), poller.read('cushion', READER)]
    assert token not in json.dumps(outputs, default=str)
    tables = ('monitoring_windows', 'monitoring_poll_occurrences', 'recent_x_observations', 'monitoring_volume_assessments')
    assert token not in json.dumps(table_text(recent, tables))


# --- R69 / R86 product composition and HTML -------------------------------------------------

OWNERS = {'QuantitativeAlerts', 'SemanticAlerts'}


def test_r69_no_source_construction_passes_method_version():
    root = Path(__file__).parents[1] / 'src'
    calls = []
    for path in root.rglob('*.py'):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and getattr(node.func, 'id', getattr(node.func, 'attr', None)) in OWNERS:
                calls.append(str(path.relative_to(root)))
                versions = [ast.unparse(k.value) for k in node.keywords if k.arg == 'method_version']
                product = str(path.relative_to(root)) in {'smi_review/app.py', 'smi_review/configuration/composition.py'}
                assert len(versions) == (1 if product else 0), path
                assert all(value.rsplit('.', 1)[-1] == 'PRODUCT_METHOD_VERSION' for value in versions), path
                assert all(k.arg is not None for k in node.keywords), path
                assert len(node.args) <= 1, path
    assert calls.count('smi_review/app.py') == 2 and calls.count('smi_review/configuration/composition.py') == 1
    assert {'smi_review/app.py', 'smi_monitoring/context/store.py', 'smi_monitoring/store.py', 'smi_review/quality/store.py'} <= set(calls)
    for path in root.rglob('*.py'):
        text = path.read_text()
        assert 'live-page-v1' not in text or path.parts[-3:-1] in {('smi_monitoring', 'alerts'), ('smi_monitoring', 'semantic'), ('smi_monitoring', 'engagement')}, path


def review_app(stack, recent, **kwargs):
    from smi_review import ReviewApp
    from smi_campaigns import CampaignStore
    from smi_knowledge import KnowledgeStore
    from smi_monitoring import MonitoringStore
    from smi_tasks import AcquisitionTasks
    KnowledgeStore(stack[0]).migrate()
    CampaignStore(stack[0]).migrate()
    AcquisitionTasks(stack[0]).migrate()
    MonitoringStore(stack[0]).migrate()
    return ReviewApp(stack[0], OPERATOR.actor_id, monitoring_clock=recent.clock, **kwargs)


def test_r69_review_application_constructs_v1_owners_and_rejects_method_version_fields(stack, tmp_path):
    import uuid
    from decisions_support import served
    recent, slots = live_store(stack, tmp_path), Slots()
    baseline, detection = live_pair(recent, slots, 2, 5)
    app = review_app(stack, recent, monitoring_operator=True, monitoring_threshold=THRESHOLD)
    assert app.alerts.method_version == LIVE and app.semantic_alerts.method_version == 'bounded-quality-controversy-live-page-v1'
    for owner in (app.monitoring, app.alert_investigations, app.promotions):
        for value in vars(owner).values():
            if isinstance(value, QuantitativeAlerts):
                assert value.method_version == V1
    with served(app) as client:
        action = '/monitoring/assessments/volume'
        command = {'request_id': str(uuid.UUID(int=1)), 'payload': {'detection_window_id': detection, 'baseline_window_id': baseline}}
        for value in (LIVE, V1):
            status, refused = client.post(action, {**command, 'payload': {**command['payload'], 'method_version': value}})
            assert status == 400 and refused['error']['reason'] == 'invalid_monitoring_request'
        with recent.db.connect() as connection:
            assert connection.execute('SELECT count(*) AS n FROM monitoring_volume_assessments').fetchone()['n'] == 0
            assert connection.execute('SELECT count(*) AS n FROM monitoring_detection_requests').fetchone()['n'] == 0
        status, _ = client.post(action + '?method_version=' + V1, command)
        assert status == 400
        status, _ = client.post(action, {**command, 'request_id': str(uuid.UUID(int=2))})
        assert status == 200
    versions = [r['method']['version'] for r in alerts(recent).history(READER)]
    assert versions == [LIVE]


def test_r86_installed_views_render_a_live_page_assessment(stack, tmp_path):
    from decisions_support import served
    from test_review import request
    recent, slots = live_store(stack, tmp_path), Slots()
    lower = assess(alerts(recent, LIVE), *reversed(live_pair(recent, slots, 2, 10, d_saturated=True)), 'r86')
    app = review_app(stack, recent)
    with served(app) as client:
        status, read = client.get('/monitoring/assessments/volume/' + lower['assessment_id'])
        assert status == 200
        assert read['data']['limitations'] == ['collection_saturated']
        assert read['data']['method_document']['version'] == 'distinct-post-volume-live-page-v1'
        # S29 AC20: NR1 and the N1 render hold the facts of the retired sentence.
        from s29_support import open_inbox
        assert request(client.url, path='/inbox')[0] == 200
        inbox = open_inbox(client.url)
        assert [item['availability']['facts'] for item in inbox.items] == [
            {'sample': 'supplied', 'baseline_posts': 2, 'detection_posts': 10, 'count_bound': 'lower_bound'}]
        assert [inbox.value(label) for label in ('Sample', 'Baseline window, distinct X posts', 'Detection window, distinct X posts', 'Detection count')] == [
            ['Supplied X sample'], ['2'], ['10'], ['At least this number (lower bound); more provider results were not collected']]
        assert 'Market coverage is unknown.' in inbox.page['text']
