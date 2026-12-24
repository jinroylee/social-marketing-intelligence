"""Write the legacy cost page fixtures of S26 AC20 from real owner rows (run before the removal of ``cost_views.py``).

Run it with the test database wrapper:
``uv run --locked pytest -q tests/fixtures/s26/make_legacy.py``. pytest collects this file only when the command names it.

It renders ``/costs``, ``/costs/{id}`` and ``/tasks/{id}/costs`` through the real ``ReviewApp`` of the base, which calls
``cost_views.index``, ``cost_views.detail`` and ``cost_views.task_operations``. The rows come from the real producers only.
It writes ``legacy-<page>-<state>.html``, ``legacy-statuses.json`` (the base status of each address variant of AC1) and
``MANIFEST.sha256``. After the removal of ``cost_views.py`` the script cannot render the pages again; the committed files
are the record.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from contextlib import suppress
from pathlib import Path

from smi_costs import ProviderOperationAdapter, ProviderResult, SyntheticOperationAdapter, SyntheticResult, UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_review.app import ReviewApp
from smi_tasks import OfflineTaskWorker

from s26_ledger import END, MEASURED, RECONCILED, RECOVERED, SCOPES, START, TOKENS
from test_tasks import HUMAN, WORKER, setup_task, submit

HERE = Path(__file__).parent


def fake(units):
    return lambda bound: SyntheticResult('ok', units)


def test_make_legacy_fixtures(stack, tmp_path):
    tasks, campaign, evidence, _ = setup_task(stack, tmp_path)
    task = OfflineTaskWorker(tasks.db, evidence.root).run_one(submit(tasks, campaign)['task_id'], WORKER)
    task_id, attempt_id = task['task_id'], task['attempts'][0]['attempt_id']
    costs = UsageAccounting(tasks.db, task_attribution=tasks.resolve_cost_attribution)
    costs.migrate()
    for scope in SCOPES.values():
        costs.configure_scope(scope, HUMAN)
    costs.configure_ceiling('fixture-oct', HUMAN, amount='1', currency='USD', period_start=START, period_end=END)
    costs.configure_ceiling('provider-usd', HUMAN, amount='5', currency='USD', period_start=START, period_end=END)
    app = ReviewApp(tasks.db)
    pages: dict[str, tuple[int, bytes]] = {}

    def page(name: str, path: str) -> None:
        response = app.handle('GET', path)
        pages[name] = (response.status, response.body)

    page('index-empty', '/costs')
    synthetic = SyntheticOperationAdapter(costs, 'fixture-oct', max_units='1')
    settled = synthetic.execute(WORKER, request_id='settled', method='fixture-read-v1', call=fake('1'))['operation_id']
    provider = ProviderOperationAdapter(costs, 'provider-usd', max_units='5').execute(
        WORKER, request_id='provider', method='responses-v1', call=lambda bound: ProviderResult('ok', '2', token_usage=dict(TOKENS)))['operation_id']
    page('index-two', '/costs')
    page('detail-synthetic', f'/costs/{settled}')
    page('detail-provider', f'/costs/{provider}')
    forecast = costs.begin_operation('forecast-krw', WORKER, request_id='forecast', method='planning-v1')['operation_id']
    costs.record_forecast(forecast, WORKER, measurement_id='forecast-krw-1', amount='12000', currency='KRW', measured_at=MEASURED,
                          provenance='simulated-plan-v1', assumptions='monthly estimate')
    page('detail-forecast', f'/costs/{forecast}')
    with suppress(EvidenceError):
        synthetic.execute(WORKER, request_id='violated', method='fixture-read-v1', call=fake('3'))
    violated = costs.list(HUMAN)[0]['operation_id']
    page('detail-meter-failure', f'/costs/{violated}')
    failure = f'admission-meter:{violated}'
    costs.reconcile_usage(violated, HUMAN, reconciliation_id='final-violated', measurement_id='bill-violated', units='1',
                          rate_version='synthetic-v1', measured_at=MEASURED, provenance='simulated-final-meter-v1',
                          reconciled_at=RECONCILED, evidence_id='simulated-final-report-1', outcome='succeeded',
                          settle_admission=True, uncertainty_ids=(failure,))
    costs.recover_meter(violated, HUMAN, recovery_id='recovery-violated', failure_ids=(failure,), recovered_at=RECOVERED,
                        provenance='simulated-health-check-v1', evidence_id='simulated-health-report-1')
    page('detail-reconciled', f'/costs/{violated}')
    attributed = synthetic.execute(WORKER, request_id='attributed', method='fixture-read-v1', call=fake('1'),
                                   task_id=task_id, attempt_id=attempt_id)['operation_id']
    SyntheticOperationAdapter(costs, 'plain-usd', max_units='1').execute(WORKER, request_id='refused', method='fixture-read-v1',
                                                                        call=fake('1'), task_id=task_id, attempt_id=attempt_id)
    page('detail-task', f'/costs/{attributed}')
    page('task-two', f'/tasks/{task_id}/costs')
    queued = submit(tasks, campaign, request_id='task-without-operations')['task_id']
    page('task-none', f'/tasks/{queued}/costs')
    page('task-unknown', f'/tasks/{uuid.uuid4()}/costs')
    for number in range(99):
        costs.begin_operation('forecast-krw', WORKER, request_id=f'more-{number}', method='planning-v1', task_id=task_id, attempt_id=attempt_id)
    page('task-truncated', f'/tasks/{task_id}/costs')
    variants = {'/costs/': '/costs/', '/costs/{id}/': f'/costs/{settled}/', '/tasks/{id}/costs/': f'/tasks/{task_id}/costs/',
                '/costs?x=1': '/costs?x=1', '/costs/{id}?x=1': f'/costs/{settled}?x=1', '/tasks/{id}/costs?x=1': f'/tasks/{task_id}/costs?x=1',
                'HEAD /costs': '/costs', 'HEAD /costs/{id}': f'/costs/{settled}', 'HEAD /tasks/{id}/costs': f'/tasks/{task_id}/costs'}
    statuses = {label: app.handle('HEAD' if label.startswith('HEAD') else 'GET', path).status for label, path in variants.items()}
    assert {name: status for name, (status, _) in pages.items() if status != 200} == {'task-unknown': 404}
    assert b'Cost operation history truncated' in pages['task-truncated'][1]
    written = {f'legacy-{name}.html': body for name, (_, body) in pages.items()}
    written['legacy-statuses.json'] = (json.dumps(statuses, indent=1, sort_keys=True) + '\n').encode()
    for name, body in written.items():
        (HERE / name).write_bytes(body)
    manifest = ''.join(f'{hashlib.sha256(body).hexdigest()}  {name}\n' for name, body in sorted(written.items()))
    (HERE / 'MANIFEST.sha256').write_text(manifest, encoding='utf-8')
