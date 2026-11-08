"""Literal normalization/matching invariants, independent of database ordering."""

import pytest

from smi_ingestion.retrieval.terms import cjk, contains, index_terms, logical_hits, normalize, runs
from smi_knowledge.queries import QueryScope, derive_scope


def test_nfkc_casefold_script_boundaries_and_original_text():
    original = 'ＡＳＴＥＲ café cafe\u0301 😀スキンケア한국어abc'
    assert normalize(original) == 'aster café café 😀スキンケア한국어abc'
    assert runs(original) == ('aster', 'café', 'café', 'スキンケア한국어', 'abc')
    terms, limited = index_terms(original)
    assert {'w:aster', 'w:café', 'g:スキ', 'g:한국'} <= set(terms)
    assert not limited and len(terms) == len(set(terms))
    assert 'ＡＳＴＥＲ' in original and contains(original, 'ASTER')


@pytest.mark.parametrize(('query', 'value', 'expected'), [
    ('한국어', '한국 사람', False), ('한국어', '한국어', True),
    ('スキンケア', 'スキだけ', False), ('スキ', 'スキ', True),
    ('가가가', '가가', False), ('가가가', '가가가', True),
    ('가', '가', False), ('aster', 'asteraster', False),
])
def test_logical_runs_require_distinct_grams_and_single_field(query, value, expected):
    assert bool(logical_hits(value, (query,))) == expected
    assert len(logical_hits(value * 4, (query, query))) <= 1


def test_index_generation_reports_bounded_storage():
    terms, limited = index_terms(' '.join('term' + str(i) for i in range(5000)))
    assert len(terms) <= 4096 and limited
    assert index_terms('x' * 257) == ([], True)
    assert index_terms(['a ' * 32768, 'target'])[1] is True


def catalog(identifier='one'):
    return {'catalog_id': identifier, 'digest': 'digest-' + identifier, 'document': {'brands': [
        {'id': 'aster', 'name': 'Aster', 'aliases': ['ASTER', '별']}], 'products': [], 'topics': []}}


def test_compiler_keeps_typed_ambiguous_aliases_and_controls_without_inflation():
    scope = derive_scope(question='Which ＡＳＴＥＲ ASTER 별 skincare accounts?',
                         catalog_contexts=(catalog(), catalog('two')), controls=QueryScope(limit=20, scan_bound=17, platforms=('tiktok',)))
    assert scope.derived_targets == (('one', 'brand', 'aster'), ('two', 'brand', 'aster'))
    assert scope.logical_terms == ('skincare',)
    assert scope.limit == 20 and scope.scan_bound == 17 and scope.platforms == ('tiktok',)
    assert scope.context_digest() == derive_scope(question='Which ＡＳＴＥＲ ASTER 별 skincare accounts?',
        catalog_contexts=(catalog('two'), catalog()), controls=QueryScope(limit=20, scan_bound=17, platforms=('tiktok',))).context_digest()
    assert derive_scope(question='Which accounts are in our knowledge?').selection_mode == 'browse'
    assert derive_scope(question='가').selection_mode == 'insufficient'
    assert derive_scope(question='unfindable').selection_mode == 'literal'
    assert derive_scope(question='anything', controls=QueryScope(text='ＡＳＴＥＲ')).text == 'ＡＳＴＥＲ'
    with pytest.raises(Exception, match='exactly_one_scope_input'):
        derive_scope(question='x', human_brief={})


def test_brief_compiler_uses_human_positive_interests_only():
    brief = {'catalog_id': 'one', 'brand_id': 'aster', 'product_ids': [], 'objective': 'skincare',
             'original_input': 'competitor skincare', 'target_market': 'MODEL_GEOGRAPHY', 'context': {'audience': 'MODEL_AUDIENCE'},
             'criteria': [{'kind': 'brand', 'operator': 'exclude', 'value': 'competitor'},
                          {'kind': 'topic', 'operator': 'include', 'value': 'beauty'}]}
    scope = derive_scope(human_brief=brief, catalog_contexts=(catalog(),))
    assert scope.selection_mode == 'accounts'
    assert scope.logical_terms == ('beauty', 'skincare')
    assert scope.derived_targets == (('one', 'brand', 'aster'),)


def test_blank_controls_derive_without_literal_whitespace_and_modes_describe_actual_selection():
    scope = derive_scope(question='unfindable', controls=QueryScope(text=' \t '))
    assert scope.text == '' and scope.logical_terms == ('unfindable',) and scope.selection_mode == 'literal'
    assert QueryScope().selection_mode == 'browse'
    assert QueryScope(text='?!').selection_mode == 'literal'
    assert QueryScope(text='aster').legacy_document()['text'] == 'aster'
    assert derive_scope(question='Who is known?', controls=QueryScope(text='   ')).selection_mode == 'browse'


def test_unicode_script_extensions_use_cjk_grams_too():
    # Modern ranges are a fast path; Unicode-named archaic/compatibility letters
    # remain in the same pinned Han/Kana/Hangul matching contract.
    for character in ('\ua960', '\U0001b001', '\ufa11', '\u3005'):
        assert cjk(normalize(character))
    terms, limited = index_terms('\ua960\ua961\ua962')
    assert terms == ['g:ꥠꥡ', 'g:ꥡꥢ'] and not limited
