"""Round-two retrieval corrections through pure compilation and public owners."""

from dataclasses import asdict, replace
from pathlib import Path

import pytest

from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, MetricCandidate, NormalizedBatch
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import Catalog, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.graph import GraphScope, KnowledgeGraph
from smi_knowledge.queries import derive_scope
from support.retrieval import RetrievalFixture
from test_assistant import configured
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
    ctx = {'catalog_id': catalog.catalog_id, 'digest': catalog.digest, 'document': catalog.document}
    scope = derive_scope(human_brief={'catalog_id': catalog.catalog_id, 'brand_id': 'tirtir',
        'objective': 'TIRTIR cushion creators, but not Hero Cushion',
        'criteria': [{'kind': 'product_mention', 'operator': 'exclude', 'value': 'aprilskin-hero-cushion'}]}, catalog_contexts=(ctx,))
    assert (catalog.catalog_id, 'brand', 'tirtir') in scope.derived_targets
    assert (catalog.catalog_id, 'product', 'aprilskin-hero-cushion') not in scope.derived_targets
    assert (catalog.catalog_id, 'topic', 'cushion-foundation') in scope.derived_targets
    assert scope.logical_terms == ()


def test_graph_non_alias_seed_keeps_full_compilation_and_literal_entity_filter(stack):
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    data.batch(['skincare only', 'routine only', 'unrelated'])
    graph = KnowledgeGraph(stack[0])
    graph.migrate()
    result = graph.search(GraphScope(text='skincare routine'), HUMAN, request_id='multiword')
    query = KnowledgeQueries(stack[0]).read(result['query_result_id'], HUMAN)
    assert query['scope']['logical_terms'] == ['routine', 'skincare']
    assert query['scope']['compiler_version']
    assert query['scope']['catalog_contexts'] == []
    assert len(query['manifest']) == 2
    assert result['entities'] == []
