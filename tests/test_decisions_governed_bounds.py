"""S12 governed read bounds: E08 (scan coverage), E13 (worst shortlist) and E69 (worst comparison pages) through the real route."""

from __future__ import annotations

import json
import uuid
from datetime import timedelta

from decisions_support import (BRAND_B1, C_TOPIC, EMOJI, MIB, PRODUCT_P1, all_candidates, all_selected, api, build_f12, compare, confirmable,
                               criterion, curate, make_app, publish_post, recommend, snapshot, sql, start)
from support.clock import BASE

REASON = '가' * 600


def raw_get(client, path: str) -> tuple[int, bytes]:
    response = client.app.api.handle('GET', '/api/v1' + path)
    return response.status, response.body


def test_e08_a1_older_than_the_150_newest_publications_is_a_candidate(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, large=147)
    client = api(make_app(fixture))
    comparison_id = compare(client, start(client, fixture.brief()))
    data = client.get(f'/comparisons/{comparison_id}?limit=1')[1]['data']
    retrieval = data['coverage']['retrieval']
    assert retrieval['publications_scanned'] >= 151 and retrieval['scan_bound'] == 5000
    assert retrieval['publication_limit_reached'] is False
    # Near-miss: the fixture has exactly 151 publications.
    assert sql(fixture.db, 'SELECT count(*) AS n FROM knowledge_publications')[0]['n'] == 151
    positions, cursor = {}, None
    while True:
        page = client.get(f'/comparisons/{comparison_id}?limit=23' + (f'&cursor={cursor}' if cursor is not None else ''))[1]['data']
        positions.update({c['account_key']['native_id']: c['position'] for c in page['candidates']})
        cursor = page['next_cursor']
        if cursor is None:
            break
    assert 'a1-creator' in positions and len(positions) == data['coverage']['candidate_count']


def test_e13_worst_shortlist_of_100_long_reasons_fits_one_mebibyte(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    for index in range(100):
        publish_post(stack, f'worst-{index}', f'worst-creator-{index:03d}', 'Orbelle Lumen Serum glowroutine', captured_days=1,
                     published_days=1)
    client = api(make_app(fixture))
    # The window starts after the A1-A4 publications, so the 100 new accounts are the only candidates.
    brief = fixture.brief(publication_from=(BASE - timedelta(days=2)).isoformat(), criteria=[criterion('c-brand', 'Brand mention', 'brand_mention', BRAND_B1, required=True),
                                    criterion('c-product', 'Product mention', 'product_mention', PRODUCT_P1), C_TOPIC])
    campaign = start(client, brief)
    status, result = recommend(client, campaign)
    assert status == 200, result
    generated = all_selected(client, result['receipt']['shortlist_id'])
    chosen = [item for item in generated if len(item['support_ids']) == 3]
    assert len(chosen) == 100
    receipt = curate(client, result['receipt']['shortlist_id'], [confirmable(item, REASON) for item in chosen], shortlist_version=1)
    selected = []
    for cursor in (None, '22', '45', '68', '91'):
        bodies = []
        for query in ('', '&synthetic=false', '&synthetic=true'):
            status, raw = raw_get(client, f"/shortlists/{receipt['shortlist_id']}?limit=23{query}" + (f'&cursor={cursor}' if cursor else ''))
            assert status == 200 and len(raw) <= MIB, len(raw)
            bodies.append(json.loads(raw)['data'])
        assert bodies[1] == bodies[0] == bodies[2]
        selected += bodies[0]['selected']
    assert len(selected) == 100 and bodies[0]['next_cursor'] is None
    for item in selected:
        assert item['reason'] == '가' * 500 and item['truncated_fields'] == ['reason']
        assert len(item['evidence']) == 3 and item['reason_state'] == 'available'
    near = curate(client, receipt['shortlist_id'], [confirmable(chosen[0], '가' * 500)], shortlist_version=2)
    item = client.get(f"/shortlists/{near['shortlist_id']}")[1]['data']['selected'][0]
    assert item['reason'] == '가' * 500 and 'truncated_fields' not in item


def _worst_comparison(fixture, client) -> str:
    """A comparison of 100 candidates with the AC6 worst values: 50 criteria, 3 members and 3 support IDs per judgment, long account keys."""
    campaign = start(client, fixture.brief())
    comparison_id = compare(client, campaign)
    criteria = [{'id': EMOJI * 98 + f'{index:02d}', 'label': EMOJI * 500, 'kind': 'custom', 'value': EMOJI * 500, 'required': False,
                 'operator': 'include', 'unknown_handling': 'acknowledge', 'importance': 'preference', 'basis': 'human_structured_input'}
                for index in range(50)]
    sql(fixture.db, "UPDATE campaign_briefs SET executable_profile=jsonb_set(executable_profile,'{criteria}',%s::jsonb) WHERE id=%s",
        (json.dumps(criteria), campaign['brief_id']))
    rows = sql(fixture.db, 'SELECT id::text AS id,position,body::text AS body FROM comparison_candidates WHERE comparison_id=%s',
               (comparison_id,))
    assert len(rows) == 100
    for row in rows:
        body = json.loads(row['body'])
        members = [str(uuid.uuid4()) for _ in range(3)]
        dates = body['source_dates'][0]
        body['observations'] = members
        body['source_dates'] = [{**dates, 'observation_id': member} for member in members]
        body['judgments'] = [{'criterion_id': c['id'], 'label': c['label'], 'state': 'unknown', 'required': False,
                              'unknown_handling': 'acknowledge', 'reason': EMOJI * 500, 'review_status': 'provisional',
                              'support_ids': [str(uuid.uuid4()) for _ in range(3)]} for c in criteria]
        key = {'platform': EMOJI * 100, 'namespace': EMOJI * 100, 'kind': EMOJI * 100, 'native_id': EMOJI * 97 + f"{row['position']:03d}"}
        sql(fixture.db, 'UPDATE comparison_candidates SET body=%s::jsonb,account_key=%s::jsonb WHERE id=%s',
            (json.dumps(body), json.dumps(key), row['id']))
    return comparison_id


def test_e69_worst_comparison_pages_of_23_fit_one_mebibyte(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, large=96)
    client = api(make_app(fixture))
    comparison_id = _worst_comparison(fixture, client)
    sizes, seen, cursor = [], [], None
    while True:
        status, raw = raw_get(client, f'/comparisons/{comparison_id}?limit=23' + (f'&cursor={cursor}' if cursor is not None else ''))
        assert status == 200 and len(raw) <= MIB, len(raw)
        data = json.loads(raw)['data']
        assert len(data['criteria']) == 50 and data['criteria'][0]['label'] == EMOJI * 500
        sizes.append(len(data['candidates']))
        for item in data['candidates']:
            assert item['support_state'] == 'available' and len(item['judgments']) == 50
            assert all(len(j['support_ids']) == 3 for j in item['judgments']) and len(item['observation_ids']) == 3
            assert item['account_key']['platform'] == EMOJI * 100 and 'truncated_fields' not in item
            seen.append(item['candidate_id'])
        cursor = data['next_cursor']
        if cursor is None:
            break
    assert sizes == [23, 23, 23, 23, 8] and len(seen) == 100 == len(set(seen))
    status, raw = raw_get(client, f'/comparisons/{comparison_id}')
    assert status == 200 and len(raw) <= MIB and len(json.loads(raw)['data']['candidates']) == 20


def test_e69_account_key_fields_above_100_are_cut_and_marked(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    comparison_id = compare(client, start(client, fixture.brief()))
    first = client.get(f'/comparisons/{comparison_id}?limit=1')[1]['data']['candidates'][0]
    key = {'platform': 'instagram', 'namespace': 'public', 'kind': 'account', 'native_id': EMOJI * 101}
    sql(fixture.db, 'UPDATE comparison_candidates SET account_key=%s::jsonb WHERE id=%s', (json.dumps(key), first['candidate_id']))
    item = client.get(f'/comparisons/{comparison_id}?limit=1')[1]['data']['candidates'][0]
    assert item['account_key'] == {**key, 'native_id': EMOJI * 100} and item['truncated_fields'] == ['account_key.native_id']
    inspector = client.get(f"/evidence/candidates/{first['candidate_id']}")[1]
    assert EMOJI * 101 in json.dumps(inspector, ensure_ascii=False)
    sql(fixture.db, 'UPDATE comparison_candidates SET account_key=%s::jsonb WHERE id=%s',
        (json.dumps({**key, 'native_id': EMOJI * 100}), first['candidate_id']))
    item = client.get(f'/comparisons/{comparison_id}?limit=1')[1]['data']['candidates'][0]
    assert item['account_key']['native_id'] == EMOJI * 100 and 'truncated_fields' not in item


def _three_member_accounts(stack, fixture, client) -> dict:
    """33 accounts with 3 posts each (99 members, below the S07 member_limit of 100 in total); returns the started campaign."""
    for index in range(33):
        for post in range(3):
            publish_post(stack, f'three-{index}-{post}', f'three-creator-{index:02d}', 'Orbelle Lumen Serum glowroutine', captured_days=1,
                         published_days=1)
    brief = fixture.brief(publication_from=(BASE - timedelta(days=2)).isoformat(), criteria=[
        criterion('c-brand', 'Brand mention', 'brand_mention', BRAND_B1), criterion('c-product', 'Product mention', 'product_mention', PRODUCT_P1),
        C_TOPIC])
    return start(client, brief)


def test_e13_thirty_three_accounts_with_three_members_each_fit_one_mebibyte(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    campaign = _three_member_accounts(stack, fixture, client)
    status, result = recommend(client, campaign)
    assert status == 200, result
    shortlist_id = result['receipt']['shortlist_id']
    comparison = client.get(f'/shortlists/{shortlist_id}')[1]['data']['comparison_id']
    members = {c['candidate_id']: len(c['observation_ids']) for c in all_candidates(client, comparison)}
    generated = all_selected(client, shortlist_id)
    assert len(generated) == 33 and all(members[item['candidate_id']] == 3 for item in generated)
    receipt = curate(client, shortlist_id, [confirmable(item, REASON) for item in generated], shortlist_version=1)
    selected = []
    for cursor in (None, '22'):
        status, raw = raw_get(client, f"/shortlists/{receipt['shortlist_id']}?limit=23" + (f'&cursor={cursor}' if cursor else ''))
        assert status == 200 and len(raw) <= MIB, len(raw)
        selected += json.loads(raw)['data']['selected']
    assert len(selected) == 33
    assert all(item['reason'] == '가' * 500 and item['truncated_fields'] == ['reason'] for item in selected)


def test_e69_thirty_three_accounts_with_three_members_page_within_one_mebibyte(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    comparison_id = compare(client, _three_member_accounts(stack, fixture, client))
    sizes, cursor = [], None
    while True:
        status, raw = raw_get(client, f'/comparisons/{comparison_id}?limit=23' + (f'&cursor={cursor}' if cursor is not None else ''))
        assert status == 200 and len(raw) <= MIB, len(raw)
        data = json.loads(raw)['data']
        assert data['candidates'] and all(len(item['observation_ids']) == 3 for item in data['candidates'])
        sizes.append(len(data['candidates']))
        cursor = data['next_cursor']
        if cursor is None:
            break
    assert sizes == [23, 10]
    assert data['coverage']['retrieval']['member_limit'] == 100


def test_e69_one_hundred_real_candidates_have_one_member_each(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, large=96)
    client = api(make_app(fixture))
    candidates = all_candidates(client, compare(client, start(client, fixture.brief())))
    assert len(candidates) == 100
    assert all(len(item['observation_ids']) == 1 for item in candidates)


# --- S12-R1-C8: R14 pages its selected items; the criteria come one time ----------------------------------------------------

def test_e13_r14_with_the_largest_valid_brief_stays_within_the_response_bound(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, large=12)
    client = api(make_app(fixture))
    ids = [f'c{index:02d}' for index in range(50)]
    criteria = [criterion(identifier, EMOJI * 500, 'brand_mention', BRAND_B1 if index == 0 else f'brand-{index:02d}')
                for index, identifier in enumerate(ids)]
    status, result = recommend(client, start(client, fixture.brief(criteria=criteria)))
    assert status == 200 and result['receipt']['status'] == 'generated', result
    status, raw = raw_get(client, f"/shortlists/{result['receipt']['shortlist_id']}")
    assert status == 200 and len(raw) <= MIB, len(raw)
    data = json.loads(raw)['data']
    assert [c['criterion_id'] for c in data['criteria']] == ids and 'criteria' not in data['executable_profile']
    assert all(c['label'] == EMOJI * 500 for c in data['criteria'])
    assert data['selected'] and data['selected_count'] == len(data['selected']) <= 20 and data['next_cursor'] is None
    for item in data['selected']:
        assert [j['criterion_id'] for j in item['rationale']] == ids
        assert all(set(j) == {'criterion_id', 'state', 'review_status', 'acknowledged'} for j in item['rationale'])
        assert not any(code.startswith('criterion:') for code in item['gaps'])


def _worst_shortlist(stack, fixture, client) -> str:
    """A confirmed revision of 100 selected items at every AC8 bound: 50 criteria of 100-code-point IDs and
    500-code-point labels and values, 50 unknown judgments with 3 support IDs, every gap acknowledged, long
    reasons and account keys."""
    for index in range(100):
        publish_post(stack, f'worst-{index}', f'worst-creator-{index:03d}', 'Orbelle Lumen Serum glowroutine', captured_days=1,
                     published_days=1)
    brief = fixture.brief(publication_from=(BASE - timedelta(days=2)).isoformat(), criteria=[
        criterion('c-brand', 'Brand mention', 'brand_mention', BRAND_B1, required=True),
        criterion('c-product', 'Product mention', 'product_mention', PRODUCT_P1), C_TOPIC])
    campaign = start(client, brief)
    status, result = recommend(client, campaign)
    assert status == 200, result
    chosen = [item for item in all_selected(client, result['receipt']['shortlist_id']) if len(item['support_ids']) == 3]
    assert len(chosen) == 100
    receipt = curate(client, result['receipt']['shortlist_id'], [confirmable(item, REASON) for item in chosen], shortlist_version=1)
    criteria = [{'id': EMOJI * 98 + f'{index:02d}', 'label': EMOJI * 500, 'kind': 'custom', 'value': EMOJI * 500, 'required': False,
                 'operator': 'include', 'unknown_handling': 'acknowledge', 'importance': 'preference', 'basis': 'human_structured_input'}
                for index in range(50)]
    sql(fixture.db, "UPDATE campaign_briefs SET executable_profile=jsonb_set(executable_profile,'{criteria}',%s::jsonb) WHERE id=%s",
        (json.dumps(criteria), campaign['brief_id']))
    rows = sql(fixture.db, 'SELECT c.id::text AS id,c.position,c.body::text AS body FROM comparison_candidates c '
               'JOIN shortlist_revisions r ON r.comparison_id=c.comparison_id WHERE r.id=%s', (receipt['shortlist_id'],))
    assert len(rows) == 100
    for row in rows:
        body = json.loads(row['body'])
        body['judgments'] = [{'criterion_id': c['id'], 'label': c['label'], 'state': 'unknown', 'required': False,
                              'unknown_handling': 'acknowledge', 'reason': EMOJI * 500, 'review_status': 'provisional',
                              'support_ids': [str(uuid.uuid4()) for _ in range(3)]} for c in criteria]
        body['unknowns'] = [u for u in body['unknowns'] if not u.startswith('criterion:')] + [f"criterion:{c['id']}" for c in criteria]
        key = {'platform': EMOJI * 100, 'namespace': EMOJI * 100, 'kind': EMOJI * 100, 'native_id': EMOJI * 97 + f"{row['position']:03d}"}
        sql(fixture.db, 'UPDATE comparison_candidates SET body=%s::jsonb,account_key=%s::jsonb WHERE id=%s',
            (json.dumps(body), json.dumps(key), row['id']))
        sql(fixture.db, 'UPDATE shortlist_selections SET acknowledged_unknowns=%s::jsonb,reason=%s WHERE revision_id=%s AND candidate_id=%s',
            (json.dumps(body['unknowns']), EMOJI * 600, receipt['shortlist_id'], row['id']))
    return receipt['shortlist_id']


def test_e13_r14_worst_pages_of_23_selected_items_fit_one_mebibyte(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    shortlist_id = _worst_shortlist(stack, fixture, client)
    sizes, positions, cursor = [], [], None
    while True:
        status, raw = raw_get(client, f'/shortlists/{shortlist_id}?limit=23' + (f'&cursor={cursor}' if cursor is not None else ''))
        assert status == 200 and len(raw) <= MIB, len(raw)
        data = json.loads(raw)['data']
        assert len(data['criteria']) == 50 and 'criteria' not in data['executable_profile'] and data['selected_count'] == 100
        sizes.append(len(data['selected']))
        for item in data['selected']:
            assert item['reason_state'] == 'available' and item['reason'] == EMOJI * 500 and 'reason' in item['truncated_fields']
            assert len(item['rationale']) == 50 and all(j['state'] == 'unknown' and j['acknowledged'] for j in item['rationale'])
            assert len(item['support_ids']) == 3 and len(item['evidence']) == 3
            assert not any(code.startswith('criterion:') for code in item['gaps'] + item['acknowledged_unknowns'])
            positions.append(item['position'])
        cursor = data['next_cursor']
        if cursor is None:
            break
    assert sizes == [23, 23, 23, 23, 8] and positions == list(range(100))
    status, raw = raw_get(client, f'/shortlists/{shortlist_id}')
    assert status == 200 and len(raw) <= MIB
    data = json.loads(raw)['data']
    assert len(data['selected']) == 20 and data['next_cursor'] == '19'


def test_e13_r14_page_bounds_are_400_and_write_nothing(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture))
    status, result = recommend(client, start(client, fixture.brief()))
    shortlist_id = result['receipt']['shortlist_id']
    before = snapshot(fixture.db)
    for query in ('limit=0', 'limit=24', 'limit=01', 'limit=x', 'cursor=100', 'cursor=-1', 'cursor=01', 'limit=1&limit=1', 'page=1'):
        status, page = client.get(f'/shortlists/{shortlist_id}?{query}')
        assert (status, page['error']['code']) == (400, 'invalid_request'), query
    assert snapshot(fixture.db) == before
    items = all_selected(client, shortlist_id, limit=1)
    assert len(items) == client.get(f'/shortlists/{shortlist_id}?limit=23')[1]['data']['selected_count'] >= 2
    assert [item['position'] for item in items] == sorted(item['position'] for item in items)
    assert client.get(f'/shortlists/{shortlist_id}?limit=23&cursor=99')[1]['data']['selected'] == []
