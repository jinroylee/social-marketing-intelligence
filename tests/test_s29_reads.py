"""The inbox reads NR1 to NR3 over real owners and real PostgreSQL (S29 AC13)."""

from __future__ import annotations

import base64
import json
import threading
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import quote

import psycopg
import pytest

from s29_support import (ALERT_TABLES, CHANNEL, CREDENTIAL, EVENT_IDS, EVENT_TABLES, NOTIFICATION_TABLES, OWNER_KINDS, RUNTIME, Api, ChannelSettings, activate, build_case,
                         channel, command, database_now, delivery, disable, finished_task, inbox_app, listed, make_certificate, make_due, migrate_pages, move_frontier, notifications,
                         one_alert_of_each_kind, owners_of, read, registered, results, rows, run_due, ScriptedTransport, seed_alerts, seed_completions, sent, sql, StubSmtpServer,
                         table_texts, task_app, trusting, withdraw_captures, withdraw_publications)
from smi_ingestion.event_pages import position_order
from smi_ingestion.evidence import EvidenceError
from smi_monitoring import MonitoringStore
from smi_notifications import SmtpTransport
from smi_tasks import OfflineTaskWorker
from test_tasks import HUMAN, WORKER, setup_task, submit

MARKER = {'state': 'unreadable', 'code': 'inbox_value_unreadable'}
ITEM = {'event_id', 'owner_kind', 'created_at', 'outcome', 'subject_id', 'href', 'history', 'availability', 'campaign', 'attention', 'email'}
EMAIL = {'disposition', 'state', 'reason', 'delivery_id', 'attempt_count', 'next_attempt_at', 'finished_at', 'simulated'}
FIRST = datetime(2026, 9, 1, tzinfo=UTC)
UNKNOWN = '00000000-0000-4000-8000-000000000029'
NOT_REGISTERED = {**dict.fromkeys(EMAIL), 'disposition': 'not_registered'}


@pytest.fixture
def app(stack, tmp_path):
    """One finished task and one alert of each method, with a configured channel that is not active."""
    finished_task(stack, tmp_path)
    return inbox_app(one_alert_of_each_kind(stack, tmp_path)[1])


@pytest.fixture
def task(stack, tmp_path):
    finished_task(stack, tmp_path)
    migrate_pages(stack[0])
    return inbox_app(task_app(stack[0]))


def kinds(items):
    return {item['owner_kind']: item for item in items}


@pytest.mark.parametrize('state', ['not registered', 'registered', 'sent'])
def test_e107_one_projection_makes_the_item_of_both_reads(state, app):
    if state == 'registered':
        registered(app)
    if state == 'sent':
        assert len(sent(app, 'accepted', 'connection_failed', 'recipient_refused', 'acceptance_unknown', 'accepted')) == 5
    items = listed(app)
    assert set(kinds(items)) == set(OWNER_KINDS) and len(items) == 5
    for item in items:
        assert set(item) == ITEM and set(item['email']) == EMAIL and set(item['attention']) == {'state', 'changed_at'}
        body = read(app, f"/inbox/{item['event_id']}")
        assert body['data']['item'] == item and body['content_state'] == 'governed'
        assert item['attention'] == {'state': 'unread', 'changed_at': None}
        deliveries = body['data']['deliveries']
        assert (body['data']['delivery_count'], body['data']['deliveries_truncated']) == (len(deliveries), False)
        if state == 'sent':
            assert item['email']['disposition'] == 'planned' and deliveries[-1]['state'] == item['email']['state'] and len(deliveries) == 1
        else:
            assert deliveries == [] and item['email']['disposition'] == {'not registered': 'not_registered', 'registered': 'channel_inactive'}[state]
    assert {item['email']['state'] for item in items} == ({'accepted', 'waiting', 'failed', 'uncertain'} if state == 'sent' else {None})


def seeded(app, count: int = 12) -> list[tuple[str, str]]:
    """Copy events of each kind at equal times; return `(kind, event ID)` of each event in the total order that the test computes."""
    db = app.inbox.db
    seed_completions(db, count - 1, first=FIRST)
    for kind in ALERT_TABLES:
        seed_alerts(db, kind, count - 1, first=FIRST)
    return ordered(db)


def ordered(db) -> list[tuple[str, str]]:
    found = [(kind, row) for kind in OWNER_KINDS for row in rows(
        db, f"SELECT {EVENT_IDS[kind]}::text AS id,CASE WHEN isfinite(created_at) THEN 0 WHEN created_at>now() THEN 1 ELSE -1 END AS infinite,"  # noqa: S608
            f"CASE WHEN isfinite(created_at) THEN created_at END AS at FROM {EVENT_TABLES[kind]}")]
    order = {kind: -index for index, kind in enumerate(OWNER_KINDS)}
    found.sort(key=lambda entry: (entry[1]['infinite'], entry[1]['at'] or FIRST, entry[1]['id'], order[entry[0]]), reverse=True)
    return [(kind, row['id']) for kind, row in found]


def pages(app) -> list[dict[str, Any]]:
    found, cursor = [], None
    while True:
        data = read(app, '/inbox' + (f'?cursor={cursor}' if cursor else ''))['data']
        found.append(data)
        cursor = data['next_cursor']
        if cursor is None:
            return found


def test_e108_e109_sixty_events_in_three_pages(app):
    db = app.inbox.db
    expected = seeded(app)
    assert len(expected) == 60
    # The owner writes the time; PostgreSQL holds `infinity`. The 25th and the 26th event get it, so a page ends on such a row.
    for index, (kind, identity) in enumerate(expected[:26]):
        if index in (3, 24, 25):
            sql(db, f"UPDATE {EVENT_TABLES[kind]} SET created_at='infinity' WHERE {EVENT_IDS[kind]}=%s", identity)  # noqa: S608
    found = pages(app)
    assert [len(page['items']) for page in found] == [25, 25, 10]
    assert [(item['owner_kind'], item['event_id']) for page in found for item in page['items']] == ordered(db)
    assert [item['created_at'] for item in found[0]['items'][:3]] == [MARKER] * 3
    assert all(page['owners'] == {kind: {'state': 'available'} for kind in OWNER_KINDS} for page in found)


def test_e109_a_page_that_ends_on_an_infinite_row(task):
    db = task.inbox.db
    seed_completions(db, 29, first=FIRST)
    sql(db, "UPDATE task_completion_events SET created_at='infinity'")
    found = pages(task)
    assert [len(page['items']) for page in found] == [25, 5]
    assert [item['event_id'] for page in found for item in page['items']] == [identity for _, identity in ordered(db)]


def encode(value: Any, *, raw: bytes | None = None) -> str:
    return base64.urlsafe_b64encode(raw if raw is not None else json.dumps(value, separators=(',', ':')).encode()).rstrip(b'=').decode()


def test_e109_e220_a_cursor_of_another_form(app):
    seeded(app)
    position = owners_of(app)['task_completion'].event_refs(HUMAN, limit=1)['refs'][0]['position']
    rest = ['end'] * 4
    assert Api(app).get('/inbox?cursor=' + encode([position, *rest]))[0] == 200  # the control
    foreign = f"{position.split('|')[0]}|{UNKNOWN}"
    bad = [encode(['start'] * 4), encode(['start'] * 5), encode(['end'] * 5), encode([foreign, *rest]), encode([position, *rest]) + '=', 'x' * 100_000, '', 'a b', 'é',
           encode(None, raw=json.dumps([position, *rest]).encode()), encode({'a': 1}), encode([5, *rest]), encode([None, *rest]), encode([['start'], *rest]),
           encode(['Start', *rest]), encode([position.upper(), *rest]), encode([position + '\n', *rest]), encode(None, raw=b'\xff\xfe'), encode(None, raw=b'[' * 700),
           encode(None, raw=b'9' * 700), encode([position, *rest]).replace('W', '+', 1) + '/']
    for cursor in bad:
        status, body = Api(app).get('/inbox?cursor=' + quote(cursor))
        assert (status, body['error']['code']) == (400, 'invalid_request'), cursor[:80]
    for query in ('?limit=5', '?cursor=', f'?cursor={encode([position, *rest])}&cursor={encode([position, *rest])}', '?locale=en'):
        assert Api(app).get('/inbox' + query)[0] == 400, query
    # A position of an event of another workspace.
    sql(app.inbox.db, "UPDATE acquisition_tasks SET workspace_id='other' WHERE id=(SELECT task_id FROM task_completion_events WHERE id=%s)", position.split('|')[1])
    assert Api(app).get('/inbox?cursor=' + encode([position, *rest]))[0] == 400


def failing(error: Exception):
    def call(*_args, **_options):
        raise error
    return call


@pytest.mark.parametrize('error', [psycopg.OperationalError('gone'), EvidenceError('anything'), KeyError('x'), EvidenceError('invalid_event_page')])
def test_e115_e219_a_failed_owner_keeps_its_place(error, app, monkeypatch):
    expected = seeded(app)
    real = app.alerts.event_refs
    monkeypatch.setattr(app.alerts, 'event_refs', failing(error))
    first = read(app, '/inbox')['data']
    assert first['owners'] == {kind: {'state': 'unavailable' if kind == 'volume' else 'available'} for kind in OWNER_KINDS}
    assert len(first['items']) == 25 and 'volume' not in {item['owner_kind'] for item in first['items']}
    assert json.loads(base64.urlsafe_b64decode(first['next_cursor'] + '==='))[1] == 'start'
    monkeypatch.setattr(app.alerts, 'event_refs', real)
    items, cursor = list(first['items']), first['next_cursor']
    while cursor:
        data = read(app, f'/inbox?cursor={cursor}')['data']
        items, cursor = [*items, *data['items']], data['next_cursor']
    assert sorted((item['owner_kind'], item['event_id']) for item in items) == sorted(expected)
    for owner in owners_of(app).values():
        monkeypatch.setattr(owner, 'event_refs', failing(error))
    data = read(app, '/inbox')['data']
    assert (data['items'], data['next_cursor']) == ([], None) and {entry['state'] for entry in data['owners'].values()} == {'unavailable'}


@pytest.mark.parametrize('metadata', ['raise', 'gone', 'broken'])
def test_e115_one_item_that_its_owner_cannot_read(metadata, app, monkeypatch):
    registered(app)
    real = app.alerts.event_item

    def broken(event_id, actor):
        if metadata == 'raise':
            raise psycopg.OperationalError('gone')
        return None if metadata == 'gone' else {**real(event_id, actor), 'owners': {'recent_x': {'checked_at': None, 'frontier': '', 'expiries': []}}}
    good = kinds(listed(app))
    monkeypatch.setattr(app.alerts, 'event_item', broken)
    items = kinds(listed(app))
    lost = items.pop('volume')
    expected = good.pop('volume')
    assert items == good and read(app, '/inbox')['data']['owners']['volume'] == {'state': 'available'}
    assert {key: lost[key] for key in ('href', 'history', 'availability', 'campaign')} == dict.fromkeys(('href', 'history', 'availability', 'campaign'), MARKER)
    same = ('event_id', 'owner_kind', 'created_at', 'outcome', 'subject_id', 'attention', 'email')
    assert {key: lost[key] for key in same} == {key: expected[key] for key in same}
    data = read(app, f"/inbox/{lost['event_id']}")['data']
    assert data['item'] == lost and data['result_statement']['evidence'] == MARKER


def test_a_failed_owner_and_an_unregistered_id(app, monkeypatch):
    items = kinds(listed(app))
    monkeypatch.setattr(app.alerts, 'event_item', failing(OSError('gone')))
    status, body = Api(app).get(f"/inbox/{items['volume']['event_id']}")
    assert (status, body['error']['code'], body['error']['retry_kind']) == (503, 'unavailable', 'same-read')
    assert read(app, f"/inbox/{items['engagement']['event_id']}")['data']['item'] == items['engagement']  # a later owner has the ID


def test_e217_the_forms_of_an_id(app):
    for kind, item in kinds(listed(app)).items():
        identity = uuid.UUID(item['event_id'])
        for form in (str(identity).upper(), f'{{{identity}}}', identity.hex, f'%7B{identity}%7D', f'urn:uuid:{identity}'):
            assert read(app, f'/inbox/{form}')['data']['item']['event_id'] == str(identity), (kind, form)
    for form in (UNKNOWN, 'not-a-uuid', 'x' * 40, '%00', '%3Cscript%3E', items_subject(app)):
        status, body = Api(app).get(f'/inbox/{form}')
        assert (status, body['error']['code'], body['error']['reason'], body['error']['retry_kind']) == (404, 'not_found', 'inbox_event_not_found', 'same-read'), form
    assert Api(app).get(f"/inbox/{listed(app)[0]['event_id']}?x=1")[0] == 400


def items_subject(app) -> str:
    return listed(app)[0]['subject_id']


def test_e110_a_withdrawn_task_keeps_its_outcome_and_its_email(stack, tmp_path, monkeypatch):
    app = inbox_app(build_case('campaign-offer', stack, tmp_path, monkeypatch).app)
    assert len(sent(app)) == 1
    [item] = listed(app)
    before = read(app, f"/inbox/{item['event_id']}")['data']
    assert item['campaign']['offer_open'] is True and item['availability']['available_members'] > 0
    assert all(p['href'] == f"/knowledge/publications/{p['publication_id']}?include_synthetic=yes" for p in item['availability']['publications'])
    withdraw_publications(stack, app)
    after = read(app, f"/inbox/{item['event_id']}")['data']
    for key in ('event_id', 'created_at', 'outcome', 'subject_id', 'href', 'history', 'attention', 'email'):
        assert after['item'][key] == item[key], key
    assert after['deliveries'] == before['deliveries'] and after['item']['availability']['available_members'] == 0
    assert [p['href'] for p in after['item']['availability']['publications']] == [None] * item['availability']['publication_count']
    assert after['item']['campaign'] == {**item['campaign'], 'offer_open': False, 'reason': 'published_support_unavailable'}


def test_e111_a_withdrawn_alert_keeps_its_item_and_its_email(app):
    assert len(sent(app)) == 5
    before = kinds(listed(app))
    withdraw_captures(app.recent)
    after = kinds(listed(app))
    assert set(after) == set(before) and len(after) == 5
    for kind in ALERT_TABLES:
        assert before[kind]['availability'].keys() == {'current_support', 'facts'} and before[kind]['availability']['facts']
        assert after[kind]['availability'] == {'current_support': 'unavailable', 'facts': None}
        assert {key: after[kind][key] for key in after[kind] if key != 'availability'} == {key: before[kind][key] for key in before[kind] if key != 'availability'}


def test_the_result_statement_has_the_ten_keys(app):
    sent(app, 'acceptance_unknown', 'accepted')
    for kind, item in kinds(listed(app)).items():
        statement = read(app, f"/inbox/{item['event_id']}")['data']['result_statement']
        assert list(statement) == ['decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence', 'uncertainty',
                                   'freshness', 'limits']
        assert statement['limits'] == {'market_coverage_unknown': True, 'email_accepted_is_not_received': True, 'evidence_in_email': False}
        assert statement['decision'] == item['outcome'] and statement['time_window'] == item['created_at'] and statement['evidence'] == 'available'
        assert statement['population'] == (item['history']['requested_inputs'] if kind == 'task_completion' else None)
        assert statement['method_versions'] == {'owner_kind': kind, 'template_version': 'source-free-outcome-v1'}
        assert (statement['uncertainty'] == 'email_result_unknown') == (item['email']['state'] == 'uncertain')


def test_e114_a_task_with_300_publications(task):
    db = task.inbox.db
    # The producer of the rows is the worker transaction; the copies are made by these statements. Each copy has the members of the first one.
    names = 'workspace_id,request_digest,method_version,producer_id,synthetic,producer_kind,coverage,published_at'
    sql(db, f"INSERT INTO knowledge_publications(id,request_id,{names}) SELECT gen_random_uuid(),'copy-'||n,{names} FROM knowledge_publications,generate_series(1,299) n")  # noqa: S608
    sql(db, 'INSERT INTO knowledge_publication_support SELECT p.id,s.position,s.observation_id,s.derivation_id,s.assertion_ids,s.metric_ids '
            "FROM knowledge_publications p CROSS JOIN knowledge_publication_support s WHERE p.request_id LIKE 'copy-%%'")
    seed_completions(db, 24, first=FIRST)
    sql(db, 'INSERT INTO acquisition_task_publications(task_id,publication_id) SELECT t.id,p.id FROM acquisition_tasks t CROSS JOIN knowledge_publications p '
            'WHERE t.outcome IS NOT NULL ON CONFLICT DO NOTHING')
    status = task.api.handle('GET', '/api/v1/inbox')
    data = json.loads(status.body)['data']
    assert len(status.body) <= 1_048_576 and len(data['items']) == 25
    for item in data['items']:
        assert len(item['availability']['publications']) == 20
        assert (item['availability']['publication_count'], item['availability']['publications_truncated']) == (300, True)
    detail = task.api.handle('GET', f"/api/v1/inbox/{data['items'][0]['event_id']}")
    shown = json.loads(detail.body)['data']['item']['availability']
    assert (len(shown['publications']), shown['publication_count'], shown['publications_truncated']) == (100, 300, True) and len(detail.body) <= 1_048_576


def columns(db, table: str) -> set[str]:
    return {row['name'] for row in rows(db, 'SELECT column_name AS name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=%s', table)}


def test_e114_a_page_that_does_not_fit_ends_earlier(task):
    db = task.inbox.db
    seed_completions(db, 24, first=FIRST)
    # The producer of the code is `OfflineTaskWorker`; no installed code has this length.
    sql(db, "UPDATE acquisition_tasks SET failure_phase='read',failure_code=repeat('x',60000)")
    found = pages(task)
    assert len(found) > 1 and [item['event_id'] for page in found for item in page['items']] == [identity for _, identity in ordered(db)]
    sql(db, "UPDATE acquisition_tasks SET failure_code=repeat('x',2000000)")
    assert [item['history'] for item in listed(task)] == [MARKER] * 25


def test_e116_a_database_without_the_notification_tables(stack, tmp_path):
    finished_task(stack, tmp_path)
    app = one_alert_of_each_kind(stack, tmp_path)[1]
    for settings, state in ((channel(), 'not_activated'), (ChannelSettings(), 'not_configured')):
        from s29_support import ENGAGEMENT_D, SHIFT_D, ReviewApp
        plain = ReviewApp(app.inbox.db, app.actor.actor_id, monitoring_clock=app.recent.clock, monitoring_engagement_definition=ENGAGEMENT_D,
                          monitoring_semantic_shift_definition=SHIFT_D, notification_channel=settings)
        items = listed(plain)
        assert len(items) == 5 and all(item['email'] == NOT_REGISTERED for item in items)
        assert read(plain, f"/inbox/{items[0]['event_id']}")['data']['item'] == items[0]
        data = read(plain, '/notifications/channel')['data']
        assert (data['state'], data['reason']) == (state, 'notification_storage_uninstalled')
        assert data['counts'] == {'unread': 0, 'waiting': 0, 'sending': 0, 'failed': 0, 'uncertain': 0}
    assert not {row['t'] for row in rows(app.inbox.db, 'SELECT tablename AS t FROM pg_tables WHERE schemaname=current_schema()')} & set(NOTIFICATION_TABLES)


CHANNEL_KEYS = {'state', 'reason', 'mode', 'sender', 'recipient', 'link_base', 'language', 'configuration_digest', 'version', 'frontier_at', 'recorded_by', 'recorded_at',
                'notification_operator', 'sender_configured', 'counts', 'attention_needed', 'attention_needed_truncated'}


def test_e118_e230_the_channel_read_has_one_shape(app, stack):
    db = app.inbox.db
    bodies = [read(app, '/notifications/channel')]
    owner = notifications(db)
    activate(owner)
    bodies.append(read(app, '/notifications/channel'))
    disable(owner, version=1)
    bodies.append(read(app, '/notifications/channel'))
    bodies.append(read(inbox_app(app, settings=ChannelSettings(), sender=False, operator=False), '/notifications/channel'))
    assert [body['data']['state'] for body in bodies] == ['not_activated', 'active', 'disabled', 'not_configured']
    assert all(set(body['data']) == CHANNEL_KEYS and body['content_state'] == 'source_free' and body['display_valid_until'] is None for body in bodies)
    assert [body['data']['sender_configured'] for body in bodies] == [True, True, True, False]
    assert [body['data']['notification_operator'] for body in bodies] == [True, True, True, False]
    assert [body['data']['version'] for body in bodies] == [0, 1, 2, 2]
    assert bodies[1]['data']['recipient'] == CHANNEL['recipient'] and bodies[3]['data']['recipient'] is None
    assert bodies[3]['data']['configuration_digest'] is None and bodies[1]['data']['recorded_by'] == HUMAN.actor_id
    assert Api(app).get('/notifications/channel?x=1')[0] == 400


def test_e230_the_composition_names_the_sender(stack):
    from test_s29_configuration import composed, document
    db = stack[0]
    migrate_pages(db)
    without = document(runtime=True)
    without['runtime'] = {**without['runtime'], 'components': ['tasks']}
    assert [read(composed(value, db).app, '/notifications/channel')['data']['sender_configured'] for value in (document(), without, document(runtime=True))] \
        == [False, False, True]


def outputs(app) -> dict[str, str]:
    """Each output of the S29 routes as text: the reads, a receipt and a refusal of each command."""
    items = listed(app)
    needed = read(app, '/notifications/channel')['data']['attention_needed']
    replies = {'NR1': read(app, '/inbox'), **{f'NR2 {i}': read(app, f"/inbox/{item['event_id']}") for i, item in enumerate(items)},
               'NR3': read(app, '/notifications/channel'),
               'NC1': command(app, f"/inbox/{items[0]['event_id']}/attention", {'state': 'read'}), 'NC3': command(app, f"/notifications/deliveries/{needed[0]['delivery_id']}/reissue", {}),
               'NC2': command(app, '/notifications/channel', {'action': 'disable', 'configuration_digest': '0' * 64, 'expected_version': 1}),
               'refused': [command(app, '/notifications/channel', {'action': 'activate', 'configuration_digest': '0' * 64, 'expected_version': 9}),
                           command(app, f'/inbox/{UNKNOWN}/attention', {'state': 'read'}), command(app, f'/notifications/deliveries/{UNKNOWN}/reissue', {})]}
    return {name: json.dumps(value) for name, value in replies.items()}


def test_e117_e226_only_the_channel_read_holds_an_address(app, caplog):
    """The message ID holds the domain of the sender; a domain alone is no address."""
    with caplog.at_level('DEBUG'):
        sent(app, 'acceptance_unknown', 'recipient_refused', 'accepted')
        found = outputs(app)
    assert '"status": "recorded"' in found['NC1'] and '"status": "recorded"' in found['NC3'] and '"status": "recorded"' in found['NC2']
    from smi_runtime import RuntimeStore
    found['health'] = json.dumps(RuntimeStore(app.inbox.db).health(database_now(app.inbox.db)))
    found['log'] = caplog.text
    addresses = [CHANNEL['sender'], CHANNEL['recipient'], CHANNEL['sender'].split('@')[0] + '@', CHANNEL['recipient'].split('@')[0] + '@']
    for name, text in found.items():
        assert not any(secret in text for secret in (CHANNEL['host'], CHANNEL['username'], CREDENTIAL, 'PILOT_EMAIL')), name
        assert [address in text for address in addresses] == [name == 'NR3'] * 4, name
    assert any(f"@{CHANNEL['sender'].split('@')[1]}>" in text for name, text in found.items() if name.startswith('NR2'))


def test_e98_a_read_writes_nothing(app):
    sent(app, 'accepted', 'acceptance_unknown')
    db, items = app.inbox.db, listed(app)
    before = each_table(db)
    assert len(before) > 90 and all(before[table] for table in ('notification_events', 'acquisition_tasks', 'monitoring_alerts'))
    for _ in range(10):
        listed(app)
        read(app, f"/inbox/{items[0]['event_id']}")
        read(app, '/notifications/channel')
        assert app.handle('GET', '/inbox').status == app.handle('GET', f"/inbox/{items[0]['event_id']}").status == 200
    assert each_table(db) == before


def each_table(db) -> dict[str, list[str]]:
    """The rows of each table of the schema as text."""
    return table_texts(db, *[row['name'] for row in rows(db, "SELECT table_name AS name FROM information_schema.tables WHERE table_schema=current_schema() ORDER BY 1")])


@pytest.mark.parametrize('name', ['accepted', 'message_refused', 'acceptance_unknown', 'connection_failed'])
def test_e86_a_result_of_each_class_changes_the_delivery_tables_only(name, app):
    db = app.inbox.db
    activate(notifications(db))
    move_frontier(db)
    registered(app)
    before = each_table(db)
    assert run_due(delivery(db, ScriptedTransport(*results(name))))['attempted'] == 5
    after = each_table(db)
    assert {table for table in after if after[table] != before[table]} == {'notification_deliveries', 'notification_attempts'}


def test_e22_a_real_event_with_no_readable_time(app):
    db = app.inbox.db
    activate(notifications(db))
    move_frontier(db)
    # The producer of the time is `QuantitativeAlerts`.
    sql(db, "UPDATE monitoring_alerts SET created_at='infinity'")
    registered(app)
    item = kinds(listed(app))['volume']
    assert item['created_at'] == MARKER and item['email'] == {**dict.fromkeys(EMAIL), 'disposition': 'event_time_unreadable'}
    assert read(app, f"/inbox/{item['event_id']}")['data']['deliveries'] == []
    assert rows(db, 'SELECT count(*) AS n FROM notification_deliveries') == [{'n': 4}]


def test_e225_the_unread_count_holds_the_registered_events_only(task):
    db = task.inbox.db
    registered(task)
    seed_completions(db, 2, first=FIRST)
    registered(task)
    seed_completions(db, 40, first=FIRST + timedelta(days=1))
    items = listed(task)
    assert len(items) == 43 and sum(item['email']['disposition'] == 'not_registered' for item in items) == 40
    assert read(task, '/notifications/channel')['data']['counts']['unread'] == 3


@pytest.mark.parametrize('zone,value', [('Asia/Seoul', '0001-01-01T00:00:00+05:00'), ('America/New_York', '9999-12-31T23:59:59-05:00'), ('UTC', 'infinity'),
                                        ('UTC', '-infinity')])
def test_e205_each_damaged_time_is_the_marker(zone, value, app, monkeypatch):
    sent(app, 'acceptance_unknown', 'accepted')
    db = app.inbox.db
    # Each producer of these times is `Notifications` or `Delivery`, and each writes database time.
    times = rows(db, "SELECT table_name AS t,column_name AS c FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=ANY(%s) "
                     "AND data_type='timestamp with time zone' ORDER BY 1,2", list(NOTIFICATION_TABLES))
    assert len(times) == 14
    clean = {item['event_id']: item for item in listed(app)}
    for column in times:
        sql(db, f"UPDATE {column['t']} SET {column['c']}=%s::timestamptz WHERE {column['c']} IS NOT NULL", value)  # noqa: S608 - names from the catalog
    sql(db, "UPDATE notification_attention SET changed_by='someone'")
    monkeypatch.setenv('PGTZ', zone)
    items = listed(app)
    assert len(items) == 5
    for item in items:
        assert item['attention'] == {'state': 'unread', 'changed_at': MARKER} and item['email']['finished_at'] == MARKER
        assert {key: item['email'][key] for key in EMAIL - {'finished_at'}} == {key: clean[item['event_id']]['email'][key] for key in EMAIL - {'finished_at'}}
        [shown] = read(app, f"/inbox/{item['event_id']}")['data']['deliveries']
        assert (shown['created_at'], shown['finished_at'], shown['attempts'][0]['prepared_at'], shown['attempts'][0]['dispatched_at']) == (MARKER,) * 4
    data = read(app, '/notifications/channel')['data']
    assert (data['frontier_at'], data['recorded_at'], data['state']) == (MARKER, MARKER, 'active')
    assert [needed['finished_at'] for needed in data['attention_needed']] == [MARKER]


@pytest.mark.parametrize('damage', ['7', '[]', 'null', '{"reply_code":' + '9' * 5000 + '}', '{"reply_code":1e400,"simulated":"x"}', '[' * 40 + ']' * 40, '"text"'])
def test_e113_damaged_documents_of_the_notification_owner(damage, app):
    sent(app, 'acceptance_unknown', 'accepted')
    db = app.inbox.db
    # The producer of the receipt is `Delivery`, and the producer of the document is `Notifications.configure_channel`.
    sql(db, 'UPDATE notification_attempts SET receipt=%s::jsonb', damage)
    sql(db, 'UPDATE notification_preferences SET document=%s::jsonb', damage)
    for item in listed(app):
        assert set(item) == ITEM and item['email']['state'] in ('accepted', 'uncertain')
        [attempt] = read(app, f"/inbox/{item['event_id']}")['data']['deliveries'][0]['attempts']
        assert attempt['code'] in ('accepted', 'acceptance_unknown') and set(attempt) == {'number', 'state', 'code', 'reply_code', 'simulated', 'prepared_at', 'dispatched_at',
                                                                                         'finished_at'}
        assert attempt['reply_code'] == (None if damage == 'null' else MARKER)
    assert read(app, '/notifications/channel')['data']['counts']['uncertain'] == 1


@pytest.mark.parametrize('reader', ['event', 'channel'])
def test_e210_one_snapshot_makes_each_body(reader, task, monkeypatch):
    """A delivery is accepted between two statements of the read."""
    db = task.inbox.db
    activate(notifications(db))
    move_frontier(db)
    registered(task)
    from smi_notifications import store
    real, reached, released = store.current_version, threading.Event(), threading.Event()

    def pausing(connection, workspace_id):
        found = real(connection, workspace_id)
        if threading.current_thread() is reading:  # after a statement of the read, so its snapshot exists
            reached.set()
            assert released.wait(10)
        return found
    monkeypatch.setattr(store, 'current_version', pausing)
    [event] = rows(db, 'SELECT owner_event_id::text AS id FROM notification_events')
    bodies: list[dict] = []
    path = f"/inbox/{event['id']}" if reader == 'event' else '/notifications/channel'
    reading = threading.Thread(target=lambda: bodies.append(read(task, path)))
    reading.start()
    assert reached.wait(10)
    try:
        assert run_due(delivery(db, ScriptedTransport(*results('acceptance_unknown'))))['uncertain'] == 1
    finally:
        released.set()
        reading.join(10)
    data = bodies[0]['data']
    if reader == 'event':
        assert data['item']['email']['state'] == data['deliveries'][-1]['state'] and data['deliveries'][-1]['state'] == 'waiting'
        assert data['deliveries'][-1]['attempts'] == []
    else:
        assert (data['counts']['waiting'], data['counts']['uncertain'], data['attention_needed']) == (1, 0, [])
    assert read(task, '/notifications/channel')['data']['counts']['uncertain'] == 1


def test_e211_an_attempt_of_a_stopped_process_is_shown_as_sending(task):
    db = task.inbox.db
    activate(notifications(db))
    move_frontier(db)
    registered(task)
    # The state that `Delivery.run_due` commits before its transport call; a process that ends there leaves it.
    sql(db, "UPDATE notification_deliveries SET state='sending',attempt_count=1,next_attempt_at=NULL")
    sql(db, "INSERT INTO notification_attempts(delivery_id,number,state,prepared_at) SELECT id,1,'prepared',now() FROM notification_deliveries")
    data = read(task, '/notifications/channel')['data']
    assert data['counts'] == {'unread': 1, 'waiting': 0, 'sending': 1, 'failed': 0, 'uncertain': 0} and data['attention_needed'] == []
    assert listed(task)[0]['email']['state'] == 'sending'


@pytest.mark.parametrize('first', ['task_completion', 'volume'])
def test_e237_one_id_in_two_kinds(first, app):
    db = app.inbox.db
    items = kinds(listed(app))
    identity = items['task_completion']['event_id']
    # Each owner makes a random ID; no owner knows the IDs of another.
    sql(db, 'UPDATE monitoring_alerts SET notification_id=%s', identity)
    assert read(app, f'/inbox/{identity}')['data']['item']['owner_kind'] == 'task_completion'
    notifications(db, ports={first: owners_of(app)[first]}).sync(RUNTIME, limit=5)
    assert read(app, f'/inbox/{identity}')['data']['item']['owner_kind'] == first
    dispositions = {item['owner_kind']: item['email']['disposition'] for item in listed(app) if item['event_id'] == identity}
    assert dispositions == {'task_completion': 'not_registered', 'volume': 'not_registered', first: 'channel_inactive'}


def test_one_id_at_one_time_keeps_the_order_of_the_definition_list(app):
    db, items = app.inbox.db, kinds(listed(app))
    identity = items['task_completion']['event_id']
    moment = datetime(2026, 10, 28, 8, 0, tzinfo=UTC)
    # Each owner makes a random ID and its own time; the test makes them equal.
    for kind in OWNER_KINDS:
        sql(db, f'UPDATE {EVENT_TABLES[kind]} SET created_at=%s,{EVENT_IDS[kind]}=%s', moment, identity)  # noqa: S608 - fixed names
    assert [item['owner_kind'] for item in listed(app)] == list(OWNER_KINDS)


def test_the_frontier_changes_with_a_shown_value_only(app):
    registered(app)
    first, second = read(app, '/inbox'), read(app, '/inbox')
    assert first['frontier']['inbox'] == second['frontier']['inbox'] and first['data'] == second['data']
    assert command(app, f"/inbox/{first['data']['items'][0]['event_id']}/attention", {'state': 'read'})[0] == 200
    third = read(app, '/inbox')
    assert third['frontier']['inbox'] != first['frontier']['inbox'] and third['data']['items'][0]['attention']['state'] == 'read'
    assert set(third['frontier']) == {'inbox', 'tasks', 'ingestion', 'recent_x'}


def test_an_empty_inbox_is_a_governed_page(stack):
    migrate_pages(stack[0])
    body = read(inbox_app(task_app(stack[0])), '/inbox')
    assert (body['data']['items'], body['data']['next_cursor'], body['content_state']) == ([], None, 'governed')


def test_e25_e2_the_registration_changes_no_owner_row(app):
    db = app.inbox.db
    owner_tables = [*EVENT_TABLES.values(), *(tables[1] for tables in ALERT_TABLES.values()), 'acquisition_tasks', 'knowledge_publications']
    before = table_texts(db, *owner_tables)
    assert table_texts(db, *NOTIFICATION_TABLES) == {table: [] for table in NOTIFICATION_TABLES}  # E2: the migration backfills nothing
    assert registered(app)['registered'] == 5
    assert table_texts(db, *owner_tables) == before


def test_e26_a_reconciled_completion_before_the_frontier(task):
    db = task.inbox.db
    activate(notifications(db))
    sql(db, 'DELETE FROM task_completion_events')  # an older database, before the worker wrote completions
    # The producer of the time is `OfflineTaskWorker`.
    sql(db, "UPDATE acquisition_tasks SET finished_at=(SELECT frontier_at-interval '1 hour' FROM notification_preferences)")
    assert task.inbox.reconcile(HUMAN) == {'created_events': 1}
    assert rows(db, 'SELECT e.created_at=t.finished_at AS same FROM task_completion_events e JOIN acquisition_tasks t ON t.id=e.task_id') == [{'same': True}]
    registered(task)
    assert [item['email']['disposition'] for item in listed(task)] == ['before_frontier'] and rows(db, 'SELECT 1 AS n FROM notification_deliveries') == []


def test_e56_e215_the_message_holds_no_value_of_the_event(stack, tmp_path, monkeypatch):
    app = inbox_app(build_case('campaign-offer', stack, tmp_path, monkeypatch).app)
    db = app.inbox.db
    activate(notifications(db))
    move_frontier(db)
    registered(app)
    with_support = ScriptedTransport(*results('connection_failed', 'accepted'))
    run_due(delivery(db, with_support))
    withdraw_publications(stack, app)
    make_due(db)
    run_due(delivery(db, with_support))
    assert len(with_support.messages) == 2 and len(set(with_support.messages)) == 1
    [item] = listed(app)
    assert (item['outcome'], item['email']['state']) == ('usable_update', 'accepted')
    text = base64.b64decode(with_support.messages[0].split(b'\r\n\r\n', 1)[1]).decode()
    [task_row] = rows(db, "SELECT scope->>'purpose' AS purpose FROM acquisition_tasks WHERE outcome IS NOT NULL")
    assert task_row['purpose'] and task_row['purpose'] not in text and item['subject_id'] not in text and item['campaign']['campaign_id'] not in text


def test_e56_the_message_of_a_failed_task_holds_no_failure_and_no_purpose(stack, tmp_path, monkeypatch):
    app = inbox_app(build_case('task-failed', stack, tmp_path, monkeypatch).app)
    [message] = sent(app)
    text = base64.b64decode(message.split(b'\r\n\r\n', 1)[1]).decode()
    [item] = listed(app)
    [task_row] = rows(app.inbox.db, "SELECT scope->>'purpose' AS purpose FROM acquisition_tasks")
    failure = item['history']['failure']
    assert item['outcome'] == 'failure' and failure['code'] and task_row['purpose']
    assert not any(value in text for value in (failure['code'], failure['phase'], task_row['purpose'], item['subject_id']))


def test_e5_a_full_send_stores_no_purpose_handle_or_server_text(stack, tmp_path):
    tasks, campaign, evidence, _ = setup_task(stack, tmp_path, payload={'account': {'id': 'offline-account', 'handle': 'secret-handle'}})
    task_id = submit(tasks, campaign, purpose='secret-purpose')['task_id']
    OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    MonitoringStore(tasks.db).migrate()
    app, db = inbox_app(task_app(tasks.db)), tasks.db
    activate(notifications(db))
    move_frontier(db)
    registered(app)
    certificate = make_certificate(tmp_path / 'stub')
    with StubSmtpServer(certificate=certificate, content=b'250 queued as secret-queue\r\n') as server:
        sender = SmtpTransport(ssl_context=trusting(certificate))

        class ToStub:
            def send(self, message, *, endpoint, credential, on_dispatch):
                return sender.send(message, endpoint=server.endpoint(), credential=credential, on_dispatch=on_dispatch)
        assert run_due(delivery(db, ToStub()))['accepted'] == 1
    texts = {table: '\n'.join(found) for table, found in each_table(db).items()}
    for secret in ('secret-purpose', 'secret-handle'):  # control: the owners of the values hold them
        assert any(secret in text for table, text in texts.items() if table not in NOTIFICATION_TABLES), secret
    for secret in ('secret-purpose', 'secret-handle', 'secret-queue', CREDENTIAL):
        assert not any(secret in texts[table] for table in NOTIFICATION_TABLES), secret
    assert 'secret-queue' not in ''.join(texts.values()) and len(server.contents) == 1
    for address in (CHANNEL['sender'], CHANNEL['recipient']):
        assert [table for table in NOTIFICATION_TABLES if address in texts[table]] == ['notification_preferences']


def test_e56_the_message_of_an_alert_holds_no_topic_and_no_count(app):
    messages = {base64.b64decode(message.split(b'\r\n\r\n', 1)[1]).decode() for message in sent(app)}
    assert len(messages) == 5
    for item in listed(app):
        [text] = [text for text in messages if f"/inbox/{item['event_id']}\r\n" in text]
        assert 'cushion' not in text and item['subject_id'] not in text
        body = text.replace(item['event_id'], '').replace(CHANNEL['link_base'], '')
        [stamp] = [line for line in body.splitlines() if 'UTC' in line or item['created_at'][:10] in line][:1]
        assert not any(character.isdigit() for character in body.replace(stamp, ''))


def test_positions_of_the_merge_agree_with_the_owner_pages(app):
    seeded(app, 3)
    refs = [ref['position'] for owner in owners_of(app).values() for ref in owner.event_refs(HUMAN, limit=100)['refs']]
    assert len(refs) == 15 and [item['event_id'] for item in listed(app)] == [position.split('|')[1] for position in sorted(refs, key=position_order, reverse=True)]


def test_e54_a_failed_render_keeps_each_read(app):
    db = app.inbox.db
    activate(notifications(db))
    move_frontier(db)
    registered(app)
    sql(db, "UPDATE notification_deliveries SET template_version='gone-v0'")
    run_due(delivery(db, ScriptedTransport(*results('accepted'))))
    assert {(item['email']['state'], item['email']['reason'], item['email']['attempt_count']) for item in listed(app)} == {('failed', 'message_refused', 0)}
    data = read(app, '/notifications/channel')['data']
    assert data['counts']['failed'] == len(data['attention_needed']) == 5


def test_the_time_of_a_page_with_25_tasks(task):
    """The page stays usable; the measured time is in the report."""
    from time import perf_counter
    seed_completions(task.inbox.db, 24, first=FIRST)
    started = perf_counter()
    assert len(read(task, '/inbox')['data']['items']) == 25
    print(f'NR1 with 25 tasks: {perf_counter() - started:.3f} s')
    assert timedelta(seconds=perf_counter() - started) < timedelta(seconds=30)
