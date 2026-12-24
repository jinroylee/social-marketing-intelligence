"""S26 test support: one ledger built only through the real cost producers (AC21, E98).

``build`` makes four scopes and every entry kind:

- ``fixture-oct``: synthetic metered USD, rate 0.125, ceiling 1. Operations: ``settled`` (adapter call of 1 unit, task-attributed),
  ``violated`` (adapter bound violation, a meter failure, final reconciliation of the exact units and meter recovery),
  ``declared`` (a commitment, a forecast and an unknown entry, all unresolved).
- ``provider-usd``: provider-reported metered USD, rate 0.001. Operation ``provider`` (provider adapter with token counts).
- ``forecast-krw``: forecast-only KRW. Operation ``forecast`` (one forecast).
- ``plain-usd``: synthetic metered USD, rate 0.125, no ceiling. Operation ``refused`` (admission refused: control missing).

No test here makes a provider or network request; each adapter call is a counted fake.
"""

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass, field
from datetime import timedelta

from smi_costs import (CostScope, ProviderOperationAdapter, ProviderResult, SyntheticOperationAdapter, SyntheticResult,
                       UsageAccounting)
from smi_ingestion.evidence import EvidenceError
from smi_tasks import OfflineTaskWorker

from support.clock import BASE
from test_tasks import HUMAN, WORKER, setup_task, submit

START = (BASE - timedelta(days=27)).isoformat()
END = (BASE + timedelta(days=365)).isoformat()
MEASURED = (BASE - timedelta(days=8)).isoformat()
RECONCILED = (BASE + timedelta(days=7)).isoformat()
RECOVERED = (BASE + timedelta(days=8)).isoformat()
TOKENS = {'input_tokens': 1000, 'output_tokens': 200, 'total_tokens': 1200, 'cached_tokens': 100, 'cache_write_tokens': 50,
          'reasoning_tokens': 20}

SCOPES = {
    'fixture-oct': CostScope('fixture-oct', 'synthetic-local', 'fixture-meter', 'metered', 'USD', START, END,
                             unit='fixture-unit', rate_version='synthetic-v1', unit_rate='0.125'),
    'provider-usd': CostScope('provider-usd', 'openai', 'responses', 'metered', 'USD', START, END, unit='request',
                              rate_version='provider-v1', unit_rate='0.001', measurement_basis='provider_reported'),
    'forecast-krw': CostScope('forecast-krw', 'synthetic-local', 'planning', 'forecast_only', 'KRW', START, END),
    'plain-usd': CostScope('plain-usd', 'synthetic-local', 'plain-meter', 'metered', 'USD', START, END,
                           unit='fixture-unit', rate_version='synthetic-v1', unit_rate='0.125'),
}


@dataclass
class Ledger:
    """The built ledger: the owner, the task owner and the operation ID of each named operation."""

    costs: UsageAccounting
    tasks: object
    task_id: str
    attempt_id: str
    operations: dict[str, str] = field(default_factory=dict)
    calls: list = field(default_factory=list)


def owner(tasks) -> UsageAccounting:
    costs = UsageAccounting(tasks.db, task_attribution=tasks.resolve_cost_attribution)
    costs.migrate()
    return costs


def task(stack, tmp_path):
    """A completed task with one attempt, from the real task worker."""
    tasks, campaign, evidence, _ = setup_task(stack, tmp_path)
    completed = OfflineTaskWorker(tasks.db, evidence.root).run_one(submit(tasks, campaign)['task_id'], WORKER)
    return tasks, completed['task_id'], completed['attempts'][0]['attempt_id']


def build(stack, tmp_path) -> Ledger:
    tasks, task_id, attempt_id = task(stack, tmp_path)
    costs = owner(tasks)
    for scope in SCOPES.values():
        costs.configure_scope(scope, HUMAN)
    costs.configure_ceiling('fixture-oct', HUMAN, amount='1', currency='USD', period_start=START, period_end=END)
    costs.configure_ceiling('provider-usd', HUMAN, amount='5', currency='USD', period_start=START, period_end=END)
    ledger = Ledger(costs, tasks, task_id, attempt_id)

    def fake(units):
        def call(bound):
            ledger.calls.append(bound)
            return SyntheticResult('ok', units)
        return call

    synthetic = SyntheticOperationAdapter(costs, 'fixture-oct', max_units='1')
    done = synthetic.execute(WORKER, request_id='settled', method='fixture-read-v1', call=fake('1'), task_id=task_id, attempt_id=attempt_id)
    ledger.operations['settled'] = done['operation_id']
    with suppress(EvidenceError):
        synthetic.execute(WORKER, request_id='violated', method='fixture-read-v1', call=fake('3'))
    violated = costs.list(HUMAN)[0]['operation_id']
    ledger.operations['violated'] = violated
    failure = f'admission-meter:{violated}'
    costs.reconcile_usage(violated, HUMAN, reconciliation_id='final-violated', measurement_id='bill-violated', units='1',
                          rate_version='synthetic-v1', measured_at=MEASURED, provenance='simulated-final-meter-v1',
                          reconciled_at=RECONCILED, evidence_id='simulated-final-report-1', outcome='succeeded',
                          settle_admission=True, uncertainty_ids=(failure,))
    costs.recover_meter(violated, HUMAN, recovery_id='recovery-violated', failure_ids=(failure,), recovered_at=RECOVERED,
                        provenance='simulated-health-check-v1', evidence_id='simulated-health-report-1')
    declared = costs.begin_operation('fixture-oct', WORKER, request_id='declared', method='fixture-plan-v1')['operation_id']
    ledger.operations['declared'] = declared
    costs.record_commitment(declared, WORKER, measurement_id='commitment-1', amount='0.25', currency='USD', measured_at=MEASURED,
                            provenance='simulated-order-v1')
    costs.record_forecast(declared, WORKER, measurement_id='forecast-1', amount='0.5', currency='USD', measured_at=MEASURED,
                          provenance='simulated-plan-v1', assumptions='two requests')
    costs.record_uncertainty(declared, WORKER, measurement_id='unknown-1', state='unknown', measured_at=MEASURED,
                             provenance='simulated-counter-v1', reason='counter_unavailable')
    provider = ProviderOperationAdapter(costs, 'provider-usd', max_units='5')

    def reported(bound):
        ledger.calls.append(bound)
        return ProviderResult('ok', '2', token_usage=dict(TOKENS))
    ledger.operations['provider'] = provider.execute(WORKER, request_id='provider', method='responses-v1', call=reported)['operation_id']
    forecast = costs.begin_operation('forecast-krw', WORKER, request_id='forecast', method='planning-v1')['operation_id']
    ledger.operations['forecast'] = forecast
    costs.record_forecast(forecast, WORKER, measurement_id='forecast-krw-1', amount='12000', currency='KRW', measured_at=MEASURED,
                          provenance='simulated-plan-v1', assumptions='monthly estimate')
    refused = SyntheticOperationAdapter(costs, 'plain-usd', max_units='1').execute(WORKER, request_id='refused', method='fixture-read-v1',
                                                                                  call=fake('1'), task_id=task_id, attempt_id=attempt_id)
    ledger.operations['refused'] = refused['operation_id']
    return ledger
