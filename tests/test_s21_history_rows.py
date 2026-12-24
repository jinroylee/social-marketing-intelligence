"""S21 interval rows over the real owners: H1, runs, gaps, joins and the stop time (AC1, AC2)."""

import threading
from datetime import datetime, timedelta

import psycopg
import pytest
from psycopg import sql

from live_x_support import live_reply, posts_in
from s20_support import digest, fill_attempts, fill_windows
from s21_support import (DATA_KEYS, DAY, H1_TABLE, HOUR, POINT_KEYS, ROW_KEYS, History, at, brief, h1, moment_of, only_row, topic)
from smi_monitoring.history import codes
from smi_monitoring.polling.store import INDEXING_DELAY
from smi_review.monitoring_reads import sample_kind
from test_recent_monitoring import OPERATOR, READER, no_external_io as recent_no_external_io
from test_s19_live_windows import WORKER, simulate

no_external_io = recent_no_external_io
UNREADABLE = {'state': 'unreadable', 'code': 'monitoring_value_unreadable'}
MISSED = ('missing', 'due_not_attempted')


@pytest.fixture
def history(stack, tmp_path):
    return History(topic(stack, tmp_path))


def set_activation(history, column, value, *, enabled=(True, False)):
    """Write one stored time. The producer of an activation row is `RecentPolling.activate`; the value is made by the test."""
    statement = sql.SQL('UPDATE monitoring_poll_activations SET {}=%s::timestamptz WHERE enabled=ANY(%s)').format(sql.Identifier(column))
    assert history.sql(statement, value, list(enabled)) >= 1


def short(rows):
    return [(brief(row)[0], brief(row)[1], row['status'], row['reason'], row['interval_count']) for row in rows]


# --- H1 ----------------------------------------------------------------------------------------

def test_e01_e45_the_eight_rows_of_h1(stack, tmp_path):
    history = h1(stack, tmp_path)
    body = history.page()
    data, rows = body['data'], body['data']['intervals']
    assert body['content_state'] == 'governed' and body['checked_at'].startswith(DAY + 'T13:30:00')
    assert set(data) == DATA_KEYS and (data['topic_key'], data['limit'], data['from_time'], data['to_time'], data['next_cursor']) == ('cushion', 12, None, None, None)
    assert [brief(row) for row in rows] == H1_TABLE
    assert (data['loaded_from'], data['loaded_to'], data['latest_window_id'], data['latest_window_end']) == (at('05:00'), at('13:00'), rows[1]['window_id'], at('12:00'))
    assert [row['sample_kind'] for row in rows] == [None, 'live_page_sample', None, None, None, *['live_page_sample'] * 3]
    assert all(set(row) == ROW_KEYS for row in rows) and [set(row['point']) for row in rows if row['window_id']] == [POINT_KEYS] * 4
    assert [row['point'] for row in rows if row['window_id'] is None] == [None] * 4
    activations = history.data('/topics/cushion')['activations']
    second, first = [item['activation_id'] for item in activations]
    assert [row['activation_id'] for row in rows] == [second, second, None, *[first] * 5]
    assert [row['topic_version'] for row in rows] == [1, 1, None, *[1] * 5]
    attempt = only_row(history.data('/topics/cushion')['attempts'], 'window_end', at('09:00'))
    assert [row['interval_key'] for row in rows] == [
        f'missed:{second}:{at("13:00")}', f'window:{rows[1]["window_id"]}', f'gap:{at("10:00")}', f'missed:{first}:{at("10:00")}',
        f'attempt:{attempt["occurrence_id"]}', *(f'window:{row["window_id"]}' for row in rows[5:])]
    assert [(row['collection_saturated'], row['metrics_retrieved_at']) for row in rows if row['window_id']] == [
        (False, at('12:00:40')), (True, at('08:00:40')), (False, at('07:00:40')), (False, at('06:00:40'))]
    assert rows[5]['point']['denominator'] == 10 and len(rows[5]['point']['support_ids']) == 10


def test_e70_a_read_changes_no_row(stack, tmp_path):
    history = h1(stack, tmp_path)
    history.judge(history.rows()[5]['window_id'])
    before = digest(history.db)
    assert history.page()['data'] == history.page()['data']
    assert history.rows(metric='controversy_inputs')[5]['point']['value'] == 10 and digest(history.db) == before


def test_e128_a_gap_starts_at_the_stop_and_ends_at_the_next_activation(stack, tmp_path):
    rows = [brief(row) for row in h1(stack, tmp_path, stop='10:30', restart='11:10').rows()]
    assert rows == [*H1_TABLE[:2], ('10:30', '11:00', *H1_TABLE[2][2:]), *H1_TABLE[3:]]


def test_e171_a_stop_with_no_recorded_time_after_an_attempt(stack, tmp_path):
    history = h1(stack, tmp_path)
    set_activation(history, 'disabled_at', None, enabled=(False,))
    assert [brief(row) for row in history.rows()] == [*H1_TABLE[:2], ('09:00', '11:00', 'not_scheduled', 'stop_time_not_recorded', None, None, None, False), *H1_TABLE[4:]]


# --- Due ends ----------------------------------------------------------------------------------

def test_e29_a_run_of_due_ends_grows_and_keeps_its_key(history):
    activation = history.activate(at('10:00'), 'one')
    keys = set()
    for clock, count, end in (('14:30:00', 5, '14:00'), ('15:00:29', 5, '14:00'), ('15:00:30', 6, '15:00')):
        history.recent.clock.at = moment_of(clock)
        rows = history.rows()
        assert short(rows) == [('09:00', end, *MISSED, count)]
        assert rows[0]['activation_id'] == activation and rows[0]['topic_version'] == 1
        keys.add(rows[0]['interval_key'])
    assert keys == {f'missed:{activation}:{at("10:00")}'}


def test_e30_a_run_has_no_upper_count(stack, tmp_path):
    history = History(topic(stack, tmp_path, settings={'cadence_minutes': 1}))
    history.activate(at('06:00'), 'one')
    history.recent.clock.at = moment_of('06:00') + timedelta(minutes=10_079, seconds=30)
    [row] = history.rows()
    assert (row['status'], row['reason'], row['interval_count'], row['interval_start']) == (*MISSED, 10_080, at('05:00'))


@pytest.mark.parametrize('stop_time, gap', [(True, ('10:30', '14:00', 'not_scheduled', 'no_active_schedule', None)),
                                            (False, ('10:00', '14:00', 'not_scheduled', 'stop_time_not_recorded', None))])
def test_e31_e32_a_stop_between_two_activations(history, stop_time, gap):
    clock = history.recent.clock
    history.activate(at('10:00'), 'one')
    clock.at = moment_of('10:00:40')
    history.run(live_reply(posts_in(at('10:00'), 1)))
    clock.at = moment_of('10:30')
    history.polling.deactivate('cushion', OPERATOR)
    if not stop_time:
        set_activation(history, 'disabled_at', None)
    clock.at = moment_of('14:00')
    history.activate(at('15:00'), 'two')
    clock.at = moment_of('15:00:40')
    history.run(live_reply(posts_in(at('15:00'), 1, first=9)))
    assert short(history.rows()) == [('14:00', '15:00', 'collected', None, 1), gap, ('09:00', '10:00', 'collected', None, 1)]


@pytest.mark.parametrize('form', [{}, {'activation_id': True}])
def test_e33_e170_each_form_of_a_stop_writes_its_time_once(history, form):
    activation = history.activate(at('10:00'), 'one')
    form = {name: activation for name in form}
    history.recent.clock.at = moment_of('09:15')
    first = history.polling.deactivate('cushion', OPERATOR, **form)
    [before] = digest(history.db)['monitoring_poll_activations']
    history.recent.clock.at = moment_of('09:45')
    second = history.polling.deactivate('cushion', OPERATOR, **form)
    assert digest(history.db)['monitoring_poll_activations'] == [before]
    assert first == {'topic_key': 'cushion', 'status': 'deactivated'} and second['status'] == ('duplicate' if form else 'deactivated')
    with history.db.connect() as connection:
        row = connection.execute('SELECT * FROM monitoring_poll_activations').fetchone()
    assert list(row)[-1] == 'disabled_at' and row['disabled_at'] == moment_of('09:15') and ',f,' in before


def test_e34_a_manual_window_cuts_a_run(history):
    history.activate(at('10:00'), 'one')
    window = history.live('12:00', 1)
    history.recent.clock.at = moment_of('14:30')
    rows = history.rows()
    assert short(rows) == [('12:00', '14:00', *MISSED, 2), ('11:00', '12:00', 'collected', None, 1), ('09:00', '11:00', *MISSED, 2)]
    assert rows[1]['interval_key'] == 'window:' + window and rows[1]['activation_id'] is None


def test_e35_a_window_takes_the_place_of_an_attempt_with_the_same_end(history):
    clock = history.recent.clock
    history.activate(at('09:00'), 'one')
    clock.at = moment_of('09:00:40')
    assert history.run((500, b'{}', {}))['status'] == 'uncertain'
    history.polling.deactivate('cushion', OPERATOR)
    window = history.live('09:00', 2)
    [row] = history.rows()
    assert (row['interval_key'], row['status'], row['activation_id'], row['point']['value']) == ('window:' + window, 'collected', None, 2)


def test_e53_a_topic_edit_keeps_the_schedule_of_the_activation(history):
    history.activate(at('10:00'), 'one')
    before = digest(history.db)['monitoring_poll_activations']
    history.recent.configure('cushion', {**HOUR, 'cadence_minutes': 30}, OPERATOR, expected_version=1, request_id='two')
    history.recent.clock.at = moment_of('11:00:31')
    [row] = history.rows()
    assert short([row]) == [('09:00', '11:00', *MISSED, 2)] and row['topic_version'] == 1
    assert digest(history.db)['monitoring_poll_activations'] == before


@pytest.mark.parametrize('value', ['infinity', '-infinity'])
def test_e64_an_activation_with_no_finite_next_end_has_no_run(history, value):
    history.activate(at('10:00'), 'one')
    set_activation(history, 'next_window_end', value)
    history.recent.clock.at = moment_of('14:30')
    assert history.rows() == []


def test_e122_one_clock_value_decides_the_time_and_the_due_ends(history):
    history.activate(at('13:00'), 'one')
    calls = iter(moment_of('13:00:29') + timedelta(seconds=n) for n in range(1000))
    history.recent.clock = lambda: next(calls)
    body = history.page()
    assert body['checked_at'].startswith(DAY + 'T13:00:29') and body['data']['intervals'] == []


def test_e123_a_ten_year_run_sends_no_more_statements(stack, tmp_path, monkeypatch):
    history = History(topic(stack, tmp_path, '11:00', settings={'cadence_minutes': 1, 'window_minutes': 1}))
    history.activate(at('12:00'), 'one')
    sent, execute = [], psycopg.Cursor.execute
    monkeypatch.setattr(psycopg.Cursor, 'execute', lambda cursor, query, *args, **options: sent.append(query) or execute(cursor, query, *args, **options))
    counts = []
    for first, expected in (('2016-10-28T12:00:00Z', 5_258_881), ('2026-10-28T12:00:00Z', 1)):
        set_activation(history, 'next_window_end', first)
        history.recent.clock.at = moment_of('12:00:30')
        sent.clear()
        [row] = history.rows()
        counts.append(len(sent))
        assert row['interval_count'] == expected
    assert counts[0] == counts[1] > 0


def test_e125_the_indexing_delay_of_the_polling_owner_decides_when_an_end_is_due(history):
    assert INDEXING_DELAY.total_seconds() == 30
    history.activate(at('13:00'), 'one')
    for clock, expected in (('13:00:10', []), ('13:00:29.999999', []), ('13:00:30', [('12:00', '13:00', *MISSED, 1)])):
        history.recent.clock.at = moment_of(clock)
        assert short(history.rows()) == expected, clock


def test_e126_ends_after_a_blocking_attempt_are_due(history):
    history.activate(at('09:00'), 'one')
    history.recent.clock.at = moment_of('09:00:40')
    assert history.run((500, b'{}', {}))['status'] == 'uncertain'
    history.recent.clock.at = moment_of('12:00:30')
    assert short(history.rows()) == [('09:00', '12:00', *MISSED, 3), ('08:00', '09:00', 'missing', 'attempt_uncertain', 1)]


def test_e130_a_run_from_the_first_year_has_no_start(history):
    history.activate(at('12:00'), 'one')
    set_activation(history, 'next_window_end', '0001-01-01T00:30:00Z')
    history.recent.clock.at = moment_of('13:30')
    data = history.page()['data']
    [row] = data['intervals']
    assert (row['interval_start'], row['interval_end'], row['interval_count']) == (None, at('12:30'), 17_757_997)
    assert (data['loaded_from'], data['loaded_to']) == (None, at('12:30'))


@pytest.mark.parametrize('stored', ['infinity', '-infinity', DAY + 'T09:00:00Z'])
def test_e135_a_stop_time_that_cannot_be_used_gives_no_due_end(history, stored):
    history.recent.clock.at = moment_of('09:30')
    history.activate(at('10:00'), 'one')
    history.recent.clock.at = moment_of('14:30')
    history.polling.deactivate('cushion', OPERATOR)
    assert short(history.rows()) == [('09:00', '14:00', *MISSED, 5)]
    set_activation(history, 'disabled_at', stored)
    assert history.rows() == []


def test_e136_a_stop_after_the_read_and_a_time_on_an_enabled_activation(history):
    history.activate(at('10:00'), 'one')
    history.recent.clock.at = moment_of('16:00')
    history.polling.deactivate('cushion', OPERATOR)
    history.recent.clock.at = moment_of('14:30')
    assert short(history.rows()) == [('09:00', '14:00', *MISSED, 5)]
    # The producer of the row is `activate`; the test sets an enabled row with a stop time, which no owner writes.
    history.sql('UPDATE monitoring_poll_activations SET enabled=true,disabled_at=%s', moment_of('11:00'))
    assert short(history.rows()) == [('09:00', '14:00', *MISSED, 5)]


def test_no_two_rows_have_one_end_when_a_later_activation_starts_in_the_past(history):
    # Only `activate` without `require_runnable` accepts a first end in the past; no worker runs here.
    clock = history.recent.clock
    history.activate(at('07:00'), 'one')
    clock.at = moment_of('10:00:45')
    history.polling.deactivate('cushion', OPERATOR)
    history.activate(at('12:00'), 'two')
    history.polling.deactivate('cushion', OPERATOR)
    history.activate(at('09:00'), 'three')
    clock.at = moment_of('11:00:45')
    rows = history.rows()
    assert short(rows) == [('08:00', '11:00', *MISSED, 3), ('06:00', '08:00', *MISSED, 2)]
    assert len({row['interval_end'] for row in rows}) == len(rows)


# --- Attempts ----------------------------------------------------------------------------------

@pytest.mark.parametrize('state, reason', [('prepared', 'attempt_waiting'), ('waiting', 'attempt_waiting'), ('dispatched', 'attempt_dispatched'),
                                           ('uncertain', 'attempt_uncertain'), ('discarded', 'attempt_discarded'), ('collected', 'attempt_state_unreadable'),
                                           ('{}', 'attempt_state_unreadable'), ('x', 'attempt_state_unreadable'), ('', 'attempt_state_unreadable')])
def test_e39_e124_each_state_of_an_attempt_with_no_window(history, state, reason):
    history.activate(at('10:00'), 'one')
    # `fill_attempts` copies the identities of the activation that `activate` made; the state is made by the test.
    fill_attempts(history.db, 1, state=state)
    body = history.page()
    row = body['data']['intervals'][-1]
    assert (row['status'], row['reason'], row['interval_count'], row['window_id'], row['point'], row['interval_end']) == ('missing', reason, 1, None, None, '2025-12-31T23:00:00+00:00')
    assert set(row) == ROW_KEYS and reason in codes.HISTORY_REASONS and 'operation_id' not in str(body)


def test_e52_each_attempt_shows_once_over_the_pages(history):
    history.activate(at('10:00'), 'one')
    fill_attempts(history.db, 105)
    keys, cursor = [], None
    while True:
        data = history.page(limit=50, **({'cursor': cursor} if cursor else {}))['data']
        keys += [row['interval_key'] for row in data['intervals'] if row['interval_key'].startswith('attempt:')]
        cursor = data['next_cursor']
        if cursor is None:
            break
    assert len(keys) == len(set(keys)) == 105


def test_e75_a_stop_and_a_run_at_the_same_time_give_one_order(history, monkeypatch):
    history.activate(at('10:00'), 'one')
    history.recent.clock.at = moment_of('10:00:40')
    simulate(monkeypatch, [live_reply(posts_in(at('10:00'), 1))])
    barrier, errors = threading.Barrier(2), []

    def call(operation):
        barrier.wait(10)
        try:
            operation()
        except Exception as error:  # the assertion below shows it
            errors.append(error)
    threads = [threading.Thread(target=call, args=(operation,)) for operation in
               (lambda: history.polling.run_due(WORKER), lambda: history.polling.deactivate('cushion', OPERATOR))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert errors == []
    rows = history.rows()
    with history.db.connect() as connection:
        stored = connection.execute('SELECT enabled,disabled_at FROM monitoring_poll_activations').fetchall()
    assert stored == [{'enabled': False, 'disabled_at': moment_of('10:00:40')}]
    assert [row['interval_end'] for row in rows] == [at('10:00')] and rows[0]['interval_count'] == 1


# --- Joins and gaps ------------------------------------------------------------------------------

def test_e36_overlapping_windows_are_adjacent(stack, tmp_path):
    history = History(topic(stack, tmp_path, settings={'window_minutes': 120}))
    history.live('06:00')
    history.live('07:00', first=5)
    rows = history.rows()
    assert short(rows) == [('05:00', '07:00', 'collected', None, 1), ('04:00', '06:00', 'collected', None, 1)]
    assert [row['joins_previous'] for row in rows] == [True, False]


def test_e37_another_topic_version_does_not_join(history):
    history.live('06:00')
    history.recent.configure('cushion', {**HOUR, 'max_records': 9}, OPERATOR, expected_version=1, request_id='two')
    history.live('07:00', first=5)
    rows = history.rows()
    assert [(row['topic_version'], row['joins_previous'], row['status']) for row in rows] == [(2, False, 'collected'), (1, False, 'collected')]


@pytest.mark.parametrize('enabled', [True, False])
def test_e127_a_window_shorter_than_its_cadence_gives_no_gap(stack, tmp_path, enabled):
    history = History(topic(stack, tmp_path, settings={'window_minutes': 30}))
    if enabled:
        history.activate(at('06:00'), 'one')
        for end, first in (('06:00', 1), ('07:00', 5)):
            history.recent.clock.at = moment_of(end + ':40')
            assert history.run(live_reply(posts_in(at(end), 1, first=first)))['status'] == 'collected'
    else:
        history.live('06:00')
        history.live('07:00', first=5)
    rows = history.rows()
    assert short(rows) == [('06:30', '07:00', 'collected', None, 1), ('05:30', '06:00', 'collected', None, 1)]
    assert [row['joins_previous'] for row in rows] == [True, False]


def test_a_window_shorter_than_its_cadence_leaves_a_gap_to_a_window_two_cadences_away(stack, tmp_path):
    history = History(topic(stack, tmp_path, settings={'window_minutes': 30}))
    history.live('06:00')
    history.live('08:00', first=5)
    assert short(history.rows())[1] == ('06:00', '07:30', 'not_scheduled', 'no_active_schedule', None)


def test_e150_a_synthetic_window_and_another_route_do_not_join(history, tmp_path):
    history.offline(tmp_path, '09:00', 1, 1)
    history.live('10:00', first=5)
    rows = history.rows()
    assert [(row['sample_kind'], row['joins_previous'], row['interval_end']) for row in rows] == [
        ('live_page_sample', False, at('10:00')), ('synthetic_sample', False, at('09:00'))]
    # The producers are `poll` and `save_live_window`; the test makes the flags equal and keeps the two routes.
    assert history.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','false')") == 2
    rows = history.rows()
    assert [(row['sample_kind'], row['joins_previous']) for row in rows] == [('live_page_sample', False)] * 2 and len(rows) == 2
    assert history.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{route}','\"x-recent-search\"')") == 2
    assert [row['joins_previous'] for row in history.rows()] == [True, False]


@pytest.mark.parametrize('stored, expected', [('true', 'synthetic_sample'), ('false', 'live_page_sample'), ('"x"', UNREADABLE), ('null', UNREADABLE), ('1', UNREADABLE)])
def test_e151_the_sample_kind_follows_the_stored_flag(stack, tmp_path, stored, expected):
    history = h1(stack, tmp_path)
    history.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}',%s::jsonb)", stored)
    rows = history.rows()
    assert [row['sample_kind'] for row in rows] == [None, expected, None, None, None, *[expected] * 3]
    with history.db.connect() as connection:
        acquisition = connection.execute('SELECT acquisition FROM monitoring_windows LIMIT 1').fetchone()['acquisition']
    assert sample_kind(acquisition) == expected and {'synthetic_sample', 'live_page_sample'} == codes.SAMPLE_KINDS


# --- Ranges, order and stored shape ----------------------------------------------------------------

def test_e40_a_topic_with_no_row(history):
    data = history.page()['data']
    assert set(data) == DATA_KEYS and data['intervals'] == []
    assert [data[name] for name in ('loaded_from', 'loaded_to', 'latest_window_id', 'latest_window_end', 'next_cursor')] == [None] * 5


def test_e42_the_latest_window_has_the_greatest_end_and_not_the_last_import(history):
    newest = history.live('08:00', 1)
    history.recent.clock.advance(seconds=5)
    history.live('06:00', first=5)
    data = history.page()['data']
    assert (data['latest_window_id'], data['latest_window_end']) == (newest, at('08:00'))
    assert history.data('/topics/cushion')['last_collection']['window_id'] != newest


def test_e43_e44_a_range_keeps_whole_rows(stack, tmp_path):
    history = h1(stack, tmp_path)
    full = history.page()['data']
    data = history.page(from_=at('07:30'), to=at('09:30'))['data']
    assert data['intervals'] == full['intervals'][3:6] and len(data['intervals']) == 3
    assert (data['latest_window_id'], data['from_time'], data['to_time'], data['loaded_from'], data['loaded_to']) == (
        full['latest_window_id'], at('07:30'), at('09:30'), at('07:00'), at('10:00'))
    for start, end in (('05:00', '06:00'), ('06:00', '11:00'), ('12:59', '13:01'), ('10:59', '11:01')):
        rows = history.rows(from_=at(start), to=at(end))
        assert rows and all(row in full['intervals'] for row in rows)
    assert history.rows(from_=at('13:00')) == [] == history.rows(to=at('05:00'))


def test_e51_each_of_130_windows_shows_once(history):
    history.live('06:00')
    fill_windows(history.db, 130)
    sizes, ids, cursor = [], [], None
    while True:
        data = history.page(limit=50, to='2025-12-31T23:00:00Z', **({'cursor': cursor} if cursor else {}))['data']
        found = [row['window_id'] for row in data['intervals'] if row['window_id']]
        sizes.append(len(found))
        ids += found
        cursor = data['next_cursor']
        if cursor is None:
            break
    assert sizes == [50, 50, 30] and len(ids) == len(set(ids)) == 130


@pytest.mark.parametrize('value', ['infinity', '-infinity'])
def test_e134_a_window_end_that_is_not_finite_has_no_row(stack, tmp_path, value):
    history = h1(stack, tmp_path)
    rows = history.rows()
    history.sql('UPDATE monitoring_windows SET window_end=%s::timestamptz WHERE id=%s', value, rows[1]['window_id'])
    data = history.page()['data']
    assert rows[1]['window_id'] not in {row['window_id'] for row in data['intervals']} and len(data['intervals']) > 0
    assert data['latest_window_id'] == rows[5]['window_id']


def test_e131_a_window_start_that_is_not_finite(stack, tmp_path):
    history = h1(stack, tmp_path)
    rows = history.rows()
    history.sql("UPDATE monitoring_windows SET window_start='-infinity' WHERE id=%s", rows[7]['window_id'])
    data = history.page()['data']
    assert data['intervals'][7]['interval_start'] is None and data['intervals'][7]['window_id'] == rows[7]['window_id']
    assert data['intervals'][:7] == rows[:7] and data['loaded_from'] == at('06:00')


def test_e71_a_second_migration_adds_one_nullable_column(history):
    history.activate(at('10:00'), 'one')
    history.polling.deactivate('cushion', OPERATOR)
    history.activate(at('11:00'), 'two')
    with history.db.connect() as connection:
        # The table of the S20 final head has no column `disabled_at`.
        connection.execute('ALTER TABLE monitoring_poll_activations DROP COLUMN disabled_at')
    before = digest(history.db)['monitoring_poll_activations']
    history.polling.migrate()
    history.polling.migrate()
    with history.db.connect() as connection:
        column = connection.execute("SELECT column_name,is_nullable,data_type FROM information_schema.columns WHERE table_schema=current_schema() "
                                    "AND table_name='monitoring_poll_activations' ORDER BY ordinal_position DESC LIMIT 1").fetchone()
        stored = connection.execute('SELECT disabled_at FROM monitoring_poll_activations').fetchall()
    assert column == {'column_name': 'disabled_at', 'is_nullable': 'YES', 'data_type': 'timestamp with time zone'}
    assert [row['disabled_at'] for row in stored] == [None, None]
    assert digest(history.db)['monitoring_poll_activations'] == [text[:-1] + ',)' for text in before]


def test_e69_e137_the_polling_read_keeps_its_keys(history):
    history.activate(at('10:00'), 'one')
    history.polling.deactivate('cushion', OPERATOR)
    fill_attempts(history.db, 1)
    found = history.polling.read('cushion', READER)
    assert len(found['activations']) == len(found['occurrences']) == 1
    assert set(found['activations'][0]) == {'id', 'workspace_id', 'topic_key', 'topic_revision_id', 'topic_version', 'configuration', 'request_id', 'next_window_end',
                                            'activated_by', 'activated_at', 'enabled', 'checked_at'}
    data = history.data('/topics/cushion')
    assert set(data['activations'][0]) == {'activation_id', 'topic_version', 'request_id', 'next_window_end', 'activated_by', 'activated_at', 'enabled', 'checked_at'}
    assert 'blocking_attempt' in data and isinstance(datetime.fromisoformat(found['activations'][0]['activated_at']), datetime)
