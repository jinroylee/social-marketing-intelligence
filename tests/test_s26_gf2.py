"""S26 gate fix 2: the blocked reason over a damaged reconciliation list (AC6, E33) and the per-list cut of the SR3 `unresolved`
lists under the reply budget (S26-GF3, AC4, E163)."""

from __future__ import annotations

import json
from decimal import Decimal

import pytest
from psycopg import sql

from smi_costs import ledger
from smi_review.api.contracts import MAX_BYTES

from s26_support import S1
from test_s26_rules import ledger as ledger_fixture  # noqa: F401 (pytest fixture)
from test_tasks import HUMAN

CONTROL = {'amount': Decimal('1'), 'paused': False}
COMMITMENT = {'measurement_id': 'commitment-1', 'kind': 'commitment', 'amount': Decimal('0.1')}
USAGE = {'measurement_id': 'usage-1', 'kind': 'usage', 'amount': Decimal('0.125')}


# AC6, E33: a blocked reason that reads an unreadable value is unreadable.

@pytest.mark.parametrize(('classification', 'control'), [('metered', CONTROL), ('forecast_only', None)])
@pytest.mark.parametrize('entries', [[COMMITMENT, USAGE], [USAGE]], ids=['open-commitments-unreadable', 'resolved-unreadable'])
def test_e33_blocked_reason_is_unreadable_when_the_resolved_ids_are(classification, control, entries):
    figures = ledger.allowance_figures(classification, control, entries, ledger.UNREADABLE, frozenset(), [])
    assert figures['blocked_reason'] is ledger.UNREADABLE


def test_e33_control_readable_lists_keep_the_reason():
    assert ledger.allowance_figures('metered', CONTROL, [COMMITMENT, USAGE], frozenset(), frozenset(), [])['blocked_reason'] is None
    assert ledger.allowance_figures('forecast_only', None, [COMMITMENT], frozenset(), frozenset(), [])['blocked_reason'] is None


# S26-GF3, E163: the worst SR3 page cuts each `unresolved` list on its own.

def worst_page(costs, operation):
    """Store the E15 worst page: 201 entries of each unresolved kind, 50 reconciliations and 50 recoveries with 201 long IDs."""
    pad = sql.SQL("repeat(chr(1), 195) || lpad(i::text, 4, '0') || %s")
    ids = sql.SQL("(SELECT jsonb_agg(repeat(chr(1), 195) || lpad(j::text, 4, '0') || %s) FROM generate_series(1, 201) j)")
    with costs.db.connect() as connection:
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


def test_e163_each_unresolved_list_is_cut_on_its_own(ledger_fixture):  # noqa: F811
    costs, operation = ledger_fixture.costs, ledger_fixture.operations['violated']
    worst_page(costs, operation)
    full = costs.operation_view(operation, HUMAN)['unresolved']
    response = S1(costs.db).app.api.handle('GET', '/api/v1/spending/operations/' + operation, body=b'', csrf_tokens=('t',))
    assert response.status == 200 and len(response.body) <= MAX_BYTES
    data = json.loads(response.body)['data']
    assert data['unresolved'] != {'state': 'unreadable', 'code': 'spending_value_unreadable'}
    assert set(data['unresolved']) == {'commitment_ids', 'uncertainty_ids', 'meter_failure_ids'}
    assert data['unresolved_counts'] == {name: len(full[name]) for name in data['unresolved']}
    for name, shown in data['unresolved'].items():
        assert isinstance(shown, list) and 0 < len(shown) <= 200, name
        assert shown == sorted(shown) == full[name][:len(shown)], name
        assert data['unresolved_truncated'][name] is (len(shown) < data['unresolved_counts'][name]), name
    assert any(len(shown) < 200 for shown in data['unresolved'].values())


# S26-GF7, AC12: the allowance view has exactly the keys of `UsageAccounting.allowance` and of AC12; `versions` names the scope
# configuration.

AC12_KEYS = {'operation_count', 'entry_count', 'reconciliation_count', 'meter_recovery_count', 'unresolved_commitment_count',
             'unresolved_uncertainty_count', 'unrecovered_meter_failure_count', 'unknown_cost', 'checked_at', 'result_statement'}


def test_ac12_allowance_view_keys_and_versions_from_the_configuration(ledger_fixture):  # noqa: F811
    costs = ledger_fixture.costs
    status, envelope = S1(costs.db).get('/spending')
    assert status == 200
    data = envelope['data']
    # A definition row holds its configuration fields itself; another stored scope holds them in `configuration`.
    rows = {row['scope_id']: (row['allowance'], row) for row in data['definitions'] if row['allowance'] is not None}
    rows.update({row['scope_id']: (row['allowance'], row['configuration']) for row in data['other_scopes']})
    assert {'fixture-oct', 'provider-usd', 'forecast-krw'} <= set(rows)
    for scope_id, (view, configuration) in rows.items():
        assert set(view) == set(costs.allowance(scope_id, HUMAN)) | AC12_KEYS, scope_id
        basis = configuration.get('measurement_basis', 'synthetic')
        enforced = ledger.enforcement_basis({**configuration, 'measurement_basis': basis}, view['enforced_monetary_control'])
        assert view['result_statement']['versions'] == {'rate_version': configuration['rate_version'], 'measurement_basis': basis,
                                                        'enforcement_basis': enforced}, scope_id
    operation = S1(costs.db).get('/spending/operations/' + ledger_fixture.operations['provider'])[1]['data']
    assert operation['result_statement']['versions'] == {'rate_version': operation['scope']['rate_version'],
                                                         'measurement_basis': 'provider_reported',
                                                         'enforcement_basis': operation['limits']['enforcement_basis']}
