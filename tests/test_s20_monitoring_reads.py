"""S20 M1 reads MR1-MR9 over real owners: keys, orders, pages, validity, damage and size (AC1-AC3, AC6-AC10)."""

import json
from datetime import timedelta

import pytest
from psycopg import sql

from edge_cases.hostile import TAMPER_VALUES
from live_x_support import BASELINE_END, DETECTION_END, live_reply, posts_in, save_live_window, x_post
from s20_support import M1, NEUTRAL, UNREADABLE, copy_rows, digest, live_topic, set_stored
from test_recent_monitoring import OPERATOR, POLICY, READER, no_external_io as recent_no_external_io
from test_s19_live_volume import offline_window
from test_s19_live_windows import WORKER, simulate

no_external_io = recent_no_external_io
ELEVEN = '2026-10-28T11:00:00+00:00'
METRICS = ['like_count', 'repost_count', 'reply_count', 'view_count']
DAMAGE = {'list': '[]', 'null': 'null', 'string': '"x"', 'digits_5000': TAMPER_VALUES['digits_5000'], 'float_1e400': '1e400',
          'depth_33': '[' * 33 + ']' * 33, 'depth_5000': TAMPER_VALUES['depth_5000']}


@pytest.fixture
def m1(stack, tmp_path):
    return M1(live_topic(stack, tmp_path))


@pytest.fixture
def pair(m1):
    return (save_live_window(m1.recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2)),
            save_live_window(m1.recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100), pagination_remaining=True))


# --- MR1 and MR2 -----------------------------------------------------------------------------

def test_ac1_the_topic_list(m1, pair):
    m1.recent.set_policy({**POLICY, 'context_id': 'a-context', 'can_display': False}, OPERATOR, expected_version=0)
    body = m1.get('/topics')
    collection = {'window_id': pair[1], 'window_end': DETECTION_END, 'imported_at': '2026-10-28T10:01:00+00:00', 'metrics_retrieved_at': '2026-10-28T10:01:00+00:00',
                  'collection_saturated': True, 'sample_kind': 'live_page_sample'}
    flags = {'version': 1, 'can_process': True, 'can_retain': True, 'revoked': False, 'expires_at': POLICY['expires_at']}
    assert body['data'] == {
        'topics': [{'topic_key': 'cushion', 'version': 1, 'query': 'cushion', 'polling_state': 'not_activated', 'last_collection': collection}],
        'topic_count': 1, 'topics_truncated': False, 'defaults': NEUTRAL,
        'policies': [{'context_id': 'a-context', **flags, 'can_display': False}, {'context_id': 'offline-x', **flags, 'can_display': True}],
        'policy_count': 2, 'policies_truncated': False,
        'methods': {'volume': {'version': 'distinct-post-volume-live-page-v1', 'threshold': {'minimum_baseline_posts': 1, 'minimum_increase_posts': 3, 'minimum_ratio': 3}},
                    'controversy': {'version': 'bounded-quality-controversy-live-page-v1', 'model_ready': True,
                                    'threshold': {'minimum_concern_posts': 2, 'minimum_counterposition_posts': 2}},
                    'engagement': {'version': 'matched-age-engagement-live-page-v1', 'definition': None, 'state': 'unconfigured', 'reason': 'engagement_definition_unconfigured'},
                    'semantic_shift': {'version': 'coded-negative-share-shift-live-page-v1', 'definition': None, 'model_ready': False}},
        'monitoring_operator': True, 'offline_route': True, 'campaign_required': False}
    assert body['content_state'] == 'source_free' and body['allowed_actions'] == ['configure_topic']


def test_e16_the_configured_defaults_replace_only_their_settings(stack, tmp_path):
    m1 = M1(live_topic(stack, tmp_path), defaults={'cadence_minutes': 17, 'retention_hours': 72})
    assert m1.data('/topics')['defaults'] == {**NEUTRAL, 'cadence_minutes': 17, 'retention_hours': 72}


def test_ac1_one_topic_before_and_after_an_activation(m1):
    body = m1.get('/topics/cushion')
    revision = {'version': 1, 'settings': body['data']['current']['settings'], 'request_id': 'topic-1', 'recorded_by': OPERATOR.actor_id,
                'recorded_at': '2026-10-28T12:00:00+00:00'}
    data = body['data']
    assert len(data['revisions']) == 1
    assert {**revision, 'request_id': data['current']['request_id']} == data['current'] == data['revisions'][0]
    assert {key: value for key, value in data.items() if key not in ('current', 'revisions', 'policy', 'methods')} == {
        'topic_key': 'cushion', 'version': 1, 'revision_count': 1, 'revisions_truncated': False, 'polling_state': 'not_activated', 'stalled_reason': None,
        'activations': [], 'activation_count': 0, 'activations_truncated': False, 'attempts': [], 'attempt_count': 0, 'attempts_truncated': False,
        'blocking_attempt': None, 'last_collection': None, 'suggested_first_window_end': ELEVEN, 'activation_blockers': [], 'window_count': 0}
    listed = m1.data('/topics')
    assert len(listed['policies']) == 1 and data['policy'] == listed['policies'][0] and data['methods'] == listed['methods']
    assert body['allowed_actions'] == ['configure_topic', 'activate_topic', 'collect_offline', 'assess_volume', 'assess_controversy']
    first = m1.receipt('/topics/cushion/activation', {'first_window_end': ELEVEN, 'confirmed': True}, head=1, request_id='11111111-2222-4333-8444-555555555555')
    after = m1.get('/topics/cushion')
    assert after['data']['activations'] == [{'activation_id': first['activation_id'], 'topic_version': 1, 'request_id': 'm1:activation:11111111-2222-4333-8444-555555555555',
                                             'next_window_end': ELEVEN, 'activated_by': OPERATOR.actor_id, 'activated_at': '2026-10-28T10:01:00+00:00', 'enabled': True,
                                             'checked_at': None}]
    assert after['data']['polling_state'] == 'active' and after['data']['activation_blockers'] == ['monitoring_poll_already_active']
    assert after['allowed_actions'] == ['configure_topic', 'pause_topic', 'collect_offline', 'assess_volume', 'assess_controversy']


def test_e58_e97_an_attempt_shows_its_stored_receipt(m1, monkeypatch):
    m1.receipt('/topics/cushion/activation', {'first_window_end': ELEVEN, 'confirmed': True}, head=1)
    m1.recent.clock.advance(hours=1)
    simulate(monkeypatch, [(500, b'{}', {})])
    m1.polling.run_due(WORKER)
    m1.recent.clock.advance(hours=1)
    [attempt] = m1.data('/topics/cushion')['attempts']
    assert {key: value for key, value in attempt.items() if not key.endswith('_id')} == {
        'window_end': ELEVEN, 'topic_version': 1, 'state': 'uncertain', 'reason': attempt['reason'], 'requests': 1, 'bytes_read': attempt['bytes_read'],
        'response_status': 500, 'cooldown_seconds': 0, 'recorded_at': '2026-10-28T11:01:00+00:00'}
    assert attempt['reason'].startswith('live_x_') and attempt['operation_id'] and attempt['window_id'] is None
    assert type(attempt['bytes_read']) is int


def test_e118_e71_a_stalled_state_is_equal_in_both_reads(m1):
    m1.receipt('/topics/cushion/activation', {'first_window_end': ELEVEN, 'confirmed': True}, head=1)
    m1.recent.clock.advance(days=8)
    data = m1.data('/topics/cushion')
    assert (data['polling_state'], data['stalled_reason']) == ('stalled', 'invalid_recent_x_window')
    [listed] = m1.data('/topics')['topics']
    assert listed['polling_state'] == 'stalled' and listed['last_collection'] == data['last_collection']


# --- MR3, MR4, MR5, MR6 ----------------------------------------------------------------------

def test_ac2_the_window_list_and_the_window(m1, pair):
    data = m1.data('/topics/cushion/windows')
    row = {'window_id': pair[1], 'topic_version': 1, 'window_start': '2026-10-28T08:00:00+00:00', 'window_end': DETECTION_END,
           'imported_at': '2026-10-28T10:01:00+00:00', 'collected_by': OPERATOR.actor_id, 'collection_status': 'partial', 'sample_kind': 'live_page_sample',
           'collection_saturated': True, 'metrics_retrieved_at': '2026-10-28T10:01:00+00:00', 'retrieval_bound_seconds': 0.25, 'activation_id': None,
           'baseline_state': 'not_periodic', 'baseline_window_id': None}
    assert data['windows'][0] == row and data == {'topic_key': 'cushion', 'windows': data['windows'], 'window_count': 2, 'next_cursor': None}
    assert len(data['windows']) == 2 and [item['window_id'] for item in data['windows']] == [pair[1], pair[0]]
    body = m1.get('/windows/' + pair[1])
    window = body['data']
    assert body['content_state'] == 'governed' and set(body['frontier']) == {'recent_x'}
    assert {key: window[key] for key in row if key in window} == {key: value for key, value in row.items() if key in window}
    assert set(window) == {'window_id', 'topic_key', 'topic_version', 'configuration', 'window_start', 'window_end', 'coverage', 'acquisition', 'sample_kind',
                           'collected_by', 'imported_at', 'collection_saturated', 'metrics_retrieved_at', 'retrieval_bound_seconds', 'sample_class',
                           'current_permissions', 'support_permitted', 'members', 'member_count', 'next_cursor'}
    assert (window['sample_class'], window['member_count'], len(window['members'])) == ('saturated_sample', 10, 10)
    assert window['coverage']['limits'] == 'limits_live_page' and window['coverage']['market_coverage'] == 'unknown' and window['coverage']['baseline'] is None
    assert window['current_permissions'] == {'process': True, 'display': True, 'retain': True} and window['support_permitted'] is True


def test_ac2_e97_the_documents_equal_the_owner_values(m1, pair, tmp_path):
    offline = offline_window(m1.recent, tmp_path, '2026-10-28T09:00:00Z', 2, 900)
    for window_id, count in zip((*pair, offline), (2, 10, 2), strict=True):
        stored = m1.recent.read_window(window_id, OPERATOR)
        data = m1.data('/windows/' + window_id)
        assert {**data['coverage'], 'limits': None} == {**stored['coverage'], 'limits': None}
        assert data['acquisition'] == stored['acquisition'] and data['configuration'] == stored['configuration']
        assert len(data['members']) == count
        assert [row['observation_id'] for row in data['members']] == [row['observation_id'] for row in stored['observations']]
        for member, record in zip(data['members'], stored['observations'], strict=True):
            assert member == {**{key: record[key] for key in member}, 'metric_definitions': METRICS} and len(member) == 15
            assert m1.data('/captures/' + member['observation_id']) == member
    assert data['sample_kind'] == 'synthetic_sample' and data['sample_class'] == 'not_live' and data['coverage']['limits'] == 'limits_offline_fixture'
    assert (data['collection_saturated'], data['metrics_retrieved_at'], data['retrieval_bound_seconds']) == (None, None, None)


def test_e18_window_pages(m1):
    save_live_window(m1.recent, OPERATOR, DETECTION_END)
    from s20_support import fill_windows
    fill_windows(m1.db, 129)
    items, sizes = m1.follow('/topics/cushion/windows', 'windows', limit=50)
    assert sizes == [50, 50, 30] and len({row['window_id'] for row in items}) == 130
    assert m1.data('/topics/cushion/windows?limit=1')['window_count'] == 130


def test_member_and_capture_pages_hold_each_record_one_time(m1, pair):
    whole = m1.data('/windows/' + pair[1])['members']
    items, sizes = m1.follow('/windows/' + pair[1], 'members', limit=4)
    assert items == whole and sizes == [4, 4, 2]
    items, sizes = m1.follow('/topics/cushion/captures', 'captures', limit=5)
    assert sizes == [5, 5, 2] and len({row['observation_id'] for row in items}) == 12
    assert [row['observation_id'] for row in items] == sorted(row['observation_id'] for row in items)      # every live capture time is null
    past = m1.data(f'/windows/{pair[1]}?cursor=100')
    assert past['members'] == [] and past['member_count'] == 10 and past['next_cursor'] is None


def test_e70_a_window_has_the_same_keys_in_each_state(m1, pair):
    empty = save_live_window(m1.recent, OPERATOR, '2026-10-28T09:00:00Z')
    full, none = m1.get('/windows/' + pair[0]), m1.get('/windows/' + empty)
    assert none['data']['members'] == [] and none['data']['member_count'] == 0
    for native in ('1', '2'):
        m1.recent.withdraw(native, OPERATOR)
    withdrawn = m1.get('/windows/' + pair[0])
    assert [row['state'] for row in withdrawn['data']['members']] == ['source_withdrawn'] * 2 and [row['body'] for row in withdrawn['data']['members']] == [None, None]
    m1.recent.set_policy({**POLICY, 'revoked': True}, OPERATOR, expected_version=1)
    revoked = m1.get('/windows/' + pair[1])
    assert len(revoked['data']['members']) == 10 and all(row['body'] is None for row in revoked['data']['members'])
    assert {tuple(body['data']) for body in (full, none, withdrawn, revoked)} == {tuple(full['data'])}
    assert {body['content_state'] for body in (full, none, withdrawn, revoked)} == {'governed'}


# --- Validity --------------------------------------------------------------------------------

@pytest.mark.parametrize('age, expected', [(5, '2026-10-28T10:01:05+00:00'), (60, '2026-10-28T10:01:10+00:00')])
def test_e17_the_lease_ends_at_the_first_expiry(stack, tmp_path, age, expected):
    m1 = M1(live_topic(stack, tmp_path), max_age=10)
    window = save_live_window(m1.recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 1))
    with m1.db.connect() as connection:
        # The producer of the capture is `save_live_window`; the retention end is made by the test.
        connection.execute('UPDATE recent_x_observations SET retain_until=%s', (m1.recent.clock() + timedelta(seconds=age),))
    members = m1.data('/windows/' + window)['members']
    assert len(members) == 1
    observation = members[0]['observation_id']
    for path in ('/windows/' + window, '/captures/' + observation, '/topics/cushion/captures'):
        body = m1.get(path)
        assert (body['checked_at'], body['display_valid_until'], body['content_state']) == ('2026-10-28T10:01:00+00:00', expected, 'governed')


def test_e73_a_retention_end_at_the_read_removes_the_body_and_stays_governed(m1):
    window = save_live_window(m1.recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 1))
    with m1.db.connect() as connection:
        # The producer of the capture is `save_live_window`; the retention end is made by the test.
        connection.execute('UPDATE recent_x_observations SET retain_until=%s', (m1.recent.clock(),))
    body = m1.get('/windows/' + window)
    assert len(body['data']['members']) == 1
    assert body['content_state'] == 'governed' and (body['data']['members'][0]['state'], body['data']['members'][0]['body']) == ('retention_expired', None)


@pytest.mark.parametrize('seconds', [-0.01, -1, 1])
def test_e72_the_owner_clock_decides_and_not_the_database_clock(m1, pair, seconds):
    from datetime import UTC, datetime
    now = datetime.now(UTC) + timedelta(seconds=seconds)
    m1.recent.clock = lambda: now
    with m1.db.connect() as connection:
        # The producers are `save_live_window` (`pair`) and `set_policy`; the two ends are made by the test.
        connection.execute('UPDATE recent_x_observations SET retain_until=%s', (now + timedelta(days=1),))
        connection.execute("UPDATE monitoring_source_policies SET document=jsonb_set(document,'{expires_at}','null')")
    body = m1.get('/windows/' + pair[0])
    assert len(body['data']['members']) == 2
    assert body['content_state'] == 'governed' and body['checked_at'] == now.isoformat() and body['data']['members'][0]['body']['text'] == 'cushion sample 1'


def test_e63_no_read_changes_a_row(m1, pair):
    saved, judged = m1.assess(pair[1], pair[0]), m1.judge(pair[1])
    members = m1.data('/windows/' + pair[0])['members']
    assert len(members) == 2
    capture = members[0]['observation_id']
    paths = ['/topics', '/topics/cushion', '/topics/cushion/windows', '/topics/cushion/captures', '/windows/' + pair[1], '/captures/' + capture,
             '/assessments?method=volume', '/assessments?method=controversy', '/assessments/volume/' + saved['assessment_id'],
             '/assessments/controversy/' + judged['assessment_id']]
    before, calls = digest(m1.db), len(m1.model.calls)
    for path in paths:
        m1.get(path)
    assert digest(m1.db) == before and len(m1.model.calls) == calls and len(before) >= 14


# --- MR7 and MR8 -----------------------------------------------------------------------------

def test_ac3_the_history_row_holds_no_count_and_no_source_value(m1, pair):
    saved, judged = m1.assess(pair[1], pair[0]), m1.judge(pair[1])
    common = {'current_support': 'available', 'recorded_by': OPERATOR.actor_id, 'actor_kind': 'human', 'recorded_at': '2026-10-28T10:01:00+00:00', 'window_id': pair[1]}
    assert m1.data('/assessments?method=volume') == {'method': 'volume', 'topic_key': None, 'assessment_count': 1, 'next_cursor': None, 'assessments': [
        {**common, 'assessment_id': saved['assessment_id'], 'alert_id': saved['alert_id'], 'outcome': 'significant_change', 'status': None, 'reason': None,
         'method_version': 'distinct-post-volume-live-page-v1', 'limitations': ['collection_saturated'], 'baseline_window_id': pair[0]}]}
    [row] = m1.data('/assessments?method=controversy&topic=cushion')['assessments']
    assert (row['status'], row['reason'], row['outcome'], row['baseline_window_id']) == ('succeeded', None, 'possible_controversy', None)
    assert set(row) == {*common, 'assessment_id', 'alert_id', 'outcome', 'status', 'reason', 'method_version', 'limitations', 'baseline_window_id'}
    assert len(row['limitations']) == 9 and row['assessment_id'] == judged['assessment_id']
    assert m1.error('/assessments?method=volume&topic=unknown') == (404, 'monitoring_topic_not_found')


def test_e19_history_pages_reach_behind_the_newest_hundred(m1, pair):
    m1.assess(pair[1], pair[0])
    copy_rows(m1.db, 'monitoring_volume_assessments', 119, "jsonb_build_object('id',gen_random_uuid(),'pair_digest',gen_random_uuid()::text)")
    items, sizes = m1.follow('/assessments', 'assessments', method='volume', limit=50)
    assert sizes == [50, 50, 20] and len({row['assessment_id'] for row in items}) == 120
    assert [row['assessment_id'] for row in items] == sorted((row['assessment_id'] for row in items), reverse=True)


def statement(m1, method, assessment_id):
    data = m1.data(f'/assessments/{method}/{assessment_id}')
    assert set(data['result_statement']) == {'decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence',
                                             'uncertainty', 'freshness', 'limits'}
    return data, {name: value['code'] for name, value in data['result_statement'].items()}


def test_e98_e150_the_offline_journey_of_s20_a01(m1, tmp_path):
    baseline = offline_window(m1.recent, tmp_path, BASELINE_END, 1, 1)
    detection = offline_window(m1.recent, tmp_path, DETECTION_END, 4, 100)
    saved = m1.assess(detection, baseline)
    data, found = statement(m1, 'volume', saved['assessment_id'])
    assert data['comparison'] == {'baseline_posts': 1, 'detection_posts': 4, 'increase_posts': 3, 'ratio': 4.0, 'count_bound': 'exact'}
    assert found == {'decision': 'significant_change', 'population': 'distinct_x_posts', 'market_coverage': 'unknown', 'source_coverage': 'not_live',
                     'time_window': 'baseline_and_detection', 'method_versions': 'registered', 'evidence': 'counts_exact',
                     'uncertainty': 'uncertainty_volume_live_page', 'freshness': 'receipt_not_recorded', 'limits': 'none'}
    assert data['result_statement']['source_coverage']['data'] == {'sample_kind': 'synthetic_sample', 'collection_status': 'complete', 'baseline_sample_class': 'not_live'}
    assert data['result_statement']['time_window']['data'] == {
        'baseline_start': '2026-10-28T06:00:00+00:00', 'baseline_end': BASELINE_END, 'start': '2026-10-28T08:00:00+00:00', 'end': DETECTION_END}
    judged = m1.judge(detection)
    data, found = statement(m1, 'controversy', judged['assessment_id'])
    assert data['position_counts'] == {'quality_concern': 2, 'quality_counterposition': 2, 'unresolved': 0, 'count_bound': 'exact'}
    assert (found['decision'], found['time_window'], found['uncertainty'], found['evidence']) == ('possible_controversy', 'single_window', 'uncertainty_controversy', 'counts_exact')
    assert data['comparison'] == {'change_status': 'not_assessed', 'baseline_window_id': None} and len(data['judgments']) == 4
    assert data['judgments'][0]['excerpt'] == 'cushion offline 100' and data['usage']['input_tokens'] == 100 and data['generated_by']['kind'] == 'automation'
    assert set(data['windows']) == {'window'} and 'members' not in data['windows']['window']


def test_e102_e103_e150_lower_bounds_and_saturated_baselines(m1, pair):
    data, found = statement(m1, 'volume', m1.assess(pair[1], pair[0])['assessment_id'])
    assert data['comparison'] == {'baseline_posts': 2, 'detection_posts': 10, 'increase_posts': 8, 'ratio': 5.0, 'count_bound': 'lower_bound'}
    assert (found['evidence'], found['limits'], found['freshness'], found['source_coverage']) == ('counts_lower_bound', 'listed', 'receipt_upper_bound', 'saturated_sample')
    assert data['result_statement']['evidence']['data'] == {'baseline_posts': 2, 'detection_posts': 10, 'increase_posts': 8, 'ratio': 5.0}
    assert data['method_document'] == {'name': 'distinct_native_post_volume', 'version': 'distinct-post-volume-live-page-v1', 'metric': 'metric_distinct_posts',
                                       'significance': 'configured_threshold_signal', 'uncertainty': 'uncertainty_volume_live_page',
                                       'configuration': {'minimum_baseline_posts': 1, 'minimum_increase_posts': 3, 'minimum_ratio': 3}}
    later = save_live_window(m1.recent, OPERATOR, '2026-10-28T06:00:00Z', posts_in('2026-10-28T06:00:00Z', 3, first=500), pagination_remaining=True)
    for detection, baseline, limitations in ((pair[0], later, ['collection_saturated']), (later, None, ['baseline_missing', 'collection_saturated'])):
        data, found = statement(m1, 'volume', m1.assess(detection, baseline)['assessment_id'])
        assert (data['outcome'], data['comparison'], found['evidence']) == ('not_assessable', None, 'counts_unavailable')
        assert len(data['limitations']) == len(limitations)
        assert data['limitations'] == limitations and set(data['result_statement']['evidence']['data'].values()) == {None}
    assert found['time_window'] == 'detection_only' and data['windows']['baseline'] is None


def test_e104_a_saturated_window_supports_only_a_crossing(m1, pair):
    data, found = statement(m1, 'controversy', m1.judge(pair[1])['assessment_id'])
    assert data['position_counts'] == {'quality_concern': 2, 'quality_counterposition': 2, 'unresolved': 6, 'count_bound': 'lower_bound'}
    assert found['evidence'] == 'counts_lower_bound'
    strict = M1(m1.recent, controversy=(3, 3))
    data, found = statement(strict, 'controversy', strict.judge(pair[1])['assessment_id'])
    assert (data['status'], data['outcome'], data['reason'], data['alert_id']) == ('succeeded', 'not_assessable', 'collection_saturated', None)


def test_e107_lost_support_keeps_the_identity_and_removes_every_governed_value(m1, pair):
    saved, judged = m1.assess(pair[1], pair[0]), m1.judge(pair[1])
    m1.recent.set_policy({**POLICY, 'revoked': True}, OPERATOR, expected_version=1)
    data, found = statement(m1, 'volume', saved['assessment_id'])
    assert (data['comparison'], data['current_support'], data['outcome'], data['alert_id']) == (None, 'unavailable', 'significant_change', saved['alert_id'])
    assert found['decision'] == 'support_unavailable' and found['evidence'] == 'counts_unavailable'
    data, found = statement(m1, 'controversy', judged['assessment_id'])
    assert (data['judgments'], data['position_counts'], data['usable'], data['support_purged']) == ([], None, False, True)
    assert data['alert_id'] == judged['alert_id'] and data['recorded_at'] == '2026-10-28T10:01:00+00:00' and found['decision'] == 'support_unavailable'


def test_e68_e69_both_versions_stay_and_an_unknown_version_is_reported(m1, pair):
    old = M1(m1.recent, version='1')
    first = old.assess(pair[1], pair[0])
    before = m1.data('/assessments/volume/' + first['assessment_id'])
    assert (first['outcome'], before['limitations']) == ('not_assessable', ['collection_incomplete'])
    second = m1.assess(pair[1], pair[0])
    assert second['status'] == 'assessed' and m1.data('/assessments/volume/' + first['assessment_id']) == before
    assessments = m1.data('/assessments?method=volume')['assessments']
    assert len(assessments) == 2
    assert {row['assessment_id']: row['method_version'] for row in assessments} == {first['assessment_id']: 'distinct-post-volume-v1', second['assessment_id']: 'distinct-post-volume-live-page-v1'}
    method = {**json.loads(TEXT_V1), 'version': 'distinct-post-volume-v99'}
    set_stored(m1.db, 'monitoring_volume_assessments', 'method', json.dumps(method), {'id': second['assessment_id']})
    data, found = statement(m1, 'volume', second['assessment_id'])
    assert (data['outcome'], data['comparison'], data['current_support']) == ('significant_change', None, 'unavailable')
    assert data['limitations'] == ['collection_saturated', 'method_version_unsupported'] and found['method_versions'] == 'method_version_unsupported'
    assert data['method_document']['uncertainty'] == data['method_document']['metric'] == UNREADABLE


TEXT_V1 = ('{"name":"distinct_native_post_volume","metric":"Distinct native X posts published within the scoped window; repeated captures count once.",'
           '"configuration":{"minimum_baseline_posts":1,"minimum_increase_posts":3,"minimum_ratio":3},"significance":"configured_threshold_signal",'
           '"uncertainty":"Synthetic fixture sample only; not independent statistical proof or complete market coverage."}')


# --- Damage ----------------------------------------------------------------------------------

def only(before, after, *names):
    """Assert that the two bodies differ at most in `names`, and return the values of `after` for them."""
    assert {key: value for key, value in after.items() if key not in names} == {key: value for key, value in before.items() if key not in names}
    return [after[name] for name in names]


@pytest.mark.parametrize('damage', DAMAGE.values(), ids=DAMAGE)
@pytest.mark.parametrize('column', ['coverage', 'acquisition'])
def test_e38_a_damaged_window_document(m1, pair, column, damage):
    before = m1.data('/windows/' + pair[1])
    saved = m1.assess(pair[1], pair[0])
    set_stored(m1.db, 'monitoring_windows', column, damage, {'id': pair[1]})
    derived = ('sample_class',) if column == 'coverage' else (
        'sample_kind', 'collection_saturated', 'metrics_retrieved_at', 'retrieval_bound_seconds', 'sample_class', 'coverage')
    assert only(before, m1.data('/windows/' + pair[1]), column, *derived)[0] == UNREADABLE
    windows = m1.data('/topics/cushion/windows')['windows']
    assert len(windows) == 2
    listed = next(row for row in windows if row['window_id'] == pair[1])
    assert listed['collection_status' if column == 'coverage' else 'sample_kind'] == UNREADABLE
    data = m1.data('/assessments/volume/' + saved['assessment_id'])
    assert data['windows']['detection'][column] == UNREADABLE and data['comparison'] is None and data['outcome'] == 'significant_change'
    for path in ('/topics', '/topics/cushion', '/topics/cushion/captures', '/assessments?method=volume'):
        m1.get(path)


@pytest.mark.parametrize('damage', DAMAGE.values(), ids=DAMAGE)
@pytest.mark.parametrize('column', ['body', 'acquisition', 'missing_fields'])
def test_e38_a_damaged_capture(m1, pair, column, damage):
    members = m1.data('/windows/' + pair[0])['members']
    assert len(members) == 2
    capture = members[0]
    if (column, damage) in (('missing_fields', '[]'), ('body', 'null')):
        return                                  # `[]` is a valid list, and null is the stored value of a removed body
    set_stored(m1.db, 'recent_x_observations', column, damage, {'id': capture['observation_id']})
    assert only(capture, m1.data('/captures/' + capture['observation_id']), column) == [UNREADABLE]
    members = m1.data('/windows/' + pair[0])['members']
    assert len(members) == 2 and only(capture, members[0], column) == [UNREADABLE]
    assert len(m1.data('/topics/cushion/captures')['captures']) == 12


@pytest.mark.parametrize('stored', ['infinity', '-infinity'])
@pytest.mark.parametrize('column', ['captured_at', 'published_at', 'imported_at'])
def test_e38_an_unconvertible_member_time_keeps_the_controversy_reads_200(m1, pair, column, stored):
    saved, volume = m1.judge(pair[1]), m1.assess(pair[1], pair[0])
    before = m1.data('/assessments/controversy/' + saved['assessment_id'])
    assert before['usable'] and before['judgment_count'] == 10 and len(before['judgments']) == 10
    member = before['judgments'][0]['observation_id']
    with m1.db.connect() as connection:
        # The row is made by `save_live_window`; the test writes the time that Python cannot hold.
        connection.execute(sql.SQL('UPDATE recent_x_observations SET {}=%s::timestamptz WHERE id=%s').format(sql.Identifier(column)), (stored, member))
    data = m1.data('/assessments/controversy/' + saved['assessment_id'])
    assert (data['usable'], data['current_support'], data['support_purged'], data['judgments']) == (False, 'unavailable', False, [])
    page = m1.data('/assessments?method=controversy')
    assert page['assessment_count'] == 1 and len(page['assessments']) == 1 and page['assessments'][0]['assessment_id'] == saved['assessment_id']
    assert m1.data('/assessments/volume/' + volume['assessment_id'])['outcome'] == 'significant_change'
    assert m1.data('/assessments?method=volume')['assessment_count'] == 1
    # The Python history and the inbox notifications read the same row.
    assert [row['usable'] for row in m1.controversy.history(READER)] == [False]
    assert [len(owner.notifications(READER)) for owner in (m1.controversy, m1.volume)] == [1, 1]
    with m1.db.connect() as connection:
        row = connection.execute('SELECT jsonb_array_length(judgments) AS n,support_purged FROM monitoring_semantic_assessments').fetchone()
    assert (row['n'], row['support_purged']) == (10, False)


@pytest.mark.parametrize('damage', DAMAGE.values(), ids=DAMAGE)
def test_e38_e40_a_damaged_policy_and_settings(m1, pair, damage):
    set_stored(m1.db, 'monitoring_source_policies', 'document', damage, {'context_id': 'offline-x'})
    before = digest(m1.db)
    [policy] = m1.data('/topics')['policies']
    assert policy == {'context_id': 'offline-x', 'version': 1, **dict.fromkeys(('can_process', 'can_display', 'can_retain', 'revoked', 'expires_at'), UNREADABLE)}
    members = m1.data('/windows/' + pair[0])['members']
    assert len(members) == 2
    member = members[0]
    assert (member['state'], member['body']) == ('permission_denied', None) and digest(m1.db) == before
    with m1.db.connect() as connection:
        topic = connection.execute('SELECT id FROM monitoring_topics').fetchone()['id']
    set_stored(m1.db, 'monitoring_topic_revisions', 'document', damage, {'topic_id': topic})
    data = m1.data('/topics/cushion')
    assert data['current']['settings'] == data['policy'] == UNREADABLE and data['current']['version'] == 1
    topics = m1.data('/topics')['topics']
    assert data['activation_blockers'] == ['monitoring_state_unreadable'] and len(topics) == 1 and topics[0]['query'] == UNREADABLE
    assert m1.data('/windows/' + pair[0])['configuration'] == UNREADABLE


@pytest.mark.parametrize('damage', DAMAGE.values(), ids=DAMAGE)
@pytest.mark.parametrize('column, field', [('method', 'method_document'), ('configuration', 'configuration'), ('limitations', 'limitations'),
                                           ('judgments', 'judgments'), ('usage', 'usage')])
def test_e38_a_damaged_controversy_document(m1, pair, column, field, damage):
    saved = m1.judge(pair[1])
    path = '/assessments/controversy/' + saved['assessment_id']
    before = m1.data(path)
    set_stored(m1.db, 'monitoring_semantic_assessments', column, damage, {'id': saved['assessment_id']})
    derived = {'method': ('limitations', 'usable', 'judgments', 'judgment_count', 'position_counts'), 'judgments': ('judgment_count', 'position_counts')}.get(column, ())
    after = m1.data(path)
    if damage in ('[]', 'null') and column in ('limitations', 'judgments', 'usage'):
        return                                  # `[]` is a valid list, and null is the stored value of an absent usage
    assert only(before, after, field, *derived, 'result_statement')[0] == UNREADABLE
    assert m1.data('/assessments?method=controversy')['assessment_count'] == 1


def test_e38_controls_the_deepest_and_longest_readable_values(m1, pair):
    with m1.db.connect() as connection:
        # The producer of the window is `save_live_window` (`pair`); the two extra keys are made by the test.
        connection.execute("UPDATE monitoring_windows SET coverage=coverage||jsonb_build_object('extra',%s::jsonb) WHERE id=%s", ('[' * 31 + ']' * 31, pair[1]))
        connection.execute("UPDATE monitoring_windows SET acquisition=acquisition||jsonb_build_object('extra',%s::jsonb) WHERE id=%s", (TAMPER_VALUES['digits_4300'], pair[1]))
    data = m1.data('/windows/' + pair[1])
    assert data['coverage']['scanned_records'] == 10 and data['sample_class'] == 'saturated_sample' and data['acquisition']['requests'] == 1


@pytest.mark.parametrize('stored', ['"false"', '0', 'null', None])
def test_e42_a_sample_kind_needs_a_boolean(m1, pair, stored):
    with m1.db.connect() as connection:
        if stored is None:
            # The producer of the window is `save_live_window` (`pair`); the changed flag is made by the test.
            connection.execute("UPDATE monitoring_windows SET acquisition=acquisition-'synthetic' WHERE id=%s", (pair[1],))
        else:
            connection.execute("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}',%s::jsonb) WHERE id=%s", (stored, pair[1]))
    assert m1.data('/windows/' + pair[1])['sample_kind'] == UNREADABLE


@pytest.mark.parametrize('value', [2_147_483_647, -1])
def test_e44_a_version_that_names_no_revision(m1, value):
    m1.receipt('/topics/cushion/activation', {'first_window_end': ELEVEN, 'confirmed': True}, head=1)
    with m1.db.connect() as connection:
        connection.execute('ALTER TABLE monitoring_topics DROP CONSTRAINT IF EXISTS monitoring_topics_version_check')
        connection.execute('ALTER TABLE monitoring_poll_activations DROP CONSTRAINT IF EXISTS monitoring_poll_activations_topic_version_check')
        # The producers are `RecentMonitoring.configure` and `RecentPolling.activate`; the version is made by the test.
        connection.execute('UPDATE monitoring_topics SET version=%s', (value,))
        connection.execute('UPDATE monitoring_poll_activations SET topic_version=%s', (value,))
    body = m1.get('/topics/cushion')
    shown = UNREADABLE if value < 1 else value
    assert len(body['data']['activations']) == 1
    assert body['data']['version'] == body['data']['activations'][0]['topic_version'] == shown and body['data']['current'] == UNREADABLE
    assert 'activate_topic' not in body['allowed_actions']


def test_e149_a_changed_sentence_shows_no_text(m1, pair):
    saved = m1.assess(pair[1], pair[0])
    path = '/assessments/volume/' + saved['assessment_id']
    set_stored(m1.db, 'monitoring_windows', 'coverage', json.dumps({**m1.recent.read_window(pair[1], OPERATOR)['coverage'], 'limits': 'Another sentence.'}), {'id': pair[1]})
    assert m1.data('/windows/' + pair[1])['coverage']['limits'] == UNREADABLE
    stored = m1.recent and m1.volume.read_assessment(saved['assessment_id'], OPERATOR)['method']
    for change in ({'metric': 'Another sentence.'}, {'uncertainty': json.loads(TEXT_V1)['uncertainty']}):
        set_stored(m1.db, 'monitoring_volume_assessments', 'method', json.dumps({**stored, **change}), {'id': saved['assessment_id']})
        [name] = change
        data = m1.data(path)
        assert data['method_document'][name] == UNREADABLE and list(data['method_document'].values()).count(UNREADABLE) == 1
        assert (data['result_statement']['uncertainty'] == UNREADABLE) == (name == 'uncertainty')


# --- Size ------------------------------------------------------------------------------------

@pytest.mark.parametrize('limit', [100, 25, 1])
def test_e24_the_largest_window_page_fits_and_the_pages_give_each_member(stack, tmp_path, limit):
    m1 = M1(live_topic(stack, tmp_path, max_records=100))
    window = save_live_window(m1.recent, OPERATOR, BASELINE_END, reply=live_reply([x_post(1, '2026-10-28T07:30:00Z')]))
    copy_rows(m1.db, 'recent_x_observations', 99, "jsonb_build_object('id',gen_random_uuid(),'capture_key',gen_random_uuid()::text,'capture_id','c'||n,'native_id',(1000+n)::text)")
    with m1.db.connect() as connection:
        # The producer of the copied capture and of its member row is `save_live_window`; the longest text and the member rows of the copies are made by the test.
        connection.execute("UPDATE recent_x_observations SET body=jsonb_set(body,'{text}',to_jsonb(repeat(chr(1),4096)))")
        connection.execute('INSERT INTO monitoring_window_members SELECT %s,id FROM recent_x_observations ON CONFLICT DO NOTHING', (window,))
    items, sizes = m1.follow('/windows/' + window, 'members', limit=limit)
    assert len(items) == len({row['observation_id'] for row in items}) == 100 and max(sizes) <= limit
    assert all(row['body']['text'] == '\x01' * 4096 for row in items) and (limit < 100 or len(sizes) > 1)


def test_e25_the_largest_revisions_keep_their_versions(m1):
    for head in range(1, 100):
        assert m1.configure(head=head)[0] == 200
    with m1.db.connect() as connection:
        # The producer of the revisions is `RecentMonitoring.configure`; the longest values are made by the test.
        connection.execute("UPDATE monitoring_topic_revisions SET document=document||jsonb_build_object('query',repeat(chr(1),200),'source_policy_id',repeat(chr(1),100000))")
    data = m1.data('/topics/cushion')
    assert data['revision_count'] == len(data['revisions']) == 100 and [row['version'] for row in data['revisions']] == list(range(100, 0, -1))


def test_e26_twenty_longest_excerpts_fit(stack, tmp_path):
    m1 = M1(live_topic(stack, tmp_path))
    records = [x_post(index, '2026-10-28T07:30:00Z', 'cushion' + '\x01' * 293) for index in range(1, 11)]
    window = save_live_window(m1.recent, OPERATOR, BASELINE_END, reply=live_reply(records))
    data = m1.data('/assessments/controversy/' + m1.judge(window)['assessment_id'])
    assert len(data['judgments']) == 10 and data['judgments'][0]['excerpt'] == 'cushion' + '\x01' * 293


def test_a_missing_store_is_an_unavailable_read_and_an_unknown_record_is_not_found(m1):
    unknown = '11111111-2222-4333-8444-555555555555'
    assert m1.error('/topics/absent') == (404, 'monitoring_topic_not_found') == m1.error('/topics/absent/windows') == m1.error('/topics/absent/captures')
    assert m1.error('/windows/' + unknown) == (404, 'monitoring_window_not_found')
    assert m1.error('/captures/' + unknown) == (404, 'recent_x_observation_not_found')
    assert m1.error('/assessments/volume/' + unknown) == (404, 'monitoring_assessment_not_found')
    assert m1.error('/assessments/controversy/' + unknown) == (404, 'monitoring_semantic_assessment_not_found')
    assert m1.error('/snapshots') == (503, None)
