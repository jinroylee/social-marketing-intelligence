"""S11 selection policy: operator configuration (AC6), ordering rule (AC7) and policy digest (AC8)."""

from datetime import datetime, UTC
import json

from hypothesis import strategies as st
import pytest

from edge_cases import run_property
from edge_cases.metamorphic import assert_never_adds
from smi_ingestion.adapters import selection
from smi_ingestion.adapters.selection import Candidate
from smi_ingestion.evidence import EvidenceError
from smi_review.configuration.settings import ConfigurationError, PilotConfig
from smi_tasks.discovery import SelectionPolicy


POLICY = {'version': 'pilot-selection-1', 'method': 'bounded-recency-engagement-v1', 'recency_rule': 'published_at_desc',
          'recency_bucket_days': 1, 'engagement_rule': 'route_primary_metric_desc', 'trend_baseline': 'none',
          'unknown_disposition': 'after_known'}
POLICY_DIGEST = '886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a'


def at(text):
    return datetime.fromisoformat(text.replace('Z', '+00:00'))


def document(tmp_path, **offline):
    manifest = tmp_path / 'm.json'
    manifest.write_text('{}')
    return {'version': 1, 'offline': {'manifest': 'm.json', **offline}}


def load(tmp_path, doc):
    return PilotConfig.from_document(doc, base=tmp_path)


def test_ac6_selection_table_becomes_the_offline_route_policy(tmp_path):
    config = load(tmp_path, document(tmp_path, selection=dict(POLICY)))
    assert config.offline_route.selection == SelectionPolicy(**POLICY)
    assert config.offline_route.selection.document() == POLICY


def test_r7_without_selection_table_the_route_has_no_policy_and_the_digest_is_unchanged(tmp_path):
    without = load(tmp_path, document(tmp_path))
    assert without.offline_route.selection is None
    with_policy = load(tmp_path, document(tmp_path, selection=dict(POLICY)))
    assert with_policy.digest != without.digest


@pytest.mark.parametrize('days', [367, 0, -1, pytest.param(10 ** 4300, id='4301-digits'), True, 1.0, '1', None])
def test_r5_r24_bucket_days_outside_range_or_type(tmp_path, days):
    with pytest.raises(ConfigurationError) as error:
        load(tmp_path, document(tmp_path, selection={**POLICY, 'recency_bucket_days': days}))
    assert (error.value.code, error.value.prerequisite) == ('invalid_selection_policy', 'offline.selection')


@pytest.mark.parametrize('days', [1, 7, 366])
def test_bucket_days_inside_range_load(tmp_path, days):
    assert load(tmp_path, document(tmp_path, selection={**POLICY, 'recency_bucket_days': days})).offline_route.selection.recency_bucket_days == days


def test_r24_4301_digit_bucket_in_a_toml_file_keeps_the_installed_reader_error(tmp_path):
    (tmp_path / 'm.json').write_text('{}')
    path = tmp_path / 'pilot.toml'
    path.write_text('version = 1\n[offline]\nmanifest = "m.json"\n[offline.selection]\nrecency_bucket_days = ' + '9' * 4301 + '\n')
    with pytest.raises(ConfigurationError) as error:
        PilotConfig.load(path)
    assert error.value.code == 'configuration_unreadable'


@pytest.mark.parametrize('change', [
    {'unknown_disposition': 'exclude'}, {'unknown_disposition': 'AFTER_KNOWN'}, {'method': 'bounded-recency-engagement-v2'},
    {'recency_rule': 'published_at_asc'}, {'engagement_rule': 'any_metric_desc'}, {'trend_baseline': 'rolling-7d'},
    {'weight': 2}, {'version': ''}, {'version': 'x' * 101}, {'version': 'line\nbreak'}, {'version': 7},
])
def test_r25_closed_values_and_extra_keys_are_refused(tmp_path, change):
    with pytest.raises(ConfigurationError) as error:
        load(tmp_path, document(tmp_path, selection={**POLICY, **change}))
    assert error.value.code == 'invalid_selection_policy'


@pytest.mark.parametrize('missing', list(POLICY))
def test_r6_every_key_is_required_with_no_default(tmp_path, missing):
    with pytest.raises(ConfigurationError) as error:
        load(tmp_path, document(tmp_path, selection={k: v for k, v in POLICY.items() if k != missing}))
    assert error.value.code == 'invalid_selection_policy'


def test_r6_only_version_and_method_is_refused(tmp_path):
    with pytest.raises(ConfigurationError) as error:
        load(tmp_path, document(tmp_path, selection={'version': 'v', 'method': 'bounded-recency-engagement-v1'}))
    assert error.value.code == 'invalid_selection_policy'


def test_selection_table_must_be_a_table(tmp_path):
    with pytest.raises(ConfigurationError) as error:
        load(tmp_path, document(tmp_path, selection='after_known'))
    assert error.value.code == 'invalid_selection_policy'


@pytest.mark.parametrize('sources', [None, {}, {'capability_registry': 'source-capabilities-v1'}])
def test_r26_registry_key_is_optional(tmp_path, sources):
    doc = {'version': 1} if sources is None else {'version': 1, 'sources': sources}
    loaded = load(tmp_path, doc)
    baseline = load(tmp_path, {'version': 1})
    if sources == {'capability_registry': 'source-capabilities-v1'}:
        assert loaded.digest != baseline.digest
    else:
        assert loaded.digest == baseline.digest


@pytest.mark.parametrize('value', ['source-capabilities-v2', '', 1, True, 'SOURCE-CAPABILITIES-V1', 'source-capabilities-v1 '])
def test_r27_other_registry_versions_fail_at_load(tmp_path, value):
    with pytest.raises(ConfigurationError) as error:
        load(tmp_path, {'version': 1, 'sources': {'capability_registry': value}})
    assert (error.value.code, error.value.prerequisite) == ('capability_registry_mismatch', 'sources.capability_registry')


def test_r27_unknown_sources_key(tmp_path):
    with pytest.raises(ConfigurationError) as error:
        load(tmp_path, {'version': 1, 'sources': {'other': 'x'}})
    assert (error.value.code, error.value.prerequisite) == ('unknown_key', 'sources')


def test_r27_registry_mismatch_from_a_toml_file(tmp_path):
    path = tmp_path / 'pilot.toml'
    path.write_text('version = 1\n[sources]\ncapability_registry = "source-capabilities-v2"\n')
    with pytest.raises(ConfigurationError) as error:
        PilotConfig.load(path)
    assert error.value.code == 'capability_registry_mismatch'


def test_r28_another_configuration_error_keeps_its_installed_code(tmp_path):
    with pytest.raises(ConfigurationError) as error:
        load(tmp_path, {'version': 1, 'review': {'port': 'x'}, 'sources': {'capability_registry': 'source-capabilities-v2'}})
    assert (error.value.code, error.value.prerequisite) == ('invalid_bound', 'review.port')


def test_r63_policy_digest_literal():
    assert selection.policy_digest(POLICY) == POLICY_DIGEST
    assert selection.policy_digest({**POLICY, 'recency_bucket_days': 2}) != POLICY_DIGEST


def test_policy_validation_is_the_single_rule_for_both_owners():
    for bad in ({**POLICY, 'unknown_disposition': 'exclude'}, {**POLICY, 'extra': 1}, [], None):
        with pytest.raises(EvidenceError) as error:
            selection.validate_policy(bad)
        assert error.value.code == 'invalid_selection_policy'
    with pytest.raises(EvidenceError):
        SelectionPolicy(**{**POLICY, 'unknown_disposition': 'exclude'}).validate()


def candidate(position, published=None, views=None, matched=True):
    return Candidate(position, matched, at(published) if published else None, views)


def test_r12_engagement_breaks_a_bucket_tie():
    ranked = selection.rank([candidate(1, '2026-10-30T10:00:00Z', 50), candidate(2, '2026-10-30T09:00:00Z', 900)], POLICY)
    assert [item.source_position for item in ranked] == [2, 1]


def test_r13_source_position_breaks_full_ties_and_is_stable():
    items = [candidate(7, '2026-10-30T10:00:00Z', 50), candidate(2, '2026-10-30T09:00:00Z', 50)]
    orders = {tuple(item.source_position for item in selection.rank(list(items), POLICY)) for _ in range(10)}
    assert orders == {(2, 7)}


@pytest.mark.parametrize('days,expected,buckets', [(1, [1, 3], (20756, 20736)), (30, [3, 1], (691, 691)), (366, [3, 1], (56, 56))])
def test_r14_bucket_width_decides_between_recency_and_engagement(days, expected, buckets):
    policy = {**POLICY, 'recency_bucket_days': days}
    r1, r3 = candidate(1, '2026-10-30T10:00:00Z', 50), candidate(3, '2026-10-10T00:00:00Z', 5000)
    assert [item.source_position for item in selection.rank([r1, r3], policy)] == expected
    assert (selection.bucket(r1.published_at, days), selection.bucket(r3.published_at, days)) == buckets


def test_r15_unknown_inputs_follow_known_in_source_order():
    items = [candidate(4, '2026-10-30T11:00:00Z', None), candidate(7, None, None, matched=False),
             candidate(1, '2026-10-30T10:00:00Z', 50), candidate(3, '2026-10-10T00:00:00Z', 5000)]
    assert [item.source_position for item in selection.rank(items, POLICY)] == [1, 3, 4, 7]


def test_r89_unassessable_with_inputs_records_them_and_still_follows_known():
    item = candidate(9, '2026-10-30T12:00:00Z', 7, matched=False)
    inputs = selection.rank_inputs(item, POLICY, 'synthetic.views.v1')
    assert inputs == {'published_at': '2026-10-30T12:00:00+00:00', 'recency_bucket': 20756,
                      'engagement': {'metric': 'synthetic.views.v1', 'value': 7}, 'trend': 'unknown_no_supported_baseline',
                      'unknowns': []}
    assert [i.source_position for i in selection.rank([item, candidate(2, '2026-10-01T00:00:00Z', 1)], POLICY)] == [2, 9]


@pytest.mark.parametrize('value', [True, False, -5, '900', 1e3, 900.0, None, [900], {'views': 900}])
def test_r29_r30_only_non_negative_integers_are_engagement(value):
    assert selection.count(value) is None


def test_r8_trend_is_always_unknown_and_no_trending_key():
    inputs = selection.rank_inputs(candidate(1, '2026-10-30T10:00:00Z', 50), POLICY, 'synthetic.views.v1')
    assert inputs['trend'] == 'unknown_no_supported_baseline'
    assert 'trending' not in json.dumps(inputs)


def test_rank_inputs_list_missing_inputs_as_unknown():
    assert selection.rank_inputs(candidate(4, '2026-10-30T11:00:00Z', None), POLICY, 'm')['unknowns'] == ['engagement']
    missing = selection.rank_inputs(candidate(7, None, None, matched=False), POLICY, 'm')
    assert (missing['published_at'], missing['recency_bucket'], missing['engagement'], missing['unknowns']) == (
        None, None, None, ['engagement', 'published_at'])


CANDIDATES = st.lists(st.tuples(st.booleans(), st.one_of(st.none(), st.integers(1_700_000_000, 1_800_000_000)),
                                st.one_of(st.none(), st.integers(0, 10 ** 6))), min_size=1, max_size=40)


def property_rank(rank, example):
    items = [Candidate(index + 1, matched, datetime.fromtimestamp(ts, UTC) if ts is not None else None, views)
             for index, (matched, ts, views) in enumerate(example)]
    ranked = rank(items, POLICY)
    assert_never_adds(items, ranked)
    assert sorted(ranked) == sorted(items)
    known = [i.matched and i.published_at is not None and i.engagement is not None for i in ranked]
    assert known == sorted(known, reverse=True)
    unknown = [i.source_position for i in ranked if not (i.matched and i.published_at is not None and i.engagement is not None)]
    assert unknown == sorted(unknown)


def test_c2_3_property_ranking_is_a_permutation_with_known_first():
    run_property(CANDIDATES, property_rank, selection.rank)


def test_c2_3_property_near_miss_fails_on_an_implementation_that_adds_a_record():
    def adds(items, policy):
        return selection.rank(items, policy) + [Candidate(999, True, None, None)]
    with pytest.raises(AssertionError):
        run_property(CANDIDATES, property_rank, adds)


def test_selection_coverage_and_checkpoint_hold_no_source_text():
    ranked = selection.rank([candidate(2, '2026-10-30T09:00:00Z', 900)], POLICY)
    point = selection.checkpoint(POLICY, ranked, [(5, 'outside_query_scope')])
    assert point == {'policy_digest': POLICY_DIGEST, 'ranked': [2], 'omitted': [[5, 'outside_query_scope']]}
    cover = selection.coverage(POLICY, 1, selection.rank_inputs(ranked[0], POLICY, 'synthetic.views.v1'))
    assert cover['priority'] == 'selection_policy'
    assert cover['selection_policy'] == {'version': 'pilot-selection-1', 'method': 'bounded-recency-engagement-v1', 'policy_digest': POLICY_DIGEST}
    assert cover['selection_rank'] == 1



@pytest.mark.parametrize('text', ['0001-01-01T00:00:00+14:00', '9999-12-31T23:59:59-14:00'])
def test_r29_publication_time_outside_the_utc_range_is_an_unknown_input(text):
    item = Candidate(9, False, datetime.fromisoformat(text), 7)
    inputs = selection.rank_inputs(item, POLICY, 'synthetic.views.v1')
    assert inputs['published_at'] is None
    assert inputs['recency_bucket'] is None
    assert inputs['unknowns'] == ['published_at']
    assert inputs['engagement'] == {'metric': 'synthetic.views.v1', 'value': 7}
    known = Candidate(9, True, datetime.fromisoformat(text), 7)
    assert [i.source_position for i in selection.rank([known, candidate(1, '2026-10-30T10:00:00Z', 1)], POLICY)] == [1, 9]


@pytest.mark.parametrize('text, expected', [('1969-12-31T23:59:59.500000+00:00', -1), ('1969-12-31T00:00:00+00:00', -1),
                                            ('9999-12-31T23:59:59.999999+00:00', 2932896),
                                            ('2026-10-30T23:59:59.999999+00:00', 20756)])
def test_r14_bucket_is_the_exact_floor_at_the_edges(text, expected):
    assert selection.bucket(datetime.fromisoformat(text), 1) == expected
    assert selection.rank_inputs(Candidate(1, True, datetime.fromisoformat(text), 1), POLICY, 'synthetic.views.v1')['recency_bucket'] == expected


def test_r14_exact_floor_orders_two_candidates_across_the_epoch():
    items = [Candidate(1, True, datetime.fromisoformat('1969-12-31T23:59:59.500000+00:00'), 5),
             Candidate(2, True, datetime.fromisoformat('1970-01-01T00:00:00+00:00'), 1)]
    assert [item.source_position for item in selection.rank(items, POLICY)] == [2, 1]


def test_r30_engagement_above_the_recorded_range_is_an_unknown_input():
    inputs = selection.rank_inputs(Candidate(1, True, at('2026-10-30T10:00:00Z'), 10 ** 19), POLICY, 'synthetic.views.v1')
    assert inputs['engagement'] is None and inputs['unknowns'] == ['engagement']
    assert selection.count(10 ** 18) == 10 ** 18
