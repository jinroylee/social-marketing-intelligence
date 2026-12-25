"""S26 AC6: damaged stored values through the real S1 routes (C3.7 rows E28-E39, E114-E124, E156).

The real producers build the ledger (``s26_ledger.build``); SQL then damages one stored value. Each S1 read answers HTTP
200; the damaged field, and each total, status or decision that reads it, is the unreadable marker; the other fields
still read. The strict owner path raises for the same value before any adapter call. Expected values are literals.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import pytest
from psycopg import sql

from smi_costs import CostScope, SyntheticOperationAdapter, UsageAccounting
from smi_costs import ledger as cost_ledger
from smi_ingestion.evidence import EvidenceError

from s26_ledger import END, MEASURED, SCOPES, START, build
from s26_support import S1, render
from test_s26_client_display import guard_reasons
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive
MARK = {'state': 'unreadable', 'code': 'spending_value_unreadable'}
DEFINITIONS = tuple(SCOPES.items())
STRICT_FAILURES = (ValueError, ArithmeticError, TypeError, KeyError, EvidenceError)


@pytest.fixture
def ledger(stack, tmp_path):
    return build(stack, tmp_path)


def run(ledger, statement, *arguments):
    with ledger.costs.db.connect() as connection:
        connection.execute(statement, arguments)


def set_path(ledger, table, operation, path, value, *, kind=None):
    """Set ``body #> path`` of the rows of one operation to the JSON text ``value`` (all rows of ``kind`` when given)."""
    where = sql.SQL(' AND kind=%s') if kind else sql.SQL('')
    statement = sql.SQL('UPDATE {} SET body = jsonb_set(body, %s::text[], %s::jsonb) WHERE operation_id=%s{}').format(sql.Identifier(table), where)
    run(ledger, statement, '{' + ','.join(path) + '}', value, ledger.operations[operation], *([kind] if kind else []))


def detail(ledger, name):
    status, envelope = S1(ledger.costs.db).get('/spending/operations/' + ledger.operations[name])
    assert status == 200, envelope
    return envelope['data']


def overview(ledger):
    status, envelope = S1(ledger.costs.db, definitions=DEFINITIONS).get('/spending')
    assert status == 200, envelope
    return {row['definition']: row for row in envelope['data']['definitions']}


def allowance(ledger, scope_id):
    return overview(ledger)[scope_id]['allowance']


def summary(ledger, name):
    status, envelope = S1(ledger.costs.db).get('/spending/operations?limit=100')
    assert status == 200, envelope
    return next(row for row in envelope['data']['operations'] if row['operation_id'] == ledger.operations[name])


def usage(view):
    return next(entry for entry in view['entries'] if entry['kind'] == 'usage')


def strict_refuses(ledger, scope_id='fixture-oct'):
    """The strict path raises for the damaged value and runs no adapter call."""
    with pytest.raises(STRICT_FAILURES):
        ledger.costs.allowance(scope_id, HUMAN)
    calls = []
    adapter = SyntheticOperationAdapter(ledger.costs, scope_id, max_units='1')
    with pytest.raises(STRICT_FAILURES):
        adapter.execute(WORKER, request_id='after-damage', method='fixture-read-v1', call=lambda bound: calls.append(bound))
    assert calls == []


# E28 E29 E30 E116 E123: stored amounts.

DAMAGED_AMOUNTS = ['"' + '9' * 5000 + '"', '"-' + '9' * 5000 + '"', '"1e400"', '"NaN"', '"Infinity"', '1e400', 'true', '[]', '{}',
                   '"0.' + '1' * 25 + '"', '9' * 5000, '-' + '9' * 5000, '"1_000"', '" 5 "', '"５"', '"٣"', '"+5"', '".5"', '"5."', '"0.50"',
                   '"-0"', '"0.1000000000000000000000000"', '0.125', '"' + '1' * 38 + '"']


@pytest.mark.parametrize('value', DAMAGED_AMOUNTS)
def test_e28_e29_e30_e116_e123_damaged_amount_is_the_marker_in_each_read(ledger, value):
    set_path(ledger, 'cost_entries', 'settled', ('amount',), value, kind='usage')
    view = detail(ledger, 'settled')
    assert usage(view)['amount'] == MARK and view['actuals']['amount'] == MARK
    assert usage(view)['units'] == '1' and usage(view)['unit_rate'] == '0.125'
    assert summary(ledger, 'settled')['actual_amount'] == MARK
    scope = allowance(ledger, 'fixture-oct')
    assert scope['actual_amount'] == MARK and scope['available_amount'] == MARK and scope['over_ceiling_amount'] == MARK
    # The block of the open uncertainty reads no amount, so the decision keeps it (AC12 decision lines).
    assert scope['blocked_reason'] == 'cost_coverage_unavailable' == scope['result_statement']['decision']
    assert allowance(ledger, 'provider-usd')['actual_amount'] == '0.002'
    strict_refuses(ledger)


@pytest.mark.parametrize(('value', 'shown'), [('"0.5"', '0.5'), ('"0"', '0'), ('"10"', '10'), ('"' + '1' * 37 + '"', '1' * 37),
                                              ('"0.' + '0' * 23 + '1"', '0.' + '0' * 23 + '1')])
def test_e28_e30_e123_controls_are_shown_exactly(ledger, value, shown):
    set_path(ledger, 'cost_entries', 'settled', ('amount',), value, kind='usage')
    view = detail(ledger, 'settled')
    assert usage(view)['amount'] == shown and view['actuals']['amount'] == shown
    assert summary(ledger, 'settled')['actual_amount'] == shown


def test_e116_depth_in_an_amount_and_in_unknown_keys(ledger):
    deep = '[' * 10000 + ']' * 10000
    set_path(ledger, 'cost_entries', 'settled', ('amount',), deep, kind='usage')
    assert detail(ledger, 'settled')['actuals']['amount'] == MARK
    set_path(ledger, 'cost_entries', 'settled', ('amount',), '"0.125"', kind='usage')
    for table, name in (('cost_entries', 'settled'), ('cost_reconciliations', 'violated'), ('cost_meter_recoveries', 'violated')):
        set_path(ledger, table, name, ('unknown_key',), deep)
    for depth in (5000, 10000):
        set_path(ledger, 'cost_entries', 'provider', ('other',), '{"a":' * depth + '1' + '}' * depth)
    settled, violated = detail(ledger, 'settled'), detail(ledger, 'violated')
    assert settled['actuals']['amount'] == '0.125' and 'spending_value_unreadable' not in json.dumps(settled)
    assert violated['limits']['meter_health'] == 'recovered' and violated['reconciliations'][0]['outcome'] == 'succeeded'
    assert '"unknown_key"' not in json.dumps(violated) and detail(ledger, 'provider')['actuals']['amount'] == '0.002'


def test_e31_units_and_rate(ledger):
    set_path(ledger, 'cost_entries', 'settled', ('units',), '"1' + '0' * 400 + '"', kind='usage')
    set_path(ledger, 'cost_entries', 'violated', ('unit_rate',), '"-1"', kind='usage')
    assert usage(detail(ledger, 'settled'))['units'] == MARK
    assert usage(detail(ledger, 'violated'))['unit_rate'] == MARK


@pytest.mark.parametrize('value', ['"9999-12-31T23:59:59-05:00"', '"0001-01-01T00:00:00+05:00"', '"x"', '5', '"2026-01-01T00:00:00"'])
def test_e32_measured_at(ledger, value):
    set_path(ledger, 'cost_entries', 'settled', ('measured_at',), value, kind='usage')
    view = detail(ledger, 'settled')
    assert usage(view)['measured_at'] == MARK and usage(view)['amount'] == '0.125'


# E33 E34 E35: reconciliation and recovery lists.

@pytest.mark.parametrize('value', ['{}', '[[]]', json.dumps([f'id-{n}' for n in range(202)]), '"a"', '["a","a"]', '[""]', '["' + 'x' * 201 + '"]'])
def test_e33_damaged_commitment_ids(ledger, value):
    ledger.costs.record_commitment(ledger.operations['violated'], WORKER, measurement_id='commitment-v', amount='0.1', currency='USD',
                                   measured_at=MEASURED, provenance='simulated-order-v1')
    set_path(ledger, 'cost_reconciliations', 'violated', ('commitment_ids',), value)
    view = detail(ledger, 'violated')
    assert view['reconciliations'][0]['commitment_ids'] == MARK
    for name in ('commitment_ids', 'uncertainty_ids'):
        assert view['unresolved'][name] == MARK and view['unresolved_counts'][name] == MARK, name
    assert view['commitments']['amount'] == MARK and view['coverage']['status'] == MARK
    scope = allowance(ledger, 'fixture-oct')
    assert scope['blocked_reason'] == MARK and scope['declared_commitment_amount'] == MARK
    assert scope['unresolved_commitment_count'] == MARK


@pytest.mark.parametrize(('path', 'value'), [(('settle_admission',), '"true"'), (('outcome',), '[]'), (('outcome',), '"other"')])
def test_e34_settlement_and_outcome(ledger, path, value):
    set_path(ledger, 'cost_reconciliations', 'violated', path, value)
    view = detail(ledger, 'violated')
    assert view['reconciliations'][0][path[0]] == MARK and view['limits']['billing_state'] == MARK


@pytest.mark.parametrize('value', ['{}', json.dumps([f'admission-meter:{n}' for n in range(202)])])
def test_e35_damaged_failure_ids_never_read_as_recovered(ledger, value):
    set_path(ledger, 'cost_meter_recoveries', 'violated', ('failure_ids',), value)
    view = detail(ledger, 'violated')
    assert view['limits']['meter_health'] == MARK and view['meter_recoveries'][0]['failure_ids'] == MARK
    assert allowance(ledger, 'fixture-oct')['blocked_reason'] == MARK


# E36 E37 E119 E122: scope configuration.

@pytest.mark.parametrize(('path', 'value', 'field'), [(('classification',), '[]', 'classification'), (('currency',), '{}', 'currency'),
                                                      (('unit_rate',), '"1e400"', None), (('period_start',), '"99999-01-01T00:00:00+00:00"', 'period_start'),
                                                      (('currency',), '"usd"', 'currency'), (('currency',), '"US"', 'currency'),
                                                      (('currency',), '"USDX"', 'currency'), (('unit_rate',), 'null', None)])
def test_e36_e121_e122_damaged_scope_fields(ledger, path, value, field):
    run(ledger, 'UPDATE cost_scopes SET configuration = jsonb_set(configuration, %s::text[], %s::jsonb) WHERE scope_id=%s',
        '{' + path[0] + '}', value, 'fixture-oct')
    row = overview(ledger)['fixture-oct']
    assert row['state'] == MARK and row['can_configure'] is False
    view = detail(ledger, 'settled')
    if field is not None:
        assert row['allowance'][field] == MARK and view['scope'][field] == MARK
    else:
        assert view['scope']['unit_rate'] == MARK and row['unit_rate'] == '0.125'
    if field == 'classification':
        assert row['allowance']['blocked_reason'] == MARK and row['allowance']['result_statement']['decision'] == MARK
    if field == 'period_start':
        assert row['allowance']['result_statement']['time_window']['period_start'] == MARK


def test_e37_deep_unknown_key_in_a_stored_configuration_is_differs(ledger):
    for depth in (5000, 10000):
        run(ledger, 'UPDATE cost_scopes SET configuration = jsonb_set(configuration, %s, %s::jsonb) WHERE scope_id=%s',
            '{extra}', '[' * depth + ']' * depth, 'fixture-oct')
        row = overview(ledger)['fixture-oct']
        assert row['state'] == 'differs' and row['allowance']['actual_amount'] == '0.25', depth


@pytest.mark.parametrize('value', ['[]', 'null'])
def test_e119_configuration_not_an_object(ledger, value):
    run(ledger, 'UPDATE cost_scopes SET configuration=%s::jsonb WHERE scope_id=%s', value, 'fixture-oct')
    row = overview(ledger)['fixture-oct']
    assert row['state'] == MARK and row['can_configure'] is False
    for key in ('currency', 'classification', 'period_start', 'blocked_reason', 'enforced_monetary_control'):
        assert row['allowance'][key] == MARK, key
    assert row['allowance']['result_statement']['decision'] == MARK


@pytest.mark.parametrize('value', ['[]', '"x"', 'null', '{}'])
def test_e119_body_not_an_object_or_empty(ledger, value):
    run(ledger, "UPDATE cost_entries SET body=%s::jsonb WHERE operation_id=%s AND kind='usage'", value, ledger.operations['settled'])
    view = detail(ledger, 'settled')
    entry = usage(view)
    assert entry['amount'] == MARK and entry['measured_at'] == MARK and entry['recorder'] == MARK
    assert view['actuals']['amount'] == MARK and allowance(ledger, 'fixture-oct')['actual_amount'] == MARK
    run(ledger, 'UPDATE cost_reconciliations SET body=%s::jsonb WHERE operation_id=%s', value, ledger.operations['violated'])
    assert detail(ledger, 'violated')['reconciliations'][0]['outcome'] == MARK


def test_e122_forecast_nulls_are_unknown_not_the_marker(ledger):
    scope = overview(ledger)['forecast-krw']
    assert scope['state'] == 'configured' and scope['unit_rate'] is None and scope['allowance']['result_statement']['versions']['rate_version'] is None
    view = detail(ledger, 'forecast')
    assert view['scope']['unit_rate'] is None and 'spending_value_unreadable' not in json.dumps(view)
    run(ledger, 'UPDATE cost_admissions SET reserved_amount=NULL WHERE operation_id=%s', ledger.operations['settled'])
    assert detail(ledger, 'settled')['admission']['reserved_amount'] is None


# E38 E39 E120 E121: text, actors, counts and closed codes.

@pytest.mark.parametrize(('value', 'shown'), [('<b>x</b>', '<b>x</b>'), ('future_code', 'future_code'), ('y' * 201, MARK), ('', MARK),
                                              ('   ', MARK)])
def test_e38_admission_reason_is_stored_text_or_the_marker(ledger, value, shown):
    run(ledger, 'UPDATE cost_admissions SET reason=%s WHERE operation_id=%s', value, ledger.operations['refused'])
    view = detail(ledger, 'refused')
    assert view['admission']['reason'] == shown
    assert summary(ledger, 'refused')['admission_reason'] == shown


@pytest.mark.parametrize(('path', 'value', 'kind', 'operation'), [
    (('reason',), '{}', 'meter_failure', 'violated'), (('reason',), '"   "', 'meter_failure', 'violated'),
    (('provenance',), json.dumps('p' * 201), 'usage', 'settled'), (('provenance',), '"   "', 'usage', 'settled'),
    (('recorder',), '{"actor_id": [], "kind": {}}', 'usage', 'settled'), (('recorder',), '{"actor_id": "a", "kind": "human", "x": 1}', 'usage', 'settled'),
    (('synthetic',), '"true"', 'usage', 'settled'), (('measurement_basis',), '"x"', 'usage', 'provider'),
    (('token_usage', 'input_tokens'), '9' * 5000, 'usage', 'provider'), (('token_usage', 'input_tokens'), '-1', 'usage', 'provider'),
    (('token_usage', 'input_tokens'), 'true', 'usage', 'provider'),
])
def test_e39_e120_e121_damaged_entry_fields(ledger, path, value, kind, operation):
    set_path(ledger, 'cost_entries', operation, path, value, kind=kind)
    view = detail(ledger, operation)
    entry = next(e for e in view['entries'] if e['kind'] == kind)
    field = entry[path[0]] if len(path) == 1 else entry[path[0]][path[1]]
    assert field == MARK


def test_e120_counts_are_digit_strings_and_closed_codes_are_checked(ledger):
    set_path(ledger, 'cost_entries', 'provider', ('token_usage', 'input_tokens'), '1234567890123456789012', kind='usage')
    entry = usage(detail(ledger, 'provider'))
    assert entry['token_usage']['input_tokens'] == '1234567890123456789012' and entry['token_usage']['output_tokens'] == '200'
    set_path(ledger, 'cost_reconciliations', 'violated', ('evidence_id',), json.dumps('e' * 201))
    assert detail(ledger, 'violated')['reconciliations'][0]['evidence_id'] == MARK


def test_e121_entry_currency_that_differs_from_its_scope(ledger):
    set_path(ledger, 'cost_entries', 'declared', ('currency',), '"EUR"', kind='commitment')
    view = detail(ledger, 'declared')
    assert next(e for e in view['entries'] if e['kind'] == 'commitment')['currency'] == MARK
    assert view['commitments']['amount'] == MARK
    assert allowance(ledger, 'fixture-oct')['declared_commitment_amount'] == MARK


# E117 E118: numeric and time columns.

@pytest.mark.parametrize('value', ['NaN', 'Infinity', '1' + '0' * 1000])
def test_e117_damaged_ceiling(ledger, value):
    run(ledger, 'UPDATE cost_ceilings SET amount=%s::numeric WHERE scope_id=%s', value, 'fixture-oct')
    scope = allowance(ledger, 'fixture-oct')
    for key in ('ceiling_amount', 'available_amount', 'over_ceiling_amount', 'blocked_reason'):
        assert scope[key] == MARK, key
    assert scope['result_statement']['decision'] == MARK
    strict_refuses(ledger)


def test_e117_damaged_admission_numbers(ledger):
    run(ledger, "UPDATE cost_admissions SET max_units='NaN', reserved_amount='NaN' WHERE operation_id=%s", ledger.operations['settled'])
    view = detail(ledger, 'settled')
    assert view['admission']['max_units'] == MARK and view['admission']['reserved_amount'] == MARK
    assert view['limits']['known_charge_bound'] == MARK


def test_e118_infinite_times_are_the_marker(ledger):
    run(ledger, "UPDATE cost_entries SET recorded_at='-infinity' WHERE operation_id=%s AND kind='usage'", ledger.operations['settled'])
    run(ledger, "UPDATE cost_reconciliations SET recorded_at='-infinity' WHERE operation_id=%s", ledger.operations['violated'])
    run(ledger, "UPDATE cost_ceilings SET updated_at='-infinity' WHERE scope_id='fixture-oct'")
    run(ledger, "UPDATE cost_scopes SET created_at='-infinity' WHERE scope_id='fixture-oct'")
    assert usage(detail(ledger, 'settled'))['recorded_at'] == MARK
    assert detail(ledger, 'violated')['reconciliations'][0]['recorded_at'] == MARK
    assert allowance(ledger, 'fixture-oct')['updated_at'] == MARK
    assert detail(ledger, 'settled')['scope']['configured_at'] == MARK


# E124 E156: totals.

def test_e124_largest_stored_products_sum_exactly(ledger):
    costs = UsageAccounting(ledger.costs.db)
    big = CostScope('big-usd', 'synthetic-local', 'big-meter', 'metered', 'USD', START, END, unit='unit', rate_version='big-v1',
                    unit_rate='1000000000000000000')
    costs.configure_scope(big, HUMAN)
    for n in range(10):
        operation = costs.begin_operation('big-usd', WORKER, request_id=f'big-{n}', method='m')['operation_id']
        costs.record_usage(operation, HUMAN, measurement_id=f'big-{n}', units='1000000000000000000', rate_version='big-v1',
                           measured_at=START, provenance='simulated-meter-v1')
    total = '1' + '0' * 37
    status, envelope = S1(ledger.costs.db, definitions=(('big', big),)).get('/spending')
    assert status == 200 and envelope['data']['definitions'][0]['allowance']['actual_amount'] == total
    assert detail(ledger, 'settled')['actuals']['amount'] == '0.125'


def one_damaged_of_three(ledger):
    """Two good usage entries and one damaged usage entry of one scope; return SR1 ``actual_amount`` of that scope."""
    costs = UsageAccounting(ledger.costs.db)
    costs.configure_scope(CostScope('three-usd', 'synthetic-local', 'm', 'metered', 'USD', START, END, unit='u', rate_version='v1',
                                    unit_rate='0.5'), HUMAN)
    for n in range(3):
        operation = costs.begin_operation('three-usd', WORKER, request_id=f'three-{n}', method='m')['operation_id']
        costs.record_usage(operation, HUMAN, measurement_id=f'three-{n}', units='1', rate_version='v1', measured_at=START,
                           provenance='simulated-meter-v1')
    run(ledger, """UPDATE cost_entries SET body = jsonb_set(body, '{amount}', '"1e400"') WHERE measurement_id='three-1'""")
    status, envelope = S1(ledger.costs.db, definitions=(('three', SCOPES['plain-usd']),)).get('/spending')
    assert status == 200
    return next(row for row in envelope['data']['other_scopes'] if row['scope_id'] == 'three-usd')['allowance']['actual_amount']


def test_e156_a_total_never_omits_a_damaged_amount(ledger, monkeypatch):
    assert one_damaged_of_three(ledger) == MARK
    original = cost_ledger._sum

    def skipping(values):
        return original([value for value in values if value is not cost_ledger.UNREADABLE])
    # Near miss: a ledger copy that skips the damaged entry gives "1" and this check fails.
    monkeypatch.setattr(cost_ledger, '_sum', skipping)
    run(ledger, "DELETE FROM cost_entries WHERE measurement_id LIKE 'three-%%'")
    run(ledger, "DELETE FROM cost_operations WHERE scope_id='three-usd'")
    run(ledger, "DELETE FROM cost_scopes WHERE scope_id='three-usd'")
    assert one_damaged_of_three(ledger) == '1'


def test_e125_sr4_renders_with_a_damaged_task_operation_while_the_strict_task_read_raises(ledger):
    set_path(ledger, 'cost_entries', 'settled', ('amount',), '"1e400"', kind='usage')
    status, envelope = S1(ledger.costs.db).get(f'/spending/tasks/{ledger.task_id}')
    assert status == 200
    settled = next(row for row in envelope['data']['operations'] if row['operation_id'] == ledger.operations['settled'])
    assert settled['actual_amount'] == MARK
    with pytest.raises(STRICT_FAILURES):
        ledger.costs.task_operations(ledger.task_id, HUMAN)


def test_e126_producer_reasons_come_back_as_stored(ledger):
    declared = detail(ledger, 'declared')
    assert next(e for e in declared['entries'] if e['kind'] == 'unknown')['reason'] == 'counter_unavailable'
    violated = detail(ledger, 'violated')
    assert next(e for e in violated['entries'] if e['kind'] == 'meter_failure')['reason'] == 'synthetic_service_bound_violated'
    costs = UsageAccounting(ledger.costs.db)
    costs.record_uncertainty(ledger.operations['declared'], WORKER, measurement_id='unknown-markup', state='unknown',
                             measured_at=START, provenance='simulated-counter-v1', reason='<b>x</b>')
    entries = detail(ledger, 'declared')['entries']
    assert next(e for e in entries if e['measurement_id'] == 'unknown-markup')['reason'] == '<b>x</b>'


def test_e56_every_cost_code_stored_as_a_reason_comes_back(ledger):
    from smi_costs import codes as cost_codes
    for code in sorted(cost_codes.COST_CODES):
        run(ledger, 'UPDATE cost_admissions SET reason=%s WHERE operation_id=%s', code, ledger.operations['refused'])
        set_path(ledger, 'cost_entries', 'violated', ('reason',), json.dumps(code), kind='meter_failure')
        assert detail(ledger, 'refused')['admission']['reason'] == code
        assert next(e for e in detail(ledger, 'violated')['entries'] if e['kind'] == 'meter_failure')['reason'] == code



def _catalog_text(key: str) -> str:
    """The EN text of one catalog key, read from `catalogs.mjs` (the first, EN, block holds each key one time first)."""
    source = (Path(__file__).resolve().parents[1] / 'src/smi_review/static/client/catalogs.mjs').read_text()
    return re.search(rf"'{re.escape(key)}': '([^']*)'", source).group(1)


@pytest.mark.parametrize('code', sorted(guard_reasons()))
def test_e60_e127_each_guard_reason_stored_as_the_admission_reason_comes_back_and_shows_its_text(ledger, code):
    run(ledger, 'UPDATE cost_admissions SET reason=%s WHERE operation_id=%s', code, ledger.operations['refused'])
    path = '/spending/operations/' + ledger.operations['refused']
    status, envelope = S1(ledger.costs.db).get(path)
    assert status == 200 and envelope['data']['admission']['reason'] == code
    page = render('operation', ledger.operations['refused'], {path: envelope})
    assert _catalog_text('spending.guardReason.' + code) in page['text']
    assert all(code not in text for text in page['text'])


# S26 round 1 correction C1: a finite time that a Python datetime cannot hold.

OUT_OF_RANGE = ('9999-12-31T23:59:59-05:00', '0001-01-01T00:00:00+05:00', '10000-01-01 00:00:00+00', '0001-01-01 00:00:00+00 BC')
TIME_COLUMNS = {
    'cost_entries.recorded_at': ("UPDATE cost_entries SET recorded_at=%s::timestamptz WHERE operation_id=%s AND kind='usage'", 'settled'),
    'cost_operations.created_at': ('UPDATE cost_operations SET created_at=%s::timestamptz WHERE id=%s', 'settled'),
    'cost_reconciliations.recorded_at': ('UPDATE cost_reconciliations SET recorded_at=%s::timestamptz WHERE operation_id=%s', 'violated'),
    'cost_meter_recoveries.recorded_at': ('UPDATE cost_meter_recoveries SET recorded_at=%s::timestamptz WHERE operation_id=%s', 'violated'),
    'cost_scopes.created_at': ("UPDATE cost_scopes SET created_at=%s::timestamptz WHERE scope_id='fixture-oct' AND %s::uuid IS NOT NULL", 'settled'),
    'cost_ceilings.updated_at': ("UPDATE cost_ceilings SET updated_at=%s::timestamptz WHERE scope_id='fixture-oct' AND %s::uuid IS NOT NULL", 'settled'),
}


def shown_time(ledger, column):
    """The field that shows the time ``column``, from the read that holds it."""
    if column == 'cost_ceilings.updated_at':
        return allowance(ledger, 'fixture-oct')['updated_at']
    view = detail(ledger, TIME_COLUMNS[column][1])
    return {'cost_entries.recorded_at': lambda: usage(view)['recorded_at'], 'cost_operations.created_at': lambda: view['created_at'],
            'cost_reconciliations.recorded_at': lambda: view['reconciliations'][0]['recorded_at'],
            'cost_meter_recoveries.recorded_at': lambda: view['meter_recoveries'][0]['recorded_at'],
            'cost_scopes.created_at': lambda: view['scope']['configured_at']}[column]()


@pytest.mark.parametrize('value', OUT_OF_RANGE)
@pytest.mark.parametrize('column', TIME_COLUMNS)
def test_c37_out_of_range_finite_times_are_the_marker(ledger, column, value):
    statement, name = TIME_COLUMNS[column]
    run(ledger, statement, value, ledger.operations[name])
    s1 = S1(ledger.costs.db, definitions=DEFINITIONS)
    paths = ('/spending', '/spending/operations?limit=100', '/spending/operations/' + ledger.operations['settled'],
             '/spending/operations/' + ledger.operations['violated'], f'/spending/tasks/{ledger.task_id}')
    assert [s1.get(path)[0] for path in paths] == [200] * len(paths)
    assert shown_time(ledger, column) == MARK
    # Only the time is the marker: each figure still reads.
    assert usage(detail(ledger, 'settled'))['amount'] == '0.125' and allowance(ledger, 'fixture-oct')['actual_amount'] == '0.25'


@pytest.mark.parametrize('value', ['9999-12-30T00:00:00+00:00', '0001-01-03T00:00:00+00:00', '2026-10-28T00:00:00.5+00:00'])
@pytest.mark.parametrize('column', TIME_COLUMNS)
def test_c37_controls_a_time_in_range_is_shown_as_the_same_instant(ledger, column, value):
    statement, name = TIME_COLUMNS[column]
    run(ledger, statement, value, ledger.operations[name])
    assert datetime.fromisoformat(shown_time(ledger, column)) == datetime.fromisoformat(value)


def test_c37_an_out_of_range_operation_time_keeps_the_page_order_and_the_cursor(ledger):
    run(ledger, "UPDATE cost_operations SET created_at='10000-01-01 00:00:00+00' WHERE id=%s", ledger.operations['settled'])
    run(ledger, "UPDATE cost_operations SET created_at='0001-01-01 00:00:00+00 BC' WHERE id=%s", ledger.operations['provider'])
    s1, seen, cursor = S1(ledger.costs.db), [], ''
    while cursor is not None:
        status, envelope = s1.get('/spending/operations?limit=1' + (f'&cursor={cursor}' if cursor else ''))
        assert status == 200, envelope
        seen.append(envelope['data']['operations'][0]['operation_id'])
        cursor = envelope['data']['next_cursor']
    assert len(seen) == len(ledger.operations) and set(seen) == set(ledger.operations.values())
    assert (seen[0], seen[-1]) == (ledger.operations['settled'], ledger.operations['provider'])


@pytest.mark.parametrize(('value', 'place'), [('10000-01-01 00:00:00+00', -1), ('0001-01-01 00:00:00+00 BC', 0)])
def test_c37_an_out_of_range_entry_time_keeps_the_stored_order(ledger, value, place):
    entries = [entry['measurement_id'] for entry in detail(ledger, 'violated')['entries']]
    assert len(entries) == 2 and 'bill-violated' in entries
    run(ledger, "UPDATE cost_entries SET recorded_at=%s::timestamptz WHERE measurement_id='bill-violated'", value)
    assert detail(ledger, 'violated')['entries'][place]['measurement_id'] == 'bill-violated'


# S26 round 1 correction C3: a stored unit bound outside the domain of `contracts.decimal`.

@pytest.mark.parametrize('value', ['10000000000000000000', '1000000000000000001', '0.0000000000001'])
def test_e117_max_units_outside_the_producer_domain(ledger, value):
    run(ledger, 'UPDATE cost_admissions SET max_units=%s::numeric WHERE operation_id=%s', value, ledger.operations['settled'])
    view = detail(ledger, 'settled')
    assert view['admission']['max_units'] == MARK and view['limits']['known_unit_bound'] == MARK
    assert view['limits']['bound_status'] == MARK and summary(ledger, 'settled')['bound_status'] == MARK
    assert view['admission']['reserved_amount'] == '0.125' == view['limits']['known_charge_bound'] and view['actuals']['amount'] == '0.125'


@pytest.mark.parametrize(('value', 'shown', 'bound'), [('1', '1', 'within_bound'), ('1.0000000000000', '1', 'within_bound'),
                                                       ('1000000000000000000', '1000000000000000000', 'within_bound'),
                                                       ('0.000000000001', '0.000000000001', 'violated')])
def test_e117_controls_max_units_in_the_producer_domain(ledger, value, shown, bound):
    run(ledger, 'UPDATE cost_admissions SET max_units=%s::numeric WHERE operation_id=%s', value, ledger.operations['settled'])
    view = detail(ledger, 'settled')
    assert view['admission']['max_units'] == shown == view['limits']['known_unit_bound'] and view['limits']['bound_status'] == bound


# S26 round 1 correction C4: a stored identity that fails `contracts.text`.

DAMAGED_IDS = ('', '   ', 'x' * 201)


@pytest.mark.parametrize('value', DAMAGED_IDS)
@pytest.mark.parametrize(('statement', 'operation', 'listed', 'field'), [
    ("UPDATE cost_entries SET measurement_id=%s WHERE operation_id=%s AND kind='usage'", 'settled', 'entries', 'measurement_id'),
    ('UPDATE cost_reconciliations SET reconciliation_id=%s WHERE operation_id=%s', 'violated', 'reconciliations', 'reconciliation_id'),
    ('UPDATE cost_meter_recoveries SET recovery_id=%s WHERE operation_id=%s', 'violated', 'meter_recoveries', 'recovery_id')])
def test_e120_identity_columns_follow_the_text_rule(ledger, statement, operation, listed, field, value):
    run(ledger, statement, value, ledger.operations[operation])
    path = '/spending/operations/' + ledger.operations[operation]
    status, envelope = S1(ledger.costs.db).get(path)
    assert status == 200 and len(envelope['data'][listed]) == 1
    row = envelope['data'][listed][0]
    assert row[field] == MARK and row['provenance'] != MARK and row['recorded_at'] != MARK
    assert allowance(ledger, 'fixture-oct')['actual_amount'] == '0.25'
    page = render('operation', ledger.operations[operation], {path: envelope})
    assert _catalog_text('spending.value.unreadable') in page['text'] and all('x' * 201 not in text for text in page['text'])


@pytest.mark.parametrize('value', DAMAGED_IDS)
def test_e120_the_measurement_of_a_reconciliation_follows_the_text_rule(ledger, value):
    # The foreign key needs both rows: a copy of the entry gets the damaged ID, then the reconciliation names the copy.
    run(ledger, "INSERT INTO cost_entries(workspace_id,measurement_id,operation_id,kind,body,recorded_at) "
                "SELECT workspace_id,%s,operation_id,kind,body,recorded_at FROM cost_entries WHERE measurement_id='bill-violated'", value)
    run(ledger, 'UPDATE cost_reconciliations SET measurement_id=%s WHERE operation_id=%s', value, ledger.operations['violated'])
    run(ledger, "DELETE FROM cost_entries WHERE measurement_id='bill-violated'")
    view = detail(ledger, 'violated')
    assert view['reconciliations'][0]['measurement_id'] == MARK and usage(view)['measurement_id'] == MARK
    assert view['reconciliations'][0]['reconciliation_id'] == 'final-violated' and view['limits']['bound_status'] == MARK


@pytest.mark.parametrize('value', DAMAGED_IDS)
def test_e120_a_scope_id_follows_the_text_rule(ledger, value):
    ledger.costs.configure_scope(CostScope('lonely', 'synthetic-local', 'm', 'forecast_only', 'USD', START, END), HUMAN)
    run(ledger, "UPDATE cost_scopes SET scope_id=%s WHERE scope_id='lonely'", value)
    status, envelope = S1(ledger.costs.db, definitions=DEFINITIONS).get('/spending')
    assert status == 200 and len(envelope['data']['other_scopes']) == 1
    other = envelope['data']['other_scopes'][0]
    assert other['scope_id'] == MARK == other['allowance']['scope_id'] and other['configuration']['service'] == 'm'
    assert allowance(ledger, 'fixture-oct')['scope_id'] == 'fixture-oct'


@pytest.mark.parametrize('value', DAMAGED_IDS)
@pytest.mark.parametrize(('kind', 'listed', 'amount'), [('commitment', 'commitment_ids', 'commitments'), ('unknown', 'uncertainty_ids', None),
                                                        ('forecast', None, 'forecasts')])
def test_e120_a_figure_that_reads_a_damaged_id_is_the_marker(ledger, kind, listed, amount, value):
    run(ledger, 'UPDATE cost_entries SET measurement_id=%s WHERE operation_id=%s AND kind=%s', value, ledger.operations['declared'], kind)
    view, scope = detail(ledger, 'declared'), allowance(ledger, 'fixture-oct')
    assert next(entry for entry in view['entries'] if entry['kind'] == kind)['measurement_id'] == MARK
    for name, stored in (('commitment_ids', ['commitment-1']), ('uncertainty_ids', ['unknown-1'])):
        damaged = name == listed
        assert view['unresolved'][name] == (MARK if damaged else stored), name
        assert view['unresolved_counts'][name] == (MARK if damaged else 1), name
    for name, stored in (('commitments', '0.25'), ('forecasts', '0.5')):
        assert view[name]['amount'] == (MARK if name == amount else stored), name
    assert scope['unresolved_commitment_count'] == (MARK if kind == 'commitment' else 1)
    assert scope['unresolved_uncertainty_count'] == (MARK if kind == 'unknown' else 1)
    assert scope['blocked_reason'] == ('cost_coverage_unavailable' if kind == 'forecast' else MARK) and scope['actual_amount'] == '0.25'


@pytest.mark.parametrize('value', DAMAGED_IDS)
def test_e120_a_damaged_usage_id_leaves_the_bound_unknown_and_the_strict_read_unchanged(ledger, value):
    run(ledger, "UPDATE cost_entries SET measurement_id=%s WHERE operation_id=%s AND kind='usage'", value, ledger.operations['settled'])
    view = detail(ledger, 'settled')
    assert view['limits']['bound_status'] == MARK and view['actuals']['amount'] == '0.125' and view['coverage']['status'] == 'synthetic_measured'
    strict = ledger.costs.read(ledger.operations['settled'], HUMAN)
    assert strict['entries'][0]['measurement_id'] == value and strict['actuals']['amount'] == '0.125'
