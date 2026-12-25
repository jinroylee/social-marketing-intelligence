"""S26 AC2-AC5: the S1 reads SR1-SR4 through the real router over a real ledger (real producers, real PostgreSQL).

Expected values are literals or come from the strict owner reads of the same ledger, never from the code under test.
"""

from __future__ import annotations

import base64
import json
import uuid
from datetime import timedelta

import pytest

from smi_costs import CostScope, SyntheticOperationAdapter, SyntheticResult, UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext

from s26_ledger import END, SCOPES, START, build
from s26_support import MODEL, S1, digest, reason, rows
from support.clock import BASE
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive
SUMMARY = {'operation_id', 'scope_id', 'provider', 'service', 'currency', 'method', 'actor_kind', 'task_id', 'attempt_id', 'created_at',
           'coverage_status', 'unknown_cost', 'billing_state', 'meter_health', 'bound_status', 'enforcement_basis', 'known_charge_bound',
           'admission_state', 'admission_reason', 'actual_amount', 'commitment_amount', 'forecast_amount'}
STATEMENT = {'decision', 'observed_population', 'market_coverage', 'source_coverage', 'time_window', 'versions', 'evidence', 'uncertainty',
             'freshness', 'limits'}
TRUSTED = ['reconcile_usage', 'recover_meter', 'record_usage', 'configure-cost-scope', 'bind-cost-route', 'set-cost-ceiling']
MAX_BYTES = 1_048_576


@pytest.fixture
def ledger(stack, tmp_path):
    return build(stack, tmp_path)


@pytest.fixture
def db(stack):
    UsageAccounting(stack[0]).migrate()
    return stack[0]


def scope(scope_id, **changes):
    values = dict(provider='synthetic-local', service='fixture-meter', classification='metered', currency='USD', period_start=START,
                  period_end=END, unit='fixture-unit', rate_version='synthetic-v1', unit_rate='0.125')
    values.update(changes)
    return CostScope(scope_id, values.pop('provider'), values.pop('service'), values.pop('classification'), values.pop('currency'),
                     values.pop('period_start'), values.pop('period_end'), **values)


def operations(costs, scope_id, count, *, task_id=None, attempt_id=None):
    """``count`` begun operations of one scope; return their IDs in creation order."""
    return [costs.begin_operation(scope_id, WORKER, request_id=f'{scope_id}-{n}-{uuid.uuid4()}', method='fixture-read-v1',
                                  task_id=task_id, attempt_id=attempt_id)['operation_id'] for n in range(count)]


def stamp(db, ids_in_order):
    """Give the operations strictly increasing ``created_at`` (1 s apart) in the order given."""
    with db.connect() as connection:
        for n, operation_id in enumerate(ids_in_order):
            connection.execute('UPDATE cost_operations SET created_at=%s WHERE id=%s', (BASE + timedelta(seconds=n), operation_id))


class Counted:
    """Count calls of the public cost owner methods that S1 reads use."""

    NAMES = ('stored_scopes', 'operation_page', 'operation_view', 'task_operation_views', 'allowance_view')

    def __init__(self, monkeypatch):
        self.calls = []
        for name in self.NAMES:
            original = getattr(UsageAccounting, name)
            monkeypatch.setattr(UsageAccounting, name, self.wrap(name, original))

    def wrap(self, name, original):
        def counted(owner, *args, **options):
            self.calls.append(name)
            return original(owner, *args, **options)
        return counted


def page_ids(s1, query=''):
    status, envelope = s1.get('/spending/operations' + query)
    assert status == 200, envelope
    return [row['operation_id'] for row in envelope['data']['operations']], envelope['data']


def follow(s1, query):
    seen, cursor = [], None
    while True:
        suffix = query + (('&' if query else '?') + 'cursor=' + cursor if cursor else '')
        ids, data = page_ids(s1, suffix)
        seen.extend(ids)
        cursor = data['next_cursor']
        if cursor is None:
            return seen


# AC2 SR1

def test_sr1_lists_definitions_with_state_and_allowance_and_the_other_scopes(ledger):
    definitions = (('MODEL', MODEL), ('fixture', SCOPES['fixture-oct']), ('changed', scope('plain-usd', unit_rate='0.25')))
    s1 = S1(ledger.costs.db, definitions=definitions)
    status, envelope = s1.get('/spending')
    assert status == 200 and envelope['content_state'] == 'source_free'
    data = envelope['data']
    assert set(data) == {'definitions', 'definition_count', 'definitions_truncated', 'other_scopes', 'other_scope_count',
                         'other_scopes_truncated', 'spending_operator', 'trusted_operations'}
    assert [row['definition'] for row in data['definitions']] == ['MODEL', 'changed', 'fixture']
    states = {row['definition']: row['state'] for row in data['definitions']}
    assert states == {'MODEL': 'not_configured', 'changed': 'differs', 'fixture': 'configured'}
    can = {row['definition']: row['can_configure'] for row in data['definitions']}
    assert can == {'MODEL': True, 'changed': False, 'fixture': False}
    assert envelope['allowed_actions'] == ['configure_scope']
    model = data['definitions'][0]
    assert model['allowance'] is None and model['definition_digest'] == digest(MODEL) and model['measurement_basis'] == 'synthetic'
    assert {k: model[k] for k in ('scope_id', 'provider', 'service', 'classification', 'currency', 'unit', 'rate_version', 'unit_rate')} == {
        'scope_id': 'model-usd', 'provider': 'synthetic-local', 'service': 'model-meter', 'classification': 'metered', 'currency': 'USD',
        'unit': 'request', 'rate_version': 'synthetic-v1', 'unit_rate': '0.125'}
    fixture = data['definitions'][2]['allowance']
    strict = ledger.costs.allowance('fixture-oct', HUMAN)
    for key in ('actual_amount', 'outstanding_amount', 'declared_commitment_amount', 'available_amount', 'over_ceiling_amount',
                'blocked_reason', 'ceiling_amount', 'currency'):
        assert fixture[key] == strict[key], key
    assert set(fixture['result_statement']) == STATEMENT
    changed = data['definitions'][1]
    assert changed['unit_rate'] == '0.25' and changed['allowance']['scope_id'] == 'plain-usd'
    assert [row['scope_id'] for row in data['other_scopes']] == ['forecast-krw', 'provider-usd']
    assert data['other_scope_count'] == 2 and data['other_scopes_truncated'] is False
    assert all(set(row) == {'scope_id', 'configuration', 'allowance'} for row in data['other_scopes'])
    assert data['spending_operator'] is True and data['trusted_operations'] == TRUSTED
    off = S1(ledger.costs.db, operator=False, definitions=definitions).get('/spending')[1]
    assert off['data']['spending_operator'] is False and off['allowed_actions'] == []
    assert not any(row['can_configure'] for row in off['data']['definitions'])


def test_e05_e138_names_and_scope_ids_in_code_point_order(db):
    costs = UsageAccounting(db)
    names = ['Z', 'a', '_x', 'é', '비'] + [f'n{n:02d}' for n in range(46)]
    for name in names:
        costs.configure_scope(scope(name), HUMAN)
    s1 = S1(db, definitions=(('비용', MODEL), ('비', scope('k'))))
    data = s1.get('/spending')[1]['data']
    assert [row['definition'] for row in data['definitions']] == ['비', '비용']
    expected = sorted(names)
    assert expected[:5] == ['Z', '_x', 'a', 'n00', 'n01'] and expected[-2:] == ['é', '비']
    assert [row['scope_id'] for row in data['other_scopes']] == expected[:50]
    assert data['other_scope_count'] == 51 and data['other_scopes_truncated'] is True
    # E12: the 51st stored scope is still reachable through SR2.
    assert s1.get('/spending/operations?scope=' + expected[50])[0] == 200


def test_e11_definitions_cap_at_fifty(db):
    definitions = tuple((f'd{n:02d}', scope(f's{n:02d}')) for n in range(51))
    data = S1(db, definitions=definitions).get('/spending')[1]['data']
    assert len(data['definitions']) == 50 and data['definition_count'] == 51 and data['definitions_truncated'] is True
    assert data['definitions'][-1]['definition'] == 'd49'


def test_e21_e64_empty_database_reads_and_writes_nothing(db, stack, tmp_path):
    from test_tasks import setup_task, submit
    tasks, campaign, _, _ = setup_task(stack, tmp_path)
    task_id = submit(tasks, campaign)['task_id']
    s1 = S1(db, definitions=())
    before = {table: rows(db, table) for table in ('cost_scopes', 'cost_operations', 'cost_scope_requests')}
    data = s1.get('/spending')[1]['data']
    assert data['definitions'] == [] and data['definition_count'] == 0 and data['other_scopes'] == []
    assert s1.get('/spending')[1]['allowed_actions'] == []
    assert s1.get('/spending/operations')[1]['data'] == {'scope': None, 'operations': [], 'operation_count': 0, 'next_cursor': None}
    status, envelope = s1.get(f'/spending/tasks/{task_id}')
    assert status == 200 and envelope['data']['operations'] == [] and envelope['data']['coverage'] == 'unknown'
    assert {table: rows(db, table) for table in before} == before


def test_e145_differs_keeps_the_trusted_and_stored_sides_apart(db):
    UsageAccounting(db).configure_scope(scope('model-usd', currency='USD'), HUMAN)
    krw = scope('model-usd', currency='KRW')
    row = S1(db, definitions=(('MODEL', krw),)).get('/spending')[1]['data']['definitions'][0]
    assert row['state'] == 'differs' and row['currency'] == 'KRW' and row['allowance']['currency'] == 'USD'
    assert row['allowance']['period_start'] == START and row['can_configure'] is False


def test_e16_worst_overview_fits_the_reply_budget(db):
    costs = UsageAccounting(db)
    long = '\x01' * 199
    definitions = []
    for n in range(50):
        definitions.append((f'{n:02d}' + long[:198], scope(f'd{n:02d}' + long[:196], provider=long, service=long, unit=long,
                                                           rate_version=long)))
        costs.configure_scope(scope(f'o{n:02d}' + long[:196], provider=long, service=long, unit=long, rate_version=long), HUMAN)
    status, envelope = S1(db, definitions=tuple(definitions)).send('GET', '/spending')
    assert status == 200
    raw = S1(db, definitions=tuple(definitions)).app.api.handle('GET', '/api/v1/spending', body=b'', csrf_tokens=('t',)).body
    assert len(raw) <= MAX_BYTES
    assert envelope['data']['definition_count'] == 50 and envelope['data']['other_scope_count'] == 50


# AC3 SR2

def test_e06_e07_e08_scope_filter_paging_and_subset(db):
    costs = UsageAccounting(db)
    for name in ('alpha', 'beta'):
        costs.configure_scope(scope(name), HUMAN)
    alpha, beta = operations(costs, 'alpha', 3), operations(costs, 'beta', 3)
    stamp(db, alpha + beta)
    s1 = S1(db)
    ids, data = page_ids(s1, '?scope=alpha')
    assert ids == alpha[::-1] and data['operation_count'] == 3 and data['scope'] == 'alpha'
    ids, data = page_ids(s1, '?scope=alpha&limit=2')
    assert ids == alpha[:0:-1] and data['next_cursor'] is not None
    ids, last = page_ids(s1, f'?scope=alpha&limit=2&cursor={data["next_cursor"]}')
    assert ids == [alpha[0]] and last['next_cursor'] is None
    everything = follow(s1, '?limit=2')
    assert everything == (alpha + beta)[::-1]
    assert set(follow(s1, '?scope=alpha&limit=1')) <= set(everything)


def test_e10_e17_limits_and_following_every_cursor(db):
    costs = UsageAccounting(db)
    costs.configure_scope(scope('alpha'), HUMAN)
    created = operations(costs, 'alpha', 30)
    s1 = S1(db)
    assert len(page_ids(s1, '?limit=1')[0]) == 1
    assert len(page_ids(s1, '?limit=100')[0]) == 30
    assert len(page_ids(s1)[0]) == 25
    seen = follow(s1, '?limit=1')
    assert len(seen) == 30 and set(seen) == set(created)


def test_e118_infinite_created_at_sorts_first_and_its_cursor_reads_on(db):
    costs = UsageAccounting(db)
    costs.configure_scope(scope('alpha'), HUMAN)
    created = operations(costs, 'alpha', 3)
    stamp(db, created)
    with db.connect() as connection:
        connection.execute("UPDATE cost_operations SET created_at='infinity' WHERE id=%s", (created[0],))
        connection.execute("UPDATE cost_operations SET created_at='-infinity' WHERE id=%s", (created[1],))
    s1 = S1(db)
    ids, data = page_ids(s1, '?limit=1')
    assert ids == [created[0]] and data['operations'][0]['created_at'] == {'state': 'unreadable', 'code': 'spending_value_unreadable'}
    moment, operation_id = json.loads(base64.urlsafe_b64decode(data['next_cursor'] + '=' * (-len(data['next_cursor']) % 4)))
    assert (moment, operation_id) == ('infinity', created[0])
    assert follow(s1, '?limit=1') == [created[0], created[2], created[1]]


@pytest.mark.parametrize('limit', ['0', '101', '+5', '05', '1.0', '%00', '٣', '1_0', '%205', '５', '0x10', ''])
def test_e09_e134_bad_limits_are_invalid_requests_with_no_owner_call(db, monkeypatch, limit):
    counted = Counted(monkeypatch)
    status, envelope = S1(db).get('/spending/operations?limit=' + limit)
    assert (status, envelope['error']['code'], reason(envelope)) == (400, 'invalid_request', None)
    assert counted.calls == []


def test_e134_e135_scope_and_cursor_refusals_and_repeated_keys(db, monkeypatch):
    counted = Counted(monkeypatch)
    s1 = S1(db)
    assert reason(s1.get('/spending/operations?scope=%00')[1]) == 'invalid_spending_scope'
    assert reason(s1.get('/spending/operations?scope=')[1]) == 'invalid_spending_scope'
    assert reason(s1.get('/spending/operations?scope=' + 'a' * 201)[1]) == 'invalid_spending_scope'
    assert reason(s1.get('/spending/operations?cursor=%00')[1]) == 'invalid_spending_cursor'
    assert reason(s1.get('/spending/operations?limit=1&limit=2')[1]) is None
    assert reason(s1.get('/spending/operations?other=1')[1]) is None
    for key in ('scope', 'cursor'):
        status, envelope = s1.get(f'/spending/operations?{key}=' + 'a' * 9000)
        assert status == 400 and 'reason' not in envelope['error'], key
    assert counted.calls == []


def test_e137_scope_ids_match_exactly(db):
    costs = UsageAccounting(db)
    for name in ('Café', 'straße', 'MODEL'):
        costs.configure_scope(scope(name), HUMAN)
    s1 = S1(db)
    for query in ('Cafe%CC%81', '%EF%BC%AD%EF%BC%AF%EF%BC%A4%EF%BC%A5%EF%BC%AC', 'STRASSE', '%20%20', '%F0%9F%99%82', '!!!', 'model'):
        status, envelope = s1.get('/spending/operations?scope=' + query)
        assert (status, envelope['error']['code'], reason(envelope)) == (404, 'not_found', 'cost_scope_not_found'), query
    assert s1.get('/spending/operations?scope=Caf%C3%A9')[0] == 200


def cursor_of(moment, operation_id):
    return base64.urlsafe_b64encode(json.dumps([moment, operation_id], separators=(',', ':')).encode()).decode().rstrip('=')


def test_e18_e40_cursor_refusals(db):
    costs = UsageAccounting(db)
    for name in ('alpha', 'beta'):
        costs.configure_scope(scope(name), HUMAN)
    alpha, beta = operations(costs, 'alpha', 2), operations(costs, 'beta', 1)
    s1 = S1(db)
    with db.connect() as connection:
        micros = connection.execute('SELECT trunc(EXTRACT(EPOCH FROM created_at)*1000000)::text AS t FROM cost_operations WHERE id=%s',
                                    (alpha[0],)).fetchone()['t']
    good = cursor_of(micros, alpha[0])
    assert s1.get('/spending/operations?cursor=' + good)[0] == 200
    bad = ['abc', cursor_of(str(int(micros) + 1), alpha[0]), 'A' * 5000, cursor_of(micros, alpha[0]) + '=',
           cursor_of('9224318016000000000', alpha[0]), cursor_of('9' * 4300, alpha[0]), cursor_of('+5', alpha[0]),
           cursor_of('05', alpha[0]), cursor_of('inf', alpha[0]), cursor_of(micros, alpha[0].upper()),
           base64.urlsafe_b64encode(json.dumps([micros, alpha[0]]).encode()).decode().rstrip('='),
           cursor_of(micros, str(uuid.uuid4())), base64.urlsafe_b64encode(b'[1,2]').decode().rstrip('='),
           cursor_of('0', '\ud800'), cursor_of('\ud800', str(uuid.UUID(int=0))), cursor_of('\udfff', '\udbff')]
    for cursor in bad:
        status, envelope = s1.get('/spending/operations?cursor=' + cursor)
        assert (status, reason(envelope)) == (400, 'invalid_spending_cursor'), cursor[:40]
    assert reason(s1.get('/spending/operations?cursor=')[1]) == 'invalid_spending_cursor'
    with db.connect() as connection:
        beta_micros = connection.execute('SELECT trunc(EXTRACT(EPOCH FROM created_at)*1000000)::text AS t FROM cost_operations WHERE id=%s',
                                         (beta[0],)).fetchone()['t']
    assert reason(s1.get('/spending/operations?scope=alpha&cursor=' + cursor_of(beta_micros, beta[0]))[1]) == 'invalid_spending_cursor'


def test_sr2_summary_equals_sr3_in_each_shared_field(ledger):
    s1 = S1(ledger.costs.db)
    ids, data = page_ids(s1, '?limit=100')
    assert set(ids) == set(ledger.operations.values())
    for row in data['operations']:
        assert set(row) == SUMMARY
        detail = s1.get('/spending/operations/' + row['operation_id'])[1]['data']
        assert row['created_at'] == detail['created_at'] and row['method'] == detail['method']
        assert row['actual_amount'] == detail['actuals']['amount'] and row['forecast_amount'] == detail['forecasts']['amount']
        assert row['coverage_status'] == detail['coverage']['status'] and row['billing_state'] == detail['limits']['billing_state']
        assert row['scope_id'] == detail['allowance']['scope_id'] and row['currency'] == detail['scope']['currency']


def test_e146_summary_names_provider_service_and_the_charge_bound(ledger):
    s1 = S1(ledger.costs.db)
    settled = ledger.operations['settled']
    row = next(r for r in page_ids(s1, '?limit=100')[1]['operations'] if r['operation_id'] == settled)
    strict = ledger.costs.read(settled, HUMAN)
    assert (row['provider'], row['service'], row['known_charge_bound'], row['enforcement_basis']) == (
        'synthetic-local', 'fixture-meter', strict['limits']['known_charge_bound'], strict['limits']['enforcement_basis'])
    assert row['known_charge_bound'] == '0.125'
    task_rows = s1.get(f'/spending/tasks/{ledger.task_id}')[1]['data']['operations']
    assert next(r for r in task_rows if r['operation_id'] == settled) == row


def test_e139_worst_operation_pages_fit(db):
    costs = UsageAccounting(db)
    long = '\x01' * 200
    for n in range(100):
        name = f'{n:03d}' + long[:197]
        costs.configure_scope(scope(name, provider=long, service=long, unit=long, rate_version=long), HUMAN)
        costs.begin_operation(name, ActorContext('local', long, 'automation'), request_id=long[:190] + f'{n:03d}', method=long)
    s1 = S1(db)
    for limit in (1, 25, 100):
        response = s1.app.api.handle('GET', f'/api/v1/spending/operations?limit={limit}', body=b'', csrf_tokens=('t',))
        assert response.status == 200 and len(response.body) <= MAX_BYTES, limit


# AC4 SR3

def test_sr3_holds_the_strict_read_keys_the_counts_and_the_statement(ledger):
    s1 = S1(ledger.costs.db)
    violated = ledger.operations['violated']
    status, envelope = s1.get('/spending/operations/' + violated)
    assert status == 200 and envelope['allowed_actions'] == []
    data = envelope['data']
    strict = ledger.costs.read(violated, HUMAN)
    assert set(strict) <= set(data)
    assert {'entry_count', 'entries_truncated', 'reconciliation_count', 'reconciliations_truncated', 'meter_recovery_count',
            'meter_recoveries_truncated', 'unresolved_counts', 'unresolved_truncated', 'trusted_operations', 'task_wait',
            'result_statement'} <= set(data)
    assert data['entry_count'] == len(strict['entries']) and data['entries_truncated'] is False
    assert data['reconciliation_count'] == 1 and data['meter_recovery_count'] == 1
    assert data['unresolved_counts'] == {name: len(strict['unresolved'][name]) for name in strict['unresolved']}
    assert data['unresolved_truncated'] == {name: False for name in strict['unresolved']}
    assert data['limits']['meter_health'] == strict['limits']['meter_health'] == 'recovered'
    assert data['trusted_operations'] == TRUSTED and data['task_wait'] is None
    assert set(data['result_statement']) == STATEMENT


def test_e14_entries_cap_at_two_hundred_and_totals_count_all(db):
    costs = UsageAccounting(db)
    costs.configure_scope(scope('alpha'), HUMAN)
    operation = operations(costs, 'alpha', 1)[0]
    for n in range(201):
        costs.record_forecast(operation, WORKER, measurement_id=f'f{n}', amount='0.5', currency='USD',
                              measured_at=(BASE - timedelta(days=1)).isoformat(), provenance='simulated-plan-v1', assumptions='x')
    data = S1(db).get('/spending/operations/' + operation)[1]['data']
    assert len(data['entries']) == 200 and data['entry_count'] == 201 and data['entries_truncated'] is True
    assert data['forecasts']['amount'] == '100.5' == costs.read(operation, HUMAN)['forecasts']['amount']


def test_e108_refused_admission_names_the_task_wait(ledger):
    s1 = S1(ledger.costs.db)
    data = s1.get('/spending/operations/' + ledger.operations['refused'])[1]['data']
    assert data['admission']['state'] == 'refused' and data['task_wait'] == {'task_id': ledger.task_id}
    settled = s1.get('/spending/operations/' + ledger.operations['settled'])[1]['data']
    assert settled['task_wait'] is None


def test_sr3_unknown_malformed_and_foreign_operations_are_not_found(ledger, monkeypatch):
    s1 = S1(ledger.costs.db)
    for value in (str(uuid.uuid4()), 'not-a-uuid', ledger.operations['settled'].upper()):
        status, envelope = s1.get('/spending/operations/' + value)
        assert (status, envelope['error']['code'], reason(envelope)) == (404, 'not_found', 'cost_operation_not_found'), value


def test_e105_another_workspace_is_not_found(ledger):
    other = UsageAccounting(ledger.costs.db, 'other')
    actor = ActorContext('other', 'other-human', 'human')
    other.configure_scope(scope('foreign'), actor)
    foreign = other.begin_operation('foreign', ActorContext('other', 'w', 'automation'), request_id='f', method='m')['operation_id']
    s1 = S1(ledger.costs.db)
    assert reason(s1.get('/spending/operations?scope=foreign')[1]) == 'cost_scope_not_found'
    assert reason(s1.get('/spending/operations/' + foreign)[1]) == 'cost_operation_not_found'
    assert foreign not in page_ids(s1, '?limit=100')[0]
    assert 'foreign' not in [row['scope_id'] for row in s1.get('/spending')[1]['data']['other_scopes']]


# AC5 SR4

def test_sr4_task_operations_with_allowances(ledger):
    s1 = S1(ledger.costs.db)
    status, envelope = s1.get(f'/spending/tasks/{ledger.task_id}')
    assert status == 200
    data = envelope['data']
    strict = ledger.costs.task_operations(ledger.task_id, HUMAN)
    assert [row['operation_id'] for row in data['operations']] == [row['operation_id'] for row in strict['operations']]
    assert (data['truncated'], data['limit'], data['coverage']) == (strict['truncated'], 100, strict['coverage'])
    assert [row['scope_id'] for row in data['allowances']] == ['fixture-oct', 'plain-usd']
    assert data['operation_count'] == 2 and data['allowance_count'] == 2
    assert all(set(row) == SUMMARY for row in data['operations'])


def test_e13_task_with_101_operations_keeps_the_oldest_scope_block(ledger):
    costs = UsageAccounting(ledger.costs.db, task_attribution=ledger.tasks.resolve_cost_attribution)
    costs.configure_scope(scope('alpha'), HUMAN)
    costs.configure_ceiling('alpha', HUMAN, amount='100', currency='USD', period_start=START, period_end=END)
    adapter = SyntheticOperationAdapter(costs, 'alpha', max_units='1')
    with pytest.raises(EvidenceError):
        adapter.execute(WORKER, request_id='oldest', method='m', call=lambda bound: SyntheticResult('ok', '5'),
                        task_id=ledger.task_id, attempt_id=ledger.attempt_id)
    created = operations(costs, 'fixture-oct', 101, task_id=ledger.task_id, attempt_id=ledger.attempt_id)
    stamp(ledger.costs.db, created)
    data = S1(ledger.costs.db).get(f'/spending/tasks/{ledger.task_id}')[1]['data']
    assert len(data['operations']) == 100 and data['truncated'] is True
    alpha = next(row for row in data['allowances'] if row['scope_id'] == 'alpha') if any(
        row['scope_id'] == 'alpha' for row in data['allowances']) else None
    blocked = costs.allowance('alpha', HUMAN)['blocked_reason']
    assert blocked == 'cost_coverage_unavailable'
    # The oldest operation is not shown, so its scope is not listed; its block stays on SR1 and on the SR2 scope page.
    assert alpha is None or alpha['blocked_reason'] == blocked
    overview = S1(ledger.costs.db).get('/spending')[1]['data']['other_scopes']
    assert next(row for row in overview if row['scope_id'] == 'alpha')['allowance']['blocked_reason'] == blocked


def test_e161_unknown_task_is_not_found_with_no_cost_owner_call(ledger, monkeypatch):
    counted = Counted(monkeypatch)
    s1 = S1(ledger.costs.db)
    for value in (str(uuid.uuid4()), 'nope'):
        status, envelope = s1.get(f'/spending/tasks/{value}')
        assert (status, envelope['error']['code'], reason(envelope)) == (404, 'not_found', 'cost_task_attribution_not_found')
    assert counted.calls == []


def test_sr_query_keys_are_refused_on_sr1_sr3_sr4(ledger):
    s1 = S1(ledger.costs.db)
    for path in ('/spending?x=1', f'/spending/operations/{ledger.operations["settled"]}?x=1', f'/spending/tasks/{ledger.task_id}?x=1'):
        status, envelope = s1.get(path)
        assert (status, envelope['error']['code'], reason(envelope)) == (400, 'invalid_request', None), path


def test_sr_reads_write_no_row(ledger):
    db = ledger.costs.db
    tables = ('cost_scopes', 'cost_operations', 'cost_entries', 'cost_admissions', 'cost_scope_requests', 'cost_reconciliations')
    before = {table: rows(db, table) for table in tables}
    s1 = S1(db)
    s1.get('/spending')
    page_ids(s1, '?limit=100')
    for operation in ledger.operations.values():
        s1.get('/spending/operations/' + operation)
    s1.get(f'/spending/tasks/{ledger.task_id}')
    assert {table: rows(db, table) for table in tables} == before
