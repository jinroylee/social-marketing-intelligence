"""S13 AC12 retirement and the T1 shell routes (E51, E52, E61, E66) and the task cost page parity.

All checks go through the loopback HTTP server of ``ReviewApp`` with the real F13 producers.
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path

import pytest

from a1_support import approve_and_submit, loopback
from task_events_support import HUMAN, WORKER, campaign_task, review_app, run, table_rows
from task_page_support import task_page
from test_review import form, request, running

ROOT = Path(__file__).parents[1]
# The legacy task pages had these headings and phrases; the T1 shell has none of them.
LEGACY_MARKUP = ('legacy-content', '<h1>Acquisition tasks</h1>', 'Offline acquisition task', 'Task pipeline lineage',
                 'Pipeline lineage</a>', 'Submission accepts bounded work')


def shell(page):
    """True when ``page`` is the client shell with the T1 and inspector mounts and no legacy task markup."""
    return ('<section data-tasks' in page and 'data-evidence-inspector' in page and 'data-workspace-index' not in page
            and not any(text in page for text in LEGACY_MARKUP))


@pytest.mark.parametrize('suffix', ['/lineage', '/lineage?include_synthetic=yes', '/lineage?synthetic=true'])
def test_e51_the_retired_lineage_page_is_record_not_found_and_writes_nothing(stack, tmp_path, suffix):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    before = table_rows(tasks)
    with running(review_app(tasks)) as url:
        status, _, page = request(url, path=f'/tasks/{task_id}{suffix}')
        assert status == 404
        # The page of `record_not_found` (views.error_message).
        assert 'This record or reference was not found.' in page
        assert 'Queue acceptance' not in page and task_id not in page
    assert table_rows(tasks) == before


def test_e52_e66_the_task_routes_serve_the_client_shell(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    before = table_rows(tasks)
    with running(review_app(tasks)) as url:
        for path in ('/tasks', f'/tasks/{task_id}', '/tasks/not-a-uuid', f'/tasks/{uuid.uuid4()}', f'/tasks/{task_id}?lineage={task_id}'):
            status, headers, page = request(url, path=path)
            assert status == 200, path
            assert headers['Content-Type'].startswith('text/html')
            assert shell(page), path
            # The shell is static: no task value is in the HTML.
            assert task_id not in page
    assert table_rows(tasks) == before


def test_e61_task_addresses_are_unchanged_and_the_shell_answers_them(stack, tmp_path):
    from smi_review import ReviewApp
    from smi_tasks import CompletionInbox, EnrichmentProposal

    registry = json.loads((ROOT / 'src/smi_review/static/client/navigation.json').read_text())
    [pipeline] = [item for item in registry['destinations'] if item['id'] == 'pipeline']
    assert (pipeline['href'], pipeline['prefixes']) == ('/tasks', ['/tasks'])
    tasks, campaign, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    [event] = CompletionInbox(tasks.db).list(HUMAN)
    assert CompletionInbox(tasks.db).read_task(task_id, HUMAN)['task_href'] == f'/tasks/{task_id}'
    assert event['task_id'] == task_id
    saved = tasks.save_proposal(EnrichmentProposal('Fill gaps', 'fill', ('account:two',)), WORKER, request_id='proposal')
    with running(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route)) as url:
        form_path = f"/campaigns/{campaign['campaign_id']}/tasks/new"
        csrf = re.search(r'name="csrf" value="([^"]+)"', request(url, path=form_path)[2])[1]
        status, headers, _ = request(url, 'POST', f"/campaigns/{campaign['campaign_id']}/tasks",
                                     {'csrf': csrf, 'request_id': 'shell-task', 'brief_id': campaign['brief_id'], 'purpose': 'Shell'})
        assert status == 303 and re.fullmatch(r'/tasks/[0-9a-f-]{36}', headers['Location'])
        status, _, page = request(url, path=headers['Location'])
        assert status == 200 and shell(page)
        approve = f"/proposals/{saved['proposal_id']}/approve"
        fields = approve_and_submit(loopback(url), saved['proposal_id'])
        status, _, _ = request(url, 'POST', approve, {'csrf': csrf, 'reviewed': ['yes']})
        assert status == 404 and pytest.raises(StopIteration, form, request(url, path=approve.removesuffix('/approve'))[2], approve) and loopback(url).get(approve.removesuffix('/approve'))[1]['data']['task'] == {'task_id': fields['task_id'], 'status': 'queued'} and (headers := {'Location': '/tasks/' + fields['task_id']})
        status, _, page = request(url, path=headers['Location'])
        assert status == 200 and shell(page)
        # T1 over the real TR2 at the redirected address shows the new task.
        status, _, markup = task_page(url, headers['Location'])
        assert status == 200 and 'data-task-state="queued"' in markup


def test_ac12_the_task_cost_page_shows_the_cost_control_and_each_operation_detail(stack, tmp_path):
    """The facts of the retired ``cost_views.task_summary`` (old task page) and ``cost_views.detail`` (old lineage page), now SR4."""
    from smi_costs import UsageAccounting
    from s26_support import api_get, render
    from test_costs import accounting, START, END

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    costs = accounting(tasks)
    costs.configure_route('fixture-json', 'fixture-oct', HUMAN, max_units=1)
    costs.configure_ceiling('fixture-oct', HUMAN, amount='20', currency='USD', period_start=START, period_end=END)
    run(tasks, evidence, task_id)
    [operation] = UsageAccounting(tasks.db).list(HUMAN, task_id=task_id)
    with running(review_app(tasks)) as url:
        status, body = api_get(url, f'/spending/tasks/{task_id}')
        page = request(url, path=f'/tasks/{task_id}/costs')[2]
    assert status == 200
    oid = operation['operation_id']
    (summary,) = body['data']['operations']
    assert (summary['operation_id'], summary['known_charge_bound'], summary['currency']) == (oid, '0.125', 'USD')
    assert (summary['bound_status'], summary['billing_state']) == (operation['limits']['bound_status'], operation['limits']['billing_state'])
    assert (summary['provider'], summary['service']) == (operation['scope']['provider'], operation['scope']['service'])
    assert len(body['data']['allowances']) == 1
    shown = render('task', task_id, {f'/spending/tasks/{task_id}': body})
    assert {'billingLag', 'noZeroOvershoot', 'taskNote'} <= set(shown['notes']) and [f'/costs/{oid}', operation['scope']['service']] in shown['links']
    assert shown['rows'].count(['known_charge_bound', '0.125 USD']) == len(body['data']['operations']) == 1
    assert 'test-account' not in page + json.dumps(body) and str(tmp_path) not in page + json.dumps(body)


def test_ac12_the_task_cost_page_of_a_task_without_operations_states_unknown_cost(stack, tmp_path):
    from s26_support import api_get
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    with running(review_app(tasks)) as url:
        status, body = api_get(url, f'/spending/tasks/{task_id}')
        assert status == 200
        assert (body['data']['operations'], body['data']['coverage']) == ([], 'unknown')
        assert body['data']['allowances'] == []
        status, refused = api_get(url, f'/spending/tasks/{uuid.uuid4()}')
        assert (status, refused['error']['reason']) == (404, 'cost_task_attribution_not_found')
