"""S20 M1 reads at their limits, across topics and through the composed application (AC1-AC5, AC7-AC9)."""

import json
from typing import Any

import pytest

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.polling.store import ActivationNotFound, IntervalAttempted
from smi_monitoring.recent.rules import StateUnreadable, TopicVersionConflict
from smi_review import ReviewApp
from smi_review.monitoring_reads import M1_REASONS, MonitoringReads, m1_fault
from decisions_support import served
from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import M1, NEUTRAL, UNREADABLE, copy_rows, digest, live_topic, set_stored
from test_client_foundation import exchange
from test_monitoring_planning import SCOPE, campaigns as shared_campaigns, monitoring as shared_monitoring
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io
from test_s19_live_volume import offline_window, review_app

no_external_io, campaigns, monitoring = recent_no_external_io, shared_campaigns, shared_monitoring
R = '11111111-2222-4333-8444-555555555555'


@pytest.fixture
def m1(stack, tmp_path):
    return M1(live_topic(stack, tmp_path))


@pytest.fixture
def pair(m1):
    return (save_live_window(m1.recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2)),
            save_live_window(m1.recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100), pagination_remaining=True))


# --- History across topics -------------------------------------------------------------------

def test_e09_e11_the_topic_filter_keeps_exactly_the_rows_of_the_topic(m1, pair):
    m1.configure('serum')
    serum = [save_live_window(m1.recent, OPERATOR, end, posts_in(end, 1, first=700), topic_key='serum') for end in (BASELINE_END, DETECTION_END)]
    cushion_ids = {m1.assess(*windows)['assessment_id'] for windows in ((pair[1], pair[0]), (pair[1], None), (pair[0], None))}
    serum_ids = {m1.assess(*windows)['assessment_id'] for windows in ((serum[1], serum[0]), (serum[0], None))}
    everything = m1.data('/assessments?method=volume')
    for topic, expected in (('cushion', cushion_ids), ('serum', serum_ids)):
        data = m1.data('/assessments?method=volume&topic=' + topic)
        assert {row['assessment_id'] for row in data['assessments']} == expected and data['assessment_count'] == len(data['assessments']) == len(expected)
        assert expected <= {row['assessment_id'] for row in everything['assessments']}
    assert (len(cushion_ids), len(serum_ids), everything['assessment_count']) == (3, 2, 5)


# --- Feature pairs ---------------------------------------------------------------------------

def test_e15_a_volume_threshold_without_a_controversy_threshold(m1, pair):
    half = M1(m1.recent, controversy=None)
    methods = half.data('/topics')['methods']
    assert methods['controversy']['threshold'] is None and methods['controversy']['model_ready'] is True and methods['volume']['threshold'] is not None
    actions = half.get('/topics/cushion')['allowed_actions']
    assert 'assess_volume' in actions and 'assess_controversy' not in actions
    assert half.refusal('/assessments/controversy', {'window_id': pair[1]}) == (503, 'controversy_threshold_unconfigured')
    assert half.assess(pair[1], pair[0])['outcome'] == 'significant_change'


def test_e21_an_edit_keeps_the_enabled_activation(m1):
    activation = m1.receipt('/topics/cushion/activation', {'first_window_end': '2026-10-28T11:00:00Z', 'confirmed': True}, head=1)['activation_id']
    before = digest(m1.db)['monitoring_poll_activations']
    assert m1.configure(head=1, query='two')[1]['data']['status'] == 'configured'
    assert digest(m1.db)['monitoring_poll_activations'] == before and len(before) == 1
    data = m1.data('/topics/cushion')
    assert len(data['activations']) == 1
    assert data['polling_state'] == 'reactivation_required' and data['activations'][0]['activation_id'] == activation and data['activations'][0]['enabled'] is True


def test_e22_offline_windows_give_the_same_values_in_both_versions(m1, tmp_path):
    baseline = offline_window(m1.recent, tmp_path, BASELINE_END, 1, 1)
    detection = offline_window(m1.recent, tmp_path, DETECTION_END, 4, 100)
    old = M1(m1.recent, version='1')
    first, second = (app.data('/assessments/volume/' + app.assess(detection, baseline)['assessment_id']) for app in (old, m1))
    assert first['comparison'] == second['comparison'] == {'baseline_posts': 1, 'detection_posts': 4, 'increase_posts': 3, 'ratio': 4.0, 'count_bound': 'exact'}
    assert (first['outcome'], first['limitations']) == (second['outcome'], second['limitations']) == ('significant_change', [])
    assert first['assessment_id'] != second['assessment_id'] and second['windows']['detection']['sample_kind'] == 'synthetic_sample'
    assert 'detection_count_bound' not in old.volume.read_assessment(first['assessment_id'], OPERATOR)['comparison']


# --- Pages -----------------------------------------------------------------------------------

@pytest.mark.parametrize('damage', ['[]', '[' * 33 + ']' * 33])
def test_e28_a_damaged_cursor_row_does_not_stop_the_pages(m1, pair, damage):
    first, second = m1.assess(pair[1], pair[0]), m1.assess(pair[1])
    members = m1.data('/windows/' + pair[1])['members']
    assert len(members) == 10
    capture = members[0]['observation_id']
    set_stored(m1.db, 'monitoring_windows', 'coverage', damage, {'id': pair[1]})
    set_stored(m1.db, 'recent_x_observations', 'body', damage, {'id': capture})
    for row in (first, second):
        set_stored(m1.db, 'monitoring_volume_assessments', 'method', damage, {'id': row['assessment_id']})
    windows, sizes = m1.follow('/topics/cushion/windows', 'windows', limit=1)
    assert len(windows) == 2 and [row['window_id'] for row in windows] == [pair[1], pair[0]] and sizes == [1, 1] and windows[0]['collection_status'] == UNREADABLE
    members, sizes = m1.follow('/windows/' + pair[1], 'members', limit=1)
    assert len(members) == len({row['observation_id'] for row in members}) == 10 and sizes == [1] * 10 and members[0]['body'] == UNREADABLE
    captures, sizes = m1.follow('/topics/cushion/captures', 'captures', limit=1)
    assert len(captures) == len({row['observation_id'] for row in captures}) == 12 and sizes == [1] * 12
    rows, sizes = m1.follow('/assessments', 'assessments', method='volume', limit=1)
    assert len(rows) == 2 and {row['assessment_id'] for row in rows} == {first['assessment_id'], second['assessment_id']} and sizes == [1, 1]
    assert [row['method_version'] for row in rows] == [UNREADABLE, UNREADABLE]


def test_e30_a_capture_that_arrives_between_two_pages_hides_no_older_capture(m1, tmp_path):
    offline_window(m1.recent, tmp_path, BASELINE_END, 4, 1)
    captures = m1.data('/topics/cushion/captures')['captures']
    known = {row['observation_id'] for row in captures}
    page = m1.data('/topics/cushion/captures?limit=2')
    assert len(captures) == 4 and len(page['captures']) == 2
    offline_window(m1.recent, tmp_path, DETECTION_END, 1, 900)
    seen, cursor = {row['observation_id'] for row in page['captures']}, page['next_cursor']
    while cursor is not None:
        page = m1.data('/topics/cushion/captures?limit=2&cursor=' + cursor)
        seen |= {row['observation_id'] for row in page['captures']}
        cursor = page['next_cursor']
    assert len(known) == 4 and known <= seen


def test_e27_fifty_topics_and_policies_at_their_longest_values_fit(m1):
    copy_rows(m1.db, 'monitoring_topics', 49, "jsonb_build_object('id',gen_random_uuid(),'topic_key',rpad('t'||n,80,'x'))")
    copy_rows(m1.db, 'monitoring_source_policies', 49, "jsonb_build_object('context_id','p'||n||repeat(chr(1),2000),'document',"
                                                      "a.document||jsonb_build_object('context_id','p'||n||repeat(chr(1),2000)))")
    with m1.db.connect() as connection:
        # The producer of the copied revision is `RecentMonitoring.configure`; the copies and the longest query are made by the test.
        connection.execute("INSERT INTO monitoring_topic_revisions SELECT (jsonb_populate_record(NULL::monitoring_topic_revisions,to_jsonb(r)||"
                           "jsonb_build_object('id',gen_random_uuid(),'topic_id',t.id,'request_id','bulk-'||t.topic_key))).* "
                           'FROM monitoring_topic_revisions r,monitoring_topics t WHERE t.id<>r.topic_id')
        connection.execute("UPDATE monitoring_topic_revisions SET document=document||jsonb_build_object('query',repeat(chr(1),200))")
    data = m1.data('/topics')
    assert (data['topic_count'], len(data['topics']), data['topics_truncated']) == (50, 50, False)
    assert (data['policy_count'], len(data['policies']), data['policies_truncated']) == (50, 50, False)
    assert {row['query'] for row in data['topics']} == {'\x01' * 200} and [row['topic_key'] for row in data['topics']] == sorted(row['topic_key'] for row in data['topics'])


# --- MR9 -------------------------------------------------------------------------------------

def test_e157_the_newest_fifty_snapshot_questions(monitoring):
    store = monitoring[0]
    actor = ActorContext('local', OPERATOR.actor_id, 'human')
    created = store.start(SCOPE, actor, request_id='first')['investigation_id']
    copy_rows(store.db, 'monitoring_investigations', 50, "jsonb_build_object('id',gen_random_uuid(),'request_id','bulk-'||n,'created_at',a.created_at-n*interval '1 minute')")
    with store.db.connect() as connection:
        # The producer of the copied scope is `MonitoringStore.start`; the copies and the changed documents are made by the test.
        connection.execute("INSERT INTO investigation_scopes SELECT (jsonb_populate_record(NULL::investigation_scopes,to_jsonb(s)||"
                           "jsonb_build_object('id',gen_random_uuid(),'investigation_id',i.id))).* FROM investigation_scopes s,monitoring_investigations i WHERE i.id<>s.investigation_id")
        ids = [str(row['id']) for row in connection.execute('SELECT id FROM monitoring_investigations ORDER BY created_at DESC,id').fetchall()]
        connection.execute("UPDATE investigation_scopes SET document=document||jsonb_build_object('question',repeat('가',501)) WHERE investigation_id=%s", (ids[1],))
        connection.execute("UPDATE investigation_scopes SET document=document||jsonb_build_object('market_context',repeat(chr(1),100000)) WHERE investigation_id=%s", (ids[2],))
        connection.execute("UPDATE investigation_scopes SET document=document||jsonb_build_object('question',repeat('x',500)) WHERE investigation_id=%s", (ids[3],))
        connection.execute("UPDATE investigation_scopes SET document='[]' WHERE investigation_id=%s", (ids[4],))
    body = snapshots(store)
    rows = body['data']['investigations']
    assert (len(rows), body['data']['investigation_count'], body['data']['investigations_truncated'], body['content_state']) == (50, 51, True, 'source_free')
    assert ids[0] == created and [row['investigation_id'] for row in rows] == ids[:50]
    assert set(rows[0]) == {'investigation_id', 'question', 'market_context', 'scope_version', 'insight_version', 'owner_id', 'created_at', 'truncated_fields'}
    assert (rows[0]['question'], rows[0]['truncated_fields'], rows[0]['scope_version'], rows[0]['insight_version']) == (SCOPE.question, [], 1, 0)
    assert (rows[1]['question'], rows[1]['truncated_fields']) == ('가' * 500, ['question'])
    assert (rows[2]['market_context'], rows[2]['truncated_fields']) == ('\x01' * 500, ['market_context'])
    assert (rows[3]['question'], rows[3]['truncated_fields']) == ('x' * 500, [])
    assert (rows[4]['question'], rows[4]['market_context'], rows[4]['truncated_fields']) == (UNREADABLE, UNREADABLE, [])


def snapshots(store):
    from smi_review.api.router import ApiRouter
    unused: Any = object()
    routes = MonitoringReads(unused, unused, unused, unused, store, lambda: OPERATOR, monitoring_operator=False).routes()
    response = ApiRouter(actor=OPERATOR, csrf='t', routes=routes).handle('GET', '/api/v1/monitoring/snapshots')
    assert response.status == 200 and len(response.body) <= 1_048_576
    return json.loads(response.body)


# --- Faults ----------------------------------------------------------------------------------

def test_e158_each_owner_exception_and_code_gives_its_fault():
    def fault(error):
        found = m1_fault(error)
        return found.status, found.code, found.retry_kind, found.detail
    assert fault(StateUnreadable()) == (409, 'conflict', 'operator-reconciliation', {'reason': 'monitoring_state_unreadable'})
    assert fault(IntervalAttempted()) == (409, 'conflict', 'new-human-request', {'reason': 'monitoring_poll_interval_attempted'})
    assert fault(ActivationNotFound())[:2] == (404, 'not_found') and fault(ActivationNotFound())[3] == {'reason': 'monitoring_poll_activation_not_found'}
    conflict = fault(TopicVersionConflict('monitoring_topic_version_conflict', 1, 2))
    assert conflict[:2] == (409, 'conflict') and conflict[3] == {'reason': 'monitoring_topic_version_conflict', 'expected_head': 1, 'current_head': 2}
    assert fault(EvidenceError('some_record_not_found')) == (404, 'not_found', 'same-read', {'reason': None})
    assert fault(EvidenceError('invalid_other'))[:2] == (400, 'invalid_request') and fault(EvidenceError('other'))[:2] == (503, 'unavailable')
    statuses = [fault(EvidenceError(code))[0] for code in M1_REASONS if code not in ('monitoring_topic_version_conflict',)]
    assert [statuses.count(status) for status in (404, 409, 400, 503)] == [6, 19, 19, 10]


# --- The composed application ----------------------------------------------------------------

def test_e64_the_application_starts_with_no_connection():
    class Unused:
        dsn = schema = 'unused'

        def connect(self):
            raise AssertionError('a connection at start')
    database: Any = Unused()
    app = ReviewApp(database, OPERATOR.actor_id, monitoring_operator=True)
    assert sum(route.pattern.startswith('/monitoring/') for route in app.api.routes) == 24


def test_e79_the_app_serves_the_routes_and_refuses_a_foreign_request_before_the_body(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    app = review_app(stack, recent, monitoring_operator=True)
    with served(app) as api:
        status, body = api.get('/monitoring/topics/cushion')
        assert (status, body['data']['topic_key'], body['allowed_actions']) == (200, 'cushion', ['configure_topic', 'activate_topic'])
        before = digest(recent.db)
        assert api.post('/monitoring/topics/cushion/revisions', raw=b'{', csrf=False)[0] == 403
        status, _, _ = exchange(api.url, 'POST', '/api/v1/monitoring/topics/cushion/revisions', raw=b'{',
                                headers={'X-CSRF-Token': app.csrf, 'Origin': 'http://foreign.example'})
        assert status == 403 and api.post('/monitoring/topics/cushion/revisions', raw=b'{')[0] == 400 and digest(recent.db) == before
        status, body = api.post('/monitoring/topics/cushion/revisions', {'request_id': R, 'expected_head': 1, 'payload': {**NEUTRAL, 'query': 'two'}})
    assert (status, body['data']['status'], body['data']['version']) == (200, 'configured', 2)
