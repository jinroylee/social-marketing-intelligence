"""S14 review round 1 corrections of the owners: C1, C4, class D (C7, C8, C10) and class P (C9, C11).

Every proposal, journey, approval, task, campaign and shortlist comes from the public owners through the
A1 commands, the agent tools or the owner methods; SQL appears only in tamper rows. A refusal writes
no row (``snapshot`` digests every table before and after).
"""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from decisions_support import Api, snapshot, sql
from smi_ingestion.evidence import EvidenceError
from test_agent_tools import context, error, plain_answer, propose, tools
from test_research_commands import a1_app, approve, enrich, reason, rid, saved_journey, submit, tasks_count
from test_research_reads import UNREADABLE, _claim_without_proposal, _nested, supplied, tamper
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive

INPUT_CHANGED = (409, ('conflict', 'proposal_input_changed'))


# C1: one tool request identity binds one campaign, also for two concurrent calls (S14-G5, AC11).

def test_e69_concurrent_recommend_same_request_two_campaigns_creates_one_revision(stack, tmp_path, monkeypatch):
    from decisions_support import build_f12, make_app, start
    from smi_review.tools import campaign_reads
    from test_agent_tools import _recommend
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = Api(app)
    campaigns = [start(client, fixture.brief()), start(client, fixture.brief())]
    original, barrier, lock, calls = campaign_reads.request_records, threading.Barrier(2), threading.Lock(), []

    def synchronized(*args, **kwargs):
        # Both preflight reads see no record; the two calls then race to the owner write.
        result = original(*args, **kwargs)
        with lock:
            calls.append(1)
            first = len(calls) <= 2
        if first:
            barrier.wait(timeout=30)
        return result
    monkeypatch.setattr(campaign_reads, 'request_records', synchronized)
    request = rid()
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda campaign: _recommend(tools(app), app, campaign, request), campaigns))
    identity = 'tool:campaign.recommend:' + request
    rows = sql(fixture.db, 'SELECT campaign_id::text AS campaign_id FROM shortlist_revisions WHERE request_id=%s', (identity,))
    assert len(rows) == 1
    generated = [result for result in results if not result['isError']]
    refused = [index for index, result in enumerate(results) if result['isError']]
    assert len(generated) == 1 and generated[0]['structuredContent']['receipt']['status'] == 'generated'
    assert [error(results[index]) for index in refused] == [('conflict', 'tool_request_conflict')]
    loser = campaigns[refused[0]]['campaign_id']
    assert rows[0]['campaign_id'] != loser
    assert sql(fixture.db, 'SELECT count(*) AS n FROM shortlist_revisions WHERE campaign_id=%s', (loser,))[0]['n'] == 0
    assert sql(fixture.db, 'SELECT count(*) AS n FROM campaign_discovery_requests d JOIN shortlist_revisions s ON s.id=d.shortlist_id '
                           'WHERE s.campaign_id=%s', (loser,))[0]['n'] == 0
    # The owner refuses the held request ID for the other campaign also without the tool preflight.
    with pytest.raises(EvidenceError, match='^shortlist_request_conflict$'):
        app.campaigns.recommend(loser, campaigns[refused[0]]['brief_id'], app.worker, expected_brief_version=1,
                                expected_shortlist_version=0, request_id=identity)


# C4: a changed body under a saved request ID gives the request conflict of the command (AC5, AC11).

def test_ac5_changed_body_under_a_saved_request_id_returns_the_request_conflict(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    db = journey.tasks.db
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    proposal_id, digest, x, y = receipt['proposal_id'], receipt['scope_digest'], rid(), rid()
    status, body = approve(api, proposal_id, digest, x)
    assert status == 200
    approval_id = body['receipt']['approval_id']
    assert submit(api, proposal_id, digest, approval_id, y)[0] == 200
    agent = tools(app)
    plain = propose(agent, app, plain_answer(app)['answer_id'], rid())['structuredContent']['receipt']
    plain_approval = approve(api, plain['proposal_id'], plain['scope_digest'])[1]['receipt']['approval_id']
    arguments = {'request_id': rid(), 'proposal_id': plain['proposal_id'], 'approval_id': plain_approval, 'scope_digest': plain['scope_digest']}
    assert agent.call(context(app), 'enrichment.submit', arguments)['structuredContent']['receipt']['status'] == 'accepted'
    before = snapshot(db)
    status, body = approve(api, proposal_id, 'f' * 64, x)
    assert (status, reason(body)) == (409, ('conflict', 'approval_request_conflict'))
    for scope_digest, approval in (('f' * 64, approval_id), (digest, rid())):
        status, body = submit(api, proposal_id, scope_digest, approval, y)
        assert (status, reason(body)) == (409, ('conflict', 'task_request_conflict')), (scope_digest, approval)
    for key, value in (('approval_id', rid()), ('scope_digest', 'f' * 64)):
        assert error(agent.call(context(app), 'enrichment.submit', {**arguments, key: value})) == ('conflict', 'task_request_conflict'), key
    with pytest.raises(EvidenceError, match='^approval_request_conflict$'):
        journey.tasks.approve_proposal(proposal_id, HUMAN, scope_digest='f' * 64, request_id='a1:approval:' + x)
    with pytest.raises(EvidenceError, match='^task_request_conflict$'):
        journey.tasks.submit_approved(proposal_id, HUMAN, approval_id=rid(), scope_digest=digest, request_id='a1:submission:' + y)
    # The exact retries stay duplicates.
    assert approve(api, proposal_id, digest, x)[1]['receipt']['status'] == 'duplicate'
    assert submit(api, proposal_id, digest, approval_id, y)[1]['receipt']['status'] == 'duplicate'
    assert snapshot(db) == before
