"""S12 gate fix 1: one request ID names one command (GF1, AC2) and heads stay safe integers (GF2, S12-GC1).

A request ID that another command, another R5 method or another campaign already holds
gives 409 ``conflict`` with the request-conflict reason of the command sent, writes
nothing and calls no model. Only the same request on the same command is a replay.
"""

from __future__ import annotations

from types import SimpleNamespace
import uuid

import pytest

from decisions_support import (api, build_f12, completed_offer, confirmable, heads, make_app, model_options, recommend, snapshot,
                               start)

SAFE = 9_007_199_254_740_991


def new_id() -> str:
    return str(uuid.uuid4())


@pytest.fixture
def journey(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    options = model_options(fixture.db)
    app = make_app(fixture, **options)
    client = api(app)
    return SimpleNamespace(fixture=fixture, app=app, client=client, campaign=start(client, fixture.brief()),
                           transport=options['model_transport'])


def refused(result: tuple[int, dict], reason: str) -> None:
    status, document = result
    assert status == 409, document
    assert (document['error']['code'], document['error']['reason']) == ('conflict', reason)


def generated(j, method: str = 'deterministic', **options) -> dict:
    status, result = recommend(j.client, j.campaign, method=method, **options)
    assert status == 200 and result['receipt']['shortlist_id'], result
    return result['receipt']


def compare(j, request_id: str, campaign: dict | None = None):
    campaign = campaign or j.campaign
    return j.client.command(f"/campaigns/{campaign['campaign_id']}/comparisons", target=campaign['brief_id'], expected_head=1,
                            payload={'interpretation_id': None}, request_id=request_id)


def interpret(j, request_id: str, campaign: dict | None = None, head: int = 1):
    campaign = campaign or j.campaign
    return j.client.command(f"/campaigns/{campaign['campaign_id']}/interpretations", target=campaign['brief_id'],
                            expected_head=head, payload={}, request_id=request_id)


def revise(j, request_id: str, campaign: dict | None = None, head: int = 1):
    campaign = campaign or j.campaign
    return j.client.command(f"/campaigns/{campaign['campaign_id']}/briefs", expected_head=head,
                            payload={'brief': j.fixture.brief(objective='Orbelle skincare revised')}, request_id=request_id)


def curate(j, request_id: str, shortlist_id: str, head: int = 1):
    item = next(i for i in j.client.get(f'/shortlists/{shortlist_id}')[1]['data']['selected'] if i['reason'] is not None)
    return j.client.command(f'/shortlists/{shortlist_id}/curations', expected_head=head,
                            payload={'selections': [confirmable(item)], 'confirmed': True}, request_id=request_id)


def admit(j, request_id: str, shortlist_id: str):
    return j.client.command(f'/shortlists/{shortlist_id}/discovery-admission', payload={}, request_id=request_id)


# --- GF1: R5 with a changed method ---------------------------------------------------------------------------------------

@pytest.mark.parametrize(('first', 'second', 'reason'), [('deterministic', 'ranked', 'ranking_request_conflict'),
                                                         ('ranked', 'deterministic', 'shortlist_request_conflict')])
@pytest.mark.parametrize('shortlist_head', [0, 1], ids=['stale-heads', 'current-heads'])
def test_gf1_r5_same_request_with_a_changed_method_is_a_request_conflict(journey, first, second, reason, shortlist_head):
    request_id = new_id()
    receipt = generated(journey, first, request_id=request_id)
    assert receipt['version'] == 1
    calls, before = len(journey.transport.calls), snapshot(journey.fixture.db)
    refused(recommend(journey.client, journey.campaign, method=second, shortlist_version=shortlist_head, request_id=request_id), reason)
    assert snapshot(journey.fixture.db) == before
    assert len(journey.transport.calls) == calls


@pytest.mark.parametrize('method', ['deterministic', 'ranked'])
def test_gf1_r5_same_request_and_same_method_stays_a_duplicate(journey, method):
    request_id = new_id()
    receipt = generated(journey, method, request_id=request_id)
    calls, before = len(journey.transport.calls), snapshot(journey.fixture.db)
    status, again = recommend(journey.client, journey.campaign, method=method, request_id=request_id)
    assert status == 200
    assert (again['receipt']['status'], again['receipt']['shortlist_id']) == ('duplicate', receipt['shortlist_id'])
    assert snapshot(journey.fixture.db) == before
    assert len(journey.transport.calls) == calls


# --- GF1 class check: one request ID across commands -----------------------------------------------------------------------

def test_gf1_r1_with_a_request_id_of_a_comparison_is_a_campaign_request_conflict(journey):
    request_id = new_id()
    assert compare(journey, request_id)[0] == 200
    before = snapshot(journey.fixture.db)
    refused(journey.client.command('/campaigns', payload={'brief': journey.fixture.brief()}, request_id=request_id),
            'campaign_request_conflict')
    assert snapshot(journey.fixture.db) == before
    assert journey.client.command('/campaigns', payload={'brief': journey.fixture.brief()})[0] == 200


def test_gf1_r2_with_a_request_id_of_a_comparison_is_a_campaign_request_conflict(journey):
    request_id = new_id()
    assert compare(journey, request_id)[0] == 200
    before = snapshot(journey.fixture.db)
    refused(revise(journey, request_id), 'campaign_request_conflict')
    assert snapshot(journey.fixture.db) == before
    assert revise(journey, new_id())[0] == 200


def test_gf1_r3_with_a_request_id_of_a_comparison_is_an_interpretation_request_conflict(journey):
    request_id = new_id()
    assert compare(journey, request_id)[0] == 200
    calls, before = len(journey.transport.calls), snapshot(journey.fixture.db)
    refused(interpret(journey, request_id), 'criteria_interpretation_request_conflict')
    assert snapshot(journey.fixture.db) == before
    assert len(journey.transport.calls) == calls


def test_gf1_r4_with_a_request_id_of_a_shortlist_is_a_comparison_request_conflict(journey):
    request_id = new_id()
    generated(journey, request_id=request_id)
    before = snapshot(journey.fixture.db)
    refused(compare(journey, request_id), 'comparison_request_conflict')
    assert snapshot(journey.fixture.db) == before
    assert compare(journey, new_id())[0] == 200


@pytest.mark.parametrize(('method', 'reason'), [('deterministic', 'shortlist_request_conflict'), ('ranked', 'ranking_request_conflict')])
def test_gf1_r5_with_a_request_id_of_a_comparison_is_a_request_conflict(journey, method, reason):
    request_id = new_id()
    assert compare(journey, request_id)[0] == 200
    calls, before = len(journey.transport.calls), snapshot(journey.fixture.db)
    refused(recommend(journey.client, journey.campaign, method=method, request_id=request_id), reason)
    assert snapshot(journey.fixture.db) == before
    assert len(journey.transport.calls) == calls


def test_gf1_r6_with_a_request_id_of_a_comparison_is_a_shortlist_request_conflict(journey):
    shortlist_id = generated(journey)['shortlist_id']
    request_id = new_id()
    assert compare(journey, request_id)[0] == 200
    before = snapshot(journey.fixture.db)
    refused(curate(journey, request_id, shortlist_id), 'shortlist_request_conflict')
    assert snapshot(journey.fixture.db) == before
    assert curate(journey, new_id(), shortlist_id)[0] == 200


def test_gf1_r7_with_a_request_id_of_a_shortlist_is_a_shortlist_request_conflict(journey):
    request_id = new_id()
    shortlist_id = generated(journey, request_id=request_id)['shortlist_id']
    before = snapshot(journey.fixture.db)
    refused(admit(journey, request_id, shortlist_id), 'shortlist_request_conflict')
    assert snapshot(journey.fixture.db) == before
    assert admit(journey, new_id(), shortlist_id)[0] == 200


# --- GF1 class check: one request ID across two campaigns ------------------------------------------------------------------

@pytest.mark.parametrize('command', ['r2', 'r3', 'r4', 'r5-deterministic', 'r5-ranked', 'r6'])
def test_gf1_the_same_request_id_in_a_second_campaign_is_a_request_conflict(journey, command):
    other = start(journey.client, journey.fixture.brief(objective='Second campaign'))
    second = SimpleNamespace(**{**vars(journey), 'campaign': other})
    first_shortlist = generated(journey)['shortlist_id'] if command == 'r6' else None
    other_shortlist = generated(second)['shortlist_id'] if command == 'r6' else None
    request_id = new_id()
    send, reason = {
        'r2': (lambda j, shortlist: revise(j, request_id), 'campaign_request_conflict'),
        'r3': (lambda j, shortlist: interpret(j, request_id), 'criteria_interpretation_request_conflict'),
        'r4': (lambda j, shortlist: compare(j, request_id), 'comparison_request_conflict'),
        'r5-deterministic': (lambda j, shortlist: recommend(j.client, j.campaign, request_id=request_id), 'shortlist_request_conflict'),
        'r5-ranked': (lambda j, shortlist: recommend(j.client, j.campaign, method='ranked', request_id=request_id),
                      'ranking_request_conflict'),
        'r6': (lambda j, shortlist: curate(j, request_id, shortlist), 'shortlist_request_conflict'),
    }[command]
    status, result = send(journey, first_shortlist)
    assert status == 200, result
    calls, before = len(journey.transport.calls), snapshot(journey.fixture.db)
    refused(send(second, other_shortlist), reason)
    assert snapshot(journey.fixture.db) == before
    assert len(journey.transport.calls) == calls


# --- GF1 class check: R8 -----------------------------------------------------------------------------------------------------

@pytest.fixture
def offered(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = api(app)
    offer = completed_offer(app, fixture, client)
    return SimpleNamespace(fixture=fixture, app=app, client=client, offer=offer,
                           campaign={'campaign_id': offer['campaign_id'], 'brief_id': offer['brief_id']})


def accept(o, request_id: str, *, brief_version: int = 1, shortlist_version: int = 1):
    return o.client.command(f"/regeneration-offers/{o.offer['event_id']}/accept", target=o.offer['brief_id'],
                            expected_head=heads(brief_version, shortlist_version), payload={'interpretation_id': None},
                            request_id=request_id)


def test_gf1_r8_with_a_request_id_of_a_comparison_is_a_regeneration_request_conflict(offered):
    request_id = new_id()
    assert compare(offered, request_id)[0] == 200
    before = snapshot(offered.fixture.db)
    refused(accept(offered, request_id), 'campaign_regeneration_request_conflict')
    assert snapshot(offered.fixture.db) == before
    status, result = accept(offered, new_id())
    assert status == 200 and result['receipt']['status'] == 'generated'


def test_gf1_r5_with_a_request_id_of_a_regeneration_is_a_shortlist_request_conflict(offered):
    request_id = new_id()
    status, result = accept(offered, request_id)
    assert status == 200 and result['receipt']['successor_shortlist_id']
    before = snapshot(offered.fixture.db)
    refused(recommend(offered.client, offered.campaign, shortlist_version=2, request_id=request_id), 'shortlist_request_conflict')
    assert snapshot(offered.fixture.db) == before


# --- GF2: heads above the client safe-integer bound -------------------------------------------------------------------------

def head_commands(j, shortlist_id: str):
    """Each command head of R2-R6 as ``(name, send(value), named head)``; ``send`` uses a new request ID."""
    campaign = j.campaign
    return [
        ('r2', lambda value: revise(j, new_id(), head=value), 'brief_version'),
        ('r3', lambda value: interpret(j, new_id(), head=value), 'brief_version'),
        ('r4', lambda value: j.client.command(f"/campaigns/{campaign['campaign_id']}/comparisons", target=campaign['brief_id'],
                                              expected_head=value, payload={'interpretation_id': None}), 'brief_version'),
        ('r5-brief', lambda value: recommend(j.client, campaign, brief_version=value, shortlist_version=1), 'brief_version'),
        ('r5-shortlist', lambda value: recommend(j.client, campaign, shortlist_version=value), 'shortlist_version'),
        ('r6', lambda value: curate(j, new_id(), shortlist_id, head=value), 'shortlist_version'),
    ]


@pytest.mark.parametrize('value', [SAFE + 1, 10 ** 20], ids=['safe-plus-one', 'ten-to-twenty'])
def test_gf2_each_head_above_the_safe_integer_bound_is_400_and_writes_nothing(journey, value):
    shortlist_id = generated(journey)['shortlist_id']
    for name, send, _ in head_commands(journey, shortlist_id):
        before = snapshot(journey.fixture.db)
        status, result = send(value)
        assert (status, result['error']['code']) == (400, 'invalid_request'), name
        assert snapshot(journey.fixture.db) == before, name


def test_gf2_a_head_at_the_safe_integer_bound_is_a_stale_head_with_integer_heads(journey):
    shortlist_id = generated(journey)['shortlist_id']
    current = {'brief_version': 1, 'shortlist_version': 1}
    for name, send, head in head_commands(journey, shortlist_id):
        before = snapshot(journey.fixture.db)
        status, result = send(SAFE)
        assert status == 409, (name, result)
        error = result['error']
        assert (error['reason'], error['expected_head'], error['current_head']) == (f'{head}_conflict', SAFE, current[head]), name
        assert type(error['expected_head']) is int and type(error['current_head']) is int
        assert snapshot(journey.fixture.db) == before, name


@pytest.mark.parametrize(('field', 'reason'), [('brief_version', 'brief_version_conflict'), ('shortlist_version', 'shortlist_version_conflict')])
def test_gf2_r8_heads_above_the_bound_are_400_and_at_the_bound_are_stale(offered, field, reason):
    current = {'brief_version': 1, 'shortlist_version': 1}
    before = snapshot(offered.fixture.db)
    for value in (SAFE + 1, 10 ** 20):
        status, result = accept(offered, new_id(), **{**current, field: value})
        assert (status, result['error']['code']) == (400, 'invalid_request')
    assert snapshot(offered.fixture.db) == before
    status, result = accept(offered, new_id(), **{**current, field: SAFE})
    assert status == 409
    assert (result['error']['reason'], result['error']['expected_head'], result['error']['current_head']) == (reason, SAFE, 1)
    assert snapshot(offered.fixture.db) == before


def test_gf2_r7_head_must_stay_null(journey):
    shortlist_id = generated(journey)['shortlist_id']
    before = snapshot(journey.fixture.db)
    for value in (SAFE + 1, 1):
        status, result = journey.client.command(f'/shortlists/{shortlist_id}/discovery-admission', expected_head=value, payload={})
        assert (status, result['error']['code']) == (400, 'invalid_request')
    assert snapshot(journey.fixture.db) == before


# --- S12-R1-C1: a replay with a changed head is a request conflict ----------------------------------------------------------

def test_gf1_r4_same_request_with_a_changed_expected_head_is_a_comparison_request_conflict(journey):
    request_id = new_id()
    campaign = journey.campaign

    def send(head: int):
        return journey.client.command(f"/campaigns/{campaign['campaign_id']}/comparisons", target=campaign['brief_id'],
                                      expected_head=head, payload={'interpretation_id': None}, request_id=request_id)

    status, first = send(1)
    assert (status, first['receipt']['status']) == (200, 'prepared'), first
    before = snapshot(journey.fixture.db)
    status, again = send(1)
    assert status == 200
    assert (again['receipt']['status'], again['receipt']['comparison_id']) == ('duplicate', first['receipt']['comparison_id'])
    refused(send(2), 'comparison_request_conflict')
    assert snapshot(journey.fixture.db) == before


def test_c1_class_check_each_replay_with_a_changed_head_is_a_request_conflict(journey):
    """R3, R6 and R2 (R2 last: it moves the brief head); R5 and R8 below. The owner digest holds the sent head."""
    shortlist_id = generated(journey)['shortlist_id']
    campaign = journey.campaign
    cases = [
        ('r3', lambda request_id, head: interpret(journey, request_id, head=head), (1, 2), 'criteria_interpretation_request_conflict'),
        ('r6', lambda request_id, head: curate(journey, request_id, shortlist_id, head=head), (1, 2), 'shortlist_request_conflict'),
        ('r2', lambda request_id, head: revise(journey, request_id, head=head), (1, 2), 'campaign_request_conflict'),
    ]
    for name, send, (head, changed), reason in cases:
        request_id = new_id()
        status, result = send(request_id, head)
        assert status == 200, (name, result)
        calls, before = len(journey.transport.calls), snapshot(journey.fixture.db)
        refused(send(request_id, changed), reason)
        assert snapshot(journey.fixture.db) == before, name
        assert len(journey.transport.calls) == calls, name


@pytest.mark.parametrize(('method', 'reason'), [('deterministic', 'shortlist_request_conflict'), ('ranked', 'ranking_request_conflict')])
@pytest.mark.parametrize('changed', [{'brief_version': 2}, {'shortlist_version': 2}], ids=['brief-head', 'shortlist-head'])
def test_c1_class_check_r5_replay_with_a_changed_head_is_a_request_conflict(journey, method, reason, changed):
    request_id = new_id()
    receipt = generated(journey, method, shortlist_version=0, request_id=request_id)
    assert receipt['version'] == 1
    calls, before = len(journey.transport.calls), snapshot(journey.fixture.db)
    heads_sent = {'brief_version': 1, 'shortlist_version': 0, **changed}
    refused(recommend(journey.client, journey.campaign, method=method, request_id=request_id, **heads_sent), reason)
    assert snapshot(journey.fixture.db) == before
    assert len(journey.transport.calls) == calls


@pytest.mark.parametrize('changed', [{'brief_version': 2}, {'shortlist_version': 2}], ids=['brief-head', 'shortlist-head'])
def test_c1_class_check_r8_replay_with_a_changed_head_is_a_regeneration_request_conflict(offered, changed):
    request_id = new_id()
    status, result = accept(offered, request_id)
    assert status == 200 and result['receipt']['successor_shortlist_id'], result
    before = snapshot(offered.fixture.db)
    refused(accept(offered, request_id, **{'brief_version': 1, 'shortlist_version': 1, **changed}),
            'campaign_regeneration_request_conflict')
    assert snapshot(offered.fixture.db) == before
