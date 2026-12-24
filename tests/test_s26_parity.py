"""S26 AC20 and AC1: each item P01–P60 of the parity map of the retired cost pages has its S1 place (E81, E146, E147, E158).

The legacy side is the committed fixtures of ``tests/fixtures/s26`` (``make_legacy.py`` wrote them from real owner rows at the
base): each item names a text that the legacy page held. The S1 side is a real S1 body of a real ledger (``s26_ledger.build``)
rendered by the real client module (``tests/client/spending-render.mjs``), or the real shell of ``ReviewApp``.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import uuid
from pathlib import Path

import pytest

from s26_ledger import build
from s26_support import S1, render
from test_tasks import HUMAN, WORKER

ROOT = Path(__file__).parents[1]
FIXTURES = ROOT / 'tests' / 'fixtures' / 's26'


def legacy(name: str) -> str:
    """The visible text of one legacy fixture: tags removed, entities decoded, white space joined."""
    raw = (FIXTURES / f'legacy-{name}.html').read_text(encoding='utf-8')
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', raw)))


def legacy_html(name: str) -> str:
    return (FIXTURES / f'legacy-{name}.html').read_text(encoding='utf-8')


def manifest_failures(directory: Path) -> list[str]:
    """The names whose SHA-256 differs from ``MANIFEST.sha256`` of ``directory``, and the fixtures that the manifest omits."""
    listed = dict(reversed(line.split('  ', 1)) for line in (directory / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines())
    wrong = [name for name, value in listed.items() if hashlib.sha256((directory / name).read_bytes()).hexdigest() != value]
    present = {path.name for path in directory.glob('legacy-*')}
    return sorted(wrong + sorted(present - set(listed)))


def read(s1: S1, path: str, status: int = 200) -> dict:
    got, envelope = s1.get(path)
    assert got == status, (path, envelope.get('error'))
    return envelope


def joined(page: dict) -> str:
    return '\n'.join(page['text'])


ALL_ITEMS = {f'P{number:02d}' for number in range(1, 61)}
SEEN: set[str] = set()


def item(name: str, legacy_page: str, needle: str, condition: bool) -> None:
    """One parity item: the legacy page held ``needle``, and the S1 place holds (``condition``)."""
    assert needle in legacy(legacy_page), (name, legacy_page, needle)
    assert condition, name
    SEEN.add(name)


@pytest.fixture
def ledger(stack, tmp_path):
    return build(stack, tmp_path)


def test_e158_each_fixture_has_its_manifest_hash_and_one_changed_byte_fails(tmp_path):
    assert manifest_failures(FIXTURES) == []
    for path in FIXTURES.glob('legacy-*'):
        shutil.copy(path, tmp_path / path.name)
    shutil.copy(FIXTURES / 'MANIFEST.sha256', tmp_path / 'MANIFEST.sha256')
    target = tmp_path / 'legacy-detail-synthetic.html'
    data = bytearray(target.read_bytes())
    data[len(data) // 2] ^= 1
    target.write_bytes(bytes(data))
    assert manifest_failures(tmp_path) == ['legacy-detail-synthetic.html']


def test_e81_index_parity(ledger):
    s1 = S1(ledger.costs.db)
    first = read(s1, '/spending/operations?limit=2')
    page = render('overview', None, {'/spending': read(s1, '/spending'), '/spending/operations': first})
    text = joined(page)
    item('P02', 'index-two', 'Usage and costs', page['title'] == 'Spending')
    item('P03', 'index-two', 'Coverage beyond configured records is unknown.',
         'operations' in page['notes'] and 'Coverage beyond configured records is unknown.' in text
         and isinstance(first['data']['operation_count'], int))
    rows = first['data']['operations']
    item('P04', 'index-two', 'responses', all([f"/costs/{row['operation_id']}", row['service']] in page['links'] for row in rows))
    item('P05', 'index-two', 'responses-v1', 'method' in page['fields'] and any(row['method'] in text for row in rows))
    item('P06', 'index-two', 'provider_reported', 'coverage_status' in page['fields'])
    item('P08', 'index-two', 'Newest 100 operations.', isinstance(first['data']['next_cursor'], str) and 'Load more' in text)
    assert '/costs/' in legacy_html('index-two')
    # P07: an empty SR2 page (a configured scope with no operation) shows the empty text.
    assert s1.configure()[0] == 200
    empty = read(s1, '/spending/operations?scope=model-usd')
    assert empty['data']['operations'] == []
    blank = render('overview', None, {'/spending': read(s1, '/spending'), '/spending/operations': empty})
    item('P07', 'index-empty', 'No recorded operations. Cost is unknown.', 'No recorded operations. Cost is unknown.' in joined(blank))


def test_e81_detail_parity(ledger):
    s1 = S1(ledger.costs.db)
    ops = ledger.operations
    pages, bodies = {}, {}
    for name in ('settled', 'provider', 'forecast', 'violated', 'refused', 'declared'):
        bodies[name] = read(s1, f'/spending/operations/{ops[name]}')
        pages[name] = render('operation', ops[name], {f'/spending/operations/{ops[name]}': bodies[name]})
    settled, provider, forecast, violated = pages['settled'], pages['provider'], pages['forecast'], pages['violated']
    fields = set(settled['fields'])
    text = joined(settled)
    item('P09', 'detail-synthetic', 'Cost detail', settled['title'] == 'Cost detail')
    item('P10', 'detail-synthetic', 'synthetic-local', 'provider' in fields)
    item('P11', 'detail-synthetic', 'fixture-meter', 'service' in fields and 'fixture-meter' in text)
    item('P12', 'detail-synthetic', 'metered', 'classification' in fields)
    item('P13', 'detail-synthetic', 'No commercial charge. Measured units and rates are synthetic development inputs.',
         'basisSynthetic' in settled['notes'])
    item('P14', 'detail-provider', 'Provider-reported usage valued at explicit configured rates.', 'basisProvider' in provider['notes'])
    item('P15', 'detail-synthetic', 'Enforced synthetic monetary ceiling.', 'ceilingSynthetic' in settled['notes'])
    item('P16', 'detail-provider', 'Configured provider monetary admission ceiling.', 'ceilingProvider' in provider['notes'])
    item('P17', 'detail-forecast', 'No enforced monetary ceiling.', 'ceilingNone' in forecast['notes'])
    item('P18', 'detail-synthetic', 'Scope ceiling: 1 USD', 'ceiling_amount' in fields and 'No scope ceiling' in joined(pages['refused']))
    item('P19', 'detail-synthetic', '"max_units"', 'max_units' in fields)
    item('P20', 'detail-synthetic', '"reserved_amount"', 'reserved_amount' in fields)
    item('P21', 'detail-synthetic', '"state": "settled"', 'state' in fields and 'Settled' in text)
    item('P22', 'detail-synthetic', '"reason": null', 'reason' in fields)
    item('P23', 'detail-forecast', 'Admission: null', 'No admission is recorded' in joined(forecast))
    allowance = ('scope_id', 'currency', 'period_start', 'period_end', 'classification')
    item('P24', 'detail-synthetic', 'Authoritative scope allowance:', all(key in fields for key in allowance) and '"scope_id"' not in text)
    item('P25', 'detail-synthetic', '"paused"', all(key in fields for key in ('ceiling_amount', 'paused', 'operator_id', 'updated_at')))
    item('P26', 'detail-synthetic', '"available_amount"', all(key in fields for key in ('actual_amount', 'outstanding_amount',
         'declared_commitment_amount', 'available_amount', 'over_ceiling_amount')))
    item('P27', 'detail-synthetic', '"blocked_reason"', all(key in fields for key in ('enforced_monetary_control', 'blocked_reason', 'decision')))
    item('P28', 'detail-synthetic', 'Known charge bound: 0.125 USD', 'known_charge_bound' in fields and '0.125' in text
         and 'Unknown' in joined(forecast))
    item('P29', 'detail-synthetic', 'Bound status', 'bound_status' in fields)
    item('P30', 'detail-synthetic', 'Billing state', 'billing_state' in fields)
    item('P31', 'detail-synthetic', 'Meter health', 'meter_health' in fields)
    item('P32', 'detail-synthetic', 'Enforcement basis', 'enforcement_basis' in fields)
    item('P33', 'detail-synthetic', 'Billing lag bound: Unknown.', 'billingLag' in settled['notes'])
    item('P34', 'detail-synthetic', 'No zero-overshoot guarantee', 'noZeroOvershoot' in settled['notes'])
    item('P35', 'detail-synthetic', 'Synthetic measured amount: 0.125 USD', 'Synthetic measured amount' in text)
    item('P36', 'detail-provider', 'Configured-rate provider-reported amount:', 'Configured-rate provider-reported amount' in joined(provider))
    item('P37', 'detail-forecast', 'Forecasts: 12000 KRW', 'forecasts' in forecast['fields'] and '12000' in joined(forecast))
    item('P38', 'detail-synthetic', 'Outstanding commitments:', 'commitments' in fields)
    item('P39', 'detail-meter-failure', 'Coverage: meter_failure', 'coverage' in fields and 'status' in fields)
    item('P40', 'detail-synthetic', 'Unknown cost: False', 'unknown_cost' in fields)
    item('P41', 'detail-synthetic', 'Declared commitments do not authorize work', 'commitments' in settled['notes'])
    task_link = [f'/tasks/{ledger.task_id}', 'Exact task']
    item('P42', 'detail-task', 'Exact task', task_link in settled['links'])
    item('P43', 'detail-task', 'Attempt ', 'attempt_id' in fields and ledger.attempt_id in text)
    item('P44', 'detail-synthetic', 'Operation:', 'operation_id' in fields and ops['settled'] in text)
    item('P45', 'detail-synthetic', 'Workspace:', 'workspace_id' in fields)
    item('P46', 'detail-synthetic', 'Actor:', 'actor_id' in fields and 'kind' in fields)
    item('P47', 'detail-synthetic', 'Method:', 'method' in fields)
    item('P48', 'detail-synthetic', 'Configuration:', 'scope' in fields and all(key in fields for key in ('unit', 'rate_version', 'unit_rate')))
    reconciled = set(violated['fields'])
    item('P49', 'detail-reconciled', 'Entries and provenance:', 'entries' in reconciled and 'entry_count' in reconciled)
    item('P50', 'detail-reconciled', 'Final reconciliations:', 'reconciliations' in reconciled)
    item('P51', 'detail-reconciled', 'Meter recoveries:', 'meter_recoveries' in reconciled)
    item('P52', 'detail-meter-failure', 'Unresolved identities:', {'unresolved', 'unresolved_counts'} <= set(pages['declared']['fields']))
    item('P53', 'detail-synthetic', 'Cost detail', {'request_id', 'created_at'} <= fields)
    assert not any('{' in line or '"' in line for line in settled['text'])


def test_e81_task_parity(ledger):
    s1 = S1(ledger.costs.db)
    task_id = ledger.task_id
    body = read(s1, f'/spending/tasks/{task_id}')
    page = render('task', task_id, {f'/spending/tasks/{task_id}': body})
    text, rows = joined(page), body['data']['operations']
    assert len(rows) == 2
    item('P02', 'task-two', 'Usage and costs', page['title'] == 'Task costs')
    item('P04', 'task-two', 'fixture-meter', all([f"/costs/{row['operation_id']}", row['service']] in page['links'] for row in rows))
    item('P58', 'task-two', 'Cost operation ', all([f"/costs/{row['operation_id']}", row['operation_id']] in page['links'] for row in rows))
    item('P54', 'task-two', 'Current cost control', all(key in page['fields'] for key in ('coverage_status', 'known_charge_bound', 'allowances'))
         and page['notes'].count('billingLag') == 1 and page['notes'].count('noZeroOvershoot') == 1)
    item('P55', 'task-two', 'Attributable usage and costs', 'Attributable usage and costs' in text and 'taskNote' in page['notes'])
    item('P09', 'task-two', 'Cost detail', all([f"/costs/{row['operation_id']}", row['service']] in page['links'] for row in rows))
    for name, key in (('P28', 'known_charge_bound'), ('P29', 'bound_status'), ('P30', 'billing_state'), ('P31', 'meter_health'),
                      ('P32', 'enforcement_basis'), ('P05', 'method'), ('P06', 'coverage_status')):
        assert key in page['fields'], name
    # P56: 101 attributed operations make SR4 truncated.
    for number in range(99):
        ledger.costs.begin_operation('forecast-krw', WORKER, request_id=f'more-{number}', method='planning-v1', task_id=task_id,
                                     attempt_id=ledger.attempt_id)
    truncated = read(s1, f'/spending/tasks/{task_id}')
    assert truncated['data']['truncated'] is True
    item('P56', 'task-truncated', 'Cost operation history truncated', 'taskTruncated' in render('task', task_id,
         {f'/spending/tasks/{task_id}': truncated})['notes'])
    # P07, P57: a task without an operation.
    scope = ledger.tasks.read(task_id, HUMAN)['scope']
    queued = ledger.tasks.submit_campaign(scope['campaign_id'], HUMAN, request_id='parity-empty', brief_id=scope['brief_id'],
                                          purpose='Fill campaign account coverage')['task_id']
    empty = read(s1, f'/spending/tasks/{queued}')
    assert empty['data']['operations'] == [] and empty['data']['coverage'] == 'unknown'
    shown = joined(render('task', queued, {f'/spending/tasks/{queued}': empty}))
    item('P57', 'task-none', 'No recorded attributable operation. Cost is unknown.', 'No recorded attributable operation. Cost is unknown.' in shown)
    item('P07', 'task-none', 'No recorded attributable operation.', 'No recorded attributable operation. Cost is unknown.' in shown)
    # P59: an unknown operation or task is a 404 of the read and the not-found text of the screen.
    unknown = str(uuid.uuid4())
    missing_task = render('task', unknown, {f'/spending/tasks/{unknown}': read(s1, f'/spending/tasks/{unknown}', 404)})
    missing_operation = render('operation', unknown, {f'/spending/operations/{unknown}': read(s1, f'/spending/operations/{unknown}', 404)})
    item('P59', 'task-unknown', 'acquisition_task_not_found', 'This task has no recorded cost attribution.' in joined(missing_task)
         and 'This cost operation does not exist.' in joined(missing_operation))


SPELLINGS = (str.upper, lambda value: '{' + value + '}', lambda value: value.replace('-', ''), lambda value: 'urn:uuid:' + value)


def test_ac1_e147_the_shell_addresses_titles_spellings_and_base_statuses(ledger):
    """P01, P59, P60: the shell of each address, the titles of the base, the canonical ID and the base status of each variant."""
    app = S1(ledger.costs.db).app
    operation, task_id = ledger.operations['settled'], ledger.task_id
    for path, title, mount in (('/costs', 'Usage and costs', 'data-spending-view="overview"'),
                               (f'/costs/{operation}', 'Cost detail', f'data-operation-id="{operation}"'),
                               (f'/tasks/{task_id}/costs', 'Task costs', f'data-task-id="{task_id}"')):
        response = app.handle('GET', path)
        page = response.body.decode()
        assert response.status == 200, path
        assert f'<title>{title} · ' in page and mount in page and 'data-spending' in page
        assert '0.125' not in page and 'fixture-meter' not in page
    item('P01', 'index-two', 'Usage and costs', True)
    for spelling in SPELLINGS:
        page = app.handle('GET', f'/costs/{spelling(operation)}')
        assert page.status == 200 and f'data-operation-id="{operation}"' in page.body.decode()
    item('P60', 'detail-synthetic', 'Cost detail', True)
    unknown = app.handle('GET', f'/costs/{uuid.uuid4()}')
    malformed = app.handle('GET', '/costs/<b>x')
    assert unknown.status == 200 and malformed.status == 200
    assert 'data-operation-id="&lt;b&gt;x"' in malformed.body.decode() and '<b>x' not in malformed.body.decode()
    assert app.handle('GET', f'/tasks/{uuid.uuid4()}/costs').status == 200
    item('P59', 'task-unknown', 'acquisition_task_not_found', True)
    statuses = json.loads((FIXTURES / 'legacy-statuses.json').read_text(encoding='utf-8'))
    paths = {'/costs/': '/costs/', '/costs/{id}/': f'/costs/{operation}/', '/tasks/{id}/costs/': f'/tasks/{task_id}/costs/',
             '/costs?x=1': '/costs?x=1', '/costs/{id}?x=1': f'/costs/{operation}?x=1', '/tasks/{id}/costs?x=1': f'/tasks/{task_id}/costs?x=1',
             'HEAD /costs': '/costs', 'HEAD /costs/{id}': f'/costs/{operation}', 'HEAD /tasks/{id}/costs': f'/tasks/{task_id}/costs'}
    assert set(paths) == set(statuses)
    for label, path in paths.items():
        assert app.handle('HEAD' if label.startswith('HEAD') else 'GET', path).status == statuses[label], label


def test_e109_a_malformed_an_uppercase_and_an_unknown_task_address(ledger):
    """E109: each shell is 200; a malformed ID reads nothing; an uppercase ID is canonical and SR3 shows; an unknown task is SR4 404."""
    s1 = S1(ledger.costs.db)
    malformed = s1.app.handle('GET', '/costs/not-a-uuid')
    assert malformed.status == 200 and 'data-operation-id="not-a-uuid"' in malformed.body.decode()
    page = render('operation', 'not-a-uuid', {})
    assert page['reads'] == [] and 'This cost operation does not exist.' in page['text']
    operation = ledger.operations['settled']
    upper = s1.app.handle('GET', f'/costs/{operation.upper()}')
    assert upper.status == 200 and f'data-operation-id="{operation}"' in upper.body.decode()
    status, detail = s1.get(f'/spending/operations/{operation}')
    assert status == 200
    page = render('operation', operation, {f'/spending/operations/{operation}': detail})
    assert page['reads'] == [f'/spending/operations/{operation}'] and 'This cost operation does not exist.' not in page['text']
    assert ['known_charge_bound', '0.125 USD'] in page['rows']
    unknown = str(uuid.uuid4())
    assert s1.app.handle('GET', f'/tasks/{unknown}/costs').status == 200
    status, missing = s1.get(f'/spending/tasks/{unknown}')
    assert status == 404 and missing['error']['reason'] == 'cost_task_attribution_not_found'
    page = render('task', unknown, {f'/spending/tasks/{unknown}': missing})
    assert 'This task has no recorded cost attribution.' in page['text']


def test_e81_every_parity_item_has_a_check():
    """Each item P01–P60 appears in a check of this file (the parity map has no unchecked row)."""
    source = Path(__file__).read_text(encoding='utf-8')
    named = set(re.findall(r"item\('(P\d\d)'", source)) | set(re.findall(r"\('(P\d\d)', '", source))
    assert named == ALL_ITEMS, sorted(ALL_ITEMS ^ named)
