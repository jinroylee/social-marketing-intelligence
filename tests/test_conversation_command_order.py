"""S15 command order (AC4, AC10, row E109): each K1 command runs storage, authority and the expiry before any refusal.

Contract AC10: each of CC1-CC6 calls ``expire()`` for the workspace before its own work, and a later refusal of the
command does not undo the expiry. A K1 parse or body refusal is such a later refusal. Contract AC10 (delete): the
order is authority, existence, the saved deletion request, then ``confirmed``. Fixtures come from the public K1 routes;
SQL only moves stored dates.
"""

from __future__ import annotations

import uuid

import pytest

from conversation_support import Journey, reason, rid


def stored(journey, conversation_id: str) -> str:
    return journey.sql('SELECT state FROM assistant_conversations WHERE id = %s', (conversation_id,))[0]['state']


def target_rows(journey, conversation_id: str) -> list[dict]:
    return journey.sql('SELECT t::text AS row FROM assistant_conversations t WHERE id = %s UNION ALL '
                       'SELECT t::text FROM conversation_turns t WHERE conversation_id = %s UNION ALL '
                       'SELECT t::text FROM turn_context_members t WHERE turn_id IN (SELECT id FROM conversation_turns WHERE conversation_id = %s) '
                       'UNION ALL SELECT t::text FROM conversation_drafts t WHERE conversation_id = %s ORDER BY 1', (conversation_id,) * 4)


def post(journey, path: str, body: dict) -> tuple[int, dict]:
    return journey.api.post(path, body)


# Each refusal: (name, call, expected status, expected (code, reason)). ``c`` is the target conversation, ``t`` its turn.
REFUSALS = [
    ('cc1 blank title', lambda j, c, t: post(j, '/conversations', {'request_id': rid(), 'payload': {'title': '   '}}),
     400, ('invalid_request', 'invalid_conversation_title')),
    ('cc1 title with U+0000', lambda j, c, t: post(j, '/conversations', {'request_id': rid(), 'payload': {'title': 'a\u0000b'}}),
     400, ('invalid_request', 'invalid_conversation_title')),
    ('cc1 synthetic not a boolean', lambda j, c, t: post(j, '/conversations', {'request_id': rid(), 'payload': {'include_synthetic': 1}}),
     400, ('invalid_request', 'invalid_conversation_request')),
    ('cc2 blank input', lambda j, c, t: j.send(c, '   ', 1), 400, ('invalid_request', 'invalid_conversation_input')),
    ('cc2 no expected_head', lambda j, c, t: post(j, f'/conversations/{c}/turns', {'request_id': rid(), 'payload': {'input': 'x', 'draft_version': None}}),
     400, ('invalid_request', 'invalid_conversation_head')),
    ('cc2 malformed conversation ID', lambda j, c, t: j.send('not-a-uuid', 'Aster', 1), 400, ('invalid_request', None)),
    ('cc3 payload key', lambda j, c, t: post(j, f'/conversation-turns/{t}/answer', {'request_id': rid(), 'payload': {'scope': 'x'}}),
     400, ('invalid_request', 'invalid_conversation_request')),
    ('cc4 payload key', lambda j, c, t: post(j, f'/conversation-turns/{t}/cancellation', {'request_id': rid(), 'payload': {'scope': 'x'}}),
     400, ('invalid_request', 'invalid_conversation_request')),
    ('cc5 text above 4,000 bytes', lambda j, c, t: j.save(c, 'a' * 4001, 0), 400, ('invalid_request', 'invalid_conversation_draft')),
    ('cc5 head true', lambda j, c, t: post(j, f'/conversations/{c}/draft', {'request_id': rid(), 'expected_head': True, 'payload': {'text': ''}}),
     400, ('invalid_request', 'invalid_conversation_draft')),
    ('cc6 confirmed not a boolean', lambda j, c, t: j.delete(c, confirmed='yes'), 400, ('invalid_request', 'invalid_conversation_request')),
    ('cc6 confirmed false', lambda j, c, t: j.delete(c, confirmed=False), 400, ('invalid_request', 'deletion_confirmation_required')),
]


@pytest.fixture
def journey(stack):
    journey = Journey(stack)
    journey.publish()
    return journey


@pytest.mark.parametrize('name, call, status, expected', REFUSALS, ids=[r[0] for r in REFUSALS])
def test_e109_each_k1_refusal_keeps_the_expiry_that_ran_first(journey, name, call, status, expected):
    target, other = journey.conversation(), journey.conversation()
    turn_id = journey.turn(target, 'Aster', 0)
    journey.turn(other, 'Aster', 0)
    journey.save(target, 'note', 0)
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (other,))
    before = target_rows(journey, target)
    assert stored(journey, other) == 'active'
    response_status, body = call(journey, target, turn_id)
    assert (response_status, reason(body)) == (status, expected), body
    # The expiry ran before the refusal and stays: the other conversation is removed, its turn is gone.
    assert stored(journey, other) == 'expired'
    assert journey.sql('SELECT count(*) AS n FROM conversation_turns WHERE conversation_id = %s', (other,))[0]['n'] == 0
    # No row of the target changes (E07, E42).
    assert target_rows(journey, target) == before


def test_e109_the_near_miss_a_valid_command_also_expires_first(journey):
    """Control: the same setup with an accepted CC2 removes the other conversation too (the owner rule)."""
    target, other = journey.conversation(), journey.conversation()
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (other,))
    assert journey.send(target, 'Aster', 0)[1]['data']['status'] == 'accepted'
    assert stored(journey, other) == 'expired'


def test_ac10_cc6_checks_existence_and_the_saved_request_before_confirmed(journey):
    unknown = str(uuid.uuid4())
    status, body = journey.delete(unknown, confirmed=False)
    assert (status, reason(body)) == (404, ('not_found', 'conversation_not_found'))
    conversation_id, request_id = journey.conversation(), rid()
    assert journey.delete(conversation_id, request_id=request_id)[1]['data']['status'] == 'deleted'
    # The saved deletion request comes before ``confirmed``: the replay with the same request ID is ``duplicate``.
    status, body = journey.delete(conversation_id, confirmed=False, request_id=request_id)
    assert (status, body['data']['status']) == (200, 'duplicate'), body
    # A conversation that exists and has no saved request: ``deletion_confirmation_required``, no change.
    kept = journey.conversation()
    assert reason(journey.delete(kept, confirmed=False)[1]) == ('invalid_request', 'deletion_confirmation_required')
    assert stored(journey, kept) == 'active'


def test_ac2_storage_off_comes_before_a_body_refusal(stack):
    journey = Journey(stack, storage=None)
    status, body = journey.api.post('/conversations', {'request_id': rid(), 'payload': {'title': '   '}})
    assert (status, reason(body)) == (503, ('configuration_required', 'conversation_persistence_disabled'))
    status, body = journey.send(str(uuid.uuid4()), '   ', 1)
    assert (status, reason(body)) == (503, ('configuration_required', 'conversation_persistence_disabled'))
