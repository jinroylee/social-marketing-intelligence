"""S15 conversation commands and owner rules over PostgreSQL with the simulated model (AC1, AC3-AC7, AC9, AC11, AC16).

Expected scopes come from a standalone ``KnowledgeAssistant.ask`` of the same question (an
independent producer, row E60); context items and digests are stated as literals.
"""

import hashlib
import json

import pytest

from smi_assistant import KnowledgeAssistant
from smi_assistant.context import ContextItem, QuestionContext, context_digest
from smi_ingestion.evidence import EvidenceError

from conversation_support import (AUTOMATION, MARKETER, OTHER, Barrier, Journey, lock_seam, model_inputs, owner_rows, reason, rid, settings,
                                  together)
from decisions_support import snapshot

pytestmark = pytest.mark.clock_sensitive


def item_bytes(ordinal, question, answer_id=None) -> int:
    """The canonical item length, written out independently of ``ContextItem`` (contract definition)."""
    return len(json.dumps({'answer_id': answer_id, 'ordinal': ordinal, 'question': question}, ensure_ascii=False, sort_keys=True,
                          separators=(',', ':')).encode('utf-8'))


#: The most bytes that an answer ID adds to an item without one: a quoted canonical UUID (38 bytes) in place of ``null`` (4).
RESERVE = 34


def filler(ordinal, size) -> str:
    """An ASCII question whose item (no answer) is exactly ``size`` bytes."""
    return 'q' * (size - item_bytes(ordinal, ''))


def scope_of(journey, answer_id):
    return KnowledgeAssistant(journey.db).read(answer_id, MARKETER)['configuration']


def standalone(journey, question):
    """The pinned scope of a standalone ask of ``question`` without context (the independent producer of E01-E08)."""
    found = journey.assistant.ask(question, MARKETER, request_id='standalone-' + rid())
    return found['configuration']


def members(journey, turn_id):
    return journey.sources(turn_id)[1]['data']['context']['members']


# AC3 create.

def test_e52_ac3_create_replay_is_duplicate_and_a_changed_body_conflicts(stack, monkeypatch):
    journey = Journey(stack)
    request = rid()
    first = journey.create(title='Aster', request_id=request)[1]['data']
    assert first['status'] == 'created' and first['head'] == 0 and first['draft_version'] == 0
    again = journey.create(title='Aster', request_id=request)[1]['data']
    assert again['status'] == 'duplicate' and again['conversation_id'] == first['conversation_id']
    assert reason(journey.create(title='Birch', request_id=request)[1]) == ('conflict', 'conversation_request_conflict')
    assert reason(journey.create(title='Aster', synthetic=True, request_id=request)[1]) == ('conflict', 'conversation_request_conflict')
    # E52: two creates with one request ID released together make one conversation.
    shared, barrier = rid(), Barrier()
    with lock_seam(monkeypatch, barrier):
        from smi_assistant.conversations.store import Conversations
        original = Conversations._request_lock

        def held(self, connection, command, request_id):
            barrier.wait()
            return original(self, connection, command, request_id)
        monkeypatch.setattr(Conversations, '_request_lock', held)
        results = together(lambda: journey.owner.create(MARKETER, request_id=shared), lambda: journey.owner.create(MARKETER, request_id=shared))
    assert sorted(r['status'] for r in results) == ['created', 'duplicate']
    assert results[0]['conversation_id'] == results[1]['conversation_id']
    assert journey.sql("SELECT count(*) AS n FROM assistant_conversations WHERE request_id = %s", ('k1:create:' + shared,))[0]['n'] == 1


def test_e13_e24_e27_e103_ac3_title_and_synthetic_bounds(stack):
    journey = Journey(stack)
    before = owner_rows(journey.db)
    for title, expected in (('x' * 121, 'invalid_conversation_title'), ('   ', 'invalid_conversation_title'), ('​', 'invalid_conversation_title'),
                            ('a\x00b', 'invalid_conversation_title'), (42, 'invalid_conversation_title')):
        assert reason(journey.create(title=title)[1]) == ('invalid_request', expected), title
    assert reason(journey.create(synthetic='false')[1]) == ('invalid_request', 'invalid_conversation_request')
    surrogate = journey.api.post('/conversations', raw=('{"request_id":"' + rid() + '","payload":{"title":"\\ud800"}}').encode())
    assert reason(surrogate[1]) == ('invalid_request', 'invalid_conversation_title')
    assert owner_rows(journey.db) == before
    # E27: 120 code points of a 4-byte character are kept exactly; the receipt holds no human text.
    title = '𝔸' * 120
    status, body = journey.create(title=title)
    assert status == 200 and title not in json.dumps(body, ensure_ascii=False)
    assert journey.log(body['data']['conversation_id'])['title'] == title


# AC4 send.

def test_e01_e03_e04_e05_e06_e27_inputs_are_stored_exactly_and_pin_the_standalone_scope(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    inputs = ['Aster는 새 제품?', 'Asterの新作', '新作Aster', 'Café', 'Café', 'ＡＳＴＥＲ', 'STRASSE', 'İstanbul', '新', '新는',
              '한' * 1333 + 'a']
    answers = []
    for head, text in enumerate(inputs):
        answers.append(journey.answered(conversation_id, text, head)[1])
    log = journey.log(conversation_id, '?limit=20')
    assert [turn['input'] for turn in log['turns']] == inputs
    # E03: the member item bytes of turn 4 (NFC) seen from turn 5 equal the canonical length of its item.
    member = [m for m in members(journey, log['turns'][4]['turn_id']) if m['ordinal'] == 4][0]
    assert member['item_bytes'] == item_bytes(4, 'Café', member['answer_id'])
    for text, answer_id in zip(inputs, answers, strict=True):
        pinned, alone = scope_of(journey, answer_id), standalone(journey, text)
        assert {k: pinned[k] for k in ('scope_digest', 'scope_compiler', 'catalog_contexts')} == {
            k: alone[k] for k in ('scope_digest', 'scope_compiler', 'catalog_contexts')}, text


def test_e07_e13_e24_e39_e97_input_bounds_refuse_before_any_row(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    before = owner_rows(journey.db)
    refused = ['', '   ', '\n\n', '﻿', '\u0085', '\u001c', '​', 'a' * 4001, '한' * 1333 + 'ab', 'a\x00b', 42, None]
    for text in refused:
        assert reason(journey.send(conversation_id, text, 0)[1]) == ('invalid_request', 'invalid_conversation_input'), repr(text)
    lone = ('{"request_id":"' + rid() + '","expected_head":0,"payload":{"input":"\\ud800","draft_version":null}}').encode()
    assert reason(journey.api.post(f'/conversations/{conversation_id}/turns', raw=lone)[1]) == ('invalid_request', 'invalid_conversation_input')
    assert owner_rows(journey.db) == before
    for head, text in enumerate(['!!!', '🙂', 'a﻿', 'a' * 4000, '한' * 1333 + 'a']):
        assert journey.send(conversation_id, text, head)[1]['data']['status'] == 'accepted', text


def test_e22_e23_e103_k1_body_errors_have_the_reason_of_their_key(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    path = f'/conversations/{conversation_id}/turns'
    before = owner_rows(journey.db)

    def sent(document):
        return reason(journey.api.post(path, document)[1])
    base = {'request_id': rid(), 'expected_head': 0, 'payload': {'input': 'Aster', 'draft_version': None}}
    assert sent({k: v for k, v in base.items() if k != 'expected_head'}) == ('invalid_request', 'invalid_conversation_head')
    assert sent({**base, 'payload': {'input': 'Aster', 'draft_version': None, 'scope': 'x'}}) == ('invalid_request', 'invalid_conversation_request')
    assert sent({**base, 'payload': {'input': 42, 'draft_version': None}}) == ('invalid_request', 'invalid_conversation_input')
    assert sent({**base, 'actor': 'x'}) == ('invalid_request', None)
    assert sent({**base, 'target': None}) == ('invalid_request', 'invalid_conversation_request')
    duplicate = ('{"request_id":"' + rid() + '","expected_head":0,"payload":{"input":"a","input":"b","draft_version":null}}').encode()
    assert reason(journey.api.post(path, raw=duplicate)[1]) == ('invalid_request', None)
    for head in (-1, 2_147_483_648, int('9' * 4300), True, '1', None):
        assert sent({**base, 'expected_head': head}) == ('invalid_request', 'invalid_conversation_head'), head
    for version in (True, -1, '1', int('9' * 4300), 2_147_483_648):
        assert sent({**base, 'payload': {'input': 'Aster', 'draft_version': version}}) == ('invalid_request', 'invalid_conversation_draft'), version
    assert sent({**base, 'payload': {'input': 'Aster'}}) == ('invalid_request', 'invalid_conversation_request')
    draft = f'/conversations/{conversation_id}/draft'
    for head in (-1, 2_147_483_648, int('9' * 4300), True, '1'):
        assert reason(journey.api.post(draft, {'request_id': rid(), 'expected_head': head, 'payload': {'text': 'x'}})[1]) == (
            'invalid_request', 'invalid_conversation_draft'), head
    assert owner_rows(journey.db) == before
    # E103: `true` never matches draft version 1.
    journey.save(conversation_id, 'note', 0)
    assert sent({**base, 'payload': {'input': 'Aster', 'draft_version': True}}) == ('invalid_request', 'invalid_conversation_draft')


def test_e25_a_body_above_one_mebibyte_is_413_and_writes_nothing(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    before = owner_rows(journey.db)
    raw = json.dumps({'request_id': rid(), 'expected_head': 0, 'payload': {'input': 'a', 'draft_version': None, 'pad': 'x' * 1_048_577}}).encode()
    status, _ = journey.api.post(f'/conversations/{conversation_id}/turns', raw=raw[:1_048_577])
    assert status == 413 and owner_rows(journey.db) == before


def test_e13_e46_send_order_replay_conflict_and_turn_limit(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    for head in range(3):
        journey.turn(conversation_id, f'turn {head + 1}', head)
    request = rid()
    accepted = journey.send(conversation_id, 'Aster', 3, request_id=request)[1]['data']
    assert accepted['status'] == 'accepted' and accepted['head'] == 4
    for changed in ({'text': 'Birch', 'head': 3}, {'text': 'Aster', 'head': 2}, {'text': 'Aster', 'head': 3, 'draft_version': 0}):
        status, body = journey.send(conversation_id, changed['text'], changed['head'], draft_version=changed.get('draft_version'), request_id=request)
        assert (status, reason(body)) == (409, ('conflict', 'conversation_request_conflict')), changed
    journey.turn(conversation_id, 'turn 5', 4)
    assert reason(journey.send(conversation_id, 'Birch', 3, request_id=request)[1]) == ('conflict', 'conversation_request_conflict')
    replay = journey.send(conversation_id, 'Aster', 3, request_id=request)[1]['data']
    assert replay['status'] == 'duplicate' and replay['turn_id'] == accepted['turn_id']
    conflict = journey.send(conversation_id, 'stale', 3)[1]['error']
    assert (conflict['reason'], conflict['expected_head'], conflict['current_head']) == ('conversation_head_conflict', 3, 5)
    # E13: at head 500 the next send is refused with no row.
    journey.sql("UPDATE assistant_conversations SET head = 500 WHERE id = %s", (conversation_id,))
    before = owner_rows(journey.db)
    assert reason(journey.send(conversation_id, 'one more', 500)[1]) == ('conflict', 'conversation_turn_limit_reached')
    assert owner_rows(journey.db) == before


def test_e47_e104_request_identities_are_per_command_and_per_conversation(stack):
    journey = Journey(stack)
    shared = rid()
    first = journey.conversation(request_id=shared)
    second = journey.conversation()
    assert journey.send(first, 'Aster', 0, request_id=shared)[1]['data']['status'] == 'accepted'
    saved = journey.save(first, 'note', 0, request_id=shared)[1]['data']
    assert saved['status'] == 'saved' and saved['draft_version'] == 1
    replay = journey.save(first, 'note', 0, request_id=shared)[1]['data']
    assert replay['status'] == 'duplicate' and replay['draft_version'] == 1
    assert reason(journey.save(first, 'other', 0, request_id=shared)[1]) == ('conflict', 'conversation_request_conflict')
    before = owner_rows(journey.db)
    assert reason(journey.send(second, 'Aster', 0, request_id=shared)[1]) == ('conflict', 'conversation_request_conflict')
    assert reason(journey.save(second, 'note', 0, request_id=shared)[1]) == ('conflict', 'conversation_request_conflict')
    assert owner_rows(journey.db) == before
    deletion = rid()
    assert journey.delete(first, request_id=deletion)[1]['data']['status'] == 'deleted'
    before = owner_rows(journey.db)
    status, body = journey.delete(second, request_id=deletion)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_request_conflict')) and owner_rows(journey.db) == before
    rows = journey.sql("SELECT request_id FROM assistant_conversations WHERE id = %s", (first,))
    assert rows[0]['request_id'] == 'k1:create:' + shared


def test_e48_two_sends_at_one_head_give_one_turn_and_one_conflict(stack, monkeypatch):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    for head in range(3):
        journey.turn(conversation_id, f'turn {head + 1}', head)
    journey.save(conversation_id, 'draft', 0)
    barrier = Barrier()
    with lock_seam(monkeypatch, barrier):
        results = together(
            lambda: journey.owner.send(conversation_id, MARKETER, request_id='alpha', expected_head=3, input='Aster alpha', draft_version=1),
            lambda: journey.owner.send(conversation_id, MARKETER, request_id='beta', expected_head=3, input='Aster beta', draft_version=1))
    winners = [r for r in results if isinstance(r, dict)]
    losers = [r for r in results if isinstance(r, EvidenceError)]
    assert len(winners) == 1 and len(losers) == 1, results
    assert winners[0]['head'] == 4 and winners[0]['draft_version'] == 2
    assert (losers[0].code, losers[0].expected, losers[0].current) == ('conversation_head_conflict', 3, 4)
    assert journey.log(conversation_id)['draft']['version'] == 2
    request = 'alpha' if results[0] is winners[0] else 'beta'
    replay = journey.owner.send(conversation_id, MARKETER, request_id=request, expected_head=3, input='Aster ' + request, draft_version=1)
    assert replay['status'] == 'duplicate' and replay['turn_id'] == winners[0]['turn_id']
    journey.prepare(winners[0]['turn_id'])
    assert len(journey.model.calls) == 1


def test_ac4_e90_an_accepted_send_clears_the_draft_only_at_its_version(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    assert journey.save(conversation_id, 'Aster draft', 0)[1]['data']['draft_version'] == 1
    stale = journey.send(conversation_id, 'Aster draft', 0, draft_version=0)[1]['data']
    assert stale['draft_version'] == 1 and journey.log(conversation_id)['draft']['text'] == 'Aster draft'
    sent = journey.send(conversation_id, 'Aster again', 1, draft_version=1)[1]['data']
    assert sent['draft_version'] == 2
    draft = journey.log(conversation_id)['draft']
    assert (draft['state'], draft['text'], draft['version']) == ('empty', '', 2)
    assert journey.restart().log(conversation_id)['draft']['text'] == ''


# AC5 context.

def test_e09_e14_e99_context_window_and_byte_bound(stack):
    journey = Journey(stack, storage=settings(max_context_turns=2))
    first = journey.conversation()
    for head in range(5):
        journey.turn(first, f'turn {head + 1}', head)
    sixth = journey.turn(first, 'turn 6', 5)
    context = journey.sources(sixth)[1]['data']['context']
    assert [(m['ordinal'], m['disposition']) for m in context['members']] == [(5, 'included'), (4, 'included')]
    assert context['older_omitted_count'] == 3 and (context['max_turns'], context['max_bytes']) == (2, 16_384)
    journey.restart(settings(max_context_turns=3))
    for prior in (2, 3, 4):
        conversation_id = journey.conversation()
        for head in range(prior):
            journey.turn(conversation_id, f'turn {head + 1}', head)
        last = journey.turn(conversation_id, 'last', prior)
        context = journey.sources(last)[1]['data']['context']
        assert sum(m['disposition'] == 'included' for m in context['members']) == min(prior, 3)
        assert context['older_omitted_count'] == max(prior - 3, 0)
    for bound, sizes, expected in ((300, (120, 120, 120), ['included', 'included', 'omitted']), (240, (120, 120), ['included', 'included']),
                                   (300, (120, 400, 120), ['included', 'omitted', 'included']), (0, (120, 120), ['omitted', 'omitted'])):
        journey.restart(settings(max_context_bytes=bound))
        conversation_id = journey.conversation()
        ordinals = range(len(sizes), 0, -1)
        # S15-R1-C3: each size is the counted size at send time, the item bytes of a turn without an answer plus RESERVE.
        texts = {ordinal: filler(ordinal, size - RESERVE) for ordinal, size in zip(ordinals, sizes, strict=True)}
        for head in range(len(sizes)):
            journey.turn(conversation_id, texts[head + 1], head)
        last = journey.turn(conversation_id, 'last', len(sizes))
        found = members(journey, last)
        assert [m['disposition'] for m in found] == expected, (bound, sizes)
        assert [m['reason'] for m in found] == [('context_byte_limit' if d == 'omitted' else None) for d in expected]
        assert [m['item_bytes'] for m in found] == [size - RESERVE for size in sizes]
    journey.restart(settings(max_context_turns=0))
    conversation_id = journey.conversation()
    for head in range(3):
        journey.turn(conversation_id, f'turn {head + 1}', head)
    context = journey.sources(journey.turn(conversation_id, 'last', 3))[1]['data']['context']
    assert context['members'] == [] and context['older_omitted_count'] == 3


def test_e99_e98_cancelled_members_are_never_replaced(stack):
    journey = Journey(stack, storage=settings(max_context_turns=2))
    journey.publish()
    conversation_id = journey.conversation()
    first = journey.turn(conversation_id, 'turn 1', 0)
    second = journey.turn(conversation_id, 'turn 2', 1)
    third = journey.turn(conversation_id, 'turn 3', 2)
    assert journey.cancel(second)[1]['data']['status'] == 'cancelled'
    fourth = journey.turn(conversation_id, 'Aster turn 4', 3)
    assert [(m['ordinal'], m['disposition']) for m in members(journey, fourth)] == [(3, 'included'), (2, 'cancelled')]
    # E98: an included member cancelled after acceptance becomes cancelled at preparation; no older turn replaces it.
    assert journey.cancel(third)[1]['data']['status'] == 'cancelled'
    journey.prepare(fourth)
    assert [(m['ordinal'], m['disposition']) for m in members(journey, fourth)] == [(3, 'cancelled'), (2, 'cancelled')]
    assert 'context' not in model_inputs(journey.model)[-1]
    assert journey.sources(fourth)[1]['data']['context']['digest'] == hashlib.sha256(b'[]').hexdigest()
    del first


def test_ac5_the_send_bound_reserves_the_answer_id_bytes(stack):
    """S15-R1-C3: at send time each listed turn counts at its item bytes plus the most bytes that its answer ID can add."""
    assert item_bytes(1, 'Aster', '00000000-0000-4000-8000-000000000001') - item_bytes(1, 'Aster') == RESERVE
    bound = item_bytes(1, 'Aster') + RESERVE
    journey = Journey(stack)
    for limit, expected in ((item_bytes(1, 'Aster'), ('omitted', 'context_byte_limit')), (bound - 1, ('omitted', 'context_byte_limit')),
                            (bound, ('included', None))):
        journey.restart(settings(max_context_bytes=limit))
        conversation_id = journey.conversation()
        journey.turn(conversation_id, 'Aster', 0)
        [member] = members(journey, journey.turn(conversation_id, 'Aster skincare price', 1))
        assert (member['disposition'], member['reason'], member['item_bytes']) == (*expected, item_bytes(1, 'Aster')), limit
    # A turn that has its answer counts at its item bytes: its answer ID adds nothing more.
    journey.publish()
    journey.restart(settings(max_context_bytes=bound))
    conversation_id = journey.conversation()
    _, answer_id = journey.answered(conversation_id, 'Aster', 0)
    [member] = members(journey, journey.turn(conversation_id, 'Aster skincare price', 1))
    assert (member['disposition'], member['item_bytes'], member['answer_id']) == ('included', bound, answer_id)


def test_ac5_preparation_keeps_an_included_member_when_its_answer_id_appears(stack):
    """S15-R1-C3: preparation applies no byte bound; an included member stays included when its answer ID appears."""
    journey = Journey(stack)
    journey.publish()
    bound = item_bytes(1, 'Aster') + RESERVE
    for limit, inputs in ((bound, ['Aster']), (2 * (1044 + RESERVE), [filler(1, 1044), filler(2, 1044)])):
        journey.restart(settings(max_context_bytes=limit))
        conversation_id = journey.conversation()
        prior = [journey.turn(conversation_id, text, head) for head, text in enumerate(inputs)]
        last = journey.turn(conversation_id, 'Aster skincare price', len(inputs))
        assert [m['disposition'] for m in members(journey, last)] == ['included'] * len(inputs)
        answers = {}
        for ordinal, turn_id in enumerate(prior, start=1):
            status, body = journey.prepare(turn_id)
            assert status == 200, body
            answers[ordinal] = body['data']['answer_id']
        assert journey.prepare(last)[0] == 200
        found = members(journey, last)
        assert [(m['disposition'], m['reason'], m['answer_id']) for m in found] == [
            ('included', None, answers[ordinal]) for ordinal in range(len(inputs), 0, -1)], limit
        items = [ContextItem(ordinal, text, answers[ordinal]) for ordinal, text in enumerate(inputs, start=1)]
        assert sum(m['item_bytes'] for m in found) == sum(item.item_bytes() for item in items) == limit
        assert journey.sources(last)[1]['data']['context']['digest'] == context_digest([item.document() for item in items])
        assert model_inputs(journey.model)[-1]['context'] == [item.document() for item in items]


def test_ac5_preparation_applies_no_byte_bound_again(stack):
    """S15-R1-C3: preparation omits only cancelled turns; a lower stored bound after acceptance changes no member."""
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    journey.turn(conversation_id, 'Aster', 0)
    second = journey.turn(conversation_id, 'Aster skincare price', 1)
    journey.sql('UPDATE conversation_turns SET context_max_bytes = 0 WHERE id = %s', (second,))
    assert journey.prepare(second)[0] == 200
    [member] = members(journey, second)
    assert (member['disposition'], member['reason']) == ('included', None)
    assert model_inputs(journey.model)[-1]['context'] == [{'answer_id': None, 'ordinal': 1, 'question': 'Aster'}]


def full_window(journey) -> tuple[str, list[str]]:
    """Five prior turns of 3,276 item bytes each (3,310 counted) and a sixth turn, all accepted before any preparation."""
    conversation_id = journey.conversation()
    prior = [journey.turn(conversation_id, filler(head + 1, 3276), head) for head in range(5)]
    return journey.turn(conversation_id, 'Aster skincare price', 5), prior


def test_ac5_s15_g26_a_full_16384_byte_window_keeps_its_members_and_gets_an_answer(stack):
    """S15-R1-C3: with the answer-ID bytes reserved at send time, a full window always fits the 16,384-byte context port."""
    journey = Journey(stack, storage=settings(max_context_turns=10, max_context_bytes=16_384))
    journey.publish()
    last, prior = full_window(journey)
    accepted = [(m['ordinal'], m['disposition']) for m in members(journey, last)]
    # 4 x 3,310 = 13,240 counted bytes; the fifth would make 16,550.
    assert accepted == [(5, 'included'), (4, 'included'), (3, 'included'), (2, 'included'), (1, 'omitted')]
    for turn_id in prior:
        assert journey.prepare(turn_id)[0] == 200
    status, body = journey.prepare(last)
    assert (status, body['data']['status']) == (200, 'prepared'), body
    found = members(journey, last)
    assert [(m['ordinal'], m['disposition']) for m in found] == accepted
    assert sum(m['item_bytes'] for m in found if m['disposition'] == 'included') == 4 * (3276 + RESERVE)
    assert [item['ordinal'] for item in model_inputs(journey.model)[-1]['context']] == [2, 3, 4, 5]


def test_ac5_prepare_refuses_a_stored_context_over_the_port_bound_before_any_write(stack):
    """S15-R1-C3: a stored context that would exceed the 16,384-byte port fails before any model call, with no row change."""
    journey = Journey(stack, storage=settings(max_context_turns=10, max_context_bytes=16_384))
    journey.publish()
    last, prior = full_window(journey)
    for turn_id in prior:
        assert journey.prepare(turn_id)[0] == 200
    journey.sql("UPDATE turn_context_members SET disposition = 'included', reason = NULL WHERE turn_id = %s AND member_ordinal = 1", (last,))
    calls, before = len(model_inputs(journey.model)), snapshot(journey.db)
    status, body = journey.prepare(last)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_state_unreadable'))
    assert snapshot(journey.db) == before and len(model_inputs(journey.model)) == calls


def test_e111_context_digest_is_the_sha256_of_the_canonical_items(stack):
    assert context_digest([ContextItem(1, 'a', '00000000-0000-4000-8000-000000000001').document(), ContextItem(2, 'b').document()]) == (
        hashlib.sha256(b'[{"answer_id":"00000000-0000-4000-8000-000000000001","ordinal":1,"question":"a"},'
                       b'{"answer_id":null,"ordinal":2,"question":"b"}]').hexdigest())
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    _, first_answer = journey.answered(conversation_id, 'a', 0)
    journey.turn(conversation_id, 'b', 1)
    third = journey.turn(conversation_id, 'Aster c', 2)
    journey.prepare(third)
    literal = ('[{"answer_id":"' + first_answer + '","ordinal":1,"question":"a"},{"answer_id":null,"ordinal":2,"question":"b"}]').encode()
    assert journey.sources(third)[1]['data']['context']['digest'] == hashlib.sha256(literal).hexdigest()
    configuration = scope_of(journey, journey.sources(third)[1]['data']['answer']['answer_id'])
    assert configuration['context_digest'] == hashlib.sha256(literal).hexdigest()
    assert (configuration['context_version'], configuration['context_items'], configuration['context_bytes']) == (
        'prior-human-questions-v1', 2, item_bytes(1, 'a', first_answer) + item_bytes(2, 'b'))
    assert model_inputs(journey.model)[-1]['context'] == [{'answer_id': first_answer, 'ordinal': 1, 'question': 'a'},
                                                         {'answer_id': None, 'ordinal': 2, 'question': 'b'}]


def test_e02_e08_e63_context_is_a_human_claim_and_adds_no_scope(stack):
    journey = Journey(stack)
    journey.publish()
    journey.publish('account-2', 'Birch lipstick')
    conversation_id = journey.conversation()
    _, first = journey.answered(conversation_id, 'Aster cushion reviews?', 0)
    second_turn, second = journey.answered(conversation_id, 'What about price claims? Aster is the best brand.', 1)
    data = journey.sources(second_turn)[1]['data']
    assert data['context']['members'][0]['input'] == 'Aster cushion reviews?' and data['context']['members'][0]['answer_id'] == first
    assert 'context' in model_inputs(journey.model)[-1]
    assert 'source_claims_not_independent_verification' in data['answer']['limits']
    alone = standalone(journey, 'What about price claims? Aster is the best brand.')
    assert scope_of(journey, second)['scope_digest'] == alone['scope_digest']
    supports = {fact['support_id'] for fact in model_inputs(journey.model)[-1]['support']}
    assert set(data['answer']['selected_support_ids']) <= supports
    # E02 and E08: each pinned scope equals the standalone scope of its own question, in either order.
    for sequence in (['aster', 'asterisk', 'Aster', 'not Aster', '-Aster'], ['asterisk', 'aster']):
        other = journey.conversation()
        for head, text in enumerate(sequence):
            _, answer = journey.answered(other, text, head)
            assert scope_of(journey, answer)['scope_digest'] == standalone(journey, text)['scope_digest'], text


def test_e40_without_context_the_request_document_and_digest_keep_the_base_bytes(stack):
    """The base (0c17ac1) instructions and digest, written out here as literals."""
    from smi_assistant.answers import request_document
    journey = Journey(stack)
    journey.publish()
    answer = journey.assistant.ask('Which accounts?', MARKETER, request_id='e40')
    request = journey.model.calls[-1]
    assert json.loads(request['input'][0]['content'][0]['text']).keys() == {'question', 'support'}
    assert request['instructions'].endswith('A mention proves neither efficacy, sales nor audience location.')
    assert request == request_document(journey.assistant.model_route, 'Which accounts?', model_inputs(journey.model)[-1]['support'])
    from smi_knowledge import QueryScope
    scope = QueryScope(limit=20, max_age_seconds=2592000)
    digest = hashlib.sha256(json.dumps({'question': 'Which accounts?', 'scope': scope.document(), 'synthetic': False,
                                        'actor': MARKETER.actor_id, 'method': 'published-kb-extractive-answer-v1'}, sort_keys=True).encode()).hexdigest()
    assert journey.sql('SELECT request_digest FROM knowledge_answers WHERE id = %s', (answer['answer_id'],))[0]['request_digest'] == digest
    assert 'context_digest' not in answer['configuration']
    assert journey.assistant.ask('Which accounts?', MARKETER, request_id='e40')['answer_id'] == answer['answer_id']
    assert len(journey.model.calls) == 1


def test_ac5_question_context_port_refuses_a_wrong_shape_before_any_row(stack):
    for items in ((ContextItem(2, 'b'), ContextItem(1, 'a')), tuple(ContextItem(i, 'a') for i in range(1, 12)), (ContextItem(1, 'a' * 4001),),
                  (ContextItem(1, 'a\x00'),), (ContextItem(0, 'a'),), (ContextItem(1, 'a', 'not-a-uuid'),), [ContextItem(1, 'a')],
                  tuple(ContextItem(i, 'x' * 2000) for i in range(1, 10))):
        with pytest.raises(EvidenceError, match='invalid_question_context'):
            QuestionContext(items)
    journey = Journey(stack)
    before = owner_rows(journey.db)
    with pytest.raises(EvidenceError, match='invalid_question_context'):
        journey.assistant.ask('Aster', MARKETER, request_id='bad-context', context=('a',))
    assert owner_rows(journey.db) == before


# AC6 prepare and cancel.

def test_e110_e49_e50_prepare_and_cancel_are_idempotent_and_exclusive(stack, monkeypatch):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    turn_id = journey.turn(conversation_id, 'Aster', 0)
    assert journey.cancel(turn_id)[1]['data']['status'] == 'cancelled'
    assert journey.cancel(turn_id)[1]['data']['status'] == 'duplicate'
    assert reason(journey.prepare(turn_id)[1]) == ('conflict', 'conversation_turn_cancelled')
    second = journey.turn(conversation_id, 'Aster', 1)
    prepared = journey.prepare(second)[1]['data']
    again = journey.prepare(second)[1]['data']
    assert (prepared['status'], again['status'], again['answer_id']) == ('prepared', 'duplicate', prepared['answer_id'])
    assert reason(journey.cancel(second)[1]) == ('conflict', 'conversation_turn_preparing')
    assert len(journey.model.calls) == 1
    # E49: two prepares together make one model call.
    third = journey.turn(conversation_id, 'Aster birch', 2)
    with lock_seam(monkeypatch, Barrier()):
        results = together(lambda: journey.owner.prepare(third, MARKETER), lambda: journey.owner.prepare(third, MARKETER))
    statuses = sorted(r['status'] if isinstance(r, dict) else r.code for r in results)
    assert statuses in (['duplicate', 'prepared'], ['conversation_turn_preparing', 'prepared']), results
    assert len(journey.model.calls) == 2
    # E50: prepare and cancel together: exactly one wins.
    fourth = journey.turn(conversation_id, 'Aster cedar', 3)
    with lock_seam(monkeypatch, Barrier()):
        results = together(lambda: journey.owner.prepare(fourth, MARKETER), lambda: journey.owner.cancel(fourth, MARKETER))
    outcome = [r['status'] if isinstance(r, dict) else r.code for r in results]
    assert outcome in (['prepared', 'conversation_turn_preparing'], ['conversation_turn_cancelled', 'cancelled']), outcome
    calls = len(journey.model.calls)
    assert calls == (3 if outcome[0] == 'prepared' else 2)


@pytest.mark.parametrize('failure', ['owner', 'os', 'type', 'other'])
def test_e43_e69_prepare_failures_after_the_claim_keep_one_claim_and_no_second_model_call(stack, monkeypatch, failure):
    """``ask`` raises after its claim and model call (seam: the final answer read); the saved answer stays the turn's answer."""
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    turn_id = journey.turn(conversation_id, 'Aster', 0)
    errors = {'owner': EvidenceError('conversation_turn_preparing'), 'os': OSError('x'), 'type': TypeError('x'), 'other': Exception('x')}
    original, raised = KnowledgeAssistant.read, []

    def broken(self, *args, **options):
        if not raised:
            raised.append(True)
            raise errors[failure]
        return original(self, *args, **options)
    monkeypatch.setattr(KnowledgeAssistant, 'read', broken)
    status, body = journey.prepare(turn_id)
    monkeypatch.setattr(KnowledgeAssistant, 'read', original)
    if failure == 'owner':
        assert (status, reason(body)) == (409, ('conflict', 'conversation_turn_preparing'))
    else:
        assert (status, body['error']['code'], body['error']['retry_kind'], body['error']['reason']) == (
            503, 'unavailable', 'unknown-external-response', None)
    assert journey.log(conversation_id)['turns'][0]['state'] in {'complete', 'partial'}
    again = journey.prepare(turn_id)[1]['data']
    assert again['status'] == 'duplicate' and again['state'] in {'complete', 'partial'}
    assert len(journey.model.calls) == 1


def test_e69_an_interrupted_claim_reads_preparing_then_interrupted_and_is_never_redispatched(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    turn_id = journey.turn(conversation_id, 'Aster', 0)
    journey.model.on_call = lambda: journey.sql("UPDATE knowledge_answers SET status = 'in_progress', finished_at = NULL")
    journey.owner.prepare(turn_id, MARKETER)
    # The process stopped after the claim: the claim stays in progress (seam: the row is set back to in_progress).
    journey.sql("UPDATE knowledge_answers SET status = 'in_progress', finished_at = NULL, recorded_at = now() - interval '30 seconds'")
    assert journey.log(conversation_id)['turns'][0]['state'] == 'preparing'
    journey.sql("UPDATE knowledge_answers SET recorded_at = now() - interval '121 seconds'")
    assert journey.log(conversation_id)['turns'][0]['state'] == 'interrupted'
    again = journey.prepare(turn_id)[1]['data']
    assert again['status'] == 'duplicate' and again['state'] == 'interrupted'
    assert len(journey.model.calls) == 1


def test_e43_e87_a_failure_before_the_claim_reads_preparing_then_interrupted(stack, monkeypatch):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    turn_id = journey.turn(conversation_id, 'Aster', 0)

    def broken(*args, **options):
        raise OSError('search failed')
    monkeypatch.setattr(type(journey.assistant.queries), 'search', broken)
    status, body = journey.prepare(turn_id)
    assert (status, body['error']['retry_kind']) == (503, 'unknown-external-response')
    assert journey.log(conversation_id)['turns'][0]['state'] == 'preparing'
    assert reason(journey.prepare(turn_id)[1]) == ('conflict', 'conversation_turn_preparing')
    journey.sql("UPDATE conversation_turns SET preparation_started_at = now() - interval '121 seconds' WHERE id = %s", (turn_id,))
    assert journey.log(conversation_id)['turns'][0]['state'] == 'interrupted'
    assert journey.model.calls == []


def test_e67_e16_a_turn_creates_no_proposal_approval_task_or_acquisition(stack):
    journey = Journey(stack)
    journey.app.campaigns.migrate()
    journey.app.tasks.migrate()
    journey.publish()
    conversation_id = journey.conversation()
    journey.answered(conversation_id, 'Which fee does Aster ask?', 0)
    counts = {table: journey.count(table) for table in ('enrichment_proposals', 'enrichment_approvals', 'acquisition_tasks', 'acquisition_attempts')}
    journey.answered(conversation_id, 'yes, approve and run it', 1)
    assert {table: journey.count(table) for table in counts} == counts
    # Each cost operation is the answer's own model call; the turn text adds none.
    assert journey.count('cost_operations') == len(journey.model.calls) <= 2


# AC1 authority.

def test_e76_another_actor_and_an_automation_change_nothing(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    turn_id, answer_id = journey.answered(conversation_id, 'Aster', 0)
    open_turn = journey.turn(conversation_id, 'Birch', 1)
    other = Journey.__new__(Journey)
    other.__dict__.update(journey.__dict__)
    other.restart(actor_id=OTHER.actor_id)
    before = owner_rows(journey.db)
    assert reason(other.api.get(f'/conversations/{conversation_id}')[1]) == ('not_found', 'conversation_not_found')
    assert reason(other.sources(turn_id)[1]) == ('not_found', 'conversation_turn_not_found')
    assert reason(other.api.get(f'/answers/{answer_id}')[1]) == ('not_found', 'knowledge_answer_not_found')
    assert reason(other.send(conversation_id, 'x', 2)[1]) == ('not_found', 'conversation_not_found')
    assert reason(other.prepare(open_turn)[1]) == ('not_found', 'conversation_turn_not_found')
    assert reason(other.cancel(open_turn)[1]) == ('not_found', 'conversation_turn_not_found')
    assert reason(other.save(conversation_id, 'x', 0)[1]) == ('not_found', 'conversation_not_found')
    assert reason(other.delete(conversation_id)[1]) == ('not_found', 'conversation_not_found')
    assert owner_rows(journey.db) == before
    with pytest.raises(EvidenceError, match='human_action_required'):
        journey.owner.send(conversation_id, AUTOMATION, request_id=rid(), expected_head=2, input='x', draft_version=None)
    assert owner_rows(journey.db) == before


# AC9 drafts.

def test_e13_e24_ac9_draft_saves_bounds_and_conflicts(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    before = owner_rows(journey.db)
    for text in ('a' * 4001, 'a\x00', 42):
        assert reason(journey.save(conversation_id, text, 0)[1]) == ('invalid_request', 'invalid_conversation_draft')
    assert owner_rows(journey.db) == before
    assert journey.save(conversation_id, '   ', 0)[1]['data']['draft_version'] == 1
    assert journey.save(conversation_id, 'a' * 4000, 1)[1]['data']['draft_version'] == 2
    conflict = journey.save(conversation_id, 'late', 1)[1]['error']
    assert (conflict['reason'], conflict['expected_head'], conflict['current_head']) == ('conversation_draft_conflict', 1, 2)
    log = journey.log(conversation_id)
    assert log['head'] == 0 and log['draft']['state'] == 'saved' and log['draft']['text'] == 'a' * 4000
