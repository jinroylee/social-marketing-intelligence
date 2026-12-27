"""S24 AC10: the M1 reads MR1, MR2, MR7 and MR8 and the command MC8 of the semantic shift method (real PostgreSQL).

Each test calls the real M1 routes through `ApiRouter` (the `M1` helper of S20) over the real shift
owner of `tests/s24_support.py`. Windows come from `RecentMonitoring.poll` (offline). The model is the
counted local fake `Model`. Each SQL change names the producer of the row that it changes.
"""

import json
import uuid
from datetime import timedelta

import pytest
from psycopg import sql

from s20_support import M1, UNREADABLE
from s23_support import D as ENGAGEMENT_D
from s24_support import D, G_BASELINE, G_DETECTION, TABLES, Post, Shift, controversy, digest_tables, seed_assessments, seed_requests
from smi_monitoring.engagement import LIVE_PAGE as ENGAGEMENT_LIVE_PAGE, EngagementAlerts
from smi_monitoring.semantic import codes as controversy_codes
from smi_monitoring.semantic.shift import LIVE_PAGE, PRODUCT_METHOD_VERSION, V1, SemanticShift
from smi_monitoring.semantic.shift import codes as shift_codes
from smi_monitoring.semantic.shift.method import method_document
from smi_review.monitoring_reads import CONFIGURATION_REASONS, M1_REASONS, METHODS, RECEIPT_KEYS
from support.clock import Clock
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
MISSING = '00000000-0000-4000-8000-000000000001'
ROW_KEYS = {'assessment_id', 'alert_id', 'outcome', 'status', 'reason', 'current_support', 'method_version', 'limitations', 'window_id',
            'baseline_window_id', 'recorded_by', 'actor_kind', 'recorded_at'}
MR8_KEYS = {'assessment_id', 'method', 'alert_id', 'notification_id', 'outcome', 'current_support', 'limitations', 'method_document', 'windows',
            'recorded_by', 'actor_kind', 'recorded_at', 'result_statement', 'status', 'reason', 'usable', 'support_purged', 'validation', 'judgments',
            'judgment_count', 'judgments_truncated', 'coding', 'comparison', 'configuration', 'input_observation_ids', 'input_digest', 'generated_by',
            'operation_id', 'usage', 'finished_at'}
STATEMENT_KEYS = ('decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence', 'uncertainty',
                  'freshness', 'limits')
D_FIELDS = {'minimum_resolved_posts': 5, 'maximum_unresolved_percent': 25, 'minimum_change_points': 20, 'maximum_language_difference_points': 10}
PATH = '/assessments/semantic_shift'


def pair(detection, baseline):
    return {'detection_window_id': detection, 'baseline_window_id': baseline}


def m1_of(env, *, definition=D, version=V1, **options):
    """The M1 routes over the recent owner of `env`, with a shift owner of `definition` and `version` whose model codes the plan of `env`."""
    m1 = M1(env.recent)
    owner, costs, model = env.owner(definition=definition, version=version, **options)
    model.output = env.output()
    m1.semantic_shift, m1.shift_model, m1.shift_costs = owner, model, costs
    return m1


def assess(m1, detection, baseline, **options):
    return m1.receipt(PATH, pair(detection, baseline), **options)


def refused(m1, env, payload, **options):
    """Return `(status, reason)` of one refused MC8 and prove that no monitoring, capture or cost row changed (E113)."""
    before = digest_tables(env.db)
    status, body = m1.post(PATH, payload, **options)
    assert digest_tables(env.db) == before
    return status, body['error']['reason']


def purged(env):
    """The stored `support_purged` of each assessment; only this column, so a damaged JSON column does not stop the test."""
    return [row['support_purged'] for row in env.rows('SELECT support_purged FROM monitoring_semantic_shift_assessments')]


def other_configuration(m1, env):
    """Give `m1` a second owner with another route bound, so that a new claim of a saved pair has another assessment digest.

    With the same configuration the saved assessment digest gives `duplicate` before the damage check (AC3 order).
    """
    m1.semantic_shift, _, m1.shift_model = env.owner(max_output_tokens=9999)
    m1.shift_model.output = env.output()


def detail(m1, assessment_id):
    return m1.data(f'{PATH}/{assessment_id}')


@pytest.fixture
def env(stack, tmp_path):
    env = Shift(stack, tmp_path)
    env.b, env.w = env.fixture_g()
    return env


# MC8 (AC10): the receipt, the replay, the owner request ID and the outcome of E1.

def test_e1_e2_the_receipt_the_replay_and_the_read(env):
    m1 = m1_of(env)
    request = str(uuid.uuid4())
    receipt = assess(m1, env.w, env.b, request_id=request)
    assert tuple(receipt) == RECEIPT_KEYS and len(receipt) == 8
    assert (receipt['status'], receipt['outcome'], receipt['window_id']) == ('assessed', 'possible_semantic_shift', env.w)
    assert str(uuid.UUID(receipt['alert_id'])) == receipt['alert_id'] and str(uuid.UUID(receipt['assessment_id'])) == receipt['assessment_id']
    assert (receipt['topic_key'], receipt['version'], receipt['activation_id']) == (None, None, None)
    assert assess(m1, env.w, env.b, request_id=request) == {**receipt, 'status': 'duplicate'}
    assert len(m1.shift_model.calls) == 1
    assert env.table_rows() == {TABLES[0]: 1, TABLES[1]: 1, TABLES[2]: 1}
    assert [row['request_id'] for row in env.rows('SELECT request_id FROM monitoring_semantic_shift_requests')] == ['m1:semantic_shift:' + request]
    # E2: MR7 gives the outcome and both window IDs.
    [row] = m1.data('/assessments?method=semantic_shift')['assessments']
    assert set(row) == ROW_KEYS and len(row) == 13
    assert (row['assessment_id'], row['outcome'], row['window_id'], row['baseline_window_id']) == (receipt['assessment_id'], 'possible_semantic_shift', env.w, env.b)
    assert (row['status'], row['reason'], row['method_version'], row['alert_id']) == ('succeeded', None, V1, receipt['alert_id'])
    # E2: MR8 gives both numerators, both denominators, the change and 20 judgments, ten for each window.
    data = detail(m1, receipt['assessment_id'])
    assert set(data) == MR8_KEYS and len(data) == 30
    baseline, detection = data['coding']['baseline'], data['coding']['detection']
    assert (baseline['negative'], baseline['resolved'], baseline['negative_share']) == (2, 8, 25)
    assert (detection['negative'], detection['resolved'], detection['negative_share']) == (5, 8, 62.5)
    assert data['comparison'] == {'state': 'assessed', 'baseline_window_id': env.b, 'change_points': 37.5, 'direction': 'increase'}
    assert len(data['judgments']) == 20 and data['judgment_count'] == 20 and data['judgments_truncated'] is False
    assert [j['window'] for j in data['judgments']].count('baseline') == 10 and [j['window'] for j in data['judgments']].count('detection') == 10
    assert sorted(j['code'] for j in data['judgments'] if j['window'] == 'detection') == sorted(G_DETECTION)
    assert sorted(j['code'] for j in data['judgments'] if j['window'] == 'baseline') == sorted(G_BASELINE)
    assert (data['method'], data['status'], data['usable'], data['current_support'], data['support_purged']) == (
        'semantic_shift', 'succeeded', True, 'available', False)
    assert data['generated_by'] == {'actor_id': 'monitoring-shift-model', 'kind': 'automation'}


def test_e14_a_snapshot_with_a_null_baseline(env):
    m1 = m1_of(env)
    receipt = assess(m1, env.w, None)
    assert (receipt['status'], receipt['outcome'], receipt['alert_id']) == ('assessed', 'snapshot_only', None)
    data = detail(m1, receipt['assessment_id'])
    assert data['comparison'] == {'state': 'not_assessed', 'baseline_window_id': None, 'change_points': None, 'direction': None}
    assert data['coding']['baseline'] is None and data['coding']['detection']['negative_share'] == 62.5
    assert data['input_observation_ids']['baseline'] is None and len(data['input_observation_ids']['detection']) == 10
    assert 'baseline_missing' in data['limitations']
    assert m1.data('/assessments?method=semantic_shift')['assessments'][0]['baseline_window_id'] is None


def test_e53_one_request_id_names_four_owner_requests(env):
    m1 = m1_of(env)
    m1.engagement = EngagementAlerts(env.recent, definition=ENGAGEMENT_D, clock=env.clock, method_version=ENGAGEMENT_LIVE_PAGE)
    m1.engagement.migrate()
    request = str(uuid.uuid4())
    m1.assess(env.w, env.b, request_id=request)
    m1.judge(env.w, request_id=request)
    m1.receipt('/assessments/engagement', pair(env.w, env.b), request_id=request)
    assess(m1, env.w, env.b, request_id=request)
    found = {table: [row['request_id'] for row in env.rows(sql.SQL('SELECT request_id FROM {}').format(sql.Identifier(table)).as_string(None))]
             for table in ('monitoring_detection_requests', 'monitoring_semantic_requests', 'monitoring_engagement_requests', 'monitoring_semantic_shift_requests')}
    assert found == {'monitoring_detection_requests': ['m1:volume:' + request], 'monitoring_semantic_requests': ['m1:controversy:' + request],
                     'monitoring_engagement_requests': ['m1:engagement:' + request], 'monitoring_semantic_shift_requests': ['m1:semantic_shift:' + request]}


# MC8 refusals (E56, E70 to E72, E113, E146, E149).

def test_e56_a_reader_gets_the_operator_reason(env):
    m1 = m1_of(env)
    m1.operator = False
    assert refused(m1, env, pair(env.w, env.b)) == (503, 'monitoring_operator_required')
    assert m1.shift_model.calls == []


def test_e70_no_definition_and_no_owner(env):
    m1 = m1_of(env, definition=None)
    assert refused(m1, env, pair(env.w, env.b)) == (503, 'semantic_shift_definition_unconfigured')
    m1.semantic_shift = None
    assert refused(m1, env, pair(env.w, env.b)) == (503, 'semantic_shift_definition_unconfigured')
    assert env.table_rows() == {TABLES[0]: 0, TABLES[1]: 0, TABLES[2]: 0}


def test_e70_variant_the_reason_is_the_last_configuration_reason():
    assert CONFIGURATION_REASONS[-1] == 'semantic_shift_definition_unconfigured' == shift_codes.SEMANTIC_SHIFT_DEFINITION_UNCONFIGURED
    assert len(M1_REASONS) == 55 and M1_REASONS.count('semantic_shift_definition_unconfigured') == 1
    assert list(METHODS) == ['volume', 'controversy', 'engagement', 'semantic_shift']


def test_e71_each_malformed_body_gives_the_reason_of_mc5(env):
    m1 = m1_of(env)
    bodies = [{**pair(env.w, env.b), 'extra': 1}, pair(5, env.b), {'detection_window_id': env.w}, pair(env.w.upper(), env.b)]
    for payload in bodies:
        expected = m1.post('/assessments/volume', payload)
        got = refused(m1, env, payload)
        assert got == (expected[0], expected[1]['error']['reason']) and got[0] == 400, payload
    zero = m1.post('/assessments/volume', pair(env.w, env.b), request_id='a\x00b')
    assert refused(m1, env, pair(env.w, env.b), request_id='a\x00b') == (zero[0], zero[1]['error']['reason']) and zero[0] == 400
    assert m1.shift_model.calls == []


def test_e72_a_window_of_no_window_and_of_another_workspace(env):
    m1 = m1_of(env)
    assert refused(m1, env, pair(MISSING, env.b)) == (404, 'monitoring_window_not_found')
    assert refused(m1, env, pair(env.w, MISSING)) == (404, 'monitoring_window_not_found')
    env.add_topic('elsewhere', {**env.topics['cushion']})
    other = env.coded('09:00', G_BASELINE, first=301, topic='elsewhere')
    # The producer of the topic row is `RecentMonitoring.configure`; the test moves the topic of one window to another workspace.
    env.sql("UPDATE monitoring_topics SET workspace_id='other' WHERE topic_key='elsewhere'")
    assert refused(m1, env, pair(env.w, other)) == (404, 'monitoring_window_not_found')
    assert refused(m1, env, pair(other, None)) == (404, 'monitoring_window_not_found')


def test_e113_every_refusal_class_changes_no_table(env):
    m1 = m1_of(env)
    assert refused(m1, env, {'detection_window_id': env.w})[0] == 400
    assert refused(m1, env, pair(MISSING, None))[0] == 404
    # 409: a damaged window (E134).
    # The producer of the window row is `RecentMonitoring.poll`.
    env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','\"false\"') WHERE id=%s", env.b)
    assert refused(m1, env, pair(env.w, env.b)) == (409, 'monitoring_state_unreadable')
    m1.operator = False
    assert refused(m1, env, pair(env.w, None)) == (503, 'monitoring_operator_required')
    assert m1.shift_model.calls == []


def test_e113_a_post_without_the_csrf_token_changes_no_table(env):
    from smi_review.api.contracts import PresentationSettings
    from smi_review.api.router import ApiRouter
    m1 = m1_of(env)
    before = digest_tables(env.db)
    router = ApiRouter(actor=OPERATOR, csrf='t', routes=m1.reads.routes(), presentation=PresentationSettings(30, 15))
    response = router.handle('POST', '/api/v1/monitoring' + PATH, body=json.dumps({'request_id': str(uuid.uuid4()), 'payload': pair(env.w, env.b)}).encode(),
                             csrf_tokens=())
    assert response.status == 403 and digest_tables(env.db) == before


def test_e146_a_saved_request_without_a_definition_is_unconfigured_and_not_duplicate(env):
    m1 = m1_of(env)
    request = str(uuid.uuid4())
    assess(m1, env.w, env.b, request_id=request)
    plain = M1(env.recent)
    plain.semantic_shift = SemanticShift(env.recent, method_version=PRODUCT_METHOD_VERSION)
    assert refused(plain, env, pair(env.w, env.b), request_id=request) == (503, 'semantic_shift_definition_unconfigured')
    plain.semantic_shift = None
    assert refused(plain, env, pair(env.w, env.b), request_id=request) == (503, 'semantic_shift_definition_unconfigured')
    assert env.table_rows() == {TABLES[0]: 1, TABLES[1]: 1, TABLES[2]: 1}


@pytest.mark.parametrize('case', ['withdrawn', 'damaged', 'no_model'])
def test_e52_mc8_replays_a_saved_request_as_duplicate_and_not_503(env, case):
    m1 = m1_of(env)
    request = str(uuid.uuid4())
    receipt = assess(m1, env.w, env.b, request_id=request)
    if case == 'withdrawn':
        env.recent.withdraw('101', OPERATOR)
    elif case == 'damaged':
        # The producer of the capture is `RecentMonitoring.poll`.
        env.sql("UPDATE recent_x_observations SET native_id='abc' WHERE id=%s", env.members(env.b)[0]['observation_id'])
    else:
        # The same route with no transport: the model is not ready, and the configuration digest stays.
        m1.semantic_shift.model_transport = None
        assert m1.semantic_shift.model_ready is False
    before = env.table_rows()
    assert assess(m1, env.w, env.b, request_id=request) == {**receipt, 'status': 'duplicate'}
    assert env.table_rows() == before == {TABLES[0]: 1, TABLES[1]: 1, TABLES[2]: 1}
    assert len(m1.shift_model.calls) == 1


def test_e149_a_definition_with_no_model_route(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    off = M1(env.recent)
    off.semantic_shift = SemanticShift(env.recent, definition=D, clock=env.clock, method_version=V1)
    methods = off.data('/topics')['methods']
    assert methods['semantic_shift'] == {'version': V1, 'definition': D_FIELDS, 'model_ready': False}
    assert off.data('/topics/cushion')['methods']['semantic_shift'] == methods['semantic_shift']
    assert 'assess_semantic_shift' not in off.get('/topics/cushion')['allowed_actions']
    assert refused(off, env, pair(env.w, env.b)) == (503, 'model_route_unavailable')
    # The stored result stays readable.
    assert detail(off, saved['assessment_id'])['comparison']['state'] == 'assessed'


# MR1 and MR2 (AC10).

def test_ac10_methods_of_mr1_and_mr2(env):
    m1 = m1_of(env)
    expected = {'version': V1, 'definition': D_FIELDS, 'model_ready': True}
    assert m1.data('/topics')['methods']['semantic_shift'] == expected
    assert m1.data('/topics/cushion')['methods']['semantic_shift'] == expected
    actions = m1.get('/topics/cushion')['allowed_actions']
    assert actions[-1] == 'assess_semantic_shift' and actions.count('assess_semantic_shift') == 1
    m1.semantic_shift = None
    none = {'version': PRODUCT_METHOD_VERSION, 'definition': None, 'model_ready': False}
    assert PRODUCT_METHOD_VERSION == LIVE_PAGE == 'coded-negative-share-shift-live-page-v1'
    assert m1.data('/topics')['methods']['semantic_shift'] == none
    assert m1.data('/topics/cushion')['methods']['semantic_shift'] == none
    assert 'assess_semantic_shift' not in m1.get('/topics/cushion')['allowed_actions']


def test_ac10_no_action_without_a_definition_or_at_the_limit(env):
    m1 = m1_of(env, definition=None)
    assert 'assess_semantic_shift' not in m1.get('/topics/cushion')['allowed_actions']
    m1 = m1_of(env)
    assess(m1, env.w, env.b)
    seed_assessments(env.db, 4999)
    assert 'assess_semantic_shift' not in m1.get('/topics/cushion')['allowed_actions']
    assert refused(m1, env, pair(env.b, None)) == (409, 'monitoring_semantic_assessment_limit')


@pytest.mark.parametrize('limit', ['assessments', 'requests'])
def test_e55_a_new_pair_at_each_limit_through_mr2_and_mc8(env, limit):
    m1 = m1_of(env)
    assess(m1, env.w, env.b)
    b2, w2 = env.fixture_g(ends=('09:00', '10:00'))
    if limit == 'assessments':
        seed_assessments(env.db, 4999)  # 4,999 copies make 5,000 assessment rows.
    else:
        seed_requests(env.db, 19999)  # 19,999 copies make 20,000 request rows.
    assert 'assess_semantic_shift' not in m1.get('/topics/cushion')['allowed_actions']
    reason = 'monitoring_semantic_assessment_limit' if limit == 'assessments' else 'monitoring_semantic_request_limit'
    assert refused(m1, env, pair(w2, b2)) == (409, reason)
    assert len(m1.shift_model.calls) == 1


def test_e55_the_request_rows_of_the_controversy_owner_do_not_count(env):
    m1 = m1_of(env)
    assess(m1, env.w, env.b)
    seed_requests(env.db, 19998)  # 19,998 copies make 19,999 request rows of the shift owner.
    controversy(env.recent).detect(env.w, OPERATOR, request_id='controversy')
    assert env.rows('SELECT count(*) AS n FROM monitoring_semantic_requests')[0]['n'] == 1
    assert 'assess_semantic_shift' in m1.get('/topics/cushion')['allowed_actions']
    b2, w2 = env.fixture_g(ends=('09:00', '10:00'))
    assert assess(m1, w2, b2)['status'] == 'assessed'
    assert env.table_rows()['monitoring_semantic_shift_requests'] == 20000
    assert 'assess_semantic_shift' not in m1.get('/topics/cushion')['allowed_actions']


# MR7 (E74, E112) and MR8 (E73, E75, E76, E100).

def test_e73_the_assessment_ids_of_the_two_semantic_methods_do_not_mix(env):
    m1 = m1_of(env)
    controversy = m1.judge(env.w)['assessment_id']
    shift = assess(m1, env.w, env.b)['assessment_id']
    assert m1.error(f'{PATH}/{controversy}') == (404, 'monitoring_semantic_assessment_not_found')
    assert m1.error(f'/assessments/controversy/{shift}') == (404, 'monitoring_semantic_assessment_not_found')
    for identity in (MISSING, 'x', shift.upper()):
        assert m1.error(f'{PATH}/{identity}') == (404, 'monitoring_semantic_assessment_not_found'), identity


def test_e74_thirty_rows_in_pages_of_ten_with_one_damaged_cursor_row(env):
    m1 = m1_of(env)
    assess(m1, env.w, env.b)
    seed_assessments(env.db, 29)
    page = m1.data('/assessments?method=semantic_shift&limit=10')
    last = page['assessments'][-1]['assessment_id']
    # The producer of the row is `SemanticShift.assess` (copied by `seed_assessments`); the test writes the stored limitations.
    assert env.sql("UPDATE monitoring_semantic_shift_assessments SET limitations='\"x\"'::jsonb WHERE id=%s", last) == 1
    rows, sizes = m1.follow('/assessments', 'assessments', method='semantic_shift', limit=10)
    assert sizes == [10, 10, 10] and len(rows) == 30 and len({row['assessment_id'] for row in rows}) == 30
    assert [row['limitations'] for row in rows].count(UNREADABLE) == 1
    assert m1.data('/assessments?method=semantic_shift&limit=1')['assessment_count'] == 30


@pytest.mark.parametrize('cursor', ['1' * 21 + '.' + MISSING, '1.not-a-uuid', '1.' + MISSING + '.x'])
def test_e112_a_malformed_cursor(env, cursor):
    m1 = m1_of(env)
    assert m1.error('/assessments?method=semantic_shift&cursor=' + cursor) == (400, 'invalid_monitoring_cursor')


def test_e75_forty_judgments_of_300_code_points_and_the_longest_query(stack, tmp_path):
    query = 'q' * 200
    env = Shift(stack, tmp_path, settings={'query': query})
    words = ' ' + '\x01' * 300

    def posts(first):
        return [Post(str(first + index), query + words) for index in range(20)]
    b, w = env.window('06:00', posts(1)), env.window('07:00', posts(101))
    m1 = m1_of(env)
    m1.shift_model.output = lambda items: {'judgments': [
        {'observation_id': post['observation_id'], 'code': 'negative', 'language': 'en', 'start': 201, 'end': 501, 'quote': post['text'][201:501]}
        for post in items]}
    saved = assess(m1, w, b)
    status, body = m1._send('GET', f'{PATH}/{saved["assessment_id"]}')
    assert status == 200 and len(json.dumps(body, ensure_ascii=False).encode()) <= 1_048_576
    data = body['data']
    assert data['judgment_count'] == 40 and len(data['judgments']) == 40 and data['judgments_truncated'] is False
    assert {j['excerpt'] for j in data['judgments']} == {'\x01' * 300}
    assert data['windows']['detection']['topic_key'] == 'cushion'


@pytest.mark.parametrize('offset', [-0.01, -1, 1], ids=['10ms-behind', '1s-behind', '1s-ahead'])
def test_e76_a_process_clock_beside_the_database_clock_stays_governed(env, offset):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the captures is `RecentMonitoring.poll`; the test moves their retention end after the read times.
    env.sql("UPDATE recent_x_observations SET retain_until='2999-01-01T00:00:00Z'")
    database = env.rows('SELECT now() AS now')[0]['now']
    env.recent.clock = Clock(database + timedelta(seconds=offset))
    body = m1.get(f'{PATH}/{saved["assessment_id"]}')
    assert body['content_state'] == 'governed' and body['data']['comparison']['state'] == 'assessed' and len(body['data']['judgments']) == 20


def test_e100_each_key_of_the_owner_document_in_mr8(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    data = detail(m1, saved['assessment_id'])
    document = env.read(m1.semantic_shift, saved['assessment_id'])
    same = ('assessment_id', 'alert_id', 'notification_id', 'status', 'outcome', 'reason', 'usable', 'current_support', 'support_purged', 'limitations',
            'validation', 'coding', 'comparison', 'configuration', 'input_observation_ids', 'input_digest', 'generated_by', 'operation_id', 'usage',
            'recorded_by', 'actor_kind', 'recorded_at', 'finished_at')
    assert len(same) == 23
    for key in same:
        assert data[key] == document[key], key
    assert data['judgments'] == document['judgments'] and data['judgment_count'] == len(document['judgments']) == 20
    assert data['method_document'] == document['method'] == method_document(D, V1)
    # MR8 gives the window projection of MR3 for each role (`window_data`), so the two reads agree in the window IDs.
    assert {role: data['windows'][role]['window_id'] for role in ('baseline', 'detection')} == {'baseline': env.b, 'detection': env.w}
    # The read is governed with the frontier key `recent_x` and the selection kind `monitoring_alert`.
    status, body = m1._send('GET', f'{PATH}/{saved["assessment_id"]}')
    assert status == 200 and body['content_state'] == 'governed' and 'recent_x' in json.dumps(body['frontier'])
    # After a loss the two reads still agree in each key.
    env.recent.withdraw('101', OPERATOR)
    lost = detail(m1, saved['assessment_id'])
    document = env.read(m1.semantic_shift, saved['assessment_id'])
    for key in same:
        assert lost[key] == document[key], key
    assert (lost['usable'], lost['judgments'], lost['support_purged']) == (False, [], True)


# The result statement (E92) and the stored reasons (E111).

def test_e92_the_statement_of_e1(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    data = detail(m1, saved['assessment_id'])
    statement, windows = data['result_statement'], data['windows']
    assert tuple(statement) == STATEMENT_KEYS
    # `source_coverage` and `freshness` are as installed (the receipt time of the detection window; no rule of the method reads it).
    assert statement['source_coverage'] == {'code': 'not_live', 'data': {'sample_kind': 'synthetic_sample', 'collection_status': 'complete',
                                                                         'baseline_sample_class': 'not_live'}}
    detection = windows['detection']
    assert statement['freshness'] == {'code': 'receipt_not_recorded' if detection['metrics_retrieved_at'] is None else 'receipt_upper_bound', 'data': {
        'metrics_retrieved_at': detection['metrics_retrieved_at'], 'retrieval_bound_seconds': detection['retrieval_bound_seconds'],
        'recorded_at': data['recorded_at']}}
    assert statement['time_window']['data'] == {'baseline_start': windows['baseline']['window_start'], 'baseline_end': windows['baseline']['window_end'],
                                                'start': detection['window_start'], 'end': detection['window_end']}
    assert statement['limits']['data'] == {'limitations': data['limitations']} and len(data['limitations']) == 5
    assert statement['decision'] == {'code': 'possible_semantic_shift', 'data': {'outcome': 'possible_semantic_shift'}}
    assert statement['population'] == {'code': 'distinct_x_posts_coded', 'data': {'topic_key': 'cushion'}}
    assert statement['market_coverage'] == {'code': 'unknown', 'data': {}}
    assert statement['time_window']['code'] == 'baseline_and_detection'
    assert statement['method_versions'] == {'code': 'registered', 'data': {'version': V1}}
    assert statement['evidence'] == {'code': 'coded_counts', 'data': {
        'baseline_negative': 2, 'baseline_resolved': 8, 'baseline_coded': 10, 'detection_negative': 5, 'detection_resolved': 8, 'detection_coded': 10}}
    assert statement['uncertainty'] == {'code': 'provisional_coding_not_public_opinion', 'data': {}}
    assert statement['limits']['code'] == 'listed'


def test_e92_the_statement_of_e8_e14_and_e59(env):
    m1 = m1_of(env)
    # E8: W with 4 resolved posts of 5 (one unresolved post); minimum resolved 5.
    small = env.coded('08:00', ('negative', 'negative', 'positive', 'neutral', 'unresolved'), first=201)
    e8 = detail(m1, assess(m1, small, env.w)['assessment_id'])
    assert (e8['outcome'], e8['comparison']['state']) == ('not_assessable', 'not_assessable')
    assert e8['result_statement']['decision']['code'] == 'not_assessable'
    assert e8['result_statement']['evidence']['code'] == 'coded_counts' and e8['result_statement']['evidence']['data']['detection_resolved'] == 4
    # E14: a snapshot.
    e14 = detail(m1, assess(m1, env.w, None)['assessment_id'])['result_statement']
    assert e14['decision'] == {'code': 'snapshot_only', 'data': {'outcome': 'snapshot_only'}}
    assert e14['time_window']['code'] == 'detection_only'
    assert (e14['time_window']['data']['baseline_start'], e14['source_coverage']['data']['baseline_sample_class']) == (None, None)
    assert e14['evidence'] == {'code': 'coded_counts', 'data': {
        'baseline_negative': None, 'baseline_resolved': None, 'baseline_coded': None, 'detection_negative': 5, 'detection_resolved': 8, 'detection_coded': 10}}
    # E59: a withdrawn W post.
    saved = assess(m1, env.w, env.b)
    env.recent.withdraw('110', OPERATOR)
    e59 = detail(m1, saved['assessment_id'])
    assert (e59['usable'], e59['judgments'], e59['coding'], e59['comparison']['state'], e59['outcome']) == (
        False, [], {'baseline': None, 'detection': None}, 'withheld', 'possible_semantic_shift')
    assert e59['result_statement']['decision'] == {'code': 'support_unavailable', 'data': {'outcome': 'possible_semantic_shift'}}
    assert e59['result_statement']['evidence'] == {'code': 'counts_unavailable', 'data': dict.fromkeys(
        ('baseline_negative', 'baseline_resolved', 'baseline_coded', 'detection_negative', 'detection_resolved', 'detection_coded'))}


@pytest.mark.parametrize('reason', sorted(controversy_codes.CONTROVERSY_REASONS))
def test_e111_each_stored_reason_arrives_unchanged(env, reason):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the row is `SemanticShift.assess`; the test writes the stored reason.
    env.sql('UPDATE monitoring_semantic_shift_assessments SET reason=%s WHERE id=%s', reason, saved['assessment_id'])
    assert m1.data('/assessments?method=semantic_shift')['assessments'][0]['reason'] == reason
    assert detail(m1, saved['assessment_id'])['reason'] == reason


# The finalization failure (E47, E132).

def row_id(env):
    return env.rows('SELECT id::text AS id FROM monitoring_semantic_shift_assessments')[0]['id']


def test_e47_e132_a_failed_finalization_is_503_unavailable_and_stays_in_progress(env):
    m1 = m1_of(env)
    # Fault DDL only: the producer of the alert row is `SemanticShift` finalization.
    env.sql("CREATE FUNCTION fail_shift_alert() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'simulated final commit failure'; END $$")
    env.sql('CREATE TRIGGER fail_shift_alert BEFORE INSERT ON monitoring_semantic_shift_alerts FOR EACH ROW EXECUTE FUNCTION fail_shift_alert()')
    status, body = m1.post(PATH, pair(env.w, env.b))
    assert (status, body['error']['code'], body['error']['reason']) == (503, 'unavailable', None)
    [row] = env.rows('SELECT status,judgments,operation_id::text AS operation_id FROM monitoring_semantic_shift_assessments')
    assert (row['status'], row['judgments']) == ('in_progress', [])
    assert m1.shift_costs.read(row['operation_id'], OPERATOR)['admission']['state'] == 'settled'
    env.sql('DROP TRIGGER fail_shift_alert ON monitoring_semantic_shift_alerts')
    again = assess(m1, env.w, env.b)
    assert (again['status'], again['alert_id'], again['assessment_id']) == ('duplicate', None, row_id(env))
    assert len(m1.shift_model.calls) == 1 and env.table_rows()[TABLES[0]] == 1
    assert m1.data('/assessments?method=semantic_shift')['assessments'][0]['status'] == 'in_progress'


# Damage through the routes (E63 to E66, E134, E142).

@pytest.mark.parametrize('column', ['method', 'configuration', 'validation', 'limitations', 'usage'])
@pytest.mark.parametrize('value', ['true', '"x"', '1e400', '9' * 5000, '[' * 5000 + ']' * 5000], ids=['true', 'text', '1e400', 'digits_5000', 'depth_5000'])
def test_e64_a_damaged_stored_document_is_unreadable_in_its_key(env, column, value):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the row is `SemanticShift.assess`; the test writes the stored value.
    env.sql(sql.SQL('UPDATE monitoring_semantic_shift_assessments SET {}=%s::jsonb').format(sql.Identifier(column)).as_string(None), value)
    key = {'method': 'method_document'}.get(column, column)
    data = detail(m1, saved['assessment_id'])
    assert data[key] == UNREADABLE
    # AC8: a damaged method makes the assessment not usable; each other damaged document stays in its own key.
    assert data['usable'] is (column != 'method')
    [row] = m1.data('/assessments?method=semantic_shift')['assessments']
    assert row['assessment_id'] == saved['assessment_id']
    if column == 'limitations':
        assert row['limitations'] == UNREADABLE
    assert purged(env) == [False]


def test_e64_damaged_limitations_in_mr7_and_mr8(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the row is `SemanticShift.assess`; the test writes the stored limitations.
    env.sql("UPDATE monitoring_semantic_shift_assessments SET limitations='true'::jsonb")
    assert m1.data('/assessments?method=semantic_shift')['assessments'][0]['limitations'] == UNREADABLE
    data = detail(m1, saved['assessment_id'])
    assert data['limitations'] == UNREADABLE and data['result_statement']['limits']['data']['limitations'] == UNREADABLE


@pytest.mark.parametrize('stored', ['7', '{}', '[true]', 'angry', 'digits_5000', 'depth_5000'])
def test_e63_damaged_judgments_are_the_marker(env, stored):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    judgments = env.stored(saved['assessment_id'])['judgments']
    assert len(judgments) == 20
    value = {'angry': json.dumps([{**judgments[0], 'code': 'angry'}, *judgments[1:]]),
             'digits_5000': json.dumps([{**judgments[0], 'end': 0}, *judgments[1:]]).replace('"end": 0', '"end": ' + '9' * 5000, 1),
             'depth_5000': '[' * 5000 + ']' * 5000}.get(stored, stored)
    # The producer of the row is `SemanticShift.assess`; the test writes the stored judgments.
    env.sql('UPDATE monitoring_semantic_shift_assessments SET judgments=%s::jsonb', value)
    data = detail(m1, saved['assessment_id'])
    assert data['coding'] == {'baseline': None, 'detection': None} and data['comparison']['state'] == 'withheld' and data['usable'] is False
    if stored == '[true]':
        assert data['judgments'] == [UNREADABLE] and data['judgment_count'] == 1
    elif stored == 'angry':
        assert len(data['judgments']) == data['judgment_count'] == 20
        assert data['judgments'][0] == UNREADABLE and UNREADABLE not in data['judgments'][1:]
    else:
        # A 5,000-digit integer fails the decoding of the whole stored value, so the marker takes the place of the list.
        assert data['judgments'] == UNREADABLE and data['judgment_count'] == 0
    assert purged(env) == [False]


def test_e65_damaged_time_outcome_version_and_definition(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # The producer of the row is `SemanticShift.assess`; the test writes each stored value.
    env.sql("UPDATE monitoring_semantic_shift_assessments SET recorded_at='infinity', outcome='future'")
    data = detail(m1, saved['assessment_id'])
    assert data['recorded_at'] == UNREADABLE and data['outcome'] == 'future'
    row = m1.data('/assessments?method=semantic_shift')['assessments'][0]
    assert row['recorded_at'] == UNREADABLE
    env.sql("UPDATE monitoring_semantic_shift_assessments SET method=jsonb_set(method,'{version}','\"v9\"')")
    data = detail(m1, saved['assessment_id'])
    assert 'method_version_unsupported' in data['limitations'] and data['comparison']['state'] == 'withheld'
    assert data['result_statement']['method_versions']['code'] == 'method_version_unsupported'
    env.sql("UPDATE monitoring_semantic_shift_assessments SET method=jsonb_set(jsonb_set(method,'{version}',to_jsonb(%s::text)),"
            "'{definition,minimum_change_points}','\"20\"')", V1)
    data = detail(m1, saved['assessment_id'])
    assert data['comparison']['state'] == 'withheld' and data['method_document']['definition'] == UNREADABLE


def test_e66_a_damaged_member_time(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    member = env.members(env.b)[0]['observation_id']
    # The producer of the capture row is `RecentMonitoring.poll`.
    env.sql("UPDATE recent_x_observations SET published_at='9999-12-31T23:59:59-05:00' WHERE id=%s", member)
    first = m1.semantic_shift
    other_configuration(m1, env)
    assert refused(m1, env, pair(env.w, env.b)) == (409, 'monitoring_state_unreadable')
    m1.semantic_shift = first
    data = detail(m1, saved['assessment_id'])
    assert data['usable'] is False and env.stored(saved['assessment_id'])['support_purged'] is False


@pytest.mark.parametrize('side', ['detection', 'baseline'])
@pytest.mark.parametrize('case', ['query_list', 'query_number', 'synthetic', 'native_id', 'body', 'source_reference'])
def test_e134_a_damaged_window_value_through_mc8_and_mr8(env, side, case):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    window = env.w if side == 'detection' else env.b
    member = env.members(window)[0]['observation_id']
    if case.startswith('query'):
        # The producer of the revision row is `RecentMonitoring.configure`; both windows pin revision 1.
        env.sql("UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{query}',%s::jsonb)", '[]' if case == 'query_list' else '5')
    elif case == 'synthetic':
        # The producer of the window row is `RecentMonitoring.poll`.
        env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','\"false\"') WHERE id=%s", window)
    elif case == 'native_id':
        # The producer of the capture row is `RecentMonitoring.poll`.
        env.sql("UPDATE recent_x_observations SET native_id='abc' WHERE id=%s", member)
    elif case == 'body':
        env.sql("UPDATE recent_x_observations SET body=jsonb_set(body,'{text}','{}') WHERE id=%s", member)
    else:
        env.sql("UPDATE recent_x_observations SET source_reference='https://x.com/i/status/999999' WHERE id=%s", member)  # 999999 is the native ID of no fixture post.
    data = detail(m1, saved['assessment_id'])
    assert data['usable'] is False and env.stored(saved['assessment_id'])['support_purged'] is False
    assert len(m1.shift_model.calls) == 1
    other_configuration(m1, env)
    assert refused(m1, env, pair(env.w, env.b)) == (409, 'monitoring_state_unreadable')
    assert m1.shift_model.calls == []


def test_e142_null_and_far_values_give_200_with_the_marker(env):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    # Fault DDL only: the test drops the NOT NULL constraints so that the stored values can be NULL.
    for column in ('input_digest', 'recorded_by', 'status'):
        env.sql(f'ALTER TABLE monitoring_semantic_shift_assessments ALTER COLUMN {column} DROP NOT NULL')
    # The producer of the row is `SemanticShift.assess`; the test writes each stored value.
    env.sql("UPDATE monitoring_semantic_shift_assessments SET detection_input_ids='{}', input_digest=NULL, recorded_by=NULL, status=NULL")
    data = detail(m1, saved['assessment_id'])
    assert (data['input_digest'], data['recorded_by'], data['status']) == (UNREADABLE,) * 3
    # The stored empty list is not the member list of W: the owner reads it as damage, so the result is not usable.
    assert data['input_observation_ids']['detection'] == [] and data['usable'] is False
    row = m1.data('/assessments?method=semantic_shift')['assessments'][0]
    assert (row['recorded_by'], row['status']) == (UNREADABLE, UNREADABLE)
    assert env.stored(saved['assessment_id'])['support_purged'] is False


@pytest.mark.parametrize('zone,value', [('Asia/Seoul', '0001-01-01T00:00:00+05:00'), ('America/New_York', '9999-12-31T23:59:59-05:00')])
def test_e142_a_far_recorded_time_in_a_session_zone(env, zone, value):
    m1 = m1_of(env)
    saved = assess(m1, env.w, env.b)
    with env.db.connect() as connection:
        connection.execute(f"SET TIME ZONE '{zone}'")
        # The producer of the row is `SemanticShift.assess`; the test writes the stored time.
        connection.execute('UPDATE monitoring_semantic_shift_assessments SET recorded_at=%s::timestamptz', (value,))
    data = detail(m1, saved['assessment_id'])
    assert data['assessment_id'] == saved['assessment_id']
    assert m1.data('/assessments?method=semantic_shift')['assessment_count'] == 1


def test_e77_a_database_without_the_shift_tables(stack, tmp_path):
    env = Shift(stack, tmp_path)
    m1 = M1(env.recent)
    m1.semantic_shift = SemanticShift(env.recent, definition=D, method_version=V1)
    listed = m1.data('/assessments?method=semantic_shift')
    assert (listed['assessments'], listed['assessment_count'], listed['next_cursor']) == ([], 0, None)
    assert m1.error(f'{PATH}/{MISSING}') == (404, 'monitoring_semantic_assessment_not_found')
    assert 'assess_semantic_shift' not in m1.get('/topics/cushion')['allowed_actions']
    assert env.table_rows() == {}


def test_e129_a_fixture_transport_gives_transport_uncertain(env):
    from smi_review.configuration.simulation import FixtureResponsesTransport
    m1 = m1_of(env)
    route = m1.semantic_shift.model_route
    m1.semantic_shift = SemanticShift(env.recent, definition=D, model_route=route, model_transport=FixtureResponsesTransport(route, ()),
                                      model_credential='local-fixture-no-provider-credential', method_version=V1)
    assert m1.data('/topics')['methods']['semantic_shift']['model_ready'] is True
    assert 'assess_semantic_shift' in m1.get('/topics/cushion')['allowed_actions']
    receipt = assess(m1, env.w, env.b)
    assert receipt['status'] == 'assessed'
    data = detail(m1, receipt['assessment_id'])
    assert data['status'] == 'transport_uncertain'
    # The held liability: the admission stays dispatched with no settlement.
    assert m1.shift_costs.read(data['operation_id'], OPERATOR)['admission']['state'] == 'dispatched'


def test_e129_variant_the_controversy_method_gives_the_same_with_the_fixture(env):
    from smi_monitoring.semantic import ControversyThreshold, SemanticAlerts
    from smi_review.configuration.simulation import FixtureResponsesTransport
    m1 = m1_of(env)
    route = m1.semantic_shift.model_route
    m1.controversy = SemanticAlerts(env.recent, threshold=ControversyThreshold(1, 1), model_route=route,
                                    model_transport=FixtureResponsesTransport(route, ()), model_credential='local-fixture-no-provider-credential', clock=env.clock)
    judged = m1.judge(env.w)
    assert judged['status'] == 'assessed'
    status = env.rows('SELECT status FROM monitoring_semantic_assessments WHERE id=%s', judged['assessment_id'])[0]['status']
    assert status == 'transport_uncertain'


def test_ac10_the_receipt_of_each_stored_status(env):
    m1 = m1_of(env)
    m1.shift_model.output = {'judgments': []}
    receipt = assess(m1, env.w, env.b)
    assert receipt['status'] == 'assessed' and receipt['alert_id'] is None
    assert detail(m1, receipt['assessment_id'])['status'] == 'invalid'
