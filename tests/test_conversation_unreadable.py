"""S15 K1 unreadable value (row E108, AC8, AC9): a damaged stored column reads as unreadable, never as a readable fallback.

Contract "K1 unreadable value": a stored time that the reader cannot convert (``infinity``, year 10000) or a number out
of range reads as ``{state: "unreadable", code: "k1_value_unreadable"}``. The effective expiry is the earlier of two
stored terms, so a damaged term makes it unreadable also when the other term is readable. A command that depends on a
damaged stored value is 409 ``conversation_state_unreadable`` with no row change. Fixtures come from the public K1
routes; SQL only tampers stored values.
"""

from __future__ import annotations

from psycopg import sql
import pytest

from conversation_support import Journey, model_inputs, reason
from decisions_support import snapshot

UNREADABLE = {'state': 'unreadable', 'code': 'k1_value_unreadable'}
DAMAGED_TIMES = ('infinity', '10000-01-01 00:00+00')


def rail_item(journey, conversation_id: str) -> dict:
    status, body = journey.api.get('/conversations')
    assert status == 200, body
    return next(item for item in body['data']['conversations'] if item['conversation_id'] == conversation_id)


@pytest.mark.parametrize('damaged', DAMAGED_TIMES)
def test_e108_a_damaged_stored_expiry_is_unreadable_although_the_activity_term_is_readable(stack, damaged):
    journey = Journey(stack)
    conversation_id = journey.conversation(title='Aster')
    journey.sql('UPDATE assistant_conversations SET expires_at = %s::timestamptz WHERE id = %s', (damaged, conversation_id))
    assert rail_item(journey, conversation_id)['expires_at'] == UNREADABLE
    log = journey.log(conversation_id)
    assert (log['state'], log['expires_at']) == ('active', UNREADABLE)
    assert log['last_activity_at'] != UNREADABLE and log['created_at'] != UNREADABLE
    # The command that depends on the expiry refuses with no row change.
    before = snapshot(journey.db)
    status, body = journey.send(conversation_id, 'Birch', 0)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_state_unreadable'))
    assert snapshot(journey.db) == before


@pytest.mark.parametrize('damaged', DAMAGED_TIMES)
def test_e108_a_damaged_last_activity_makes_the_activity_and_the_expiry_unreadable(stack, damaged):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    journey.sql('UPDATE assistant_conversations SET last_activity_at = %s::timestamptz WHERE id = %s', (damaged, conversation_id))
    for data in (rail_item(journey, conversation_id), journey.log(conversation_id)):
        assert (data['last_activity_at'], data['expires_at']) == (UNREADABLE, UNREADABLE)
    assert reason(journey.save(conversation_id, 'note', 0)[1]) == ('conflict', 'conversation_state_unreadable')


@pytest.mark.parametrize('column', ['expires_at', 'saved_at'])
def test_e108_ac9_a_damaged_draft_time_makes_the_draft_expiry_unreadable(stack, column):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    assert journey.save(conversation_id, 'note', 0)[1]['data']['status'] == 'saved'
    journey.sql(sql.SQL("UPDATE conversation_drafts SET {} = 'infinity' WHERE conversation_id = %s").format(sql.Identifier(column)), (conversation_id,))
    draft = journey.log(conversation_id)['draft']
    assert draft['expires_at'] == UNREADABLE
    if column == 'saved_at':
        assert draft['saved_at'] == UNREADABLE
    else:
        assert isinstance(draft['saved_at'], str)


def test_e108_the_control_readable_times_read_as_times(stack):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    journey.save(conversation_id, 'note', 0)
    log = journey.log(conversation_id)
    assert all(isinstance(value, str) for value in (log['expires_at'], log['last_activity_at'], log['draft']['expires_at'], log['draft']['saved_at']))


@pytest.mark.parametrize('column, value', [('position', -1), ('position', 11), ('item_bytes', -1), ('member_ordinal', 0)])
def test_e108_ac8_damaged_member_numbers_read_as_unreadable(stack, column, value):
    journey = Journey(stack)
    conversation_id = journey.conversation()
    journey.turn(conversation_id, 'Aster', 0)
    turn_id = journey.turn(conversation_id, 'Birch', 1)
    journey.sql(sql.SQL('UPDATE turn_context_members SET {} = %s WHERE turn_id = %s').format(sql.Identifier(column)), (value, turn_id))
    member = journey.sources(turn_id)[1]['data']['context']['members'][0]
    key = {'member_ordinal': 'ordinal'}.get(column, column)
    assert member[key] == UNREADABLE


@pytest.mark.parametrize('column, key, value', [('context_max_turns', 'max_turns', -1), ('context_max_turns', 'max_turns', 11),
                                                ('context_max_bytes', 'max_bytes', -1), ('context_max_bytes', 'max_bytes', 16_385)])
def test_e108_ac6_damaged_acceptance_bounds_read_as_unreadable_and_prepare_refuses(stack, column, key, value):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    journey.turn(conversation_id, 'Aster', 0)
    turn_id = journey.turn(conversation_id, 'Birch', 1)
    journey.sql(sql.SQL('UPDATE conversation_turns SET {} = %s WHERE id = %s').format(sql.Identifier(column)), (value, turn_id))
    assert journey.sources(turn_id)[1]['data']['context'][key] == UNREADABLE
    before = snapshot(journey.db)
    status, body = journey.prepare(turn_id)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_state_unreadable'))
    assert snapshot(journey.db) == before and journey.model.calls == []


def test_e108_ac6_a_damaged_member_ordinal_makes_prepare_refuse(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    journey.turn(conversation_id, 'Aster', 0)
    turn_id = journey.turn(conversation_id, 'Birch', 1)
    journey.sql('UPDATE turn_context_members SET member_ordinal = 0 WHERE turn_id = %s', (turn_id,))
    before = snapshot(journey.db)
    status, body = journey.prepare(turn_id)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_state_unreadable'))
    assert snapshot(journey.db) == before and journey.model.calls == []


TURN_STATES = ('accepted', 'preparing', 'interrupted', 'cancelled', 'complete', 'partial', 'unavailable', 'failed')


def answered_turn(journey) -> tuple[str, str, str]:
    journey.publish()
    conversation_id = journey.conversation()
    turn_id, answer_id = journey.answered(conversation_id, 'Aster skincare', 0)
    return conversation_id, turn_id, answer_id


@pytest.mark.parametrize('damaged', DAMAGED_TIMES)
@pytest.mark.parametrize('column', ['recorded_at', 'finished_at', 'question_removed_at'])
def test_e108_a_damaged_answer_time_reads_as_unreadable(stack, column, damaged):
    """C4 layer 1: a damaged answer time never raises at the driver; CR2, CR3 and CR4 answer 200."""
    journey = Journey(stack)
    conversation_id, turn_id, answer_id = answered_turn(journey)
    control = journey.log(conversation_id)['turns'][0]['state']
    journey.sql(sql.SQL('UPDATE knowledge_answers SET {} = %s::timestamptz WHERE id = %s').format(sql.Identifier(column)), (damaged, answer_id))
    log_state = journey.log(conversation_id)['turns'][0]['state']
    status, sources = journey.sources(turn_id)
    assert status == 200, sources
    status, page = journey.api.get(f'/answers/{answer_id}')
    assert status == 200, page
    turn, answers = sources['data']['turn'] if 'turn' in sources['data'] else sources['data'], [sources['data']['answer'], page['data']]
    assert log_state == turn['state'] and log_state in TURN_STATES
    if column == 'finished_at':
        assert log_state == control
    for answer in answers:
        for key in ('recorded_at', 'finished_at'):
            assert (answer[key] == UNREADABLE) is (key == column), (key, answer[key])
    assert (page['data']['question'], page['data']['question_state']) == (
        (None, 'removed') if column == 'question_removed_at' else ('Aster skincare', 'kept'))


@pytest.mark.parametrize('damaged', DAMAGED_TIMES)
def test_e108_a_damaged_member_cancellation_refuses_send_and_prepare(stack, damaged):
    """C4 layer 2: a damaged prior `cancelled_at` in the context window refuses send and prepare with no row change and no model call."""
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    first = journey.turn(conversation_id, 'Aster', 0)
    second = journey.turn(conversation_id, 'Aster price', 1)
    journey.sql('UPDATE conversation_turns SET cancelled_at = %s::timestamptz WHERE id = %s', (damaged, first))
    calls, before = len(model_inputs(journey.model)), snapshot(journey.db)
    status, body = journey.send(conversation_id, 'Aster shade', 2)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_state_unreadable'))
    status, body = journey.prepare(second)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_state_unreadable'))
    assert snapshot(journey.db) == before and len(model_inputs(journey.model)) == calls


@pytest.mark.parametrize('ordinal', [0, 501])
def test_e108_a_damaged_prior_ordinal_refuses_send(stack, ordinal):
    """C4 class check: a prior turn ordinal outside 1-500 in the context window refuses send with no row change."""
    journey = Journey(stack)
    conversation_id = journey.conversation()
    first = journey.turn(conversation_id, 'Aster', 0)
    journey.sql('UPDATE conversation_turns SET ordinal = %s WHERE id = %s', (ordinal, first))
    before = snapshot(journey.db)
    status, body = journey.send(conversation_id, 'Aster price', 1)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_state_unreadable'))
    assert snapshot(journey.db) == before


def test_e108_a_damaged_question_removal_time_still_deletes(stack):
    """C4 class check: CC6 removes a conversation whose turn answer has a damaged non-null `question_removed_at` (a removed question)."""
    journey = Journey(stack)
    conversation_id, _, answer_id = answered_turn(journey)
    journey.sql("UPDATE knowledge_answers SET question_removed_at = 'infinity' WHERE id = %s", (answer_id,))
    status, body = journey.delete(conversation_id)
    assert (status, body['data']['status']) == (200, 'deleted'), body
