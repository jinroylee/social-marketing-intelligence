"""S20 polling owner: state, blockers and the runnable activation use one set of rules; installed callers keep their results."""

import threading
import uuid


import pytest

from smi_ingestion.evidence import EvidenceError
from smi_monitoring.polling.store import ActivationNotFound, IntervalAttempted
from smi_monitoring.recent.rules import StateUnreadable, TopicVersionConflict
from live_x_support import live_reply, posts_in, save_live_window
from s20_support import M1, copy_rows, digest, fill_attempts, fill_observations, fill_windows, live_topic, next_end, set_stored
from test_recent_monitoring import OPERATOR, POLICY, READER, SETTINGS, fixture_route, no_external_io as recent_no_external_io
from test_s19_live_windows import WORKER, polling, simulate

no_external_io = recent_no_external_io
ELEVEN, TWELVE = '2026-10-28T11:00:00+00:00', '2026-10-28T12:00:00+00:00'


@pytest.fixture
def poller(stack, tmp_path):
    return polling(live_topic(stack, tmp_path))


def view(poller, key='cushion'):
    with poller.recent.moment(READER) as moment:
        return poller.topic_view(moment, moment.topic(key))


def state(poller):
    with poller.recent.moment(READER) as moment:
        result = poller.topic_state(moment, moment.topic('cushion'))
    shown = view(poller)
    assert (shown['polling_state'], shown['stalled_reason']) == (result['polling_state'], result['stalled_reason'])
    return result['polling_state'], result['stalled_reason']


def activate(poller, end=ELEVEN, *, version=1, request_id='m1:activation:one', runnable=True):
    return poller.activate('cushion', OPERATOR, expected_topic_version=version, first_window_end=end, request_id=request_id, require_runnable=runnable)


def refused(call):
    """Return the reason of a refused command and prove that it wrote no row."""
    with pytest.raises((EvidenceError, StateUnreadable, IntervalAttempted, ActivationNotFound)) as raised:
        call()
    return {StateUnreadable: 'monitoring_state_unreadable', IntervalAttempted: 'monitoring_poll_interval_attempted',
            ActivationNotFound: 'monitoring_poll_activation_not_found'}.get(type(raised.value)) or str(raised.value)


def agree(poller, blockers, *, version=1):
    """Assert the blocker list, and that the runnable activation of the same boundary gives its first code or succeeds (E59)."""
    shown = view(poller)
    assert shown['activation_blockers'] == blockers
    before = digest(poller.db)
    if blockers:
        assert refused(lambda: activate(poller, shown['suggested_first_window_end'], version=version, request_id=str(uuid.uuid4()))) == blockers[0]
        assert digest(poller.db) == before
    else:
        assert activate(poller, shown['suggested_first_window_end'], version=version, request_id=str(uuid.uuid4()))['status'] == 'activated'


# --- The polling state -----------------------------------------------------------------------

def test_the_state_follows_activation_pause_revision_and_attempts(poller, monkeypatch):
    assert state(poller) == ('not_activated', None)
    first = activate(poller)['activation_id']
    assert state(poller) == ('active', None)
    poller.recent.configure('cushion', {**SETTINGS, 'max_records': 9}, OPERATOR, expected_version=1, request_id='two')
    assert state(poller) == ('reactivation_required', None)
    assert poller.deactivate('cushion', OPERATOR, activation_id=first)['status'] == 'deactivated'
    assert state(poller) == ('paused', None)
    activate(poller, version=2, request_id='second')
    poller.recent.clock.advance(hours=2)
    simulate(monkeypatch, [(500, b'{}', {})])
    assert poller.run_due(WORKER)['status'] == 'uncertain'
    assert state(poller) == ('interval_blocked', None)


def blocked_behind_a_hundred(poller, monkeypatch):
    """Give an uncertain attempt at the next end of the enabled activation, and 104 later attempts."""
    activate(poller)
    poller.recent.clock.advance(hours=2)
    simulate(monkeypatch, [(500, b'{}', {})])
    poller.run_due(WORKER)
    [blocking] = view(poller)['attempts']
    with poller.db.connect() as connection:
        # The producer of the copied attempt is `run_due`; the 104 later attempts are made by the test.
        connection.execute("INSERT INTO monitoring_poll_occurrences(id,activation_id,workspace_id,topic_key,window_end,topic_revision_id,state,acquisition,"
                           "initiated_by,actor_kind,recorded_at) SELECT gen_random_uuid(),activation_id,workspace_id,topic_key,window_end+make_interval(hours=>n),"
                           "topic_revision_id,'uncertain','{}',initiated_by,actor_kind,recorded_at FROM monitoring_poll_occurrences, generate_series(1,104) n")
    return blocking


def test_e20_the_state_reads_the_attempt_of_the_next_end_and_not_only_the_newest_hundred(poller, monkeypatch):
    blocked_behind_a_hundred(poller, monkeypatch)
    shown = view(poller)
    assert len(shown['attempts']) == 100 and shown['attempt_count'] == 105
    assert ELEVEN not in [row['window_end'] for row in shown['attempts']]
    assert shown['polling_state'] == 'interval_blocked'
    # The next boundary has no attempt: 105 boundaries from 11:00 are used.
    assert shown['suggested_first_window_end'] == '2026-11-01T20:00:00+00:00'


def test_e20_mr2_carries_the_blocking_attempt_beyond_the_newest_hundred(poller, monkeypatch):
    blocking = blocked_behind_a_hundred(poller, monkeypatch)
    assert (blocking['window_end'], blocking['state']) == (ELEVEN, 'uncertain') and blocking['operation_id']
    shown = view(poller)
    assert len(shown['attempts']) == 100
    assert blocking['occurrence_id'] not in [row['occurrence_id'] for row in shown['attempts']]
    assert shown['blocking_attempt'] == blocking
    m1 = M1(poller.recent)
    data = m1.data('/topics/cushion')
    assert data['polling_state'] == 'interval_blocked' and data['blocking_attempt'] == blocking


def test_e20_the_blocking_attempt_can_belong_to_an_earlier_activation(poller, monkeypatch):
    assert view(poller)['blocking_attempt'] is None
    first = activate(poller)['activation_id']
    assert view(poller)['blocking_attempt'] is None
    poller.recent.clock.advance(hours=2)
    simulate(monkeypatch, [(500, b'{}', {})])
    poller.run_due(WORKER)
    poller.deactivate('cushion', OPERATOR, activation_id=first)
    shown = view(poller)
    assert (shown['polling_state'], shown['blocking_attempt']) == ('paused', None)
    # The CLI form of the activation permits an end that has an attempt of the first activation.
    second = activate(poller, request_id='second', runnable=False)['activation_id']
    shown = view(poller)
    assert shown['polling_state'] == 'interval_blocked' and first != second
    assert (shown['blocking_attempt']['activation_id'], shown['blocking_attempt']['window_end']) == (first, ELEVEN)


def test_e118_an_end_older_than_seven_days_stalls_the_activation(poller):
    activate(poller)
    poller.recent.clock.advance(days=8)
    before = digest(poller.db)['monitoring_poll_occurrences']
    assert poller.run_due(WORKER) == {'status': 'waiting', 'reason': 'invalid_recent_x_window', 'topic_key': 'cushion'}
    assert digest(poller.db)['monitoring_poll_occurrences'] == before == []
    assert state(poller) == ('stalled', 'invalid_recent_x_window')


# --- The runnable activation and its blockers ------------------------------------------------

@pytest.mark.parametrize('minutes, blockers', [(10_080, ['live_x_recent_time_limit']), (10_079, [])])
def test_e119_the_longest_window_that_the_live_route_can_read(stack, tmp_path, minutes, blockers):
    agree(polling(live_topic(stack, tmp_path, window_minutes=minutes)), blockers, version=2)


def test_e120_the_default_activation_keeps_its_result_and_the_read_shows_the_stall(stack, tmp_path):
    poller = polling(live_topic(stack, tmp_path, window_minutes=10_080))
    assert activate(poller, version=2, runnable=False)['status'] == 'activated'
    assert state(poller) == ('stalled', 'live_x_recent_time_limit')
    poller.recent.clock.advance(minutes=60)
    assert poller.run_due(WORKER)['reason'] == 'live_x_recent_time_limit'
    assert state(poller) == ('stalled', 'live_x_recent_time_limit')


def test_e116_the_window_limit_blocks_the_activation(poller):
    save_live_window(poller.recent, OPERATOR, '2026-10-28T09:00:00Z')
    fill_windows(poller.db, 998)
    agree(poller, [])
    poller.deactivate('cushion', OPERATOR)
    save_live_window(poller.recent, OPERATOR, '2026-10-28T10:00:00Z')
    agree(poller, ['recent_x_window_limit'])


def test_e117_every_blocker_that_applies_is_listed_in_the_command_order(stack, tmp_path):
    poller = polling(live_topic(stack, tmp_path))
    activate(poller)
    poller.recent.configure('cushion', {**SETTINGS, 'query': '!!'}, OPERATOR, expected_version=1, request_id='query')
    poller.recent.set_policy({**POLICY, 'can_process': False}, OPERATOR, expected_version=1)
    agree(poller, ['recent_x_collection_not_permitted', 'live_x_literal_query_required', 'monitoring_poll_already_active'], version=2)


def test_e59_a_long_query_reaches_the_request_byte_limit_and_an_unusual_valid_query_does_not(stack, tmp_path):
    poller = polling(live_topic(stack, tmp_path, query='가' * 200))
    agree(poller, [], version=2)                       # 1,800 encoded bytes and the fixed part
    poller.deactivate('cushion', OPERATOR)
    poller.recent.configure('cushion', {**SETTINGS, 'query': '𠀀' * 200}, OPERATOR, expected_version=2, request_id='long')
    agree(poller, ['live_x_request_byte_limit'], version=3)
    poller.recent.configure('cushion', {**SETTINGS, 'query': '_' * 200}, OPERATOR, expected_version=3, request_id='unusual')
    agree(poller, [], version=4)


def test_e121_the_attempt_limit_stalls_an_activation_and_blocks_the_next(poller):
    activation = activate(poller)['activation_id']
    fill_attempts(poller.db, 999)
    assert state(poller) == ('active', None)
    copy_rows(poller.db, 'monitoring_poll_occurrences', 1, "jsonb_build_object('id',gen_random_uuid(),'window_end',timestamptz '2020-01-01T00:00:00Z')")
    assert state(poller) == ('stalled', 'monitoring_poll_occurrence_limit')
    poller.deactivate('cushion', OPERATOR, activation_id=activation)
    agree(poller, ['monitoring_poll_occurrence_limit'])


@pytest.mark.parametrize('stored, blockers', [(19_990, []), (19_991, ['recent_x_observation_limit'])])
def test_e122_the_observation_limit_counts_at_most_ten_new_records(stack, tmp_path, stored, blockers):
    poller = polling(live_topic(stack, tmp_path, max_records=50))
    save_live_window(poller.recent, OPERATOR, '2026-10-28T09:00:00Z', posts_in('2026-10-28T09:00:00Z', 1))
    fill_observations(poller.db, stored - 1)
    activate(poller, version=2, runnable=False)
    assert state(poller) == (('stalled', blockers[0]) if blockers else ('active', None))
    poller.deactivate('cushion', OPERATOR)
    agree(poller, blockers, version=2)


def test_e123_a_window_of_the_offline_collection_lifts_the_window_limit_for_its_own_end(stack, tmp_path, monkeypatch):
    poller = polling(live_topic(stack, tmp_path))
    save_live_window(poller.recent, OPERATOR, '2026-10-28T09:00:00Z')
    activate(poller)
    fill_windows(poller.db, 998)
    poller.recent.clock.advance(hours=1)
    assert state(poller) == ('active', None)
    poller.recent.poll('cushion', ELEVEN, OPERATOR)
    assert state(poller) == ('active', None)           # 1,000 windows, one of them at the next end
    sent = simulate(monkeypatch, [])
    assert poller.run_due(WORKER)['status'] == 'duplicate' and sent == []
    assert state(poller) == ('stalled', 'recent_x_window_limit')


def test_ac4_the_activation_limit_is_the_last_blocker(poller):
    activation = activate(poller)['activation_id']
    copy_rows(poller.db, 'monitoring_poll_activations', 99, "jsonb_build_object('id',gen_random_uuid(),'request_id','bulk-'||n,'enabled',false)")
    agree(poller, ['monitoring_poll_already_active', 'monitoring_poll_activation_limit'])
    poller.deactivate('cushion', OPERATOR, activation_id=activation)
    agree(poller, ['monitoring_poll_activation_limit'])
    shown = view(poller)
    assert len(shown['activations']) == shown['activation_count'] == 100


@pytest.mark.parametrize('end, expected', [('2026-10-22T10:00:00Z', 'activated'), ('2026-10-20T10:00:00Z', 'invalid_recent_x_window')])
def test_e159_an_old_first_end_inside_seven_days_can_run(stack, tmp_path, end, expected):
    poller = polling(live_topic(stack, tmp_path, window_minutes=60))
    if expected == 'activated':
        assert activate(poller, end, version=2)['status'] == expected
    else:
        before = digest(poller.db)
        assert refused(lambda: activate(poller, end, version=2)) == expected and digest(poller.db) == before


@pytest.mark.parametrize('reply', ['collected', 'uncertain'])
def test_e100_an_attempted_interval_does_not_start_again(poller, monkeypatch, reply):
    first = activate(poller)['activation_id']
    poller.recent.clock.advance(hours=1)
    simulate(monkeypatch, [live_reply(posts_in(ELEVEN, 2)) if reply == 'collected' else (500, b'{}', {})])
    assert poller.run_due(WORKER)['status'] == reply
    poller.deactivate('cushion', OPERATOR, activation_id=first)
    before = digest(poller.db)
    assert refused(lambda: activate(poller, request_id='again')) == 'monitoring_poll_interval_attempted'
    assert digest(poller.db) == before
    assert view(poller)['suggested_first_window_end'] == TWELVE
    # Without `require_runnable` the installed result stays.
    assert activate(poller, request_id='cli', runnable=False)['status'] == 'activated'


def test_ac4_a_replay_returns_the_saved_activation_before_every_other_check(poller):
    first = activate(poller)
    poller.deactivate('cushion', OPERATOR, activation_id=first['activation_id'])
    poller.recent.configure('cushion', {**SETTINGS, 'max_records': 9}, OPERATOR, expected_version=1, request_id='two')
    poller.recent.set_policy({**POLICY, 'revoked': True}, OPERATOR, expected_version=1)
    poller.recent.clock.advance(days=8)
    before = digest(poller.db)
    assert activate(poller) == {'activation_id': first['activation_id'], 'status': 'duplicate'}
    assert refused(lambda: activate(poller, TWELVE)) == 'monitoring_poll_activation_conflict'
    assert digest(poller.db) == before


def test_ac4_a_version_conflict_carries_both_heads(poller):
    poller.recent.configure('cushion', {**SETTINGS, 'max_records': 9}, OPERATOR, expected_version=1, request_id='two')
    with pytest.raises(TopicVersionConflict) as raised:
        activate(poller)
    assert (raised.value.expected, raised.value.current, str(raised.value)) == (1, 2, 'monitoring_topic_version_conflict')


def test_e80_two_activations_at_one_time_leave_one_enabled_row(poller):
    barrier, results = threading.Barrier(2), []

    def run(name):
        barrier.wait(10)
        try:
            results.append(activate(poller, request_id=name)['status'])
        except EvidenceError as error:
            results.append(str(error))

    threads = [threading.Thread(target=run, args=(name,)) for name in ('a', 'b')]
    [thread.start() for thread in threads]
    [thread.join(30) for thread in threads]
    assert sorted(results) == ['activated', 'monitoring_poll_already_active']
    activations = view(poller)['activations']
    assert len(activations) == 1 and activations[0]['enabled'] is True


# --- The pause by activation -----------------------------------------------------------------

def test_e76_a_late_pause_of_an_old_activation_leaves_the_new_one_enabled(poller):
    first = activate(poller)['activation_id']
    assert poller.deactivate('cushion', OPERATOR, activation_id=first) == {'topic_key': 'cushion', 'status': 'deactivated'}
    second = activate(poller, request_id='second')['activation_id']
    before = digest(poller.db)
    assert poller.deactivate('cushion', OPERATOR, activation_id=first) == {'topic_key': 'cushion', 'status': 'duplicate'}
    assert digest(poller.db) == before
    activations = view(poller)['activations']
    assert len(activations) == 2 and {row['activation_id']: row['enabled'] for row in activations} == {first: False, second: True}


def test_ac4_a_pause_for_an_activation_of_another_topic_is_not_found(poller):
    first = activate(poller)['activation_id']
    before = digest(poller.db)
    assert refused(lambda: poller.deactivate('serum', OPERATOR, activation_id=first)) == 'monitoring_poll_activation_not_found'
    assert refused(lambda: poller.deactivate('cushion', OPERATOR, activation_id='11111111-1111-4111-8111-111111111111')) == 'monitoring_poll_activation_not_found'
    assert digest(poller.db) == before


@pytest.mark.parametrize('damaged', [('monitoring_topic_revisions',), ('monitoring_source_policies',), ('monitoring_topic_revisions', 'monitoring_source_policies')])
def test_e129_a_pause_works_when_the_settings_and_the_policy_are_damaged(poller, damaged):
    first = activate(poller)['activation_id']
    for table in damaged:
        set_stored(poller.db, table, 'document', '["damaged"]', {'topic_id': topic_id(poller)} if table == 'monitoring_topic_revisions' else {'context_id': 'offline-x'})
    before = digest(poller.db, without=('monitoring_poll_activations',))
    assert poller.deactivate('cushion', OPERATOR, activation_id=first)['status'] == 'deactivated'
    assert digest(poller.db, without=('monitoring_poll_activations',)) == before
    with poller.db.connect() as connection:
        assert [row['enabled'] for row in connection.execute('SELECT enabled FROM monitoring_poll_activations').fetchall()] == [False]


def topic_id(poller):
    with poller.db.connect() as connection:
        return connection.execute('SELECT id FROM monitoring_topics').fetchone()['id']


# --- AC7: damaged activation rows ------------------------------------------------------------

@pytest.mark.parametrize('table, column, damage', [
    ('monitoring_topic_revisions', 'document', '[]'), ('monitoring_topic_revisions', 'document', '[' * 5000 + ']' * 5000),
    ('monitoring_poll_activations', 'configuration', '[]'), ('monitoring_poll_activations', 'configuration', '1' + '0' * 4999)],
    ids=['settings_list', 'settings_deep', 'configuration_list', 'configuration_digits'])
def test_e38_a_damaged_document_stops_the_worker_without_a_request(poller, monkeypatch, table, column, damage):
    activation = activate(poller)['activation_id']
    poller.recent.clock.advance(hours=1)
    where = {'id': activation} if column == 'configuration' else {'topic_id': topic_id(poller)}
    set_stored(poller.db, table, column, damage, where)
    before = digest(poller.db, without=('monitoring_poll_activations',))
    sent = simulate(monkeypatch, [])
    assert poller.run_due(WORKER) == {'status': 'waiting', 'reason': 'monitoring_poll_reactivation_required', 'topic_key': 'cushion'}
    assert sent == [] and digest(poller.db, without=('monitoring_poll_activations',)) == before
    assert state(poller) == ('reactivation_required', None)
    if column == 'document':
        assert view(poller)['activation_blockers'] is None and view(poller)['suggested_first_window_end'] is None
        assert refused(lambda: activate(poller, TWELVE, request_id='other')) == 'monitoring_state_unreadable'


def test_e44_a_next_end_that_python_cannot_hold_needs_a_new_activation(poller, monkeypatch):
    activation = activate(poller)['activation_id']
    with poller.db.connect() as connection:
        # The producer of the activation is `RecentPolling.activate`; the damaged end is made by the test.
        connection.execute("UPDATE monitoring_poll_activations SET next_window_end='-infinity' WHERE id=%s", (activation,))
    sent = simulate(monkeypatch, [])
    assert poller.run_due(WORKER)['reason'] == 'monitoring_poll_reactivation_required' and sent == []
    assert state(poller) == ('reactivation_required', None)


# --- The window lineage ----------------------------------------------------------------------

def test_e23_the_baseline_is_the_window_of_the_same_activation_one_cadence_earlier(stack, tmp_path, monkeypatch):
    recent = live_topic(stack, tmp_path)
    recent.route = fixture_route(tmp_path)
    poller = polling(recent)
    first = activate(poller)['activation_id']
    collected = []
    for end in (ELEVEN, TWELVE):
        recent.clock.advance(hours=1)
        simulate(monkeypatch, [live_reply(posts_in(end, 1, first=len(collected) * 10 + 1))])
        collected.append(poller.run_due(WORKER)['window_id'])
    poller.deactivate('cushion', OPERATOR, activation_id=first)
    second = activate(poller, next_end(recent), request_id='resume')['activation_id']
    recent.clock.advance(hours=1)
    simulate(monkeypatch, [live_reply(posts_in('2026-10-28T13:00:00Z', 1, first=31))])
    collected.append(poller.run_due(WORKER)['window_id'])
    recent.clock.advance(hours=1)
    offline = recent.poll('cushion', '2026-10-28T14:00:00Z', OPERATOR)['window_id']
    with recent.moment(READER) as moment:
        topic = moment.topic('cushion')
        windows = moment.windows(topic, before=None, limit=25)
        lineage = poller.window_lineage(moment, topic, windows)
    assert len(windows) == 4 and [str(row['id']) for row in windows] == [offline, *reversed(collected)]
    assert lineage == [
        {'activation_id': None, 'baseline_state': 'not_periodic', 'baseline_window_id': None},
        {'activation_id': second, 'baseline_state': 'unavailable', 'baseline_window_id': None},
        {'activation_id': first, 'baseline_state': 'available', 'baseline_window_id': collected[0]},
        {'activation_id': first, 'baseline_state': 'unavailable', 'baseline_window_id': None}]


def test_e156_activations_with_one_equal_time_are_in_id_order(poller):
    ids = []
    for name in ('a', 'b', 'c'):
        ids.append(activate(poller, request_id=name)['activation_id'])
        poller.deactivate('cushion', OPERATOR, activation_id=ids[-1])
    activations = view(poller)['activations']
    assert len(activations) == 3 and [row['activation_id'] for row in activations] == sorted(ids)
