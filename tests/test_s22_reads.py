"""S22 M2 reads IR1-IR4 over real owners: keys, orders, pages, cuts, codes and envelopes (AC1, AC3, AC5, AC8, AC9)."""

import uuid
from datetime import timedelta

import pytest
from psycopg import sql

from s22_support import (KB_TIMES, UNREADABLE, UNREADABLE_TIMES, OPERATOR, READER, M2, case, controversy_case, damage_time, execute, kb_account,
                         kb_metric_account, kb_post, promotion_case, rows, tables, volume_case)
from smi_knowledge import KnowledgeQueries, QueryScope
from smi_review.investigation_reads import M2_REASONS, m2_fault
from test_recent_monitoring import no_external_io as recent_no_external_io

pytestmark = pytest.mark.clock_sensitive
no_external_io = recent_no_external_io

SUMMARY = ('method', 'alert_id', 'notification_id', 'assessment_id', 'outcome', 'current_support', 'usable', 'recorded_at', 'topic_key', 'query',
           'detection_window_id', 'baseline_window_id')
IR2_KEYS = ('investigation_id', 'include_synthetic', 'method_version', 'recorded_by', 'actor_kind', 'recorded_at', 'alert', 'recent_dependencies',
            'explanation_state', 'explanation', 'gaps', 'uncertainty', 'knowledge')
KNOWLEDGE_KEYS = ('result_id', 'queried_at', 'producer_id', 'producer_kind', 'method_version', 'purpose', 'scope', 'coverage', 'current_coverage', 'unknowns',
                  'members', 'member_count', 'support', 'support_count', 'support_truncated', 'assertions', 'assertion_count', 'assertions_truncated',
                  'metrics', 'metric_count', 'metrics_truncated', 'claims', 'claim_count', 'claims_truncated')
COVERAGE_KEYS = ('publications_scanned', 'publication_limit', 'publication_limit_reached', 'metadata_inspections', 'candidate_inspections', 'matched_members',
                 'materialized_members', 'unavailable_members', 'process_denied_members', 'superseded_members', 'duplicate_members', 'nonmatching_members',
                 'index_limited_members', 'member_limit', 'result_limit_reached', 'diagnostics')
SHOWN_MEMBER = ('observation_id', 'publication_id', 'derivation_id', 'availability', 'support_status', 'freshness', 'unknowns', 'unknown_count',
                'source_reference', 'provider', 'synthetic', 'captured_at', 'source_as_of', 'ingested_at', 'mapper_key', 'policy_version', 'derived_at')
SOURCE_FREE = ('observation_id', 'publication_id', 'derivation_id', 'availability', 'support_status', 'freshness', 'unknowns', 'unknown_count')


def ir1(method, alert_id):
    return f'/alerts/{method}/{alert_id}/investigations'


# --- IR1 -------------------------------------------------------------------------------------

@pytest.mark.parametrize('method', ['volume', 'controversy'])
def test_ac1_the_alert_summary_and_its_rows(stack, tmp_path, method):
    m2, alert, windows = case(method, stack, tmp_path)
    saved = [m2.investigate(method, alert['alert_id'])['investigation_id'] for _ in range(3)]
    body = m2.get(ir1(method, alert['alert_id']))
    data = body['data']
    assert tuple(data) == ('alert', 'investigations', 'investigation_count', 'next_cursor')
    assert tuple(data['alert']) == SUMMARY
    expected = {'method': method, 'alert_id': alert['alert_id'], 'notification_id': alert['notification_id'], 'assessment_id': alert['assessment_id'],
                'outcome': alert['outcome'], 'current_support': 'available', 'usable': True, 'recorded_at': alert['recorded_at'], 'topic_key': 'cushion',
                'query': 'cushion', 'detection_window_id': windows[-1], 'baseline_window_id': windows[0] if method == 'volume' else None}
    assert data['alert'] == expected
    assert data['investigation_count'] == 3 and data['next_cursor'] is None
    assert sorted(row['investigation_id'] for row in data['investigations']) == sorted(saved)
    assert all(tuple(row) == ('investigation_id', 'recorded_at', 'recorded_by', 'actor_kind', 'method_version', 'include_synthetic', 'explanation_state')
               for row in data['investigations'])
    assert {(row['recorded_by'], row['actor_kind'], row['method_version'], row['include_synthetic'], row['explanation_state']) for row in data['investigations']} == {
        ('monitoring-operator', 'human', 'literal-alert-context-v1', False, 'not_checked')}
    assert body['allowed_actions'] == ['investigate_alert'] and body['content_state'] == 'governed'
    assert set(body['frontier']) == {'recent_x'}


def test_e05_e49_the_rows_of_one_alert_only_and_no_write(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    for _ in range(3):
        m2.investigate('volume', alert['alert_id'])
    other = m2.volume.detect(detection, None, OPERATOR, request_id='volume-other')
    if other['alert_id']:
        for _ in range(2):
            m2.investigate('volume', other['alert_id'])
    before = tables(m2.db)
    data = m2.data(ir1('volume', alert['alert_id']))
    assert data['investigation_count'] == 3 and len(data['investigations']) == 3
    assert tables(m2.db) == before


def test_e155_equal_times_page_by_descending_id(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = [m2.investigate('volume', alert['alert_id'])['investigation_id'] for _ in range(3)]
    window = m2.promote(detection, [str(uuid.uuid4())])['window_id']
    promoted = [window] + [m2.promote(detection, [str(uuid.uuid4())])['promotion_id'] for _ in range(2)]
    execute(m2.db, "UPDATE monitoring_alert_investigations SET recorded_at='2026-10-28T12:00:00Z'")
    execute(m2.db, "UPDATE monitoring_promotions SET recorded_at='2026-10-28T12:00:00Z'")
    items = m2.follow(ir1('volume', alert['alert_id']), 'investigations', 1)
    assert [row['investigation_id'] for row in items] == sorted(saved, reverse=True)
    promotions = m2.follow(f'/windows/{detection}/promotions', 'promotions', 1)
    assert len(promotions) == 3 and [row['promotion_id'] for row in promotions] == sorted((row['promotion_id'] for row in promotions), reverse=True)
    assert len(promoted) == 3


def test_e145_lost_support_keeps_the_rows_and_offers_nothing(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    for _ in range(3):
        m2.investigate('volume', alert['alert_id'])
    capture = m2.recent.read_window(detection, OPERATOR)['observations'][0]['native_id']
    m2.recent.withdraw(capture, OPERATOR)
    body = m2.get(ir1('volume', alert['alert_id']))
    data = body['data']
    assert data['alert']['current_support'] == 'unavailable' and data['alert']['query'] == 'cushion'
    assert len(data['investigations']) == 3 and data['investigation_count'] == 3 and body['allowed_actions'] == []


@pytest.mark.parametrize('change', [{'can_display': False}, {'revoked': True}])
def test_e146_no_display_gives_a_null_query(stack, tmp_path, change):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = [m2.investigate('volume', alert['alert_id'])['investigation_id'] for _ in range(3)]
    from test_recent_monitoring import POLICY
    m2.recent.set_policy({**POLICY, **change}, OPERATOR, expected_version=1)
    body = m2.get(ir1('volume', alert['alert_id']))
    data = body['data']
    assert data['alert']['query'] is None and data['alert']['current_support'] == 'unavailable'
    assert len(data['investigations']) == 3 and data['investigation_count'] == 3 and body['allowed_actions'] == []
    assert m2.investigation(saved[0])['alert']['query'] is None


def test_e33_an_unconvertible_time_keeps_the_pages(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    first, second = (m2.investigate('volume', alert['alert_id'])['investigation_id'] for _ in range(2))
    promotions = [m2.promote(detection, [str(uuid.uuid4())])['promotion_id'] for _ in range(2)]
    # The rows are made by the owners; the test writes a time that Python cannot hold.
    execute(m2.db, "UPDATE monitoring_alert_investigations SET recorded_at='infinity' WHERE id=%s", (first,))
    execute(m2.db, "UPDATE monitoring_promotions SET recorded_at='infinity' WHERE id=%s", (promotions[0],))
    items = m2.follow(ir1('volume', alert['alert_id']), 'investigations', 1)
    assert [row['investigation_id'] for row in items] == [first, second] and items[0]['recorded_at'] == UNREADABLE
    pages = m2.follow(f'/windows/{detection}/promotions', 'promotions', 1)
    assert [row['promotion_id'] for row in pages] == promotions and pages[0]['recorded_at'] == UNREADABLE


def test_e17_a_cursor_row_with_damaged_json_gives_the_next_page(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = [m2.investigate('volume', alert['alert_id'])['investigation_id'] for _ in range(3)]
    promoted = [m2.promote(detection, [str(uuid.uuid4())])['promotion_id'] for _ in range(3)]
    # The owners wrote the rows; the test writes an integer of 5,000 digits.
    execute(m2.db, "UPDATE monitoring_alert_investigations SET recent_dependencies=repeat('9',5000)::jsonb")
    execute(m2.db, "UPDATE monitoring_promotions SET items=jsonb_build_array(jsonb_build_object('state',repeat('9',5000)::jsonb))")
    assert sorted(row['investigation_id'] for row in m2.follow(ir1('volume', alert['alert_id']), 'investigations', 1)) == sorted(saved)
    pages = m2.follow(f'/windows/{detection}/promotions', 'promotions', 1)
    assert sorted(row['promotion_id'] for row in pages) == sorted(promoted) and {row['item_count'] for row in pages} == {1}


@pytest.mark.parametrize('cursor', ['abc', '', '1.2', '1' * 30 + '.' + str(uuid.UUID(int=1)), '5.' + str(uuid.UUID(int=0xabcdef)).upper()])
def test_e18_a_cursor_out_of_its_form(stack, tmp_path, cursor):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    for path in (ir1('volume', alert['alert_id']), f'/windows/{detection}/promotions'):
        assert m2.error(path + '?cursor=' + cursor) == (400, 'invalid_monitoring_cursor')


def test_e06_a_window_with_sixty_promotions(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    first = m2.promote(detection, [str(uuid.uuid4())])['promotion_id']
    m2.promote(baseline, [str(uuid.uuid4())])
    # Bulk rows copy the row that the promotion owner wrote (S20 `copy_rows` rule).
    from s20_support import copy_rows
    copy_rows(m2.db, 'monitoring_promotions', 59, "jsonb_build_object('id',gen_random_uuid(),'request_id','bulk-'||n,"
              "'recorded_at',timestamptz '2026-10-27T00:00:00Z'-make_interval(mins=>n))", where=f"id='{first}'")
    copy_rows(m2.db, 'monitoring_promotions', 5, f"jsonb_build_object('id',gen_random_uuid(),'request_id','other-'||n,'window_id','{baseline}',"
              "'recorded_at',timestamptz '2026-10-29T00:00:00Z'+make_interval(mins=>n))", where=f"id='{first}'")
    page = m2.data(f'/windows/{detection}/promotions?limit=50')
    assert len(page['promotions']) == 50 and page['promotion_count'] == 60 and page['next_cursor']
    rest = m2.data(f'/windows/{detection}/promotions?limit=50&cursor=' + page['next_cursor'])
    assert len(rest['promotions']) == 10 and rest['next_cursor'] is None


def test_e16_long_recorders_fit_the_reply(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    first = m2.promote(detection, [str(uuid.uuid4())])['promotion_id']
    from s20_support import copy_rows
    copy_rows(m2.db, 'monitoring_promotions', 49, "jsonb_build_object('id',gen_random_uuid(),'request_id','bulk-'||n)", where=f"id='{first}'")
    execute(m2.db, "UPDATE monitoring_promotions SET recorded_by=repeat(chr(1),200)")
    data = m2.data(f'/windows/{detection}/promotions?limit=50')
    assert len(data['promotions']) == 50 and data['promotions'][0]['recorded_by'] == '\x01' * 200


# --- IR3 and IR4 -----------------------------------------------------------------------------

def test_ac5_promotions_of_a_window_and_one_promotion(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    detection = window['window_id']
    ids = [row['observation_id'] for row in window['observations']][:2]
    missing = str(uuid.uuid4())
    saved = m2.promote(detection, [*ids, missing])
    assert saved['status'] == 'recorded' and saved['outcome'] == 'partial' and tuple(saved) == ('status', 'window_id', 'promotion_id', 'outcome')
    body = m2.get(f'/windows/{detection}/promotions')
    assert body['data']['window_id'] == detection and body['data']['monitoring_operator'] is True
    assert body['data']['promotion_count'] == 1 and body['allowed_actions'] == ['promote_captures'] and body['content_state'] == 'governed'
    [row] = body['data']['promotions']
    assert tuple(row) == ('promotion_id', 'recorded_at', 'recorded_by', 'status', 'item_count')
    assert (row['promotion_id'], row['recorded_by'], row['status'], row['item_count']) == (saved['promotion_id'], 'monitoring-operator', 'partial', 3)
    one = m2.get('/promotions/' + saved['promotion_id'])
    assert one['content_state'] == 'source_free'
    data = one['data']
    assert tuple(data) == ('promotion_id', 'window_id', 'status', 'recorded_by', 'recorded_at', 'items', 'item_count')
    assert [item['monitoring_observation_id'] for item in data['items']] == [*ids, missing] and data['item_count'] == 3
    assert [item['state'] for item in data['items']] == ['published', 'published', 'not_in_window']
    assert data['items'][2] == {'monitoring_observation_id': missing, 'state': 'not_in_window', 'run_id': None, 'observation_id': None, 'publication_id': None}
    reader = M2(m2.recent, operator=False, actor=READER)
    assert reader.get(f'/windows/{detection}/promotions')['allowed_actions'] == []


@pytest.mark.parametrize('stored', ['null', '[]', '{"a":1}', '1' + '0' * 4999, '1e400', '[' * 10000 + ']' * 10000])
def test_e28_damaged_items(stack, tmp_path, stored):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = m2.promote(detection, [str(uuid.uuid4())])
    # The promotion owner wrote the row; the test writes the stored value.
    execute(m2.db, 'UPDATE monitoring_promotions SET items=%s::jsonb', (stored,))
    row = m2.data(f'/windows/{detection}/promotions')['promotions'][0]
    one = m2.data('/promotions/' + saved['promotion_id'])
    if stored == '[]':
        assert row['item_count'] == 0 and one['items'] == [] and one['item_count'] == 0
    else:
        assert row['item_count'] == (UNREADABLE if stored != '[' * 10000 + ']' * 10000 else UNREADABLE)
        assert one['items'] == UNREADABLE and one['item_count'] == UNREADABLE


def test_e28_unknown_and_missing_item_states(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = m2.promote(detection, [str(uuid.uuid4()), str(uuid.uuid4())])
    execute(m2.db, "UPDATE monitoring_promotions SET items=jsonb_build_array(jsonb_build_object('monitoring_observation_id','a','state','other'),"
                   "jsonb_build_object('monitoring_observation_id','b'))")
    items = m2.data('/promotions/' + saved['promotion_id'])['items']
    assert items[0]['state'] == 'other' and items[1]['state'] == UNREADABLE and items[1]['run_id'] is None


# --- IR2 -------------------------------------------------------------------------------------

def test_e94_ac3_literal_values_of_two_members(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    post = kb_post(stack, 'e94', 'cushion Orbelle Lumen Serum routine')
    publication, account = kb_account(stack, 'e94-account')
    saved = m2.investigate('volume', alert['alert_id'])
    body = m2.get('/alert-investigations/' + saved['investigation_id'])
    data = body['data']
    knowledge = data['knowledge']
    assert knowledge['member_count'] == 2 and knowledge['assertion_count'] >= 1 and knowledge['claim_count'] >= 1
    assert tuple(data) == IR2_KEYS and tuple(knowledge) == KNOWLEDGE_KEYS and tuple(knowledge['coverage']) == COVERAGE_KEYS
    assert data['explanation_state'] == 'shown' and data['uncertainty'] == 'literal_context_only' and data['gaps'] == []
    assert data['explanation'] == {'basis': 'bounded_literal_context_juxtaposition', 'finding': 'existing_support_matches', 'selected_context_members': 2,
                                   'alert_outcome': 'significant_change'}
    assert knowledge['scope'] == {'text': 'cushion', 'limit': 20} and knowledge['producer_id'] == 'monitoring-operator' and knowledge['purpose'] == 'display'
    assert {member['observation_id'] for member in knowledge['members']} == {post['observation_id'], account.id}
    by_id = {member['observation_id']: member for member in knowledge['members']}
    assert tuple(by_id[post['observation_id']]) == SHOWN_MEMBER
    assert by_id[post['observation_id']]['source_reference'] == 'https://example.test/post/e94'
    assert by_id[account.id]['source_reference'] == 'https://example.test/account/cushion-context'
    assert by_id[account.id]['captured_at'] == '2026-10-01T00:00:00+00:00' and by_id[account.id]['mapper_key'] == 'offline-test:v1'
    captions = [row for row in knowledge['assertions'] if row['field'] == 'caption']
    assert [row['value'] for row in captions] == ['cushion Orbelle Lumen Serum routine']
    assert {row['predicate'] for row in knowledge['claims']} >= {'mentions_brand'} or knowledge['claims']
    assert body['content_state'] == 'governed' and set(body['frontier']) == {'recent_x', 'ingestion', 'knowledge'}
    assert len(data['recent_dependencies']) == 2 and data['recent_dependencies'][1]['window_id'] == detection
    assert data['recent_dependencies'][1]['observation_count'] == 4


def test_e01_e148_the_frozen_wording_reaches_the_query_owner(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_post(stack, 'e01', 'cushion Aster는 좋다')
    saved = m2.investigate('volume', alert['alert_id'])
    knowledge = m2.investigation(saved['investigation_id'])['knowledge']
    direct = KnowledgeQueries(m2.db).search(QueryScope(text='cushion', limit=20), READER, request_id='direct-e01', purpose='display')
    assert knowledge['scope']['text'] == 'cushion'
    assert [member['observation_id'] for member in knowledge['members']] == [member['observation_id'] for member in direct['members']]


def test_e97_an_empty_kb_is_a_gap(stack, tmp_path, monkeypatch):
    from s22_support import forbidden_ports
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    with forbidden_ports(monkeypatch):
        empty = m2.investigate('volume', alert['alert_id'])
        first = m2.investigation(empty['investigation_id'])
        assert first['gaps'] == ['existing_kb_context_missing'] and first['explanation']['finding'] == 'no_matching_support'
        assert first['knowledge']['member_count'] == 0 and 'no_matching_permitted_published_support' in first['knowledge']['unknowns']
    kb_account(stack, 'e97')
    with forbidden_ports(monkeypatch):
        again = m2.investigation(empty['investigation_id'])
        assert again['knowledge']['member_count'] == 0 and again['gaps'] == ['existing_kb_context_missing']
        second = m2.investigation(m2.investigate('volume', alert['alert_id'])['investigation_id'])
        assert second['explanation']['finding'] == 'existing_support_matches' and second['knowledge']['member_count'] >= 1


def test_e15_fifty_distinct_unknowns(stack, tmp_path):
    from smi_ingestion.canonical import CanonicalWriter
    from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications
    from test_publications import HUMAN, WORKER, ingest_account
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    run, observation = ingest_account(stack, native_id='cushion-many')
    key = ExternalKey('test', 'public', 'account', 'cushion-many')
    CanonicalWriter(m2.db).apply(observation.id, NormalizedBatch((key,), tuple(FieldCandidate(key, f'field_{i:03}', 'not_returned', None, f'$.f{i}')
                                                                        for i in range(300)), ()), 'e15:v1')
    KnowledgePublications(m2.db).publish(IngestedEvidence(m2.db).select_run(run, HUMAN), WORKER, request_id='e15')
    [member] = m2.investigation(m2.investigate('volume', alert['alert_id'])['investigation_id'])['knowledge']['members']
    assert len(member['unknowns']) == 50 and len(set(member['unknowns'])) == 50 and member['unknown_count'] > 300


def test_e156_support_order(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_post(stack, 'e156a', 'cushion Orbelle Lumen Serum')
    kb_post(stack, 'e156b', 'cushion Orbelle Velvet Balm')
    saved = m2.investigate('volume', alert['alert_id'])
    # The query owner wrote the members; the test stores the pinned claim IDs of each member in descending order.
    execute(m2.db, 'UPDATE knowledge_query_members SET interpretation_ids=ARRAY(SELECT unnest(interpretation_ids) ORDER BY 1 DESC)')
    knowledge = m2.investigation(saved['investigation_id'])['knowledge']
    order = {member['observation_id']: index for index, member in enumerate(knowledge['members'])}
    kinds = ('assertion', 'metric', 'interpretation')
    assert knowledge['support'] == sorted(knowledge['support'], key=lambda row: (order[row['observation_id']], kinds.index(row['kind']), row['id']))
    for name, key in (('assertions', 'assertion_id'), ('metrics', 'metric_id'), ('claims', 'claim_id')):
        assert knowledge[name] == sorted(knowledge[name], key=lambda row: (order[row['observation_id']], row[key]))
    assert len(knowledge['support']) > 2 and knowledge['claim_count'] >= 2


def test_e03_e04_stored_code_points(stack, tmp_path):
    import unicodedata
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    for label, caption in (('e03a', 'cushion ' + unicodedata.normalize('NFD', 'Café')), ('e03b', 'cushion ＡＳＴＥＲ'), ('e04', 'cushion 🙂')):
        kb_post(stack, label, caption)
    knowledge = m2.investigation(m2.investigate('volume', alert['alert_id'])['investigation_id'])['knowledge']
    captions = sorted(row['value'] for row in knowledge['assertions'] if row['field'] == 'caption')
    assert captions == sorted(['cushion ' + unicodedata.normalize('NFD', 'Café'), 'cushion ＡＳＴＥＲ', 'cushion 🙂'])


def test_e14_a_large_kb_result_fits_with_counts_and_flags(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_post(stack, 'e14', 'cushion Orbelle Lumen Serum')
    saved = m2.investigate('volume', alert['alert_id'])
    # The owners wrote one caption; the test makes it 2,000 × U+0001 long.
    execute(m2.db, "UPDATE field_assertions SET value=to_jsonb('cushion'||repeat(chr(1),2000)) WHERE field='caption'")
    knowledge = m2.investigation(saved['investigation_id'])['knowledge']
    [caption] = [row for row in knowledge['assertions'] if row['field'] == 'caption']
    assert len(caption['value']) == 2000 and caption['truncated'] is True
    for name in ('support', 'assertions', 'metrics', 'claims'):
        assert knowledge[name + '_truncated'] == (len(knowledge[name]) < knowledge[(name[:-1] if name != 'support' else name) + '_count'])


@pytest.mark.parametrize('stored', ['null', '[]', '{"a":1}', '1' + '0' * 4999, '1e400', '[' * 10000 + ']' * 10000])
def test_e25_damaged_dependencies(stack, tmp_path, stored):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = m2.investigate('volume', alert['alert_id'])
    execute(m2.db, 'UPDATE monitoring_alert_investigations SET recent_dependencies=%s::jsonb', (stored,))
    data = m2.investigation(saved['investigation_id'])
    assert data['recent_dependencies'] == ([] if stored == '[]' else UNREADABLE)
    assert data['explanation_state'] == 'shown'
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is False


@pytest.mark.parametrize('column', ['query_scope', 'coverage', 'unknowns'])
@pytest.mark.parametrize('stored', ['null', '[]', '{"a":1}', '1' + '0' * 4999, '1e400', '[' * 10000 + ']' * 10000])
def test_e26_e32_damaged_query_result(stack, tmp_path, column, stored):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e26')
    saved = m2.investigate('volume', alert['alert_id'])
    execute(m2.db, sql.SQL('UPDATE knowledge_query_results SET {}=%s::jsonb').format(sql.Identifier(column)), (stored,))
    data = m2.investigation(saved['investigation_id'])
    field = {'query_scope': 'scope', 'coverage': 'coverage', 'unknowns': 'unknowns'}[column]
    if stored in ('1' + '0' * 4999, '[' * 10000 + ']' * 10000):
        assert data['knowledge'] == UNREADABLE and data['explanation_state'] == 'unreadable'
    elif column == 'unknowns' and stored == '[]':
        # An empty list is a readable form: the diagnostics of the coverage follow it.
        assert data['knowledge']['unknowns'] == data['knowledge']['coverage']['diagnostics'] and data['explanation_state'] == 'shown'
    else:
        assert data['knowledge'][field] == UNREADABLE and data['explanation_state'] == 'shown'
        assert data['knowledge']['result_id'] and data['knowledge']['member_count'] == 1
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is False
    # E32: a stored flag beside the same damage gives `withheld`.
    execute(m2.db, 'UPDATE monitoring_alert_investigations SET explanation_withheld=TRUE')
    assert m2.investigation(saved['investigation_id'])['explanation_state'] == 'withheld'


@pytest.mark.parametrize('target', ['policy', 'coverage', 'value'])
@pytest.mark.parametrize('stored', ['null', '[]', '{"a":1}', '1' + '0' * 4999, '1e400', '[' * 10000 + ']' * 10000])
def test_e27_e31_damaged_member_values(stack, tmp_path, target, stored):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    post = kb_post(stack, 'e27', 'cushion Orbelle Lumen Serum')
    saved = m2.investigate('volume', alert['alert_id'])
    original = m2.investigation(saved['investigation_id'])
    statement = {'policy': 'UPDATE source_observations SET policy=%s::jsonb WHERE id=%s',
                 'coverage': 'UPDATE source_observations SET coverage=%s::jsonb WHERE id=%s',
                 'value': "UPDATE field_assertions SET value=%s::jsonb WHERE field='caption' AND derivation_id IN (SELECT id FROM derivations WHERE observation_id=%s)"}[target]
    kept = rows(m2.db, {'policy': 'SELECT policy::text AS v FROM source_observations WHERE id=%s',
                        'coverage': 'SELECT coverage::text AS v FROM source_observations WHERE id=%s',
                        'value': "SELECT value::text AS v FROM field_assertions WHERE field='caption' AND derivation_id IN (SELECT id FROM derivations WHERE observation_id=%s)"}[target], (post['observation_id'],))[0]['v']
    assert execute(m2.db, statement, (stored, post['observation_id'])) == 1
    data = m2.investigation(saved['investigation_id'])
    if target == 'policy' or stored in ('1' + '0' * 4999, '[' * 10000 + ']' * 10000):
        assert data['knowledge'] == UNREADABLE and data['explanation_state'] == 'unreadable'
    else:
        assert data['explanation_state'] == 'shown' and data['knowledge'] != UNREADABLE
        if target == 'value':
            [caption] = [row for row in data['knowledge']['assertions'] if row['field'] == 'caption']
            assert caption['value'] == UNREADABLE
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is False
    # E31: the repair gives the original values.
    execute(m2.db, statement, (kept, post['observation_id']))
    assert m2.investigation(saved['investigation_id']) == original


def test_e42_a_missing_query_result_is_not_found_with_no_reason(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = m2.investigate('volume', alert['alert_id'])
    execute(m2.db, 'ALTER TABLE monitoring_alert_investigations DROP CONSTRAINT IF EXISTS monitoring_alert_investigations_query_result_id_fkey')
    execute(m2.db, 'UPDATE monitoring_alert_investigations SET query_result_id=gen_random_uuid()')
    assert m2.error('/alert-investigations/' + saved['investigation_id']) == (404, None)


def test_e107_synthetic_records_need_the_synthetic_read(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = m2.investigate('volume', alert['alert_id'], True)
    assert m2.error('/alert-investigations/' + saved['investigation_id']) == (409, 'synthetic_evidence_excluded')
    assert m2.investigation(saved['investigation_id'], 'true')['include_synthetic'] is True


def test_e55_each_state_has_all_keys(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    empty = m2.investigation(m2.investigate('volume', alert['alert_id'])['investigation_id'])
    assert tuple(empty) == IR2_KEYS and tuple(empty['knowledge']) == KNOWLEDGE_KEYS
    assert all(empty['knowledge'][name + '_count' if name != 'support' else 'support_count'] == 0 for name in ('support',))
    assert (empty['knowledge']['assertion_count'], empty['knowledge']['assertions_truncated'], empty['knowledge']['claims']) == (0, False, [])
    kb_account(stack, 'e55')
    saved = m2.investigate('volume', alert['alert_id'])
    execute(m2.db, 'UPDATE knowledge_query_results SET coverage=repeat(%s,5000)::jsonb', ('9',))
    unreadable = m2.investigation(saved['investigation_id'])
    assert tuple(unreadable) == IR2_KEYS and unreadable['explanation_state'] == 'unreadable' and unreadable['explanation'] is None
    execute(m2.db, 'UPDATE monitoring_alert_investigations SET explanation_withheld=TRUE WHERE id=%s', (saved['investigation_id'],))
    withheld = m2.investigation(saved['investigation_id'])
    assert tuple(withheld) == IR2_KEYS and withheld['explanation_state'] == 'withheld' and withheld['explanation'] is None


def test_e105_display_loss_withholds_for_good(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    publication, account = kb_account(stack, 'e105')
    saved = m2.investigate('volume', alert['alert_id'])
    assert m2.investigation(saved['investigation_id'])['explanation_state'] == 'shown'
    # The ingestion owner has no public operation that changes display alone; the test writes the stored flag.
    execute(m2.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{can_display}','false') WHERE id=%s", (account.id,))
    first = m2.investigation(saved['investigation_id'])
    assert first['explanation_state'] == 'withheld' and first['knowledge']['members'][0] == {
        'observation_id': account.id, 'publication_id': publication['publication_id'], 'derivation_id': first['knowledge']['members'][0]['derivation_id'],
        'availability': 'unavailable', 'support_status': 'current', 'freshness': {'state': 'unknown', 'reason': None},
        'unknowns': ['context_support_unavailable'], 'unknown_count': 1}
    assert tuple(first['knowledge']['members'][0]) == SOURCE_FREE and first['knowledge']['assertions'] == []
    execute(m2.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{can_display}','true') WHERE id=%s", (account.id,))
    assert m2.investigation(saved['investigation_id'])['explanation_state'] == 'withheld'


def test_e135_e139_damage_and_loss(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    publication, account = kb_account(stack, 'e139')
    saved = m2.investigate('volume', alert['alert_id'])
    member = m2.recent.read_window(detection, OPERATOR)['observations'][0]['observation_id']
    # E135: a capture body of an alert window has the stored value 5.
    execute(m2.db, "UPDATE recent_x_observations SET body='5'::jsonb WHERE id=%s", (member,))
    data = m2.investigation(saved['investigation_id'])
    assert data['explanation_state'] == 'unreadable' and data['explanation'] is None
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is False
    assert len(m2.data(ir1('volume', alert['alert_id']))['investigations']) == 1


@pytest.mark.parametrize('damage', ['policy', 'scope'])
def test_e139_lost_support_wins_over_damage(stack, tmp_path, damage):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    publication, account = kb_account(stack, 'e139-' + damage)
    other, _ = kb_account(stack, 'e139-other-' + damage, native_id='cushion-other')
    saved = m2.investigate('volume', alert['alert_id'])
    capture = m2.recent.read_window(detection, OPERATOR)['observations'][0]
    m2.recent.withdraw(capture['native_id'], OPERATOR)
    if damage == 'policy':
        execute(m2.db, "UPDATE source_observations SET policy=repeat('9',5000)::jsonb WHERE id=%s", (account.id,))
    else:
        execute(m2.db, "UPDATE knowledge_query_results SET query_scope=repeat('9',5000)::jsonb")
    data = m2.investigation(saved['investigation_id'])
    assert data['explanation_state'] == 'withheld' and data['explanation'] is None
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is True
    assert data['knowledge'] == UNREADABLE
    assert other


# --- Requests and reasons --------------------------------------------------------------------

@pytest.mark.parametrize('query', ['synthetic=yes', 'synthetic=', 'synthetic=true&synthetic=true', 'include_synthetic=yes'])
def test_e23_synthetic_query_forms(stack, tmp_path, query):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = m2.investigate('volume', alert['alert_id'])
    assert m2.error(f'/alert-investigations/{saved["investigation_id"]}?{query}') == (400, None)


@pytest.mark.parametrize('bad', ['x', str(uuid.UUID(int=7)).upper(), '..%2f..'])
def test_e24_malformed_path_ids(stack, tmp_path, bad):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    assert m2.error(ir1('volume', bad)) == (404, 'monitoring_alert_not_found')
    assert m2.error(ir1('controversy', bad)) == (404, 'monitoring_semantic_alert_not_found')
    assert m2.error('/alert-investigations/' + bad) == (404, 'alert_investigation_not_found')
    assert m2.error(f'/windows/{bad}/promotions') == (404, 'monitoring_window_not_found')
    assert m2.error('/promotions/' + bad) == (404, 'monitoring_promotion_not_found')
    assert m2.error(ir1('sentiment', alert['alert_id'])) == (404, 'monitoring_alert_not_found')


def test_ac8_unknown_records_and_query_keys(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    unknown = str(uuid.uuid4())
    assert m2.error(ir1('volume', unknown)) == (404, 'monitoring_alert_not_found')
    assert m2.error(ir1('controversy', alert['alert_id'])) == (404, 'monitoring_semantic_alert_not_found')
    assert m2.error('/alert-investigations/' + unknown) == (404, 'alert_investigation_not_found')
    assert m2.error(f'/windows/{unknown}/promotions') == (404, 'monitoring_window_not_found')
    assert m2.error('/promotions/' + unknown) == (404, 'monitoring_promotion_not_found')
    for path in (ir1('volume', alert['alert_id']) + '?x=1', ir1('volume', alert['alert_id']) + '?limit=51', ir1('volume', alert['alert_id']) + '?limit=0',
                 f'/windows/{detection}/promotions?limit=1&limit=1', f'/promotions/{unknown}?limit=1'):
        assert m2.error(path) == (400, None)


def test_e41_the_closed_reason_list():
    assert M2_REASONS == ('monitoring_alert_not_found', 'monitoring_semantic_alert_not_found', 'alert_investigation_not_found', 'monitoring_window_not_found',
                          'monitoring_promotion_not_found', 'alert_investigation_request_conflict', 'alert_context_support_unavailable',
                          'alert_investigation_limit', 'retrieval_support_changed', 'synthetic_evidence_excluded', 'promotion_request_conflict',
                          'monitoring_promotion_limit', 'monitoring_state_unreadable', 'invalid_monitoring_request', 'invalid_monitoring_cursor',
                          'invalid_promotion_selection', 'monitoring_operator_required')
    from smi_ingestion.evidence import EvidenceError
    from smi_monitoring.recent.rules import StateUnreadable
    expected = {**dict.fromkeys(M2_REASONS[:5], (404, 'not_found', 'same-read')), **dict.fromkeys(M2_REASONS[5:12], (409, 'conflict', 'new-human-request')),
                M2_REASONS[12]: (409, 'conflict', 'operator-reconciliation'), **dict.fromkeys(M2_REASONS[13:16], (400, 'invalid_request', 'new-human-request')),
                M2_REASONS[16]: (503, 'configuration_required', 'configuration-required')}
    for code in M2_REASONS:
        fault = m2_fault(StateUnreadable() if code == 'monitoring_state_unreadable' else EvidenceError(code))
        assert (fault.status, fault.code, fault.detail['reason']) == (*expected[code][:2], code), code
    assert (m2_fault(EvidenceError('other_not_found')).status, m2_fault(EvidenceError('other_not_found')).detail['reason']) == (404, None)
    assert (m2_fault(EvidenceError('invalid_other')).status, m2_fault(EvidenceError('invalid_other')).detail['reason']) == (400, None)
    assert m2_fault(EvidenceError('something_else')).status == 503


# --- Envelopes -------------------------------------------------------------------------------

def test_e153_the_oldest_owner_check_bounds_the_lease(stack, tmp_path, monkeypatch):
    from datetime import datetime
    from smi_ingestion.support import IngestedEvidence
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_post(stack, 'e153', 'cushion Orbelle Lumen Serum')
    saved = m2.investigate('volume', alert['alert_id'])
    now = m2.recent.clock()
    ingestion, knowledge = IngestedEvidence.validity, KnowledgeQueries.validity

    def checked(original, seconds):
        def call(self, *args, **kwargs):
            return {**original(self, *args, **kwargs), 'checked_at': now - timedelta(seconds=seconds), 'expiries': []}
        return call
    # The owner check times are T for `recent_x` (the recent clock), T - 5 s for `ingestion` and T - 10 s for `knowledge`.
    monkeypatch.setattr(IngestedEvidence, 'validity', checked(ingestion, 5))
    monkeypatch.setattr(KnowledgeQueries, 'validity', checked(knowledge, 10))
    body = m2.get('/alert-investigations/' + saved['investigation_id'])
    assert body['content_state'] == 'governed' and set(body['frontier']) == {'recent_x', 'ingestion', 'knowledge'}
    assert datetime.fromisoformat(body['checked_at']) == now - timedelta(seconds=10)
    assert datetime.fromisoformat(body['display_valid_until']) == now + timedelta(seconds=20)


def test_e123_the_earliest_member_expiry_bounds_the_lease(stack, tmp_path, monkeypatch):
    from datetime import datetime
    from smi_ingestion.support import IngestedEvidence
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e123')
    saved = m2.investigate('volume', alert['alert_id'])
    now = m2.recent.clock()
    original = IngestedEvidence.validity

    def soon(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        # The KB member expires 5 s after the check; the alert windows expire later.
        expiry = now + timedelta(seconds=5)
        return {**result, 'checked_at': now, 'members': {key: {**value, 'expires_at': expiry} for key, value in result['members'].items()}}
    monkeypatch.setattr(IngestedEvidence, 'validity', soon)
    body = m2.get('/alert-investigations/' + saved['investigation_id'])
    assert body['content_state'] == 'governed'
    assert datetime.fromisoformat(body['display_valid_until']) == now + timedelta(seconds=5)


def test_e124_a_member_lost_before_the_composition_withholds(stack, tmp_path, monkeypatch):
    from smi_ingestion.support import IngestedEvidence
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    publication, account = kb_account(stack, 'e124')
    saved = m2.investigate('volume', alert['alert_id'])
    original = IngestedEvidence.validity

    def lost(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        return {**result, 'members': {key: {**value, 'can_display': False} for key, value in result['members'].items()}}
    monkeypatch.setattr(IngestedEvidence, 'validity', lost)
    body = m2.get('/alert-investigations/' + saved['investigation_id'])
    assert body['content_state'] == 'withheld'
    assert body['data'] == {'selection': {'kind': 'alert_investigation', 'investigation_id': saved['investigation_id']}, 'reason': 'unavailable'}
    monkeypatch.setattr(IngestedEvidence, 'validity', original)
    execute(m2.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{can_display}','false') WHERE id=%s", (account.id,))
    after = m2.get('/alert-investigations/' + saved['investigation_id'])
    assert after['content_state'] == 'governed' and tuple(after['data']['knowledge']['members'][0]) == SOURCE_FREE


def test_controversy_ir2_reads_its_one_window(stack, tmp_path):
    m2, alert, window = controversy_case(stack, tmp_path)
    saved = m2.investigate('controversy', alert['alert_id'])
    data = m2.investigation(saved['investigation_id'])
    assert data['alert']['method'] == 'controversy' and data['alert']['baseline_window_id'] is None
    assert [entry['window_id'] for entry in data['recent_dependencies']] == [window]


# --- S22-R1 C1: a stored time that the knowledge owner cannot decode ------------------------------------------------

@pytest.mark.parametrize('value', UNREADABLE_TIMES, ids=['infinity', 'year-10000'])
@pytest.mark.parametrize('name', list(KB_TIMES))
def test_s22_r1_c1_a_stored_time_that_cannot_be_read_is_unreadable(stack, tmp_path, name, value):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    _, account = kb_metric_account(stack, 'r1-c1', 'cushion-metric')
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    original = m2.investigation(saved)
    assert original['explanation_state'] == 'shown' and original['knowledge']['member_count'] == 1
    assert len(original['knowledge']['metrics']) == 1
    repair = damage_time(m2.db, name, account.id, value)
    data = m2.investigation(saved)
    assert data['knowledge'] == UNREADABLE and (data['explanation_state'], data['explanation']) == ('unreadable', None)
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is False
    repair()
    assert m2.investigation(saved) == original


def test_s22_r1_c1_an_unreadable_time_beside_a_revoked_member_withholds(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    _, damaged = kb_metric_account(stack, 'r1-c1-damaged', 'cushion-metric')
    _, revoked = kb_account(stack, 'r1-c1-revoked')
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    assert m2.investigation(saved)['knowledge']['member_count'] == 2
    # No public operation of the ingestion owner changes the revoked flag alone (as in E105).
    execute(m2.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{revoked}','true') WHERE id=%s", (revoked.id,))
    damage_time(m2.db, 'source_observations.captured_at', damaged.id, 'infinity')
    data = m2.investigation(saved)
    assert (data['explanation_state'], data['explanation']) == ('withheld', None)
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is True
