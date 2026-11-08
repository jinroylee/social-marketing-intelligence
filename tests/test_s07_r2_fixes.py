"""Round-two retrieval corrections through pure compilation and public owners."""

from dataclasses import asdict, replace
from pathlib import Path

import pytest

from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, MetricCandidate, NormalizedBatch
from smi_ingestion.support import IngestedEvidence
from smi_ingestion.evidence import EvidenceError
from smi_knowledge import Catalog, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.graph import GraphScope, KnowledgeGraph
from smi_knowledge.queries import derive_scope
from support.retrieval import RetrievalFixture
from test_assistant import configured
from test_current_comparisons import current_campaign, prepare
from test_publications import HUMAN, WORKER
from test_s07_r1_fixes import context


QUESTIONS = ('Zzzbrand', 'Which TikTok video mentions Zzzbrand?', 'Zzzbrand in 2026',
             'Show 10 posts about Zzzbrand', 'Zzzbrand https')


def source(data, *, caption='unrelated', native_id='neutral-post', author_id='neutral-author', extra=(), selected=None, metric=False):
    """Publish exact custom fields through canonical and publication owners."""
    observations, _, _ = data.batch([caption], publish=False)
    observation = observations[0]
    content = ExternalKey('tiktok', 'video', 'content', native_id)
    author = ExternalKey('tiktok', 'public', 'account', author_id)
    fields = () if metric else (
        FieldCandidate(content, 'caption', 'observed', caption, '$.caption'),
        FieldCandidate(content, 'author_account', 'observed', asdict(author), '$.author'),
        FieldCandidate(content, 'published_at', 'observed', '2026-10-01T00:00:00+00:00', '$.date'),
        FieldCandidate(content, 'post_url', 'observed', 'https://example.test/10', '$.url'),
        *tuple(FieldCandidate(author, name, 'observed', value, '$.' + name) for name, value in extra))
    metrics = (MetricCandidate(author, 'followers', 'followers', 10, '10', 'exact', 'count', None, '$.followers'),) if metric else ()
    CanonicalWriter(data.db).apply(observation.id, NormalizedBatch((content, author), fields, metrics), 'r2-source:v1')
    support = IngestedEvidence(data.db).select_run(observation.run_id, HUMAN)
    if selected is not None:
        member = IngestedEvidence(data.db).read(support, HUMAN)[0]
        support = (replace(support[0], assertion_ids=tuple(a['assertion_id'] for a in member['assertions'] if a['field'] in selected)),)
    data.publications.publish(support, WORKER, request_id='r2:' + observation.id)
    return observation, support


@pytest.mark.parametrize('question', QUESTIONS)
def test_automatic_absent_brand_never_uses_structure_as_model_support(stack, question):
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    source(data)
    assistant, _, model = configured(stack[0])
    result = assistant.ask(question, HUMAN, request_id='absent')
    assert result['knowledge_query']['members'] == []
    assert result['knowledge_query']['coverage']['nonmatching_members'] == 1
    assert result['knowledge_query']['coverage']['candidate_inspections'] == 1
    assert result['input_support_ids'] == [] and model.calls == []


@pytest.mark.parametrize(('prose', 'excluded', 'expected'), [
    ('skincare for women', 'men', ('skincare', 'women')),
    ('Find skincare creators', 'skin', ('skincare',)),
    ('smart skincare partnership for art lovers', 'art', ('lovers', 'partnership', 'skincare', 'smart')),
    ('women, men; red cushion! redness', 'red cushion', ('men', 'redness', 'women')),
    ('women men', 'men', ('women',)),
])
def test_exclusions_mask_whole_original_runs(prose, excluded, expected):
    scope = derive_scope(human_brief={'objective': prose, 'criteria': [{'kind': 'text', 'operator': 'exclude', 'value': excluded}]})
    assert scope.logical_terms == expected


def test_catalog_exclusion_masks_full_alias_before_positive_aliases():
    catalog = Catalog.load(Path('examples/catalogs/beauty-v1.json'))
    ctx = {'catalog_id': catalog.document['catalog_id'], 'digest': catalog.digest, 'document': catalog.document}
    scope = derive_scope(human_brief={'catalog_id': catalog.document['catalog_id'], 'brand_id': 'tirtir',
        'objective': 'TIRTIR cushion creators, but not Hero Cushion',
        'criteria': [{'kind': 'product_mention', 'operator': 'exclude', 'value': 'aprilskin-hero-cushion'}]}, catalog_contexts=(ctx,))
    assert (catalog.document['catalog_id'], 'brand', 'tirtir') in scope.derived_targets
    assert (catalog.document['catalog_id'], 'product', 'aprilskin-hero-cushion') not in scope.derived_targets
    assert (catalog.document['catalog_id'], 'topic', 'cushion-foundation') in scope.derived_targets
    assert scope.logical_terms == ()


def test_graph_non_alias_seed_keeps_full_compilation_and_literal_entity_filter(stack):
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    data.batch(['skincare only', 'routine only', 'unrelated'])
    graph = KnowledgeGraph(stack[0])
    graph.migrate()
    result = graph.search(GraphScope(text='skincare routine'), HUMAN, request_id='multiword')
    query = KnowledgeQueries(stack[0]).read(result['query_result_id'], HUMAN)
    assert query['scope']['logical_terms'] == ['routine', 'skincare']
    assert all(query['scope'][key] for key in ('compiler_version', 'function_word_version', 'normalization_version', 'index_version', 'ranking_version', 'matching_profile'))
    assert query['scope']['catalog_contexts'] == []
    assert 'catalog_context_empty' in query['scope']['diagnostics']
    assert len(query['manifest']) == 2
    assert result['entities'] == []


@pytest.mark.parametrize(('field', 'token'), [('caption', '2026'), ('title', 'video'), ('description', 'https'),
    ('handle', 'tiktok'), ('nickname', '10'), ('display_name', 'Zzzbrand'), ('biography', 'スキンケア')])
def test_automatic_allowed_scalar_text_retains_or_hits(stack, field, token):
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    observation, _ = source(data, caption=token if field == 'caption' else 'unrelated', extra=() if field == 'caption' else ((field, token),))
    scope = derive_scope(question='missingbrand ' + token)
    result = KnowledgeQueries(stack[0]).search(scope, HUMAN, request_id='positive')
    assert [m['observation_id'] for m in result['manifest']] == [observation.id]
    assert result['scope']['matching_profile'] and result['coverage']['nonmatching_members'] == 0


def test_automatic_projection_is_field_and_type_aware_with_exact_selected_support(stack):
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    source(data, extra=(('metadata', {'nested': ['hiddenword', 10, True]}), ('unknown_field', 'hiddenword'),
        ('handle', ['hiddenword']), ('nickname', 12345), ('description', {'caption': 'hiddenword'}),
        ('malformed_key', {'platform': 'test', 'namespace': 'public', 'kind': ['account'], 'native_id': 'hiddenword'})))
    query = KnowledgeQueries(stack[0])
    assert query.search(derive_scope(question='hiddenword'), HUMAN, request_id='nested')['manifest'] == []
    assert query.search(derive_scope(question='12345'), HUMAN, request_id='number')['manifest'] == []
    assert len(query.search(QueryScope(logical_terms=('hiddenword',)), HUMAN, request_id='deliberate-terms')['manifest']) == 1
    for number, literal in enumerate(('tiktok', 'example.test/10', '2026-10')):
        assert len(query.search(QueryScope(text=literal), HUMAN, request_id='explicit-' + str(number))['manifest']) == 1
    source(data, caption='selectedword', selected={'author_account'})
    assert query.search(derive_scope(question='selectedword'), HUMAN, request_id='unselected')['manifest'] == []
    observed, support = source(data, author_id='typed-nativeword')
    result = query.search(derive_scope(question='nativeword'), HUMAN, request_id='typed-native')
    assert [m['observation_id'] for m in result['manifest']] == [observed.id]
    from smi_ingestion.retrieval import LiteralCandidates
    feature = LiteralCandidates(stack[0]).inspect(support, HUMAN, logical_terms=('nativeword', 'tiktok', 'video'),
        matching_profile=result['scope']['matching_profile'])[0]
    assert feature['logical_hits'] == ['nativeword'] and len(feature['matched_ids']) == 1
    metric, _ = source(data, author_id='metric-nativeword', metric=True)
    result = query.search(derive_scope(question='metric'), HUMAN, request_id='metric-native')
    assert [m['observation_id'] for m in result['manifest']] == [metric.id]
    assert query.search(derive_scope(question='10'), HUMAN, request_id='metric-value')['manifest'] == []


@pytest.mark.parametrize('value', ['opaque-product', 'Secret Blend', 'HiddenMix'])
def test_resolved_excluded_target_masks_aliases_and_overlaps_without_conflating_kinds(value):
    doc = {'catalog_id': 'opaque', 'version': 'v1', 'brands': [{'id': 'opaque-product', 'name': 'OwnerBrand', 'aliases': []}],
        'products': [{'id': 'opaque-product', 'brand_id': 'opaque-product', 'name': 'Secret Blend', 'aliases': ['HiddenMix'], 'specificity': 'family'}],
        'topics': [{'id': 'blend', 'name': 'Blend', 'aliases': []}]}
    catalog = Catalog.from_document(doc)
    scope = derive_scope(human_brief={'catalog_id': 'opaque', 'brand_id': 'opaque-product', 'product_ids': ['opaque-product'],
        'objective': 'OwnerBrand, but not Secret Blend or HiddenMix',
        'criteria': [{'kind': 'product', 'operator': 'exclude', 'value': value}]},
        catalog_contexts=({'catalog_id': 'opaque', 'digest': catalog.digest, 'document': doc},))
    assert scope.derived_targets == (('opaque', 'brand', 'opaque-product'),)
    assert scope.logical_terms == ()


def test_exclusion_cjk_boundaries_function_aliases_and_generated_profile():
    ctx = context()
    ctx['document']['brands'][0]['aliases'] = ['not', '별', 'ティルティル']
    ctx['digest'] = Catalog.from_document(ctx['document']).digest
    scope = derive_scope(question='not 별 ティルティル', catalog_contexts=(ctx,))
    assert scope.derived_targets == (('r1', 'brand', 'brand000'),) and not scope.logical_terms
    scope = derive_scope(human_brief={'objective': '한글 한 skincare', 'criteria': [{'kind': 'text', 'operator': 'exclude', 'value': '한'}],
        'executable_profile': {'objective': 'inventedprofileword'}})
    assert scope.logical_terms == ('skincare', '한글')
    explicit = QueryScope(text='men', logical_terms=('not',))
    assert derive_scope(human_brief={'objective': 'irrelevant'}, controls=explicit) == explicit


def test_saved_human_exclusion_cannot_supply_target_rank_bonus(stack):
    from smi_campaigns import Criterion
    criterion = Criterion('no-hero', 'Avoid Hero Cushion', 'product_mention', 'aprilskin-hero-cushion', operator='exclude')
    store, campaign = current_campaign(stack, brand_id='tirtir', product_ids=(),
        objective='TIRTIR cushion skincare creators, but not Hero Cushion', original_input=None, criteria=(criterion,))
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    first, support, _ = data.batch(['Hero Cushion'], account='excluded', publish=False)
    knowledge = KnowledgeStore(stack[0])
    prepared = knowledge.prepare_support(support, ('beauty-caption-lexicon-v1',), WORKER, request_id='excluded-product-only')
    claims = knowledge.read_interpretations(tuple(prepared['interpretation_ids']), HUMAN)
    product_ids = tuple(c['id'] for c in claims if c['predicate'] == 'product_mention')
    assert product_ids
    data.publications.publish(support, WORKER, request_id='excluded-product', interpretation_ids=product_ids)
    second, _, _ = data.batch(['skincare'], account='independent')
    view = prepare(store, campaign)
    scope = view['knowledge_query']['scope']
    assert ['beauty-caption-lexicon-v1', 'product', 'aprilskin-hero-cushion'] not in scope['derived_targets']
    assert set(scope['logical_terms']).isdisjoint({'but', 'not', 'hero'})
    assert [m['observation_id'] for m in view['knowledge_query']['manifest']] == [second[0].id, first[0].id]
    assert len(view['candidates']) == 2  # Account eligibility remains separate.
    assert prepare(store, campaign)['knowledge_query'] == view['knowledge_query']


def test_graph_seed_pins_catalogs_aliases_and_retry_but_filters_entities_literally(stack):
    knowledge = KnowledgeStore(stack[0])
    knowledge.migrate()
    ctx = context()
    knowledge.register_catalog(Catalog.from_document(ctx['document']), HUMAN)
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    first, _, _ = data.batch(['Aster skincare', 'skincare only'], catalog_ids=('r1',))
    data.batch(['Aster only'])
    graph = KnowledgeGraph(stack[0])
    graph.migrate()
    for text in ('skincare routine', 'Aster skincare'):
        result = graph.search(GraphScope(text=text), HUMAN, request_id=text)
        query = KnowledgeQueries(stack[0]).read(result['query_result_id'], HUMAN)
        scope = query['scope']
        assert scope['catalog_contexts'] == [['r1', ctx['digest']]]
        assert all(scope[k] for k in ('compiler_version', 'function_word_version', 'normalization_version', 'index_version', 'ranking_version', 'matching_profile'))
        assert 'diagnostics' in scope and scope['text'] == ''
        assert {m['observation_id'] for m in query['manifest']} == {o.id for o in first}
        if text == 'Aster skincare':
            assert len(result['entities']) == 1
            assert any(a['field'] == 'caption' and a['value'] == 'Aster skincare' for a in result['entities'][0]['attributes'])
    other = context()
    other['document']['catalog_id'] = 'new-catalog'
    knowledge.register_catalog(Catalog.from_document(other['document']), HUMAN)
    retried = graph.search(GraphScope(text='Aster skincare'), HUMAN, request_id='Aster skincare')
    assert retried['query_result_id'] == result['query_result_id'] and retried['manifest'] == result['manifest']
    for text in ('absentword', '한'):
        assert graph.search(GraphScope(text=text), HUMAN, request_id=text)['manifest'] == []
    browse = graph.search(GraphScope(member_limit=1), HUMAN, request_id='browse')
    assert len(browse['manifest']) == 1 and browse['coverage']['result_limit_reached']


def test_old_profiles_reopen_answers_queries_and_continuations_without_recompiling(stack, monkeypatch):
    import smi_knowledge.queries as compiler
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    source(data)
    old = QueryScope(logical_terms=('tiktok', 'video', 'zzzbrand'), compiler_version='human-literal-scope-v2',
        function_word_version='en-ko-ja-function-words-v1', limit=20)
    assert 'matching_profile' not in old.document()
    assistant, _, model = configured(stack[0])
    with monkeypatch.context() as patch:
        patch.setattr(compiler, 'derive_scope', lambda **kwargs: old)
        answer = assistant.ask(QUESTIONS[1], HUMAN, request_id='historical')
    assert len(model.calls) == 1 and answer['input_support_ids']
    KnowledgeStore(stack[0]).register_catalog(Catalog.from_document(context()['document']), HUMAN)
    with monkeypatch.context() as patch:
        patch.setattr(compiler, 'derive_scope', lambda **kwargs: pytest.fail('retry recompiled'))
        retry = assistant.ask(QUESTIONS[1], HUMAN, request_id='historical')
    assert retry['knowledge_query'] == answer['knowledge_query'] and len(model.calls) == 1
    fresh = assistant.ask(QUESTIONS[1], HUMAN, request_id='fresh')
    assert fresh['knowledge_query']['scope']['compiler_version'] == 'human-literal-scope-v3'
    assert fresh['input_support_ids'] == [] and len(model.calls) == 1
    query = KnowledgeQueries(stack[0])
    original = query.search(old, HUMAN, request_id='old-query')
    assert query.search(old, HUMAN, request_id='old-query') == original
    bounded = replace(old, scan_bound=1)
    page = query.search(bounded, HUMAN, request_id='old-page')
    continuation = replace(bounded, continuation=page['coverage']['continuation'])
    with pytest.raises(EvidenceError, match='invalid_knowledge_continuation'):
        query.search(replace(continuation, matching_profile=fresh['knowledge_query']['scope']['matching_profile']), HUMAN, request_id='profile-crossing')
    assert len(query.search(continuation, HUMAN, request_id='old-next')['manifest']) == 1
    with pytest.raises(EvidenceError, match='invalid_knowledge_query_scope'):
        replace(old, matching_profile='unknown-profile')
    new_scope = derive_scope(question=QUESTIONS[1], controls=QueryScope(scan_bound=1))
    new_page = query.search(new_scope, HUMAN, request_id='new-page')
    with pytest.raises(EvidenceError, match='invalid_knowledge_continuation'):
        query.search(replace(new_scope, matching_profile=None, continuation=new_page['coverage']['continuation']), HUMAN, request_id='new-to-old')


def test_automatic_profile_does_not_resurrect_index_after_withdrawal(stack):
    from smi_ingestion.retrieval import rebuild
    from psycopg.types.json import Jsonb
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    observation, support = source(data, caption='retainedword')
    query = KnowledgeQueries(stack[0])
    scope = derive_scope(question='retainedword')
    saved = query.search(scope, HUMAN, request_id='before')
    assert len(saved['manifest']) == 1
    stack[1].revoke(observation.id)
    assert query.search(scope, HUMAN, request_id='withdrawn')['manifest'] == []
    with stack[0].connect() as c:
        c.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(asdict(observation.policy)), observation.id))
        assert rebuild(c, observation_ids=(observation.id,))['indexed_rows'] == 0
        assert c.execute('SELECT retrieval_purged FROM source_observations WHERE id=%s', (observation.id,)).fetchone()['retrieval_purged']
        assert c.execute('SELECT count(*) AS n FROM field_assertions WHERE derivation_id=%s AND cardinality(retrieval_terms)>0', (support[0].derivation_id,)).fetchone()['n'] == 0
    assert query.search(scope, HUMAN, request_id='restored')['manifest'] == []
    assert query.read(saved['result_id'], HUMAN)['manifest'] == saved['manifest']


def test_automatic_kr_jp_aliases_still_require_selected_supported_claims(stack):
    ctx = context()
    ctx['document']['brands'][0]['aliases'] = ['별', 'ティルティル']
    catalog = Catalog.from_document(ctx['document'])
    ctx['digest'] = catalog.digest
    knowledge = KnowledgeStore(stack[0])
    knowledge.migrate()
    knowledge.register_catalog(catalog, HUMAN)
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    observed, _, _ = data.batch(['별', 'ティルティル'], catalog_ids=('r1',))
    data.batch(['별 ティルティル'])
    for number, question in enumerate(('별', 'ティルティル')):
        query = KnowledgeQueries(stack[0]).search(derive_scope(question=question, catalog_contexts=(ctx,)), HUMAN, request_id=str(number))
        assert {m['observation_id'] for m in query['manifest']} == {o.id for o in observed}


def test_automatic_account_mode_counts_only_allowed_hits_without_dropping_accounts(stack):
    from smi_ingestion.retrieval import LiteralCandidates
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    _, support = source(data)
    scope = derive_scope(human_brief={'objective': 'tiktok'})
    query = KnowledgeQueries(stack[0]).search(scope, HUMAN, request_id='account-mode')
    assert len(query['manifest']) == 1 and query['coverage']['distinct_accounts_selected'] == 1
    port = LiteralCandidates(stack[0])
    broad = port.inspect(support, HUMAN, logical_terms=('tiktok',))[0]
    automatic = port.inspect(support, HUMAN, logical_terms=('tiktok',), matching_profile=scope.matching_profile)[0]
    assert broad['logical_hits'] == ['tiktok'] and broad['matched_ids']
    assert automatic['logical_hits'] == [] and automatic['matched_ids'] == []
