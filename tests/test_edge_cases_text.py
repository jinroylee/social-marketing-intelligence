"""H4 catalog class C1 (text-unicode): generated and fixed examples against normalization and scope compilation."""

import unicodedata
from types import SimpleNamespace

import pytest

from edge_cases import run_property, text
from smi_ingestion.retrieval.terms import contains, normalize, runs
from smi_knowledge.queries import QueryScope, derive_scope

ASTER = {'catalog_id': 'one', 'digest': 'd1',
         'document': {'brands': [{'id': 'aster', 'name': 'Aster', 'aliases': ['Aster']}], 'products': [], 'topics': []}}
T = (('one', 'brand', 'aster'),)
GENERIC = 'generic_question_without_literal_interests'
SINGLE_CJK = 'insufficient_single_character_cjk'


def product_targets(question):
    return derive_scope(question=question, catalog_contexts=(ASTER,)).derived_targets


def space_split_targets(question):
    """Wrong: match the alias only as a whole space-separated word."""
    return T if 'aster' in question.casefold().split() else ()


def substring_targets(question):
    """Wrong: match the alias as a substring of any word."""
    return T if 'aster' in normalize(question) else ()


def casefold_only(value):
    """Wrong: casefold without Unicode normalization."""
    return value.casefold()


def nfc_casefold(value):
    """Wrong: NFC in place of NFKC."""
    return unicodedata.normalize('NFC', value).casefold()


def nfkc_lower(value):
    """Wrong: lower-casing in place of casefold."""
    return unicodedata.normalize('NFKC', value).lower()


def product_mode(question):
    return derive_scope(question=question).selection_mode


def no_cjk_guard_mode(question):
    """Wrong: a single CJK run is a literal interest, without the one-character safeguard."""
    return 'literal' if runs(question) else 'browse'


def product_scope(question):
    return derive_scope(question=question)


def space_split_scope(question):
    """Wrong: every space-separated piece of text is a logical term."""
    terms = tuple(question.split())
    return SimpleNamespace(derived_targets=(), logical_terms=terms, selection_mode='literal' if terms else 'browse', diagnostics=(GENERIC,))


def brief(value):
    criteria = [] if value is None else [{'operator': 'exclude', 'kind': 'brand', 'value': value}]
    return {'catalog_id': 'one', 'brand_id': None, 'product_ids': [], 'objective': 'Aster skincare',
            'original_input': 'Aster skincare', 'criteria': criteria}


def product_brief_scope(value):
    return derive_scope(human_brief=brief(value), catalog_contexts=(ASTER,))


def ignores_exclusions(value):
    """Wrong: the exclusion criterion is not read, so the excluded brand stays a positive target."""
    return derive_scope(human_brief=brief(None), catalog_contexts=(ASTER,))


# E1 (C1.1)

def attached_target(targets, question):
    assert targets(question) == T, question


def test_e1_cjk_attached_latin_keeps_target():
    run_property(text.cjk_attached_latin(), attached_target, product_targets)


def test_e1_near_miss_space_split():
    with pytest.raises(AssertionError):
        run_property(text.cjk_attached_latin(), attached_target, space_split_targets)


@pytest.mark.parametrize('question', ['Aster는 좋아', 'Asterの新作', '新作Aster'])
def test_e1_fixed_attached_questions(question):
    assert product_targets(question) == T


@pytest.mark.parametrize(('question', 'terms'), [('Aster㎓', ('asterghz',)), ('Aster㉐', ('asterpte',))])
def test_e1_fixed_compatibility_characters_kl5(question, terms):
    scope = derive_scope(question=question, catalog_contexts=(ASTER,))
    assert scope.derived_targets == ()
    assert scope.logical_terms == terms


# E2 (C1.2)

def embedded_no_target(targets, word):
    assert targets(word) == (), word


def test_e2_embedded_latin_term_has_no_target():
    run_property(text.embedded_latin_term(), embedded_no_target, product_targets)


def test_e2_near_miss_substring():
    with pytest.raises(AssertionError):
        run_property(text.embedded_latin_term(), embedded_no_target, substring_targets)


def test_e2_fixed_both_directions():
    assert product_targets('asterisk sale') == ()
    reverse = {'catalog_id': 'one', 'digest': 'd1', 'document': {'brands': [
        {'id': 'asterisk-co', 'name': 'Asterisk Co', 'aliases': ['asterisk']}], 'products': [], 'topics': []}}
    assert derive_scope(question='aster', catalog_contexts=(reverse,)).derived_targets == ()
    renamed = {'catalog_id': 'one', 'digest': 'd1', 'document': {'brands': [
        {'id': 'aster', 'name': 'Aster', 'aliases': ['asterisk']}], 'products': [], 'topics': []}}
    assert derive_scope(question='aster', catalog_contexts=(renamed,)).derived_targets == T


# E3 (C1.3)

def same_normal_form(normal, pair):
    assert normal(pair[0]) == normal(pair[1]), pair


def test_e3_composed_and_decomposed_normalize_equal():
    run_property(text.composed_decomposed(), same_normal_form, normalize)


def test_e3_near_miss_casefold_only():
    with pytest.raises(AssertionError):
        run_property(text.composed_decomposed(), same_normal_form, casefold_only)


def test_e3_fixed_accents():
    assert normalize('Café') == 'café'
    assert normalize('Café') == 'café'
    assert contains('café', 'cafe') is False
    alias = {'catalog_id': 'one', 'digest': 'd1', 'document': {'brands': [
        {'id': 'cafe', 'name': 'Cafe', 'aliases': ['café']}], 'products': [], 'topics': []}}
    assert derive_scope(question='caféine', catalog_contexts=(alias,)).derived_targets == ()


# E4 (C1.4)

def test_e4_full_width_normalizes_to_ascii():
    run_property(text.width_forms(), same_normal_form, normalize)


def test_e4_near_miss_nfc():
    with pytest.raises(AssertionError):
        run_property(text.width_forms(), same_normal_form, nfc_casefold)


def test_e4_fixed_width_forms():
    assert normalize('ＡＳＴＥＲ') == 'aster'
    assert normalize('ｽｷﾝｹｱ') == 'スキンケア'
    assert product_targets('ＡＳＴＥＲ') == T


@pytest.mark.parametrize(('value', 'expected'), [('　', ' '), ('＀', '＀'), ('ﻠ', 'ل')])
def test_e4_fixed_rare_width_characters(value, expected):
    assert normalize(value) == expected


# E5 (C1.5)

def casefold_matches(normal, pair):
    assert normal(pair[0]) == pair[1], pair


def test_e5_casefold_specials():
    run_property(text.casefold_specials(), casefold_matches, normalize)


def test_e5_near_miss_lower():
    with pytest.raises(AssertionError):
        run_property(text.casefold_specials(), casefold_matches, nfkc_lower)


@pytest.mark.parametrize(('value', 'expected'), [('ß', 'ss'), ('ẞ', 'ss'), ('ς', 'σ'), ('ﬁ', 'fi'), ('İ', 'i̇')])
def test_e5_fixed_casefold_values(value, expected):
    assert normalize(value) == expected


def test_e5_fixed_contains():
    assert contains('straße', 'STRASSE') is True
    assert contains('İstanbul', 'istanbul') is False


# E6 (C1.6)

def single_cjk_insufficient(mode, character):
    assert mode(character) == 'insufficient', character


def test_e6_single_cjk_character_is_insufficient():
    run_property(text.single_cjk_and_particle(), single_cjk_insufficient, product_mode)


def test_e6_near_miss_without_guard():
    with pytest.raises(AssertionError):
        run_property(text.single_cjk_and_particle(), single_cjk_insufficient, no_cjk_guard_mode)


def test_e6_fixed_single_character_and_particle():
    single = derive_scope(question='가')
    assert single.selection_mode == 'insufficient'
    assert SINGLE_CJK in single.diagnostics
    particle = derive_scope(question='Aster는 좋아', catalog_contexts=(ASTER,))
    assert particle.derived_targets == T
    assert particle.logical_terms == ('좋아',)
    assert particle.diagnostics == (SINGLE_CJK,)
    assert particle.selection_mode == 'literal'


# E7 (C1.7)

def empty_like_browse(compile_scope, question):
    scope = compile_scope(question)
    assert (scope.derived_targets, scope.logical_terms, scope.selection_mode) == ((), (), 'browse'), question
    assert GENERIC in scope.diagnostics, question


def test_e7_empty_like_questions_browse():
    run_property(text.empty_like_text(), empty_like_browse, product_scope)


def test_e7_near_miss_space_split():
    with pytest.raises(AssertionError):
        run_property(text.empty_like_text(), empty_like_browse, space_split_scope)


def test_e7_fixed_empty_and_explicit_controls():
    empty_like_browse(product_scope, '')
    assert QueryScope(text='!!!').selection_mode == 'literal'
    assert QueryScope(text='   ').selection_mode == 'browse'


@pytest.mark.parametrize(('question', 'terms'), [('🈁', ('ココ',)), ('™', ('tm',)), ('ℹ️', ('i',)), ('Ⓜ️', ('m',)), ('1️⃣', ('1',))])
def test_e7_fixed_compatibility_emoji_kl6(question, terms):
    scope = derive_scope(question=question)
    assert scope.selection_mode == 'literal'
    assert scope.logical_terms == terms


@pytest.mark.parametrize('question', ['🈚', '🉐'])
def test_e7_fixed_single_cjk_emoji_kl6(question):
    scope = derive_scope(question=question)
    assert scope.selection_mode == 'insufficient'
    assert SINGLE_CJK in scope.diagnostics


@pytest.mark.parametrize('question', ['🌸', '❤️', '🇰🇷', '👍🏽', '👨‍👩‍👧'])
def test_e7_fixed_emoji_outside_generated_block(question):
    scope = derive_scope(question=question)
    assert scope.selection_mode == 'browse'
    assert scope.logical_terms == ()


@pytest.mark.parametrize('character', ['​', '᠎', '⁠', '﻿'])
def test_e7_fixed_format_characters(character):
    assert QueryScope(text=character).selection_mode == 'literal'
    assert derive_scope(question=character).selection_mode == 'browse'


# E8 (C1.8)

def exclusion_removes_target(compile_brief, value):
    scope = compile_brief(value)
    assert scope.derived_targets == (), value
    assert scope.logical_terms == ('skincare',), value


def test_e8_brief_exclusion_removes_target():
    run_property(text.negated_term(), exclusion_removes_target, product_brief_scope)


def test_e8_near_miss_ignores_exclusions():
    with pytest.raises(AssertionError):
        run_property(text.negated_term(), exclusion_removes_target, ignores_exclusions)


@pytest.mark.parametrize('value', ['Aster', 'ASTER', 'Ａｓｔｅｒ'])
def test_e8_fixed_exclusion_values(value):
    exclusion_removes_target(product_brief_scope, value)
    assert product_brief_scope(None).derived_targets == T
