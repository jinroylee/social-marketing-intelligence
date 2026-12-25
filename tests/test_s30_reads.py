"""S30 reads LR1 (campaign context), LR2 (plan history) and LR4 (packet list) over HTTP (AC3, AC4, AC11, AC14).

Each test sends real requests through ``ReviewApp.api`` over real PostgreSQL rows that the real owners wrote. A stored
value is damaged only through SQL, as the contract rows say.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, UTC
from dataclasses import replace

import pytest

from smi_campaigns.planning import CampaignPlanning, MeasurementPlan

from s30_support import HUMAN, MARKER, P1, UNREADABLE_TIMES, Statements, build, curate, current, packet_body, reason, recommend, reviews
from test_campaigns import BRIEF
from test_campaigns import campaigns as campaigns_fixture
from test_campaigns import comparison, save

campaigns = campaigns_fixture
LR1_KEYS = {'campaign_id', 'brief', 'shortlists', 'shortlist_count', 'shortlists_truncated', 'plan_head', 'note_head', 'allowed_actions'}
SHORTLIST_KEYS = {'shortlist_id', 'version', 'status', 'brief_id', 'actor_kind', 'method_version', 'source_mode', 'selected_count',
                  'export_offered', 'packet_count'}
PLAN_KEYS = {'plan_id', 'version', 'brief_id', 'shortlist_id', 'status', 'outcome_access', 'outcomes', 'document', 'recorded_by', 'recorded_at'}
PACKET_KEYS = {'packet_id', 'result_kind', 'result_id', 'campaign_id', 'exported_by', 'exported_at', 'membership_count', 'record_count'}
PLAN = MeasurementPlan('Measure orders', 'Orders matched to the window', (), ('Order export access is not verified.',))


@pytest.fixture
def case(stack):
    return build(stack)


def lr1(case, campaign_id=None):
    return case['p1'].get(f'/learning/campaigns/{campaign_id or case["campaign_id"]}')


def save_plan(case, version, request_id, plan=PLAN, brief_id=None):
    return CampaignPlanning(case['db']).save_plan(case['campaign_id'], brief_id or case['brief_id'], case['shortlist_id'], plan, HUMAN,
                                                  expected_version=version, request_id=request_id)


def sql(case, statement, params=()):
    with case['db'].connect() as connection:
        connection.execute(statement, params)


# LR1.

def test_e14_e169_lr1_keys_actions_and_export_offer(case):
    status, body = lr1(case)
    data = body['data']
    assert status == 200 and set(data) == LR1_KEYS and body['content_state'] == 'source_free'
    assert data['allowed_actions'] == ['save_plan', 'add_note', 'export_packet'] == body['allowed_actions']
    item = data['shortlists'][0]
    assert set(item) == SHORTLIST_KEYS and item['export_offered'] is True and item['selected_count'] == 2
    with case['db'].connect() as connection:
        stored = connection.execute('SELECT method_version,count(*) OVER () AS n FROM shortlist_revisions WHERE campaign_id=%s',
                                    (case['campaign_id'],)).fetchone()
    assert item['method_version'] == stored['method_version'] and data['shortlist_count'] == stored['n'] == 1
    assert data['brief'] == {'brief_id': case['brief_id'], 'version': 1, 'objective': BRIEF.objective, 'product_ids': list(BRIEF.product_ids)}


def test_e12_lr1_campaign_with_no_shortlist(stack):
    store, campaign = current(stack, {})[:2]
    reviews(stack)
    with stack[0].connect() as connection:
        connection.execute('DELETE FROM shortlist_selections')
        connection.execute('DELETE FROM shortlist_revisions')
    status, body = P1(stack[0]).get(f'/learning/campaigns/{campaign["campaign_id"]}')
    assert status == 200
    assert (body['data']['shortlists'], body['data']['shortlist_count'], body['data']['allowed_actions']) == ([], 0, [])
    assert (body['data']['plan_head'], body['data']['note_head'], body['data']['shortlists_truncated']) == (0, 0, False)


def test_e13_lr1_shortlists_of_an_older_brief_offer_only_a_note(campaigns, stack):
    store = campaigns[0]
    created, view = comparison(campaigns)
    save(store, view)
    store.revise_brief(created['campaign_id'], replace(BRIEF, objective='Revised objective'), HUMAN, expected_version=1, request_id='revise')
    reviews(stack)
    status, body = P1(stack[0]).get(f'/learning/campaigns/{created["campaign_id"]}')
    assert status == 200 and body['data']['allowed_actions'] == ['add_note']
    item = body['data']['shortlists'][0]
    assert (item['source_mode'], item['status'], item['actor_kind'], item['export_offered']) == ('frozen_dataset', 'confirmed', 'human', False)
    assert body['data']['brief']['objective'] == 'Revised objective' and body['data']['brief']['version'] == 2


def test_e11_lr1_caps_shortlists_and_counts_save_plan_over_every_shortlist(case):
    for version in range(1, 51):
        recommend(case['store'], case['campaign'], request_id=f'more-{version}', expected_shortlist_version=version)
    case['store'].revise_brief(case['campaign_id'], replace(BRIEF, objective='Second brief'), HUMAN, expected_version=1, request_id='revise')
    with case['db'].connect() as connection:
        current_brief = connection.execute('SELECT id FROM campaign_briefs WHERE campaign_id=%s AND version=2', (case['campaign_id'],)).fetchone()['id']
        # Test seam: the oldest shortlist becomes the one shortlist of the current brief.
        connection.execute('UPDATE shortlist_revisions SET brief_id=%s WHERE id=%s', (current_brief, case['shortlist_id']))
    data = lr1(case)[1]['data']
    assert data['shortlist_count'] == 51 and data['shortlists_truncated'] is True and len(data['shortlists']) == 50
    assert [s['version'] for s in data['shortlists']] == list(range(51, 1, -1))
    assert case['shortlist_id'] not in {s['shortlist_id'] for s in data['shortlists']}
    assert all(s['method_version'] == 'current-kb-deterministic-shortlist-v1' for s in data['shortlists'])
    assert data['allowed_actions'][0] == 'save_plan'


def test_e170_lr1_export_offer_rule(stack):
    store, campaign, generated, _ = current(stack, {'one': ('One post',), 'two': ('Two',), 'three': ('Three',)})
    reviews(stack)
    human = curate(store, generated)
    data = P1(stack[0]).get(f'/learning/campaigns/{campaign["campaign_id"]}')[1]['data']
    offers = {s['shortlist_id']: (s['status'], s['actor_kind'], s['selected_count'], s['export_offered']) for s in data['shortlists']}
    assert offers == {generated: ('generated', 'automation', 3, True), human: ('draft', 'human', 1, False)}
    with stack[0].connect() as connection:
        connection.execute('''UPDATE shortlist_revisions SET selection_summary='{"selected_count": 0}' WHERE id=%s''', (generated,))
    assert P1(stack[0]).get(f'/learning/campaigns/{campaign["campaign_id"]}')[1]['data']['allowed_actions'] == ['save_plan', 'add_note']
    with stack[0].connect() as connection:
        connection.execute('''UPDATE shortlist_revisions SET selection_summary='{"selected_count": "x"}' WHERE id=%s''', (generated,))
    item = next(s for s in P1(stack[0]).get(f'/learning/campaigns/{campaign["campaign_id"]}')[1]['data']['shortlists'] if s['shortlist_id'] == generated)
    assert item['selected_count'] == MARKER and item['export_offered'] is False


def test_e170_lr1_generated_frozen_dataset_shortlist_is_not_offered(campaigns, stack):
    store = campaigns[0]
    created, view = comparison(campaigns)
    shortlist_id = save(store, view)['shortlist_id']
    with stack[0].connect() as connection:
        # Test seam: a generated status on a frozen-dataset shortlist (the P1 rule reads the status and the comparison mode).
        connection.execute("UPDATE shortlist_revisions SET status='generated', actor_kind='automation' WHERE id=%s", (shortlist_id,))
    reviews(stack)
    item = P1(stack[0]).get(f'/learning/campaigns/{created["campaign_id"]}')[1]['data']['shortlists'][0]
    assert (item['status'], item['source_mode'], item['selected_count'], item['export_offered']) == ('generated', 'frozen_dataset', 1, False)


@pytest.mark.parametrize('document', ['9' * 5000, '[' * 10000 + ']' * 10000, '[]', '"x"'])
def test_e172_e167_lr1_damaged_brief_document(case, document):
    sql(case, 'UPDATE campaign_briefs SET document=%s::jsonb WHERE id=%s', (document, case['brief_id']))
    status, body = lr1(case)
    brief = body['data']['brief']
    assert status == 200 and brief['brief_id'] == case['brief_id'] and brief['version'] == 1
    assert brief['objective'] == MARKER and brief['product_ids'] == MARKER
    assert 'save_plan' not in body['data']['allowed_actions'] and body['data']['allowed_actions'] == ['add_note', 'export_packet']


def test_e04_lr1_unknown_and_malformed_campaign_are_one_404(case):
    for campaign_id in (str(uuid.uuid4()), 'not-a-uuid', case['campaign_id'].upper()):
        status, body = lr1(case, campaign_id)
        assert (status, body['error']['code'], reason(body), body['error']['retry_kind']) == (404, 'not_found', 'campaign_not_found', 'same-read')
    assert case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}?x=1')[0] == 400


def test_e171_lr1_is_one_view(case, monkeypatch):
    """A brief revision and a new shortlist committed inside ``context`` after the campaign read stay out of that LR1 body."""
    from smi_campaigns import reads
    original = reads.learning_context

    def interleaved(*args, **options):
        found = original(*args, **options)
        revised = case['store'].revise_brief(case['campaign_id'], replace(BRIEF, platforms=('test',), objective='Concurrent'), HUMAN,
                                             expected_version=1, request_id='revise')
        case['store'].recommend(case['campaign_id'], revised['brief_id'], case['store_automation'], expected_brief_version=2,
                                expected_shortlist_version=1, request_id='concurrent')
        return found
    case['store_automation'] = __import__('test_campaigns').AUTOMATION
    monkeypatch.setattr(reads, 'learning_context', interleaved)
    first = lr1(case)[1]['data']
    monkeypatch.setattr(reads, 'learning_context', original)
    second = lr1(case)[1]['data']
    assert (first['brief']['version'], first['shortlist_count'], first['plan_head']) == (1, 1, 0)
    assert first['brief']['objective'] == BRIEF.objective and len(first['shortlists']) == 1
    assert (second['brief']['version'], second['shortlist_count'], second['brief']['objective']) == (2, 2, 'Concurrent')


def test_e15_lr1_lr2_lr4_write_nothing_and_call_no_validity_port(case, monkeypatch):
    from smi_campaigns import reads
    save_plan(case, 0, 'plan')
    reviews(case['stack']).export('recommendation', case['shortlist_id'], HUMAN, request_id='cli')

    def forbidden(*args, **options):
        raise AssertionError('validity port called')
    monkeypatch.setattr(reads, '_support_owners', forbidden)
    monkeypatch.setattr(reads, 'shortlist_owners', forbidden)
    monkeypatch.setattr('smi_review.quality.store.OperationalReviews._owners', forbidden)
    log = Statements(monkeypatch)
    for path in (f'/learning/campaigns/{case["campaign_id"]}', f'/learning/campaigns/{case["campaign_id"]}/plans', '/learning/packets',
                 f'/learning/packets?campaign={case["campaign_id"]}'):
        assert case['p1'].get(path)[0] == 200, path
    assert log.texts and log.writes() == []


# LR2.

def test_e16_e22_lr2_pages_and_item_keys(case):
    for version in range(25):
        save_plan(case, version, f'plan-{version}', replace(PLAN, objective=f'Objective {version + 1}'))
    seen, cursor = [], None
    for expected in (list(range(25, 15, -1)), list(range(15, 5, -1)), list(range(5, 0, -1))):
        status, body = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?limit=10' + (f'&cursor={cursor}' if cursor else ''))
        page = body['data']
        assert status == 200 and [p['version'] for p in page['plans']] == expected and page['plan_count'] == 25
        cursor = page['next_cursor']
        seen += page['plans']
    assert cursor is None and len(seen) == 25
    item = seen[0]
    assert set(item) == PLAN_KEYS and (item['status'], item['outcome_access'], item['outcomes']) == ('proposed', 'not_verified', None)
    assert item['document']['objective'] == 'Objective 25' and item['recorded_by'] == HUMAN.actor_id
    assert not {'revenue', 'conversion', 'lift', 'observed', 'attributed', 'outcome_value', 'request_id'} & set(json.dumps(item).replace('"', ' ').split())
    assert case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans')[1]['data']['next_cursor'] == '16'


@pytest.mark.parametrize('limit', ['0', '21', '05', '+5', '1.0', '%D9%A3', '%EF%BC%95', '%00'])
def test_e17_lr2_bad_limit(case, limit):
    status, body = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?limit={limit}')
    assert (status, body['error']['code'], reason(body)) == (400, 'invalid_request', None)


@pytest.mark.parametrize('cursor', ['0', '2147483648', '-1', 'abc', '%00'])
def test_e18_e156_lr2_bad_cursor(case, cursor):
    status, body = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?cursor={cursor}')
    assert (status, body['error']['code'], reason(body)) == (400, 'invalid_request', 'invalid_learning_cursor')


def test_lr2_check_order_query_key_then_path_then_limit_then_cursor(case):
    assert reason(case['p1'].get('/learning/campaigns/not-a-uuid/plans?other=1')[1]) is None
    assert reason(case['p1'].get('/learning/campaigns/not-a-uuid/plans?limit=0&cursor=x')[1]) == 'campaign_not_found'
    assert reason(case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?limit=0&cursor=x')[1]) is None
    assert reason(case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?limit=1&limit=1')[1]) is None


def test_e19_lr2_page_stops_before_an_item_that_does_not_fit(case):
    text, gap = '\x01' * 2000, '\x01' * 500
    big = MeasurementPlan(text, text, (), tuple(f'{index}{gap[1:]}' for index in range(20)), text, text, text, text, text, text, text, text)
    for version in range(10):
        save_plan(case, version, f'big-{version}', big)
    status, body = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?limit=10')
    plans = body['data']['plans']
    assert status == 200 and 1 <= len(plans) < 10 and body['data']['next_cursor'] == str(plans[-1]['version'])
    assert plans[0]['document']['objective'] == text


def test_e20_lr2_value_that_alone_cannot_fit_is_the_marker(case):
    save_plan(case, 0, 'huge', replace(PLAN, objective='가' * 600_000))
    status, body = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans')
    item = body['data']['plans'][0]
    assert status == 200 and item['document']['objective'] == MARKER
    assert item['document']['outcome_definition'] == PLAN.outcome_definition and item['plan_id']


def test_e21_lr2_plan_of_an_older_brief_is_kept(case):
    first = save_plan(case, 0, 'first')
    with case['db'].connect() as connection:
        before = connection.execute('SELECT document::text AS d FROM measurement_plan_revisions').fetchone()['d']
    case['store'].revise_brief(case['campaign_id'], replace(BRIEF, objective='Revised'), HUMAN, expected_version=1, request_id='revise')
    item = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans')[1]['data']['plans'][0]
    assert (item['plan_id'], item['brief_id'], item['shortlist_id']) == (first['plan_id'], case['brief_id'], case['shortlist_id'])
    with case['db'].connect() as connection:
        assert connection.execute('SELECT document::text AS d FROM measurement_plan_revisions').fetchone()['d'] == before


VALID = PLAN.document()


@pytest.mark.parametrize(('document', 'damaged'), [
    ('[]', set(VALID)), ('"x"', set(VALID)), ('[' * 10000 + ']' * 10000, set(VALID)),
    ('{"objective": ' + '9' * 5000 + '}', set(VALID) - {'objective'} | {'objective'}),
    (json.dumps({**VALID, 'x': 'X'})[:-1] + ', "deep": ' + '[' * 5000 + ']' * 5000 + '}', set()),
    (json.dumps(VALID)[:-1] + ', "period": ' + '9' * 4300 + '}', {'period'}),
    (json.dumps(VALID)[:-1] + ', "x": ' + '9' * 4300 + '}', set()),
    ('{"objective": 1e400}', set(VALID)), ('{}', set(VALID)),
    (json.dumps({**VALID, 'product_ids': [1, 'a']}), {'product_ids'}), (json.dumps({**VALID, 'gaps': 'x'}), {'gaps'}),
])
def test_e23_e173_document_reader(case, document, damaged):
    save_plan(case, 0, 'plan')
    sql(case, 'UPDATE measurement_plan_revisions SET document=%s::jsonb', (document,))
    status, body = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans')
    shown = body['data']['plans'][0]['document']
    assert status == 200 and set(shown) == set(VALID)
    assert {name for name, value in shown.items() if value == MARKER} == damaged
    for name in set(VALID) - damaged:
        assert shown[name] == VALID[name]


def test_e23_5000_digit_objective_keeps_the_other_fields(case):
    save_plan(case, 0, 'plan')
    sql(case, 'UPDATE measurement_plan_revisions SET document=%s::jsonb', (json.dumps(VALID)[:-1] + ', "objective": ' + '9' * 5000 + '}',))
    shown = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans')[1]['data']['plans'][0]['document']
    assert shown['objective'] == MARKER and shown['outcome_definition'] == VALID['outcome_definition'] and shown['gaps'] == VALID['gaps']


@pytest.mark.parametrize('time', UNREADABLE_TIMES)
def test_e24_lr2_infinite_recorded_at(case, time):
    save_plan(case, 0, 'plan')
    sql(case, 'UPDATE measurement_plan_revisions SET recorded_at=%s', (time,))
    status, body = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans')
    assert status == 200 and body['data']['plans'][0]['recorded_at'] == MARKER


def test_e24_e87_a_time_near_the_bound_stays_readable(case):
    save_plan(case, 0, 'plan')
    export(case, 1)
    sql(case, "UPDATE measurement_plan_revisions SET recorded_at='9998-06-01 00:00:00+00'")
    sql(case, "UPDATE operational_review_packets SET exported_at='9998-06-01 00:00:00+00'")
    for path, key, name in ((f'/learning/campaigns/{case["campaign_id"]}/plans', 'plans', 'recorded_at'), ('/learning/packets', 'packets', 'exported_at')):
        shown = case['p1'].get(path)[1]['data'][key][0][name]
        assert datetime.fromisoformat(shown) == datetime(9998, 6, 1, tzinfo=UTC)


@pytest.mark.parametrize('time', UNREADABLE_TIMES)
def test_e87_lr4_time_that_the_driver_cannot_decode(case, time):
    export(case, 1)
    sql(case, 'UPDATE operational_review_packets SET exported_at=%s', (time,))
    status, body = case['p1'].get('/learning/packets')
    assert status == 200 and body['data']['packets'][0]['exported_at'] == MARKER


def test_e25_lr2_damaged_cursor_plan(case):
    for version in range(3):
        save_plan(case, version, f'plan-{version}')
    sql(case, '''UPDATE measurement_plan_revisions SET document='[]'::jsonb WHERE version=2''')
    first = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?limit=2')[1]['data']
    status, body = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?limit=2&cursor={first["next_cursor"]}')
    assert first['next_cursor'] == '2' and status == 200 and [p['version'] for p in body['data']['plans']] == [1]


# LR4.

def export(case, count, owner=None, result_id=None, kind='recommendation', prefix='p'):
    owner = owner or reviews(case['stack'])
    return [owner.export(kind, result_id or case['shortlist_id'], HUMAN, request_id=f'{prefix}-{index}')['packet_id'] for index in range(count)]


def test_e91_lr4_pages_newest_first_without_repeat_or_gap(case):
    export(case, 45)
    seen, cursor, sizes = [], None, []
    while True:
        body = case['p1'].get('/learning/packets?limit=20' + (f'&cursor={cursor}' if cursor else ''))[1]['data']
        sizes.append(len(body['packets']))
        seen += body['packets']
        cursor = body['next_cursor']
        if cursor is None:
            break
    assert sizes == [20, 20, 5] and len({p['packet_id'] for p in seen}) == 45
    keys = [(p['exported_at'], p['packet_id']) for p in seen]
    assert keys == sorted(keys, reverse=True)


def test_e92_e93_e183_lr4_campaign_filter_keys_and_ties(stack, case):
    other_shortlist = current_second(stack)
    mine = export(case, 3, prefix='a')
    export(case, 2, result_id=other_shortlist, prefix='b')
    unfiltered = case['p1'].get('/learning/packets?limit=50')[1]['data']
    status, body = case['p1'].get(f'/learning/packets?campaign={case["campaign_id"]}')
    filtered = body['data']
    assert status == 200 and {p['packet_id'] for p in filtered['packets']} == set(mine) and filtered['packet_count'] == 3
    assert {p['packet_id'] for p in filtered['packets']} <= {p['packet_id'] for p in unfiltered['packets']} and unfiltered['packet_count'] == 5
    item = filtered['packets'][0]
    assert set(item) == PACKET_KEYS and item['campaign_id'] == case['campaign_id'] and item['membership_count'] == 2 and item['record_count'] == 0
    sql(case, 'UPDATE operational_review_packets SET exported_at=%s', ('2026-12-01T00:00:00Z',))
    tied = case['p1'].get('/learning/packets?limit=50')[1]['data']['packets']
    assert [p['packet_id'] for p in tied] == sorted((p['packet_id'] for p in tied), reverse=True)
    sql(case, '''UPDATE operational_review_packets SET manifest=jsonb_set(manifest,'{result_context,campaign_id}','[]') WHERE id=%s''', (mine[0],))
    assert mine[0] not in {p['packet_id'] for p in case['p1'].get(f'/learning/packets?campaign={case["campaign_id"]}')[1]['data']['packets']}
    damaged = next(p for p in case['p1'].get('/learning/packets?limit=50')[1]['data']['packets'] if p['packet_id'] == mine[0])
    assert damaged['campaign_id'] == MARKER


def current_second(stack) -> str:
    """The generated shortlist of a second campaign of the same workspace (the `current_campaign` brief)."""
    from smi_campaigns import CampaignStore
    from smi_ingestion.contracts import ExternalKey
    store = CampaignStore(stack[0])
    brief = replace(BRIEF, platforms=('test',), known_accounts=(ExternalKey('test', 'public', 'account', 'seed-only'),))
    return recommend(store, store.start(brief, HUMAN, request_id='second-campaign'), request_id='second-recommend')


def test_e94_e95_e96_lr4_cursor_and_query_refusals(case):
    assert case['p1'].get('/learning/packets')[1]['data'] == {'packets': [], 'packet_count': 0, 'next_cursor': None}
    packet = export(case, 1)[0]
    for query in ('limit=51', 'limit=0', 'campaign=abc', f'campaign={case["campaign_id"].upper()}', 'campaign=%00', 'x=1'):
        status, body = case['p1'].get('/learning/packets?' + query)
        assert (status, reason(body)) == (400, None), query
    assert case['p1'].get(f'/learning/packets?campaign={uuid.uuid4()}')[1]['data']['packets'] == []
    status, body = case['p1'].get(f'/learning/packets?campaign={uuid.uuid4()}&cursor={packet}')
    assert (status, reason(body)) == (400, 'invalid_learning_cursor')
    for cursor in (str(uuid.uuid4()), 'abc', packet.upper(), '%00'):
        assert reason(case['p1'].get(f'/learning/packets?cursor={cursor}')[1]) == 'invalid_learning_cursor', cursor


def test_e182_lr4_hides_synthetic_packets(case):
    owner = reviews(case['stack'])
    synthetic = owner.export('recommendation', case['shortlist_id'], HUMAN, request_id='synthetic', include_synthetic=True)['packet_id']
    assert case['p1'].get('/learning/packets')[1]['data']['packets'] == []
    assert reason(case['p1'].get(f'/learning/packets?cursor={synthetic}')[1]) == 'invalid_learning_cursor'
    assert case['p1'].get(f'/learning/packets?campaign={case["campaign_id"]}')[1]['data']['packets'] == []
    assert lr1(case)[1]['data']['shortlists'][0]['packet_count'] == 0
    request_id = str(uuid.uuid4())
    owner.export('recommendation', case['shortlist_id'], HUMAN, request_id='p1:packet:' + request_id, include_synthetic=True)
    status, body = case['p1'].post('/learning/packets', packet_body(case['shortlist_id'], request_id=request_id))
    assert (status, reason(body)) == (409, 'review_request_conflict')


def test_e87_e85_lr4_damaged_cursor_packet_and_manifest(case):
    packets = export(case, 3)
    newest = case['p1'].get('/learning/packets?limit=1')[1]['data']
    sql(case, "UPDATE operational_review_packets SET exported_at='-infinity' WHERE id=%s", (newest['packets'][0]['packet_id'],))
    status, body = case['p1'].get('/learning/packets?limit=1&cursor=' + newest['packets'][0]['packet_id'])
    assert status == 200
    sql(case, '''UPDATE operational_review_packets SET manifest=jsonb_set(manifest,'{membership}','"x"') WHERE id=%s''', (packets[0],))
    listed = {p['packet_id']: p for p in case['p1'].get('/learning/packets?limit=50')[1]['data']['packets']}
    assert listed[packets[0]]['membership_count'] == MARKER and len(listed) == 3
    assert any(p['exported_at'] == MARKER for p in listed.values())
