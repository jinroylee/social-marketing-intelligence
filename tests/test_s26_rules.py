"""S26 AC9-AC12 and the remaining server rows: no browser authority, trusted reconciliation and recovery, separate
classifications, the result statement decisions, the operator CLI, the worst SR3 page and concurrent reads.

Real producers, real router, real PostgreSQL; the external service is a counted fake. Expected values are literals.
"""

from __future__ import annotations

import ast
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest
from psycopg import sql

from smi_costs import CostScope, SyntheticOperationAdapter, SyntheticResult, UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_review.configuration import PilotConfig

from s26_ledger import END, MEASURED, SCOPES, START, build
from s26_support import S1, body, digest, rows
from support.clock import BASE
from test_operator_commands import ceiling, invoke, operator  # noqa: F401 (pytest fixture)
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive
ROOT = Path(__file__).parents[1]
MAX_BYTES = 1_048_576
FORBIDDEN = ('record_usage', 'record_forecast', 'record_commitment', 'record_uncertainty', 'reconcile_usage', 'recover_meter',
             'configure_ceiling', 'configure_route', 'begin_operation', 'configure_scope', 'configure_scope_request')
# The trusted operator path: the CLI module and the shared scope selection that it names (see the S26 report).
TRUSTED_PATHS = ('src/smi_review/configuration/operator.py', 'src/smi_review/spending_scopes.py')


@pytest.fixture
def ledger(stack, tmp_path):
    return build(stack, tmp_path)


def scope(scope_id, **changes):
    values = dict(classification='metered', currency='USD', period_start=START, period_end=END, unit='u', rate_version='v1', unit_rate='0.125')
    values.update(changes)
    return CostScope(scope_id, 'synthetic-local', 'meter', values.pop('classification'), values.pop('currency'), values.pop('period_start'),
                     values.pop('period_end'), **values)


def overview_scope(db, scope_id, definitions=()):
    status, envelope = S1(db, definitions=definitions).get('/spending')
    assert status == 200, envelope
    data = envelope['data']
    found = [row['allowance'] for row in data['definitions'] if row['scope_id'] == scope_id]
    found += [row['allowance'] for row in data['other_scopes'] if row['scope_id'] == scope_id]
    return found[0]


def detail(db, operation_id):
    status, envelope = S1(db).get('/spending/operations/' + operation_id)
    assert status == 200, envelope
    return envelope['data']


# AC9: no browser authority over the ledger (E151, E110).

def forbidden_uses(source: str) -> list[str]:
    """The forbidden writer names that ``source`` reaches: an attribute (a call or an alias) or a ``getattr`` string."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN:
            found.append(node.attr)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'getattr' and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant) and node.args[1].value in FORBIDDEN):
            found.append(node.args[1].value)
    return found


def test_e151_no_review_module_reaches_a_ledger_writer():
    offenders = {}
    for path in sorted((ROOT / 'src/smi_review').rglob('*.py')):
        relative = path.relative_to(ROOT).as_posix()
        if relative in TRUSTED_PATHS:
            continue
        uses = forbidden_uses(path.read_text())
        if uses:
            offenders[relative] = uses
    assert offenders == {}


@pytest.mark.parametrize(('source', 'expected'), [
    ('# costs.record_usage(x)\nvalue = 1\n', []),
    ('def f():\n    """Call costs.record_usage here."""\n', []),
    ('rec = costs.record_usage\n', ['record_usage']),
    ("getattr(costs, 'reconcile_usage')\n", ['reconcile_usage']),
    ('costs.configure_scope(scope, actor)\n', ['configure_scope']),
    ('costs.allowance_view(scope_id, actor)\n', []),
])
def test_e151_the_structural_check_and_its_near_misses(source, expected):
    assert forbidden_uses(source) == expected


def test_e110_writes_to_the_shell_addresses_are_unknown_routes(ledger):
    app = S1(ledger.costs.db).app
    tables = ('cost_scopes', 'cost_operations', 'cost_entries', 'cost_scope_requests')
    before = {table: rows(ledger.costs.db, table) for table in tables}
    for method in ('POST', 'PUT', 'DELETE'):
        unknown = app.handle(method, '/no-such-address', {})
        for path in ('/costs', f'/costs/{ledger.operations["settled"]}', f'/tasks/{ledger.task_id}/costs'):
            response = app.handle(method, path, {})
            assert (response.status, response.body) == (unknown.status, unknown.body), (method, path)
    assert {table: rows(ledger.costs.db, table) for table in tables} == before


# AC10: trusted reconciliation and recovery (E100, E101).

def violation(costs, scope_id, calls):
    adapter = SyntheticOperationAdapter(costs, scope_id, max_units='1')

    def over(bound):
        calls.append(bound)
        return SyntheticResult('ok', '3')
    with pytest.raises(EvidenceError):
        adapter.execute(WORKER, request_id=f'{scope_id}-violation', method='fixture-read-v1', call=over)
    return next(op['operation_id'] for op in costs.list(HUMAN) if op['scope']['scope_id'] == scope_id)


def test_e100_meter_failure_blocks_until_recovery(db_costs):
    costs, calls = db_costs, []
    costs.configure_scope(scope('meter-usd'), HUMAN)
    costs.configure_ceiling('meter-usd', HUMAN, amount='10', currency='USD', period_start=START, period_end=END)
    operation = violation(costs, 'meter-usd', calls)
    failure = f'admission-meter:{operation}'
    costs.reconcile_usage(operation, HUMAN, reconciliation_id='final', measurement_id='bill', units='1', rate_version='v1',
                          measured_at=MEASURED, provenance='simulated-final-meter-v1', reconciled_at=(BASE + timedelta(days=7)).isoformat(),
                          evidence_id='report-1', outcome='succeeded', settle_admission=True, uncertainty_ids=(failure,))
    view = detail(costs.db, operation)
    assert (view['limits']['meter_health'], view['coverage']['status']) == ('failed', 'meter_failure')
    assert view['unresolved']['meter_failure_ids'] == [failure] and len(view['reconciliations']) == 1
    assert view['trusted_operations'][:2] == ['reconcile_usage', 'recover_meter']
    assert overview_scope(costs.db, 'meter-usd')['blocked_reason'] == 'cost_coverage_unavailable'
    costs.recover_meter(operation, HUMAN, recovery_id='recovery', failure_ids=(failure,), recovered_at=(BASE + timedelta(days=8)).isoformat(),
                        provenance='simulated-health-check-v1', evidence_id='health-1')
    view = detail(costs.db, operation)
    assert view['limits']['meter_health'] == 'recovered' and view['unresolved']['meter_failure_ids'] == []
    assert overview_scope(costs.db, 'meter-usd')['blocked_reason'] is None
    assert len(calls) == 1


@pytest.fixture
def db_costs(stack):
    costs = UsageAccounting(stack[0])
    costs.migrate()
    return costs


def test_e101_equal_reconciliation_is_duplicate_and_conflicts_are_refused(db_costs):
    costs, calls = db_costs, []
    costs.configure_scope(scope('rec-usd'), HUMAN)
    costs.configure_ceiling('rec-usd', HUMAN, amount='10', currency='USD', period_start=START, period_end=END)
    operation = violation(costs, 'rec-usd', calls)
    failure = f'admission-meter:{operation}'
    final = dict(reconciliation_id='final', measurement_id='bill', units='1', rate_version='v1', measured_at=MEASURED,
                 provenance='simulated-final-meter-v1', reconciled_at=(BASE + timedelta(days=7)).isoformat(), evidence_id='report-1',
                 outcome='succeeded', settle_admission=True, uncertainty_ids=(failure,))
    first = costs.reconcile_usage(operation, HUMAN, **final)
    assert costs.reconcile_usage(operation, HUMAN, **final)['status'] == 'duplicate' and first['status'] != 'duplicate'
    with pytest.raises(EvidenceError):
        costs.reconcile_usage(operation, HUMAN, **{**final, 'units': '2'})
    with pytest.raises(EvidenceError):
        costs.reconcile_usage(operation, HUMAN, **{**final, 'reconciliation_id': 'other', 'measurement_id': 'bill-2'})
    view = detail(costs.db, operation)
    assert len(view['reconciliations']) == 1 and view['reconciliation_count'] == 1
    assert len([e for e in view['entries'] if e['kind'] == 'usage']) == 1 and len(calls) == 1


# AC11: separate classifications (E102, E103, E144).

def test_e102_each_scope_keeps_its_currency_and_period_and_no_field_sums_scopes(ledger):
    status, envelope = S1(ledger.costs.db, definitions=tuple(SCOPES.items())).get('/spending')
    data = envelope['data']
    views = {row['definition']: row['allowance'] for row in data['definitions']}
    assert {name: views[name]['currency'] for name in views} == {'fixture-oct': 'USD', 'provider-usd': 'USD', 'forecast-krw': 'KRW',
                                                                 'plain-usd': 'USD'}
    assert all(view['period_start'] == START and view['period_end'] == END for view in views.values())
    assert views['forecast-krw']['enforced_monetary_control'] is False
    assert views['forecast-krw']['result_statement']['decision'] == 'not_enforced'
    assert views['fixture-oct']['unknown_cost'] is True
    assert not {key for key in data if 'amount' in key or 'total' in key}


def test_e103_actual_above_the_ceiling_is_not_cut(db_costs):
    costs = db_costs
    costs.configure_scope(scope('late-usd'), HUMAN)
    costs.configure_ceiling('late-usd', HUMAN, amount='0.125', currency='USD', period_start=START, period_end=END)
    for n in range(2):
        operation = costs.begin_operation('late-usd', WORKER, request_id=f'late-{n}', method='m')['operation_id']
        costs.record_usage(operation, HUMAN, measurement_id=f'late-{n}', units='1', rate_version='v1', measured_at=MEASURED,
                           provenance='simulated-meter-v1')
    view = overview_scope(costs.db, 'late-usd')
    assert (view['actual_amount'], view['over_ceiling_amount'], view['available_amount']) == ('0.25', '0.125', '0')


def test_e144_measured_zero_is_zero_and_no_entry_is_unknown(db_costs):
    costs = db_costs
    costs.configure_scope(scope('free-usd', unit_rate='0'), HUMAN)
    costs.configure_scope(scope('zero-usd'), HUMAN)
    free = costs.begin_operation('free-usd', WORKER, request_id='free', method='m')['operation_id']
    costs.record_usage(free, HUMAN, measurement_id='free-1', units='5', rate_version='v1', measured_at=MEASURED, provenance='simulated-meter-v1')
    zero = costs.begin_operation('zero-usd', WORKER, request_id='zero', method='m')['operation_id']
    costs.record_usage(zero, HUMAN, measurement_id='zero-1', units='0', rate_version='v1', measured_at=MEASURED, provenance='simulated-meter-v1')
    empty = costs.begin_operation('zero-usd', WORKER, request_id='empty', method='m')['operation_id']
    s1 = S1(costs.db)
    for operation in (free, zero):
        view = detail(costs.db, operation)
        assert (view['actuals']['amount'], view['coverage']['status']) == ('0', 'synthetic_measured')
    view = detail(costs.db, empty)
    assert (view['actuals']['amount'], view['coverage']['status']) == (None, 'unmeasured')
    page = {row['operation_id']: row for row in s1.get('/spending/operations?limit=100')[1]['data']['operations']}
    assert (page[free]['actual_amount'], page[zero]['actual_amount'], page[empty]['actual_amount']) == ('0', '0', None)


# AC12: the result statement (E142, E143).

def test_e142_each_statement_value_equals_the_field_its_key_names(ledger):
    view = overview_scope(ledger.costs.db, 'fixture-oct')
    statement = view['result_statement']
    assert statement['observed_population'] == {'scope_operation_count': view['operation_count']} and view['operation_count'] == 3
    assert statement['time_window'] == {'period_start': view['period_start'], 'period_end': view['period_end']}
    # S26-GF7: `versions` names the scope configuration of the same SR1 row, not keys of the allowance view.
    configuration = next(row['configuration'] for row in S1(ledger.costs.db, definitions=()).get('/spending')[1]['data']['other_scopes']
                         if row['scope_id'] == 'fixture-oct')
    assert view['enforced_monetary_control'] is True
    assert statement['versions'] == {'rate_version': configuration['rate_version'],
                                     'measurement_basis': configuration.get('measurement_basis', 'synthetic'),
                                     'enforcement_basis': 'bounded_synthetic_service_contract_only'}
    assert statement['evidence'] == {'scope_entry_count': view['entry_count'], 'scope_reconciliation_count': view['reconciliation_count'],
                                     'scope_meter_recovery_count': view['meter_recovery_count']}
    assert statement['uncertainty'] == {'unknown_cost': True, 'scope_unresolved_commitment_count': view['unresolved_commitment_count'],
                                        'scope_unresolved_uncertainty_count': view['unresolved_uncertainty_count'],
                                        'scope_unrecovered_meter_failure_count': view['unrecovered_meter_failure_count']}
    assert statement['freshness'] == {'checked_at': view['checked_at']}
    assert statement['limits'] == {'zero_overshoot_guaranteed': False, 'billing_lag_bound': None, 'commercial_charge_verified': False}
    assert (statement['market_coverage'], statement['source_coverage']) == ('not_applicable', 'not_applicable')
    operation = detail(ledger.costs.db, ledger.operations['declared'])
    own = operation['result_statement']
    assert own['evidence']['operation_entry_count'] == operation['entry_count'] == 3
    assert own['uncertainty']['operation_unknown_cost'] == operation['coverage']['unknown_cost'] is True
    assert own['uncertainty']['operation_unresolved_commitment_count'] == operation['unresolved_counts']['commitment_ids'] == 1


@pytest.mark.parametrize(('changes', 'ceiling_amount', 'paused', 'decision'), [
    ({'period_start': (BASE - timedelta(days=60)).isoformat(), 'period_end': (BASE - timedelta(days=30)).isoformat()}, '1', False, 'period_inactive'),
    ({'period_start': (BASE + timedelta(days=30)).isoformat(), 'period_end': (BASE + timedelta(days=60)).isoformat()}, '1', False, 'period_inactive'),
    ({'unit_rate': '0'}, '0', False, 'admission_open'),
    ({'period_start': (BASE - timedelta(days=60)).isoformat(), 'period_end': (BASE - timedelta(days=30)).isoformat()}, '1', True,
     'cost_scope_paused'),
    ({}, '1', False, 'admission_open'),
])
def test_e143_decision_lines(db_costs, changes, ceiling_amount, paused, decision):
    costs = db_costs
    defined = scope('decision-usd', **changes)
    costs.configure_scope(defined, HUMAN)
    costs.configure_ceiling('decision-usd', HUMAN, amount=ceiling_amount, currency='USD', period_start=defined.document()['period_start'],
                            period_end=defined.document()['period_end'], paused=paused)
    assert overview_scope(costs.db, 'decision-usd')['result_statement']['decision'] == decision


# The operator CLI keeps its base behaviour (E19, E41, E61).

def test_e41_e61_configure_cost_scope_is_unchanged(operator, capsys):  # noqa: F811
    path, doc = operator
    assert invoke(capsys, path, 'configure-cost-scope', '--sec', 'MODEL') == {'status': 'configured'}
    assert invoke(capsys, path, 'configure-cost-scope', '--section', 'MODEL') == {'status': 'configured'}
    assert invoke(capsys, path, 'configure-cost-scope', '--section', 'MISSING', expected=1)['code'] == 'cost_definition_not_found'
    from test_pilot_configuration import write_config
    doc['cost_scopes']['MODEL']['unit_rate'] = '0.002'
    path = write_config(path.parent, doc)
    assert invoke(capsys, path, 'configure-cost-scope', '--section', 'MODEL', expected=1)['code'] == 'cost_scope_conflict'


def test_e19_sc1_then_the_cli_ceiling(operator, capsys, stack):  # noqa: F811
    path, _ = operator
    config = PilotConfig.load(path)
    s1 = S1(stack[0], definitions=config.cost_scopes, actor_id=HUMAN.actor_id)
    model = dict(config.cost_scopes)['MODEL']
    status, envelope = s1.post(body('MODEL', digest(model)))
    assert status == 200 and envelope['data']['status'] == 'configured'
    row = next(r for r in s1.get('/spending')[1]['data']['definitions'] if r['definition'] == 'MODEL')
    assert row['state'] == 'configured' and row['allowance']['ceiling_amount'] is None
    ceiling(capsys, path, 'pilot-model', amount='7')
    row = next(r for r in s1.get('/spending')[1]['data']['definitions'] if r['definition'] == 'MODEL')
    assert row['allowance']['ceiling_amount'] == '7'


# E20: a route binding changes neither view.

def test_e20_route_binding_leaves_the_views_equal_to_the_strict_reads(ledger):
    ledger.costs.configure_route('fixture-json', 'fixture-oct', HUMAN, max_units='1')
    view = overview_scope(ledger.costs.db, 'fixture-oct')
    strict = ledger.costs.allowance('fixture-oct', HUMAN)
    for key in ('actual_amount', 'outstanding_amount', 'available_amount', 'blocked_reason', 'enforced_monetary_control'):
        assert view[key] == strict[key], key
    settled = detail(ledger.costs.db, ledger.operations['settled'])
    assert settled['limits'] == ledger.costs.read(ledger.operations['settled'], HUMAN)['limits']


# E15: the worst SR3 page fits the reply budget.

def test_e15_worst_operation_detail_fits(ledger):
    db, operation = ledger.costs.db, ledger.operations['violated']
    pad = sql.SQL("repeat(chr(1), 195) || lpad(i::text, 4, '0') || %s")
    ids = sql.SQL("(SELECT jsonb_agg(repeat(chr(1), 195) || lpad(j::text, 4, '0') || %s) FROM generate_series(1, 201) j)")
    with db.connect() as connection:
        for source, suffix in (('commitment-1', 'c'), ('unknown-1', 'n'), (f'admission-meter:{operation}', 'm')):
            connection.execute(sql.SQL("INSERT INTO cost_entries(workspace_id, measurement_id, operation_id, kind, body) "
                                       "SELECT workspace_id, {}, %s, kind, jsonb_set(body, '{{provenance}}', to_jsonb(repeat(chr(1), 200))) "
                                       'FROM cost_entries, generate_series(1, 201) i WHERE measurement_id=%s').format(pad),
                               (suffix, operation, source))
        connection.execute(sql.SQL('INSERT INTO cost_entries(workspace_id, measurement_id, operation_id, kind, body) '
                                   'SELECT workspace_id, {}, operation_id, kind, body FROM cost_entries, generate_series(1, 50) i '
                                   "WHERE measurement_id='bill-violated'").format(pad), ('u',))
        connection.execute(sql.SQL('INSERT INTO cost_reconciliations(workspace_id, reconciliation_id, operation_id, measurement_id, body) '
                                   "SELECT workspace_id, {}, operation_id, repeat(chr(1), 195) || lpad(i::text, 4, '0') || 'u', "
                                   "jsonb_set(jsonb_set(body, '{{settle_admission}}', 'false'), '{{commitment_ids}}', {}) "
                                   "FROM cost_reconciliations, generate_series(1, 50) i WHERE reconciliation_id='final-violated'").format(pad, ids),
                           ('r', 'k'))
        connection.execute(sql.SQL('INSERT INTO cost_meter_recoveries(workspace_id, recovery_id, operation_id, body) '
                                   "SELECT workspace_id, {}, operation_id, jsonb_set(body, '{{failure_ids}}', {}) "
                                   "FROM cost_meter_recoveries, generate_series(1, 50) i WHERE recovery_id='recovery-violated'").format(pad, ids),
                           ('v', 'f'))
    response = S1(db).app.api.handle('GET', '/api/v1/spending/operations/' + operation, body=b'', csrf_tokens=('t',))
    assert response.status == 200 and len(response.body) <= MAX_BYTES
    data = json.loads(response.body)['data']
    assert (data['entry_count'], data['entries_truncated']) == (2 + 201 * 3 + 50, True)
    assert (data['reconciliation_count'], data['reconciliations_truncated']) == (51, True)
    assert (data['meter_recovery_count'], data['meter_recoveries_truncated']) == (51, True)
    assert data['unresolved_counts'] == {'commitment_ids': 201, 'uncertainty_ids': 402, 'meter_failure_ids': 201}
    assert data['unresolved_truncated'] == {'commitment_ids': True, 'uncertainty_ids': True, 'meter_failure_ids': True}
    assert len(data['entries']) <= 200 and len(data['reconciliations']) <= 50 and len(data['meter_recoveries']) <= 50


# E133: concurrent reads take no lock and count a reservation or its usage exactly once.

def test_e133_concurrent_reads_never_deadlock_and_count_each_liability_once(db_costs):
    costs = db_costs
    for name in ('alpha', 'beta'):
        costs.configure_scope(scope(name), HUMAN)
        costs.configure_ceiling(name, HUMAN, amount='100', currency='USD', period_start=START, period_end=END)
    alpha = costs.begin_operation('alpha', WORKER, request_id='a', method='m')['operation_id']
    beta = costs.begin_operation('beta', WORKER, request_id='b', method='m')['operation_id']
    statuses, totals = [], []

    def reads(order):
        s1 = S1(costs.db)
        for _ in range(20):
            for name in order:
                statuses.append(s1.get('/spending')[0])
                statuses.append(s1.get('/spending/operations?scope=' + name)[0])
    # `result()` raises the failure of a worker thread in the test.
    with ThreadPoolExecutor(max_workers=2) as pool:
        for done in [pool.submit(reads, order) for order in (('alpha', 'beta'), ('beta', 'alpha'))]:
            done.result(timeout=120)
    assert set(statuses) == {200}
    entered, release = threading.Event(), threading.Event()

    def call(bound):
        entered.set()
        release.wait(30)
        return SyntheticResult('ok', '1')
    adapter = SyntheticOperationAdapter(costs, 'alpha', max_units='1')
    worker = threading.Thread(target=lambda: adapter.execute(WORKER, request_id='live', method='m', call=call))
    worker.start()
    assert entered.wait(30)
    for _ in range(5):
        view = overview_scope(costs.db, 'alpha')
        totals.append((view['actual_amount'], view['outstanding_amount']))
    release.set()
    worker.join(30)
    for _ in range(5):
        view = overview_scope(costs.db, 'alpha')
        totals.append((view['actual_amount'], view['outstanding_amount']))
    assert set(totals) <= {('0', '0.125'), ('0.125', '0')} and totals[0] == ('0', '0.125') and totals[-1] == ('0.125', '0')
    assert detail(costs.db, alpha)['operation_id'] == alpha and detail(costs.db, beta)['operation_id'] == beta
