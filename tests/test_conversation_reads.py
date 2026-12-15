"""S15 reads CR1-CR4: pages, turn states, the answer projection, governed source values and tamper rows (AC3, AC7, AC8, AC12).

SQL appears only in the tamper rows (E26, E108), the clock rows (E45) and the stored-date rows (E41, E82).
"""

from datetime import UTC, datetime, timedelta

import pytest

from smi_assistant import KnowledgeAssistant
from smi_assistant.conversations import TURN_STATES, turn_state
from smi_ingestion.contracts import SourcePolicy

from conversation_support import MARKETER, Journey, published, reason, rid, settings
from decisions_support import snapshot

pytestmark = pytest.mark.clock_sensitive

NOW = datetime(2026, 12, 1, tzinfo=UTC)
UNREADABLE = {'state': 'unreadable', 'code': 'k1_value_unreadable'}
ANSWER_KEYS = {'answer_id', 'status', 'reason', 'usable', 'limitation', 'limits', 'findings', 'finding_count', 'findings_truncated',
               'withheld_reason', 'missing_information', 'query_result_id', 'scope_digest', 'scope_compiler', 'input_support_ids',
               'input_support_count', 'input_support_truncated', 'selected_support_ids', 'method_version', 'schema_version', 'model',
               'model_version', 'context_digest', 'operation_id', 'recorded_at', 'finished_at', 'answer_basis', 'requested_by'}
LOG_KEYS = {'conversation_id', 'state', 'title', 'include_synthetic', 'head', 'created_at', 'last_activity_at', 'expires_at', 'draft', 'turns',
            'turn_count', 'next_cursor'}


# AC7 turn states.

@pytest.mark.parametrize(('answer', 'expected'), [
    ({'status': 'in_progress', 'recorded_at': NOW - timedelta(seconds=119)}, 'preparing'),
    ({'status': 'in_progress', 'recorded_at': NOW - timedelta(seconds=120)}, 'preparing'),
    ({'status': 'in_progress', 'recorded_at': NOW - timedelta(seconds=121)}, 'interrupted'),
    ({'status': 'transport_uncertain'}, 'interrupted'),
    ({'status': 'succeeded', 'usable': True, 'limitation': 'bounded_support', 'limits': []}, 'complete'),
    ({'status': 'succeeded', 'usable': True, 'limitation': 'bounded_support', 'limits': ['model_input_fact_limit_reached']}, 'partial'),
    ({'status': 'succeeded', 'usable': True, 'limitation': 'missing_information', 'limits': []}, 'partial'),
    ({'status': 'succeeded', 'usable': False, 'limitation': None, 'limits': []}, 'unavailable'),
    ({'status': 'empty'}, 'partial'),
    ({'status': 'invalid'}, 'invalid'),
    ({'status': 'incomplete'}, 'invalid'),
    ({'status': 'blocked'}, 'unavailable'),
    ({'status': 'meter_failure'}, 'unavailable'),
    ({'status': 'stale'}, 'unavailable'),
    ({'status': 'other_status'}, 'unavailable'),
    ('unreadable_answer', 'unavailable'),
])
def test_e36_turn_state_maps_each_answer_status(answer, expected):
    assert turn_state({'cancelled_at': None, 'preparation_started_at': NOW - timedelta(hours=1)}, answer, NOW) == expected
    assert expected in TURN_STATES


def test_e36_turn_state_without_an_answer_row():
    assert turn_state({'cancelled_at': None, 'preparation_started_at': None}, None, NOW) == 'accepted'
    assert turn_state({'cancelled_at': NOW, 'preparation_started_at': None}, None, NOW) == 'cancelled'
    assert turn_state({'cancelled_at': None, 'preparation_started_at': NOW - timedelta(seconds=119)}, None, NOW) == 'preparing'
    assert turn_state({'cancelled_at': None, 'preparation_started_at': NOW - timedelta(seconds=121)}, None, NOW) == 'interrupted'
    assert TURN_STATES == ('accepted', 'cancelled', 'preparing', 'interrupted', 'complete', 'partial', 'invalid', 'unavailable')


def test_e37_e45_e57_e68_cr2_and_cr3_give_one_state_in_database_time(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    states = {}
    accepted = journey.turn(conversation_id, 'Aster accepted', 0)
    cancelled = journey.turn(conversation_id, 'Aster cancelled', 1)
    journey.cancel(cancelled)
    answered, answer_id = journey.answered(conversation_id, 'Aster answered', 2)
    states[accepted], states[cancelled] = 'accepted', 'cancelled'
    for seconds, expected in ((119, 'preparing'), (121, 'interrupted')):
        journey.sql("UPDATE knowledge_answers SET status = 'in_progress', finished_at = NULL, recorded_at = now() - make_interval(secs => %s) "
                    'WHERE id = %s', (seconds, answer_id))
        log_state = [t['state'] for t in journey.log(conversation_id)['turns'] if t['turn_id'] == answered][0]
        data = journey.sources(answered)[1]['data']
        assert log_state == data['state'] == expected
        # E57 and E68: the claim reads as the answer owner reads it, with no finding and no selection.
        read = KnowledgeAssistant(journey.db).read(answer_id, MARKETER)
        assert data['answer']['status'] == read['status'] == 'in_progress' and data['answer']['findings'] == []
        assert data['answer']['input_support_ids'] == read['input_support_ids'] and data['answer']['selected_support_ids'] == []
    for status in ('empty', 'invalid', 'incomplete', 'blocked', 'meter_failure', 'transport_uncertain', 'stale', 'other_status', 'succeeded'):
        journey.sql('UPDATE knowledge_answers SET status = %s, finished_at = now() WHERE id = %s', (status, answer_id))
        log_state = [t['state'] for t in journey.log(conversation_id)['turns'] if t['turn_id'] == answered][0]
        assert log_state == journey.sources(answered)[1]['data']['state'], status
    for turn_id, expected in states.items():
        assert [t['state'] for t in journey.log(conversation_id)['turns'] if t['turn_id'] == turn_id][0] == expected
        assert journey.sources(turn_id)[1]['data']['state'] == expected


# AC8 pages and cursors.

def test_e11_e21_cr2_pages_cover_every_turn_once(stack):
    journey = Journey(stack, storage=settings(max_context_turns=0))
    conversation_id = journey.conversation()
    for head in range(45):
        journey.turn(conversation_id, f'turn {head + 1}', head)
    pages, query = [], '?limit=20'
    while True:
        log = journey.log(conversation_id, query)
        ordinals = [turn['ordinal'] for turn in log['turns']]
        assert ordinals == sorted(ordinals) and log['turn_count'] == (45 if not pages else 46)
        pages.append(ordinals)
        if log['next_cursor'] is None:
            break
        assert log['next_cursor'] == str(ordinals[0])
        query = f"?limit=20&before={log['next_cursor']}"
        if len(pages) == 1:
            # E21: a new send between pages does not change the next page.
            journey.turn(conversation_id, 'turn 46', 45)
    assert [len(page) for page in pages] == [20, 20, 5]
    every = [ordinal for page in pages for ordinal in page]
    assert sorted(every) == list(range(1, 46)) and len(every) == len(set(every))
    for value in ('0', '502', '9' * 4300, '-1', '01', 'x'):
        status, body = journey.api.get(f'/conversations/{conversation_id}?before={value}')
        assert (status, reason(body)) == (400, ('invalid_request', 'invalid_conversation_cursor')), value
    for query in ('?limit=0', '?limit=21', '?limit=99999999999999999999', '?limit=1&limit=2', '?other=1'):
        assert reason(journey.api.get(f'/conversations/{conversation_id}{query}')[1]) == ('invalid_request', None), query


def test_e12_e21_e28_cr1_pages_newest_first_and_refuses_a_removed_cursor(stack):
    journey = Journey(stack)
    created = [journey.conversation(title=f'conversation {index}') for index in range(55)]
    seen, query, sizes = [], '?limit=20', []
    while True:
        status, body = journey.api.get('/conversations' + query)
        assert status == 200, body
        page = body['data']
        sizes.append(len(page['conversations']))
        seen += [item['conversation_id'] for item in page['conversations']]
        if page['next_cursor'] is None:
            break
        query = f"?limit=20&cursor={page['next_cursor']}"
    assert sizes == [20, 20, 15] and seen == list(reversed(created))
    first = journey.api.get('/conversations?limit=20')[1]['data']
    journey.delete(first['next_cursor'])
    assert reason(journey.api.get(f"/conversations?cursor={first['next_cursor']}")[1]) == ('invalid_request', 'invalid_conversation_cursor')
    assert reason(journey.api.get('/conversations?limit=99999999999999999999')[1]) == ('invalid_request', None)
    assert reason(journey.api.get('/conversations?limit=51')[1]) == ('invalid_request', None)
    assert reason(journey.api.get(f'/conversations?cursor={rid()}')[1]) == ('invalid_request', 'invalid_conversation_cursor')


def test_ac3_cr1_items_hold_the_first_input_cut_and_the_draft_state(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation(title='Aster')
    journey.turn(conversation_id, '한' * 300, 0)
    journey.save(conversation_id, 'note', 0)
    item = journey.api.get('/conversations')[1]['data']['conversations'][0]
    assert item['first_input'] == '한' * 200 and item['draft_state'] == 'saved' and item['head'] == 1 and item['title'] == 'Aster'
    assert set(item) == {'conversation_id', 'title', 'first_input', 'include_synthetic', 'head', 'created_at', 'last_activity_at', 'expires_at',
                         'draft_state'}


# AC8 sources, answers and policy loss.

def test_e83_e101_cr3_is_source_free_for_each_state_without_findings(stack):
    journey = Journey(stack, storage=settings(max_context_turns=10))
    conversation_id = journey.conversation()
    accepted = journey.turn(conversation_id, 'no support here', 0)
    cancelled = journey.turn(conversation_id, 'cancel me', 1)
    journey.cancel(cancelled)
    _, empty_answer = journey.answered(conversation_id, 'nothing published', 2)
    for turn_id in (accepted, cancelled):
        status, body = journey.sources(turn_id)
        assert status == 200 and body['content_state'] == 'source_free' and body['data']['answer'] is None
        assert body['data']['input'] and body['data']['context'] is not None and body['data']['accepted_at']
    turn_id = journey.log(conversation_id)['turns'][-1]['turn_id']
    body = journey.sources(turn_id)[1]
    assert body['content_state'] == 'source_free' and body['data']['answer']['findings'] == []
    assert body['data']['answer']['status'] == 'empty' and set(body['data']['answer']) == ANSWER_KEYS
    # E101: the stored acceptance bounds stay after a restart with other settings.
    journey.restart(settings(max_context_turns=2, max_context_bytes=100))
    context = journey.sources(turn_id)[1]['data']['context']
    assert (context['max_turns'], context['max_bytes'], len(context['members'])) == (10, 16_384, 2)
    del empty_answer


def test_e64_e84_e12_governed_answers_compose_every_actual_input(stack):
    journey = Journey(stack)
    deadline = datetime.now(UTC) + timedelta(minutes=10)
    _, kept = published(stack, 'account-1', 'Aster skincare')
    _, expiring = published(stack, 'account-2', 'Aster cushion', policy=SourcePolicy('local-test', True, True, True, expires_at=deadline))
    conversation_id = journey.conversation()
    first_turn, first_answer = journey.answered(conversation_id, 'Aster skincare', 0)
    status, body = journey.sources(first_turn)
    answer = body['data']['answer']
    assert status == 200 and body['content_state'] == 'governed' and answer['findings'], body
    assert len(answer['input_support_ids']) == answer['input_support_count'] >= 2 and not answer['input_support_truncated']
    assert set(answer['selected_support_ids']) < set(answer['input_support_ids'])
    # E84: the deadline is at or before the earliest expiry of every input, selected or not.
    assert datetime.fromisoformat(body['display_valid_until']) <= deadline
    standalone = journey.api.get(f'/answers/{first_answer}')[1]
    assert standalone['content_state'] == 'governed' and datetime.fromisoformat(standalone['display_valid_until']) <= deadline
    assert standalone['data']['turn'] == {'conversation_id': conversation_id, 'turn_id': first_turn}
    # E64: withdraw an unselected input; the turn keeps its input, context, IDs and dates, and no body holds the withdrawn text.
    selected = answer['findings'][0]['observation_id']
    withdrawn = expiring if selected != expiring.id else kept
    journey.stack[1].revoke(withdrawn.id)
    status, body = journey.sources(first_turn)
    data = body['data']
    assert status == 200 and body['content_state'] == 'source_free' and data['state'] == 'unavailable'
    assert data['answer']['findings'] == [] and data['answer']['withheld_reason'] == 'answer_source_withdrawn'
    assert data['input'] == 'Aster skincare' and data['answer']['input_support_ids'] == answer['input_support_ids']
    withdrawn_text = 'Aster cushion' if withdrawn is expiring else 'Aster skincare'
    for document in (body, journey.api.get(f'/answers/{first_answer}')[1], journey.api.get(f'/conversations/{conversation_id}')[1]):
        assert withdrawn_text not in str(document) or withdrawn_text == 'Aster skincare' and 'Aster skincare' in data['input']


def test_e17_e86_synthetic_conversations_read_their_answers_with_synthetic_visibility(stack):
    journey = Journey(stack)
    published(stack, 'synthetic-1', 'Aster synthetic', synthetic=True)
    conversation_id = journey.conversation(synthetic=True)
    turn_id, answer_id = journey.answered(conversation_id, 'Aster synthetic', 0)
    status, body = journey.sources(turn_id)
    assert status == 200 and body['data']['answer']['findings'], body
    assert journey.api.get(f'/answers/{answer_id}?synthetic=true')[0] == 200
    assert reason(journey.api.get(f'/answers/{answer_id}')[1]) == ('invalid_request', 'synthetic_evidence_excluded')
    assert journey.api.get(f'/answers/{answer_id}?synthetic=true')[1]['data']['include_synthetic'] is True


def test_e55_a_legacy_answer_has_no_turn_and_is_visible_to_every_human(stack):
    journey = Journey(stack)
    journey.publish()
    legacy = journey.assistant.ask('Aster', MARKETER, request_id='legacy-question')
    before = journey.count('assistant_conversations')
    data = journey.api.get(f"/answers/{legacy['answer_id']}")[1]['data']
    assert data['turn'] is None and data['question'] == 'Aster' and data['question_state'] == 'kept'
    other = journey.restart(actor_id='other')
    assert other.api.get(f"/answers/{legacy['answer_id']}")[1]['data']['turn'] is None
    assert journey.count('assistant_conversations') == before
    assert reason(journey.api.get('/answers/not-a-uuid')[1]) == ('invalid_request', None)
    assert reason(journey.api.get(f'/answers/{rid()}')[1]) == ('not_found', 'knowledge_answer_not_found')


def test_e44_e41_e82_reads_of_removed_and_expired_conversations_hold_no_human_text_and_write_nothing(stack):
    journey = Journey(stack)
    journey.publish()
    kept, deleted, expired = (journey.conversation(title=t) for t in ('kept title', 'deleted title', 'expired title'))
    journey.answered(kept, 'Aster kept', 0)
    journey.answered(deleted, 'Aster deleted', 0)
    expired_turn, expired_answer = journey.answered(expired, 'Aster expired', 0)
    journey.save(expired, 'expired draft', 0)
    journey.delete(deleted)
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (expired,))
    before = snapshot(journey.db)
    logs = {cid: journey.log(cid) for cid in (kept, deleted, expired)}
    assert {cid: set(log) for cid, log in logs.items()} == {cid: LOG_KEYS for cid in logs}
    for cid, state in ((deleted, 'deleted'), (expired, 'expired')):
        log = logs[cid]
        assert (log['state'], log['title'], log['draft'], log['turns'], log['turn_count'], log['next_cursor']) == (state, None, None, [], 0, None)
    turn = journey.sources(expired_turn)[1]['data']
    assert turn['input'] is None and all(member['input'] is None for member in turn['context']['members'])
    assert journey.api.get(f'/answers/{expired_answer}')[1]['data']['question'] is None
    assert reason(journey.api.get(f'/conversations?cursor={expired}')[1]) == ('invalid_request', 'invalid_conversation_cursor')
    assert [item['conversation_id'] for item in journey.api.get('/conversations')[1]['data']['conversations']] == [kept]
    assert snapshot(journey.db) == before


def test_e26_damaged_answer_values_read_as_unreadable(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    turn_id, answer_id = journey.answered(conversation_id, 'Aster', 0)
    state = journey.log(conversation_id)['turns'][0]['state']
    damaged = {'model_version': '9' * 5000, 'scope_compiler': '1' + '0' * 400, 'method_version': '1e400'}
    for key, number in damaged.items():
        journey.sql('UPDATE knowledge_answers SET configuration = jsonb_set(configuration, %s::text[], %s::jsonb) WHERE id = %s',
                    ([key], number, answer_id))
    journey.sql("UPDATE knowledge_answers SET usage = ('-1' || repeat('0', 400))::jsonb, "
                "configuration = jsonb_set(configuration, '{scope_digest}', '[]'::jsonb) WHERE id = %s", (answer_id,))
    for body in (journey.sources(turn_id)[1], journey.api.get(f'/answers/{answer_id}')[1]):
        answer = body['data']['answer'] if 'answer' in body['data'] else body['data']
        for key in (*damaged, 'scope_digest'):
            assert answer[key] == UNREADABLE, key
        assert answer['schema_version'] == 'exact-support-selection-v1'
    assert journey.log(conversation_id)['turns'][0]['state'] == state
    # The control: a 4,300-digit integer and depth 5,000 read; depth 10,000 makes the configuration unreadable.
    journey.sql("UPDATE knowledge_answers SET configuration = jsonb_set(configuration, '{model_version}', %s::jsonb) WHERE id = %s",
                ('9' * 4300, answer_id))
    assert journey.sources(turn_id)[1]['data']['answer']['model_version'] == UNREADABLE
    journey.sql("UPDATE knowledge_answers SET configuration = jsonb_set(configuration, '{model_version}', %s::jsonb) WHERE id = %s",
                ('[' * 5000 + ']' * 5000, answer_id))
    assert journey.sources(turn_id)[0] == 200
    journey.sql("UPDATE knowledge_answers SET configuration = jsonb_set(configuration, '{model_version}', %s::jsonb) WHERE id = %s",
                ('[' * 10000 + ']' * 10000, answer_id))
    status, body = journey.sources(turn_id)
    assert status == 200 and body['data']['answer']['scope_digest'] == UNREADABLE


def test_e108_damaged_conversation_values_read_as_unreadable_and_commands_refuse(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation(title='Aster')
    turn_id = journey.turn(conversation_id, 'Aster', 0)
    journey.sql("UPDATE assistant_conversations SET expires_at = 'infinity', head = -1 WHERE id = %s", (conversation_id,))
    journey.sql("UPDATE conversation_turns SET accepted_at = '10000-01-01 00:00+00' WHERE id = %s", (turn_id,))
    journey.sql('UPDATE conversation_drafts SET version = 2147483647 WHERE conversation_id = %s', (conversation_id,))
    before = snapshot(journey.db)
    status, body = journey.api.get('/conversations')
    assert status == 200 and body['data']['conversations'][0]['head'] == UNREADABLE
    log = journey.log(conversation_id)
    assert log['head'] == UNREADABLE and log['turns'][0]['accepted_at'] == UNREADABLE
    assert journey.sources(turn_id)[1]['data']['accepted_at'] == UNREADABLE
    assert reason(journey.send(conversation_id, 'Birch', 1)[1]) == ('conflict', 'conversation_state_unreadable')
    assert reason(journey.save(conversation_id, 'note', 0)[1]) == ('conflict', 'conversation_state_unreadable')
    assert journey.send(conversation_id, 'Birch', 1)[1]['error']['retry_kind'] == 'operator-reconciliation'
    assert snapshot(journey.db) == before


def test_e16_e78_storage_off_keeps_cr4_and_refuses_every_other_route(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    turn_id, answer_id = journey.answered(conversation_id, 'Aster', 0)
    legacy = journey.assistant.ask('Aster', MARKETER, request_id='legacy')['answer_id']
    for storage in (None, settings(enabled=False)):
        journey.restart(storage)
        before = snapshot(journey.db)
        assert journey.api.get(f'/answers/{answer_id}')[0] == 200 and journey.api.get(f'/answers/{legacy}')[0] == 200
        refusals = [journey.api.get('/conversations'), journey.api.get(f'/conversations/{conversation_id}'), journey.sources(turn_id),
                    journey.create(), journey.send(conversation_id, 'x', 1), journey.prepare(turn_id), journey.cancel(turn_id),
                    journey.save(conversation_id, 'x', 0), journey.delete(conversation_id)]
        for status, body in refusals:
            assert (status, reason(body)) == (503, ('configuration_required', 'conversation_persistence_disabled'))
        assert snapshot(journey.db) == before
