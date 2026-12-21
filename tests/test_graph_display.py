"""S18 AC12 display with real owner output (E48 every visible leaf, E124 catalog entity, attribute state, producer, direction).

Every value comes from the real graph owner (``KnowledgeGraph.page`` and ``KnowledgeGraph.header``) and the real GC1 route. The
bundled display function (``graphDisplay`` of ``graph-display.mjs``) shows each value in EN and KO
(``tests/client/graph-display-values.mjs``). The F1 fixture of ``test_graph_pages`` gets three more real owner facts through the
canonical writer: a ``display_name`` field that the source did not return (with a reason), a metric field that is not available
and one metric, and one observation whose coverage declares an unavailable field.

The database CHECK of ``field_assertions.state`` admits only ``observed``, ``not_returned``, ``unavailable`` and ``removed``, so
the non-observed attribute of E124 is ``display_name:not_returned`` (the contract row names ``display_name:unknown``).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import uuid
from pathlib import Path

from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import FieldCandidate, MetricCandidate
from smi_knowledge.graph import GraphScope, GraphTraversal
from smi_review import ReviewApp
from smi_review.graph_routes import GC1_REASONS

from decisions_support import Api
from test_graph_owner_s18 import tamper_scope
from test_graph_pages import BASE, F1, HUMAN, WORKER

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'

# The owner code sets, from the owner text (C8.6): each graph code map must equal its set.
OWNER_SETS = {
    'graph.status.': {'ok', 'empty', 'root_unavailable', 'restart_required', 'stored_state_unreadable'},
    'graph.headerStatus.': {'ok', 'stored_state_unreadable'},
    'graph.commandStatus.': {'saved', 'duplicate'},
    'graph.reason.': set(GC1_REASONS),
    'graph.kind.': {'account', 'content', 'brand', 'product'},
    'graph.labelBasis.': {'observed', 'human'},
    'graph.basis.': {'observed', 'derived', 'human'},
    'graph.predicate.': {'author_account', 'brand_mention', 'product_mention', 'catalog_brand'},
    'graph.direction.': {'both', 'outgoing', 'incoming'},
    'graph.producer.': {'human', 'automation'},
    'graph.withheld.': {'withheld', 'expired', 'invalid_metadata', 'unavailable', 'restricted'},
}


def owner_literals(path: str, pattern: str) -> set[str]:
    return set(re.findall(pattern, (ROOT / path).read_text(encoding='utf-8')))


def _show(tmp_path: Path, values: dict) -> dict:
    path = tmp_path / 'values.json'
    path.write_text(json.dumps({'values': values}, default=str), encoding='utf-8')
    process = subprocess.run([NODE, str(ROOT / 'tests/client/graph-display-values.mjs'), str(path)], capture_output=True, text=True,
                             timeout=120, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout.strip().splitlines()[-1].removeprefix('REPORT '))


def richer_f1(stack, monkeypatch):
    """F1 with a non-observed display name (and its reason), a metric, an unavailable metric field and declared coverage."""
    apply = CanonicalWriter.apply

    def extended(self, observation_id, batch, mapper, **kwargs):
        accounts = [key for key in batch.entities if key.kind == 'account']
        contents = [key for key in batch.entities if key.kind == 'content']
        fields = batch.fields + tuple(FieldCandidate(key, 'display_name', 'not_returned', None, '$.name', 'missing_stable_id') for key in accounts)
        fields += tuple(FieldCandidate(key, 'metric:likes', 'unavailable', None, '$.likes', 'invalid_source_value') for key in contents)
        metrics = batch.metrics + tuple(MetricCandidate(key, 'test.views.v1', 'views', 12, '12', 'exact', 'count', BASE, '$.views')
                                        for key in contents)
        return apply(self, observation_id, type(batch)(batch.entities, fields, metrics, unresolved=batch.unresolved), mapper, **kwargs)

    monkeypatch.setattr(CanonicalWriter, 'apply', extended)
    f1 = F1(stack, search=False)
    f1.builder.post([('post-4', 'author-1', 'Aster')], minutes=30, handles={'author-1': 'alpha-handle'},
                    coverage={'unavailable_fields': ['biography']})
    f1.search_id = f1.graph.search(GraphScope(), HUMAN, request_id='e48')['search_id']
    return f1


def real_values(stack, monkeypatch):
    f1 = richer_f1(stack, monkeypatch)
    observations = tuple(sorted(f1.observations))
    every = GraphTraversal(max_hops=3, node_limit=100, kinds=('account', 'content', 'brand', 'product'), platforms=('test',),
                           namespaces=('public',), predicates=('author_account', 'brand_mention', 'product_mention', 'catalog_brand'),
                           bases=('observed', 'derived', 'human'), observation_ids=observations)
    pages = [f1.page(), f1.page(root_id=f1.ids['C1'], traversal=GraphTraversal(max_hops=3)), f1.page(root_id=f1.ids['C1'], traversal=every),
             f1.page(root_id=f1.ids['B'], traversal=GraphTraversal(direction='incoming'))]
    automation = f1.graph.save(GraphScope(text='Aster', kinds=('account',), platforms=('test',), namespaces=('public',),
                                          captured_from='2026-01-01T00:00:00+00:00', captured_to='2027-01-01T00:00:00+00:00'),
                               WORKER, request_id='e124')['search_id']
    broken = f1.graph.save(GraphScope(text='x'), HUMAN, request_id='e48-broken')['search_id']
    tamper_scope(f1.db, broken, '{"text": 1}')
    headers = [f1.graph.header(f1.search_id, HUMAN), f1.graph.header(automation, HUMAN), f1.graph.header(broken, HUMAN)]
    app = Api(ReviewApp(stack[0], actor_id='local-marketer'))
    request_id = str(uuid.uuid4())
    commands = [app.post('/graph/searches', {'request_id': request_id, 'payload': {}})[1]['data'] for _ in range(2)]
    nodes = [node for page in pages for node in page['nodes']]
    relationships = [edge for page in pages for edge in page['relationships']]
    return f1, {'page': pages, 'entity': nodes, 'relationship': relationships, 'header': headers, 'command': commands,
                'error': [{'reason': reason} for reason in GC1_REASONS]}


def paths(value, path=(), empty=None):
    """The leaf key paths of a JSON value; a list item adds `[]` and a membership key `*`. An empty list or object adds its path
    to `empty` (a set), because its items have no leaf."""
    if isinstance(value, (dict, list)):
        if not value and empty is not None:
            empty.add('.'.join(path))
        items = value.items() if isinstance(value, dict) else (('[]', item) for item in value)
        for key, item in items:
            yield from paths(item, (*path, '*' if path and path[-1] == 'memberships' else key), empty)
    else:
        if value is None and empty is not None:
            empty.add('.'.join(path))
        yield '.'.join(path)


def covered(leaf: str, found: set[str], empty: set[str]) -> bool:
    """A schema leaf is covered when the values hold it, or hold its list or object empty."""
    parts = leaf.split('.')
    return leaf in found or any('.'.join(parts[:index]) in empty for index in range(1, len(parts)))


def test_e48_every_visible_leaf_of_real_pr_gr1_and_gc1_values_is_a_schema_leaf_and_shows_as_text(stack, monkeypatch, tmp_path):
    f1, values = real_values(stack, monkeypatch)
    values = json.loads(json.dumps(values, default=str))
    report = _show(tmp_path, values)
    for root in ('page', 'entity', 'relationship', 'header', 'command'):
        empty: set[str] = set()
        found = {path for value in values[root] for path in paths(value, empty=empty)}
        schema = set(report['schema'][root])
        # A null record (for example `seed_truncation` of a branch page) is a path above schema leaves.
        records = {path for path in found if any(leaf.startswith(path + '.') for leaf in schema)}
        assert found - schema - records == set(), (root, sorted(found - schema - records))
        assert {path for path in empty if not any(leaf.startswith(path + '.') or leaf == path for leaf in schema)} == set(), root
        assert sorted(leaf for leaf in schema if not covered(leaf, found, empty)) == [], root
    # Every optional part is set: source and catalog entities, derived and human edges, a non-observed attribute, a metric,
    # declared coverage and an automation producer (E48).
    entity_leaves = set(report['visited']['entity']['leaves'])
    assert {'identity.platform', 'identity.reference_id', 'attributes.[].reason', 'metrics.[].precision', 'catalogs.[].reference.brand_id',
            'support.[].coverage.unavailable_fields.[]', 'unknowns.[]', 'label_assertion_id'} <= entity_leaves
    relationship_codes = set(report['visited']['relationship']['codes'])
    assert {'interpretation.value.interpretation', 'interpretation.state', 'predicate', 'basis'} <= relationship_codes
    assert {edge['basis'] for edge in values['relationship']} == {'observed', 'derived', 'human'}
    codes = {code for locale in ('en', 'ko') for root in report[locale] for item in report[locale][root] for code in item['codes']}
    for locale in ('en', 'ko'):
        for root, items in report[locale].items():
            for _value, item in zip(values[root], items, strict=True):
                text = item['text']
                assert '{' not in text and '"' not in text, (locale, root, text[:200])
                for code in item['codes']:
                    if code in ORDINARY_WORDS:
                        continue
                    match = re.search(rf'(?<![\w.-]){re.escape(code)}(?![\w.-])', text)
                    assert not match, (locale, root, code, match and text[max(0, match.start() - 80):match.end() + 40])
    assert codes, 'the values hold codes'
    del f1


# Source field names that are also ordinary words of their own catalog text ("Account biography" for `biography`). Each other code
# must not show as a word in any text.
ORDINARY_WORDS = {'biography', 'profile', 'followers', 'fees', 'availability', 'media', 'sales', 'creator', 'caption', 'url', 'views',
                  'likes', 'comments', 'shares', 'saves', 'handle', 'nickname', 'following'}


# The coded fields that the owner may write as null (S18-GF3): the reason of an attribute assertion (`field_assertions.reason` is
# nullable) and the GC1 error reason. `NULLABLE_CODES` of tests/client/graph-display.test.mjs has the same paths.
NULLABLE_CODES = {'page': {'nodes.[].attributes.[].reason'}, 'entity': {'attributes.[].reason'}, 'relationship': set(), 'header': set(),
                  'command': set()}


def test_gf3_real_owner_output_holds_null_only_in_the_nullable_coded_fields(stack, monkeypatch, tmp_path):
    _, values = real_values(stack, monkeypatch)
    values = json.loads(json.dumps(values, default=str))
    report = _show(tmp_path, values)
    nulls = {root: set(report['visited'][root]['nulls']) for root in NULLABLE_CODES}
    for root, allowed in NULLABLE_CODES.items():
        assert nulls[root] <= allowed, (root, sorted(nulls[root] - allowed))
    # The real output holds a null attribute reason, so the nullable list is not empty for a wrong reason.
    assert nulls['entity'] == {'attributes.[].reason'}
    # Each coded field that holds a string in the real output and is not nullable shows its text, never graph.value.none.
    assert report['visited']['relationship']['codes'] and 'basis' in report['visited']['relationship']['codes']


def test_e124_catalog_entity_non_observed_attribute_automation_producer_and_incoming_direction(stack, monkeypatch, tmp_path):
    _, values = real_values(stack, monkeypatch)
    catalog = next(node for node in values['entity'] if 'reference_id' in node['identity'])
    account = next(node for node in values['entity'] if node['identity'].get('kind') == 'account' and node['unknowns'])
    assert 'display_name:not_returned' in account['unknowns']
    incoming = next(page for page in values['page'] if page['traversal'] and page['traversal']['direction'] == 'incoming')
    report = _show(tmp_path, {'entity': [catalog, account], 'header': [values['header'][1]], 'page': [incoming]})
    en, ko = report['en'], report['ko']
    assert f'Kind: Product; Reference ID: {catalog["identity"]["reference_id"]}' in en['entity'][0]['text'] or \
        f'Kind: Brand; Reference ID: {catalog["identity"]["reference_id"]}' in en['entity'][0]['text']
    assert 'Display name: the source did not return it' in en['entity'][1]['text']
    assert '표시 이름: 출처가 반환하지 않음' in ko['entity'][1]['text']
    assert 'Kind: an automated process' in en['header'][0]['text'] and '자동화' in ko['header'][0]['text']
    assert 'Direction: Incoming' in en['page'][0]['text'] and '들어오는 방향' in ko['page'][0]['text']
    for locale in (en, ko):
        for item in (*locale['entity'], *locale['header'], *locale['page']):
            for code in ('display_name', 'not_returned', 'automation', 'incoming', 'product', 'brand'):
                assert not re.search(rf'(?<![\w.-]){code}(?![\w.-])', item['text']), code


def test_e46_each_graph_code_map_equals_its_owner_set(tmp_path):
    report = _show(tmp_path, {'error': [{'reason': reason} for reason in GC1_REASONS]})
    for prefix, owner in OWNER_SETS.items():
        assert set(report['maps'][prefix]) == owner, prefix
    assert report['maps']['graph.reason.'] == list(GC1_REASONS)
    pages = (ROOT / 'src/smi_knowledge/graph/pages.py').read_text(encoding='utf-8')
    limitations = re.search(r"LIMITATIONS = \(([^)]*)\)", pages).group(1)
    assert set(report['maps']['graph.limitation.']) == set(re.findall(r"'([a-z_]+)'", limitations))
    assert set(report['maps']['graph.attributeState.']) == {'observed', 'not_returned', 'unavailable', 'removed'}
    schema = (ROOT / 'src/smi_ingestion/schema.sql').read_text(encoding='utf-8')
    assert "state IN ('observed', 'not_returned', 'unavailable', 'removed')" in schema
    assert set(report['maps']['graph.decision.']) == owner_literals('src/smi_knowledge/graph/pages.py', r"'decision': '([a-z_]+)'")
    assert set(report['maps']['graph.marketCoverage.']) == owner_literals('src/smi_knowledge/graph/pages.py', r"'market_coverage': '([a-z_]+)'")
    assert set(report['maps']['graph.sourceScope.']) == owner_literals('src/smi_knowledge/queries/selection.py', r"'scope': '([a-z_]+)'")
    store = (ROOT / 'src/smi_knowledge/queries/store.py').read_text(encoding='utf-8')
    member = store[store.index('def _unknowns('):store.index('class KnowledgeQueries')]
    assert set(report['maps']['graph.missing.']) == set(re.findall(r"unknowns\.append\('([a-z_]+)'\)", member))
    query = store[store.index("unknowns = ['not_complete_market_coverage'"):]
    query = query[:query.index('connection.execute(')]
    assert set(report['maps']['graph.uncertainty.']) == set(re.findall(r"'([a-z_]+)'", query)) - {'index_limited_members'}


# The unreadable text in EN and KO (the literal catalog values of `graph.code.unreadable`).
UNREADABLE_TEXT = {'en': 'This value cannot be read.', 'ko': '이 값을 읽을 수 없습니다.'}


def test_c8_real_owner_values_show_no_unreadable_text_also_for_a_brand_reference_without_specificity(stack, monkeypatch, tmp_path):
    """C8 (E90): a code is `required` only when the owner writes it in every shape of its record, so a readable owner value never
    shows the unreadable text. A brand catalog reference has no `specificity` (only a product has one)."""
    _, values = real_values(stack, monkeypatch)
    values = json.loads(json.dumps(values, default=str))
    brands = [item for node in values['entity'] if node['identity'].get('kind') == 'brand' for item in node.get('catalogs', [])]
    products = [item for node in values['entity'] if node['identity'].get('kind') == 'product' for item in node.get('catalogs', [])]
    assert brands and all('specificity' not in item['reference'] for item in brands)
    assert products and all('specificity' in item['reference'] for item in products)
    # The third header is the damaged one of E48 (`stored_state_unreadable`); it has its own state text.
    report = _show(tmp_path, {**values, 'header': values['header'][:2]})
    shown = 0
    for locale, unreadable in UNREADABLE_TEXT.items():
        for root, items in report[locale].items():
            for item in items:
                shown += 1
                assert unreadable not in item['text'], (locale, root, item['text'][:400])
    assert shown > 20
