"""S12 commands R1-R8 through public ``/api/v1`` routes (AC1-AC4, AC8, AC9, AC12 command side).

Fixture values come from ``decisions_support`` (F12 table); each expected value is a
literal or follows from that table.
"""

from __future__ import annotations

import json
import uuid

import psycopg
import pytest

from decisions_support import (A5, ACCOUNTS, HUMAN, PRODUCT_P2, FaultyRoute, api, automation_reviewer, body, build_f12,
                               counts, criterion, deny_campaign_authority, discovery_route, heads, k15_catalog, make_app,
                               recommend, register_catalog, restart, served, snapshot, sql, start, worst_brief)
from smi_ingestion.evidence import EvidenceError

NATIVE = {label: values[0] for label, values in ACCOUNTS.items()}


def selected_natives(app, shortlist_id: str) -> list[str]:
    """Native account IDs of a saved shortlist in saved order (owner read)."""
    saved = app.campaigns.read_shortlist(shortlist_id, HUMAN)
    return [item['account_key']['native_id'] for item in saved['selected']]


def error(result: dict) -> dict:
    return result['error']


# --- R1 / R2 brief bounds and body shape ----------------------------------------------------------------------------

def test_e27_objective_of_2000_code_points_is_kept_and_2001_is_refused(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    saved = start(client, fixture.brief(objective='😀' * 2_000))
    status, read = client.get(f"/briefs/{saved['brief_id']}")
    assert status == 200
    assert read['data']['document']['objective'] == '😀' * 2_000
    assert 'truncated_fields' not in read['data']['document']
    status, refused = client.command('/campaigns', payload={'brief': fixture.brief(objective='😀' * 2_001)})
    assert (status, error(refused)['code'], error(refused)['reason']) == (400, 'invalid_request', 'invalid_brief.objective')
    assert counts(fixture.db)['campaigns'] == 1


@pytest.mark.parametrize(('change', 'reason'), [
    (lambda brief: brief.update(criteria=[criterion(f'c-{i}', 'Label', 'custom', None) for i in range(51)]), 'invalid_brief.criteria'),
    (lambda brief: brief.update(platforms=[f'platform-{i}' for i in range(11)]), 'invalid_brief.platforms'),
    (lambda brief: brief['criteria'][0].update(label='가' * 501), 'invalid_brief.criterion_label'),
    (lambda brief: brief.update(known_accounts=[{'platform': 'instagram', 'namespace': 'public', 'kind': 'account',
                                                 'native_id': 'n' * 101}]), 'invalid_brief.known_account_native_id'),
    (lambda brief: brief.update(context={'fee_notes': 'none'}), 'invalid_brief.context'),
], ids=['51-criteria', '11-platforms', 'label-501', 'native-id-101', 'context-key'])
def test_e62_each_brief_bound_is_refused_with_its_field_reason_and_no_row(stack, tmp_path, change, reason):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    brief = fixture.brief()
    change(brief)
    status, refused = client.command('/campaigns', payload={'brief': brief})
    assert (status, error(refused)['code'], error(refused)['reason']) == (400, 'invalid_request', reason)
    assert counts(fixture.db)['campaigns'] == 0


def test_e62_values_at_each_bound_are_accepted_uncut(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    brief = fixture.brief(platforms=['instagram', *(f'platform-{i}' for i in range(9))],
                          known_accounts=[{'platform': 'instagram', 'namespace': 'public', 'kind': 'account', 'native_id': 'n' * 100}],
                          context={'budget': '가' * 2_000})
    brief['criteria'][0]['label'] = '가' * 500
    saved = start(client, brief)
    document = client.get(f"/briefs/{saved['brief_id']}")[1]['data']['document']
    assert document['criteria'][0]['label'] == '가' * 500
    assert document['known_accounts'][0]['native_id'] == 'n' * 100
    assert document['context']['budget'] == '가' * 2_000
    assert len(document['platforms']) == 10


def test_e68_criterion_id_of_600000_characters_is_refused_and_not_cut(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    brief = fixture.brief()
    brief['criteria'].append(criterion('a' * 600_000, 'Long ID', 'custom', None))
    document = body(payload={'brief': brief})
    assert len(json.dumps(document).encode()) < 1_048_576
    status, refused = client.post('/campaigns', document)
    assert (status, error(refused)['reason']) == (400, 'invalid_brief.criterion_id')
    assert counts(fixture.db)['campaigns'] == 0
    brief['criteria'][-1]['id'] = 'a' * 100
    assert client.post('/campaigns', body(payload={'brief': brief}))[0] == 200


def test_e15_worst_brief_is_saved_and_reopened_unchanged_below_one_mebibyte(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    register_catalog(fixture.db, k15_catalog())
    client = api(make_app(fixture))
    brief = worst_brief()
    saved = start(client, brief)
    response = client.app.api.handle('GET', f"/api/v1/briefs/{saved['brief_id']}")
    assert response.status == 200
    assert len(response.body) <= 1_048_576
    document = json.loads(response.body)['data']['document']
    assert 'truncated_fields' not in document
    assert all('truncated_fields' not in item for item in document['criteria'])
    assert document['original_input'] == '😀' * 20_000
    assert document['objective'] == brief['objective'] and document['target_market'] == brief['target_market']
    assert len(document['criteria']) == 50 and document['criteria'] == brief['criteria']
    assert len(document['known_accounts']) == 100 and document['known_accounts'] == brief['known_accounts']
    assert document['product_ids'] == brief['product_ids'] and len(document['product_ids']) == 50
    assert document['context'] == brief['context']
    assert document['platforms'] == brief['platforms']


def test_e16_nesting_depth_33_is_refused_with_no_campaign(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    nested: object = 'x'
    for _ in range(29):
        nested = [nested]
    document = body(payload={'brief': {**fixture.brief(), 'context': {'budget': nested}}})
    status, refused = client.post('/campaigns', document)
    assert (status, error(refused)['code']) == (400, 'invalid_request')
    assert 'reason' in error(refused)
    assert counts(fixture.db)['campaigns'] == 0
    # Near miss: depth 32 passes the router and reaches the brief check.
    shallow: object = 'x'
    for _ in range(28):
        shallow = [shallow]
    status, refused = client.post('/campaigns', body(payload={'brief': {**fixture.brief(), 'context': {'budget': shallow}}}))
    assert (status, error(refused)['reason']) == (400, 'invalid_brief.context')


def test_e22_body_above_one_mebibyte_is_413_with_no_row(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    document = body(payload={'brief': fixture.brief()})
    raw = json.dumps(document).encode()
    raw = raw[:-1] + b' ' * (1_048_577 - len(raw)) + b'}'
    assert len(raw) == 1_048_577
    status, refused = client.post('/campaigns', raw=raw)
    assert (status, error(refused)['code']) == (413, 'invalid_request')
    assert error(refused)['reason'] is None
    assert counts(fixture.db)['campaigns'] == 0
    assert client.post('/campaigns', raw=raw[:-2] + b'}')[0] == 200


def test_command_body_requires_exactly_the_four_envelope_keys(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    document = body(payload={'brief': fixture.brief()})
    for broken in ({k: v for k, v in document.items() if k != 'target'}, {**document, 'extra': 1}):
        status, refused = client.post('/campaigns', broken)
        assert (status, error(refused)['reason']) == (400, None)
    assert counts(fixture.db)['campaigns'] == 0


@pytest.mark.parametrize('value', ['4' * 4_301, '-1', '0', 'true', '1.0'])
def test_e18_invalid_expected_brief_head_is_400_and_rows_unchanged(stack, tmp_path, value):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    before = snapshot(fixture.db)
    brief = json.dumps(fixture.brief(objective='Orbelle skincare revised'))
    raw = f'{{"request_id": "{uuid.uuid4()}", "target": null, "expected_head": {value}, "payload": {{"brief": {brief}}}}}'.encode()
    status, refused = client.post(f"/campaigns/{campaign['campaign_id']}/briefs", raw=raw)
    assert (status, error(refused)['code']) == (400, 'invalid_request')
    assert snapshot(fixture.db) == before
    control = raw.replace(f'"expected_head": {value}'.encode(), b'"expected_head": 1')
    assert client.post(f"/campaigns/{campaign['campaign_id']}/briefs", raw=control)[0] == 200


def test_path_ids_must_be_canonical_uuids(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    upper = campaign['campaign_id'].upper()
    status, refused = client.command(f'/campaigns/{upper}/briefs', expected_head=1, payload={'brief': fixture.brief()})
    assert (status, error(refused)['reason']) == (400, None)
    assert client.get(f"/briefs/{campaign['brief_id'].upper()}")[0] == 400
    assert client.get(f'/briefs/{uuid.uuid4()}')[0] == 404


# --- R1 replay and conflicts (AC2) ------------------------------------------------------------------------------------

def test_r1_replay_returns_duplicate_with_the_original_ids_after_restart_and_changed_body_conflicts(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    request_id = str(uuid.uuid4())
    first = start(api(app), fixture.brief(), request_id=request_id)
    assert first['status'] == 'created' and first['brief_version'] == 1
    again = start(api(restart(app, fixture)), fixture.brief(), request_id=request_id)
    assert again == {**first, 'status': 'duplicate'}
    before = snapshot(fixture.db)
    status, refused = api(app).command('/campaigns', payload={'brief': fixture.brief(objective='Other')}, request_id=request_id)
    assert (status, error(refused)['code'], error(refused)['reason']) == (409, 'conflict', 'campaign_request_conflict')
    assert snapshot(fixture.db) == before


def test_r2_stale_brief_head_gives_both_integer_heads_and_no_row(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    path = f"/campaigns/{campaign['campaign_id']}/briefs"
    status, revised = client.command(path, expected_head=1, payload={'brief': fixture.brief(objective='Revised')})
    assert (status, revised['receipt']['status'], revised['receipt']['brief_version']) == (200, 'revised', 2)
    before = snapshot(fixture.db)
    status, refused = client.command(path, expected_head=1, payload={'brief': fixture.brief(objective='Stale')})
    assert status == 409
    assert {k: error(refused)[k] for k in ('code', 'retry_kind', 'reason', 'expected_head', 'current_head')} == {
        'code': 'conflict', 'retry_kind': 'new-human-request', 'reason': 'brief_version_conflict', 'expected_head': 1, 'current_head': 2}
    assert snapshot(fixture.db) == before


# --- R5 method (AC1) -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(('payload', 'reason'), [
    ('{"interpretation_id": null}', 'invalid_recommendation_method'),
    ('{"method": null, "interpretation_id": null}', 'invalid_recommendation_method'),
    ('{"method": "Ranked", "interpretation_id": null}', 'invalid_recommendation_method'),
    ('{"method": "deterministic", "method": "ranked", "interpretation_id": null}', None),
    ('{"method": "deterministic", "interpretation_id": null, "producer": "human"}', None),
], ids=['missing', 'null', 'capitalized', 'duplicate-key', 'extra-producer'])
def test_e21_recommendation_method_is_required_and_exact(stack, tmp_path, payload, reason):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    raw = (f'{{"request_id": "{uuid.uuid4()}", "target": "{campaign["brief_id"]}", '
           f'"expected_head": {{"brief_version": 1, "shortlist_version": 0}}, "payload": {payload}}}').encode()
    status, refused = client.post(f"/campaigns/{campaign['campaign_id']}/recommendations", raw=raw)
    assert (status, error(refused)['code'], error(refused)['reason']) == (400, 'invalid_request', reason)
    rows = counts(fixture.db)
    assert rows['shortlist_revisions'] == 0 and rows['comparison_drafts'] == 0


@pytest.mark.parametrize('route', ['start', 'revise', 'interpret', 'compare', 'recommend', 'curate', 'admit', 'accept'])
def test_e12_include_synthetic_in_any_command_payload_is_refused(stack, tmp_path, route):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    any_id = str(uuid.uuid4())
    commands = {
        'start': ('/campaigns', None, None, {'brief': fixture.brief()}),
        'revise': (f"/campaigns/{campaign['campaign_id']}/briefs", None, 1, {'brief': fixture.brief()}),
        'interpret': (f"/campaigns/{campaign['campaign_id']}/interpretations", campaign['brief_id'], 1, {}),
        'compare': (f"/campaigns/{campaign['campaign_id']}/comparisons", campaign['brief_id'], 1, {'interpretation_id': None}),
        'recommend': (f"/campaigns/{campaign['campaign_id']}/recommendations", campaign['brief_id'], heads(1, 0),
                      {'method': 'deterministic', 'interpretation_id': None}),
        'curate': (f'/shortlists/{any_id}/curations', None, 0, {'selections': [], 'confirmed': True}),
        'admit': (f'/shortlists/{any_id}/discovery-admission', None, None, {}),
        'accept': (f'/regeneration-offers/{any_id}/accept', campaign['brief_id'], heads(1, 0), {'interpretation_id': None}),
    }
    path, target, expected, payload = commands[route]
    before = snapshot(fixture.db)
    status, refused = client.command(path, target=target, expected_head=expected, payload={**payload, 'include_synthetic': True})
    assert (status, error(refused)['code']) == (400, 'invalid_request')
    assert snapshot(fixture.db) == before


# --- R5 deterministic, ranked and empty outcomes ---------------------------------------------------------------------

def test_e05_ranked_recommendation_without_a_model_route_is_blocked_with_no_shortlist(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    status, result = recommend(client, campaign, method='ranked')
    assert status == 200
    receipt = result['receipt']
    assert receipt['status'] == 'blocked' and receipt['reason'] == 'model_route_unavailable'
    assert (receipt['shortlist_id'], receipt['version'], receipt['disposition']) == (None, None, None)
    assert receipt['assessment_id']
    assert counts(fixture.db)['shortlist_revisions'] == 0
    assert result['allowed_actions'] == []


def test_r5_deterministic_saves_a_generated_shortlist_and_replays_as_duplicate_after_restart(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    campaign = start(api(app), fixture.brief())
    request_id = str(uuid.uuid4())
    status, result = recommend(api(app), campaign, request_id=request_id)
    assert status == 200 and result['kind'] == 'command' and result['content_state'] == 'source_free'
    receipt = result['receipt']
    assert (receipt['status'], receipt['version']) == ('generated', 1)
    assert receipt['disposition'] == {'status': 'refused', 'reason': 'offline_task_route_unconfigured', 'task_id': None}
    natives = selected_natives(app, receipt['shortlist_id'])
    assert natives and set(natives) <= {NATIVE['a1'], NATIVE['a2'], NATIVE['a3'], NATIVE['a4']}
    assert NATIVE['a2'] in natives
    replay = recommend(api(restart(app, fixture)), campaign, request_id=request_id)[1]['receipt']
    assert replay == {**receipt, 'status': 'duplicate'}
    assert counts(fixture.db)['shortlist_revisions'] == 1
    assert counts(fixture.db)['campaign_discovery_requests'] == 1


def test_e03_added_required_criterion_selects_a_subset_here_empty(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    first = recommend(client, campaign)[1]['receipt']
    first_set = set(selected_natives(app, first['shortlist_id']))
    assert first_set
    brief = fixture.brief()
    brief['criteria'].append(criterion('c-p2', 'Velvet Balm', 'product_mention', PRODUCT_P2, required=True, unknown_handling='defer'))
    revised = client.command(f"/campaigns/{campaign['campaign_id']}/briefs", expected_head=1, payload={'brief': brief})[1]['receipt']
    status, second = recommend(client, {**campaign, 'brief_id': revised['brief_id']}, brief_version=2, shortlist_version=1)
    assert status == 200
    saved = app.campaigns.read_shortlist(second['receipt']['shortlist_id'], HUMAN)
    assert set(selected_natives(app, second['receipt']['shortlist_id'])) <= first_set
    assert saved['selected'] == []
    assert saved['selection_summary']['empty_reason'] == 'required_criteria_not_met'


def test_e53_unmet_required_criterion_saves_empty_automated_then_empty_confirmed_human_revision(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    client = api(app)
    brief = fixture.brief()
    brief['criteria'].append(criterion('c-p2', 'Velvet Balm', 'product_mention', PRODUCT_P2, required=True, unknown_handling='defer'))
    campaign = start(client, brief)
    receipt = recommend(client, campaign)[1]['receipt']
    automated = app.campaigns.read_shortlist(receipt['shortlist_id'], HUMAN)
    assert automated['selected'] == [] and automated['actor_kind'] == 'automation'
    assert automated['selection_summary']['empty_reason'] == 'required_criteria_not_met'
    status, curated = client.command(f"/shortlists/{receipt['shortlist_id']}/curations", expected_head=1,
                                     payload={'selections': [], 'confirmed': True})
    assert status == 200
    assert (curated['receipt']['status'], curated['receipt']['version']) == ('confirmed', 2)
    human = app.campaigns.read_shortlist(curated['receipt']['shortlist_id'], HUMAN)
    assert human['selected'] == [] and human['status'] == 'confirmed' and human['actor_kind'] == 'human'
    history = client.get(f"/campaigns/{campaign['campaign_id']}/shortlists")[1]['data']['shortlists']
    assert [(i['version'], i['method_label'], i['source_shortlist_id']) for i in history] == [
        (2, 'human_curated', receipt['shortlist_id']), (1, 'automated_deterministic_unranked', None)]


# --- R6 curation (AC1, AC4) ------------------------------------------------------------------------------------------

@pytest.mark.parametrize('confirmed', [False, None, 'true'], ids=['false', 'missing', 'string'])
def test_e65_curation_without_confirmed_true_saves_nothing(stack, tmp_path, confirmed):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    shortlist = recommend(client, campaign)[1]['receipt']
    payload = {'selections': []} if confirmed is None else {'selections': [], 'confirmed': confirmed}
    before = snapshot(fixture.db)
    status, refused = client.command(f"/shortlists/{shortlist['shortlist_id']}/curations", expected_head=1, payload=payload)
    assert (status, error(refused)['code'], error(refused)['reason']) == (400, 'invalid_request', 'human_review_acknowledgement_required')
    assert snapshot(fixture.db) == before
    assert sql(fixture.db, 'SELECT shortlist_version FROM campaigns')[0]['shortlist_version'] == 1


def test_e71_empty_selection_with_confirmed_false_saves_nothing(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    shortlist = recommend(client, campaign)[1]['receipt']
    status, refused = client.command(f"/shortlists/{shortlist['shortlist_id']}/curations", expected_head=1,
                                     payload={'selections': [], 'confirmed': False})
    assert (status, error(refused)['reason']) == (400, 'human_review_acknowledgement_required')
    assert counts(fixture.db)['shortlist_revisions'] == 1
    assert sql(fixture.db, 'SELECT shortlist_version FROM campaigns')[0]['shortlist_version'] == 1


def test_e64_curation_by_a_non_human_reviewer_is_configuration_required(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    shortlist = recommend(client, campaign)[1]['receipt']
    automation_reviewer(app)
    status, refused = client.command(f"/shortlists/{shortlist['shortlist_id']}/curations", expected_head=1,
                                     payload={'selections': [], 'confirmed': True})
    assert status == 503
    assert (error(refused)['code'], error(refused)['retry_kind'], error(refused)['reason']) == (
        'configuration_required', 'configuration-required', 'human_action_required')
    assert counts(fixture.db)['shortlist_revisions'] == 1


S12_ROUTES = {('POST', '/campaigns'), ('POST', '/campaigns/(?P<campaign_id>[^/]+)/briefs'),
              ('POST', '/campaigns/(?P<campaign_id>[^/]+)/interpretations'), ('POST', '/campaigns/(?P<campaign_id>[^/]+)/comparisons'),
              ('POST', '/campaigns/(?P<campaign_id>[^/]+)/recommendations'), ('POST', '/shortlists/(?P<shortlist_id>[^/]+)/curations'),
              ('POST', '/shortlists/(?P<shortlist_id>[^/]+)/discovery-admission'),
              ('POST', '/regeneration-offers/(?P<event_id>[^/]+)/accept'), ('GET', '/briefs/(?P<brief_id>[^/]+)'),
              ('GET', '/campaigns/(?P<campaign_id>[^/]+)/briefs'), ('GET', '/campaigns/(?P<campaign_id>[^/]+)/shortlists'),
              ('GET', '/interpretations/(?P<interpretation_id>[^/]+)'), ('GET', '/regeneration-offers/(?P<event_id>[^/]+)'),
              ('GET', '/regenerations/(?P<request_id>[^/]+)'), ('GET', '/briefs/(?P<brief_id>[^/]+)/interpretations'),
              ('GET', '/brief-options'), ('GET', '/campaigns/(?P<campaign_id>[^/]+)/comparisons')}
# R13 and R14 are the governed reads; ``governed.routes`` adds them.
GOVERNED_ROUTES = {('GET', '/comparisons/(?P<comparison_id>[^/]+)'), ('GET', '/shortlists/(?P<shortlist_id>[^/]+)')}
# The routes of the router before S12: the bootstrap, the S10 workspace and locale routes and the S17 graph page.
S10_ROUTES = {('GET', '/bootstrap'), ('GET', '/campaigns'), ('GET', '/source-capabilities'), ('GET', '/source-capabilities/(?P<route_id>.+)'),
              ('GET', '/campaigns/(?P<campaign_id>[^/]+)'), ('GET', '/evidence/candidates/(?P<candidate_id>[^/]+)'),
              ('POST', '/preferences/locale'), ('GET', '/graph/searches/(?P<search_id>[^/]+)/pages')}
S13_ROUTES = {('GET', '/tasks'), ('GET', '/tasks/(?P<task_id>[^/]+)'), ('GET', '/tasks/(?P<task_id>[^/]+)/events'),
              ('GET', '/tasks/(?P<task_id>[^/]+)/lineage')}
S14_ROUTES = {('GET', '/proposals'), ('GET', '/proposals/(?P<proposal_id>[^/]+)'), ('GET', '/answers/(?P<answer_id>[^/]+)/enrichments'),
              ('GET', '/assistant-enrichments/(?P<journey_id>[^/]+)'), ('GET', '/proposals/(?P<proposal_id>[^/]+)/evidence'),
              ('POST', '/answers/(?P<answer_id>[^/]+)/enrichments'), ('POST', '/proposals/(?P<proposal_id>[^/]+)/approval'),
              ('POST', '/proposals/(?P<proposal_id>[^/]+)/submission')}
S15_ROUTES = {('GET', '/conversations'), ('GET', '/conversations/(?P<conversation_id>[^/]+)'), ('GET', '/conversation-turns/(?P<turn_id>[^/]+)'),
              ('GET', '/answers/(?P<answer_id>[^/]+)'), ('POST', '/conversations'), ('POST', '/conversations/(?P<conversation_id>[^/]+)/turns'),
              ('POST', '/conversation-turns/(?P<turn_id>[^/]+)/answer'), ('POST', '/conversation-turns/(?P<turn_id>[^/]+)/cancellation'),
              ('POST', '/conversations/(?P<conversation_id>[^/]+)/draft'), ('POST', '/conversations/(?P<conversation_id>[^/]+)/deletion')}
S16_ROUTES = {('GET', '/schedules'), ('GET', '/schedules/configurations/(?P<version>[^/]+)'), ('GET', '/runtime/health'),
              ('POST', '/schedules/configuration'), ('POST', '/schedules/activation'), ('POST', '/schedules/tick')}
S18_ROUTES = {('POST', '/graph/searches'), ('GET', '/graph/searches/(?P<search_id>[^/]+)')}
S20_ROUTES = {('GET', '/monitoring/topics'), ('GET', '/monitoring/topics/(?P<topic_key>[^/]+)'), ('GET', '/monitoring/topics/(?P<topic_key>[^/]+)/windows'),
              ('GET', '/monitoring/topics/(?P<topic_key>[^/]+)/captures'), ('GET', '/monitoring/windows/(?P<window_id>[^/]+)'),
              ('GET', '/monitoring/captures/(?P<observation_id>[^/]+)'), ('GET', '/monitoring/assessments'),
              ('GET', '/monitoring/assessments/(?P<method>[^/]+)/(?P<assessment_id>[^/]+)'), ('GET', '/monitoring/snapshots'),
              ('POST', '/monitoring/topics/(?P<topic_key>[^/]+)/revisions'), ('POST', '/monitoring/topics/(?P<topic_key>[^/]+)/activation'),
              ('POST', '/monitoring/topics/(?P<topic_key>[^/]+)/pause'), ('POST', '/monitoring/topics/(?P<topic_key>[^/]+)/collections'),
              ('POST', '/monitoring/assessments/volume'), ('POST', '/monitoring/assessments/controversy'), ('POST', '/monitoring/assessments/engagement'),
              ('POST', '/monitoring/assessments/semantic_shift')}
S21_ROUTES = {('GET', '/monitoring/topics/(?P<topic_key>[^/]+)/history')}
S22_ROUTES = {('GET', '/monitoring/alerts/(?P<method>[^/]+)/(?P<alert_id>[^/]+)/investigations'),
              ('GET', '/monitoring/alert-investigations/(?P<investigation_id>[^/]+)'), ('GET', '/monitoring/windows/(?P<window_id>[^/]+)/promotions'),
              ('GET', '/monitoring/promotions/(?P<promotion_id>[^/]+)'), ('POST', '/monitoring/alerts/(?P<method>[^/]+)/(?P<alert_id>[^/]+)/investigations'),
              ('POST', '/monitoring/windows/(?P<window_id>[^/]+)/promotions')}
S26_ROUTES = {('GET', '/spending'), ('GET', '/spending/operations'), ('GET', '/spending/operations/(?P<operation_id>[^/]+)'),
              ('GET', '/spending/tasks/(?P<task_id>[^/]+)'), ('POST', '/spending/scopes')}
S30_ROUTES = {('GET', '/learning/campaigns/(?P<campaign_id>[^/]+)'), ('GET', '/learning/campaigns/(?P<campaign_id>[^/]+)/plans'),
              ('GET', '/learning/campaigns/(?P<campaign_id>[^/]+)/notes'), ('GET', '/learning/packets'),
              ('GET', '/learning/packets/(?P<packet_id>[^/]+)'), ('POST', '/learning/campaigns/(?P<campaign_id>[^/]+)/plans'),
              ('POST', '/learning/campaigns/(?P<campaign_id>[^/]+)/notes'), ('POST', '/learning/packets')}
S29_ROUTES = {('GET', '/inbox'), ('GET', '/inbox/(?P<event_id>[^/]+)'), ('GET', '/notifications/channel'),
              ('POST', '/inbox/(?P<event_id>[^/]+)/attention'), ('POST', '/notifications/channel'),
              ('POST', '/notifications/deliveries/(?P<delivery_id>[^/]+)/reissue')}


def test_e64_s12_routes_are_r1_to_r19_and_no_tool_route(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    decisions = {(r.method, r.pattern) for r in app.decisions.routes()}
    assert decisions == S12_ROUTES | GOVERNED_ROUTES and len(decisions) == 19
    assert all(r.reasons for r in app.decisions.routes())
    routes = [(r.method, r.pattern) for r in app.api.routes]
    assert len(routes) == len(set(routes)) == len(S10_ROUTES) + 19 + len(S13_ROUTES) + len(S14_ROUTES) + len(S15_ROUTES) + len(S16_ROUTES) + len(S18_ROUTES) + len(S20_ROUTES) + len(S21_ROUTES) + len(S22_ROUTES) + len(S26_ROUTES) + len(S30_ROUTES) + len(S29_ROUTES)
    assert set(routes) == S10_ROUTES | S12_ROUTES | GOVERNED_ROUTES | S13_ROUTES | S14_ROUTES | S15_ROUTES | S16_ROUTES | S18_ROUTES | S20_ROUTES | S21_ROUTES | S22_ROUTES | S26_ROUTES | S30_ROUTES | S29_ROUTES
    assert not any('tool' in pattern for _, pattern in routes)
    assert not any(r.reasons for r in app.api.routes if (r.method, r.pattern) in S10_ROUTES)


@pytest.mark.parametrize('count', [101])
def test_e19_selections_outside_the_comparison_are_refused(stack, tmp_path, count):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    shortlist = recommend(client, campaign)[1]['receipt']
    selections = [{'candidate_id': str(uuid.uuid4()), 'reason': 'Fit', 'support_ids': [], 'acknowledged_unknowns': []}
                  for _ in range(count)]
    before = snapshot(fixture.db)
    status, refused = client.command(f"/shortlists/{shortlist['shortlist_id']}/curations", expected_head=1,
                                     payload={'selections': selections, 'confirmed': True})
    assert (status, error(refused)['code'], error(refused)['reason']) == (400, 'invalid_request', 'selection_not_in_comparison')
    assert snapshot(fixture.db) == before


def test_e55_stale_shortlist_head_on_curation_gives_integer_heads_and_no_row(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    shortlist = recommend(client, campaign)[1]['receipt']
    path = f"/shortlists/{shortlist['shortlist_id']}/curations"
    assert client.command(path, expected_head=1, payload={'selections': [], 'confirmed': True})[0] == 200
    before = snapshot(fixture.db)
    status, refused = client.command(path, expected_head=1, payload={'selections': [], 'confirmed': True})
    assert status == 409
    assert (error(refused)['reason'], error(refused)['expected_head'], error(refused)['current_head']) == (
        'shortlist_version_conflict', 1, 2)
    assert snapshot(fixture.db) == before


# --- Disposition, save first and R7 (AC9) ---------------------------------------------------------------------------

def disposition_rows(db) -> list[dict]:
    return sql(db, 'SELECT status,reason,task_id FROM campaign_discovery_requests')


@pytest.mark.parametrize('failure', [psycopg.OperationalError('lost'), OSError('disk'), RuntimeError('bug')],
                         ids=['operational-error', 'os-error', 'runtime-error'])
def test_e42_admission_failure_keeps_the_saved_shortlist_and_r7_admits_once(stack, tmp_path, failure):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture, offline_route=FaultyRoute(fixture.route, {1}, failure))
    client = api(app)
    campaign = start(client, fixture.brief())
    status, result = recommend(client, campaign)
    assert status == 200
    receipt = result['receipt']
    assert receipt['status'] == 'generated' and receipt['shortlist_id']
    assert receipt['disposition'] == {'status': 'not_recorded', 'reason': None, 'task_id': None}
    retry = f"/api/v1/shortlists/{receipt['shortlist_id']}/discovery-admission"
    assert result['allowed_actions'] == ['retry_discovery_admission'] and result['data']['links'] == {'retry_discovery_admission': retry}
    assert counts(fixture.db)['shortlist_revisions'] == 1 and disposition_rows(fixture.db) == []
    status, admitted = client.command(f"/shortlists/{receipt['shortlist_id']}/discovery-admission")
    assert status == 200 and admitted['receipt']['disposition']['status'] == 'submitted'
    assert admitted['allowed_actions'] == []
    again = client.command(f"/shortlists/{receipt['shortlist_id']}/discovery-admission")[1]['receipt']
    assert again == admitted['receipt']
    assert len(disposition_rows(fixture.db)) == 1 and counts(fixture.db)['acquisition_tasks'] == 1


def test_e42_authority_refusal_keeps_the_shortlist_and_r7_is_configuration_required(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    previous = deny_campaign_authority(app)
    client = api(app)
    campaign = start(client, fixture.brief())
    receipt = recommend(client, campaign)[1]['receipt']
    assert receipt['disposition'] == {'status': 'not_recorded', 'reason': None, 'task_id': None}
    assert counts(fixture.db)['shortlist_revisions'] == 1
    status, refused = client.command(f"/shortlists/{receipt['shortlist_id']}/discovery-admission")
    assert (status, error(refused)['code'], error(refused)['reason']) == (
        503, 'configuration_required', 'campaign_task_authority_required')
    assert disposition_rows(fixture.db) == []
    app.tasks.authority = previous
    admitted = client.command(f"/shortlists/{receipt['shortlist_id']}/discovery-admission")[1]['receipt']
    assert admitted['disposition']['status'] == 'submitted'


def test_e37_e63_r5_and_r7_report_each_disposition_unchanged(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture, offline_route=FaultyRoute(fixture.route, {2}, OSError('disk')))
    client = api(app)
    submitted_campaign = start(client, fixture.brief())
    submitted = recommend(client, submitted_campaign)[1]['receipt']
    assert submitted['disposition']['status'] == 'submitted' and submitted['disposition']['reason'] is None
    task_id = submitted['disposition']['task_id']
    assert task_id
    lost_campaign = start(client, fixture.brief(objective='Orbelle skincare second'))
    lost = recommend(client, lost_campaign)[1]['receipt']
    assert lost['disposition'] == {'status': 'not_recorded', 'reason': None, 'task_id': None}
    human = client.command(f"/shortlists/{submitted['shortlist_id']}/curations", expected_head=1,
                           payload={'selections': [], 'confirmed': True})[1]['receipt']
    tasks_before = counts(fixture.db)['acquisition_tasks']
    for _ in range(2):
        same = client.command(f"/shortlists/{submitted['shortlist_id']}/discovery-admission")[1]['receipt']
        assert same['disposition'] == submitted['disposition']
    assert client.command(f"/shortlists/{human['shortlist_id']}/discovery-admission")[1]['receipt']['disposition'] == {
        'status': 'not_applicable', 'reason': None, 'task_id': None}
    first = client.command(f"/shortlists/{lost['shortlist_id']}/discovery-admission")[1]['receipt']['disposition']
    second = client.command(f"/shortlists/{lost['shortlist_id']}/discovery-admission")[1]['receipt']['disposition']
    assert first['status'] == 'submitted' and second == first
    assert counts(fixture.db)['acquisition_tasks'] == tasks_before + 1
    assert len(disposition_rows(fixture.db)) == 2


def test_e37_e63_refused_and_not_needed_dispositions_are_unchanged_by_r7(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, route=True)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    refused = recommend(client, campaign)[1]['receipt']
    expected = {'status': 'refused', 'reason': 'keyword_discovery_unavailable_campaign_platform', 'task_id': None}
    assert refused['disposition'] == expected
    assert client.command(f"/shortlists/{refused['shortlist_id']}/discovery-admission")[1]['receipt']['disposition'] == expected
    assert counts(fixture.db)['acquisition_tasks'] == 0


def test_e37_e63_not_needed_disposition_for_sufficient_coverage(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok', sufficient=True)
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    receipt = recommend(client, campaign)[1]['receipt']
    expected = {'status': 'not_needed', 'reason': None, 'task_id': None}
    assert receipt['disposition'] == expected
    assert A5[0] in selected_natives(app, receipt['shortlist_id'])
    assert client.command(f"/shortlists/{receipt['shortlist_id']}/discovery-admission")[1]['receipt']['disposition'] == expected
    assert counts(fixture.db)['acquisition_tasks'] == 0


def test_e39_server_one_fails_both_admissions_and_each_shortlist_stays_not_recorded(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    route = FaultyRoute(fixture.route, {1, 2}, OSError('disk'))
    client = api(make_app(fixture, offline_route=route))
    receipts = []
    for objective in ('Orbelle skincare', 'Orbelle skincare second brief'):
        campaign = start(client, fixture.brief(objective=objective))
        status, result = recommend(client, campaign)
        assert status == 200
        receipts.append(result['receipt'])
    assert receipts and all(r['status'] == 'generated' and r['disposition']['status'] == 'not_recorded' for r in receipts)
    assert route.calls == [1, 2]
    assert counts(fixture.db)['shortlist_revisions'] == 2 and disposition_rows(fixture.db) == []


def test_r7_on_an_unknown_shortlist_is_not_found(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    status, refused = client.command(f'/shortlists/{uuid.uuid4()}/discovery-admission')
    assert (status, error(refused)['code'], error(refused)['retry_kind'], error(refused)['reason']) == (
        404, 'not_found', 'same-read', 'shortlist_not_found')


# --- Fault map (AC3) -------------------------------------------------------------------------------------------------

class FutureOwner:
    def recommend_with_disposition(self, *args, **options):
        raise EvidenceError('future_code')


def test_e35_unlisted_owner_code_is_unavailable_with_reason_null(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    original = app.decisions.recommendations
    app.decisions.recommendations = FutureOwner()
    status, refused = recommend(client, campaign)
    assert (status, error(refused)['code'], error(refused)['retry_kind'], error(refused)['reason']) == (
        503, 'unavailable', 'same-read', None)
    app.decisions.recommendations = original
    assert recommend(client, campaign)[0] == 200


EXPECTED_FAULTS = {
    'campaign_not_found': (404, 'not_found', 'same-read'),
    'completion_event_not_found': (404, 'not_found', 'same-read'),
    'brief_version_conflict': (409, 'conflict', 'new-human-request'),
    'comparison_support_changed': (409, 'conflict', 'new-human-request'),
    'campaign_regeneration_unavailable': (409, 'conflict', 'new-human-request'),
    'ranking_in_progress_or_uncertain': (409, 'conflict', 'exact-local-resume'),
    'invalid_brief.objective': (400, 'invalid_request', 'new-human-request'),
    'selection_not_in_comparison': (400, 'invalid_request', 'new-human-request'),
    'human_review_acknowledgement_required': (400, 'invalid_request', 'new-human-request'),
    'human_action_required': (503, 'configuration_required', 'configuration-required'),
    'campaign_task_authority_required': (503, 'configuration_required', 'configuration-required'),
}


def test_e34_every_listed_reason_maps_by_the_ac3_table_and_keeps_its_code():
    from smi_review.decisions import REASONS, campaign_fault
    assert len(REASONS) == len(set(REASONS)) and len(REASONS) > 60
    for reason in REASONS:
        fault = campaign_fault(EvidenceError(reason))
        assert fault.detail == {'reason': reason}, reason
        if reason.endswith('not_found'):
            assert (fault.status, fault.code) == (404, 'not_found')
        elif reason.startswith('invalid_') or reason in {'duplicate_brief_criterion', 'selection_not_in_comparison'}:
            assert (fault.status, fault.code) == (400, 'invalid_request')
    for reason, (status, code, retry) in EXPECTED_FAULTS.items():
        fault = campaign_fault(EvidenceError(reason))
        assert (fault.status, fault.code, fault.retry_kind) == (status, code, retry), reason
    for unlisted in ('future_code', 'campaign_discovery_actor_conflict', 'invalid'):
        fault = campaign_fault(EvidenceError(unlisted))
        assert (fault.status, fault.code, fault.detail) == (503, 'unavailable', {'reason': None})


# --- Refusals change nothing (E41) -------------------------------------------------------------------------------------

def test_e41_each_refused_command_leaves_every_table_byte_identical(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    shortlist = recommend(client, campaign)[1]['receipt']
    before = snapshot(fixture.db)
    deep: object = 'x'
    for _ in range(40):
        deep = [deep]
    refusals = [
        client.post('/campaigns', body(payload={'brief': {**fixture.brief(), 'context': {'budget': deep}}})),
        client.command(f"/campaigns/{campaign['campaign_id']}/briefs", expected_head=True, payload={'brief': fixture.brief()}),
        client.command(f"/campaigns/{campaign['campaign_id']}/recommendations", target=campaign['brief_id'],
                       expected_head=heads(1, 1), payload={'interpretation_id': None}),
        client.command(f"/campaigns/{campaign['campaign_id']}/briefs", expected_head=2, payload={'brief': fixture.brief()}),
        client.command(f"/shortlists/{shortlist['shortlist_id']}/curations", expected_head=0,
                       payload={'selections': [], 'confirmed': True}),
        client.post('/campaigns', body(payload={'brief': fixture.brief()}), csrf=False),
    ]
    assert [status for status, _ in refusals] == [400, 400, 400, 409, 409, 403]
    assert all('reason' in result['error'] for _, result in refusals)
    with served(app) as http:
        status, result = http.post('/campaigns', body(payload={'brief': fixture.brief()}), headers={'Origin': 'http://evil.example'})
        assert status == 403
    assert snapshot(fixture.db) == before


def test_r3_interpretation_without_model_is_blocked_and_replays_as_duplicate(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    request_id = str(uuid.uuid4())
    path = f"/campaigns/{campaign['campaign_id']}/interpretations"
    status, first = client.command(path, target=campaign['brief_id'], expected_head=1, request_id=request_id)
    assert status == 200
    assert first['receipt']['status'] == 'blocked' and first['receipt']['interpretation_id']
    again = client.command(path, target=campaign['brief_id'], expected_head=1, request_id=request_id)[1]['receipt']
    assert again == {**first['receipt'], 'status': 'duplicate'}


def test_r4_prepares_a_comparison_and_refuses_a_stale_head_without_a_row(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    path = f"/campaigns/{campaign['campaign_id']}/comparisons"
    status, prepared = client.command(path, target=campaign['brief_id'], expected_head=1, payload={'interpretation_id': None})
    assert status == 200 and prepared['receipt']['status'] == 'prepared' and prepared['receipt']['comparison_id']
    before = snapshot(fixture.db)
    status, refused = client.command(path, target=campaign['brief_id'], expected_head=2, payload={'interpretation_id': None})
    assert (status, error(refused)['reason'], error(refused)['expected_head'], error(refused)['current_head']) == (
        409, 'brief_version_conflict', 2, 1)
    assert snapshot(fixture.db) == before


def test_command_heads_and_reasons_hold_over_loopback_http(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    with served(app) as http:
        campaign = start(http, fixture.brief())
        status, refused = http.command(f"/campaigns/{campaign['campaign_id']}/briefs", expected_head=3,
                                       payload={'brief': fixture.brief()})
        assert status == 409
        assert (refused['error']['expected_head'], refused['error']['current_head']) == (3, 1)


def test_discovery_route_fixture_is_offline_keyword_json(tmp_path):
    route = discovery_route(tmp_path)
    assert route.snapshot()[2]['adapter'] == 'offline-keyword-json'


# --- S12-R1-C9: the reason stays in the closed list -------------------------------------------------------------------------

def _owner_codes() -> set[str]:
    """Every literal owner code of ``src``: the first argument of ``EvidenceError(...)`` and the last argument of ``require(...)``."""
    import ast
    from pathlib import Path
    codes = set()
    for path in Path(__file__).resolve().parents[1].joinpath('src').rglob('*.py'):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if not isinstance(node, ast.Call) or not isinstance(node.func, (ast.Name, ast.Attribute)):
                continue
            name = node.func.id if isinstance(node.func, ast.Name) else node.func.attr
            argument = node.args[0] if name == 'EvidenceError' and node.args else node.args[-1] if name == 'require' and node.args else None
            if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                codes.add(argument.value)
    return codes


def test_r1_with_an_unknown_catalog_gives_a_closed_reason(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    before = counts(fixture.db)
    status, result = client.command('/campaigns', payload={'brief': fixture.brief(catalog_id='catalog-does-not-exist')})
    assert (status, error(result)['code'], error(result)['reason']) == (404, 'not_found', None)
    assert counts(fixture.db) == before


def test_c9_an_unlisted_not_found_code_has_a_null_reason():
    from smi_review.decisions import campaign_fault
    for code in ('something_else_not_found', 'knowledge_catalog_not_found'):
        fault = campaign_fault(EvidenceError(code))
        assert (fault.status, fault.code, fault.detail) == (404, 'not_found', {'reason': None}), code


def test_c9_class_check_every_owner_code_maps_to_a_listed_reason_or_null():
    from smi_review.decisions import REASONS, campaign_fault
    codes = _owner_codes()
    assert len(codes) > 150 and {'knowledge_catalog_not_found', 'campaign_not_found', 'invalid_brief'} <= codes
    escaped = sorted(code for code in codes if campaign_fault(EvidenceError(code)).detail.get('reason') not in (*REASONS, None))
    assert escaped == []


# --- S12-R3: the writer rule of the reply budget (C1, C2, C6) ------------------------------------------------------------------

def _available_item(client, campaign: dict) -> tuple[str, dict]:
    from decisions_support import all_selected
    status, result = recommend(client, campaign)
    assert status == 200 and result['receipt']['status'] == 'generated', result
    shortlist_id = result['receipt']['shortlist_id']
    item = next(item for item in all_selected(client, shortlist_id) if item['reason_state'] == 'available' and item['support_ids'])
    return shortlist_id, item


def test_r6_refuses_repeated_support_ids_and_unknowns(stack, tmp_path):
    from decisions_support import MIB, confirmable, full_gaps
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    shortlist_id, item = _available_item(client, start(client, fixture.brief()))
    path = f'/shortlists/{shortlist_id}/curations'
    repeated = [{**confirmable(item), 'support_ids': item['support_ids'] * 2},
                {**confirmable(item), 'acknowledged_unknowns': full_gaps(item) + full_gaps(item)[:1]}]
    for selection in repeated:
        before = snapshot(fixture.db)
        status, refused = client.command(path, expected_head=1, payload={'selections': [selection], 'confirmed': True})
        assert (status, refused['error']['code'], refused['error']['reason']) == (400, 'invalid_request', 'invalid_selection'), selection
        assert snapshot(fixture.db) == before
    status, saved = client.command(path, expected_head=1, payload={'selections': [confirmable(item)], 'confirmed': True})
    assert status == 200 and saved['receipt']['status'] == 'confirmed', saved
    response = client.app.api.handle('GET', f"/api/v1/shortlists/{saved['receipt']['shortlist_id']}?limit=1")
    assert response.status == 200 and len(response.body) <= MIB


def test_r1_and_r2_keep_every_admitted_brief_readable_in_r9(stack, tmp_path):
    from decisions_support import MIB
    control = '\x01'
    fixture = build_f12(stack, tmp_path)
    register_catalog(fixture.db, k15_catalog())
    client = api(make_app(fixture))
    worst = worst_brief()

    def six_byte(value):
        if isinstance(value, str):
            return control * len(value)
        if isinstance(value, list):
            return [six_byte(item) for item in value]
        if isinstance(value, dict):
            return {key: value[key] if key in {'catalog_id', 'brand_id', 'kind', 'operator', 'unknown_handling', 'required'}
                    else six_byte(value[key]) for key in value}
        return value
    brief = {**six_byte(worst), 'product_ids': worst['product_ids'], 'catalog_id': worst['catalog_id'], 'brand_id': worst['brand_id']}
    brief['criteria'] = [{**c, 'id': control * 98 + f'{index:02d}'} for index, c in enumerate(brief['criteria'])]
    brief['known_accounts'] = [{**a, 'native_id': control * 97 + f'{index:03d}'} for index, a in enumerate(brief['known_accounts'])]
    brief['platforms'] = [control * 49 + str(index) for index in range(10)]
    campaign = start(client, fixture.brief())
    for path, head in (('/campaigns', None), (f"/campaigns/{campaign['campaign_id']}/briefs", 1)):
        before = snapshot(fixture.db)
        status, result = client.command(path, expected_head=head, payload={'brief': brief})
        if status == 200:
            response = client.app.api.handle('GET', f"/api/v1/briefs/{result['receipt']['brief_id']}")
            assert response.status == 200 and len(response.body) <= MIB, (path, response.status, len(response.body))
        else:
            assert (status, result['error']['code'], result['error']['reason']) == (400, 'invalid_request', 'invalid_brief'), (path, result)
            assert snapshot(fixture.db) == before
    # The R1 of this input is refused: its exact read would be about 1,058,596 bytes of data (review round 3, C2).
    assert client.command('/campaigns', payload={'brief': brief})[0] == 400
    # Control: the E15 brief in 4-byte characters stays admitted, and R9 returns it unchanged.
    saved = start(client, worst)
    response = client.app.api.handle('GET', f"/api/v1/briefs/{saved['brief_id']}")
    assert response.status == 200 and len(response.body) <= MIB
    assert json.loads(response.body)['data']['document']['original_input'] == worst['original_input']


@pytest.mark.parametrize('text', ['Glow \x00 routine', 'Glow \ud83d routine', 'Glow \udc00 routine'])
def test_commands_refuse_nul_and_lone_surrogates(stack, tmp_path, text):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = start(client, fixture.brief())
    shortlist_id, item = _available_item(client, campaign)
    from decisions_support import confirmable
    raw = lambda document: json.dumps(document, ensure_ascii=True).encode()
    sends = [('/campaigns', body(payload={'brief': fixture.brief(objective=text)}), 'invalid_brief'),
             (f"/campaigns/{campaign['campaign_id']}/briefs", body(expected_head=1, payload={'brief': fixture.brief(target_market=text)}),
              'invalid_brief'),
             ('/campaigns', body(payload={'brief': fixture.brief(criteria=[criterion('c-brand', text, 'brand_mention', 'b1-orbelle')])}),
              'invalid_brief'),
             (f'/shortlists/{shortlist_id}/curations', body(expected_head=1, payload={'selections': [confirmable(item, text)], 'confirmed': True}),
              'invalid_selection')]
    for path, document, reason in sends:
        before = snapshot(fixture.db)
        status, refused = client.post(path, raw=raw(document))
        assert (status, refused['error']['code'], refused['error']['reason']) == (400, 'invalid_request', reason), (path, refused)
        assert snapshot(fixture.db) == before
    # Control: U+0001 is storable text.
    assert client.command('/campaigns', payload={'brief': fixture.brief(objective='Glow \x01 routine')})[0] == 200


# --- S12-R3 C4: the client heads come from R10 and R11, which stay readable for the worst brief ----------------------------

def test_r10_and_r11_give_the_heads_after_r1_and_r2_of_the_worst_brief(stack, tmp_path):
    from decisions_support import MIB
    fixture = build_f12(stack, tmp_path)
    register_catalog(fixture.db, k15_catalog())
    client = api(make_app(fixture))
    worst = worst_brief()
    campaign = start(client, worst)
    status, revised = client.command(f"/campaigns/{campaign['campaign_id']}/briefs", expected_head=1, payload={'brief': worst})
    assert status == 200, revised
    heads = {}
    for kind in ('briefs', 'shortlists'):
        response = client.app.api.handle('GET', f"/api/v1/campaigns/{campaign['campaign_id']}/{kind}?limit=1")
        assert response.status == 200 and len(response.body) <= MIB, (kind, response.status, len(response.body))
        heads[kind] = json.loads(response.body)['data'][kind]
    assert [(item['brief_id'], item['version']) for item in heads['briefs']] == [(revised['receipt']['brief_id'], 2)]
    assert heads['shortlists'] == []
