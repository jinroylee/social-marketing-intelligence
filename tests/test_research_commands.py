"""S14 A1 commands AC1-AC3 and the journey owner split (AC1, AC5-AC7) through the real ``/api/v1`` routes.

Every journey, proposal, approval and task comes from ``AssistantEnrichment.propose``,
``AcquisitionTasks.save_proposal``, ``approve_proposal`` and ``submit_approved`` through the
A1 commands (E55); SQL appears only in fault and tamper rows. A refusal writes no row
(``snapshot`` digests every table before and after). No command runs the worker.
"""

from __future__ import annotations

import json
import uuid

import pytest

from decisions_support import Api, snapshot, sql
from smi_ingestion.evidence import EvidenceError
from test_assistant_enrichment import journey_setup, scope
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive

R = 'a14e0000-0000-4000-8000-000000000001'


def rid() -> str:
    return str(uuid.uuid4())


def a1_app(journey, **options):
    from smi_review import ReviewApp
    return ReviewApp(journey.tasks.db, actor_id=options.pop('actor_id', HUMAN.actor_id), offline_route=options.pop('route', journey.tasks.route), **options)


def payload(**changes) -> dict:
    return {key: list(value) if isinstance(value, tuple) else value for key, value in scope(**changes).items()}


def enrich(api: Api, answer_id: str, request_id: str | None = None, *, synthetic: bool | None = True, **changes):
    document = payload(**changes)
    if synthetic is not None:
        document['include_synthetic'] = synthetic
    return api.post(f'/answers/{answer_id}/enrichments', {'request_id': request_id or rid(), 'payload': document})


def approve(api: Api, proposal_id: str, digest: str, request_id: str | None = None, **extra):
    return api.post(f'/proposals/{proposal_id}/approval', {'request_id': request_id or rid(),
                                                           'payload': {'scope_digest': digest, 'confirmed': True, **extra}})


def submit(api: Api, proposal_id: str, digest: str, approval_id: str, request_id: str | None = None):
    return api.post(f'/proposals/{proposal_id}/submission', {'request_id': request_id or rid(),
                                                             'payload': {'scope_digest': digest, 'approval_id': approval_id}})


def reason(body: dict):
    return body['error']['code'], body['error']['reason']


def tasks_count(db) -> int:
    return sql(db, 'SELECT count(*) AS n FROM acquisition_tasks')[0]['n']


def saved_journey(stack, tmp_path, **options):
    """The S14 fixture: a saved synthetic answer with a knowledge gap, its journey owner, an A1 app and its API client."""
    journey, evidence, answer, _, model = journey_setup(stack, tmp_path, **options)
    app = a1_app(journey)
    return journey, evidence, answer, app, Api(app)


def test_ac1_owner_approve_records_only_the_approval_and_submit_admits_exactly_one_task(stack, tmp_path):
    """AC1, E47, E63 (owner part): approve creates no task; one approval admits one task whoever submits it."""
    journey, _, answer, _, _ = journey_setup(stack, tmp_path)
    saved = journey.propose(answer['answer_id'], HUMAN, request_id='owner-split', include_synthetic=True, **scope())
    assert saved['status'] == 'saved'
    assert journey.propose(answer['answer_id'], HUMAN, request_id='owner-split', include_synthetic=True, **scope())['status'] == 'duplicate'
    digest = saved['proposal']['scope_digest']
    approved = journey.approve(saved['journey_id'], HUMAN, scope_digest=digest, request_id='approval')
    assert approved['status'] == 'approved' and approved['task'] is None and journey.tasks.list(HUMAN) == []
    assert approved['proposal']['approval']['approval_id'] == approved['approval_id']
    again = journey.approve(saved['journey_id'], HUMAN, scope_digest=digest, request_id='approval')
    assert again['status'] == 'duplicate' and again['approval_id'] == approved['approval_id']
    # read takes no synthetic argument: the saved choice reopens the synthetic answer (S14-G4).
    assert journey.read(saved['journey_id'], HUMAN)['include_synthetic'] is True
    with pytest.raises(TypeError):
        journey.read(saved['journey_id'], HUMAN, include_synthetic=True)
    submitted = journey.submit(saved['journey_id'], HUMAN, approval_id=approved['approval_id'], scope_digest=digest, request_id='submission')
    assert submitted['status'] == 'accepted' and submitted['task']['task_id'] == submitted['task_id']
    assert journey.submit(saved['journey_id'], HUMAN, approval_id=approved['approval_id'], scope_digest=digest,
                          request_id='submission')['status'] == 'duplicate'
    with pytest.raises(EvidenceError, match='task_request_conflict'):
        journey.submit(saved['journey_id'], HUMAN, approval_id=approved['approval_id'], scope_digest=digest, request_id='other-submission')
    with pytest.raises(EvidenceError, match='task_request_conflict'):
        journey.tasks.submit_approved(saved['proposal']['proposal_id'], WORKER, approval_id=approved['approval_id'], scope_digest=digest,
                                      request_id='agent-submission')
    assert len(journey.tasks.list(HUMAN)) == 1
    assert journey.tasks.read(submitted['task_id'], HUMAN)['status'] == 'queued'
    found = journey.find_journey(saved['proposal']['proposal_id'], HUMAN)
    assert found == {'journey_id': saved['journey_id'], 'answer_id': answer['answer_id'], 'requester_id': HUMAN.actor_id, 'include_synthetic': True}
    assert journey.find_journey(str(uuid.uuid4()), HUMAN) is None and journey.find_journey('not-a-uuid', HUMAN) is None


def test_ac5_journey_commands_return_receipts_and_exact_retries_are_duplicates(stack, tmp_path):
    """AC5, AC6, E53, E63: AC1-AC3 receipts, duplicates, the second submission conflict; the worker never runs."""
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    status, body = enrich(api, answer['answer_id'], R)
    assert status == 200 and body['receipt']['status'] == 'saved'
    receipt = body['receipt']
    assert set(receipt) == {'status', 'proposal_id', 'scope_digest', 'approval_id', 'task_id', 'journey_id'}
    assert receipt['approval_id'] is None and receipt['task_id'] is None
    assert sql(journey.tasks.db, 'SELECT request_id FROM assistant_enrichment_requests')[0]['request_id'] == 'a1:enrichment:' + R
    status, again = enrich(api, answer['answer_id'], R)
    assert status == 200 and again['receipt'] == {**receipt, 'status': 'duplicate'}
    proposal_id, digest = receipt['proposal_id'], receipt['scope_digest']
    status, review = api.get(f'/proposals/{proposal_id}')
    assert status == 200 and review['data']['allowed_actions'] == ['approve'] == review['allowed_actions']
    assert review['data']['kind'] == 'journey' and review['data']['journey_id'] == receipt['journey_id']
    status, approved = approve(api, proposal_id, digest, R)
    assert status == 200 and approved['receipt']['status'] == 'approved' and approved['receipt']['task_id'] is None
    approval_id = approved['receipt']['approval_id']
    assert tasks_count(journey.tasks.db) == 0
    assert approve(api, proposal_id, digest, R)[1]['receipt'] == {**approved['receipt'], 'status': 'duplicate'}
    assert api.get(f'/proposals/{proposal_id}')[1]['data']['allowed_actions'] == ['submit']
    status, accepted = submit(api, proposal_id, digest, approval_id, R)
    assert status == 200 and accepted['receipt']['status'] == 'accepted'
    task_id = accepted['receipt']['task_id']
    assert submit(api, proposal_id, digest, approval_id, R)[1]['receipt'] == {**accepted['receipt'], 'status': 'duplicate'}
    # E63: a second submission of the same approval with another request ID conflicts and adds no task.
    before = snapshot(journey.tasks.db)
    status, conflict = submit(api, proposal_id, digest, approval_id)
    assert status == 409 and reason(conflict) == ('conflict', 'task_request_conflict')
    assert snapshot(journey.tasks.db) == before and tasks_count(journey.tasks.db) == 1
    # E53: AR2 and AR4 task status equal TR2.
    tr2 = api.get(f'/tasks/{task_id}')[1]['data']['status']
    assert api.get(f'/proposals/{proposal_id}')[1]['data']['task'] == {'task_id': task_id, 'status': tr2} == {'task_id': task_id, 'status': 'queued'}
    assert api.get(f'/assistant-enrichments/{receipt["journey_id"]}')[1]['data']['task'] == {'task_id': task_id, 'status': tr2}
    assert api.get(f'/proposals/{proposal_id}')[1]['data']['allowed_actions'] == []
    assert sql(journey.tasks.db, 'SELECT request_id FROM acquisition_tasks')[0]['request_id'] == 'a1:submission:' + R


def test_e64_e65_e70_saved_synthetic_choice_is_reused_after_restart_and_never_sent_again(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    restarted = Api(a1_app(journey))
    status, read = restarted.get(f'/assistant-enrichments/{receipt["journey_id"]}')
    assert status == 200 and read['data']['include_synthetic'] is True
    assert restarted.get(f'/assistant-enrichments/{receipt["journey_id"]}?synthetic=true')[0] == 400
    listed = restarted.get(f'/answers/{answer["answer_id"]}/enrichments?synthetic=true')[1]['data']['journeys']
    assert [item['journey_id'] for item in listed] == [receipt['journey_id']]
    assert restarted.get(f'/answers/{answer["answer_id"]}/enrichments')[1]['error']['reason'] == 'synthetic_evidence_excluded'
    before = snapshot(journey.tasks.db)
    status, body = approve(restarted, receipt['proposal_id'], receipt['scope_digest'], include_synthetic=True)
    assert status == 400 and reason(body) == ('invalid_request', None) and snapshot(journey.tasks.db) == before
    approval = approve(restarted, receipt['proposal_id'], receipt['scope_digest'])[1]['receipt']
    assert approval['status'] == 'approved'
    accepted = submit(restarted, receipt['proposal_id'], receipt['scope_digest'], approval['approval_id'])[1]['receipt']
    assert accepted['status'] == 'accepted' and tasks_count(journey.tasks.db) == 1
    # E70: an eligible non-synthetic answer with include_synthetic omitted saves a journey with the saved choice false.
    plain = journey.assistant.ask('Which sunscreen reviews are known now?', HUMAN, request_id='plain')
    assert plain['status'] == 'empty'
    status, saved = enrich(restarted, plain['answer_id'], R, synthetic=None)
    assert status == 200 and saved['receipt']['status'] == 'saved'
    assert restarted.get(f'/assistant-enrichments/{saved["receipt"]["journey_id"]}')[1]['data']['include_synthetic'] is False
    # E65: the same request ID with include_synthetic changed conflicts and writes nothing.
    before = snapshot(journey.tasks.db)
    status, body = enrich(restarted, plain['answer_id'], R, synthetic=True)
    assert status == 409 and reason(body) == ('conflict', 'assistant_enrichment_request_conflict') and snapshot(journey.tasks.db) == before


SCOPE_REFUSALS = [
    # (row, scope changes, reason)
    ('E07', {'search_query': ''}, 'invalid_enrichment_proposal'),
    ('E07', {'search_query': '   '}, 'invalid_enrichment_proposal'),
    ('E13', {'subject_ids': tuple(f'product:{n}' for n in range(31))}, 'invalid_enrichment_proposal'),
    ('E13', {'published_before': '2027-10-03T00:00:00Z'}, 'invalid_keyword_discovery_scope'),
    ('E13', {'search_query': 'a' * 501}, 'invalid_enrichment_proposal'),
    ('E32', {'published_from': '2026-01-01T00:00:00.' + '1' * 300_000 + 'Z'}, 'invalid_keyword_discovery_scope'),
]


def test_e07_e13_e32_scope_bounds_refuse_with_the_owner_reason_before_any_row(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    before = snapshot(journey.tasks.db)
    for row, changes, expected in SCOPE_REFUSALS:
        status, body = enrich(api, answer['answer_id'], **changes)
        assert (row, status, reason(body)) == (row, 400, ('invalid_request', expected))
    # 366 days is the largest admitted window (the 367-day window above is refused).
    assert enrich(api, answer['answer_id'], published_before='2027-10-02T00:00:00Z')[0] == 200
    after = snapshot(journey.tasks.db)
    assert after != before
    assert sql(journey.tasks.db, 'SELECT count(*) AS n FROM enrichment_proposals')[0]['n'] == 1


def test_e06_e07_e08_e09_literal_queries_and_explicit_subjects_are_saved_exactly(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    for query in ('新', '新는', '!!!', '🙂', '-aster', 'not aster'):
        status, body = enrich(api, answer['answer_id'], search_query=query)
        assert status == 200, query
        review = api.get(f'/proposals/{body["receipt"]["proposal_id"]}')[1]['data']
        assert review['search_query'] == query and review['search_queries'] == [query]
    subjects = ('product:sunscreen', 'brand:aster')
    receipt = enrich(api, answer['answer_id'], subject_ids=subjects)[1]['receipt']
    stored = journey.tasks.read_proposal(receipt['proposal_id'], HUMAN)['scope']
    assert stored['discovery']['subject_ids'] == list(subjects) and stored['subject_ids'] == list(subjects)
    assert api.get(f'/proposals/{receipt["proposal_id"]}')[1]['data']['subject_ids'] == list(subjects)


def _raw(api: Api, path: str, text: str):
    return api.post(path, raw=text.encode('utf-8', 'surrogatepass'))


def test_e23_e24_e25_e34_e50_ac5_parsers_refuse_bodies_before_any_owner_call(stack, tmp_path):
    """E23-E34 refusals; E50: every table is byte-identical before and after them (``snapshot``)."""
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    approval = approve(api, receipt['proposal_id'], receipt['scope_digest'])[1]['receipt']
    proposal, digest = receipt['proposal_id'], receipt['scope_digest']
    enrichments = f'/answers/{answer["answer_id"]}/enrichments'
    before = snapshot(journey.tasks.db)
    deep: object = 'x'
    for _ in range(32):
        deep = [deep]
    cases = [
        ('E23 depth 33', api.post(enrichments, {'request_id': rid(), 'payload': {**payload(), 'search_query': deep}}), None),
        ('E24 approval_id digits', _raw(api, f'/proposals/{proposal}/submission',
                                        f'{{"request_id": "{rid()}", "payload": {{"scope_digest": "{digest}", "approval_id": {"9" * 5000}}}}}'), None),
        ('E25 empty body', api.post(f'/proposals/{proposal}/approval', {}), None),
        ('E25 missing digest', api.post(f'/proposals/{proposal}/approval', {'request_id': rid(), 'payload': {'confirmed': True}}), None),
        ('E25 confirmed string', api.post(f'/proposals/{proposal}/approval', {'request_id': rid(), 'payload': {'scope_digest': digest, 'confirmed': 'true'}}), None),
        ('E25 duplicate key', _raw(api, f'/proposals/{proposal}/approval',
                                   f'{{"request_id": "{rid()}", "request_id": "{rid()}", "payload": {{"scope_digest": "{digest}", "confirmed": true}}}}'), None),
        ('confirmed false', api.post(f'/proposals/{proposal}/approval', {'request_id': rid(), 'payload': {'scope_digest': digest, 'confirmed': False}}),
         'approval_confirmation_required'),
        ('E34 U+0000', enrich(api, answer['answer_id'], search_query='a\x00b'), None),
        ('E34 lone surrogate', _raw(api, enrichments, json.dumps({'request_id': rid(), 'payload': {**payload(), 'subject_ids': ['\ud800']}})), None),
        ('request id not canonical', api.post(enrichments, {'request_id': rid().upper(), 'payload': payload()}), None),
        ('target key', api.post(enrichments, {'request_id': rid(), 'target': None, 'payload': payload()}), None),
        ('path id', api.post('/proposals/not-a-uuid/approval', {'request_id': rid(), 'payload': {'scope_digest': digest, 'confirmed': True}}), None),
        ('ac3 synthetic key', api.post(f'/proposals/{proposal}/submission', {'request_id': rid(), 'payload': {
            'scope_digest': digest, 'approval_id': approval['approval_id'], 'include_synthetic': True}}), None),
        ('include_synthetic string', enrich(api, answer['answer_id'], synthetic='yes'), None),
        ('subject number', api.post(enrichments, {'request_id': rid(), 'payload': {**payload(), 'subject_ids': [5]}}), None),
    ]
    for key in ('actor', 'origin', 'route', 'limits', 'approver', 'role', 'model'):
        cases.append((f'payload {key}', api.post(enrichments, {'request_id': rid(), 'payload': {**payload(), key: 'x'}}), None))
        cases.append((f'body {key}', api.post(f'/proposals/{proposal}/approval', {'request_id': rid(), key: 'x',
                                                                                 'payload': {'scope_digest': digest, 'confirmed': True}}), None))
    for name, (status, body), expected in cases:
        assert (name, status, reason(body)) == (name, 400, ('invalid_request', expected))
    assert snapshot(journey.tasks.db) == before


def test_e27_oversized_command_body_is_refused_by_the_server_bound(stack, tmp_path):
    from decisions_support import served
    from test_client_foundation import exchange
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    path = f'/answers/{answer["answer_id"]}/enrichments'
    raw = json.dumps({'request_id': rid(), 'payload': {**payload(), 'include_synthetic': True}}).encode()
    raw = raw[:-1] + b' ' * (1_048_577 - len(raw)) + b'}'
    assert len(raw) == 1_048_577
    before = snapshot(journey.tasks.db)
    status, body = api.post(path, raw=raw)
    assert (status, reason(body)) == (413, ('invalid_request', None))
    with served(app) as http:
        status, _, response = exchange(http.url, 'POST', '/api/v1' + path, raw=b'x',
                                       headers={'Content-Length': '1048577', 'X-CSRF-Token': app.csrf})
    assert (status, reason(json.loads(response))) == (413, ('invalid_request', None))
    assert snapshot(journey.tasks.db) == before
    accepted = api.post(path, raw=raw[:-2] + b"}")
    assert accepted[0] == 200, accepted


def test_ac7_e58_revisions_clear_approval_and_wrong_actors_or_targets_write_nothing(stack, tmp_path):
    from smi_ingestion.contracts import RunLimits
    from smi_tasks import OfflineRoute, TaskAuthority
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    first = enrich(api, answer['answer_id'])[1]['receipt']
    approval = approve(api, first['proposal_id'], first['scope_digest'])[1]['receipt']
    successors = [enrich(api, answer['answer_id'], search_query='sunscreen')[1]['receipt']]
    configured = Api(a1_app(journey, route=OfflineRoute(journey.tasks.route.manifest_path, 'offline-fixture-v2')))
    successors.append(enrich(configured, answer['answer_id'])[1]['receipt'])
    limited = Api(a1_app(journey, route=OfflineRoute(journey.tasks.route.manifest_path, limits=RunLimits(max_requests=10, max_pages=10, max_records=9))))
    successors.append(enrich(limited, answer['answer_id'])[1]['receipt'])
    assert len({first['scope_digest'], *(s['scope_digest'] for s in successors)}) == 4
    foreign = Api(a1_app(journey, workspace_id='foreign'))
    other = Api(a1_app(journey, actor_id='other-human'))
    before = snapshot(journey.tasks.db)
    for successor in successors:
        assert api.get(f'/proposals/{successor["proposal_id"]}')[1]['data']['approval'] is None
        status, body = approve(api, successor['proposal_id'], first['scope_digest'])
        assert (status, reason(body)) == (409, ('conflict', 'proposal_scope_conflict'))
        status, body = submit(api, successor['proposal_id'], successor['scope_digest'], approval['approval_id'])
        assert (status, reason(body)) == (409, ('conflict', 'proposal_scope_conflict'))
        status, body = api.post(f'/proposals/{successor["proposal_id"]}/approval', {'request_id': rid(), 'origin': 'schedule',
                                'payload': {'scope_digest': successor['scope_digest'], 'confirmed': True}})
        assert status == 400
        for command in (approve(foreign, successor['proposal_id'], successor['scope_digest']), foreign.get(f'/proposals/{successor["proposal_id"]}')):
            assert (command[0], reason(command[1])) == (404, ('not_found', 'enrichment_proposal_not_found'))
        status, body = approve(other, successor['proposal_id'], successor['scope_digest'])
        assert (status, reason(body)) == (503, ('configuration_required', 'answer_requester_required'))
    app.tasks.authority = TaskAuthority()
    status, body = approve(api, successors[0]['proposal_id'], successors[0]['scope_digest'])
    assert (status, reason(body)) == (503, ('configuration_required', 'proposal_human_approval_required'))
    assert snapshot(journey.tasks.db) == before
    # A supplied proposal: a human who is not a configured approver.
    from test_keyword_discovery import proposal as supplied_scope
    supplied = journey.tasks.save_proposal(supplied_scope(), WORKER, request_id='supplied')
    view = journey.tasks.read_proposal(supplied['proposal_id'], HUMAN)
    before = snapshot(journey.tasks.db)
    status, body = approve(api, supplied['proposal_id'], view['scope_digest'])
    assert (status, reason(body)) == (503, ('configuration_required', 'proposal_human_approval_required'))
    assert snapshot(journey.tasks.db) == before
