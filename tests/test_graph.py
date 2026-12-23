from __future__ import annotations

from dataclasses import asdict

from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications
from test_publications import HUMAN, WORKER, ingest_account


def publish_post(stack, *, native_id='post-1', platform='test', namespace='public', handle='same-handle', synthetic=False):
    db, _, _, _ = stack
    run_id, observation = ingest_account(stack, native_id=native_id, synthetic=synthetic)
    post = ExternalKey(platform, namespace, 'content', native_id)
    author = ExternalKey(platform, namespace, 'account', 'author-1')
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((post, author), (
        FieldCandidate(post, 'caption', 'observed', '<script>visible caption</script>', '$.caption'),
        FieldCandidate(post, 'author_account', 'observed', asdict(author), '$.author'),
        FieldCandidate(author, 'handle', 'observed', handle, '$.handle'),
        FieldCandidate(author, 'display_name', 'not_returned', None, '$.name'),
    ), ()), 'graph-fixture:v1')
    publications = KnowledgePublications(db)
    publications.migrate()
    publications.publish(IngestedEvidence(db).select_run(run_id, HUMAN, include_synthetic=synthetic), WORKER,
                         request_id=f'{platform}:{namespace}:{native_id}', include_synthetic=synthetic)
    return observation


def test_graph_search_and_one_hop_reopen_preserve_native_identity_and_support(stack):
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, _, _, _ = stack
    observation = publish_post(stack)
    graph = KnowledgeGraph(db)
    graph.migrate()
    result = graph.search(GraphScope(text='same-handle', kinds=('account',)), HUMAN, request_id='graph-first')
    assert len(result['entities']) == 1
    author = result['entities'][0]
    assert author['identity'] == {'platform': 'test', 'namespace': 'public', 'kind': 'account', 'native_id': 'author-1'}
    assert author['label'] == 'same-handle'
    assert 'display_name:not_returned' in author['unknowns']
    detail = KnowledgeGraph(db).read(result['search_id'], HUMAN, entity_id=author['entity_id'])
    assert detail['selected']['identity'] == author['identity']
    assert len(detail['neighbors']) == 1
    assert detail['neighbors'][0]['identity']['native_id'] == 'post-1'
    edge = detail['relationships'][0]
    assert edge['predicate'] == 'author_account'
    assert edge['basis'] == 'observed'
    assert edge['support']['observation_id'] == observation.id
    assert edge['support']['method']['mapper_key'] == 'graph-fixture:v1'
    assert edge['support']['captured_at'] == '2026-10-01T00:00:00+00:00'
    assert edge['support']['source_as_of'] is None
    assert edge['assertion_id'] in detail['manifest'][0]['assertion_ids']
    assert detail['producer'] == {'actor_id': 'operator', 'kind': 'human'}
    assert detail['limitations'] == ['bounded_published_support', 'not_complete_market_coverage', 'adjacency_does_not_establish_identity_equivalence', 'mentions_do_not_establish_use_or_endorsement']


def publish_product_mention(stack, *, source_only_first=False, include_brand=False):
    from smi_ingestion.evidence_sets import SnapshotImporter
    from smi_knowledge import KnowledgeStore
    from test_evidence_sets import DATASET, MANIFEST, POLICY
    from test_knowledge import CATALOG, CATALOG_ID

    db, evidence, _, _ = stack
    store = KnowledgeStore(db)
    store.migrate()
    imported = SnapshotImporter(evidence).import_snapshot(MANIFEST, HUMAN, POLICY)
    store.register_catalog(CATALOG, HUMAN)
    prepared = store.prepare(DATASET, CATALOG_ID, WORKER)
    interpretations = store.read(prepared['run_id'], HUMAN)['interpretations']
    brands = {p['id']: p['brand_id'] for p in CATALOG.document['products']}
    claim = next(c for c in interpretations if c['predicate'] == 'product_mention' and (not include_brand or any(
        b['subject_id'] == c['subject_id'] and b['predicate'] == 'brand_mention' and b['value']['brand_id'] == brands[c['value']['product_id']]
        for b in interpretations)))
    support = tuple(r for r in IngestedEvidence(db).select_run(imported['run_id'], HUMAN) if r.observation_id == claim['observation_id'])
    if source_only_first:
        KnowledgePublications(db).publish(support, WORKER, request_id='source-only-before-interpretation')
    claims = (claim['id'],)
    if include_brand:
        brand_id = next(p['brand_id'] for p in CATALOG.document['products'] if p['id'] == claim['value']['product_id'])
        brand = next(c for c in store.read(prepared['run_id'], HUMAN)['interpretations']
                     if c['subject_id'] == claim['subject_id'] and c['predicate'] == 'brand_mention' and c['value']['brand_id'] == brand_id)
        claims += (brand['id'],)
    KnowledgePublications(db).publish(support, WORKER, request_id='product-mention', interpretation_ids=claims)
    return store.read_interpretations((claim['id'],), HUMAN)[0]


def test_derived_mention_and_human_catalog_relationship_keep_distinct_basis_and_dates(stack):
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, _, _, _ = stack
    claim = publish_product_mention(stack)
    graph = KnowledgeGraph(db)
    graph.migrate()
    result = graph.search(GraphScope(kinds=('product',)), HUMAN, request_id='product')
    product = result['entities'][0]
    assert product['identity'] == {'kind': 'product', 'reference_id': claim['value']['product_id']}
    detail = graph.read(result['search_id'], HUMAN, entity_id=product['entity_id'])
    assert {e['basis'] for e in detail['relationships']} == {'derived', 'human'}
    derived = next(e for e in detail['relationships'] if e['basis'] == 'derived')
    assert derived['interpretation']['id'] == claim['id']
    assert derived['interpretation']['span'] == claim['span']
    assert derived['interpretation']['method_version'] == 'caption-literal-rules-v1'
    assert derived['interpretation']['review_status'] == 'provisional'
    human = next(e for e in detail['relationships'] if e['basis'] == 'human')
    assert human['predicate'] == 'catalog_brand'
    assert human['catalog']['recorded_by'] == HUMAN.actor_id
    assert human['catalog']['recorded_at']
    assert human['catalog']['catalog_id'] == claim['catalog_id']
    assert human['support']['observation_id'] == claim['observation_id']
    assert {n['identity']['kind'] for n in detail['neighbors']} == {'content', 'brand'}
    by_name = graph.search(GraphScope(text=product['label'], kinds=('product',)), HUMAN, request_id='configured-name')
    assert by_name['entities'][0]['entity_id'] == product['entity_id']


def test_graph_bounds_identity_filters_empty_results_and_no_second_hop(stack):
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, _, _, _ = stack
    for index in range(3):
        publish_post(stack, native_id=f'post-{index}')
    publish_post(stack, native_id='foreign-platform-post', platform='other')
    publish_post(stack, native_id='foreign-namespace-post', namespace='provider-private')
    graph = KnowledgeGraph(db)
    graph.migrate()
    authors = graph.search(GraphScope(text='same-handle', kinds=('account',)), HUMAN, request_id='same-handles')
    assert len(authors['entities']) == 3
    assert len({n['entity_id'] for n in authors['entities']}) == 3
    assert all(n['identity']['kind'] == 'account' for n in authors['entities'])
    narrowed = graph.search(GraphScope(text='same-handle', platforms=('test',), namespaces=('public',),
                                       kinds=('account',), neighbor_limit=2), HUMAN, request_id='narrowed')
    assert len(narrowed['entities']) == 1
    detail = graph.read(narrowed['search_id'], HUMAN, entity_id=narrowed['entities'][0]['entity_id'])
    assert len(detail['relationships']) == 2
    assert len(detail['neighbors']) == 2
    assert detail['current_coverage']['immediate_relationships'] == 3
    assert detail['current_coverage']['neighbor_limit_reached'] is True
    assert all(detail['selected']['entity_id'] in (e['source'], e['target']) for e in detail['relationships'])
    limited = graph.search(GraphScope(entity_limit=1, member_limit=2), HUMAN, request_id='limits')
    assert len(limited['entities']) == 1
    assert limited['coverage']['result_limit_reached'] is True
    assert limited['current_coverage']['entity_limit_reached'] is True
    assert graph.search(GraphScope(text='nonexistent-entity'), HUMAN, request_id='empty')['entities'] == []
    assert graph.search(GraphScope(captured_from='2026-10-02T00:00:00Z'), HUMAN, request_id='later')['entities'] == []


def test_graph_current_process_display_retention_withdrawal_and_supersession_hide_labels(stack):
    from dataclasses import asdict

    from psycopg.types.json import Jsonb

    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, evidence, _, _ = stack
    observation = publish_post(stack, handle='SECRET-GRAPH-HANDLE')
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(), HUMAN, request_id='before-denial')
    author = next(n for n in saved['entities'] if n['identity']['kind'] == 'account')
    original_policy = asdict(evidence.get(observation.id).policy)
    for permission in ('can_process', 'can_display', 'can_retain'):
        policy = {**original_policy, permission: False}
        with db.connect() as connection:
            connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(policy), observation.id))
        reopened = KnowledgeGraph(db).read(saved['search_id'], HUMAN, entity_id=author['entity_id'])
        assert reopened['entities'] == []
        assert reopened['selected'] is None
        assert reopened['selection_status'] == 'unavailable'
        assert reopened['relationships'] == []
        assert reopened['neighbors'] == []
        assert 'SECRET-GRAPH-HANDLE' not in str(reopened)
        assert 'visible caption' not in str(reopened)
        assert 'example.test' not in str(reopened)
    with db.connect() as connection:
        connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(original_policy), observation.id))
    evidence.revoke(observation.id)
    assert graph.read(saved['search_id'], HUMAN)['current_coverage']['unavailable_or_superseded_members'] == 1


def test_graph_human_and_derived_adjacency_disappears_when_selected_source_is_denied(stack):
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, evidence, _, _ = stack
    claim = publish_product_mention(stack)
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(kinds=('product',)), HUMAN, request_id='before-product-denial')
    product = saved['entities'][0]
    evidence.revoke(claim['observation_id'])
    reopened = KnowledgeGraph(db).read(saved['search_id'], HUMAN, entity_id=product['entity_id'])
    assert reopened['entities'] == []
    assert reopened['selection_status'] == 'unavailable'
    assert reopened['relationships'] == []
    assert product['label'] not in str(reopened)
    assert claim['span']['text'] not in str(reopened)


def test_graph_workspace_synthetic_retry_and_restart_keep_exact_pinned_selection(stack):
    import pytest

    from smi_ingestion.evidence import EvidenceError
    from smi_ingestion.evidence_sets import ActorContext
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, _, _, _ = stack
    publish_post(stack, native_id='development-only', synthetic=True)
    graph = KnowledgeGraph(db)
    graph.migrate()
    assert graph.search(GraphScope(), HUMAN, request_id='without-development')['entities'] == []
    saved = graph.search(GraphScope(), HUMAN, request_id='development', include_synthetic=True)
    assert len(saved['entities']) == 2
    with pytest.raises(EvidenceError, match='synthetic_evidence_excluded'):
        graph.read(saved['search_id'], HUMAN)
    publish_post(stack, native_id='new-publication')
    assert KnowledgeGraph(db).read(saved['search_id'], HUMAN, include_synthetic=True)['manifest'] == saved['manifest']
    assert graph.search(GraphScope(), HUMAN, request_id='development', include_synthetic=True)['manifest'] == saved['manifest']
    with pytest.raises(EvidenceError, match='graph_request_conflict'):
        graph.search(GraphScope(text='changed'), HUMAN, request_id='development', include_synthetic=True)
    with pytest.raises(EvidenceError, match='graph_request_conflict'):
        graph.search(GraphScope(), WORKER, request_id='development', include_synthetic=True)
    foreign = ActorContext('foreign', 'reader', 'human')
    with pytest.raises(EvidenceError, match='workspace_access_denied'):
        graph.read(saved['search_id'], foreign, include_synthetic=True)
    with pytest.raises(EvidenceError, match='graph_search_not_found'):
        KnowledgeGraph(db, 'foreign').read(saved['search_id'], foreign, include_synthetic=True)
    assert KnowledgeGraph(db, 'foreign').search(GraphScope(), foreign, request_id='empty')['entities'] == []


def test_local_graph_journey_escapes_filters_neighbors_restarts_and_withholds_denied_support(stack):
    import json
    import uuid

    from smi_knowledge.graph import KnowledgeGraph
    from smi_review import ReviewApp
    from test_client_foundation import exchange
    from test_graph_parity import catalog_texts
    from test_review import request, running

    db, evidence, _, _ = stack
    observation = publish_post(stack, handle='<script>graph-handle</script>')
    KnowledgeGraph(db).migrate()
    texts = catalog_texts()['en']
    with running(ReviewApp(db, actor_id='named-graph-marketer')) as url:
        status, _, page = request(url, path='/knowledge/graph')
        assert status == 200
        assert '5,000 combined metadata and candidate inspections' in texts['graph.search.budgetNote']
        assert 'inspected window' in texts['graph.search.rankingNote'] and 'continuation coverage' in texts['graph.search.workNote']
        assert not any('100 recent publications' in text for text in texts.values())
        csrf = json.loads(request(url, path='/api/v1/bootstrap')[2])['data']['csrf_token']
        status, headers, raw = exchange(url, 'POST', '/api/v1/graph/searches', {'request_id': str(uuid.uuid4()), 'payload': {
            'text': 'graph-handle', 'kinds': ['account'], 'neighbor_limit': 1,
        }}, headers={'X-CSRF-Token': csrf})
        assert status == 200
        search_id = json.loads(raw)['data']['search_id']
        path = f'/api/v1/graph/searches/{search_id}/pages'
        status, headers, page = request(url, path=path)
        assert status == 200
        assert headers['Content-Type'] == 'application/json; charset=utf-8' and headers['X-Content-Type-Options'] == 'nosniff'
        assert json.dumps('<script>graph-handle</script>') in page
        assert [node['label'] for node in json.loads(page)['data']['nodes']] == ['<script>graph-handle</script>']
        assert json.loads(request(url, path=f'/api/v1/graph/searches/{search_id}')[2])['data']['producer']['actor_id'] == 'named-graph-marketer'
        selection = f"{path}?root={json.loads(page)['data']['nodes'][0]['entity_id']}"
        status, _, detail = request(url, path=selection)
        assert status == 200
        assert json.loads(detail)['data']['traversal']['max_hops'] == 1 and '{hops}' in texts['graph.inspector.relationships']
        assert [(edge['predicate'], edge['basis']) for edge in json.loads(detail)['data']['relationships']] == [('author_account', 'observed')]
        assert 'author_account' in detail
        assert 'observed' in detail
        assert observation.id in detail
        assert json.dumps('<script>visible caption</script>') in detail
        assert 'graph-fixture:v1' in detail
        assert '2026-10-01T00:00:00+00:00' in detail
        status, _, forged = exchange(url, 'POST', '/api/v1/graph/searches', {'request_id': str(uuid.uuid4()), 'payload': {
            'actor_id': 'forged-actor', 'text': '<img src=x>',
        }}, headers={'X-CSRF-Token': csrf})
        assert status == 400 and json.loads(forged)['error']['code'] == 'invalid_request'
        assert b'forged-actor' not in forged
        assert b'<img' not in forged
        status, _, refused = exchange(url, 'POST', '/api/v1/graph/searches', {'request_id': str(uuid.uuid4()), 'payload': {}},
                                      headers={'X-CSRF-Token': 'wrong'})
        assert status == 403 and json.loads(refused)['error']['code'] == 'csrf_required'
        status, _, _ = exchange(url, 'POST', '/api/v1/graph/searches', {'request_id': str(uuid.uuid4()), 'payload': {}},
                                headers={'X-CSRF-Token': csrf, 'Origin': 'https://evil.test'})
        assert status == 403
        status, _, raw = exchange(url, 'POST', '/api/v1/graph/searches', {'request_id': str(uuid.uuid4()), 'payload': {'text': 'no-such-entity'}},
                                  headers={'X-CSRF-Token': csrf})
        assert status == 200
        assert 'No matching permitted entities' in texts['graph.seed.empty']
        assert json.loads(request(url, path=f"/api/v1/graph/searches/{json.loads(raw)['data']['search_id']}/pages")[2])['data']['status'] == 'empty'
    evidence.revoke(observation.id)
    with running(ReviewApp(db)) as url:
        status, _, detail = request(url, path=selection)
        assert status == 200
        assert 'Selected entity unavailable' in texts['graph.inspector.unavailable']
        assert json.loads(detail)['data']['status'] == 'root_unavailable'
        assert 'visible caption' not in detail
        assert 'example.test' not in detail
        # P6: the seed page held the handle before the revocation (the json.dumps check of the same path above).
        assert 'graph-handle' not in request(url, path=path)[2]
    with running(ReviewApp(db, workspace_id='foreign')) as url:
        assert request(url, path=f'/api/v1/graph/searches/{search_id}')[0] == 404


def test_graph_republished_interpretation_links_only_publication_that_contains_its_claim(stack):
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, _, _, _ = stack
    claim = publish_product_mention(stack, source_only_first=True)
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(kinds=('product',)), HUMAN, request_id='republished-claim')
    detail = graph.read(saved['search_id'], HUMAN, entity_id=saved['entities'][0]['entity_id'])
    derived = next(e for e in detail['relationships'] if e['basis'] == 'derived')
    supporting = KnowledgePublications(db).read(derived['support']['publication_id'], HUMAN)
    assert claim['id'] in [c['id'] for c in supporting['interpretations']]
    assert derived['support']['publication_context']['publication_time'] == supporting['published_at']
    assert len([e for e in detail['relationships'] if e['basis'] == 'derived']) == 1


def test_graph_publication_dates_belong_to_exact_content_subject_in_multi_post_observation(stack):
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, _, _, _ = stack
    run_id, observation = ingest_account(stack)
    posts = [ExternalKey('test', 'public', 'content', f'dated-post-{i}') for i in (1, 2)]
    author = ExternalKey('test', 'public', 'account', 'dated-author')
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((*posts, author), (
        FieldCandidate(posts[0], 'published_at', 'observed', '2026-09-01T00:00:00Z', '$.posts[0].date'),
        FieldCandidate(posts[0], 'author_account', 'observed', asdict(author), '$.posts[0].author'),
        FieldCandidate(posts[1], 'published_at', 'observed', '2026-09-21T00:00:00Z', '$.posts[1].date'),
        FieldCandidate(posts[1], 'author_account', 'observed', asdict(author), '$.posts[1].author'),
    ), ()), 'multi-post:v1')
    KnowledgePublications(db).migrate()
    KnowledgePublications(db).publish(IngestedEvidence(db).select_run(run_id, HUMAN), WORKER, request_id='two-dates')
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(kinds=('account',)), HUMAN, request_id='dated-graph')
    detail = graph.read(saved['search_id'], HUMAN, entity_id=saved['entities'][0]['entity_id'])
    neighbors = {n['entity_id']: n for n in detail['neighbors']}
    actual = {neighbors[e['source']]['identity']['native_id']: e['support']['source_published_at'] for e in detail['relationships']}
    assert actual == {'dated-post-1': '2026-09-01T00:00:00Z', 'dated-post-2': '2026-09-21T00:00:00Z'}
    assert detail['selected']['support'][0]['source_published_at'] is None


def test_graph_source_only_metric_only_unpublished_and_superseded_support_remain_explicit(stack):
    from datetime import datetime, timezone

    from smi_ingestion.contracts import MetricCandidate
    from smi_knowledge.graph import GraphScope, KnowledgeGraph
    from test_knowledge_queries import publish_account

    db, _, _, _ = stack
    _, source_only = publish_account(stack, 'source-only')
    run_id, metric_only = ingest_account(stack, native_id='metric-account')
    key = ExternalKey('test', 'public', 'account', 'metric-account')
    CanonicalWriter(db).apply(metric_only.id, NormalizedBatch((key,), (), (
        MetricCandidate(key, 'test.followers.v1', 'followers', 17, '17', 'exact', 'count', datetime(2026, 10, 1, tzinfo=timezone.utc), '$.followers'),
    )), 'metrics:v2')
    KnowledgePublications(db).publish(IngestedEvidence(db).select_run(run_id, HUMAN), WORKER, request_id='metric-only')
    ingest_account(stack, native_id='NEVER-PUBLISHED')
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(kinds=('account',)), HUMAN, request_id='incomplete-profiles')
    assert {n['identity']['native_id'] for n in saved['entities']} == {'account-1', 'metric-account'}
    incomplete = next(n for n in saved['entities'] if n['identity']['native_id'] == 'account-1')
    assert incomplete['label'] == 'account-1'
    assert 'handle:not_returned' in incomplete['unknowns']
    metric_node = next(n for n in saved['entities'] if n['identity']['native_id'] == 'metric-account')
    assert metric_node['attributes'] == []
    assert metric_node['metrics'][0]['value'] == 17
    CanonicalWriter(db).apply(source_only.id, NormalizedBatch((ExternalKey('test', 'public', 'account', 'account-1'),), (
        FieldCandidate(ExternalKey('test', 'public', 'account', 'account-1'), 'handle', 'observed', 'NEW-NOT-IN-OLD-GRAPH', '$.handle'),
    ), ()), 'corrected:v2')
    reopened = graph.read(saved['search_id'], HUMAN, entity_id=incomplete['entity_id'])
    assert reopened['selection_status'] == 'unavailable'
    assert reopened['current_coverage']['unavailable_or_superseded_members'] == 1
    assert [n['identity']['native_id'] for n in reopened['entities']] == ['metric-account']
    assert 'NEW-NOT-IN-OLD-GRAPH' not in str(reopened)


def test_graph_retries_concurrently_and_rejects_unbounded_or_forged_public_inputs(stack):
    from concurrent.futures import ThreadPoolExecutor

    import pytest

    from smi_ingestion.evidence import EvidenceError
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    db, _, _, _ = stack
    publish_post(stack)
    graph = KnowledgeGraph(db)
    graph.migrate()
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: graph.search(GraphScope(), HUMAN, request_id='concurrent'), range(2)))
    assert results[0]['search_id'] == results[1]['search_id']
    assert results[0]['manifest'] == results[1]['manifest']
    for scope in ({'member_limit': 101}, {'entity_limit': 0}, {'neighbor_limit': 51}, {'neighbor_limit': True},
                  {'kinds': ('creator',)}, {'namespaces': ('test',) * 11}, {'captured_from': '2026-01-01'}, {'text': 'x' * 501}):
        with pytest.raises(EvidenceError):
            GraphScope(**scope)
    with pytest.raises(EvidenceError, match='invalid_graph_entity'):
        graph.read(results[0]['search_id'], HUMAN, entity_id='forged-entity')
    unknown = graph.read(results[0]['search_id'], HUMAN, entity_id='0' * 64)
    assert unknown['selection_status'] == 'unavailable'
    assert unknown['selected'] is None


def test_explicit_multi_hop_traversal_retains_each_relationship_basis_and_exact_support(stack):
    from smi_knowledge.graph import GraphScope, GraphTraversal, KnowledgeGraph

    db, _, _, _ = stack
    claim = publish_product_mention(stack, source_only_first=True)
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(kinds=('brand',)), HUMAN, request_id='brand-traversal')
    brand = saved['entities'][0]
    direct = graph.read(saved['search_id'], HUMAN, entity_id=brand['entity_id'])
    assert {n['identity']['kind'] for n in direct['neighbors']} == {'product'}
    expanded = graph.read(saved['search_id'], HUMAN, entity_id=brand['entity_id'],
                          traversal=GraphTraversal(max_hops=2))
    assert {n['identity']['kind'] for n in expanded['neighbors']} == {'product', 'content'}
    assert {e['basis'] for e in expanded['relationships']} == {'derived', 'human'}
    assert expanded['traversal']['max_hops'] == 2
    assert expanded['traversal_coverage']['depth_reached'] == 2
    for edge in expanded['relationships']:
        assert edge['support']['observation_id'] == claim['observation_id']
        publication = KnowledgePublications(db).read(edge['support']['publication_id'], HUMAN)
        assert claim['id'] in [c['id'] for c in publication['interpretations']]
        assert edge['support']['publication_context']['publication_time'] == publication['published_at']
    assert expanded['manifest'] == direct['manifest']


def test_traversal_cycles_and_independent_work_node_edge_and_hop_bounds_are_visible(stack):
    from smi_knowledge.graph import GraphScope, GraphTraversal, KnowledgeGraph

    db, _, _, _ = stack
    publish_product_mention(stack, include_brand=True)
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(kinds=('brand',)), HUMAN, request_id='cyclic-traversal')
    root = saved['entities'][0]['entity_id']
    cycle = graph.read(saved['search_id'], HUMAN, entity_id=root, traversal=GraphTraversal(max_hops=3))
    assert {e['predicate'] for e in cycle['relationships']} == {'author_account', 'brand_mention', 'product_mention', 'catalog_brand'}
    assert len(cycle['neighbors']) == 3
    assert len({e['relationship_id'] for e in cycle['relationships']}) == 4
    assert cycle['traversal_coverage']['truncated'] is False
    for controls, flag in ((GraphTraversal(max_hops=1), 'hop_limit_reached'),
                           (GraphTraversal(max_hops=3, node_limit=1), 'node_limit_reached'),
                           (GraphTraversal(max_hops=3, relationship_limit=1), 'relationship_limit_reached'),
                           (GraphTraversal(max_hops=3, work_limit=1), 'work_limit_reached')):
        bounded = graph.read(saved['search_id'], HUMAN, entity_id=root, traversal=controls)
        coverage = bounded['traversal_coverage']
        assert coverage[flag] is True
        assert coverage['truncated'] is True
        assert len(bounded['neighbors']) < controls.node_limit
        assert len(bounded['relationships']) <= controls.relationship_limit
        assert coverage['inspected_relationships'] <= controls.work_limit


def test_traversal_filters_direction_source_context_and_input_bounds(stack):
    import pytest

    from smi_ingestion.evidence import EvidenceError
    from smi_knowledge.graph import GraphScope, GraphTraversal, KnowledgeGraph

    db, _, _, _ = stack
    claim = publish_product_mention(stack)
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(kinds=('brand',)), HUMAN, request_id='filtered-traversal')
    root = saved['entities'][0]['entity_id']
    read = lambda **kw: graph.read(saved['search_id'], HUMAN, entity_id=root, traversal=GraphTraversal(max_hops=3, **kw))
    incoming = read(direction='incoming')
    assert {e['predicate'] for e in incoming['relationships']} == {'catalog_brand', 'product_mention'}
    assert read(direction='outgoing')['relationships'] == []
    assert {n['identity']['kind'] for n in read(kinds=('product',))['neighbors']} == {'product'}
    assert len(read(bases=('human',))['relationships']) == 1
    assert len(read(predicates=('catalog_brand',))['relationships']) == 1
    assert read(observation_ids=('00000000-0000-0000-0000-000000000000',))['relationships'] == []
    exact = read(observation_ids=(claim['observation_id'],))
    assert all(e['support']['observation_id'] == claim['observation_id'] for e in exact['relationships'])
    assert {e['basis'] for e in exact['relationships']} >= {'human', 'derived'}
    assert read(namespaces=('unrelated',))['neighbors'] == []
    assert read(platforms=('unrelated',))['relationships'][0]['basis'] == 'human'
    for invalid in ({'max_hops': 4}, {'max_hops': True}, {'node_limit': 101}, {'relationship_limit': 51},
                    {'work_limit': 5001}, {'work_limit': 0}, {'direction': []}, {'kinds': ('creator',)},
                    {'bases': ('verified',)}, {'predicates': ('same_creator',)}, {'observation_ids': ('not-a-uuid',)},
                    {'platforms': ('test',) * 11}, {'namespaces': 'public'}):
        with pytest.raises(EvidenceError, match='invalid_graph_traversal'):
            GraphTraversal(**invalid)
    with pytest.raises(EvidenceError, match='invalid_graph_traversal'):
        graph.read(saved['search_id'], HUMAN, entity_id=root, traversal={})


def test_http_multi_hop_filters_back_reopen_errors_and_exact_source_detail(stack):
    import json
    import uuid
    from pathlib import Path
    from urllib.parse import urlencode

    from smi_knowledge.graph import KnowledgeGraph
    from smi_review import ReviewApp
    from test_client_foundation import exchange
    from test_graph_parity import catalog_texts
    from test_review import request, running

    def supports(body):
        # P6: the observation IDs of the support of each item, not the request echo in `traversal`.
        data = json.loads(body)['data']
        found = set()
        for item in data['nodes']:
            found |= {entry['observation_id'] for entry in item['support']}
        for item in data['relationships']:
            found.add(item['support']['observation_id'])
        return found

    db, evidence, _, _ = stack
    first = publish_post(stack, native_id='first-source', handle='FIRST-SOURCE-LABEL')
    second = publish_post(stack, native_id='second-source', handle='SECOND-SOURCE-LABEL')
    KnowledgeGraph(db).migrate()
    texts = catalog_texts()['en']
    with running(ReviewApp(db)) as url:
        csrf = json.loads(request(url, path='/api/v1/bootstrap')[2])['data']['csrf_token']
        status, _, raw = exchange(url, 'POST', '/api/v1/graph/searches', {'request_id': str(uuid.uuid4()), 'payload': {'kinds': ['account']}},
                                  headers={'X-CSRF-Token': csrf})
        assert status == 200
        base = f"/api/v1/graph/searches/{json.loads(raw)['data']['search_id']}/pages"
        match_page = request(url, path=base)[2]
        root = json.loads(match_page)['data']['nodes'][0]['entity_id']
        query = {'root': root, 'max_hops': '2', 'direction': 'incoming', 'observation': first.id,
                 'predicate': 'author_account', 'basis': 'observed', 'relationship_limit': '2', 'work_limit': '10'}
        selected_path = base + '?' + urlencode(query)
        status, _, page = request(url, path=selected_path)
        assert status == 200
        neighbor_id = next(node['entity_id'] for node in json.loads(page)['data']['nodes'] if node['entity_id'] != root)
        labelled_path = base + '?' + urlencode({**query, 'root': neighbor_id, 'direction': 'outgoing'})
        labelled = request(url, path=labelled_path)[2]
        unfiltered = {key: value for key, value in query.items() if key != 'observation'}
        assert root in labelled and 'FIRST-SOURCE-LABEL' in labelled
        # P6: the same path with no observation filter holds the second label (a positive control).
        assert 'SECOND-SOURCE-LABEL' in request(url, path=base + '?' + urlencode({**unfiltered, 'root': neighbor_id, 'direction': 'outgoing'}))[2]
        assert 'SECOND-SOURCE-LABEL' not in labelled
        assert first.id in page
        assert 'Bounded traversal' in texts['graph.filters.title']
        assert 'current exploration' in texts['graph.filters.intro']
        assert json.loads(page)['data']['traversal']['max_hops'] == 2
        neighbor_path = base + '?' + urlencode({**query, 'root': neighbor_id})
        status, _, neighbor = request(url, path=neighbor_path)
        assert status == 200
        # P22 (Back to previous selection) is browser Back over the select entries of the screen URL.
        assert "test('E119 Back and Forward apply the select value with no push" in (Path(__file__).parent / 'client/graph.test.mjs').read_text(
            encoding='utf-8')
        back = request(url, path=selected_path)[2]
        assert first.id in supports(back)
        assert json.loads(back)['data']['traversal']['max_hops'] == 2
        assert json.loads(back)['data']['traversal']['direction'] == 'incoming'
        # P6: the branch of the neighbor in both directions holds the account and its label (the incoming page is empty).
        both = request(url, path=base + '?' + urlencode({**query, 'root': neighbor_id, 'direction': 'both'}))[2]
        assert first.id in supports(both)
        assert 'SECOND-SOURCE-LABEL' in request(url, path=base + '?' + urlencode({**unfiltered, 'root': neighbor_id, 'direction': 'both'}))[2]
        assert 'SECOND-SOURCE-LABEL' not in both
        bad_path = base + '?' + urlencode({**query, 'max_hops': '99'})
        status, _, error = request(url, path=bad_path)
        assert status == 400
        assert json.loads(error)['error']['code'] == 'invalid_request'
        assert '99' not in json.dumps(json.loads(error)['error'])
        # P6: the 400 body echoes no submitted value: the request holds the observation ID, the body does not.
        assert first.id in bad_path and first.id not in error
        assert 'SECOND-SOURCE-LABEL' not in error
        assert request(url, path=selected_path + '&actor_id=forged')[0] == 400
    with running(ReviewApp(db)) as url:
        assert first.id in supports(request(url, path=selected_path)[2])
        # P6: the labelled path holds the first label before the revocation and no label after it.
        assert 'FIRST-SOURCE-LABEL' in request(url, path=labelled_path)[2]
        # R3CHK-V1: the selected path holds the caption before the revocation (a positive control).
        assert 'visible caption' in request(url, path=selected_path)[2]
        evidence.revoke(first.id)
        status, _, hidden = request(url, path=selected_path)
        assert status == 200
        assert json.loads(hidden)['data']['status'] == 'root_unavailable'
        assert 'visible caption' not in hidden
        hidden_labelled = request(url, path=labelled_path)[2]
        assert 'FIRST-SOURCE-LABEL' not in hidden_labelled
        assert 'SECOND-SOURCE-LABEL' not in hidden_labelled
        error = request(url, path=bad_path)[2]
        assert 'FIRST-SOURCE-LABEL' not in error
        assert 'SECOND-SOURCE-LABEL' not in error
        assert json.loads(error)['error']['code'] == 'invalid_request'
    assert second.id != first.id


def test_exact_source_filter_narrows_shared_entity_details_and_policy_counts_on_every_use(stack):
    from psycopg.types.json import Jsonb

    from smi_knowledge.graph import GraphScope, GraphTraversal, KnowledgeGraph

    db, evidence, _, _ = stack
    first = publish_post(stack, native_id='one-source', handle='FIRST-OBSERVATION-HANDLE')
    second = publish_post(stack, native_id='other-source', handle='OTHER-OBSERVATION-HANDLE')
    graph = KnowledgeGraph(db)
    graph.migrate()
    saved = graph.search(GraphScope(kinds=('account',)), HUMAN, request_id='shared-node-sources')
    root = saved['entities'][0]['entity_id']
    controls = GraphTraversal(max_hops=3, observation_ids=(first.id,))
    exact = graph.read(saved['search_id'], HUMAN, entity_id=root, traversal=controls)
    assert exact['selected']['label'] == 'FIRST-OBSERVATION-HANDLE'
    assert 'OTHER-OBSERVATION-HANDLE' not in str(exact)
    assert {s['observation_id'] for s in exact['selected']['support']} == {first.id}
    assert {a['native_id'] for n in exact['neighbors'] for a in n['attributes']} == {'one-source'}
    original_policy = asdict(evidence.get(first.id).policy)
    for permission in ('can_process', 'can_display', 'can_retain'):
        with db.connect() as connection:
            connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb({**original_policy, permission: False}), first.id))
        reopened = KnowledgeGraph(db).read(saved['search_id'], HUMAN, entity_id=root, traversal=controls)
        assert reopened['selection_status'] == 'unavailable'
        assert reopened['selected'] is None
        assert reopened['entities'] == reopened['neighbors'] == reopened['relationships'] == []
        assert reopened['current_coverage']['matching_entities'] == 0
        assert reopened['current_coverage']['immediate_relationships'] == 0
        assert reopened['traversal_coverage']['inspected_relationships'] == 0
        assert 'FIRST-OBSERVATION-HANDLE' not in str(reopened)
        assert 'OTHER-OBSERVATION-HANDLE' not in str(reopened)
        unfiltered = graph.read(saved['search_id'], HUMAN, entity_id=root, traversal=GraphTraversal(max_hops=3))
        assert unfiltered['selected']['label'] == 'OTHER-OBSERVATION-HANDLE'
        assert len(unfiltered['neighbors']) == len(unfiltered['relationships']) == 1
        assert unfiltered['current_coverage']['immediate_relationships'] == 1
    with db.connect() as connection:
        connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(original_policy), first.id))
    key = ExternalKey('test', 'public', 'content', 'one-source')
    CanonicalWriter(db).apply(first.id, NormalizedBatch((key,), (
        FieldCandidate(key, 'caption', 'observed', 'NEW-SUPERSEDED-CAPTION', '$.caption'),
    ), ()), 'corrected-source:v2')
    stale = graph.read(saved['search_id'], HUMAN, entity_id=root, traversal=controls)
    assert stale['selection_status'] == 'unavailable'
    assert 'NEW-SUPERSEDED-CAPTION' not in str(stale)
    evidence.revoke(second.id)
    denied = graph.read(saved['search_id'], HUMAN, entity_id=root, traversal=GraphTraversal(max_hops=3))
    assert denied['relationships'] == []
    assert denied['current_coverage']['matching_entities'] == 0


def test_http_explicit_multi_hop_relationship_basis_and_truncation_survive_navigation(stack):
    import json
    import uuid

    from smi_knowledge.graph import KnowledgeGraph
    from smi_review import ReviewApp
    from test_client_foundation import exchange
    from test_graph_parity import catalog_texts
    from test_review import request, running

    db, evidence, _, _ = stack
    claim = publish_product_mention(stack)
    KnowledgeGraph(db).migrate()
    texts = catalog_texts()['en']
    with running(ReviewApp(db)) as url:
        csrf = json.loads(request(url, path='/api/v1/bootstrap')[2])['data']['csrf_token']
        _, _, raw = exchange(url, 'POST', '/api/v1/graph/searches', {'request_id': str(uuid.uuid4()), 'payload': {'kinds': ['brand']}},
                             headers={'X-CSRF-Token': csrf})
        base = f"/api/v1/graph/searches/{json.loads(raw)['data']['search_id']}/pages"
        root = json.loads(request(url, path=base)[2])['data']['nodes'][0]['entity_id']
        path = base + f'?root={root}&max_hops=2&relationship_limit=2&direction=incoming'
        status, _, page = request(url, path=path)
        assert status == 200
        assert json.loads(page)['data']['traversal_coverage']['depth_reached'] == 2 and '{hops}' in texts['graph.inspector.relationships']
        assert 'product_mention' in page and 'catalog_brand' in page
        assert {edge['basis'] for edge in json.loads(page)['data']['relationships']} == {'derived', 'human'}
        assert claim['id'] in page
        assert 'caption-literal-rules-v1' in page
        truncated = request(url, path=path.replace('relationship_limit=2', 'relationship_limit=1'))[2]
        assert json.loads(truncated)['data']['traversal_coverage']['truncated'] is True and texts['graph.branch.more']
        empty = request(url, path=path + '&basis=observed')[2]
        assert json.loads(empty)['data']['status'] == 'empty' and json.loads(empty)['data']['relationships'] == []
        assert 'No permitted relationships match these traversal filters' in texts['graph.branch.empty']
        evidence.revoke(claim['observation_id'])
        denied = request(url, path=path)[2]
        assert json.loads(denied)['data']['status'] == 'root_unavailable' and 'Selected entity unavailable' in texts['graph.inspector.unavailable']
        assert claim['span']['text'] not in denied
        assert claim['source_reference'] not in denied
