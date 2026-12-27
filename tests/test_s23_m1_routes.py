"""S23 AC9 and AC9a: the M1 reads MR1, MR2, MR7 and MR8 and the command MC7 of the engagement method (real PostgreSQL).

Each test calls the real M1 routes through `ApiRouter` (the `M1` helper of S20) over the real
engagement owner. Windows come from `RecentMonitoring.poll` (offline) and from the S19 shared
live-shaped builder. Each SQL change names the producer of the row that it changes.
"""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
import uuid
from dataclasses import replace
from datetime import timedelta

import pytest

from s20_support import M1, UNREADABLE
from s23_support import AUTOMATION, D, D_FIELDS, F_DETECTION as DETECTION_LIKES, Engagement, Post, support_ids_of
from smi_ingestion.evidence import EvidenceError
from smi_monitoring.engagement import LIVE_PAGE, V1
from smi_monitoring.engagement import codes as engagement_codes
from smi_monitoring.recent import RecentMonitoring
from smi_review.monitoring_reads import RECEIPT_KEYS
from support.clock import Clock
from test_recent_monitoring import OPERATOR, POLICY, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
MISSING = '00000000-0000-4000-8000-000000000001'
UPPER = 'ABCDEF01-0000-4000-8000-00000000000A'
ENGAGEMENT_ROW_KEYS = {'assessment_id', 'alert_id', 'outcome', 'status', 'reason', 'current_support', 'method_version', 'limitations', 'window_id',
                       'baseline_window_id', 'recorded_by', 'actor_kind', 'recorded_at'}
STATEMENT_KEYS = ('decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence', 'uncertainty',
                  'freshness', 'limits')


def pair(detection, baseline):
    return {'detection_window_id': detection, 'baseline_window_id': baseline}


def m1_of(env, *, version=LIVE_PAGE, definition=D, **options):
    """The M1 routes over the recent owner of `env`, with an engagement owner of `version` and `definition`."""
    m1 = M1(env.recent)
    m1.engagement = env.owner(definition=definition, version=version, **options)
    return m1


def assess(m1, detection, baseline, **options):
    return m1.receipt('/assessments/engagement', pair(detection, baseline), **options)


def refused(m1, env, payload, **options):
    """Return `(status, reason)` of one refused MC7 and prove that no M1 or engagement row changed."""
    before = env.table_rows()
    result = m1.refusal('/assessments/engagement', payload, **options)
    assert env.table_rows() == before
    return result


@pytest.fixture
def env(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    env.b, env.w = env.fixture_f()
    return env


# MC7 (AC9).

def test_e59_e60_the_receipt_and_its_replay(env):
    m1 = m1_of(env)
    request = str(uuid.uuid4())
    receipt = assess(m1, env.w, env.b, request_id=request)
    assert tuple(receipt) == RECEIPT_KEYS and len(receipt) == 8
    assert receipt['status'] == 'assessed' and receipt['outcome'] == 'significant_change' and receipt['window_id'] == env.w
    assert str(uuid.UUID(receipt['alert_id'])) == receipt['alert_id'] and str(uuid.UUID(receipt['assessment_id'])) == receipt['assessment_id']
    assert (receipt['topic_key'], receipt['version'], receipt['activation_id']) == (None, None, None)
    replay = assess(m1, env.w, env.b, request_id=request)
    assert replay == {**receipt, 'status': 'duplicate'}
    assert env.table_rows() == {'monitoring_engagement_assessments': 1, 'monitoring_engagement_requests': 1, 'monitoring_engagement_alerts': 1}
    # The owner request ID is `m1:engagement:` and the request ID.
    assert [row['request_id'] for row in env.rows('SELECT request_id FROM monitoring_engagement_requests')] == ['m1:engagement:' + request]


def test_e59_variant_a_null_baseline_and_a_no_change_receipt(env):
    m1 = m1_of(env)
    alone = assess(m1, env.w, None)
    assert (alone['status'], alone['outcome'], alone['alert_id']) == ('assessed', 'not_assessable', None)
    quiet = env.window('08:00', env.posts(DETECTION_LIKES, first=201))
    assert (assess(m1, quiet, env.w)['outcome'], env.table_rows()['monitoring_engagement_alerts']) == ('no_change', 0)


@pytest.mark.parametrize('payload, options', [
    ('valid', {'request_id': 'a\x00b'}),
    ({'metric': 'like_count'}, {}),
    ({'detection_window_id': 7}, {}),
    ({'baseline_window_id': 7}, {}),
    ({'baseline_window_id': True}, {}),
    ({'detection_window_id': None}, {}),
], ids=['e53-u0000', 'e54-extra-key', 'e55-number', 'e55-baseline-number', 'e55-baseline-bool', 'e55-null-detection'])
def test_e53_e54_e55_each_envelope_and_type_refusal_equals_mc5(env, payload, options):
    m1 = m1_of(env)
    body = pair(env.w, env.b) | ({} if payload == 'valid' else payload)
    volume = m1.refusal('/assessments/volume', body, **options)
    assert volume[0] == 400
    assert refused(m1, env, body, **options) == volume


@pytest.mark.parametrize('detection, baseline', [
    ('ABC', None), (UPPER, None), (None, 'ABC'), (None, UPPER), ('{' + MISSING + '}', None), (MISSING.replace('-', ''), None)],
    ids=['e56-detection', 'e57-detection-upper', 'e56-baseline', 'e57-baseline-upper', 'braces', 'no-hyphens'])
def test_e56_e57_a_window_id_that_is_not_a_canonical_uuid(env, detection, baseline):
    m1 = m1_of(env)
    body = pair(detection or env.w, baseline)
    assert refused(m1, env, body) == (400, 'invalid_monitoring_window_id')
    assert m1.refusal('/assessments/volume', body) == (400, 'invalid_monitoring_window_id')


def test_e58_an_unconfigured_owner_and_no_owner_refuse_with_503(env):
    m1 = m1_of(env, definition=None)
    assert refused(m1, env, pair(env.w, env.b)) == (503, 'engagement_definition_unconfigured')
    m1.engagement = None
    assert refused(m1, env, pair(env.w, env.b)) == (503, 'engagement_definition_unconfigured')
    status, body = m1.post('/assessments/engagement', pair(env.w, env.b))
    assert status == 503 and body.get('receipt') is None and body['error']['code'] == 'configuration_required'
    assert env.table_rows()['monitoring_engagement_assessments'] == 0


def test_e135_an_unknown_or_foreign_window_is_404_also_for_a_replay(env, stack):
    m1 = m1_of(env)
    request = str(uuid.uuid4())
    assert refused(m1, env, pair(MISSING, env.b), request_id=request) == (404, 'monitoring_window_not_found')
    assert refused(m1, env, pair(env.w, MISSING), request_id=request) == (404, 'monitoring_window_not_found')
    assert refused(m1, env, pair(MISSING, env.b), request_id=request) == (404, 'monitoring_window_not_found')
    other_actor = OPERATOR.__class__('other', 'monitoring-operator', 'human')
    other = RecentMonitoring(stack[0], 'other', route=env.recent.route, operators=frozenset({other_actor.actor_id}), clock=env.clock)
    other.set_policy(POLICY, other_actor, expected_version=0)
    other.configure('cushion', env.settings, other_actor, expected_version=0, request_id='other-topic')
    foreign = other.poll('cushion', '2026-10-28T07:00:00+00:00', other_actor)['window_id']
    assert refused(m1, env, pair(foreign, env.b)) == (404, 'monitoring_window_not_found')
    assert refused(m1, env, pair(env.w, foreign)) == (404, 'monitoring_window_not_found')
    assert env.table_rows() == {'monitoring_engagement_assessments': 0, 'monitoring_engagement_requests': 0, 'monitoring_engagement_alerts': 0}


def test_e147_one_request_uuid_names_one_row_of_each_command(env):
    m1 = m1_of(env)
    request = str(uuid.uuid4())
    assert m1.assess(env.w, env.b, request_id=request)['status'] == 'assessed'
    assert m1.judge(env.w, request_id=request)['status'] == 'assessed'
    assert assess(m1, env.w, env.b, request_id=request)['status'] == 'assessed'
    status, body = m1.post('/assessments/engagement', pair(env.w, None), request_id=request.upper())
    assert status == 400 and env.table_rows()['monitoring_engagement_requests'] == 1, body
    with pytest.raises(EvidenceError) as raised:
        m1.engagement.assess(env.w, None, OPERATOR, request_id='m1:engagement:' + request)
    assert raised.value.code == 'detection_request_conflict'


def _threads(*calls):
    barrier = threading.Barrier(len(calls))

    def run(call):
        barrier.wait(timeout=30)
        return call()

    # The pool re-raises the error of a thread in this thread.
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        futures = [pool.submit(run, call) for call in calls]
        return [future.result(timeout=60) for future in futures]


def test_e148_mc7_and_the_runtime_at_once_give_one_assessment(env):
    m1 = m1_of(env, automations=frozenset({AUTOMATION.actor_id}))
    runtime = f'runtime-engagement:{LIVE_PAGE}:{env.w}:{env.b}'
    command, owner = _threads(lambda: m1.post('/assessments/engagement', pair(env.w, env.b)),
                              lambda: m1.engagement.assess_with_disposition(env.w, env.b, AUTOMATION, request_id=runtime))
    status, body = command
    assert status == 200, body
    assert sorted([body['data']['status'], owner['status']]) == ['assessed', 'duplicate']
    assert body['data']['assessment_id'] == owner['assessment']['assessment_id'] and body['data']['alert_id'] == owner['assessment']['alert_id']
    assert env.table_rows() == {'monitoring_engagement_assessments': 1, 'monitoring_engagement_requests': 2, 'monitoring_engagement_alerts': 1}


def test_e148_one_request_uuid_with_two_bodies_at_once(env):
    m1 = m1_of(env)
    other = env.window('08:00', env.posts((1, 2, 3), first=301))
    request = str(uuid.uuid4())
    replies = _threads(lambda: m1.post('/assessments/engagement', pair(env.w, env.b), request_id=request),
                       lambda: m1.post('/assessments/engagement', pair(env.w, other), request_id=request))
    statuses = sorted((status, body['data']['status'] if status == 200 else body['error']['reason']) for status, body in replies)
    assert statuses == [(200, 'assessed'), (409, 'detection_request_conflict')]
    assert env.table_rows()['monitoring_engagement_requests'] == 1


# MR1 and MR2 (AC9).

def test_e71_mr1_and_mr2_with_the_configured_definition(env):
    m1 = m1_of(env)
    expected = {'version': LIVE_PAGE, 'definition': D_FIELDS, 'state': 'ready', 'reason': None}
    assert m1.data('/topics')['methods']['engagement'] == expected
    topic = m1.get('/topics/cushion')
    assert topic['data']['methods']['engagement'] == expected
    actions = topic['allowed_actions']
    assert actions[actions.index('assess_volume') + 1] == 'assess_engagement'
    assert list(m1.data('/topics')['methods']) == ['volume', 'controversy', 'engagement', 'semantic_shift']
    # The owner version shows as configured.
    assert m1_of(env, version=V1).data('/topics')['methods']['engagement']['version'] == V1


@pytest.mark.parametrize('owner', ['unconfigured', 'none'])
def test_e72_no_definition_is_unconfigured_and_offers_no_command(env, owner):
    m1 = m1_of(env, definition=None)
    if owner == 'none':
        m1.engagement = None
    expected = {'version': LIVE_PAGE, 'definition': None, 'state': 'unconfigured', 'reason': 'engagement_definition_unconfigured'}
    assert m1.data('/topics')['methods']['engagement'] == expected
    topic = m1.get('/topics/cushion')
    assert topic['data']['methods']['engagement'] == expected and 'assess_engagement' not in topic['allowed_actions']
    assert 'assess_volume' in topic['allowed_actions']


def test_e72_variant_ready_without_the_tables_and_a_reader_offer_no_command(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    m1 = M1(env.recent)
    m1.engagement = env.owner(migrate=False, version=LIVE_PAGE)
    topic = m1.get('/topics/cushion')
    assert topic['data']['methods']['engagement']['state'] == 'ready' and 'assess_engagement' not in topic['allowed_actions']
    m1.engagement.migrate()
    assert 'assess_engagement' in m1.get('/topics/cushion')['allowed_actions']
    reader = M1(env.recent, operator=False)
    reader.engagement = m1.engagement
    assert reader.get('/topics/cushion')['allowed_actions'] == []


# MR7 (AC9).

def _six_windows(env):
    """Return the six windows of `env`: fixture F and four more windows of three posts each."""
    more = [env.window(f'{hour:02d}:00', env.posts((1, 2, 3), first=100 * hour)) for hour in range(8, 12)]
    return [env.b, env.w, *more]


def test_e61_thirty_rows_in_pages_of_ten(env):
    m1 = m1_of(env)
    windows = _six_windows(env)
    pairs = [(d, b) for d in windows for b in windows if d != b]
    assert len(pairs) == 30
    for index, (detection, baseline) in enumerate(pairs):
        m1.engagement.assess(detection, baseline, OPERATOR, request_id=f'e61-{index}')
    rows, sizes = m1.follow('/assessments', 'assessments', method='engagement', limit=10)
    assert sizes == [10, 10, 10] and len({row['assessment_id'] for row in rows}) == 30
    assert all(set(row) == ENGAGEMENT_ROW_KEYS for row in rows)
    assert {(row['window_id'], row['baseline_window_id']) for row in rows} == set(pairs)
    assert {row['method_version'] for row in rows} == {LIVE_PAGE} and {row['status'] for row in rows} == {None}
    first = m1.data('/assessments?method=engagement&limit=1')
    assert (first['method'], first['topic_key'], first['assessment_count']) == ('engagement', None, 30)
    assert m1.data('/assessments?method=engagement&topic=cushion')['assessment_count'] == 30
    # The installed row keys of the volume history.
    m1.assess(env.w, env.b)
    assert set(m1.data('/assessments?method=volume')['assessments'][0]) == ENGAGEMENT_ROW_KEYS


def test_e62_the_cursor_holds_no_stored_value(env):
    m1 = m1_of(env)
    windows = _six_windows(env)
    for index, detection in enumerate(windows):
        m1.engagement.assess(detection, None, OPERATOR, request_id=f'e62-{index}')
    page = m1.data('/assessments?method=engagement&limit=3')
    last = page['assessments'][-1]['assessment_id']
    # The producer of the row is `EngagementAlerts.assess`; the test writes the stored limitations.
    assert env.sql("UPDATE monitoring_engagement_assessments SET limitations='\"x\"'::jsonb WHERE id=%s", last) == 1
    second = m1.data('/assessments?method=engagement&limit=3&cursor=' + page['next_cursor'])
    assert len(second['assessments']) == 3 and second['next_cursor'] is None
    assert not {row['assessment_id'] for row in second['assessments']} & {row['assessment_id'] for row in page['assessments']}
    again = m1.data('/assessments?method=engagement&limit=3')
    assert again['assessments'][-1]['limitations'] == UNREADABLE


@pytest.mark.parametrize('stored', ['"x"', '[' * 10000 + ']' * 10000], ids=['text', 'deep'])
def test_e63_a_damaged_limitations_list_is_unreadable_in_its_key(env, stored):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the row is `EngagementAlerts.assess`; the test writes the stored limitations.
    env.sql('UPDATE monitoring_engagement_assessments SET limitations=%s::jsonb', stored)
    [row] = m1.data('/assessments?method=engagement')['assessments']
    assert row['limitations'] == UNREADABLE and row['assessment_id'] == saved['assessment_id'] and row['outcome'] == 'significant_change'
    detail = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert detail['limitations'] == UNREADABLE and detail['comparison'] is None


# MR8 (AC9, AC6).

def test_e67_e68_an_unknown_malformed_or_volume_id_is_404(env):
    m1 = m1_of(env)
    volume = m1.assess(env.w, env.b)['assessment_id']
    engagement = assess(m1, env.w, env.b)['assessment_id']
    for identity in (MISSING, volume, 'x', engagement.upper()):
        assert m1.error('/assessments/engagement/' + identity) == (404, 'monitoring_assessment_not_found'), identity
    assert m1.error('/assessments/volume/' + engagement) == (404, 'monitoring_assessment_not_found')
    assert m1.error('/assessments/controversy/' + engagement) == (404, 'monitoring_semantic_assessment_not_found')
    assert m1.error('/assessments?method=engagements') == (404, 'monitoring_assessment_not_found')


def test_mr8_the_body_of_an_assessed_pair(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    body = m1.get('/assessments/engagement/' + saved['assessment_id'])
    data = body['data']
    assert body['content_state'] == 'governed' and body['frontier'] is not None and 'recent_x' in json.dumps(body['frontier'])
    assert set(data) == {'assessment_id', 'method', 'alert_id', 'notification_id', 'outcome', 'current_support', 'limitations', 'method_document',
                         'windows', 'recorded_by', 'actor_kind', 'recorded_at', 'comparison', 'result_statement'}
    assert (data['method'], data['outcome'], data['current_support'], data['limitations']) == ('engagement', 'significant_change', 'available', [])
    assert data['method_document'] == {'name': 'matched_age_native_engagement', 'version': LIVE_PAGE, 'definition': D_FIELDS,
                                       'significance': 'configured_threshold_signal', 'uncertainty': 'sample_not_population'}
    comparison = data['comparison']
    assert {key: comparison[key] for key in ('statistic', 'metric', 'unit', 'age_basis', 'label', 'increase', 'ratio')} == {
        'statistic': 'median', 'metric': 'like_count', 'unit': 'likes', 'age_basis': 'measured', 'label': 'matched_age', 'increase': 12, 'ratio': 5}
    assert {key: comparison['baseline'][key] for key in ('value', 'sample', 'missing', 'out_of_band', 'median_age_seconds')} == {
        'value': 3, 'sample': 5, 'missing': 0, 'out_of_band': 0, 'median_age_seconds': 3600}
    assert comparison['detection']['value'] == 15 and comparison['detection']['sample'] == 5
    support_ids_of(env, env.b, comparison['baseline'])
    support_ids_of(env, env.w, comparison['detection'])
    assert set(data['windows']) == {'baseline', 'detection'} and data['windows']['detection']['window_id'] == env.w
    assert tuple(data['result_statement']) == STATEMENT_KEYS


@pytest.mark.parametrize('stored', ['true', '{}', '9' * 5000], ids=['true', 'empty', 'long-number'])
def test_e64_an_unreadable_method_document(env, stored):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the row is `EngagementAlerts.assess`; the test writes the stored method document.
    env.sql('UPDATE monitoring_engagement_assessments SET method=%s::jsonb', stored)
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert data['method_document'] == UNREADABLE and data['comparison'] is None
    statement = data['result_statement']
    assert statement['method_versions'] == {'code': 'method_version_unsupported', 'data': {'version': UNREADABLE}}
    assert statement['uncertainty'] == UNREADABLE
    assert statement['population']['data'] == {'topic_key': 'cushion', 'reference_age_seconds': UNREADABLE, 'age_tolerance_seconds': UNREADABLE}
    assert statement['freshness']['code'] == 'measured'
    assert m1.data('/assessments?method=engagement')['assessments'][0]['method_version'] == UNREADABLE


METHOD_FIELD_DAMAGE = [(field, value) for field in ('name', 'significance', 'uncertainty') for value in ('false', 'null', '[]', '{}', '"unknown-code"', None)]


@pytest.mark.parametrize('field, value', METHOD_FIELD_DAMAGE, ids=[f'{field}-{value or "absent"}' for field, value in METHOD_FIELD_DAMAGE])
def test_e64_an_unreadable_method_field_withholds_the_comparison(env, field, value):
    # S23-r1 C2: each field of the pinned method document of AC4 decides the comparison (AC6).
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    control = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert (control['comparison']['baseline']['value'], control['comparison']['detection']['value']) == (3, 15)
    # The producer of the row is `EngagementAlerts.assess`; the test writes one field of the stored method document.
    if value is None:
        env.sql('UPDATE monitoring_engagement_assessments SET method=method-%s', field)
    else:
        env.sql('UPDATE monitoring_engagement_assessments SET method=jsonb_set(method,ARRAY[%s],%s::jsonb)', field, value)
    status, body = m1._send('GET', '/assessments/engagement/' + saved['assessment_id'])
    data = body['data']
    assert status == 200 and data['method_document'] == {**control['method_document'], field: UNREADABLE}
    assert (data['comparison'], data['outcome'], data['current_support']) == (None, 'significant_change', 'available')
    assert data['limitations'] == [] and data['result_statement']['evidence']['code'] == 'counts_unavailable'
    [notice] = m1.engagement.notifications(OPERATOR)
    assert notice['message'] == 'Retained X engagement alert. Current support unavailable; no current engagement claim.'


@pytest.mark.parametrize('key, value', [('reference_age_seconds', '"3600"'), ('reference_age_seconds', '0'), ('age_tolerance_seconds', '3601'),
                                        ('minimum_ratio', '1'), ('metric', '"view_count"'), ('missing_value_policy', '"drop"'),
                                        ('minimum_sample_posts', '0'), ('reference_age_seconds', '3600.0')])
def test_e65_e154_a_refused_stored_definition_is_unreadable_in_its_key(env, key, value):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the row is `EngagementAlerts.assess`; the test writes one field of the pinned definition.
    env.sql("UPDATE monitoring_engagement_assessments SET method=jsonb_set(method,ARRAY['definition',%s],%s::jsonb)", key, value)
    status, body = m1._send('GET', '/assessments/engagement/' + saved['assessment_id'])
    data = body['data']
    assert status == 200 and data['method_document']['definition'] == UNREADABLE and data['comparison'] is None
    assert data['method_document']['version'] == LIVE_PAGE and data['method_document']['name'] == 'matched_age_native_engagement'
    assert data['result_statement']['population']['data']['reference_age_seconds'] == UNREADABLE
    assert m1._send('GET', '/assessments?method=engagement')[0] == 200


def test_e66_a_changed_input_digest(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the row is `EngagementAlerts.assess`; the test writes the stored digest.
    env.sql("UPDATE monitoring_engagement_assessments SET input_digest='z'")
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert data['limitations'] == ['assessment_input_changed'] and data['comparison'] is None and data['current_support'] == 'available'


def test_e97_e100_each_owner_code_and_an_unknown_code_arrive_unchanged(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    stored = sorted({*engagement_codes.ENGAGEMENT_LIMITATIONS, 'zzz_unknown'})
    # The producer of the row is `EngagementAlerts.assess`; the test writes each code into the stored list.
    env.sql('UPDATE monitoring_engagement_assessments SET limitations=%s::jsonb', json.dumps(stored))
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert data['limitations'] == stored and data['result_statement']['limits'] == {'code': 'listed', 'data': {'limitations': stored}}
    assert m1.data('/assessments?method=engagement')['assessments'][0]['limitations'] == stored


def test_e69_the_largest_body_fits_the_reply_without_a_cut(stack, tmp_path):
    key = 'k' * 80
    env = Engagement(stack, tmp_path, topic_key=key)
    b = env.window('06:00', [Post(str(index), index) for index in range(1, 101)], topic=key)
    w = env.window('07:00', [Post(str(1000 + index), 1000 + index) for index in range(1, 101)], topic=key)
    m1 = m1_of(env)
    saved = assess(m1, w, b)
    status, body = m1._send('GET', '/assessments/engagement/' + saved['assessment_id'])
    size = len(json.dumps(body, ensure_ascii=False).encode())
    assert status == 200 and size <= 1_048_576
    comparison = body['data']['comparison']
    assert len(support_ids_of(env, b, comparison['baseline'])) == 100 and len(support_ids_of(env, w, comparison['detection'])) == 100
    assert body['data']['windows']['detection']['topic_key'] == key


@pytest.mark.parametrize('offset', [-0.01, -1, 1], ids=['10ms-behind', '1s-behind', '1s-ahead'])
def test_e70_a_process_clock_beside_the_database_clock_stays_governed(env, offset):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the captures is `RecentMonitoring.poll`; the test moves their retention end after the read times.
    env.sql("UPDATE recent_x_observations SET retain_until='2999-01-01T00:00:00Z'")
    database = env.rows('SELECT now() AS now')[0]['now']
    env.recent.clock = Clock(database + timedelta(seconds=offset))
    body = m1.get('/assessments/engagement/' + saved['assessment_id'])
    assert body['content_state'] == 'governed' and body['data']['comparison'] is not None and body['data']['current_support'] == 'available'


def test_e84_a_withdrawn_counted_capture_withholds_the_comparison_and_the_notification(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    env.recent.withdraw('101', OPERATOR)
    body = m1.get('/assessments/engagement/' + saved['assessment_id'])
    data = body['data']
    assert body['content_state'] == 'governed'
    assert (data['current_support'], data['comparison'], data['outcome']) == ('unavailable', None, 'significant_change')
    assert data['limitations'] == ['source_support_unavailable']
    assert data['result_statement']['decision'] == {'code': 'support_unavailable', 'data': {'outcome': 'significant_change'}}
    [notice] = m1.engagement.notifications(OPERATOR)
    assert notice['current_support'] == 'unavailable' and notice['alert_id'] == saved['alert_id']


def test_e136_display_denial_stores_the_real_outcome_and_withholds_the_comparison(env):
    env.recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    assert saved['outcome'] == 'significant_change'
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert (data['current_support'], data['comparison'], data['outcome']) == ('unavailable', None, 'significant_change')


def test_e137_a_withdrawn_out_of_band_post_withholds_the_comparison(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((1, 2, 3, 4, 100), first=1))
    w = env.window('07:00', [*env.posts(DETECTION_LIKES, first=101), Post('201', 50, age=5000), Post('202', 60, age=5000)])
    m1 = m1_of(env)
    saved = assess(m1, w, b)
    before = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert before['comparison']['detection']['out_of_band'] == 2
    env.recent.withdraw('201', OPERATOR)
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert (data['current_support'], data['comparison']) == ('unavailable', None)


def test_e149_a_policy_expiry_by_the_recent_clock(env):
    env.recent.set_policy({**POLICY, 'expires_at': (env.clock.at + timedelta(seconds=1)).isoformat()}, OPERATOR, expected_version=1)
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    before = m1.get('/assessments/engagement/' + saved['assessment_id'])
    assert before['content_state'] == 'governed' and before['data']['comparison'] is not None
    env.clock.advance(seconds=2)
    m1.engagement = env.owner(definition=replace(D, minimum_increase=6), version=LIVE_PAGE)
    later = assess(m1, env.w, env.b)
    assert later['outcome'] == 'not_assessable'
    assert m1.data('/assessments/engagement/' + later['assessment_id'])['limitations'] == ['source_support_unavailable']
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert (data['current_support'], data['comparison']) == ('unavailable', None)


def test_e149_a_past_retention_end_withholds_the_comparison(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the capture is `RecentMonitoring.poll`; the test moves its retention end before the clock.
    env.sql("UPDATE recent_x_observations SET retain_until=%s WHERE native_id='104'", env.clock.at - timedelta(seconds=1))
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert (data['current_support'], data['comparison']) == ('unavailable', None)


def test_e127_the_number_form_in_mr8(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((2, 3), first=1))
    w = env.window('07:00', env.posts((4, 6), first=101))
    m1 = m1_of(env, definition=replace(D, minimum_sample_posts=2))
    saved = assess(m1, w, b)
    status, raw = m1._send('GET', '/assessments/engagement/' + saved['assessment_id'])
    comparison = raw['data']['comparison']
    assert status == 200 and comparison['baseline']['value'] == 2.5 and type(comparison['baseline']['value']) is float
    assert comparison['detection']['value'] == 5 and type(comparison['detection']['value']) is int
    assert comparison['increase'] == 2.5 and comparison['ratio'] == 2 and type(comparison['ratio']) is int
    assert comparison['detection']['median_age_seconds'] == 3600


def test_d11_the_maximum_ratio_reads_in_mr8(stack, tmp_path):
    # S23-D11: the MR8 `ratio` reader admits 0 to 2×10^15, the maximum ratio of half-integer medians; `value` keeps 0 to 10^15.
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((0, 1), first=1))
    w = env.window('07:00', env.posts((10**15, 10**15), first=101))
    m1 = m1_of(env, definition=replace(D, minimum_sample_posts=2))
    saved = assess(m1, w, b)
    status, raw = m1._send('GET', '/assessments/engagement/' + saved['assessment_id'])
    comparison = raw['data']['comparison']
    assert status == 200 and raw['data']['outcome'] == 'significant_change'
    assert (comparison['baseline']['value'], comparison['detection']['value']) == (0.5, 10**15)
    assert comparison['ratio'] == 2 * 10**15 and type(comparison['ratio']) is int
    from smi_review.monitoring_reads import engagement_comparison
    for ratio, read in ((2 * 10**15, 2 * 10**15), (2e15, 2e15), (2 * 10**15 + 1, UNREADABLE), (-1, UNREADABLE), (float('inf'), UNREADABLE)):
        assert engagement_comparison({**comparison, 'ratio': ratio})['ratio'] == read, ratio
    side = {**comparison['detection'], 'value': 1.5e15}
    assert engagement_comparison({**comparison, 'detection': side})['detection']['value'] == UNREADABLE


# Engagement damage through the routes (AC3, AC6; G3 to G7): MC7 409 with no row, MR8 200 with a null comparison, never 503.

DAMAGE = [
    ("UPDATE recent_x_observations SET metric_measured_at=%s::timestamptz WHERE native_id='101'", '9999-12-31T23:59:59-05:00'),
    ("UPDATE recent_x_observations SET metric_measured_at=%s::timestamptz WHERE native_id='101'", '0001-01-01T00:00:00+05:00'),
    *[("UPDATE recent_x_observations SET body=jsonb_set(body,'{metrics,like_count}',%s::jsonb) WHERE native_id='101'", value)
      for value in ('10000000000000000', '"5"', '-1', '1e400', '9' * 5000, 'true', 'null', '5.0', '2.5', '[5]', '{}', '1000000000000001')],
    *[("UPDATE recent_x_observations SET body=jsonb_set(body,'{metrics}',%s::jsonb) WHERE native_id='101'", value) for value in ('[]', 'null', '"x"')],
    ("UPDATE recent_x_observations SET body=body-'metrics' WHERE native_id='101'", None),
    *[("UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{cadence_minutes}',%s::jsonb)", value)
      for value in ('"60"', 'true', '60.0', '0', '-1', '1441', '1e400', '9' * 5000)],
    *[("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{route}',%s::jsonb) WHERE id=%s", value) for value in ('[]', '{}', '5', 'true')],
    ("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}',%s::jsonb) WHERE id=%s", '"false"'),
]
DAMAGE_IDS = ['e30-9999', 'e31-0001', *[f'e32-e123-like-{n}' for n in range(12)], 'e123-metrics-list', 'e123-metrics-null', 'e123-metrics-text',
              'e123-no-metrics', *[f'e120-cadence-{n}' for n in range(8)], 'e121-route-list', 'e121-route-object', 'e121-route-number',
              'e121-route-bool', 'e121-synthetic-text']


@pytest.mark.parametrize('statement, value', DAMAGE, ids=DAMAGE_IDS)
def test_e30_e32_e119_e120_e121_e123_damage_through_the_routes(env, statement, value):
    m1 = m1_of(env)
    request = str(uuid.uuid4())
    saved = assess(m1, env.w, env.b, request_id=request)
    # The producers: `RecentMonitoring.poll` (captures, windows) and `RecentMonitoring.configure` (revisions); the test writes one value.
    values = () if value is None else (value, env.w) if 'monitoring_windows' in statement else (value,)
    env.sql(statement, *values)
    assert refused(m1, env, pair(env.w, None)) == (409, 'monitoring_state_unreadable')
    status, body = m1._send('GET', '/assessments/engagement/' + saved['assessment_id'])
    assert status == 200 and body['data']['comparison'] is None and body['data']['outcome'] == 'significant_change'
    # E119: a replay and a new request ID for the saved pair return the saved assessment.
    replay = assess(m1, env.w, env.b, request_id=request)
    again = assess(m1, env.w, env.b)
    assert (replay['status'], again['status']) == ('duplicate', 'duplicate')
    assert replay['assessment_id'] == again['assessment_id'] == saved['assessment_id']
    assert m1._send('GET', '/assessments?method=engagement')[0] == 200


def test_e121_a_long_route_text_is_a_registered_limitation(env):
    m1 = m1_of(env)
    # The producer of the window is `RecentMonitoring.poll`; the test writes a 5,000-character route.
    env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{route}',to_jsonb(repeat('r',5000))) WHERE id=%s", env.w)
    saved = assess(m1, env.w, env.b)
    assert saved['outcome'] == 'not_assessable'
    status, body = m1._send('GET', '/assessments/engagement/' + saved['assessment_id'])
    assert status == 200 and body['data']['limitations'] == ['route_incomparable']


def test_e123_the_largest_like_count_is_a_value(env):
    m1 = m1_of(env)
    # The producer of the body is `RecentMonitoring.poll`; the test writes 10^15.
    env.sql("UPDATE recent_x_observations SET body=jsonb_set(body,'{metrics,like_count}','1000000000000000') WHERE native_id='105'")
    saved = assess(m1, env.w, env.b)
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    assert saved['outcome'] == 'significant_change' and data['comparison']['detection']['value'] == 15


# AC9a: the result statement (E153).

def test_e153_the_statement_of_a_measured_pair(env):
    m1 = m1_of(env, version=V1)
    saved = assess(m1, env.w, env.b)
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    statement, windows = data['result_statement'], data['windows']
    assert statement == {
        'decision': {'code': 'significant_change', 'data': {'outcome': 'significant_change'}},
        'population': {'code': 'distinct_x_posts_in_age_band', 'data': {'topic_key': 'cushion', 'reference_age_seconds': 3600, 'age_tolerance_seconds': 900}},
        'market_coverage': {'code': 'unknown', 'data': {}},
        'source_coverage': {'code': 'not_live', 'data': {'sample_kind': 'synthetic_sample', 'collection_status': 'complete', 'baseline_sample_class': 'not_live'}},
        'time_window': {'code': 'baseline_and_detection', 'data': {'baseline_start': windows['baseline']['window_start'],
                                                                   'baseline_end': windows['baseline']['window_end'],
                                                                   'start': windows['detection']['window_start'], 'end': windows['detection']['window_end']}},
        'method_versions': {'code': 'registered', 'data': {'version': V1}},
        'evidence': {'code': 'counts_exact', 'data': {'baseline_sample': 5, 'baseline_missing': 0, 'baseline_out_of_band': 0,
                                                      'detection_sample': 5, 'detection_missing': 0, 'detection_out_of_band': 0}},
        'uncertainty': {'code': 'sample_not_population', 'data': {}},
        'freshness': {'code': 'measured', 'data': {'age_basis': 'measured', 'metrics_retrieved_at': windows['detection']['metrics_retrieved_at'],
                                                   'retrieval_bound_seconds': windows['detection']['retrieval_bound_seconds'],
                                                   'recorded_at': data['recorded_at']}},
        'limits': {'code': 'none', 'data': {'limitations': []}}}
    assert windows['baseline']['window_start'] < windows['baseline']['window_end'] <= windows['detection']['window_start']


def test_e153_the_statement_of_a_pair_that_is_not_assessable(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((1, 2), first=1))
    w = env.window('07:00', env.posts(DETECTION_LIKES, first=101))
    m1 = m1_of(env)
    saved = assess(m1, w, b)
    statement = m1.data('/assessments/engagement/' + saved['assessment_id'])['result_statement']
    assert statement['decision'] == {'code': 'not_assessable', 'data': {'outcome': 'not_assessable'}}
    assert statement['evidence'] == {'code': 'counts_unavailable', 'data': dict.fromkeys(
        ('baseline_sample', 'baseline_missing', 'baseline_out_of_band', 'detection_sample', 'detection_missing', 'detection_out_of_band'))}
    assert statement['limits'] == {'code': 'listed', 'data': {'limitations': ['engagement_sample_below_minimum']}}
    # A null baseline: the time window is the detection window only.
    alone = m1.data('/assessments/engagement/' + assess(m1, w, None)['assessment_id'])['result_statement']
    assert alone['time_window']['code'] == 'detection_only' and alone['source_coverage']['data']['baseline_sample_class'] is None


def test_e153_the_statement_of_live_pair_l(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.live_pair()
    m1 = m1_of(env)
    saved = assess(m1, w, b)
    data = m1.data('/assessments/engagement/' + saved['assessment_id'])
    statement = data['result_statement']
    assert data['comparison']['label'] == 'young_age' and data['comparison']['age_basis'] == 'receipt_upper_bound'
    assert statement['freshness']['code'] == 'receipt_upper_bound' and statement['freshness']['data']['age_basis'] == 'receipt_upper_bound'
    assert statement['freshness']['data']['metrics_retrieved_at'] == data['windows']['detection']['metrics_retrieved_at'] is not None
    assert statement['source_coverage']['code'] == 'complete_sample' and statement['source_coverage']['data']['sample_kind'] == 'live_page_sample'
    assert statement['evidence']['data']['detection_sample'] == 3 and statement['decision']['code'] == 'significant_change'
    # Under V1 the same live pair is measured, not a receipt bound.
    v1 = m1_of(env, version=V1)
    old = v1.data('/assessments/engagement/' + assess(v1, w, b)['assessment_id'])['result_statement']
    assert old['freshness']['code'] == 'measured' and old['decision']['code'] == 'not_assessable'


def test_e127_g11_the_mr8_number_readers():
    from smi_review.monitoring_reads import amount, difference, engagement_comparison, identities
    assert [amount(value) for value in (0, 3, 2.5, 10**15, 1e15)] == [0, 3, 2.5, 10**15, 1e15]
    for value in (-1, -0.5, 10**15 + 1, 1.5e15, float('inf'), float('nan'), True, '5', None, 10**5000):
        assert amount(value) == UNREADABLE, value
    assert [difference(value) for value in (-12, 0, 2.5, -2.5, 10**16)] == [-12, 0, 2.5, -2.5, 10**16]
    for value in (float('inf'), float('-inf'), float('nan'), False, '1'):
        assert difference(value) == UNREADABLE, value
    assert identities([MISSING]) == [MISSING] and identities([]) == []
    for value in ([UPPER], ['x'], [7], MISSING, None):
        assert identities(value) == UNREADABLE, value
    assert engagement_comparison(None) is None
    side = {'value': 2.5, 'sample': 2, 'missing': 0, 'out_of_band': 1, 'support_ids': [MISSING], 'median_age_seconds': 3600.5}
    comparison = {'statistic': 'median', 'metric': 'like_count', 'unit': 'likes', 'age_basis': 'measured', 'label': 'matched_age',
                  'baseline': side, 'detection': {**side, 'value': 5}, 'increase': 2.5, 'ratio': None}
    assert engagement_comparison(comparison) == comparison
    read = engagement_comparison({**comparison, 'label': 'old_age', 'detection': {**side, 'sample': -1}, 'ratio': -2})
    assert (read['label'], read['detection']['sample'], read['ratio'], read['baseline']) == (UNREADABLE, UNREADABLE, UNREADABLE, side)
    assert engagement_comparison({**comparison, 'baseline': 'x'})['baseline'] == UNREADABLE
