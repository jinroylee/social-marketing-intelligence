"""S12 governed shortlist read R14 (AC5, AC7 R14 part, AC11, AC12, E11, E23, E24 R14 part, E37, E43, E44, E52, E54, E56, E57, E74)."""

from __future__ import annotations

import uuid

import pytest
from psycopg import sql as psql

from decisions_support import (A5, BRAND_B1, DISCOVERED, HUMAN, PRODUCT_P1, UNREADABLE_VALUES, FaultyRoute, all_candidates, api,
                               build_f12, by_native, completion_event, confirmable, criterion, curate, deny, heads, make_app,
                               model_options, publish_post, recommend, run_discovery, sql, start)
from smi_campaigns import Selection

NATIVE = {'a1': 'a1-creator', 'a2': 'a2-creator', 'a3': 'a3-creator', 'a4': 'a4-creator'}
STATEMENT_KEYS = {'decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence',
                  'uncertainty', 'freshness', 'limits'}
DATA_KEYS = {'shortlist_id', 'campaign_id', 'brief_id', 'comparison_id', 'version', 'status', 'source_shortlist_id', 'recorded_by',
             'actor_kind', 'recorded_at', 'method_version', 'ordering', 'selection_summary', 'executable_profile', 'execution_profile',
             'ranking_assessment', 'coverage', 'coverage_assessment', 'current_shortlist_version', 'selected', 'exploratory',
             'review_required', 'producer', 'method_label', 'successor_shortlist_ids', 'disposition', 'result_statement', 'selected_count',
             'next_cursor', 'criteria'}
LIMITS = ['bounded_current_knowledge', 'no_audience_fee_or_sales_evidence', 'no_creator_availability', 'no_campaign_effectiveness',
          'synthetic_support_excluded']
RANKING_KEYS = {'assessment_id', 'status', 'reason', 'method_version', 'schema_version', 'ranking_profile', 'model', 'model_version',
                'execution_mode', 'review_required', 'recorded_at', 'finished_at'}
WITHDRAWN = ('reason', 'rationale', 'gaps', 'evidence')
SHORTLIST_UNREADABLE = {'state': 'unreadable', 'code': 'shortlist_unreadable'}


@pytest.fixture
def journey(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    return fixture, app, api(app)


def shortlist(client, shortlist_id: str, query: str = '') -> dict:
    status, read = client.get(f'/shortlists/{shortlist_id}{query}')
    assert status == 200, read
    return read


def generated(client, campaign: dict, **options) -> str:
    status, result = recommend(client, campaign, **options)
    assert status == 200, result
    return result['receipt']['shortlist_id']


def judgment(item: dict, criterion_id: str) -> dict:
    return next(j for j in item['rationale'] if j['criterion_id'] == criterion_id)


# --- AC5 and AC7 (R14 part) --------------------------------------------------------------------------------------------

def test_ac5_deterministic_shortlist_read_has_every_key_and_the_fixture_values(journey):
    fixture, _, client = journey
    campaign = start(client, fixture.brief())
    shortlist_id = generated(client, campaign)
    read = shortlist(client, shortlist_id)
    assert read['content_state'] == 'governed' and set(read['frontier']) == {'campaigns', 'ingestion', 'knowledge'}
    assert read['display_valid_until'] is not None and read['allowed_actions'] == ['curate', 'open_comparison']
    data = read['data']
    assert set(data) == DATA_KEYS
    assert (data['shortlist_id'], data['campaign_id'], data['brief_id'], data['version'], data['status']) == (
        shortlist_id, campaign['campaign_id'], campaign['brief_id'], 1, 'generated')
    assert (data['method_version'], data['method_label'], data['ordering']) == (
        'current-kb-deterministic-shortlist-v1', 'automated_deterministic_unranked', 'comparison_order')
    assert data['producer'] == {'actor_id': 'local-rule-preparation', 'kind': 'automation'}
    assert (data['source_shortlist_id'], data['successor_shortlist_ids'], data['current_shortlist_version']) == (None, [], 1)
    assert data['selection_summary'] == {'empty_reason': None, 'deferred_count': 0, 'excluded_count': 0, 'selected_count': 4,
                                         'candidate_count': 4}
    assert data['disposition'] == {'status': 'refused', 'reason': 'offline_task_route_unconfigured', 'task_id': None, 'task': None}
    assert data['ranking_assessment'] is None and data['review_required'] is False and data['exploratory'] is True
    coverage = data['coverage_assessment']
    assert coverage['support_state'] == 'available' and len(coverage['inputs']['candidate_ids']) == 4
    assert {key: coverage['result'][key] for key in ('eligible_candidates', 'fresh_candidates', 'stale_candidates',
                                                     'unknown_capture_candidates', 'sufficient')} == {
        'eligible_candidates': 4, 'fresh_candidates': 2, 'stale_candidates': 1, 'unknown_capture_candidates': 1, 'sufficient': False}
    assert [item['position'] for item in data['selected']] == [0, 1, 2, 3]
    assert (data['selected_count'], data['next_cursor']) == (4, None)
    assert set(by_native(data['selected'])) == set(NATIVE.values())
    for item in data['selected']:
        assert item['reason_state'] == 'available' and item['review_required'] is False and item['reason']
        assert item['reason_basis'] == 'automated_deterministic' and item['acknowledged_unknowns'] == []


def test_ac7_shortlist_statement_has_the_ten_keys_and_the_fixture_values(journey):
    fixture, _, client = journey
    campaign = start(client, fixture.brief())
    shortlist_id = generated(client, campaign)
    data = shortlist(client, shortlist_id)['data']
    statement = data['result_statement']
    assert set(statement) == STATEMENT_KEYS
    assert statement['decision'] == {'shortlist_id': shortlist_id, 'version': 1, 'status': 'generated',
                                     'method_label': 'automated_deterministic_unranked', 'producer_kind': 'automation'}
    assert statement['population'] == {'candidate_count': 4, 'selected_count': 4, 'excluded_count': 0, 'deferred_count': 0,
                                       'empty_reason': None}
    assert statement['market_coverage'] == {'target_market': 'KR', 'platforms': ['instagram']}
    assert statement['source_coverage'] == data['coverage'] and statement['source_coverage']['candidate_count'] == 4
    assert statement['method_versions'] == {'method_version': 'current-kb-deterministic-shortlist-v1',
                                            'criteria_profile_version': 'structured-caption-criteria-v1',
                                            'criteria_interpretation_id': None, 'scope_compiler': 'human-literal-scope-v4',
                                            'coverage_profile': 'supported-campaign-coverage-v1', 'ranking_profile': None}
    observations = {post['observation_id'] for post in fixture.posts.values()}
    # a1-a3 cite their B1 claim; the B2 claim of a4 supports no criterion of W1.
    claims = {claim for label in ('a1', 'a2', 'a3') for claim in fixture.posts[label]['interpretation_ids']}
    assert len(observations) == 4 and len(claims) == 3 and len(fixture.posts['a4']['interpretation_ids']) == 1
    assert observations | claims <= set(statement['evidence']) and statement['evidence'] == sorted(statement['evidence'])
    assert fixture.posts['a4']['interpretation_ids'][0] not in statement['evidence']
    assert len(statement['evidence']) == len(set(statement['evidence']))
    assert statement['freshness'] == {'fresh_candidates': 2, 'stale_candidates': 1, 'unknown_capture_candidates': 1,
                                      'checked_at': data['recorded_at']}
    assert {'fees', 'audience_geography'} <= set(statement['uncertainty'])
    assert statement['limits'] == [*LIMITS, 'unranked_order']


def test_ac5_ranked_shortlist_has_the_ranking_metadata_and_no_unranked_limit(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture, **model_options(fixture.db)))
    campaign = start(client, fixture.brief())
    data = shortlist(client, generated(client, campaign, method='ranked'))['data']
    assert data['method_label'] == 'automated_model_ranked'
    ranking = data['ranking_assessment']
    assert set(ranking) == RANKING_KEYS
    assert (ranking['status'], ranking['reason'], ranking['review_required']) == ('succeeded', None, False)
    assert ranking['ranking_profile']['version'] == 'supported-criteria-order-v1' and ranking['model']
    assert 'transport' not in str(ranking) and 'credential' not in str(ranking)
    assert data['execution_profile']['ranking'] == 'validated_llm_assessment'
    statement = data['result_statement']
    assert statement['limits'] == LIMITS
    assert statement['method_versions']['ranking_profile'] == 'supported-criteria-order-v1'
    assert statement['decision']['method_label'] == 'automated_model_ranked'


# --- AC11 withdrawal ---------------------------------------------------------------------------------------------------------

def test_ac11_withdrawn_selected_input_keeps_identity_and_nulls_its_values(journey):
    fixture, _, client = journey
    shortlist_id = generated(client, start(client, fixture.brief()))
    before = by_native(shortlist(client, shortlist_id)['data']['selected'])
    deny(fixture.db, fixture.posts['a1']['observation_id'])
    read = shortlist(client, shortlist_id)
    assert read['content_state'] == 'governed'
    items = by_native(read['data']['selected'])
    withdrawn = items[NATIVE['a1']]
    assert {key: withdrawn[key] for key in ('candidate_id', 'account_key', 'position')} == {
        key: before[NATIVE['a1']][key] for key in ('candidate_id', 'account_key', 'position')}
    assert {key: withdrawn[key] for key in WITHDRAWN} == dict.fromkeys(WITHDRAWN)
    assert (withdrawn['reason_state'], withdrawn['review_required'], withdrawn['support_manifest']) == ('unavailable', True, None)
    assert read['data']['review_required'] is True
    assert items[NATIVE['a2']] == before[NATIVE['a2']] and items[NATIVE['a2']]['reason'] is not None
    statement = read['data']['result_statement']
    assert fixture.posts['a1']['observation_id'] not in statement['evidence']
    assert fixture.posts['a2']['observation_id'] in statement['evidence']
    assert statement['freshness']['fresh_candidates'] is None and statement['population']['excluded_count'] is None


def test_ac11_ranked_original_marks_its_assessment_for_review_after_an_input_withdrawal(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture, **model_options(fixture.db)))
    shortlist_id = generated(client, start(client, fixture.brief()), method='ranked')
    assert shortlist(client, shortlist_id)['data']['ranking_assessment']['review_required'] is False
    deny(fixture.db, fixture.posts['a2']['observation_id'])
    data = shortlist(client, shortlist_id)['data']
    assert data['ranking_assessment']['review_required'] is True
    assert by_native(data['selected'])[NATIVE['a2']]['reason_state'] == 'unavailable'


def test_e56_withdrawn_deferred_candidate_gates_coverage_and_keeps_the_selection(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    brief = fixture.brief()
    brief['criteria'][0] = criterion('c-brand', 'Brand mention', 'brand_mention', BRAND_B1, required=True, unknown_handling='defer')
    campaign = start(client, brief)
    shortlist_id = generated(client, campaign)
    before = shortlist(client, shortlist_id)['data']
    assert set(by_native(before['selected'])) == {NATIVE['a1'], NATIVE['a2'], NATIVE['a3']}
    assert before['coverage_assessment']['support_state'] == 'available' and before['result_statement']['freshness']['fresh_candidates'] == 2
    assert before['result_statement']['population']['deferred_count'] == 1
    deny(fixture.db, fixture.posts['a4']['observation_id'])
    after = shortlist(client, shortlist_id)['data']
    assert after['selected'] == before['selected']
    coverage = after['coverage_assessment']
    assert (coverage['support_state'], coverage['inputs'], coverage['result']) == ('unavailable', None, None)
    assert coverage['profile'] == before['coverage_assessment']['profile']
    assert after['result_statement']['freshness'] == {'fresh_candidates': None, 'stale_candidates': None,
                                                      'unknown_capture_candidates': None, 'checked_at': after['recorded_at']}
    assert after['result_statement']['population']['deferred_count'] is None


def test_ac11_all_support_withdrawn_is_governed_with_ids_and_positions(journey):
    fixture, _, client = journey
    shortlist_id = generated(client, start(client, fixture.brief()))
    before = shortlist(client, shortlist_id)['data']
    for post in fixture.posts.values():
        deny(fixture.db, post['observation_id'])
    read = shortlist(client, shortlist_id)
    assert read['content_state'] == 'governed'
    after = read['data']
    assert [(i['candidate_id'], i['position']) for i in after['selected']] == [(i['candidate_id'], i['position']) for i in before['selected']]
    assert len(after['selected']) == 4 and all(i['reason_state'] == 'unavailable' for i in after['selected'])
    assert (after['version'], after['shortlist_id']) == (1, shortlist_id)
    assert after['result_statement']['evidence'] == [] and after['result_statement']['uncertainty'] == []
    comparison = client.get(f"/comparisons/{after['comparison_id']}")[1]
    assert comparison['content_state'] == 'governed'
    assert [c['support_state'] for c in comparison['data']['candidates']] == ['unavailable'] * 4


# --- E44 one shape in four states ----------------------------------------------------------------------------------------------

def test_e44_four_states_have_the_same_keys_and_ten_statement_keys(journey):
    fixture, _, client = journey
    available = shortlist(client, generated(client, start(client, fixture.brief())))
    brief = fixture.brief(objective='Orbelle skincare empty')
    brief['criteria'].append(criterion('c-p2', 'Velvet Balm', 'product_mention', 'p2-velvet-balm', required=True, unknown_handling='defer'))
    empty = shortlist(client, generated(client, start(client, brief)))
    assert empty['data']['selected'] == [] and empty['data']['selection_summary']['empty_reason'] is not None
    assert empty['data']['result_statement']['population']['empty_reason'] == empty['data']['selection_summary']['empty_reason']
    tampered_id = generated(client, start(client, fixture.brief(objective='Orbelle skincare tampered')))
    sql(fixture.db, """UPDATE shortlist_revisions SET selection_summary='"x"'::jsonb WHERE id=%s""", (tampered_id,))
    unreadable = shortlist(client, tampered_id)
    assert unreadable['data']['selection_summary'] == SHORTLIST_UNREADABLE
    withdrawn_id = generated(client, start(client, fixture.brief(objective='Orbelle skincare withdrawn')))
    for post in fixture.posts.values():
        deny(fixture.db, post['observation_id'])
    withdrawn = shortlist(client, withdrawn_id)
    reads = [available, withdrawn, empty, unreadable]
    assert all(read['content_state'] == 'governed' for read in reads)
    assert {frozenset(read) for read in reads} == {frozenset(available)}
    assert all(set(read['data']) == DATA_KEYS for read in reads)
    assert all(set(read['data']['result_statement']) == STATEMENT_KEYS for read in reads)
    assert unreadable['data']['result_statement']['population']['empty_reason'] is None


# --- E23 and E24 (R14 part) tampered stored values ------------------------------------------------------------------------------

def _tamper(db, table: str, column: str, leaf: str, shape: str, value: str, row_id: str) -> None:
    target = (psql.SQL('jsonb_set({},{},%s::jsonb)').format(psql.Identifier(column), psql.Literal(leaf)) if shape == 'leaf'
              else psql.SQL('%s::jsonb'))
    sql(db, psql.SQL('UPDATE {} SET {}={} WHERE {}=%s').format(psql.Identifier(table), psql.Identifier(column), target,
                                                               psql.Identifier('shortlist_id' if table == 'campaign_ranking_assessments'
                                                                               else 'id')), (value, row_id))


def _stored(db, table: str, column: str, row_id: str) -> str:
    key = 'shortlist_id' if table == 'campaign_ranking_assessments' else 'id'
    return sql(db, psql.SQL('SELECT {}::text AS v FROM {} WHERE {}=%s').format(
        psql.Identifier(column), psql.Identifier(table), psql.Identifier(key)), (row_id,))[0]['v']


def _restore(db, table: str, column: str, original: str, row_id: str) -> None:
    _tamper(db, table, column, '', 'whole', original, row_id)


def _check_unreadable(client, db, shortlist_id: str, table: str, column: str, leaf: str, key: str, marker: dict,
                      whole_derived: tuple[str, ...] = (), text_leaf: bool = False) -> None:
    """Each bad value in both shapes gives the marker; other keys stay, except ``whole_derived`` keys that a whole tamper removes."""
    clean = shortlist(client, shortlist_id)['data']
    original = _stored(db, table, column, shortlist_id)
    assert len(UNREADABLE_VALUES) == 13
    for shape in ('leaf', 'whole'):
        for value in UNREADABLE_VALUES:
            if text_leaf and shape == 'leaf' and value == '"x"':
                continue  # A string is a readable value of a text leaf (as A1 did for the brief objective).
            _tamper(db, table, column, leaf, shape, value, shortlist_id)
            status, read = client.get(f'/shortlists/{shortlist_id}')
            assert status == 200, (shape, value[:20], read)
            assert read['data'][key] == marker
            skip = (key, 'result_statement', *(whole_derived if shape == 'whole' else ()))
            assert {k: v for k, v in read['data'].items() if k not in skip} == {k: v for k, v in clean.items() if k not in skip}
            _restore(db, table, column, original, shortlist_id)
    assert shortlist(client, shortlist_id)['data'] == clean


def test_e23_unreadable_coverage_assessment_both_shapes(journey):
    fixture, _, client = journey
    shortlist_id = generated(client, start(client, fixture.brief()))
    clean = shortlist(client, shortlist_id)['data']
    _check_unreadable(client, fixture.db, shortlist_id, 'shortlist_revisions', 'coverage_assessment', '{result,eligible_candidates}',
                      'coverage_assessment', SHORTLIST_UNREADABLE)
    _tamper(fixture.db, 'shortlist_revisions', 'coverage_assessment', '{result,eligible_candidates}', 'whole', '"x"', shortlist_id)
    assert shortlist(client, shortlist_id)['data']['result_statement'] == clean['result_statement']


def test_e23_coverage_count_controls_read_back_unchanged(journey):
    fixture, _, client = journey
    shortlist_id = generated(client, start(client, fixture.brief()))
    clean = shortlist(client, shortlist_id)['data']
    original = _stored(fixture.db, 'shortlist_revisions', 'coverage_assessment', shortlist_id)
    for value in (0, 9_007_199_254_740_991):
        _tamper(fixture.db, 'shortlist_revisions', 'coverage_assessment', '{result,eligible_candidates}', 'leaf', str(value), shortlist_id)
        data = shortlist(client, shortlist_id)['data']
        assert data['coverage_assessment']['result']['eligible_candidates'] == value
        assert 'state' not in data['coverage_assessment'] and data['coverage_assessment']['support_state'] == 'available'
    _restore(fixture.db, 'shortlist_revisions', 'coverage_assessment', original, shortlist_id)
    assert shortlist(client, shortlist_id)['data'] == clean


def test_e24_unreadable_selection_summary_both_shapes(journey):
    fixture, _, client = journey
    shortlist_id = generated(client, start(client, fixture.brief()))
    _check_unreadable(client, fixture.db, shortlist_id, 'shortlist_revisions', 'selection_summary', '{selected_count}',
                      'selection_summary', SHORTLIST_UNREADABLE)


def test_e24_unreadable_ranking_configuration_both_shapes(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture, **model_options(fixture.db)))
    shortlist_id = generated(client, start(client, fixture.brief()), method='ranked')
    assert shortlist(client, shortlist_id)['data']['ranking_assessment']['status'] == 'succeeded'
    _check_unreadable(client, fixture.db, shortlist_id, 'campaign_ranking_assessments', 'configuration', '{model}',
                      'ranking_assessment', {'state': 'unreadable', 'code': 'ranking_assessment_unreadable'},
                      whole_derived=('execution_profile',), text_leaf=True)


# --- E37 dispositions -----------------------------------------------------------------------------------------------------------

def test_e37_r14_reports_each_disposition_unchanged(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    client = api(make_app(fixture, offline_route=FaultyRoute(fixture.route, {2}, OSError('disk'))))
    submitted = recommend(client, start(client, fixture.brief()))[1]['receipt']
    lost = recommend(client, start(client, fixture.brief(objective='Orbelle skincare second')))[1]['receipt']
    human = curate(client, submitted['shortlist_id'], [], shortlist_version=1)
    first = shortlist(client, submitted['shortlist_id'])
    assert first['data']['disposition'] == {**submitted['disposition'], 'task': {'execution_state': 'queued', 'outcome': None, 'reason': None}}
    assert submitted['disposition']['status'] == 'submitted'
    assert first['allowed_actions'] == ['open_comparison']
    not_recorded = shortlist(client, lost['shortlist_id'])
    assert not_recorded['data']['disposition'] == {'status': 'not_recorded', 'reason': None, 'task_id': None, 'task': None}
    assert not_recorded['allowed_actions'] == ['curate', 'retry_discovery_admission', 'open_comparison']
    curated = shortlist(client, human['shortlist_id'])
    assert curated['data']['disposition'] == {'status': 'not_applicable', 'reason': None, 'task_id': None, 'task': None}
    assert curated['allowed_actions'] == ['curate', 'open_comparison'] and curated['data']['method_label'] == 'human_curated'


def test_e37_r14_reports_not_needed(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok', sufficient=True)
    client = api(make_app(fixture))
    receipt = recommend(client, start(client, fixture.brief()))[1]['receipt']
    data = shortlist(client, receipt['shortlist_id'])['data']
    assert data['disposition'] == {**receipt['disposition'], 'task': None}
    assert receipt['disposition'] == {'status': 'not_needed', 'reason': None, 'task_id': None}
    assert A5[0] in by_native(data['selected'])


def test_e37_r14_reports_a_refused_disposition_with_its_reason(journey):
    fixture, _, client = journey
    receipt = recommend(client, start(client, fixture.brief()))[1]['receipt']
    data = shortlist(client, receipt['shortlist_id'])['data']
    assert data['disposition'] == {**receipt['disposition'], 'task': None}
    assert receipt['disposition'] == {'status': 'refused', 'reason': 'offline_task_route_unconfigured', 'task_id': None}


# --- E43 legacy shortlist ---------------------------------------------------------------------------------------------------------

def test_e43_legacy_shortlist_reads_unrecorded_beside_a_generated_one(journey):
    fixture, app, client = journey
    campaign = start(client, fixture.brief())
    shortlist_id = generated(client, campaign)
    comparison_id = shortlist(client, shortlist_id)['data']['comparison_id']
    candidate = all_candidates(client, comparison_id)[0]
    legacy = app.campaigns.save_shortlist(comparison_id, (Selection(candidate['candidate_id'], 'Legacy pick'),), HUMAN, confirmed=False,
                                          expected_version=1, request_id=str(uuid.uuid4()))
    data = shortlist(client, legacy['shortlist_id'])['data']
    assert (data['method_label'], data['method_version'], data['ordering'], data['coverage_assessment']) == ('unrecorded', None, None, None)
    assert [item['position'] for item in data['selected']] == [None] and data['selected'][0]['reason'] == 'Legacy pick'
    assert data['result_statement']['decision']['method_label'] == 'unrecorded'
    assert data['result_statement']['limits'] == LIMITS
    new = shortlist(client, shortlist_id)['data']
    assert (new['method_label'], new['ordering']) == ('automated_deterministic_unranked', 'comparison_order')
    assert new['coverage_assessment'] is not None and [item['position'] for item in new['selected']] == [0, 1, 2, 3]


# --- E52 and AC12 eligibility ----------------------------------------------------------------------------------------------------

def test_e52_a2_is_selected_and_every_gap_list_has_fees_and_audience_geography(journey):
    fixture, _, client = journey
    selected = shortlist(client, generated(client, start(client, fixture.brief())))['data']['selected']
    assert NATIVE['a2'] in by_native(selected)
    assert len(selected) == 4
    for item in selected:
        assert {'fees', 'audience_geography'} <= set(item['gaps'])
    a2 = by_native(selected)[NATIVE['a2']]
    assert judgment(a2, 'c-brand') == {'criterion_id': 'c-brand', 'state': 'satisfied', 'review_status': judgment(a2, 'c-brand')['review_status'],
                                       'acknowledged': False}
    assert a2['support_ids'] == fixture.posts['a2']['interpretation_ids']
    assert [e['id'] for e in a2['evidence']] == fixture.posts['a2']['interpretation_ids']


# --- E11 successors ------------------------------------------------------------------------------------------------------------

def test_e11_successor_ids_list_the_curation_and_the_regeneration(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    original = recommend(client, campaign)[1]['receipt']
    selected = shortlist(client, original['shortlist_id'])['data']['selected']
    curated = curate(client, original['shortlist_id'], [confirmable(selected[0])], shortlist_version=1)
    run_discovery(fixture, original['disposition']['task_id'])
    event_id = completion_event(app)['event_id']
    status, result = client.command(f'/regeneration-offers/{event_id}/accept', target=campaign['brief_id'], expected_head=heads(1, 2),
                                    payload={'interpretation_id': None})
    assert status == 200, result
    successor = result['receipt']['successor_shortlist_id']
    data = shortlist(client, original['shortlist_id'])['data']
    assert data['successor_shortlist_ids'] == [curated['shortlist_id'], successor]
    assert data['current_shortlist_version'] == 3 and data['selected'] == selected
    assert shortlist(client, curated['shortlist_id'])['data']['successor_shortlist_ids'] == []
    assert shortlist(client, curated['shortlist_id'])['data']['source_shortlist_id'] == original['shortlist_id']
    assert shortlist(client, original['shortlist_id'])['allowed_actions'] == ['open_comparison']


# --- E54 and E57 regeneration with new support of A4 ----------------------------------------------------------------------------------

@pytest.fixture
def regenerated(stack, tmp_path):
    """F12-tiktok: R5, then the normal owners publish a non-synthetic B1 post of A4 (I5), the coverage task completes, then R8."""
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    original = recommend(client, campaign)[1]['receipt']
    before = shortlist(client, original['shortlist_id'])['data']
    new = publish_post(stack, 'a4-new', NATIVE['a4'], 'Orbelle skincare evening routine', captured_days=1, published_days=1,
                       platform='tiktok')
    run_discovery(fixture, original['disposition']['task_id'])
    event_id = completion_event(app)['event_id']
    status, result = client.command(f'/regeneration-offers/{event_id}/accept', target=campaign['brief_id'], expected_head=heads(1, 1),
                                    payload={'interpretation_id': None})
    assert status == 200 and result['receipt']['status'] == 'generated', result
    return fixture, client, original['shortlist_id'], before, new, result['receipt']['successor_shortlist_id']


def test_e54_new_evidence_keeps_the_original_and_the_successor_cites_it(regenerated):
    _, client, original_id, before, new, successor_id = regenerated
    after = shortlist(client, original_id)['data']
    assert [(i['candidate_id'], i['position']) for i in after['selected']] == [(i['candidate_id'], i['position']) for i in before['selected']]
    assert (after['version'], after['method_version'], after['producer']) == (1, before['method_version'], before['producer'])
    assert new['observation_id'] not in after['result_statement']['evidence']
    successor = shortlist(client, successor_id)['data']
    assert successor['version'] == 2 and successor['method_label'] == 'automated_deterministic_unranked'
    assert new['observation_id'] in successor['result_statement']['evidence']
    assert after['successor_shortlist_ids'] == [successor_id]


def test_e57_successor_a4_brand_is_satisfied_by_i5_and_no_synthetic_account_is_a_candidate(regenerated):
    _, client, _, _, new, successor_id = regenerated
    assert len(new['interpretation_ids']) == 1
    successor = shortlist(client, successor_id)['data']
    a4 = by_native(successor['selected'])[NATIVE['a4']]
    assert judgment(a4, 'c-brand')['state'] == 'satisfied' and a4['support_ids'] == new['interpretation_ids']
    assert judgment(a4, 'c-product')['state'] == 'unknown'
    assert judgment(a4, 'c-fee')['state'] == 'unknown' and judgment(a4, 'c-fee')['review_status'] == 'not_assessable'
    candidates = all_candidates(client, successor['comparison_id'])
    assert candidates and all(c['account_key']['namespace'] == 'public' for c in candidates)
    assert DISCOVERED not in by_native(candidates)
    r13_a4 = by_native(candidates)[NATIVE['a4']]
    assert next(j for j in r13_a4['judgments'] if j['criterion_id'] == 'c-brand')['support_ids'] == new['interpretation_ids']


# --- E74 synthetic discovery support never counts ----------------------------------------------------------------------------------

def test_e74_synthetic_i6_is_not_cited_and_creator_1_keeps_only_p7(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = api(app)
    p7 = publish_post(stack, 'p7', DISCOVERED, 'Daily skincare note', captured_days=40, published_days=40, platform='tiktok',
                      namespace='offline-keyword:public')
    assert p7['interpretation_ids'] == []
    campaign = start(client, fixture.brief())
    original = recommend(client, campaign)[1]['receipt']
    assert original['disposition']['status'] == 'submitted', original
    run_discovery(fixture, original['disposition']['task_id'])
    synthetic = [row['id'] for row in sql(fixture.db, "SELECT a.id::text AS id FROM knowledge_assertions a JOIN source_observations o "
                                                      "ON o.id=a.observation_id WHERE o.synthetic AND a.predicate='brand_mention'")]
    assert len(synthetic) == 1
    event_id = completion_event(app)['event_id']
    status, result = client.command(f'/regeneration-offers/{event_id}/accept', target=campaign['brief_id'], expected_head=heads(1, 1),
                                    payload={'interpretation_id': None})
    assert status == 200 and result['receipt']['status'] == 'generated', result
    successor = shortlist(client, result['receipt']['successor_shortlist_id'])['data']
    candidates = by_native(all_candidates(client, successor['comparison_id']))
    creator = candidates[DISCOVERED]
    brand = next(j for j in creator['judgments'] if j['criterion_id'] == 'c-brand')
    assert (brand['state'], brand['support_ids']) == ('unknown', [])
    assert creator['observation_ids'] == [p7['observation_id']]
    a4 = next(j for j in candidates[NATIVE['a4']]['judgments'] if j['criterion_id'] == 'c-brand')
    assert a4['state'] == 'unknown'
    a1 = next(j for j in candidates[NATIVE['a1']]['judgments'] if j['criterion_id'] == 'c-brand')
    assert a1['support_ids'] == fixture.posts['a1']['interpretation_ids'] and a1['state'] == 'satisfied'
    cited = {s for c in candidates.values() for j in (c['judgments'] or ()) for s in j['support_ids']}
    cited |= {s for item in successor['selected'] for s in item['support_ids']}
    assert cited and synthetic[0] not in cited and synthetic[0] not in successor['result_statement']['evidence']
    assert 'synthetic_support_excluded' in successor['result_statement']['limits']
    assert PRODUCT_P1 not in str(creator)


# --- S12 GF1 (S12-R1-C8, AC5, E78): R14 sends the criteria one time at the top, in the R13 shape ---------------------------------

CRITERION_ITEM_KEYS = {'criterion_id', 'label', 'kind', 'value', 'required', 'operator', 'unknown_handling', 'importance'}


def test_gf1_r14_sends_the_criteria_one_time_at_the_top_in_the_r13_shape(journey):
    fixture, _, client = journey
    status, result = recommend(client, start(client, fixture.brief()))
    assert status == 200 and result['receipt']['status'] == 'generated', result
    data = shortlist(client, result['receipt']['shortlist_id'])['data']
    comparison = client.get(f"/comparisons/{data['comparison_id']}")[1]['data']
    assert comparison['criteria'] and all(set(c) == CRITERION_ITEM_KEYS for c in comparison['criteria'])
    assert 'criteria' in data, sorted(data)
    assert data['criteria'] == comparison['criteria']
    assert [c['criterion_id'] for c in data['criteria']] == ['c-brand', 'c-product', 'c-fee']
    assert isinstance(data['executable_profile'], dict) and 'criteria' not in data['executable_profile']
    assert data['executable_profile']['brief_version'] == 1
    # Sibling clause: no other key of the page repeats a criteria list.
    nested, pending = [], [(key, value) for key, value in data.items() if key != 'criteria']
    while pending:
        key, value = pending.pop()
        if isinstance(value, dict):
            nested += [inner for inner in value if inner == 'criteria']
            pending += value.items()
        elif isinstance(value, list):
            pending += [(key, entry) for entry in value]
    assert nested == []
    order = [c['criterion_id'] for c in data['criteria']]
    rationales = [item['rationale'] for item in data['selected']]
    assert rationales and all(rationale for rationale in rationales)
    for rationale in rationales:
        assert [ref['criterion_id'] for ref in rationale] == order
