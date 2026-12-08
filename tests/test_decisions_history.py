"""S12 source-free reads R9, R10, R11, R12 and R17 (AC8, AC16 R9-R11 parts, E24 R9 part)."""

from __future__ import annotations

import json
import uuid

import pytest
from psycopg import sql as psql

from decisions_support import (HUMAN, api, build_f12, counts, many_interpretations, make_app, recommend, restart, snapshot, sql,
                               start)
from smi_campaigns import Brief

UNREADABLE_BRIEF = {'state': 'unreadable', 'code': 'campaign_brief_unreadable'}


def revise(client, campaign: dict, version: int, **changes) -> dict:
    status, result = client.command(f"/campaigns/{campaign['campaign_id']}/briefs", expected_head=version,
                                    payload={'brief': {**client.fixture_brief, **changes}})
    assert status == 200, result
    return result['receipt']


@pytest.fixture
def journey(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    client = api(app)
    client.fixture_brief = fixture.brief()
    return fixture, app, client


def three_versions(client) -> dict:
    campaign = start(client, client.fixture_brief)
    revise(client, campaign, 1, objective='Orbelle skincare v2')
    revise(client, campaign, 2, objective='Orbelle skincare v3')
    return campaign


# --- R10 brief history -----------------------------------------------------------------------------------------------

def test_e07_brief_history_pages_newest_first_by_version(journey):
    _, _, client = journey
    campaign = three_versions(client)
    path = f"/campaigns/{campaign['campaign_id']}/briefs"
    status, page = client.get(path)
    assert status == 200 and page['content_state'] == 'source_free' and page['frontier'] is None
    assert [b['version'] for b in page['data']['briefs']] == [3, 2, 1] and page['data']['next_cursor'] is None
    assert [b['objective'] for b in page['data']['briefs']] == ['Orbelle skincare v3', 'Orbelle skincare v2', 'Orbelle skincare']
    assert [b['status'] for b in page['data']['briefs']] == ['current', 'superseded', 'superseded']
    assert {(b['recorded_by'], b['actor_kind'], b['target_market']) for b in page['data']['briefs']} == {('local-marketer', 'human', 'KR')}
    first = client.get(path + '?limit=2')[1]['data']
    assert [b['version'] for b in first['briefs']] == [3, 2] and first['next_cursor'] == '2'
    second = client.get(path + '?limit=2&cursor=2')[1]['data']
    assert [b['version'] for b in second['briefs']] == [1] and second['next_cursor'] is None
    assert [b['version'] for b in client.get(path + '?limit=50')[1]['data']['briefs']] == [3, 2, 1]


@pytest.mark.parametrize(('query', 'status'), [('limit=51', 400), ('limit=0', 400), ('limit=50', 200), ('limit=1', 200),
                                               ('limit=01', 400), ('limit=1&limit=2', 400), ('other=1', 400)])
def test_e04_history_limit_is_1_to_50(journey, query, status):
    fixture, _, client = journey
    campaign = start(client, client.fixture_brief)
    before = snapshot(fixture.db)
    for path in (f"/campaigns/{campaign['campaign_id']}/briefs", f"/campaigns/{campaign['campaign_id']}/shortlists",
                 f"/briefs/{campaign['brief_id']}/interpretations"):
        got, result = client.get(f'{path}?{query}')
        assert got == status, path
        if status == 400:
            assert (result['error']['code'], result['error']['reason']) == ('invalid_request', None)
    assert snapshot(fixture.db) == before


@pytest.mark.parametrize('cursor', ['2147483648', '9' * 4_300, '-1', 'abc', '0', '1&cursor=1'])
def test_e28_history_cursor_outside_1_to_2147483647_is_refused(journey, cursor):
    fixture, _, client = journey
    campaign = start(client, client.fixture_brief)
    before = snapshot(fixture.db)
    for path in (f"/campaigns/{campaign['campaign_id']}/briefs", f"/campaigns/{campaign['campaign_id']}/shortlists"):
        status, result = client.get(f'{path}?cursor={cursor}')
        assert (status, result['error']['code']) == (400, 'invalid_request')
    assert snapshot(fixture.db) == before
    assert client.get(f"/campaigns/{campaign['campaign_id']}/briefs?cursor=2147483647")[0] == 200


def test_history_of_an_unknown_campaign_is_not_found(journey):
    _, _, client = journey
    status, result = client.get(f'/campaigns/{uuid.uuid4()}/briefs')
    assert (status, result['error']['code'], result['error']['reason']) == (404, 'not_found', 'campaign_not_found')


# --- R11 shortlist history -------------------------------------------------------------------------------------------

def test_e09_shortlist_history_of_21_revisions_pages_20_then_1(journey):
    fixture, _, client = journey
    campaign = start(client, client.fixture_brief)
    current = recommend(client, campaign)[1]['receipt']
    for version in range(1, 21):
        status, result = client.command(f"/shortlists/{current['shortlist_id']}/curations", expected_head=version,
                                        payload={'selections': [], 'confirmed': True})
        assert status == 200, result
        current = result['receipt']
    path = f"/campaigns/{campaign['campaign_id']}/shortlists"
    first = client.get(path)[1]['data']
    assert [s['version'] for s in first['shortlists']] == list(range(21, 1, -1)) and first['next_cursor'] == '2'
    assert {s['method_label'] for s in first['shortlists']} == {'human_curated'}
    assert {s['actor_kind'] for s in first['shortlists']} == {'human'}
    second = client.get(f"{path}?cursor={first['next_cursor']}")[1]['data']
    assert [s['version'] for s in second['shortlists']] == [1] and second['next_cursor'] is None
    original = second['shortlists'][0]
    assert (original['method_label'], original['actor_kind'], original['source_shortlist_id']) == (
        'automated_deterministic_unranked', 'automation', None)
    assert original['selection_summary']['selected_count'] >= 1
    assert first['shortlists'][-1]['source_shortlist_id'] == original['shortlist_id']
    assert counts(fixture.db)['shortlist_revisions'] == 21


def test_e24_unreadable_selection_summary_is_marked_in_shortlist_history(journey):
    fixture, _, client = journey
    campaign = start(client, client.fixture_brief)
    shortlist = recommend(client, campaign)[1]['receipt']
    path = f"/campaigns/{campaign['campaign_id']}/shortlists"
    for value in ('9007199254740992', '-1', 'true', '"x"', '1' * 4_301):
        sql(fixture.db, "UPDATE shortlist_revisions SET selection_summary=jsonb_set(selection_summary,'{selected_count}',%s::jsonb) "
            'WHERE id=%s', (value, shortlist['shortlist_id']))
        status, page = client.get(path)
        assert status == 200
        assert page['data']['shortlists'][0]['selection_summary'] == {'state': 'unreadable', 'code': 'shortlist_unreadable'}, value
    sql(fixture.db, "UPDATE shortlist_revisions SET selection_summary=jsonb_set(selection_summary,'{selected_count}','9007199254740991') "
        'WHERE id=%s', (shortlist['shortlist_id'],))
    assert client.get(path)[1]['data']['shortlists'][0]['selection_summary']['selected_count'] == 9_007_199_254_740_991


# --- R9 exact brief --------------------------------------------------------------------------------------------------

def test_r9_returns_the_exact_brief_with_actions_only_while_current(journey):
    _, _, client = journey
    campaign = start(client, client.fixture_brief)
    status, read = client.get(f"/briefs/{campaign['brief_id']}")
    assert status == 200 and read['content_state'] == 'source_free'
    data = read['data']
    assert (data['version'], data['current_brief_version'], data['recorded_by']) == (1, 1, 'local-marketer')
    assert data['document']['criteria'] == client.fixture_brief['criteria']
    assert [c['id'] for c in data['executable_profile']['criteria']] == ['c-brand', 'c-product', 'c-fee']
    assert (data['interpretations'], data['interpretation_count'], data['interpretations_truncated']) == ([], 0, False)
    assert read['allowed_actions'] == ['revise_brief', 'interpret_criteria', 'prepare_comparison', 'recommend']
    revise(client, campaign, 1, objective='Orbelle skincare v2')
    old = client.get(f"/briefs/{campaign['brief_id']}")[1]
    assert old['data']['current_brief_version'] == 2 and old['allowed_actions'] == []


def test_e67_original_input_of_2001_is_returned_in_full_and_other_text_within_bounds(journey):
    fixture, app, client = journey
    brief = {**client.fixture_brief, 'original_input': '가' * 2_001}
    brief['criteria'][0] = {**brief['criteria'][0], 'label': '가' * 500}
    campaign = start(client, brief)
    for reader in (client, api(restart(app, fixture))):
        document = reader.get(f"/briefs/{campaign['brief_id']}")[1]['data']['document']
        assert document['original_input'] == '가' * 2_001 and 'truncated_fields' not in document
        assert document['criteria'][0]['label'] == '가' * 500 and 'truncated_fields' not in document['criteria'][0]
        item = reader.get(f"/campaigns/{campaign['campaign_id']}/briefs")[1]['data']['briefs'][0]
        assert item['objective'] == 'Orbelle skincare' and 'truncated_fields' not in item


def test_e73_original_input_of_20000_survives_restart_uncut(journey):
    fixture, app, client = journey
    campaign = start(client, {**client.fixture_brief, 'original_input': 'a' * 20_000})
    document = api(restart(app, fixture)).get(f"/briefs/{campaign['brief_id']}")[1]['data']['document']
    assert document['original_input'] == 'a' * 20_000 and 'truncated_fields' not in document
    status, refused = client.command('/campaigns', payload={'brief': {**client.fixture_brief, 'original_input': 'a' * 20_001}})
    assert (status, refused['error']['reason']) == (400, 'invalid_brief.original_input')


def test_r9_cuts_other_text_at_2000_when_an_owner_stored_longer_text(journey):
    fixture, app, client = journey
    brief = Brief.from_document({**client.fixture_brief, 'objective': 'o' * 2_500})
    created = app.campaigns.start(brief, HUMAN, request_id='owner-long-objective')
    data = client.get(f"/briefs/{created['brief_id']}")[1]['data']
    assert data['document']['objective'] == 'o' * 2_000 and data['document']['truncated_fields'] == ['objective']
    item = client.get(f"/campaigns/{created['campaign_id']}/briefs")[1]['data']['briefs'][0]
    assert item['objective'] == 'o' * 2_000 and item['truncated_fields'] == ['objective']


BAD = ['9' * 5_000, '-' + '9' * 5_000, '9' * 4_300, '-' + '9' * 4_300, '1' + '0' * 400, '-1' + '0' * 400, '1e400', '-1',
       '9007199254740992', 'true', '[' * 33 + ']' * 33, '[' * 10_000 + ']' * 10_000]


@pytest.mark.parametrize('value', BAD, ids=range(len(BAD)))
@pytest.mark.parametrize('shape', ['leaf', 'whole'])
def test_e24_unreadable_brief_document_and_profile_return_200_with_the_unreadable_value(journey, value, shape):
    fixture, _, client = journey
    campaign = start(client, client.fixture_brief)
    path = f"/briefs/{campaign['brief_id']}"
    clean = client.get(path)[1]['data']
    column_paths = {'document': '{objective}', 'executable_profile': '{criteria}'}
    for column, leaf in column_paths.items():
        target = (psql.SQL('jsonb_set({},{},%s::jsonb)').format(psql.Identifier(column), psql.Literal(leaf)) if shape == 'leaf'
                  else psql.SQL('%s::jsonb'))
        sql(fixture.db, psql.SQL('UPDATE campaign_briefs SET {}={} WHERE id=%s').format(psql.Identifier(column), target),
            (value, campaign['brief_id']))
        status, read = client.get(path)
        assert status == 200
        assert read['data'][column] == UNREADABLE_BRIEF
        others = {k: v for k, v in read['data'].items() if k not in column_paths}
        assert others == {k: v for k, v in clean.items() if k not in column_paths}
    item = client.get(f"/campaigns/{campaign['campaign_id']}/briefs")[1]['data']['briefs'][0]
    assert (item['objective'], item['target_market']) == (UNREADABLE_BRIEF, UNREADABLE_BRIEF)


@pytest.mark.parametrize(('depth', 'readable'), [(31, True), (32, False)])
def test_e24_brief_document_depth_bound(journey, depth, readable):
    fixture, _, client = journey
    campaign = start(client, client.fixture_brief)
    sql(fixture.db, "UPDATE campaign_briefs SET document=jsonb_set(document,'{extra}',%s::jsonb) WHERE id=%s",
        ('[' * depth + ']' * depth, campaign['brief_id']))
    status, read = client.get(f"/briefs/{campaign['brief_id']}")
    assert status == 200
    document = read['data']['document']
    if readable:
        assert document['objective'] == 'Orbelle skincare' and 'extra' not in document
    else:
        assert document == UNREADABLE_BRIEF


# --- R12 and R17 interpretations ---------------------------------------------------------------------------------------

def interpret(client, campaign: dict, version: int = 1) -> dict:
    status, result = client.command(f"/campaigns/{campaign['campaign_id']}/interpretations", target=campaign['brief_id'],
                                    expected_head=version)
    assert status == 200, result
    return result['receipt']


def test_r12_blocked_interpretation_is_not_selectable_and_keeps_human_criteria(journey):
    _, _, client = journey
    campaign = start(client, client.fixture_brief)
    receipt = interpret(client, campaign)
    status, read = client.get(f"/interpretations/{receipt['interpretation_id']}")
    assert status == 200 and read['content_state'] == 'source_free'
    data = read['data']
    assert (data['status'], data['reason'], data['selectable']) == ('blocked', receipt['reason'], False)
    assert data['producer'] == {'actor_id': 'campaign-criteria-model', 'kind': 'automation'}
    assert data['human_criteria'] == client.fixture_brief['criteria'] and data['generated_criteria'] == []
    assert read['allowed_actions'] == []
    assert client.get(f'/interpretations/{uuid.uuid4()}')[1]['error']['reason'] == 'criteria_interpretation_not_found'


def test_e66_long_criterion_label_is_cut_to_2000_in_the_interpretation_read(journey):
    # Generated values are capped at 500 by the interpretation validator, so a 2,001 label can only be a human label that the owner stored.
    fixture, app, client = journey
    document = client.fixture_brief
    document['criteria'][2] = {**document['criteria'][2], 'label': 'L' * 2_001}
    created = app.campaigns.start(Brief.from_document(document), HUMAN, request_id='owner-long-label')
    receipt = interpret(client, created)
    criteria = client.get(f"/interpretations/{receipt['interpretation_id']}")[1]['data']['human_criteria']
    assert criteria[2]['label'] == 'L' * 2_000 and criteria[2]['truncated_fields'] == ['label']
    assert criteria and all('truncated_fields' not in c for c in criteria[:2])


def test_r17_unknown_or_foreign_cursor_is_400(journey):
    _, _, client = journey
    first = start(client, client.fixture_brief)
    other = start(client, {**client.fixture_brief, 'objective': 'Orbelle skincare other'})
    foreign = interpret(client, other)['interpretation_id']
    own = interpret(client, first)['interpretation_id']
    path = f"/briefs/{first['brief_id']}/interpretations"
    for cursor in (foreign, str(uuid.uuid4()), 'abc'):
        status, result = client.get(f'{path}?cursor={cursor}')
        assert (status, result['error']['code']) == (400, 'invalid_request')
    assert client.get(f'{path}?cursor={foreign}')[1]['error']['reason'] == 'invalid_interpretation_cursor'
    page = client.get(f'{path}?cursor={own}')[1]['data']
    assert page == {'interpretations': [], 'next_cursor': None}


def test_e70_thirty_thousand_interpretations_page_newest_first_without_repeats(journey):
    fixture, app, client = journey
    campaign = start(client, client.fixture_brief)
    many_interpretations(app, campaign, 29_994)
    for _ in range(6):
        interpret(client, campaign)
    response = app.api.handle('GET', f"/api/v1/briefs/{campaign['brief_id']}")
    assert response.status == 200 and len(response.body) <= 1_048_576
    brief = json.loads(response.body)['data']
    assert (brief['interpretation_count'], brief['interpretations_truncated'], len(brief['interpretations'])) == (30_000, True, 20)
    expected = [str(r['id']) for r in sql(fixture.db, 'SELECT id FROM campaign_criteria_interpretations WHERE brief_id=%s '
                                                       'ORDER BY recorded_at DESC, id DESC', (campaign['brief_id'],))]
    assert len(expected) == 30_000
    assert [i['interpretation_id'] for i in brief['interpretations']] == expected[:20]
    path, cursor, seen = f"/briefs/{campaign['brief_id']}/interpretations?limit=50", None, []
    first = client.get(f"/briefs/{campaign['brief_id']}/interpretations")[1]['data']['interpretations']
    assert [(i['interpretation_id'], i['status'], i['reason']) for i in first] == [
        (i['interpretation_id'], i['status'], i['reason']) for i in brief['interpretations']]
    while True:
        page = client.get(path + (f'&cursor={cursor}' if cursor else ''))[1]['data']
        seen.extend(i['interpretation_id'] for i in page['interpretations'])
        cursor = page['next_cursor']
        if cursor is None:
            break
    assert seen == expected and len(set(seen)) == 30_000


def test_e66_tampered_generated_label_of_2001_is_cut_to_2000_and_a_legal_500_label_is_whole(stack, tmp_path):
    # The interpretation owner refuses a generated value above 500 code points (outcome invalid), so only a tamper stores 2,001.
    from decisions_support import C_TOPIC, interpretation_options
    fixture = build_f12(stack, tmp_path)
    client = api(make_app(fixture, **interpretation_options(fixture.db, [{**C_TOPIC, 'label': 'L' * 500}])))
    campaign = start(client, fixture.brief(original_input='Orbelle skincare with a glow routine'))
    status, result = client.command(f"/campaigns/{campaign['campaign_id']}/interpretations", target=campaign['brief_id'], expected_head=1)
    assert status == 200 and result['receipt']['status'] == 'succeeded', result
    interpretation_id = result['receipt']['interpretation_id']
    generated = client.get(f'/interpretations/{interpretation_id}')[1]['data']['generated_criteria']
    assert [(c['criterion_id'] if 'criterion_id' in c else c['id'], c['label']) for c in generated] == [
        (f'generated:{interpretation_id}:c-topic', 'L' * 500)]
    assert 'truncated_fields' not in generated[0]
    profile = json.loads(sql(fixture.db, 'SELECT executable_profile::text AS p FROM campaign_criteria_interpretations WHERE id=%s',
                             (interpretation_id,))[0]['p'])
    changed = [{**c, 'label': '가' * 2_001} if c.get('basis') == 'model_generated' else c for c in profile['criteria']]
    assert changed != profile['criteria']
    sql(fixture.db, "UPDATE campaign_criteria_interpretations SET executable_profile=jsonb_set(executable_profile,'{criteria}',%s::jsonb) "
        'WHERE id=%s', (json.dumps(changed), interpretation_id))
    generated = client.get(f'/interpretations/{interpretation_id}')[1]['data']['generated_criteria']
    assert len(generated) == 1
    assert generated[0]['label'] == '가' * 2_000 and generated[0]['truncated_fields'] == ['label']


# --- S12-R1-C6: R12, R15 and the R14 successor lookup read campaign JSON as text ------------------------------------------------

BIG = '9' * 5_000


def _set(db, table: str, column: str, value: str, row_id: str) -> str:
    """Store ``value`` in one JSON column; return the original stored text."""
    original = sql(db, psql.SQL('SELECT {}::text AS v FROM {} WHERE id=%s').format(psql.Identifier(column), psql.Identifier(table)),
                   (row_id,))[0]['v']
    sql(db, psql.SQL('UPDATE {} SET {}=%s::jsonb WHERE id=%s').format(psql.Identifier(table), psql.Identifier(column)), (value, row_id))
    return original


def test_e24_r12_and_r15_read_undecodable_stored_values_as_unreadable(stack, tmp_path):
    from decisions_support import C_TOPIC, completed_offer, interpretation_options
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture, **interpretation_options(fixture.db, [C_TOPIC]))
    client = api(app)
    offer = completed_offer(app, fixture, client)
    client.fixture_brief = fixture.brief()
    brief_id = revise(client, offer, 1, original_input='Orbelle skincare with a glow routine')['brief_id']
    status, result = client.command(f"/campaigns/{offer['campaign_id']}/interpretations", target=brief_id, expected_head=2)
    assert status == 200 and result['receipt']['status'] == 'succeeded', result
    interpretation_id = result['receipt']['interpretation_id']
    paths = {'r12': f'/interpretations/{interpretation_id}', 'r15': f"/regeneration-offers/{offer['event_id']}",
             'r14': f"/shortlists/{offer['shortlist_id']}", 'r9': f"/briefs/{brief_id}"}
    clean = {name: client.get(path) for name, path in paths.items()}
    assert all(status == 200 for status, _ in clean.values())
    assert [i['interpretation_id'] for i in clean['r15'][1]['data']['campaign']['interpretations']] == [interpretation_id]
    assert clean['r12'][1]['data']['generated_criteria'] and clean['r12'][1]['data']['human_criteria']
    targets = [('campaign_briefs', 'document', brief_id, BIG), ('campaign_briefs', 'executable_profile', brief_id, BIG),
               ('campaign_criteria_interpretations', 'configuration', interpretation_id, BIG),
               ('campaign_criteria_interpretations', 'usage', interpretation_id, BIG),
               ('campaign_criteria_interpretations', 'executable_profile', interpretation_id, BIG),
               ('campaign_criteria_interpretations', 'executable_profile', interpretation_id, '{"criteria": null}')]
    for table, column, row_id, value in targets:
        original = _set(fixture.db, table, column, value, row_id)
        read = {name: client.get(path) for name, path in paths.items()}
        assert all(status == 200 for status, _ in read.values()), (column, {n: s for n, (s, _) in read.items()})
        assert read['r15'][1]['data'] == clean['r15'][1]['data'], column
        assert read['r14'][1]['data']['successor_shortlist_ids'] == clean['r14'][1]['data']['successor_shortlist_ids'], column
        r12, expected = read['r12'][1]['data'], clean['r12'][1]['data']
        if (table, column) == ('campaign_briefs', 'document'):
            assert r12['human_criteria'] == UNREADABLE_BRIEF and read['r9'][1]['data']['document'] == UNREADABLE_BRIEF
            assert {k: v for k, v in r12.items() if k != 'human_criteria'} == {k: v for k, v in expected.items() if k != 'human_criteria'}
        elif (table, column) == ('campaign_briefs', 'executable_profile'):
            # E79: R9 returns this column and shows the code; R12 returns nothing from it.
            assert read['r9'][1]['data']['executable_profile'] == UNREADABLE_BRIEF
            assert r12 == expected
        elif (table, column) == ('campaign_criteria_interpretations', 'executable_profile'):
            assert r12['generated_criteria'] == UNREADABLE_BRIEF, value[:20]
            assert {k: v for k, v in r12.items() if k != 'generated_criteria'} == {
                k: v for k, v in expected.items() if k != 'generated_criteria'}
        else:
            # S12-parity: R12 returns the configuration and the usage and shows the code; every other key stays.
            assert r12[column] == UNREADABLE_BRIEF, column
            assert {k: v for k, v in r12.items() if k != column} == {k: v for k, v in expected.items() if k != column}, column
        _set(fixture.db, table, column, original, row_id)
    assert {name: client.get(path)[1]['data'] for name, path in paths.items()} == {name: read[1]['data'] for name, read in clean.items()}


# --- S12-R1-C7: a publication date is never cut ---------------------------------------------------------------------------------

LONG_DATE = '2025-01-01T00:00:00.' + '1' * 3_000 + '+00:00'


def _dated(value) -> list:
    """Every ``publication_from`` and ``publication_to`` value and every ``truncated_fields`` list of one response, at any depth."""
    found, pending = [], [value]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            found += [(key, item[key]) for key in ('publication_from', 'publication_to', 'truncated_fields') if key in item]
            pending += item.values()
        elif isinstance(item, list):
            pending += item
    return found


def test_r9_never_cuts_a_publication_date(journey):
    fixture, _, client = journey
    campaign = start(client, {**client.fixture_brief, 'publication_from': LONG_DATE, 'objective': 'O' * 2_000})
    document = client.get(f"/briefs/{campaign['brief_id']}")[1]['data']['document']
    assert document['publication_from'] == LONG_DATE
    assert 'publication_from' not in document.get('truncated_fields', [])
    sql(fixture.db, "UPDATE campaign_briefs SET document=jsonb_set(document,'{objective}',to_jsonb(%s::text)) WHERE id=%s",
        ('O' * 2_001, campaign['brief_id']))
    document = client.get(f"/briefs/{campaign['brief_id']}")[1]['data']['document']
    assert document['objective'] == 'O' * 2_000 and document['truncated_fields'] == ['objective']
    assert document['publication_from'] == LONG_DATE


def test_c7_class_check_no_s12_read_cuts_a_publication_date(journey):
    fixture, _, client = journey
    campaign = start(client, {**client.fixture_brief, 'publication_from': LONG_DATE, 'publication_to': LONG_DATE.replace('2025', '2027')})
    shortlist_id = recommend(client, campaign)[1]['receipt']['shortlist_id']
    comparison_id = client.get(f'/shortlists/{shortlist_id}')[1]['data']['comparison_id']
    sql(fixture.db, "UPDATE comparison_drafts SET coverage=jsonb_set(jsonb_set(coverage,'{requested_publication_from}',to_jsonb(%s::text)),"
        "'{requested_publication_to}',to_jsonb(%s::text)) WHERE id=%s", (LONG_DATE, LONG_DATE.replace('2025', '2027'), comparison_id))
    reads = [f"/briefs/{campaign['brief_id']}", f"/campaigns/{campaign['campaign_id']}/briefs", f'/comparisons/{comparison_id}',
             f'/shortlists/{shortlist_id}']
    seen = []
    for path in reads:
        status, page = client.get(path)
        assert status == 200, path
        found = _dated(page['data'])
        seen += [key for key, _ in found if key != 'truncated_fields']
        for key, value in found:
            if key == 'truncated_fields':
                assert not {'publication_from', 'publication_to'} & set(value), path
            elif value is not None:
                assert value in (LONG_DATE, LONG_DATE.replace('2025', '2027')), (path, key, len(value))
    assert seen.count('publication_from') >= 3 and seen.count('publication_to') >= 3


# --- S12-R3 C3: an R10 page stops before the reply passes 1 MiB -------------------------------------------------------------

def test_r10_page_of_fifty_six_byte_versions_fits(journey):
    from decisions_support import MIB
    fixture, app, client = journey
    long = {'objective': '\x01' * 2_000, 'target_market': '\x01' * 2_000}
    campaign = start(client, {**client.fixture_brief, **long})
    for version in range(1, 50):
        revise(client, campaign, version, **long)
    path = f"/campaigns/{campaign['campaign_id']}/briefs"
    for query in ('limit=43', 'limit=44', 'limit=50', 'limit=50&cursor=50'):
        response = app.api.handle('GET', f'/api/v1{path}?{query}')
        assert response.status == 200 and len(response.body) <= MIB, (query, response.status, len(response.body))
    versions, cursor, pages = [], None, 0
    while True:
        response = app.api.handle('GET', f'/api/v1{path}?limit=50' + (f'&cursor={cursor}' if cursor else ''))
        assert response.status == 200 and len(response.body) <= MIB
        data = json.loads(response.body)['data']
        assert 1 <= len(data['briefs']) <= 50
        versions += [item['version'] for item in data['briefs']]
        pages, cursor = pages + 1, data['next_cursor']
        if cursor is None:
            break
        assert cursor == str(data['briefs'][-1]['version'])
    # About 24,200 bytes for each version: a page of 50 would be about 1.21 MB, so the first page stops early.
    assert versions == list(range(50, 0, -1)) and pages == 2
