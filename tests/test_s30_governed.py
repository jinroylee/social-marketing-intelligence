"""S30 governed reads LR3 (notes) and LR5 (packet preview), withdrawal and KR/JP evaluation cases (AC5, AC9, AC10, AC21).

Real owners write every row; a source policy changes through the stored policy column (the seam of the planning and
campaign tests). The KR/JP packets come from an evidence import with several posts in one observation, a knowledge
publication, a current-KB comparison, ``CampaignStore.recommend`` and LC3; reviews are recorded through the CLI.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import unicodedata
import uuid
from datetime import datetime, timedelta, UTC
from pathlib import Path

import pytest
from psycopg import sql

from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
from smi_review.api.contracts import ApiRead, encoded
from smi_review.decisions import reply
from smi_review.learning_reads import SHAPES, packet_data

from s30_support import HUMAN, MARKER, UNREADABLE_TIMES, Statements, build, current, note_body, packet_body, recommend, reviews, revoke
from test_campaigns import campaigns as campaigns_fixture
from test_operational_reviews import review

campaigns = campaigns_fixture

ROOT = Path(__file__).parents[1]
KR, JP = '쿠션 리필만 샀어요', 'ケースだけ買い替えた'
KR_NEGATIVE, JP_NEGATIVE = '배송이 너무 늦었어요', '配送が遅すぎた'


@pytest.fixture
def case(stack):
    return build(stack)


def notes(case, query=''):
    return case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/notes{query}')


def add_note(case, text='Human note', head=0, shortlist_id=None):
    status, body = case['p1'].post(f'/learning/campaigns/{case["campaign_id"]}/notes', note_body(shortlist_id or case['shortlist_id'], text, head=head))
    assert status == 200, body
    return body['data']


def export(case, result_id=None):
    status, body = case['p1'].post('/learning/packets', packet_body(result_id or case['shortlist_id']))
    assert status == 200, body
    return body['data']['packet_id']


def preview(case, packet_id):
    return case['p1'].get(f'/learning/packets/{packet_id}')


# LR3.

def test_e26_lr3_governed_frontier_keys(case):
    add_note(case)
    status, body = notes(case)
    assert status == 200 and body['content_state'] == 'governed'
    assert list(body['frontier']) == [f'shortlist:{case["shortlist_id"]}']
    assert all(isinstance(value, str) and value for value in body['frontier'][f'shortlist:{case["shortlist_id"]}'].values())
    item = body['data']['notes'][0]
    assert set(item) == {'note_id', 'version', 'shortlist_id', 'basis', 'support_state', 'text', 'support_ids', 'recorded_by', 'recorded_at'}
    assert (item['basis'], item['support_state'], item['text']) == ('human_supplied', 'available', 'Human note')


def test_e27_lr3_display_revoked_keeps_safe_attribution(case):
    written = add_note(case)
    revoke(case['db'], case['observations']['first'].id, can_display=False)
    status, body = notes(case)
    item = body['data']['notes'][0]
    assert status == 200 and body['content_state'] == 'governed'
    assert (item['support_state'], item['text']) == ('unavailable', None)
    assert (item['note_id'], item['recorded_by'], item['support_ids']) == (written['note_id'], 'local-marketer', [])
    assert item['recorded_at'] != MARKER


def test_e28_lr3_retention_loss_purges_the_stored_text(case):
    add_note(case)
    revoke(case['db'], case['observations']['first'].id, can_retain=False)
    assert notes(case)[1]['data']['notes'][0]['text'] is None
    with case['db'].connect() as connection:
        assert connection.execute('SELECT text FROM decision_note_revisions').fetchone()['text'] is None
    revoke(case['db'], case['observations']['first'].id, can_retain=True)
    assert notes(case)[1]['data']['notes'][0]['text'] is None


def test_e29_lr3_superseded_derivation_requires_review(case):
    add_note(case)
    observation = case['observations']['first']
    key = ExternalKey('test', 'public', 'content', 'first-post-0')
    CanonicalWriter(case['db']).apply(observation.id, NormalizedBatch((key,), (FieldCandidate(key, 'caption', 'removed', None, '$.posts[0].caption'),), ()),
                                      'correction:v2')
    item = notes(case)[1]['data']['notes'][0]
    assert (item['support_state'], item['text']) == ('review_required', None)


def test_e30_lr3_broken_owner_metadata_is_withheld(case, monkeypatch):
    from smi_campaigns import reads
    add_note(case)
    original = reads.shortlist_owners

    def broken(*args, **options):
        owners = original(*args, **options)
        name = next(iter(owners))
        return {**owners, name: {**owners[name], 'expiries': [owners[name]['checked_at']]}}
    monkeypatch.setattr(reads, 'shortlist_owners', broken)
    status, body = notes(case)
    assert status == 200 and body['content_state'] == 'withheld'
    assert body['data'] == {'selection': {'kind': 'learning_notes', 'campaign_id': case['campaign_id']}, 'reason': 'unavailable'}
    monkeypatch.setattr(reads, 'shortlist_owners', lambda *args, **options: {'campaigns': {'checked_at': datetime(2026, 1, 1), 'frontier': 'x', 'expiries': []}})
    assert notes(case)[1]['content_state'] == 'withheld'


def test_e31_lr3_pages_are_governed_by_their_own_shortlists(case):
    second = recommend(case['store'], case['campaign'], request_id='second', expected_shortlist_version=1)
    third = recommend(case['store'], case['campaign'], request_id='third', expected_shortlist_version=2)
    order = [case['shortlist_id']] * 10 + [second] * 10 + [third] * 5
    for head, shortlist_id in enumerate(order):
        add_note(case, f'Note {head + 1}', head, shortlist_id)
    pages, cursor = [], None
    while True:
        body = notes(case, '?limit=10' + (f'&cursor={cursor}' if cursor else ''))[1]
        pages.append(body)
        cursor = body['data']['next_cursor']
        if cursor is None:
            break
    assert [len(page['data']['notes']) for page in pages] == [10, 10, 5]
    assert [n['version'] for page in pages for n in page['data']['notes']] == list(range(25, 0, -1))
    for page in pages:
        assert page['content_state'] == 'governed' and page['data']['note_count'] == 25
        assert set(page['frontier']) == {f'shortlist:{n["shortlist_id"]}' for n in page['data']['notes']}


def test_e32_lr3_large_notes_fit_one_reply(case):
    for head in range(10):
        add_note(case, f'{head}' + '\x01' * 3999, head)
    status, body = notes(case, '?limit=10')
    raw = json.dumps(body).encode()
    assert status == 200 and len(raw) <= 1_048_576 and len(body['data']['notes']) >= 1
    if len(body['data']['notes']) < 10:
        assert body['data']['next_cursor'] == str(body['data']['notes'][-1]['version'])


@pytest.mark.parametrize('time', UNREADABLE_TIMES)
def test_e33_lr3_damaged_time(case, time):
    add_note(case)
    with case['db'].connect() as connection:
        connection.execute('UPDATE decision_note_revisions SET recorded_at=%s', (time,))
    status, body = notes(case)
    assert status == 200 and body['data']['notes'][0]['recorded_at'] == MARKER


def test_e33_lr3_support_ids_of_a_removed_claim_stay_as_stored(campaigns, stack):
    from s30_support import P1
    from test_campaigns import DATASET, comparison, save
    store = campaigns[0]
    created, view = comparison(campaigns)
    shortlist_id = save(store, view)['shortlist_id']
    reviews(stack)
    claims = sorted({claim['id'] for selected in store.read_shortlist(shortlist_id, HUMAN)['selected'] for claim in selected['evidence']})
    p1 = P1(stack[0])
    assert p1.post(f'/learning/campaigns/{created["campaign_id"]}/notes', note_body(shortlist_id, support_ids=claims))[0] == 200
    member = store.evidence.read(DATASET, HUMAN)['members'][0]
    caption = next(a for a in member['assertions'] if a['field'] == 'caption')
    key = ExternalKey(caption['platform'], caption['namespace'], caption['kind'], caption['native_id'])
    CanonicalWriter(store.db).apply(member['observation_id'], NormalizedBatch((key,), (FieldCandidate(key, 'caption', 'removed', None, '$.caption'),), ()),
                                    'correction:v2')
    item = p1.get(f'/learning/campaigns/{created["campaign_id"]}/notes')[1]['data']['notes'][0]
    assert sorted(item['support_ids']) == claims and item['text'] is None


def test_e178_lr3_shortlist_without_support(stack):
    store, campaign, shortlist_id, _ = current(stack, {})
    reviews(stack)
    from s30_support import P1
    p1 = P1(stack[0])
    p1.post(f'/learning/campaigns/{campaign["campaign_id"]}/notes', note_body(shortlist_id, 'Empty shortlist note'))
    status, body = p1.get(f'/learning/campaigns/{campaign["campaign_id"]}/notes')
    assert status == 200 and body['content_state'] == 'governed'
    assert body['frontier'] == {f'shortlist:{shortlist_id}': {'support': 'none'}}
    assert (body['data']['notes'][0]['support_state'], body['data']['notes'][0]['text']) == ('available', 'Empty shortlist note')


# LR5.

def test_e66_e81_e185_lr5_recommendation_envelope(case):
    packet_id = export(case)
    status, body = preview(case, packet_id)
    data = body['data']
    assert status == 200 and body['content_state'] == 'governed' and set(body['frontier']) == {'support', 'knowledge'}
    assert set(data) == {'packet_id', 'rubric', 'result_kind', 'result_id', 'exported_by', 'exported_at', 'available', 'recording_status',
                         'membership', 'membership_count', 'membership_truncated', 'denominators', 'quality', 'label_counts', 'records',
                         'record_count', 'records_truncated', 'review_items', 'review_item_count', 'review_items_truncated', 'sources',
                         'source_count', 'sources_truncated', 'submission', 'truncated_fields'}
    texts = [text for source in data['sources'] for text in source['texts']]
    assert {t['original_language'] for t in texts} == {'not_recorded'} and data['submission'] == 'operator_tool'
    assert {t['field'] for t in texts} <= {'caption', 'text', 'bio', 'display_name', 'handle'}
    assert {t['original_text'] for t in texts} >= {'Aster cushion review', 'Second account post'}
    assert data['membership_count'] == 2 == data['denominators']['selected'] and data['review_items'] is None


def test_e71_e72_e73_e74_lr5_after_cli_style_records(case):
    owner = reviews(case['stack'])
    packet_id = export(case)
    packet = owner.read(packet_id, HUMAN)
    body = review(packet)
    body['items'][0]['label'], body['items'][1]['label'] = 'ambiguous', 'unsupported'
    body['items'][1]['translator'] = {'actor_id': HUMAN.actor_id, 'kind': 'human', 'method_version': 'human-translation-v1', 'model_version': None}
    owner.record(packet_id, body, HUMAN, request_id='review')
    data = preview(case, packet_id)[1]['data']
    assert data['label_counts'] == {'supported': 0, 'unsupported': 1, 'ambiguous': 1, 'not_assessable': 0}
    assert data['denominators'] == {'selected': 2, 'submitted': 2, 'countable': 2, 'unavailable': 0}
    assert data['quality']['translation_assisted'] == 'recorded' and data['quality']['japanese_original'] == 'not_validated'
    assert data['record_count'] == 1 and data['records'][0]['reviewer'] == HUMAN.actor_id and data['records'][0]['reviewed_item_count'] == 2
    assert {t['kind'] for t in data['records'][0]['translators']} == {'human', 'automation'}
    assert all(set(t) == {'kind', 'actor_id', 'method_version', 'model_version'} for t in data['records'][0]['translators'])
    assert [item['label'] for item in data['review_items']] == ['ambiguous', 'unsupported'] and data['review_item_count'] == 2
    partial = review(packet)
    partial['items'] = partial['items'][:1]
    partial['items'][0]['material_error'], partial['items'][0]['error'] = True, 'Wrong product.'
    owner.record(packet_id, partial, HUMAN, request_id='partial')
    data = preview(case, packet_id)[1]['data']
    assert data['quality']['translation_assisted'] == 'failed' and data['records'][0]['version'] == 2
    corrected = review(packet)
    corrected['items'] = corrected['items'][:1]
    owner.record(packet_id, corrected, HUMAN, request_id='corrected')
    data = preview(case, packet_id)[1]['data']
    assert data['quality']['translation_assisted'] == 'pending' and data['denominators']['submitted'] == 1
    assert 'passed' not in json.dumps(data['quality'])


def test_e82_e83_lr5_withdrawal_keeps_safe_attribution(case):
    owner = reviews(case['stack'])
    packet_id = export(case)
    owner.record(packet_id, review(owner.read(packet_id, HUMAN)), HUMAN, request_id='review')
    first = case['observations']['first'].id
    revoke(case['db'], first, can_display=False)
    status, body = preview(case, packet_id)
    data = body['data']
    assert status == 200 and body['content_state'] == 'governed'
    assert data['review_items'] is None and data['recording_status'] == 'support_unavailable'
    assert [s['texts'] for s in data['sources'] if s['observation_id'] == first] == [[]]
    assert (data['exported_by'], data['records'][0]['reviewer'], data['records'][0]['version']) == ('local-marketer', HUMAN.actor_id, 1)
    revoke(case['db'], first, can_display=True, can_retain=False)
    data = preview(case, packet_id)[1]['data']
    assert data['records'][0]['purged'] is True and data['review_items'] is None
    revoke(case['db'], first, can_retain=True)
    with case['db'].connect() as connection:
        assert connection.execute('SELECT body FROM operational_review_records').fetchone()['body'] is None
    assert preview(case, packet_id)[1]['data']['records'][0]['purged'] is True


def test_e84_lr5_and_lr3_never_withheld_for_the_process_clock(case):
    add_note(case)
    packet_id = export(case)
    for offset in (timedelta(milliseconds=10), timedelta(seconds=1), timedelta(seconds=-1)):
        case['p1'].app.api.clock = lambda offset=offset: datetime.now(UTC) - offset
        for status, body in (notes(case), preview(case, packet_id)):
            assert status == 200 and body['content_state'] == 'governed' and body['data']


def test_e86_lr5_damaged_record(case):
    owner = reviews(case['stack'])
    packet_id = export(case)
    owner.record(packet_id, review(owner.read(packet_id, HUMAN)), HUMAN, request_id='review')
    with case['db'].connect() as connection:
        connection.execute('''UPDATE operational_review_records SET attribution=jsonb_set(attribution,'{reviewed_item_ids}','{}'),
                              body=jsonb_set(body,'{items}','5'), recorded_at='infinity' ''')
    status, body = preview(case, packet_id)
    data = body['data']
    assert status == 200 and data['denominators']['submitted'] == MARKER and data['records'][0]['recorded_at'] == MARKER
    assert data['records'][0]['reviewed_item_count'] == MARKER


@pytest.mark.parametrize('time', UNREADABLE_TIMES)
def test_e86_lr5_times_that_the_driver_cannot_decode(case, time):
    owner = reviews(case['stack'])
    request = packet_body(case['shortlist_id'])
    packet_id = case['p1'].post('/learning/packets', request)[1]['data']['packet_id']
    owner.record(packet_id, review(owner.read(packet_id, HUMAN)), HUMAN, request_id='review')
    with case['db'].connect() as connection:
        connection.execute('UPDATE operational_review_packets SET exported_at=%s', (time,))
        connection.execute('UPDATE operational_review_records SET recorded_at=%s', (time,))
    status, body = preview(case, packet_id)
    assert status == 200 and body['data']['exported_at'] == MARKER and body['data']['records'][0]['recorded_at'] == MARKER
    status, body = case['p1'].post('/learning/packets', request)
    assert status == 200 and body['data'] == {'status': 'duplicate', 'packet_id': packet_id}
    found = owner.read(packet_id, HUMAN)
    assert found['exported_at'] == found['records'][0]['recorded_at'] == {'state': 'unreadable', 'code': 'operational_review_state_unreadable'}


def change_review(case, column, change):
    """Change one stored JSON column of the one review record."""
    with case['db'].connect() as connection:
        value = connection.execute('SELECT body,attribution FROM operational_review_records').fetchone()[column]
        change(value)
        connection.execute(sql.SQL('UPDATE operational_review_records SET {}=%s::jsonb').format(sql.Identifier(column)), (json.dumps(value),))


def recorded(case):
    owner = reviews(case['stack'])
    packet_id = export(case)
    owner.record(packet_id, review(owner.read(packet_id, HUMAN)), HUMAN, request_id='review')
    return packet_id


BODY_DAMAGE = {
    'no marketer_usefulness': lambda body: body.pop('marketer_usefulness'),
    'no correction of a material error': lambda body: (body['items'][0].update(material_error=True, error='Wrong'), body['items'][0].pop('correction')),
    'item_id null': lambda body: body['items'][0].update(item_id=None),
    'translation 999': lambda body: body['items'][0].update(translation=999),
    'translator 999': lambda body: body['items'][0].update(translator=999),
    'translator kind': lambda body: body['items'][0]['translator'].update(kind=['human']),
    'label []': lambda body: body['items'][0].update(label=[]),
    'ambiguity []': lambda body: body['items'][0].update(ambiguity=[]),
    'error {}': lambda body: body['items'][0].update(error={}),
    'one member two times': lambda body: body['items'].__setitem__(1, body['items'][0]),
    'a foreign member': lambda body: body['items'][0].update(item_id=str(uuid.uuid4())),
    'reviewer []': lambda body: body.update(reviewer=[]),
    'usefulness rationale 5': lambda body: body.update(marketer_usefulness={'useful': True, 'rationale': 5, 'task_seconds': 1, 'inspected_posts': 1}),
}


@pytest.mark.parametrize('damage', BODY_DAMAGE)
def test_e86_lr5_review_shapes_that_no_producer_writes(case, damage):
    packet_id = recorded(case)
    change_review(case, 'body', BODY_DAMAGE[damage])
    status, body = preview(case, packet_id)
    assert status == 200 and body['content_state'] == 'governed'
    data = body['data']
    assert data['review_items'] == MARKER and data['review_item_count'] == MARKER
    assert data['quality']['translation_assisted'] == MARKER and data['quality']['marketer_usefulness'] == MARKER
    assert data['label_counts'] == dict.fromkeys(('supported', 'unsupported', 'ambiguous', 'not_assessable'), MARKER)
    assert data['records'][0]['reviewed_item_count'] == 2 and data['denominators']['submitted'] == 2


ATTRIBUTION_DAMAGE = {
    'reviewer []': ('reviewer', []), 'reviewed_at 100': ('reviewed_at', 100), 'method_version {}': ('method_version', {}),
    'translators 7': ('translators', 7), 'translators [7]': ('translators', [7]), 'reviewed_item_ids [null]': ('reviewed_item_ids', [None]),
}


@pytest.mark.parametrize('damage', ATTRIBUTION_DAMAGE)
def test_e86_lr5_attribution_values_that_no_producer_writes(case, damage):
    packet_id = recorded(case)
    before = preview(case, packet_id)[1]['data']
    key, value = ATTRIBUTION_DAMAGE[damage]
    change_review(case, 'attribution', lambda attribution: attribution.update({key: value}))
    status, body = preview(case, packet_id)
    data, name = body['data'], 'reviewed_item_count' if key == 'reviewed_item_ids' else key
    assert status == 200 and data['records'] == [{**before['records'][0], name: MARKER}]
    assert data['denominators'] == {**before['denominators'], **({'submitted': MARKER} if key == 'reviewed_item_ids' else {})}
    assert data['review_items'] == before['review_items'] and data['quality'] == before['quality']


def test_e86_lr5_reviewed_ids_that_name_one_member_two_times_or_a_foreign_member(case):
    packet_id = recorded(case)
    for change in (lambda a: a.update(reviewed_item_ids=[a['reviewed_item_ids'][0]] * 2), lambda a: a.update(reviewed_item_ids=[str(uuid.uuid4())])):
        change_review(case, 'attribution', change)
        data = preview(case, packet_id)[1]['data']
        assert data['records'][0]['reviewed_item_count'] == MARKER and data['denominators']['submitted'] == MARKER


def test_e86_a_valid_partial_review_stays_pending_and_a_valid_full_review_stays_recorded(case):
    owner = reviews(case['stack'])
    packet_id = export(case)
    full = review(owner.read(packet_id, HUMAN))
    owner.record(packet_id, {**full, 'items': full['items'][:1]}, HUMAN, request_id='partial')
    data = preview(case, packet_id)[1]['data']
    assert data['quality']['translation_assisted'] == 'pending' and data['denominators']['submitted'] == 1 and data['review_item_count'] == 1
    owner.record(packet_id, full, HUMAN, request_id='full')
    data = preview(case, packet_id)[1]['data']
    assert data['quality']['translation_assisted'] == 'recorded' and data['denominators']['submitted'] == 2
    assert owner.read(packet_id, HUMAN)['review'] == full


def test_e85_lr5_damaged_manifest(case):
    packet_id = export(case)
    with case['db'].connect() as connection:
        connection.execute('''UPDATE operational_review_packets SET manifest=jsonb_set(manifest,'{membership}','"x"')''')
    status, body = preview(case, packet_id)
    assert status == 200 and body['data']['membership'] == MARKER and body['data']['membership_count'] == MARKER


def test_e177_lr5_broken_owner_metadata_is_withheld(case, monkeypatch):
    packet_id = export(case)
    monkeypatch.setattr('smi_review.quality.store.OperationalReviews._owners',
                        lambda *args, **options: {'support': {'checked_at': datetime(2026, 1, 1), 'frontier': 'x', 'expiries': []}})
    status, body = preview(case, packet_id)
    assert status == 200 and body['content_state'] == 'withheld'
    assert body['data'] == {'selection': {'kind': 'learning_packet', 'packet_id': packet_id}, 'reason': 'unavailable'}


def test_e151_lr5_synthetic_and_unknown_packets(case):
    synthetic = reviews(case['stack']).export('recommendation', case['shortlist_id'], HUMAN, request_id='synthetic', include_synthetic=True)
    for packet_id, code in ((synthetic['packet_id'], 'synthetic_evidence_excluded'), (str(uuid.uuid4()), 'operational_review_not_found'),
                            ('not-a-uuid', 'operational_review_not_found')):
        status, body = preview(case, packet_id)
        assert (status, body['error']['code'], body['error']['reason']) == (404, 'not_found', code)


def test_e149_lr3_lr5_write_only_installed_purges(case, monkeypatch):
    add_note(case)
    packet_id = export(case)
    log = Statements(monkeypatch)
    notes(case)
    preview(case, packet_id)
    assert log.texts and not [text for text in log.writes() if text.lstrip().upper().startswith('INSERT')]


# The LR5 envelope at its bounds (adapter units over a real preview packet, scaled up).

def scaled(case, members=0, sources=0, records=0, items=0, text=None, item_text=None):
    packet = copy.deepcopy(reviews(case['stack']).preview(export(case), HUMAN)['packet'])
    if members:
        packet['membership'] = [str(uuid.uuid4()) for _ in range(members)]
    if sources:
        template = packet['sources'][0]
        packet['sources'] = [{**copy.deepcopy(template), 'observation_id': str(uuid.uuid4())} for _ in range(sources)]
    if text is not None:
        for source in packet['sources']:
            for entry in source['texts']:
                entry['original_text'] = text
    if records:
        packet['records'] = [{'record_id': str(uuid.uuid4()), 'version': index + 1, 'attribution': {'reviewer': 'r', 'reviewed_at': None,
                              'method_version': 'm', 'reviewed_item_ids': [], 'translators': []}, 'recorded_at': '2026-12-01T00:00:00+00:00',
                              'purged': False} for index in range(records)]
    if items:
        packet['review'] = {'items': [{'item_id': str(uuid.uuid4()), 'label': 'ambiguous', 'translation': 't', 'translator': None, 'ambiguity': None,
                                       'material_error': True, 'error': item_text, 'correction': item_text} for _ in range(items)]}
    return packet


def test_e79_capped_lists(case):
    data = packet_data(scaled(case, members=201, sources=101))
    assert (len(data['membership']), data['membership_count'], data['membership_truncated']) == (200, 201, True)
    assert (len(data['sources']), data['source_count'], data['sources_truncated']) == (100, 101, True)


def test_e78_e80_e184_cut_and_reply_budget(case):
    data = packet_data(scaled(case, text='\x01' * 2001))
    assert all(len(t['original_text']) == 2000 for s in data['sources'] for t in s['texts'])
    assert data['truncated_fields'] == sorted(f'sources[{i}].texts[{j}].original_text' for i, s in enumerate(data['sources']) for j in range(len(s['texts'])))
    big = packet_data(scaled(case, sources=101, records=50, items=23, text='\x01' * 2000, item_text='\x01' * 16000))
    assert big['review_item_count'] == 23 and {'review_items[0].error', 'review_items[0].correction'} <= set(big['truncated_fields'])
    fitted = reply.bounded(ApiRead(big, content_state='governed', frontier={'support': 'x' * 64, 'knowledge': 'none'}), SHAPES['packet'])
    assert len(encoded(fitted.data)) <= 1_048_576 - 4096
    assert fitted.data['source_count'] == 101 and fitted.data['sources_truncated'] is True


def test_e78_ambiguity_is_not_a_cut_field(case):
    packet = scaled(case, items=1, item_text='e' * 2001)
    packet['review']['items'][0].update(ambiguity='a' * 2001, translation='t' * 2001)
    data = packet_data(packet)
    item = data['review_items'][0]
    assert item['ambiguity'] == 'a' * 2001
    assert (len(item['translation']), len(item['error']), len(item['correction'])) == (2000, 2000, 2000)
    assert data['truncated_fields'] == [f'review_items[0].{name}' for name in ('correction', 'error', 'translation')]


def test_e75_e76_e77_original_text_is_unchanged(case):
    for text in ('\u1112\u1161\u11ab', 'ＣＵＳＨＩＯＮ ｸｯｼｮﾝ', '쿠', '肌'):
        data = packet_data(scaled(case, text=text))
        assert {t['original_text'] for s in data['sources'] for t in s['texts']} == {text} and data['truncated_fields'] == []


# AC21: KR and JP evaluation cases.

def cli(stack, *arguments):
    command = [sys.executable, str(ROOT / 'tools/operational_quality.py'), '--schema', stack[0].schema, '--actor', HUMAN.actor_id, *arguments]
    return json.loads(subprocess.check_output(command, text=True, env={**os.environ, 'SMI_DATABASE_URL': stack[0].dsn}))


@pytest.mark.parametrize(('ambiguous', 'negative'), [(KR, KR_NEGATIVE), (JP, JP_NEGATIVE)])
def test_e136_e137_e138_e180_kr_jp_packets(stack, tmp_path, ambiguous, negative):
    nfd = unicodedata.normalize('NFD', ambiguous)
    accounts = {'one': (ambiguous, nfd), 'two': (f'{ambiguous} 다시', ), 'three': (negative,)}
    case = build(stack, accounts)
    packet_id = export(case)
    data = preview(case, packet_id)[1]['data']
    texts = [t['original_text'] for s in data['sources'] for t in s['texts']]
    assert ambiguous in texts and nfd in texts and negative in texts
    assert nfd.encode() != ambiguous.encode() and texts.count(nfd) == 1
    selected = len(case['store'].read_shortlist(case['shortlist_id'], HUMAN)['selected'])
    assert data['denominators']['selected'] == selected == data['membership_count']
    assert data['quality']['japanese_original'] == 'not_validated'
    exported = reviews(stack).read(packet_id, HUMAN)
    body = review(exported)
    labels = ['ambiguous', 'unsupported'] + ['supported'] * (len(body['items']) - 2)
    for item, label in zip(body['items'], labels, strict=True):
        item['label'] = label
    source = tmp_path / 'review.json'
    source.write_text(json.dumps(body, ensure_ascii=False))
    cli(stack, 'record', packet_id, str(source), '--request-id', 'kr-jp-review')
    data = preview(case, packet_id)[1]['data']
    assert data['label_counts']['ambiguous'] == 1 and data['label_counts']['unsupported'] == 1
    assert data['quality']['translation_assisted'] == 'recorded' and data['quality']['japanese_original'] == 'not_validated'
    assert 'passed' not in json.dumps(data)
