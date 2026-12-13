"""S14 E17: each task feature keeps its behavior when the A1 routes review, approve and submit the proposal.

One proposal per feature, saved by ``AcquisitionTasks.save_proposal`` and approved and submitted through the
real ``/api/v1`` A1 routes. The worker runs only with simulated external I/O.
"""

from __future__ import annotations

import uuid

import pytest

from decisions_support import Api, snapshot
from test_keyword_discovery import discovery_setup, proposal
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive


def a1(tasks, **options):
    from smi_review import ReviewApp
    app = ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, **options)
    app.enrichment.migrate()
    return app, Api(app)


def review(api, proposal_id):
    status, body = api.get(f'/proposals/{proposal_id}')
    assert status == 200, body
    return body['data']


def approve(api, proposal_id, digest):
    status, body = api.post(f'/proposals/{proposal_id}/approval', {'request_id': str(uuid.uuid4()),
                                                                  'payload': {'scope_digest': digest, 'confirmed': True}})
    assert status == 200, body
    return body['receipt']['approval_id']


def submit(api, proposal_id, digest, approval_id):
    return api.post(f'/proposals/{proposal_id}/submission', {'request_id': str(uuid.uuid4()),
                                                             'payload': {'scope_digest': digest, 'approval_id': approval_id}})


def reviewed_task(tasks, api, scope=None, request_id='feature'):
    proposal_id = tasks.save_proposal(scope or proposal(), WORKER, request_id=request_id)['proposal_id']
    digest = review(api, proposal_id)['scope_digest']
    status, body = submit(api, proposal_id, digest, approve(api, proposal_id, digest))
    assert status == 200 and body['receipt']['status'] == 'accepted', body
    return proposal_id, body['receipt']['task_id']


def test_e17_live_route_with_the_mutation_gate_off_refuses_submission_and_writes_no_task(stack, tmp_path):
    from test_live_discovery import live_setup
    tasks, _ = live_setup(stack, tmp_path)
    proposal_id = tasks.save_proposal(proposal(), WORKER, request_id='live')['proposal_id']
    app, api = a1(tasks, live_discovery_enabled=False)
    data = review(api, proposal_id)
    assert data['route'] == 'brightdata-tiktok-keyword' and data['spending_basis'] == 'metered_unknown_final_charge'
    digest = data['scope_digest']
    approval = tasks.approve_proposal(proposal_id, HUMAN, scope_digest=digest, request_id='live-approval')['approval_id']
    before = snapshot(tasks.db)
    status, body = submit(api, proposal_id, digest, approval)
    assert status == 503 and (body['error']['code'], body['error']['reason']) == ('configuration_required', 'live_discovery_disabled')
    assert snapshot(tasks.db) == before and tasks.list(HUMAN) == []


def test_e17_profile_supplement_is_shown_exactly_and_approval_rules_are_unchanged(stack, tmp_path):
    from test_supplementation import configured, target
    tasks, _, _ = configured(stack, tmp_path)
    supplement = target(profile_url='https://www.tiktok.com/@aster', native_id='123')
    proposal_id = tasks.save_proposal(proposal(intent='fill', profile_supplement=supplement), WORKER, request_id='supplement')['proposal_id']
    app, api = a1(tasks, live_discovery_enabled=True)
    data = review(api, proposal_id)
    saved = tasks.read_proposal(proposal_id, HUMAN)
    assert data['profile_supplement'] == saved['scope']['profile_supplement']
    assert (data['profile_supplement']['profile_url'], data['profile_supplement']['native_id']) == ('https://www.tiktok.com/@aster', '123')
    assert data['supplementation_policy'] == saved['scope']['supplementation_policy']
    assert data['limits'] == saved['limits']
    assert data['approval'] is None and data['allowed_actions'] == ['approve']
    approval = approve(api, proposal_id, data['scope_digest'])
    assert review(api, proposal_id)['approval']['approval_id'] == approval


def test_e17_discovery_history_hit_after_an_a1_submission_completes_with_no_source_call(stack, tmp_path):
    from test_discovery_history import history_setup, run
    tasks, evidence, _ = history_setup(stack, tmp_path)
    _, api = a1(tasks)
    _, first = reviewed_task(tasks, api, request_id='history-first')
    result, calls = run(tasks, evidence, first)
    assert calls == 1 and result['outcome'] == 'usable_update'
    _, api = a1(tasks)
    proposal_id, second = reviewed_task(tasks, api, request_id='history-repeat')
    skipped, calls = run(tasks, evidence, second)
    assert calls == 0 and skipped['outcome'] == 'no_usable_update'
    assert review(api, proposal_id)['task'] == {'task_id': second, 'status': tasks.status(second, HUMAN)['status']}


def test_e17_cost_guard_refusal_keeps_the_task_waiting_and_the_approval_unchanged(stack, tmp_path):
    from smi_tasks import OfflineTaskWorker
    from test_cost_admission import ceiling
    from test_costs import accounting
    tasks, evidence, _ = discovery_setup(stack, tmp_path)
    costs = accounting(tasks)
    costs.configure_route('offline-keyword-json', 'fixture-oct', HUMAN, max_units='1')
    ceiling(costs, '0.001')
    _, api = a1(tasks)
    proposal_id, task_id = reviewed_task(tasks, api, request_id='cost')
    approval = review(api, proposal_id)['approval']
    waiting = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert waiting['outcome'] is None and waiting['progress']['reason'] == 'cost_allowance_exhausted'
    data = review(api, proposal_id)
    assert data['approval'] == approval and data['task'] == {'task_id': task_id, 'status': 'waiting'}
    assert data['allowed_actions'] == []


def test_e17_scope_query_outside_the_scheduled_keywords_is_accepted(stack, tmp_path):
    tasks, _, _ = discovery_setup(stack, tmp_path)
    _, api = a1(tasks)
    proposal_id, task_id = reviewed_task(tasks, api, proposal(search_queries=('a query that no schedule names',)), request_id='unscheduled')
    assert review(api, proposal_id)['search_query'] == 'a query that no schedule names'
    assert tasks.read(task_id, HUMAN)['origin'] == 'assistant'
