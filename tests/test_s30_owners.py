"""S30 owner changes: PO1, PO2 and the guard of the planning owner, the campaign reads, QO1-QO4 of the quality owner.

Each test calls the public owner over real PostgreSQL. Expected values are literals or facts of the fixture, never a
value that the code under test computed (IMPLEM-022).
"""

from __future__ import annotations

import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from psycopg import errors

from smi_campaigns.planning import DecisionNote, MeasurementPlan
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED
from smi_review.quality import OperationalReviews

from s30_support import HUMAN, current, planning, recommend, revoke, reviews
from test_campaigns import BRIEF
from test_operational_reviews import review

PLAN = MeasurementPlan('Measure orders', 'Orders matched to the window', (), ('Order export access is not verified.',))
WORKER = ActorContext('local', 'worker', 'automation')


@pytest.fixture
def case(stack):
    store, campaign, shortlist_id, observations = current(stack)
    return {'stack': stack, 'db': stack[0], 'store': store, 'campaign': campaign, 'campaign_id': campaign['campaign_id'],
            'brief_id': campaign['brief_id'], 'shortlist_id': shortlist_id, 'observations': observations, 'planning': planning(stack)}


def save(case, request_id='p1:plan:a', plan=PLAN, version=0, **options):
    return case['planning'].save_plan(case['campaign_id'], case['brief_id'], case['shortlist_id'], plan, HUMAN,
                                      expected_version=version, request_id=request_id, **options)


def note(case, request_id='p1:note:a', text='Human note', version=0, shortlist_id=None, **options):
    return case['planning'].add_note(case['campaign_id'], shortlist_id or case['shortlist_id'], DecisionNote(text), HUMAN,
                                     expected_version=version, request_id=request_id, **options)


# PO1: the saved request comes before every current-state check.

def test_po1_exact_replay_is_duplicate_after_withdrawal_revision_and_head_move(case):
    first = save(case)
    noted = note(case)
    save(case, request_id='p1:plan:b', version=1)
    for observation in case['observations'].values():
        revoke(case['db'], observation.id, revoked=True)
    case['store'].revise_brief(case['campaign_id'], replace(BRIEF, objective='Revised'), HUMAN, expected_version=1, request_id='revise')
    assert save(case) == {'status': 'duplicate', 'plan_id': first['plan_id'], 'version': 1}
    assert note(case) == {'status': 'duplicate', 'note_id': noted['note_id'], 'version': 1}


def test_po1_changed_body_replay_is_a_request_conflict_before_the_reference_check(case, stack):
    save(case)
    note(case)
    other = case['store'].start(BRIEF, HUMAN, request_id='other-campaign')
    with pytest.raises(EvidenceError, match='^planning_request_conflict$'):
        case['planning'].save_plan(case['campaign_id'], other['brief_id'], case['shortlist_id'], PLAN, HUMAN, expected_version=0,
                                   request_id='p1:plan:a')
    with pytest.raises(EvidenceError, match='^planning_request_conflict$'):
        case['planning'].save_plan(case['campaign_id'], case['brief_id'], str(uuid.uuid4()), PLAN, HUMAN, expected_version=0,
                                   request_id='p1:plan:a')
    with pytest.raises(EvidenceError, match='^planning_request_conflict$'):
        note(case, shortlist_id=str(uuid.uuid4()))
    # Positive control: without a saved request the reference check still decides.
    with pytest.raises(EvidenceError, match='^planning_reference_mismatch$'):
        case['planning'].save_plan(case['campaign_id'], other['brief_id'], case['shortlist_id'], PLAN, HUMAN, expected_version=1,
                                   request_id='p1:plan:new')


def test_po1_unknown_campaign_is_campaign_not_found_before_a_bad_shortlist(case):
    with pytest.raises(EvidenceError, match='^campaign_not_found$'):
        case['planning'].save_plan(str(uuid.uuid4()), case['brief_id'], str(uuid.uuid4()), PLAN, HUMAN, expected_version=0, request_id='x')
    with pytest.raises(EvidenceError, match='^campaign_not_found$'):
        case['planning'].add_note(str(uuid.uuid4()), str(uuid.uuid4()), DecisionNote('x'), HUMAN, expected_version=0, request_id='x')


def test_po1_first_requests_keep_their_results(case):
    assert save(case)['status'] == 'proposed'
    with pytest.raises(EvidenceError, match='^measurement_plan_version_conflict$'):
        save(case, request_id='p1:plan:b')
    assert note(case)['status'] == 'recorded'
    with pytest.raises(EvidenceError, match='^decision_note_version_conflict$'):
        note(case, request_id='p1:note:b')
    with pytest.raises(EvidenceError, match='^human_action_required$'):
        case['planning'].add_note(case['campaign_id'], case['shortlist_id'], DecisionNote('x'), WORKER, expected_version=1, request_id='w')


# The guard keyword.

def test_guard_runs_after_the_campaign_lock_and_a_refusal_writes_nothing(case):
    calls = []

    def guard(connection):
        # Another session cannot lock the campaign row while the guard runs: the owner holds the campaign lock.
        with case['db'].connect() as other:
            other.execute("SET lock_timeout='100ms'")
            try:
                other.execute('SELECT id FROM campaigns WHERE id=%s FOR UPDATE', (case['campaign_id'],))
                calls.append(False)
            except errors.LockNotAvailable:
                calls.append(True)
        raise EvidenceError('learning_request_conflict')

    with pytest.raises(EvidenceError, match='^learning_request_conflict$'):
        save(case, guard=guard)
    with pytest.raises(EvidenceError, match='^learning_request_conflict$'):
        note(case, guard=guard)
    assert calls == [True, True]
    assert case['planning'].context(case['campaign_id'], HUMAN)['plan_head'] == 0
    assert save(case, guard=lambda connection: None)['status'] == 'proposed'


# PO2: a stored brief or catalog that the owner cannot read.

@pytest.mark.parametrize('document', ['9' * 5000, '[' * 10000 + ']' * 10000, '[]', '{}'])
def test_po2_damaged_brief_document_is_planning_state_unreadable(case, document):
    with case['db'].connect() as connection:
        connection.execute('UPDATE campaign_briefs SET document=%s::jsonb WHERE id=%s', (document, case['brief_id']))
    with pytest.raises(EvidenceError, match='^planning_state_unreadable$'):
        save(case)
    assert case['planning'].context(case['campaign_id'], HUMAN)['plan_head'] == 0


def test_po2_missing_catalog_is_planning_state_unreadable(case):
    with case['db'].connect() as connection:
        connection.execute("UPDATE campaign_briefs SET document=jsonb_set(document,'{catalog_id}','\"gone-catalog\"') WHERE id=%s",
                           (case['brief_id'],))
    with pytest.raises(EvidenceError, match='^planning_state_unreadable$'):
        save(case)


def test_po2_damaged_catalog_document_is_planning_state_unreadable(case):
    with case['db'].connect() as connection:
        catalog = connection.execute('SELECT document->>%s AS id FROM campaign_briefs WHERE id=%s', ('catalog_id', case['brief_id'])).fetchone()['id']
        connection.execute("UPDATE knowledge_catalogs SET document=jsonb_set(document,'{products}','\"x\"') WHERE catalog_id=%s", (catalog,))
    with pytest.raises(EvidenceError, match='^planning_state_unreadable$'):
        save(case)


CATALOG_DAMAGE = {
    'unsupported_catalog_version': lambda document: document.update(version='v2'),
    'duplicate_catalog_reference (brand)': lambda document: document['brands'].append(document['brands'][0]),
    'duplicate_catalog_reference (product)': lambda document: document['products'].append(document['products'][0]),
    'catalog_brand_not_found': lambda document: document['products'][0].update(brand_id='gone'),
    'invalid_product_specificity': lambda document: document['products'][0].update(specificity='other'),
}


@pytest.mark.parametrize('damage', CATALOG_DAMAGE)
def test_po2_each_catalog_refusal_is_planning_state_unreadable(case, damage):
    with case['db'].connect() as connection:
        row = connection.execute('SELECT k.catalog_id,k.document FROM knowledge_catalogs k JOIN campaign_briefs b ON k.catalog_id=b.document->>%s '
                                 'WHERE b.id=%s', ('catalog_id', case['brief_id'])).fetchone()
        CATALOG_DAMAGE[damage](row['document'])
        connection.execute('UPDATE knowledge_catalogs SET document=%s::jsonb WHERE catalog_id=%s', (json.dumps(row['document']), row['catalog_id']))
    with pytest.raises(EvidenceError, match='^planning_state_unreadable$'):
        save(case)
    assert case['planning'].context(case['campaign_id'], HUMAN)['plan_head'] == 0


def test_po2_a_refusal_that_is_not_of_the_catalog_document_keeps_its_code(case, monkeypatch):
    def denied(*_args):
        raise EvidenceError('workspace_access_denied')
    monkeypatch.setattr(case['planning'].knowledge, 'catalog', denied)
    with pytest.raises(EvidenceError, match='^workspace_access_denied$'):
        save(case)


def test_po2_readable_brief_keeps_the_product_rule(case):
    with pytest.raises(EvidenceError, match='^measurement_product_scope_invalid$'):
        save(case, plan=replace(PLAN, product_ids=('not-a-product',)))
    assert save(case)['status'] == 'proposed'


# Planning reads.

def test_context_heads_and_shortlists(case):
    found = case['planning'].context(case['campaign_id'], HUMAN)
    assert found['plan_head'] == 0 and found['note_head'] == 0 and found['shortlist_count'] == 1
    assert found['brief']['brief_id'] == case['brief_id'] and found['brief']['objective'] == BRIEF.objective
    assert found['current_brief_shortlist'] is True and found['brief_readable'] is True
    item = found['shortlists'][0]
    assert item['shortlist_id'] == case['shortlist_id'] and item['status'] == 'generated' and item['source_mode'] == 'current_knowledge'
    assert item['method_version'] == 'current-kb-deterministic-shortlist-v1' and item['selected_count'] == 2
    with pytest.raises(EvidenceError, match='^campaign_not_found$'):
        case['planning'].context('not-a-uuid', HUMAN)


def test_plan_page_document_reader_and_marker_times(case):
    save(case)
    with case['db'].connect() as connection:
        connection.execute('''UPDATE measurement_plan_revisions SET document=%s::jsonb, recorded_at='infinity' WHERE campaign_id=%s''',
                           (json.dumps({**PLAN.document(), 'objective': 1, 'gaps': [1, 'a']}), case['campaign_id']))
    found = case['planning'].plan_page(case['campaign_id'], HUMAN, limit=10)
    item = found['plans'][0]
    assert item['document']['objective'] is DAMAGED and item['document']['gaps'] is DAMAGED
    assert item['document']['outcome_definition'] == PLAN.outcome_definition and item['recorded_at'] is DAMAGED
    assert found['plan_count'] == 1 and found['more'] is False


def test_note_page_owners_and_installed_purge(case):
    note(case)
    page = case['planning'].note_page(case['campaign_id'], HUMAN, limit=10)
    assert page['notes'][0]['text'] == 'Human note' and page['notes'][0]['support_state'] == 'available'
    assert set(page['owners']) == {'shortlist:' + case['shortlist_id']}
    assert {'campaigns', 'ingestion'} <= set(page['owners']['shortlist:' + case['shortlist_id']])
    revoke(case['db'], case['observations']['first'].id, can_retain=False)
    purged = case['planning'].note_page(case['campaign_id'], HUMAN, limit=10)['notes'][0]
    assert purged['text'] is None and purged['support_state'] == 'unavailable' and purged['recorded_by'] == HUMAN.actor_id
    with case['db'].connect() as connection:
        assert connection.execute('SELECT text FROM decision_note_revisions').fetchone()['text'] is None


def test_request_holder_reads_each_p1_kind(case):
    save(case, request_id='p1:plan:R')
    note(case, request_id='p1:note:S')
    with case['db'].connect() as connection:
        assert case['planning'].request_holder('R', connection=connection) == {('plan', case['campaign_id'])}
        assert case['planning'].request_holder('S', connection=connection) == {('note', case['campaign_id'])}
        assert case['planning'].request_holder('T', connection=connection) == frozenset()


# QO1-QO4.

def test_qo1_export_with_disposition_and_export_kept(case):
    owner = reviews(case['stack'])
    first = owner.export_with_disposition('recommendation', case['shortlist_id'], HUMAN, request_id='p1:packet:A')
    assert first['disposition'] == 'exported' and uuid.UUID(first['packet_id'])
    assert owner.export_with_disposition('recommendation', case['shortlist_id'], HUMAN, request_id='p1:packet:A') == {
        'disposition': 'duplicate', 'packet_id': first['packet_id']}
    with pytest.raises(EvidenceError, match='^review_request_conflict$'):
        owner.export_with_disposition('answer', str(uuid.uuid4()), HUMAN, request_id='p1:packet:A')
    exported = owner.export('recommendation', case['shortlist_id'], HUMAN, request_id='cli')
    assert exported['recording_status'] == 'pending' and exported['records'] == []
    for observation in case['observations'].values():
        revoke(case['db'], observation.id, can_retain=False)
    assert owner.export_with_disposition('recommendation', case['shortlist_id'], HUMAN, request_id='p1:packet:B') == {
        'disposition': 'support_unavailable', 'packet_id': None}


def test_qo1_concurrent_same_request_writes_one_packet(case):
    owner = reviews(case['stack'])
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(lambda _: owner.export_with_disposition('recommendation', case['shortlist_id'], HUMAN, request_id='p1:packet:C'),
                                range(2)))
    assert sorted(r['disposition'] for r in replies) == ['duplicate', 'exported']
    assert len({r['packet_id'] for r in replies}) == 1


def test_qo4_read_gives_markers_and_record_refuses_damaged_membership(case):
    owner = reviews(case['stack'])
    packet = owner.export('recommendation', case['shortlist_id'], HUMAN, request_id='cli')
    owner.record(packet['packet_id'], review(packet), HUMAN, request_id='review')
    with case['db'].connect() as connection:
        connection.execute('''UPDATE operational_review_packets SET manifest=jsonb_set(manifest,'{membership}','"x"'), exported_at='-infinity' ''')
        connection.execute('''UPDATE operational_review_records SET attribution=jsonb_set(attribution,'{reviewed_item_ids}','{}'),
                              body=jsonb_set(body,'{items}','5'), recorded_at='infinity' ''')
    marker = {'state': 'unreadable', 'code': 'operational_review_state_unreadable'}
    found = OperationalReviews(case['db']).read(packet['packet_id'], HUMAN)
    assert found['membership'] == marker and found['exported_at'] == marker and found['records'][0]['recorded_at'] == marker
    assert found['denominators']['selected'] == marker and found['denominators']['submitted'] == marker
    assert found['review'] == marker
    json.dumps(found)
    with pytest.raises(EvidenceError, match='^operational_review_state_unreadable$'):
        owner.record(packet['packet_id'], review(packet), HUMAN, request_id='again')
    with case['db'].connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM operational_review_records').fetchone()['n'] == 1


BODY_DAMAGE = {
    'no marketer_usefulness': lambda body: body.pop('marketer_usefulness'),
    'no correction of a material error': lambda body: (body['items'][0].update(material_error=True), body['items'][0].pop('correction')),
    'translation 999': lambda body: body['items'][0].update(translation=999),
    'one member two times': lambda body: body['items'].__setitem__(1, body['items'][0]),
}


@pytest.mark.parametrize('damage', BODY_DAMAGE)
def test_qo4_read_of_a_review_body_that_no_producer_writes(case, damage):
    owner = reviews(case['stack'])
    packet = owner.export('recommendation', case['shortlist_id'], HUMAN, request_id='cli')
    body = review(packet)
    owner.record(packet['packet_id'], body, HUMAN, request_id='review')
    BODY_DAMAGE[damage](body)
    with case['db'].connect() as connection:
        connection.execute('UPDATE operational_review_records SET body=%s::jsonb', (json.dumps(body),))
    marker = {'state': 'unreadable', 'code': 'operational_review_state_unreadable'}
    found = owner.read(packet['packet_id'], HUMAN)
    assert found['review'] == marker and found['quality']['translation_assisted'] == marker and found['denominators']['countable'] == marker


def test_qo2_preview_owners_and_qo3_page_and_counts(case):
    owner = reviews(case['stack'])
    first = owner.export_with_disposition('recommendation', case['shortlist_id'], HUMAN, request_id='p1:packet:A')
    found = owner.preview(first['packet_id'], HUMAN)
    assert set(found['owners']) == {'support', 'knowledge'}
    assert found['packet']['packet_id'] == first['packet_id'] and found['packet']['records'] == []
    page = owner.packet_page(HUMAN, campaign_id=case['campaign_id'], limit=20)
    assert [p['packet_id'] for p in page['packets']] == [first['packet_id']] and page['packet_count'] == 1
    assert page['packets'][0]['campaign_id'] == case['campaign_id'] and page['packets'][0]['membership_count'] == 2
    assert owner.packet_page(HUMAN, campaign_id=str(uuid.uuid4()), limit=20)['packets'] == []
    assert owner.packet_page(HUMAN, campaign_id=str(uuid.uuid4()), before=first['packet_id'], limit=20) is None
    assert owner.packet_counts('recommendation', [case['shortlist_id']], HUMAN) == {case['shortlist_id']: 1}
    with case['db'].connect() as connection:
        assert owner.request_holder('A', connection=connection) == {('packet', None)}
        assert owner.request_holder('B', connection=connection) == frozenset()


def test_second_recommendation_keeps_the_first(case):
    second = recommend(case['store'], case['campaign'], request_id='second', expected_shortlist_version=1)
    found = case['planning'].context(case['campaign_id'], HUMAN)
    assert [s['shortlist_id'] for s in found['shortlists']] == [second, case['shortlist_id']]
