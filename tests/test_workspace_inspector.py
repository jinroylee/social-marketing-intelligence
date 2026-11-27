"""S10 campaign index, detail and governed inspector reads through ReviewApp's /api/v1 routes (real PostgreSQL)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from psycopg import sql as psql
from psycopg.types.json import Jsonb

from smi_campaigns import reads
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch, ObservationDraft, RunLimits, SourcePolicy, SourceReference
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_review import ReviewApp
from smi_review.preferences import LocalePreferences
from smi_review.workspace import decode_cursor, encode_cursor, excerpt, source_link
from test_campaigns import BRIEF, campaigns as campaigns_fixture, comparison
from test_evidence_sets import DATASET, HUMAN

campaigns = campaigns_fixture
TAMPER_TIMES = ('"9999-12-31T23:59:59-05:00"', '"0001-01-01T00:00:00+05:00"', '1' + '0' * 400, '1e400', 'true')


def get(app, path):
    response = app.api.handle('GET', '/api/v1' + path)
    return response.status, json.loads(response.body)


def sql(db, statement, parameters=()):
    with db.connect() as connection:
        cursor = connection.execute(statement, parameters)
        return cursor.fetchall() if cursor.description else None


@pytest.fixture
def workspace(campaigns):
    store = campaigns[0]
    LocalePreferences(store.db).migrate()
    created, view = comparison(campaigns)
    return ReviewApp(store.db), store, created, view


def candidate_with_support(store, view):
    """The first candidate with interpretation support rows (frozen fixture)."""
    for candidate in view['candidates']:
        rows = sql(store.db, 'SELECT observation_id,interpretation_id FROM comparison_support WHERE candidate_id=%s ORDER BY id',
                   (candidate['candidate_id'],))
        if rows and any(r['interpretation_id'] for r in rows):
            return candidate['candidate_id'], list(dict.fromkeys(str(r['observation_id']) for r in rows))
    raise AssertionError('fixture has no interpretation-supported candidate')


def set_policy(db, observation_id, expression, parameters=()):
    sql(db, psql.SQL('UPDATE source_observations SET policy={} WHERE id=%s').format(psql.SQL(expression)), (*parameters, observation_id))


def db_now(db):
    return sql(db, 'SELECT now() AS now')[0]['now']


def big_candidate(stack, store, created, count, rows_per_observation=1):
    """A frozen candidate over `count` new observations; the dataset rows are installed with SQL."""
    db, evidence, _, _ = stack
    run_id = evidence.start_run(Path('big-input.json'), 'big-digest-' + uuid.uuid4().hex, 'offline-test', RunLimits(max_requests=1000, max_pages=1000, max_records=1000))
    observations = []
    for index in range(count):
        observation = evidence.save(run_id, index, ObservationDraft(
            f'big-{index}', 'offline-test', 'simulated-source', 'v1', SourceReference(f'https://example.test/post/{index}'),
            b'{}', 'application/json', datetime(2026, 10, 1, tzinfo=UTC), None, SourcePolicy('local-test', True, True, True),
            False, {'scope': 'one_post'}), {'index': index + 1}, complete=index == count - 1)
        key = ExternalKey('test', 'public', 'content', f'big-{index}')
        CanonicalWriter(db).apply(observation.id, NormalizedBatch((key,), (
            FieldCandidate(key, 'handle', 'observed', f'handle-{index}', '$.handle'),
            FieldCandidate(key, 'caption', 'observed', f'caption {index}', '$.caption'),
        ), ()), 'offline-test:v1')
        observations.append(observation.id)
    evidence.finish(run_id, 'completed')
    dataset = 'big-' + uuid.uuid4().hex[:8]
    draft = sql(db, 'SELECT * FROM comparison_drafts WHERE campaign_id=%s ORDER BY prepared_at LIMIT 1', (created['campaign_id'],))[0]
    candidate_id, comparison_id = str(uuid.uuid4()), str(uuid.uuid4())
    with db.connect() as connection:
        connection.execute("INSERT INTO evidence_sets(workspace_id,dataset_id,digest,manifest,run_id,synthetic,importer_version,imported_by) "
                           "VALUES ('local',%s,'digest',%s,%s,FALSE,'test','test')",
                           (dataset, Jsonb({'expected_posts': count, 'expected_accounts': 1}), run_id))
        for position, observation_id in enumerate(observations):
            derivation = connection.execute('SELECT id FROM derivations WHERE observation_id=%s', (observation_id,)).fetchone()['id']
            connection.execute("INSERT INTO evidence_set_members VALUES ('local',%s,%s,%s,%s,%s,%s)",
                               (dataset, position, observation_id, run_id, observation_id, derivation))
        connection.execute('INSERT INTO comparison_drafts(id,campaign_id,brief_id,knowledge_run_id,dataset_id,dataset_digest,method_version,'
                           'request_id,request_digest,coverage,prepared_by,actor_kind) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                           (comparison_id, draft['campaign_id'], draft['brief_id'], draft['knowledge_run_id'], dataset, 'digest',
                            draft['method_version'], 'big-' + comparison_id, 'digest', Jsonb({}), 'test', 'automation'))
        body = {'judgments': [{'criterion_id': 'product-fit', 'label': 'Product', 'state': 'satisfied', 'required': True,
                               'unknown_handling': 'acknowledge', 'reason': 'r', 'support_ids': [], 'review_status': 'provisional'}],
                'unknowns': ['contracts']}
        connection.execute("INSERT INTO comparison_candidates(id,comparison_id,position,account_key,origin,body) VALUES (%s,%s,0,%s,'retrieved',%s)",
                           (candidate_id, comparison_id, Jsonb({'platform': 'test', 'namespace': 'public', 'kind': 'account', 'native_id': 'big'}),
                            Jsonb(body)))
        for observation_id in observations:
            assertions = connection.execute('SELECT f.id FROM field_assertions f JOIN derivations d ON d.id=f.derivation_id '
                                            'WHERE d.observation_id=%s ORDER BY f.field DESC', (observation_id,)).fetchall()
            for assertion in assertions[:rows_per_observation]:
                connection.execute('INSERT INTO comparison_support(candidate_id,observation_id,source_assertion_id) VALUES (%s,%s,%s)',
                                   (candidate_id, observation_id, assertion['id']))
    return candidate_id, observations


# --- AC1/AC2 index -------------------------------------------------------------------------------------------------

def start_campaign(store, objective):
    from dataclasses import replace
    return store.start(replace(BRIEF, objective=objective), HUMAN, request_id='start-' + uuid.uuid4().hex)


def test_index_pages_by_keyset_exactly_once_and_reports_input_counts(workspace):
    app, store, created, _ = workspace
    second = start_campaign(store, 'Second campaign')
    status, first = get(app, '/campaigns?limit=1')
    assert status == 200 and first['content_state'] == 'source_free' and first['allowed_actions'] == ['create_campaign']
    assert first['frontier'] is None and first['display_valid_until'] is None
    assert [c['campaign_id'] for c in first['data']['campaigns']] == [second['campaign_id']]
    assert set(first['data']['campaigns'][0]) == {'campaign_id', 'created_at', 'owner_id', 'brief_version', 'shortlist_version',
                                                   'objective', 'brand_id', 'target_market'}
    assert first['data']['inputs'] == {'dataset_count': 1, 'catalog_count': 1}
    assert set(first['data']) == {'campaigns', 'next_cursor', 'inputs'}
    status, page = get(app, '/campaigns?limit=1&cursor=' + first['data']['next_cursor'])
    assert [c['campaign_id'] for c in page['data']['campaigns']] == [created['campaign_id']]
    assert page['data']['next_cursor'] is None
    status, default = get(app, '/campaigns')
    assert len(default['data']['campaigns']) == 2 and default['data']['next_cursor'] is None


def test_index_order_ties_union_metamorphic_and_cap(workspace):
    app, store, created, _ = workspace
    for index in range(104):
        start_campaign(store, f'Campaign {index}')
    sql(store.db, "UPDATE campaigns SET created_at='2026-01-01T00:00:00Z' WHERE id IN (SELECT id FROM campaigns ORDER BY id LIMIT 2)")
    def pages(limit):
        ids, cursor = [], None
        while True:
            status, body = get(app, f'/campaigns?limit={limit}' + (f'&cursor={cursor}' if cursor else ''))
            assert status == 200 and len(body['data']['campaigns']) <= limit
            ids += [c['campaign_id'] for c in body['data']['campaigns']]
            cursor = body['data']['next_cursor']
            if cursor is None:
                return ids
    hundred, ten = pages(100), pages(10)
    assert len(hundred) == 105 == len(set(hundred)) and hundred == ten
    rows = sql(store.db, 'SELECT id FROM campaigns ORDER BY created_at DESC,id')
    assert hundred == [str(r['id']) for r in rows]
    assert hundred[103] in [c['campaign_id'] for c in get(app, '/campaigns?limit=100&cursor=' + get(app, '/campaigns?limit=100')[1]['data']['next_cursor'])[1]['data']['campaigns']]
    ties = [str(r['id']) for r in sql(store.db, "SELECT id FROM campaigns WHERE created_at='2026-01-01T00:00:00Z' ORDER BY id")]
    assert hundred[-2:] == ties


def test_campaign_saved_between_pages_and_past_end_cursor(workspace):
    app, store, created, _ = workspace
    start_campaign(store, 'B campaign')
    _, first = get(app, '/campaigns?limit=1')
    newer = start_campaign(store, 'C campaign')
    _, second = get(app, '/campaigns?limit=1&cursor=' + first['data']['next_cursor'])
    assert [c['campaign_id'] for c in second['data']['campaigns']] == [created['campaign_id']]
    assert newer['campaign_id'] not in json.dumps(second)
    past = encode_cursor((datetime(2000, 1, 1, tzinfo=UTC), str(uuid.uuid4())))
    status, body = get(app, '/campaigns?cursor=' + past)
    assert status == 200 and body['data']['campaigns'] == [] and body['data']['next_cursor'] is None


@pytest.mark.parametrize('query', ['limit=0', 'limit=101', 'limit=-1', 'limit=1e2', 'limit=%D9%A3', 'limit=' + '9' * 5000,
                                   'limit=+5', 'limit=05', 'limit=1_0', 'limit=%205', 'limit=5%20', 'limit=', 'limit=5&limit=6',
                                   'sort=created_at', 'lim=5', 'limi=5', 'workspace_id=other', 'actor=x', 'capabilities=a',
                                   'correlation_id=x', 'cursor=', 'cursor=%25%25%25', 'cursor=' + 'A' * 1100])
def test_index_rejects_bad_query_before_owner_reads(workspace, monkeypatch, query):
    app, store, _, _ = workspace
    monkeypatch.setattr(type(store), 'campaign_page', lambda *a, **k: pytest.fail('owner read'))
    status, body = get(app, '/campaigns?' + query)
    assert status == 400 and body['error']['code'] == 'invalid_request' and body['error']['retry_kind'] == 'new-human-request'


@pytest.mark.parametrize('cursor', [
    ['2026-01-01T00:00:00+00:00', 'not-a-uuid'], ['9999-12-31T23:59:59-05:00', str(uuid.uuid4())],
    ['0001-01-01T00:00:00+05:00', str(uuid.uuid4())], ['2026-01-01T00:00:00', str(uuid.uuid4())], {'a': 1}, [1, 2]])
def test_cursor_decoding_rejects_every_malformed_value(workspace, cursor):
    import base64
    app, _, _, _ = workspace
    token = base64.urlsafe_b64encode(json.dumps(cursor).encode()).decode().rstrip('=')
    assert get(app, '/campaigns?cursor=' + token)[0] == 400
    from smi_review.api import ApiFault
    with pytest.raises(ApiFault):
        decode_cursor(token)


def test_long_target_and_limit_bounds_in_owner(workspace):
    app, store, _, _ = workspace
    assert app.api.handle('GET', '/api/v1/campaigns?cursor=' + 'A' * 9000).status == 400
    for limit in (0, 101, True, '5'):
        with pytest.raises(EvidenceError) as raised:
            store.list_campaigns(HUMAN, limit=limit)
        assert raised.value.code == 'invalid_campaign_page'
    assert len(store.list_campaigns(HUMAN, limit=1)) == 1
    assert len(store.list_campaigns(HUMAN, limit=100)) == 1
    assert store.list_campaigns(HUMAN) == store.list_campaigns(HUMAN)


def test_unpaged_list_keeps_installed_behaviour_and_paged_marks_unreadable(workspace):
    app, store, created, _ = workspace
    other = start_campaign(store, 'Readable')
    before = store.list_campaigns(HUMAN)
    assert [c['campaign_id'] for c in before] == [other['campaign_id'], created['campaign_id']]
    sql(store.db, "UPDATE campaign_briefs SET document=document-'objective' WHERE campaign_id=%s", (created['campaign_id'],))
    with pytest.raises(KeyError):
        store.list_campaigns(HUMAN)
    status, body = get(app, '/campaigns')
    assert status == 200
    assert body['data']['campaigns'][1] == {'campaign_id': created['campaign_id'], 'unreadable': 'campaign_brief_unreadable'}
    assert body['data']['campaigns'][0]['campaign_id'] == other['campaign_id'] and 'objective' in body['data']['campaigns'][0]


def test_index_excerpt_bound_at_500(workspace):
    app, store, _, _ = workspace
    for length in (499, 500, 501):
        start_campaign(store, '新' * (length - 1) + '😀')
    _, body = get(app, '/campaigns?limit=100')
    by_objective = {c['objective']: c for c in body['data']['campaigns']}
    for length in (499, 500):
        assert 'truncated_fields' not in by_objective['新' * (length - 1) + '😀']
    cut = by_objective['新' * 500]
    assert cut['truncated_fields'] == ['objective'] and len(cut['objective']) == 500


def test_excerpt_function_bounds_text_only():
    value = {'objective': 'x' * 2001, 'campaign_id': 'y' * 3000, 'recorded_at': 'z' * 3000, 'kind': 'k' * 3000,
             'criteria': [{'label': 'l' * 2000, 'value': 'v' * 2001}], 'product_ids': ['p' * 3000]}
    result = excerpt(value, 2000)
    assert result['truncated_fields'] == ['objective'] and len(result['objective']) == 2000
    assert len(result['campaign_id']) == 3000 and len(result['recorded_at']) == 3000 and len(result['kind']) == 3000
    assert 'truncated_fields' not in result['criteria'][0] or result['criteria'][0]['truncated_fields'] == ['value']
    assert result['criteria'][0]['truncated_fields'] == ['value'] and len(result['criteria'][0]['label']) == 2000
    assert result['product_ids'] == ['p' * 3000]


# --- AC3 detail ----------------------------------------------------------------------------------------------------

def test_detail_is_source_free_lists_candidates_and_writes_nothing(workspace):
    app, store, created, view = workspace
    counts = sql(store.db, 'SELECT (SELECT count(*) FROM comparison_candidates WHERE body IS NOT NULL) AS bodies, '
                           '(SELECT sum(xmin::text::bigint) FROM comparison_candidates) AS versions')[0]
    status, body = get(app, f"/campaigns/{created['campaign_id']}")
    assert status == 200 and body['content_state'] == 'source_free'
    data = body['data']
    assert set(data) == {'campaign_id', 'owner_id', 'created_at', 'brief_version', 'shortlist_version', 'briefs', 'comparisons', 'shortlists'}
    assert body['allowed_actions'] == ['revise_brief', 'open_planning', 'inspect_comparison']
    comparison = data['comparisons'][0]
    assert comparison['source_mode'] == 'frozen_dataset'
    assert [c['candidate_id'] for c in comparison['candidates']] == [c['candidate_id'] for c in view['candidates']]
    assert all(set(c) == {'candidate_id', 'position'} for c in comparison['candidates'])
    text = json.dumps(data)
    for candidate in view['candidates']:
        if candidate['origin'] == 'retrieved':
            assert candidate['account_key']['native_id'] not in text
    assert 'Literal support in the selected captions' not in text and 'support_ids' not in text
    assert sql(store.db, 'SELECT (SELECT count(*) FROM comparison_candidates WHERE body IS NOT NULL) AS bodies, '
                         '(SELECT sum(xmin::text::bigint) FROM comparison_candidates) AS versions')[0] == counts


def test_detail_actions_per_actor_and_campaign(workspace):
    app, store, created, _ = workspace
    empty = start_campaign(store, 'No comparison')
    assert get(app, f"/campaigns/{empty['campaign_id']}")[1]['allowed_actions'] == ['revise_brief', 'open_planning']
    from smi_review.api import RequestContext
    result = app.workspace.campaign(RequestContext(ActorContext('local', 'worker', 'automation'), frozenset()), created['campaign_id'])
    assert result.allowed_actions == ('open_planning', 'inspect_comparison')


def test_detail_does_not_run_governed_reads_or_purge(workspace, monkeypatch):
    app, store, created, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    monkeypatch.setattr(type(store), 'read_comparison', lambda *a, **k: pytest.fail('governed read'))
    monkeypatch.setattr(type(store), 'read_ranking_assessment', lambda *a, **k: pytest.fail('governed read'))
    set_policy(store.db, observations[0], "jsonb_set(policy,'{can_retain}','false')")
    status, body = get(app, f"/campaigns/{created['campaign_id']}")
    assert status == 200 and body['content_state'] == 'source_free'
    assert sql(store.db, 'SELECT body IS NOT NULL AS kept FROM comparison_candidates WHERE id=%s', (candidate_id,))[0]['kept']


@pytest.mark.parametrize('path', ['/campaigns/..%2F..%2Fbootstrap', '/campaigns/ABCDEF00-0000-0000-0000-000000000000',
                                  '/evidence/candidates/ABCDEF00-0000-0000-0000-000000000000', '/evidence/candidates/x'])
def test_bad_paths_are_invalid_requests(workspace, path):
    assert get(workspace[0], path)[0] == 400


def test_detail_rejects_queries_and_unknown_or_foreign_campaigns(workspace):
    app, store, created, _ = workspace
    assert get(app, f"/campaigns/{created['campaign_id']}?x=1")[0] == 400
    status, body = get(app, f'/campaigns/{uuid.uuid4()}')
    assert status == 404 and body['error']['code'] == 'not_found' and body['error']['retry_kind'] == 'same-read'
    sql(store.db, "UPDATE campaigns SET workspace_id='other' WHERE id=%s", (created['campaign_id'],))
    status, body = get(app, f"/campaigns/{created['campaign_id']}")
    assert status == 404 and body['data'] == {}


def test_detail_unreadable_brief_and_excerpt(workspace):
    app, store, created, _ = workspace
    sql(store.db, "UPDATE campaign_briefs SET document=jsonb_set(document,'{criteria}','\"x\"') WHERE campaign_id=%s", (created['campaign_id'],))
    status, body = get(app, f"/campaigns/{created['campaign_id']}")
    assert status == 200
    assert body['data']['briefs'][0] == {'id': body['data']['briefs'][0]['id'], 'version': 1, 'unreadable': 'campaign_brief_unreadable'}
    fresh = start_campaign(store, 'o' * 3000)
    sql(store.db, "UPDATE campaign_briefs SET document=jsonb_set(document,'{criteria,0,label}',to_jsonb(repeat('l',3000))) WHERE campaign_id=%s",
        (fresh['campaign_id'],))
    document = get(app, f"/campaigns/{fresh['campaign_id']}")[1]['data']['briefs'][0]['document']
    assert document['truncated_fields'] == ['objective'] and len(document['objective']) == 2000
    assert document['criteria'][0]['truncated_fields'] == ['label'] and 'truncated_fields' not in document['criteria'][1]


def test_response_still_over_one_mib_is_the_known_limit(workspace):
    app, store, created, _ = workspace
    with store.db.connect() as connection:
        brief = connection.execute('SELECT * FROM campaign_briefs WHERE campaign_id=%s', (created['campaign_id'],)).fetchone()
        document = {**brief['document'], 'objective': 'o' * 2000, 'context': 'c' * 2000, 'original_input': 'i' * 2000}
        for version in range(2, 302):
            connection.execute('INSERT INTO campaign_briefs(id,campaign_id,version,document,request_id,request_digest,recorded_by) '
                               'VALUES (%s,%s,%s,%s,%s,%s,%s)', (str(uuid.uuid4()), created['campaign_id'], version, Jsonb(document),
                                                                f'r{version}', 'd', 'test'))
    status, body = get(app, f"/campaigns/{created['campaign_id']}")
    assert status == 500 and body['error']['code'] == 'response_too_large' and body['error']['retry_kind'] == 'configuration-required'


# --- AC4-AC7 inspector ---------------------------------------------------------------------------------------------

def inspect(app, candidate_id, query=''):
    return get(app, f'/evidence/candidates/{candidate_id}{query}')


def test_inspector_governed_bases_frontier_and_deadline(workspace):
    app, store, created, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    status, body = inspect(app, candidate_id)
    assert status == 200 and body['content_state'] == 'governed' and body['allowed_actions'] == [] and 'receipt' not in body
    assert set(body['frontier']) == {'campaigns', 'ingestion', 'knowledge'}
    checked = datetime.fromisoformat(body['checked_at'])
    assert datetime.fromisoformat(body['display_valid_until']) == checked + timedelta(seconds=30)
    data = body['data']
    assert data['selection']['kind'] == 'comparison_candidate' and data['selection']['candidate_id'] == candidate_id
    assert data['selection']['campaign_id'] == created['campaign_id'] and data['selection']['origin'] in {'retrieved', 'both'}
    assert data['availability'] == 'available' and data['body_state'] == 'shown'
    assert [m['observation_id'] for m in data['members']] == observations
    assert all(set(m) == {'observation_id', 'assertion_ids', 'interpretation_ids', 'availability', 'reason'} for m in data['members'])
    assert data['total_members'] == data['returned_members'] == len(observations) and data['truncated'] is False
    assert data['observed'] and {'published_at', 'captured_at', 'source_as_of', 'ingested_at', 'derived_at'} <= set(data['observed'][0])
    assert data['derived']['interpretations'] and data['derived']['judgments'] is not None
    assert data['human']['criteria'][0]['criterion_id'] == 'product-fit' and data['human']['version'] == 1
    assert data['derived']['criteria_profile'] is None
    stored = sql(store.db, 'SELECT body FROM comparison_candidates WHERE id=%s', (candidate_id,))[0]['body']
    assert [j['criterion_id'] for j in data['derived']['judgments']] == [j['criterion_id'] for j in stored['judgments']]
    assert data['derived']['unknowns'] == stored['unknowns']


def test_inspector_query_and_path_rules(workspace):
    app, store, _, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    for query in ('?synthetic=1', '?synthetic=true&synthetic=false', '?purpose=process', '?actor_id=x', '?workspace=other'):
        assert inspect(app, candidate_id, query)[0] == 400
    assert inspect(app, candidate_id, '?synthetic=false')[1]['content_state'] == 'governed'
    comparison_id = view['comparison_id']
    assert inspect(app, comparison_id)[0] == 404 and inspect(app, uuid.uuid4())[0] == 404


def test_one_member_withdrawn_gives_partial_without_leakage(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 3)
    _, before = inspect(app, candidate_id)
    withdrawn = observations[0]
    values = [i['value'] for i in before['data']['observed'] if i['observation_id'] == withdrawn]
    set_policy(store.db, withdrawn, "jsonb_set(policy,'{can_display}','false')")
    status, body = inspect(app, candidate_id)
    data = body['data']
    assert body['content_state'] == 'governed' and data['availability'] == 'partial'
    member = next(m for m in data['members'] if m['observation_id'] == withdrawn)
    assert member['availability'] == 'unavailable' and member['reason'] == 'source_policy_denied'
    assert all(i['observation_id'] != withdrawn for i in data['observed'])
    assert data['body_state'] == 'withheld_member_unavailable' and data['derived']['judgments'] is None and data['derived']['unknowns'] is None
    text = json.dumps(data)
    assert all(json.dumps(v) not in text for v in values if v)


def test_all_members_withdrawn_is_withheld_without_account_identity(workspace):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    account = sql(store.db, 'SELECT account_key FROM comparison_candidates WHERE id=%s', (candidate_id,))[0]['account_key']
    for observation_id in observations:
        set_policy(store.db, observation_id, "jsonb_set(policy,'{revoked}','true')")
    status, body = inspect(app, candidate_id)
    assert status == 200 and body['content_state'] == 'withheld' and body['frontier'] is None
    data = body['data']
    assert set(data) == {'selection', 'reason', 'availability', 'members'}
    assert data['selection'] == {'kind': 'comparison_candidate', 'candidate_id': candidate_id}
    assert data['reason'] == 'restricted' and data['availability'] == 'unavailable'
    assert all(m['reason'] == 'source_policy_denied' for m in data['members'])
    assert account['native_id'] not in json.dumps(body)


def test_expired_member_is_denied_and_deadline_from_permitted_members(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    now = db_now(store.db)
    set_policy(store.db, observations[0], "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", ((now - timedelta(seconds=1)).isoformat(),))
    later = now + timedelta(seconds=12)
    set_policy(store.db, observations[1], "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", (later.isoformat(),))
    status, body = inspect(app, candidate_id)
    data = body['data']
    assert data['members'][0]['reason'] == 'source_policy_denied' and data['availability'] == 'partial'
    assert datetime.fromisoformat(body['display_valid_until']) == later
    assert data['members'][1]['availability'] == 'available' and all(i['observation_id'] != observations[0] for i in data['observed'])


def test_member_without_expiry_or_with_old_capture_has_max_age_deadline(workspace):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    sql(store.db, "UPDATE source_observations SET captured_at='2024-01-01T00:00:00Z' WHERE id=ANY(%s::uuid[])", (observations,))
    _, body = inspect(app, candidate_id)
    assert datetime.fromisoformat(body['display_valid_until']) == datetime.fromisoformat(body['checked_at']) + timedelta(seconds=30)


def test_expiry_ten_seconds_ahead_bounds_deadline(workspace):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    expiry = db_now(store.db) + timedelta(seconds=10)
    for observation_id in observations:
        set_policy(store.db, observation_id, "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", (expiry.isoformat(),))
    _, body = inspect(app, candidate_id)
    assert datetime.fromisoformat(body['display_valid_until']) == expiry


@pytest.mark.parametrize('value', TAMPER_TIMES, ids=['max-utc', 'min-utc', '10e400', '1e400', 'boolean'])
def test_tampered_policy_expiry_is_unreadable_and_purges_nothing(workspace, value):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    set_policy(store.db, observations[0], f"jsonb_set(policy,'{{expires_at}}','{value}'::jsonb)")
    status, body = inspect(app, candidate_id)
    assert status == 200
    member = body['data']['members'][0] if body['content_state'] == 'governed' else body['data']['members'][0]
    assert member['availability'] == 'unavailable' and member['reason'] == 'source_policy_unreadable'
    assert all(i['observation_id'] != observations[0] for i in body['data'].get('observed', []))
    assert sql(store.db, 'SELECT body IS NOT NULL AS kept FROM comparison_candidates WHERE id=%s', (candidate_id,))[0]['kept']


@pytest.mark.parametrize('expression', [
    "jsonb_set(policy,'{can_display}','\"true\"')", "policy-'can_display'", "'null'::jsonb", "policy-'context_id'",
    "jsonb_set(policy,'{revoked}','\"false\"')", "jsonb_set(policy,'{can_retain}','\"true\"')",
    "jsonb_set(policy,'{can_display}',('1'||repeat('0',5000))::jsonb)", "jsonb_set(policy,'{can_display}',('-1'||repeat('0',5000))::jsonb)"])
def test_tampered_policy_fields_are_unreadable_and_transaction_stays_usable(workspace, expression):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    set_policy(store.db, observations[0], expression)
    status, body = inspect(app, candidate_id)
    assert status == 200
    assert body['data']['members'][0]['reason'] == 'source_policy_unreadable'
    if len(observations) > 1:
        assert body['content_state'] == 'governed' and body['data']['members'][1]['availability'] == 'available'
        assert body['data']['body_state'] == 'withheld_member_unavailable'
    assert sql(store.db, 'SELECT body IS NOT NULL AS kept FROM comparison_candidates WHERE id=%s', (candidate_id,))[0]['kept']


@pytest.mark.parametrize('depth', [5000, 10000])
def test_deeply_nested_policy_is_unreadable(workspace, depth):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    set_policy(store.db, observations[0], '%s::jsonb', ('[' * depth + ']' * depth,))
    status, body = inspect(app, candidate_id)
    assert status == 200 and body['data']['members'][0]['reason'] == 'source_policy_unreadable'


@pytest.mark.parametrize('expression', ["jsonb_set(body,'{judgments}','\"x\"')", "'\"x\"'::jsonb", "'[]'::jsonb", "'{}'::jsonb",
                                        "jsonb_set(body,'{judgments,0,state}',('1'||repeat('0',4999))::jsonb)",
                                        "jsonb_set(body,'{judgments,0,state}',('1'||repeat('0',4299))::jsonb)",
                                        "jsonb_set(body,'{judgments,0,support_ids}',('1'||repeat('0',400))::jsonb)",
                                        "jsonb_set(body,'{unknowns}',('1'||repeat('0',4999))::jsonb)"])
def test_tampered_body_is_unreadable_and_rest_stays(workspace, expression):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    sql(store.db, psql.SQL('UPDATE comparison_candidates SET body={} WHERE id=%s').format(psql.SQL(expression)), (candidate_id,))
    status, body = inspect(app, candidate_id)
    data = body['data']
    assert status == 200 and body['content_state'] == 'governed'
    assert data['body_state'] == 'unreadable' and data['derived']['judgments'] is None and data['derived']['unknowns'] is None
    assert data['availability'] == 'available' and [m['observation_id'] for m in data['members']] == observations


# The account key is in a unique btree index (2,704-byte rows), so depth 800 is near the deepest storable value.
@pytest.mark.parametrize('value', ['1' + '0' * 400, '[' * 800 + ']' * 800], ids=['10e400', 'depth-800'])
def test_tampered_account_key_is_unreadable_identity(workspace, value):
    app, store, created, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    sql(store.db, 'UPDATE comparison_candidates SET account_key=%s::jsonb WHERE id=%s', (value, candidate_id))
    status, body = inspect(app, candidate_id)
    assert status == 200 and body['data']['selection'] == {
        'kind': 'comparison_candidate', 'candidate_id': candidate_id, 'comparison_id': view['comparison_id'],
        'campaign_id': created['campaign_id'], 'unreadable': 'candidate_identity_unreadable'}


def test_unreadable_brief_in_human_basis(workspace):
    app, store, created, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    sql(store.db, "UPDATE campaign_briefs SET document=document-'objective' WHERE campaign_id=%s", (created['campaign_id'],))
    _, body = inspect(app, candidate_id)
    assert body['data']['human'] == {'brief_id': view['brief_id'], 'unreadable': 'campaign_brief_unreadable'}


def test_superseded_and_withdrawn_interpretation_members(workspace):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    sql(store.db, 'UPDATE derivations SET active=FALSE WHERE observation_id=%s', (observations[0],))
    _, body = inspect(app, candidate_id)
    member = body['data']['members'][0]
    assert member['availability'] == 'review_required' and member['reason'] == 'superseded_review_required'
    assert all(i['observation_id'] != observations[0] for i in body['data']['observed'])
    if len(observations) == 1:
        assert body['data']['availability'] == 'review_required'
    assert body['data']['body_state'] == 'withheld_review_required'
    sql(store.db, 'UPDATE derivations SET active=TRUE WHERE observation_id=%s', (observations[0],))
    interpretation = sql(store.db, 'SELECT interpretation_id FROM comparison_support WHERE candidate_id=%s AND interpretation_id IS NOT NULL '
                                   'ORDER BY id LIMIT 1', (candidate_id,))[0]['interpretation_id']
    owner = str(sql(store.db, 'SELECT observation_id FROM knowledge_assertions WHERE id=%s', (interpretation,))[0]['observation_id'])
    sql(store.db, "UPDATE knowledge_assertions SET support_state='withdrawn' WHERE id=%s", (interpretation,))
    _, body = inspect(app, candidate_id)
    data = body['data'] if body['content_state'] == 'governed' else body['data']
    member = next(m for m in data['members'] if m['observation_id'] == owner)
    assert member['availability'] == 'unavailable' and member['reason'] == 'superseded_review_required'


def test_retention_loss_purges_body_permanently(workspace):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    set_policy(store.db, observations[-1], "jsonb_set(policy,'{can_retain}','false')")
    _, body = inspect(app, candidate_id)
    data = body['data']
    member = data['members'][-1]
    assert member['availability'] == 'unavailable' and member['reason'] == 'source_policy_denied'
    assert sql(store.db, 'SELECT body FROM comparison_candidates WHERE id=%s', (candidate_id,))[0]['body'] is None
    set_policy(store.db, observations[-1], "jsonb_set(policy,'{can_retain}','true')")
    _, body = inspect(app, candidate_id)
    if body['content_state'] == 'governed':
        assert body['data']['body_state'] == 'purged'


def test_synthetic_dataset_and_member_are_withheld_whole(workspace):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    sql(store.db, 'UPDATE source_observations SET synthetic=TRUE WHERE id=%s', (observations[-1],))
    status, body = inspect(app, candidate_id)
    assert body['content_state'] == 'withheld' and body['data'] == {
        'selection': {'kind': 'comparison_candidate', 'candidate_id': candidate_id}, 'reason': 'restricted',
        'exclusion': 'synthetic_evidence_excluded'}
    assert inspect(app, candidate_id, '?synthetic=true')[1]['content_state'] == 'governed'
    sql(store.db, 'UPDATE source_observations SET synthetic=FALSE WHERE id=%s', (observations[-1],))
    sql(store.db, 'UPDATE evidence_sets SET synthetic=TRUE')
    assert inspect(app, candidate_id)[1]['data'] == body['data']


def test_frozen_manifest_mismatch_is_withheld_unavailable(workspace):
    app, store, _, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    sql(store.db, "UPDATE evidence_sets SET manifest=jsonb_set(manifest,'{expected_posts}','1000')")
    status, body = inspect(app, candidate_id)
    assert status == 200 and body['content_state'] == 'withheld'
    assert body['data'] == {'selection': {'kind': 'comparison_candidate', 'candidate_id': candidate_id}, 'reason': 'unavailable'}


def test_invalid_owner_metadata_is_withheld_unavailable(workspace, monkeypatch):
    from smi_knowledge import KnowledgeQueries
    app, store, _, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    original = KnowledgeQueries.validity
    monkeypatch.setattr(KnowledgeQueries, 'validity', lambda *a, **k: {**original(*a, **k), 'frontier': ''})
    status, body = inspect(app, candidate_id)
    assert body['content_state'] == 'withheld'
    assert body['data'] == {'selection': {'kind': 'comparison_candidate', 'candidate_id': candidate_id}, 'reason': 'unavailable'}


def test_router_takes_request_time_from_owner_transaction(workspace):
    app, store, _, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    app.api.clock = lambda: datetime.now(UTC) - timedelta(seconds=2)
    _, body = inspect(app, candidate_id)
    assert body['content_state'] == 'governed'


def test_marketer_known_candidate_without_support_is_source_free_empty(workspace):
    app, store, _, view = workspace
    empty = [c['candidate_id'] for c in view['candidates']
             if not sql(store.db, 'SELECT 1 FROM comparison_support WHERE candidate_id=%s', (c['candidate_id'],))]
    if not empty:
        # The marketer-known candidate shape that build_comparison saves when an account has no post in the dataset.
        empty = [str(uuid.uuid4())]
        body = {'judgments': [{'criterion_id': 'product-fit', 'label': 'Product', 'state': 'unknown', 'required': True, 'unknown_handling': 'acknowledge',
                               'reason': 'none', 'support_ids': [], 'review_status': 'not_assessable'}], 'unknowns': ['criterion:product-fit']}
        sql(store.db, "INSERT INTO comparison_candidates(id,comparison_id,position,account_key,origin,body) VALUES (%s,%s,99,%s,'marketer_known',%s)",
            (empty[0], view['comparison_id'], Jsonb({'platform': 'tiktok', 'namespace': 'web:public', 'kind': 'account', 'native_id': 'absent'}), Jsonb(body)))
    status, body = inspect(app, empty[0])
    data = body['data']
    assert status == 200 and body['content_state'] == 'source_free'
    assert data['members'] == [] and data['total_members'] == 0 and data['availability'] is None
    assert data['derived']['judgments'] and all(j['state'] == 'unknown' for j in data['derived']['judgments'])


def test_frontier_changes_only_for_member_state_events(workspace):
    app, store, created, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    first = inspect(app, candidate_id)[1]['frontier']
    assert inspect(app, candidate_id)[1]['frontier'] == first
    other = next(str(r['observation_id']) for r in sql(store.db, 'SELECT observation_id FROM evidence_set_members')
                 if str(r['observation_id']) not in observations)
    set_policy(store.db, other, "jsonb_set(policy,'{can_display}','false')")
    start_campaign(store, 'unrelated')
    LocalePreferences(store.db).save(app.actor, request_id=str(uuid.uuid4()), expected_head=None, locale='ko')
    assert inspect(app, candidate_id)[1]['frontier'] == first
    assert ReviewApp(store.db).api.handle('GET', f'/api/v1/evidence/candidates/{candidate_id}').body and \
        json.loads(ReviewApp(store.db).api.handle('GET', f'/api/v1/evidence/candidates/{candidate_id}').body)['frontier'] == first
    events = [("jsonb_set(policy,'{expires_at}','\"2999-01-01T00:00:00+00:00\"')", 'ingestion'),
              ("jsonb_set(policy,'{can_process}','false')", 'ingestion')]
    current = first
    for expression, owner in events:
        set_policy(store.db, observations[0], expression)
        changed = inspect(app, candidate_id)[1]['frontier']
        assert changed[owner] != current[owner]
        current = changed
    sql(store.db, 'UPDATE derivations SET active=FALSE WHERE observation_id=%s', (observations[0],))
    changed = inspect(app, candidate_id)[1]['frontier']
    assert changed['ingestion'] != current['ingestion']


def test_truncation_at_one_hundred_observations(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 101)
    _, body = inspect(app, candidate_id)
    data = body['data']
    assert body['content_state'] == 'governed'
    assert data['total_members'] == 101 and data['returned_members'] == 100 and data['truncated'] is True
    assert [m['observation_id'] for m in data['members']] == observations[:100]
    assert observations[100] not in json.dumps(data)
    assert data['body_state'] == 'withheld_truncated' and data['derived']['judgments'] is None
    set_policy(store.db, observations[100], "jsonb_set(policy,'{can_display}','false')")
    later = inspect(app, candidate_id)[1]
    assert later['data']['availability'] == 'available' and observations[100] not in json.dumps(later['data'])
    expiry = db_now(store.db) + timedelta(seconds=5)
    set_policy(store.db, observations[100], "jsonb_set(jsonb_set(policy,'{can_display}','true'),'{expires_at}',to_jsonb(%s::text))",
               (expiry.isoformat(),))
    late = inspect(app, candidate_id)[1]
    assert datetime.fromisoformat(late['display_valid_until']) == datetime.fromisoformat(late['checked_at']) + timedelta(seconds=30)


def test_truncation_counts_observations_not_support_rows(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 60, rows_per_observation=2)
    data = inspect(app, candidate_id)[1]['data']
    assert data['total_members'] == 60 and data['returned_members'] == 60 and data['truncated'] is False
    assert data['body_state'] == 'shown' and all(len(m['assertion_ids']) == 2 for m in data['members'])
    candidate_id, observations = big_candidate(stack, store, created, 101, rows_per_observation=2)
    data = inspect(app, candidate_id)[1]['data']
    assert data['total_members'] == 101 and data['returned_members'] == 100 and data['body_state'] == 'withheld_truncated'
    assert all(len(m['assertion_ids']) == 2 for m in data['members'])


def test_member_beyond_cap_feeds_purge_and_synthetic_check(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 101)
    sql(store.db, 'UPDATE source_observations SET synthetic=TRUE WHERE id=%s', (observations[100],))
    body = inspect(app, candidate_id)[1]
    assert body['content_state'] == 'withheld' and body['data']['exclusion'] == 'synthetic_evidence_excluded'
    sql(store.db, 'UPDATE source_observations SET synthetic=FALSE WHERE id=%s', (observations[100],))
    set_policy(store.db, observations[100], "jsonb_set(policy,'{can_retain}','false')")
    data = inspect(app, candidate_id)[1]['data']
    assert data['body_state'] == 'purged' and observations[100] not in json.dumps(data)
    assert sql(store.db, 'SELECT body FROM comparison_candidates WHERE id=%s', (candidate_id,))[0]['body'] is None
    set_policy(store.db, observations[100], "jsonb_set(policy,'{can_retain}','true')")
    assert inspect(app, candidate_id)[1]['data']['body_state'] == 'purged'


def test_mixed_member_states_and_all_returned_blocked(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 101)
    set_policy(store.db, observations[0], "jsonb_set(policy,'{can_display}','false')")
    sql(store.db, 'UPDATE derivations SET active=FALSE WHERE observation_id=%s', (observations[1],))
    data = inspect(app, candidate_id)[1]['data']
    assert data['availability'] == 'partial' and data['truncated'] and data['body_state'] == 'withheld_truncated'
    assert data['members'][0]['reason'] == 'source_policy_denied'
    assert data['members'][1] == {**data['members'][1], 'availability': 'review_required', 'reason': 'superseded_review_required'}
    sql(store.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{can_display}','false') WHERE id=ANY(%s::uuid[])", (observations[:100],))
    body = inspect(app, candidate_id)[1]
    assert body['content_state'] == 'withheld' and body['data']['reason'] == 'restricted' and len(body['data']['members']) == 100


def test_inspector_excerpt_and_source_links(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 3)
    sql(store.db, "UPDATE field_assertions SET value=to_jsonb(repeat('c',2001)) WHERE field='handle' AND derivation_id IN "
                  '(SELECT id FROM derivations WHERE observation_id=%s)', (observations[0],))
    references = ['https://user:pw@example.com/p', '//evil.test/p', 'https:evil', 'HTTPS://EXAMPLE.COM/p']
    for observation_id, reference in zip(observations, references, strict=False):
        sql(store.db, 'UPDATE source_observations SET reference=%s WHERE id=%s', (reference, observation_id))
    data = inspect(app, candidate_id)[1]['data']
    item = data['observed'][0]
    assert len(item['value']) == 2000 and item['truncated_fields'] == ['value']
    assert [i['source_reference'] for i in data['observed']] == [None, None, None]
    sql(store.db, 'UPDATE source_observations SET reference=%s WHERE id=%s', ('HTTPS://EXAMPLE.COM/p', observations[0]))
    assert inspect(app, candidate_id)[1]['data']['observed'][0]['source_reference'] == 'HTTPS://EXAMPLE.COM/p'


@pytest.mark.parametrize('reference,expected', [
    ('https://user:pw@example.com/p', None), ('//evil.test/p', None), ('https:evil', None), (12, None), ('javascript:alert(1)', None),
    ('HTTPS://EXAMPLE.COM/p', 'HTTPS://EXAMPLE.COM/p'), ('http://127.0.0.1:8765/campaigns/new', 'http://127.0.0.1:8765/campaigns/new'),
    ('https://example.com/a b"onclick=', 'https://example.com/a b"onclick='), ('http://[::1', None),
    ('http://:80/p', None), ('https://:443', None), ('http://user@:80/p', None), ('http://@example.com/p', None)])
def test_source_link_validation(reference, expected):
    assert source_link(reference) == expected


def test_foreign_workspace_candidate_is_not_found(workspace):
    app, store, created, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    sql(store.db, "UPDATE campaigns SET workspace_id='other' WHERE id=%s", (created['campaign_id'],))
    status, body = inspect(app, candidate_id)
    assert status == 404 and body['data'] == {} and candidate_id not in json.dumps(body)


def test_existing_owner_readers_are_unchanged(workspace):
    app, store, created, view = workspace
    assert store.read_comparison(view['comparison_id'], HUMAN) == view
    before = store.read_campaign(created['campaign_id'], HUMAN)
    inspect(app, candidate_with_support(store, view)[0])
    assert store.read_campaign(created['campaign_id'], HUMAN) == before
    assert app.evidence.statuses(DATASET, HUMAN) == app.evidence.statuses(DATASET, HUMAN)


def test_validity_ports_reject_bad_selections(workspace):
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgeQueries
    app, store, _, _ = workspace
    for references in ((), (('x', 'y'),), ((str(uuid.uuid4()), str(uuid.uuid4())),) * 2):
        with pytest.raises(EvidenceError):
            IngestedEvidence(store.db).validity(references, HUMAN)
    with pytest.raises(EvidenceError):
        IngestedEvidence(store.db).validity(((str(uuid.uuid4()), str(uuid.uuid4())),), HUMAN)
    with pytest.raises(EvidenceError):
        KnowledgeQueries(store.db).validity([str(uuid.uuid4())], HUMAN)
    with pytest.raises(EvidenceError):
        app.evidence.validity(DATASET, [str(uuid.uuid4())], HUMAN)
    with pytest.raises(EvidenceError):
        store.read_candidate_evidence('x', HUMAN)
    with pytest.raises(EvidenceError):
        reads.campaign_page(store, HUMAN, after=('x', 'y'), limit=1)


def test_expiry_passing_during_the_request_is_denied_or_bounds_the_deadline(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    expiry = db_now(store.db) + timedelta(milliseconds=20)
    set_policy(store.db, observations[0], "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", (expiry.isoformat(),))
    body = inspect(app, candidate_id)[1]
    checked, member = datetime.fromisoformat(body['checked_at']), body['data']['members'][0]
    if expiry <= checked:
        assert member['reason'] == 'source_policy_denied'
        assert datetime.fromisoformat(body['display_valid_until']) == checked + timedelta(seconds=30)
    else:
        assert member['availability'] == 'available' and datetime.fromisoformat(body['display_valid_until']) == expiry


def test_frontier_changes_for_every_listed_member_event(stack, workspace):
    from smi_knowledge import KnowledgeQueries
    app, store, created, view = workspace
    candidate_id, observations = big_candidate(stack, store, created, 3)
    member = observations[0]
    # Each event changes stored state; a revocation purges retrieval terms, so it comes last.
    events = [
        ("jsonb_set(policy,'{can_process}','false')", None), ("jsonb_set(policy,'{can_display}','false')", None),
        ("jsonb_set(policy,'{expires_at}','\"2999-01-01T00:00:00+00:00\"')", None),
        (None, 'UPDATE source_observations SET retrieval_purged=TRUE WHERE id=%s'),
        (None, 'UPDATE derivations SET active=FALSE WHERE observation_id=%s'),
        ("jsonb_set(policy,'{revoked}','true')", None)]
    current = inspect(app, candidate_id)[1]['frontier']
    for policy, statement in events:
        if policy:
            set_policy(store.db, member, policy)
        else:
            sql(store.db, statement, (member,))
        changed = inspect(app, candidate_id)[1]['frontier']
        assert changed['ingestion'] != current['ingestion'], policy or statement
        current = changed
    fresh, members = big_candidate(stack, store, created, 2)
    current = inspect(app, fresh)[1]['frontier']
    set_policy(store.db, members[1], "jsonb_set(policy,'{can_retain}','false')")
    changed = inspect(app, fresh)[1]['frontier']
    assert changed['ingestion'] != current['ingestion'] and changed['campaigns'] != current['campaigns']
    supported, _ = candidate_with_support(store, view)
    interpretation = str(sql(store.db, 'SELECT interpretation_id FROM comparison_support WHERE candidate_id=%s AND interpretation_id IS NOT NULL '
                                       'LIMIT 1', (supported,))[0]['interpretation_id'])
    before = KnowledgeQueries(store.db).validity([interpretation], HUMAN)['frontier']
    sql(store.db, "UPDATE knowledge_assertions SET support_state='withdrawn' WHERE id=%s", (interpretation,))
    assert KnowledgeQueries(store.db).validity([interpretation], HUMAN)['frontier'] != before


def test_frontier_stays_for_every_listed_unrelated_event(stack, workspace):
    import time
    from dataclasses import replace
    app, store, created, _ = workspace
    candidate_id, _ = big_candidate(stack, store, created, 2)
    first = inspect(app, candidate_id)[1]['frontier']
    store.revise_brief(created['campaign_id'], replace(BRIEF, objective='Revised objective'), HUMAN, expected_version=1,
                       request_id='revision-' + uuid.uuid4().hex)
    big_candidate(stack, store, created, 1)
    time.sleep(5)
    assert inspect(app, candidate_id)[1]['frontier'] == first


def test_expiries_beyond_max_age_keep_the_max_age_deadline(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    now = db_now(store.db)
    for observation_id, seconds in zip(observations, (40, 50), strict=True):
        set_policy(store.db, observation_id, "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", ((now + timedelta(seconds=seconds)).isoformat(),))
    body = inspect(app, candidate_id)[1]
    assert datetime.fromisoformat(body['display_valid_until']) == datetime.fromisoformat(body['checked_at']) + timedelta(seconds=30)


def test_shortlist_and_brief_ids_are_not_selections_and_shortlist_save_keeps_frontier(workspace):
    from test_campaigns import save
    app, store, created, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    first = inspect(app, candidate_id)[1]['frontier']
    shortlist = save(store, view, confirmed=False)
    assert inspect(app, shortlist['shortlist_id'])[0] == 404 and inspect(app, created['brief_id'])[0] == 404
    assert inspect(app, candidate_id)[1]['frontier'] == first


def test_metrics_only_member_has_no_assertion_and_no_observed_item(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    sql(store.db, 'UPDATE comparison_support SET source_assertion_id=NULL WHERE candidate_id=%s AND observation_id=%s', (candidate_id, observations[0]))
    data = inspect(app, candidate_id)[1]['data']
    assert data['members'][0] == {'observation_id': observations[0], 'assertion_ids': [], 'interpretation_ids': [],
                                  'availability': 'available', 'reason': None}
    assert all(item['observation_id'] != observations[0] for item in data['observed'])
    assert any(item['observation_id'] == observations[1] for item in data['observed'])


def test_expired_and_superseded_members_together(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    now = db_now(store.db)
    set_policy(store.db, observations[0], "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", ((now - timedelta(seconds=1)).isoformat(),))
    later = now + timedelta(seconds=12)
    set_policy(store.db, observations[1], "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", (later.isoformat(),))
    sql(store.db, 'UPDATE derivations SET active=FALSE WHERE observation_id=%s', (observations[1],))
    body = inspect(app, candidate_id)[1]
    data = body['data']
    assert body['content_state'] == 'governed' and data['availability'] == 'partial'
    assert data['members'][0]['reason'] == 'source_policy_denied'
    assert data['members'][1]['availability'] == 'review_required'
    assert datetime.fromisoformat(body['display_valid_until']) == later


def test_generated_criteria_profile_is_derived_and_human_basis_stays_the_brief(workspace):
    app, store, created, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    interpretation = str(uuid.uuid4())
    profile = {'criteria': [{'id': 'generated-1', 'label': 'Generated label', 'kind': 'product_mention', 'value': 'x'}]}
    sql(store.db, "INSERT INTO campaign_criteria_interpretations(id,campaign_id,brief_id,request_id,request_digest,requested_by,status,executable_profile) "
                  "VALUES (%s,%s,%s,'r','d','test','succeeded',%s)", (interpretation, created['campaign_id'], created['brief_id'], Jsonb(profile)))
    sql(store.db, 'UPDATE comparison_drafts SET criteria_interpretation_id=%s WHERE id=%s', (interpretation, view['comparison_id']))
    data = inspect(app, candidate_id)[1]['data']
    assert data['derived']['criteria_profile'] == {'interpretation_id': interpretation, 'criteria': profile['criteria']}
    assert [c['criterion_id'] for c in data['human']['criteria']] == [c.id for c in BRIEF.criteria]
    assert 'generated-1' not in json.dumps(data['human'])


def test_frozen_partial_frontier_owners(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    set_policy(store.db, observations[0], "jsonb_set(policy,'{can_display}','false')")
    body = inspect(app, candidate_id)[1]
    assert body['data']['availability'] == 'partial' and set(body['frontier']) == {'campaigns', 'ingestion'}


def test_excerpt_bound_at_2000_code_points():
    for length, cut in ((1999, False), (2000, False), (2001, True)):
        value = excerpt({'value': '新' * (length - 1) + '😀', 'locator': 'l'}, 2000)
        assert ('truncated_fields' in value) is cut
        assert len(value['value']) == min(length, 2000)
        if cut:
            assert value['truncated_fields'] == ['value'] and value['value'] == '新' * 2000


def test_docs_state_the_s10_routes_limits_and_rewrite_the_s04_absence_sentences():
    root = Path(__file__).parents[1]
    review = (root / 'docs/local-review.md').read_text()
    for text in ('`GET /api/v1/campaigns`', '`GET /api/v1/campaigns/{campaign_id}`', '`GET /api/v1/evidence/candidates/{candidate_id}`',
                 '`POST /api/v1/preferences/locale`', 'from 1 to 100; the default is 25', 'at most 100 members',
                 'at 500 characters in the index and at 2,000 characters', 'This is a known limit.', 'This is a known cost.',
                 '"Loaded evidence" dataset panel or a total campaign count; both were removed on purpose',
                 '`source_policy_denied`', '`superseded_review_required`', '`source_policy_unreadable`', '`synthetic_evidence_excluded`',
                 '`campaign_brief_unreadable`', '`candidate_body_unreadable`', '`candidate_identity_unreadable`',
                 'both comparison modes, frozen-dataset and current-knowledge'):
        assert text in review, text
    for state in ('loading', 'stale', 'unavailable', 'restricted', 'empty', 'partial', 'review_required', 'available'):
        assert f'`{state}`' in review
    assert 'smi_review.ReviewWorkspace' in (root / 'docs/architecture.md').read_text()
    for phrase in ('S10 supplies governed inspection', 'truthful empty context', 'only production versioned route',
                   'do not yet expose every required expiry', 'S04 adds no preference storage', 'No S04 production route supplies governed'):
        for path in [*(root / 'docs').rglob('*.md'), *(root / 'src').rglob('*.py'), *(root / 'src').rglob('AGENTS.md')]:
            assert phrase not in path.read_text(), (phrase, path)
    for path, name in (('src/smi_review/AGENTS.md', 'ReviewWorkspace'), ('src/smi_review/api/AGENTS.md', 'request_time'),
                       ('src/smi_review/static/client/AGENTS.md', 'workspace.mjs'), ('src/smi_campaigns/AGENTS.md', 'read_candidate_evidence'),
                       ('src/smi_ingestion/support/AGENTS.md', 'IngestedEvidence.validity'),
                       ('src/smi_ingestion/evidence_sets/AGENTS.md', 'EvidenceSetReader.validity'),
                       ('src/smi_knowledge/AGENTS.md', 'KnowledgeQueries.validity')):
        assert name in (root / path).read_text(), path


# --- S10 round 1 corrections ---------------------------------------------------------------------------------------

def stored_published_at(db, observation_id):
    rows = sql(db, "SELECT f.value FROM field_assertions f JOIN derivations d ON d.id=f.derivation_id "
                   "WHERE d.observation_id=%s AND f.field='published_at' AND f.state='observed' ORDER BY f.id", (observation_id,))
    return rows[0]['value'] if rows else None


def _frozen_published_case(stack, request):
    app, store, created, view = request.getfixturevalue('workspace')
    candidate_id, observations = candidate_with_support(store, view)
    assert stored_published_at(store.db, observations[0]) == '2025-09-12T04:07:52+00:00'
    return app, store, candidate_id, observations[0], '2025-09-12T04:07:52+00:00'


def _current_published_case(stack, request):
    from test_workspace_current import current

    app, store, _, _, candidate_id, observation_id = current(stack)
    sql(store.db, "INSERT INTO field_assertions(id,derivation_id,entity_id,field,state,value,source_locator) "
                  "SELECT %s,f.derivation_id,f.entity_id,'published_at','observed',to_jsonb('2025-01-02T03:04:05+00:00'::text),'$.published_at' "
                  "FROM field_assertions f JOIN derivations d ON d.id=f.derivation_id WHERE d.observation_id=%s LIMIT 1",
        (str(uuid.uuid4()), observation_id))
    return app, store, candidate_id, observation_id, '2025-01-02T03:04:05+00:00'


@pytest.mark.parametrize('case', [_frozen_published_case, _current_published_case], ids=['frozen', 'current'])
def test_real_candidate_observed_items_carry_stored_published_at(stack, request, case):
    app, store, candidate_id, observation_id, expected = case(stack, request)
    data = inspect(app, candidate_id)[1]['data']
    first = [i for i in data['observed'] if i['observation_id'] == observation_id]
    assert first and all(i['published_at'] == expected for i in first)
    for item in data['observed']:
        assert item['published_at'] == stored_published_at(store.db, item['observation_id'])
    if case is _frozen_published_case:
        created = request.getfixturevalue('workspace')[2]
        no_date, no_date_observations = big_candidate(stack, store, created, 1)
        assert stored_published_at(store.db, no_date_observations[0]) is None
        assert [i['published_at'] for i in inspect(app, no_date)[1]['data']['observed']] == [None]
    set_policy(store.db, observation_id, "jsonb_set(policy,'{can_display}','false')")
    blocked = inspect(app, candidate_id)[1]['data']
    assert all(i['observation_id'] != observation_id for i in blocked.get('observed', []))


@pytest.mark.parametrize('loss', ['revoked', 'expired'])
def test_revoked_or_expired_member_purges_body_permanently(stack, workspace, loss):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    if loss == 'revoked':
        set_policy(store.db, observations[0], "jsonb_set(policy,'{revoked}','true')")
    else:
        expired = db_now(store.db) - timedelta(seconds=1)
        set_policy(store.db, observations[0], "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", (expired.isoformat(),))
    for restored in (False, True):
        if restored:
            set_policy(store.db, observations[0], "(policy - 'expires_at') || jsonb_build_object('revoked', false)")
        status, body = inspect(app, candidate_id)
        data = body['data']
        assert status == 200 and body['content_state'] == 'governed'
        if not restored:
            assert data['availability'] == 'partial' and data['members'][0]['reason'] == 'source_policy_denied'
        assert data['body_state'] == 'purged' and data['derived']['judgments'] is None
        assert sql(store.db, 'SELECT body FROM comparison_candidates WHERE id=%s', (candidate_id,))[0]['body'] is None


def _retention_denied_member(stack, workspace):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    expiry = db_now(store.db) + timedelta(seconds=10)
    set_policy(store.db, observations[0], "jsonb_set(jsonb_set(policy,'{can_retain}','false'),'{expires_at}',to_jsonb(%s::text))",
               (expiry.isoformat(),))
    return candidate_id, observations[0], 'source_policy_denied'


def _withdrawn_interpretation_member(stack, workspace):
    app, store, _, view = workspace
    supports = {c['candidate_id']: sql(store.db, 'SELECT observation_id,interpretation_id FROM comparison_support WHERE candidate_id=%s ORDER BY id',
                                       (c['candidate_id'],)) for c in view['candidates']}
    candidate_id, rows = next((c, rows) for c, rows in supports.items() if len({r['observation_id'] for r in rows}) > 1)
    interpretation, owner = next((r['interpretation_id'], str(r['observation_id'])) for r in rows if r['interpretation_id'])
    sql(store.db, "UPDATE knowledge_assertions SET support_state='withdrawn' WHERE id=%s", (interpretation,))
    expiry = db_now(store.db) + timedelta(seconds=10)
    set_policy(store.db, owner, "jsonb_set(policy,'{expires_at}',to_jsonb(%s::text))", (expiry.isoformat(),))
    return candidate_id, owner, 'superseded_review_required'


@pytest.mark.parametrize('blocked', [_retention_denied_member, _withdrawn_interpretation_member], ids=['retention-denied', 'interpretation-withdrawn'])
def test_blocked_member_expiry_does_not_bound_deadline(stack, workspace, blocked):
    app = workspace[0]
    candidate_id, observation_id, reason = blocked(stack, workspace)
    status, body = inspect(app, candidate_id)
    assert status == 200 and body['content_state'] == 'governed'
    member = next(m for m in body['data']['members'] if m['observation_id'] == observation_id)
    assert member['availability'] == 'unavailable' and member['reason'] == reason
    assert datetime.fromisoformat(body['display_valid_until']) == datetime.fromisoformat(body['checked_at']) + timedelta(seconds=30)


def zero_member_candidate(store, view):
    candidate_id = str(uuid.uuid4())
    body = {'judgments': [{'criterion_id': 'product-fit', 'label': 'Product', 'state': 'unknown', 'required': True, 'unknown_handling': 'acknowledge',
                           'reason': 'none', 'support_ids': [], 'review_status': 'not_assessable'}], 'unknowns': ['criterion:product-fit']}
    sql(store.db, "INSERT INTO comparison_candidates(id,comparison_id,position,account_key,origin,body) VALUES (%s,%s,99,%s,'marketer_known',%s)",
        (candidate_id, view['comparison_id'], Jsonb({'platform': 'tiktok', 'namespace': 'web:public', 'kind': 'account', 'native_id': 'absent'}),
         Jsonb(body)))
    return candidate_id


@pytest.mark.parametrize('defect,expected', [
    ('UPDATE evidence_sets SET synthetic=TRUE WHERE dataset_id=%s', {'reason': 'restricted', 'exclusion': 'synthetic_evidence_excluded'}),
    ("UPDATE evidence_sets SET manifest=jsonb_set(manifest,'{expected_posts}','1000') WHERE dataset_id=%s", {'reason': 'unavailable'}),
    (None, None)], ids=['synthetic', 'manifest-mismatch', 'no-defect'])
def test_zero_member_candidate_of_synthetic_or_incomplete_dataset_is_withheld(workspace, defect, expected):
    app, store, _, view = workspace
    candidate_id = zero_member_candidate(store, view)
    dataset = sql(store.db, 'SELECT dataset_id FROM comparison_drafts WHERE id=%s', (view['comparison_id'],))[0]['dataset_id']
    if defect:
        sql(store.db, defect, (dataset,))
    status, body = inspect(app, candidate_id)
    assert status == 200
    if expected is None:
        assert body['content_state'] == 'source_free' and body['data']['members'] == [] and body['data']['availability'] is None
        return
    assert body['content_state'] == 'withheld'
    assert body['data'] == {'selection': {'kind': 'comparison_candidate', 'candidate_id': candidate_id}, **expected}


@pytest.mark.parametrize('entry', ['가😀' * 1500, 'p' * 1_100_000], ids=['cjk-emoji-3000', 'one-point-one-mb'])
def test_detail_cuts_human_text_in_lists_and_judgment_reason(workspace, entry):
    app, store, created, view = workspace
    campaign_id = created['campaign_id']
    sql(store.db, "UPDATE campaign_briefs SET document=jsonb_set(document,'{platforms}',%s) WHERE campaign_id=%s",
        (Jsonb([entry]), campaign_id))
    status, body = get(app, f'/campaigns/{campaign_id}')
    assert status == 200
    document = body['data']['briefs'][-1]['document']
    assert document['platforms'] == [entry[:2000]] and len(document['platforms'][0]) == 2000
    assert 'platforms' in document['truncated_fields']
    candidate_id, _ = candidate_with_support(store, view)
    sql(store.db, "UPDATE comparison_candidates SET body=jsonb_set(jsonb_set(body,'{judgments,0,reason}',to_jsonb(%s::text)),"
                  "'{judgments,0,state}','\"not_satisfied_on_evidence\"') WHERE id=%s", ('r' * 3000, candidate_id))
    before = sql(store.db, 'SELECT source_assertion_id FROM comparison_support WHERE candidate_id=%s ORDER BY id', (candidate_id,))
    status, body = inspect(app, candidate_id)
    data = body['data']
    assert status == 200 and data['body_state'] == 'shown'
    for judgment in (data['derived']['judgments'][0], data['conflicts'][0]):
        assert judgment['reason'] == 'r' * 2000 and judgment['truncated_fields'] == ['reason']
    assert all(m['reason'] is None and 'truncated_fields' not in m for m in data['members'])
    assert [a for m in data['members'] for a in m['assertion_ids']] == list(dict.fromkeys(
        str(r['source_assertion_id']) for r in before if r['source_assertion_id']))


def _deep(depth):
    return '[' * depth + ']' * depth


DEEP_TAMPERS = {
    'document': "UPDATE campaign_briefs SET document=jsonb_set(document,'{extra}',%s::jsonb) WHERE id=%s",
    'executable_profile': 'UPDATE campaign_briefs SET executable_profile=%s::jsonb WHERE id=%s',
    'body_reason': "UPDATE comparison_candidates SET body=jsonb_set(body,'{judgments,0,reason}',%s::jsonb) WHERE id=%s",
}


@pytest.mark.parametrize('depth', [1200, 3000, 10000])
@pytest.mark.parametrize('tamper', list(DEEP_TAMPERS))
def test_deeply_nested_stored_document_is_unreadable_not_503(workspace, tamper, depth):
    app, store, created, view = workspace
    campaign_id = created['campaign_id']
    candidate_id, _ = candidate_with_support(store, view)
    brief_id = sql(store.db, 'SELECT d.brief_id FROM comparison_drafts d JOIN comparison_candidates c ON c.comparison_id=d.id WHERE c.id=%s',
                   (candidate_id,))[0]['brief_id']
    other = start_campaign(store, 'Other campaign')
    index_before = get(app, '/campaigns')[1]['data']['campaigns']
    sql(store.db, DEEP_TAMPERS[tamper], (_deep(depth), candidate_id if tamper == 'body_reason' else brief_id))
    detail_status, detail = get(app, f'/campaigns/{campaign_id}')
    inspect_status, inspected = inspect(app, candidate_id)
    index_status, index = get(app, '/campaigns')
    assert (detail_status, inspect_status, index_status) == (200, 200, 200)
    brief = next(b for b in detail['data']['briefs'] if b['id'] == str(brief_id))
    data = inspected['data']
    if tamper == 'body_reason':
        assert data['body_state'] == 'unreadable' and 'unreadable' not in brief
        assert data['human']['criteria']
        assert index['data']['campaigns'] == index_before
    else:
        assert brief == {'id': str(brief_id), 'version': brief['version'], 'unreadable': 'campaign_brief_unreadable'}
        if tamper == 'document':
            assert data['human'] == {'brief_id': str(brief_id), 'unreadable': 'campaign_brief_unreadable'}
        else:
            assert data['human']['criteria']
    others = [i for i in index['data']['campaigns'] if i['campaign_id'] != campaign_id]
    assert others == [i for i in index_before if i['campaign_id'] != campaign_id] and other['campaign_id'] in [i['campaign_id'] for i in others]


def test_excerpt_walk_returns_at_doubled_depth_in_bounded_time():
    import time

    timings = []
    for depth in (50_000, 100_000):
        nested = leaf = []
        for _ in range(depth):
            child: list = []
            leaf.append(child)
            leaf = child
        leaf.append('x' * 3000)
        started = time.perf_counter()
        result = excerpt({'deep': nested}, 2000)
        timings.append(time.perf_counter() - started)
        assert result['truncated_fields'] == ['deep']
    assert timings[1] < 2.0 and timings[1] < 6 * timings[0] + 0.5


@pytest.mark.parametrize('damage', ["jsonb_set(document,'{criteria}','\"x\"')", "jsonb_set(document,'{criteria,0,required}','\"yes\"')"],
                         ids=['criteria-string', 'required-string'])
def test_index_marks_brief_with_damaged_criteria_unreadable(workspace, damage):
    app, store, created, _ = workspace
    other = start_campaign(store, 'Readable')
    before = get(app, '/campaigns')[1]['data']['campaigns']
    sql(store.db, psql.SQL('UPDATE campaign_briefs SET document={} WHERE campaign_id=%s').format(psql.SQL(damage)), (created['campaign_id'],))
    status, body = get(app, '/campaigns')
    assert status == 200
    items = body['data']['campaigns']
    assert items[1] == {'campaign_id': created['campaign_id'], 'unreadable': 'campaign_brief_unreadable'}
    assert items[0] == before[0] and items[0]['campaign_id'] == other['campaign_id']


# --- S10 round 2 correction ---------------------------------------------------------------------------------------

POST_A_DATE, POST_B_DATE = '2025-01-01T00:00:00+00:00', '2026-06-06T00:00:00+00:00'
NON_TEXT_DATES = {'number': '12345', 'list': '["2026-06-06T00:00:00+00:00"]', 'object': '{"at": "2026-06-06T00:00:00+00:00"}',
                  'integer-5000-digits': '1' * 5000}


def multi_post_observation(stack, post_b_date_state):
    """One published current-knowledge observation of an account and two posts (post-a, post-b) and the inspected candidate."""
    from dataclasses import asdict

    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications
    from test_current_comparisons import current_campaign, prepare
    from test_publications import HUMAN, WORKER

    db, evidence, _, _ = stack
    store, campaign = current_campaign(stack)
    LocalePreferences(store.db).migrate()
    run_id = evidence.start_run(Path('multi-post.json'), 'multi-post-digest', 'offline-test', RunLimits())
    observation = evidence.save(run_id, 0, ObservationDraft(
        'multi-account', 'offline-test', 'simulated-source', 'v1', SourceReference('https://example.test/account/multi-account'),
        b'{}', 'application/json', datetime(2026, 10, 1, tzinfo=UTC), None, SourcePolicy('local-test', True, True, True), False,
        {'scope': 'one_account'}), {'index': 1}, complete=True)
    account = ExternalKey('test', 'public', 'account', 'multi-account')
    post_a, post_b = (ExternalKey('test', 'public', 'content', name) for name in ('post-a', 'post-b'))
    post_b_date = FieldCandidate(post_b, 'published_at', 'observed', POST_B_DATE, '$.posts[1].date') if post_b_date_state == 'observed' else \
        FieldCandidate(post_b, 'published_at', 'not_returned', None, '$.posts[1].date')
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((account, post_a, post_b), (
        FieldCandidate(account, 'handle', 'observed', 'multi', '$.handle'),
        FieldCandidate(post_a, 'author_account', 'observed', asdict(account), '$.posts[0].author'),
        FieldCandidate(post_a, 'caption', 'observed', 'post a caption', '$.posts[0].caption'),
        FieldCandidate(post_a, 'published_at', 'observed', POST_A_DATE, '$.posts[0].date'),
        FieldCandidate(post_b, 'author_account', 'observed', asdict(account), '$.posts[1].author'),
        FieldCandidate(post_b, 'caption', 'observed', 'post b caption', '$.posts[1].caption'),
        post_b_date), ()), 'multi-post:v1')
    evidence.finish(run_id, 'completed')
    KnowledgePublications(db).migrate()
    KnowledgePublications(db).publish(IngestedEvidence(db).select_run(run_id, HUMAN), WORKER, request_id='multi-post')
    view = prepare(store, campaign)
    candidate_id = next(c['candidate_id'] for c in view['candidates']
                        if sql(db, 'SELECT 1 FROM comparison_support WHERE candidate_id=%s AND observation_id=%s', (c['candidate_id'], observation.id)))
    return ReviewApp(store.db), store, candidate_id, observation.id


def entity_of(db, assertion_id):
    return sql(db, 'SELECT e.native_id FROM field_assertions f JOIN external_identities e ON e.entity_id=f.entity_id WHERE f.id=%s',
               (assertion_id,))[0]['native_id']


@pytest.mark.parametrize('case', ['both_dated', 'second_not_returned', *(f'second_{name}' for name in NON_TEXT_DATES)])
def test_multi_post_observation_items_carry_their_own_post_published_at(stack, case):
    app, store, candidate_id, observation_id = multi_post_observation(stack, 'not_returned' if case == 'second_not_returned' else 'observed')
    if case.removeprefix('second_') in NON_TEXT_DATES:
        sql(store.db, "UPDATE field_assertions SET value=%s::jsonb WHERE field='published_at' AND entity_id="
                      "(SELECT entity_id FROM external_identities WHERE native_id='post-b')", (NON_TEXT_DATES[case.removeprefix('second_')],))
    status, body = inspect(app, candidate_id)
    assert status == 200 and body['content_state'] == 'governed'
    items = [i for i in body['data']['observed'] if i['observation_id'] == observation_id]
    by_entity = {}
    for item in items:
        by_entity.setdefault(entity_of(store.db, item['assertion_id']), set()).add(json.dumps(item['published_at']))
    assert by_entity.get('post-a') == {json.dumps(POST_A_DATE)}
    assert by_entity.get('post-b') == {json.dumps(POST_B_DATE if case == 'both_dated' else None)}
    assert by_entity.get('multi-account', {'null'}) == {'null'}


def test_subject_published_at_binds_the_date_to_one_subject_and_text_only():
    from smi_ingestion.support import subject_published_at

    def date(subject, value, state='observed', field='published_at'):
        return {'subject_id': subject, 'field': field, 'state': state, 'value': value}
    assert subject_published_at([], 's') is None
    assert subject_published_at([date('other', POST_A_DATE), date('s', 'x', field='caption')], 's') is None
    assert subject_published_at([date('s', POST_A_DATE), date('other', POST_B_DATE)], 's') == POST_A_DATE
    assert subject_published_at([date('s', POST_A_DATE), date('s', POST_A_DATE)], 's') == POST_A_DATE
    assert subject_published_at([date('s', POST_A_DATE), date('s', POST_B_DATE)], 's') is None
    assert subject_published_at([date('s', None, state='not_returned'), date('s', None, state='unavailable')], 's') is None
    for value in (12345, [POST_A_DATE], {'at': POST_A_DATE}, None, True):
        assert subject_published_at([date('s', value)], 's') is None, value
    assert subject_published_at([date('s', POST_A_DATE), date('s', 12345)], 's') is None


def test_read_without_published_at_keyword_adds_no_date_key(stack):
    from smi_ingestion.support import IngestedEvidence, SupportReference
    from test_publications import HUMAN

    _, store, _, observation_id = multi_post_observation(stack, 'observed')
    rows = sql(store.db, 'SELECT f.id::text AS id,f.derivation_id::text AS derivation_id FROM field_assertions f JOIN derivations d '
                         'ON d.id=f.derivation_id WHERE d.observation_id=%s ORDER BY f.id', (observation_id,))
    reference = SupportReference(observation_id, rows[0]['derivation_id'], tuple(r['id'] for r in rows))
    plain, dated = (IngestedEvidence(store.db).read((reference,), HUMAN, **options)[0] for options in ({}, {'published_at': True}))
    assert 'published_at' not in plain and all('published_at' not in a for a in plain['assertions'])
    assert 'published_at' not in dated and all('published_at' in a for a in dated['assertions'])
    assert [{k: v for k, v in a.items() if k != 'published_at'} for a in dated['assertions']] == plain['assertions']
