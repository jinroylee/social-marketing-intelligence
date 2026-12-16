"""The S15 K1 reply budget: one registration path, the reader rule for every size, the cursor domain and E20 at the bounds.

``test_every_k1_read_fits_the_budget_for_any_size`` is the property test of the ticket: Hypothesis (the shared
``smi-check`` profile through ``edge_cases.run_property``) makes K1 read data of any size, and ``reply.bounded``
must keep it within the budget with unreadable values, capped lists with counts and truncated flags, and the
cursor of each paged read. A near-miss control (no fitting) must fail the same check. Expected values are literals.
"""

from __future__ import annotations

import json
import types
import uuid

import pytest
from hypothesis import strategies as st

from edge_cases import hostile, run_property
from smi_ingestion.evidence_sets import ActorContext
from smi_review.api.contracts import ApiRead, encoded, read_data_budget
from smi_review.api.router import ApiRouter
from smi_review.conversation_reads import K1_REASONS, SHAPES, ConversationReads
from smi_review.decisions import reply

from conversation_support import Journey, published, settings
from decisions_support import served

pytestmark = pytest.mark.clock_sensitive

MIB = 1_048_576
UNREADABLE = {'state': 'unreadable', 'code': 'k1_value_unreadable'}
READS = {'/conversations', '/conversations/(?P<conversation_id>[^/]+)', '/conversation-turns/(?P<turn_id>[^/]+)', '/answers/(?P<answer_id>[^/]+)'}
COMMANDS = {'/conversations', '/conversations/(?P<conversation_id>[^/]+)/turns', '/conversation-turns/(?P<turn_id>[^/]+)/answer',
            '/conversation-turns/(?P<turn_id>[^/]+)/cancellation', '/conversations/(?P<conversation_id>[^/]+)/draft',
            '/conversations/(?P<conversation_id>[^/]+)/deletion'}
CAPPED = {('turn', ('answer', 'findings'), frozenset({'support_id'}), 'finding_count', 'findings_truncated'),
          ('turn', ('answer', 'input_support_ids'), frozenset(), 'input_support_count', 'input_support_truncated'),
          ('answer', ('findings',), frozenset({'support_id'}), 'finding_count', 'findings_truncated'),
          ('answer', ('input_support_ids',), frozenset(), 'input_support_count', 'input_support_truncated')}
K1 = ('conversation_not_found', 'conversation_turn_not_found', 'knowledge_answer_not_found', 'conversation_request_conflict',
      'conversation_head_conflict', 'conversation_draft_conflict', 'conversation_deleted', 'conversation_expired',
      'conversation_turn_limit_reached', 'conversation_turn_cancelled', 'conversation_turn_preparing', 'conversation_state_unreadable',
      'invalid_conversation_request', 'invalid_conversation_input', 'invalid_conversation_title', 'invalid_conversation_draft',
      'invalid_conversation_head', 'invalid_conversation_cursor', 'deletion_confirmation_required', 'synthetic_evidence_excluded',
      'conversation_persistence_disabled', 'human_action_required')


class StubOwner:
    """A stub conversation owner: ``begin`` (storage, authority and expiry, which run before the parser) passes; any
    other owner call fails the test, so a parser refusal reaches no owner command."""

    def __init__(self):
        self.begun = 0

    def begin(self, actor) -> None:
        self.begun += 1

    def __getattr__(self, name):
        raise AssertionError(f'owner call {name} after a parser refusal')


def _routes(owner=None):
    return ConversationReads(owner or StubOwner(), lambda: None).routes()


def test_e34_every_k1_route_registers_through_the_reply_path_with_the_closed_reasons():
    routes = _routes()
    reads = [route for route in routes if route.method == 'GET']
    commands = [route for route in routes if route.method == 'POST']
    assert {route.pattern for route in reads} == READS and {route.pattern for route in commands} == COMMANDS
    assert (len(reads), len(commands)) == (4, 6) and all(route.reasons for route in routes)
    assert [route.pattern for route in reads if not isinstance(route.execute, reply.Bounded)] == []
    assert [route.pattern for route in commands if not isinstance(route.parse, reply.Admitted)] == []
    assert {route.execute.shape for route in reads} == set(SHAPES.values())
    assert K1_REASONS == K1 and len(K1_REASONS) == 22


def test_every_capped_k1_list_is_declared_in_its_shape():
    declared = {(name, capped.path, capped.identity, capped.count, capped.truncated) for name, shape in SHAPES.items() for capped in shape.lists}
    assert declared == CAPPED and all(shape.code == 'k1_value_unreadable' for shape in SHAPES.values())
    assert (SHAPES['conversations'].page, SHAPES['conversation'].page) == ('conversations', 'turns')


def _answer(capped_lists, items: int, size: int, extra: int) -> dict:
    data: dict = {'answer_id': str(uuid.UUID(int=9)), 'status': 'succeeded', 'reason': 'r' * size}
    for capped in capped_lists:
        values = ([{'support_id': str(uuid.UUID(int=index + 1)), 'label': 'l' * size, 'value': 'v' * size, 'kind': 'assertion'} for index in range(items)]
                  if capped.identity else [str(uuid.UUID(int=index + 1)) for index in range(items)])
        data[capped.path[-1]], data[capped.count], data[capped.truncated] = values, items + extra, extra > 0
    return data


def read_data(name: str, header: int, size: int, items: int, extra: int) -> dict:
    """K1 read data with a header value of ``header`` bytes, ``items`` list items with values of ``size`` bytes."""
    shape = SHAPES[name]
    if name == 'conversations':
        return {'conversations': [{'conversation_id': str(uuid.UUID(int=index + 1)), 'title': 't' * size} for index in range(items)],
                'next_cursor': None, 'note': 'h' * header}
    if name == 'conversation':
        return {'conversation_id': str(uuid.UUID(int=7)), 'title': 't' * header, 'turn_count': items,
                'turns': [{'turn_id': str(uuid.UUID(int=index + 1)), 'ordinal': index + 1, 'input': 'i' * size} for index in range(items)],
                'next_cursor': None}
    if name == 'turn':
        return {'turn_id': str(uuid.UUID(int=7)), 'input': 'i' * header,
                'answer': _answer([capped for capped in shape.lists], items, size, extra)}
    return {**_answer(shape.lists, items, size, extra), 'question': 'q' * header}


CASES = st.tuples(st.sampled_from(sorted(SHAPES)), st.integers(0, 1_500_000), st.integers(0, 120_000), st.integers(1, 100), st.integers(0, 5))


def check(bounded, case) -> None:
    name, header, size, items, extra = case
    shape = SHAPES[name]
    data = read_data(name, header, size, items, extra)
    before = json.loads(json.dumps(data))
    result = bounded(ApiRead(data), shape, {'limit': items}).data
    assert len(encoded(result)) <= read_data_budget(None, ()) < MIB
    for capped in shape.lists:
        holder, source = result, before
        for key in capped.path[:-1]:
            holder, source = holder[key], source[key]
        kept = holder[capped.path[-1]]
        assert isinstance(kept, list) and len(kept) <= items
        for item, original in zip(kept, source[capped.path[-1]], strict=False):
            if capped.identity:
                assert {key: item[key] for key in capped.identity} == {key: original[key] for key in capped.identity}
            else:
                assert item in (original, UNREADABLE)
        assert holder[capped.count] == items + extra and holder[capped.truncated] is (len(kept) < items + extra)
    if shape.page == 'conversations':
        page = result['conversations']
        assert 1 <= len(page) <= items and result['next_cursor'] == (page[-1]['conversation_id'] if len(page) < items else None)
    if shape.page == 'turns':
        page = result['turns']
        assert 1 <= len(page) <= items and result['next_cursor'] == (str(page[0]['ordinal']) if len(page) < items else None)


def test_every_k1_read_fits_the_budget_for_any_size():
    run_property(CASES, check, reply.bounded)


def test_the_property_fails_for_a_reader_without_the_budget():
    """Near-miss control: a reader that returns the data unchanged fails the same check."""
    with pytest.raises(AssertionError):
        run_property(CASES, check, lambda result, shape, query: result)


def k1_router(owner=None):
    return ApiRouter(actor=ActorContext('local', 'local-marketer', 'human'), csrf='t', routes=_routes(owner))


def head_check(router, case) -> None:
    raw, digits, negative = case
    body = b'{"request_id":"%s","expected_head":%s,"payload":{"input":"a","draft_version":null}}' % (str(uuid.uuid4()).encode(), raw)
    response = router.handle('POST', f'/api/v1/conversations/{uuid.UUID(int=1)}/turns', body=body, csrf_tokens=('t',))
    error = json.loads(response.body)['error']
    # A JSON integer of more than 4,300 digits is refused by the parser (reason null); any other is out of the head range.
    assert (response.status, error['code'], error['reason']) == (400, 'invalid_request', 'invalid_conversation_head' if digits <= 4300 else None)
    del negative


def test_e23_huge_integers_are_refused_as_the_head_before_any_owner_command():
    owner = StubOwner()
    run_property(hostile.huge_integers(), head_check, k1_router(owner))
    # E109: each refusal ran the owner's first step (storage, authority, expiry) before the parser.
    assert owner.begun > 0


def test_the_head_property_fails_for_a_parser_that_accepts_any_integer(monkeypatch):
    """Near-miss control: a send parser that skips the head range reaches the owner (``None`` here) and fails."""
    from smi_review import conversation_reads
    monkeypatch.setattr(conversation_reads, '_version', lambda value, reason: value)
    with pytest.raises(AssertionError):
        run_property(hostile.huge_integers(), head_check, k1_router())


def select_all(self, request, **bounds):
    """The simulated model, selecting the first 20 supplied support IDs."""
    self.calls.append(request)
    inputs = json.loads(request['input'][0]['content'][0]['text'])
    generated = {'support_ids': [fact['support_id'] for fact in inputs['support'][:20]], 'limitation': 'bounded_support'}
    return json.dumps({'model': 'synthetic-responses-model-v1', 'status': 'completed',
                       'output': [{'type': 'message', 'role': 'assistant', 'status': 'completed',
                                   'content': [{'type': 'output_text', 'text': json.dumps(generated)}]}],
                       'usage': self.usage}).encode()


# The largest U+0001 finding value that 20 facts can have inside the 131,072-byte answer input bound (each fact holds its
# value two times, and JSON writes U+0001 as six bytes). 2,000 code points per finding cannot pass that bound; the
# property test above covers finding values of any size.
FINDING_CODE_POINTS = 350


def test_e20_every_k1_read_answers_200_at_its_bounds_in_u0001(stack):
    from dataclasses import replace
    worst = '\x01'
    journey = Journey(stack, storage=settings(max_context_turns=10))
    journey.assistant.model_route = replace(journey.assistant.model_route, max_request_bytes=1_000_000, max_input_tokens=1_000_000)
    journey.restart(settings(max_context_turns=10))
    journey.model.create = types.MethodType(select_all, journey.model)
    for index in range(20):
        published(stack, f'account-{index}', 'Aster ' + worst * FINDING_CODE_POINTS)
    conversation_id = journey.conversation(title=worst * 120)
    turn_ids = [journey.turn(conversation_id, worst * 3999 + 'a', head) for head in range(19)]
    turn_id, answer_id = journey.answered(conversation_id, 'Aster ' + worst * 3993, 19)
    journey.save(conversation_id, worst * 4000, 0)
    legacy = journey.assistant.ask(worst * 4000, journey.app.actor, request_id='e20-legacy')['answer_id']
    for _ in range(49):
        other = journey.conversation(title=worst * 120)
        journey.turn(other, worst * 3999 + 'a', 0)
    with served(journey.app) as api:
        for path in (f'/conversations/{conversation_id}?limit=1', f'/conversations/{conversation_id}?limit=20', f'/conversations/{conversation_id}',
                     f'/conversation-turns/{turn_id}', f'/answers/{answer_id}', f'/answers/{legacy}', '/conversations?limit=50'):
            status, body = api.get(path)
            assert status == 200, (path, body)
            assert len(encoded(body)) <= MIB, path
        turn = api.get(f'/conversation-turns/{turn_id}')[1]
        answer = turn['data']['answer']
        assert turn['content_state'] == 'governed', (turn['data']['state'], answer['status'], answer['reason'], answer['withheld_reason'])
        assert len(answer['findings']) == 20
        assert all(len(f['value']) <= 2000 for f in turn['data']['answer']['findings'])
        assert len(api.get('/conversations?limit=50')[1]['data']['conversations']) == 50
    del turn_ids
