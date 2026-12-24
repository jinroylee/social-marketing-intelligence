"""S20 M1 commands MC1-MC6 over real owners: order, receipts, replays, limits and refusals that write nothing (AC4, AC5)."""

import json
import threading
import unicodedata
import uuid

import pytest

from smi_monitoring.recent import OfflineXRoute
from live_x_support import BASELINE_END, DETECTION_END, live_reply, posts_in, save_live_window
from s20_support import M1, NEUTRAL, copy_rows, digest, fill_observations, fill_windows, live_topic, set_stored
from test_recent_monitoring import OPERATOR, POLICY, READER, RECORD, fixture_route, no_external_io as recent_no_external_io
from test_s19_live_volume import offline_window
from test_s19_live_windows import WORKER, simulate

no_external_io = recent_no_external_io
KEYS = ('status', 'topic_key', 'version', 'activation_id', 'window_id', 'assessment_id', 'alert_id', 'outcome')
ELEVEN = '2026-10-28T11:00:00+00:00'
R = '11111111-2222-4333-8444-555555555555'


@pytest.fixture
def m1(stack, tmp_path):
    return M1(live_topic(stack, tmp_path))


@pytest.fixture
def pair(m1):
    return (save_live_window(m1.recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2)),
            save_live_window(m1.recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100), pagination_remaining=True))


def activate(m1, end=ELEVEN, *, head=1, **options):
    return m1.receipt('/topics/cushion/activation', {'first_window_end': end, 'confirmed': True}, head=head, **options)


def receipt(status, **values):
    return {**dict.fromkeys(KEYS), 'status': status, **values}


# --- MC1 -------------------------------------------------------------------------------------

QUERIES = ['Aster는', 'Asterの新作', '新作Aster', unicodedata.normalize('NFC', 'Café'), unicodedata.normalize('NFD', 'Café'), 'ＡＢＣ', 'Straße', 'İpek',
           '쿠션을', '쿠', '!!', '😀', '-term', 'not term', 'x' * 200]
# The installed live validator takes no query without a letter and none with a combining mark.
BLOCKED = ('!!', '😀', unicodedata.normalize('NFD', 'Café'))


def test_e01_to_e08_a_query_stays_the_literal_text(m1):
    for number, query in enumerate(QUERIES, 2):
        assert m1.configure(head=number - 1, query=query)[1]['data'] == receipt('configured', topic_key='cushion', version=number)
        found = m1.data('/topics/cushion')
        assert found['current']['settings']['query'] == query and found['version'] == number
        assert ('live_x_literal_query_required' in found['activation_blockers']) == (query in BLOCKED)
    assert len(QUERIES) == 15 and found['revision_count'] == len(found['revisions']) == 16
    assert [row['settings']['query'] for row in found['revisions']] == [*reversed(QUERIES), 'cushion']


@pytest.mark.parametrize('name, values', [
    ('query', ['', '   ', 'x' * 201]), ('cadence_minutes', [0, 1441]), ('window_minutes', [0, 10_081]), ('max_records', [0, 101]), ('retention_hours', [0, 721])])
def test_e07_e13_a_setting_outside_its_range(m1, name, values):
    for value in values:
        assert m1.refusal('/topics/cushion/revisions', {**NEUTRAL, name: value}, head=1) == (400, 'invalid_monitoring_topic_' + name)


@pytest.mark.parametrize('name, values', [('cadence_minutes', [1, 1440]), ('window_minutes', [1, 10_080]), ('max_records', [1, 100]), ('retention_hours', [1, 720])])
def test_e14_a_setting_at_its_bound(m1, name, values):
    for head, value in enumerate(values, 1):
        assert m1.configure(head=head, **{name: value})[0] == 200
        assert m1.data('/topics/cushion')['current']['settings'][name] == value


def test_e33_e90_a_null_head_creates_and_a_conflict_carries_both_heads(m1):
    assert m1.configure('serum')[1]['data'] == receipt('configured', topic_key='serum', version=1)
    before = digest(m1.db)
    status, body = m1.configure('serum')
    assert (status, body['error']['reason'], body['error']['expected_head'], body['error']['current_head']) == (409, 'monitoring_topic_version_conflict', 0, 1)
    status, body = m1.configure('cushion', head=5)
    assert (body['error']['expected_head'], body['error']['current_head'], body['error']['retry_kind']) == (5, 1, 'new-human-request')
    status, body = m1.configure('absent', head=3)
    assert (status, body['error']['expected_head'], body['error']['current_head']) == (409, 3, 0)
    assert digest(m1.db) == before


def test_e74_a_replay_returns_the_saved_version_and_a_changed_body_conflicts(m1):
    assert m1.configure(head=1, request_id=R, query='one')[1]['data']['version'] == 2
    m1.configure(head=2, query='two')
    assert m1.configure(head=1, request_id=R, query='one')[1]['data'] == receipt('duplicate', topic_key='cushion', version=2)
    before = digest(m1.db)
    for change in ({'query': 'x'}, {'cadence_minutes': 30}, {'window_minutes': 60}, {'max_records': 5}, {'retention_hours': 5}, {'source_policy_id': 'other'}):
        status, body = m1.configure(head=1, request_id=R, **{'query': 'one', **change})
        assert (status, body['error']['reason']) == (409, 'monitoring_topic_request_conflict')
    status, body = m1.configure('serum', request_id=R, query='one')
    assert (status, body['error']['reason']) == (409, 'monitoring_topic_request_conflict') and digest(m1.db) == before
    assert activate(m1, head=3, request_id=R)['status'] == 'activated'
    revisions = m1.data('/topics/cushion')['revisions']
    assert len(revisions) == 3 and revisions[1]['request_id'] == 'm1:configure:' + R


def test_e131_e132_the_topic_and_revision_limits_and_the_policy(m1):
    assert m1.refusal('/topics/cushion/revisions', {**NEUTRAL, 'source_policy_id': 'absent'}, head=1) == (400, 'monitoring_source_policy_not_found')
    copy_rows(m1.db, 'monitoring_topics', 48, "jsonb_build_object('id',gen_random_uuid(),'topic_key','bulk-'||n)")
    assert m1.get('/topics')['allowed_actions'] == ['configure_topic']
    assert m1.configure('fiftieth')[0] == 200
    assert m1.get('/topics')['allowed_actions'] == []
    assert m1.refusal('/topics/one-more/revisions', NEUTRAL, send_head=True) == (409, 'monitoring_topic_limit')
    copy_rows(m1.db, 'monitoring_topic_revisions', 99, "jsonb_build_object('id',gen_random_uuid(),'version',n+1,'request_id','bulk-'||n)")
    with m1.db.connect() as connection:
        # The producer of the topic is `RecentMonitoring.configure`; the head of the 100 copied revisions is made by the test.
        key = connection.execute('UPDATE monitoring_topics t SET version=100 FROM (SELECT topic_id FROM monitoring_topic_revisions GROUP BY 1 HAVING count(*)=100) r '
                                 'WHERE t.id=r.topic_id RETURNING topic_key').fetchone()['topic_key']
    body = m1.get('/topics/' + key)
    assert body['data']['revision_count'] == len(body['data']['revisions']) == 100 and 'configure_topic' not in body['allowed_actions']
    assert m1.refusal(f'/topics/{key}/revisions', NEUTRAL, head=100) == (409, 'monitoring_topic_revision_limit')


# --- MC2 and MC3 -----------------------------------------------------------------------------

def test_e75_e76_the_receipts_and_replays_of_an_activation_and_a_pause(m1):
    first = activate(m1, request_id=R)
    assert first == receipt('activated', topic_key='cushion', version=1, activation_id=first['activation_id'])
    paused = m1.receipt('/topics/cushion/pause', {'activation_id': first['activation_id']})
    assert paused == receipt('paused', topic_key='cushion', activation_id=first['activation_id'])
    m1.configure(head=1, query='two')
    second = activate(m1, head=2)
    before = digest(m1.db)
    assert m1.receipt('/topics/cushion/pause', {'activation_id': first['activation_id']}) == {**paused, 'status': 'duplicate'}
    assert digest(m1.db) == before
    m1.recent.set_policy({**POLICY, 'revoked': True}, OPERATOR, expected_version=1)
    m1.recent.clock.advance(days=8)
    assert activate(m1, request_id=R) == {**first, 'status': 'duplicate'}
    activations = m1.data('/topics/cushion')['activations']
    assert len(activations) == 2
    assert {row['activation_id']: row['enabled'] for row in activations} == {first['activation_id']: False, second['activation_id']: True}
    assert m1.refusal('/topics/cushion/activation', {'first_window_end': '2026-10-28T12:00:00Z', 'confirmed': True}, head=1, request_id=R) \
        == (409, 'monitoring_poll_activation_conflict')


@pytest.mark.parametrize('settings, blockers', [
    ({}, []), ({'query': '!!'}, ['live_x_literal_query_required']), ({'window_minutes': 10_080}, ['live_x_recent_time_limit']),
    ({'query': '𠀀' * 200}, ['live_x_request_byte_limit']), ({'query': '_' * 200}, [])])
def test_e59_the_offer_and_the_first_blocker_equal_the_command(m1, settings, blockers):
    m1.configure(head=1, **settings)
    body = m1.get('/topics/cushion')
    end = body['data']['suggested_first_window_end']
    assert end == ELEVEN and body['data']['activation_blockers'] == blockers
    assert ('activate_topic' in body['allowed_actions']) == (blockers == [])
    if blockers:
        assert m1.refusal('/topics/cushion/activation', {'first_window_end': end, 'confirmed': True}, head=2) == (400, blockers[0])
    else:
        assert activate(m1, end, head=2)['status'] == 'activated'


def test_e99_e100_e101_the_s20_a02_journey(m1, monkeypatch):
    first = activate(m1)
    m1.recent.clock.advance(hours=1)
    simulate(monkeypatch, [live_reply(posts_in(ELEVEN, 2))])
    assert m1.polling.run_due(WORKER)['status'] == 'collected'
    m1.configure(head=1, query='cushion two')
    sent = simulate(monkeypatch, [])
    m1.recent.clock.advance(hours=1)
    assert m1.polling.run_due(WORKER) == {'status': 'waiting', 'reason': 'monitoring_poll_reactivation_required', 'topic_key': 'cushion'} and sent == []
    twelve = '2026-10-28T12:00:00+00:00'
    command = {'first_window_end': twelve, 'confirmed': True}
    assert m1.refusal('/topics/cushion/activation', command, head=2) == (409, 'monitoring_poll_already_active')
    m1.receipt('/topics/cushion/pause', {'activation_id': first['activation_id']})
    assert m1.refusal('/topics/cushion/activation', {**command, 'first_window_end': ELEVEN}, head=2) == (409, 'monitoring_poll_interval_attempted')
    offline = m1.receipt('/topics/cushion/collections', {'window_end': twelve}, head=2)
    assert activate(m1, twelve, head=2)['version'] == 2
    found = m1.data('/topics/cushion')
    assert found['polling_state'] == 'active' and len(found['activations']) == 2 and found['activations'][0]['topic_version'] == 2
    assert m1.polling.run_due(WORKER)['status'] == 'duplicate' and sent == []
    activations, windows = m1.data('/topics/cushion')['activations'], m1.data('/topics/cushion/windows')['windows']
    assert len(activations) == 2 and activations[0]['next_window_end'] == '2026-10-28T13:00:00+00:00'
    assert len(windows) == 2 and windows[0]['window_id'] == offline['window_id']


def test_e82_a_pause_while_the_worker_waits_discards_the_response(m1, monkeypatch):
    activation = activate(m1)['activation_id']
    m1.recent.clock.advance(hours=1)
    status, raw, headers = live_reply(posts_in(ELEVEN, 2))
    paused = []

    def respond(request, timeout):
        paused.append(m1.receipt('/topics/cushion/pause', {'activation_id': activation})['status'])
        from live_x_support import _Reply
        return _Reply(status, raw, headers)

    from smi_monitoring.polling import route
    monkeypatch.setattr(route, 'open_no_redirect', respond)
    assert m1.polling.run_due(WORKER)['status'] == 'discarded' and paused == ['paused']
    attempts = m1.data('/topics/cushion')['attempts']
    assert len(attempts) == 1
    attempt = attempts[0]
    assert (attempt['state'], attempt['reason'], attempt['window_id']) == ('discarded', 'monitoring_poll_authority_changed', None)
    assert attempt['operation_id'] and len(digest(m1.db)['cost_operations']) == 1


@pytest.mark.parametrize('path, payload', [
    ('/topics/cushion/activation', {'first_window_end': '0001-01-01T00:00:00+05:00', 'confirmed': True}),
    ('/topics/cushion/activation', {'first_window_end': '9999-12-31T23:59:59-05:00', 'confirmed': True}),
    ('/topics/cushion/collections', {'window_end': '9999-12-31T23:59:59-05:00'}), ('/topics/cushion/collections', {'window_end': 'soon'}),
    ('/topics/cushion/collections', {'window_end': '2026-10-28T12:00:00.' + '1' * 300_000 + '+00:00'})])
def test_e39_e43_a_time_outside_the_range(m1, path, payload):
    status, reason = m1.refusal(path, payload, head=1)
    assert status == 400 and reason in ({'invalid_recent_x_time'} if len(str(payload)) < 1000 else {'invalid_recent_x_time', 'invalid_recent_x_window'})
    assert '1' * 100 not in json.dumps(m1.post(path, payload, head=1)[1])


def test_a_time_without_a_zone_keeps_its_own_reason(m1):
    assert m1.refusal('/topics/cushion/collections', {'window_end': '2026-10-28T10:00:00'}, head=1)[1] == 'recent_x_timezone_required'


def test_a_pause_of_another_activation_and_an_unknown_topic(m1):
    assert m1.refusal('/topics/cushion/pause', {'activation_id': R}) == (404, 'monitoring_poll_activation_not_found')
    assert m1.refusal('/topics/absent/pause', {'activation_id': R}) == (404, 'monitoring_poll_activation_not_found')
    assert m1.refusal('/topics/absent/collections', {'window_end': DETECTION_END}, head=1) == (404, 'monitoring_topic_not_found')
    assert m1.refusal('/topics/absent/activation', {'first_window_end': ELEVEN, 'confirmed': True}, head=1) == (404, 'monitoring_topic_not_found')


# --- MC4 -------------------------------------------------------------------------------------

def test_e77_e125_a_collected_end_reopens_before_every_other_check(m1, tmp_path):
    window = offline_window(m1.recent, tmp_path, DETECTION_END, 2, 1)
    m1.configure(head=1, cadence_minutes=45)
    m1.recent.clock.advance(days=13)
    assert m1.receipt('/topics/cushion/collections', {'window_end': DETECTION_END}, head=1) == receipt('duplicate', topic_key='cushion', window_id=window)
    assert m1.refusal('/topics/cushion/collections', {'window_end': BASELINE_END}, head=2) == (400, 'invalid_recent_x_window')


def test_e81_a_collection_waits_for_a_save_and_then_conflicts(m1, tmp_path):
    m1.recent.route = fixture_route(tmp_path)
    held, result = threading.Event(), []

    def save():
        with m1.db.connect() as connection:
            m1.recent.snapshot(connection)
            held.set()
            thread.start()
            thread.join(0.5)
            assert thread.is_alive()
            # The producer of a revision is `RecentMonitoring.configure`; this open save of a second writer is made by the test.
            connection.execute("INSERT INTO monitoring_topic_revisions SELECT (jsonb_populate_record(r,jsonb_build_object('id',gen_random_uuid(),'version',2,'request_id','w'))).* "
                               'FROM monitoring_topic_revisions r'.replace('(r,', '(NULL::monitoring_topic_revisions,to_jsonb(r)||'))
            connection.execute('UPDATE monitoring_topics SET version=2')

    thread = threading.Thread(target=lambda: result.append(m1.post('/topics/cushion/collections', {'window_end': DETECTION_END}, head=1)))
    save()
    thread.join(10)
    status, body = result[0]
    assert held.is_set() and (status, body['error']['reason']) == (409, 'monitoring_topic_version_conflict')
    assert (body['error']['expected_head'], body['error']['current_head']) == (1, 2)
    assert m1.data('/topics/cushion/windows')['window_count'] == 0


@pytest.mark.parametrize('content', [None, b'{', b'[]', json.dumps({'coverage': 'x', 'records': []}).encode(), b' ' * 262_145,
                                     json.dumps({'coverage': 'complete', 'records': [RECORD] * 201}).encode(),
                                     json.dumps({'coverage': 'complete', 'records': [{**RECORD, 'text': 5}]}).encode(),
                                     json.dumps({'coverage': 'complete', 'records': [{**RECORD, 'captured_at': '2026-10-28T09:00:00'}]}).encode(),
                                     json.dumps({'coverage': 'complete', 'records': [{**RECORD, 'published_at': 'soon'}]}).encode(),
                                     json.dumps({'coverage': 'complete', 'records': [{**RECORD, 'captured_at': '2026-10-28T10:02:00Z'}]}).encode()],
                         ids=['missing', 'not_json', 'list', 'coverage', 'bytes', 'records', 'text', 'no_zone', 'time', 'future_capture'])
def test_e66_e152_each_refusal_of_the_local_file_is_one_reason(m1, tmp_path, content):
    path = tmp_path / 'fixture.json'
    if content is not None:
        path.write_bytes(content)
    m1.recent.route = OfflineXRoute(path)
    before = digest(m1.db)
    status, body = m1.post('/topics/cushion/collections', {'window_end': DETECTION_END}, head=1)
    assert (status, body['error']['code'], body['error']['reason']) == (503, 'configuration_required', 'recent_x_fixture_unavailable')
    assert digest(m1.db) == before


def test_e126_e133_the_collection_limits_and_their_offer(m1, tmp_path):
    offline_window(m1.recent, tmp_path, DETECTION_END, 1, 1)
    fill_observations(m1.db, 19_998)
    assert 'collect_offline' in m1.get('/topics/cushion')['allowed_actions']
    fill_observations(m1.db, 1, prefix='8000')
    assert 'collect_offline' not in m1.get('/topics/cushion')['allowed_actions']
    record = {**RECORD, 'capture_id': 'new', 'native_id': '777', 'published_at': '2026-10-28T07:30:00Z', 'captured_at': '2026-10-28T07:40:00Z',
              'metric_measured_at': None, 'metrics': {}}
    m1.recent.route = fixture_route(tmp_path, [record])
    assert m1.refusal('/topics/cushion/collections', {'window_end': BASELINE_END}, head=1) == (409, 'recent_x_observation_limit')
    m1.recent.route = None
    assert m1.refusal('/topics/cushion/collections', {'window_end': BASELINE_END}, head=1) == (503, 'recent_x_fixture_unavailable')
    assert 'collect_offline' not in m1.get('/topics/cushion')['allowed_actions']


def test_e116_e133_the_window_limit(m1, tmp_path):
    offline_window(m1.recent, tmp_path, DETECTION_END, 1, 1)
    fill_windows(m1.db, 998)
    assert 'collect_offline' in m1.get('/topics/cushion')['allowed_actions']
    fill_windows(m1.db, 1, before='2020-01-01T00:00:00Z')
    body = m1.get('/topics/cushion')
    assert body['data']['activation_blockers'] == ['recent_x_window_limit'] and not {'collect_offline', 'activate_topic'} & set(body['allowed_actions'])
    assert m1.refusal('/topics/cushion/collections', {'window_end': BASELINE_END}, head=1) == (409, 'recent_x_window_limit')
    assert m1.refusal('/topics/cushion/activation', {'first_window_end': ELEVEN, 'confirmed': True}, head=1) == (409, 'recent_x_window_limit')


def test_a_revoked_policy_refuses_the_collection(m1, tmp_path):
    m1.recent.route = fixture_route(tmp_path)
    m1.recent.set_policy({**POLICY, 'can_retain': False}, OPERATOR, expected_version=1)
    assert m1.refusal('/topics/cushion/collections', {'window_end': DETECTION_END}, head=1) == (409, 'recent_x_collection_not_permitted')
    assert 'collect_offline' not in m1.get('/topics/cushion')['allowed_actions']


# --- MC5 and MC6 -----------------------------------------------------------------------------

def test_e128_e78_the_receipts_of_the_assessment_commands(m1, pair):
    first = m1.assess(pair[1], pair[0], request_id=R)
    assert first == receipt('assessed', window_id=pair[1], assessment_id=first['assessment_id'], alert_id=first['alert_id'], outcome='significant_change')
    judged = m1.judge(pair[1], request_id=R)
    assert judged == receipt('assessed', window_id=pair[1], assessment_id=judged['assessment_id'], alert_id=judged['alert_id'], outcome='possible_controversy')
    assert first['alert_id'] and judged['alert_id'] and len(m1.model.calls) == 1
    assert m1.assess(pair[1], pair[0]) == {**first, 'status': 'duplicate'} and m1.judge(pair[1]) == {**judged, 'status': 'duplicate'}
    m1.recent.withdraw('100', OPERATOR)
    assert m1.assess(pair[1], pair[0], request_id=R) == {**first, 'status': 'duplicate'}
    assert m1.judge(pair[1], request_id=R) == {**judged, 'status': 'duplicate'} and len(m1.model.calls) == 1
    missing = m1.assess(pair[0])
    assert (missing['status'], missing['outcome'], missing['alert_id']) == ('assessed', 'not_assessable', None)


def test_an_unknown_window_and_an_absent_configuration(m1, stack, pair):
    assert m1.refusal('/assessments/volume', {'detection_window_id': R, 'baseline_window_id': None}) == (404, 'monitoring_window_not_found')
    assert m1.refusal('/assessments/controversy', {'window_id': R}) == (404, 'monitoring_window_not_found')
    bare = M1(m1.recent, volume=None, controversy=None)
    assert bare.refusal('/assessments/volume', {'detection_window_id': pair[1], 'baseline_window_id': None}) == (503, 'volume_threshold_unconfigured')
    assert bare.refusal('/assessments/controversy', {'window_id': pair[1]}) == (503, 'controversy_threshold_unconfigured')
    methods = bare.data('/topics')['methods']
    assert methods['volume']['threshold'] is methods['controversy']['threshold'] is None and methods['controversy']['model_ready'] is True
    assert not {'assess_volume', 'assess_controversy'} & set(bare.get('/topics/cushion')['allowed_actions'])


UNREADY = [('model_route', None, 'model_route_unavailable'), ('model_credential', None, 'model_credential_unavailable'),
           ('model_credential', '  ', 'model_credential_unavailable')]


@pytest.mark.parametrize('name, value, reason', UNREADY)
def test_e135_a_model_that_is_not_ready(m1, pair, name, value, reason):
    ready = getattr(m1.controversy, name)
    setattr(m1.controversy, name, value)
    body = m1.get('/topics/cushion')
    assert body['data']['methods']['controversy']['model_ready'] is False and 'assess_controversy' not in body['allowed_actions']
    assert m1.refusal('/assessments/controversy', {'window_id': pair[1]}, request_id=R) == (503, reason)
    setattr(m1.controversy, name, ready)
    assert m1.judge(pair[1], request_id=R)['status'] == 'assessed' and len(m1.model.calls) == 1


def test_e137_a_replay_after_a_configuration_change_conflicts(m1, pair):
    m1.assess(pair[1], pair[0], request_id=R)
    m1.judge(pair[1], request_id=R)
    changed = M1(m1.recent, volume=(2, 3, 3), controversy=(1, 1))
    assert changed.refusal('/assessments/volume', {'detection_window_id': pair[1], 'baseline_window_id': pair[0]}, request_id=R) == (409, 'detection_request_conflict')
    assert changed.refusal('/assessments/controversy', {'window_id': pair[1]}, request_id=R) == (409, 'semantic_request_conflict')
    assert changed.model.calls == []


def test_e67_a_lost_model_response_is_saved_and_never_sent_again(m1, pair):
    def fail():
        raise OSError('lost')
    m1.model.on_call = fail
    saved = m1.judge(pair[1], request_id=R)
    assert (saved['status'], saved['outcome'], saved['alert_id']) == ('assessed', 'not_assessable', None)
    found = m1.data('/assessments/controversy/' + saved['assessment_id'])
    assert (found['status'], found['reason']) == ('transport_uncertain', 'model_transport_outcome_unknown') and found['operation_id']
    assert m1.judge(pair[1], request_id=R)['status'] == 'duplicate' and len(m1.model.calls) == 1


def test_ac7_a_damaged_settings_document_or_window_refuses_the_commands(m1, pair):
    set_stored(m1.db, 'monitoring_windows', 'coverage', '[]', {'id': pair[1]})
    assert m1.refusal('/assessments/volume', {'detection_window_id': pair[1], 'baseline_window_id': None}) == (409, 'monitoring_state_unreadable')
    with m1.db.connect() as connection:
        topic = connection.execute('SELECT id FROM monitoring_topics').fetchone()['id']
    set_stored(m1.db, 'monitoring_topic_revisions', 'document', '[]', {'topic_id': topic})
    body = m1.get('/topics/cushion')
    assert body['data']['activation_blockers'] == ['monitoring_state_unreadable'] and body['data']['suggested_first_window_end'] is None
    assert not {'activate_topic', 'collect_offline'} & set(body['allowed_actions']) and 'configure_topic' in body['allowed_actions']
    for path, payload in (('activation', {'first_window_end': ELEVEN, 'confirmed': True}), ('collections', {'window_end': '2026-10-28T09:00:00Z'})):
        assert m1.refusal('/topics/cushion/' + path, payload, head=1) == (409, 'monitoring_state_unreadable')
    status, error = m1.post('/topics/cushion/collections', {'window_end': '2026-10-28T09:00:00Z'}, head=1)
    assert error['error']['retry_kind'] == 'operator-reconciliation'
    assert m1.configure(head=1)[0] == 200


# --- Authority, receipts and data sets -------------------------------------------------------

def test_each_command_needs_the_operator_and_no_action_shows_without_the_role(m1, pair):
    reader = M1(m1.recent, operator=False)
    commands = [('/topics/cushion/revisions', NEUTRAL, 1), ('/topics/cushion/activation', {'first_window_end': ELEVEN, 'confirmed': True}, 1),
                ('/topics/cushion/pause', {'activation_id': R}, None), ('/topics/cushion/collections', {'window_end': DETECTION_END}, 1),
                ('/assessments/volume', {'detection_window_id': pair[1], 'baseline_window_id': None}, None), ('/assessments/controversy', {'window_id': pair[1]}, None)]
    for path, payload, head in commands:
        assert reader.refusal(path, payload, head=head) == (503, 'monitoring_operator_required')
    assert reader.get('/topics')['allowed_actions'] == reader.get('/topics/cushion')['allowed_actions'] == []
    assert reader.data('/topics')['monitoring_operator'] is False and len(commands) == 6


def test_e128_each_receipt_has_exactly_the_eight_keys(m1):
    assert tuple(m1.configure(head=1)[1]['data']) == KEYS
    assert str(uuid.UUID(R)) == R and READER.kind == 'human'


# --- AC7: an enabled activation whose stored configuration cannot be read --------------------

@pytest.mark.parametrize('damage', ['[]', 'null', '"x"', '1' + '0' * 4999, '[' * 5000 + ']' * 5000, '{"bounds":' + '[' * 32 + ']' * 32 + '}'],
                         ids=['list', 'null', 'string', 'digits', 'deep', 'depth_33'])
def test_ac7_an_unreadable_activation_refuses_a_new_activation_and_a_collection_until_its_pause(m1, tmp_path, damage):
    m1.recent.route = fixture_route(tmp_path, [])
    old = m1.receipt('/topics/cushion/collections', {'window_end': '2026-10-28T09:00:00Z'}, head=1)
    activation = activate(m1)['activation_id']
    assert 'collect_offline' in m1.get('/topics/cushion')['allowed_actions']
    set_stored(m1.db, 'monitoring_poll_activations', 'configuration', damage, {'id': activation})
    body = m1.get('/topics/cushion')
    assert (body['data']['polling_state'], body['data']['activation_blockers']) == ('reactivation_required', ['monitoring_state_unreadable'])
    assert body['data']['current']['settings']['query'] == 'cushion' and body['data']['suggested_first_window_end'] == ELEVEN
    assert not {'activate_topic', 'collect_offline'} & set(body['allowed_actions']) and {'configure_topic', 'pause_topic'} <= set(body['allowed_actions'])
    for path, payload in (('activation', {'first_window_end': ELEVEN, 'confirmed': True}), ('collections', {'window_end': '2026-10-28T08:00:00Z'})):
        assert m1.refusal('/topics/cushion/' + path, payload, head=1) == (409, 'monitoring_state_unreadable')
    again = m1.receipt('/topics/cushion/collections', {'window_end': '2026-10-28T09:00:00Z'}, head=1)
    assert (again['status'], again['window_id']) == ('duplicate', old['window_id'])
    m1.receipt('/topics/cushion/pause', {'activation_id': activation})
    assert {'activate_topic', 'collect_offline'} <= set(m1.get('/topics/cushion')['allowed_actions'])
    assert m1.receipt('/topics/cushion/collections', {'window_end': '2026-10-28T08:00:00Z'}, head=1)['status'] == 'collected'
    assert activate(m1)['status'] == 'activated'


def test_ac7_control_another_readable_configuration_keeps_the_installed_answers(m1, tmp_path):
    m1.recent.route = fixture_route(tmp_path, [])
    activation = activate(m1)['activation_id']
    set_stored(m1.db, 'monitoring_poll_activations', 'configuration', '{"route":"older"}', {'id': activation})
    body = m1.get('/topics/cushion')
    assert (body['data']['polling_state'], body['data']['activation_blockers']) == ('reactivation_required', ['monitoring_poll_already_active'])
    assert 'collect_offline' in body['allowed_actions']
    assert m1.refusal('/topics/cushion/activation', {'first_window_end': ELEVEN, 'confirmed': True}, head=1) == (409, 'monitoring_poll_already_active')
    assert m1.receipt('/topics/cushion/collections', {'window_end': '2026-10-28T08:00:00Z'}, head=1)['status'] == 'collected'
