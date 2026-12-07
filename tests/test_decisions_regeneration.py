"""S12 regeneration R8, R15 and R16 over F12-tiktok (AC9, AC10, E24 R15/R16 parts, E39, E40)."""

from __future__ import annotations

import uuid

import pytest
from psycopg import sql as psql

from decisions_support import (DISCOVERED, FaultyRoute, api, body, build_f12, completed_offer, counts, heads, make_app, model_options, recommend,
                               restart, run_discovery, completion_event, snapshot, sql, start)

UNREADABLE = {'state': 'unreadable', 'code': 'campaign_regeneration_unreadable'}


def accept(client, offer: dict, *, brief_version: int = 1, shortlist_version: int = 1, request_id: str | None = None,
           brief_id: str | None = None) -> tuple[int, dict]:
    return client.command(f"/regeneration-offers/{offer['event_id']}/accept", target=brief_id or offer['brief_id'],
                          expected_head=heads(brief_version, shortlist_version), payload={'interpretation_id': None},
                          request_id=request_id)


def versions(fixture) -> list[tuple[int, str]]:
    return [(r['version'], r['status']) for r in sql(fixture.db, 'SELECT version,status FROM shortlist_revisions ORDER BY version')]


@pytest.fixture
def offered(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = api(app)
    return fixture, app, client, completed_offer(app, fixture, client)


def test_e58_offer_then_one_successor_and_the_exact_repeat_is_duplicate(offered):
    fixture, app, client, offer = offered
    original = app.campaigns.read_shortlist(offer['shortlist_id'], app.actor)
    status, read = client.get(f"/regeneration-offers/{offer['event_id']}")
    assert status == 200 and read['content_state'] == 'source_free'
    data = read['data']
    assert read['allowed_actions'] == ['accept_regeneration']
    assert (data['event_id'], data['task_id'], data['source_shortlist_id'], data['method']) == (
        offer['event_id'], offer['task_id'], offer['shortlist_id'], 'deterministic')
    assert data['outcome'] in {'usable_update', 'partial_update'}
    assert data['campaign'] == {'campaign_id': offer['campaign_id'], 'brief_version': 1, 'shortlist_version': 1,
                                'brief_id': offer['brief_id'], 'interpretations': [], 'interpretation_count': 0,
                                'interpretations_truncated': False}
    assert (data['successor_shortlist_id'], data['actions'], data['action_count'], data['actions_truncated']) == (None, [], 0, False)
    assert len(app.inbox.list(app.actor)) == 1
    request_id = str(uuid.uuid4())
    status, result = accept(client, offer, request_id=request_id)
    assert status == 200
    receipt = result['receipt']
    assert (receipt['status'], receipt['regeneration_request_id'], receipt['reason']) == ('generated', request_id, None)
    assert receipt['successor_shortlist_id']
    assert receipt['disposition']['status'] == 'submitted'
    repeat = accept(client, offer, request_id=request_id)[1]['receipt']
    assert repeat == {**receipt, 'status': 'duplicate'}
    assert versions(fixture) == [(1, 'generated'), (2, 'generated')]
    assert app.campaigns.read_shortlist(offer['shortlist_id'], app.actor)['selected'] == original['selected']
    assert original['selected']
    # AC12: the synthetic discovered account never counts in a successor that an S12 command makes.
    successor = app.campaigns.read_shortlist(receipt['successor_shortlist_id'], app.actor, include_synthetic=True)['selected']
    natives = [item['account_key']['native_id'] for item in successor]
    assert natives and DISCOVERED not in natives
    assert sql(fixture.db, "SELECT count(*) AS n FROM comparison_candidates WHERE account_key->>'native_id'=%s", (DISCOVERED,))[0]['n'] == 0
    assert sql(fixture.db, 'SELECT count(*) AS n FROM external_identities WHERE native_id=%s', (DISCOVERED,))[0]['n'] >= 1
    after = client.get(f"/regeneration-offers/{offer['event_id']}")[1]
    assert after['data']['successor_shortlist_id'] == receipt['successor_shortlist_id'] and after['allowed_actions'] == []
    action = after['data']['actions'][0]
    assert (action['request_id'], action['initiator']['kind'], action['producer']['kind']) == (request_id, 'human', 'automation')
    assert action['outcome']['shortlist_id'] == receipt['successor_shortlist_id']
    regeneration = client.get(f'/regenerations/{request_id}')[1]['data']
    assert regeneration['outcome']['shortlist_id'] == receipt['successor_shortlist_id'] and regeneration['ranked'] is False
    assert client.get(f'/regenerations/{uuid.uuid4()}')[1]['error']['reason'] == 'campaign_regeneration_not_found'


def test_e72_a_second_new_request_with_current_heads_returns_the_first_successor(offered):
    fixture, _, client, offer = offered
    first_request = str(uuid.uuid4())
    first = accept(client, offer, request_id=first_request)[1]['receipt']
    current = client.get(f"/regeneration-offers/{offer['event_id']}")[1]['data']['campaign']
    assert (current['brief_version'], current['shortlist_version']) == (1, 2)
    before = snapshot(fixture.db)
    status, result = accept(client, offer, shortlist_version=2)
    assert status == 200
    receipt = result['receipt']
    assert (receipt['status'], receipt['regeneration_request_id'], receipt['successor_shortlist_id']) == (
        'duplicate', first_request, first['successor_shortlist_id'])
    assert snapshot(fixture.db) == before
    assert sql(fixture.db, 'SELECT shortlist_version FROM campaigns')[0]['shortlist_version'] == 2
    assert client.get(f"/regeneration-offers/{offer['event_id']}")[1]['allowed_actions'] == []


def test_ac10_new_request_with_old_heads_after_a_successor_is_a_shortlist_conflict(offered):
    fixture, _, client, offer = offered
    accept(client, offer)
    before = snapshot(fixture.db)
    status, result = accept(client, offer)
    assert status == 409
    assert (result['error']['reason'], result['error']['expected_head'], result['error']['current_head']) == (
        'shortlist_version_conflict', 1, 2)
    assert snapshot(fixture.db) == before


def test_e55_stale_brief_head_on_accept_gives_integer_heads_and_no_row(offered):
    fixture, _, client, offer = offered
    status, revised = client.command(f"/campaigns/{offer['campaign_id']}/briefs", expected_head=1,
                                     payload={'brief': fixture.brief(objective='Orbelle skincare v2')})
    assert status == 200
    before = snapshot(fixture.db)
    status, result = accept(client, offer, brief_version=1)
    assert status == 409
    assert (result['error']['code'], result['error']['reason'], result['error']['expected_head'], result['error']['current_head']) == (
        'conflict', 'brief_version_conflict', 1, 2)
    assert snapshot(fixture.db) == before
    status, result = accept(client, offer, brief_version=2, brief_id=revised['receipt']['brief_id'])
    assert status == 200 and result['receipt']['status'] == 'generated'


def test_e11_curated_revision_keeps_its_source_and_regeneration_uses_the_saved_method(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    generated = recommend(client, campaign)[1]['receipt']
    curated = client.command(f"/shortlists/{generated['shortlist_id']}/curations", expected_head=1,
                             payload={'selections': [], 'confirmed': True})[1]['receipt']
    run_discovery(fixture, generated['disposition']['task_id'])
    offer = {**campaign, 'event_id': completion_event(app)['event_id']}
    receipt = accept(client, offer, shortlist_version=2)[1]['receipt']
    assert receipt['status'] == 'generated'
    history = client.get(f"/campaigns/{campaign['campaign_id']}/shortlists")[1]['data']['shortlists']
    assert [(s['version'], s['method_label'], s['source_shortlist_id']) for s in history] == [
        (3, 'automated_deterministic_unranked', None), (2, 'human_curated', generated['shortlist_id']),
        (1, 'automated_deterministic_unranked', None)]
    assert history[0]['shortlist_id'] == receipt['successor_shortlist_id'] and history[1]['shortlist_id'] == curated['shortlist_id']


def test_e10_ranked_original_is_blocked_after_the_model_configuration_is_removed(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture, **model_options(fixture.db))
    client = api(app)
    campaign = start(client, fixture.brief())
    status, result = recommend(client, campaign, method='ranked')
    assert status == 200 and result['receipt']['status'] == 'succeeded', result
    assert result['receipt']['version'] == 1 and result['receipt']['disposition']['status'] == 'submitted'
    run_discovery(fixture, result['receipt']['disposition']['task_id'])
    unconfigured = make_app(fixture)
    client = api(unconfigured)
    offer = {**campaign, 'event_id': completion_event(unconfigured)['event_id']}
    assert client.get(f"/regeneration-offers/{offer['event_id']}")[1]['data']['method'] == 'ranked'
    status, result = accept(client, offer)
    assert status == 200
    receipt = result['receipt']
    assert (receipt['status'], receipt['reason'], receipt['successor_shortlist_id'], receipt['disposition']) == (
        'blocked', 'model_route_unavailable', None, None)
    assert versions(fixture) == [(1, 'generated')]
    assert client.get(f"/regenerations/{receipt['regeneration_request_id']}")[1]['data']['ranked'] is True


def test_e39_server_two_admission_failure_on_accept_keeps_the_successor_not_recorded(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    route = FaultyRoute(fixture.route, {2}, OSError('disk'))
    app = make_app(fixture, offline_route=route)
    client = api(app)
    offer = completed_offer(app, fixture, client)
    request_id = str(uuid.uuid4())
    status, result = accept(client, offer, request_id=request_id)
    assert status == 200
    receipt = result['receipt']
    assert receipt['status'] == 'generated' and receipt['successor_shortlist_id']
    assert receipt['disposition'] == {'status': 'not_recorded', 'reason': None, 'task_id': None}
    assert result['allowed_actions'] == ['retry_discovery_admission']
    assert route.calls == [1, 2]
    outcome = client.get(f'/regenerations/{request_id}')[1]['data']['outcome']
    assert outcome['shortlist_id'] == receipt['successor_shortlist_id']


def test_accept_by_a_non_human_reviewer_is_configuration_required(offered):
    from decisions_support import automation_reviewer
    fixture, app, client, offer = offered
    automation_reviewer(app)
    before = snapshot(fixture.db)
    status, result = accept(client, offer)
    assert (status, result['error']['reason']) == (503, 'human_action_required')
    assert snapshot(fixture.db) == before


BAD = ['9' * 5_000, '-' + '9' * 5_000, '9' * 4_300, '-' + '9' * 4_300, '1' + '0' * 400, '-1' + '0' * 400, '1e400', '-1',
       '9007199254740992', 'true', '"x"', '[' * 33 + ']' * 33, '[' * 10_000 + ']' * 10_000]


def test_e24_unreadable_regeneration_outcome_is_marked_in_r15_and_r16(offered):
    fixture, _, client, offer = offered
    request_id = str(uuid.uuid4())
    accept(client, offer, request_id=request_id)
    clean = client.get(f'/regenerations/{request_id}')[1]['data']
    stored = sql(fixture.db, 'SELECT outcome::text AS outcome FROM campaign_regeneration_requests')[0]['outcome']
    assert BAD
    for shape in ('leaf', 'whole'):
        for value in BAD:
            target = psql.SQL("jsonb_set(outcome,'{version}',%s::jsonb)" if shape == 'leaf' else '%s::jsonb')
            sql(fixture.db, psql.SQL('UPDATE campaign_regeneration_requests SET outcome={}').format(target), (value,))
            status, read = client.get(f'/regenerations/{request_id}')
            assert status == 200 and read['data']['outcome'] == UNREADABLE, (shape, value[:20])
            assert {k: v for k, v in read['data'].items() if k != 'outcome'} == {k: v for k, v in clean.items() if k != 'outcome'}
            status, offer_read = client.get(f"/regeneration-offers/{offer['event_id']}")
            assert status == 200 and offer_read['data']['actions'][0]['outcome'] == UNREADABLE
            sql(fixture.db, 'UPDATE campaign_regeneration_requests SET outcome=%s::jsonb', (stored,))
    for control in ('0', '9007199254740991'):
        sql(fixture.db, "UPDATE campaign_regeneration_requests SET outcome=jsonb_set(outcome,'{version}',%s::jsonb)", (control,))
        assert client.get(f'/regenerations/{request_id}')[1]['data']['outcome']['version'] == int(control)
    sql(fixture.db, 'UPDATE campaign_regeneration_requests SET outcome=%s::jsonb', (stored,))
    assert client.get(f'/regenerations/{request_id}')[1]['data'] == clean


def test_e40_every_s12_get_writes_no_row_including_after_restart(offered):
    fixture, app, client, offer = offered
    request_id = str(uuid.uuid4())
    successor = accept(client, offer, request_id=request_id)[1]['receipt']['successor_shortlist_id']
    interpretation = client.command(f"/campaigns/{offer['campaign_id']}/interpretations", target=offer['brief_id'],
                                    expected_head=1)[1]['receipt']['interpretation_id']
    comparison = sql(fixture.db, 'SELECT comparison_id FROM shortlist_revisions WHERE id=%s', (successor,))[0]['comparison_id']
    paths = [f"/briefs/{offer['brief_id']}", f"/campaigns/{offer['campaign_id']}/briefs", f"/campaigns/{offer['campaign_id']}/shortlists",
             f'/interpretations/{interpretation}', f"/regeneration-offers/{offer['event_id']}", f'/regenerations/{request_id}',
             f"/briefs/{offer['brief_id']}/interpretations", f'/comparisons/{comparison}', f"/shortlists/{offer['shortlist_id']}",
             f'/shortlists/{successor}']
    before, rows = snapshot(fixture.db), counts(fixture.db)
    for reader in (client, api(restart(app, fixture))):
        statuses = [reader.get(path)[0] for path in paths]
        assert statuses[:7] == [200] * 7
    assert counts(fixture.db) == rows and snapshot(fixture.db) == before


def test_accept_refuses_a_malformed_event_id_and_an_unknown_event(offered):
    fixture, _, client, offer = offered
    status, result = client.post('/regeneration-offers/not-a-uuid/accept', body(target=offer['brief_id'], expected_head=heads(1, 1),
                                                                                 payload={'interpretation_id': None}))
    assert (status, result['error']['reason']) == (400, None)
    status, result = accept(client, {**offer, 'event_id': str(uuid.uuid4())})
    assert (status, result['error']['code'], result['error']['reason']) == (404, 'not_found', 'completion_event_not_found')
    assert counts(fixture.db)['campaign_regeneration_requests'] == 0


# --- S12-R3-B3: the offer read lists the 20 newest interpretations and actions --------------------------------------------------

def test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts(stack, tmp_path):
    from decisions_support import C_TOPIC, MIB, interpretation_options
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture, **interpretation_options(fixture.db, [C_TOPIC]))
    client = api(app)
    offer = completed_offer(app, fixture, client)
    status, revised = client.command(f"/campaigns/{offer['campaign_id']}/briefs", expected_head=1,
                                     payload={'brief': fixture.brief(original_input='Orbelle skincare with a glow routine')})
    assert status == 200, revised
    brief_id = revised['receipt']['brief_id']
    status, result = client.command(f"/campaigns/{offer['campaign_id']}/interpretations", target=brief_id, expected_head=2)
    assert status == 200 and result['receipt']['status'] == 'succeeded', result
    data = client.get(f"/regeneration-offers/{offer['event_id']}")[1]['data']
    assert (data['campaign']['interpretation_count'], data['campaign']['interpretations_truncated']) == (1, False)
    assert (data['action_count'], data['actions_truncated']) == (0, False)
    # Review round 3 C9: 10,000 SQL copies of the succeeded interpretation (newer than the original).
    sql(fixture.db, "INSERT INTO campaign_criteria_interpretations (id,campaign_id,brief_id,request_id,request_digest,requested_by,status,"
                    "reason,configuration,operation_id,usage,executable_profile,recorded_at,finished_at) "
                    "SELECT gen_random_uuid(),campaign_id,brief_id,request_id||'-'||g,request_digest,requested_by,status,reason,configuration,"
                    "NULL,usage,executable_profile,recorded_at+g*interval '1 second',finished_at FROM campaign_criteria_interpretations, "
                    'generate_series(1,10000) g WHERE id=%s', (result['receipt']['interpretation_id'],))
    first = str(uuid.uuid4())
    status, accepted = accept(client, offer, brief_version=2, brief_id=brief_id, request_id=first)
    assert status == 200 and accepted['receipt']['status'] == 'generated', accepted
    # 24 SQL copies of the one action, each newer than the one before it.
    sql(fixture.db, "INSERT INTO campaign_regeneration_requests (workspace_id,request_id,event_id,source_shortlist_id,request_digest,body,"
                    "initiator_id,producer_id,ranked,recommendation_request_id,outcome,recorded_at) "
                    "SELECT workspace_id,request_id||'-'||g,event_id,source_shortlist_id,request_digest,body,initiator_id,producer_id,ranked,"
                    "recommendation_request_id||'-'||g,outcome,recorded_at+g*interval '1 second' FROM campaign_regeneration_requests, "
                    'generate_series(1,24) g WHERE request_id=%s', (first,))
    response = client.app.api.handle('GET', f"/api/v1/regeneration-offers/{offer['event_id']}")
    assert response.status == 200 and len(response.body) <= MIB
    import json
    data = json.loads(response.body)['data']
    newest = sql(fixture.db, "SELECT id FROM campaign_criteria_interpretations WHERE brief_id=%s AND status='succeeded' "
                             'ORDER BY recorded_at DESC,id DESC LIMIT 20', (brief_id,))
    assert [i['interpretation_id'] for i in data['campaign']['interpretations']] == [str(row['id']) for row in newest]
    assert (data['campaign']['interpretation_count'], data['campaign']['interpretations_truncated']) == (10_001, True)
    actions = sql(fixture.db, 'SELECT request_id FROM campaign_regeneration_requests WHERE event_id=%s ORDER BY recorded_at DESC,request_id DESC',
                  (offer['event_id'],))
    assert len(actions) == 25 and [a['request_id'] for a in data['actions']] == [row['request_id'] for row in actions[:20]]
    assert (data['action_count'], data['actions_truncated']) == (25, True)
    # The successor comes from every action, not only the listed 20.
    assert data['successor_shortlist_id'] is not None
