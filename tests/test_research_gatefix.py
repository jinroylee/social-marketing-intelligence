"""S14 gate fix: an exact replay or a request conflict wins over a check of current state (AC5, E65), and S14-D1/S14-D2.

Class of item 1: each command first checks the workspace and the actor (requester, approver), then the saved request
of its request ID (an exact replay is ``duplicate``, a changed body is the owner conflict), and only then the current
state (synthetic visibility of the answer, gap, route, the stored scope that must read whole).
"""

from __future__ import annotations

import dataclasses

import pytest

from decisions_support import Api, snapshot, sql
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from test_assistant_enrichment import scope
from test_research_commands import a1_app, approve, enrich, reason, rid, saved_journey, submit, tasks_count
from test_research_reads import supplied, tamper
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive

OTHER = 'other-human'


def error(body: dict) -> tuple:
    return body['error']['code'], body['error']['reason'], body['error']['retry_kind']


def test_e65_changed_synthetic_choice_of_a_saved_request_conflicts_before_the_visibility_check(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    answer_id, request = answer['answer_id'], rid()
    first = enrich(api, answer_id, request, synthetic=True)[1]['receipt']
    assert first['status'] == 'saved'
    before = snapshot(journey.tasks.db)
    for synthetic in (False, None):
        status, body = enrich(api, answer_id, request, synthetic=synthetic)
        assert (status, error(body)) == (409, ('conflict', 'assistant_enrichment_request_conflict', 'new-human-request')), synthetic
    # The owner gives the same conflict; it reveals the saved request only to the requester of the answer.
    with pytest.raises(EvidenceError, match='^assistant_enrichment_request_conflict$'):
        journey.propose(answer_id, HUMAN, request_id='a1:enrichment:' + request, include_synthetic=False, **scope())
    other = ActorContext(HUMAN.workspace_id, OTHER, 'human')
    for synthetic in (False, True):
        with pytest.raises(EvidenceError, match='^answer_requester_required$'):
            journey.propose(answer_id, other, request_id='a1:enrichment:' + request, include_synthetic=synthetic, **scope())
    status, body = enrich(Api(a1_app(journey, actor_id=OTHER)), answer_id, request, synthetic=False)
    assert (status, reason(body)) == (503, ('configuration_required', 'answer_requester_required'))
    status, body = enrich(Api(a1_app(journey, workspace_id='foreign')), answer_id, request, synthetic=False)
    assert status in (403, 404) and reason(body)[1] != 'assistant_enrichment_request_conflict'
    assert snapshot(journey.tasks.db) == before
    # The exact replay stays a duplicate; a new request ID keeps the visibility refusal.
    status, body = enrich(api, answer_id, request, synthetic=True)
    assert status == 200 and body['receipt'] == {**first, 'status': 'duplicate'}
    status, body = enrich(api, answer_id, rid(), synthetic=False)
    assert (status, reason(body)) == (400, ('invalid_request', 'synthetic_evidence_excluded'))
    assert snapshot(journey.tasks.db) == before


DAMAGE = [
    # (row, SQL change of enrichment_proposals, parameters)
    ('E15', "limits = limits - 'max_bytes'", ()),
    ('E28', "limits = jsonb_set(limits, '{max_records}', (%s)::jsonb)", ('9' * 5000,)),
    ('E28', "scope = scope || jsonb_build_object('subject_ids', '{}'::jsonb)", ()),
]


@pytest.mark.parametrize(('row', 'statement', 'parameters'), DAMAGE, ids=[f'{row}-{n}' for n, (row, _, _) in enumerate(DAMAGE)])
@pytest.mark.parametrize('kind', ['journey', 'supplied'])
def test_ac5_exact_ac2_and_ac3_replays_win_over_a_damaged_stored_scope(stack, tmp_path, kind, row, statement, parameters):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    db = journey.tasks.db

    def proposal(label: str) -> tuple[str, str]:
        if kind == 'journey':
            receipt = enrich(api, answer['answer_id'], search_query=label)[1]['receipt']
            return receipt['proposal_id'], receipt['scope_digest']
        proposal_id = supplied(journey.tasks, label, search_queries=(label,))
        return proposal_id, api.get(f'/proposals/{proposal_id}')[1]['data']['scope_digest']

    submitted, digest = proposal('submitted')
    approval_request, submission_request = rid(), rid()
    approval = approve(api, submitted, digest, approval_request)[1]['receipt']
    task = submit(api, submitted, digest, approval['approval_id'], submission_request)[1]['receipt']
    approved, approved_digest = proposal('approved')
    approved_approval = approve(api, approved, approved_digest)[1]['receipt']
    fresh, fresh_digest = proposal('fresh')
    for proposal_id in (submitted, approved, fresh):
        tamper(db, proposal_id, statement, parameters)
    before = snapshot(db)
    review = api.get(f'/proposals/{submitted}')
    assert review[0] == 200 and review[1]['data']['allowed_actions'] == [], review
    # Exact replays: the original receipts with status duplicate.
    status, body = approve(api, submitted, digest, approval_request)
    assert (status, body.get('receipt')) == (200, {**approval, 'status': 'duplicate'}), body
    status, body = submit(api, submitted, digest, approval['approval_id'], submission_request)
    assert (status, body.get('receipt')) == (200, {**task, 'status': 'duplicate'}), body
    # A changed body under a saved request ID, or a second request for a saved approval: the owner conflict.
    status, body = submit(api, submitted, digest, approval['approval_id'], approval_request)
    assert (status, reason(body)) == (409, ('conflict', 'task_request_conflict'))
    status, body = submit(api, submitted, digest, approval['approval_id'], rid())
    assert (status, reason(body)) == (409, ('conflict', 'task_request_conflict'))
    status, body = approve(api, submitted, digest, rid())
    assert (status, reason(body)) == (409, ('conflict', 'approval_request_conflict'))
    # New work on a damaged scope: proposal_input_changed and no row (E15).
    status, body = submit(api, approved, approved_digest, approved_approval['approval_id'], rid())
    assert (status, reason(body)) == (409, ('conflict', 'proposal_input_changed'))
    status, body = approve(api, fresh, fresh_digest, rid())
    assert (status, reason(body)) == (409, ('conflict', 'proposal_input_changed'))
    assert snapshot(db) == before and tasks_count(db) == 1, row


def test_ac5_exact_ac2_replay_wins_over_a_damaged_stored_approval(stack, tmp_path):
    """E30 class: the approval time and approver kind no longer read; the exact AC2 replay is still a duplicate."""
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    request = rid()
    approval = approve(api, receipt['proposal_id'], receipt['scope_digest'], request)[1]['receipt']
    sql(journey.tasks.db, 'ALTER TABLE enrichment_approvals DROP CONSTRAINT enrichment_approvals_approver_kind_check')
    sql(journey.tasks.db, "UPDATE enrichment_approvals SET approved_at='infinity', approver_kind='{}' WHERE id=%s", (approval['approval_id'],))
    before = snapshot(journey.tasks.db)
    status, body = approve(api, receipt['proposal_id'], receipt['scope_digest'], request)
    assert (status, body.get('receipt')) == (200, {**approval, 'status': 'duplicate'}), body
    status, body = submit(api, receipt['proposal_id'], receipt['scope_digest'], approval['approval_id'], rid())
    assert (status, reason(body)) == (409, ('conflict', 'proposal_input_changed'))
    assert snapshot(journey.tasks.db) == before and tasks_count(journey.tasks.db) == 0


def test_s14_d1_allowed_actions_list_approve_and_submit_only_for_the_requester(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    authority = dataclasses.replace(journey.tasks.authority, proposal_approvers=journey.tasks.authority.proposal_approvers | {OTHER})
    other_app = a1_app(journey, actor_id=OTHER)
    app.tasks.authority = other_app.tasks.authority = authority
    other = Api(other_app)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    proposal_id = receipt['proposal_id']
    assert api.get(f'/proposals/{proposal_id}')[1]['data']['allowed_actions'] == ['approve']
    status, body = other.get(f'/proposals/{proposal_id}')
    assert status == 200 and body['data']['allowed_actions'] == [] == body['allowed_actions']
    approval = approve(api, proposal_id, receipt['scope_digest'])[1]['receipt']
    assert api.get(f'/proposals/{proposal_id}')[1]['data']['allowed_actions'] == ['submit']
    assert other.get(f'/proposals/{proposal_id}')[1]['data']['allowed_actions'] == []
    status, body = submit(other, proposal_id, receipt['scope_digest'], approval['approval_id'])
    assert (status, reason(body)) == (503, ('configuration_required', 'answer_requester_required'))
    # A supplied proposal has no requester: each configured approver may approve it.
    supplied_id = supplied(journey.tasks, 'supplied-d1')
    assert other.get(f'/proposals/{supplied_id}')[1]['data']['allowed_actions'] == ['approve']
    assert api.get(f'/proposals/{supplied_id}')[1]['data']['allowed_actions'] == ['approve']


def test_s14_d2_evidence_frontier_holds_knowledge_only_with_an_interpretation(stack, tmp_path):
    from smi_ingestion.support import IngestedEvidence
    from smi_ingestion.evidence_sets import SnapshotImporter
    from smi_knowledge import KnowledgePublications, KnowledgeStore, QueryScope
    from smi_tasks.assistant import AssistantEnrichment
    from test_assistant import configured
    from test_evidence_sets import DATASET, MANIFEST, POLICY
    from test_keyword_discovery import discovery_setup
    from test_knowledge import CATALOG, CATALOG_ID
    from test_tasks import WORKER
    tasks, evidence, _ = discovery_setup(stack, tmp_path)
    db = tasks.db
    knowledge = KnowledgeStore(db)
    knowledge.migrate()
    imported = SnapshotImporter(evidence).import_snapshot(MANIFEST, HUMAN, POLICY)
    knowledge.register_catalog(CATALOG, HUMAN)
    prepared = knowledge.prepare(DATASET, CATALOG_ID, WORKER)
    claim = knowledge.read(prepared['run_id'], HUMAN)['interpretations'][0]
    support = tuple(r for r in IngestedEvidence(db).select_run(imported['run_id'], HUMAN) if r.observation_id == claim['observation_id'])
    KnowledgePublications(db).publish(support, WORKER, request_id='interpreted', interpretation_ids=(claim['id'],))
    assistant, _, model = configured(db)
    journey = AssistantEnrichment(assistant, tasks)
    journey.migrate()
    model.output = {'support_ids': [claim['id']], 'limitation': 'bounded_support'}
    answer = assistant.ask('What caption reference was observed?', HUMAN, request_id='interpretation',
                           scope=QueryScope(text=claim['span']['text'], subject_ids=(claim['subject_id'],), limit=20, max_age_seconds=1))
    assert answer['findings'][0]['kind'] == 'interpretation' and journey.context(answer['answer_id'], HUMAN)['gap'] == 'stale_published_information'
    api = Api(a1_app(journey))
    receipt = enrich(api, answer['answer_id'], synthetic=False)[1]['receipt']
    status, body = api.get(f'/proposals/{receipt["proposal_id"]}/evidence')
    assert status == 200 and body['content_state'] == 'governed', body
    assert set(body['frontier']) == {'ingestion', 'knowledge'}
    assert [f['kind'] for f in body['data']['findings']] == ['interpretation']
