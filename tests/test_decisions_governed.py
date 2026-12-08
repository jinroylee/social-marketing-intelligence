"""S12 governed comparison read R13 (AC6, AC7 R13 part, AC12 judgments, E01, E02, E12, E14, E24 R13 part, E38, E40)."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from psycopg import sql as psql

from decisions_support import (BRAND_B1, C_TOPIC, PRODUCT_P1, TOPIC_T1, UNREADABLE_VALUES, all_candidates, api, build_f12, by_native,
                               compare, confirmable, counts, curate, deny, interpretation_options, make_app, recommend, restart, sql, start)
from support.clock import BASE

NATIVE = {'a1': 'a1-creator', 'a2': 'a2-creator', 'a3': 'a3-creator', 'a4': 'a4-creator'}
TOP_KEYS = {'comparison_id', 'campaign_id', 'brief_id', 'brief_version', 'source_mode', 'method_version', 'prepared_by', 'actor_kind',
            'prepared_at', 'criteria_interpretation_id', 'criteria_profile_version', 'criteria', 'coverage', 'candidates', 'next_cursor',
            'result_statement'}
ITEM_KEYS = {'candidate_id', 'position', 'origin', 'support_state', 'assessment', 'account_id', 'account_key', 'judgments', 'unknowns',
             'observation_ids', 'source_dates'}
RETRIEVAL_KEYS = {'scope_digest', 'scan_bound', 'metadata_inspections', 'candidate_inspections', 'publications_scanned', 'publication_limit',
                  'publication_limit_reached', 'result_limit_reached', 'member_limit', 'account_limit', 'account_limit_reached'}
STATEMENT_KEYS = {'decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence',
                  'uncertainty', 'freshness', 'limits'}
LIMITS = ['bounded_current_knowledge', 'no_audience_fee_or_sales_evidence', 'no_creator_availability', 'no_campaign_effectiveness',
          'synthetic_support_excluded']
HUMAN_CRITERIA = [
    {'criterion_id': 'c-brand', 'label': 'Brand mention', 'kind': 'brand_mention', 'value': BRAND_B1, 'required': True,
     'operator': 'include', 'unknown_handling': 'acknowledge', 'importance': 'requirement'},
    {'criterion_id': 'c-product', 'label': 'Product mention', 'kind': 'product_mention', 'value': PRODUCT_P1, 'required': False,
     'operator': 'include', 'unknown_handling': 'acknowledge', 'importance': 'preference'},
    {'criterion_id': 'c-fee', 'label': 'Fee', 'kind': 'fee', 'value': None, 'required': False, 'operator': 'include',
     'unknown_handling': 'acknowledge', 'importance': 'preference'}]
UNREADABLE_COVERAGE = {'state': 'unreadable', 'code': 'comparison_unreadable'}
UNREADABLE_BODY = {'state': 'unreadable', 'code': 'candidate_body_unreadable'}


@pytest.fixture
def journey(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    return fixture, app, api(app)


def judgment(item: dict, criterion_id: str) -> dict:
    return next(j for j in item['judgments'] if j['criterion_id'] == criterion_id)


# --- AC6 page shape and AC12 judgments -----------------------------------------------------------------------------------

def test_ac6_page_has_the_top_level_values_once_and_compact_candidates(journey):
    fixture, _, client = journey
    campaign = start(client, fixture.brief())
    comparison_id = compare(client, campaign)
    status, page = client.get(f'/comparisons/{comparison_id}')
    assert status == 200 and page['content_state'] == 'governed'
    assert set(page['frontier']) == {'campaigns', 'ingestion', 'knowledge'} and page['display_valid_until'] is not None
    assert page['allowed_actions'] == ['recommend', 'inspect_candidate']
    data = page['data']
    assert set(data) == TOP_KEYS
    assert (data['comparison_id'], data['campaign_id'], data['brief_id'], data['brief_version']) == (
        comparison_id, campaign['campaign_id'], campaign['brief_id'], 1)
    assert (data['source_mode'], data['method_version'], data['prepared_by'], data['actor_kind']) == (
        'current_knowledge', 'current-kb-caption-comparison-v1', 'local-rule-preparation', 'automation')
    assert (data['criteria_interpretation_id'], data['criteria_profile_version']) == (None, 'structured-caption-criteria-v1')
    assert data['criteria'] == HUMAN_CRITERIA
    coverage = data['coverage']
    assert set(coverage) == {'retrieval', 'candidate_count', 'candidate_limit', 'candidate_limit_reached', 'discovery_seed_count',
                             'ordering', 'ranking'}
    assert set(coverage['retrieval']) == RETRIEVAL_KEYS
    assert (coverage['candidate_count'], coverage['candidate_limit'], coverage['candidate_limit_reached'], coverage['discovery_seed_count'],
            coverage['ordering'], coverage['ranking']) == (4, 100, False, 0, 'pinned_query_account_support_order', 'unranked')
    assert data['next_cursor'] is None
    text = json.dumps(data)
    assert 'discovery_seeds' not in text and 'knowledge_query' not in text and 'executable_profile' not in text
    items = data['candidates']
    assert len(items) == 4 and [c['position'] for c in items] == [0, 1, 2, 3]
    assert set(by_native(items)) == set(NATIVE.values())
    for item in items:
        assert set(item) == ITEM_KEYS
        assert item['support_state'] == 'available' and item['origin'] == 'retrieved'
        assert [j['criterion_id'] for j in item['judgments']] == ['c-brand', 'c-product', 'c-fee']
        assert all(set(j) == {'criterion_id', 'state', 'review_status', 'support_ids'} for j in item['judgments'])
        assert not any(u.startswith('criterion:') for u in item['unknowns'])
        assert {'fees', 'audience_geography'} <= set(item['unknowns'])
        assert len(item['observation_ids']) == 1 and len(item['source_dates']) == 1


def test_ac12_judgments_follow_the_fixture_claims_and_a2_is_eligible(journey):
    fixture, _, client = journey
    campaign = start(client, fixture.brief())
    items = by_native(all_candidates(client, compare(client, campaign)))
    assert set(items) == set(NATIVE.values())
    for label in ('a1', 'a2', 'a3'):
        item = items[NATIVE[label]]
        claims = fixture.posts[label]['interpretation_ids']
        assert len(claims) == 1
        assert judgment(item, 'c-brand') == {'criterion_id': 'c-brand', 'state': 'satisfied', 'review_status': 'provisional',
                                             'support_ids': claims}
        assert item['observation_ids'] == [fixture.posts[label]['observation_id']]
    a4 = items[NATIVE['a4']]
    assert judgment(a4, 'c-brand') == {'criterion_id': 'c-brand', 'state': 'unknown', 'review_status': 'not_assessable', 'support_ids': []}
    for item in items.values():
        assert judgment(item, 'c-product')['state'] == 'unknown' and judgment(item, 'c-product')['support_ids'] == []
        assert judgment(item, 'c-fee') == {'criterion_id': 'c-fee', 'state': 'unknown', 'review_status': 'not_assessable', 'support_ids': []}
    a2 = items[NATIVE['a2']]
    assert (a2['assessment'], a2['account_key'], a2['support_state']) == (
        'eligible_with_explicit_gaps', {'platform': 'instagram', 'namespace': 'public', 'kind': 'account', 'native_id': 'a2-creator'},
        'available')
    assert items[NATIVE['a3']]['source_dates'][0]['captured_at'] is None


def test_ac7_comparison_statement_has_the_ten_keys_and_the_fixture_values(journey):
    fixture, _, client = journey
    campaign = start(client, fixture.brief())
    comparison_id = compare(client, campaign)
    data = client.get(f'/comparisons/{comparison_id}')[1]['data']
    statement = data['result_statement']
    assert set(statement) == STATEMENT_KEYS
    assert statement['decision'] == {'comparison_id': comparison_id, 'method_version': 'current-kb-caption-comparison-v1', 'ranking': 'unranked'}
    assert statement['population'] == {'candidate_count': 4, 'selected_count': None, 'excluded_count': 0, 'deferred_count': 0,
                                       'empty_reason': None}
    assert statement['market_coverage'] == {'target_market': 'KR', 'platforms': ['instagram']}
    assert statement['source_coverage'] == data['coverage']
    assert statement['time_window'] == {'publication_from': None, 'publication_to': None, 'max_age_seconds': None}
    assert statement['method_versions'] == {'method_version': 'current-kb-caption-comparison-v1',
                                            'criteria_profile_version': 'structured-caption-criteria-v1', 'criteria_interpretation_id': None,
                                            'scope_compiler': 'human-literal-scope-v4', 'coverage_profile': 'supported-campaign-coverage-v1',
                                            'ranking_profile': None}
    # One observation per account; a1-a3 each have one supported brand claim.
    assert statement['evidence']['observation_count'] == 4 and statement['evidence']['interpretation_count'] == 3
    assert {'fees', 'audience_geography', 'contracts'} <= set(statement['uncertainty'])
    assert not any(code.startswith('criterion:') for code in statement['uncertainty'])
    # a1 (2 days) and a2 (3 days) are fresh, a4 (40 days) is stale, a3 has no capture date.
    assert statement['freshness'] == {'fresh_candidates': 2, 'stale_candidates': 1, 'unknown_capture_candidates': 1,
                                      'checked_at': data['prepared_at']}
    assert statement['limits'] == [*LIMITS, 'unranked_order']


# --- E01 and explicit interpretation selection (AC1) ---------------------------------------------------------------------------

@pytest.fixture
def interpreted(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture, **interpretation_options(fixture.db, [C_TOPIC]))
    client = api(app)
    campaign = start(client, fixture.brief(original_input='Orbelle skincare with a glow routine'))
    status, result = client.command(f"/campaigns/{campaign['campaign_id']}/interpretations", target=campaign['brief_id'], expected_head=1)
    assert status == 200 and result['receipt']['status'] == 'succeeded', result
    return fixture, app, client, campaign, result['receipt']['interpretation_id']


def test_e01_selected_interpretation_adds_c_topic_and_keeps_the_human_scope(interpreted):
    _, _, client, campaign, interpretation_id = interpreted
    selected = client.get(f"/comparisons/{compare(client, campaign, interpretation_id=interpretation_id)}")[1]['data']
    human = client.get(f"/comparisons/{compare(client, campaign)}")[1]['data']
    assert selected['criteria_interpretation_id'] == interpretation_id and human['criteria_interpretation_id'] is None
    topic = f'generated:{interpretation_id}:c-topic'
    assert [c['criterion_id'] for c in selected['criteria']] == ['c-brand', 'c-product', 'c-fee', topic]
    assert selected['criteria'][:3] == HUMAN_CRITERIA and human['criteria'] == HUMAN_CRITERIA
    assert selected['criteria'][3] == {'criterion_id': topic, 'label': 'Glow routine topic', 'kind': 'topic_mention', 'value': TOPIC_T1,
                                       'required': False, 'operator': 'include', 'unknown_handling': 'acknowledge', 'importance': 'preference'}
    assert selected['coverage']['retrieval']['scope_digest'] == human['coverage']['retrieval']['scope_digest']
    assert len(selected['coverage']['retrieval']['scope_digest']) == 64
    assert all([j['criterion_id'] for j in c['judgments']] == ['c-brand', 'c-product', 'c-fee', topic] for c in selected['candidates'])
    assert selected['candidates'] and selected['result_statement']['method_versions']['criteria_interpretation_id'] == interpretation_id


def test_ac1_explicit_selection_is_used_by_r4_and_r5_and_r12_offers_it(interpreted):
    _, _, client, campaign, interpretation_id = interpreted
    status, read = client.get(f'/interpretations/{interpretation_id}')
    assert status == 200 and read['data']['selectable'] is True and read['allowed_actions'] == ['select_interpretation']
    topic = f'generated:{interpretation_id}:c-topic'
    assert [c['id'] for c in read['data']['generated_criteria']] == [topic]
    status, result = recommend(client, campaign, interpretation_id=interpretation_id)
    assert status == 200, result
    shortlist = client.get(f"/shortlists/{result['receipt']['shortlist_id']}")[1]['data']
    assert shortlist['execution_profile']['criteria_interpretation_id'] == interpretation_id
    assert [c['criterion_id'] for c in shortlist['criteria']] == ['c-brand', 'c-product', 'c-fee', topic]
    assert shortlist['result_statement']['method_versions']['criteria_interpretation_id'] == interpretation_id
    comparison = client.get(f"/comparisons/{shortlist['comparison_id']}")[1]['data']
    assert comparison['criteria_interpretation_id'] == interpretation_id
    status, human = recommend(client, campaign, shortlist_version=1)
    human_view = client.get(f"/shortlists/{human['receipt']['shortlist_id']}")[1]['data']
    assert human_view['execution_profile']['criteria_interpretation_id'] is None
    assert [c['criterion_id'] for c in human_view['criteria']] == ['c-brand', 'c-product', 'c-fee']


def test_e51_journey_reopens_the_same_values_after_a_restart(interpreted):
    fixture, app, client, campaign, interpretation_id = interpreted
    status, revised = client.command(f"/campaigns/{campaign['campaign_id']}/briefs", expected_head=1,
                                     payload={'brief': fixture.brief(original_input='Orbelle skincare with a glow routine, version two')})
    assert status == 200, revised
    campaign = {**campaign, 'brief_id': revised['receipt']['brief_id']}
    status, result = client.command(f"/campaigns/{campaign['campaign_id']}/interpretations", target=campaign['brief_id'], expected_head=2)
    assert status == 200 and result['receipt']['status'] == 'succeeded'
    interpretation_id = result['receipt']['interpretation_id']
    status, recommended = recommend(client, campaign, brief_version=2, interpretation_id=interpretation_id)
    assert status == 200, recommended
    shortlist_id = recommended['receipt']['shortlist_id']
    paths = [f"/briefs/{campaign['brief_id']}", f"/campaigns/{campaign['campaign_id']}/briefs",
             f"/campaigns/{campaign['campaign_id']}/shortlists", f'/shortlists/{shortlist_id}']
    before = {path: client.get(path)[1]['data'] for path in paths}
    comparison_id = before[f'/shortlists/{shortlist_id}']['comparison_id']
    before['comparison'] = client.get(f'/comparisons/{comparison_id}')[1]['data']
    reopened = api(restart(app, fixture))
    after = {path: reopened.get(path)[1]['data'] for path in paths}
    after['comparison'] = reopened.get(f'/comparisons/{comparison_id}')[1]['data']
    # The route state is the current server configuration, not a saved value: the restarted server has no model route.
    brief_path = f"/briefs/{campaign['brief_id']}"
    assert before[brief_path].pop('interpretation_route') == {'status': 'configured', 'execution_mode': 'simulated', 'reason': None}
    assert after[brief_path].pop('interpretation_route') == {'status': 'unavailable', 'execution_mode': None, 'reason': 'model_route_unavailable'}
    assert after == before
    assert before[f"/briefs/{campaign['brief_id']}"]['document']['original_input'] == 'Orbelle skincare with a glow routine, version two'
    assert before['comparison']['criteria_interpretation_id'] == interpretation_id
    selected = before[f'/shortlists/{shortlist_id}']['selected']
    assert selected and [s['position'] for s in selected] == list(range(len(selected)))
    assert [c['candidate_id'] for c in before['comparison']['candidates']] == [c['candidate_id'] for c in after['comparison']['candidates']]


# --- E02 publication window ---------------------------------------------------------------------------------------------------

def test_e02_publication_from_after_a3_removes_a3(journey):
    fixture, _, client = journey
    start_at = (BASE - timedelta(days=50)).isoformat()
    campaign = start(client, fixture.brief(publication_from=start_at))
    data = client.get(f'/comparisons/{compare(client, campaign)}')[1]['data']
    assert set(by_native(data['candidates'])) == {NATIVE['a1'], NATIVE['a2'], NATIVE['a4']}
    assert data['coverage']['candidate_count'] == 3 and data['coverage']['retrieval']['account_limit_reached'] is False
    assert data['result_statement']['time_window']['publication_from'] == start_at
    control = start(client, fixture.brief())
    assert NATIVE['a3'] in by_native(client.get(f'/comparisons/{compare(client, control)}')[1]['data']['candidates'])


# --- E14 paging -----------------------------------------------------------------------------------------------------------------

def test_e14_forty_five_candidates_page_by_position(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, large=41)
    client = api(make_app(fixture))
    comparison_id = compare(client, start(client, fixture.brief()))
    seen, cursors, sizes, path = [], [], [], f'/comparisons/{comparison_id}'
    while True:
        status, page = client.get(path)
        assert status == 200, page
        data = page['data']
        assert [c['criterion_id'] for c in data['criteria']] == ['c-brand', 'c-product', 'c-fee']
        assert data['coverage']['candidate_count'] == 45 and data['result_statement']['population']['candidate_count'] == 45
        for item in data['candidates']:
            assert len(item['judgments']) == 3
            assert all(set(j) == {'criterion_id', 'state', 'review_status', 'support_ids'} for j in item['judgments'])
        seen += [c['position'] for c in data['candidates']]
        sizes.append(len(data['candidates']))
        cursors.append(data['next_cursor'])
        if data['next_cursor'] is None:
            break
        path = f"/comparisons/{comparison_id}?cursor={data['next_cursor']}"
    assert sizes == [20, 20, 5] and cursors == ['19', '39', None] and seen == list(range(45))
    ids = [c['candidate_id'] for c in all_candidates(client, comparison_id)]
    assert len(ids) == 45 == len(set(ids))
    for query in ('limit=24', 'limit=0'):
        status, refused = client.get(f'{path.split("?")[0]}?{query}')
        assert (status, refused['error']['code'], refused['error']['reason']) == (400, 'invalid_request', None)
    status, last = client.get(f'/comparisons/{comparison_id}?limit=23&cursor=39')
    assert status == 200 and [c['position'] for c in last['data']['candidates']] == [40, 41, 42, 43, 44]


@pytest.mark.parametrize(('query', 'status'), [
    ('limit=23', 200), ('limit=1', 200), ('cursor=0', 200), ('cursor=99', 200), ('synthetic=false', 200), ('synthetic=true', 200),
    ('limit=24', 400), ('limit=0', 400), ('limit=-1', 400), ('limit=01', 400), ('limit=1&limit=2', 400), ('cursor=2147483648', 400),
    ('cursor=-1', 400), ('cursor=abc', 400), ('cursor=00', 400), ('cursor=' + '9' * 4_300, 400), ('cursor=1&cursor=2', 400),
    ('synthetic=yes', 400), ('synthetic=True', 400), ('synthetic=', 400), ('synthetic=true&synthetic=true', 400), ('offset=1', 400)])
def test_e14_query_keys_are_checked_before_the_owner_read(journey, query, status):
    fixture, _, client = journey
    comparison_id = compare(client, start(client, fixture.brief()))
    before = counts(fixture.db)
    result_status, result = client.get(f'/comparisons/{comparison_id}?{query}')
    assert result_status == status, result
    if status == 400:
        assert result['error']['code'] == 'invalid_request' and result['error']['reason'] is None
    assert counts(fixture.db) == before


@pytest.mark.parametrize('path', ['/comparisons/not-a-uuid', '/comparisons/6F9619FF-8B86-D011-B42D-00C04FC964FF',
                                  '/shortlists/not-a-uuid', '/shortlists/6F9619FF-8B86-D011-B42D-00C04FC964FF'])
def test_ac1_non_canonical_path_ids_are_400(journey, path):
    _, _, client = journey
    status, result = client.get(path)
    assert (status, result['error']['code'], result['error']['reason']) == (400, 'invalid_request', None)


def test_ac3_unknown_comparison_and_shortlist_are_404_with_reason(journey):
    _, _, client = journey
    for path, reason in (('/comparisons/00000000-0000-4000-8000-000000000000', 'comparison_not_found'),
                         ('/shortlists/00000000-0000-4000-8000-000000000000', 'shortlist_not_found')):
        status, result = client.get(path)
        assert (status, result['error']['code'], result['error']['retry_kind'], result['error']['reason']) == (
            404, 'not_found', 'same-read', reason)


# --- E12 synthetic visibility on reads --------------------------------------------------------------------------------------------

def test_e12_synthetic_true_reads_the_same_result_as_false(journey):
    fixture, _, client = journey
    campaign = start(client, fixture.brief())
    comparison_id = compare(client, campaign)
    shortlist_id = recommend(client, campaign)[1]['receipt']['shortlist_id']
    for path in (f'/comparisons/{comparison_id}', f'/shortlists/{shortlist_id}'):
        plain = client.get(path)[1]
        hidden = client.get(path + '?synthetic=false')[1]
        shown = client.get(path + '?synthetic=true')[1]
        assert plain['content_state'] == hidden['content_state'] == shown['content_state'] == 'governed'
        assert plain['data'] == hidden['data'] == shown['data']
        assert plain['allowed_actions'] == shown['allowed_actions']
    assert client.get(f'/shortlists/{shortlist_id}')[1]['data']['selected']
    status, refused = client.get(f'/shortlists/{shortlist_id}?synthetic=yes')
    assert (status, refused['error']['reason']) == (400, None)
    for query in ('limit=24', 'page=1'):
        status, refused = client.get(f'/shortlists/{shortlist_id}?{query}')
        assert status == 400, query


# --- E24 tampered comparison values (R13 part) -------------------------------------------------------------------------------

def _tamper(db, table: str, column: str, leaf: str, shape: str, value: str, row_id: str) -> None:
    target = (psql.SQL('jsonb_set({},{},%s::jsonb)').format(psql.Identifier(column), psql.Literal(leaf)) if shape == 'leaf'
              else psql.SQL('%s::jsonb'))
    sql(db, psql.SQL('UPDATE {} SET {}={} WHERE id=%s').format(psql.Identifier(table), psql.Identifier(column), target), (value, row_id))


def _restore(db, table: str, column: str, original: str, row_id: str) -> None:
    sql(db, psql.SQL('UPDATE {} SET {}=%s::jsonb WHERE id=%s').format(psql.Identifier(table), psql.Identifier(column)), (original, row_id))


@pytest.mark.parametrize('shape', ['leaf', 'whole'])
def test_e24_unreadable_comparison_coverage_and_candidate_body(journey, shape):
    fixture, _, client = journey
    comparison_id = compare(client, start(client, fixture.brief()))
    path = f'/comparisons/{comparison_id}'
    clean = client.get(path)[1]['data']
    first = clean['candidates'][0]
    coverage = sql(fixture.db, 'SELECT coverage::text AS v FROM comparison_drafts WHERE id=%s', (comparison_id,))[0]['v']
    body = sql(fixture.db, 'SELECT body::text AS v FROM comparison_candidates WHERE id=%s', (first['candidate_id'],))[0]['v']
    assert len(UNREADABLE_VALUES) == 13
    for value in UNREADABLE_VALUES:
        _tamper(fixture.db, 'comparison_drafts', 'coverage', '{candidate_count}', shape, value, comparison_id)
        status, page = client.get(path)
        assert status == 200 and page['content_state'] == 'governed', value[:20]
        assert page['data']['coverage'] == UNREADABLE_COVERAGE
        assert page['data']['result_statement']['source_coverage'] is None
        assert page['data']['candidates'] == clean['candidates'] and page['data']['criteria'] == clean['criteria']
        _restore(fixture.db, 'comparison_drafts', 'coverage', coverage, comparison_id)
        _tamper(fixture.db, 'comparison_candidates', 'body', '{judgments,0,state}', shape, value, first['candidate_id'])
        status, page = client.get(path)
        assert status == 200, value[:20]
        item = page['data']['candidates'][0]
        assert {key: item[key] for key in ('assessment', 'judgments', 'unknowns', 'observation_ids', 'source_dates')} == dict.fromkeys(
            ('assessment', 'judgments', 'unknowns', 'observation_ids', 'source_dates'), UNREADABLE_BODY)
        assert {key: item[key] for key in ('candidate_id', 'position', 'account_key', 'support_state')} == {
            key: first[key] for key in ('candidate_id', 'position', 'account_key', 'support_state')}
        assert page['data']['candidates'][1:] == clean['candidates'][1:] and page['data']['coverage'] == clean['coverage']
        _restore(fixture.db, 'comparison_candidates', 'body', body, first['candidate_id'])
    assert client.get(path)[1]['data'] == clean


def test_e24_count_controls_read_back_unchanged(journey):
    fixture, _, client = journey
    comparison_id = compare(client, start(client, fixture.brief()))
    for value in (0, 9_007_199_254_740_991):
        _tamper(fixture.db, 'comparison_drafts', 'coverage', '{candidate_count}', 'leaf', str(value), comparison_id)
        data = client.get(f'/comparisons/{comparison_id}')[1]['data']
        assert data['coverage']['candidate_count'] == value and 'state' not in data['coverage']
    _tamper(fixture.db, 'comparison_drafts', 'coverage', '{candidate_count}', 'leaf', '9007199254740992', comparison_id)
    assert client.get(f'/comparisons/{comparison_id}')[1]['data']['coverage'] == UNREADABLE_COVERAGE


# --- E38 one support state across R13, R14 and the S10 inspector ---------------------------------------------------------------

def test_e38_r13_r14_and_the_inspector_report_one_withdrawn_member_unavailable(journey):
    fixture, app, client = journey
    campaign = start(client, fixture.brief())
    shortlist_id = recommend(client, campaign)[1]['receipt']['shortlist_id']
    comparison_id = client.get(f'/shortlists/{shortlist_id}')[1]['data']['comparison_id']
    deny(fixture.db, fixture.posts['a1']['observation_id'])
    candidates = by_native(client.get(f'/comparisons/{comparison_id}')[1]['data']['candidates'])
    selected = by_native(client.get(f'/shortlists/{shortlist_id}')[1]['data']['selected'])
    assert candidates[NATIVE['a1']]['support_state'] == 'unavailable' and selected[NATIVE['a1']]['reason_state'] == 'unavailable'
    status, inspector = client.get(f"/evidence/candidates/{candidates[NATIVE['a1']]['candidate_id']}")
    assert status == 200 and inspector['content_state'] == 'withheld' and inspector['data']['availability'] == 'unavailable'
    # Near-miss sibling: a2 stays available in all three reads.
    assert candidates[NATIVE['a2']]['support_state'] == 'available' and selected[NATIVE['a2']]['reason_state'] == 'available'
    status, sibling = client.get(f"/evidence/candidates/{candidates[NATIVE['a2']]['candidate_id']}")
    assert sibling['content_state'] == 'governed' and sibling['data']['availability'] == 'available'
    owner = app.campaigns.read_comparison(comparison_id, app.actor)
    states = {c['account_key']['native_id']: c['support_state'] for c in owner['candidates']}
    assert states == {native: item['support_state'] for native, item in candidates.items()}


def test_e38_interpretation_withdrawal_is_unavailable_in_r13_and_the_owner_read(journey):
    fixture, app, client = journey
    comparison_id = compare(client, start(client, fixture.brief()))
    claim = fixture.posts['a2']['interpretation_ids'][0]
    sql(fixture.db, "UPDATE knowledge_assertions SET support_state='withdrawn' WHERE id=%s", (claim,))
    candidates = by_native(client.get(f'/comparisons/{comparison_id}')[1]['data']['candidates'])
    owner = {c['account_key']['native_id']: c['support_state'] for c in app.campaigns.read_comparison(comparison_id, app.actor)['candidates']}
    assert candidates[NATIVE['a2']]['support_state'] == owner[NATIVE['a2']] == 'unavailable'
    assert candidates[NATIVE['a2']]['judgments'] is None and candidates[NATIVE['a2']]['observation_ids'] is None
    assert candidates[NATIVE['a1']]['support_state'] == owner[NATIVE['a1']] == 'available'


# --- E40 reads write no row ---------------------------------------------------------------------------------------------------------

def test_e40_r13_and_r14_write_no_row_also_after_a_restart(journey):
    fixture, app, client = journey
    campaign = start(client, fixture.brief())
    shortlist_id = recommend(client, campaign)[1]['receipt']['shortlist_id']
    selected = client.get(f'/shortlists/{shortlist_id}')[1]['data']['selected']
    curate(client, shortlist_id, [confirmable(selected[0])], shortlist_version=1)
    comparison_id = compare(client, campaign)
    before = counts(fixture.db)
    assert sum(before.values()) > 0
    for reader in (client, api(restart(app, fixture))):
        for path in (f'/comparisons/{comparison_id}', f'/comparisons/{comparison_id}?limit=1&cursor=0&synthetic=true',
                     f'/shortlists/{shortlist_id}', f'/shortlists/{shortlist_id}?synthetic=true'):
            status, _ = reader.get(path)
            assert status == 200
        assert counts(fixture.db) == before


# --- S12-R1-C5: candidate source dates of a wrong shape are unreadable ---------------------------------------------------------

WRONG_DATES = ['null', '[{}]', '[{"captured_at": true}]', '[{"captured_at": "x"}]', '"x"', '[1]', '[{"captured_at": 1}]',
               '[{"captured_at": "2025-01-01T00:00:00"}]', '[{"captured_at": "2025-01-01T00:00:00Z", "x": 1}, {"captured_at": "y"}]']
READABLE_DATES = ['[{"captured_at": "9999-12-31T23:59:59-05:00"}]', '[{"captured_at": null}]', '[]',
                  '[{"captured_at": "2025-01-01T00:00:00Z"}]']


def test_e24_candidate_source_dates_of_a_wrong_shape_are_unreadable(journey):
    fixture, _, client = journey
    shortlist_id = recommend(client, start(client, fixture.brief()))[1]['receipt']['shortlist_id']
    shortlist = client.get(f'/shortlists/{shortlist_id}')[1]['data']
    comparison_path = f"/comparisons/{shortlist['comparison_id']}"
    clean = client.get(comparison_path)[1]['data']
    first = clean['candidates'][0]
    assert first['support_state'] == 'available' and first['source_dates']
    body = sql(fixture.db, 'SELECT body::text AS v FROM comparison_candidates WHERE id=%s', (first['candidate_id'],))[0]['v']
    removed = "UPDATE comparison_candidates SET body=body - 'source_dates' WHERE id=%s"
    for value in [*WRONG_DATES, None]:
        if value is None:
            sql(fixture.db, removed, (first['candidate_id'],))
        else:
            _tamper(fixture.db, 'comparison_candidates', 'body', '{source_dates}', 'leaf', value, first['candidate_id'])
        status, page = client.get(comparison_path)
        assert status == 200, value
        item = page['data']['candidates'][0]
        assert item['judgments'] == item['source_dates'] == UNREADABLE_BODY, value
        assert page['data']['candidates'][1:] == clean['candidates'][1:], value
        assert page['data']['result_statement']['freshness']['fresh_candidates'] is None, value
        status, read = client.get(f'/shortlists/{shortlist_id}')
        assert status == 200, value
        selected = next(i for i in read['data']['selected'] if i['candidate_id'] == first['candidate_id'])
        assert selected['rationale'] == selected['gaps'] == UNREADABLE_BODY, value
        assert read['data']['result_statement']['freshness']['fresh_candidates'] is None, value
        _restore(fixture.db, 'comparison_candidates', 'body', body, first['candidate_id'])
    for value in READABLE_DATES:
        _tamper(fixture.db, 'comparison_candidates', 'body', '{source_dates}', 'leaf', value, first['candidate_id'])
        item = client.get(comparison_path)[1]['data']['candidates'][0]
        assert item['source_dates'] == json.loads(value), value
        assert client.get(f'/shortlists/{shortlist_id}')[0] == 200, value
        _restore(fixture.db, 'comparison_candidates', 'body', body, first['candidate_id'])
    assert client.get(comparison_path)[1]['data'] == clean
