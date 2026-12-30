"""S16 gate fix: damaged stored schedule values in every field, every read and every command (E24, E87, E98, AC14).

Catalog C3.7 forms go into each stored jsonb field by SQL on real PostgreSQL: integers of 5,000 digits (both signs;
control 4,300 digits), ``10**400`` and ``-10**400``, ``1e400`` and ``-1e400``, wrong types, nesting 10,000 (control
5,000) and nesting one above the read bound ``stored.MAX_DEPTH``. PostgreSQL stores ``1e400`` as the exact integer
``10**400``, so that form reads like ``10**400``. Expected values are literals of the contract rows.
The structural test reads the schedule package with ``ast`` and requires the damage-aware loader for every load of a
stored jsonb column; it also runs on the code before this fix and finds the tick.
"""

from __future__ import annotations

import ast
import json
import re
import time
import uuid
from pathlib import Path

import pytest
from psycopg import sql as psql

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import DAMAGED, intact
from smi_tasks.schedules import DOCUMENT_KEYS
from smi_tasks.schedules.stored import DECODE_DEPTH, MAX_DEPTH, bounded, bounded_loads
from decisions_support import Api, sql
from test_discovery_api import app_for, ok, refused
from test_discovery_owner import UNREADABLE, tables, tamper
from test_schedules import Clock, config, scheduled
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive

ROOT = Path(__file__).parents[1]
PACKAGE = 'src/smi_tasks/schedules'
REFUSED = 'schedule_state_unreadable'

BIG = '5' + '0' * 4_999            # 5,000 digits: above the Python integer text limit
CONTROL = '4' + '0' * 4_299        # 4,300 digits: the Python limit, decodes
HUGE = '1' + '0' * 400             # 10**400
NUMBERS = [BIG, '-' + BIG, CONTROL, '-' + CONTROL, HUGE, '-' + HUGE, '1e400', '-1e400']
WRONG = {'timezone': ['5', '[]', '{}', 'true'], 'daily_at': ['900', '[]', '{}', 'true'],
         'lookback_days': ['"7"', '[]', '{}', 'true', '7.5'], 'daily_allowance': ['"50"', '[]', '{}', 'false', '0.5'],
         'keywords': ['"x"', '{}', '[42]', '5']}


# The failure kinds of one collected case: a failed assertion, a missing refusal (pytest `Failed`), an owner refusal, a field that
# a whole-document unreadable value does not hold (`KeyError`) and the crashes seen before the gate fix (a damaged value in
# `json.dumps`, a decoder recursion).
CASE_FAILURES = (AssertionError, pytest.fail.Exception, EvidenceError, KeyError, TypeError, ValueError, RecursionError)


def rid() -> str:
    return str(uuid.uuid4())


def nested(depth: int) -> str:
    return '[' * depth + ']' * depth


def field_cases() -> list[tuple[str, str]]:
    """(field, stored JSON) for every field and form; each reads as only that field unreadable (S16-Q7)."""
    cases = [(name, value) for name in DOCUMENT_KEYS for value in NUMBERS + WRONG[name]]
    cases += [(name, nested(5_000)) for name in DOCUMENT_KEYS]      # deeper than the read bound
    cases += [(name, nested(MAX_DEPTH + 1)) for name in DOCUMENT_KEYS]
    # S16-R2-C1: deeper than the C decoder limit of 3.12 and 3.13 (about 9,938); the result is the same on each interpreter.
    # 16,000 is near the deepest jsonb that PostgreSQL stores (about 16,371 at the default `max_stack_depth`).
    cases += [(name, nested(depth)) for name in DOCUMENT_KEYS for depth in (10_000, 16_000)]
    return cases


def set_field(db, name: str, value: str) -> None:
    tamper(db, psql.SQL('UPDATE keyword_schedule_configurations SET document=jsonb_set(document,{},%s::jsonb)').format(
        psql.Literal('{' + name + '}')), (value,))


def restore(db) -> None:
    tamper(db, 'UPDATE keyword_schedule_configurations SET document=%s::jsonb', (json.dumps(config()),))


def commands_refuse(owner, db) -> None:
    """DC1, DC2 offline and live, DC3 (``readable_mode``) and the runtime tick: 409 ``schedule_state_unreadable``, no row."""
    before = tables(db)
    calls = {'DC1': lambda: owner.save_settings(config(), HUMAN, expected_version=1, request_id=rid()),
             'DC2 offline': lambda: owner.change_activation(HUMAN, expected_version=1, live=False, request_id=rid()),
             'DC2 live': lambda: owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid()),
             'DC3': lambda: owner.tick(WORKER, readable_mode=True), 'runtime tick': lambda: owner.tick(WORKER)}
    for call in calls.values():
        with pytest.raises(EvidenceError, match=REFUSED):
            call()
    assert tables(db) == before


def test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable(stack, tmp_path):
    """Defect 1: the byte measure ran before the damage check, so a damaged field gave 503 (DR1, DR2)."""
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    cases = field_cases()
    assert len(cases) == 82
    failures = []
    for name, value in cases:
        restore(tasks.db)
        set_field(tasks.db, name, value)
        try:
            view, version = owner.read(HUMAN)['document'], owner.read_configuration(1, HUMAN)['document']
            assert view[name] == version[name] == UNREADABLE
            assert {k: view[k] for k in DOCUMENT_KEYS if k != name} == {k: config()[k] for k in DOCUMENT_KEYS if k != name}
            assert version == view
            commands_refuse(owner, tasks.db)
        except CASE_FAILURES as error:  # collect every failing case, then fail once with the list
            failures.append((name, value[:24], len(value), type(error).__name__, str(error)[:120]))
    assert failures == []


def test_e24_the_controls_and_a_readable_document_above_the_bound_keep_their_rules(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    set_field(tasks.db, 'daily_allowance', str(MAX_DEPTH))
    assert owner.read(HUMAN)['document']['daily_allowance'] == MAX_DEPTH                    # a readable value reads
    restore(tasks.db)
    tamper(tasks.db, "UPDATE keyword_schedule_configurations SET document=jsonb_set(document,'{keywords,0,query}',to_jsonb(repeat('q', 270000)))")
    assert owner.read(HUMAN)['document'] == owner.read_configuration(1, HUMAN)['document'] == UNREADABLE  # whole document
    restore(tasks.db)
    set_field(tasks.db, 'daily_allowance', BIG)
    tamper(tasks.db, "UPDATE keyword_schedule_configurations SET document=jsonb_set(document,'{keywords,0,query}',to_jsonb(repeat('q', 270000)))")
    assert owner.read(HUMAN)['document'] == UNREADABLE                                       # damage and size together


def test_e24_dr1_and_dr2_answer_200_over_loopback_with_a_5000_digit_daily_allowance(stack, tmp_path):
    """The named input of defect 1, through HTTP: only `daily_allowance` is unreadable; DC1, DC2 and DC3 are 409."""
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    set_field(tasks.db, 'daily_allowance', BIG)
    client = Api(app_for(tasks, Clock()))
    current = ok(client, '/schedules')[0]['current']['document']
    assert current['daily_allowance'] == UNREADABLE and current['keywords'] == config()['keywords']
    assert ok(client, '/schedules/configurations/1')[0]['document'] == current
    before = tables(tasks.db)
    for path, payload, head in (('/schedules/configuration', config(), 1), ('/schedules/activation', {'mode': 'offline', 'confirmed': True}, 1),
                                ('/schedules/tick', {}, None)):
        assert refused(client, path, payload, head) == (409, 'conflict', REFUSED)
    assert tables(tasks.db) == before


AUTHORITY = '{"route": "brightdata-tiktok-keyword", "x": %s}'
AUTHORITY_DAMAGE = [AUTHORITY % value for value in (BIG, '-' + BIG, nested(MAX_DEPTH))] + [
    nested(10_000), '{"route": "brightdata-tiktok-keyword", "x": ' + nested(5_000) + '}']
# (stored, expected x): PostgreSQL stores 1e400 as the exact integer 10**400, so it reads like HUGE.
AUTHORITY_CONTROLS = [(AUTHORITY % value, expected) for value, expected in (
    (CONTROL, int(CONTROL)), ('-' + CONTROL, -int(CONTROL)), (HUGE, 10 ** 400), ('1e400', 10 ** 400), ('-1e400', -10 ** 400),
    (nested(MAX_DEPTH - 1), json.loads(nested(MAX_DEPTH - 1))))]


def test_e98_a_damaged_route_authority_reads_mode_unreadable_and_every_tick_refuses_before_any_write(stack, tmp_path):
    """Defect 2: the tick read `route_authority` with the plain decoder; a damaged authority raised (503) or ticked."""
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    failures = []
    for value in AUTHORITY_DAMAGE:
        tamper(tasks.db, 'UPDATE keyword_schedule_configurations SET route_authority=%s::jsonb', (value,))
        try:
            view = owner.read(HUMAN)
            version = view['configurations'][-1]
            assert (version['mode'], version['route_authority'], view['live_activation']) == (UNREADABLE, UNREADABLE, False)
            assert owner.read_configuration(1, HUMAN)['mode'] == UNREADABLE
            before = tables(tasks.db)
            for call in (lambda: owner.save_settings(config(), HUMAN, expected_version=1, request_id=rid()),
                         lambda: owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid()),
                         lambda: owner.tick(WORKER, readable_mode=True), lambda: owner.tick(WORKER)):
                with pytest.raises(EvidenceError, match=REFUSED):
                    call()
            assert tables(tasks.db) == before
        except CASE_FAILURES as error:  # collect every failing case
            failures.append((value[:40], type(error).__name__, str(error)[:120]))
    assert failures == []
    # DC2 offline stays accepted when only the mode is unreadable (AC4).
    assert owner.change_activation(HUMAN, expected_version=1, live=False, request_id=rid()) == {
        'status': 'deactivated', 'version': 2, 'mode': 'offline'}


def test_e98_route_authority_controls_read_as_live(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    for value, expected in AUTHORITY_CONTROLS:
        tamper(tasks.db, 'UPDATE keyword_schedule_configurations SET route_authority=%s::jsonb', (value,))
        version = owner.read(HUMAN)['configurations'][-1]
        assert version['mode'] == 'live' and version['route_authority'] == {'route': 'brightdata-tiktok-keyword', 'x': expected}


def test_e98_dc3_over_loopback_is_409_for_a_route_authority_nested_10000_deep(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    tamper(tasks.db, 'UPDATE keyword_schedule_configurations SET route_authority=%s::jsonb', (nested(10_000),))
    client = Api(app_for(tasks, Clock('2026-10-04T01:00:00+00:00')))
    data, actions = ok(client, '/schedules')
    assert (data['mode'], data['live_authority'], actions) == (UNREADABLE, {'state': 'unreadable', 'reason': None}, ['change_activation'])
    before = tables(tasks.db)
    assert refused(client, '/schedules/tick', {}) == (409, 'conflict', REFUSED)
    assert tables(tasks.db) == before
    assert sql(tasks.db, 'SELECT count(*) AS n FROM keyword_schedule_occurrences')[0]['n'] == 0


# Structural test: every load of a stored jsonb column of the schedule tables is damage-aware.

JSONB = {'document', 'route_authority', 'context'}
TABLES = ('keyword_schedule_configurations', 'keyword_schedule_occurrences')
# The plain loads that stay, each with its reason (plan notes 7.2).
EXEMPT = {('allowance.py', 'admit'): 'worker canonical admission, outside the S16 contract (known limit)',
          ('__init__.py', 'require_occurrence'): 'reads the occurrence that the same tick transaction wrote'}


def raw_columns(statement: str) -> set[str]:
    """The stored jsonb columns (or ``*``) that a SELECT of a schedule table decodes in the driver."""
    found = set()
    for columns, table in re.findall(r'SELECT\s+(.+?)\s+FROM\s+(\w+)', statement, flags=re.S):
        if table in TABLES:
            for column in (part.strip() for part in columns.split(',')):
                if column == '*' or column in JSONB:
                    found.add(column)
    return found


def plain_loads(source: str, name: str, loader: str = 'bounded_loads') -> list[tuple[str, int, set[str]]]:
    """(function, line, columns) for each execute of a raw jsonb SELECT on a cursor without ``set_json_loads(<loader>, …)``."""
    tree = ast.parse(source)
    constants = {target.id: node.value.value for node in tree.body if isinstance(node, ast.Assign)
                 for target in node.targets if isinstance(target, ast.Name) and isinstance(node.value, ast.Constant)
                 and isinstance(node.value.value, str)}
    constants.update({target.id: ''.join(part.value for part in node.value.elts if isinstance(part, ast.Constant))
                      for node in tree.body if isinstance(node, ast.Assign) and isinstance(node.value, ast.Tuple)
                      for target in node.targets if isinstance(target, ast.Name)})
    found = []
    for function in (node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)):
        marked = {call.args[1].id for call in ast.walk(function) if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                  and call.func.id == 'set_json_loads' and len(call.args) == 2 and isinstance(call.args[0], ast.Name)
                  and call.args[0].id == loader and isinstance(call.args[1], ast.Name)}
        for call in (node for node in ast.walk(function) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                     and node.func.attr == 'execute' and node.args):
            first = call.args[0]
            text = (first.value if isinstance(first, ast.Constant) and isinstance(first.value, str)
                    else constants.get(first.id, '') if isinstance(first, ast.Name) else '')
            receiver = call.func.value.id if isinstance(call.func.value, ast.Name) else None
            columns = raw_columns(text)
            if columns and receiver not in marked and (name, function.name) not in EXEMPT:
                found.append((function.name, call.lineno, columns))
    return found


def test_every_stored_jsonb_load_of_the_schedule_owner_is_damage_aware():
    files = sorted((ROOT / PACKAGE).glob('*.py'))
    assert {path.name for path in files} >= {'__init__.py', 'allowance.py', 'stored.py'}
    assert {path.name: plain_loads(path.read_text(), path.name) for path in files if plain_loads(path.read_text(), path.name)} == {}
    # The exempt sites still exist, so the list holds no stale entry.
    for file, function in EXEMPT:
        assert re.search(rf'def {function}\(', (ROOT / PACKAGE / file).read_text())


# The three cursor forms of the scan: the plain decoder, `marked_loads` and `bounded_loads`.
CURSORS = """
def plain(connection):
    connection.execute('SELECT version,document::text AS document,route_authority FROM keyword_schedule_configurations')

def marked(connection):
    cursor = connection.cursor()
    set_json_loads(marked_loads, cursor)
    cursor.execute('SELECT route_authority FROM keyword_schedule_configurations')

def bounded(connection):
    cursor = connection.cursor()
    set_json_loads(bounded_loads, cursor)
    cursor.execute('SELECT * FROM keyword_schedule_occurrences')
"""


def test_the_structural_scan_finds_a_plain_load():
    """The control of the scan: a tick that reads `route_authority` with the plain decoder is a finding."""
    assert [(function, columns) for function, _, columns in plain_loads(CURSORS, '__init__.py', 'marked_loads')] == [
        ('plain', {'route_authority'}), ('bounded', {'*'})]
    assert raw_columns('SELECT version,document::text AS document,route_authority FROM keyword_schedule_configurations') == {'route_authority'}
    assert raw_columns('SELECT version,document::text AS document FROM keyword_schedule_configurations') == set()
    assert raw_columns('SELECT * FROM keyword_schedules') == set()        # near miss: a table without stored jsonb


def test_s16_r2_c1_the_scan_finds_a_cursor_of_the_decoder_that_depends_on_the_recursion_limit():
    """The control of the scan: a cursor with `marked_loads` is a finding, because its result depends on the decoder limit."""
    assert [(function, columns) for function, _, columns in plain_loads(CURSORS, '__init__.py')] == [
        ('plain', {'route_authority'}), ('marked', {'route_authority'})]


def test_s16_r2_c1_only_the_bounded_loader_of_the_schedule_owner_calls_marked_loads():
    """`stored.bounded_loads` is the one decoder of stored schedule jsonb; no other module of the package names `marked_loads`."""
    names = {path.name: sorted({node.id for node in ast.walk(ast.parse(path.read_text())) if isinstance(node, ast.Name) and node.id == 'marked_loads'}
                               | {alias.name for node in ast.walk(ast.parse(path.read_text())) if isinstance(node, ast.ImportFrom)
                                  for alias in node.names if alias.name == 'marked_loads'})
             for path in sorted((ROOT / PACKAGE).glob('*.py'))}
    assert {name: found for name, found in names.items() if found} == {'stored.py': ['marked_loads']}


def test_s16_r2_c1_the_loader_damages_only_the_too_deep_container_on_every_interpreter():
    """Pure: depths far above every decoder limit (3.14 refuses about 57,745) damage one field; the scan time grows linearly."""
    for depth in (DECODE_DEPTH + 1, 10_000, 100_000, 400_000):
        value = bounded_loads('{"a": ' + nested(depth) + ', "b": "x[{\\\\\\"]", "c": [1, {"d": "]}"}]}')
        assert (value['b'], value['c'], bounded(value['a'])) == ('x[{\\"]', [1, {'d': ']}'}], False), depth
        assert not intact(value['a'])
    control = bounded_loads(nested(DECODE_DEPTH))                     # the deepest container that the decoder gets stays
    assert intact(control)
    assert bounded_loads(b'{"x": [1, "[[["]}') == {'x': [1, '[[[']}     # the driver gives bytes
    assert bounded_loads('{"x": 1e400}')['x'] is DAMAGED                # the number rule of `marked_loads` stays
    assert bounded_loads('[' * 100_000) is DAMAGED and bounded_loads(b'\xff') is DAMAGED
    times = []
    for depth in (200_000, 400_000):
        started = time.perf_counter()
        bounded_loads(nested(depth))
        times.append(time.perf_counter() - started)
    assert times[1] < 4 * times[0] + 0.05, times


# S16 round 1 (S16-R1-C2, C3, C4, C6): the rules of the Answerer; expected values are literals of the rules.

def encoded(document) -> int:
    """The D1 encoded size (UTF-8 JSON, no spaces, no ASCII escapes), restated from the contract definition."""
    return len(json.dumps(document, ensure_ascii=False, separators=(',', ':')).encode())


def owner_maximum() -> dict:
    """The E12 document: 10 keywords, each query and each of 30 subjects 500 code points with U+0001 (929,856 bytes with `config`)."""
    filler = '\x01' * 499
    return config(keywords=[{'key': f'k{i}', 'query': filler + str(i), 'subject_ids': [filler + chr(0x41 + j) for j in range(30)]}
                            for i in range(10)])


def sized(target: int) -> dict:
    """An owner-valid document of exactly ``target`` encoded bytes: U+0001 subjects, then ASCII subjects that fill the rest."""
    document = config(keywords=[])
    for i in range(10):
        document['keywords'].append({'key': f'k{i}', 'query': f'q{i}', 'subject_ids': [f'{i}']})
        subjects = document['keywords'][-1]['subject_ids']
        while len(subjects) < 30:
            gap = target - encoded(document)
            if gap <= 0:
                break
            # A U+0001 subject of 500 code points adds 3,003 bytes; an ASCII subject of n code points adds n + 3 bytes.
            text = chr(0x41 + len(subjects)) + ('\x01' * 499 if gap > 3_600 else 'a' * min(499, gap - 4))
            subjects.append(text)
        if encoded(document) >= target:
            break
    assert encoded(document) == target, encoded(document)
    return document


def test_e12_an_owner_valid_document_above_the_bound_refuses_every_command(stack, tmp_path):
    """S16-R1-C2: a current document above 262,144 encoded bytes is unreadable state; every command refuses and writes nothing."""
    assert encoded(owner_maximum()) == 929_856
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    for document, readable in ((owner_maximum(), False), (sized(262_145), False), (sized(262_144), True)):
        tamper(tasks.db, 'TRUNCATE scheduled_post_days, keyword_schedule_configurations, keyword_schedules CASCADE')
        owner.configure(document, HUMAN, expected_version=0)
        client = Api(app_for(tasks, Clock('2026-10-04T01:00:00+00:00')))
        current = ok(client, '/schedules')[0]['current']['document']
        if readable:
            assert current == document
            before = tables(tasks.db)
            with pytest.raises(EvidenceError, match='schedule_activation_unchanged'):        # readable state: the next rule
                owner.change_activation(HUMAN, expected_version=1, live=False, request_id=rid())
            assert tables(tasks.db) == before
            continue
        assert current == UNREADABLE
        commands_refuse(owner, tasks.db)
        before = tables(tasks.db)
        for path, payload, head in (('/schedules/activation', {'mode': 'offline', 'confirmed': True}, 1), ('/schedules/tick', {}, None)):
            assert refused(client, path, payload, head) == (409, 'conflict', REFUSED)
        assert tables(tasks.db) == before


# Every intact object whose mode is unreadable: an empty object, no `route` key, an empty route, a route that is not a string.
MALFORMED_AUTHORITY = ['{}', '{"route": ""}', '{"other": 1}', '{"route": 5}']


def test_e24_e87_a_route_authority_of_unreadable_mode_reads_unreadable_in_dr1_and_dr2(stack, tmp_path):
    """S16-R1-C3: such an authority shows as the unreadable value in the authority field of every schedule read."""
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    client = Api(app_for(tasks, Clock()))
    failures = []
    for value in MALFORMED_AUTHORITY:
        tamper(tasks.db, 'UPDATE keyword_schedule_configurations SET route_authority=%s::jsonb', (value,))
        reads = {'DR1': ok(client, '/schedules')[0]['current']['route_authority'],
                 'DR2': ok(client, '/schedules/configurations/1')[0]['route_authority'],
                 'owner read': owner.read(HUMAN)['configurations'][-1]['route_authority'],
                 'owner DR2': owner.read_configuration(1, HUMAN)['route_authority']}
        failures += [(value, name) for name, view in reads.items() if view != UNREADABLE]
    assert failures == []


def test_ac4_dc3_and_the_runtime_tick_refuse_a_current_version_without_a_row(stack, tmp_path):
    """S16-R1-C4: a head that points to a version with no row is unreadable state for the screen tick and the runtime tick."""
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    client = Api(app_for(tasks, Clock('2026-10-04T01:00:00+00:00')))
    for head in (2, 123):
        tamper(tasks.db, 'UPDATE keyword_schedules SET current_version=%s', (head,))
        before = tables(tasks.db)
        assert refused(client, '/schedules/tick', {}) == (409, 'conflict', REFUSED)
        with pytest.raises(EvidenceError, match=REFUSED):
            owner.tick(WORKER)
        with pytest.raises(EvidenceError, match=REFUSED):
            owner.tick(WORKER, readable_mode=True)
        assert tables(tasks.db) == before


def test_ac14_the_allowance_fallback_reads_an_out_of_range_configuration_cap_as_unreadable(stack, tmp_path):
    """S16-R1-C6: with no day row, a stored cap outside 1 to 100,000 reads as unreadable (limit and remaining), and every
    command treats it as unreadable state. The day-row path (E27) is not this rule."""
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    client = Api(app_for(tasks, Clock()))
    for value, limit in (('100001', UNREADABLE), (HUGE, UNREADABLE), ('0', UNREADABLE), ('100000', 100_000), ('1', 1)):
        tamper(tasks.db, 'DELETE FROM scheduled_post_days')
        set_field(tasks.db, 'daily_allowance', value)
        allowance = ok(client, '/schedules')[0]['allowance']
        assert (value, allowance['limit'], allowance['remaining']) == (value, limit, limit)
        assert owner.read(HUMAN)['daily_allowance']['limit'] == limit
        if limit == UNREADABLE:
            commands_refuse(owner, tasks.db)
