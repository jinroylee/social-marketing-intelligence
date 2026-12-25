"""S30 commands LC1 (save plan), LC2 (add note) and LC3 (export packet) over HTTP (AC6-AC8, AC12, AC13).

Every request goes through the real router, the admission check and the P1 parser to the real owners over real
PostgreSQL. ``counts`` reads every table that a P1 command can write, so "no row" is a fact of the database.
"""

from __future__ import annotations

import copy
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from smi_campaigns.planning import CampaignPlanning, DecisionNote, MeasurementPlan
from smi_ingestion.evidence_sets import ActorContext

from s30_support import (HUMAN, P1, build, counts, curate, note_body, packet_body, plan_body, reason, recommend,
                         reviews, revoke)
from test_campaigns import BRIEF
from test_campaigns import campaigns as campaigns_fixture
from test_campaigns import comparison, save

campaigns = campaigns_fixture
PLANS, NOTES, PACKETS = '/learning/campaigns/{}/plans', '/learning/campaigns/{}/notes', '/learning/packets'


@pytest.fixture
def case(stack):
    return build(stack)


def lc1(case, body=None, campaign_id=None, **changes):
    return case['p1'].post(PLANS.format(campaign_id or case['campaign_id']), body or plan_body(case['brief_id'], case['shortlist_id'], **changes))


def lc2(case, body=None, campaign_id=None, **changes):
    return case['p1'].post(NOTES.format(campaign_id or case['campaign_id']), body or note_body(case['shortlist_id'], **changes))


def lc3(case, body=None, **changes):
    return case['p1'].post(PACKETS, body or packet_body(case['shortlist_id'], **changes))


def refused(answer, status=400, code='invalid_request', why='invalid_learning_payload'):
    got, body = answer
    assert (got, body['error']['code'], reason(body)) == (status, code, why), body
    return body


def second_campaign(case):
    """A second campaign of the same workspace with a generated shortlist; returns ``(campaign, shortlist_id)``."""
    from smi_ingestion.contracts import ExternalKey
    brief = replace(BRIEF, platforms=('test',), known_accounts=(ExternalKey('test', 'public', 'account', 'seed-only'),))
    campaign = case['store'].start(brief, HUMAN, request_id='second-campaign')
    return campaign, recommend(case['store'], campaign, request_id='second')


# LC1.

def test_e34_e35_lc1_first_request_and_replay_after_head_moved(case):
    body = plan_body(case['brief_id'], case['shortlist_id'])
    status, first = lc1(case, body)
    receipt = first['data']
    assert status == 200 and receipt['status'] == 'proposed' and receipt['version'] == 1 and set(receipt) == {'status', 'plan_id', 'version'}
    assert first['receipt'] == receipt and first['content_state'] == 'source_free'
    lc1(case, head=1)
    assert lc1(case, plan_body(case['brief_id'], case['shortlist_id'], head=2))[1]['data']['version'] == 3
    assert lc1(case, body)[1]['data'] == {'status': 'duplicate', 'plan_id': receipt['plan_id'], 'version': 1}


def test_e36_e37_lc1_replay_after_withdrawal_and_brief_revision(case):
    body = plan_body(case['brief_id'], case['shortlist_id'])
    plan_id = lc1(case, body)[1]['data']['plan_id']
    for observation in case['observations'].values():
        revoke(case['db'], observation.id, can_display=False)
    assert lc1(case, body)[1]['data'] == {'status': 'duplicate', 'plan_id': plan_id, 'version': 1}
    case['store'].revise_brief(case['campaign_id'], replace(BRIEF, objective='Revised'), HUMAN, expected_version=1, request_id='revise')
    assert lc1(case, body)[1]['data'] == {'status': 'duplicate', 'plan_id': plan_id, 'version': 1}


def test_e38_e39_e164_lc1_changed_body_replays_conflict(case):
    curated = curate(case['store'], case['shortlist_id'])
    body = plan_body(case['brief_id'], case['shortlist_id'], gaps=['First gap', 'Second gap'], product_ids=['aprilskin-hero-cushion'])
    lc1(case, body)
    lc1(case, head=1)
    changes = [('payload', 'plan', 'objective', 'Changed'), ('expected_head',), ('payload', 'shortlist_id'), ('payload', 'brief_id'),
               ('payload', 'plan', 'gaps')]
    for change in changes:
        replay = copy.deepcopy(body)
        if change == ('expected_head',):
            replay['expected_head'] = 1
        elif change == ('payload', 'shortlist_id'):
            replay['payload']['shortlist_id'] = curated
        elif change == ('payload', 'brief_id'):
            replay['payload']['brief_id'] = str(uuid.uuid4())
        elif change == ('payload', 'plan', 'gaps'):
            replay['payload']['plan']['gaps'] = ['Second gap', 'First gap']
        else:
            replay['payload']['plan']['objective'] = 'Changed'
        refused(lc1(case, replay), 409, 'conflict', 'planning_request_conflict')
    assert counts(case['db'])['measurement_plan_revisions'] == 2


def test_e162_lc1_saved_request_comes_before_the_reference_check(case):
    other, other_shortlist = second_campaign(case)
    body = plan_body(case['brief_id'], case['shortlist_id'])
    lc1(case, body)
    for key, value in (('shortlist_id', other_shortlist), ('shortlist_id', str(uuid.uuid4())), ('brief_id', other['brief_id'])):
        replay = copy.deepcopy(body)
        replay['payload'][key] = value
        refused(lc1(case, replay), 409, 'conflict', 'planning_request_conflict')


def test_e41_lc1_refused_body_keeps_no_claim(case):
    body = plan_body(case['brief_id'], case['shortlist_id'], gaps=[])
    refused(lc1(case, body))
    body['payload']['plan']['gaps'] = ['A gap']
    assert lc1(case, body)[1]['data']['status'] == 'proposed'


def test_e45_e46_e47_lc1_reference_refusals(case):
    first_brief = case['brief_id']
    other, other_shortlist = second_campaign(case)
    refused(lc1(case, plan_body(case['brief_id'], other_shortlist)), 409, 'conflict', 'planning_reference_mismatch')
    refused(lc1(case, product_ids=['not-a-catalog-product']), 400, 'invalid_request', 'measurement_product_scope_invalid')
    revised = case['store'].revise_brief(case['campaign_id'], replace(BRIEF, platforms=('test',), objective='Revised'), HUMAN,
                                         expected_version=1, request_id='revise')
    assert revised['brief_id'] != first_brief
    refused(lc1(case, plan_body(first_brief, case['shortlist_id'])), 409, 'conflict', 'brief_version_conflict')
    refused(lc1(case, plan_body(str(uuid.uuid4()), case['shortlist_id'])), 409, 'conflict', 'planning_reference_mismatch')
    refused(lc1(case, plan_body(first_brief, str(uuid.uuid4()))), 404, 'not_found', 'shortlist_not_found')
    assert counts(case['db'])['measurement_plan_revisions'] == 0


def test_lc1_stale_head_is_a_version_conflict_without_head_detail(case):
    lc1(case)
    body = refused(lc1(case), 409, 'conflict', 'measurement_plan_version_conflict')
    assert 'expected_head' not in body['error'] and 'current_head' not in body['error']
    assert body['error']['retry_kind'] == 'new-human-request'


def bad_plans(case):
    """(name, body) pairs that the P1 parser refuses with invalid_learning_payload (E48, E49, E54-E56, E157, E176)."""
    base = plan_body(case['brief_id'], case['shortlist_id'])

    def changed(edit):
        body = copy.deepcopy(base)
        edit(body)
        return body
    plan = lambda **values: changed(lambda body: body['payload']['plan'].update(values))  # noqa: E731
    rows = [('gaps empty', plan(gaps=[])), ('objective missing', changed(lambda body: body['payload']['plan'].pop('objective'))),
            ('revenue key', plan(revenue='1')), ('product_ids string', plan(product_ids='a')), ('duplicate gap', plan(gaps=['a', 'a'])),
            ('objective 2001', plan(objective='a' * 2001)), ('51 products', plan(product_ids=[f'p{i}' for i in range(51)])),
            ('21 gaps', plan(gaps=[f'g{i}' for i in range(21)])), ('gap 501', plan(gaps=['g' * 501])),
            ('objective trailing spaces', plan(objective='a' * 2000 + '  ')),
            ('payload include_synthetic', changed(lambda body: body['payload'].update(include_synthetic=False))),
            ('payload recorded_by', changed(lambda body: body['payload'].update(recorded_by='x'))),
            ('plan status', plan(status='proposed')), ('body target', changed(lambda body: body.update(target='x'))),
            ('plan quality', plan(quality='passed')), ('plan outcomes', plan(outcomes=None)), ('plan verified', plan(verified=True)),
            ('brief uppercase', changed(lambda body: body['payload'].update(brief_id=case['brief_id'].upper()))),
            ('shortlist braced', changed(lambda body: body['payload'].update(shortlist_id='{' + case['shortlist_id'] + '}'))),
            ('shortlist 32 hex', changed(lambda body: body['payload'].update(shortlist_id=case['shortlist_id'].replace('-', '')))),
            ('product [1]', plan(product_ids=[1])), ('product [null]', plan(product_ids=[None])), ('product nested', plan(product_ids=[['x']])),
            ('gaps null', plan(gaps=None)), ('plan list', changed(lambda body: body['payload'].update(plan=[]))),
            ('payload null', changed(lambda body: body.update(payload=None)))]
    rows.extend((f'head {value}', changed(lambda body, value=value: body.update(expected_head=json.loads(value))))
                for value in ('2147483648', '-1', '1.0', 'true', '"1"'))
    optional = ('intended_source', 'source_owner', 'listing', 'currency', 'period', 'baseline', 'matching_approach', 'attribution_assumptions')
    rows.extend((f'{field} {blank!r}', plan(**{field: blank})) for field in optional for blank in ('', '   ', '\u3000', '\u0085'))
    rows.extend((f'objective {blank!r}', plan(objective=blank)) for blank in ('', '   ', '\u3000'))
    return rows


def test_e48_e49_e54_e55_e56_e157_e176_lc1_p1_parser_refusals(case):
    before = counts(case['db'])
    for name, body in bad_plans(case):
        status, answer = lc1(case, body)
        assert (status, reason(answer)) == (400, 'invalid_learning_payload'), name
    assert counts(case['db']) == before


def test_e50_e51_e52_e54_e157_e158_lc1_accepted_values_are_stored_as_sent(case):
    accepted = [{'objective': '…'}, {'objective': '🙂'}, {'objective': 'Cafe\u0301'}, {'currency': 'ＵＳＤ'}, {'objective': 'a' * 2000},
                {'product_ids': [f'p{i}' for i in range(50)]}, {'gaps': [f'g{i}' for i in range(20)]}, {'gaps': ['g' * 500]},
                {'objective': '🙂' * 2000}, {'period': None}]
    stored = []
    for change in accepted:
        if 'product_ids' in change:
            continue
        status, answer = lc1(case, plan_body(case['brief_id'], case['shortlist_id'], head=len(stored), **change))
        assert status == 200, (change, answer)
        stored.append(change)
    plans = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/plans?limit=20')[1]['data']['plans']
    for item, change in zip(reversed(plans), stored, strict=True):
        for key, value in change.items():
            assert item['document'][key] == value
    status, answer = lc1(case, plan_body(case['brief_id'], case['shortlist_id'], head=len(stored), product_ids=[f'p{i}' for i in range(50)]))
    assert (status, reason(answer)) == (400, 'measurement_product_scope_invalid')


@pytest.mark.parametrize('raw', [
    '{"request_id": "%s", "expected_head": 0, "payload": {"brief_id": "%s", "shortlist_id": "%s", "plan": {"objective": "a\\u0000b"}}}',
    '{"request_id": "%s", "expected_head": 0, "payload": {"brief_id": "%s", "shortlist_id": "%s", "plan": {"x\\u0000": 1}}}',
    '{"request_id": "%s", "expected_head": 0, "payload": {"brief_id": "%s", "shortlist_id": "%s", "plan": {"objective": "\\ud800"}}}',
])
def test_e53_admission_check(case, raw):
    body = (raw % (uuid.uuid4(), case['brief_id'], case['shortlist_id'])).encode()
    refused(lc1(case, body), 400, 'invalid_request', 'invalid_learning_payload')
    note = json.dumps({'request_id': str(uuid.uuid4()), 'expected_head': 0, 'payload': {'shortlist_id': case['shortlist_id'], 'text': 'x',
                                                                                     'support_ids': []}}).encode()
    note = note.replace(b'"text": "x"', b'"text": "\\ud800"').replace(b'"support_ids": []', b'"support_ids": ["\\u0000"]')
    refused(lc2(case, note), 400, 'invalid_request', 'invalid_learning_payload')
    assert sum(counts(case['db']).values()) == 0


def test_e154_router_first_authority_keys_never_reach_the_parser(case, monkeypatch):
    import smi_review.learning_reads as learning
    calls = []
    original = learning.plan_command
    monkeypatch.setattr(learning, 'plan_command', lambda *args: calls.append(1) or original(*args))
    case['p1'] = P1(case['db'])
    for key in ('actor', 'actor_id', 'workspace', 'workspace_id', 'capabilities', 'correlation_id'):
        for place in ('body', 'payload', 'plan'):
            body = plan_body(case['brief_id'], case['shortlist_id'])
            {'body': body, 'payload': body['payload'], 'plan': body['payload']['plan']}[place][key] = 'x'
            refused(lc1(case, body), 400, 'invalid_request', None)
    assert calls == [] and sum(counts(case['db']).values()) == 0


def test_e155_router_first_refusals(case):
    base = plan_body(case['brief_id'], case['shortlist_id'])
    raw = json.dumps(base)
    bodies = [raw.replace('"expected_head": 0', '"expected_head": ' + '9' * 4301), raw.replace('"expected_head": 0', '"expected_head": 1e400'),
              raw.replace('"expected_head": 0', '"expected_head": -1e400'), raw.replace('"expected_head": 0', '"expected_head": 0, "expected_head": 0'),
              json.dumps({**base, 'payload': {**base['payload'], 'plan': {**base['payload']['plan'], 'deep': json.loads('[' * 33 + ']' * 33)}}}),
              json.dumps({**base, 'request_id': base['request_id'].upper()}), json.dumps({**base, 'request_id': '{' + base['request_id'] + '}'}),
              json.dumps({**base, 'request_id': 'x'}), json.dumps({**base, 'request_id': 5}), json.dumps({**base, 'include_synthetic': False}), '[]']
    for body in bodies:
        refused(lc1(case, body.encode()), 400, 'invalid_request', None)
    status, answer = lc1(case, b'{"x": "' + b'a' * 1_048_577 + b'"}')
    assert (status, reason(answer)) == (413, None)
    refused(case['p1'].post(PLANS.format(case['campaign_id']), base, csrf=()), 403, 'csrf_required', None)
    refused(case['p1'].post(PLANS.format(case['campaign_id']), base, csrf=('wrong',)), 403, 'csrf_required', None)
    assert sum(counts(case['db']).values()) == 0


# LC2.

def test_e57_e61_e62_lc2_notes_are_human_supplied_and_byte_equal(case):
    texts = ['Aster는 좋음', 'Asterの新作', '新作Aster', 'not verified sales lift', '   ' + 'a' * 3997, 'n' * 4000]
    for head, text in enumerate(texts):
        status, answer = lc2(case, note_body(case['shortlist_id'], text, head=head))
        assert status == 200 and answer['data']['status'] == 'recorded' and answer['data']['version'] == head + 1
        assert set(answer['data']) == {'status', 'note_id', 'version'}
    notes = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/notes?limit=20')[1]['data']['notes']
    assert [n['text'] for n in reversed(notes)] == texts and {n['basis'] for n in notes} == {'human_supplied'}


def test_e58_lc2_withdrawn_support_echoes_no_text(case):
    sentinel = 'S30 private note sentinel'
    revoke(case['db'], case['observations']['first'].id, can_display=False)
    body = refused(lc2(case, note_body(case['shortlist_id'], sentinel)), 409, 'conflict', 'decision_note_support_unavailable')
    assert sentinel not in json.dumps(body) and counts(case['db'])['decision_note_revisions'] == 0


def frozen_note_case(campaigns, stack):
    """A confirmed frozen-dataset shortlist whose selection cites claims; returns ``(p1, campaign_id, shortlist_id, claims)``."""
    store = campaigns[0]
    created, view = comparison(campaigns)
    shortlist_id = save(store, view)['shortlist_id']
    reviews(stack)
    claims = sorted({claim['id'] for selected in store.read_shortlist(shortlist_id, HUMAN)['selected'] for claim in selected['evidence']})
    assert len(claims) >= 2
    return P1(stack[0]), created['campaign_id'], shortlist_id, claims


def test_e59_e60_lc2_support_ids(campaigns, stack):
    p1, campaign_id, shortlist_id, claims = frozen_note_case(campaigns, stack)

    def note(text='Human note', support_ids=()):
        return p1.post(NOTES.format(campaign_id), note_body(shortlist_id, text, support_ids=support_ids))
    refused(note(support_ids=[str(uuid.uuid4())]), 400, 'invalid_request', 'invalid_decision_note_support')
    refused(note('n' * 4001))
    refused(note(support_ids=[str(uuid.uuid4()) for _ in range(101)]))
    refused(note(support_ids=[claims[0], claims[0]]))
    refused(note(support_ids=[claims[0].upper()]))
    assert counts(stack[0])['decision_note_revisions'] == 0
    status, answer = note('n' * 4000, support_ids=claims)
    assert (status, answer['data']['status']) == (200, 'recorded')
    item = p1.get(f'/learning/campaigns/{campaign_id}/notes')[1]['data']['notes'][0]
    assert sorted(item['support_ids']) == claims


def test_e164_lc2_reordered_support_ids_is_duplicate(campaigns, stack):
    p1, campaign_id, shortlist_id, claims = frozen_note_case(campaigns, stack)
    body = note_body(shortlist_id, support_ids=claims[:2])
    first = p1.post(NOTES.format(campaign_id), body)[1]['data']
    body['payload']['support_ids'] = list(reversed(claims[:2]))
    assert first['status'] == 'recorded'
    assert p1.post(NOTES.format(campaign_id), body)[1]['data'] == {**first, 'status': 'duplicate'}


def test_e163_e164_lc2_replays(case):
    other, other_shortlist = second_campaign(case)
    body = note_body(case['shortlist_id'])
    note_id = lc2(case, body)[1]['data']['note_id']
    replay = copy.deepcopy(body)
    replay['payload']['shortlist_id'] = other_shortlist
    refused(lc2(case, replay), 409, 'conflict', 'planning_request_conflict')
    assert lc2(case, body)[1]['data'] == {'status': 'duplicate', 'note_id': note_id, 'version': 1}


def test_e166_processing_denial_blocks_new_notes_only(case):
    lc2(case, note_body(case['shortlist_id'], 'Shown note'))
    revoke(case['db'], case['observations']['first'].id, can_process=False)
    refused(lc2(case, head=1), 409, 'conflict', 'decision_note_support_unavailable')
    note = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/notes')[1]['data']['notes'][0]
    assert (note['text'], note['support_state']) == ('Shown note', 'available')


def test_e166_lc1_after_display_revoked_is_proposed(case):
    revoke(case['db'], case['observations']['first'].id, can_display=False)
    assert lc1(case)[1]['data']['status'] == 'proposed'


# LC3.

def test_e63_e70_lc3_export_writes_no_record(case):
    status, answer = lc3(case)
    receipt = answer['data']
    assert status == 200 and receipt['status'] == 'exported' and set(receipt) == {'status', 'packet_id'}
    packet = case['p1'].get(f'/learning/packets/{receipt["packet_id"]}')[1]['data']
    assert packet['records'] == [] and packet['recording_status'] == 'pending'
    assert packet['quality'] == {'technical': 'pending', 'translation_assisted': 'pending', 'japanese_original': 'not_validated',
                                 'marketer_usefulness': 'pending'}
    assert packet['label_counts'] == {'supported': 0, 'unsupported': 0, 'ambiguous': 0, 'not_assessable': 0}
    assert counts(case['db'])['operational_review_records'] == 0


def test_e64_lc3_human_and_frozen_shortlists(case, campaigns):
    human = curate(case['store'], case['shortlist_id'])
    refused(lc3(case, packet_body(human)), 409, 'conflict', 'review_requires_current_kb_recommendation')
    store = campaigns[0]
    created, view = comparison(campaigns)
    frozen = save(store, view)['shortlist_id']
    refused(lc3(case, packet_body(frozen)), 409, 'conflict', 'review_requires_current_kb_recommendation')


def test_e65_lc3_retention_loss_without_packet(case):
    revoke(case['db'], case['observations']['first'].id, can_retain=False)
    refused(lc3(case), 409, 'conflict', 'review_support_unavailable')
    assert counts(case['db'])['operational_review_packets'] == 0


def test_e66_e67_lc3_kinds_and_unknown_results(case):
    from test_assistant import configured, publish
    publish(case['stack'], native_id='answer-account', value='肌の調子は不明。')
    assistant = configured(case['db'])[0]
    answer = assistant.ask('What is known?', HUMAN, request_id='answer')
    status, exported = lc3(case, packet_body(answer['answer_id'], 'answer'))
    assert (status, exported['data']['status']) == (200, 'exported')
    assert set(case['p1'].get(f'/learning/packets/{exported["data"]["packet_id"]}')[1]['frontier']) == {'support', 'knowledge'}
    from smi_monitoring.recent import RecentMonitoring
    from smi_monitoring.semantic import SemanticAlerts
    recent = RecentMonitoring(case['db'])
    recent.migrate()
    SemanticAlerts(recent).migrate()
    for kind, code in (('recommendation', 'shortlist_not_found'), ('answer', 'knowledge_answer_not_found'),
                       ('semantic_alert', 'monitoring_semantic_alert_not_found')):
        refused(lc3(case, packet_body(str(uuid.uuid4()), kind)), 404, 'not_found', code)


def test_e66_lc3_semantic_alert(stack, tmp_path):
    from test_recent_monitoring import OPERATOR
    from test_semantic_alerts import collected, semantic
    recent, window = collected(stack, tmp_path)
    owner = semantic(recent)[0]
    alert = owner.detect(window, OPERATOR, request_id='alert')
    from smi_knowledge import KnowledgeStore
    from smi_campaigns import CampaignStore
    KnowledgeStore(stack[0]).migrate()
    CampaignStore(stack[0]).migrate()
    reviews(stack)
    p1 = P1(stack[0], monitoring_clock=recent.clock)
    status, exported = p1.post(PACKETS, packet_body(alert['alert_id'], 'semantic_alert'))
    assert (status, exported['data'].get('status')) == (200, 'exported'), exported['error']['reason']
    status, packet = p1.get(f'/learning/packets/{exported["data"]["packet_id"]}')
    assert status == 200 and set(packet['frontier']) == {'recent_x'}
    texts = [text for source in packet['data']['sources'] for text in source['texts']]
    assert texts and {(t['field'], t['source_published_at'], t['original_language']) for t in texts} == {('text', None, 'not_recorded')}


def test_e68_lc3_packet_limit_and_old_replay(case):
    body = packet_body(case['shortlist_id'])
    packet_id = lc3(case, body)[1]['data']['packet_id']
    with case['db'].connect() as connection:
        connection.execute('''INSERT INTO operational_review_packets(id,workspace_id,request_id,request_digest,result_kind,result_id,include_synthetic,
                              manifest,exported_by) SELECT gen_random_uuid(),workspace_id,'filler-'||n,request_digest,result_kind,result_id,false,manifest,exported_by
                              FROM operational_review_packets, generate_series(1, 4999) AS n WHERE id=%s''', (packet_id,))
    refused(lc3(case), 409, 'conflict', 'operational_review_packet_limit')
    assert lc3(case, body)[1]['data'] == {'status': 'duplicate', 'packet_id': packet_id}


def test_e69_e151_lc3_parser_refusals(case):
    for payload in ({'result_kind': 'Recommendation', 'result_id': case['shortlist_id']}, {'result_kind': '', 'result_id': case['shortlist_id']},
                    {'result_kind': [], 'result_id': case['shortlist_id']}, {'result_kind': 'recommendation', 'result_id': case['shortlist_id'].upper()},
                    {'result_kind': 'recommendation', 'result_id': case['shortlist_id'], 'include_synthetic': False}):
        refused(lc3(case, {'request_id': str(uuid.uuid4()), 'payload': payload}))
    refused(lc3(case, {'request_id': str(uuid.uuid4()), 'expected_head': 0, 'payload': {'result_kind': 'recommendation', 'result_id': case['shortlist_id']}}))
    assert counts(case['db'])['operational_review_packets'] == 0


def test_e58_lc1_catalog_version_that_the_owner_refuses(case):
    with case['db'].connect() as connection:
        connection.execute('''UPDATE knowledge_catalogs SET document=jsonb_set(document,'{version}','"v2"')''')
    refused(lc1(case, plan_body(case['brief_id'], case['shortlist_id'])), 409, 'conflict', 'learning_state_unreadable')
    assert counts(case['db'])['measurement_plan_revisions'] == 0


def test_e88_e161_e168_lc3_replays(case):
    body = packet_body(case['shortlist_id'])
    packet_id = lc3(case, body)[1]['data']['packet_id']
    for payload in ({'result_kind': 'recommendation', 'result_id': str(uuid.uuid4())}, {'result_kind': 'answer', 'result_id': case['shortlist_id']}):
        refused(lc3(case, {**body, 'payload': payload}), 409, 'conflict', 'review_request_conflict')
    reviews(case['stack']).record(packet_id, review_body(case, packet_id), HUMAN, request_id='review')
    with case['db'].connect() as connection:
        connection.execute('''UPDATE operational_review_packets SET exported_at='infinity', manifest=jsonb_set(manifest,'{membership}','"x"')''')
        connection.execute('''UPDATE operational_review_records SET recorded_at='-infinity', attribution=jsonb_set(attribution,'{reviewed_item_ids}','{}')''')
        connection.execute('UPDATE shortlist_revisions SET selection_summary=%s WHERE id=%s', ('"damaged"', case['shortlist_id']))
    assert lc3(case, body)[1]['data'] == {'status': 'duplicate', 'packet_id': packet_id}


def test_e89_lc3_new_export_does_not_read_an_old_damaged_manifest(case):
    lc3(case)
    with case['db'].connect() as connection:
        connection.execute('''UPDATE operational_review_packets SET manifest=jsonb_set(manifest,'{membership}','"x"')''')
    assert lc3(case)[1]['data']['status'] == 'exported'


def review_body(case, packet_id):
    from test_operational_reviews import review
    return review(reviews(case['stack']).read(packet_id, HUMAN))


# Request rule.

def test_e40_e159_one_request_id_names_one_command_on_one_target(case):
    other, other_shortlist = second_campaign(case)
    rid = str(uuid.uuid4())
    lc1(case, plan_body(case['brief_id'], case['shortlist_id'], request_id=rid))
    refused(lc2(case, note_body(case['shortlist_id'], request_id=rid)), 409, 'conflict', 'learning_request_conflict')
    refused(lc3(case, packet_body(case['shortlist_id'], request_id=rid)), 409, 'conflict', 'learning_request_conflict')
    refused(lc1(case, plan_body(other['brief_id'], other_shortlist, request_id=rid), campaign_id=other['campaign_id']), 409, 'conflict',
            'learning_request_conflict')
    note_rid = str(uuid.uuid4())
    lc2(case, note_body(case['shortlist_id'], request_id=note_rid))
    refused(lc3(case, packet_body(case['shortlist_id'], request_id=note_rid)), 409, 'conflict', 'learning_request_conflict')
    packet_rid = str(uuid.uuid4())
    lc3(case, packet_body(case['shortlist_id'], request_id=packet_rid))
    refused(lc1(case, plan_body(case['brief_id'], case['shortlist_id'], head=1, request_id=packet_rid)), 409, 'conflict', 'learning_request_conflict')
    assert counts(case['db'])['measurement_plan_revisions'] == 1 and counts(case['db'])['decision_note_revisions'] == 1


def test_e160_check_order_with_a_held_request_id(case):
    rid = str(uuid.uuid4())
    lc2(case, note_body(case['shortlist_id'], request_id=rid))
    refused(lc1(case, plan_body(case['brief_id'], case['shortlist_id'], head=5, request_id=rid)), 409, 'conflict', 'learning_request_conflict')
    refused(lc3(case, packet_body(str(uuid.uuid4()), request_id=rid)), 404, 'not_found', 'shortlist_not_found')
    case['p1'].app.actor = ActorContext('local', 'local-marketer', 'automation')
    refused(lc3(case, packet_body(case['shortlist_id'], request_id=rid)), 503, 'configuration_required', 'human_action_required')


def test_e141_automation_server_actor_writes_nothing(case):
    case['p1'].app.actor = ActorContext('local', 'local-rule-preparation', 'automation')
    for answer in (lc1(case), lc2(case), lc3(case)):
        body = refused(answer, 503, 'configuration_required', 'human_action_required')
        assert body['error']['retry_kind'] == 'configuration-required'
    assert sum(counts(case['db']).values()) == 0


def test_e165_replay_by_another_actor_id(case):
    bodies = (plan_body(case['brief_id'], case['shortlist_id']), note_body(case['shortlist_id']), packet_body(case['shortlist_id']))
    lc1(case, bodies[0])
    lc2(case, bodies[1])
    lc3(case, bodies[2])
    case['p1'] = P1(case['db'], actor_id='another-marketer')
    refused(lc1(case, bodies[0]), 409, 'conflict', 'planning_request_conflict')
    refused(lc2(case, bodies[1]), 409, 'conflict', 'planning_request_conflict')
    refused(lc3(case, bodies[2]), 409, 'conflict', 'review_request_conflict')


def test_e150_refusals_change_no_head(case):
    for _, body in bad_plans(case)[:5]:
        lc1(case, body)
    lc2(case, note_body(case['shortlist_id'], ''))
    lc3(case, {'request_id': str(uuid.uuid4()), 'payload': {}})
    data = case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}')[1]['data']
    assert (data['plan_head'], data['note_head'], data['shortlists'][0]['packet_count']) == (0, 0, 0)
    assert sum(counts(case['db']).values()) == 0


# Concurrency.

def concurrently(*calls):
    barrier = threading.Barrier(len(calls))

    def run(call):
        barrier.wait()
        return call()
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return list(pool.map(run, calls))


def test_e42_e43_concurrent_first_requests_write_one_revision(case):
    plans = concurrently(*(lambda: lc1(case) for _ in range(2)))
    assert sorted(status for status, _ in plans) == [200, 409]
    assert {reason(body) for status, body in plans if status == 409} == {'measurement_plan_version_conflict'}
    notes = concurrently(*(lambda: lc2(case, note_body(case['shortlist_id'], 'Equal text')) for _ in range(2)))
    assert sorted(status for status, _ in notes) == [200, 409]
    assert {reason(body) for status, body in notes if status == 409} == {'decision_note_version_conflict'}
    assert counts(case['db'])['measurement_plan_revisions'] == 1 and counts(case['db'])['decision_note_revisions'] == 1


def test_e44_concurrent_exports_with_one_request_id(case):
    body = packet_body(case['shortlist_id'])
    answers = concurrently(lambda: lc3(case, body), lambda: lc3(case, body))
    assert sorted(answer['data']['status'] for _, answer in answers) == ['duplicate', 'exported']
    assert counts(case['db'])['operational_review_packets'] == 1


def test_e159_concurrent_pairs_with_one_request_id(case):
    other, other_shortlist = second_campaign(case)
    pairs = [
        (lambda rid: lc1(case, plan_body(case['brief_id'], case['shortlist_id'], request_id=rid)),
         lambda rid: lc2(case, note_body(case['shortlist_id'], request_id=rid))),
        (lambda rid: lc1(case, plan_body(case['brief_id'], case['shortlist_id'], head=counts(case['db'])['measurement_plan_revisions'], request_id=rid)),
         lambda rid: lc1(case, plan_body(other['brief_id'], other_shortlist, request_id=rid), campaign_id=other['campaign_id'])),
        (lambda rid: lc2(case, note_body(case['shortlist_id'], head=counts(case['db'])['decision_note_revisions'], request_id=rid)),
         lambda rid: lc3(case, packet_body(case['shortlist_id'], request_id=rid))),
    ]
    for first, second in pairs:
        heads = ('measurement_plan_revisions', 'decision_note_revisions', 'operational_review_packets')
        before = sum(counts(case['db'])[table] for table in heads)
        rid = str(uuid.uuid4())
        answers = concurrently(lambda first=first, rid=rid: first(rid), lambda second=second, rid=rid: second(rid))
        statuses = sorted(status for status, _ in answers)
        assert statuses[1] == 409 and any(reason(body) == 'learning_request_conflict' for _, body in answers), [(st, reason(b)) for st, b in answers]
        assert sum(counts(case['db'])[table] for table in heads) - before == 1


def test_planning_owner_guard_keeps_python_callers(case):
    """E142: the guard is optional; a Python caller without it keeps the installed results."""
    planning = CampaignPlanning(case['db'])
    plan = MeasurementPlan('Measure orders', 'Orders matched', (), ('Gap',))
    assert planning.save_plan(case['campaign_id'], case['brief_id'], case['shortlist_id'], plan, HUMAN, expected_version=0, request_id='py')['status'] == 'proposed'
    assert planning.add_note(case['campaign_id'], case['shortlist_id'], DecisionNote('Python note'), HUMAN, expected_version=0,
                             request_id='py')['status'] == 'recorded'


def test_lc2_and_lr3_on_a_frozen_knowledge_run_answer_after_a_revoke(campaigns, stack, monkeypatch):
    """A revoke makes the support read of PO1 and PO2 purge the source copy in the owner transaction. A shortlist read
    in that transaction reaches the frozen knowledge run, whose reads open their own connections and wait for that purge.

    The shortlist read must come before the locking transaction. Every connection here has a 5 s lock timeout, so a wait
    becomes a 503 and not a hang.
    """
    from smi_ingestion.db import Database
    from psycopg import sql as pg_sql
    p1, campaign_id, shortlist_id, _ = frozen_note_case(campaigns, stack)
    connect = Database.connect

    def bounded(self):
        connection = connect(self)
        connection.execute(pg_sql.SQL("SET lock_timeout = '5s'"))
        return connection
    monkeypatch.setattr(Database, 'connect', bounded)
    status, answer = p1.post(NOTES.format(campaign_id), note_body(shortlist_id, 'Before the revoke'))
    assert (status, answer['data']['status']) == (200, 'recorded')
    observation_id = campaigns[0].shortlist_support(shortlist_id, HUMAN)['dependencies'][0]['observation_id']
    revoke(stack[0], observation_id, revoked=True)
    status, notes = p1.get(f'/learning/campaigns/{campaign_id}/notes')
    assert status == 200, notes.get('error')
    assert notes['data']['notes'][0]['support_state'] == 'unavailable' and notes['data']['notes'][0]['text'] is None
    status, refused = p1.post(NOTES.format(campaign_id), note_body(shortlist_id, 'After the revoke', head=1))
    assert (status, refused['error']['reason']) == (409, 'decision_note_support_unavailable')
