"""The event ports of the five owners (S29 AC2, AC13 item parts, AC22): E6 to E13, E15, E111, E112 and the damage of each owner value."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from smi_ingestion.event_pages import parse_position
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.alerts import QuantitativeAlerts
from smi_monitoring.engagement import EngagementAlerts
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.semantic import SemanticAlerts
from smi_monitoring.semantic.shift import LIVE_PAGE as SHIFT_LIVE
from smi_monitoring.semantic.shift import SemanticShift
from smi_review import ReviewApp
from smi_tasks import CompletionInbox
from s29_support import (ALERT_TABLES, CASES, EVENT_IDS, EVENT_TABLES, OWNER_KINDS, alert_app, build_case, finished_task, migrate_pages, one_alert_of_each_kind,
                         owner_results, owners_of, rows, seed_alerts, seed_completions, sql, withdraw_captures)
from s20_support import set_stored
from s24_support import G_BASELINE, G_DETECTION, Shift, V1
from test_recent_monitoring import OPERATOR
from test_tasks import HUMAN

FIXTURES = Path(__file__).parent / 'fixtures' / 's29'
MARKER = {'state': 'unreadable', 'code': 'inbox_value_unreadable'}
FIRST = datetime(2026, 9, 1, tzinfo=UTC)
ITEM_KEYS = {'event_id', 'owner_kind', 'created_at', 'outcome', 'subject_id', 'href', 'history', 'availability', 'campaign', 'owners'}
OTHER = ActorContext('other', 'analyst', 'human')


@pytest.fixture
def each_kind(stack, tmp_path) -> ReviewApp:
    """One finished task and one alert of each method."""
    finished_task(stack, tmp_path)
    return one_alert_of_each_kind(stack, tmp_path)[1]


def all_refs(owner, limit: int) -> list[list[dict]]:
    pages, before = [], None
    while True:
        page = owner.event_refs(HUMAN, before=before, limit=limit)
        assert set(page) == {'refs', 'next_before'}
        pages.append(page['refs'])
        before = page['next_before']
        if before is None:
            return pages


def test_e6_pages_of_completions_hold_each_event_one_time(stack, tmp_path):
    db = stack[0]
    migrate_pages(db)
    finished_task(stack, tmp_path)
    seed_completions(db, 249, first=FIRST, step=timedelta(seconds=0))  # equal times: the ID decides the order
    pages = all_refs(CompletionInbox(db), 100)
    assert [len(page) for page in pages] == [100, 100, 50]
    found = [ref['event_id'] for page in pages for ref in page]
    stored = rows(db, 'SELECT id::text AS id FROM task_completion_events ORDER BY created_at DESC,id DESC')
    assert found == [row['id'] for row in stored] and len(set(found)) == 250


@pytest.mark.parametrize('kind', ALERT_TABLES)
def test_e12_the_port_reaches_the_alert_behind_the_newest_hundred(kind, each_kind):
    db, owner = each_kind.inbox.db, owners_of(each_kind)[kind]
    [oldest] = owner.event_refs(HUMAN, limit=100)['refs']
    first = datetime.fromisoformat(oldest['created_at']) + timedelta(minutes=1)
    seed_alerts(db, kind, 100, first=first)
    assert oldest['event_id'] not in {row['notification_id'] for row in owner.notifications(HUMAN)} and len(owner.notifications(HUMAN)) == 100
    pages = all_refs(owner, 100)
    assert [len(page) for page in pages] == [100, 1] and pages[1] == [oldest]


@pytest.mark.parametrize('options', [{'limit': 0}, {'limit': 101}, {'limit': True}, {'limit': 1.0}, {'limit': '5'}, {'limit': None},
                                     *({'limit': 5, 'before': value} for value in (
                                         '', 'abc', 7, True, b'1|x', '1', '01|{id}', '+1|{id}', '-0|{id}', '1 |{id}', '1|{ID}', '1|{{{id}}}', '1|{id}\n',
                                         '9' * 5000 + '|{id}', '1.5|{id}', 'Infinity|{id}', 'nan|{id}', '1|{id}|2'))])
def test_e7_a_value_of_another_form_is_refused_before_any_sql(options, monkeypatch):
    identity = '0f0f0f0f-0000-4000-8000-00000000000a'
    if isinstance(options.get('before'), str):
        options = {**options, 'before': options['before'].format(id=identity, ID=identity.upper())}

    class NoDatabase:
        def connect(self):
            raise AssertionError('a connection opened')
    recent = RecentMonitoring(NoDatabase())
    for owner in (CompletionInbox(NoDatabase()), QuantitativeAlerts(recent), SemanticAlerts(recent), EngagementAlerts(recent), SemanticShift(recent)):
        with pytest.raises(EvidenceError) as refused:
            owner.event_refs(HUMAN, **options)
        assert refused.value.code == 'invalid_event_page'


@pytest.mark.parametrize('kind', OWNER_KINDS)
def test_e7_a_position_must_name_an_event_of_the_workspace_at_that_time(kind, each_kind):
    db, owner = each_kind.inbox.db, owners_of(each_kind)[kind]
    [ref] = owner.event_refs(HUMAN, limit=100)['refs']
    instant, event_id = parse_position(ref['position'])
    assert owner.event_refs(HUMAN, before=ref['position'], limit=1) == {'refs': [], 'next_before': None}
    foreign = {'task_completion': 'acquisition_tasks', **{k: tables[1] for k, tables in ALERT_TABLES.items()}}[kind]
    for before in (f'{int(instant) + 1}|{event_id}', f'infinity|{event_id}', f'{instant}|00000000-0000-4000-8000-000000000000'):
        with pytest.raises(EvidenceError, match='^invalid_event_page$'):
            owner.event_refs(HUMAN, before=before, limit=1)
    sql(db, f"UPDATE {foreign} SET workspace_id='other'")  # noqa: S608 - fixed table names; the owner writes this column
    with pytest.raises(EvidenceError, match='^invalid_event_page$'):
        owner.event_refs(HUMAN, before=ref['position'], limit=1)
    # E11: an event of another workspace.
    assert owner.event_refs(HUMAN, limit=100) == {'refs': [], 'next_before': None} and owner.event_item(event_id, HUMAN) is None
    for call in (lambda: owner.event_refs(OTHER, limit=1), lambda: owner.event_item(event_id, OTHER)):
        with pytest.raises(EvidenceError, match='^workspace_access_denied$'):
            call()


@pytest.mark.parametrize('kind', OWNER_KINDS)
def test_e8_e9_infinite_and_undecodable_times_sort_and_page(kind, each_kind):
    db, owner, table = each_kind.inbox.db, owners_of(each_kind)[kind], EVENT_TABLES[kind]
    if kind == 'task_completion':
        seed_completions(db, 5, first=FIRST)
    else:
        seed_alerts(db, kind, 5, first=FIRST)
    identity = EVENT_IDS[kind]
    named = [row['id'] for row in rows(db, f'SELECT {identity}::text AS id FROM {table} ORDER BY created_at,{identity}')]  # noqa: S608
    # The owner writes the column; PostgreSQL holds each of these times, and Python holds the third only in some session time zones.
    for event_id, value in zip(named, ('infinity', '-infinity', '294276-12-31 23:59:59.999999+00', '4713-01-01 00:00:00+00 BC', '0001-01-01 00:00:00+05'), strict=False):
        sql(db, f'UPDATE {table} SET created_at=%s::timestamptz WHERE {identity}=%s', value, event_id)  # noqa: S608
    pages = all_refs(owner, 1)
    refs = [page[0] for page in pages]
    assert [ref['event_id'] for ref in refs] == [named[0], named[2], named[5], named[4], named[3], named[1]]
    assert [ref['created_at'] for ref in refs if ref['event_id'] != named[5]] == [MARKER] * 5
    assert refs[0]['position'] == f'infinity|{named[0]}' and refs[-1]['position'] == f'-infinity|{named[1]}'
    assert refs[1]['position'] == f'9224318015999999999|{named[2]}'
    for index, ref in enumerate(refs):
        later = owner.event_refs(HUMAN, before=ref['position'], limit=100)['refs']
        assert later == refs[index + 1:]
    assert owner.event_item(named[0], HUMAN)['created_at'] == MARKER


def test_a_position_is_the_exact_number_of_microseconds(each_kind):
    db = each_kind.inbox.db
    sql(db, "UPDATE task_completion_events SET created_at='1969-12-31T23:59:59.999999Z'")
    [ref] = each_kind.inbox.event_refs(HUMAN, limit=1)['refs']
    assert ref['position'] == f"-1|{ref['event_id']}" and ref['created_at'] == '1969-12-31T23:59:59.999999+00:00'
    sql(db, "UPDATE task_completion_events SET created_at='2026-10-28T09:00:00.000001Z'")
    [ref] = each_kind.inbox.event_refs(HUMAN, limit=1)['refs']
    assert ref == {'event_id': ref['event_id'], 'created_at': '2026-10-28T09:00:00.000001+00:00', 'outcome': 'usable_update',
                   'subject_id': rows(db, 'SELECT task_id::text AS id FROM task_completion_events')[0]['id'], 'position': f"1793178000000001|{ref['event_id']}"}


def test_e10_an_alert_owner_without_its_tables_gives_no_event_and_creates_no_table(stack):
    db = stack[0]
    before = rows(db, 'SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() ORDER BY 1')
    recent = RecentMonitoring(db)
    for owner in (QuantitativeAlerts(recent), SemanticAlerts(recent), EngagementAlerts(recent), SemanticShift(recent)):
        assert owner.event_refs(HUMAN, limit=100) == {'refs': [], 'next_before': None}
        assert owner.event_item('0f0f0f0f-0000-4000-8000-00000000000a', HUMAN) is None
        with pytest.raises(EvidenceError, match='^invalid_event_page$'):
            owner.event_refs(HUMAN, before='1|0f0f0f0f-0000-4000-8000-00000000000a', limit=1)
    assert rows(db, 'SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() ORDER BY 1') == before


# The rule of AC2 for one statement: the tables that it may name.
def _allowed(kind: str) -> set[str]:
    return {'task_completion_events', 'acquisition_tasks'} if kind == 'task_completion' else set(ALERT_TABLES[kind])


def _keeps_the_rule(db, kind: str, statement: str) -> bool:
    catalog = rows(db, "SELECT table_name,column_name,data_type FROM information_schema.columns WHERE table_schema=current_schema()")
    tables = {row['table_name'] for row in catalog}
    documents = {row['column_name'] for row in catalog if row['data_type'] == 'jsonb' and row['table_name'] in _allowed(kind)}
    words = set(re.findall(r'[a-z_]+', statement.lower()))
    columns = {row['column_name'] for row in catalog if row['table_name'] in _allowed(kind)}
    named = {'id', 'task_id', 'assessment_id', 'notification_id', 'created_at', 'outcome', 'workspace_id'}
    return '*' not in statement and words & tables <= _allowed(kind) and not words & documents and words & columns <= named


@pytest.fixture
def statements(monkeypatch):
    """Record each statement of each connection of the test database after its opening."""
    import psycopg

    recorded: list[str] = []
    original = psycopg.Connection.execute
    cursor_execute = psycopg.Cursor.execute

    def execute(self, query, *args, **kwargs):
        recorded.append(query if isinstance(query, str) else query.as_string(self))
        return original(self, query, *args, **kwargs)

    def on_cursor(self, query, *args, **kwargs):
        text = query if isinstance(query, str) else query.as_string(self)
        if not recorded or recorded[-1] != text:
            recorded.append(text)
        return cursor_execute(self, query, *args, **kwargs)
    monkeypatch.setattr(psycopg.Connection, 'execute', execute)
    monkeypatch.setattr(psycopg.Cursor, 'execute', on_cursor)
    return recorded


@pytest.mark.parametrize('kind', OWNER_KINDS)
def test_e13_the_references_read_no_support(kind, each_kind, statements):
    db, owner = each_kind.inbox.db, owners_of(each_kind)[kind]
    statements.clear()
    before = owner.event_refs(HUMAN, limit=100)
    owner.event_refs(HUMAN, before=before['refs'][0]['position'], limit=1)
    recorded = [text for text in statements if not text.startswith('SET search_path')]
    assert len(recorded) >= 3 and all(_keeps_the_rule(db, kind, text) for text in recorded), recorded
    # Near miss: the older read of the same owner loads documents and other tables.
    statements.clear()
    owner.list(HUMAN) if kind == 'task_completion' else owner.notifications(HUMAN)
    assert not all(_keeps_the_rule(db, kind, text) for text in statements if not text.startswith('SET search_path'))
    column = 'failure_code' if kind == 'task_completion' else 'recorded_at'  # near miss: a column of an allowed table that is not named
    assert not _keeps_the_rule(db, kind, recorded[0].replace(' AS ', f', o.{column} AS ', 1) if ' AS ' in recorded[0] else f'{recorded[0]} {column}')
    withdraw_captures(each_kind.recent)
    # The producer of the row is the ingestion runner; a policy that permits no purpose is a withdrawal.
    sql(db, "UPDATE source_observations SET policy=jsonb_set(jsonb_set(policy,'{allow_display}','false'),'{allow_process}','false')")
    assert owner.event_refs(HUMAN, limit=100) == before


@pytest.mark.parametrize('key', CASES)
def test_e15_the_installed_owner_results_stay(key, stack, tmp_path, monkeypatch):
    recorded = json.loads((FIXTURES / 'base-owner-results.json').read_text())[key]
    assert owner_results(build_case(key, stack, tmp_path, monkeypatch)) == recorded


@pytest.mark.parametrize(('version', 'sample'), [(V1, 'synthetic'), (SHIFT_LIVE, 'supplied')])
def test_e112_a_shift_that_decreased(version, sample, stack, tmp_path):
    migrate_pages(stack[0])
    env = Shift(stack, tmp_path)
    app = alert_app(env.recent)
    if version == SHIFT_LIVE:
        first, second = env.live('09:00', ('positive', *['negative'] * 7), first=201), env.live('10:00', ('negative', *['positive'] * 7), first=301)
    else:
        first, second = env.fixture_g(baseline=G_DETECTION, detection=G_BASELINE)
    owner, _, model = env.owner(version=version)
    model.output = env.output()
    assert owner.assess(second, first, OPERATOR, request_id='decrease')['alert_id']
    [entry] = app.semantic_shift.notifications(app.actor)
    facts = app.semantic_shift.event_item(entry['notification_id'], app.actor)['availability']['facts']
    assert ' decreased from ' in entry['message'] and facts == facts_of('semantic_shift', entry['message'])
    assert (facts['direction'], facts['sample']) == ('decrease', sample) and facts['detection_share'] < facts['baseline_share']


# The message branches of each method that the recorded cases must reach.
BRANCHES = {'volume': {('synthetic', 'exact'), ('supplied', 'exact'), ('supplied', 'lower_bound')}, 'controversy': {('supplied', None)},
            'engagement': {('synthetic', 'measured'), ('supplied', 'receipt_upper_bound')}, 'shift': {('synthetic', 'increase'), ('supplied', 'increase')}}


@pytest.mark.parametrize('key', CASES)
def test_e111_e112_each_item_states_the_facts_of_the_installed_message(key, stack, tmp_path, monkeypatch):
    app = build_case(key, stack, tmp_path, monkeypatch).app
    owners = owners_of(app)
    listed = app.inbox.list(app.actor)
    refs = app.inbox.event_refs(app.actor, limit=100)['refs']
    assert [ref['event_id'] for ref in refs] == [event['event_id'] for event in listed]
    for event in listed:
        item = app.inbox.event_item(event['event_id'], app.actor)
        assert set(item) == ITEM_KEYS and item['owner_kind'] == 'task_completion' and item['href'] == event['task_href']
        assert datetime.fromisoformat(item['created_at']) == datetime.fromisoformat(event['created_at'])
        assert (item['event_id'], item['outcome'], item['subject_id']) == (event['event_id'], event['outcome'], event['task_id'])
        coverage = event['coverage']
        assert item['history'] == {**{name: coverage.get(name) for name in ('requested_inputs', 'collected_observations', 'ingested_observations',
                                                                            'quarantined_observations', 'published_members', 'remaining_inputs')},
                                   'failure': event['failure']}
        assert item['availability'] == {**event['current_coverage'], 'publications': event['publications']}
        campaign = event['campaign_discovery']
        assert item['campaign'] == (campaign and {'campaign_id': campaign['campaign_id'], 'shortlist_id': campaign['shortlist_id'],
                                                  'offer_open': campaign['regeneration_href'] is not None, 'reason': campaign['reason']})
    branches = set()
    for kind in ALERT_TABLES:
        owner = owners[kind]
        messages = owner.notifications(app.actor)
        assert [ref['event_id'] for ref in owner.event_refs(app.actor, limit=100)['refs']] == [entry['notification_id'] for entry in messages]
        for entry in messages:
            item = owner.event_item(entry['notification_id'], app.actor)
            assert set(item) == ITEM_KEYS and item['owner_kind'] == kind and item['outcome'] == 'alert_created'
            assert item['href'] == entry['href'] and item['subject_id'] == entry['alert_id'] and item['history'] is None and item['campaign'] is None
            assert item['availability']['current_support'] == entry['current_support']
            assert facts_of(kind, entry['message']) == item['availability']['facts'], entry['message']
            assert set(item['owners']) == {'recent_x'}
            shown = item['availability']['facts'] or {}
            branches.add((shown.get('sample'), shown.get('count_bound') or shown.get('age_basis') or shown.get('direction')))
    assert key not in BRANCHES or branches == BRANCHES[key]


NUMBER = r'(-?[0-9]+(?:\.[0-9]+)?)'
# The values that each fixed message states, read from its text without the product code.
MESSAGES = {
    'volume': [(rf'(Synthetic sample|X recent-search sample) volume threshold crossed: {NUMBER} → (at least )?{NUMBER} distinct X posts.*',
                lambda m: {'sample': 'synthetic' if m[1][0] == 'S' else 'supplied', 'baseline_posts': json.loads(m[2]), 'detection_posts': json.loads(m[4]),
                           'count_bound': 'lower_bound' if m[3] else 'exact'})],
    'controversy': [(r'Provisional automated .* in the supplied X sample.*', lambda m: {'sample': 'supplied'})],
    'engagement': [(rf'(Synthetic sample|X recent-search sample) (?:matched-age |young-age )?engagement threshold crossed: median likes {NUMBER} → {NUMBER}(.*)',
                    lambda m: {'sample': 'synthetic' if m[1][0] == 'S' else 'supplied',
                               'age_basis': 'receipt_upper_bound' if 'upper bound' in m[4] else 'measured',
                               'baseline_median': json.loads(m[2]), 'detection_median': json.loads(m[3])})],
    'semantic_shift': [(rf'(Synthetic|Supplied X) sample: provisional coded negative share (increased|decreased) from {NUMBER}% \((\d+)/(\d+) posts\) '
                        rf'to {NUMBER}% \((\d+)/(\d+) posts\)\. Not verified public opinion.*',
                        lambda m: {'sample': 'synthetic' if m[1] == 'Synthetic' else 'supplied', 'direction': m[2][:-1],
                                   'baseline_share': json.loads(m[3]), 'detection_share': json.loads(m[6]), 'baseline_negative': int(m[4]),
                                   'baseline_valid': int(m[5]), 'detection_negative': int(m[7]), 'detection_valid': int(m[8])})]}


def facts_of(kind: str, message: str) -> dict | None:
    for pattern, values in MESSAGES[kind]:
        match = re.fullmatch(pattern, message)
        if match:
            return values(match)
    assert message.startswith('Retained ')
    return None


@pytest.mark.parametrize('damage', ['7', '[]', 'null', '{"requested_inputs":' + '9' * 5000 + '}', '{"requested_inputs":1e400}', '{"requested_inputs":-1}',
                                    '{"requested_inputs":true}', '[' * 40 + ']' * 40])
def test_e113_a_damaged_task_document_is_the_marker_in_its_own_key(damage, each_kind):
    db, inbox = each_kind.inbox.db, each_kind.inbox
    [ref] = inbox.event_refs(HUMAN, limit=1)['refs']
    good = inbox.event_item(ref['event_id'], HUMAN)
    set_stored(db, 'acquisition_tasks', 'coverage', damage, {'id': ref['subject_id']})
    item = inbox.event_item(ref['event_id'], HUMAN)
    assert item['history']['requested_inputs'] == MARKER and item['history']['failure'] is None
    assert {k: v for k, v in item.items() if k not in ('history', 'owners')} == {k: v for k, v in good.items() if k not in ('history', 'owners')}
    set_stored(db, 'acquisition_tasks', 'scope', damage, {'id': ref['subject_id']})
    sql(db, "UPDATE acquisition_tasks SET scope_version='campaign-coverage-discovery-v1'")
    campaign = inbox.event_item(ref['event_id'], HUMAN)['campaign']
    assert campaign == {'campaign_id': MARKER, 'shortlist_id': MARKER, 'offer_open': True, 'reason': None}


def test_e113_a_damaged_member_policy_is_an_unavailable_member(each_kind):
    db, inbox = each_kind.inbox.db, each_kind.inbox
    [ref] = inbox.event_refs(HUMAN, limit=1)['refs']
    good = inbox.event_item(ref['event_id'], HUMAN)['availability']
    assert good['available_members'] == 1 and good['unavailable_members'] == 0 and good['publications'][0]['href']
    sql(db, "UPDATE source_observations SET policy='7'")  # the producer of the row is the ingestion runner
    lost = inbox.event_item(ref['event_id'], HUMAN)['availability']
    assert (lost['available_members'], lost['unavailable_members'], lost['publications'][0]['href']) == (0, 1, None)


@pytest.mark.parametrize('kind', ALERT_TABLES)
def test_e113_a_damaged_method_or_judgment_gives_no_fact_and_no_exception(kind, each_kind):
    db, owner = each_kind.inbox.db, owners_of(each_kind)[kind]
    [ref] = owner.event_refs(HUMAN, limit=1)['refs']
    assert owner.event_item(ref['event_id'], HUMAN)['availability']['facts']
    for value in ('7', '[]', '{"version":' + '9' * 5000 + '}'):
        set_stored(db, ALERT_TABLES[kind][1], 'method', value, {'workspace_id': 'local'})
        item = owner.event_item(ref['event_id'], HUMAN)
        assert item['availability']['facts'] is None and item['event_id'] == ref['event_id'], value


@pytest.mark.parametrize('kind', ALERT_TABLES)
def test_e113_each_damaged_document_of_an_assessment(kind, each_kind):
    """A damaged document gives null facts, the marker or the same facts, and never an exception."""
    db, owner, table = each_kind.inbox.db, owners_of(each_kind)[kind], ALERT_TABLES[kind][1]
    [ref] = owner.event_refs(HUMAN, limit=1)['refs']
    good = owner.event_item(ref['event_id'], HUMAN)
    facts = good['availability']['facts']
    documents = [row['name'] for row in rows(db, "SELECT column_name AS name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=%s "
                                                 "AND data_type='jsonb' ORDER BY 1", table)]
    assert 'method' in documents and len(documents) > 1
    lost = set()
    for column in documents:
        [kept] = {row['text'] for row in rows(db, f'SELECT {column}::text AS text FROM {table}')}  # noqa: S608 - names from the catalog
        for value in ('null', '7', '[]', '{}', '"text"', '{"value":' + '9' * 5000 + '}', '{"value":1' + '0' * 400 + '}'):
            set_stored(db, table, column, value, {'workspace_id': 'local'})
            item = owner.event_item(ref['event_id'], HUMAN)
            shown = item['availability']['facts']
            assert item['event_id'] == good['event_id'] and item['created_at'] == good['created_at'], (column, value[:20])
            assert shown is None or set(shown) == set(facts) and all(shown[key] in (facts[key], MARKER, None) for key in facts), (column, value[:20])
            if shown != facts:
                lost.add(column)
        set_stored(db, table, column, kept, {'workspace_id': 'local'})
    assert 'method' in lost and owner.event_item(ref['event_id'], HUMAN) == good


@pytest.mark.parametrize('kind', OWNER_KINDS)
def test_an_item_id_of_another_form_is_the_same_event_and_an_unknown_id_is_none(kind, each_kind):
    owner = owners_of(each_kind)[kind]
    [ref] = owner.event_refs(HUMAN, limit=1)['refs']
    good = owner.event_item(ref['event_id'], HUMAN)
    for text in (ref['event_id'].upper(), '{' + ref['event_id'] + '}', ref['event_id'].replace('-', '')):
        assert owner.event_item(text, HUMAN)['event_id'] == good['event_id']
    for text in ('0f0f0f0f-0000-4000-8000-00000000000a', 'abc', '', None, 7, '%00', '\x00'):
        assert owner.event_item(text, HUMAN) is None
