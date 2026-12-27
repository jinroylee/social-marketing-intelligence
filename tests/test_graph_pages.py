"""S17 governed graph pages: seed and branch continuation, policy frontiers and the page route (real PostgreSQL).

Row IDs (E01-E59) refer to `.scratch/pilot-roadmap/contracts/S17-contract.md`. Expected sets are literals of the
fixture tables F1 and F2; entity IDs come from the documented identity rule (`sha256` of the sorted identity key).
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from hypothesis import strategies as st
from psycopg import sql as psql

from edge_cases import run_property
from edge_cases.hostile import TAMPER_VALUES
from edge_cases.metamorphic import assert_never_adds
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch, ObservationDraft, RunLimits, SourcePolicy, SourceReference
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications, KnowledgeQueries, KnowledgeStore
from smi_knowledge.catalog import Catalog
from smi_knowledge.graph import GraphPageBounds, GraphScope, GraphTraversal, KnowledgeGraph
from test_publications import HUMAN, WORKER

ROOT = Path(__file__).parents[1]
BASE = datetime(2026, 10, 1, tzinfo=UTC)
SERVER = ActorContext('local', 'local-marketer', 'human')
CATALOG_ID = 'graph-pages-catalog'
BRAND = 'brand-aster'
PRODUCT = 'product-aster-cushion'
CATALOG = {'catalog_id': CATALOG_ID, 'version': 'v1', 'topics': [],
           'brands': [{'id': BRAND, 'name': 'Aster', 'aliases': ['Aster']}],
           'products': [{'id': PRODUCT, 'name': 'Aster Cushion', 'aliases': ['Aster Cushion'], 'brand_id': BRAND, 'specificity': 'family'}]}
LIMITATIONS = ['work_limit_excludes_projection_build', 'bounded_published_support', 'not_complete_market_coverage',
               'adjacency_does_not_establish_identity_equivalence', 'mentions_do_not_establish_use_or_endorsement']


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def eid(**key):
    """The installed entity identity rule: sha256 of the identity key as sorted JSON."""
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()


def source(kind, native_id):
    return eid(platform='test', namespace='public', kind=kind, native_id=native_id)


def reference(kind, reference_id):
    return eid(kind=kind, reference_id=reference_id)


def rows(db, query, params=()):
    with db.connect() as connection:
        return connection.execute(query, params).fetchall()


def execute(db, query, params=()):
    with db.connect() as connection:
        connection.execute(query, params)


class Builder:
    """Publish posts through the public owners only; SQL never fabricates facts."""

    def __init__(self, stack, *, catalog=CATALOG):
        self.db, self.evidence = stack[0], stack[1]
        self.graph = KnowledgeGraph(self.db)
        self.graph.migrate()
        self.store = KnowledgeStore(self.db)
        self.store.migrate()
        self.publications = KnowledgePublications(self.db)
        self.count = 0
        if catalog is not None:
            self.store.register_catalog(Catalog.from_document(catalog), HUMAN)
            self.catalog_id = catalog['catalog_id']

    def post(self, subjects, *, minutes=0, mentions=(), handles=None, synthetic=False, catalog_id=None, coverage=None):
        """One observation with ``subjects`` = (content, author, caption) rows; publish one claim per mentioned predicate.

        ``coverage`` is the observation coverage that the producer admits; every subject of the observation carries it.
        """
        self.count += 1
        number = self.count
        run = self.evidence.start_run(Path('graph-pages.json'), 'graph-pages-v1', 'graph-pages', RunLimits(max_records=10, max_requests=10))
        with self.db.connect() as connection:
            observation = self.evidence.save(run, 0, ObservationDraft(
                f'graph-obs-{number}', 'graph-pages', 'simulated', 'v1', SourceReference(f'https://example.test/graph/{number}'),
                b'{}', 'application/json', BASE + timedelta(minutes=minutes), None, SourcePolicy('graph-pages', True, True, True), synthetic,
                coverage or {}),
                {'index': 1}, complete=True, retain_payload=False, connection=connection)
            keys, fields = [], []
            for content, author, caption in subjects:
                content_key = ExternalKey('test', 'public', 'content', content)
                author_key = ExternalKey('test', 'public', 'account', author)
                keys += [content_key, author_key]
                fields += [FieldCandidate(content_key, 'caption', 'observed', caption, '$.caption'),
                           FieldCandidate(content_key, 'author_account', 'observed', asdict(author_key), '$.author')]
                if handles and author in handles and author_key not in keys[:-1]:
                    fields.append(FieldCandidate(author_key, 'handle', 'observed', handles[author], '$.handle'))
            CanonicalWriter(self.db).apply(observation.id, NormalizedBatch(tuple(dict.fromkeys(keys)), tuple(fields), ()),
                                           'graph-pages:v1', connection=connection)
            self.evidence.finish(run, 'completed', connection=connection)
            support = IngestedEvidence(self.db).select_run(run, HUMAN, include_synthetic=synthetic, connection=connection)
            claim_ids = ()
            if mentions:
                prepared = self.store.prepare_support(support, (catalog_id or self.catalog_id,), WORKER, request_id=f'graph-pages:{number}',
                                                      include_synthetic=synthetic, connection=connection)
                claims = self.store.read_interpretations(tuple(prepared['interpretation_ids']), HUMAN, include_synthetic=synthetic,
                                                         connection=connection)
                chosen = {}
                for claim in sorted(claims, key=lambda c: (c['span']['start'], c['id'])):
                    key = (claim['subject_id'], claim['predicate'], claim['value'].get('brand_id') if claim['predicate'] == 'brand_mention'
                           else claim['value'].get('product_id'))
                    if (claim['predicate'], key[2]) in mentions and key not in chosen:
                        chosen[key] = claim['id']
                claim_ids = tuple(chosen.values())
            self.publications.publish(support, WORKER, request_id=f'graph-pages:{number}', interpretation_ids=claim_ids,
                                      include_synthetic=synthetic, connection=connection)
        return observation.id, claim_ids


class F1:
    """Fixture F1 of the contract: A1, A2; C1, C2 by A1; C3 by A2; Brand B and Product P with P->B."""

    def __init__(self, stack, *, c1_caption='Aster and Aster Cushion', search=True):
        self.builder = Builder(stack)
        self.db, self.evidence, self.graph = self.builder.db, self.builder.evidence, self.builder.graph
        handles = {'author-1': 'alpha-handle', 'author-2': 'beta-handle'}
        self.o1, self.c1_claims = self.builder.post([('post-1', 'author-1', c1_caption)], minutes=0, handles=handles,
                                                    mentions={('brand_mention', BRAND), ('product_mention', PRODUCT)})
        self.o2, self.c2_claims = self.builder.post([('post-2', 'author-1', 'Aster Cushion')], minutes=10, handles=handles,
                                                    mentions={('product_mention', PRODUCT)})
        self.o3, self.c3_claims = self.builder.post([('post-3', 'author-2', 'Aster')], minutes=20, handles=handles,
                                                    mentions={('brand_mention', BRAND)})
        self.ids = {'A1': source('account', 'author-1'), 'A2': source('account', 'author-2'), 'C1': source('content', 'post-1'),
                    'C2': source('content', 'post-2'), 'C3': source('content', 'post-3'), 'B': reference('brand', BRAND),
                    'P': reference('product', PRODUCT)}
        self.names = {value: key for key, value in self.ids.items()}
        self.observations = {self.o1: 'O1', self.o2: 'O2', self.o3: 'O3'}
        self.search_id = self.graph.search(GraphScope(), HUMAN, request_id='f1')['search_id'] if search else None

    def edge(self, item):
        return (self.names.get(item['source'], item['source']), item['predicate'], self.names.get(item['target'], item['target']),
                self.observations.get(item['support']['observation_id'], item['support']['observation_id']))

    def page(self, **kwargs):
        return self.graph.page(self.search_id, kwargs.pop('actor', HUMAN), **kwargs)


ALL_EDGES = {('C1', 'author_account', 'A1', 'O1'), ('C2', 'author_account', 'A1', 'O2'), ('C3', 'author_account', 'A2', 'O3'),
             ('C1', 'brand_mention', 'B', 'O1'), ('C3', 'brand_mention', 'B', 'O3'), ('C1', 'product_mention', 'P', 'O1'),
             ('C2', 'product_mention', 'P', 'O2'), ('P', 'catalog_brand', 'B', 'O1'), ('P', 'catalog_brand', 'B', 'O2')}
A1_THREE_HOP_EDGES = ALL_EDGES - {('C3', 'author_account', 'A2', 'O3')}


def walk(graph, search_id, actor=HUMAN, **kwargs):
    """Follow cursors from a first page; return every page."""
    pages = [graph.page(search_id, actor, **kwargs)]
    while pages[-1]['cursor']:
        assert len(pages) < 200
        pages.append(graph.page(search_id, actor, cursor=pages[-1]['cursor'], **kwargs))
    return pages


def union(pages):
    """Entity and relationship IDs over all pages; oversize IDs count as entities (F1 edges are small)."""
    entities = [n['entity_id'] for p in pages for n in p['nodes']] + [i for p in pages for i in p['omitted_oversize']]
    relationships = [r['relationship_id'] for p in pages for r in p['relationships']]
    return entities, relationships


def page_rows(db):
    return rows(db, 'SELECT count(*) AS n FROM knowledge_graph_pages')[0]['n'], rows(db, 'SELECT count(*) AS n FROM knowledge_graph_seed_pages')[0]['n']


# AC1, AC7: structural validation and bounds (E04, E05) -------------------------------------------------------------------


def test_e05_bounds_defaults_and_partial_input(stack):
    f1 = F1(stack)
    result = f1.page(root_id=f1.ids['A1'], bounds=GraphPageBounds(byte_limit=8192))
    assert result['bounds']['scan']['limit'] == 5000
    assert result['bounds']['projection_members']['limit'] == 500
    assert result['bounds']['bytes']['limit'] == 8192
    assert asdict(GraphPageBounds()) == {'scan_bound': None, 'projection_member_limit': 500, 'byte_limit': 262144}


@pytest.mark.parametrize('kwargs', [{'byte_limit': 4095}, {'byte_limit': 786433}, {'projection_member_limit': 0},
                                    {'projection_member_limit': 1001}, {'scan_bound': 0}, {'scan_bound': 10001},
                                    {'byte_limit': True}, {'scan_bound': 5000.0}, {'projection_member_limit': '500'}])
def test_e04_out_of_range_bounds_are_refused(kwargs):
    with pytest.raises(EvidenceError) as error:
        GraphPageBounds(**kwargs)
    assert error.value.code == 'invalid_graph_page'


def test_e04_bounds_property_around_each_range():
    ranges = {'scan_bound': (1, 10000), 'projection_member_limit': (1, 1000), 'byte_limit': (4096, 786432)}

    def check(implementation, example):
        name, value = example
        low, high = ranges[name]
        if low <= value <= high:
            assert getattr(implementation(**{name: value}), name) == value
        else:
            with pytest.raises(EvidenceError):
                implementation(**{name: value})

    strategy = st.sampled_from(sorted(ranges)).flatmap(
        lambda name: st.one_of(st.integers(ranges[name][0] - 2, ranges[name][0] + 2), st.integers(ranges[name][1] - 2, ranges[name][1] + 2)).map(
            lambda value: (name, value)))
    run_property(strategy, check, GraphPageBounds)


class CountingDatabase:
    def __init__(self, db):
        self.db, self.connects = db, 0

    def connect(self):
        self.connects += 1
        return self.db.connect()


@pytest.mark.parametrize('kwargs, code', [
    ({'generation': 2147483648}, 'invalid_graph_page'), ({'generation': -1}, 'invalid_graph_page'), ({'generation': True}, 'invalid_graph_page'),
    ({'cursor': 'not-a-uuid'}, 'invalid_graph_page'), ({'cursor': str(uuid.uuid4()).upper()}, 'invalid_graph_page'),
    ({'root_id': 'A' * 64}, 'invalid_graph_entity'), ({'root_id': 'a' * 63}, 'invalid_graph_entity'),
    ({'traversal': GraphTraversal()}, 'invalid_graph_page'), ({'traversal': {'max_hops': 1}, 'root_id': 'a' * 64}, 'invalid_graph_traversal'),
    ({'branch_id': 'a' * 64}, 'invalid_graph_page'), ({'branch_id': 'z' * 64, 'root_id': 'a' * 64}, 'invalid_graph_page'),
    ({'bounds': {'byte_limit': 4096}}, 'invalid_graph_page'), ({'include_synthetic': 'yes'}, 'invalid_graph_page'),
])
def test_ac1_structural_rules_refuse_before_any_database_statement(stack, kwargs, code):
    counting = CountingDatabase(stack[0])
    graph = KnowledgeGraph(counting)
    with pytest.raises(EvidenceError) as error:
        graph.page(str(uuid.uuid4()), HUMAN, **kwargs)
    assert error.value.code == code
    assert counting.connects == 0


def test_ac1_search_id_shape_and_workspace_check_come_first(stack):
    counting = CountingDatabase(stack[0])
    graph = KnowledgeGraph(counting)
    for bad in ('x', str(uuid.uuid4()).upper(), None):
        with pytest.raises(EvidenceError) as error:
            graph.page(bad, HUMAN)
        assert error.value.code == 'invalid_graph_selection'
    with pytest.raises(EvidenceError) as error:
        graph.page('x', ActorContext('other', 'operator', 'human'), generation=-1)
    assert error.value.code == 'workspace_access_denied'
    assert counting.connects == 0


def test_e04_bounds_out_of_range_reach_no_database(stack):
    counting = CountingDatabase(stack[0])
    with pytest.raises(EvidenceError):
        KnowledgeGraph(counting).page(str(uuid.uuid4()), HUMAN, bounds=GraphPageBounds(**{'byte_limit': 4095}))
    assert counting.connects == 0


# AC2: seed pages (E03, E06, E08, E29, E32, E41, E43, E45, E46, E52) -----------------------------------------------------


def test_e03_capture_window_applies_before_member_limit(stack):
    f1 = F1(stack)
    t2, t3 = BASE + timedelta(minutes=10), BASE + timedelta(minutes=20)
    search = f1.graph.search(GraphScope(kinds=('content',), captured_from=t2.isoformat(), captured_to=(t3 + timedelta(microseconds=1)).isoformat(),
                                        member_limit=1), HUMAN, request_id='e03')['search_id']
    pages = walk(f1.graph, search)
    assert [p['bounds']['members']['actual'] for p in pages] == [1, 1]
    assert [p['seed_ordinal'] for p in pages] == [0, 1]
    assert pages[-1]['cursor'] is None
    seen = {n['entity_id'] for p in pages for n in p['nodes']}
    assert seen == {f1.ids['C2'], f1.ids['C3']}
    assert f1.ids['C1'] not in seen


def test_ac2_first_seed_page_lists_matching_entities_sorted_and_bounded(stack):
    f1 = F1(stack)
    first = f1.page()
    assert first['status'] == 'ok' and first['seed_ordinal'] == 0 and first['root_id'] is None
    assert [n['entity_id'] for n in first['nodes']] == sorted(f1.ids.values())
    assert first['cursor'] is None and first['branch_id'] is None and first['memberships'] == {}
    assert first['seed_truncation'] == {'omitted_matching_entities': 0, 'truncated': False}
    assert first['repeated_entity_ids'] == [] and first['relationships'] == []
    bounded = f1.graph.search(GraphScope(entity_limit=2), HUMAN, request_id='entity-limit')['search_id']
    page = f1.graph.page(bounded, HUMAN)
    assert [n['entity_id'] for n in page['nodes']] == sorted(f1.ids.values())[:2]
    assert page['seed_truncation'] == {'omitted_matching_entities': 5, 'truncated': True}
    assert page['bounds']['nodes'] == {'limit': 2, 'actual': 2, 'reached': True}


def test_e06_text_and_empty_seeds_keep_their_compiled_scope_across_ordinals(stack):
    f1 = F1(stack)
    empty = f1.graph.search(GraphScope(), HUMAN, request_id='e06-empty')['search_id']
    text = f1.graph.search(GraphScope(text='Aster', member_limit=1), HUMAN, request_id='e06-text')['search_id']
    queries = KnowledgeQueries(f1.db)
    empty_scope = queries.read(f1.graph.page(empty, HUMAN)['seed_query_results'][0][1], HUMAN)['scope']
    assert 'matching_profile' not in empty_scope
    pages = walk(f1.graph, text)
    assert len(pages) >= 2
    scopes = [queries.read(p['seed_query_results'][0][1], HUMAN)['scope'] for p in pages]
    assert all(s['matching_profile'] == 'observed-human-fields-native-id-v1' for s in scopes)
    first_coverage = queries.read(pages[0]['seed_query_results'][0][1], HUMAN)['coverage']
    assert all(queries.read(p['seed_query_results'][0][1], HUMAN)['coverage']['scope_digest'] == first_coverage['scope_digest'] for p in pages)
    assert len({p['selection_digest'] for p in pages}) == 1


class F2:
    """Fixture F2: 230 posts by distinct accounts; target-account has the oldest capture."""

    def __init__(self, stack, *, member_limit=100):
        self.builder = Builder(stack, catalog=None)
        self.db, self.graph = self.builder.db, self.builder.graph
        self.builder.post([('target-post', 'target-account', 'target caption')], minutes=-1000)
        for index in range(229):
            self.builder.post([(f'bulk-post-{index:03d}', f'bulk-{index:03d}', f'bulk caption {index}')], minutes=index)
        self.target = source('account', 'target-account')
        self.search_id = self.graph.search(GraphScope(kinds=('account',), member_limit=member_limit), HUMAN, request_id='f2')['search_id']


def test_e08_e09_e41_seed_chain_reaches_members_behind_the_first_hundred(stack):
    f2 = F2(stack)
    before = f2.graph.read(f2.search_id, HUMAN)
    pages = walk(f2.graph, f2.search_id)
    assert [p['bounds']['members']['actual'] for p in pages] == [100, 100, 30]
    assert [p['seed_ordinal'] for p in pages] == [0, 1, 2]
    assert [f2.target in {n['entity_id'] for n in p['nodes']} for p in pages] == [False, False, True]
    assert pages[2]['cursor'] is None
    assert pages[0]['bounds']['members']['reached'] is True and pages[2]['bounds']['members']['reached'] is False
    assert pages[1]['bounds']['scan']['limit'] == 5000 and pages[1]['bounds']['scan']['actual'] >= 1
    # E09: a branch binds all three ordinals and projects the first 150 usable members.
    root = pages[0]['nodes'][0]['entity_id']
    branch = f2.graph.page(f2.search_id, HUMAN, root_id=root, bounds=GraphPageBounds(projection_member_limit=150))
    assert branch['seed_pages'] == 3
    assert branch['bounds']['members'] == {'limit': 300, 'actual': 230, 'reached': False}
    assert branch['bounds']['projection_members'] == {'limit': 150, 'actual': 150, 'reached': True}
    # E41: the installed read stays on seed ordinal 0.
    after = f2.graph.read(f2.search_id, HUMAN)
    assert after['current_coverage']['permitted_members'] == 100
    assert f2.target not in {e['entity_id'] for e in after['entities']}
    assert after['query_result_id'] == before['query_result_id'] == pages[0]['seed_query_results'][0][1]
    assert after['entities'] == before['entities'] and after['current_coverage'] == before['current_coverage']


def test_ac2_repeated_seed_cursor_pins_one_ordinal_once(stack):
    f2 = F2(stack)
    first = f2.graph.page(f2.search_id, HUMAN)
    again = f2.graph.page(f2.search_id, HUMAN)
    one = f2.graph.page(f2.search_id, HUMAN, cursor=first['cursor'])
    two = f2.graph.page(f2.search_id, HUMAN, cursor=first['cursor'])
    other = f2.graph.page(f2.search_id, HUMAN, cursor=again['cursor'])
    assert one['seed_query_results'] == two['seed_query_results'] == other['seed_query_results']
    assert rows(f2.db, 'SELECT ordinal FROM knowledge_graph_seed_pages ORDER BY ordinal') == [{'ordinal': 1}]
    assert [n['entity_id'] for n in one['nodes']] == [n['entity_id'] for n in two['nodes']]
    results = rows(f2.db, "SELECT count(*) AS n FROM knowledge_query_results WHERE request_id LIKE 'graph:%%'")[0]['n']
    assert results == 2


def test_e29_search_without_seed_rows_pages_from_its_saved_query(stack):
    f1 = F1(stack)
    assert page_rows(f1.db) == (0, 0)
    first = f1.page()
    assert first['seed_query_results'] == [[0, rows(f1.db, 'SELECT query_result_id FROM knowledge_graph_searches WHERE id=%s',
                                                     (f1.search_id,))[0]['query_result_id'].__str__()]]
    assert first['status'] == 'ok'


def test_e32_later_publication_never_enters_the_saved_selection(stack):
    f1 = F1(stack)
    seed = walk(f1.graph, f1.search_id)
    branch = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3))
    f1.builder.post([('post-4', 'author-1', 'Aster')], minutes=30, mentions={('brand_mention', BRAND)})
    post4 = source('content', 'post-4')
    seed_after = walk(f1.graph, f1.search_id)
    branch_after = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3))
    every = seed + branch + seed_after + branch_after
    assert post4 not in str([p['nodes'] for p in every] + [p['relationships'] for p in every])
    assert len({p['selection_digest'] for p in every}) == 1
    assert seed[0]['support_digest'] == seed_after[0]['support_digest']
    queries = KnowledgeQueries(f1.db)
    frontier = queries.read(seed[0]['seed_query_results'][0][1], HUMAN)['coverage']['publication_frontier']
    assert all(queries.read(qid, HUMAN)['coverage']['publication_frontier'] == frontier for p in every for _, qid in p['seed_query_results'])


def test_e43_scan_bound_is_the_saved_value(stack):
    f2 = F2(stack)
    before = page_rows(f2.db)
    with pytest.raises(EvidenceError) as error:
        f2.graph.page(f2.search_id, HUMAN, bounds=GraphPageBounds(scan_bound=1))
    assert error.value.code == 'invalid_graph_page' and page_rows(f2.db) == before
    same = f2.graph.page(f2.search_id, HUMAN, bounds=GraphPageBounds(scan_bound=5000))
    default = f2.graph.page(f2.search_id, HUMAN)
    assert same['bounds']['scan']['limit'] == default['bounds']['scan']['limit'] == 5000
    following = f2.graph.page(f2.search_id, HUMAN, cursor=default['cursor'])
    assert following['seed_ordinal'] == 1 and following['bounds']['members']['actual'] == 100
    with pytest.raises(EvidenceError) as error:
        f2.graph.page(f2.search_id, HUMAN, cursor=default['cursor'], bounds=GraphPageBounds(scan_bound=4999))
    assert error.value.code == 'invalid_graph_page'


def test_e45_entity_cap_cuts_a_multi_subject_member_and_later_pages_never_return_the_cut_entity(stack):
    builder = Builder(stack, catalog=None)
    builder.post([('cut-x', 'cut-author', 'first subject'), ('cut-y', 'cut-author', 'second subject')], minutes=100)
    builder.post([('cut-y', 'cut-author', 'second subject again')], minutes=50)
    x, y = sorted([source('content', 'cut-x'), source('content', 'cut-y')])
    search = builder.graph.search(GraphScope(kinds=('content',), member_limit=1, entity_limit=1), HUMAN, request_id='e45')['search_id']
    first = builder.graph.page(search, HUMAN)
    assert [n['entity_id'] for n in first['nodes']] == [x]
    assert first['seed_truncation'] == {'omitted_matching_entities': 1, 'truncated': True}
    assert first['bounds']['nodes']['reached'] is True and first['cursor']
    second = builder.graph.page(search, HUMAN, cursor=first['cursor'])
    assert second['seed_ordinal'] == 1 and y not in [n['entity_id'] for n in second['nodes']]
    assert second['repeated_entity_ids'] == [y]
    assert second['cursor'] is None


def test_e46_byte_cap_cuts_a_seed_entity_permanently(stack):
    builder = Builder(stack, catalog=None)
    builder.post([('bytes-a', 'bytes-author-a', 'a' * 2300)], minutes=1)
    builder.post([('bytes-b', 'bytes-author-b', 'b' * 2300)], minutes=2)
    search = builder.graph.search(GraphScope(kinds=('content',), entity_limit=50), HUMAN, request_id='e46')['search_id']
    page = builder.graph.page(search, HUMAN, bounds=GraphPageBounds(byte_limit=4096))
    sizes = [len(canonical(n).encode()) for n in page['nodes']]
    # The row estimates 2,500-4,000 bytes; the exact size depends on fixture metadata. Two items exceed 4,096 bytes.
    assert len(page['nodes']) == 1 and 2500 <= sizes[0] <= 4096 and sizes[0] * 2 > 4096
    assert page['nodes'][0]['entity_id'] == min(source('content', 'bytes-a'), source('content', 'bytes-b'))
    assert page['seed_truncation'] == {'omitted_matching_entities': 1, 'truncated': True}
    assert page['bounds']['bytes']['reached'] is True and page['bounds']['bytes']['actual'] == sizes[0]
    assert page['cursor'] is None


def test_e52_oversize_seed_entity_is_listed_and_not_counted_as_cut(stack):
    builder = Builder(stack, catalog=None)
    builder.post([('over-z', 'over-author-z', 'z' * 800_000)], minutes=1)
    builder.post([('over-x', 'over-author-x', 'small x')], minutes=2)
    builder.post([('over-y', 'over-author-y', 'small y')], minutes=3)
    z = source('content', 'over-z')
    x, y = sorted([source('content', 'over-x'), source('content', 'over-y')])
    search = builder.graph.search(GraphScope(kinds=('content',), entity_limit=1), HUMAN, request_id='e52')['search_id']
    page = builder.graph.page(search, HUMAN)
    assert page['omitted_oversize'] == [z]
    assert [n['entity_id'] for n in page['nodes']] == [x]
    assert page['seed_truncation'] == {'omitted_matching_entities': 1, 'truncated': True}
    assert 'zzzz' not in canonical(page)


# AC3: branch pages (E01, E02, E07, E11, E12, E58, E59) ----------------------------------------------------------------


def test_e01_exact_source_filter_narrows_every_branch_page(stack):
    f1 = F1(stack)
    pages = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, observation_ids=(f1.o1,)))
    entities, relationships = union(pages)
    assert {f1.names[e] for e in entities} == {'C1', 'B', 'P'}
    assert {f1.edge(r) for p in pages for r in p['relationships']} == {
        ('C1', 'author_account', 'A1', 'O1'), ('C1', 'brand_mention', 'B', 'O1'), ('C1', 'product_mention', 'P', 'O1'), ('P', 'catalog_brand', 'B', 'O1')}
    text = canonical(pages)
    assert all(f1.ids[name] not in text for name in ('C2', 'C3', 'A2'))
    assert all(s['observation_id'] == f1.o1 for p in pages for n in p['nodes'] for s in n['support'])


def test_e02_e11_three_hop_union_and_predicate_filter_never_adds(stack):
    f1 = F1(stack)
    full = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, node_limit=100, relationship_limit=50))
    entities, relationships = union(full)
    assert sorted(f1.names[e] for e in entities) == ['B', 'C1', 'C2', 'C3', 'P']
    assert {f1.edge(r) for p in full for r in p['relationships']} == A1_THREE_HOP_EDGES
    assert len(relationships) == len(set(relationships)) == 8 and len(entities) == len(set(entities))
    narrow = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, node_limit=100, relationship_limit=50,
                                                                                            predicates=('author_account',)))
    narrow_entities, narrow_relationships = union(narrow)
    assert {f1.names[e] for e in assert_never_adds(entities, narrow_entities)} == {'C1', 'C2'}
    assert {f1.edge(r) for p in narrow for r in p['relationships']} == {('C1', 'author_account', 'A1', 'O1'), ('C2', 'author_account', 'A1', 'O2')}
    assert_never_adds(relationships, narrow_relationships)
    # E11: with one bound seed ordinal and an untruncated read the union equals the installed read.
    read = f1.graph.read(f1.search_id, HUMAN, entity_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, node_limit=100, relationship_limit=50))
    assert full[0]['seed_pages'] == 1
    assert sorted(entities) == sorted(n['entity_id'] for n in read['neighbors'])
    assert sorted(relationships) == sorted(r['relationship_id'] for r in read['relationships'])


def test_e07_relationship_limit_below_at_and_above_range(stack):
    f1 = F1(stack)
    one = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, relationship_limit=1))
    assert len(one['relationships']) == 1 and one['bounds']['relationships'] == {'limit': 1, 'actual': 1, 'reached': True} and one['cursor']
    fifty = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, relationship_limit=50))
    assert len(fifty['relationships']) == 8 and fifty['bounds']['relationships'] == {'limit': 50, 'actual': 8, 'reached': False}
    assert fifty['cursor'] is None and fifty['traversal_coverage']['hop_limit_reached'] is True
    counting = CountingDatabase(f1.db)
    with pytest.raises(EvidenceError) as error:
        KnowledgeGraph(counting).page(f1.search_id, HUMAN, root_id=f1.ids['A1'], traversal=GraphTraversal(relationship_limit=51))
    assert error.value.code == 'invalid_graph_traversal' and counting.connects == 0


@pytest.mark.parametrize('limit', [1, 2, 3, 5, 7])
def test_ac3_paged_branch_never_duplicates_and_reaches_the_same_union(stack, limit):
    f1 = F1(stack)
    pages = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, relationship_limit=limit))
    entities, relationships = union(pages)
    assert len(entities) == len(set(entities)) and len(relationships) == len(set(relationships))
    assert {f1.edge(r) for p in pages for r in p['relationships']} == A1_THREE_HOP_EDGES
    known = {f1.ids['A1']}
    for p in pages:
        known |= {n['entity_id'] for n in p['nodes']} | set(p['omitted_oversize'])
        assert all(r['source'] in known and r['target'] in known for r in p['relationships'])
        assert p['bounds']['relationships']['actual'] <= limit


def test_ac3_work_and_node_limits_page_without_losing_edges(stack):
    f1 = F1(stack)
    for traversal in (GraphTraversal(max_hops=3, work_limit=1), GraphTraversal(max_hops=3, node_limit=2), GraphTraversal(max_hops=3, work_limit=2, node_limit=3)):
        pages = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=traversal)
        assert {f1.edge(r) for p in pages for r in p['relationships']} == A1_THREE_HOP_EDGES
        assert all(p['bounds']['work']['actual'] <= traversal.work_limit for p in pages)
        assert all(len(p['nodes']) + 1 <= traversal.node_limit for p in pages)


def test_e12_byte_limit_pages_and_one_large_item_stands_alone(stack):
    f1 = F1(stack)
    pages = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3), bounds=GraphPageBounds(byte_limit=4096))
    assert all(p['bounds']['bytes']['actual'] <= 4096 for p in pages)
    assert all(p['bounds']['bytes']['actual'] == sum(len(canonical(i).encode()) for i in p['nodes'] + p['relationships']) for p in pages)
    assert {f1.edge(r) for p in pages for r in p['relationships']} == A1_THREE_HOP_EDGES


def test_e12_large_caption_node_is_held_alone_over_the_limit(stack):
    f1 = F1(stack, c1_caption='Aster and Aster Cushion ' + 'x' * 4976)
    pages = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3), bounds=GraphPageBounds(byte_limit=4096))
    holding = [p for p in pages if f1.ids['C1'] in {n['entity_id'] for n in p['nodes']}]
    assert len(holding) == 1
    alone = holding[0]
    assert alone['bounds']['bytes']['reached'] is True and alone['bounds']['bytes']['actual'] > 4096
    assert [f1.names[n['entity_id']] for n in alone['nodes']] == ['C1'] and alone['relationships'] == []
    assert {f1.edge(r) for p in pages for r in p['relationships']} == A1_THREE_HOP_EDGES


def test_e58_branch_uses_every_bound_seed_ordinal_while_read_stays_on_ordinal_zero(stack):
    builder = Builder(stack, catalog=None)
    builder.post([('p1', 'author-9', 'later post')], minutes=20)
    builder.post([('p2', 'author-9', 'earlier post')], minutes=10)
    search = builder.graph.search(GraphScope(member_limit=1), HUMAN, request_id='e58')['search_id']
    seeds = walk(builder.graph, search)
    assert len(seeds) == 2
    a9 = source('account', 'author-9')
    pages = walk(builder.graph, search, root_id=a9, traversal=GraphTraversal(max_hops=1))
    assert pages[0]['seed_pages'] == 2 and pages[-1]['cursor'] is None
    assert {(r['source'], r['predicate'], r['target']) for p in pages for r in p['relationships']} == {
        (source('content', 'p1'), 'author_account', a9), (source('content', 'p2'), 'author_account', a9)}
    read = builder.graph.read(search, HUMAN, entity_id=a9, traversal=GraphTraversal(max_hops=1))
    assert {(r['source'], r['target']) for r in read['relationships']} == {(source('content', 'p1'), a9)}
    assert read['traversal_coverage']['truncated'] is False


def test_e59_each_product_claim_has_its_own_catalog_relationship(stack):
    f1 = F1(stack)
    page = f1.page(root_id=f1.ids['P'], traversal=GraphTraversal(max_hops=1, predicates=('catalog_brand',)))
    products = [claim for claim in f1.c1_claims + f1.c2_claims if is_product(f1, claim)]
    assert len(products) == 2
    expected = {hashlib.sha256(json.dumps([claim, 'catalog_brand'], sort_keys=True).encode()).hexdigest() for claim in products}
    assert len(page['relationships']) == 2
    assert {r['relationship_id'] for r in page['relationships']} == expected
    assert {f1.observations[r['support']['observation_id']] for r in page['relationships']} == {'O1', 'O2'}


def is_product(f1, claim_id):
    return KnowledgeStore(f1.db).read_interpretations((claim_id,), HUMAN)[0]['predicate'] == 'product_mention'


# AC4: membership and generation ---------------------------------------------------------------------------------------


def test_ac4_memberships_generation_and_shared_entities(stack):
    f1 = F1(stack)
    a1 = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=1), generation=7)
    a2 = f1.page(root_id=f1.ids['A2'], traversal=GraphTraversal(max_hops=3), generation=7)
    assert a1['generation'] == 7 and a1['branch_id'] != a2['branch_id']
    membership = a1['memberships'][a1['branch_id']]
    assert membership == {'entity_ids': sorted(n['entity_id'] for n in a1['nodes']), 'relationship_ids': sorted(r['relationship_id'] for r in a1['relationships'])}
    shared = set(membership['entity_ids']) & set(a2['memberships'][a2['branch_id']]['entity_ids'])
    assert f1.ids['C1'] in shared or f1.ids['C2'] in shared or shared == set()
    via_c1 = f1.page(root_id=f1.ids['C1'], traversal=GraphTraversal(max_hops=1))
    via_c2 = f1.page(root_id=f1.ids['C2'], traversal=GraphTraversal(max_hops=1))
    assert f1.ids['A1'] in via_c1['memberships'][via_c1['branch_id']]['entity_ids']
    assert f1.ids['A1'] in via_c2['memberships'][via_c2['branch_id']]['entity_ids']
    assert f1.page()['memberships'] == {} and f1.page()['branch_id'] is None


def test_e40_branch_id_is_derived_and_only_checked(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    expected = digest({'search_id': f1.search_id, 'root_id': f1.ids['A1'], 'traversal_digest': first['traversal_digest'], 'seed_pages': 1})
    assert first['branch_id'] == expected
    assert first['traversal_digest'] == digest({'traversal': asdict(traversal), 'bounds': {'scan_bound': 5000, 'projection_member_limit': 500,
                                                                                            'byte_limit': 262144}})
    given = f1.page(root_id=f1.ids['A1'], traversal=traversal, branch_id=expected)
    assert given['status'] == 'ok' and given['branch_id'] == expected
    before = page_rows(f1.db)
    with pytest.raises(EvidenceError) as error:
        f1.page(root_id=f1.ids['A1'], traversal=traversal, branch_id='f' * 64)
    assert error.value.code == 'invalid_graph_branch' and page_rows(f1.db) == before
    with pytest.raises(EvidenceError) as error:
        f1.page(root_id=f1.ids['A1'], traversal=traversal, branch_id='f' * 64, cursor=first['cursor'])
    assert error.value.code == 'invalid_graph_branch'
    follow = f1.page(root_id=f1.ids['A1'], traversal=traversal, branch_id=expected, cursor=first['cursor'])
    assert follow['branch_id'] == expected


# AC5: cursor binding (E16, E17, E30, E31) -----------------------------------------------------------------------------


def test_e30_cursor_reuse_under_another_binding_is_rejected(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    cursor = first['cursor']
    before = page_rows(f1.db)
    cases = [
        dict(actor=ActorContext('local', 'operator2', 'human'), root_id=f1.ids['A1'], traversal=traversal),
        dict(actor=ActorContext('local', 'operator', 'automation'), root_id=f1.ids['A1'], traversal=traversal),
        dict(root_id=f1.ids['A2'], traversal=traversal),
        dict(root_id=f1.ids['A1'], traversal=replace(traversal, predicates=('author_account',))),
        dict(root_id=f1.ids['A1'], traversal=traversal, generation=1),
        dict(root_id=f1.ids['A1'], traversal=traversal, include_synthetic=True),
        dict(root_id=f1.ids['A1'], traversal=traversal, bounds=GraphPageBounds(byte_limit=5000)),
    ]
    for case in cases:
        actor = case.pop('actor', HUMAN)
        with pytest.raises(EvidenceError) as error:
            f1.graph.page(f1.search_id, actor, cursor=cursor, **case)
        assert error.value.code == 'invalid_graph_cursor', case
    with pytest.raises(EvidenceError) as error:
        f1.graph.page(f1.search_id, HUMAN, cursor=str(uuid.uuid4()), root_id=f1.ids['A1'], traversal=traversal)
    assert error.value.code == 'invalid_graph_cursor'
    with pytest.raises(EvidenceError) as error:
        f1.graph.page(f1.search_id, HUMAN, cursor=cursor)
    assert error.value.code == 'invalid_graph_cursor'
    other = f1.graph.search(GraphScope(kinds=('account',)), HUMAN, request_id='other-search')['search_id']
    with pytest.raises(EvidenceError) as error:
        f1.graph.page(other, HUMAN, cursor=cursor, root_id=f1.ids['A1'], traversal=traversal)
    assert error.value.code == 'invalid_graph_cursor'
    assert page_rows(f1.db) == before


class F2Lite:
    """A seed cursor for E30(g): a second search of F1 with member_limit 1."""

    def __init__(self, f1):
        self.graph = f1.graph
        self.search_id = f1.graph.search(GraphScope(member_limit=1), HUMAN, request_id='seed-cursor')['search_id']


def test_e30_seed_cursor_used_as_branch_cursor_is_rejected(stack):
    f1 = F1(stack)
    lite = F2Lite(f1)
    seed = f1.graph.page(lite.search_id, HUMAN)
    assert seed['cursor']
    with pytest.raises(EvidenceError) as error:
        f1.graph.page(lite.search_id, HUMAN, cursor=seed['cursor'], root_id=f1.ids['A1'])
    assert error.value.code == 'invalid_graph_cursor'


def test_e31_foreign_workspace_and_foreign_search(stack):
    f1 = F1(stack)
    first = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(relationship_limit=1))
    other = ActorContext('w2', 'operator', 'human')
    with pytest.raises(EvidenceError) as error:
        f1.graph.page(f1.search_id, other, cursor=first['cursor'], root_id=f1.ids['A1'])
    assert error.value.code == 'workspace_access_denied'
    with pytest.raises(EvidenceError) as error:
        KnowledgeGraph(f1.db, 'w2').page(f1.search_id, other, cursor=first['cursor'], root_id=f1.ids['A1'])
    assert error.value.code == 'graph_search_not_found'


def test_ac5_manifest_holds_no_source_value(stack):
    f1 = F1(stack)
    walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, relationship_limit=1))
    walk(f1.graph, F2Lite(f1).search_id)
    stored = canonical([dict(r) for r in rows(f1.db, 'SELECT state FROM knowledge_graph_pages')])
    assert stored != '[]'
    for value in ('alpha-handle', 'beta-handle', 'Aster', 'example.test', '2026-10-01', 'post-1', 'author-1', 'caption'):
        assert value not in stored


def tamper(db, table, column, row_id, text):
    execute(db, psql.SQL('UPDATE {} SET {}=%s::jsonb WHERE id=%s').format(psql.Identifier(table), psql.Identifier(column)), (text, row_id))


@pytest.mark.parametrize('name', ['digits_5000', 'digits_5000_negative', 'depth_10000'])
def test_e16_undecodable_manifest_state_fails_closed(stack, name):
    f1 = F1(stack)
    first = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, relationship_limit=1))
    value = TAMPER_VALUES[name]
    tamper(f1.db, 'knowledge_graph_pages', 'state', first['cursor'], '{"issued": ' + value + ', "sentinel": "TAMPER-SENTINEL"}')
    before = page_rows(f1.db)
    result = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, relationship_limit=1), cursor=first['cursor'])
    assert set(result) == {'search_id', 'workspace_id', 'status', 'checked_at'}
    assert result['status'] == 'stored_state_unreadable' and result['search_id'] == f1.search_id and result['workspace_id'] == 'local'
    assert page_rows(f1.db) == before and 'TAMPER-SENTINEL' not in canonical(result)


@pytest.mark.parametrize('name, text', [
    ('digits_4300', '{"issued": ' + TAMPER_VALUES['digits_4300'] + '}'),
    ('depth_5000', '{"queue": ' + TAMPER_VALUES['depth_5000'] + '}'),
    ('string_depth', '{"depth": "1"}'),
    ('float_1e400', '{"queue": [[' + TAMPER_VALUES['float_1e400'] + ', 1]]}'),
])
def test_e17_decodable_but_wrong_state_is_an_invalid_cursor(stack, name, text):
    f1 = F1(stack)
    first = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, relationship_limit=1))
    tamper(f1.db, 'knowledge_graph_pages', 'state', first['cursor'], text)
    before = page_rows(f1.db)
    with pytest.raises(EvidenceError) as error:
        f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, relationship_limit=1), cursor=first['cursor'])
    assert error.value.code == 'invalid_graph_cursor' and page_rows(f1.db) == before


# AC6: frontier, expiry, restart, empty and unreadable (E18, E25, E33-E35, E42, E44, E47-E50, E53-E57) -----------------


def test_e18_far_expiry_instants_are_compared_in_the_database(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    execute(f1.db, "UPDATE knowledge_graph_pages SET expires_at='9999-12-31T23:59:59-05:00' WHERE id=%s", (first['cursor'],))
    assert f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'])['status'] == 'ok'
    execute(f1.db, "UPDATE knowledge_graph_pages SET expires_at='0001-01-01T00:00:00+05:00' WHERE id=%s", (first['cursor'],))
    assert f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'])['status'] == 'restart_required'


def test_e35_cursor_lives_exactly_900_seconds(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    life = rows(f1.db, 'SELECT expires_at - created_at AS life FROM knowledge_graph_pages WHERE id=%s', (first['cursor'],))[0]['life']
    assert life == timedelta(seconds=900)
    assert first['result_statement']['freshness']['cursor_expires_at'] == (
        datetime.fromisoformat(first['checked_at']) + timedelta(seconds=900)).isoformat()
    execute(f1.db, "UPDATE knowledge_graph_pages SET expires_at=now() + interval '1 second' WHERE id=%s", (first['cursor'],))
    assert f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'])['status'] == 'ok'
    execute(f1.db, 'UPDATE knowledge_graph_pages SET expires_at=now() WHERE id=%s', (first['cursor'],))
    before = page_rows(f1.db)
    expired = f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'])
    assert expired['status'] == 'restart_required' and expired['cursor'] is None and page_rows(f1.db) == before
    assert expired['nodes'] == [] and expired['relationships'] == [] and expired['memberships'] == {}


def test_e44_scan_bound_refusal_precedes_expiry(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    execute(f1.db, 'UPDATE knowledge_graph_pages SET expires_at=now() WHERE id=%s', (first['cursor'],))
    with pytest.raises(EvidenceError) as error:
        f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'], bounds=GraphPageBounds(scan_bound=1))
    assert error.value.code == 'invalid_graph_page'
    assert f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'], bounds=GraphPageBounds(scan_bound=5000))['status'] == 'restart_required'


def issued_observation(f1, page):
    relationship = page['relationships'][0]
    return relationship['support']['observation_id'], relationship['relationship_id'], relationship['source']


def test_e33_withdrawal_between_pages_requests_restart_and_restart_has_no_stale_values(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    observation, relationship, content = issued_observation(f1, first)
    f1.evidence.revoke(observation)
    second = f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'])
    assert second['status'] == 'restart_required' and second['cursor'] is None
    assert relationship in second['unavailable_ids']['relationship_ids']
    assert content in second['unavailable_ids']['entity_ids']
    restarted = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3))
    text = canonical(restarted)
    assert content not in text and relationship not in text
    assert all(observation != r['support']['observation_id'] for p in restarted for r in p['relationships'])
    assert restarted[0]['current_coverage']['unavailable_or_superseded_members'] == 1
    other = f1.ids['C2'] if content == f1.ids['C1'] else f1.ids['C1']
    assert other in text
    seed = f1.page()
    assert 'alpha-handle' in canonical(seed) and content not in canonical(seed)


def test_e34_unrelated_member_policy_change_restarts_the_branch(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=1, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    policy = SourcePolicy('graph-pages', True, True, False)
    from smi_ingestion.evidence import _policy_json
    execute(f1.db, 'UPDATE source_observations SET policy=%s::jsonb WHERE id=%s', (json.dumps(_policy_json(policy)), f1.o3))
    second = f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'])
    assert second['status'] == 'restart_required'
    assert second['unavailable_ids'] == {'entity_ids': [], 'relationship_ids': []}


def test_e25_frontier_comes_from_both_owner_validity_reads(stack, monkeypatch):
    f1 = F1(stack)
    calls = {'ingestion': [], 'knowledge': []}
    ingestion_validity, knowledge_validity = IngestedEvidence.validity, KnowledgeQueries.validity

    def spy_ingestion(self, references, actor, **kwargs):
        result = ingestion_validity(self, references, actor, **kwargs)
        calls['ingestion'].append((tuple(references), result['frontier']))
        return result

    def spy_knowledge(self, ids, actor, **kwargs):
        result = knowledge_validity(self, ids, actor, **kwargs)
        calls['knowledge'].append((tuple(ids), result['frontier']))
        return result

    monkeypatch.setattr(IngestedEvidence, 'validity', spy_ingestion)
    monkeypatch.setattr(KnowledgeQueries, 'validity', spy_knowledge)
    page = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3))
    assert len(calls['ingestion']) == 1 and len(calls['knowledge']) == 1
    pairs, f_one = calls['ingestion'][0]
    assert {o for o, _ in pairs} == {f1.o1, f1.o2, f1.o3}
    claim_ids, f_batch = calls['knowledge'][0]
    assert list(claim_ids) == sorted(set(f1.c1_claims + f1.c2_claims + f1.c3_claims))
    assert page['policy_frontier'] == digest({'ingestion': f_one, 'knowledge': digest([f_batch])})
    seed_calls = len(calls['ingestion'])
    seed = f1.page()
    assert len(calls['ingestion']) == seed_calls + 1 and seed['policy_frontier'] == digest({'ingestion': calls['ingestion'][-1][1],
                                                                                            'knowledge': digest([calls['knowledge'][-1][1]])})


def test_e42_expired_manifests_are_kept(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    a = f1.page(root_id=f1.ids['A1'], traversal=traversal)['cursor']
    b = f1.page(root_id=f1.ids['A2'], traversal=traversal)['cursor']
    execute(f1.db, "UPDATE knowledge_graph_pages SET expires_at=now() - interval '1 hour' WHERE id=ANY(%s::uuid[])", ([a, b],))
    expired = rows(f1.db, "SELECT * FROM knowledge_graph_pages WHERE id=ANY(%s::uuid[]) ORDER BY id", ([a, b],))
    count = page_rows(f1.db)[0]
    for root in ('A1', 'A2', 'C1'):
        f1.page(root_id=f1.ids[root], traversal=traversal)
    assert rows(f1.db, "SELECT * FROM knowledge_graph_pages WHERE id=ANY(%s::uuid[]) ORDER BY id", ([a, b],)) == expired
    assert page_rows(f1.db)[0] == count + 3


def test_e47_empty_search_has_the_fixed_frontier_and_no_validity_read(stack, monkeypatch):
    builder = Builder(stack, catalog=None)
    calls = []
    monkeypatch.setattr(IngestedEvidence, 'validity', lambda *a, **k: calls.append('i'))
    monkeypatch.setattr(KnowledgeQueries, 'validity', lambda *a, **k: calls.append('k'))
    search = builder.graph.search(GraphScope(), HUMAN, request_id='empty')['search_id']
    seed = builder.graph.page(search, HUMAN)
    assert seed['status'] == 'empty' and seed['policy_frontier'] == 'none' and seed['expiries'] == [] and seed['nodes'] == []
    root = source('account', 'author-1')
    branch = builder.graph.page(search, HUMAN, root_id=root)
    assert branch['status'] == 'root_unavailable' and branch['policy_frontier'] == 'none'
    assert branch['unavailable_ids']['entity_ids'] == [root] and branch['cursor'] is None
    assert calls == []


def test_e48_fully_withdrawn_search_is_empty_not_an_error(stack):
    f1 = F1(stack)
    seed_before = f1.page()
    for observation in (f1.o1, f1.o2, f1.o3):
        f1.evidence.revoke(observation)
    seed = f1.page()
    assert seed['status'] == 'empty' and seed['policy_frontier'] == 'none' and seed['nodes'] == []
    branch = f1.page(root_id=f1.ids['A1'])
    assert branch['status'] == 'root_unavailable' and branch['policy_frontier'] == 'none'
    for text in ('alpha-handle', 'beta-handle', 'Aster'):
        assert text not in canonical([seed, branch])
    assert seed_before['policy_frontier'] != 'none'


def test_ac6_seed_cursor_restarts_when_its_ordinal_changes(stack):
    f1 = F1(stack)
    lite = F2Lite(f1)
    first = f1.graph.page(lite.search_id, HUMAN)
    shown = [n['entity_id'] for n in first['nodes']]
    newest = f1.o3
    f1.evidence.revoke(newest)
    second = f1.graph.page(lite.search_id, HUMAN, cursor=first['cursor'])
    assert second['status'] == 'restart_required' and second['cursor'] is None
    assert set(second['unavailable_ids']['entity_ids']) <= set(shown) and second['unavailable_ids']['entity_ids']
    assert second['unavailable_ids']['relationship_ids'] == []


QUERY_FIELDS = [('knowledge_graph_searches', 'scope'), ('knowledge_query_results', 'query_scope'), ('knowledge_query_results', 'coverage'),
                ('knowledge_query_results', 'unknowns'), ('knowledge_query_members', 'versions')]


def tamper_field(f1, table, column, value):
    search = rows(f1.db, 'SELECT query_result_id FROM knowledge_graph_searches WHERE id=%s', (f1.search_id,))[0]['query_result_id']
    if table == 'knowledge_graph_searches':
        document = '{"member_limit": ' + value + ', "sentinel": "TAMPER-SENTINEL"}'
        execute(f1.db, 'UPDATE knowledge_graph_searches SET scope=%s::jsonb WHERE id=%s', (document, f1.search_id))
    elif table == 'knowledge_query_members':
        execute(f1.db, 'UPDATE knowledge_query_members SET versions=%s::jsonb WHERE result_id=%s AND observation_id=%s',
                ('{"method": ' + value + ', "sentinel": "TAMPER-SENTINEL"}', search, f1.o1))
    else:
        document = ('[' + value + ', "TAMPER-SENTINEL"]' if column == 'unknowns' else
                    '{"' + ('scan_bound' if column == 'coverage' else 'limit') + '": ' + value + ', "sentinel": "TAMPER-SENTINEL"}')
        execute(f1.db, psql.SQL('UPDATE knowledge_query_results SET {}=%s::jsonb WHERE id=%s').format(psql.Identifier(column)), (document, search))


@pytest.mark.parametrize('table, column', QUERY_FIELDS)
@pytest.mark.parametrize('name', ['digits_5000', 'digits_5000_negative', 'depth_10000'])
def test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed(stack, table, column, name):
    f1 = F1(stack)
    tamper_field(f1, table, column, TAMPER_VALUES[name])
    before = page_rows(f1.db)
    for kwargs in ({}, {'root_id': f1.ids['A1']}):
        result = f1.page(**kwargs)
        assert set(result) == {'search_id', 'workspace_id', 'status', 'checked_at'}
        assert result['status'] == 'stored_state_unreadable'
        assert 'TAMPER-SENTINEL' not in canonical(result) and 'alpha-handle' not in canonical(result)
        datetime.fromisoformat(result['checked_at'])
    assert page_rows(f1.db) == before


# AC6 / G05 batches (E49, E50) -------------------------------------------------------------------------------------------

BRANDS = [f'brand-{index:02d}' for index in range(11)]
BIG_CATALOG = {'catalog_id': 'graph-pages-big', 'version': 'v1', 'topics': [], 'products': [],
               'brands': [{'id': brand, 'name': f'Brandname{index:02d}', 'aliases': [f'Brandname{index:02d}']} for index, brand in enumerate(BRANDS)]}


def build_big(stack):
    builder = Builder(stack, catalog=BIG_CATALOG)
    caption = ' '.join(f'Brandname{index:02d}' for index in range(11))
    mentions = {('brand_mention', brand) for brand in BRANDS}
    for index in range(1000):
        builder.post([(f'big-post-{index:04d}', f'big-author-{index:04d}', caption)], minutes=index, mentions=mentions)
    search = builder.graph.search(GraphScope(), HUMAN, request_id='big')['search_id']
    seeds = walk(builder.graph, search)
    assert len(seeds) == 10
    return builder, search


def test_e49_e50_interpretation_frontier_batches_and_full_withdrawal(stack, monkeypatch):
    builder, search = build_big(stack)
    calls = []
    original = KnowledgeQueries.validity

    def spy(self, ids, actor, **kwargs):
        calls.append(list(ids))
        return original(self, ids, actor, **kwargs)

    monkeypatch.setattr(KnowledgeQueries, 'validity', spy)
    root = reference('brand', BRANDS[0])
    traversal = GraphTraversal(max_hops=1)
    page = builder.graph.page(search, HUMAN, root_id=root, traversal=traversal, bounds=GraphPageBounds(projection_member_limit=1000))
    assert page['status'] == 'ok' and [len(c) for c in calls] == [10000, 1000]
    assert calls[0] + calls[1] == sorted(calls[0] + calls[1]) and len(set(calls[0] + calls[1])) == 11000
    batches = [original(KnowledgeQueries(builder.db), batch, HUMAN)['frontier'] for batch in calls]
    pairs = []
    for _, qid in page['seed_query_results']:
        observations = [m['observation_id'] for m in KnowledgeQueries(builder.db).read(qid, HUMAN)['members']]
        pairs += KnowledgeQueries(builder.db).support_references(qid, observations, HUMAN)
    f_one = IngestedEvidence(builder.db).validity(pairs, HUMAN)['frontier']
    assert page['policy_frontier'] == digest({'ingestion': f_one, 'knowledge': digest(batches)})
    again = builder.graph.page(search, HUMAN, root_id=root, traversal=traversal, bounds=GraphPageBounds(projection_member_limit=1000))
    assert again['policy_frontier'] == page['policy_frontier']
    calls.clear()
    small = builder.graph.page(search, HUMAN, root_id=root, traversal=traversal, bounds=GraphPageBounds(projection_member_limit=909))
    assert small['status'] == 'ok' and [len(c) for c in calls] == [9999]
    # E50: withdraw every member.
    for observation in rows(builder.db, 'SELECT id FROM source_observations'):
        builder.evidence.revoke(str(observation['id']))
    calls.clear()
    restart = builder.graph.page(search, HUMAN, root_id=root, traversal=traversal, bounds=GraphPageBounds(projection_member_limit=1000),
                                 cursor=page['cursor'])
    issued = {n['entity_id'] for n in page['nodes']} | set(page['omitted_oversize'])
    assert restart['status'] == 'restart_required' and set(restart['unavailable_ids']['entity_ids']) == issued
    assert set(restart['unavailable_ids']['relationship_ids']) == {r['relationship_id'] for r in page['relationships']}
    calls.clear()
    fresh = builder.graph.page(search, HUMAN, root_id=root, traversal=traversal, bounds=GraphPageBounds(projection_member_limit=1000))
    assert fresh['status'] == 'root_unavailable' and fresh['policy_frontier'] == 'none' and calls == []


# AC2 errors and AC6 rollback (E27, E28) ---------------------------------------------------------------------------------


def test_e27_refusals_and_restarts_write_no_row(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    before = page_rows(f1.db)
    for kwargs in ({'cursor': str(uuid.uuid4())}, {'branch_id': 'e' * 64}):
        with pytest.raises(EvidenceError):
            f1.page(root_id=f1.ids['A1'], traversal=traversal, **kwargs)
    execute(f1.db, 'UPDATE knowledge_graph_pages SET expires_at=now() WHERE id=%s', (first['cursor'],))
    assert f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'])['status'] == 'restart_required'
    assert page_rows(f1.db) == before


def test_e28_failed_seed_continuation_rolls_back_and_a_retry_pins_once(stack, monkeypatch):
    f2 = F2(stack)
    first = f2.graph.page(f2.search_id, HUMAN)
    original = KnowledgeQueries.search

    def refuse(self, scope, actor, **kwargs):
        raise EvidenceError('invalid_knowledge_continuation')

    monkeypatch.setattr(KnowledgeQueries, 'search', refuse)
    with pytest.raises(EvidenceError) as error:
        f2.graph.page(f2.search_id, HUMAN, cursor=first['cursor'])
    assert error.value.code == 'invalid_graph_cursor' and page_rows(f2.db)[1] == 0

    def fail_after(self, scope, actor, **kwargs):
        original(self, scope, actor, **kwargs)
        raise RuntimeError('connection lost after the S07 insert')

    monkeypatch.setattr(KnowledgeQueries, 'search', fail_after)
    query_pages = rows(f2.db, 'SELECT count(*) AS n FROM knowledge_query_pages')[0]['n']
    with pytest.raises(RuntimeError):
        f2.graph.page(f2.search_id, HUMAN, cursor=first['cursor'])
    assert page_rows(f2.db)[1] == 0
    assert rows(f2.db, 'SELECT count(*) AS n FROM knowledge_query_pages')[0]['n'] == query_pages
    monkeypatch.setattr(KnowledgeQueries, 'search', original)
    retry = f2.graph.page(f2.search_id, HUMAN, cursor=first['cursor'])
    assert retry['seed_ordinal'] == 1 and page_rows(f2.db)[1] == 1


def test_e10_synthetic_visibility(stack):
    builder = Builder(stack, catalog=None)
    builder.post([('real-post', 'real-author', 'real')])
    real = builder.graph.search(GraphScope(), HUMAN, request_id='real')['search_id']
    assert canonical(builder.graph.page(real, HUMAN, include_synthetic=True)['nodes']) == canonical(builder.graph.page(real, HUMAN)['nodes'])
    builder.post([('synthetic-post', 'synthetic-author', 'synthetic')], synthetic=True)
    synthetic = builder.graph.search(GraphScope(), HUMAN, request_id='synthetic', include_synthetic=True)['search_id']
    with pytest.raises(EvidenceError) as error:
        builder.graph.page(synthetic, HUMAN)
    assert error.value.code == 'synthetic_evidence_excluded'
    assert builder.graph.page(synthetic, HUMAN, include_synthetic=True)['status'] == 'ok'


# AC8: result statement ------------------------------------------------------------------------------------------------


def test_ac8_result_statement_has_the_ten_items(stack):
    f1 = F1(stack)
    for page in (f1.page(), f1.page(root_id=f1.ids['A1'])):
        statement = page['result_statement']
        assert list(statement) == ['decision', 'observed_population', 'market_coverage', 'source_coverage', 'time_window', 'versions',
                                   'evidence', 'uncertainty', 'freshness', 'limits']
        assert statement['decision'] == 'none_exploration_view' and statement['market_coverage'] == 'not_complete_market_coverage'
        assert statement['versions']['method_version'] == 'governed-graph-pages-v1'
        assert statement['versions']['traversal_method_version'] == 'bounded-breadth-first-v1'
        assert statement['versions']['selection_method_version'] == 'published-one-hop-graph-v1'
        assert statement['versions']['query_method_version'] == 'published-ranked-window-v2'
        assert statement['freshness']['checked_at'] == page['checked_at'] and statement['freshness']['policy_frontier'] == page['policy_frontier']
        assert page['limitations'] == LIMITATIONS
        for key in ('search_id', 'workspace_id', 'status', 'root_id', 'selection_digest', 'support_digest', 'seed_pages', 'seed_ordinal',
                    'seed_truncation', 'repeated_entity_ids', 'omitted_oversize', 'traversal_coverage', 'current_coverage'):
            assert key in page


# AC10: existing behaviour and migration (E22, E26) ----------------------------------------------------------------------


def test_e22_migrate_command_is_additive_and_repeatable(stack, tmp_path):
    from test_cli import _cli

    db, evidence = stack[0], stack[1]
    query = "SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() ORDER BY table_name"
    assert _cli(db, evidence.root, 'migrate').returncode == 0
    tables = rows(db, query)
    names = {r['table_name'] for r in tables}
    assert {'knowledge_graph_pages', 'knowledge_graph_seed_pages', 'knowledge_graph_searches'} <= names
    assert _cli(db, evidence.root, 'migrate').returncode == 0
    assert rows(db, query) == tables
    KnowledgeGraph(db).migrate()
    assert rows(db, query) == tables


# AC9: the public route (E13-E15, E23, E24, E36-E39, E51) -------------------------------------------------------------


@pytest.fixture
def served(stack):
    from smi_review import ReviewApp
    from test_review import running

    f1 = F1(stack, search=False)
    f1.search_id = f1.graph.search(GraphScope(), SERVER, request_id='http-f1')['search_id']
    app = ReviewApp(f1.db)
    with running(app) as url:
        yield app, url, f1


def get(url, path):
    from test_client_foundation import exchange

    status, _, raw = exchange(url, 'GET', path)
    return status, json.loads(raw), raw


def pages_path(f1, query=''):
    return f'/api/v1/graph/searches/{f1.search_id}/pages' + (('?' + query) if query else '')


@pytest.mark.parametrize('query', ['generation=1&generation=1', 'root=', 'max_hops=two', 'colour=red', 'synthetic=yes', 'cursor=x',
                                   'root=' + 'A' * 64, 'scan_bound=', 'byte_limit=+5000', 'generation=01'])
def test_e13_malformed_query_is_refused_before_the_owner(served, query, monkeypatch):
    app, url, f1 = served
    called = []
    monkeypatch.setattr(KnowledgeGraph, 'page', lambda *a, **k: called.append(1))
    status, body, _ = get(url, pages_path(f1, query))
    assert status == 400 and body['error']['code'] == 'invalid_request' and called == []


@pytest.mark.parametrize('query', ['generation=' + '9' * 5000, 'generation=-1', 'max_hops=1e400', 'node_limit=' + '1' * 4300,
                                   'generation=2147483648'])
def test_e14_huge_and_signed_numbers_are_invalid_requests(served, query):
    app, url, f1 = served
    status, body, _ = get(url, pages_path(f1, query))
    assert status == 400 and body['error']['code'] == 'invalid_request'


def test_e15_list_keys_accept_ten_values_and_refuse_eleven(served):
    app, url, f1 = served
    root = f1.ids['A1']
    observations = '&'.join(f'observation={uuid.uuid4()}' for _ in range(11))
    assert get(url, pages_path(f1, f'root={root}&{observations}'))[0] == 400
    predicates = '&'.join('predicate=author_account' for _ in range(10))
    status, body, _ = get(url, pages_path(f1, f'root={root}&{predicates}'))
    assert status == 200 and body['data']['status'] in {'ok', 'empty'}


def test_e23_e24_owner_codes_map_to_fixed_api_errors(served, monkeypatch):
    app, url, f1 = served
    root = f1.ids['A1']
    assert get(url, pages_path(f1, f'root={root}&cursor={uuid.uuid4()}'))[1]['error'] == {
        'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request'}
    assert get(url, pages_path(f1, f'root={root}&scan_bound=1'))[1]['error']['code'] == 'invalid_request'
    assert get(url, pages_path(f1, f'root={root}&byte_limit=100'))[1]['error']['code'] == 'invalid_request'
    assert get(url, pages_path(f1, 'max_hops=2'))[1]['error']['code'] == 'invalid_request'
    status, body, _ = get(url, f'/api/v1/graph/searches/{uuid.uuid4()}/pages')
    assert status == 404 and body['error']['code'] == 'not_found'
    status, body, _ = get(url, '/api/v1/graph/searches/not-a-uuid/pages')
    assert status == 400 and body['error']['code'] == 'invalid_request'
    for code in ('invalid_graph_branch', 'invalid_graph_entity', 'invalid_graph_selection', 'invalid_graph_traversal', 'invalid_graph_page',
                 'invalid_graph_cursor'):
        monkeypatch.setattr(KnowledgeGraph, 'page', lambda *a, _code=code, **k: (_ for _ in ()).throw(EvidenceError(_code)))
        status, body, _ = get(url, pages_path(f1))
        assert status == 400 and body['error']['code'] == 'invalid_request', code
    monkeypatch.setattr(KnowledgeGraph, 'page', lambda *a, **k: (_ for _ in ()).throw(EvidenceError('knowledge_interpretation_not_found')))
    status, body, _ = get(url, pages_path(f1))
    assert status == 503 and body['error']['code'] == 'unavailable' and body['error']['retry_kind'] == 'same-read'


def test_e36_e37_route_states_and_exact_edge_support(served):
    app, url, f1 = served
    root = f1.ids['A1']
    status, body, _ = get(url, pages_path(f1, f'root={root}&predicate=catalog_brand'))
    assert status == 200 and body['data']['status'] == 'empty' and body['content_state'] == 'governed'
    assert body['frontier'] == {'knowledge': body['data']['policy_frontier']}
    status, body, _ = get(url, pages_path(f1, f'root={root}&relationship_limit=1&max_hops=3'))
    assert body['data']['status'] == 'ok' and body['data']['traversal_coverage']['truncated'] is True and body['data']['cursor']
    zero = '0' * 64
    status, body, _ = get(url, pages_path(f1, f'root={zero}'))
    assert body['data']['status'] == 'root_unavailable' and body['data']['unavailable_ids']['entity_ids'] == [zero] and body['data']['nodes'] == []
    status, body, _ = get(url, pages_path(f1, f'root={root}&max_hops=1'))
    edge = next(r for r in body['data']['relationships'] if f1.edge(r)[:3] == ('C1', 'author_account', 'A1'))
    assert edge['basis'] == 'observed' and edge['predicate'] == 'author_account'
    assert edge['support']['observation_id'] == f1.o1 and edge['support']['captured_at'] == '2026-10-01T00:00:00+00:00'
    assert edge['support']['source_as_of'] is None and edge['assertion_id']
    with f1.db.connect() as connection:
        connection.execute('UPDATE derivations SET active=false WHERE observation_id=%s', (f1.o2,))
    status, body, raw = get(url, pages_path(f1, f'root={f1.ids["C2"]}'))
    assert body['data']['status'] == 'root_unavailable' and b'post-2' not in raw


def test_e38_restart_through_the_route_is_a_normal_answer(served):
    app, url, f1 = served
    registry = (ROOT / 'src/smi_review/static/client/registry.mjs').read_bytes()
    root = f1.ids['A1']
    status, body, _ = get(url, pages_path(f1, f'root={root}&relationship_limit=1&max_hops=3'))
    relationship = body['data']['relationships'][0]
    f1.evidence.revoke(relationship['support']['observation_id'])
    status, body, _ = get(url, pages_path(f1, f'root={root}&relationship_limit=1&max_hops=3&cursor={body["data"]["cursor"]}'))
    assert status == 200 and body['data']['status'] == 'restart_required' and body['data']['cursor'] is None
    assert relationship['relationship_id'] in body['data']['unavailable_ids']['relationship_ids']
    from smi_review.api import codes
    assert not {'invalid_graph_page', 'invalid_graph_cursor', 'invalid_graph_branch', 'restart_required',
                'stored_state_unreadable'} & codes.ERROR_CODES
    assert (ROOT / 'src/smi_review/static/client/registry.mjs').read_bytes() == registry


def test_e39_no_api_command_route_and_the_form_post_is_unchanged(served):
    import re

    from test_client_foundation import exchange
    from test_review import request

    app, url, f1 = served
    before = rows(f1.db, 'SELECT count(*) AS n FROM knowledge_graph_searches')[0]['n']
    command = {'request_id': str(uuid.uuid4()), 'expected_head': None, 'payload': {}}
    status, _, raw = exchange(url, 'POST', '/api/v1/graph/searches', command, headers={'X-CSRF-Token': app.csrf})
    assert status == 400 and json.loads(raw)['error']['code'] == 'invalid_request'
    for path in (pages_path(f1),):
        status, _, raw = exchange(url, 'POST', path, command, headers={'X-CSRF-Token': app.csrf})
        assert status == 404 and json.loads(raw)['error']['code'] == 'not_found'
    assert rows(f1.db, 'SELECT count(*) AS n FROM knowledge_graph_searches')[0]['n'] == before
    status, _, page = request(url, path='/knowledge/graph')
    assert status == 200 and re.search(r'<section data-graph-screen[ >]', page)
    status, headers, _ = request(url, 'POST', '/knowledge/graph', {'csrf': app.csrf, 'request_id': 'e39-form', 'kinds': 'account'})
    assert status == 404 and 'Location' not in headers
    assert rows(f1.db, 'SELECT count(*) AS n FROM knowledge_graph_searches')[0]['n'] == before


def test_e51_oversize_item_is_listed_by_id_and_the_response_fits(served):
    app, url, f1 = served
    f1.builder.post([('post-5', 'author-3', 'q' * 1_048_576)], minutes=40)
    search = f1.graph.search(GraphScope(), SERVER, request_id='http-oversize')['search_id']
    c4 = source('content', 'post-5')
    status, body, raw = get(url, f'/api/v1/graph/searches/{search}/pages?byte_limit=786432')
    assert status == 200 and len(raw) <= 1_048_576
    assert body['data']['omitted_oversize'] == [c4] and b'qqqq' not in raw
    assert {f1.names.get(n['entity_id']) for n in body['data']['nodes'] if n['identity']['kind'] == 'content'} == {'C1', 'C2', 'C3'}
    a3 = source('account', 'author-3')
    status, body, raw = get(url, f'/api/v1/graph/searches/{search}/pages?root={a3}&byte_limit=786432')
    assert status == 200 and body['data']['omitted_oversize'] == [c4] and len(raw) <= 1_048_576
    assert [(r['source'], r['target']) for r in body['data']['relationships']] == [(c4, a3)]


def test_g08_unreadable_state_through_the_route_is_a_source_free_answer(served):
    app, url, f1 = served
    tamper_field(f1, 'knowledge_graph_searches', 'scope', TAMPER_VALUES['digits_5000'])
    status, body, raw = get(url, pages_path(f1))
    assert status == 200 and body['content_state'] == 'source_free' and body['frontier'] is None
    assert set(body['data']) == {'search_id', 'workspace_id', 'status', 'checked_at'} and body['data']['status'] == 'stored_state_unreadable'
    assert b'TAMPER-SENTINEL' not in raw


# AC11: documentation (E19-E21) ----------------------------------------------------------------------------------------


def test_e19_e20_docs_state_the_page_contract():
    knowledge = (ROOT / 'docs/knowledge.md').read_text()
    section = knowledge[knowledge.index('### Branch and seed pages'):]
    for text in ('KnowledgeGraph.page', 'GraphPageBounds', '1–1,000', '500', '4,096', '786,432', '262,144', '900 seconds', '10,000',
                 '`ok`', '`empty`', '`root_unavailable`', '`restart_required`', '`stored_state_unreadable`', '`"none"`',
                 '`invalid_graph_page`', '`invalid_graph_cursor`', '`invalid_graph_branch`', 'omitted_oversize', 'work_limit_excludes_projection_build'):
        assert text in section, text
    agents = (ROOT / 'src/smi_knowledge/graph/AGENTS.md').read_text()
    assert 'knowledge_graph_pages' in agents and 'knowledge_graph_seed_pages' in agents
    assert '/api/v1/graph/searches/{search_id}/pages' in (ROOT / 'src/smi_review/api/AGENTS.md').read_text()
    assert '/api/v1/graph/searches/{search_id}/pages' in (ROOT / 'docs/local-review.md').read_text()


def test_e21_absence_phrases_are_replaced():
    knowledge = (ROOT / 'docs/knowledge.md').read_text()
    model = (ROOT / 'docs/data-model.md').read_text()
    assert 'They add no graph persistence' not in knowledge
    assert 'all 86 installed tables' not in model and 'all 114 installed tables' in model
    assert 'knowledge_graph_pages' in model and 'knowledge_graph_seed_pages' in model
    assert 'knowledge_graph_pages' in (ROOT / 'docs/architecture.md').read_text()


# GF1: every count, depth, position and list of a stored manifest state has an upper bound ---------------------------

DIGITS = '__DIGITS__'
FAKE_ENTITIES = sorted(hashlib.sha256(f'fake-entity-{n}'.encode()).hexdigest() for n in range(10_000))
FAKE_EDGES = sorted(hashlib.sha256(f'fake-edge-{n}'.encode()).hexdigest() for n in range(10_000))
GF1_TRAVERSAL = GraphTraversal(max_hops=2, relationship_limit=1)


def stored_state(db, cursor):
    return json.loads(rows(db, 'SELECT state::text AS state FROM knowledge_graph_pages WHERE id=%s', (cursor,))[0]['state'])


def store_state(db, cursor, state):
    text = json.dumps(state).replace(json.dumps(DIGITS), TAMPER_VALUES['digits_4300'])
    tamper(db, 'knowledge_graph_pages', 'state', cursor, text)
    stored = rows(db, 'SELECT state::text AS s FROM knowledge_graph_pages WHERE id=%s', (cursor,))[0]['s']
    assert (TAMPER_VALUES['digits_4300'] in stored) == (json.dumps(DIGITS) in json.dumps(state))


def assert_refused(db, call):
    before = page_rows(db)
    with pytest.raises(EvidenceError) as error:
        call()
    assert error.value.code == 'invalid_graph_cursor' and page_rows(db) == before


def _queue_long_fake(s):
    return {**s, 'queue': s['queue'] + [[f, 1] for f in FAKE_ENTITIES], 'seen': sorted(set(s['seen']) | set(FAKE_ENTITIES))}


BRANCH_MUTATIONS = {
    'position_4300_digits': lambda s: {**s, 'position': DIGITS},
    'position_at_head_degree': lambda s: {**s, 'position': 2},
    'position_negative': lambda s: {**s, 'position': -1},
    'depth_above_max_hops': lambda s: {**s, 'queue': [[s['queue'][1][0], 3]]},
    'depth_4300_digits': lambda s: {**s, 'queue': [s['queue'][0], [s['queue'][1][0], DIGITS]]},
    'depth_order_reversed': lambda s: {**s, 'queue': list(reversed(s['queue']))},
    'queue_long_fake': _queue_long_fake,
    'queue_long_duplicate': lambda s: {**s, 'queue': s['queue'] + [s['queue'][1]] * 10_000},
    'queue_outside_seen': lambda s: {**s, 'queue': s['queue'] + [[FAKE_ENTITIES[0], 1]]},
    'seen_long_fake': lambda s: {**s, 'seen': sorted(set(s['seen']) | set(FAKE_ENTITIES))},
    'seen_long_duplicate': lambda s: {**s, 'seen': sorted(s['seen'] * 10_000)},
    'seen_unsorted': lambda s: {**s, 'seen': sorted(s['seen'], reverse=True)},
    'seen_without_root': lambda s: {**s, 'seen': [e for e in s['seen'] if e != s['queue'][0][0]]},
    'seen_edges_long_fake': lambda s: {**s, 'seen_edges': sorted(set(s['seen_edges']) | set(FAKE_EDGES))},
    'seen_edges_long_duplicate': lambda s: {**s, 'seen_edges': s['seen_edges'] * 10_000},
    'seed_pages_4300_digits': lambda s: {**s, 'seed_pages': DIGITS},
}


def test_gf1_issued_branch_state_has_the_expected_shape(stack):
    f1 = F1(stack)
    first = f1.page(root_id=f1.ids['A1'], traversal=GF1_TRAVERSAL)
    state = stored_state(f1.db, first['cursor'])
    # The root A1 has two relationships (A1-C1, A1-C2); relationship_limit=1 stops before the second one.
    assert state['queue'][0] == [f1.ids['A1'], 0] and len(state['queue']) == 2 and state['queue'][1][1] == 1
    assert state['position'] == 1 and len(state['seen_edges']) == 1 and f1.ids['A1'] in state['seen']
    store_state(f1.db, first['cursor'], state)
    assert f1.page(root_id=f1.ids['A1'], traversal=GF1_TRAVERSAL, cursor=first['cursor'])['status'] == 'ok'


@pytest.mark.parametrize('name', sorted(BRANCH_MUTATIONS))
def test_gf1_branch_state_above_its_bound_is_an_invalid_cursor(stack, name):
    f1 = F1(stack)
    first = f1.page(root_id=f1.ids['A1'], traversal=GF1_TRAVERSAL)
    store_state(f1.db, first['cursor'], BRANCH_MUTATIONS[name](stored_state(f1.db, first['cursor'])))
    assert_refused(f1.db, lambda: f1.page(root_id=f1.ids['A1'], traversal=GF1_TRAVERSAL, cursor=first['cursor']))


def test_gf1_branch_seed_pages_above_the_pinned_ordinals_is_an_invalid_cursor(stack):
    f1 = F1(stack)
    first = f1.page(root_id=f1.ids['A1'], traversal=GF1_TRAVERSAL)
    state = stored_state(f1.db, first['cursor'])
    for seed_pages in (2, 2_147_483_647):
        execute(f1.db, 'UPDATE knowledge_graph_pages SET seed_pages=%s WHERE id=%s', (seed_pages, first['cursor']))
        store_state(f1.db, first['cursor'], {**state, 'seed_pages': seed_pages})
        assert_refused(f1.db, lambda: f1.page(root_id=f1.ids['A1'], traversal=GF1_TRAVERSAL, cursor=first['cursor']))


SEED_MUTATIONS = {
    'ordinal_4300_digits': lambda s: {**s, 'ordinal': DIGITS},
    'ordinal_negative': lambda s: {**s, 'ordinal': -1},
    'page_issued_outside_issued': lambda s: {**s, 'page_issued': sorted(s['page_issued'] + [FAKE_ENTITIES[0]])},
    'page_issued_outside_the_ordinal': lambda s: {**s, 'page_issued': sorted(s['page_issued'] + [FAKE_ENTITIES[0]]),
                                                 'issued': sorted(s['issued'] + [FAKE_ENTITIES[0]])},
    'page_issued_long_fake': lambda s: {**s, 'page_issued': sorted(set(s['page_issued']) | set(FAKE_ENTITIES)),
                                        'issued': sorted(set(s['issued']) | set(FAKE_ENTITIES))},
    'issued_long_duplicate': lambda s: {**s, 'issued': sorted(s['issued'] * 10_000)},
    'issued_unsorted': lambda s: {**s, 'issued': sorted(s['issued'], reverse=True)},
}


def _seed_cursor(stack):
    f1 = F1(stack)
    lite = F2Lite(f1)
    first = f1.graph.page(lite.search_id, HUMAN)
    assert first['cursor'] and len(first['nodes']) >= 2
    return f1, lite, first


@pytest.mark.parametrize('name', sorted(SEED_MUTATIONS))
def test_gf1_seed_state_above_its_bound_is_an_invalid_cursor(stack, name):
    f1, lite, first = _seed_cursor(stack)
    store_state(f1.db, first['cursor'], SEED_MUTATIONS[name](stored_state(f1.db, first['cursor'])))
    assert_refused(f1.db, lambda: f1.graph.page(lite.search_id, HUMAN, cursor=first['cursor']))


def test_gf1_seed_ordinal_past_the_pinned_ordinals_is_an_invalid_cursor(stack):
    f1, lite, first = _seed_cursor(stack)
    state = stored_state(f1.db, first['cursor'])
    for ordinal in (1, 2_147_483_647):
        execute(f1.db, 'UPDATE knowledge_graph_pages SET seed_ordinal=%s WHERE id=%s', (ordinal, first['cursor']))
        store_state(f1.db, first['cursor'], {**state, 'ordinal': ordinal})
        assert_refused(f1.db, lambda: f1.graph.page(lite.search_id, HUMAN, cursor=first['cursor']))


def test_gf1_seed_issued_ids_of_earlier_ordinals_never_reach_the_result(stack):
    # Known limit: `issued` also holds IDs of earlier ordinals, which have no restart check, so the page
    # cannot bound it by a projection. Unknown IDs in it never reach the result.
    f1, lite, first = _seed_cursor(stack)
    state = stored_state(f1.db, first['cursor'])
    store_state(f1.db, first['cursor'], {**state, 'issued': sorted(set(state['issued']) | set(FAKE_ENTITIES[:100]))})
    second = f1.graph.page(lite.search_id, HUMAN, cursor=first['cursor'])
    assert second['status'] == 'ok' and not set(FAKE_ENTITIES[:100]) & set(canonical(second).split('"'))


# GF2: the docs name each owner code, not a wildcard ----------------------------------------------------------------

AC11_DOCS = ('docs/knowledge.md', 'docs/data-model.md', 'docs/architecture.md', 'docs/local-review.md',
             'src/smi_knowledge/graph/AGENTS.md', 'src/smi_review/api/AGENTS.md')


def test_gf2_api_agents_names_each_graph_page_code():
    agents = (ROOT / 'src/smi_review/api/AGENTS.md').read_text()
    for code in ('invalid_graph_page', 'invalid_graph_cursor', 'invalid_graph_branch', 'stored_state_unreadable', 'graph_search_not_found'):
        assert f'`{code}`' in agents, code


@pytest.mark.parametrize('path', AC11_DOCS)
def test_gf2_no_ac11_doc_names_graph_codes_by_a_wildcard(path):
    assert 'invalid_graph_*' not in (ROOT / path).read_text()


# GF3: the local-review graph section names the page tables and the cursor life ------------------------------------


def test_gf3_local_review_graph_section_names_the_page_tables_and_cursor_life():
    review = (ROOT / 'docs/local-review.md').read_text()
    start = review.index('**Graph** opens `GET /knowledge/graph`')
    section = review[start:review.index('`GET /api/v1/graph/searches/{search_id}/pages` is the only', start)]
    for text in ('`knowledge_graph_pages`', '`knowledge_graph_seed_pages`', '900 seconds', '(knowledge.md#branch-and-seed-pages)'):
        assert text in section, text


# GF4: the amended oracle of row E33 (the root is not an item) ------------------------------------------------------


def test_gf4_e33_new_branch_after_withdrawal_keeps_the_root_usable(stack):
    f1 = F1(stack)
    traversal = GraphTraversal(max_hops=3, relationship_limit=1)
    first = f1.page(root_id=f1.ids['A1'], traversal=traversal)
    observation, relationship, content = issued_observation(f1, first)
    other = f1.ids['C2'] if content == f1.ids['C1'] else f1.ids['C1']
    f1.evidence.revoke(observation)
    assert f1.page(root_id=f1.ids['A1'], traversal=traversal, cursor=first['cursor'])['status'] == 'restart_required'
    pages = walk(f1.graph, f1.search_id, root_id=f1.ids['A1'], traversal=traversal)
    assert pages[0]['status'] == 'ok' and pages[0]['unavailable_ids'] == {'entity_ids': [], 'relationship_ids': []}
    entities, relationships = union(pages)
    assert content not in entities and relationship not in relationships and other in entities
    authors = [r for p in pages for r in p['relationships'] if r['predicate'] == 'author_account']
    assert [(r['source'], r['target']) for r in authors] == [(other, f1.ids['A1'])]
    assert authors[0]['support']['observation_id'] != observation
    assert all(p['current_coverage']['unavailable_or_superseded_members'] == 1 for p in pages)
    assert f1.ids['A1'] not in entities and 'alpha-handle' not in canonical(pages)


# S17-R1-C1: the read of seed ordinal 0 comes before the scan-bound, cursor and branch-ID checks ------------------------

UNREADABLE_KEYS = {'search_id', 'workspace_id', 'status', 'checked_at'}


def _c1_requests(root):
    """The three lookup-dependent refusals that come after the read of seed ordinal 0."""
    return ({'bounds': GraphPageBounds(scan_bound=1)}, {'cursor': str(uuid.uuid4())}, {'root_id': root, 'branch_id': 'f' * 64})


def test_c1_ordinal_zero_read_precedes_the_scan_bound_rule(stack):
    f1 = F1(stack)
    f1.builder.post([('synthetic-post', 'synthetic-author', 'synthetic')], minutes=30, synthetic=True)
    synthetic = f1.graph.search(GraphScope(), HUMAN, request_id='c1-synthetic', include_synthetic=True)['search_id']
    before = page_rows(f1.db)
    for kwargs in _c1_requests(f1.ids['A1']):
        with pytest.raises(EvidenceError) as error:
            f1.graph.page(synthetic, HUMAN, **kwargs)
        assert error.value.code == 'synthetic_evidence_excluded', kwargs
    assert page_rows(f1.db) == before
    tamper_field(f1, 'knowledge_query_results', 'coverage', '9' * 5000)
    for kwargs in _c1_requests(f1.ids['A1']):
        result = f1.page(**kwargs)
        assert set(result) == UNREADABLE_KEYS and result['status'] == 'stored_state_unreadable', kwargs
        assert result['search_id'] == f1.search_id and 'TAMPER-SENTINEL' not in canonical(result)
    assert page_rows(f1.db) == before
    knowledge = (ROOT / 'docs/knowledge.md').read_text()
    order = knowledge[knowledge.index('Validation order:'):]
    order = order[:order.index('\n')]
    assert (order.index('the read of seed ordinal 0') < order.index('the scan-bound rule') < order.index('the cursor')
            < order.index('the branch ID') < order.index('expiry and frontier'))
    assert '`synthetic_evidence_excluded`' in order and '`stored_state_unreadable`' in order


# S17-R1-C2: a restart page reports the limits of a normal page of its kind, with counts 0 ------------------------------

BRANCH_LIMITS = {'scan': 5000, 'members': 100, 'projection_members': 321, 'nodes': 51, 'relationships': 1, 'work': 5000, 'bytes': 8192}
SEED_LIMITS = {'scan': 5000, 'members': 1, 'projection_members': 1, 'nodes': 50, 'relationships': 0, 'work': 0, 'bytes': 262144}


def zero_counts(limits):
    return {key: {'limit': limit, 'actual': 0, 'reached': False} for key, limit in limits.items()}


@pytest.mark.parametrize('case', ['branch_withdrawal', 'branch_expired', 'seed_withdrawal', 'seed_expired'])
def test_c2_restart_pages_report_their_limits(stack, case):
    f1 = F1(stack)
    if case.startswith('branch'):
        kwargs = {'root_id': f1.ids['A1'], 'traversal': GraphTraversal(max_hops=3, relationship_limit=1),
                  'bounds': GraphPageBounds(projection_member_limit=321, byte_limit=8192)}
        search, limits = f1.search_id, BRANCH_LIMITS
        first = f1.page(**kwargs)
        withdrawn = first['relationships'][0]['support']['observation_id']
    else:
        kwargs, limits = {}, SEED_LIMITS
        search = F2Lite(f1).search_id
        first = f1.graph.page(search, HUMAN)
        withdrawn = KnowledgeQueries(f1.db).read(first['seed_query_results'][0][1], HUMAN)['members'][0]['observation_id']
    assert first['cursor'] and {key: bound['limit'] for key, bound in first['bounds'].items()} == limits
    if case.endswith('withdrawal'):
        f1.evidence.revoke(withdrawn)
    else:
        execute(f1.db, 'UPDATE knowledge_graph_pages SET expires_at=now() WHERE id=%s', (first['cursor'],))
    before = page_rows(f1.db)
    restart = f1.graph.page(search, HUMAN, cursor=first['cursor'], **kwargs)
    assert restart['status'] == 'restart_required' and restart['cursor'] is None and restart['nodes'] == []
    assert restart['bounds'] == zero_counts(limits)
    assert page_rows(f1.db) == before


# S17-R1-C3: projection_members.actual counts the members after the exact observation filter ---------------------------


def test_c3_exact_observation_filter_counts_only_projected_members(stack):
    f1 = F1(stack)
    narrowed = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, observation_ids=(f1.o1,)))
    assert narrowed['bounds']['projection_members'] == {'limit': 500, 'actual': 1, 'reached': False}
    assert narrowed['current_coverage']['permitted_members'] == 1
    full = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3))
    assert full['bounds']['projection_members'] == {'limit': 500, 'actual': 3, 'reached': False}
    assert full['current_coverage']['permitted_members'] == 3
    # A filter that removes every member: the root is not in the projection.
    none = f1.page(root_id=f1.ids['A1'], traversal=GraphTraversal(max_hops=3, observation_ids=(str(uuid.uuid4()),)))
    assert none['status'] == 'root_unavailable'
    assert none['bounds']['projection_members'] == {'limit': 500, 'actual': 0, 'reached': False}


# S17-R1-C4: stored query JSON that decodes but has the wrong shape fails the page closed ------------------------------

C4_SHAPES = [('knowledge_query_results', 'coverage', 'null'), ('knowledge_query_results', 'coverage', '[]'),
             ('knowledge_query_results', 'unknowns', 'null'), ('knowledge_query_results', 'unknowns', 'true'),
             ('knowledge_query_results', 'unknowns', '"TAMPER-SENTINEL"'), ('knowledge_query_results', 'unknowns', '[1, "TAMPER-SENTINEL"]'),
             ('knowledge_query_results', 'query_scope', 'null'), ('knowledge_query_results', 'query_scope', '[]'),
             ('knowledge_query_results', 'query_scope', '{}'),
             ('knowledge_query_members', 'versions', 'null'), ('knowledge_query_members', 'versions', '[]'),
             ('knowledge_query_members', 'versions', '{}')]


def replace_field(db, search_id, table, column, text, observation_id=None):
    """Replace one stored JSON value of seed ordinal 0 with ``text``; the value decodes, only its shape is wrong."""
    result_id = rows(db, 'SELECT query_result_id FROM knowledge_graph_searches WHERE id=%s', (search_id,))[0]['query_result_id']
    if table == 'knowledge_query_members':
        execute(db, 'UPDATE knowledge_query_members SET versions=%s::jsonb WHERE result_id=%s AND observation_id=%s',
                (text, result_id, observation_id))
    else:
        execute(db, psql.SQL('UPDATE knowledge_query_results SET {}=%s::jsonb WHERE id=%s').format(psql.Identifier(column)), (text, result_id))
    return result_id


def assert_unreadable(result, search_id):
    assert set(result) == UNREADABLE_KEYS and result['status'] == 'stored_state_unreadable' and result['search_id'] == search_id
    assert 'TAMPER-SENTINEL' not in canonical(result) and 'alpha-handle' not in canonical(result)
    datetime.fromisoformat(result['checked_at'])


@pytest.mark.parametrize('table, column, text', C4_SHAPES)
def test_c4_wrong_shaped_stored_query_json_fails_closed(stack, table, column, text):
    f1 = F1(stack)
    replace_field(f1.db, f1.search_id, table, column, text, f1.o1)
    before = page_rows(f1.db)
    for kwargs in ({}, {'root_id': f1.ids['A1']}):
        assert_unreadable(f1.page(**kwargs), f1.search_id)
    assert page_rows(f1.db) == before


def test_c4_wrong_shaped_stored_query_json_fails_closed_through_the_route(served):
    app, url, f1 = served
    replace_field(f1.db, f1.search_id, 'knowledge_query_results', 'coverage', 'null')
    for query in ('', f'root={f1.ids["A1"]}'):
        status, body, raw = get(url, pages_path(f1, query))
        assert status == 200 and body['content_state'] == 'source_free' and body['frontier'] is None
        assert set(body['data']) == UNREADABLE_KEYS and body['data']['status'] == 'stored_state_unreadable'


def test_c4_unknown_saved_scope_key_fails_the_seed_continuation_closed(stack):
    """Class instance: the saved ordinal-0 scope rebuilds the S07 scope of the next ordinal; an unknown key is a wrong shape."""
    f1 = F1(stack)
    search = F2Lite(f1).search_id
    first = f1.graph.page(search, HUMAN)
    assert first['cursor']
    result_id = rows(f1.db, 'SELECT query_result_id FROM knowledge_graph_searches WHERE id=%s', (search,))[0]['query_result_id']
    execute(f1.db, 'UPDATE knowledge_query_results SET query_scope=query_scope || %s::jsonb WHERE id=%s',
            ('{"sentinel": "TAMPER-SENTINEL"}', result_id))
    before = page_rows(f1.db)
    assert_unreadable(f1.graph.page(search, HUMAN, cursor=first['cursor']), search)
    assert page_rows(f1.db) == before


# S17-R1-C5: the repeated and unavailable ID lists have a fixed cap, so every page response fits ----------------------

ID_LIST_CAP = 2000
RESPONSE_LIMIT = 1_048_576


def subject_ids(group):
    return {source('content', f'content-{group}-{n}') for n in range(500)} | {source('account', f'author-{group}-{n}') for n in range(500)}


def build_repeated(stack):
    """32 observations of 500 content and author subjects each (1,000 fields); observations 16-31 repeat 0-15.

    One more, older observation holds one new content item with a 780,000-character caption. It returns the
    observation ID of each group of the newer half.
    """
    builder = Builder(stack, catalog=None)
    builder.post([('big-content', 'big-author', 'x' * 780_000)], minutes=-1)
    newer = {}
    for repeat in range(2):
        for group in range(16):
            observation, _ = builder.post([(f'content-{group}-{n}', f'author-{group}-{n}', 'caption') for n in range(500)],
                                          minutes=repeat * 16 + group)
            if repeat:
                newer[observation] = group
    return builder, newer


def capped(ids):
    return sorted(ids)[:ID_LIST_CAP]


def test_c5_seed_repeated_ids_fit_the_api_response_cap(stack):
    from smi_review import ReviewApp
    from test_review import running

    builder, newer = build_repeated(stack)
    graph = builder.graph
    search = graph.search(GraphScope(member_limit=16), SERVER, request_id='c5-repeated')['search_id']
    worst = graph.search(GraphScope(member_limit=17), SERVER, request_id='c5-worst')['search_id']
    first = graph.page(search, SERVER)
    assert first['seed_truncation']['truncated'] and first['cursor']
    every = set().union(*(subject_ids(group) for group in range(16)))
    with running(ReviewApp(builder.db)) as url:
        # The newer half is ordinal 0 and the older half ordinal 1: every entity of ordinal 1 is repeated.
        status, body, raw = get(url, f'/api/v1/graph/searches/{search}/pages?cursor={first["cursor"]}')
        assert status == 200 and len(raw) <= RESPONSE_LIMIT
        data = body['data']
        assert data['status'] == 'ok' and data['nodes'] == [] and data['seed_ordinal'] == 1
        assert data['repeated_entity_ids'] == capped(every)
        assert data['list_truncation']['repeated_entity_ids'] == {'count': 16_000, 'truncated': True}
        # Worst case: items near the 786,432-byte limit and a capped list on one page.
        worst_first = graph.page(worst, SERVER, bounds=GraphPageBounds(byte_limit=786_432))
        status, body, raw = get(url, f'/api/v1/graph/searches/{worst}/pages?cursor={worst_first["cursor"]}&byte_limit=786432')
        assert status == 200 and len(raw) <= RESPONSE_LIMIT
        data = body['data']
        assert {n['entity_id'] for n in data['nodes']} == {source('content', 'big-content'), source('account', 'big-author')}
        assert data['bounds']['bytes']['actual'] > 780_000
        assert len(data['repeated_entity_ids']) == ID_LIST_CAP and data['list_truncation']['repeated_entity_ids']['truncated']
        # Seed restart: withdraw three observations of ordinal 0; 3,000 issued IDs become unavailable.
        withdrawn = sorted(newer)[:3]
        for observation in withdrawn:
            builder.evidence.revoke(observation)
        status, body, raw = get(url, f'/api/v1/graph/searches/{search}/pages?cursor={first["cursor"]}')
        assert status == 200 and len(raw) <= RESPONSE_LIMIT
        data = body['data']
        assert data['status'] == 'restart_required' and data['cursor'] is None
        gone = set().union(*(subject_ids(newer[observation]) for observation in withdrawn))
        assert data['unavailable_ids'] == {'entity_ids': capped(gone), 'relationship_ids': []}
        assert data['list_truncation']['unavailable_entity_ids'] == {'count': 3000, 'truncated': True}
        assert data['list_truncation']['unavailable_relationship_ids'] == {'count': 0, 'truncated': False}


def test_c5_branch_restart_caps_both_unavailable_lists(served):
    """Class instance: a branch restart compares the stored `seen` and `seen_edges`, which have only the static bounds.

    10,000 extra IDs in each list pass the static bounds; the restart lists them as unavailable, capped.
    """
    app, url, f1 = served
    query = f'root={f1.ids["A1"]}&relationship_limit=1&max_hops=3'
    status, body, _ = get(url, pages_path(f1, query))
    first = body['data']
    state = stored_state(f1.db, first['cursor'])
    store_state(f1.db, first['cursor'], {**state, 'seen': sorted(set(state['seen']) | set(FAKE_ENTITIES)),
                                         'seen_edges': sorted(set(state['seen_edges']) | set(FAKE_EDGES))})
    observation, relationship, content = issued_observation(f1, first)
    f1.evidence.revoke(observation)
    status, body, raw = get(url, pages_path(f1, f'{query}&cursor={first["cursor"]}'))
    assert status == 200 and len(raw) <= RESPONSE_LIMIT
    data = body['data']
    assert data['status'] == 'restart_required'
    assert data['unavailable_ids']['entity_ids'] == capped(set(FAKE_ENTITIES) | {content})
    # S17-R2-C1: one seed ordinal and 2,000 entity IDs use the budget first, so 499 relationship IDs remain.
    assert data['seed_query_results'] == [[0, first['seed_query_results'][0][1]]]
    assert data['unavailable_ids']['relationship_ids'] == sorted(set(FAKE_EDGES) | {relationship})[:499]
    counts = data['list_truncation']
    assert counts['unavailable_entity_ids'] == {'count': 10_001, 'truncated': True}
    assert counts['unavailable_relationship_ids'] == {'count': 10_001, 'truncated': True}
    assert counts['repeated_entity_ids'] == {'count': 0, 'truncated': False}



# S17-R2-C1: omitted_oversize is capped, and all ID lists of a page share one ID budget ------------------------------

ID_BUDGET = 2500
WIDE_COVERAGE = {'note': 'c' * 800_000}
NEAR_CAPTION = 'n' * 784_000


def build_oversize(builder, groups, *, start):
    """``groups`` observations of 500 content and author subjects each, at minutes ``start``, ``start + 1``, ...

    Each observation has an 800,000-character coverage that the producer admits. Every subject carries it, so each
    subject item is larger than the 786,432-byte item cap. It returns the content entity IDs.
    """
    for group in range(groups):
        builder.post([(f'wide-{group}-{n}', f'wide-author-{group}-{n}', 'caption') for n in range(500)],
                     minutes=start + group, coverage=WIDE_COVERAGE)
    return {source('content', f'wide-{group}-{n}') for group in range(groups) for n in range(500)}


def listed_ids(data):
    unavailable = data['unavailable_ids']
    memberships = sum(len(ids) for membership in data['memberships'].values() for ids in membership.values())
    return (len(data['seed_query_results']) + len(data['omitted_oversize']) + len(data['repeated_entity_ids'])
            + len(unavailable['entity_ids']) + len(unavailable['relationship_ids']) + memberships)


BYTE_LIMITS = (4096, None, 786_432)


def limit_query(byte_limit, prefix='?'):
    return '' if byte_limit is None else f'{prefix}byte_limit={byte_limit}'


def test_r2_c1_seed_omitted_oversize_ids_fit_the_api_response_cap(stack):
    """The R2-C1 reproduction: 4,000 oversize content subjects and one near-cap content item on seed ordinal 0."""
    from smi_review import ReviewApp
    from test_review import running

    builder = Builder(stack, catalog=None)
    builder.post([('near', 'near-author', NEAR_CAPTION)], minutes=-1)
    wide = build_oversize(builder, 8, start=0)
    assert len(wide) == 4000
    with running(ReviewApp(builder.db)) as url:
        for byte_limit in BYTE_LIMITS:
            search = builder.graph.search(GraphScope(member_limit=9, entity_limit=1, kinds=('content',)), SERVER,
                                          request_id=f'r2-c1-{byte_limit}')['search_id']
            status, body, raw = get(url, f'/api/v1/graph/searches/{search}/pages{limit_query(byte_limit)}')
            print(f'r2-c1 reproduction byte_limit={byte_limit} status={status} bytes={len(raw)}')
            assert status == 200 and len(raw) <= RESPONSE_LIMIT
            data = body['data']
            assert data['status'] == 'ok' and data['seed_ordinal'] == 0
            assert [n['entity_id'] for n in data['nodes']] == [source('content', 'near')]
            assert data['bounds']['bytes']['actual'] > 784_000
            assert data['omitted_oversize'] == sorted(wide)[:2000]
            assert data['list_truncation']['omitted_oversize'] == {'count': 4000, 'truncated': True}
            assert data['result_statement']['evidence']['omitted_oversize'] == 4000
            assert data['list_truncation']['seed_query_results'] == {'count': 1, 'truncated': False}


def test_r2_c1_worst_seed_page_fits_at_every_byte_limit(stack):
    """Worst seed page: the ID budget is full (2,000 omitted and 499 repeated IDs) beside one near-cap item.

    Ordinal 0 (newest 7 observations) issues the 500 R subjects and 6 fillers. Ordinal 1 holds the near-cap item,
    2,500 oversize subjects and the 500 R subjects again.
    """
    from smi_review import ReviewApp
    from test_review import running

    builder = Builder(stack, catalog=None)
    builder.post([('near', 'near-author', NEAR_CAPTION)], minutes=0)
    wide = build_oversize(builder, 5, start=1)
    r_subjects = [(f'r-{n}', f'r-author-{n}', 'caption') for n in range(500)]
    builder.post(r_subjects, minutes=6)
    builder.post(r_subjects, minutes=7)
    for n in range(6):
        builder.post([(f'filler-{n}', f'filler-author-{n}', 'caption')], minutes=8 + n)
    repeated = {source('content', f'r-{n}') for n in range(500)}
    with running(ReviewApp(builder.db)) as url:
        for byte_limit in BYTE_LIMITS:
            search = builder.graph.search(GraphScope(member_limit=7, kinds=('content',)), SERVER,
                                          request_id=f'r2-c1-worst-{byte_limit}')['search_id']
            bounds = GraphPageBounds() if byte_limit is None else GraphPageBounds(byte_limit=byte_limit)
            first = builder.graph.page(search, SERVER, bounds=bounds)
            assert first['seed_ordinal'] == 0 and first['cursor'] and first['seed_truncation']['truncated']
            status, body, raw = get(url, f'/api/v1/graph/searches/{search}/pages?cursor={first["cursor"]}{limit_query(byte_limit, "&")}')
            print(f'r2-c1 worst seed page byte_limit={byte_limit} status={status} bytes={len(raw)}')
            assert status == 200 and len(raw) <= RESPONSE_LIMIT
            data = body['data']
            assert data['status'] == 'ok' and data['seed_ordinal'] == 1
            assert [n['entity_id'] for n in data['nodes']] == [source('content', 'near')]
            assert data['bounds']['bytes']['actual'] > 784_000
            assert data['omitted_oversize'] == sorted(wide)[:2000]
            assert data['repeated_entity_ids'] == sorted(repeated)[:499]
            counts = data['list_truncation']
            assert counts['omitted_oversize'] == {'count': 2500, 'truncated': True}
            assert counts['repeated_entity_ids'] == {'count': 500, 'truncated': True}
            assert counts['seed_query_results'] == {'count': 1, 'truncated': False}
            assert data['result_statement']['evidence']['omitted_oversize'] == 2500
            assert listed_ids(data) == ID_BUDGET


def test_r2_c1_id_budget_fills_in_the_documented_order():
    """Memberships first, then seed_query_results, omitted_oversize, repeated, unavailable entity and relationship IDs.

    The lists are literals; a branch page with more than 2,000 seed ordinals is too slow to build here.
    """
    from smi_knowledge.graph.pages import budgeted

    lists = {'seed_query_results': [[n, f'result-{n}'] for n in range(2100)], 'omitted_oversize': ['o1', 'o2'],
             'repeated_entity_ids': ['r1'], 'unavailable_entity_ids': [f'e{n}' for n in range(600)],
             'unavailable_relationship_ids': ['x1']}
    kept, truncation = budgeted(lists, used=100)
    assert kept['seed_query_results'] == [[n, f'result-{n}'] for n in range(2000)]
    assert kept['omitted_oversize'] == ['o1', 'o2'] and kept['repeated_entity_ids'] == ['r1']
    assert kept['unavailable_entity_ids'] == [f'e{n}' for n in range(397)]
    assert kept['unavailable_relationship_ids'] == []
    assert truncation == {'seed_query_results': {'count': 2100, 'truncated': True}, 'omitted_oversize': {'count': 2, 'truncated': False},
                          'repeated_entity_ids': {'count': 1, 'truncated': False},
                          'unavailable_entity_ids': {'count': 600, 'truncated': True},
                          'unavailable_relationship_ids': {'count': 1, 'truncated': True}}
    assert 100 + sum(len(ids) for ids in kept.values()) == ID_BUDGET


# S17-R1-C6: the data model states the real number of installed tables and has one dictionary row for each ------------


def test_c6_data_model_count_and_dictionary_match_installed_tables():
    import re
    import shutil
    import subprocess

    git = shutil.which('git')
    assert git
    paths = subprocess.run([git, 'ls-files', 'src/*.sql', 'src/**/*.sql'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    assert paths
    installed = {name.lower() for path in paths
                 for name in re.findall(r'CREATE TABLE(?: IF NOT EXISTS)?\s+([A-Za-z_][A-Za-z0-9_]*)', (ROOT / path).read_text(), re.I)}
    assert len(installed) == 114 and {'knowledge_query_pages', 'runtime_instances', 'runtime_component_states',
                                     'runtime_maintenance_runs', 'knowledge_graph_pages', 'knowledge_graph_seed_pages'} <= installed
    model = (ROOT / 'docs/data-model.md').read_text()
    assert f'all {len(installed)} installed tables' in model
    dictionary = model[model.index('## Table dictionary'):]
    rows_by_section = {}
    for section in re.split(r'^### ', dictionary, flags=re.M)[1:]:
        heading = section.splitlines()[0]
        names = re.findall(r'^\| `([a-z0-9_]+)` \|', section, re.M)
        count = re.search(r' — (\d+) tables?$', heading)
        if count:
            assert int(count[1]) == len(names), heading
        rows_by_section[heading] = names
    listed = [name for names in rows_by_section.values() for name in names]
    assert sorted(listed) == sorted(installed) and len(listed) == len(set(listed))
