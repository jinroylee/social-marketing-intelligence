"""S07 public selection/compiler/lifecycle contracts on real PostgreSQL."""

import json
import uuid
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone

import pytest
from psycopg.types.json import Jsonb

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.retrieval import rebuild
from smi_knowledge import KnowledgeQueries, QueryScope
from smi_knowledge.queries import derive_scope
from support.retrieval import RetrievalFixture
from test_publications import HUMAN, WORKER


def fixture(stack):
    return RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)


def pages(queries, scope):
    seen, results = set(), []
    for number in range(300):
        result = queries.search(scope, HUMAN, request_id=f'page-{number}')
        assert result['coverage']['metadata_inspections'] + result['coverage']['candidate_inspections'] <= scope.scan_bound
        results.append(result)
        token = result['coverage']['continuation']
        if token is None:
            return results
        assert token not in seen
        seen.add(token)
        scope = replace(scope, continuation=token)
    pytest.fail('continuation failed to progress')


@pytest.mark.parametrize('budget', [1, 2, 3, 7, 5000])
def test_work_budget_advances_through_rejected_and_duplicate_candidates(stack, budget):
    data = fixture(stack)
    _, old, _ = data.batch(['rareword'])
    _, recent, _ = data.batch(['unrelated'] * 4)
    data.publications.publish(recent, WORKER, request_id='duplicate')
    queries = KnowledgeQueries(stack[0])
    results = pages(queries, QueryScope(logical_terms=('rareword',), scan_bound=budget, limit=1))
    assert [m['observation_id'] for r in results for m in r['manifest']] == [old[0].observation_id]
    assert sum(r['coverage']['metadata_inspections'] for r in results) == 9
    assert sum(r['coverage']['candidate_inspections'] for r in results) == 9
    assert sum(r['coverage']['duplicate_members'] for r in results) == 4
    assert results[-1]['coverage']['continuation'] is None


def test_member_cap_preserves_ranked_remainder_and_exact_page_retry(stack):
    data = fixture(stack)
    data.batch(['common'] * 7)
    query = KnowledgeQueries(stack[0])
    scope = QueryScope(logical_terms=('common',), limit=2)
    first = query.search(scope, HUMAN, request_id='first')
    assert first['coverage']['result_limit_reached'] and len(first['members']) == 2
    token = first['coverage']['continuation']
    assert str(uuid.UUID(token)) == token and uuid.UUID(token).version == 4
    second_scope = replace(scope, continuation=token)
    second = query.search(second_scope, HUMAN, request_id='second')
    data.batch(['common newer'])
    assert query.search(second_scope, HUMAN, request_id='second')['manifest'] == second['manifest']
    assert set(m['observation_id'] for m in first['manifest']).isdisjoint(m['observation_id'] for m in second['manifest'])
    with pytest.raises(EvidenceError, match='invalid_knowledge_continuation'):
        query.search(replace(second_scope, text='changed'), HUMAN, request_id='foreign-context')
    with pytest.raises(EvidenceError, match='invalid_knowledge_continuation'):
        query.search(second_scope, WORKER, request_id='foreign-actor')
    with pytest.raises(EvidenceError, match='invalid_knowledge_continuation'):
        query.search(replace(second_scope, continuation='00000000-0000-0000-0000-000000000000'), HUMAN, request_id='tampered')
    with stack[0].connect() as connection:
        state = connection.execute('SELECT state FROM knowledge_query_pages WHERE id=%s', (token,)).fetchone()['state']
    assert set(state) == {'frontier', 'after', 'pending', 'ranked', 'exhausted'}
    for candidate in state['pending']:
        assert set(candidate) == {'publication_id', 'observation_id', 'derivation_id', 'assertion_ids', 'metric_ids', 'key', 'newest'}
        assert all(str(uuid.UUID(candidate[key])) == candidate[key] for key in ('publication_id', 'observation_id', 'derivation_id'))
        assert all(type(value) is int for value in candidate['key'])
    assert 'common' not in json.dumps(state) and 'captured_at' not in json.dumps(state)


def test_late_committed_backdated_publication_cannot_enter_or_suppress_frozen_frontier(stack):
    data = fixture(stack)
    data.batch(['old eligible'])
    query = KnowledgeQueries(stack[0])
    scope = QueryScope(scan_bound=1)
    first = query.search(scope, HUMAN, request_id='anchor')
    new, _, publication = data.batch(['late inserted'])
    with stack[0].connect() as connection:
        connection.execute("UPDATE knowledge_publications SET published_at=published_at-interval '10 years' WHERE id=%s", (publication['publication_id'],))
    remaining = pages(query, replace(scope, continuation=first['coverage']['continuation']))
    assert new[0].id not in {m['observation_id'] for r in remaining for m in r['manifest']}
    assert sum(len(r['members']) for r in remaining) == 1


def test_selected_fields_only_and_cjk_fields_do_not_combine_grams(stack):
    data = fixture(stack)
    data.batch(['한국어 secret'], selected_fields={'author_account'})
    data.batch(['한국'], account='국어')
    query = KnowledgeQueries(stack[0])
    assert query.search(derive_scope(question='한국어'), HUMAN, request_id='cjk')['members'] == []
    assert query.search(derive_scope(question='secret'), HUMAN, request_id='hidden')['members'] == []
    data.batch(['한국어 😀 ＳＫＩＮＣＡＲＥ cafe\u0301'])
    for number, question in enumerate(('한국어', 'skincare', 'café')):
        result = query.search(derive_scope(question=question), HUMAN, request_id='normalized-' + str(number))
        assert len(result['members']) == 1
    assert query.search(derive_scope(question='한'), HUMAN, request_id='short')['members'] == []
    assert query.search(QueryScope(text='한'), HUMAN, request_id='explicit-short')['members'] == []


@pytest.mark.parametrize('loss', ['revoke', 'retention', 'expiry'])
def test_physical_purge_and_rebuild_remap_cannot_resurrect_observation(stack, loss):
    from smi_ingestion.canonical import CanonicalWriter
    from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch

    data = fixture(stack)
    observations, support, _ = data.batch(['governedunique'])
    observation = observations[0]
    query = KnowledgeQueries(stack[0])
    saved = query.search(QueryScope(text='governedunique'), HUMAN, request_id='before')
    if loss == 'revoke':
        stack[1].revoke(observation.id)
    else:
        policy = asdict(observation.policy)
        if loss == 'retention':
            policy['can_retain'] = False
        else:
            policy['expires_at'] = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
        with stack[0].connect() as connection:
            connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(policy), observation.id))
        if loss == 'expiry':
            assert stack[1].expire() == 1  # Payloadless capture is included.
        else:
            assert query.search(QueryScope(), HUMAN, request_id='denied')['members'] == []
    with stack[0].connect() as connection:
        assert connection.execute('SELECT retrieval_purged FROM source_observations WHERE id=%s', (observation.id,)).fetchone()['retrieval_purged']
        assert connection.execute("SELECT count(*) AS n FROM field_assertions WHERE derivation_id=%s AND cardinality(retrieval_terms)>0", (support[0].derivation_id,)).fetchone()['n'] == 0
        connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(asdict(observation.policy)), observation.id))
        assert rebuild(connection, observation_ids=(observation.id,))['indexed_rows'] == 0
    key = ExternalKey('test', 'public', 'content', 'post-0')
    CanonicalWriter(stack[0]).apply(observation.id, NormalizedBatch((key,), (FieldCandidate(key, 'caption', 'observed', 'resurrected', '$.caption'),), ()), 'new-mapper')
    stack[0].migrate()
    assert query.search(QueryScope(), HUMAN, request_id='restored')['members'] == []
    assert query.read(saved['result_id'], HUMAN)['manifest'] == saved['manifest']
    # A separate permitted capture is independent evidence.
    data.batch(['governedunique'])
    assert len(query.search(QueryScope(text='governedunique'), HUMAN, request_id='new')['members']) == 1


def test_account_selection_is_distinct_first_then_three_per_account(stack):
    data = fixture(stack)
    data.batch(['rare skincare'])
    for _ in range(3):
        data.batch(['unrelated'] * 50, account='prolific')
    query = KnowledgeQueries(stack[0])
    result = query.search(derive_scope(human_brief={'objective': 'skincare', 'catalog_id': 'absent', 'product_ids': []}), HUMAN, request_id='accounts')
    projected = query.account_support(result, HUMAN)
    assert [m['account_keys'][0]['native_id'] for m in projected['members']][:2] == ['ordinary', 'prolific']
    assert len(projected['members']) == 4
    assert result['coverage']['distinct_accounts_considered'] == 2
    assert result['coverage']['distinct_accounts_selected'] == 2
    assert result['coverage']['per_account_evidence_limit'] == 3
    assert result['coverage']['metadata_inspections'] == 151


def test_rebuild_joins_idle_caller_transaction_and_races_with_withdrawal(stack):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    data = fixture(stack)
    observations, _, _ = data.batch(['raceword'])
    identity = observations[0].id
    with stack[0].connect() as connection:
        connection.execute('UPDATE field_assertions SET retrieval_version=NULL,retrieval_terms=\'{}\'')
    connection = stack[0].connect()
    connection.commit()  # Start from an idle caller; rebuild must not commit it.
    rebuild(connection, observation_ids=(identity,))
    connection.rollback()
    connection.close()
    with stack[0].connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM field_assertions WHERE retrieval_version IS NOT NULL').fetchone()['n'] == 0
    entered, release = Event(), Event()
    def backfill():
        with stack[0].connect() as connection:
            rebuild(connection, observation_ids=(identity,))
            entered.set()
            assert release.wait(5)
    with ThreadPoolExecutor(max_workers=2) as executor:
        building = executor.submit(backfill)
        assert entered.wait(5)
        revoking = executor.submit(stack[1].revoke, identity)
        release.set()
        building.result(timeout=10)
        revoking.result(timeout=10)
    stack[0].migrate()
    assert KnowledgeQueries(stack[0]).search(QueryScope(), HUMAN, request_id='after-race')['members'] == []
    with stack[0].connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM field_assertions WHERE cardinality(retrieval_terms)>0').fetchone()['n'] == 0


def test_inherited_deadline_reconciles_before_index_admission(stack):
    from smi_ingestion.dependencies import SourceDependencies

    data = fixture(stack)
    observations, _, _ = data.batch(['inheritedword'])
    with stack[0].connect() as connection:
        SourceDependencies().bind(connection, observations[0].id, owner_id='parent', origin_id='origin', native_id='native',
            policy_context_id='retrieval-fixture', retain_until=datetime.now(timezone.utc) - timedelta(days=10))
    assert KnowledgeQueries(stack[0]).search(QueryScope(text='inheritedword'), HUMAN, request_id='expired-parent')['members'] == []
    with stack[0].connect() as connection:
        assert connection.execute('SELECT purged FROM source_observation_dependencies WHERE observation_id=%s', (observations[0].id,)).fetchone()['purged']
        assert connection.execute('SELECT count(*) AS n FROM field_assertions WHERE value IS NOT NULL OR cardinality(retrieval_terms)>0').fetchone()['n'] == 0


def test_account_cap_and_per_account_bound_both_continue(stack):
    data = fixture(stack)
    # A single prolific account still gets only three bundles in this page.
    data.batch(['common'] * 6, account='prolific')
    query = KnowledgeQueries(stack[0])
    scope = QueryScope(selection_mode='accounts')
    first = query.search(scope, HUMAN, request_id='account-bound')
    assert len(first['members']) == 3 and first['coverage']['continuation']
    second = query.search(replace(scope, continuation=first['coverage']['continuation']), HUMAN, request_id='account-next')
    assert len(second['members']) == 3
    assert {m['observation_id'] for m in first['manifest']}.isdisjoint(m['observation_id'] for m in second['manifest'])


def test_catalog_target_only_matches_chosen_successor_and_questions_pin_catalog_context(stack):
    from smi_knowledge import Catalog, KnowledgeStore
    from smi_assistant import KnowledgeAssistant

    data = fixture(stack)
    knowledge = KnowledgeStore(stack[0])
    document = {'catalog_id': 'catalog', 'version': 'v1', 'brands': [{'id': 'aster', 'name': 'Aster', 'aliases': ['Aster', '별']}], 'products': [], 'topics': []}
    knowledge.register_catalog(Catalog.from_document(document), HUMAN)
    observations, support, _ = data.batch(['Aster skincare'], catalog_ids=('catalog',))
    assistant = KnowledgeAssistant(stack[0])
    assistant.migrate()
    answer = assistant.ask('Which ＡＳＴＥＲ accounts?', HUMAN, request_id='derived', scope=QueryScope(limit=20))
    query = answer['knowledge_query']
    assert len(query['members']) == 1 and query['scope']['derived_targets'] == [['catalog', 'brand', 'aster']]
    assert query['scope']['logical_terms'] == []
    assert answer['configuration']['scope_digest'] == query['coverage']['scope_digest']
    short_alias = KnowledgeQueries(stack[0]).search(QueryScope(text='별', derived_targets=(('catalog', 'brand', 'aster'),)), HUMAN, request_id='short-typed-alias')
    assert len(short_alias['members']) == 1
    knowledge.register_catalog(Catalog.from_document({**document, 'catalog_id': 'new-catalog'}), HUMAN)
    data.publications.publish(support, WORKER, request_id='zero-claim-successor')
    assert assistant.ask('Which ＡＳＴＥＲ accounts?', HUMAN, request_id='derived', scope=QueryScope(limit=20))['knowledge_query']['manifest'] == query['manifest']
    assert assistant.ask('Which ＡＳＴＥＲ accounts?', HUMAN, request_id='new-derived')['knowledge_query']['members'] == []
    with pytest.raises(EvidenceError, match='answer_request_conflict'):
        assistant.ask('Which other accounts?', HUMAN, request_id='derived', scope=QueryScope(limit=20))
    # A literal caption can remain relevant without borrowing old typed claims.
    explicit = KnowledgeQueries(stack[0]).search(QueryScope(text='Aster'), HUMAN, request_id='explicit')
    assert len(explicit['members']) == 1 and explicit['interpretations'] == []
    assert explicit['manifest'][0]['observation_id'] == observations[0].id


def test_capture_order_uses_valid_source_time_then_stable_ids(stack):
    data = fixture(stack)
    old, _, _ = data.batch(['common'], captured_at=datetime(2026, 9, 1, tzinfo=timezone.utc))
    new, _, _ = data.batch(['common'], captured_at=datetime(2026, 10, 1, tzinfo=timezone.utc))
    unknown, _, _ = data.batch(['common'], captured_at=None)
    future, _, _ = data.batch(['common'], captured_at=datetime(2099, 1, 1, tzinfo=timezone.utc))
    result = KnowledgeQueries(stack[0]).search(QueryScope(logical_terms=('common',)), HUMAN, request_id='source-rank')
    ids = [m['observation_id'] for m in result['members']]
    assert ids[:2] == [new[0].id, old[0].id]
    assert ids[2:] == sorted([unknown[0].id, future[0].id])


def test_installed_cli_question_current_comparison_and_blank_question_form(stack, tmp_path):
    import re

    from smi_review import ReviewApp
    from test_cli import _cli
    from test_current_comparisons import current_campaign
    from test_review import request, running

    store, campaign = current_campaign(stack)
    data = fixture(stack)
    observations, _, _ = data.batch(['uniqueinstalledterm'])
    # Explicit migration is still operator-owned; composition grants no authority.
    migrated = _cli(stack[0], tmp_path / 'cli', 'migrate')
    assert migrated.returncode == 0, migrated.stdout
    asked = _cli(stack[0], tmp_path / 'cli', 'ask-knowledge', 'Which uniqueinstalledterm accounts?', '--request-id', 'cli-question')
    assert asked.returncode == 0, asked.stdout
    answer = json.loads(asked.stdout)
    assert answer['status'] == 'blocked' and answer['reason'] == 'model_route_unavailable'
    assert answer['knowledge_query']['scope']['logical_terms'] == ['uniqueinstalledterm']
    assert answer['knowledge_query']['manifest'][0]['observation_id'] == observations[0].id
    compared = _cli(stack[0], tmp_path / 'cli', 'prepare-current-comparison', campaign['campaign_id'], campaign['brief_id'], '--request-id', 'cli-comparison')
    assert compared.returncode == 0, compared.stdout
    comparison = json.loads(compared.stdout)
    view = store.read_comparison(comparison['comparison_id'], HUMAN)
    assert view['knowledge_query']['scope']['selection_mode'] == 'accounts'
    assert view['coverage']['execution_profile']['scope_digest'] == view['knowledge_query']['coverage']['scope_digest']
    from conversation_support import settings as conversation_settings
    with running(app := ReviewApp(stack[0], conversations=conversation_settings())) as url:
        # S15: the question form is retired; the same blank-scope question runs through CC1, CC2 and CC3 and CR3 shows its scope.
        from decisions_support import HttpApi
        status, _, page = request(url, path='/knowledge/questions')
        assert status == 200 and re.search(r'data-conversations-view="questions"', page)
        api = HttpApi(app, url)
        conversation_id = api.post('/conversations', {'request_id': str(uuid.uuid4()), 'payload': {}})[1]['data']['conversation_id']
        turn_id = api.post(f'/conversations/{conversation_id}/turns', {'request_id': str(uuid.uuid4()), 'expected_head': 0, 'payload': {
            'input': 'Which uniqueinstalledterm accounts?', 'draft_version': None}})[1]['data']['turn_id']
        assert api.post(f'/conversation-turns/{turn_id}/answer', {'request_id': str(uuid.uuid4()), 'payload': {}})[0] == 200
        status, read = api.get(f'/conversation-turns/{turn_id}')
        assert status == 200 and read['data']['input'] == 'Which uniqueinstalledterm accounts?'
        assert read['data']['answer']['scope_compiler'] == 'human-literal-scope-v4'


def test_more_than_100_accounts_preserves_overflow_continuation(stack):
    data = fixture(stack)
    for number in range(101):
        data.batch(['common'], account='distinct-' + str(number))
    query = KnowledgeQueries(stack[0])
    scope = QueryScope(selection_mode='accounts', scan_bound=10000)
    first = query.search(scope, HUMAN, request_id='hundred')
    assert len(first['members']) == 100
    assert first['coverage']['distinct_accounts_considered'] == 100
    assert first['coverage']['account_associations_inspected'] == 101
    assert first['coverage']['account_limit_reached'] and first['coverage']['continuation']
    second = query.search(replace(scope, continuation=first['coverage']['continuation']), HUMAN, request_id='overflow')
    assert len(second['members']) == 1 and second['coverage']['continuation'] is None
    assert {m['observation_id'] for m in first['manifest']}.isdisjoint(m['observation_id'] for m in second['manifest'])


def test_legacy_retry_does_not_accept_new_controls_or_recompile_context(stack):
    import hashlib

    data = fixture(stack)
    data.batch(['legacy'])
    query = KnowledgeQueries(stack[0])
    scope = QueryScope()
    result = query.search(scope, HUMAN, request_id='legacy')
    legacy = scope.legacy_document()
    payload = {'scope': legacy, 'purpose': 'display', 'include_synthetic': False,
               'producer': {'actor_id': HUMAN.actor_id, 'kind': HUMAN.kind}, 'method_version': 'published-literal-query-v1'}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    with stack[0].connect() as connection:
        connection.execute('UPDATE knowledge_query_results SET method_version=%s,query_scope=%s,request_digest=%s WHERE id=%s',
            ('published-literal-query-v1', Jsonb(legacy), digest, result['result_id']))
    reopened = query.search(scope, HUMAN, request_id='legacy')
    assert reopened['scope'] == legacy and 'compiler_version' not in reopened['scope']
    assert reopened['manifest'] == result['manifest']
    for changed in (replace(scope, logical_terms=('legacy',)), replace(scope, scan_bound=1), replace(scope, selection_mode='literal')):
        with pytest.raises(EvidenceError, match='knowledge_query_request_conflict'):
            query.search(changed, HUMAN, request_id='legacy')


def test_transaction_started_earlier_but_published_later_stays_outside_cursor(stack):
    data = fixture(stack)
    data.batch(['eligible'])
    _, late_support, _ = data.batch(['latecommit'], publish=False)
    late = stack[0].connect()
    try:
        transaction_time = late.execute('SELECT now() AS n').fetchone()['n']
        query = KnowledgeQueries(stack[0])
        first = query.search(QueryScope(scan_bound=1), HUMAN, request_id='before-late-commit')
        published = data.publications.publish(late_support, WORKER, request_id='started-earlier', connection=late)
        late.commit()
        with stack[0].connect() as connection:
            row = connection.execute('SELECT published_at,frontier_position FROM knowledge_publications WHERE id=%s', (published['publication_id'],)).fetchone()
            assert row['published_at'] == transaction_time
            assert row['frontier_position'] > first['coverage']['publication_frontier']
            cache = connection.execute("SELECT cache_size FROM pg_sequences WHERE schemaname=current_schema() AND sequencename='knowledge_publications_frontier_position_seq'").fetchone()['cache_size']
            assert cache == 1
        rest = pages(query, QueryScope(scan_bound=1, continuation=first['coverage']['continuation']))
        assert all('latecommit' not in str(m.get('assertions', [])) for r in rest for m in r['members'])
    finally:
        late.close()


def test_candidate_port_returns_only_source_free_capture_order_and_window_predicates(stack):
    from smi_ingestion.retrieval import LiteralCandidates

    data = fixture(stack)
    _, references, _ = data.batch(['privatecaption'], captured_at=datetime(2026, 10, 1, tzinfo=timezone.utc))
    features = LiteralCandidates(stack[0]).inspect(references, HUMAN, logical_terms=('privatecaption',),
        captured_from='2026-10-02T00:00:00+00:00')
    assert features[0]['capture_order'] == 0 and features[0]['within_capture_window'] is False
    document = json.dumps(features)
    assert '2026-10-01' not in document and 'captured_at' not in document and 'privatecaption' in document  # Logical human-input hit only.
    assert 'source_reference' not in document and 'value' not in features[0]


def test_legacy_answer_keeps_old_purpose_guard_while_new_indexed_answer_requires_retention(stack):
    from test_assistant import configured, publish

    publish(stack)
    assistant, _, _ = configured(stack[0])
    legacy = assistant.ask('What is known?', HUMAN, request_id='legacy-answer')
    modern = assistant.ask('What is known?', HUMAN, request_id='modern-answer')
    assert legacy['usable'] and modern['usable']
    with stack[0].connect() as connection:
        connection.execute('UPDATE knowledge_query_results SET method_version=%s,query_scope=%s WHERE id=%s',
            ('published-literal-query-v1', Jsonb(QueryScope(limit=20, max_age_seconds=2592000).legacy_document()), legacy['knowledge_query']['result_id']))
        connection.execute("UPDATE source_observations SET policy=jsonb_set(policy,'{can_retain}','false')")
    assert assistant.read(legacy['answer_id'], HUMAN)['usable'] is True
    assert assistant.read(modern['answer_id'], HUMAN)['usable'] is False
    assert assistant.ask('What is known?', HUMAN, request_id='after-retention-loss')['knowledge_query']['members'] == []


def test_whitespace_question_scope_cannot_turn_informative_nonmatch_into_browse(stack):
    from smi_assistant import KnowledgeAssistant

    fixture(stack).batch(['unrelated caption with whitespace'])
    assistant = KnowledgeAssistant(stack[0])
    assistant.migrate()
    empty = assistant.ask('unfindable', HUMAN, request_id='whitespace-nonmatch', scope=QueryScope(text='   ', limit=20))
    assert empty['status'] == 'empty' and empty['knowledge_query']['members'] == []
    assert empty['knowledge_query']['scope']['text'] == ''
    generic = assistant.ask('Who is known?', HUMAN, request_id='whitespace-generic', scope=QueryScope(text='   ', limit=20))
    assert generic['knowledge_query']['scope']['selection_mode'] == 'browse'
    assert len(generic['knowledge_query']['members']) == 1


def test_materialization_reconciles_only_owned_nominated_sources_and_validates_before_cleanup(stack):
    from smi_ingestion.dependencies import SourceDependencies
    from smi_ingestion.support import IngestedEvidence, SupportReference

    data = fixture(stack)
    _, first, _ = data.batch(['first'])
    observations, second, _ = data.batch(['unrelated governed caption'])
    with stack[0].connect() as connection:
        SourceDependencies().bind(connection, observations[0].id, owner_id='parent', origin_id='origin', native_id='native',
            policy_context_id='retrieval-fixture', retain_until=datetime.now(timezone.utc) - timedelta(days=10))
    reader = IngestedEvidence(stack[0])
    assert reader.read(first, HUMAN)[0]['availability'] == 'available'
    invalid = SupportReference(second[0].observation_id, first[0].derivation_id, second[0].assertion_ids)
    with pytest.raises(EvidenceError, match='ingested_support_not_found'):
        reader.read((invalid,), HUMAN)
    with stack[0].connect() as connection:
        assert connection.execute('SELECT purged FROM source_observation_dependencies WHERE observation_id=%s', (observations[0].id,)).fetchone()['purged'] is False
    assert reader.read(second, HUMAN)[0]['availability'] == 'unavailable'
    with stack[0].connect() as connection:
        assert connection.execute('SELECT purged FROM source_observation_dependencies WHERE observation_id=%s', (observations[0].id,)).fetchone()['purged'] is True


def test_healthy_historical_materialization_keeps_compatible_source_share_locks(stack):
    from smi_ingestion.support import IngestedEvidence

    _, references, _ = fixture(stack).batch(['share-safe'])
    with stack[0].connect() as dependent, stack[0].connect() as reader:
        dependent.execute('SELECT id FROM source_observations WHERE id=%s FOR SHARE', (references[0].observation_id,))
        reader.execute("SET LOCAL lock_timeout='1s'")
        members = IngestedEvidence(stack[0]).read(references, HUMAN, connection=reader)
        assert members[0]['availability'] == 'available'
