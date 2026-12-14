"""S14 second gate fix: AC2 and AC3 read the stored proposal through the AR2 projection first (AC5).

Order of every approval and submission command: the proposal of the workspace (404 ``enrichment_proposal_not_found``),
then the saved rows of the request (exact replay ``duplicate``, changed body the owner conflict), then the stored
scope, limits and approval (409 ``proposal_input_changed``), and only then the checks of the new request against
the saved approval and the current configuration. A refusal writes no row.
"""

from __future__ import annotations

import uuid

import pytest

from decisions_support import snapshot
from smi_ingestion.evidence import EvidenceError
from smi_tasks import AcquisitionTasks
from test_agent_tools import context, error, plain_answer, propose, tools
from test_research_commands import approve, enrich, reason, rid, saved_journey, submit, tasks_count
from test_research_reads import supplied, tamper
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive

NOT_FOUND = (404, ('not_found', 'enrichment_proposal_not_found'))
INPUT_CHANGED = (409, ('conflict', 'proposal_input_changed'))


def foreign_proposal(journey) -> str:
    """A saved proposal of another workspace in the same database."""
    from smi_ingestion.evidence_sets import ActorContext
    from test_keyword_discovery import proposal
    other = AcquisitionTasks(journey.tasks.db, 'foreign', route=journey.tasks.route, authority=journey.tasks.authority)
    worker = ActorContext('foreign', WORKER.actor_id, WORKER.kind)
    return other.save_proposal(proposal(), worker, request_id='foreign-proposal')['proposal_id']


def test_ac3_unknown_or_foreign_proposal_is_not_found_before_the_approval_lookup(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    db = journey.tasks.db
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    approval = approve(api, receipt['proposal_id'], receipt['scope_digest'])[1]['receipt']['approval_id']
    foreign = foreign_proposal(journey)
    agent = tools(app)
    before = snapshot(db)
    for proposal_id in (str(uuid.uuid4()), foreign):
        for approval_id in (approval, str(uuid.uuid4())):
            status, body = submit(api, proposal_id, receipt['scope_digest'], approval_id, rid())
            assert (status, reason(body)) == NOT_FOUND, (proposal_id, approval_id)
            with pytest.raises(EvidenceError, match='^enrichment_proposal_not_found$'):
                journey.tasks.submit_approved(proposal_id, HUMAN, approval_id=approval_id, scope_digest=receipt['scope_digest'], request_id=rid())
            result = agent.call(context(app), 'enrichment.submit', {'request_id': rid(), 'proposal_id': proposal_id,
                                                                     'approval_id': approval_id, 'scope_digest': receipt['scope_digest']})
            assert error(result) == ('not_found', 'enrichment_proposal_not_found')
        status, body = approve(api, proposal_id, receipt['scope_digest'], rid())
        assert (status, reason(body)) == NOT_FOUND
    assert snapshot(db) == before and tasks_count(db) == 0


@pytest.mark.parametrize('kind', ['journey', 'supplied', 'tool'])
def test_e15_ac3_without_a_saved_approval_reads_the_stored_limits_first(stack, tmp_path, kind):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    db = journey.tasks.db
    if kind == 'supplied':
        proposal_id = supplied(journey.tasks, 'e15-unapproved', search_queries=('e15',))
        digest = api.get(f'/proposals/{proposal_id}')[1]['data']['scope_digest']
    elif kind == 'tool':
        receipt = propose(tools(app), app, plain_answer(app)['answer_id'], request_id=rid())['structuredContent']['receipt']
        proposal_id, digest = receipt['proposal_id'], receipt['scope_digest']
    else:
        receipt = enrich(api, answer['answer_id'], search_query='e15')[1]['receipt']
        proposal_id, digest = receipt['proposal_id'], receipt['scope_digest']
    other = supplied(journey.tasks, 'e15-other', search_queries=('other',))
    other_digest = api.get(f'/proposals/{other}')[1]['data']['scope_digest']
    other_approval = approve(api, other, other_digest)[1]['receipt']['approval_id']
    tamper(db, proposal_id, "limits = limits - 'max_bytes'")
    before = snapshot(db)
    # No saved approval, an approval of another proposal, a changed digest: the stored limits come first.
    for approval_id, scope_digest in ((str(uuid.uuid4()), digest), (other_approval, digest), (other_approval, other_digest)):
        status, body = submit(api, proposal_id, scope_digest, approval_id, rid())
        assert (status, reason(body)) == INPUT_CHANGED, (approval_id, scope_digest)
        with pytest.raises(EvidenceError, match='^proposal_input_changed$'):
            journey.tasks.submit_approved(proposal_id, HUMAN, approval_id=approval_id, scope_digest=scope_digest, request_id=rid())
        if kind != 'journey':  # the tool refuses a journey saved with synthetic evidence before the owner (S14-G4)
            result = tools(app).call(context(app), 'enrichment.submit', {'request_id': rid(), 'proposal_id': proposal_id,
                                                                        'approval_id': approval_id, 'scope_digest': scope_digest})
            assert error(result) == ('conflict', 'proposal_input_changed')
    # AC2 of the same proposal with a changed digest: the stored limits come first too.
    status, body = approve(api, proposal_id, 'f' * 64, rid())
    assert (status, reason(body)) == INPUT_CHANGED
    assert snapshot(db) == before and tasks_count(db) == 0
