"""S21 MR10 requests, paging, the metric `posts`, lifecycle and concurrency over the real owners (AC1, AC3-AC5, AC9)."""

import json
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from live_x_support import posts_in, x_post
from s20_support import digest, set_stored
from s21_support import DAY, HOUR, History, at, brief, h1, moment_of, only_row, stub_point, topic
from smi_monitoring.history import codes
from smi_monitoring.history.store import DEFAULT_LIMIT, MAX_LIMIT
from smi_monitoring.recent import live_page_sample
from smi_review.api.contracts import ApiFault
from smi_review.history_reads import HistoryReads
from smi_review.monitoring_reads import M1_REASONS
from test_recent_monitoring import OPERATOR, POLICY, READER, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
BAD_CURSOR = (400, 'invalid_monitoring_cursor')
BAD_REQUEST = (400, None)
NOT_FOUND = (404, 'monitoring_topic_not_found')


@pytest.fixture
def history(stack, tmp_path):
    return History(topic(stack, tmp_path))


@pytest.fixture
def filled(stack, tmp_path):
    return h1(stack, tmp_path)


def refused(history, **query):
    return history.error(history.path(**query))


def cursor_at(history, position, *, metric='posts', key='cushion'):
    """Return a cursor of the owner for a chosen position text, with the digest that belongs to it."""
    owner = history.history
    with history.recent.moment(READER) as moment:
        found = moment.topic(key)
        return owner.cursor(moment, found, owner.scope(found, metric, None, None), position)


def micros(clock):
    return str(int(moment_of(clock).timestamp()) * 1_000_000)


# --- Request rules -------------------------------------------------------------------------------

def test_e45_e46_the_limit(filled, monkeypatch):
    assert (DEFAULT_LIMIT, MAX_LIMIT) == (12, 50)
    assert len(filled.rows(limit=1)) == 1 and len(filled.rows(limit=50)) == 8
    monkeypatch.setattr(filled.recent, 'moment', None)
    for value in ('0', '51', '+5', '05', '', '٣', '1' * 5000):
        assert refused(filled, limit=value) == BAD_REQUEST, value


def test_e47_each_bad_time_is_refused_before_the_owner(filled, monkeypatch):
    monkeypatch.setattr(filled.recent, 'moment', None)
    late = {'from_': at('07:00'), 'to': at('07:00')}, {'from_': at('08:00'), 'to': at('07:00')}
    values = ('2026-10-28T07:00:00', '2026-10-28T07:00:00.' + '1' * 5000 + 'Z', '9999-12-31T23:59:59-05:00', '0001-01-01T00:00:00+05:00', '', 'x', '1')
    for query in (*late, *({'from_': value} for value in values), *({'to': value} for value in values)):
        assert refused(filled, **query) == BAD_REQUEST, str(query)[:80]


def test_e47_a_time_with_300000_digits_is_refused_by_the_router_and_by_the_parser(filled, monkeypatch):
    monkeypatch.setattr(filled.recent, 'moment', None)
    value = '2026-10-28T07:00:00.' + '1' * 300_000 + 'Z'
    # The router refuses each target over 8,192 bytes before it finds a route, thus with no key `reason` (S26 G25).
    status, envelope = filled._send('GET', filled.path(from_=value))
    assert (status, envelope['error']['code']) == (400, 'invalid_request') and 'reason' not in envelope['error']
    with pytest.raises(ApiFault) as fault:
        HistoryReads(filled.history, lambda: READER).query({'from': [value]}, {'topic_key': 'cushion'})
    assert (fault.value.status, fault.value.code, fault.value.detail) == (400, 'invalid_request', {'reason': None})


def test_e48_a_time_with_an_offset_is_normalized(filled):
    data = filled.page(from_='2026-10-28T09:00:00+09:00')['data']
    assert data['from_time'] == '2026-10-28T00:00:00+00:00' and data['to_time'] is None and len(data['intervals']) == 8


def test_e60_bad_and_repeated_keys(filled, monkeypatch):
    monkeypatch.setattr(filled.recent, 'moment', None)
    path = filled.path()
    for query in ('?metric=posts&metric=posts', '?metric_key=posts', '?metric=', '?metric=unknown', '?metric=__proto__', '?limit=3&limit=3', '?from=&to='):
        assert filled.error(path + query) == BAD_REQUEST, query


def test_e61_unknown_topics(filled):
    for key in ('A', 'a' * 81, 'unknown'):
        assert filled.error(filled.path(key)) == NOT_FOUND, key


def test_e145_only_the_first_failure_is_returned(filled, monkeypatch):
    form = f'{micros("11:00")}.{micros("13:30")}.' + 'a' * 64
    path = filled.path
    assert filled.error(path('BAD', limit=0)) == NOT_FOUND
    assert filled.error(path('unknown', cursor='bad')) == BAD_CURSOR
    assert filled.error(path('unknown', cursor=form)) == NOT_FOUND
    monkeypatch.setattr(filled.recent, 'moment', None)
    for query in ({'limit': 0, 'cursor': 'bad'}, {'metric': 'zzz', 'cursor': 'bad'}, {'from_': at('09:00'), 'to': at('08:00'), 'metric': 'zzz'}):
        assert filled.error(path(**query)) == BAD_REQUEST, query


def test_e119_a_failed_database_is_unavailable(filled, monkeypatch):
    monkeypatch.setattr(filled.db, 'dsn', 'host=127.0.0.1 port=1 user=nobody dbname=absent connect_timeout=1')
    status, body = filled._send('GET', filled.path())
    assert (status, body['error']['code'], body['error']['reason']) == (503, 'unavailable', None)
    assert not any(part in json.dumps(body) for part in ('127.0.0.1', 'nobody', 'absent', 'psycopg'))


def test_mr10_adds_no_reason_code():
    assert len(M1_REASONS) == 54 and codes.INVALID_MONITORING_CURSOR in M1_REASONS


# --- The envelope ----------------------------------------------------------------------------------

def test_e50_the_display_time_ends_at_the_first_retention_end(stack, tmp_path):
    history = h1(stack, tmp_path)
    history.max_age = 10
    now = history.recent.clock()
    # The producer of each capture is the collection of H1; the retention end of one capture is made by the test.
    for seconds, expected in ((5, 5), (60, 10)):
        assert history.sql('UPDATE recent_x_observations SET retain_until=%s WHERE native_id=%s', now + timedelta(seconds=seconds), '100') == 1
        body = history.page()
        assert datetime.fromisoformat(body['display_valid_until']) == now + timedelta(seconds=expected)
        assert body['frontier'] and body['content_state'] == 'governed'


@pytest.mark.parametrize('seconds', [-0.01, -1, 1])
def test_e74_the_owner_clock_decides_and_not_the_database_clock(stack, tmp_path, seconds):
    history = h1(stack, tmp_path)
    now = datetime.now(UTC) + timedelta(seconds=seconds)
    history.recent.clock = lambda: now
    # The producers are the collections of H1; the retention end is made by the test.
    history.sql('UPDATE recent_x_observations SET retain_until=%s', now + timedelta(days=1))
    body = history.page()
    assert body['checked_at'] == now.isoformat() and body['content_state'] == 'governed'
    assert [row['point']['value'] for row in body['data']['intervals'] if row['window_id']] == [2, 10, 0, 3]


def test_e118_a_reader_who_is_not_the_operator(filled):
    data = filled.page()['data']
    filled.operator = False
    assert filled.page()['data'] == data


def test_e117_display_without_process(filled):
    filled.recent.set_policy({**POLICY, 'can_process': False}, OPERATOR, expected_version=1)
    rows = [row for row in filled.rows() if row['window_id']]
    assert [(row['status'], row['reason'], row['point']['value'], row['point']['reason']) for row in rows] == [('unavailable', 'support_unavailable', None, 'support_unavailable')] * 4
    assert filled.data('/windows/' + rows[0]['window_id'])['members']


# --- Cursor ------------------------------------------------------------------------------------------

def test_e07_e142_the_pages_of_h1(filled):
    full = filled.page()['data']
    for limit, sizes in ((3, [3, 3, 2]), (4, [4, 4]), (1, [1] * 8)):
        rows, found, cursor = [], [], None
        while True:
            data = filled.page(limit=limit, **({'cursor': cursor} if cursor else {}))['data']
            assert (data['latest_window_id'], data['latest_window_end']) == (full['latest_window_id'], full['latest_window_end'])
            rows += data['intervals']
            found.append(len(data['intervals']))
            cursor = data['next_cursor']
            if cursor is None:
                break
            if limit == 1 and len(found) == 3:
                assert data['intervals'][0]['status'] == 'not_scheduled'
        assert found == sizes and rows == full['intervals'], limit


def test_e38_a_join_does_not_depend_on_the_page(filled):
    rows = filled.rows(limit=6)
    assert brief(rows[-1])[0] == '07:00' and rows[-1]['joins_previous'] is True


def test_e54_a_new_window_does_not_refuse_an_open_page(filled):
    first = filled.page(limit=3)['data']
    second = filled.page(limit=3, cursor=first['next_cursor'])['data']
    filled.recent.clock.at = moment_of('13:30:40')
    newest = filled.live('13:00', 1, first=400)
    again = filled.page(limit=3, cursor=first['next_cursor'])['data']
    assert again['intervals'] == second['intervals'] and again['latest_window_id'] == newest != second['latest_window_id']


def test_e138_a_later_import_and_a_policy_change_of_the_topic(filled, tmp_path):
    full = filled.rows()
    cursor = filled.page(limit=3)['data']['next_cursor']
    filled.recent.clock.advance(seconds=1)
    filled.recent.set_policy({**POLICY, 'context_id': 'other-x', 'can_display': False}, OPERATOR, expected_version=0)
    filled.recent.configure('cushion', {**HOUR, 'source_policy_id': 'other-x'}, OPERATOR, expected_version=1, request_id='other')
    filled.live('13:00', 1, first=500)
    filled.recent.clock.advance(seconds=1)
    filled.offline(tmp_path, '04:00', 1, 600)
    page = filled.page(limit=3, cursor=cursor)['data']
    assert page['intervals'] == full[3:6]


@pytest.mark.parametrize('later', [0, 1])
def test_e138_an_import_at_the_clock_value_of_the_cursor_is_covered(filled, tmp_path, later):
    """S21-R1-C3: the frontier covers a window whose import time equals the read time of the cursor. This is the known limit of the clock resolution."""
    full = filled.rows()
    cursor = filled.page(limit=3)['data']['next_cursor']
    filled.recent.clock.advance(microseconds=later)
    filled.recent.set_policy({**POLICY, 'context_id': 'other-x', 'can_display': False}, OPERATOR, expected_version=0)
    filled.recent.configure('cushion', {**HOUR, 'source_policy_id': 'other-x'}, OPERATOR, expected_version=1, request_id='other')
    filled.offline(tmp_path, '04:00', 1, 600)
    if later:
        assert filled.rows(limit=3, cursor=cursor) == full[3:6]
    else:
        assert refused(filled, limit=3, cursor=cursor) == BAD_CURSOR
    again = filled.page(limit=3)['data']
    assert again['intervals'] == full[:3] and filled.rows(limit=3, cursor=again['next_cursor']) == full[3:6]


def test_e139_e57_a_withdrawal_refuses_a_cursor_only_when_the_page_is_older(filled):
    full = filled.rows()
    cursor = filled.page(limit=3)['data']['next_cursor']
    filled.recent.withdraw('200', OPERATOR)
    assert filled.rows(limit=3, cursor=cursor) == full[3:6]
    filled.recent.withdraw('100', OPERATOR)
    assert refused(filled, limit=3, cursor=cursor) == BAD_CURSOR
    assert len(filled.rows(limit=3)) == 3


def test_e140_a_revoked_policy_of_an_older_window_refuses_the_cursor(filled):
    cursor = filled.page(limit=3)['data']['next_cursor']
    filled.recent.set_policy({**POLICY, 'revoked': True}, OPERATOR, expected_version=1)
    assert refused(filled, limit=3, cursor=cursor) == BAD_CURSOR


def test_e141_equal_instants_give_one_cursor(filled):
    spellings = ('2026-10-28T06:00:00Z', '2026-10-28T15:00:00+09:00', '20261028T060000Z', '2026-10-28T06:00:00.0000009Z')
    first = [filled.page(limit=3, from_=value)['data'] for value in spellings]
    assert len({data['next_cursor'] for data in first}) == 1 and {data['from_time'] for data in first} == {'2026-10-28T06:00:00+00:00'}
    pages = [filled.page(limit=3, from_=value, cursor=first[0]['next_cursor'])['data'] for value in spellings]
    assert all(page == pages[0] for page in pages) and len(pages[0]['intervals']) == 3


def test_e58_a_cursor_of_another_scope(filled):
    cursor = filled.page(limit=3)['data']['next_cursor']
    filled.recent.configure('lip-tint', HOUR, OPERATOR, expected_version=0, request_id='second-topic')
    assert refused(filled, metric='controversy_inputs', cursor=cursor) == BAD_CURSOR
    assert refused(filled, from_=at('05:00'), cursor=cursor) == BAD_CURSOR and refused(filled, to=at('13:00'), cursor=cursor) == BAD_CURSOR
    assert filled.error(filled.path('lip-tint', cursor=cursor)) == BAD_CURSOR
    assert filled.rows(limit=7, cursor=cursor) == filled.rows()[3:]


def test_e59_malformed_cursors_and_a_position_before_the_epoch(filled):
    position, time, tail = filled.page(limit=3)['data']['next_cursor'].split('.')
    bad = [f'{"1" * 21}.{time}.{tail}', f'{"1" * 4300}.{time}.{tail}', f'Infinity.{time}.{tail}', f'{position}.{"1" * 21}.{tail}', f'{position}.{time}.{tail[:-1]}',
           f'{position}.{time}', '', f'{position}.{time}.{tail}\n', f'{position}.{time}.{tail.upper()}', f'+{position}.{time}.{tail}', f'٣.{time}.{tail}',
           f'{position}.{int(time) + 1}.{tail}', f'{int(position) + 1}.{time}.{tail}']
    for cursor in bad:
        assert refused(filled, limit=3, cursor=cursor) == BAD_CURSOR, cursor[:60]
    assert filled.rows(cursor=cursor_at(filled, '-1')) == []
    assert refused(filled, cursor=f'{"9" * 20}.{time}.{tail}') == BAD_CURSOR
    assert len(filled.rows(cursor=cursor_at(filled, '9' * 20))) == 8


def test_e143_a_page_after_the_oldest_row(filled):
    data = filled.page(cursor=cursor_at(filled, micros('05:00')))['data']
    assert data['intervals'] == [] and [data[name] for name in ('loaded_from', 'loaded_to', 'next_cursor')] == [None] * 3
    assert data['latest_window_id'] == filled.page()['data']['latest_window_id'] and set(data) == set(filled.page()['data'])


def test_e56_a_cursor_stays_when_the_window_at_its_position_is_damaged(filled):
    first = filled.page(limit=2)['data']
    following = filled.rows(limit=2, cursor=first['next_cursor'])
    set_stored(filled.db, 'monitoring_windows', 'coverage', '1' + '0' * 4999, {'id': first['intervals'][1]['window_id']})
    assert filled.rows(limit=2, cursor=first['next_cursor']) == following and len(following) == 2


def test_e55_the_largest_page_is_below_the_reply_limit(stack, tmp_path):
    history = History(topic(stack, tmp_path, '00:30', settings={'cadence_minutes': 10, 'window_minutes': 10, 'max_records': 100}))
    first = moment_of('01:00')
    # One window comes from the owner; the test copies it 49 times with its 100 member captures, one cadence apart.
    window = history.offline(tmp_path, '01:00', 100, 1000)
    with history.db.connect() as connection:
        connection.execute("INSERT INTO monitoring_windows SELECT (jsonb_populate_record(NULL::monitoring_windows,to_jsonb(w)||jsonb_build_object('id',gen_random_uuid(),"
                           "'window_end',w.window_end+make_interval(mins=>10*n),'window_start',w.window_start+make_interval(mins=>10*n)))).* FROM monitoring_windows w,generate_series(1,49) n")
        connection.execute('INSERT INTO monitoring_window_members SELECT (jsonb_populate_record(NULL::monitoring_window_members,to_jsonb(m)||'
                           "jsonb_build_object('window_id',w.id))).* FROM monitoring_window_members m,monitoring_windows w WHERE w.id<>m.window_id")
    history.recent.clock.at = first + timedelta(minutes=500)
    data = history.page(limit=50)['data']
    assert len(data['intervals']) == 50 and {len(row['point']['support_ids']) for row in data['intervals']} == {100}
    assert data['loaded_from'] == at('00:50') == data['intervals'][49]['interval_start'] and data['intervals'][49]['window_id'] == window
    members = data['intervals'][49]['point']['support_ids']
    point = stub_point(25, support_ids=[*members, *(str(uuid.uuid4()) for _ in range(100))])
    history.history.register('stub_metric', 'stub-v1', lambda moment, topic, ids: dict.fromkeys(ids, point), unit='percent')
    rows = history.page(limit=50, metric='stub_metric')['data']['intervals']
    assert len(rows) == 50 and all(row['point']['support_ids'] == members and row['point']['value'] == 25 for row in rows)


# --- The metric `posts` ----------------------------------------------------------------------------------

def test_e25_e73_distinct_posts_and_member_captures(history, tmp_path):
    post = {'text': 'cushion one', 'published_at': at('08:30'), 'metric_measured_at': None, 'metrics': {}, 'native_id': '7'}
    window = history.offline(tmp_path, '09:00', 0, 0, records=[{**post, 'capture_id': name, 'captured_at': at(clock)} for name, clock in (('one', '08:40'), ('two', '08:50'))])
    [row] = history.rows()
    members = history.data('/windows/' + window)['members']
    assert len(members) == 2 and (row['point']['value'], row['point']['numerator'], row['point']['denominator']) == (1, 1, 2)
    assert row['point']['support_ids'] == [member['observation_id'] for member in members] and row['point']['value'] == len({member['native_id'] for member in members})


def test_e73_the_value_equals_the_members_of_mr5(filled):
    rows = [row for row in filled.rows() if row['window_id']]
    assert len(rows) == 4
    for row in rows:
        members, _ = filled.follow('/windows/' + row['window_id'], 'members')
        assert row['point']['value'] == len({member['native_id'] for member in members}) and row['point']['support_ids'] == [member['observation_id'] for member in members]


def test_e19_e22_e23_e24_the_bound_and_the_class(history, tmp_path):
    history.offline(tmp_path, '06:00', 0, 0)
    history.offline(tmp_path, '07:00', 0, 0, 'missing')
    history.offline(tmp_path, '08:00', 2, 1, 'partial')
    history.live('09:00', records=[x_post(9, None)])
    history.live('10:00', 10, first=50, pagination_remaining=True)
    history.live('11:00', 1, first=90, pagination_remaining=True)
    found = [(row['status'], row['reason'], row['point']['value'], row['point']['bound'], row['point']['denominator'], row['point']['reason']) for row in history.rows()]
    assert found == [('collected', None, 1, 'lower_bound', 1, None), ('collected', None, 10, 'lower_bound', 10, None), ('partial', 'partial_collection', 0, 'lower_bound', 0, None),
                     ('partial', 'partial_collection', 2, 'lower_bound', 2, None), ('missing', 'collection_missing', None, None, None, 'collection_missing'),
                     ('collected', None, 0, 'exact', 0, None)]


def test_e67_the_class_is_that_of_the_recent_owner(filled):
    rows = filled.rows()
    found = {}
    with filled.recent.moment(READER) as moment:
        for index in (1, 5):
            found[index] = live_page_sample(moment.window(rows[index]['window_id']))
    assert found == {1: 'incomplete', 5: 'saturated_sample'}
    assert (rows[1]['status'], rows[1]['point']['bound'], rows[5]['status'], rows[5]['point']['bound']) == ('partial', 'lower_bound', 'collected', 'lower_bound')


def pair(history, tmp_path, baseline=2):
    first = history.offline(tmp_path, '09:00', baseline, 1)
    return first, history.offline(tmp_path, '10:00', 6, 20)


def test_e10_e12_e148_a_lost_baseline_withholds_the_comparison(history, tmp_path):
    baseline, detection = pair(history, tmp_path)
    assert history.rows()[0]['point']['comparison'] == {'state': 'not_assessed', 'outcome': None, 'assessment_id': None, 'baseline_window_id': None}
    saved = history.assess(detection, baseline)['assessment_id']
    point = history.rows()[0]['point']
    assert point['comparison'] == {'state': 'available', 'outcome': 'significant_change', 'assessment_id': saved, 'baseline_window_id': baseline}
    history.recent.withdraw('1', OPERATOR)
    newer, older = history.rows()
    assert (newer['point']['value'], newer['point']['bound']) == (6, 'exact') and (older['status'], older['point']['value']) == ('unavailable', None)
    assert newer['point']['comparison'] == {'state': 'withheld', 'outcome': None, 'assessment_id': saved, 'baseline_window_id': None}


def test_e13_e148_e149_an_assessment_below_the_minimum(stack, tmp_path):
    history = History(topic(stack, tmp_path), volume=(3, 3, 3))
    baseline, detection = pair(history, tmp_path)
    saved = history.assess(detection, baseline)['assessment_id']
    point = history.rows()[0]['point']
    assert point['value'] == 6 and point['comparison'] == {'state': 'not_assessable', 'outcome': 'not_assessable', 'assessment_id': saved, 'baseline_window_id': baseline}
    # The producer of the assessment is `QuantitativeAlerts`; the version is made by the test.
    history.sql("UPDATE monitoring_volume_assessments SET method=jsonb_set(method,'{version}','\"future-v9\"')")
    point = history.rows()[0]['point']
    assert point['value'] == 6 and point['comparison'] == {'state': 'withheld', 'outcome': None, 'assessment_id': saved, 'baseline_window_id': None}


def test_the_newest_volume_assessment_of_a_window_decides(history, tmp_path):
    baseline, detection = pair(history, tmp_path)
    history.assess(detection, baseline)
    other = History(history.recent, volume=(3, 3, 3))
    history.recent.clock.advance(seconds=5)
    newer = other.assess(detection, baseline)['assessment_id']
    comparison = history.rows()[0]['point']['comparison']
    assert (comparison['assessment_id'], comparison['state']) == (newer, 'not_assessable')


# --- Lifecycle ----------------------------------------------------------------------------------------------

def test_e14_a_withdrawal_removes_the_value_of_one_row(filled):
    before = filled.rows()
    filled.recent.withdraw('100', OPERATOR)
    rows = filled.rows()
    assert rows[:5] + rows[6:] == before[:5] + before[6:]
    lost = rows[5]
    assert (lost['status'], lost['reason'], lost['point']['value'], lost['point']['support_ids'], lost['point']['reason']) == ('unavailable', 'support_unavailable', None, [], 'support_unavailable')
    kept = ('interval_key', 'interval_start', 'interval_end', 'window_id', 'joins_previous', 'activation_id', 'metrics_retrieved_at')
    assert [lost[name] for name in kept] == [before[5][name] for name in kept]


@pytest.mark.parametrize('change', [{'revoked': True}, {'can_display': False}, {'can_retain': False}, {'expires_at': at('13:00')}])
def test_e72_each_loss_of_the_policy_removes_every_value(filled, change):
    before = filled.page()['data']
    filled.recent.set_policy({**POLICY, **change}, OPERATOR, expected_version=1)
    data = filled.page()['data']
    assert set(data) == set(before) and [row['interval_key'] for row in data['intervals']] == [row['interval_key'] for row in before['intervals']]
    windows = [row for row in data['intervals'] if row['window_id']]
    assert len(windows) == 4 and {(row['status'], row['point']['value'], len(row['point']['support_ids'])) for row in windows} == {('unavailable', None, 0)}


def test_a_retention_end_removes_the_values(filled):
    filled.recent.clock.at = moment_of('08:01') + timedelta(hours=24)
    rows = [row for row in filled.rows() if row['window_id']]
    assert [row['point']['value'] for row in rows] == [2, None, 0, None] and rows[1]['reason'] == rows[3]['reason'] == 'support_unavailable'


def test_an_unknown_support_id_shape_never_reaches_the_answer(filled):
    ids = [identity for row in filled.rows() if row['point'] for identity in row['point']['support_ids']]
    assert len(ids) == 15 and all(str(uuid.UUID(identity)) == identity for identity in ids)


def test_e69_the_installed_reads_have_the_same_bodies_after_a_history_read(filled):
    window = filled.rows()[5]['window_id']
    paths = ['/topics', '/topics/cushion', '/topics/cushion/windows', '/topics/cushion/captures', '/windows/' + window, '/assessments?method=volume', '/assessments?method=controversy']
    before, stored = [filled.data(path) for path in paths], digest(filled.db)
    filled.page()
    assert [filled.data(path) for path in paths] == before and digest(filled.db) == stored
    topic_view = before[1]
    assert set(topic_view['activations'][0]) == {'activation_id', 'topic_version', 'request_id', 'next_window_end', 'activated_by', 'activated_at', 'enabled', 'checked_at'}
    assert not any('disabled_at' in json.dumps(body) for body in before)


def test_the_page_of_one_window_has_the_members_of_that_window_only(filled):
    rows = filled.rows()
    first = only_row(rows, 'interval_end', at('06:00'))
    assert first['point']['value'] == 3 == len(posts_in(at('06:00'), 3)) and first['interval_key'].startswith('window:') and first['interval_end'].startswith(DAY)
