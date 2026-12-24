"""S26 AC13: two real worker processes compete for one metered scope whose ceiling admits one reservation (E99, E160).

Each worker process waits on one barrier after its operation insert (``begin_operation``) and before admission. The fake
external service counts calls and holds the admitted call open while the parent reads S1. The test asserts the call
count and the two outcomes, not their order. Expected amounts are literals (E96).
"""

from __future__ import annotations

import multiprocessing
import queue

import pytest

from s26_support import S1
from test_costs import END, START, accounting
from test_tasks import HUMAN, WORKER, setup_task, submit

pytestmark = pytest.mark.process_clock


def _worker(dsn, schema, root, task_id, barrier, release, calls, results):
    """One real worker process; the first operation insert waits on the barrier before admission."""
    from pathlib import Path

    from smi_costs import UsageAccounting
    from smi_ingestion.adapters.local import LocalFileCollector
    from smi_ingestion.db import Database
    from smi_tasks import OfflineTaskWorker

    original = UsageAccounting.begin_operation
    waited = []

    def held(self, *args, **options):
        operation = original(self, *args, **options)
        if not waited:
            waited.append(True)
            barrier.wait(20)
        return operation
    UsageAccounting.begin_operation = held

    class Service:
        def collect(self, *args):
            calls.put('chargeable')
            if not release.wait(30):
                raise RuntimeError('fake_service_timeout')
            return LocalFileCollector('fixture-json').collect(*args)

    results.put(OfflineTaskWorker(Database(dsn, schema), Path(root), collector=Service()).run_one(task_id, WORKER))


def test_e99_e160_one_call_one_refusal_and_s1_shows_the_reservation(stack, tmp_path):
    tasks, campaign, evidence, _ = setup_task(stack, tmp_path)
    costs = accounting(tasks)
    costs.configure_route('fixture-json', 'fixture-oct', HUMAN, max_units='1')
    costs.configure_ceiling('fixture-oct', HUMAN, amount='0.125', currency='USD', period_start=START, period_end=END)
    ids = [submit(tasks, campaign, request_id=f's26-process-{n}')['task_id'] for n in range(2)]
    ctx = multiprocessing.get_context('spawn')
    barrier, release = ctx.Barrier(2), ctx.Event()
    calls, results = ctx.Queue(), ctx.Queue()
    processes = [ctx.Process(target=_worker, args=(tasks.db.dsn, tasks.db.schema, str(evidence.root), task_id, barrier, release, calls,
                                                  results)) for task_id in ids]
    try:
        for process in processes:
            process.start()
        refused = results.get(timeout=60)
        assert refused['progress']['reason'] == 'cost_allowance_exhausted' and refused['outcome'] is None
        assert calls.get(timeout=10) == 'chargeable'
        with pytest.raises(queue.Empty):
            calls.get(timeout=0.5)
        s1 = S1(tasks.db, definitions=())
        scope = next(row for row in s1.get('/spending')[1]['data']['other_scopes'] if row['scope_id'] == 'fixture-oct')['allowance']
        assert (scope['outstanding_amount'], scope['available_amount'], scope['result_statement']['decision']) == (
            '0.125', '0', 'allowance_exhausted')
        operation = next(op for op in costs.list(HUMAN, task_id=refused['task_id']))
        detail = s1.get('/spending/operations/' + operation['operation_id'])[1]['data']
        assert detail['admission']['state'] == 'refused' and detail['admission']['reason'] == 'cost_allowance_exhausted'
        assert detail['task_wait'] == {'task_id': refused['task_id']}
        release.set()
        admitted = results.get(timeout=60)
        assert admitted['outcome'] == 'usable_update' and {admitted['task_id'], refused['task_id']} == set(ids)
    finally:
        release.set()
        for process in processes:
            if process.pid:
                process.join(20)
                if process.is_alive():
                    process.terminate()
                    process.join(5)
    assert [process.exitcode for process in processes] == [0, 0]
    assert costs.allowance('fixture-oct', HUMAN)['actual_amount'] == '0.125'
