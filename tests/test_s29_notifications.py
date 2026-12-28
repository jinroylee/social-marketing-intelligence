"""The notification owner over scripted event ports (S29 AC1, AC3, AC5 to AC7, AC10, AC11): storage, sync, channel, identity, template and attention."""

from __future__ import annotations

import ast
import email
import email.policy
import hashlib
import json
import re
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from psycopg.types.json import Jsonb

import smi_notifications
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_notifications import codes, store, template
from smi_notifications.contracts import ChannelSettings, delivery_key, message_id, normal_address
from s29_support import (CHANNEL, NOTIFICATION_TABLES, OWNER_KINDS, RUNTIME, ScriptedPort, ScriptedTransport, activate, channel, database_now, delivery, disable,
                         make_due, notifications, reference, results, rows, run_due, sql, table_texts)
from test_tasks import HUMAN

MARKER = {'state': 'unreadable', 'code': 'inbox_value_unreadable'}
HOUR = timedelta(hours=1)
SOURCE = Path(smi_notifications.__file__).parent


@pytest.fixture
def db(stack):
    smi_notifications.migrate(stack[0])
    return stack[0]


def count(db, table: str) -> int:
    return rows(db, f'SELECT count(*) AS n FROM {table}')[0]['n']  # noqa: S608 - fixed table names


def refused(code: str, call, *args, **kwargs) -> None:
    with pytest.raises(EvidenceError) as caught:
        call(*args, **kwargs)
    assert caught.value.code == code


def both(*calls) -> list:
    """Run each call in its own thread from one barrier and return its result or its error code."""
    barrier, found = threading.Barrier(len(calls)), [None] * len(calls)

    def run(index, call):
        barrier.wait()
        try:
            found[index] = call()
        except EvidenceError as error:
            found[index] = error.code
    threads = [threading.Thread(target=run, args=pair) for pair in enumerate(calls)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    return found


def events(db) -> dict[str, dict]:
    return {row['id']: row for row in rows(db, 'SELECT owner_event_id::text AS id,owner_kind,email_disposition,outcome,event_created_at FROM notification_events')}


def one_event(db, *, settings=None, outcome='usable_update', kind='task_completion'):
    """An active channel with one planned delivery; return the owner object and the reference."""
    port = ScriptedPort()
    owner = notifications(db, ports={kind: port}, settings=settings)
    activate(owner)
    port.refs.append(reference(database_now(db) + timedelta(seconds=1), outcome))
    assert owner.sync(RUNTIME, limit=10)['planned'] == 1
    return owner, port.refs[0]


# AC1 storage.

# Each column that may be null; each other column is NOT NULL (the storage table of AC1).
NULLABLE = {'notification_sources': {'sweep_before', 'sweep_completed_at', 'reason'}, 'notification_events': {'event_created_at'}, 'notification_attention': {'changed_by'},
            'notification_deliveries': {'original_id', 'reason', 'next_attempt_at', 'requested_by', 'finished_at'},
            'notification_attempts': {'code', 'receipt', 'dispatched_at', 'finished_at'}}


def test_the_installed_migrate_command_creates_the_seven_tables(tmp_path, stack):
    from smi_ingestion.cli import main
    db = stack[0]
    assert main(['--dsn', db.dsn, '--schema', db.schema, '--evidence-dir', str(tmp_path / 'evidence'), 'migrate']) == 0
    found = rows(db, "SELECT table_name AS t,column_name AS c,is_nullable='YES' AS n FROM information_schema.columns WHERE table_schema=current_schema() "
                     "AND table_name LIKE 'notification\\_%%'")
    assert {row['t'] for row in found} == set(NOTIFICATION_TABLES)
    assert {(row['t'], row['c']) for row in found if row['n']} == {(table, column) for table, columns in NULLABLE.items() for column in columns}


def test_e1_the_migration_is_additive_and_repeatable(stack):
    db = stack[0]
    listing = 'SELECT table_name,column_name,data_type,is_nullable FROM information_schema.columns WHERE table_schema=current_schema() ORDER BY 1,2'
    before = rows(db, listing)
    smi_notifications.migrate(db)
    after = rows(db, listing)
    assert [row for row in after if not row['table_name'].startswith('notification_')] == before
    assert {row['table_name'] for row in after} - {row['table_name'] for row in before} == set(NOTIFICATION_TABLES)
    owner = notifications(db)
    activate(owner)
    kept = table_texts(db, *NOTIFICATION_TABLES)
    smi_notifications.migrate(db)
    assert rows(db, listing) == after and table_texts(db, *NOTIFICATION_TABLES) == kept


def test_e3_e4_each_closed_set_has_a_check_and_an_event_has_one_original(db):
    one_event(db)
    for statement in ("UPDATE notification_deliveries SET state='sent'", "UPDATE notification_deliveries SET channel='slack'",
                      "UPDATE notification_deliveries SET kind='copy'", "UPDATE notification_deliveries SET reason='bounced'",
                      "UPDATE notification_attention SET state='seen'", "UPDATE notification_events SET outcome='done'",
                      "UPDATE notification_events SET owner_kind='slack'", "UPDATE notification_events SET email_disposition='later'",
                      "UPDATE notification_preferences SET state='paused'", "UPDATE notification_sources SET owner_kind='slack'",
                      "UPDATE notification_sources SET reason='slow'",
                      "INSERT INTO notification_attempts(delivery_id,number,state,prepared_at) SELECT id,1,'open',now() FROM notification_deliveries",
                      "INSERT INTO notification_attempts(delivery_id,number,state,code,prepared_at) SELECT id,1,'finished','bounced',now() FROM notification_deliveries",
                      "UPDATE notification_requests SET command='send'"):
        with pytest.raises(psycopg.errors.CheckViolation):
            sql(db, statement)
    with pytest.raises(psycopg.errors.UniqueViolation):
        sql(db, "INSERT INTO notification_deliveries SELECT gen_random_uuid(),event_id,channel,'k','m',kind,original_id,number,preference_version,"
                'template_version,body_digest,state,reason,attempt_count,next_attempt_at,requested_by,created_at,finished_at FROM notification_deliveries')


def test_the_code_sets_and_the_checks_of_the_schema_are_equal():
    schema = re.sub(r"'\s*,\s*'", "','", (SOURCE / 'schema.sql').read_text())
    stored = {frozenset(re.findall(r"'([a-z_]+)'", body)) for body in re.findall(r'CHECK \(\w+ IN \(([^)]*)\)\)', schema)}
    assert stored == {frozenset(group) for group in (codes.OWNER_KINDS, codes.OUTCOMES, codes.ATTENTION_STATES, codes.DISPOSITIONS, (codes.EMAIL,), codes.DELIVERY_KINDS,
                                                     codes.DELIVERY_STATES, codes.DELIVERY_REASONS, codes.ATTEMPT_STATES, codes.ATTEMPT_CODES, codes.PREFERENCE_STATES,
                                                     codes.SYNC_REASONS, codes.COMMANDS)}


# AC2 boundary.

def foreign_names(source: str) -> set[str]:
    """The product packages that a module imports, and the tables that its texts name after FROM, JOIN, INTO or UPDATE."""
    tree = ast.parse(source)
    names = {alias.name.split('.')[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    names |= {(node.module or '').split('.')[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and not node.level}
    texts = ' '.join(node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.search(r'\b(SELECT|INSERT|UPDATE|DELETE)\b|JOIN |FROM ', node.value))
    tables = set(re.findall(r'\b(?:FROM|JOIN|INTO|UPDATE)\s+([a-z]+_[a-z_]+)', texts))
    return {name for name in names if name.startswith('smi_')} - {'smi_ingestion'} | {name for name in tables if not name.startswith(('notification_', 'pg_'))}


def test_e14_the_package_names_no_other_owner():
    modules = sorted(SOURCE.glob('*.py'))
    assert len(modules) == 7 and {module.name: foreign_names(module.read_text()) for module in modules} == {module.name: set() for module in modules}
    control = "import smi_tasks\nQUERY = 'SELECT id FROM acquisition_tasks'\n"
    assert foreign_names((SOURCE / 'store.py').read_text() + '\n' + control) == {'smi_tasks', 'acquisition_tasks'}


# AC3 sync.

def ports_of_each_kind(db, moment) -> dict[str, ScriptedPort]:
    return {kind: ScriptedPort(reference(moment, 'usable_update' if kind == 'task_completion' else 'alert_created')) for kind in OWNER_KINDS}


def test_e16_one_event_of_each_kind_registers_one_time(db):
    activate(notifications(db))
    ports = ports_of_each_kind(db, database_now(db) + HOUR)
    first = notifications(db, ports=ports).sync(RUNTIME, limit=10)
    assert first == {'registered': 5, 'planned': 5, 'owners': {kind: {'registered': 1, 'failed': 0, 'sweep_completed': True, 'reason': None} for kind in OWNER_KINDS}}
    kept = table_texts(db, 'notification_events', 'notification_attention', 'notification_deliveries')
    assert [len(texts) for texts in kept.values()] == [5, 5, 5]
    for _ in range(4):
        assert notifications(db, ports=ports).sync(RUNTIME, limit=10)['registered'] == 0
    assert table_texts(db, 'notification_events', 'notification_attention', 'notification_deliveries') == kept
    assert {row['state'] for row in rows(db, 'SELECT state FROM notification_attention')} == {'unread'}


def test_e17_two_syncs_at_the_same_time_register_each_event_one_time(db, monkeypatch):
    activate(notifications(db))
    ports = ports_of_each_kind(db, database_now(db) + HOUR)
    barrier, known = threading.Barrier(2), store.Notifications._registered

    def together(*args):
        found = known(*args)
        barrier.wait(30)  # both calls saw no row of this kind before one of them inserts
        assert found == set()
        return found
    monkeypatch.setattr(store.Notifications, '_registered', together)
    found = both(*[lambda: notifications(db, ports=ports).sync(RUNTIME, limit=10)] * 2)
    assert sum(result['registered'] for result in found) == 5 and count(db, 'notification_events') == count(db, 'notification_deliveries') == 5


@pytest.mark.parametrize(('before_start', 'disposition'), [(timedelta(0), 'planned'), (2 * HOUR, 'before_frontier')])
def test_e18_e19_the_sweep_reaches_an_event_that_commits_late(before_start, disposition, db):
    owner_port = ScriptedPort()
    owner = notifications(db, ports={'volume': owner_port})
    activate(owner)
    start = database_now(db) + HOUR
    owner_port.refs += [reference(start + timedelta(seconds=index + 1), 'alert_created') for index in range(150)]
    while not owner.sync(RUNTIME, limit=50)['owners']['volume']['sweep_completed']:
        pass
    late = reference(start - before_start, 'alert_created')
    owner_port.refs.append(late)
    calls = 1
    while not owner.sync(RUNTIME, limit=50)['owners']['volume']['sweep_completed']:
        calls += 1
    assert calls == 4 and events(db)[late['event_id']]['email_disposition'] == disposition and len(events(db)) == 151
    assert events(db)[late['event_id']]['event_created_at'] == start - before_start


def test_e19_the_sweep_of_260_events_ends_in_the_third_call(db):
    owner_port = ScriptedPort(*[reference(datetime(2026, 9, 1, tzinfo=UTC) + timedelta(minutes=index), 'alert_created') for index in range(260)])
    owner = notifications(db, ports={'volume': owner_port})
    sql(db, "INSERT INTO notification_preferences SELECT 'local',1,'active',%s,%s,'2026-08-01','analyst',now()", Jsonb(dict(owner.channel.document)), owner.channel.configuration_digest)
    ended = [owner.sync(RUNTIME, limit=100)['owners']['volume']['sweep_completed'] for _ in range(3)]
    assert ended == [False, False, True] and len(events(db)) == 260
    [source] = rows(db, 'SELECT * FROM notification_sources')
    assert source['sweep_before'] is None and source['sweep_completed_at'] is not None
    assert rows(db, 'SELECT count(*) AS n FROM notification_deliveries d JOIN notification_events e ON e.id=d.event_id WHERE d.next_attempt_at=e.registered_at '
                    'AND d.created_at=e.registered_at') == [{'n': 260}]


@pytest.mark.parametrize('error', [psycopg.OperationalError('down'), EvidenceError('not_registered_anywhere'), ValueError('x'), KeyError('x')], ids=lambda error: type(error).__name__)
def test_e20_e204_one_failed_owner_does_not_stop_the_others(error, db):
    ports = ports_of_each_kind(db, database_now(db))
    ports['controversy'].error = error
    result = notifications(db, ports=ports).sync(RUNTIME, limit=10)
    assert result['owners'].pop('controversy') == {'registered': 0, 'failed': 0, 'sweep_completed': False, 'reason': 'owner_unavailable'}
    assert all(entry == {'registered': 1, 'failed': 0, 'sweep_completed': True, 'reason': None} for entry in result['owners'].values()) and len(result['owners']) == 4
    [row] = rows(db, "SELECT reason,sweep_completed_at FROM notification_sources WHERE owner_kind='controversy'")
    assert row == {'reason': 'owner_unavailable', 'sweep_completed_at': None}


def test_e21_a_stop_before_the_commit_leaves_no_row(db, monkeypatch):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    activate(owner)
    port.refs.append(reference(database_now(db) + HOUR))
    insert = store.Notifications._insert_delivery

    def stop(*args, **kwargs):
        insert(*args, **kwargs)
        raise KeyboardInterrupt
    with monkeypatch.context() as patched:
        patched.setattr(store.Notifications, '_insert_delivery', stop)
        with pytest.raises(KeyboardInterrupt):
            owner.sync(RUNTIME, limit=10)
    tables = ('notification_events', 'notification_attention', 'notification_deliveries')
    assert [count(db, table) for table in tables] == [0, 0, 0]
    assert owner.sync(RUNTIME, limit=10)['planned'] == 1 and [count(db, table) for table in tables] == [1, 1, 1]


def test_e22_an_event_with_no_readable_time_gets_no_email(db):
    port = ScriptedPort({**reference(database_now(db), 'alert_created'), 'created_at': MARKER})
    owner = notifications(db, ports={'volume': port})
    activate(owner)
    assert owner.sync(RUNTIME, limit=10)['planned'] == 0
    [event] = events(db).values()
    assert (event['email_disposition'], event['event_created_at']) == ('event_time_unreadable', None)


def test_e23_one_id_in_two_kinds_keeps_the_first_event(db):
    shared = str(uuid.uuid4())
    moment = database_now(db)
    ports = {'task_completion': ScriptedPort(reference(moment, event_id=shared)), 'volume': ScriptedPort(reference(moment, 'alert_created', event_id=shared))}
    result = notifications(db, ports=ports).sync(RUNTIME, limit=10)
    assert result['owners']['volume'] == {'registered': 0, 'failed': 1, 'sweep_completed': True, 'reason': 'notification_event_conflict'}
    assert events(db)[shared]['owner_kind'] == 'task_completion' and count(db, 'notification_events') == 1


def in_order(db, monkeypatch, first, second) -> None:
    """Run two operations at the same time: `first` holds the command lock until `second` waits for it."""
    lock, held, leader = store.lock_commands, threading.Event(), []

    def seam(connection, workspace_id):
        if threading.current_thread() is leader[0]:
            lock(connection, workspace_id)
            held.set()
            for _ in range(3000):
                if rows(db, "SELECT count(*) AS n FROM pg_locks WHERE locktype='advisory' AND NOT granted AND "
                            "((classid::bigint<<32)|objid::bigint)=hashtextextended(%s,0)", store.command_lock_name('local'))[0]['n']:
                    return
                time.sleep(0.01)
            pytest.fail('the second operation did not wait')
        else:
            assert held.wait(30)
            lock(connection, workspace_id)
    threads = [threading.Thread(target=call) for call in (first, second)]
    leader.append(threads[0])
    with monkeypatch.context() as patched:
        patched.setattr(store, 'lock_commands', seam)
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(60)
    assert held.is_set() and not any(thread.is_alive() for thread in threads)


@pytest.mark.parametrize(('leader', 'expected'), [('sync', ('channel_inactive', 0)), ('activate', ('planned', 1))])
def test_e24_sync_and_activate_at_the_same_time_agree(leader, expected, db, monkeypatch):
    port = ScriptedPort(reference(database_now(db) + HOUR))
    owner = notifications(db, ports={'task_completion': port})
    calls = [lambda: owner.sync(RUNTIME, limit=10), lambda: activate(owner)]
    in_order(db, monkeypatch, *(calls if leader == 'sync' else reversed(calls)))
    [event] = events(db).values()
    deliveries = count(db, 'notification_deliveries')
    assert (event['email_disposition'], deliveries) == expected and count(db, 'notification_preferences') == 1
    owner.sync(RUNTIME, limit=10)
    assert count(db, 'notification_deliveries') == deliveries


def test_e202_each_bad_reference_fails_alone(db):
    moment = database_now(db)
    good = [reference(moment + timedelta(seconds=index)) for index in range(3)]
    bad = [reference(moment, 'done'), {**reference(moment), 'outcome': None}, {**reference(moment), 'event_id': 'abc'},
           {**reference(moment), 'subject_id': None}, {**reference(moment), 'created_at': 'yesterday'}]
    port = ScriptedPort(*good, *bad)
    result = notifications(db, ports={'task_completion': port}).sync(RUNTIME, limit=10)
    assert result['owners']['task_completion'] == {'registered': 3, 'failed': 5, 'sweep_completed': True, 'reason': 'notification_reference_invalid'}
    assert set(events(db)) == {ref['event_id'] for ref in good}


def test_the_first_of_two_reasons_of_one_kind_is_given(db):
    moment, shared = database_now(db), str(uuid.uuid4())
    conflict, invalid = reference(moment, 'alert_created', event_id=shared), reference(moment - HOUR, 'done')
    ports = {'task_completion': ScriptedPort(reference(moment, event_id=shared)), 'volume': ScriptedPort(invalid, conflict)}
    assert notifications(db, ports=ports).sync(RUNTIME, limit=10)['owners']['volume'] == {
        'registered': 0, 'failed': 2, 'sweep_completed': True, 'reason': 'notification_event_conflict'}


def test_an_owner_that_fails_on_the_sweep_page_only(db):
    """The references of the newest page are registered, and the position of the sweep stays."""
    port = ScriptedPort(*[reference(database_now(db) + timedelta(seconds=index), 'alert_created') for index in range(5)])
    owner = notifications(db, ports={'volume': port})
    owner.sync(RUNTIME, limit=2)
    [kept] = rows(db, 'SELECT sweep_before FROM notification_sources')
    page = port.event_refs

    def failing(actor, *, before=None, limit):
        if before is not None:
            raise psycopg.OperationalError('down')
        return page(actor, before=before, limit=limit)
    port.refs.append(reference(database_now(db) + HOUR, 'alert_created'))
    port.refs.append(reference(database_now(db) + HOUR, 'done'))
    port.event_refs = failing
    assert owner.sync(RUNTIME, limit=2)['owners']['volume'] == {'registered': 1, 'failed': 1, 'sweep_completed': False, 'reason': 'owner_unavailable'}
    assert rows(db, 'SELECT sweep_before FROM notification_sources') == [kept] and kept['sweep_before'] is not None
    port.event_refs = page
    while not owner.sync(RUNTIME, limit=2)['owners']['volume']['sweep_completed']:
        pass
    assert count(db, 'notification_events') == 6


@pytest.mark.parametrize('moment', ['9999-12-31T23:59:59-05:00', '0001-01-01T00:00:00+05:00'])
def test_e202_a_time_outside_the_utc_years_fails_alone(moment, db):
    """An owner writes the marker for such a time; its text from another port does not stop the other references."""
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    activate(owner)
    good = reference(database_now(db) + timedelta(seconds=1))
    port.refs += [good, reference(moment)]
    assert owner.sync(RUNTIME, limit=10)['owners']['task_completion'] == {
        'registered': 1, 'failed': 1, 'sweep_completed': True, 'reason': 'notification_reference_invalid'}
    assert set(events(db)) == {good['event_id']}


@pytest.mark.parametrize('value', [7, None, [], {}, 'x', {'event_id': 1, 'created_at': [], 'outcome': {}, 'subject_id': ()}], ids=str)
def test_a_reference_of_another_form_is_invalid(value, db):
    class Port(ScriptedPort):
        def event_refs(self, actor, *, before=None, limit):
            return {'refs': [value], 'next_before': None}
    result = notifications(db, ports={'volume': Port()}).sync(RUNTIME, limit=10)['owners']['volume']
    assert (result['failed'], result['reason']) == (1, 'notification_reference_invalid')


@pytest.mark.parametrize('position', ['abc', '9' * 5000 + '|' + str(uuid.uuid4()), 'infinity', '{"a": 1}', '5|' + str(uuid.uuid4())], ids=lambda text: text[:9])
@pytest.mark.parametrize('started', ['9999-12-31T23:59:59-05:00', 'infinity'])
def test_e203_a_damaged_sweep_position_starts_the_sweep_again(position, started, db):
    port = ScriptedPort(*[reference(database_now(db) + timedelta(seconds=index), 'alert_created') for index in range(25)])
    owner = notifications(db, ports={'volume': port, 'engagement': ScriptedPort(reference(database_now(db), 'alert_created'))})
    owner.sync(RUNTIME, limit=10)
    # The producer of the two columns is `Notifications.sync`.
    sql(db, "UPDATE notification_sources SET sweep_before=%s,sweep_started_at=%s WHERE owner_kind='volume'", position, started)
    result = owner.sync(RUNTIME, limit=10)['owners']
    assert result['volume']['reason'] is None and result['engagement']['sweep_completed']
    [source] = rows(db, "SELECT sweep_before FROM notification_sources WHERE owner_kind='volume'")
    assert source['sweep_before'] == sorted((ref['position'] for ref in port.refs), reverse=True)[9]


def test_only_the_configured_automation_registers_and_cleans(db):
    owner = notifications(db)
    for actor in (HUMAN, ActorContext('local', 'other-runtime', 'automation'), ActorContext('other', 'local-runtime', 'automation')):
        refused('workspace_access_denied', owner.sync, actor, limit=10)
        refused('workspace_access_denied', owner.purge, actor, limit=10)


# AC5 channel.

@pytest.mark.parametrize('ahead', [-1, 0.01])
def test_e37_e40_the_first_activation(ahead, db, monkeypatch):
    class Shifted(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.now(tz) + timedelta(seconds=ahead)
    process = time.time
    monkeypatch.setattr(store, 'datetime', Shifted)
    monkeypatch.setattr(time, 'time', lambda: process() + ahead)
    owner = notifications(db)
    before = database_now(db)
    receipt = activate(owner)
    [version] = rows(db, 'SELECT * FROM notification_preferences')
    assert receipt == {'status': 'recorded', 'version': 1, 'state': 'active', 'frontier_at': version['frontier_at'].astimezone(UTC).isoformat()}
    assert before <= version['frontier_at'] <= database_now(db) and version['frontier_at'] == version['recorded_at']
    assert version['document'] == {**CHANNEL, 'mode': 'provider'} and version['recorded_by'] == HUMAN.actor_id


def test_e38_e39_the_frontier_separates_the_events(db):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    port.refs += [reference(database_now(db) - timedelta(minutes=index)) for index in range(5)]
    owner.sync(RUNTIME, limit=10)
    port.refs += [reference(database_now(db) - timedelta(hours=1, minutes=index)) for index in range(5)]
    activate(owner)
    [frontier] = [row['frontier_at'] for row in rows(db, 'SELECT frontier_at FROM notification_preferences')]
    at, after = reference(frontier), reference(frontier + timedelta(microseconds=1))
    port.refs += [at, after]
    owner.sync(RUNTIME, limit=100)
    found = {identity: event['email_disposition'] for identity, event in events(db).items()}
    assert found[at['event_id']] == 'before_frontier' and found[after['event_id']] == 'planned'
    assert sorted(found.values()) == ['before_frontier'] * 6 + ['channel_inactive'] * 5 + ['planned'] and count(db, 'notification_deliveries') == 1


def test_e41_a_second_activation_keeps_the_frontier(db):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    first = activate(owner)
    port.refs.append(reference(database_now(db)))
    second = notifications(db, ports={'task_completion': port}, settings=channel(timeout_seconds=20))
    assert activate(second, version=1) == {'status': 'recorded', 'version': 2, 'state': 'active', 'frontier_at': first['frontier_at']}
    second.sync(RUNTIME, limit=10)
    assert rows(db, 'SELECT preference_version FROM notification_deliveries') == [{'preference_version': 2}]


def test_e42_an_event_of_the_disabled_time_never_gets_an_email(db):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    first = activate(owner)
    assert disable(owner, version=1) == {'status': 'recorded', 'version': 2, 'state': 'disabled', 'frontier_at': first['frontier_at']}
    port.refs.append(reference(database_now(db)))
    owner.sync(RUNTIME, limit=10)
    assert activate(owner, version=2)['frontier_at'] > first['frontier_at']
    owner.sync(RUNTIME, limit=10)
    [event] = events(db).values()
    assert event['email_disposition'] == 'channel_inactive' and count(db, 'notification_deliveries') == 0


@pytest.mark.parametrize('change', ['disable', 'recipient'])
def test_e43_e45_waiting_deliveries_are_cancelled(change, db):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    activate(owner)
    port.refs += [reference(database_now(db) + timedelta(seconds=index + 1)) for index in range(3)]
    owner.sync(RUNTIME, limit=10)
    transport = ScriptedTransport(*results('accepted', 'acceptance_unknown', 'server_deferred'))
    run_due(delivery(db, transport))
    if change == 'disable':
        disable(owner, version=1)
    else:
        owner = notifications(db, ports={'task_completion': port}, settings=channel(recipient='second@example.invalid'))
        activate(owner, version=1)
    found = rows(db, 'SELECT state,reason,next_attempt_at,finished_at IS NOT NULL AS finished FROM notification_deliveries ORDER BY state')
    reason = 'recipient_disabled' if change == 'disable' else 'recipient_replaced'
    assert found == [{'state': 'accepted', 'reason': 'accepted', 'next_attempt_at': None, 'finished': True},
                     {'state': 'cancelled', 'reason': reason, 'next_attempt_at': None, 'finished': True},
                     {'state': 'uncertain', 'reason': 'acceptance_unknown', 'next_attempt_at': None, 'finished': True}]
    owner.sync(RUNTIME, limit=10)
    run_due(delivery(db, transport, settings=owner.channel))
    assert len(transport.calls) == 3 and count(db, 'notification_deliveries') == 3


def test_a_new_domain_case_is_not_a_new_recipient(db):
    one_event(db)
    activate(notifications(db, settings=channel(recipient='Reader.One@EXAMPLE.invalid')), version=1)
    assert rows(db, 'SELECT state FROM notification_deliveries') == [{'state': 'waiting'}]


STATES = {
    'not_configured': (ChannelSettings(), None, None), 'not_activated': (channel(), None, None), 'disabled': (channel(), 'disabled', None),
    'configuration_changed': (channel(host='other.example.invalid'), 'active', None), 'active': (channel(), 'active', None),
    'disabled and changed digest': (channel(host='other.example.invalid'), 'disabled', None),
    'configuration_changed and blocked': (channel(host='other.example.invalid', enabled=False), 'active', 'channel_route_disabled'),
}


@pytest.mark.parametrize('expected', STATES)
def test_e47_each_channel_state(expected, db):
    settings, version, reason = STATES[expected]
    expected = expected.split(' and ')[0]
    if version:
        activate(notifications(db))
    if version == 'disabled':
        disable(notifications(db), version=1)
    status = notifications(db, settings=settings).channel_status()
    assert (status['state'], status['reason']) == (expected, reason)


@pytest.mark.parametrize(('options', 'reasons'), [
    ({'enabled': False}, ['channel_route_disabled']), ({'authorized': False}, ['channel_operation_unauthorized']),
    ({'credential': False}, ['channel_credential_missing']), ({'cost_scope': True}, ['channel_cost_accounting_uninstalled']),
    ({'enabled': False, 'credential': False}, ['channel_route_disabled', 'channel_credential_missing']),
    ({'enabled': False, 'authorized': False, 'credential': False, 'cost_scope': True},
     ['channel_route_disabled', 'channel_operation_unauthorized', 'channel_credential_missing', 'channel_cost_accounting_uninstalled']),
    ({'mode': 'simulated', 'authorized': False, 'credential': False}, [])])
def test_e47_e172_e173_the_block_reasons(options, reasons, db):
    settings = channel(**options)
    assert list(settings.block_reasons) == reasons
    first = next(iter(reasons), None)
    owner = notifications(db, settings=settings)
    assert (owner.channel_status()['state'], owner.channel_status()['reason']) == ('not_activated', first)
    if not reasons:
        assert activate(owner)['version'] == 1 and owner.channel_status()['state'] == 'active'
        return
    refused(first, activate, owner)
    assert count(db, 'notification_preferences') == count(db, 'notification_requests') == 0
    # The version of a complete configuration with the same document: the file lost the cause's part after the activation.
    complete = ChannelSettings(settings.document, True, True, True, False)
    port = ScriptedPort(reference(database_now(db)), reference(database_now(db)))
    repaired = notifications(db, ports={'task_completion': port}, settings=complete)
    receipt = activate(repaired)
    repaired.sync(RUNTIME, limit=10)
    assert receipt['version'] == 1 and count(db, 'notification_deliveries') == 0
    assert (owner.channel_status()['state'], owner.channel_status()['reason']) == ('blocked', first)
    refused(first, activate, owner, version=1)
    refused(first, activate, notifications(db, settings=ChannelSettings({**settings.document, 'timeout_seconds': 11}, settings.route_enabled, settings.operation_authorized,
                                                                        settings.credential_available, settings.cost_scope)), version=1)
    assert count(db, 'notification_preferences') == 1
    disable(repaired, version=1)
    assert (owner.channel_status()['state'], owner.channel_status()['reason']) == ('disabled', first)


def test_e48_e49_versions(db):
    owner = notifications(db)
    activate(owner)
    assert activate(owner, version=1)['status'] == 'unchanged' and count(db, 'notification_preferences') == 1
    changed = notifications(db, settings=channel(port=465))
    found = both(*[lambda: activate(changed, version=1)] * 2)
    assert sorted(result if isinstance(result, str) else result['status'] for result in found) == ['channel_version_changed', 'recorded']
    assert count(db, 'notification_preferences') == 2


def test_the_order_of_the_refusals_of_the_channel(db):
    def command(owner, action, digest, version):
        return owner.configure_channel(HUMAN, action=action, configuration_digest=digest, expected_version=version, request_id=str(uuid.uuid4()))
    unset, blocked, ready = notifications(db, settings=ChannelSettings()), notifications(db, settings=channel(enabled=False)), notifications(db)
    refused('channel_not_configured', command, unset, 'activate', '0' * 64, 5)
    refused('channel_version_changed', command, blocked, 'activate', '0' * 64, 5)
    refused('channel_configuration_changed', command, blocked, 'activate', '0' * 64, 0)
    refused('channel_not_configured', command, ready, 'disable', '0' * 64, 5)
    activate(ready)
    refused('channel_version_changed', command, ready, 'disable', '0' * 64, 0)
    for owner in (unset, blocked, notifications(db, settings=channel(port=1)), ready):  # E227: accepted in each channel state of an active version
        version = max(row['version'] for row in rows(db, 'SELECT version FROM notification_preferences'))
        assert command(owner, 'disable', '0' * 64, version)['state'] == 'disabled'
        refused('channel_not_active', command, owner, 'disable', '0' * 64, version + 1)
        activate(ready, version=version + 1)


@pytest.mark.parametrize('call', ['activate', 'disable', 'reissue'])
def test_e106_e123_the_operator_setting_and_the_actor_kind(call, db):
    owner, _ = one_event(db)
    [row] = rows(db, 'SELECT id::text AS id FROM notification_deliveries')
    kept = table_texts(db, *NOTIFICATION_TABLES)

    def command(target, actor):
        if call == 'reissue':
            return target.reissue(row['id'], actor, request_id=str(uuid.uuid4()))
        return target.configure_channel(actor, action=call, configuration_digest=owner.channel.configuration_digest, expected_version=1, request_id=str(uuid.uuid4()))
    refused('workspace_access_denied', command, owner, RUNTIME)
    refused('workspace_access_denied', command, owner, ActorContext('other', 'analyst', 'human'))
    refused('notification_operator_required', command, notifications(db, operator=False), HUMAN)
    refused('workspace_access_denied', owner.mark_read, str(uuid.uuid4()), RUNTIME, state='read', request_id=str(uuid.uuid4()))
    assert table_texts(db, *NOTIFICATION_TABLES) == kept


@pytest.mark.clock_sensitive
@pytest.mark.parametrize(('ahead', 'saved', 'disposition'), [(-1, 0.5, 'before_frontier'), (-3600, 0.5, 'before_frontier'), (1, -0.5, 'planned'), (3600, -0.5, 'planned')])
def test_e169_e170_a_clock_difference_moves_an_event_across_the_frontier(ahead, saved, disposition, db):
    port = ScriptedPort()
    owner = notifications(db, ports={'volume': port})
    frontier = datetime.fromisoformat(activate(owner)['frontier_at'])
    port.refs.append(reference(frontier + timedelta(seconds=saved + ahead), 'alert_created'))
    owner.sync(RUNTIME, limit=10)
    [event] = events(db).values()
    assert event['email_disposition'] == disposition and count(db, 'notification_deliveries') == int(disposition == 'planned')


# AC6 and AC7: identity and template.

def test_e52_e53_the_message_id_is_the_literal_digest():
    identity = '0f0f0f0f-0000-4000-8000-00000000000a'
    key = hashlib.sha256(b'["local","volume","0f0f0f0f-0000-4000-8000-00000000000a","email","User@example.invalid"]').hexdigest()
    assert delivery_key('local', 'volume', identity, 'User@Example.invalid') == delivery_key('local', 'volume', identity, 'User@example.invalid') == key
    assert delivery_key('local', 'volume', identity, 'user@example.invalid') != key
    assert message_id(key, 'A@EXAMPLE.INVALID') == f'<{key}@example.invalid>'
    assert normal_address('A@EXAMPLE.INVALID') == 'A@example.invalid'
    assert store.reissue_key(key, 1) == hashlib.sha256(f'["reissue","{key}",1]'.encode()).hexdigest()


FACTS = {'event_id': '0f0f0f0f-0000-4000-8000-00000000000a', 'recorded_at': datetime(2026, 10, 28, 18, 5, 7, 123456, tzinfo=UTC),
         'created_at': datetime(2026, 10, 28, 18, 6, tzinfo=UTC), 'message_id': '<' + 'a' * 64 + '@sender.example.invalid>'}
SUBJECTS = {
    ('task_completion', 'usable_update'): ('Task completed: usable update', '작업 완료: 사용 가능한 업데이트'),
    ('task_completion', 'partial_update'): ('Task completed: partial update', '작업 완료: 부분 업데이트'),
    ('task_completion', 'no_usable_update'): ('Task completed: no usable update', '작업 완료: 사용 가능한 업데이트 없음'),
    ('task_completion', 'failure'): ('Task failed', '작업 실패'),
    ('volume', 'alert_created'): ('Monitoring alert saved: volume method', '모니터링 알림 저장됨: 게시량 방법'),
    ('controversy', 'alert_created'): ('Monitoring alert saved: controversy method', '모니터링 알림 저장됨: 논란 방법'),
    ('engagement', 'alert_created'): ('Monitoring alert saved: engagement method', '모니터링 알림 저장됨: 참여 방법'),
    ('semantic_shift', 'alert_created'): ('Monitoring alert saved: semantic shift method', '모니터링 알림 저장됨: 의미 변화 방법'),
}
HEADERS = ['From', 'To', 'Subject', 'Date', 'Message-ID', 'MIME-Version', 'Content-Type', 'Content-Transfer-Encoding', 'Auto-Submitted']


def rendered(kind='volume', outcome='alert_created', *, references=None, **changes) -> bytes:
    document = {**CHANNEL, 'mode': 'provider', **changes}
    return template.render('source-free-outcome-v1', document, template.MessageFacts(kind, outcome, references=references, **FACTS))


@pytest.mark.parametrize(('kind', 'outcome'), SUBJECTS)
@pytest.mark.parametrize('language', ['en', 'ko'])
def test_e55_e57_e214_the_message_of_each_outcome(kind, outcome, language):
    raw = rendered(kind, outcome, language=language)
    raw.decode('ascii')
    assert raw.count(b'\n') == raw.count(b'\r') == raw.count(b'\r\n') and raw.endswith(b'\r\n') and max(map(len, raw.split(b'\r\n'))) <= 998
    parsed = email.message_from_bytes(raw, policy=email.policy.default)
    subject = SUBJECTS[kind, outcome][language == 'ko']
    text = parsed.get_content()
    assert parsed['Subject'] == subject and text.splitlines()[0] == subject and list(parsed.keys()) == HEADERS
    assert parsed.get_content_type() == 'text/plain' and parsed.get_content_charset() == 'utf-8' and not parsed.is_multipart()
    assert parsed['Content-Transfer-Encoding'] == 'base64' and parsed['Auto-Submitted'] == 'auto-generated'
    assert b'\r\nDate: Wed, 28 Oct 2026 18:06:00 +0000\r\n' in raw and (b'Subject: =?utf-8?b?' in raw) == (language == 'ko')
    assert '2026-10-28 18:05:07 UTC' in text and re.findall(r'\S+://\S+', text) == ['http://127.0.0.1:8000/inbox/0f0f0f0f-0000-4000-8000-00000000000a']
    recorded, opened, reach, free, _ = FIXED[language]
    assert text.splitlines() == [subject, '', recorded, f'{opened} http://127.0.0.1:8000/inbox/{FACTS["event_id"]}', '', reach, free]


FIXED = {'en': ('Recorded: 2026-10-28 18:05:07 UTC', 'Open the notification:', 'The link works only where the review application is reachable.',
                'This message holds no source evidence.', 'An earlier message about this event can exist.'),
         'ko': ('기록 시각: 2026-10-28 18:05:07 UTC', '알림 열기:', '이 링크는 리뷰 애플리케이션에 접속할 수 있는 곳에서만 열립니다.', '이 메시지에는 원본 근거가 없습니다.',
                '이 이벤트에 대한 이전 메시지가 있을 수 있습니다.')}


@pytest.mark.parametrize('language', FIXED)
def test_the_last_line_of_a_reissue_is_the_fixed_text(language):
    texts = [email.message_from_bytes(rendered(language=language, references=other), policy=email.policy.default).get_content().splitlines()
             for other in (None, '<first@sender.example.invalid>')]
    assert texts[1] == [*texts[0], FIXED[language][4]]


def test_e59_a_reissue_names_the_original():
    raw = rendered(references='<first@sender.example.invalid>')
    parsed = email.message_from_bytes(raw, policy=email.policy.default)
    assert parsed['References'] == '<first@sender.example.invalid>' and [name for name in parsed if name not in HEADERS] == ['References']
    assert 'An earlier message about this event can exist.' in parsed.get_content() and 'earlier message' not in email.message_from_bytes(rendered(), policy=email.policy.default).get_content()


# The bytes of a released template version do not change. A failure here needs a new template version, not a new digest.
RELEASED = {'en': '15657646d983de9584b8105e57021552a903c383c555e60a7be1786dfc3031a0', 'ko': 'ba4ef78054448086a337e2fc29127d4ff2eb709492b410238d46ef58eca5ce3b'}


@pytest.mark.parametrize('language', RELEASED)
def test_e213_the_released_bytes_of_the_first_template(language):
    assert hashlib.sha256(rendered(language=language)).hexdigest() == RELEASED[language]


# AC10 and AC11: send again and attention.

def finish(db, *names, **options):
    make_due(db)
    return run_due(delivery(db, ScriptedTransport(*results(*names)), **options))


def newest(db) -> dict:
    return rows(db, 'SELECT id::text AS id,number,state,message_id,delivery_key,original_id::text AS original_id,requested_by,preference_version FROM notification_deliveries ORDER BY number DESC')[0]


def again(owner, identity, request_id=None):
    return owner.reissue(identity, HUMAN, request_id=request_id or str(uuid.uuid4()))


def test_e87_an_uncertain_delivery_is_sent_again_with_a_new_identity(db):
    owner, _ = one_event(db)
    finish(db, 'acceptance_unknown')
    original = newest(db)
    before = rows(db, 'SELECT * FROM notification_deliveries')
    receipt = again(owner, original['id'])
    created = newest(db)
    assert receipt == {'status': 'recorded', 'delivery_id': created['id'], 'original_id': original['id'], 'number': 1, 'message_id': created['message_id']}
    assert (created['state'], created['requested_by'], created['original_id']) == ('waiting', HUMAN.actor_id, original['id'])
    assert created['delivery_key'] == store.reissue_key(original['delivery_key'], 1) and created['message_id'] != original['message_id']
    assert rows(db, 'SELECT * FROM notification_deliveries WHERE number=0') == before
    refused('delivery_not_reissuable', again, owner, original['id'])  # it has a newer delivery now


@pytest.mark.parametrize('state', ['waiting', 'sending', 'accepted'])
def test_e88_a_delivery_that_can_still_arrive_is_not_sent_again(state, db):
    owner, _ = one_event(db)
    if state == 'accepted':
        finish(db, 'accepted')
    # The producer of `sending` is `Delivery.run_due`.
    sql(db, 'UPDATE notification_deliveries SET state=%s', state)
    refused('delivery_not_reissuable', again, owner, newest(db)['id'])
    assert count(db, 'notification_deliveries') == 1 and count(db, 'notification_requests') == 1


@pytest.mark.parametrize('damaged', ['infinity', '-infinity'])
def test_e121_a_damaged_event_time_does_not_split_the_offer_from_the_command(damaged, db):
    """The reads and the command use one rule (AC10). The new delivery has no message, so it ends with no attempt."""
    owner, ref = one_event(db)
    finish(db, 'message_refused')
    # The producer of the time is `Notifications.sync`.
    sql(db, 'UPDATE notification_events SET event_created_at=%s::timestamptz', damaged)
    [shown] = owner.detail(ref['event_id'])['deliveries']
    [needed] = owner.channel_status()['attention_needed']
    assert (shown['can_reissue'], needed['can_reissue']) == (True, True)
    assert again(owner, newest(db)['id'])['number'] == 1
    result = finish(db, 'accepted')
    assert (result['attempted'], result['failed'], newest(db)['state']) == (0, 1, 'failed')


@pytest.mark.parametrize('bound', [0, 2])
def test_e89_the_count_of_reissues_has_a_bound(bound, db):
    settings = channel(max_reissues=bound)
    owner, _ = one_event(db, settings=settings)
    finish(db, 'message_refused', settings=settings)
    for number in range(1, bound + 1):
        assert again(owner, newest(db)['id'])['number'] == number
        finish(db, 'message_refused', settings=settings)
    refused('reissue_limit_reached', again, owner, newest(db)['id'])
    assert count(db, 'notification_deliveries') == bound + 1


def test_a_reissue_has_its_own_attempts(db):
    settings = channel(max_attempts=2)
    owner, _ = one_event(db, settings=settings)
    for _ in range(2):
        finish(db, 'server_deferred', settings=settings)
    assert newest(db)['state'] == 'failed' and count(db, 'notification_attempts') == 2
    again(owner, newest(db)['id'])
    states = []
    for _ in range(2):
        finish(db, 'server_deferred', settings=settings)
        states.append(newest(db)['state'])
    found = rows(db, 'SELECT number,state,reason,attempt_count FROM notification_deliveries ORDER BY number')
    assert states == ['waiting', 'failed'] and found == [{'number': number, 'state': 'failed', 'reason': 'attempt_limit_reached', 'attempt_count': 2} for number in (0, 1)]


def test_e90_two_reissues_at_the_same_time_give_one_delivery(db):
    owner, _ = one_event(db)
    finish(db, 'message_refused')
    identity = newest(db)['id']
    found = both(*[lambda: again(owner, identity)] * 2)
    assert sorted(result if isinstance(result, str) else result['status'] for result in found) == ['delivery_not_reissuable', 'recorded']
    assert count(db, 'notification_deliveries') == 2


def test_e92_e228_a_reissue_uses_the_current_version(db):
    owner, _ = one_event(db)
    disable(owner, version=1)
    cancelled = rows(db, 'SELECT * FROM notification_deliveries')
    settings = channel(link_base='https://review.example.invalid', recipient='second@example.invalid')
    changed = notifications(db, settings=settings)
    activate(changed, version=2)
    receipt = again(changed, newest(db)['id'])
    transport = ScriptedTransport(*results('accepted'))
    run_due(delivery(db, transport, settings=settings))
    [message] = transport.messages
    parsed = email.message_from_bytes(message, policy=email.policy.default)
    assert receipt['number'] == 1 and newest(db)['preference_version'] == 3 and 'https://review.example.invalid/inbox/' in parsed.get_content()
    assert parsed['To'] == 'second@example.invalid' and parsed['References'] == cancelled[0]['message_id'] and parsed['Message-ID'] == receipt['message_id']
    assert rows(db, 'SELECT * FROM notification_deliveries WHERE number=0') == cancelled


@pytest.mark.parametrize(('dispatches', 'purged', 'accepted'), [(True, False, False), (False, True, False), (False, False, True)])
def test_e229_a_cancelled_delivery_needs_the_proof_that_nothing_left(dispatches, purged, accepted, db):
    owner, _ = one_event(db)
    run_due(delivery(db, ScriptedTransport(*results('server_deferred'), dispatches=dispatches)))
    disable(owner, version=1)
    if purged:
        sql(db, 'DELETE FROM notification_attempts')  # as `Notifications.purge` does
    activate(owner, version=2)
    if accepted:
        assert again(owner, newest(db)['id'])['number'] == 1
    else:
        refused('delivery_not_reissuable', again, owner, newest(db)['id'])


def test_e93_send_again_needs_an_active_channel(db):
    owner, _ = one_event(db)
    finish(db, 'acceptance_unknown')
    identity = newest(db)['id']
    for settings in (ChannelSettings(), channel(port=1), channel(enabled=False)):
        refused('channel_not_active', again, notifications(db, settings=settings), identity)
    disable(owner, version=1)
    refused('channel_not_active', again, owner, identity)
    assert count(db, 'notification_deliveries') == 1


def test_e94_e95_attention_changes_only_with_a_command(db):
    owner, ref = one_event(db)
    first = str(uuid.uuid4())
    mark = lambda state, request=None: owner.mark_read(ref['event_id'], HUMAN, state=state, request_id=request or str(uuid.uuid4()))  # noqa: E731
    receipt = mark('read', first)
    assert receipt['status'] == 'recorded' and receipt['attention']['state'] == 'read' and receipt['event_id'] == ref['event_id']
    assert mark('read')['status'] == 'unchanged' and mark('unread')['attention']['state'] == 'unread'
    assert mark('read', first) == {**receipt, 'status': 'duplicate'}
    assert owner.states([ref['event_id']])[ref['event_id']]['attention']['state'] == 'unread'
    assert count(db, 'notification_requests') == 4  # the activation and three commands


def test_e94_read_unread_read_gives_three_receipts(db):
    owner, ref = one_event(db)
    receipts = [owner.mark_read(ref['event_id'], HUMAN, state=state, request_id=str(uuid.uuid4())) for state in ('read', 'unread', 'read')]
    assert [(receipt['status'], receipt['attention']['state']) for receipt in receipts] == [('recorded', 'read'), ('recorded', 'unread'), ('recorded', 'read')]
    assert owner.states([ref['event_id']])[ref['event_id']]['attention'] == receipts[2]['attention']
    assert rows(db, "SELECT count(*) AS n FROM notification_requests WHERE command='mark_read'") == [{'n': 3}]


def test_e96_attention_registers_an_event_that_sync_did_not_see(db):
    port = ScriptedPort()
    owner = notifications(db, ports={'volume': port})
    activate(owner)
    port.refs.append(reference(database_now(db) + HOUR, 'alert_created'))
    owner.mark_read(port.refs[0]['event_id'].upper(), HUMAN, state='read', request_id=str(uuid.uuid4()))
    assert owner.sync(RUNTIME, limit=10)['registered'] == 0
    assert [count(db, table) for table in ('notification_events', 'notification_attention', 'notification_deliveries')] == [1, 1, 1]
    assert rows(db, 'SELECT state FROM notification_attention') == [{'state': 'read'}]


@pytest.mark.parametrize('leader', ['attention', 'sync'])
def test_e201_attention_and_sync_at_the_same_time(leader, db, monkeypatch):
    port = ScriptedPort()
    owner = notifications(db, ports={'volume': port})
    activate(owner)
    port.refs.append(reference(database_now(db) + HOUR, 'alert_created'))
    calls = [lambda: owner.mark_read(port.refs[0]['event_id'], HUMAN, state='read', request_id=str(uuid.uuid4())), lambda: owner.sync(RUNTIME, limit=10)]
    in_order(db, monkeypatch, *(calls if leader == 'attention' else reversed(calls)))
    assert [count(db, table) for table in ('notification_events', 'notification_attention', 'notification_deliveries')] == [1, 1, 1]
    assert rows(db, 'SELECT state FROM notification_attention') == [{'state': 'read'}]


def test_an_unknown_event_and_a_failed_owner(db):
    ports = {'task_completion': ScriptedPort(), 'volume': ScriptedPort()}
    owner = notifications(db, ports=ports)
    mark = lambda identity: owner.mark_read(identity, HUMAN, state='read', request_id=str(uuid.uuid4()))  # noqa: E731
    refused('inbox_event_not_found', mark, str(uuid.uuid4()))
    refused('inbox_event_not_found', mark, 'abc')
    ports['task_completion'].error = psycopg.OperationalError('down')
    refused('owner_unavailable', mark, str(uuid.uuid4()))
    assert count(db, 'notification_events') == count(db, 'notification_requests') == 0


@pytest.mark.parametrize(('result', 'delivered'), [('message_refused', 'failed'), ('acceptance_unknown', 'uncertain')])
def test_e97_attention_and_email_status_are_separate(result, delivered, db):
    owner, ref = one_event(db)
    owner.mark_read(ref['event_id'], HUMAN, state='read', request_id=str(uuid.uuid4()))
    finish(db, result)
    state = owner.states([ref['event_id']])[ref['event_id']]
    assert (state['attention']['state'], state['email']['state']) == ('read', delivered)
    kept = rows(db, 'SELECT * FROM notification_deliveries')
    for attention in ('unread', 'read'):
        owner.mark_read(ref['event_id'], HUMAN, state=attention, request_id=str(uuid.uuid4()))
        after = owner.states([ref['event_id']])[ref['event_id']]
        assert after['attention']['state'] == attention and after['email'] == state['email']
    assert rows(db, 'SELECT * FROM notification_deliveries') == kept


# AC14: requests.

def test_e122_e209_a_request_id_belongs_to_one_command_with_one_target(db):
    port = ScriptedPort(*[reference(database_now(db)) for _ in range(2)])
    owner = notifications(db, ports={'task_completion': port})
    first, second = (ref['event_id'] for ref in port.refs)
    request = str(uuid.uuid4())
    owner.mark_read(first, HUMAN, state='read', request_id=request)
    kept = table_texts(db, *NOTIFICATION_TABLES[:2], 'notification_attention', 'notification_requests')
    for call in (lambda: owner.mark_read(first, HUMAN, state='unread', request_id=request), lambda: owner.mark_read(second, HUMAN, state='read', request_id=request),
                 lambda: activate(owner, request_id=request)):
        refused('notification_request_conflict', call)
    assert {table: texts for table, texts in table_texts(db, *kept).items()} == kept


def test_e209_one_request_id_for_two_deliveries(db):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    activate(owner)
    port.refs += [reference(database_now(db) + timedelta(seconds=index + 1)) for index in range(2)]
    owner.sync(RUNTIME, limit=10)
    run_due(delivery(db, ScriptedTransport(*results('message_refused'))))
    first, second = [row['id'] for row in rows(db, 'SELECT id::text AS id FROM notification_deliveries ORDER BY id')]
    request = str(uuid.uuid4())
    assert again(owner, first, request)['number'] == 1
    kept = table_texts(db, *NOTIFICATION_TABLES)
    refused('notification_request_conflict', again, owner, second, request)
    assert table_texts(db, *NOTIFICATION_TABLES) == kept


def test_e228_a_new_recipient_and_send_again(db):
    """The activation with another recipient cancels the waiting delivery; a person can then send to the new recipient."""
    owner, _ = one_event(db)
    settings = channel(recipient='second@example.invalid', max_reissues=1)
    changed = notifications(db, settings=settings)
    activate(changed, version=1)
    [cancelled] = rows(db, 'SELECT * FROM notification_deliveries')
    assert (cancelled['state'], cancelled['reason'], cancelled['attempt_count']) == ('cancelled', 'recipient_replaced', 0)
    assert again(changed, str(cancelled['id']))['number'] == 1
    created = newest(db)
    assert (created['state'], created['preference_version']) == ('waiting', 2)
    transport = ScriptedTransport(*results('message_refused'))
    run_due(delivery(db, transport, settings=settings))
    [message] = transport.messages
    assert email.message_from_bytes(message, policy=email.policy.default)['To'] == 'second@example.invalid'
    assert rows(db, 'SELECT * FROM notification_deliveries WHERE number=0') == [cancelled]
    refused('reissue_limit_reached', again, changed, created['id'])


def test_e205_a_damaged_next_attempt_time_is_the_marker(db):
    owner, ref = one_event(db)
    clean = owner.detail(ref['event_id'])
    for value in ('infinity', '-infinity'):  # the producer of the time is `Delivery`
        sql(db, 'UPDATE notification_deliveries SET next_attempt_at=%s::timestamptz', value)
        damaged = owner.detail(ref['event_id'])
        assert damaged['email'] == {**clean['email'], 'next_attempt_at': MARKER}
        assert damaged['deliveries'] == [{**clean['deliveries'][0], 'next_attempt_at': MARKER}]


def test_e127_two_equal_requests_give_one_write(db):
    owner = notifications(db)
    request = str(uuid.uuid4())
    found = both(*[lambda: activate(owner, request_id=request)] * 2)
    assert sorted(result['status'] for result in found) == ['duplicate', 'recorded'] and count(db, 'notification_preferences') == 1


@pytest.mark.parametrize('damaged', ['7', '[]', '{"status": "recorded", "number": ' + '9' * 5000 + '}', 'null', '"x"'], ids=lambda text: text[:12])
def test_e208_a_damaged_receipt_is_made_again_from_the_rows(damaged, db):
    owner, ref = one_event(db)
    finish(db, 'acceptance_unknown')
    original = newest(db)['id']
    request = [str(uuid.uuid4()) for _ in range(3)]
    calls = [lambda: owner.mark_read(ref['event_id'], HUMAN, state='read', request_id=request[0]), lambda: activate(owner, version=1, request_id=request[1]),
             lambda: again(owner, original, request[2])]
    receipts = [call() for call in calls]
    sql(db, 'UPDATE notification_requests SET receipt=%s::jsonb', damaged)  # the producer is `Notifications._record`
    kept = table_texts(db, *NOTIFICATION_TABLES)
    assert [call() for call in calls] == [{**receipt, 'status': 'duplicate'} for receipt in receipts]
    assert table_texts(db, *NOTIFICATION_TABLES) == kept


@pytest.mark.parametrize('version', [2**63, 2_147_483_647, -1, True, 1.0, '1', 10**4999, None], ids=lambda value: type(value).__name__)
def test_e221_a_value_out_of_its_form_is_refused_before_any_sql(version, db, monkeypatch):
    owner = notifications(db)
    monkeypatch.setattr(db, 'connect', lambda: pytest.fail('a statement'))
    refused('invalid_notification_payload', owner.configure_channel, HUMAN, action='activate', configuration_digest='0' * 64, expected_version=version, request_id=str(uuid.uuid4()))


@pytest.mark.parametrize('text', ['0' * 63, 'A' * 64, 'g' * 64, 7, None])
def test_e221_a_digest_out_of_its_form_is_refused_before_any_sql(text, db, monkeypatch):
    owner = notifications(db)
    monkeypatch.setattr(db, 'connect', lambda: pytest.fail('a statement'))
    refused('invalid_notification_payload', owner.configure_channel, HUMAN, action='activate', configuration_digest=text, expected_version=0, request_id=str(uuid.uuid4()))


# Clean-up and the reads.

def age(db, identity: str, **interval) -> None:
    """Move the end of a delivery to the past. The producer of the time is `Delivery.run_due`."""
    sql(db, 'UPDATE notification_deliveries SET finished_at=now()-%s WHERE id=%s', timedelta(**interval), identity)


def test_e104_e105_e120_old_attempts_are_deleted_and_the_identity_stays(db):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    activate(owner)
    port.refs += [reference(database_now(db) + timedelta(seconds=index + 1)) for index in range(4)]
    owner.sync(RUNTIME, limit=10)
    run_due(delivery(db, ScriptedTransport(*results('accepted', 'accepted', 'accepted', 'server_deferred'))))
    accepted = [row['id'] for row in rows(db, "SELECT id::text AS id FROM notification_deliveries WHERE state='accepted' ORDER BY id")]
    for identity, interval in zip(accepted, ({'days': 29}, {'days': 30, 'seconds': 1}, {'days': 60}), strict=True):
        age(db, identity, **interval)
    kept = table_texts(db, 'notification_events', 'notification_attention', 'notification_deliveries', 'notification_preferences')
    assert owner.purge(RUNTIME, limit=1)['attempts'] == 1 and owner.purge(RUNTIME, limit=10) == {'attempts': 1, 'requests': 0}
    left = {row['id'] for row in rows(db, 'SELECT delivery_id::text AS id FROM notification_attempts')}
    assert len(left) == 2 and left & set(accepted) == {accepted[0]}
    assert owner.sync(RUNTIME, limit=100)['registered'] == 0 and table_texts(db, *kept) == kept
    [event] = rows(db, 'SELECT e.owner_event_id::text AS id FROM notification_events e JOIN notification_deliveries d ON d.event_id=e.id WHERE d.id=%s', accepted[2])
    [shown] = owner.detail(event['id'])['deliveries']
    assert (shown['attempts'], shown['attempts_purged'], shown['state'], shown['attempt_count']) == ([], True, 'accepted', 1)


def test_e224_the_attempts_that_a_person_needs_stay(db):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    activate(owner)
    port.refs += [reference(database_now(db) + timedelta(seconds=index + 1)) for index in range(3)]
    owner.sync(RUNTIME, limit=10)
    run_due(delivery(db, ScriptedTransport(*results('acceptance_unknown', 'message_refused', 'acceptance_unknown'))))
    replaced, open_one = [row['id'] for row in rows(db, "SELECT id::text AS id FROM notification_deliveries WHERE state='uncertain' ORDER BY id")]
    [failed] = [row['id'] for row in rows(db, "SELECT id::text AS id FROM notification_deliveries WHERE state='failed'")]
    again(owner, replaced)
    finish(db, 'accepted')
    sql(db, "UPDATE notification_deliveries SET finished_at=now()-interval '40 days'")
    assert owner.purge(RUNTIME, limit=10) == {'attempts': 2, 'requests': 1}
    assert {row['id'] for row in rows(db, 'SELECT delivery_id::text AS id FROM notification_attempts')} == {open_one, failed}


def test_e223_only_the_old_send_again_requests_are_deleted(db):
    port = ScriptedPort()
    owner = notifications(db, ports={'task_completion': port})
    activate(owner)
    port.refs += [reference(database_now(db) + timedelta(seconds=index + 1)) for index in range(4)]
    owner.sync(RUNTIME, limit=10)
    owner.mark_read(port.refs[0]['event_id'], HUMAN, state='read', request_id=str(uuid.uuid4()))
    run_due(delivery(db, ScriptedTransport(*results('message_refused'))))
    receipts = [again(owner, row['id']) for row in rows(db, 'SELECT id::text AS id FROM notification_deliveries ORDER BY id')]
    sql(db, "UPDATE notification_requests SET recorded_at=now()-interval '60 days'")
    for receipt, days in zip(receipts[:3], (60, 10, 60), strict=True):
        sql(db, "UPDATE notification_deliveries SET state='accepted',next_attempt_at=NULL,finished_at=now()-make_interval(days=>%s) WHERE id=%s", days, receipt['delivery_id'])
    sql(db, "UPDATE notification_requests SET receipt='7' WHERE receipt->>'delivery_id'=%s", receipts[2]['delivery_id'])
    assert owner.purge(RUNTIME, limit=10)['requests'] == 1
    left = rows(db, "SELECT command,receipt FROM notification_requests ORDER BY command")
    assert [row['command'] for row in left] == ['configure_channel', 'mark_read', 'reissue', 'reissue', 'reissue']
    assert receipts[0]['delivery_id'] not in json.dumps([row['receipt'] for row in left])


def test_purge_deletes_nothing_without_a_configuration_or_a_version(db):
    owner, _ = one_event(db)
    finish(db, 'accepted')
    sql(db, "UPDATE notification_deliveries SET finished_at=now()-interval '400 days'")
    assert notifications(db, settings=ChannelSettings()).purge(RUNTIME, limit=10) == {'attempts': 0, 'requests': 0}
    assert count(db, 'notification_attempts') == 1 and owner.purge(RUNTIME, limit=10) == {'attempts': 1, 'requests': 0}


def test_e116_e129_e239_a_database_without_the_tables(stack):
    db = stack[0]
    owner = notifications(db, ports={'task_completion': ScriptedPort(reference(database_now(db)))})
    for call in (lambda: owner.sync(RUNTIME, limit=10), lambda: owner.purge(RUNTIME, limit=10), lambda: run_due(delivery(db, ScriptedTransport(*results('accepted')))),
                 lambda: notifications(db, settings=ChannelSettings()).purge(RUNTIME, limit=10), lambda: activate(owner), lambda: disable(owner, version=1),
                 lambda: again(owner, str(uuid.uuid4())), lambda: owner.mark_read(str(uuid.uuid4()), HUMAN, state='read', request_id=str(uuid.uuid4())),
                 lambda: owner.states([str(uuid.uuid4())]), lambda: owner.detail(str(uuid.uuid4()))):
        refused('notification_storage_uninstalled', call)
    for settings, state in ((channel(), 'not_activated'), (ChannelSettings(), 'not_configured')):
        status = notifications(db, settings=settings).channel_status()
        assert (status['state'], status['reason'], status['version']) == (state, 'notification_storage_uninstalled', 0)
        assert status['counts'] == {'unread': 0, 'waiting': 0, 'sending': 0, 'failed': 0, 'uncertain': 0} and status['attention_needed'] == []
    assert rows(db, "SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() AND table_name LIKE 'notification\\_%%'") == []


def test_e119_the_deliveries_that_need_a_person(db):
    port = ScriptedPort()
    settings = channel(batch_size=100)
    owner = notifications(db, ports={'task_completion': port}, settings=settings)
    activate(owner)
    port.refs += [reference(database_now(db) + timedelta(seconds=index + 1)) for index in range(33)]
    owner.sync(RUNTIME, limit=100)
    run_due(delivery(db, ScriptedTransport(*results(*['acceptance_unknown'] * 3, 'message_refused')), settings=settings))
    [solved, *open_ones] = rows(db, "SELECT id::text AS id FROM notification_deliveries WHERE state='uncertain' ORDER BY id")
    again(owner, solved['id'])
    finish(db, 'accepted', settings=settings)
    sql(db, "UPDATE notification_deliveries SET finished_at='2026-10-28T00:00:00Z' WHERE state='uncertain'")
    status = owner.channel_status()
    needed = status['attention_needed']
    assert len(needed) == 25 and status['attention_needed_truncated'] and status['counts'] == {'unread': 33, 'waiting': 0, 'sending': 0, 'failed': 30, 'uncertain': 2}
    assert [entry['delivery_id'] for entry in needed[:2]] == [row['id'] for row in reversed(open_ones)] and {entry['state'] for entry in needed[2:]} == {'failed'}
    assert [(entry['finished_at'], entry['delivery_id']) for entry in needed[2:]] == sorted(((entry['finished_at'], entry['delivery_id']) for entry in needed[2:]), reverse=True)
    assert all(entry['can_reissue'] for entry in needed)


STATE_SQL = {'waiting': None, 'sending': 1, 'accepted': 1, 'failed': 1, 'uncertain': 1, 'cancelled': 0}


@pytest.mark.parametrize('state', STATE_SQL)
@pytest.mark.parametrize('used', [0, 1, 2])
def test_e121_e193_the_offer_and_the_command_agree(state, used, db):
    owner, ref = one_event(db)
    for _ in range(used):
        finish(db, 'message_refused')
        again(owner, newest(db)['id'])
    # The producers of the state are `Delivery.run_due` and `configure_channel`.
    sql(db, "UPDATE notification_deliveries SET state=%s,next_attempt_at=now()+interval '1 hour' WHERE id=%s", state, newest(db)['id'])
    cells = {'active': channel(), 'configuration_changed': channel(port=1), 'blocked': channel(enabled=False), 'not_configured': ChannelSettings(),
             'disabled': channel(), 'not_activated': channel()}
    [version] = rows(db, 'SELECT * FROM notification_preferences')
    for name, current in cells.items():
        # The producer of the version is `configure_channel`; the deliveries keep their state here.
        sql(db, 'UPDATE notification_preferences SET state=%s,workspace_id=%s', 'disabled' if name == 'disabled' else 'active', 'other' if name == 'not_activated' else 'local')
        for operator in (True, False):
            reader = notifications(db, settings=current, operator=operator)
            assert reader.channel_status()['state'] == name
            shown = reader.detail(ref['event_id'])['deliveries']
            for entry in shown:
                last = entry is shown[-1]
                expected = operator and name == 'active' and last and entry['state'] in ('uncertain', 'failed', 'cancelled') and used < 2
                assert entry['can_reissue'] == expected, (name, operator, entry['number'])
                if last and entry['state'] in ('uncertain', 'failed'):
                    [needed] = reader.channel_status()['attention_needed']
                    assert needed['can_reissue'] == expected
                if not expected:
                    kept = table_texts(db, *NOTIFICATION_TABLES)
                    with pytest.raises(EvidenceError) as raised:
                        again(reader, entry['delivery_id'])
                    assert raised.value.code == ('notification_operator_required' if not operator else 'channel_not_active' if name != 'active' else
                                                 'reissue_limit_reached' if last and entry['state'] in ('uncertain', 'failed', 'cancelled') else 'delivery_not_reissuable')
                    assert table_texts(db, *NOTIFICATION_TABLES) == kept
    sql(db, "UPDATE notification_preferences SET state='active',workspace_id='local'")
    assert rows(db, 'SELECT * FROM notification_preferences') == [version]
    [*older, last] = owner.detail(ref['event_id'])['deliveries']
    assert len(older) == used
    if last['can_reissue']:
        assert again(owner, last['delivery_id'])['number'] == used + 1
