"""The inbox and channel commands NC1 to NC3 through the API (S29 AC14)."""

from __future__ import annotations

import json
import socket
import threading
import uuid
from dataclasses import replace

import pytest

from decisions_support import served
from s29_support import (NOTIFICATION_TABLES, OWNER_KINDS, Api, ChannelSettings, activate, channel, command, delivery, disable, finished_task, inbox_app, listed,
                         migrate_pages, move_frontier, notifications, one_alert_of_each_kind, read, registered, results, rows, run_due, ScriptedTransport, sent,
                         sql, table_texts, task_app)
from smi_notifications import Notifications, codes
from smi_review.app import ReviewApp
from smi_review.inbox_reads import n1_fault

UNKNOWN = '00000000-0000-4000-8000-000000000029'
CHANNEL_PATH = '/notifications/channel'


@pytest.fixture
def app(stack, tmp_path) -> ReviewApp:
    """One finished task with a channel that is not active."""
    finished_task(stack, tmp_path)
    migrate_pages(stack[0])
    return inbox_app(task_app(stack[0]))


def digest(app) -> str:
    return app.notifications.channel.configuration_digest


def body_of(action: str, app, version: int) -> dict:
    return {'action': action, 'configuration_digest': digest(app), 'expected_version': version}


def paths(app) -> dict[str, tuple[str, dict]]:
    """One accepted command of each route for an application with one uncertain delivery and version 1."""
    [item] = listed(app)
    return {'NC1': (f"/inbox/{item['event_id']}/attention", {'state': 'read'}), 'NC2': (CHANNEL_PATH, body_of('disable', app, 1)),
            'NC3': (f"/notifications/deliveries/{item['email']['delivery_id']}/reissue", {})}


@pytest.fixture
def uncertain(app) -> ReviewApp:
    assert len(sent(app, 'acceptance_unknown')) == 1
    return app


def refusal(answer) -> tuple:
    status, body = answer
    return status, body['error']['code'], body['error']['reason'], body['error']['retry_kind']


def test_e37_e48_e227_the_channel_commands(app):
    status, body = command(app, CHANNEL_PATH, body_of('activate', app, 0))
    [version] = rows(app.inbox.db, 'SELECT version,state,frontier_at,recorded_at,recorded_by FROM notification_preferences')
    assert status == 200 and body['content_state'] == 'source_free' and body['receipt'] == body['data']
    assert set(body['data']) == {'status', 'version', 'state', 'frontier_at'}
    assert (body['data']['status'], body['data']['version'], body['data']['state']) == ('recorded', 1, 'active')
    assert version['frontier_at'] == version['recorded_at'] and version['recorded_by'] == app.actor.actor_id
    data = read(app, CHANNEL_PATH)['data']
    assert (data['state'], data['frontier_at']) == ('active', body['data']['frontier_at'])
    assert refusal(command(app, CHANNEL_PATH, body_of('activate', app, 0))) == (409, 'conflict', 'channel_version_changed', 'new-human-request')
    assert command(app, CHANNEL_PATH, body_of('activate', app, 1))[1]['data']['status'] == 'unchanged'
    assert command(app, CHANNEL_PATH, body_of('disable', app, 1))[1]['data'] | {'frontier_at': None} == {'status': 'recorded', 'version': 2, 'state': 'disabled', 'frontier_at': None}
    assert refusal(command(app, CHANNEL_PATH, body_of('disable', app, 2)))[2] == 'channel_not_active'


def both(*calls) -> list:
    """Run two calls at the same time and return their answers."""
    barrier, answers = threading.Barrier(len(calls)), []

    def run(call):
        barrier.wait(10)
        answers.append(call())
    threads = [threading.Thread(target=run, args=(call,)) for call in calls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert len(answers) == len(calls)
    return answers


@pytest.mark.parametrize('_round', range(3))
def test_e48_two_activations_at_the_same_time(_round, app):
    other = inbox_app(app, settings=channel(timeout_seconds=7))
    activate(notifications(app.inbox.db))
    payloads = [body_of('activate', other, 1), body_of('disable', app, 1)]
    answers = both(*(lambda payload=payload: command(other, CHANNEL_PATH, payload) for payload in payloads))
    assert sorted(status for status, _ in answers) == [200, 409]
    assert [refusal(answer)[2] for answer in answers if answer[0] == 409] == ['channel_version_changed']
    assert [row['version'] for row in rows(app.inbox.db, 'SELECT version FROM notification_preferences ORDER BY version')] == [1, 2]


@pytest.mark.parametrize('name', ['NC1', 'NC2', 'NC3'])
def test_e127_two_equal_requests_at_the_same_time(name, uncertain):
    path, payload = paths(uncertain)[name]
    identity = str(uuid.uuid4())
    answers = both(*[lambda: command(uncertain, path, payload, request_id=identity)] * 2)
    assert [status for status, _ in answers] == [200, 200]
    receipts = [body['data'] for _, body in answers]
    assert sorted(receipt.pop('status') for receipt in receipts) == ['duplicate', 'recorded'] and receipts[0] == receipts[1]
    assert rows(uncertain.inbox.db, 'SELECT count(*) AS n FROM notification_requests WHERE request_id=%s', identity) == [{'n': 1}]


def test_e87_e93_send_again(uncertain):
    path, payload = paths(uncertain)['NC3']
    status, body = command(uncertain, path, payload)
    original = path.split('/')[3]
    assert status == 200 and set(body['data']) == {'status', 'delivery_id', 'original_id', 'number', 'message_id'}
    assert (body['data']['status'], body['data']['original_id'], body['data']['number']) == ('recorded', original, 1)
    event = read(uncertain, f"/inbox/{listed(uncertain)[0]['event_id']}")['data']
    first, second = event['deliveries']
    assert (first['state'], second['state'], second['requested_by']) == ('uncertain', 'waiting', uncertain.actor.actor_id)
    assert first['message_id'] != second['message_id'] == body['data']['message_id'] and second['delivery_id'] == body['data']['delivery_id']
    assert refusal(command(uncertain, path, {})) == (409, 'conflict', 'delivery_not_reissuable', 'new-human-request')
    for settings in (channel(enabled=False), channel(port=1), ChannelSettings()):
        assert refusal(command(inbox_app(uncertain, settings=settings), path, {}))[2] == 'channel_not_active'
    disable(notifications(uncertain.inbox.db), version=1)
    assert refusal(command(uncertain, path, {}))[2] == 'channel_not_active'


def test_the_limit_of_reissues(app):
    limited = inbox_app(app, settings=channel(max_reissues=1))
    sent(limited, 'acceptance_unknown')
    path, _ = paths(limited)['NC3']
    status, body = command(limited, path, {})
    assert status == 200
    run_due(delivery(app.inbox.db, ScriptedTransport(*results('acceptance_unknown')), settings=limited.notifications.channel))
    again = f"/notifications/deliveries/{body['data']['delivery_id']}/reissue"
    assert refusal(command(limited, again, {})) == (409, 'conflict', 'reissue_limit_reached', 'new-human-request')


def test_e94_e95_attention(app):
    [item] = listed(app)
    path = f"/inbox/{item['event_id']}/attention"
    first = str(uuid.uuid4())
    status, body = command(app, path, {'state': 'read'}, request_id=first)
    assert status == 200 and set(body['data']) == {'status', 'event_id', 'attention'} and body['data']['event_id'] == item['event_id']
    assert body['data']['status'] == 'recorded' and body['data']['attention'] == listed(app)[0]['attention'] and body['data']['attention']['state'] == 'read'
    assert command(app, path, {'state': 'read'})[1]['data']['status'] == 'unchanged'
    assert command(app, path, {'state': 'unread'})[1]['data']['attention']['state'] == 'unread'
    repeated = command(app, path, {'state': 'read'}, request_id=first)
    assert repeated[0] == 200 and repeated[1]['data'] == {**body['data'], 'status': 'duplicate'}
    assert listed(app)[0]['attention']['state'] == 'unread'


def test_e96_attention_registers_an_event(app):
    db = app.inbox.db
    activate(notifications(db))
    move_frontier(db)
    [item] = listed(app)
    assert item['email']['disposition'] == 'not_registered'
    assert command(app, f"/inbox/{item['event_id']}/attention", {'state': 'read'})[0] == 200
    [after] = listed(app)
    assert (after['email']['disposition'], after['email']['state'], after['attention']['state']) == ('planned', 'waiting', 'read')
    assert registered(app)['registered'] == 0 and len(rows(db, 'SELECT id FROM notification_deliveries')) == 1


def test_attention_for_each_owner_kind(stack, tmp_path):
    finished_task(stack, tmp_path)
    app = inbox_app(one_alert_of_each_kind(stack, tmp_path)[1])
    for item in listed(app):
        upper = item['event_id'].upper()
        assert command(app, f'/inbox/{upper}/attention', {'state': 'read'})[1]['data']['event_id'] == item['event_id']
    assert {(item['owner_kind'], item['attention']['state']) for item in listed(app)} == {(kind, 'read') for kind in OWNER_KINDS}


def test_e122_e209_one_request_id_is_one_command(uncertain):
    db, commands = uncertain.inbox.db, paths(uncertain)
    changed = {'NC1': {'state': 'unread'}, 'NC2': {**commands['NC2'][1], 'configuration_digest': '0' * 64}}
    # NC2 is last, because NC3 needs an active channel.
    for name in ('NC1', 'NC3', 'NC2'):
        path, payload = commands[name]
        identity = str(uuid.uuid4())
        status, body = command(uncertain, path, payload, request_id=identity)
        assert (status, body['data']['status']) == (200, 'recorded'), name
        kept = table_texts(db, *NOTIFICATION_TABLES)
        assert command(uncertain, path, payload, request_id=identity)[1]['data'] == {**body['data'], 'status': 'duplicate'}
        others = [commands[other] for other in commands if other != name] + ([(path, changed[name])] if name in changed else [])
        for other_path, other_payload in others:
            assert refusal(command(uncertain, other_path, other_payload, request_id=identity)) == (409, 'conflict', 'notification_request_conflict', 'new-human-request')
        assert table_texts(db, *NOTIFICATION_TABLES) == kept


def test_e123_the_operator_setting(uncertain):
    commands = paths(uncertain)
    identity = str(uuid.uuid4())
    plain = inbox_app(uncertain, operator=False)
    assert command(uncertain, *commands['NC2'], request_id=identity)[0] == 200
    kept = table_texts(uncertain.inbox.db, *NOTIFICATION_TABLES)
    for name in ('NC2', 'NC3'):
        for payload in (commands[name][1], [], {'recipient': 'x'}):  # the authority comes before the payload
            assert refusal(command(plain, commands[name][0], payload, request_id=identity)) \
                == (503, 'configuration_required', 'notification_operator_required', 'configuration-required'), name
    assert table_texts(uncertain.inbox.db, *NOTIFICATION_TABLES) == kept
    assert command(plain, *commands['NC1'])[0] == 200  # attention needs no operator


BAD_VERSIONS = [2**63, 2_147_483_647, -1, True, 1.0, '1', None, [1], int('9' * 4000)]
BAD_DIGESTS = ['0' * 63, 'A' * 64, 'g' * 64, '0' * 65, '0' * 64 + '\n', 7, None, ['0' * 64], '٠' * 64]


def test_e124_e125_e221_payloads_of_another_form(uncertain, monkeypatch):
    commands = paths(uncertain)
    good = commands['NC2'][1]
    words = ['READ', 'read\x00', 'read ', '\ud800', '', None, 7, True, ['read'], {'read': 1}]
    bad = {'NC1': [{'state': word} for word in words] + [{}],
           'NC2': [{**good, 'action': word} for word in ['ACTIVATE', 'activate\x00', '\ud800', 'enable', None, 7, ['activate'], {}]]
           + [{**good, 'expected_version': value} for value in BAD_VERSIONS] + [{**good, 'configuration_digest': value} for value in BAD_DIGESTS]
           + [{key: value for key, value in good.items() if key != missing} for missing in good],
           'NC3': [{'delivery_id': UNKNOWN}]}
    kept = table_texts(uncertain.inbox.db, *NOTIFICATION_TABLES)
    statements = []
    real = Notifications._saved
    monkeypatch.setattr(Notifications, '_saved', lambda *args: statements.append(args) or real(*args))
    for name, payloads in bad.items():
        path, accepted = commands[name]
        extras = [{**accepted, key: 'x'} for key in ('recipient', 'sender', 'host', 'force')]
        for payload in [*payloads, *extras, [], 'text', None, 7]:
            raw = json.dumps({'request_id': str(uuid.uuid4()), 'payload': payload}).encode()
            status, body = Api(uncertain).post(path, raw=raw)
            assert (status, body['error']['code'], body['error']['reason']) == (400, 'invalid_request', 'invalid_notification_payload'), (name, str(payload)[:80])
        if name == 'NC2':  # E221: the shared body reader refuses an integer above the digit limit of Python before any route, with no reason
            raw = json.dumps({'request_id': str(uuid.uuid4()), 'payload': {**accepted, 'expected_version': 0}}).replace('"expected_version": 0', '"expected_version": ' + '9' * 5000)
            status, body = Api(uncertain).post(path, raw=raw.encode())
            assert (status, body['error']['code'], body['error']['reason']) == (400, 'invalid_request', None)
        for extra in ({'target': {}}, {'expected_head': 1}):
            status, _ = Api(uncertain).post(path, {'request_id': str(uuid.uuid4()), 'payload': accepted, **extra})
            assert status == 400
    assert statements == [] and table_texts(uncertain.inbox.db, *NOTIFICATION_TABLES) == kept


def test_the_check_order_and_an_unknown_target(uncertain):
    for form in (UNKNOWN, 'not-a-uuid', '%00', 'x' * 300):
        assert refusal(command(uncertain, f'/inbox/{form}/attention', {'state': 'read'})) == (404, 'not_found', 'inbox_event_not_found', 'same-read')
        assert refusal(command(uncertain, f'/notifications/deliveries/{form}/reissue', {})) == (404, 'not_found', 'delivery_not_found', 'same-read')
        assert refusal(command(uncertain, f'/inbox/{form}/attention', {'state': 'READ'}))[0] == 400


def test_a_failed_owner_is_unavailable(app, monkeypatch):
    def broken(*_args, **_options):
        raise OSError('gone')
    monkeypatch.setattr(app.alerts, 'event_item', broken)
    assert refusal(command(app, f'/inbox/{UNKNOWN}/attention', {'state': 'read'})) == (503, 'unavailable', None, 'unknown-external-response')


def test_e126_origin_token_and_method(uncertain):
    db, commands = uncertain.inbox.db, paths(uncertain)
    kept = table_texts(db, *NOTIFICATION_TABLES)
    with served(uncertain) as http:
        for name, (path, payload) in commands.items():
            document = {'request_id': str(uuid.uuid4()), 'payload': payload}
            assert http.post(path, document, headers={'Origin': 'https://other.example'})[0] == 403, name
            assert http.post(path, document, csrf=False)[0] == 403, name
        assert http.get(commands['NC1'][0])[0] == http.get(commands['NC3'][0])[0] == 405
        assert http.get('/notifications/deliveries')[0] == 404  # no such address
        assert table_texts(db, *NOTIFICATION_TABLES) == kept
        assert [http.post(path, {'request_id': str(uuid.uuid4()), 'payload': payload})[0] for path, payload in
                (commands['NC1'], commands['NC3'], commands['NC2'])] == [200, 200, 200]


def test_e128_no_command_opens_a_connection(uncertain, monkeypatch):
    commands = paths(uncertain)
    attempts = []

    def blocked(*args, **_options):
        attempts.append(args)
        raise AssertionError('a command opened a connection')
    monkeypatch.setattr(socket, 'create_connection', blocked)
    monkeypatch.setattr(socket.socket, 'connect', blocked)
    assert [command(uncertain, *commands[name])[0] for name in ('NC1', 'NC3', 'NC2')] == [200, 200, 200]
    assert command(uncertain, CHANNEL_PATH, body_of('activate', uncertain, 2))[0] == 200 and attempts == []


def test_e129_a_database_without_the_tables(app):
    db = app.inbox.db
    [item] = listed(app)
    sql(db, 'DROP TABLE ' + ','.join(NOTIFICATION_TABLES) + ' CASCADE')
    for path, payload in ((f"/inbox/{item['event_id']}/attention", {'state': 'read'}), (CHANNEL_PATH, body_of('activate', app, 0)),
                          (f'/notifications/deliveries/{UNKNOWN}/reissue', {})):
        assert refusal(command(app, path, payload)) == (503, 'unavailable', None, 'unknown-external-response')
    assert not {row['t'] for row in rows(db, 'SELECT tablename AS t FROM pg_tables WHERE schemaname=current_schema()')} & set(NOTIFICATION_TABLES)


@pytest.mark.parametrize('settings,reasons', [
    ({'enabled': False}, 'channel_route_disabled'), ({'authorized': False}, 'channel_operation_unauthorized'), ({'credential': False}, 'channel_credential_missing'),
    ({'cost_scope': True}, 'channel_cost_accounting_uninstalled')])
def test_e172_e173_a_blocked_channel_is_not_activated(settings, reasons, app):
    ready = app.notifications.channel
    names = {'enabled': 'route_enabled', 'authorized': 'operation_authorized', 'credential': 'credential_available', 'cost_scope': 'cost_scope'}
    [(key, value)] = settings.items()
    blocked = inbox_app(app, settings=replace(ready, **{names[key]: value}))
    assert refusal(command(blocked, CHANNEL_PATH, body_of('activate', blocked, 0))) == (409, 'conflict', reasons, 'new-human-request')
    assert rows(app.inbox.db, 'SELECT version FROM notification_preferences') == []
    registered(app)
    assert command(app, CHANNEL_PATH, body_of('activate', app, 0))[1]['data']['version'] == 1
    registered(app)
    assert rows(app.inbox.db, 'SELECT id FROM notification_deliveries') == []
    assert refusal(command(blocked, CHANNEL_PATH, body_of('activate', blocked, 1)))[2] == reasons
    assert read(app, CHANNEL_PATH)['data']['version'] == 1


def test_a_channel_without_a_file(app):
    unset = inbox_app(app, settings=ChannelSettings())
    payload = {'action': 'activate', 'configuration_digest': '0' * 64, 'expected_version': 0}
    assert refusal(command(unset, CHANNEL_PATH, payload)) == (409, 'conflict', 'channel_not_configured', 'new-human-request')
    assert refusal(command(app, CHANNEL_PATH, payload))[2] == 'channel_configuration_changed'


@pytest.mark.parametrize('damaged', ['7', '[]', '{"version":' + '9' * 5000 + ',"number":' + '9' * 5000 + ',"attention":{"state":"READ"}}'])
def test_e208_a_damaged_receipt(damaged, uncertain):
    db, commands = uncertain.inbox.db, paths(uncertain)
    identities = {name: str(uuid.uuid4()) for name in commands}
    saved = {name: command(uncertain, *commands[name], request_id=identities[name])[1]['data'] for name in ('NC1', 'NC3', 'NC2')}
    # The producer of the receipt is the command itself.
    sql(db, 'UPDATE notification_requests SET receipt=%s::jsonb', damaged)
    kept = table_texts(db, *NOTIFICATION_TABLES)
    for name, receipt in saved.items():
        status, body = command(uncertain, *commands[name], request_id=identities[name])
        assert status == 200 and body['data'] == {**receipt, 'status': 'duplicate'}, name
    assert table_texts(db, *NOTIFICATION_TABLES) == kept


LONG = 'x' * 1_100_000
KEY = 'a' * 64
# Values that no command writes, for each form of a receipt leaf. The producers of the receipts are the three commands.
NOT_ID = ('zz', LONG, 'secret@example.invalid', '00000000-0000-4000-8000-00000000002A', '00000000000040008000000000000029', 7, None, {})
NOT_TIME = ('not-time', LONG, '0001-01-01T00:00:00', '2026-12-28T15:00:00+09:00', '2026-12-28 06:00:00+00:00', '2026-13-01T00:00:00+00:00', 7, {}, {'state': 'unreadable', 'code': 'zz'})
NOT_STATE = ('zz', LONG, None, {}, [])
NOT_NUMBER = (-1, 0, '1', True, {}, 10 ** 400)
LEAVES = {
    'NC1': {('event_id',): NOT_ID, ('attention', 'state'): NOT_STATE, ('attention', 'changed_at'): NOT_TIME, ('status',): NOT_STATE},
    'NC2': {('version',): (*NOT_NUMBER, 2_147_483_648), ('state',): NOT_STATE, ('frontier_at',): NOT_TIME, ('status',): NOT_STATE},
    'NC3': {('delivery_id',): NOT_ID, ('original_id',): NOT_ID, ('number',): (*NOT_NUMBER, 11), ('status',): NOT_STATE,
            ('message_id',): (LONG, 'secret@example.invalid', '<secret@example.invalid>', f'<{KEY}@example>', f'<{KEY[1:]}@example.invalid>', f'<{KEY.upper()}@example.invalid>',
                              f'<{KEY}@Example.invalid>', f'<{KEY}@example.invalid>\n', f"<{KEY}@{'a.' * 200}invalid>", None, {})},
}


UNREADABLE = {'state': 'unreadable', 'code': 'inbox_value_unreadable'}
# Receipts of an older state, in each form that a command writes. No value agrees with the current rows.
OLDER = {
    'NC1': [{'attention': {'state': 'unread', 'changed_at': changed}} for changed in
            ('2026-01-02T03:04:05+00:00', '2026-01-02T03:04:05.000006+00:00', '0001-01-01T00:00:00+00:00', '9999-12-31T23:59:59.999999+00:00', None, UNREADABLE)],
    'NC2': [{'version': version, 'state': 'active', 'frontier_at': frontier} for version, frontier in
            ((1, '2026-01-02T03:04:05+00:00'), (2_147_483_647, '2026-01-02T03:04:05.000006+00:00'), (7, UNREADABLE), (7, None))],
    'NC3': [{'delivery_id': UNKNOWN, 'number': number, 'message_id': f'<{KEY}@{domain}>'} for number, domain in
            ((1, 'example.invalid'), (10, 'unreadable.invalid'), (3, '.'.join(['a' * 62] * 4)))],
}


def with_leaf(receipt: dict, path: tuple[str, ...], value) -> dict:
    changed = json.loads(json.dumps(receipt))
    holder = changed
    for key in path[:-1]:
        holder = holder[key]
    assert path[-1] in holder
    holder[path[-1]] = value
    return changed


@pytest.mark.parametrize('name', ['NC1', 'NC3', 'NC2'])
def test_e208_a_damaged_leaf_of_a_receipt(name, uncertain):
    db, (path, payload), identity = uncertain.inbox.db, paths(uncertain)[name], str(uuid.uuid4())
    receipt = command(uncertain, path, payload, request_id=identity)[1]['data']
    leaves = {(key, *([inner] if inner else [])) for key, value in receipt.items() for inner in (value if isinstance(value, dict) else [None])}
    assert leaves == set(LEAVES[name]) and receipt['status'] == 'recorded'

    def repeated(saved: dict) -> tuple:
        sql(db, 'UPDATE notification_requests SET receipt=%s::jsonb WHERE request_id=%s', json.dumps(saved), identity)
        status, body = command(uncertain, path, payload, request_id=identity)
        return status, body.get('data')
    # The other leaves are of an older state, so an answer with the receipt of the current rows proves that it was made again.
    older = {**receipt, **OLDER[name][0]}
    assert repeated(older) == (200, {**older, 'status': 'duplicate'})
    kept, again = table_texts(db, *NOTIFICATION_TABLES), (200, {**receipt, 'status': 'duplicate'})
    wrong = [(leaf, repr(value)[:60]) for leaf, values in LEAVES[name].items() for value in values if repeated(with_leaf(older, leaf, value)) != again]
    last = list(LEAVES[name])[-1]
    # The answers wrote nothing: the row has the damaged receipt, and the tables are as before when it has the older one again.
    assert rows(db, 'SELECT receipt FROM notification_requests WHERE request_id=%s', identity)[0]['receipt'] == with_leaf(older, last, LEAVES[name][last][-1])
    sql(db, 'UPDATE notification_requests SET receipt=%s::jsonb WHERE request_id=%s', json.dumps(older), identity)
    assert table_texts(db, *NOTIFICATION_TABLES) == kept
    assert wrong == []


@pytest.mark.parametrize('name', ['NC1', 'NC3', 'NC2'])
def test_e95_e208_a_readable_receipt_of_an_older_state_stays_as_saved(name, uncertain):
    db, (path, payload), identity = uncertain.inbox.db, paths(uncertain)[name], str(uuid.uuid4())
    receipt = command(uncertain, path, payload, request_id=identity)[1]['data']
    for status in ('recorded', *(['unchanged'] if name != 'NC3' else [])):
        for older in OLDER[name]:
            saved = {**receipt, **older, 'status': status}
            sql(db, 'UPDATE notification_requests SET receipt=%s::jsonb WHERE request_id=%s', json.dumps(saved), identity)
            answer, body = command(uncertain, path, payload, request_id=identity)
            assert answer == 200 and body['data'] == {**saved, 'status': 'duplicate'} != {**receipt, 'status': 'duplicate'}, older


def test_e208_a_saved_receipt_stays_after_the_commands_changed_the_state(uncertain):
    commands = paths(uncertain)
    identities = {name: str(uuid.uuid4()) for name in commands}
    saved = {name: command(uncertain, *commands[name], request_id=identities[name])[1]['data'] for name in ('NC1', 'NC3', 'NC2')}
    assert command(uncertain, commands['NC1'][0], {'state': 'unread'})[1]['data']['attention']['state'] == 'unread'
    assert command(uncertain, CHANNEL_PATH, body_of('activate', uncertain, 2))[1]['data']['version'] == 3
    for name, receipt in saved.items():
        assert command(uncertain, *commands[name], request_id=identities[name])[1]['data'] == {**receipt, 'status': 'duplicate'}, name


def test_the_path_id_of_a_reissue_has_each_uuid_form_and_the_largest_version_is_accepted(uncertain):
    _, digest_payload = paths(uncertain)['NC2']
    path = paths(uncertain)['NC3'][0]
    identity = path.split('/')[3]
    assert refusal(command(uncertain, CHANNEL_PATH, {**digest_payload, 'expected_version': 2_147_483_646}))[2] == 'channel_version_changed'
    assert command(uncertain, path.replace(identity, identity.upper()), {})[1]['data']['original_id'] == identity
    for form in ('%7B' + identity + '%7D', identity.replace('-', '')):  # the same delivery, which now has a newer one
        assert refusal(command(uncertain, path.replace(identity, form), {}))[2] == 'delivery_not_reissuable', form


def test_e208_a_receipt_with_no_current_value_gives_the_marker(uncertain):
    db, (path, payload) = uncertain.inbox.db, paths(uncertain)['NC2']
    identity = str(uuid.uuid4())
    assert command(uncertain, path, payload, request_id=identity)[0] == 200
    # The producers of the rows are the command and `Notifications.configure_channel`; a restored backup can lose the versions.
    sql(db, "UPDATE notification_requests SET receipt='7'")
    sql(db, 'DELETE FROM notification_preferences')
    kept = table_texts(db, *NOTIFICATION_TABLES)
    marker = {'state': 'unreadable', 'code': 'inbox_value_unreadable'}
    status, body = command(uncertain, path, payload, request_id=identity)
    assert (status, body['data']) == (200, {'status': 'duplicate', 'version': marker, 'state': marker, 'frontier_at': marker})
    assert table_texts(db, *NOTIFICATION_TABLES) == kept


def test_e121_the_offer_and_the_answer_agree(uncertain):
    path, _ = paths(uncertain)['NC3']
    event = listed(uncertain)[0]['event_id']
    for app, offered in ((inbox_app(uncertain, settings=channel(enabled=False)), False), (inbox_app(uncertain, operator=False), False), (uncertain, True), (uncertain, False)):
        shown = read(app, f'/inbox/{event}')['data']['deliveries'][0]['can_reissue']
        needed = [entry['can_reissue'] for entry in read(app, CHANNEL_PATH)['data']['attention_needed']]
        assert shown is offered and needed in ([offered], [])
        assert (command(app, path, {})[0] == 200) is offered


REFUSALS = {'notification_operator_required': 503, 'invalid_notification_payload': 400, 'inbox_event_not_found': 404, 'delivery_not_found': 404,
            **dict.fromkeys(('notification_request_conflict', 'channel_version_changed', 'channel_configuration_changed', 'channel_not_configured', 'channel_not_active',
                             'channel_route_disabled', 'channel_operation_unauthorized', 'channel_credential_missing', 'channel_cost_accounting_uninstalled',
                             'delivery_not_reissuable', 'reissue_limit_reached'), 409)}


def test_each_refusal_has_its_status_and_another_code_is_not_shown():
    assert set(REFUSALS) == set(codes.REFUSAL_REASONS)
    for reason, status in REFUSALS.items():
        fault = n1_fault(reason, post=True)
        assert (fault.status, fault.detail['reason']) == (status, reason)
    for other in ('owner_unavailable', 'workspace_access_denied', 'new_code', ''):
        fault = n1_fault(other, post=True)
        assert (fault.status, fault.code, fault.detail['reason'], fault.retry_kind) == (503, 'unavailable', None, 'unknown-external-response')
