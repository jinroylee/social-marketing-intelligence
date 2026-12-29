"""S16 edge-case rows that have no row test elsewhere: query and bound edges, large reads, the D1 reasons, the fixture rule and real runtime processes.

The parser rows use the stub owners of ``test_discovery_api`` (a refusal reaches no owner, so no row is written);
the other rows use real PostgreSQL owners and, for E70, real ``smi-runtime run`` processes.
"""

from __future__ import annotations

import ast
from dataclasses import replace
from datetime import datetime, timedelta, UTC
import json
from pathlib import Path
import re
import signal
import time

import pytest

from smi_ingestion.evidence import EvidenceError
from smi_review import ReviewApp
from smi_review.api.contracts import encoded
from smi_review.schedule_reads import (CONFIGURATION_REASONS, CONFLICT_REASONS, D1_REASONS, INVALID_REASONS, NOT_FOUND_REASONS,
                                       RECONCILIATION_REASONS, d1_fault)
from smi_tasks.schedules import DOCUMENT_BYTES, configuration_mode
from decisions_support import Api
from test_discovery_api import (UNREADABLE, app_for, document, keyword, ok, receipt, refused, rid, stub_get, stub_post, tables)
from test_live_schedules import live_schedule
from test_schedules import Clock, config, scheduled
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive

ROOT = Path(__file__).parents[1]
DAY = '2026-10-04T10:00:00+00:00'


def keywords(*queries: str, subjects=('brand:aster',)) -> list[dict]:
    return [{'key': f'k{index}', 'query': query, 'subject_ids': list(subjects)} for index, query in enumerate(queries)]


def saved_document(client: Api, version: int) -> dict:
    return ok(client, f'/schedules/configurations/{version}')[0]['document']


def offline_client(stack, tmp_path, clock=None):
    clock = clock or Clock(DAY)
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    return owner, tasks, Api(app_for(tasks, clock)), clock


# AC6: query rules (C1.1-C1.8).

def test_e01_e02_e03_e04_e06_e08_distinct_queries_save_and_dr2_echoes_each_spelling(stack, tmp_path):
    owner, tasks, client, _ = offline_client(stack, tmp_path)
    groups = [('Aster는 새 제품', 'Asterの新作', '新作Aster'), ('aster', 'asterisk'), ('Café', 'Café'), ('ＡＳＴＥＲ', 'ASTER'),
              ('新', '新는'), ('-aster', 'not aster')]
    for head, queries in enumerate(groups):
        sent = document(keywords=keywords(*queries))
        assert receipt(client, '/schedules/configuration', sent, head)['status'] == 'saved'
        assert saved_document(client, head + 1) == sent
        assert json.dumps(saved_document(client, head + 1)['keywords'], ensure_ascii=False) == json.dumps(sent['keywords'], ensure_ascii=False)
    receipt(client, '/schedules/tick', {})
    data, _ = ok(client, '/schedules')
    assert {item['keyword_key'] for item in data['occurrences']} == {'k0', 'k1'}
    assert all('query' not in item and 'subject_ids' not in item for item in data['occurrences'])
    # E08: the occurrence scope uses the literal query.
    scopes = {tasks.read(item['task_id'], HUMAN)['scope']['discovery']['query'] for item in owner.read(HUMAN)['occurrences']}
    assert scopes == {'-aster', 'not aster'}


def test_e05_e07_casefold_equal_and_blank_queries_are_refused_and_other_symbols_save(stack, tmp_path):
    owner, tasks, client, _ = offline_client(stack, tmp_path)
    before = tables(tasks.db)
    for queries in (('STRASSE', 'straße'), ('',), ('   ',), ('　',)):
        assert refused(client, '/schedules/configuration', document(keywords=keywords(*queries)), 0) == (400, 'invalid_request', 'invalid_keyword_schedule')
    assert tables(tasks.db) == before
    sent = document(keywords=keywords('!!!', '🙂'))
    assert receipt(client, '/schedules/configuration', sent, 0)['status'] == 'saved'
    assert saved_document(client, 1) == sent


# AC6: bounds (C2.4, C2.10).

def test_e09_ten_keywords_save_and_eleven_or_twelve_are_refused_without_a_row(stack, tmp_path):
    owner, tasks, client, _ = offline_client(stack, tmp_path)
    for count in (11, 12):
        before = tables(tasks.db)
        assert refused(client, '/schedules/configuration', document(keywords=[keyword(i) for i in range(count)]), 0) == (
            400, 'invalid_request', 'schedule_keyword_limit_exceeded')
        assert tables(tasks.db) == before
    assert receipt(client, '/schedules/configuration', document(keywords=[keyword(i) for i in range(10)]), 0)['status'] == 'saved'


@pytest.mark.parametrize(('changes', 'reason'), [
    ({'lookback_days': 0}, 'invalid_keyword_schedule'), ({'lookback_days': 31}, 'invalid_keyword_schedule'),
    ({'daily_allowance': 0}, 'invalid_keyword_schedule'), ({'daily_allowance': 100_001}, 'invalid_keyword_schedule'),
    ({'daily_at': '24:00'}, 'invalid_keyword_schedule'), ({'daily_at': '9:00'}, 'invalid_keyword_schedule'),
    ({'timezone': 'Mars/Base'}, 'invalid_keyword_schedule_timezone'),
])
def test_e10_out_of_range_settings_are_refused_before_an_owner_call(changes, reason):
    status, error = stub_post('/schedules/configuration', {'request_id': rid(), 'expected_head': 0, 'payload': document(**changes)})
    assert (status, error['code'], error['reason']) == (400, 'invalid_request', reason)


def sized(target: int) -> dict:
    """A valid document of exactly ``target`` encoded bytes: 10 keywords of 30 subjects, filled with a 3-byte letter and then ASCII."""
    items = [{'key': f'k{i}', 'query': f'query {i}', 'subject_ids': [f's{i}-{j}' for j in range(30)]} for i in range(10)]
    payload = document(keywords=items)
    need = target - len(encoded(payload))
    width = len('한'.encode())
    for item in items:
        for index, subject in enumerate(item['subject_ids']):
            room = 500 - len(subject)
            wide = min(room, need // width)
            narrow = min(room - wide, need - wide * width)
            item['subject_ids'][index] = subject + '한' * wide + 'x' * narrow
            need -= wide * width + narrow
    assert need == 0 and len(encoded(payload)) == target
    return payload


def test_e11_a_document_of_exactly_the_bound_saves_and_one_byte_more_is_refused(stack, tmp_path):
    owner, tasks, client, _ = offline_client(stack, tmp_path)
    before = tables(tasks.db)
    assert refused(client, '/schedules/configuration', sized(DOCUMENT_BYTES + 1), 0) == (400, 'invalid_request', 'schedule_document_too_large')
    assert tables(tasks.db) == before
    at_bound = sized(DOCUMENT_BYTES)
    assert receipt(client, '/schedules/configuration', at_bound, 0)['status'] == 'saved'
    assert saved_document(client, 1) == at_bound


def test_e95_each_edge_value_saves_unchanged_and_one_step_past_it_is_refused(stack, tmp_path):
    owner, tasks, client, _ = offline_client(stack, tmp_path)
    subject = 's' * 500
    low = document(lookback_days=1, daily_allowance=1, daily_at='00:00',
                   keywords=[{'key': 'a' * 64, 'query': '🙂' * 500, 'subject_ids': [subject[:-2] + f'{j:02d}' for j in range(30)]}])
    high = document(lookback_days=30, daily_allowance=100_000, daily_at='23:59', keywords=[keyword(0)])
    for head, sent in enumerate((low, high)):
        assert receipt(client, '/schedules/configuration', sent, head)['status'] == 'saved'
        assert saved_document(client, head + 1) == sent
    before = tables(tasks.db)
    for item in ({'key': 'a' * 65, 'query': 'q', 'subject_ids': ['p']}, {'key': 'k', 'query': '🙂' * 501, 'subject_ids': ['p']},
                 {'key': 'k', 'query': 'q', 'subject_ids': [f'p{j}' for j in range(31)]}, {'key': 'k', 'query': 'q', 'subject_ids': ['s' * 501]},
                 {'key': 'k', 'query': 'q', 'subject_ids': []}):
        assert refused(client, '/schedules/configuration', document(keywords=[item]), 2) == (400, 'invalid_request', 'invalid_keyword_schedule')
    assert tables(tasks.db) == before


# AC1: large reads (C2.8, C2.10, C2.11).

def test_e13_one_hundred_fifty_occurrences_show_the_newest_hundred_with_the_count(stack, tmp_path):
    owner, tasks, client, clock = offline_client(stack, tmp_path)
    receipt(client, '/schedules/configuration', document(keywords=[keyword(i) for i in range(10)]), 0)
    start = clock.at
    for day in range(15):
        clock.at = start + timedelta(days=day)
        assert len(receipt(client, '/schedules/tick', {})['created_occurrence_ids']) == 10
    data, _ = ok(client, '/schedules')
    assert (len(data['occurrences']), data['occurrence_count'], data['occurrences_truncated']) == (100, 150, True)
    assert {item['accounting_day'] for item in data['occurrences']} == {(start + timedelta(days=day)).date().isoformat() for day in range(5, 15)}


def test_e12_e19_the_owner_maximum_document_with_full_history_fits_and_every_listed_version_reads(stack, tmp_path):
    owner, tasks, client, clock = offline_client(stack, tmp_path)
    owner.configure(document(keywords=[keyword(i) for i in range(10)]), HUMAN, expected_version=0)
    start = clock.at
    for day in range(10):
        clock.at = start + timedelta(days=day)
        owner.tick(HUMAN)
    for version in range(1, 199):
        owner.configure(document(keywords=[keyword(i) for i in range(10)], daily_allowance=version + 1), HUMAN, expected_version=version)
    filler = '\x01' * 499
    biggest = document(keywords=[{'key': f'k{i}', 'query': filler + str(i), 'subject_ids': [filler + chr(0x41 + j) for j in range(30)]}
                                 for i in range(10)])
    owner.configure(biggest, HUMAN, expected_version=199)
    response = client.app.api.handle('GET', '/api/v1/schedules')
    assert response.status == 200 and len(response.body) <= 1_048_576
    data = json.loads(response.body)['data']
    assert data['current']['document'] == UNREADABLE and data['occurrence_count'] == 100
    assert (len(data['configurations']), data['configuration_count'], data['configurations_truncated']) == (20, 200, True)
    for item in data['configurations']:
        status, body = client.get(f"/schedules/configurations/{item['version']}")
        assert status == 200, body
    assert ok(client, '/schedules/configurations/200')[0]['document'] == UNREADABLE


# AC1, AC8: the route basis and the owner predicates (C2.9, C5.5).

def live_client(tasks, route, clock) -> Api:
    return Api(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=route, schedule_operator=True, schedule_clock=clock,
                         live_discovery_enabled=True))


def test_e18_route_basis_and_the_live_pin_show_the_composed_selection_policy(stack, tmp_path):
    from smi_tasks.discovery import SelectionPolicy
    from test_source_selection_live import POLICY
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    route = replace(tasks.route, selection=SelectionPolicy(**POLICY))
    client = live_client(tasks, route, Clock(DAY))
    receipt(client, '/schedules/configuration', config(), 0)
    assert receipt(client, '/schedules/activation', {'mode': 'live', 'confirmed': True}, 1)['status'] == 'activated'
    data, _ = ok(client, '/schedules')
    assert data['route_basis']['selection_policy'] == route.selection.document()
    assert data['route_basis']['trend'] == 'unknown_no_supported_baseline'
    pinned = ok(client, '/schedules/configurations/2')[0]['route_authority']['selection_policy']
    assert pinned is not None and pinned == owner.read_configuration(2, HUMAN)['route_authority']['selection_policy']


def test_e42_dr1_mode_allowance_and_live_authority_follow_the_owner_predicates(stack, tmp_path):
    clock = Clock('2026-10-04T01:00:00+00:00')
    owner, tasks, _ = live_schedule(stack, tmp_path, clock=clock)
    owner.migrate()
    client = live_client(tasks, tasks.route, clock)

    def same() -> dict:
        data, _ = ok(client, '/schedules')
        view = owner.read(HUMAN)
        assert data['mode'] == configuration_mode(view['configurations'][-1]['route_authority'])
        assert data['allowance'] == view['daily_allowance']
        return data

    receipt(client, '/schedules/configuration', config(), 0)
    assert same()['mode'] == 'offline'
    receipt(client, '/schedules/activation', {'mode': 'live', 'confirmed': True}, 1)
    assert same()['live_authority'] == {'state': 'current', 'reason': None}
    receipt(client, '/schedules/tick', {})
    (first,) = owner.read(HUMAN)['occurrences']
    assert first['status'] == 'submitted'
    clock.at += timedelta(days=1)
    changed = live_client(tasks, replace(tasks.route, version='changed'), clock)
    data, _ = ok(changed, '/schedules')
    assert data['live_authority']['state'] == 'out_of_date'
    receipt(changed, '/schedules/tick', {})
    newest = owner.read(HUMAN)['occurrences'][0]
    assert (newest['status'], newest['reason']) == ('refused', data['live_authority']['reason'])


def test_e68_a_successor_save_keeps_the_acknowledged_occurrence_and_moves_only_the_limit(stack, tmp_path):
    clock = Clock('2026-10-04T01:00:00+00:00')
    owner, tasks, client, _ = offline_client(stack, tmp_path, clock)
    first = [{'key': 'a', 'query': 'first query', 'subject_ids': ['product:sunscreen']}]
    receipt(client, '/schedules/configuration', config(keywords=first), 0)
    receipt(client, '/schedules/tick', {})
    (occurrence,) = owner.read(HUMAN)['occurrences']
    context = {key: value for key, value in owner.read_occurrence(occurrence['occurrence_id'], HUMAN).items() if key != 'task'}
    scope = tasks.read(occurrence['task_id'], HUMAN)['scope']
    used = ok(client, '/schedules')[0]['allowance']['used']
    receipt(client, '/schedules/configuration', config(daily_allowance=7, keywords=[{**first[0], 'query': 'second query'}]), 1)
    data, _ = ok(client, '/schedules')
    assert data['occurrences'][0]['configuration_version'] == 1
    assert {key: value for key, value in owner.read_occurrence(occurrence['occurrence_id'], HUMAN).items() if key != 'task'} == context
    assert tasks.read(occurrence['task_id'], HUMAN)['scope'] == scope
    assert (data['allowance']['limit'], data['allowance']['used']) == (7, used)


# AC4, AC6, AC15: parser rows (C3.3, C3.5, C3.10, C2.4, S16-G2).

def test_e20_the_schedule_operator_flag_keeps_its_unique_prefix(monkeypatch):
    from smi_review import server
    seen = []

    class Stop(Exception):
        pass

    def capture(args):
        seen.append(args.schedule_operator)
        raise Stop

    monkeypatch.setattr(server, 'effective_config', capture)
    with pytest.raises(Stop):
        server.main(['--schedule-op'])
    assert seen == [True]


def raw_head(digits: bytes) -> bytes:
    return b'{"request_id":"%s","expected_head":%s,"payload":%s}' % (rid().encode(), digits, json.dumps(document()).encode())


def test_e21_bad_heads_and_bad_versions_are_refused():
    for head in (-1, 2_147_483_648, True, '1', 1.0):
        assert stub_post('/schedules/configuration', {'request_id': rid(), 'expected_head': head, 'payload': document()})[1]['reason'] == \
            'invalid_schedule_head'
    assert stub_post('/schedules/configuration', raw_head(b'9' * 4300))[1]['reason'] == 'invalid_schedule_head'
    for version in ('0', '01', '2147483648', '9' * 4300, '-1'):
        status, error = stub_get(f'/schedules/configurations/{version}')
        assert (status, error['code'], error['reason']) == (400, 'invalid_request', 'invalid_schedule_configuration_version')


def test_e22_dc1_body_shapes():
    head = {'request_id': rid(), 'expected_head': 0}
    cases = [
        ({'request_id': rid(), 'payload': document()}, 'invalid_schedule_head'),
        ({**head, 'payload': {**document(), 'origin': 'manual'}}, 'invalid_schedule_request'),
        ({**head, 'payload': document(), 'actor': 'operator'}, None),
        ({**head, 'payload': document(keywords='[]')}, 'invalid_schedule_request'),
        ({**head, 'payload': document(), 'target': 'x'}, 'invalid_schedule_request'),
    ]
    for body, reason in cases:
        status, error = stub_post('/schedules/configuration', body)
        assert (status, error['code'], error['reason']) == (400, 'invalid_request', reason), body
    twice = b'{"request_id":"%s","expected_head":0,"payload":{},"payload":%s}' % (rid().encode(), json.dumps(document()).encode())
    assert stub_post('/schedules/configuration', twice)[1]['reason'] is None


def test_e29_a_daily_time_with_trailing_spaces_is_refused_before_any_write():
    # Decision S16-gatefix 4a: 300,000 spaces put the document above the bound, and the fixed order checks the bound before
    # the field rules (as E94 also states); at 250,000 spaces the document is inside the bound and the field rule refuses the
    # time. The stub owner fails on any call, so neither refusal reaches a write.
    for spaces, reason in ((300_000, 'schedule_document_too_large'), (250_000, 'invalid_keyword_schedule')):
        status, error = stub_post('/schedules/configuration', {'request_id': rid(), 'expected_head': 0,
                                                               'payload': document(daily_at='09:00' + ' ' * spaces)})
        assert (status, error['reason']) == (400, reason)


def test_e80_authority_keys_in_a_payload_are_refused_and_dc1_saves_offline(stack, tmp_path):
    for key, value in (('live', True), ('route_authority', {'route': 'x'}), ('clock', '2026-10-04T00:00:00+00:00')):
        assert stub_post('/schedules/configuration', {'request_id': rid(), 'expected_head': 0, 'payload': {**document(), key: value}})[1][
            'reason'] == 'invalid_schedule_request'
        assert stub_post('/schedules/activation', {'request_id': rid(), 'expected_head': 1, 'payload': {'mode': 'live', 'confirmed': True,
                                                                                                         key: value}})[1]['reason'] == \
            'invalid_schedule_request'
    for path, payload in (('/schedules/configuration', document()), ('/schedules/activation', {'mode': 'live', 'confirmed': True})):
        status, error = stub_post(path, {'request_id': rid(), 'expected_head': 0, 'payload': {**payload, 'actor_id': HUMAN.actor_id}})
        assert (status, error['code'], error['reason']) == (400, 'invalid_request', None)
    owner, tasks, client, _ = offline_client(stack, tmp_path)
    receipt(client, '/schedules/configuration', document(), 0)
    assert configuration_mode(owner.read(HUMAN)['configurations'][-1]['route_authority']) == 'offline'


def test_e93_forged_keys_inside_a_keyword_and_bad_request_ids_have_reason_null():
    for key in ('actor', 'workspace', 'capabilities', 'correlation_id'):
        payload = document(keywords=[{**keyword(0), key: 'x'}])
        status, error = stub_post('/schedules/configuration', {'request_id': rid(), 'expected_head': 0, 'payload': payload})
        assert (status, error['code'], error['reason']) == (400, 'invalid_request', None), key
    for request_id in (None, rid().upper(), 'not-a-uuid'):
        body = {'expected_head': 0, 'payload': document(), **({} if request_id is None else {'request_id': request_id})}
        status, error = stub_post('/schedules/configuration', body)
        assert (status, error['code'], error['reason']) == (400, 'invalid_request', None), request_id


def test_e94_the_document_bound_comes_before_the_keyword_limit():
    payload = document(keywords=[{'key': f'k{i}', 'query': f'q{i}', 'subject_ids': ['\x01' * 500] * 30} for i in range(11)])
    status, error = stub_post('/schedules/configuration', {'request_id': rid(), 'expected_head': 0, 'payload': payload})
    assert (status, error['reason']) == (400, 'schedule_document_too_large')


def test_e106_only_the_first_failure_in_the_order_of_the_contract_is_returned():
    eleven = [keyword(i) for i in range(11)]
    bad_query = {**keyword(0), 'query': ''}
    bad_key = {**keyword(2), 'key': 'Bad'}
    cases = [
        (0, {**document(keywords=eleven), 'extra': 1}, 'invalid_schedule_request'),
        ('x', {**document(), 'extra': 1}, 'invalid_schedule_head'),
        (0, document(keywords=eleven, daily_at='25:00'), 'schedule_keyword_limit_exceeded'),
        (0, document(keywords=[keyword(0), {**keyword(1), 'query': ''}], timezone='Mars/Base'), 'invalid_keyword_schedule'),
        (0, document(keywords=[bad_query, keyword(1), bad_key]), 'invalid_keyword_schedule'),
    ]
    for head, payload, reason in cases:
        status, error = stub_post('/schedules/configuration', {'request_id': rid(), 'expected_head': head, 'payload': payload})
        assert (status, error['reason']) == (400, reason)


# AC4, AC10: each D1 reason (C5.1).

def emitted_strings() -> set[str]:
    """Every string constant of the Python source tree except the reason tuples of ``schedule_reads``."""
    found = set()
    for path in sorted((ROOT / 'src').rglob('*.py')):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        skipped = set()
        if path.name == 'schedule_reads.py':
            for node in tree.body:
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.endswith('REASONS') for t in node.targets):
                    skipped |= {id(item) for item in ast.walk(node)}
        found |= {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skipped}
    return found


def test_e38_each_d1_reason_has_an_emitter_a_text_in_both_locales_and_its_status_and_retry():
    emitted = emitted_strings()
    catalog = (ROOT / 'src/smi_review/static/client/catalogs.mjs').read_text(encoding='utf-8')
    english, korean = catalog.split('  ko: Object.freeze({', 1)
    groups = [(NOT_FOUND_REASONS, 404, 'not_found', 'same-read'), (CONFLICT_REASONS, 409, 'conflict', 'new-human-request'),
              (RECONCILIATION_REASONS, 409, 'conflict', 'operator-reconciliation'), (INVALID_REASONS, 400, 'invalid_request', 'new-human-request'),
              (CONFIGURATION_REASONS, 503, 'configuration_required', 'configuration-required')]
    assert sorted(code for group, *_ in groups for code in group) == sorted(D1_REASONS)
    for group, status, code, retry in groups:
        for reason in group:
            assert reason in emitted, reason
            assert f"'discovery.reason.{reason}':" in english and f"'discovery.reason.{reason}':" in korean.split('\n});', 1)[0], reason
            fault = d1_fault(EvidenceError(reason))
            assert (fault.status, fault.code, fault.retry_kind, fault.detail) == (status, code, retry, {'reason': reason}), reason


# Every S16 fixture is made through the owners (C8.1).

S16_TEST_FILES = ('test_discovery_api.py', 'test_discovery_owner.py', 'test_discovery_display.py', 'test_discovery_parity.py',
                  'test_discovery_retirement.py', 'test_discovery_docs.py', 'test_discovery_rows.py')
SQL_ROWS = {'e24', 'e25', 'e26', 'e27', 'e28', 'e98', 'e49', 'e99', 'e87', 'e105'}
SQL_WRITE = re.compile(r'\b(UPDATE|INSERT\s+INTO|DELETE\s+FROM|ALTER\s+TABLE|DROP|TRUNCATE)\b')


def test_e66_only_the_tamper_and_clock_rows_write_sql():
    writers = []
    for name in S16_TEST_FILES:
        text = (Path(__file__).parent / name).read_text(encoding='utf-8')
        writers.extend((name, node.name) for node in ast.parse(text).body
                       if isinstance(node, ast.FunctionDef) and SQL_WRITE.search(ast.get_source_segment(text, node) or ''))
    assert writers
    for name, function in writers:
        assert set(function.split('_')) & SQL_ROWS, (name, function)


# AC9: real runtime processes (S16-A03).

def test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart(stack, tmp_path):
    from runtime_support import Harness
    from test_runtime_process import config as runtime_config, spawn, stop, until
    h = Harness(stack, tmp_path)
    h.runtime()
    path = runtime_config(tmp_path, h.manifest, interval=2)
    client = Api(ReviewApp(h.db))

    def states() -> dict[str, dict]:
        return {item['instance_id']: item for item in ok(client, '/runtime/health')[0]['instances']}

    def started(known: set[str]) -> dict:
        return until(lambda: next((item for key, item in states().items() if key not in known and item['state'] == 'running'), None),
                     what='a new running instance')

    processes = []
    try:
        graceful = spawn(h.db, path)
        processes.append(graceful)
        first = started(set())
        stop(graceful)
        assert states()[first['instance_id']]['state'] == 'stopped'

        killed = spawn(h.db, path)
        processes.append(killed)
        second = started({first['instance_id']})
        killed.send_signal(signal.SIGKILL)
        killed.wait(30)
        assert states()[second['instance_id']]['state'] == 'stale'

        paused = spawn(h.db, path)
        processes.append(paused)
        third = started({first['instance_id'], second['instance_id']})
        # An instance reads as running before its first tick: wait for the tick, so the last two assertions compare saved values.
        third = until(lambda: states()[third['instance_id']] if states()[third['instance_id']]['last_tick_at'] else None, what='a tick')
        paused.send_signal(signal.SIGSTOP)
        try:
            while True:
                item = states()[third['instance_id']]
                now = datetime.now(UTC)
                age = (now - datetime.fromisoformat(item['heartbeat_at'])).total_seconds()
                if item['state'] == 'stale':
                    assert age > 6
                    break
                assert item['state'] == 'running' and age <= 6.5
                time.sleep(0.2)
        finally:
            paused.send_signal(signal.SIGCONT)
        stop(paused)

        restarted = spawn(h.db, path)
        processes.append(restarted)
        fourth = started({first['instance_id'], second['instance_id'], third['instance_id']})
        latest = until(lambda: states()[fourth['instance_id']] if states()[fourth['instance_id']]['last_tick_at'] else None, what='a tick')
        assert latest['last_tick_at'] > third['last_tick_at'] and latest['next_due'] is not None
        assert latest['next_due'] != third['next_due']
    finally:
        for process in processes:
            stop(process)
