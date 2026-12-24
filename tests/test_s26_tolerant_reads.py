"""S26 AC6 and AC12: the tolerant owner reads over undamaged and damaged stored values.

Each damaged value is written by SQL after the real producers built the ledger (``s26_ledger.build``). Expected values
are literals (E96): a damaged value is ``UNREADABLE`` in its own field and in each figure that reads it, never omitted
and never healthy; the strict reads raise before any adapter call.
"""

from __future__ import annotations

from decimal import Decimal

import psycopg
import pytest
from psycopg import sql

from smi_costs import SyntheticOperationAdapter, SyntheticResult, UsageAccounting
from smi_costs.ledger import UNREADABLE

from s26_ledger import SCOPES, build
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive

SHARED_ALLOWANCE = ('scope_id', 'currency', 'period_start', 'period_end', 'classification', 'ceiling_amount', 'paused', 'operator_id',
                    'updated_at', 'actual_amount', 'outstanding_amount', 'declared_commitment_amount', 'available_amount',
                    'over_ceiling_amount', 'enforced_monetary_control', 'blocked_reason')


def execute(ledger, statement, *arguments):
    with ledger.costs.db.connect() as connection:
        connection.execute(statement, arguments)


def counted(value):
    """A strict value with each token count as its digit string, the one stated difference of the tolerant view (AC6 Count)."""
    if isinstance(value, dict):
        return {k: (str(v) if k.endswith('_tokens') and type(v) is int else counted(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [counted(v) for v in value]
    return value


def unreadable_in(value) -> bool:
    if value is UNREADABLE:
        return True
    if isinstance(value, dict):
        return any(unreadable_in(v) for v in value.values())
    if isinstance(value, list):
        return any(unreadable_in(v) for v in value)
    return False


@pytest.fixture
def ledger(stack, tmp_path):
    return build(stack, tmp_path)


def test_e57_tolerant_views_equal_the_strict_reads_on_producer_rows(ledger):
    costs = ledger.costs
    assert ledger.operations and len(SCOPES) == 4
    for scope in SCOPES:
        view, strict = costs.allowance_view(scope, HUMAN), costs.allowance(scope, HUMAN)
        assert {key: view[key] for key in SHARED_ALLOWANCE} == strict
        assert not unreadable_in(view)
    for name, oid in ledger.operations.items():
        view, strict = costs.operation_view(oid, HUMAN), costs.read(oid, HUMAN)
        shared = set(strict) - {'allowance'}
        assert shared and {key: view[key] for key in shared} == counted({key: strict[key] for key in shared}), name
        assert {key: view['allowance'][key] for key in SHARED_ALLOWANCE} == strict['allowance']
        assert not unreadable_in(view), name


def test_e142_each_statement_value_equals_the_field_that_its_key_names(ledger):
    costs = ledger.costs
    view = costs.allowance_view('fixture-oct', HUMAN)
    statement = view['result_statement']
    assert set(statement) == {'decision', 'observed_population', 'market_coverage', 'source_coverage', 'time_window', 'versions',
                              'evidence', 'uncertainty', 'freshness', 'limits'}
    assert statement['observed_population'] == {'scope_operation_count': view['operation_count']} == {'scope_operation_count': 3}
    assert statement['uncertainty']['unknown_cost'] is view['unknown_cost'] is True
    assert statement['uncertainty']['scope_unresolved_commitment_count'] == view['unresolved_commitment_count'] == 1
    assert statement['uncertainty']['scope_unresolved_uncertainty_count'] == view['unresolved_uncertainty_count'] == 1
    assert statement['uncertainty']['scope_unrecovered_meter_failure_count'] == view['unrecovered_meter_failure_count'] == 0
    assert statement['evidence'] == {'scope_entry_count': view['entry_count'], 'scope_reconciliation_count': view['reconciliation_count'],
                                     'scope_meter_recovery_count': view['meter_recovery_count']}
    assert statement['evidence']['scope_meter_recovery_count'] == 1
    assert statement['freshness'] == {'checked_at': view['checked_at']}
    assert statement['time_window'] == {'period_start': view['period_start'], 'period_end': view['period_end']}
    assert statement['versions'] == {'rate_version': 'synthetic-v1', 'measurement_basis': 'synthetic',
                                     'enforcement_basis': 'bounded_synthetic_service_contract_only'}
    assert statement['limits'] == {'zero_overshoot_guaranteed': False, 'billing_lag_bound': None, 'commercial_charge_verified': False}
    assert statement['market_coverage'] == statement['source_coverage'] == 'not_applicable'
    operation = costs.operation_view(ledger.operations['declared'], HUMAN)
    found = operation['result_statement']
    assert found['decision'] == statement['decision'] == 'cost_coverage_unavailable'
    assert found['observed_population'] == {'scope_operation_count': 3, 'operation_entry_count': 3}
    assert found['evidence']['operation_entry_count'] == len(operation['entries']) == 3
    assert found['evidence']['operation_reconciliation_count'] == 0 and found['evidence']['operation_meter_recovery_count'] == 0
    assert found['uncertainty']['operation_unknown_cost'] is operation['coverage']['unknown_cost'] is True
    assert found['uncertainty']['operation_unresolved_commitment_count'] == len(operation['unresolved']['commitment_ids']) == 1
    assert found['uncertainty']['operation_unresolved_uncertainty_count'] == len(operation['unresolved']['uncertainty_ids']) == 1
    assert found['uncertainty']['operation_unresolved_meter_failure_count'] == 0
    assert found['versions']['enforcement_basis'] == operation['limits']['enforcement_basis']
