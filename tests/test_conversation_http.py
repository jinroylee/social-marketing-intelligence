"""S15 facts of the retired question form and answer page through the loopback HTTP server (AC15, sign-off).

The edited tests of the retired pages no longer check some facts of these pages. Each test here sends every request through
``server.make_server`` (Host, Origin, content type, length and CSRF checks included) and reads the real status code and body.
"""

from __future__ import annotations

from datetime import UTC, datetime
import json

import pytest

from a1_support import loopback
from conversation_support import MARKETER, Journey, rid, settings
from test_review import request, running

pytestmark = pytest.mark.clock_sensitive

MARKUP = '<img src=x onerror=1><script>alert(1)</script>'


def ask(client, conversation_id: str, text: str, head: int) -> dict:
    """CC2 and CC3 through the server; returns the CC3 receipt."""
    status, sent = client.post(f'/conversations/{conversation_id}/turns', {
        'request_id': rid(), 'expected_head': head, 'payload': {'input': text, 'draft_version': None}})
    assert status == 200 and sent['kind'] == 'command' and sent['data']['status'] == 'accepted', sent
    status, prepared = client.post(f"/conversation-turns/{sent['data']['turn_id']}/answer", {'request_id': rid(), 'payload': {}})
    assert status == 200 and prepared['kind'] == 'command' and prepared['data']['status'] == 'prepared', prepared
    return prepared['data']


def conversation(client, **payload) -> str:
    status, created = client.post('/conversations', {'request_id': rid(), 'payload': payload})
    assert status == 200 and created['data']['status'] == 'created', created
    return created['data']['conversation_id']


def read(client, path: str) -> dict:
    status, body = client.get(path)
    assert status == 200 and body['kind'] == 'read', body
    return body['data']


def test_markup_in_a_finding_and_a_question_is_returned_unchanged_as_json(stack):
    """The old answer page escaped the source value. The K1 replies return the raw text, and the client shows it as text."""
    from smi_ingestion.canonical import CanonicalWriter
    from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications
    from test_publications import HUMAN, WORKER, ingest_account
    journey = Journey(stack)
    label, value, question = f'{MARKUP}name', f'Aster {MARKUP}value', f'Aster {MARKUP}question'
    run, observation = ingest_account(stack, native_id='account-1', captured_at=datetime(2026, 10, 1, tzinfo=UTC))
    key = ExternalKey('test', 'public', 'account', 'account-1')
    CanonicalWriter(journey.db).apply(observation.id, NormalizedBatch((key,), (FieldCandidate(key, label, 'observed', value, '$.name'),), ()),
                                      'assistant-fixture:v1')
    publications = KnowledgePublications(journey.db)
    publications.migrate()
    publications.publish(IngestedEvidence(journey.db).select_run(run, HUMAN), WORKER, request_id='account-1')
    with running(journey.app) as url:
        client = loopback(url)
        conversation_id = conversation(client)
        receipt = ask(client, conversation_id, question, 0)
        sources = f"/conversation-turns/{receipt['turn_id']}"
        for answer in (read(client, sources)['answer'], read(client, f"/answers/{receipt['answer_id']}")):
            assert [(finding['label'], finding['value']) for finding in answer['findings']] == [(label, value)]
        assert read(client, sources)['input'] == question
        assert read(client, f"/answers/{receipt['answer_id']}")['question'] == question
        assert [turn['input'] for turn in read(client, f'/conversations/{conversation_id}')['turns']] == [question]
        assert [item['first_input'] for item in read(client, '/conversations')['conversations']] == [question]
        # The raw text is safe only as JSON: a browser never reads this reply as a page.
        status, headers, _ = request(url, path=f'/api/v1{sources}')
        assert status == 200 and headers['Content-Type'].split(';')[0] == 'application/json' and headers['X-Content-Type-Options'] == 'nosniff'


def test_the_cost_page_the_saved_search_and_the_limits_of_an_answer_open_through_the_server(stack):
    """The old answer page held the support manifest, the cost link and the external search note."""
    journey = Journey(stack)
    _, observation = journey.publish('account-1', 'Aster skincare')
    with running(journey.app) as url:
        client = loopback(url)
        receipt = ask(client, conversation(client), 'Aster skincare reviews', 0)
        for answer in (read(client, f"/conversation-turns/{receipt['turn_id']}")['answer'], read(client, f"/answers/{receipt['answer_id']}")):
            assert 'no_external_search_or_enrichment' in answer['limits'] and len(answer['input_support_ids']) > 0
            status, _, page = request(url, path=f"/knowledge/results/{answer['query_result_id']}")
            assert status == 200 and 'Actual support manifest' in page and observation.id in page
            status, _, page = request(url, path=f"/costs/{answer['operation_id']}")
            assert status == 200 and answer['operation_id'] in page


def test_the_enrichment_steps_of_a_turn_run_through_the_server_before_and_after_a_restart(stack, tmp_path):
    """The steps of ``test_http_gap_review_approval_status_completion_and_later_ask_survive_restart`` in the S15 design, all through HTTP.

    The expected owner outcomes are the ones of that test before S15: a gap, one task after the exact approval, a usable update,
    the saved journey on the old answer, no finding on the old answer, and ``model_route_unavailable`` for the later question.
    """
    from smi_review import ReviewApp
    from smi_tasks import OfflineTaskWorker
    from test_keyword_discovery import discovery_setup
    from test_tasks import WORKER
    tasks, evidence, _ = discovery_setup(stack, tmp_path)
    journey = Journey(stack, offline_route=tasks.route)
    journey.app.enrichment.migrate()
    question = 'Which sunscreen reviews are known?'
    with running(journey.app) as url:
        client = loopback(url)
        conversation_id = conversation(client, include_synthetic=True)
        receipt = ask(client, conversation_id, question, 0)
        assert receipt['state'] == 'partial'
        answer_id = receipt['answer_id']
        old_answer, enrichments = f'/answers/{answer_id}?synthetic=true', f'/answers/{answer_id}/enrichments'
        for answer in (read(client, f"/conversation-turns/{receipt['turn_id']}")['answer'], read(client, old_answer)):
            # The values of the empty stub answer in tests/client/conversations.test.mjs.
            assert {key: answer[key] for key in ('status', 'reason', 'usable', 'limitation', 'findings', 'finding_count', 'withheld_reason',
                                                 'input_support_ids', 'input_support_count', 'selected_support_ids')} == {
                'status': 'empty', 'reason': 'no_permitted_published_facts', 'usable': False, 'limitation': 'missing_information', 'findings': [],
                'finding_count': 0, 'withheld_reason': None, 'input_support_ids': [], 'input_support_count': 0, 'selected_support_ids': []}
        gap = read(client, enrichments + '?synthetic=true')
        assert gap['gap'] == 'missing_published_information' and gap['journeys'] == []
        status, _, page = request(url, path=f'/knowledge/answers/{answer_id}/enrichment/new?include_synthetic=yes')
        assert status == 200 and 'data-research-view="enrichment-new"' in page
        supplied = {'request_id': rid(), 'payload': {'include_synthetic': True, 'intent': 'expansion', 'subject_ids': ['product:sunscreen'],
                    'search_query': 'sunscreen review', 'published_from': '2026-10-01T00:00:00Z', 'published_before': '2026-10-10T00:00:00Z'}}
        assert client.post(enrichments, {**supplied, 'payload': {**supplied['payload'], 'approved': True, 'origin': 'schedule'}})[0] == 400
        assert journey.app.tasks.list_proposals(MARKETER) == []
        status, saved = client.post(enrichments, supplied)
        assert status == 200 and saved['receipt']['status'] == 'saved', saved
        journey_id, proposal_id = saved['receipt']['journey_id'], saved['receipt']['proposal_id']
        review = read(client, f'/proposals/{proposal_id}')
        assert (review['search_query'], review['intent'], review['published_before']) == ('sunscreen review', 'expansion', '2026-10-10T00:00:00Z')
        approval = {'request_id': rid(), 'payload': {'scope_digest': review['scope_digest'], 'confirmed': False}}
        assert client.post(f'/proposals/{proposal_id}/approval', approval)[0] == 400
        assert journey.app.tasks.list(MARKETER) == []
        approval['payload']['confirmed'] = True
        status, approved = client.post(f'/proposals/{proposal_id}/approval', approval)
        assert status == 200, approved
        status, submitted = client.post(f'/proposals/{proposal_id}/submission', {'request_id': approval['request_id'], 'payload': {
            'scope_digest': review['scope_digest'], 'approval_id': approved['receipt']['approval_id']}})
        assert status == 200, submitted
        assert client.post(f'/proposals/{proposal_id}/approval', approval)[1]['receipt']['status'] == 'duplicate'
        assert read(client, f'/assistant-enrichments/{journey_id}')['task']['status'] == 'queued'
        assert [task['task_id'] for task in journey.app.tasks.list(MARKETER)] == [submitted['receipt']['task_id']]
    assert journey.model.calls == []
    OfflineTaskWorker(journey.db, evidence.root).run_one(submitted['receipt']['task_id'], WORKER)
    # The restarted server has no model configuration and no offline route.
    with running(ReviewApp(journey.db, actor_id=MARKETER.actor_id, conversations=settings())) as url:
        client = loopback(url)
        followed = read(client, f'/assistant-enrichments/{journey_id}')
        assert followed['completion']['outcome'] == 'usable_update' and followed['later_question_href'] == '/knowledge/questions'
        assert followed['answer_href'] == f'/knowledge/answers/{answer_id}'
        assert request(url, path=f"/inbox/{followed['completion']['event_id']}")[0] == 200
        assert 'Daily sunscreen review' not in json.dumps(followed)
        # The old answer does not change: no finding, and its journey with the task.
        assert (read(client, old_answer)['status'], read(client, old_answer)['finding_count']) == ('empty', 0)
        assert [(item['journey_id'], item['task_id']) for item in read(client, enrichments + '?synthetic=true')['journeys']] == [
            (journey_id, submitted['receipt']['task_id'])]
        status, _, page = request(url, path='/knowledge/questions')
        assert status == 200 and 'data-conversations-view="questions"' in page and 'name="question"' not in page
        # The later question is a new decision of the person. Without a model it gives an explicit result, not a gap that permits more collection.
        later = ask(client, conversation_id, question, 1)
        assert later['state'] == 'unavailable' and later['answer_id'] != answer_id
        answer = read(client, f"/conversation-turns/{later['turn_id']}")['answer']
        assert (answer['status'], answer['reason'], answer['findings']) == ('blocked', 'model_route_unavailable', [])
        assert read(client, f"/answers/{later['answer_id']}/enrichments?synthetic=true")['gap'] is None
        assert len(journey.app.tasks.list(MARKETER)) == 1
