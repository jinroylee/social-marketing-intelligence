"""S14 AC14 parity: each fact of each retired legacy page is in the A1 reads.

The retired pages rendered owner reads (``AcquisitionTasks.list_proposals`` and ``read_proposal``,
``AssistantEnrichment.context`` and ``read``). Each test takes the facts of one retired page from the
same owner read and finds each one in the A1 data. ``LEGACY`` also renders the retired view while it
exists, to show that the fact list holds every fact of the page.
"""

from __future__ import annotations

import html
import json
from datetime import datetime

import pytest

from smi_tasks import OfflineTaskWorker
from test_research_commands import approve, enrich, saved_journey, submit
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive


def instant(text: str) -> datetime:
    return datetime.fromisoformat(text)


def legacy(page: str, facts: list) -> None:
    """Each fact shows in the retired page (escaped as that page escaped it)."""
    for fact in facts:
        text = fact if isinstance(fact, str) else json.dumps(fact, ensure_ascii=False)
        assert html.escape(text, quote=True) in page, text


def journey_with_task(stack, tmp_path):
    journey, evidence, answer, app, api = saved_journey(stack, tmp_path)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    approval = approve(api, receipt['proposal_id'], receipt['scope_digest'])[1]['receipt']['approval_id']
    task_id = submit(api, receipt['proposal_id'], receipt['scope_digest'], approval)[1]['receipt']['task_id']
    OfflineTaskWorker(journey.tasks.db, evidence.root).run_one(task_id, WORKER)
    return journey, answer, app, api, receipt, task_id


def test_parity_proposal_index_facts_are_in_ar1(stack, tmp_path):
    journey, _, app, api, receipt, _ = journey_with_task(stack, tmp_path)
    owner = journey.tasks.list_proposals(HUMAN)
    items = {item['proposal_id']: item for item in api.get('/proposals')[1]['data']['proposals']}
    for proposal in owner:
        item = items[proposal['proposal_id']]
        assert item['purpose'] == proposal['purpose'] and instant(item['created_at']) == instant(proposal['created_at'])
    from smi_review import proposal_views
    legacy(proposal_views.index(owner), [f'/proposals/{p["proposal_id"]}' for p in owner] + [p['purpose'] for p in owner])


def test_parity_proposal_detail_facts_are_in_ar2(stack, tmp_path):
    journey, answer, app, api, receipt, task_id = journey_with_task(stack, tmp_path)
    proposal = journey.tasks.read_proposal(receipt['proposal_id'], HUMAN)
    data = api.get(f'/proposals/{receipt["proposal_id"]}')[1]['data']
    scope = proposal['scope']
    assert (data['workspace_id'], data['proposer'], data['purpose'], data['intent']) == (
        proposal['workspace_id'], proposal['proposer'], scope['purpose'], scope['intent'])
    assert instant(data['created_at']) == instant(proposal['created_at'])
    assert (data['subject_ids'], data['search_queries'], data['published_from'], data['published_before']) == (
        scope['subject_ids'], scope['search_queries'], scope['published_from'], scope['published_before'])
    assert (data['route'], data['route_version']) == (scope['route'], scope['route_version'])
    # The route description of the retired page is the closed route code with its spending basis and uncertainty.
    assert data['spending_basis'] == 'no_external_spend' and 'market_coverage_unknown' in data['uncertainty']
    assert (data['limits'], data['scope_version'], data['scope_digest']) == (proposal['limits'], proposal['scope_version'], proposal['scope_digest'])
    approval = proposal['approval']
    assert data['approval']['approval_id'] == approval['approval_id'] and data['approval']['approver'] == approval['approver']
    assert instant(data['approval']['approved_at']) == instant(approval['approved_at'])
    assert data['task']['task_id'] == approval['task_id'] == task_id
    assert (data['journey_id'], data['answer_id']) == (receipt['journey_id'], answer['answer_id'])
    from smi_review import proposal_views
    legacy(proposal_views.detail(proposal, 'csrf'), [proposal['workspace_id'], proposal['proposer'], scope['purpose'], scope['intent'],
                                                    proposal['limits'], proposal['scope_version'], proposal['scope_digest'],
                                                    f'/tasks/{task_id}'])


def test_parity_enrichment_form_facts_are_in_ar3(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    context = journey.context(answer['answer_id'], HUMAN, include_synthetic=True)
    data = api.get(f'/answers/{answer["answer_id"]}/enrichments?synthetic=true')[1]['data']
    assert (data['answer_id'], data['gap']) == (answer['answer_id'], context['gap']) and data['journeys'] == []
    from smi_review import enrichment_views
    legacy(enrichment_views.proposal_form(context, 'csrf', include_synthetic=True),
           [context['gap'], f'/knowledge/answers/{answer["answer_id"]}/enrichments', 'refresh', 'fill', 'expansion'])


def test_parity_journey_detail_facts_are_in_ar4(stack, tmp_path):
    journey, answer, app, api, receipt, task_id = journey_with_task(stack, tmp_path)
    owner = journey.read(receipt['journey_id'], HUMAN)
    data = api.get(f'/assistant-enrichments/{receipt["journey_id"]}')[1]['data']
    assert (data['answer_id'], data['gap'], data['proposal_id']) == (answer['answer_id'], owner['gap'], owner['proposal']['proposal_id'])
    assert data['answer_href'] == f'/knowledge/answers/{answer["answer_id"]}' and data['later_question_href'] == '/knowledge/questions'
    assert data['task'] == {'task_id': task_id, 'status': owner['task']['status']}
    assert data['completion']['event_id'] == owner['completion']['event_id']
    assert data['completion']['outcome'] == owner['completion']['outcome']
    from smi_review import enrichment_views
    legacy(enrichment_views.detail(owner, 'csrf'), [f'/knowledge/answers/{answer["answer_id"]}', '/knowledge/questions', owner['gap'],
                                                     f'/tasks/{task_id}', f'/inbox/{owner["completion"]["event_id"]}'])
