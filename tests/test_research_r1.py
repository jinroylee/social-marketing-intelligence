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
from psycopg import sql as psql

from decisions_support import Api, snapshot, sql
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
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
    original, barrier = campaign_reads.request_records, threading.Barrier(2)

    def synchronized(*args, **kwargs):
        # Both preflight reads see no record; the two calls then race to the owner write. Each call reads one time.
        result = original(*args, **kwargs)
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
    # The owner refuses the held request ID for the other campaign also without the tool preflight (tool caller flag).
    with pytest.raises(EvidenceError, match='^shortlist_request_conflict$'):
        app.campaigns.recommend(loser, campaigns[refused[0]]['brief_id'], app.worker, expected_brief_version=1,
                                expected_shortlist_version=0, request_id=identity, unique_in_workspace=True)



# S14-Q8b: the coverage that test_campaign_coverage.py:285 had before the S14-Q7 order. A REAL saved proposal without an
# approval: the assistant's submission with a forged approval ID is refused, and no task exists.
def test_q8b_assistant_submit_of_a_saved_proposal_without_approval_is_refused(stack, tmp_path):
    journey, _, answer, _, api = saved_journey(stack, tmp_path)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    tasks = journey.tasks
    assistant = ActorContext(tasks.workspace_id, 'assistant', 'automation')
    before = snapshot(tasks.db)
    with pytest.raises(EvidenceError, match='^proposal_approval_required$'):
        tasks.submit_approved(receipt['proposal_id'], assistant, approval_id=rid(), scope_digest=receipt['scope_digest'],
                              request_id=rid())
    assert tasks_count(tasks.db) == 0
    assert snapshot(tasks.db) == before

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


# Class D (C7, C8, C10): no S14 read raises for a stored value; an oversized number reads as unreadable, never as digits.

def _journey_body(db, statement, parameters=()):
    sql(db, psql.SQL('UPDATE assistant_enrichment_requests SET proposal_body={}').format(psql.SQL(statement)), parameters)


@pytest.mark.parametrize('sign', ['', '-'])
def test_e29_ar3_reads_a_journey_with_an_oversized_body_number(stack, tmp_path, sign):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    journey_id = enrich(api, answer['answer_id'])[1]['receipt']['journey_id']
    _journey_body(journey.tasks.db, "jsonb_set(proposal_body, '{purpose}', (%s)::jsonb)", (sign + '9' * 5000,))
    status, body = api.get(f'/answers/{answer["answer_id"]}/enrichments?synthetic=true')
    assert status == 200 and [item['journey_id'] for item in body['data']['journeys']] == [journey_id]
    assert api.get(f'/assistant-enrichments/{journey_id}')[0] == 200
    assert journey.context(answer['answer_id'], HUMAN, include_synthetic=True)['journey_count'] == 1


@pytest.mark.parametrize('stored', ['10000-01-01 00:00:00+00', 'infinity', '-infinity'])
def test_e33_ar1_cursor_over_an_unreadable_time(stack, tmp_path, stored):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    ids = [supplied(journey.tasks, f'cursor-{n}', search_queries=(f'cursor {n}',)) for n in range(3)]
    sql(journey.tasks.db, 'UPDATE enrichment_proposals SET created_at=%s::timestamptz WHERE id=%s', (stored, ids[1]))
    status, body = api.get('/proposals')
    assert status == 200 and {item['proposal_id'] for item in body['data']['proposals']} == set(ids)
    status, body = api.get(f'/proposals?cursor={ids[1]}')
    assert status in (200, 400), (status, body)
    if status == 400:
        assert reason(body) == ('invalid_request', 'invalid_proposal_cursor')
    else:
        assert ids[1] not in [item['proposal_id'] for item in body['data']['proposals']]


PENDING_FIELDS = ['purpose', 'intent', 'published_from', 'published_before', 'subject_ids', 'search_queries']


def test_e29_ar4_pending_oversized_number_is_unreadable(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    journey_id = _claim_without_proposal(journey, api, answer, rid())
    db = journey.tasks.db
    original = sql(db, 'SELECT proposal_body FROM assistant_enrichment_requests')[0]['proposal_body']
    for field in PENDING_FIELDS:
        for sign in ('', '-'):
            number = sign + '9' * 5000
            value = f'[{number}]' if field in ('subject_ids', 'search_queries') else number
            _journey_body(db, "jsonb_set(proposal_body, %s::text[], (%s)::jsonb)", ('{' + field + '}', value))
            status, body = api.get(f'/assistant-enrichments/{journey_id}')
            assert status == 200 and body['data']['pending_scope'] == UNREADABLE, (field, sign)
            assert '9' * 100 not in json.dumps(body), (field, sign)
            _journey_body(db, '%s::jsonb', (json.dumps(original),))
    status, body = api.get(f'/assistant-enrichments/{journey_id}')
    assert status == 200 and body['data']['pending_scope']['search_queries'] == ['sunscreen review']


# Class P (C9, C11): a stored executable value is readable exactly when the admission validation of the owner accepts it.

@pytest.mark.parametrize('version', ['offline fixture v1', '오프라인-v1', ' v', 'v' * 100])
def test_q8_operator_route_version_with_space_or_hangul_stays_approvable(stack, tmp_path, version):
    from smi_tasks import AcquisitionTasks, OfflineRoute
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    route = OfflineRoute(journey.tasks.route.manifest_path, version=version)
    tasks = AcquisitionTasks(journey.tasks.db, route=route, authority=journey.tasks.authority)
    proposal_id = supplied(tasks, 'version-' + rid(), search_queries=('version',))
    api = Api(a1_app(journey, route=route))
    status, body = api.get(f'/proposals/{proposal_id}')
    data = body['data']
    assert status == 200 and data['route_version'] == version and data['allowed_actions'] == ['approve']
    status, body = approve(api, proposal_id, data['scope_digest'])
    assert status == 200 and body['receipt']['status'] == 'approved'
    status, body = submit(api, proposal_id, data['scope_digest'], body['receipt']['approval_id'])
    assert status == 200 and body['receipt']['status'] == 'accepted'
    assert tasks_count(journey.tasks.db) == 1


DAMAGE = [
    ("scope = jsonb_set(scope, '{discovery}', '[]'::jsonb)", ()),
    ("scope = jsonb_set(scope, '{discovery}', 'null'::jsonb)", ()),
    ("scope = jsonb_set(scope, '{discovery}', (%s)::jsonb)", ('9' * 5001,)),
    ("scope = jsonb_set(scope, '{discovery}', (%s)::jsonb)", (_nested(10_000),)),
    ("scope = scope #- '{discovery,query}'", ()),
    ("scope = jsonb_set(scope, '{discovery,subject_ids}', '[]'::jsonb)", ()),
    ("scope = scope - 'discovery'", ()),
    ("limits = jsonb_set(limits, '{max_requests}', '0'::jsonb)", ()),
    ("limits = jsonb_set(limits, '{max_requests}', '101'::jsonb)", ()),
    ("limits = jsonb_set(limits, '{max_pages}', '0'::jsonb)", ()),
    ("limits = jsonb_set(limits, '{max_records}', '101'::jsonb)", ()),
    ("limits = jsonb_set(limits, '{max_bytes}', '0'::jsonb)", ()),
    ("limits = jsonb_set(limits, '{max_bytes}', '10485761'::jsonb)", ()),
    ("scope = jsonb_set(scope, '{route_version}', '\"  \"'::jsonb)", ()),
    ("scope = jsonb_set(scope, '{route_version}', (%s)::jsonb)", (json.dumps('v' * 101),)),
]


@pytest.mark.parametrize(('statement', 'parameters'), DAMAGE, ids=[f'damage-{n}' for n in range(len(DAMAGE))])
def test_ac5_damaged_discovery_or_out_of_bound_limits_refuse_before_approval(stack, tmp_path, statement, parameters):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    db = journey.tasks.db
    receipt = enrich(api, answer['answer_id'], search_query='damage')[1]['receipt']
    proposal_id, digest = receipt['proposal_id'], receipt['scope_digest']
    tamper(db, proposal_id, statement, parameters)
    status, body = api.get(f'/proposals/{proposal_id}')
    assert status == 200 and body['data']['allowed_actions'] == []
    before = snapshot(db)
    status, body = approve(api, proposal_id, digest)
    assert (status, reason(body)) == INPUT_CHANGED
    status, body = submit(api, proposal_id, digest, rid())
    assert (status, reason(body)) == INPUT_CHANGED
    assert snapshot(db) == before and tasks_count(db) == 0
