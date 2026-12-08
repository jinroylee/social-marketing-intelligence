"""S12-parity product gaps: the reads and fields that the retired legacy pages showed (rows E91-E96).

S12-P1 brief options (R18), S12-P2 and S12-P3 campaign comparisons and ranking assessments
(R19), the R9 interpretation route, the R12 model configuration and the R14 discovery task.
Every case goes through the public ``/api/v1`` routes of a real server on fixture F12.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest

from decisions_support import (BRAND_B1, BRAND_B2, C_TOPIC, CATALOG_K, F12_CATALOG_ID, PRODUCT_P1, PRODUCT_P2, TOPIC_T1, api, build_f12,
                               compare, completed_offer, interpretation_options, make_app, migrate, model_options, recommend,
                               register_catalog, run_discovery, snapshot, sql, start)
from smi_campaigns.interpretation import METHOD_VERSION, SCHEMA_VERSION
from smi_review import ReviewApp


@pytest.fixture
def f12(stack, tmp_path):
    return build_f12(stack, tmp_path)


# --- R18 brief options (S12-P1) ---------------------------------------------------------------------------------------

def test_e91_brief_options_give_the_first_catalog_when_no_default_is_configured(f12):
    client = api(make_app(f12))
    register_catalog(f12.db, {**CATALOG_K, 'catalog_id': 'k-second'})
    before = snapshot(f12.db)
    status, read = client.get('/brief-options')
    assert status == 200 and read['content_state'] == 'source_free' and read['frontier'] is None, read
    assert read['data'] == {'default_catalog_id': F12_CATALOG_ID, 'catalogs': [{'catalog_id': F12_CATALOG_ID}, {'catalog_id': 'k-second'}],
                            'catalog_count': 2, 'catalogs_truncated': False, **K_CHOICES}
    assert snapshot(f12.db) == before, 'the read adds no row'


def test_e91_brief_options_give_the_configured_default_catalog(f12):
    register_catalog(f12.db, {**CATALOG_K, 'catalog_id': 'k-second'})
    status, read = api(make_app(f12, default_catalog_id='k-second')).get('/brief-options')
    assert status == 200 and read['data']['default_catalog_id'] == 'k-second'
    assert [item['catalog_id'] for item in read['data']['catalogs']] == [F12_CATALOG_ID, 'k-second']
    assert read['data']['catalog_id'] == 'k-second', 'the choices are of the default catalog when none is chosen'


def test_e91_brief_options_without_a_catalog_give_null_and_an_empty_list(stack):
    migrate(stack[0])
    app = ReviewApp(stack[0], display_max_age_seconds=30, revalidation_interval_seconds=15)
    status, read = api(app).get('/brief-options')
    assert status == 200 and read['data'] == {'default_catalog_id': None, 'catalogs': [], 'catalog_count': 0, 'catalogs_truncated': False,
                                              'catalog_id': None, 'brands': [], 'brand_count': 0, 'brands_truncated': False,
                                              'products': [], 'product_count': 0, 'products_truncated': False,
                                              'topics': [], 'topic_count': 0, 'topics_truncated': False, **MARKERS}


def test_e91_brief_options_list_at_most_50_catalogs_with_the_count(f12):
    for index in range(50):
        register_catalog(f12.db, {**CATALOG_K, 'catalog_id': f'k-extra-{index:02d}'})
    data = api(make_app(f12)).get('/brief-options')[1]['data']
    assert len(data['catalogs']) == 50 and data['catalog_count'] == 51 and data['catalogs_truncated'] is True
    assert data['catalogs'][0] == {'catalog_id': F12_CATALOG_ID}


@pytest.mark.parametrize('query', ['?limit=1', '?catalog_id=', '?catalog_id=k-f12&catalog_id=k-f12', '?catalog_id=' + 'k' * 101,
                                   '?catalog_id=k-f12&limit=1'])
def test_e91_brief_options_refuse_a_query_other_than_one_catalog_id(f12, query):
    status, result = api(make_app(f12)).get('/brief-options' + query)
    assert (status, result['error']['code'], result['error']['reason']) == (400, 'invalid_request', None)


# --- R18 catalog choices of the new-brief form (S12-P4) -----------------------------------------------------------------

MARKERS = {'markers': [{'marker': 'kana'}, {'marker': 'pr_marker'}, {'marker': 'qoo10_reference'}], 'marker_count': 3, 'markers_truncated': False}
K_CHOICES = {'catalog_id': F12_CATALOG_ID, 'brands': [{'brand_id': BRAND_B1, 'name': 'Orbelle'}, {'brand_id': BRAND_B2, 'name': 'Quintara'}],
             'brand_count': 2, 'brands_truncated': False,
             'products': [{'product_id': PRODUCT_P1, 'name': 'Lumen Serum', 'brand_id': BRAND_B1, 'specificity': 'family'},
                          {'product_id': PRODUCT_P2, 'name': 'Velvet Balm', 'brand_id': BRAND_B1, 'specificity': 'family'}],
             'product_count': 2, 'products_truncated': False,
             'topics': [{'topic_id': TOPIC_T1, 'name': 'Glow routine'}], 'topic_count': 1, 'topics_truncated': False, **MARKERS}
BEAUTY = Path(__file__).resolve().parents[1] / 'examples' / 'catalogs' / 'beauty-v1.json'


def test_s12_parity_brief_options_list_catalog_brands_and_products(f12):
    """S12-P4: R18 of a chosen catalog lists its brands, products, topics and the markers by name, in catalog order."""
    register_catalog(f12.db, json.loads(BEAUTY.read_text(encoding='utf-8')))
    before = snapshot(f12.db)
    status, read = api(make_app(f12)).get('/brief-options?catalog_id=beauty-caption-lexicon-v1')
    assert status == 200 and read['content_state'] == 'source_free' and read['frontier'] is None, read
    data = read['data']
    assert data['default_catalog_id'] == F12_CATALOG_ID and data['catalog_id'] == 'beauty-caption-lexicon-v1'
    assert data['brands'] == [{'brand_id': 'aprilskin', 'name': 'APRILSKIN'}, {'brand_id': 'tirtir', 'name': 'TIRTIR'},
                              {'brand_id': 'hera', 'name': 'HERA'}, {'brand_id': 'clio', 'name': 'CLIO'},
                              {'brand_id': 'wakemake', 'name': 'WAKEMAKE'}, {'brand_id': 'fwee', 'name': 'fwee'}]
    assert data['products'] == [
        {'product_id': 'aprilskin-hero-cushion', 'name': 'Hero Cushion', 'brand_id': 'aprilskin', 'specificity': 'family'},
        {'product_id': 'aprilskin-magic-snow-cushion', 'name': 'Magic Snow Cushion', 'brand_id': 'aprilskin', 'specificity': 'family'},
        {'product_id': 'tirtir-mask-fit-red-cushion', 'name': 'Mask Fit Red Cushion', 'brand_id': 'tirtir', 'specificity': 'family'},
        {'product_id': 'hera-black-cushion', 'name': 'Black Cushion', 'brand_id': 'hera', 'specificity': 'family'},
        {'product_id': 'clio-mesh-glow-essential', 'name': 'キルカバーメッシュグロウエッセンシャルクッション', 'brand_id': 'clio', 'specificity': 'family'},
        {'product_id': 'clio-founwear', 'name': 'キルカバーファンウェアクッション', 'brand_id': 'clio', 'specificity': 'family'},
        {'product_id': 'clio-all-day-cover', 'name': 'オールデイカバークッション', 'brand_id': 'clio', 'specificity': 'family'}]
    assert data['topics'] == [{'topic_id': 'cushion-foundation', 'name': 'Cushion foundation mention'},
                              {'topic_id': 'durability', 'name': 'Durability-related wording'},
                              {'topic_id': 'coverage', 'name': 'Coverage-related wording'}]
    assert {key: data[key] for key in MARKERS} == MARKERS
    assert [(data['brand_count'], data['brands_truncated']), (data['product_count'], data['products_truncated']),
            (data['topic_count'], data['topics_truncated'])] == [(6, False), (7, False), (3, False)]
    assert 'aliases' not in json.dumps(data) and 'エイプリルスキン' not in json.dumps(data, ensure_ascii=False), 'aliases are not sent'
    assert snapshot(f12.db) == before, 'the read adds no row'


def test_s12_parity_brief_options_cap_each_catalog_list_at_50_with_the_count(f12):
    brands = [{'id': f'brand-{index:02d}', 'name': f'Brand {index:02d}', 'aliases': [f'Brand {index:02d}']} for index in range(51)]
    products = [{'id': f'product-{index:02d}', 'brand_id': 'brand-00', 'name': f'Product {index:02d}', 'specificity': 'variant',
                 'aliases': [f'Product {index:02d}']} for index in range(51)]
    topics = [{'id': f'topic-{index:02d}', 'name': f'Topic {index:02d}', 'aliases': [f'topic{index:02d}']} for index in range(51)]
    register_catalog(f12.db, {'catalog_id': 'k-wide', 'version': 'v1', 'brands': brands, 'products': products, 'topics': topics})
    status, read = api(make_app(f12, default_catalog_id='k-wide')).get('/brief-options')
    data = read['data']
    assert status == 200 and data['catalog_id'] == 'k-wide'
    assert [item['brand_id'] for item in data['brands']] == [f'brand-{index:02d}' for index in range(50)]
    assert [item['product_id'] for item in data['products']] == [f'product-{index:02d}' for index in range(50)]
    assert [item['topic_id'] for item in data['topics']] == [f'topic-{index:02d}' for index in range(50)]
    assert data['products'][49] == {'product_id': 'product-49', 'name': 'Product 49', 'brand_id': 'brand-00', 'specificity': 'variant'}
    assert [(data['brand_count'], data['brands_truncated']), (data['product_count'], data['products_truncated']),
            (data['topic_count'], data['topics_truncated'])] == [(51, True), (51, True), (51, True)]
    # 50 items: no truncation (the cap is not lower than 50).
    register_catalog(f12.db, {'catalog_id': 'k-fifty', 'version': 'v1', 'brands': brands[:50], 'products': products[:50], 'topics': topics[:50]})
    data = api(make_app(f12)).get('/brief-options?catalog_id=k-fifty')[1]['data']
    assert [(len(data[key]), data[f'{key[:-1]}_count'], data[f'{key}_truncated']) for key in ('brands', 'products', 'topics')] == [(50, 50, False)] * 3


def test_s12_parity_brief_options_with_an_unregistered_default_give_no_choices(f12):
    status, read = api(make_app(f12, default_catalog_id='k-not-registered')).get('/brief-options')
    data = read['data']
    assert status == 200 and data['default_catalog_id'] == 'k-not-registered' and data['catalogs'] == [{'catalog_id': F12_CATALOG_ID}]
    assert (data['catalog_id'], data['brands'], data['products'], data['topics']) == (None, [], [], [])
    assert (data['brand_count'], data['product_count'], data['topic_count'], data['marker_count']) == (0, 0, 0, 3)


def test_s12_parity_brief_options_of_a_stored_catalog_that_fails_validation_are_unavailable(f12):
    sql(f12.db, "UPDATE knowledge_catalogs SET document = document - 'brands' WHERE catalog_id = %s", (F12_CATALOG_ID,))
    status, result = api(make_app(f12)).get('/brief-options')
    assert (status, result['error']['code'], result['error']['reason']) == (503, 'unavailable', None)
    assert 'Orbelle' not in json.dumps(result)


def test_s12_parity_brief_options_of_an_unknown_catalog_are_not_found(f12):
    before = snapshot(f12.db)
    status, result = api(make_app(f12)).get('/brief-options?catalog_id=k-missing')
    assert (status, result['error']['code'], result['error']['reason']) == (404, 'not_found', None)
    assert snapshot(f12.db) == before


# --- R19 campaign comparisons and ranking assessments (S12-P2, S12-P3) ---------------------------------------------------

def ranked_journey(f12):
    """W1 with one ranked recommendation, then one current-knowledge comparison (R4)."""
    app = make_app(f12, **model_options(f12.db))
    client = api(app)
    campaign = start(client, f12.brief())
    status, ranked = recommend(client, campaign, method='ranked')
    assert status == 200 and ranked['receipt']['status'] == 'succeeded', ranked
    comparison_id = compare(client, campaign)
    return app, client, campaign, ranked['receipt'], comparison_id


def test_e92_campaign_comparisons_list_newest_first_with_the_ranking_assessment(f12):
    app, client, campaign, ranked, comparison_id = ranked_journey(f12)
    path = f"/campaigns/{campaign['campaign_id']}/comparisons"
    before = snapshot(f12.db)
    status, read = client.get(path)
    assert status == 200 and read['content_state'] == 'source_free', read
    data = read['data']
    assessment = sql(f12.db, 'SELECT id,comparison_id,operation_id FROM campaign_ranking_assessments')[0]
    assert [c['comparison_id'] for c in data['comparisons']] == [comparison_id, str(assessment['comparison_id'])]
    assert [c['source_mode'] for c in data['comparisons']] == ['current_knowledge', 'current_knowledge']
    assert {(c['brief_id'], c['prepared_by'], c['actor_kind']) for c in data['comparisons']} == {
        (campaign['brief_id'], app.worker.actor_id, 'automation')}
    assert data['next_cursor'] is None
    shortlist = client.get(f"/shortlists/{ranked['shortlist_id']}")[1]['data']['ranking_assessment']
    [item] = data['ranking_assessments']
    assert item['assessment_id'] == str(assessment['id']) == shortlist['assessment_id']
    assert (item['comparison_id'], item['shortlist_id'], item['status'], item['reason']) == (
        str(assessment['comparison_id']), ranked['shortlist_id'], 'succeeded', None)
    assert item['operation_id'] == str(assessment['operation_id']) and item['operation_id'] is not None
    assert {key: item['configuration'][key] for key in ('method_version', 'model', 'model_version', 'execution_mode')} == {
        key: shortlist[key] for key in ('method_version', 'model', 'model_version', 'execution_mode')}
    assert item['configuration']['ranking_profile'] == shortlist['ranking_profile']
    assert (data['ranking_assessment_count'], data['ranking_assessments_truncated']) == (1, False)
    assert snapshot(f12.db) == before, 'the read adds no row and makes no assessment'


def test_e92_campaign_comparisons_page_by_cursor_with_history_limits(f12):
    _, client, campaign, _, comparison_id = ranked_journey(f12)
    path = f"/campaigns/{campaign['campaign_id']}/comparisons"
    first = client.get(path + '?limit=1')[1]['data']
    assert [c['comparison_id'] for c in first['comparisons']] == [comparison_id] and first['next_cursor'] == comparison_id
    second = client.get(f"{path}?limit=1&cursor={first['next_cursor']}")[1]['data']
    assert len(second['comparisons']) == 1 and second['comparisons'][0]['comparison_id'] != comparison_id
    assert second['next_cursor'] is None
    for query in ('limit=0', 'limit=51', 'limit=x', 'cursor=abc', f'cursor={uuid.uuid4()}', 'other=1'):
        status, result = client.get(f'{path}?{query}')
        assert (status, result['error']['code']) == (400, 'invalid_request'), query
    assert client.get(f'{path}?cursor={uuid.uuid4()}')[1]['error']['reason'] == 'invalid_comparison_cursor'
    assert client.get(path + '?limit=50')[0] == 200
    status, result = client.get(f'/campaigns/{uuid.uuid4()}/comparisons')
    assert (status, result['error']['code'], result['error']['reason']) == (404, 'not_found', 'campaign_not_found')


def test_e92_campaign_comparisons_list_the_20_newest_ranking_assessments_with_the_count(f12):
    _, client, campaign, _, _ = ranked_journey(f12)
    [source] = sql(f12.db, 'SELECT id,comparison_id FROM campaign_ranking_assessments')
    for index in range(21):
        copy = str(uuid.uuid4())
        sql(f12.db, "INSERT INTO comparison_drafts SELECT * FROM jsonb_populate_record(NULL::comparison_drafts, "
                    "(SELECT to_jsonb(d) || jsonb_build_object('id', %s::text, 'request_id', %s::text) FROM comparison_drafts d WHERE id=%s))",
            (copy, f'copy-{index}', source['comparison_id']))
        sql(f12.db, "INSERT INTO campaign_ranking_assessments SELECT * FROM jsonb_populate_record(NULL::campaign_ranking_assessments, "
                    "(SELECT to_jsonb(a) || jsonb_build_object('id', gen_random_uuid(), 'comparison_id', %s::text, 'shortlist_id', NULL, "
                    "'request_id', %s::text, 'status', 'blocked', 'reason', %s::text, 'recorded_at', a.recorded_at + make_interval(secs => %s)) "
                    'FROM campaign_ranking_assessments a WHERE id=%s))', (copy, f'copy-{index}', f'copy-reason-{index}', index + 1, source['id']))
    data = client.get(f"/campaigns/{campaign['campaign_id']}/comparisons")[1]['data']
    assert [a['reason'] for a in data['ranking_assessments']] == [f'copy-reason-{index}' for index in range(20, 0, -1)]
    assert {(a['status'], a['shortlist_id']) for a in data['ranking_assessments']} == {('blocked', None)}
    assert (data['ranking_assessment_count'], data['ranking_assessments_truncated']) == (22, True)
    assert len(data['comparisons']) == 20 and data['next_cursor'] is not None


def test_e92_campaign_comparisons_show_an_unreadable_ranking_configuration(f12):
    _, client, campaign, _, _ = ranked_journey(f12)
    sql(f12.db, "UPDATE campaign_ranking_assessments SET configuration='[1]'::jsonb")
    [item] = client.get(f"/campaigns/{campaign['campaign_id']}/comparisons")[1]['data']['ranking_assessments']
    assert item['configuration'] == {'state': 'unreadable', 'code': 'ranking_assessment_unreadable'}


def test_e99_campaign_comparisons_keep_the_ranking_assessment_list_under_the_reply_budget(f12):
    """S12-gate8: 20 assessments with a stored ranking profile of about 200 kB each stay a list of 20 items (AC5, S12-P3)."""
    client = api(make_app(f12))
    campaign = start(client, f12.brief())
    comparison_id = compare(client, campaign)
    receipts = []
    for _ in range(20):
        status, result = recommend(client, campaign, method='ranked')
        assert status == 200 and (result['receipt']['status'], result['receipt']['reason']) == ('blocked', 'model_route_unavailable'), result
        receipts.append(result['receipt']['assessment_id'])
    sql(f12.db, "UPDATE campaign_ranking_assessments SET configuration=jsonb_set(configuration, '{ranking_profile}', "
                "(SELECT jsonb_object_agg('k' || g, repeat('x', 2000)) FROM generate_series(1, 100) AS g)) WHERE campaign_id=%s",
        (campaign['campaign_id'],))
    response = client.app.api.handle('GET', f"/api/v1/campaigns/{campaign['campaign_id']}/comparisons")
    assert response.status == 200 and len(response.body) <= 1_048_576, (response.status, len(response.body))
    data = json.loads(response.body)['data']
    items = data['ranking_assessments']
    assert isinstance(items, list) and len(items) == 20, items if not isinstance(items, list) else len(items)
    assert [item['assessment_id'] for item in items] == receipts[::-1] and len(set(receipts)) == 20
    assert {item['status'] for item in items} == {'blocked'}
    marker = {'state': 'unreadable', 'code': 'comparison_unreadable'}
    cut_items = [item for item in items if item['configuration'] == marker]
    kept = [item for item in items if item['configuration'] != marker]
    assert cut_items and kept, (len(cut_items), len(kept))
    assert all(len(item['configuration']['ranking_profile']) == 100 for item in kept)
    assert (data['ranking_assessment_count'], data['ranking_assessments_truncated']) == (20, False)
    # Each ranked R5 prepares its own comparison: the 20 newest comparisons are those of the assessments; the first R4 is on the next page.
    assert [c['comparison_id'] for c in data['comparisons']] == [item['comparison_id'] for item in items]
    assert data['next_cursor'] == items[-1]['comparison_id'] and comparison_id not in {item['comparison_id'] for item in items}


def test_e92_campaign_comparisons_of_a_new_campaign_are_empty(f12):
    client = api(make_app(f12))
    campaign = start(client, f12.brief())
    status, read = client.get(f"/campaigns/{campaign['campaign_id']}/comparisons")
    assert status == 200 and read['data'] == {'comparisons': [], 'next_cursor': None, 'ranking_assessments': [],
                                              'ranking_assessment_count': 0, 'ranking_assessments_truncated': False}


# --- R9 interpretation route ------------------------------------------------------------------------------------------

def test_e93_brief_read_states_the_interpretation_route(f12):
    client = api(make_app(f12))
    campaign = start(client, f12.brief(original_input='Original marketer input'))
    data = client.get(f"/briefs/{campaign['brief_id']}")[1]['data']
    assert data['interpretation_route'] == {'status': 'unavailable', 'execution_mode': None, 'reason': 'model_route_unavailable'}
    configured = api(make_app(f12, **interpretation_options(f12.db, [C_TOPIC])))
    data = configured.get(f"/briefs/{campaign['brief_id']}")[1]['data']
    assert data['interpretation_route'] == {'status': 'configured', 'execution_mode': 'simulated', 'reason': None}


# --- R12 model configuration ------------------------------------------------------------------------------------------

def test_e94_interpretation_read_shows_model_configuration_cost_operation_and_usage(f12):
    client = api(make_app(f12, **interpretation_options(f12.db, [C_TOPIC])))
    campaign = start(client, f12.brief(original_input='Original marketer input'))
    status, result = client.command(f"/campaigns/{campaign['campaign_id']}/interpretations", target=campaign['brief_id'],
                                    expected_head=1, payload={})
    assert status == 200 and result['receipt']['status'] == 'succeeded', result
    interpretation_id = result['receipt']['interpretation_id']
    data = client.get(f'/interpretations/{interpretation_id}')[1]['data']
    assert data['configuration'] == {'model': 'synthetic-responses-model-v1', 'model_version': 'synthetic-model-revision-v1',
                                     'method_version': METHOD_VERSION, 'schema_version': SCHEMA_VERSION, 'execution': 'simulated_only'}
    [row] = sql(f12.db, 'SELECT operation_id FROM campaign_criteria_interpretations WHERE id=%s', (interpretation_id,))
    assert data['operation_id'] == str(row['operation_id'])
    assert isinstance(data['usage']['input_tokens'], int) and isinstance(data['usage']['output_tokens'], int)
    sql(f12.db, "UPDATE campaign_criteria_interpretations SET configuration='[1]'::jsonb, usage='\"x\"'::jsonb WHERE id=%s",
        (interpretation_id,))
    data = client.get(f'/interpretations/{interpretation_id}')[1]['data']
    unreadable = {'state': 'unreadable', 'code': 'campaign_brief_unreadable'}
    assert (data['configuration'], data['usage']) == (unreadable, unreadable)


def test_e94_interpretation_without_a_route_has_no_configuration(f12):
    client = api(make_app(f12))
    campaign = start(client, f12.brief(original_input='Original marketer input'))
    status, result = client.command(f"/campaigns/{campaign['campaign_id']}/interpretations", target=campaign['brief_id'],
                                    expected_head=1, payload={})
    assert status == 200 and result['receipt']['status'] == 'blocked', result
    data = client.get(f"/interpretations/{result['receipt']['interpretation_id']}")[1]['data']
    assert (data['reason'], data['configuration'], data['operation_id'], data['usage']) == ('model_route_unavailable', None, None, None)


# --- R14 discovery task -----------------------------------------------------------------------------------------------

def test_e95_shortlist_disposition_shows_the_discovery_task_state(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = api(app)
    campaign = start(client, fixture.brief())
    status, saved = recommend(client, campaign)
    assert status == 200 and saved['receipt']['disposition']['status'] == 'submitted', saved
    shortlist_id, task_id = saved['receipt']['shortlist_id'], saved['receipt']['disposition']['task_id']
    disposition = client.get(f'/shortlists/{shortlist_id}')[1]['data']['disposition']
    assert disposition == {'status': 'submitted', 'reason': None, 'task_id': task_id,
                           'task': {'execution_state': 'queued', 'outcome': None, 'reason': None}}
    run_discovery(fixture, task_id)
    task = client.get(f'/shortlists/{shortlist_id}')[1]['data']['disposition']['task']
    assert task['execution_state'] == 'completed' and task['outcome'] == app.tasks.read(task_id, app.actor)['outcome'] is not None


def test_e95_shortlist_disposition_without_a_task_has_task_null(f12):
    client = api(make_app(f12))
    campaign = start(client, f12.brief())
    status, saved = recommend(client, campaign)
    assert status == 200, saved
    disposition = client.get(f"/shortlists/{saved['receipt']['shortlist_id']}")[1]['data']['disposition']
    assert disposition['status'] != 'submitted' and disposition['task'] is None


def test_e95_completed_offer_journey_keeps_the_task_outcome(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = api(app)
    journey = completed_offer(app, fixture, client)
    task = client.get(f"/shortlists/{journey['shortlist_id']}")[1]['data']['disposition']['task']
    assert task['execution_state'] == 'completed' and task['outcome'] in {'usable_update', 'partial_update', 'no_usable_update', 'failure'}
