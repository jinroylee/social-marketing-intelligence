"""The finite delivery run (S29 AC6, AC8, AC9): retries, crashes, the send lock, pinned versions and what a run never changes."""

from __future__ import annotations

import json
import pickle
import re
import signal
import smtplib
import ssl
import subprocess
import sys
import threading
import uuid
from datetime import UTC, datetime, timedelta
from email import message_from_bytes
from email.policy import default
from pathlib import Path

import psycopg
import pytest

import smi_notifications
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_notifications import Delivery, template
from smi_notifications import delivery as delivery_module
from smi_notifications import store
from smi_notifications.contracts import ChannelSettings
from s29_support import (CHANNEL, CREDENTIAL, RUNTIME, ScriptedPort, ScriptedTransport, StubSmtpServer, activate, channel, database_now, delivery, disable,
                         make_certificate, make_due, notifications, reference, results, rows, run_due, sql, table_texts)
from test_tasks import HUMAN

RESULT_KEYS = {'attempted', 'accepted', 'retried', 'failed', 'uncertain', 'waiting', 'next_due', 'reason'}
EVENT_TABLES = ('notification_events', 'notification_attention', 'notification_preferences', 'notification_sources', 'notification_requests')


class Setup:
    """An active channel with `count` due deliveries."""

    def __init__(self, db, count: int = 1, **settings):
        self.db, self.settings, self.port = db, channel(**settings), ScriptedPort()
        self.owner = notifications(db, ports={'task_completion': self.port}, settings=self.settings)
        activate(self.owner)
        self.add(count)

    def add(self, count: int) -> None:
        moment = database_now(self.db)
        self.port.refs += [reference(moment + timedelta(seconds=index + 1)) for index in range(count)]
        while not self.owner.sync(RUNTIME, limit=100)['owners']['task_completion']['sweep_completed']:
            pass
        make_due(self.db)

    def run(self, transport, *, seconds: float = 3600.0, **options):
        options.setdefault('settings', self.settings)
        result = run_due(delivery(self.db, transport, **options), seconds=seconds)
        assert set(result) == RESULT_KEYS and result['attempted'] >= 0
        return result

    def deliveries(self):
        return rows(self.db, 'SELECT * FROM notification_deliveries ORDER BY created_at,id')

    def attempts(self):
        return rows(self.db, 'SELECT * FROM notification_attempts ORDER BY delivery_id,number')

    def only(self):
        [row] = self.deliveries()
        return row


@pytest.fixture
def db(stack):
    smi_notifications.migrate(stack[0])
    return stack[0]


@pytest.fixture
def one(db):
    return Setup(db)


def test_e72_retries_keep_one_delivery_and_one_message(one):
    transport = ScriptedTransport(*results('connection_failed', 'server_deferred', 'accepted'))
    counts = [one.run(transport)]
    for _ in range(2):
        make_due(one.db)
        counts.append(one.run(transport))  # each run has a new `Delivery`, as after a restart
    assert [(count['attempted'], count['retried'], count['accepted'], count['waiting']) for count in counts] == [(1, 1, 0, 1), (1, 1, 0, 1), (1, 0, 1, 0)]
    assert len(set(transport.messages)) == 1 and one.only()['state'] == 'accepted' and one.only()['attempt_count'] == 3
    assert [(row['number'], row['state'], row['code']) for row in one.attempts()] == [(1, 'finished', 'connection_failed'), (2, 'finished', 'server_deferred'), (3, 'finished', 'accepted')]
    assert one.run(transport)['attempted'] == 0 and len(transport.calls) == 3


def test_e73_the_wait_doubles_to_its_limit(db):
    setup = Setup(db, max_attempts=5)
    waits = []
    for _ in range(4):
        setup.run(ScriptedTransport(*results('server_deferred')))
        [attempt] = rows(db, 'SELECT finished_at FROM notification_attempts ORDER BY number DESC LIMIT 1')
        waits.append((setup.only()['next_attempt_at'] - attempt['finished_at']).total_seconds())
        assert setup.only()['state'] == 'waiting' and setup.only()['reason'] == 'server_deferred'
        make_due(db)
    result = setup.run(ScriptedTransport(*results('server_deferred')))
    assert waits == [60, 120, 200, 200] and result['failed'] == 1
    assert (setup.only()['state'], setup.only()['reason'], setup.only()['attempt_count']) == ('failed', 'attempt_limit_reached', 5)


def test_e74_one_attempt_is_the_limit(db):
    setup = Setup(db, max_attempts=1)
    setup.run(ScriptedTransport(*results('connection_failed')))
    assert (setup.only()['state'], setup.only()['reason'], len(setup.attempts())) == ('failed', 'attempt_limit_reached', 1)


@pytest.mark.parametrize(('name', 'state'), [('accepted', 'accepted'), ('message_refused', 'failed'), ('recipient_refused', 'failed'), ('sender_refused', 'failed'),
                                             ('protocol_unsupported', 'failed'), ('acceptance_unknown', 'uncertain')])
def test_e86_e91_a_terminal_result_is_never_tried_again(name, state, one):
    kept = table_texts(one.db, *EVENT_TABLES)
    transport = ScriptedTransport(*results(name))
    one.run(transport)
    finished = one.only()
    assert (finished['state'], finished['reason'], finished['next_attempt_at']) == (state, name, None) and finished['finished_at'] is not None
    assert table_texts(one.db, *EVENT_TABLES) == kept
    for _ in range(10):
        one.owner.sync(RUNTIME, limit=10)
        one.run(transport)
    activate(notifications(one.db, settings=channel(port=1)), version=1)
    run_due(delivery(one.db, transport, settings=channel(port=1)))
    assert len(transport.calls) == 1 and one.only() == finished


# Crashes.

def child(one, point: str, *, port: int = 0, certificate: str = '-') -> None:
    process = subprocess.run([sys.executable, str(Path(__file__).parent / 's29_child.py'), one.db.schema, point, str(port), certificate],
                             capture_output=True, text=True, timeout=60)
    assert process.returncode == -signal.SIGKILL and process.stdout == 'ready\n', process.stderr[-300:]


def test_e75_e211_a_process_that_ends_before_the_dispatch(one):
    child(one, 'prepared')
    assert one.only()['state'] == 'sending' and one.attempts()[0]['state'] == 'prepared'
    assert one.owner.channel_status()['counts']['sending'] == 1
    transport = ScriptedTransport(*results('accepted'))
    result = one.run(transport)
    assert (result['attempted'], result['retried'], result['waiting']) == (0, 1, 1) and one.only()['reason'] == 'interrupted_before_dispatch'
    make_due(one.db)
    assert one.run(transport)['accepted'] == 1 and [row['code'] for row in one.attempts()] == ['interrupted_before_dispatch', 'accepted']


def test_e76_a_process_that_ends_after_the_dispatch(one, tmp_path):
    certificate = make_certificate(tmp_path / 'stub')
    with StubSmtpServer(certificate=certificate) as server:
        child(one, 'dispatched', port=server.port, certificate=str(certificate))
    assert len(server.contents) == 1 and one.attempts()[0]['state'] == 'dispatched'
    transport = ScriptedTransport(*results('accepted'))
    assert one.run(transport)['uncertain'] == 1
    for _ in range(10):
        make_due(one.db)
        one.run(transport)
    assert (one.only()['state'], one.only()['reason'], transport.calls) == ('uncertain', 'interrupted_after_dispatch', [])


@pytest.mark.parametrize('point', ['prepared', 'dispatched'])
@pytest.mark.parametrize('change', ['disable', 'file', 'removed', 'recipient'])
def test_e212_an_interrupted_attempt_ends_in_each_channel_state(point, change, one):
    child(one, point)
    settings = one.settings
    if change == 'disable':
        disable(one.owner, version=1)
    elif change == 'recipient':
        settings = channel(recipient='second@example.invalid')
        activate(notifications(one.db, settings=settings), version=1)
    else:
        settings = channel(port=1) if change == 'file' else ChannelSettings()
    transport = ScriptedTransport(*results('accepted'))
    one.run(transport, settings=settings)
    cancelled = {'disable': 'recipient_disabled', 'recipient': 'recipient_replaced'}
    expected = ('uncertain', 'interrupted_after_dispatch') if point == 'dispatched' else \
        ('cancelled', cancelled[change]) if change in cancelled else ('waiting', 'interrupted_before_dispatch')
    assert (one.only()['state'], one.only()['reason']) == expected and transport.calls == [] and one.only()['attempt_count'] == 1


def test_e77_a_result_that_is_not_committed_is_uncertain(one, monkeypatch):
    def lost(*_args):
        raise psycopg.OperationalError('connection lost')
    with monkeypatch.context() as patched:
        patched.setattr(Delivery, '_finish', lost)
        with pytest.raises(psycopg.OperationalError):
            one.run(ScriptedTransport(*results('accepted')))
    transport = ScriptedTransport(*results('accepted'))
    assert one.run(transport)['uncertain'] == 1 and transport.calls == [] and one.only()['state'] == 'uncertain'


# The send lock.

class Blocking:
    """A transport that waits for the test at its dispatch."""

    def __init__(self, result, *, before: bool = False):
        self.entered, self.release, self.result, self.before, self.refused = threading.Event(), threading.Event(), result, before, False

    def send(self, message, *, endpoint, credential, on_dispatch):
        if not self.before:
            on_dispatch()
        self.entered.set()
        assert self.release.wait(30)
        if self.before:
            self.refused = True  # stays when the dispatch raises
            on_dispatch()
            self.refused = False
        return self.result


class Background:
    def __init__(self, call):
        self.result = None

        def run():
            self.result = call()
        self.thread = threading.Thread(target=run)
        self.thread.start()

    def join(self):
        self.thread.join(30)
        assert not self.thread.is_alive()
        return self.result


def test_e78_one_process_sends_at_a_time(one):
    transport = Blocking(*results('accepted'))
    first = Background(lambda: one.run(transport))
    assert transport.entered.wait(30)
    other = ScriptedTransport(*results('accepted'))
    second = one.run(other)
    assert (second['attempted'], second['reason'], other.calls) == (0, 'delivery_busy', [])
    transport.release.set()
    assert first.join()['accepted'] == 1


def lose_lock(db) -> None:
    """End the session that holds the send lock, as a lost connection does."""
    ended = rows(db, "SELECT pg_terminate_backend(l.pid) AS ended FROM pg_locks l WHERE l.locktype='advisory' AND l.granted AND "
                     "((l.classid::bigint<<32)|l.objid::bigint)=hashtextextended('notification-send:local',0)")
    assert ended == [{'ended': True}]


@pytest.mark.parametrize('resolved', [True, False])
def test_e79_a_process_without_the_lock_sends_no_message(resolved, one):
    transport = Blocking(*results('accepted'), before=True)
    first = Background(lambda: one.run(transport))
    assert transport.entered.wait(30)
    lose_lock(one.db)
    if resolved:
        assert one.run(ScriptedTransport(*results('accepted')))['retried'] == 1
    transport.release.set()
    result = first.join()
    assert transport.refused and (result['attempted'], result['accepted'], result['uncertain']) == (1, 0, 0)
    assert (one.only()['state'], one.only()['reason']) == ('waiting', 'interrupted_before_dispatch' if resolved else 'connection_failed')


def test_e80_a_late_result_does_not_change_a_resolved_attempt(one):
    transport = Blocking(*results('accepted'))
    first = Background(lambda: one.run(transport))
    assert transport.entered.wait(30)
    lose_lock(one.db)
    assert one.run(ScriptedTransport(*results('accepted')))['uncertain'] == 1
    transport.release.set()
    assert first.join()['accepted'] == 0 and (one.only()['state'], one.only()['reason']) == ('uncertain', 'interrupted_after_dispatch')


def test_e85_no_transaction_is_open_during_the_transport_call(one):
    seen = []

    def look(on_dispatch):
        for step in (lambda: None, on_dispatch):
            step()
            seen.append(rows(one.db, "SELECT count(*) FILTER (WHERE a.state<>'idle') AS open,count(*) FILTER (WHERE l.locktype<>'advisory') AS other FROM pg_locks l "
                                     "JOIN pg_stat_activity a ON a.pid=l.pid WHERE l.pid IN (SELECT pid FROM pg_locks WHERE locktype='advisory' AND "
                                     "((classid::bigint<<32)|objid::bigint)=hashtextextended('notification-send:local',0))")[0])
            assert rows(one.db, "SELECT count(*) AS n FROM pg_locks WHERE relation IN ('notification_deliveries'::regclass,'notification_attempts'::regclass) "
                                'AND pid<>pg_backend_pid()') == [{'n': 0}]
        return results('accepted')[0]
    assert one.run(ScriptedTransport(look))['accepted'] == 1 and seen == [{'open': 0, 'other': 0}] * 2


@pytest.mark.parametrize(('name', 'state', 'reason'), [('accepted', 'accepted', 'accepted'), ('server_deferred', 'cancelled', 'recipient_disabled'),
                                                       ('acceptance_unknown', 'uncertain', 'acceptance_unknown')])
def test_e44_a_disable_during_an_attempt(name, state, reason, one):
    transport = Blocking(*results(name))
    first = Background(lambda: one.run(transport))
    assert transport.entered.wait(30)
    disable(one.owner, version=1)
    assert one.only()['state'] == 'sending'
    transport.release.set()
    first.join()
    assert (one.only()['state'], one.only()['reason']) == (state, reason)


def test_e200_other_operations_finish_during_a_transport_call(db):
    setup = Setup(db, 2)
    setup.run(ScriptedTransport(*results('message_refused')), settings=setup.settings)
    refused = setup.deliveries()[0]
    setup.add(1)
    transport = Blocking(*results('accepted'))
    first = Background(lambda: setup.run(transport))
    assert transport.entered.wait(30)
    event = setup.port.refs[0]['event_id']
    setup.owner.sync(RUNTIME, limit=10)
    setup.owner.purge(RUNTIME, limit=10)
    setup.owner.mark_read(event, HUMAN, state='read', request_id=str(uuid.uuid4()))
    assert setup.owner.reissue(str(refused['id']), HUMAN, request_id=str(uuid.uuid4()))['number'] == 1
    disable(setup.owner, version=1)
    assert setup.owner.channel_status()['counts']['sending'] == 1 and setup.owner.detail(event) and setup.owner.states([event])
    assert first.thread.is_alive()
    transport.release.set()
    assert first.join()['accepted'] == 1


def test_e200_the_locks_of_two_workspaces_are_different(db):
    names = [name(workspace) for workspace in ('local', 'other') for name in (delivery_module.send_lock_name, store.command_lock_name)]
    keys = {rows(db, 'SELECT hashtextextended(%s,0) AS key', name)[0]['key'] for name in names}
    assert len(keys) == 4


# Bounds.

def test_e81_the_batch_takes_the_oldest_due_first(db):
    setup = Setup(db, 30)
    expected = []
    for index, row in enumerate(sorted(setup.deliveries(), key=lambda row: str(row['id']))):
        # The producer of the time is `Delivery.run_due`; three deliveries share each time, so the ID decides.
        sql(db, "UPDATE notification_deliveries SET next_attempt_at='2026-09-01T00:00:00Z'::timestamptz+%s WHERE id=%s", timedelta(minutes=index // 3), row['id'])
        expected.append(row['message_id'].encode())
    transport = ScriptedTransport(*results('accepted'))
    result = setup.run(transport)
    assert (result['attempted'], result['waiting'], result['reason']) == (10, 20, None)
    assert [next(line for line in message.splitlines() if line.startswith(b'Message-ID: '))[12:] for message in transport.messages] == expected[:10]


def test_e82_e195_no_attempt_starts_without_its_time(db):
    setup = Setup(db, timeout_seconds=10)
    transport = ScriptedTransport(*results('accepted'))
    result = setup.run(transport, seconds=5)
    assert (result['attempted'], result['waiting'], result['next_due']) == (0, 1, setup.only()['next_attempt_at'].astimezone(UTC).isoformat())
    assert setup.only()['state'] == 'waiting' and setup.attempts() == []
    assert [setup.run(transport, seconds=seconds)['attempted'] for seconds in (10.9, 11)] == [0, 1]


@pytest.mark.parametrize('hours', [-1, 1])
def test_e83_the_due_test_uses_database_time(hours, one, verification_clock, monkeypatch):
    sql(one.db, "UPDATE notification_deliveries SET next_attempt_at=now()+interval '30 seconds'")

    class Shifted(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.now(tz) + timedelta(hours=hours)
    for module in (delivery_module, store):
        monkeypatch.setattr(module, 'datetime', Shifted, raising=False)
    transport = ScriptedTransport(*results('accepted'))
    assert one.run(transport)['attempted'] == 0 and transport.calls == []


@pytest.mark.parametrize('name', ['authentication_refused', 'protocol_unsupported'])
def test_e84_a_refused_login_ends_the_call(name, db):
    setup = Setup(db, 3)
    transport = ScriptedTransport(*results(name))
    result = setup.run(transport)
    assert (result['attempted'], result['reason']) == (1, name) and sorted(row['attempt_count'] for row in setup.deliveries()) == [0, 0, 1]


def test_e222_the_count_of_refused_logins_is_finite(db):
    setup = Setup(db, 30, max_attempts=5)
    transport = ScriptedTransport(*results('authentication_refused'))
    for turn in range(150):
        make_due(db)
        assert setup.run(transport)['attempted'] == 1, turn
    make_due(db)
    assert setup.run(transport)['attempted'] == 0 and len(transport.calls) == 150
    assert {(row['state'], row['reason'], row['attempt_count']) for row in setup.deliveries()} == {('failed', 'attempt_limit_reached', 5)}


def test_e222_a_disable_stops_the_logins(db):
    setup = Setup(db, 3)
    transport = ScriptedTransport(*results('authentication_refused'))
    setup.run(transport)
    disable(setup.owner, version=1)
    make_due(db)
    result = setup.run(transport)
    assert (result['attempted'], result['reason'], result['next_due']) == (0, 'disabled', None) and len(transport.calls) == 1


def test_e196_a_long_stop_sends_in_bounded_turns(db):
    setup = Setup(db, 200)
    transport = ScriptedTransport(*results('accepted'))
    counts = []
    while (result := setup.run(transport))['attempted']:
        counts.append(result['attempted'])
    assert counts == [10] * 20 and len(set(transport.messages)) == 200


def test_e206_waiting_deliveries_with_a_damaged_time(db):
    setup = Setup(db, 3)
    identities = {}
    for row, value in zip(setup.deliveries(), (None, '-infinity', 'infinity'), strict=True):
        sql(db, 'UPDATE notification_deliveries SET next_attempt_at=%s WHERE id=%s', value, row['id'])  # the producer is `Delivery.run_due`
        identities[row['message_id'].encode()] = value
    transport = ScriptedTransport(*results('accepted'))
    result = setup.run(transport)
    order = [next(value for key, value in identities.items() if key in message) for message in transport.messages]
    assert order == [None, '-infinity'] and (result['waiting'], result['next_due']) == (1, None)


# The channel and the pinned versions.

@pytest.mark.parametrize('change', ['not_configured', 'disabled', 'configuration_changed', 'channel_route_disabled', 'channel_credential_missing'])
def test_e46_e102_no_attempt_starts_in_another_state(change, one):
    settings, options = one.settings, {}
    if change == 'disabled':
        disable(one.owner, version=1)
        one.add(1)
    elif change == 'channel_credential_missing':
        options['credential'] = None
    else:
        settings = {'not_configured': ChannelSettings(), 'configuration_changed': channel(host='other.example.invalid'), 'channel_route_disabled': channel(enabled=False)}[change]
    before = one.deliveries()
    transport = ScriptedTransport(*results('accepted'))
    result = one.run(transport, settings=settings, **options)
    assert (result['attempted'], result['reason'], transport.calls) == (0, change, []) and one.deliveries() == before
    late = reference(database_now(one.db) + timedelta(hours=1))
    one.port.refs.append(late)
    assert notifications(one.db, ports={'task_completion': one.port}, settings=settings).sync(RUNTIME, limit=10)['registered'] == 1
    # The registration reads the stored version, not the running file: version 1 stays active except after the disable.
    found = rows(one.db, 'SELECT e.email_disposition,d.preference_version FROM notification_events e LEFT JOIN notification_deliveries d ON d.event_id=e.id '
                         'WHERE e.owner_event_id=%s', late['event_id'])
    assert found == [{'email_disposition': 'channel_inactive', 'preference_version': None} if change == 'disabled' else {'email_disposition': 'planned', 'preference_version': 1}]


def test_not_activated_and_the_authority_of_a_run(db):
    transport = ScriptedTransport(*results('accepted'))
    assert run_due(delivery(db, transport))['reason'] == 'not_activated'
    for actor in (HUMAN, ActorContext('local', 'other-runtime', 'automation'), ActorContext('other', 'local-runtime', 'automation')):
        with pytest.raises(EvidenceError) as refused:
            delivery(db, transport).run_due(actor, deadline=100, now=lambda: 0)
        assert refused.value.code == 'workspace_access_denied'


@pytest.mark.parametrize('credential', [None, '', 'a\r\nb', ' ', 'é', 'x' * 4097, 7])
def test_e186_an_unusable_credential_blocks_the_provider_mode(credential, one):
    transport = ScriptedTransport(*results('accepted'))
    assert one.run(transport, credential=credential)['reason'] == 'channel_credential_missing' and transport.calls == [] and one.attempts() == []


@pytest.mark.parametrize('credential', ['!', '~' * 4096], ids=len)
def test_e186_a_credential_at_its_limits_is_used(credential, one):
    transport = ScriptedTransport(*results('accepted'))
    assert one.run(transport, credential=credential)['accepted'] == 1 and transport.calls[0]['credential'] == credential


def test_e186_the_simulated_mode_needs_no_credential(db):
    setup = Setup(db, mode='simulated')
    assert setup.run(None, credential=None)['accepted'] == 1 and setup.attempts()[0]['receipt'] == {'point': 'content', 'reply_code': None, 'simulated': True}


def test_e50_e51_a_retry_keeps_its_pinned_content_and_takes_the_new_server(one, monkeypatch):
    transport = ScriptedTransport(*results('server_deferred', 'accepted'))
    one.run(transport)
    monkeypatch.setitem(template.TEMPLATES, 'source-free-outcome-v2', lambda document, facts: b'other\r\n')
    monkeypatch.setattr(store, 'TEMPLATE_VERSION', 'source-free-outcome-v2')
    settings = channel(language='ko', link_base='https://review.example.invalid', sender='alerts@new.example.invalid', host='new-mail.example.invalid', port=2525,
                       username='new-user', timeout_seconds=99)
    activate(notifications(one.db, settings=settings), version=1)
    make_due(one.db)
    one.run(transport, settings=settings)
    first, second = transport.calls
    assert first['message'] == second['message'] and one.only()['state'] == 'accepted'
    endpoint = second['endpoint']
    assert (endpoint.host, endpoint.port, endpoint.username, endpoint.timeout_seconds) == ('new-mail.example.invalid', 2525, 'new-user', 10)


DAMAGE = {
    'digest': "UPDATE notification_deliveries SET body_digest='0'", 'template': "UPDATE notification_deliveries SET template_version='gone-v0'",
    'document object': "UPDATE notification_preferences SET document='{}'", 'document number': "UPDATE notification_preferences SET document='7'",
    'sender': ('sender', 'a@example.invalid\r\nBcc: x@example.invalid'), 'recipient': ('recipient', 'a@b@c'), 'link': ('link_base', 'javascript:x'),
    'language': ('language', 'fr'), 'timeout': ('timeout_seconds', '9' * 5000), 'long timeout': ('timeout_seconds', '9' * 4000), 'attempts': ('max_attempts', 0),
    'event time': "UPDATE notification_events SET event_created_at='infinity'", 'delivery time': "UPDATE notification_deliveries SET created_at='infinity'",
}


@pytest.mark.parametrize('damage', DAMAGE)
def test_e54_e207_a_message_that_cannot_be_made_again_is_not_sent(damage, one):
    # The producers of the rows are `configure_channel`, `sync` and `reissue`. The current version stays readable: only the pinned one is damaged.
    activate(notifications(one.db, settings=channel(port=1)), version=1)
    change = DAMAGE[damage]
    if isinstance(change, tuple):
        value = change[1] if change[0] == 'timeout_seconds' else json.dumps(change[1])
        sql(one.db, 'UPDATE notification_preferences SET document=document||%s::jsonb WHERE version=1', f'{{"{change[0]}": {value}}}')
    else:
        sql(one.db, change + (' WHERE version=1' if 'preferences' in change else ''))
    transport = ScriptedTransport(*results('accepted'))
    result = one.run(transport, settings=channel(port=1))
    assert (one.only()['state'], one.only()['reason']) == ('failed', 'message_refused')
    assert (result['attempted'], result['failed'], one.attempts(), transport.calls) == (0, 1, [], [])


def test_e213_an_event_of_a_template_that_is_not_installed_can_be_sent_again(one, monkeypatch):
    with monkeypatch.context() as patched:
        patched.delitem(template.TEMPLATES, 'source-free-outcome-v1')
        one.run(ScriptedTransport(*results('accepted')))
    assert one.only()['reason'] == 'message_refused'
    assert one.owner.reissue(str(one.only()['id']), HUMAN, request_id=str(uuid.uuid4()))['number'] == 1


# Transport failures.

@pytest.mark.parametrize('error', [UnicodeEncodeError('ascii', 'x', 0, 1, 'x'), smtplib.SMTPException('x'), ssl.SSLError('x'), ValueError('x'), RecursionError('x'),
                                   MemoryError('x'), KeyError('x')], ids=lambda error: type(error).__name__)
@pytest.mark.parametrize('dispatches', [True, False])
def test_e183_a_transport_that_raises(error, dispatches, one):
    result = one.run(ScriptedTransport(error, dispatches=dispatches))
    expected = ('uncertain', 'acceptance_unknown') if dispatches else ('waiting', 'connection_failed')
    assert (one.only()['state'], one.only()['reason']) == expected and result['reason'] is None
    [attempt] = one.attempts()
    assert (attempt['state'], attempt['code']) == ('finished', expected[1])


def test_e174_a_certain_failure_after_the_dispatch_waits_for_a_retry(one):
    def closed(on_dispatch):
        on_dispatch()
        return results('connection_failed')[0]
    one.run(ScriptedTransport(closed))
    [attempt] = one.attempts()
    assert (attempt['state'], attempt['code']) == ('finished', 'connection_failed') and attempt['dispatched_at'] is not None and one.only()['state'] == 'waiting'


def test_e214_the_korean_message_at_the_server(db, tmp_path):
    from smi_notifications import SmtpTransport
    from s29_support import trusting
    setup = Setup(db, language='ko')
    certificate = make_certificate(tmp_path / 'stub')
    with StubSmtpServer(certificate=certificate) as server:
        sender = SmtpTransport(ssl_context=trusting(certificate))

        class ToStub:
            def send(self, message, *, endpoint, credential, on_dispatch):
                return sender.send(message, endpoint=server.endpoint(), credential=credential, on_dispatch=on_dispatch)
        assert setup.run(ToStub())['accepted'] == 1
    [content] = server.contents
    assert content.isascii() and b'\n' not in content.replace(b'\r\n', b'') and b'\r' not in content.replace(b'\r\n', b'')
    head = content.split(b'\r\n\r\n', 1)[0]
    assert b'\r\nSubject: =?utf-8?' in b'\r\n' + head and b'Content-Transfer-Encoding: base64' in head
    [date] = [line for line in head.split(b'\r\n') if line.startswith(b'Date: ')]
    assert date.endswith(b' +0000')
    parsed = message_from_bytes(content, policy=default)
    assert re.search('[가-힣]', parsed['Subject']) and '이 메시지에는 원본 근거가 없습니다.' in parsed.get_content()
    envelope = [line.strip() for line in server.lines if line.startswith((b'MAIL', b'RCPT'))]
    assert envelope == [b'MAIL FROM:<%s>' % CHANNEL['sender'].encode(), b'RCPT TO:<%s>' % CHANNEL['recipient'].encode()]


def test_e5_e187_no_secret_is_stored_or_shown(one, tmp_path, caplog):
    certificate = make_certificate(tmp_path / 'stub')
    from smi_notifications import SmtpTransport
    from s29_support import trusting
    with StubSmtpServer(certificate=certificate) as server:
        sender = SmtpTransport(ssl_context=trusting(certificate))

        class ToStub:
            def send(self, message, *, endpoint, credential, on_dispatch):
                return sender.send(message, endpoint=server.endpoint(), credential=credential, on_dispatch=on_dispatch)
        one.run(ToStub())
    assert one.only()['state'] == 'accepted' and len(server.contents) == 1
    texts = {table: ' '.join(found) for table, found in table_texts(one.db, 'notification_deliveries', 'notification_attempts', *EVENT_TABLES).items()}
    for secret in ('secret-queue', CREDENTIAL):
        assert all(secret not in text for text in texts.values()) and secret not in caplog.text
    for address in (CHANNEL['sender'], CHANNEL['recipient']):
        assert [table for table, text in texts.items() if address in text] == ['notification_preferences'] and address not in caplog.text
    runner = delivery(one.db, None)
    for value in (repr(runner), str(runner), repr(one.settings), str(one.settings), repr(one.owner)):
        assert not any(secret in value for secret in (CHANNEL['sender'], CHANNEL['recipient'], CHANNEL['host'], CHANNEL['username'], CREDENTIAL)), value
    with pytest.raises(TypeError):
        pickle.dumps(runner)
