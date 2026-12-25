"""S20 recent owner: unchanged results for the installed callers, and the reads and rules that M1 adds."""

import json
import threading
from datetime import datetime, timedelta, UTC

import pytest

from decisions_support import api, served
from edge_cases.hostile import TAMPER_VALUES
from psycopg import sql
from smi_ingestion.evidence import EvidenceError
from smi_monitoring.recent.route import instant
from smi_monitoring.recent.rules import StateUnreadable, TopicVersionConflict
from live_x_support import DETECTION_END, posts_in, save_live_window
from s20_support import UNREADABLE, digest, fill_observations, fill_windows, live_topic, set_stored
from test_recent_monitoring import (END, NOW, OPERATOR, POLICY, READER, RECORD, SETTINGS, configured, fixture_route,
                                    no_external_io as recent_no_external_io)
from test_review import request
from test_s19_live_volume import review_app
from test_s19_r2_fixes import tamper_sql

no_external_io = recent_no_external_io
DEEP = '[' * 33 + ']' * 33
DAMAGES = ['[]', 'null', '"x"', '7', DEEP, TAMPER_VALUES['digits_5000'], TAMPER_VALUES['depth_5000'], TAMPER_VALUES['float_1e400']]


def refusal(call):
    with pytest.raises(EvidenceError) as raised:
        call()
    return raised.value


# --- G25: one time rule for each caller ------------------------------------------------------

@pytest.mark.parametrize('value', ['9999-12-31T23:59:59-05:00', '0001-01-01T00:00:00+05:00'])
def test_e151_a_time_outside_the_reader_range_is_invalid_and_writes_nothing(stack, tmp_path, value):
    recent = configured(stack, tmp_path)
    before = digest(recent.db)
    assert refusal(lambda: instant(value)).code == 'invalid_recent_x_time'
    assert refusal(lambda: recent.set_policy({**POLICY, 'expires_at': value}, OPERATOR, expected_version=1)).code == 'invalid_recent_x_time'
    assert refusal(lambda: recent.poll('cushion', value, OPERATOR)).code == 'invalid_recent_x_time'
    assert digest(recent.db) == before


@pytest.mark.parametrize('value, expected', [
    ('9999-12-31T23:59:59+00:00', datetime(9999, 12, 31, 23, 59, 59, tzinfo=UTC)),
    ('0001-01-01T00:00:00+00:00', datetime(1, 1, 1, tzinfo=UTC)),
    ('2026-10-28T12:00:00Z', datetime(2026, 10, 28, 12, tzinfo=UTC))])
def test_e151_control_times_inside_the_range_keep_their_result(value, expected):
    assert instant(value) == expected


def test_e151_control_a_naive_time_keeps_its_own_code():
    assert refusal(lambda: instant('2026-10-28T12:00:00')).code == 'recent_x_timezone_required'


# --- G7: the request identity of the M1 screen -----------------------------------------------

def test_e127_an_m1_request_id_names_one_revision_of_the_workspace(stack, tmp_path):
    recent = configured(stack, tmp_path)
    request = 'm1:configure:11111111-1111-4111-8111-111111111111'
    assert recent.configure('a', SETTINGS, OPERATOR, expected_version=0, request_id=request) == {'topic_key': 'a', 'version': 1, 'status': 'configured'}
    before = digest(recent.db)
    assert refusal(lambda: recent.configure('b', SETTINGS, OPERATOR, expected_version=0, request_id=request)).code == 'monitoring_topic_request_conflict'
    assert digest(recent.db) == before
    recent.configure('a', {**SETTINGS, 'max_records': 20}, OPERATOR, expected_version=1, request_id='later')
    assert recent.configure('a', SETTINGS, OPERATOR, expected_version=0, request_id=request) == {'topic_key': 'a', 'version': 1, 'status': 'duplicate'}


def test_e61_e127_a_plain_request_id_keeps_its_scope_and_stored_digest(stack, tmp_path):
    recent = configured(stack, tmp_path)
    assert [recent.configure(key, SETTINGS, OPERATOR, expected_version=0, request_id='r1')['status'] for key in ('a', 'b')] == ['configured', 'configured']
    with recent.db.connect() as connection:
        rows = connection.execute("SELECT request_digest FROM monitoring_topic_revisions WHERE request_id='r1'").fetchall()
    # Computed one time from the f42c03f8 formula over SETTINGS and expected_version 0.
    assert [row['request_digest'] for row in rows] == ['6ae46a8fd0415873e908c9cd70edef01a2a5d4dbc65e4aa381011f4c134edb42'] * 2


@pytest.mark.parametrize('field, value', [('query', 'pillow'), ('cadence_minutes', 30), ('window_minutes', 60), ('max_records', 11), ('retention_hours', 25)])
def test_e74_the_same_m1_id_with_another_setting_conflicts(stack, tmp_path, field, value):
    recent = configured(stack, tmp_path)
    recent.configure('a', SETTINGS, OPERATOR, expected_version=0, request_id='m1:configure:x')
    changed = {**SETTINGS, field: value}
    assert refusal(lambda: recent.configure('a', changed, OPERATOR, expected_version=0, request_id='m1:configure:x')).code == 'monitoring_topic_request_conflict'


def test_a_version_conflict_carries_both_heads_with_the_installed_code(stack, tmp_path):
    recent = configured(stack, tmp_path)
    error = refusal(lambda: recent.configure('cushion', SETTINGS, OPERATOR, expected_version=0, request_id='again'))
    assert isinstance(error, TopicVersionConflict)
    assert (str(error), error.expected, error.current) == ('monitoring_topic_version_conflict', 0, 1)


# --- S20-Q10 and G5: poll with the optional version ------------------------------------------

def test_e125_an_existing_window_reopens_outside_the_end_rules_and_after_a_cadence_edit(stack, tmp_path):
    recent = configured(stack, tmp_path)
    window = recent.poll('cushion', END, OPERATOR, expected_version=1)['window_id']
    recent.clock = lambda: NOW + timedelta(days=13)
    assert recent.poll('cushion', END, OPERATOR, expected_version=1) == {'status': 'duplicate', 'window_id': window}
    recent.configure('cushion', {**SETTINGS, 'cadence_minutes': 45}, OPERATOR, expected_version=1, request_id='cadence')
    assert recent.poll('cushion', END, OPERATOR, expected_version=1) == {'status': 'duplicate', 'window_id': window}
    assert refusal(lambda: recent.poll('cushion', '2026-10-28T11:15:00Z', OPERATOR, expected_version=2)).code == 'invalid_recent_x_window'


def test_e81_poll_reads_the_version_under_the_lock_that_the_save_holds(stack, tmp_path):
    recent = configured(stack, tmp_path)
    started, errors = threading.Event(), []

    def collect():
        started.set()
        try:
            recent.poll('cushion', END, OPERATOR, expected_version=1)
        except EvidenceError as error:
            errors.append(error)

    with recent.db.connect() as connection:
        recent.snapshot(connection)
        thread = threading.Thread(target=collect)
        thread.start()
        started.wait(10)
        thread.join(0.3)
        assert thread.is_alive()                       # the collection waits for the lock of the open edit
        # The producer of a revision is `RecentMonitoring.configure`; this open save of a second writer is made by the test.
        connection.execute('INSERT INTO monitoring_topic_revisions(id,topic_id,version,document,request_id,request_digest,recorded_by,recorded_at) '
                           'SELECT gen_random_uuid(),topic_id,2,document,%s,%s,recorded_by,recorded_at FROM monitoring_topic_revisions', ('held', 'held'))
        connection.execute('UPDATE monitoring_topics SET version=2')
    thread.join(20)
    assert [(str(error), error.expected, error.current) for error in errors] == [('monitoring_topic_version_conflict', 1, 2)]
    assert digest(recent.db)['monitoring_windows'] == []


def test_e61_poll_without_a_version_ignores_the_head(stack, tmp_path):
    recent = configured(stack, tmp_path)
    recent.configure('cushion', {**SETTINGS, 'max_records': 20}, OPERATOR, expected_version=1, request_id='two')
    assert recent.poll('cushion', END, OPERATOR)['status'] == 'collected'


# --- AC7: damaged documents ------------------------------------------------------------------

@pytest.mark.parametrize('damage', DAMAGES, ids=range(len(DAMAGES)))
def test_e38_damaged_settings_refuse_a_collection_and_write_nothing(stack, tmp_path, damage):
    recent = configured(stack, tmp_path)
    set_stored(recent.db, 'monitoring_topic_revisions', 'document', damage, {'version': 1})
    before = digest(recent.db)
    with pytest.raises(StateUnreadable):
        recent.poll('cushion', END, OPERATOR, expected_version=1)
    assert digest(recent.db) == before
    with recent.moment(READER) as moment:
        topic = moment.topic('cushion')
        assert moment.settings(topic) is None and not moment.accepts_collection(topic, None)
        assert moment.accepts_revision(topic)
    # A new revision repairs the topic; it reads no damaged document.
    assert recent.configure('cushion', SETTINGS, OPERATOR, expected_version=1, request_id='repair')['version'] == 2
    assert recent.poll('cushion', END, OPERATOR, expected_version=2)['status'] == 'collected'


@pytest.mark.parametrize('damage', [*DAMAGES, json.dumps({**POLICY, 'can_process': 'true'}), json.dumps({**POLICY, 'expires_at': 'soon'}),
                                    json.dumps({**POLICY, 'extra': 1})], ids=range(len(DAMAGES) + 3))
def test_e40_a_damaged_policy_permits_nothing_and_purges_nothing(stack, tmp_path, damage):
    recent = configured(stack, tmp_path)
    recent.set_policy({**POLICY, 'context_id': 'x-live'}, OPERATOR, expected_version=0)
    recent.configure('serum', {**SETTINGS, 'source_policy_id': 'x-live'}, OPERATOR, expected_version=0, request_id='serum')
    window = recent.poll('cushion', END, OPERATOR)['window_id']
    recent.route = fixture_route(tmp_path, [{**RECORD, 'capture_id': 'capture-12', 'native_id': '12'}])
    other = recent.poll('serum', END, OPERATOR)['window_id']
    set_stored(recent.db, 'monitoring_source_policies', 'document', damage, {'context_id': 'offline-x'})
    before = digest(recent.db)
    with recent.moment(READER) as moment:
        damaged, readable = moment.window(window), moment.window(other)
        assert moment.window_facts(window)['policy_readable'] is False
    assert [(o['state'], o['body']) for o in damaged['observations']] == [('permission_denied', None)]
    assert damaged['current_permissions'] == {'process': False, 'display': False, 'retain': False}
    assert [(o['state'], o['body']['text']) for o in readable['observations']] == [('available', 'A cushion <sample>')]
    assert digest(recent.db) == before                 # the stored body stays


@pytest.mark.parametrize('column', ['coverage', 'acquisition'])
@pytest.mark.parametrize('damage', DAMAGES[4:], ids=['depth_33', 'digits_5000', 'depth_5000', 'digits_401'])
def test_e38_a_damaged_window_document_damages_only_its_own_field(stack, tmp_path, column, damage):
    recent = configured(stack, tmp_path)
    window = recent.poll('cushion', END, OPERATOR)['window_id']
    intact = recent.read_window(window, READER)
    set_stored(recent.db, 'monitoring_windows', column, damage, {'id': window})
    damaged = recent.read_window(window, READER)
    assert damaged[column] != intact[column]
    assert {k: v for k, v in damaged.items() if k != column} == {k: v for k, v in intact.items() if k != column}


# --- AC6: the validity port ------------------------------------------------------------------

def test_e17_validity_holds_the_clock_of_the_read_and_each_expiry_of_a_shown_body(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    window = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    recent.set_policy({**POLICY, 'expires_at': '2026-10-28T18:00:00+00:00'}, OPERATOR, expected_version=1)
    with recent.moment(READER) as moment:
        moment.window(window)
        validity = moment.validity()
    assert validity['checked_at'] == datetime(2026, 10, 28, 10, 1, tzinfo=UTC)
    retained = datetime(2026, 10, 29, 10, 1, tzinfo=UTC)
    assert validity['expiries'] == [datetime(2026, 10, 28, 18, tzinfo=UTC), retained, retained]
    assert len(validity['frontier']) == 64 and set(validity['frontier']) <= set('0123456789abcdef')


def test_ac6_the_frontier_changes_with_a_member_state_or_a_used_policy_and_with_nothing_else(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    window = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))

    def read():
        with recent.moment(READER) as moment:
            document = moment.window(window)
            return document, moment.validity()

    first = read()[1]
    recent.clock.advance(seconds=5)
    recent.set_policy({**POLICY, 'context_id': 'unused'}, OPERATOR, expected_version=0)
    assert read()[1]['frontier'] == first['frontier']
    recent.withdraw('1', OPERATOR)
    document, withdrawn = read()
    assert [o['state'] for o in document['observations']] == ['source_withdrawn', 'available']
    assert withdrawn['frontier'] != first['frontier'] and len(withdrawn['expiries']) == 1
    recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
    document, denied = read()
    assert [o['state'] for o in document['observations']] == ['source_withdrawn', 'permission_denied']
    assert denied['frontier'] not in (first['frontier'], withdrawn['frontier']) and denied['expiries'] == []


def test_e73_a_body_whose_retention_ends_at_the_read_is_gone_and_leaves_no_expiry(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    window = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 1))
    recent.clock.advance(hours=24)
    with recent.moment(READER) as moment:
        assert [o['state'] for o in moment.window(window)['observations']] == ['retention_expired']
        assert moment.validity()['expiries'] == []


# --- Bounded reads and the count checks ------------------------------------------------------

def test_e18_window_pages_hold_each_window_one_time_and_count_all(stack, tmp_path):
    recent = configured(stack, tmp_path)
    recent.poll('cushion', END, OPERATOR)
    fill_windows(recent.db, 129)
    seen, sizes, before = [], [], None
    with recent.moment(READER) as moment:
        topic = moment.topic('cushion')
        while rows := moment.windows(topic, before=before, limit=50):
            seen += [str(row['id']) for row in rows]
            sizes.append(len(rows))
            before = rows[-1]['position']
        assert moment.window_count(topic) == 130
    assert sizes == [50, 50, 30] and len(set(seen)) == 130


def test_e156_captures_order_equal_times_by_id_with_the_null_times_last(stack, tmp_path):
    recent = configured(stack, tmp_path)
    recent.route = fixture_route(tmp_path, [{**RECORD, 'capture_id': f'c{i}', 'native_id': str(i),
                                             'captured_at': RECORD['captured_at'] if i < 3 else None} for i in range(5)])
    recent.poll('cushion', END, OPERATOR)
    with recent.moment(READER) as moment:
        topic = moment.topic('cushion')
        pages = [moment.captures(topic, offset=offset, limit=2) for offset in (0, 2, 4)]
    rows = [row for page in pages for row in page]
    ids = [row['observation_id'] for row in rows]
    assert [row['captured_at'] is None for row in rows] == [False, False, False, True, True]
    assert ids == sorted(ids[:3]) + sorted(ids[3:]) and len(set(ids)) == 5


def test_e133_the_collection_predicate_and_the_command_share_the_row_limits(stack, tmp_path):
    recent = configured(stack, tmp_path)
    recent.poll('cushion', '2026-10-28T11:00:00Z', OPERATOR)
    fill_windows(recent.db, 998)

    def offered():
        with recent.moment(READER) as moment:
            topic = moment.topic('cushion')
            return moment.accepts_collection(topic, moment.settings(topic))

    assert offered()
    fill_windows(recent.db, 1, before='2020-01-01T00:00:00Z')
    assert not offered()
    assert refusal(lambda: recent.poll('cushion', END, OPERATOR, expected_version=1)).code == 'recent_x_window_limit'



def test_e126_the_observation_limit_counts_only_new_records(stack, tmp_path):
    (tmp_path / 'new').mkdir()
    recent = configured(stack, tmp_path)
    recent.poll('cushion', '2026-10-28T11:00:00Z', OPERATOR)
    fill_observations(recent.db, 19_998)
    with recent.moment(READER) as moment:
        topic = moment.topic('cushion')
        assert moment.observation_count() == 19_999 and moment.accepts_collection(topic, moment.settings(topic))
    fill_observations(recent.db, 1, prefix='8000')
    with recent.moment(READER) as moment:
        topic = moment.topic('cushion')
        assert moment.observation_count() == 20_000 and not moment.accepts_collection(topic, moment.settings(topic))
    existing, recent.route = recent.route, fixture_route(tmp_path / 'new', [{**RECORD, 'capture_id': 'new', 'native_id': '777'}])
    before = digest(recent.db)
    assert refusal(lambda: recent.poll('cushion', END, OPERATOR, expected_version=1)).code == 'recent_x_observation_limit'
    assert digest(recent.db) == before
    recent.route = existing
    assert recent.poll('cushion', END, OPERATOR, expected_version=1)['status'] == 'collected'      # each record exists


def test_e63_the_snapshot_reads_change_no_row(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    window = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 3))
    before = digest(recent.db)
    with recent.moment(READER) as moment:
        topic = moment.topic('cushion')
        moment.topics(), moment.policies(), moment.revisions(topic), moment.windows(topic, before=None, limit=25)
        moment.last_window(topic), moment.captures(topic, offset=0, limit=25), moment.window(window), moment.validity()
    assert digest(recent.db) == before


# --- S20-R1-C4: the older reads give text and never the damaged marker ------------------------

def test_kept_window_page_renders_an_over_limit_integer(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    tamper_sql(recent, window_id, "repeat('9',5000)")
    window = recent.read_window(window_id, READER)
    assert window['acquisition']['elapsed_seconds'] == '9' * 5000 and window['retrieval_bound_seconds'] is None
    with recent.db.connect() as connection:
        assert recent.read_window_in_transaction(connection, window_id, READER) == window
    # S22 AC15: the address serves the shell, and the window view reads MR5. MR5 gives the integer that its reader cannot hold as
    # the unreadable value and keeps the other values of the window.
    with served(review_app(stack, recent, monitoring_operator=True)) as client:
        status, _, page = request(client.url, path='/monitoring/windows/' + window_id)
        assert status == 200 and '<section data-monitoring ' in page and '9' * 5000 not in page
        status, read = client.get('/monitoring/windows/' + window_id)
    assert status == 200 and read['data']['acquisition']['elapsed_seconds'] == UNREADABLE
    assert read['data']['acquisition']['requests'] == 1 and len(read['data']['members']) == 2


@pytest.mark.parametrize('column', ['captured_at', 'published_at', 'metric_measured_at', 'imported_at', 'retain_until'])
def test_the_older_reads_give_the_text_of_a_time_that_python_cannot_hold(stack, tmp_path, column):
    recent = live_topic(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    with recent.db.connect() as connection:
        # The rows are made by `save_live_window`; the test writes the time that Python cannot hold.
        connection.execute(sql.SQL("UPDATE recent_x_observations SET {}='infinity'").format(sql.Identifier(column)))
        connection.execute("UPDATE monitoring_windows SET imported_at='infinity' WHERE id=%s", (window_id,))
    window = recent.read_window(window_id, READER)
    assert window['imported_at'] == 'infinity' and [row[column] for row in window['observations']] == ['infinity'] * 2
    assert recent.read_observation(window['observations'][0]['observation_id'], READER)[column] == 'infinity'
    timeline = recent.timeline('cushion', READER)['observations']
    assert [row[column] for row in timeline] == ['infinity'] * 2
    json.dumps([window, timeline])
    # S22 AC15: the window view reads MR5, which gives each capture time that Python cannot hold as the unreadable value.
    status, read = api(review_app(stack, recent, monitoring_operator=True)).get('/monitoring/windows/' + window_id)
    assert status == 200 and [member[column] for member in read['data']['members']] == [UNREADABLE] * 2


@pytest.mark.parametrize('damage', DAMAGES, ids=['list', 'null', 'string', 'number', 'depth_33', 'digits_5000', 'depth_5000', 'digits_401'])
@pytest.mark.parametrize('column', ['body', 'acquisition', 'missing_fields'])
def test_the_kept_window_page_renders_each_damaged_capture_document(stack, tmp_path, column, damage):
    recent = live_topic(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    [first, _] = recent.read_window(window_id, READER)['observations']
    set_stored(recent.db, 'recent_x_observations', column, damage, {'id': first['observation_id']})
    # S22 AC15: the window view reads MR5; each capture keeps its ID (the capture link) and no damaged marker leaves the read.
    status, read = api(review_app(stack, recent, monitoring_operator=True)).get('/monitoring/windows/' + window_id)
    assert status == 200 and len(read['data']['members']) == 2 and 'DAMAGED' not in json.dumps(read)
    assert [member['observation_id'] for member in read['data']['members']] == [row['observation_id'] for row in recent.read_window(window_id, READER)['observations']]
