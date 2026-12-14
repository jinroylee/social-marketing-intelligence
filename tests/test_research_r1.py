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
