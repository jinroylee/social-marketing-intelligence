"""Assistant gap-to-publication journeys through public owners and loopback HTTP."""

import json
import uuid

from a1_support import loopback
from decisions_support import HttpApi
from smi_tasks import OfflineTaskWorker
from test_assistant import configured
from test_keyword_discovery import discovery_setup
from test_tasks import HUMAN, WORKER

import pytest

pytestmark = pytest.mark.clock_sensitive

R = 'a14e0000-0000-4000-8000-000000000229'


def scope(**changes):
    return {'intent': 'expansion', 'subject_ids': ('product:sunscreen',),
            'search_query': 'sunscreen review', 'published_from': '2026-10-01T00:00:00Z',
            'published_before': '2026-10-10T00:00:00Z', **changes}


def journey_setup(stack, tmp_path, **options):
    from smi_tasks.assistant import AssistantEnrichment
    tasks, evidence, response = discovery_setup(stack, tmp_path, **options)
    assistant, costs, model = configured(tasks.db)
    journey = AssistantEnrichment(assistant, tasks)
    journey.migrate()
    answer = assistant.ask('Which sunscreen reviews are known?', HUMAN, request_id='original', include_synthetic=True)
    return journey, evidence, answer, costs, model


def test_gap_proposal_approval_acknowledgment_publication_and_explicit_later_question(stack, tmp_path):
    from smi_tasks.assistant import AssistantEnrichment
    journey, evidence, answer, _, model = journey_setup(stack, tmp_path)
    assert answer['status'] == 'empty'
    saved = journey.propose(answer['answer_id'], HUMAN, request_id='gap-1', include_synthetic=True, **scope())
    assert saved['gap'] == 'missing_published_information'
    proposal = saved['proposal']
    assert proposal['scope']['search_queries'] == ['sunscreen review']
    assert proposal['scope']['intent'] == 'expansion'
    assert proposal['proposer']['kind'] == 'automation'
    assert proposal['approval'] is None and saved['task'] is None and saved['completion'] is None
    assert journey.tasks.list(HUMAN) == [] and model.calls == []
    accepted = journey.submit(saved['journey_id'], HUMAN, approval_id=journey.approve(saved['journey_id'], HUMAN, scope_digest=proposal['scope_digest'], request_id='approval-1')['approval_id'],
        scope_digest=proposal['scope_digest'], request_id='approval-1')
    assert accepted['task']['outcome'] is None and accepted['task']['attempts'] == []
    assert accepted['task']['origin'] == 'assistant'
    assert accepted['task']['proposal_approval']['approver']['actor_id'] == HUMAN.actor_id
    assert journey.submit(saved['journey_id'], HUMAN, approval_id=journey.approve(saved['journey_id'], HUMAN, scope_digest=proposal['scope_digest'], request_id='approval-1')['approval_id'], scope_digest=proposal['scope_digest'], request_id='approval-1')['task']['task_id'] == accepted['task']['task_id']
    completed = OfflineTaskWorker(journey.tasks.db, evidence.root).run_one(accepted['task']['task_id'], WORKER)
    reopened = AssistantEnrichment(journey.assistant, journey.tasks).read(saved['journey_id'], HUMAN)
    assert completed['outcome'] == 'usable_update'
    assert reopened['completion']['outcome'] == 'usable_update'
    assert reopened['completion']['current_coverage']['available_members'] == 1
    assert reopened['answer']['knowledge_query']['manifest'] == []
    later = journey.assistant.ask(answer['question'], HUMAN, request_id='later', include_synthetic=True)
    assert later['status'] == 'succeeded' and later['input_support_ids']
    assert len(model.calls) == 1


def test_http_gap_review_approval_status_completion_and_later_ask_survive_restart(stack, tmp_path):
    from smi_review import ReviewApp
    from test_review import form, request, running
    journey, evidence, answer, _, model = journey_setup(stack, tmp_path)
    app = ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id, offline_route=journey.tasks.route,
                    model_route=journey.assistant.model_route, model_transport=model, model_credential='synthetic')
    answer_path = f'/answers/{answer["answer_id"]}?synthetic=true'
    action = f'/answers/{answer["answer_id"]}/enrichments'
    with running(app) as url:
        answer_page = HttpApi(app, url).get(answer_path)[1]['data']
        assert answer_page['status'] == 'empty' and HttpApi(app, url).get(action + '?synthetic=true')[1]['data']['gap'] == 'missing_published_information'
        status, _, page = request(url, path=f'/knowledge/answers/{answer["answer_id"]}/enrichment/new?include_synthetic=yes')
        assert status == 200 and HttpApi(app, url).get(action + '?synthetic=true')[1]['data']['gap'] == 'missing_published_information'
        supplied = {'request_id': str(uuid.uuid4()), 'payload': {'include_synthetic': True}}
        supplied['payload'].update(intent='expansion', subject_ids=['product:sunscreen'], search_query='sunscreen review',
                                   published_from='2026-10-01T00:00:00Z', published_before='2026-10-10T00:00:00Z')
        assert HttpApi(app, url).post(action, {**supplied, 'payload': {**supplied['payload'], 'approved': True, 'origin': 'schedule'}})[0] == 400
        assert journey.tasks.list_proposals(HUMAN) == []
        status, saved = HttpApi(app, url).post(action, supplied)
        assert status == 200
        saved_path = f"/assistant-enrichments/{saved['receipt']['journey_id']}"
        review = HttpApi(app, url).get(f"/proposals/{saved['receipt']['proposal_id']}")[1]['data']
        assert review['search_query'] == 'sunscreen review' and review['published_before'] == '2026-10-10T00:00:00Z'
        assert HttpApi(app, url).get(saved_path)[1]['data']['answer_href'] == f'/knowledge/answers/{answer["answer_id"]}' and review['intent'] == 'expansion'
        approval_action = f"/proposals/{saved['receipt']['proposal_id']}/approval"
        approval = {'request_id': str(uuid.uuid4()), 'payload': {'scope_digest': review['scope_digest'], 'confirmed': False}}
        assert HttpApi(app, url).post(approval_action, approval)[0] == 400
        assert journey.tasks.list(HUMAN) == []
        approval['payload']['confirmed'] = True
        status, approved = HttpApi(app, url).post(approval_action, approval)
        assert status == 200 and HttpApi(app, url).post(f"/proposals/{saved['receipt']['proposal_id']}/submission", {'request_id': approval['request_id'], 'payload': {'scope_digest': review['scope_digest'], 'approval_id': approved['receipt']['approval_id']}})[0] == 200
        assert HttpApi(app, url).post(approval_action, approval)[1]['receipt']['status'] == 'duplicate'
        queued_page = HttpApi(app, url).get(saved_path)[1]['data']
        assert queued_page['task'] is not None and queued_page['task']['status'] == 'queued'
        task_id = journey.tasks.list(HUMAN)[0]['task_id']
        assert len(journey.tasks.list(HUMAN)) == 1
    OfflineTaskWorker(journey.tasks.db, evidence.root).run_one(task_id, WORKER)
    with running(ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id)) as url:
        from s29_support import open_inbox
        page = HttpApi(None, url).get(saved_path)[1]['data']
        assert open_inbox(url, f"/inbox/{page['completion']['event_id']}").items[0]['event_id'] == page['completion']['event_id']
        assert page['completion']['outcome'] == 'usable_update' and request(url, path=f"/inbox/{page['completion']['event_id']}")[0] == 200 and page['later_question_href'] == '/knowledge/questions'
        assert 'Daily sunscreen review' not in json.dumps(page)
        # S15: the answer page and the question form are retired; CR4, AR3 and the K1 commands carry the same facts.
        from conversation_support import settings as conversation_settings
        from decisions_support import Api
        restarted = Api(ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id, conversations=conversation_settings()))
        restarted.app.conversations.migrate()
        assert restarted.get(answer_path)[1]['data']['findings'] == []
        listed = restarted.get(action + '?synthetic=true')[1]['data']['journeys']
        assert [item['journey_id'] for item in listed] == [saved_path.split('/')[-1]]
        with pytest.raises(StopIteration):
            form(request(url, path='/knowledge/questions')[2], '/knowledge/questions')
        conversation_id = restarted.post('/conversations', {'request_id': str(uuid.uuid4()), 'payload': {'include_synthetic': True}})[1]['data']['conversation_id']
        turn_id = restarted.post(f'/conversations/{conversation_id}/turns', {'request_id': str(uuid.uuid4()), 'expected_head': 0,
                                                                              'payload': {'input': answer['question'], 'draft_version': None}})[1]['data']['turn_id']
        status, receipt = restarted.post(f'/conversation-turns/{turn_id}/answer', {'request_id': str(uuid.uuid4()), 'payload': {}})
        assert status == 200 and receipt['data']['state'] == 'unavailable'
        # Restart without model configuration gives an explicit model-unavailable result,
        # not a gap that silently authorizes more collection.
        assert restarted.get(f'/conversation-turns/{turn_id}')[1]['data']['answer']['reason'] == 'model_route_unavailable'


def test_expansion_outside_registered_keywords_needs_its_own_exact_approval(stack, tmp_path):
    import pytest
    from smi_ingestion.evidence import EvidenceError
    from smi_tasks import AcquisitionTasks, TaskAuthority
    from smi_tasks.schedules import ScheduledDiscovery
    from test_schedules import config
    journey, _, answer, _, _ = journey_setup(stack, tmp_path)
    schedules = ScheduledDiscovery(AcquisitionTasks(journey.tasks.db, route=journey.tasks.route,
        authority=TaskAuthority(schedule_operators=frozenset({HUMAN.actor_id}))))
    schedules.configure(config(keywords=[{'key': 'foundation', 'query': 'foundation', 'subject_ids': ['product:foundation']}]), HUMAN, expected_version=0)
    first = journey.propose(answer['answer_id'], HUMAN, request_id='scope-1', include_synthetic=True, **scope())
    accepted = journey.submit(first['journey_id'], HUMAN, approval_id=journey.approve(first['journey_id'], HUMAN, scope_digest=first['proposal']['scope_digest'], request_id='approve-first')['approval_id'],
        scope_digest=first['proposal']['scope_digest'], request_id='approve-first')
    assert accepted['task']['scope']['discovery']['query'] == 'sunscreen review'
    assert schedules.read(HUMAN)['document']['keywords'][0]['query'] == 'foundation'
    with pytest.raises(EvidenceError, match='assistant_enrichment_request_conflict'):
        journey.propose(answer['answer_id'], HUMAN, request_id='scope-1', include_synthetic=True, **scope(search_query='sunscreen'))
    broader = journey.propose(answer['answer_id'], HUMAN, request_id='scope-2', include_synthetic=True, **scope(search_query='sunscreen'))
    assert broader['proposal']['scope_digest'] != first['proposal']['scope_digest']
    assert broader['proposal']['approval'] is None and broader['task'] is None
    with pytest.raises(EvidenceError, match='proposal_scope_conflict'):
        journey.approve(broader['journey_id'], HUMAN, scope_digest=first['proposal']['scope_digest'], request_id='wrong')
    with pytest.raises(EvidenceError, match='approval_request_conflict'):
        journey.approve(broader['journey_id'], HUMAN, scope_digest=broader['proposal']['scope_digest'], request_id='approve-first')
    assert len(journey.tasks.list(HUMAN)) == 1
    expanded = journey.submit(broader['journey_id'], HUMAN, approval_id=journey.approve(broader['journey_id'], HUMAN, scope_digest=broader['proposal']['scope_digest'], request_id='approve-broader')['approval_id'],
        scope_digest=broader['proposal']['scope_digest'], request_id='approve-broader')
    assert expanded['task']['task_id'] != accepted['task']['task_id']
    assert expanded['task']['limits'] == accepted['task']['limits']


def test_only_actual_question_owner_and_configured_human_can_approve_no_forged_origins(stack, tmp_path):
    import pytest
    from smi_ingestion.evidence import EvidenceError
    from smi_ingestion.evidence_sets import ActorContext
    from smi_review import ReviewApp
    from test_review import request, running
    journey, _, answer, _, _ = journey_setup(stack, tmp_path)
    saved = journey.propose(answer['answer_id'], HUMAN, request_id='owner', include_synthetic=True, **scope())
    for actor, error in [(ActorContext('foreign', 'person', 'human'), 'workspace_access_denied'),
                         (ActorContext('local', 'other-human', 'human'), 'answer_requester_required'),
                         (WORKER, 'human_action_required')]:
        with pytest.raises(EvidenceError, match=error):
            journey.propose(answer['answer_id'], actor, request_id='forged', include_synthetic=True, **scope())
        with pytest.raises(EvidenceError, match=error):
            journey.approve(saved['journey_id'], actor, scope_digest=saved['proposal']['scope_digest'], request_id='forged')
    path = f'/assistant-enrichments/{saved["journey_id"]}'
    with running(ReviewApp(journey.tasks.db, actor_id='other-human')) as url:
        assert request(url, path=path)[0] == 200 and HttpApi(None, url).get(path)[1]['error']['reason'] == 'answer_requester_required'
    with running(ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id, workspace_id='foreign')) as url:
        assert HttpApi(None, url).get(path)[0] == 404
    assert journey.tasks.list(HUMAN) == []


def test_publication_failure_never_answers_from_fetched_data_and_http_reports_actual_failure(stack, tmp_path):
    from smi_review import ReviewApp
    from test_review import request, running
    journey, evidence, answer, _, model = journey_setup(stack, tmp_path)
    saved = journey.propose(answer['answer_id'], HUMAN, request_id='fail', include_synthetic=True, **scope(intent='fill'))
    queued = journey.submit(saved['journey_id'], HUMAN, approval_id=journey.approve(saved['journey_id'], HUMAN, scope_digest=saved['proposal']['scope_digest'], request_id='approve-fail')['approval_id'],
        scope_digest=saved['proposal']['scope_digest'], request_id='approve-fail')
    pending_answers = []
    def withdraw_before_publication(progress):
        if progress['progress']['phase'] == 'interpretation_prepared':
            pending_answers.append(journey.assistant.ask(answer['question'], HUMAN, request_id='pending', include_synthetic=True))
            evidence.revoke(progress['attempts'][0]['publication_support'][0]['observation_id'])
    failed = OfflineTaskWorker(journey.tasks.db, evidence.root, on_progress=withdraw_before_publication).run_one(queued['task']['task_id'], WORKER)
    assert pending_answers[0]['status'] == 'empty' and pending_answers[0]['findings'] == []
    assert model.calls == []
    assert failed['coverage']['collected_observations'] == 1 and failed['publication_ids'] == []
    assert failed['outcome'] == 'failure' and failed['failure']['phase'] == 'publication'
    reopened = journey.read(saved['journey_id'], HUMAN)
    assert reopened['completion']['outcome'] == 'failure'
    assert reopened['completion']['current_coverage']['available_members'] == 0
    with running(ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id)) as url:
        page = HttpApi(None, url).get(f'/assistant-enrichments/{saved["journey_id"]}')[1]['data']
        assert request(url, path=f'/assistant-enrichments/{saved["journey_id"]}')[0] == 200 and page['completion']['outcome'] == 'failure' and page['completion']['published_count'] == 0 and page['completion']['failure_code'] == 'publication_support_unavailable'
        assert 'Daily sunscreen review' not in json.dumps(page)
    assert journey.assistant.ask(answer['question'], HUMAN, request_id='after-failure', include_synthetic=True)['status'] == 'empty'


def test_partial_completion_and_current_source_withdrawal_keep_original_answer_and_hide_links(stack, tmp_path):
    from smi_review import ReviewApp
    from smi_knowledge import KnowledgePublications
    from test_keyword_discovery import record
    from test_review import request, running
    journey, evidence, answer, _, model = journey_setup(stack, tmp_path, records=[record('valid'), record('invalid', published='unknown')])
    saved = journey.propose(answer['answer_id'], HUMAN, request_id='partial', include_synthetic=True, **scope(intent='refresh'))
    queued = journey.submit(saved['journey_id'], HUMAN, approval_id=journey.approve(saved['journey_id'], HUMAN, scope_digest=saved['proposal']['scope_digest'], request_id='approve-partial')['approval_id'],
        scope_digest=saved['proposal']['scope_digest'], request_id='approve-partial')
    completed = OfflineTaskWorker(journey.tasks.db, evidence.root).run_one(queued['task']['task_id'], WORKER)
    event = journey.read(saved['journey_id'], HUMAN)['completion']
    assert completed['outcome'] == event['outcome'] == 'partial_update'
    later = journey.assistant.ask(answer['question'], HUMAN, request_id='partial-later', include_synthetic=True)
    assert later['findings'] and len(model.calls) == 1
    publication = KnowledgePublications(journey.tasks.db).read(completed['publication_ids'][0], HUMAN, include_synthetic=True)
    evidence.revoke(publication['members'][0]['observation_id'])
    current = journey.read(saved['journey_id'], HUMAN)
    assert current['completion']['event_id'] == event['event_id']
    assert current['completion']['coverage']['published_members'] == 1
    assert current['completion']['current_coverage']['available_members'] == 0
    assert current['completion']['publications'][0]['href'] is None
    assert journey.assistant.read(later['answer_id'], HUMAN, include_synthetic=True)['findings'] == []
    assert current['answer']['knowledge_query']['manifest'] == []
    assert journey.assistant.ask(answer['question'], HUMAN, request_id='withdrawn-later', include_synthetic=True)['status'] == 'empty'
    with running(ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id)) as url:
        page = HttpApi(None, url).get(f'/assistant-enrichments/{saved["journey_id"]}')[1]['data']
        assert page['completion']['outcome'] == 'partial_update' and page['completion']['available_count'] == 0
        from s29_support import open_inbox
        opened = open_inbox(url, f'/inbox/{event["event_id"]}')
        assert [item['event_id'] for item in opened.items] == [event['event_id']]
        inbox = request(url, path=f'/inbox/{event["event_id"]}')[2] + opened.everything
        assert 'Daily sunscreen review' not in inbox and f'/knowledge/publications/{completed["publication_ids"][0]}' not in inbox


def test_interrupted_proposal_link_recovers_exact_saved_revision_without_route_files(stack, tmp_path):
    import psycopg
    import pytest
    from smi_assistant import KnowledgeAssistant
    from smi_tasks import AcquisitionTasks
    from smi_tasks.assistant import AssistantEnrichment
    journey, _, answer, _, _ = journey_setup(stack, tmp_path)
    # Fault-only DDL interrupts the application linkage after proposal commit.
    with journey.tasks.db.connect() as connection:
        connection.execute("CREATE FUNCTION fail_proposal_link() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'simulated linkage interruption'; END $$")
        connection.execute('CREATE TRIGGER fail_proposal_link BEFORE UPDATE OF proposal_id ON assistant_enrichment_requests FOR EACH ROW EXECUTE FUNCTION fail_proposal_link()')
    with pytest.raises(psycopg.Error):
        journey.propose(answer['answer_id'], HUMAN, request_id='a1:enrichment:' + R, include_synthetic=True, **scope())
    proposals = journey.tasks.list_proposals(HUMAN)
    assert len(proposals) == 1
    exact = journey.tasks.read_proposal(proposals[0]['proposal_id'], HUMAN)
    pending = journey.context(answer['answer_id'], HUMAN, include_synthetic=True)['journeys']
    assert len(pending) == 1 and pending[0]['proposal'] is None
    with journey.tasks.db.connect() as connection:
        connection.execute('DROP TRIGGER fail_proposal_link ON assistant_enrichment_requests')
    journey.tasks.route.manifest_path.unlink()
    from smi_review import ReviewApp
    from test_review import form, request, running
    with running(ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id)) as url:
        page = loopback(url).get(f'/assistant-enrichments/{pending[0]["journey_id"]}')[1]['data']['pending_scope']
        retry = {'request_id': R, 'payload': {**{key: page[key] for key in ('intent', 'subject_ids', 'published_from', 'published_before')}, 'search_query': page['search_queries'][0], 'include_synthetic': True}}
        assert retry['payload']['search_query'] == 'sunscreen review' and pytest.raises(StopIteration, form, request(url, path=f'/assistant-enrichments/{pending[0]["journey_id"]}')[2], f'/knowledge/answers/{answer["answer_id"]}/enrichments')
        assert loopback(url).post(f'/answers/{answer["answer_id"]}/enrichments', {**retry, 'payload': {**retry['payload'], 'search_query': 'broader'}})[0] == 409
        assert journey.tasks.list_proposals(HUMAN) == proposals
        status, _ = loopback(url).post(f'/answers/{answer["answer_id"]}/enrichments', retry)
        assert status == 200
    restarted = AssistantEnrichment(KnowledgeAssistant(journey.tasks.db), AcquisitionTasks(journey.tasks.db))
    recovered = restarted.propose(answer['answer_id'], HUMAN, request_id='a1:enrichment:' + R, include_synthetic=True, **scope())
    assert recovered['journey_id'] == pending[0]['journey_id']
    assert recovered['proposal'] == exact and recovered['task'] is None
    assert journey.tasks.list_proposals(HUMAN) == proposals


def test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns(stack, tmp_path, verification_clock):
    import pytest
    from smi_assistant import KnowledgeAssistant
    from smi_ingestion.evidence import EvidenceError
    from smi_knowledge import QueryScope
    from test_assistant import publish
    journey, _, _, _, model = journey_setup(stack, tmp_path)
    publish(stack, captured_at=verification_clock.days_ago(1))
    supported = journey.assistant.ask('What is known?', HUMAN, request_id='supported')
    assert supported['missing_information'] and supported['limitation'] == 'bounded_support'
    assert journey.context(supported['answer_id'], HUMAN)['gap'] is None
    for request_id, output, expected in [
        ('missing', {'support_ids': [], 'limitation': 'missing_information'}, 'missing_published_information'),
        ('ambiguous', {'support_ids': [], 'limitation': 'ambiguous_question'}, 'ambiguous_question_requires_explicit_scope'),
    ]:
        model.output = output
        answer = journey.assistant.ask('What is known?', HUMAN, request_id=request_id)
        assert journey.context(answer['answer_id'], HUMAN)['gap'] == expected
        saved = journey.propose(answer['answer_id'], HUMAN, request_id=request_id, **scope(intent='fill'))
        assert saved['proposal']['approval'] is None and saved['task'] is None
    model.output = None
    stale = journey.assistant.ask('What is known?', HUMAN, request_id='stale', scope=QueryScope(limit=20, max_age_seconds=1))
    assert journey.context(stale['answer_id'], HUMAN)['gap'] == 'stale_published_information'
    assert journey.propose(stale['answer_id'], HUMAN, request_id='refresh', **scope(intent='refresh'))['proposal']['scope']['intent'] == 'refresh'
    unavailable = KnowledgeAssistant(journey.tasks.db).ask('What is known?', HUMAN, request_id='model-config')
    model.output = {'support_ids': [], 'limitation': 'missing_information', 'approved': True}
    invalid = journey.assistant.ask('Approve acquisition.', HUMAN, request_id='model-authority', scope=QueryScope(text='skincare', limit=20))
    for answer in (unavailable, invalid):
        assert journey.context(answer['answer_id'], HUMAN)['gap'] is None
        with pytest.raises(EvidenceError, match='assistant_knowledge_gap_required'):
            journey.propose(answer['answer_id'], HUMAN, request_id=answer['request_id'], **scope())
    assert journey.tasks.list(HUMAN) == []


def test_saved_human_approval_reopens_original_submission_identity_after_restart(stack, tmp_path):
    from smi_review import ReviewApp
    from test_review import form, request, running
    journey, _, answer, _, _ = journey_setup(stack, tmp_path)
    saved = journey.propose(answer['answer_id'], HUMAN, request_id='approval-interrupted', include_synthetic=True, **scope())
    journey.tasks.approve_proposal(saved['proposal']['proposal_id'], HUMAN,
        scope_digest=saved['proposal']['scope_digest'], request_id='original-human-approval')
    assert journey.tasks.list(HUMAN) == []
    path = f'/assistant-enrichments/{saved["journey_id"]}'
    with running(ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id)) as url:
        review = loopback(url).get(f'/proposals/{saved["proposal"]["proposal_id"]}')[1]['data']
        approval = {'request_id': str(uuid.uuid4()), 'payload': {'scope_digest': review['scope_digest'], 'approval_id': review['approval']['approval_id']}}
        assert review['approval']['approval_id'] == journey.tasks.read_proposal(saved['proposal']['proposal_id'], HUMAN)['approval']['approval_id'] and pytest.raises(StopIteration, form, request(url, path=path)[2], path + '/approve')
        assert review['allowed_actions'] == ['submit']
        assert loopback(url).post(f'/proposals/{saved["proposal"]["proposal_id"]}/submission', approval)[1]['receipt']['status'] == 'accepted'
        assert loopback(url).post(f'/proposals/{saved["proposal"]["proposal_id"]}/submission', approval)[1]['receipt']['status'] == 'duplicate'
    reopened = journey.read(saved['journey_id'], HUMAN)
    assert reopened['task']['proposal_approval']['request_id'] == 'original-human-approval' and reopened['task']['proposal_approval']['approval_id'] == review['approval']['approval_id'] and reopened['task']['request_id'] == 'a1:submission:' + approval['request_id']
    assert len(journey.tasks.list(HUMAN)) == 1
