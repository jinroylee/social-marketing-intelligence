"""The runtime component `notifications` (S29 AC12): E99 to E103, E131 in part, E194, E197 to E199 and E238 (real PostgreSQL)."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest

import smi_notifications
from runtime_support import START, Clock, Harness, Spy, settings
from s29_support import (CREDENTIAL, NOTIFICATION_TABLES, RUNTIME, ScriptedPort, ScriptedTransport, activate, channel, database_now, delivery, disable, make_due, notifications,
                         reference, results, rows, sql)
from smi_ingestion.evidence import EvidenceError
from smi_notifications import ChannelSettings
from smi_notifications import codes as notification_codes
from smi_runtime import codes, runtime

ROOT = Path(__file__).parents[1]
SENT = {'attempted': 0, 'accepted': 0, 'retried': 0, 'failed': 0, 'uncertain': 0, 'waiting': 0, 'next_due': None, 'reason': None}
QUIET = {'registered': 0, 'planned': 0, 'owners': {}}


def owner(db, *, ports=None, transport=None, configured=None, credential=CREDENTIAL):
    """The one owner object of the runtime, as `PilotComposition` makes it."""
    configured = configured or channel()
    keeper = notifications(db, ports=ports, settings=configured)
    sender = delivery(db, transport or ScriptedTransport(*results('accepted')), settings=configured, credential=credential)
    return SimpleNamespace(sync=keeper.sync, run_due=sender.run_due, purge=keeper.purge)


def spy(**methods):
    return Spy(**{'sync': QUIET, 'run_due': SENT, 'purge': 0, **methods})


def turn(harness, notification_owner, *, components=('notifications',), clock=None, **options):
    with harness.runtime(settings(components=components), clock=clock, notifications=notification_owner, **options) as rt:
        result = rt.tick(RUNTIME)
        health = rt.health(RUNTIME)['instances'][0]['components']
    return result['components']['notifications'], health['notifications'], result


@pytest.fixture
def harness(stack, tmp_path):
    smi_notifications.migrate(stack[0])
    return Harness(stack, tmp_path)


def events(db, count, *, later=1):
    return [reference(database_now(db) + timedelta(seconds=later, microseconds=number), 'alert_created') for number in range(count)]


def test_e99_the_component_its_place_and_its_call_rules():
    assert codes.COMPONENTS == ('schedule', 'tasks', 'polling', 'volume', 'engagement', 'notifications', 'maintenance')
    assert {site: rule for site, rule in runtime.CALL_RULES.items() if site.startswith('notifications.')} == {
        'notifications.sync': runtime.ITEM, 'notifications.run_due': runtime.COUNTS, 'notifications.purge': runtime.ITEM}


def test_e99_one_turn_calls_sync_then_run_due_then_purge(harness):
    seen = []

    def called(name, result):
        def call(*args, **options):
            seen.append((name, args, options))
            return result
        return call
    monotonic = lambda: 100.0  # noqa: E731
    turn(harness, spy(sync=called('sync', QUIET), run_due=called('run_due', SENT), purge=called('purge', 0)), notification_limit=7, monotonic=monotonic)
    assert [name for name, _, _ in seen] == ['sync', 'run_due', 'purge']
    assert all(args[0].actor_id == RUNTIME.actor_id and args[0].kind == 'automation' for _, args, _ in seen)
    assert seen[0][2] == {'limit': 7} and seen[2][2] == {'limit': 7}
    assert seen[1][2]['now'] is monotonic and seen[1][2]['deadline'] > 100.0


def test_e100_a_runtime_without_the_component_makes_no_call(harness):
    stub = spy()
    with harness.runtime(settings(components=('tasks',)), notifications=stub) as rt:
        assert set(rt.tick(RUNTIME)['components']) == {'tasks'}
        view = rt.health(RUNTIME)['instances'][0]['components']['notifications']
    assert stub.calls == [] and (view['enabled'], view['state'], view['reason']) == (False, 'disabled', None)


@pytest.mark.parametrize('error', [EvidenceError('workspace_access_denied'), psycopg.OperationalError('gone'), OSError('gone'), RuntimeError('gone')])
@pytest.mark.parametrize('site', ['sync', 'purge'])
def test_e101_e198_a_raise_of_sync_or_purge_is_one_failed_item(harness, site, error):
    transport = ScriptedTransport(*results('accepted', 'accepted'))
    activate(notifications(harness.db))
    port = ScriptedPort(*events(harness.db, 1))
    notifications(harness.db, ports={'volume': port}).sync(RUNTIME, limit=5)
    parts = owner(harness.db, ports={'volume': port}, transport=transport)

    def failing(*_args, **_options):
        raise error
    setattr(parts, site, failing)
    with harness.runtime(settings(components=('notifications', 'tasks')), notifications=parts) as rt:
        first = rt.tick(RUNTIME)['components']
        assert (first['notifications']['failed'], first['notifications']['attempted'], first['notifications']['state']) == (1, 1, 'healthy')
        port.refs = [*port.refs, *events(harness.db, 1)]
        notifications(harness.db, ports={'volume': port}).sync(RUNTIME, limit=5)
        second = rt.tick(RUNTIME)['components']
    assert (second['notifications']['failed'], second['notifications']['attempted']) == (1, 1) and len(transport.messages) == 2
    assert first['tasks']['failed'] == second['tasks']['failed'] == 0


def test_e101_one_failed_owner_is_one_failed_item(harness):
    broken = ScriptedPort()
    broken.error = psycopg.OperationalError('gone')
    parts = owner(harness.db, ports={'controversy': broken, 'volume': ScriptedPort(*events(harness.db, 1))})
    result, health, _ = turn(harness, parts)
    assert (result['failed'], health['state'], health['reason']) == (1, 'waiting', 'not_activated')
    assert len(rows(harness.db, 'SELECT * FROM notification_events')) == 1
    activate(notifications(harness.db))
    result, health, _ = turn(harness, parts)
    assert (result['failed'], health['state'], health['reason']) == (1, 'healthy', 'owner_unavailable')


def test_two_failed_owners_are_two_failed_items(harness):
    first, second = ScriptedPort(), ScriptedPort()
    first.error = second.error = psycopg.OperationalError('gone')
    parts = owner(harness.db, ports={'volume': first, 'controversy': second, 'engagement': ScriptedPort(*events(harness.db, 1))})
    result, _, _ = turn(harness, parts)
    assert result['failed'] == 2 and len(rows(harness.db, 'SELECT * FROM notification_events')) == 1


def test_e101_only_run_due_sets_the_backoff_and_the_block(harness):
    clock = Clock()
    stub = spy(run_due=psycopg.OperationalError('gone'))
    with harness.runtime(settings(components=('notifications', 'tasks')), clock=clock, notifications=stub) as rt:
        first = rt.tick(RUNTIME)['components']
        clock.advance(30)
        rt.tick(RUNTIME)
        assert stub.calls == ['sync', 'run_due', 'purge']  # the installed backoff of 60 s skips the second turn
        clock.advance(60)
        rt.tick(RUNTIME)
    assert (first['notifications']['state'], first['notifications']['failed'], first['tasks']['state']) == ('failing', 1, 'healthy') and len(stub.calls) == 6
    stub = spy(run_due=EvidenceError('workspace_access_denied'))
    with harness.runtime(settings(components=('notifications', 'tasks')), clock=clock, notifications=stub) as rt:
        blocked = rt.tick(RUNTIME)['components']
        clock.advance(9000)
        rt.tick(RUNTIME)
        assert stub.calls == ['sync', 'run_due', 'purge']
    assert (blocked['notifications']['state'], blocked['notifications']['reason']) == ('blocked', 'workspace_access_denied') and blocked['tasks']['state'] == 'healthy'
    with harness.runtime(settings(components=('notifications',)), clock=clock, notifications=stub) as rt:
        rt.tick(RUNTIME)
    assert len(stub.calls) == 6  # the next start tries again


INACTIVE = {'not_configured': (None, 'none'), 'not_activated': ({}, 'none'), 'disabled': ({}, 'disabled'), 'configuration_changed': ({'port': 26}, 'active'),
            'channel_route_disabled': ({'enabled': False}, 'active'), 'channel_operation_unauthorized': ({'authorized': False}, 'active'),
            'channel_credential_missing': ({'credential': False}, 'active'), 'channel_cost_accounting_uninstalled': ({'cost_scope': True}, 'active')}


@pytest.mark.parametrize('reason', INACTIVE)
def test_e102_an_inactive_channel_waits_and_events_still_register(harness, reason):
    changes, version = INACTIVE[reason]
    if version != 'none':
        activate(notifications(harness.db))
    if version == 'disabled':
        disable(notifications(harness.db), version=1)
    parts = owner(harness.db, ports={'engagement': ScriptedPort(*events(harness.db, 2))}, configured=ChannelSettings() if changes is None else channel(**changes),
                  credential=None if reason == 'channel_credential_missing' else CREDENTIAL)
    result, health, _ = turn(harness, parts)
    assert (result['state'], result['attempted'], result['failed'], health['reason']) == ('waiting', 0, 0, reason)
    assert len(rows(harness.db, 'SELECT * FROM notification_events')) == 2 and rows(harness.db, 'SELECT * FROM notification_attempts') == []


PRODUCED = {**{reason: {'run_due': {**SENT, 'reason': reason}} for reason in INACTIVE}, 'delivery_busy': {'run_due': {**SENT, 'reason': 'delivery_busy'}},
            **{reason: {'run_due': {**SENT, 'attempted': 1, 'reason': reason}} for reason in ('authentication_refused', 'protocol_unsupported')},
            **{reason: {'sync': {**QUIET, 'owners': {'volume': {'registered': 0, 'failed': 1, 'sweep_completed': False, 'reason': reason}}}}
               for reason in notification_codes.SYNC_REASONS},
            'notification_storage_uninstalled': {'run_due': EvidenceError('notification_storage_uninstalled')}}
STATES = {**dict.fromkeys(INACTIVE, 'waiting'), 'delivery_busy': 'busy', 'notification_storage_uninstalled': 'blocked'}


def test_e103_the_15_reasons_are_the_new_members():
    assert set(PRODUCED) == set(notification_codes.RUNTIME_REASONS) == codes.NOTIFICATION_REASONS and len(PRODUCED) == 15
    assert set(PRODUCED) <= codes.STORED_REASONS and len(codes.STORED_REASONS) == 226


@pytest.mark.parametrize('reason', PRODUCED)
def test_e103_e197_each_reason_is_produced_stored_and_read(harness, reason):
    result, health, _ = turn(harness, spy(**PRODUCED[reason]))
    assert (result['state'], result['reason']) == (health['state'], health['reason']) == (STATES.get(reason, 'healthy'), reason)


def test_the_next_due_of_the_component_is_the_next_due_of_the_run(harness):
    due = database_now(harness.db) + timedelta(minutes=5)
    _, health, result = turn(harness, spy(run_due={**SENT, 'next_due': due.isoformat()}))
    assert health['next_due'] == due.isoformat() and result['components']['notifications']['next_due'] == due.isoformat()
    assert turn(harness, spy())[1]['next_due'] == (START + timedelta(seconds=60)).isoformat()  # without one, the next interval as for each component


def test_e194_a_runtime_without_the_table_reads_pages_of_25_and_deletes_nothing(harness):
    activate(notifications(harness.db))
    old = ScriptedPort(*events(harness.db, 3))
    notifications(harness.db, ports={'volume': old}).sync(RUNTIME, limit=5)
    delivery(harness.db, ScriptedTransport(*results('accepted', 'accepted', 'accepted'))).run_due(RUNTIME, deadline=1e9, now=lambda: 0.0)
    sql(harness.db, "UPDATE notification_deliveries SET finished_at=finished_at-interval '4000 days'")
    port = ScriptedPort(*events(harness.db, 60))
    parts = owner(harness.db, ports={'volume': port}, configured=ChannelSettings())
    with harness.runtime(settings(components=('notifications',)), notifications=parts) as rt:
        for _ in range(4):
            result = rt.tick(RUNTIME)['components']['notifications']
    assert (result['state'], result['reason']) == ('waiting', 'not_configured')
    assert {limit for _, limit in port.calls} == {25} and len(rows(harness.db, 'SELECT * FROM notification_events')) == 63
    assert len(rows(harness.db, 'SELECT * FROM notification_attempts')) == 3


def test_e196_a_long_stop_sends_at_most_one_batch_in_each_turn(harness):
    activate(notifications(harness.db))
    port = ScriptedPort(*events(harness.db, 45))
    transport = ScriptedTransport(*results('accepted'))
    settings_of_channel = channel(batch_size=10)
    keeper = notifications(harness.db, ports={'volume': port}, settings=settings_of_channel)
    activate(keeper, version=1)
    parts = owner(harness.db, ports={'volume': port}, transport=transport, configured=settings_of_channel)
    with harness.runtime(settings(components=('notifications',)), notifications=parts, notification_limit=10) as rt:
        counts = [rt.tick(RUNTIME)['components']['notifications']['attempted'] for _ in range(7)]
    assert max(counts) == 10 and sum(counts) == 45 == len(transport.messages) == len(rows(harness.db, 'SELECT * FROM notification_deliveries'))


def test_e199_an_instance_without_the_row(harness):
    with harness.runtime(settings(components=('tasks',))) as rt:
        sql(harness.db, "DELETE FROM runtime_component_states WHERE component IN ('notifications','volume')")
        views = rt.health(RUNTIME)['instances'][0]['components']
    assert views['notifications'] == {'enabled': False, 'state': 'disabled', 'last_attempt_at': None, 'last_success_at': None, 'reason': None, 'next_due': None}
    assert (views['volume']['state'], views['volume']['reason']) == ('unrecognized', 'runtime_reason_unrecognized')
    with harness.runtime(settings(components=('notifications',)), notifications=spy()) as rt:
        sql(harness.db, "DELETE FROM runtime_component_states WHERE component='notifications'")
        view = [i for i in rt.health(RUNTIME)['instances'] if i['instance_id'] == rt.instance_id][0]['components']['notifications']
    assert (view['enabled'], view['state'], view['reason']) == (True, 'unrecognized', 'runtime_reason_unrecognized')


def test_e238_a_turn_on_a_database_without_the_notification_tables(stack, tmp_path):
    harness = Harness(stack, tmp_path)
    parts = owner(harness.db, ports={'volume': ScriptedPort(*events(harness.db, 1))})
    result, health, turned = turn(harness, parts, components=('notifications', 'tasks'))
    assert (result['failed'], health['state'], health['reason']) == (3, 'blocked', 'notification_storage_uninstalled')
    assert turned['components']['tasks']['state'] == 'healthy'
    present = {row['tablename'] for row in rows(harness.db, 'SELECT tablename FROM pg_tables WHERE schemaname=current_schema()')}
    assert not present & set(NOTIFICATION_TABLES)


def test_make_due_is_not_a_part_of_the_component(harness):
    """A delivery that waits is sent in a later turn, at its database time (AC9)."""
    activate(notifications(harness.db))
    port, transport = ScriptedPort(*events(harness.db, 1)), ScriptedTransport(*results('connection_failed', 'accepted'))
    parts = owner(harness.db, ports={'volume': port}, transport=transport)
    with harness.runtime(settings(components=('notifications',)), notifications=parts) as rt:
        attempts = [rt.tick(RUNTIME)['components']['notifications']['attempted'] for _ in range(2)]
        make_due(harness.db)
        attempts.append(rt.tick(RUNTIME)['components']['notifications']['attempted'])
    assert attempts == [1, 0, 1] and len(set(transport.messages)) == 1
