"""Script-aware alias edges retain exact support and immutable old scopes."""

from dataclasses import replace

import pytest

from smi_knowledge import Catalog, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.queries import derive_scope
from support.retrieval import RetrievalFixture
from test_assistant import configured
from test_publications import HUMAN, WORKER


def context(name='Aster', aliases=('アスター', '123', '別')):
    document = {'catalog_id': 'r3', 'version': 'v1', 'brands': [
        {'id': 'aster', 'name': name, 'aliases': list(aliases)},
        {'id': 'rival', 'name': 'RivalCo', 'aliases': []}], 'products': [], 'topics': []}
    catalog = Catalog.from_document(document)
    return {'catalog_id': 'r3', 'digest': catalog.digest, 'document': document}


@pytest.mark.parametrize('question', ['Asterの新作', 'Asterが人気', 'Aster는', '쿠션Aster', '123の新作', '쿠션123'])
def test_attached_latin_and_digit_aliases_keep_targets_without_residue(question):
    scope = derive_scope(question=question, catalog_contexts=(context(),))
    assert scope.derived_targets == (('r3', 'brand', 'aster'),)
    assert not {'aster', '123'}.intersection(scope.logical_terms)


def test_attached_catalog_exclusion_masks_alias_and_retains_independent_prose():
    brief = {'catalog_id': 'r3', 'objective': 'launch', 'original_input': 'RivalCoを除くskincare',
             'criteria': [{'kind': 'brand_mention', 'operator': 'exclude', 'value': 'rival'}]}
    attached = derive_scope(human_brief=brief, catalog_contexts=(context(),))
    spaced = derive_scope(human_brief={**brief, 'original_input': 'RivalCo を除くskincare'}, catalog_contexts=(context(),))
    assert attached.logical_terms == spaced.logical_terms == ('launch', 'skincare', 'を除く')
    assert attached.derived_targets == ()


@pytest.mark.parametrize(('alias', 'word'), [('Café', 'caféine'), ('Café', 'décafé'), ('Élan', 'préélan'), ('Élan', 'élanisme')])
def test_accented_alias_edges_cannot_invent_targets_or_fragments(alias, word):
    scope = derive_scope(question=word, catalog_contexts=(context(alias, ()),))
    assert scope.derived_targets == () and scope.logical_terms == (word,)


def test_resolved_accented_exclusion_preserves_longer_independent_word():
    ctx = context('Café', ())
    ctx['document']['brands'][0]['id'] = 'cafe-brand'
    ctx['digest'] = Catalog.from_document(ctx['document']).digest
    scope = derive_scope(human_brief={'catalog_id': 'r3', 'objective': 'caféine skincare',
        'criteria': [{'kind': 'brand_mention', 'operator': 'exclude', 'value': 'cafe-brand'}]}, catalog_contexts=(ctx,))
    assert scope.derived_targets == () and scope.logical_terms == ('caféine', 'skincare')


def test_spaced_fragment_cjk_and_ambiguous_alias_controls():
    ctx = context()
    for question in ('Aster 人気', 'アスターの新作', '別'):
        assert derive_scope(question=question, catalog_contexts=(ctx,)).derived_targets == (('r3', 'brand', 'aster'),)
    assert derive_scope(question='Aster asterisk', catalog_contexts=(ctx,)).logical_terms == ('asterisk',)
    assert derive_scope(question='別物', catalog_contexts=(ctx,)).derived_targets == ()
    assert derive_scope(question='한', catalog_contexts=(ctx,)).selection_mode == 'insufficient'
    ctx['document']['brands'][1]['aliases'] = ['Aster']
    ctx['digest'] = Catalog.from_document(ctx['document']).digest
    assert derive_scope(question='Aster', catalog_contexts=(ctx,)).derived_targets == (('r3', 'brand', 'aster'), ('r3', 'brand', 'rival'))


@pytest.mark.parametrize(('alias', 'question'), [('星Café', '星caféine'), ('Élan星', 'préélan星')])
def test_mixed_alias_checks_non_cjk_edges_independently(alias, question):
    assert derive_scope(question=question, catalog_contexts=(context(alias, ()),)).derived_targets == ()


def test_attached_question_returns_same_old_selected_kana_support_as_spaced(stack):
    knowledge = KnowledgeStore(stack[0])
    knowledge.migrate()
    ctx = context()
    knowledge.register_catalog(Catalog.from_document(ctx['document']), HUMAN)
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    old, _, _ = data.batch(['アスター 限定'], catalog_ids=('r3',))
    data.batch(['unrelated'] * 3)
    query = KnowledgeQueries(stack[0])
    spaced = query.search(derive_scope(question='Aster 人気', catalog_contexts=(ctx,)), HUMAN, request_id='spaced')
    attached = query.search(derive_scope(question='Asterが人気', catalog_contexts=(ctx,)), HUMAN, request_id='attached')
    assert [m['observation_id'] for m in spaced['manifest']] == [old[0].id]
    assert attached['manifest'] == spaced['manifest']


def test_cafe_catalog_cannot_retrieve_ine_only_publication(stack):
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    data.batch(['ine'])
    ctx = context('Café', ())
    KnowledgeStore(stack[0]).register_catalog(Catalog.from_document(ctx['document']), HUMAN)
    query = KnowledgeQueries(stack[0])
    assert query.search(derive_scope(question='caféine'), HUMAN, request_id='no-context')['manifest'] == []
    assert query.search(derive_scope(question='caféine', catalog_contexts=(ctx,)), HUMAN, request_id='catalog')['manifest'] == []


def test_v3_query_answer_and_cursor_retries_remain_pinned_after_v4(stack, monkeypatch):
    import smi_knowledge.queries as compiler
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    data.batch(['skincare', 'skincare'])
    old = replace(derive_scope(question='skincare', controls=QueryScope(limit=20)), compiler_version='human-literal-scope-v3')
    query = KnowledgeQueries(stack[0])
    saved = query.search(old, HUMAN, request_id='v3-query')
    bounded = replace(old, scan_bound=1)
    page = query.search(bounded, HUMAN, request_id='v3-page')
    continuation = replace(bounded, continuation=page['coverage']['continuation'])
    next_page = query.search(continuation, HUMAN, request_id='v3-next')
    assistant, _, model = configured(stack[0])
    with monkeypatch.context() as patch:
        patch.setattr(compiler, 'derive_scope', lambda **kwargs: old)
        answer = assistant.ask('skincare', HUMAN, request_id='v3-answer')
    KnowledgeStore(stack[0]).register_catalog(Catalog.from_document(context()['document']), HUMAN)
    data.batch(['skincare newer'])
    with monkeypatch.context() as patch:
        patch.setattr(compiler, 'derive_scope', lambda **kwargs: pytest.fail('old request recompiled'))
        assert assistant.ask('skincare', HUMAN, request_id='v3-answer')['knowledge_query'] == answer['knowledge_query']
    assert len(model.calls) == 1
    assert query.search(old, HUMAN, request_id='v3-query') == saved
    assert query.search(continuation, HUMAN, request_id='v3-next') == next_page
    assert next_page['scope']['compiler_version'] == 'human-literal-scope-v3'
    fresh = assistant.ask('skincare', HUMAN, request_id='v4-answer')
    assert fresh['knowledge_query']['scope']['compiler_version'] == 'human-literal-scope-v4'
    assert old.matching_profile == fresh['knowledge_query']['scope']['matching_profile']
