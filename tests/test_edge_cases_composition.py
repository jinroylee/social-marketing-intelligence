"""H4 catalog class C2 (composition-order): explicit input, caps, bounds, partial sections and seeds."""

import uuid
from dataclasses import replace

import pytest

from edge_cases import composition, run_property
from edge_cases.metamorphic import assert_cap_after_filter, assert_never_adds
from smi_ingestion.contracts import RunLimits
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.retrieval.terms import contains, index_terms, normalize
from smi_knowledge.queries import QueryScope, derive_scope
from smi_review.configuration.settings import ConfigurationError, PilotConfig

ASTER = {'catalog_id': 'one', 'digest': 'd1',
         'document': {'brands': [{'id': 'aster', 'name': 'Aster', 'aliases': ['Aster']}], 'products': [], 'topics': []}}
T = (('one', 'brand', 'aster'),)
QUESTION = 'Aster skincare'


def product_controls(controls):
    return derive_scope(question=QUESTION, catalog_contexts=(ASTER,), controls=controls)


def drops_explicit_text(controls):
    """Wrong: the explicit control is dropped and the question is derived."""
    return derive_scope(question=QUESTION, catalog_contexts=(ASTER,))


# E9 (C2.1)

def explicit_restricts(compile_scope, explicit):
    assert compile_scope(QueryScope(text=explicit)) == QueryScope(text=explicit), explicit


def test_e9_explicit_text_is_kept():
    run_property(composition.explicit_with_derivable(), explicit_restricts, product_controls)


def test_e9_near_miss_dropped_text():
    with pytest.raises(AssertionError):
        run_property(composition.explicit_with_derivable(), explicit_restricts, drops_explicit_text)


@pytest.mark.parametrize('explicit', ['   ', '\x1c', '\x1f', '\x85', ' '])
def test_e9_fixed_whitespace_controls_kl7(explicit):
    scope = product_controls(QueryScope(text=explicit))
    assert scope.text == ''
    assert scope.derived_targets == T


# E10 (C2.2, word filter)

def product_terms(question):
    return derive_scope(question=question).logical_terms


def cap_then_filter_terms(question):
    """Wrong: the 64-term cap is applied before the filter."""
    fillers = set(composition.FILLER_RUNS)
    return tuple(run for run in sorted(set(question.split()))[:composition.TERM_CAP] if run not in fillers)


def filter_then_cap(terms, case):
    question, words = case
    tokens = sorted([*words, *composition.FILLER_RUNS])
    other = assert_cap_after_filter(terms(question), tokens, lambda run: run in words, composition.TERM_CAP)
    assert len(other) == 59, other


def test_e10_word_filter_precedes_term_cap():
    run_property(composition.capped_filtered_terms(), filter_then_cap, product_terms)


def test_e10_near_miss_cap_then_filter():
    with pytest.raises(AssertionError):
        run_property(composition.capped_filtered_terms(), filter_then_cap, cap_then_filter_terms)


def test_e10_fixed_instance_both_orders():
    words = tuple(f'w{number:03}abcdefgh' for number in range(70))
    question = ' '.join([*words, *composition.FILLER_RUNS])
    filter_then_cap(product_terms, (question, words))
    scope = derive_scope(question=question)
    assert {'derived_logical_terms_limited', 'derived_overlong_runs_omitted', 'insufficient_single_character_cjk'} <= set(scope.diagnostics)
    assert scope.selection_mode == 'literal'


# E12 (C2.3)

def scope_items(scope):
    return [*scope.derived_targets, *scope.logical_terms]


def product_brief(document, brief):
    return scope_items(derive_scope(human_brief=brief, catalog_contexts=(document,)))


def exclusion_adds_value(document, brief):
    """Wrong: an exclusion criterion adds its value as an interest."""
    items = product_brief(document, brief)
    return items + [normalize(c['value']) for c in brief['criteria'] if c['operator'] == 'exclude']


def exclusion_never_adds(compile_brief, case):
    document, brief, criterion = case
    assert_never_adds(compile_brief(document, brief), compile_brief(document, {**brief, 'criteria': [criterion]}))


def test_e12a_brief_exclusion_never_adds():
    run_property(composition.added_exclusion(), exclusion_never_adds, product_brief)


def test_e12a_near_miss_exclusion_adds():
    with pytest.raises(AssertionError):
        run_property(composition.added_exclusion(), exclusion_never_adds, exclusion_adds_value)


def bidirectional_contains(value, literal):
    """Wrong: the value can also be inside the literal."""
    return contains(value, literal) or normalize(value) in normalize(literal)


def extension_never_adds(matches, case):
    literal, suffix = case
    longer = normalize(literal) + suffix
    values = [literal, literal + suffix, 'x' + literal.upper() + suffix + 'y', longer + 'z', suffix, 'unrelated']
    assert_never_adds([v for v in values if matches(v, literal)], [v for v in values if matches(v, longer)])


def test_e12b_longer_literal_never_adds():
    run_property(composition.literal_extension(), extension_never_adds, contains)


def test_e12b_near_miss_bidirectional():
    with pytest.raises(AssertionError):
        run_property(composition.literal_extension(), extension_never_adds, bidirectional_contains)


@pytest.mark.parametrize(('value', 'literal', 'expected'), [
    ('café', 'cafe', False), ('café', 'café', True), ('가', 'ᄀ', False), ('가', '가', True)])
def test_e12_fixed_combining_suffixes_kl8(value, literal, expected):
    assert contains(value, literal) is expected


def test_e12_fixed_multi_word_alias_kl9():
    document = {'catalog_id': 'one', 'digest': 'd1', 'document': {'brands': [
        {'id': 'as', 'name': 'AS Brand', 'aliases': ['aster skin']}], 'products': [], 'topics': []}}
    brief = {'catalog_id': 'one', 'brand_id': None, 'product_ids': [], 'objective': 'aster skin',
             'original_input': 'aster skin', 'criteria': []}
    without = derive_scope(human_brief=brief, catalog_contexts=(document,))
    assert (without.derived_targets, without.logical_terms, without.selection_mode) == ((('one', 'brand', 'as'),), (), 'accounts')
    excluded = {**brief, 'criteria': [{'operator': 'exclude', 'kind': 'topic', 'value': 'skin'}]}
    with_criterion = derive_scope(human_brief=excluded, catalog_contexts=(document,))
    assert (with_criterion.derived_targets, with_criterion.logical_terms, with_criterion.selection_mode) == ((), ('aster',), 'accounts')


# E13 and E16 (C2.4, C2.7)

def product_limit_scope(limit):
    return QueryScope(limit=limit)


def clamps_limit(limit):
    """Wrong: an out-of-range limit is clamped into 1-100 and not refused."""
    return QueryScope(limit=min(max(int(limit), 1), 100))


def limit_bound(build, limit):
    accepted = type(limit) is int and 1 <= limit <= 100
    try:
        scope = build(limit)
    except EvidenceError as error:
        assert not accepted, limit
        assert error.code == 'invalid_knowledge_query_scope'
        return
    assert accepted, limit
    assert scope.limit == limit


def test_e13_limit_around_bound():
    run_property(composition.around_bound(), limit_bound, product_limit_scope)


def test_e13_near_miss_clamped_limit():
    with pytest.raises(AssertionError):
        run_property(composition.around_bound(), limit_bound, clamps_limit)


@pytest.mark.parametrize('limit', composition.LIMIT_VALUES)
def test_e13_fixed_limits(limit):
    limit_bound(product_limit_scope, limit)


def test_e13_fixed_text_bound():
    assert QueryScope(text='x' * 500).text == 'x' * 500
    with pytest.raises(EvidenceError) as error:
        QueryScope(text='x' * 501)
    assert error.value.code == 'invalid_knowledge_query_scope'


def explicit_limit_read(build, limit):
    if type(limit) is int and 1 <= limit <= 100:
        assert product_controls(QueryScope(limit=limit)).limit == limit
    limit_bound(build, limit)


def test_e16_explicit_limit_is_read():
    run_property(composition.around_bound(), explicit_limit_read, product_limit_scope)


def test_e16_near_miss_clamped_limit():
    with pytest.raises(AssertionError):
        run_property(composition.around_bound(), explicit_limit_read, clamps_limit)


@pytest.mark.parametrize('limit', [1, 50, 99, 100])
def test_e16_fixed_limits_below_and_at_setting(limit):
    assert product_controls(QueryScope(limit=limit)).limit == limit


def test_e16_fixed_limit_above_setting_fails_before_derivation():
    with pytest.raises(EvidenceError) as error:
        product_controls(QueryScope(limit=101))
    assert error.value.code == 'invalid_knowledge_query_scope'


# E14 (C2.5)

def product_offline_limits(section):
    return PilotConfig.from_document({'version': 1, 'offline': {'limits': section}}).limits


def widens_absent(section):
    """Wrong: an absent field takes the largest bound, not its default."""
    return RunLimits(**{key: section.get(key, 2**63 - 1) for key in composition.RUN_LIMIT_DEFAULTS})


def not_widened(load, section):
    limits = load(section)
    for key, default in composition.RUN_LIMIT_DEFAULTS.items():
        assert getattr(limits, key) == section.get(key, default), (key, section)


def test_e14_partial_section_keeps_defaults():
    run_property(composition.partial_sections(), not_widened, product_offline_limits)


def test_e14_near_miss_widened():
    with pytest.raises(AssertionError):
        run_property(composition.partial_sections(), not_widened, widens_absent)


@pytest.mark.parametrize('key', sorted(composition.RUN_LIMIT_DEFAULTS))
def test_e14_fixed_zero_bound(key):
    with pytest.raises(ConfigurationError) as error:
        product_offline_limits({key: 0})
    assert (error.value.code, error.value.prerequisite) == ('invalid_bound', 'offline.limits.' + key)


def test_e14_fixed_manifest_defaults_kl10():
    config = PilotConfig.from_document({'version': 1, 'offline': {'manifest': 'm.json', 'limits': {'max_requests': 5}}})
    assert config.limits == RunLimits(5, 10, 100, 1048576)
    assert config.offline_route is not None
    assert config.offline_route.limits == RunLimits(5, 10, 10, 1048576)


# E15 (C2.6)

def derives_over_seeds(controls):
    """Wrong: the question is derived although a seed control is set."""
    derived = derive_scope(question=QUESTION, catalog_contexts=(ASTER,))
    return replace(derived, continuation=controls.continuation)


def seed_is_literal(compile_scope, arguments):
    controls = QueryScope(**arguments)
    assert compile_scope(controls) == controls, arguments


def test_e15_seed_controls_stay_literal():
    run_property(composition.seed_controls(), seed_is_literal, product_controls)


def test_e15_near_miss_derives_over_seeds():
    with pytest.raises(AssertionError):
        run_property(composition.seed_controls(), seed_is_literal, derives_over_seeds)


@pytest.mark.parametrize('arguments', [{'logical_terms': ('zzz',)}, {'derived_targets': (('x', 'brand', 'y'),)},
                                       {'continuation': str(uuid.UUID(int=1))}, {'text': 'zzz'}])
def test_e15_fixed_seeds(arguments):
    seed_is_literal(product_controls, arguments)


def test_e15_fixed_control_derives():
    scope = product_controls(QueryScope())
    assert scope.derived_targets == T
    assert scope.compiler_version == 'human-literal-scope-v4'


# E17 (C2.8)

def first_half_only(values):
    """Wrong: only the first 512 values are read, and the cap is not disclosed."""
    terms, _ = index_terms(values[:512])
    return terms, False


def target_behind_cap(index, case):
    values, reached = case
    terms, limited = index(values)
    assert terms, 'no terms'
    assert ('w:target' in terms) == reached, (len(values), reached)
    assert limited is (not reached), (len(values), limited)


def test_e17_target_behind_value_cap():
    run_property(composition.cap_overflow(), target_behind_cap, index_terms)


def test_e17_near_miss_first_half():
    with pytest.raises(AssertionError):
        run_property(composition.cap_overflow(), target_behind_cap, first_half_only)


@pytest.mark.parametrize(('count', 'reached'), [(1023, True), (1024, False)])
def test_e17_fixed_cap_boundary(count, reached):
    target_behind_cap(index_terms, (['x'] * count + ['target'], reached))


def test_e17_fixed_none_values_and_overlong_run():
    terms, limited = index_terms([None] * 1024 + ['target'])
    assert 'w:target' in terms
    assert limited is False
    assert index_terms(['y' * 300, 'target']) == (['w:target'], True)
