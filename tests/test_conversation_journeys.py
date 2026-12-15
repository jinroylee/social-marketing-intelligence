"""S15 owner journeys across conversations: scope stability, the S14 journey under deletion, refusals and bounds.

E10 and E65 (AC11): the question alone sets the scope; the context and later publications do not change it.
E18 (AC10): a deletion keeps the S14 journey, its task and the cost rows. E42 (AC3-AC10): a refusal writes no row.
E100 (AC5, G26): the context can push the answer input past 131,072 bytes; then no model call and no cost row.
Every fixture comes from ``Conversations``, ``KnowledgeAssistant.ask`` and the fixture publications (E59).
"""

from __future__ import annotations

from dataclasses import replace
import uuid

import pytest

from conversation_support import Journey, published, reason, rid, settings
from decisions_support import snapshot

pytestmark = pytest.mark.clock_sensitive

QUESTION = 'Aster cushion shade'
# 20 facts (the member limit) of U+0001 values: JSON writes each as six bytes, so the answer input without context is
# between 131,072 - 16,384 and 131,072 bytes (the control turn checks it).
WORST = '\x01'
FACT_CODE_POINTS = 430


def answer_of(journey, turn_id):
    status, body = journey.api.get(f'/conversation-turns/{turn_id}')
    assert status == 200, body
    return body['data']


def test_e10_the_same_question_has_one_scope_at_any_ordinal(stack):
    journey = Journey(stack)
    journey.publish('account-1', 'Aster cushion shade guide')
    journey.publish('account-2', 'Birch toner')
    first = journey.conversation()
    a = journey.answered(first, QUESTION, 0)[0]
    second = journey.conversation()
    journey.answered(second, 'Birch toner price', 0)
    b = journey.answered(second, QUESTION, 1)[0]
    third = journey.conversation()
    for head, text in enumerate(('Birch toner price', 'What about stock?', 'And the launch date?')):
        journey.answered(third, text, head)
    c = journey.answered(third, QUESTION, 3)[0]
    answers = [answer_of(journey, turn)['answer'] for turn in (a, b, c)]
    assert len({answer['scope_digest'] for answer in answers}) == 1 and answers[0]['scope_digest']
    assert len({tuple(sorted(answer['input_support_ids'])) for answer in answers}) == 1 and answers[0]['input_support_ids']
    assert [len(answer_of(journey, turn)['context']['members']) for turn in (a, b, c)] == [0, 1, 3]
    # Near-miss control: another question has another scope.
    assert answer_of(journey, journey.answered(first, 'Birch toner price', 1)[0])['answer']['scope_digest'] != answers[0]['scope_digest']


def test_e65_two_questions_select_from_their_own_inputs_and_later_publications_change_nothing(stack):
    journey = Journey(stack)
    for index in range(60):
        journey.publish(f'aster-{index}', f'Aster cushion shade range {index}')
        journey.publish(f'hero-{index}', f'Hero lipstick launch Japan {index}')
    conversation_id = journey.conversation()
    first = journey.answered(conversation_id, 'Aster cushion shade range', 0)[0]
    second = journey.answered(conversation_id, 'Hero lipstick launch Japan', 1)[0]
    before = [answer_of(journey, turn)['answer'] for turn in (first, second)]
    selected = [{finding['support_id'] for finding in answer['findings']} for answer in before]
    assert selected[0] and selected[1] and selected[0] != selected[1]
    for answer, chosen in zip(before, selected, strict=True):
        assert chosen <= set(answer['input_support_ids'])
    journey.publish('aster-late', 'Aster cushion shade range late')
    after = [answer_of(journey, turn)['answer'] for turn in (first, second)]
    for old, new in zip(before, after, strict=True):
        assert (new['query_result_id'], new['input_support_ids'], new['scope_digest']) == (old['query_result_id'], old['input_support_ids'], old['scope_digest'])


def test_e18_deletion_keeps_the_s14_journey_task_and_cost_rows(stack, tmp_path):
    from test_keyword_discovery import discovery_setup
    from test_research_commands import approve, enrich, submit
    tasks, _, _ = discovery_setup(stack, tmp_path)
    journey = Journey(stack, offline_route=tasks.route)
    journey.app.enrichment.migrate()
    conversation_id = journey.conversation()
    turn_id = journey.turn(conversation_id, 'Which sunscreen reviews are known?', 0)
    assert journey.prepare(turn_id)[1]['data']['status'] == 'prepared'
    answer = answer_of(journey, turn_id)['answer']
    assert answer['status'] == 'empty' and journey.model.calls == []
    status, body = enrich(journey.api, answer['answer_id'], synthetic=None)
    assert status == 200 and body['receipt']['status'] == 'saved', body
    receipt = body['receipt']
    status, approved = approve(journey.api, receipt['proposal_id'], receipt['scope_digest'])
    assert status == 200, approved
    status, submitted = submit(journey.api, receipt['proposal_id'], receipt['scope_digest'], approved['receipt']['approval_id'])
    assert status == 200 and submitted['receipt']['task_id'], submitted
    paths = (f"/answers/{answer['answer_id']}/enrichments", f"/assistant-enrichments/{receipt['journey_id']}")
    reads = {path: journey.api.get(path)[1]['data'] for path in paths}
    counts = 'SELECT (SELECT count(*) FROM acquisition_tasks) AS tasks, (SELECT count(*) FROM cost_operations) AS costs, ' \
             '(SELECT count(*) FROM assistant_enrichment_requests) AS requests'
    rows = journey.sql(counts)
    assert rows[0]['tasks'] == 1
    assert journey.delete(conversation_id)[1]['data']['status'] == 'deleted'
    for path in paths:
        status, body = journey.api.get(path)
        assert status == 200 and body['data'] == reads[path]
    data = journey.api.get(f"/answers/{answer['answer_id']}")[1]['data']
    assert (data['question'], data['question_state']) == (None, 'removed')
    assert journey.sql(counts) == rows


def test_e42_each_refusal_writes_no_row(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    turn_id = journey.turn(conversation_id, 'Aster', 0)
    journey.save(conversation_id, 'note', 0)
    cancelled = journey.turn(conversation_id, 'Birch', 1)
    journey.cancel(cancelled)
    deleted = journey.conversation()
    journey.delete(deleted)
    before = snapshot(journey.db)
    calls = len(journey.model.calls)
    refusals = [
        (journey.create(title='x' * 121), ('invalid_request', 'invalid_conversation_title')),
        (journey.api.post('/conversations', {'request_id': rid(), 'payload': {'title': None, 'actor_id': 'x'}}), ('invalid_request', None)),
        (journey.send(conversation_id, '', 2), ('invalid_request', 'invalid_conversation_input')),
        (journey.send(conversation_id, 'Aster', 1), ('conflict', 'conversation_head_conflict')),
        (journey.send(deleted, 'Aster', 0), ('conflict', 'conversation_deleted')),
        (journey.send(str(uuid.uuid4()), 'Aster', 0), ('not_found', 'conversation_not_found')),
        (journey.prepare(cancelled), ('conflict', 'conversation_turn_cancelled')),
        (journey.prepare(str(uuid.uuid4())), ('not_found', 'conversation_turn_not_found')),
        (journey.save(conversation_id, 'x', 0), ('conflict', 'conversation_draft_conflict')),
        (journey.save(conversation_id, '\x00', 1), ('invalid_request', 'invalid_conversation_draft')),
        (journey.delete(conversation_id, confirmed=False), ('invalid_request', 'deletion_confirmation_required')),
        (journey.delete(deleted), ('conflict', 'conversation_deleted')),
    ]
    for (status, body), expected in refusals:
        assert status >= 400 and reason(body) == expected, body
    assert snapshot(journey.db) == before and len(journey.model.calls) == calls
    del turn_id


def test_e100_context_past_the_answer_input_bound_blocks_before_any_model_call(stack):
    journey = Journey(stack)
    journey.assistant.model_route = replace(journey.assistant.model_route, max_request_bytes=1_000_000, max_input_tokens=1_000_000)
    journey.restart(settings(max_context_turns=10, max_context_bytes=16_384))
    for index in range(20):
        published(stack, f'account-{index}', 'Aster ' + WORST * FACT_CODE_POINTS)
    control = journey.conversation()
    journey.answered(control, 'Aster', 0)
    size = len(journey.model.calls[-1]['input'][0]['content'][0]['text'].encode())
    assert 131_072 - 16_384 < size <= 131_072, size
    conversation_id = journey.conversation()
    for head in range(4):
        journey.turn(conversation_id, 'Aster ' + 'q' * 3_990, head)
    turn_id = journey.turn(conversation_id, 'Aster', 4)
    calls, operations = len(journey.model.calls), journey.count('cost_operations')
    status, body = journey.prepare(turn_id)
    assert status == 200 and body['data']['state'] == 'unavailable', body
    data = answer_of(journey, turn_id)
    assert (data['state'], data['answer']['status'], data['answer']['reason']) == ('unavailable', 'blocked', 'answer_context_bound_exceeded')
    assert (len(journey.model.calls), journey.count('cost_operations')) == (calls, operations)
    assert [member['disposition'] for member in data['context']['members']] == ['included'] * 4
