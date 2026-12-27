"""S24 semantic shift owner: the result of a passed validation through `assess` (AC7 decision rows; real PostgreSQL, simulated model).

Each expected number is a literal of the contract row or of its arithmetic in the comment. The model
is the counted local `Model`; each test codes the posts with the plan of `tests/s24_support.py`.
"""

from dataclasses import replace

import pytest

from s24_support import D, G_BASELINE, G_DETECTION, Shift
from smi_monitoring.semantic.shift import LIVE_PAGE, V1
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
METHOD_LIMITATIONS = ['language_and_usefulness_not_human_validated', 'not_complete_market_coverage', 'provisional_automated_interpretation',
                      'semantic_entailment_not_verified', 'source_claims_not_independent_verification']
KEYS = {'assessment_id', 'alert_id', 'notification_id', 'status', 'outcome', 'reason', 'usable', 'current_support', 'support_purged', 'limitations',
        'validation', 'judgments', 'coding', 'comparison', 'method', 'configuration', 'input_observation_ids', 'input_digest', 'windows',
        'generated_by', 'operation_id', 'usage', 'recorded_by', 'actor_kind', 'recorded_at', 'finished_at'}
KO10 = {'ko': 10, 'ja': 0, 'en': 0, 'other': 0, 'undetermined': 0}


def run(env, detection, baseline, *, request_id='r1', **options):
    """Assess with a new owner of `options`; return `(assessment, model, owner)`."""
    owner, _, model = env.owner(**options)
    model.output = env.output()
    return owner.assess(detection, baseline, OPERATOR, request_id=request_id), model, owner


def alerts(env):
    return env.table_rows()['monitoring_semantic_shift_alerts']


@pytest.fixture
def env(stack, tmp_path):
    return Shift(stack, tmp_path)


def test_e1_fixture_g_is_a_possible_shift_with_its_result_document(env):
    b, w = env.fixture_g()
    result, model, _ = run(env, w, b)
    assert set(result) == KEYS
    assert (result['status'], result['outcome'], result['reason'], result['usable']) == ('succeeded', 'possible_semantic_shift', None, True)
    assert result['coding'] == {
        'baseline': {'negative': 2, 'positive': 3, 'neutral': 3, 'ambiguous': 1, 'unresolved': 1, 'resolved': 8, 'coded': 10, 'negative_share': 25, 'languages': KO10},
        'detection': {'negative': 5, 'positive': 2, 'neutral': 1, 'ambiguous': 1, 'unresolved': 1, 'resolved': 8, 'coded': 10, 'negative_share': 62.5, 'languages': KO10}}
    # X = 5 × 8 − 2 × 8 = 24; 100 × 24 = 2400 ≥ 20 × 8 × 8 = 1280; change = 2400 / 64 = 37.5.
    assert result['comparison'] == {'state': 'assessed', 'baseline_window_id': b, 'change_points': 37.5, 'direction': 'increase'}
    assert result['limitations'] == METHOD_LIMITATIONS
    assert result['validation'] == {'version': 'shift-output-validator-v1',
                                    'checks': {'bounds': 'passed', 'membership': 'passed', 'coverage': 'passed', 'spans': 'passed', 'baseline': 'passed'}}
    assert len(model.calls) == 1 and alerts(env) == 1 and result['alert_id'] and result['notification_id']
    assert len(result['judgments']) == 20
    assert [j['window'] for j in result['judgments']].count('baseline') == 10
    assert [j['window'] for j in result['judgments']].count('detection') == 10
    assert [j['observation_id'] for j in result['judgments']] == sorted(j['observation_id'] for j in result['judgments'])
    first = next(j for j in result['judgments'] if j['native_id'] == '101')
    assert first == {'observation_id': first['observation_id'], 'code': 'negative', 'language': 'ko', 'start': 0, 'end': 16,
                     'window': 'detection', 'native_id': '101', 'excerpt': 'cushion note 101'}
    assert result['input_observation_ids'] == {'baseline': [m['observation_id'] for m in env.members(b)],
                                               'detection': [m['observation_id'] for m in env.members(w)]}
    assert len(result['input_observation_ids']['baseline']) == len(result['input_observation_ids']['detection']) == 10
    assert result['generated_by'] == {'actor_id': 'monitoring-shift-model', 'kind': 'automation'}
    assert (result['recorded_by'], result['actor_kind'], result['current_support'], result['support_purged']) == ('monitoring-operator', 'human', 'available', False)
    assert result['method']['version'] == 'coded-negative-share-shift-v1' and result['method']['definition'] == {
        'minimum_resolved_posts': 5, 'maximum_unresolved_percent': 25, 'minimum_change_points': 20, 'maximum_language_difference_points': 10}
    assert result['configuration']['scope_id'] == 'shift-model' and result['configuration']['max_output_tokens'] == 10000
    assert result['usage']['input_tokens'] == 100 and result['operation_id']
    assert len(result['input_digest']) == 64
    assert result['windows']['baseline']['window_id'] == b and result['windows']['detection']['window_id'] == w


def test_e1_a_stored_judgment_has_exactly_five_keys_and_no_quote(env):
    b, w = env.fixture_g()
    result, _, _ = run(env, w, b)
    stored = env.stored(result['assessment_id'])
    assert len(stored['judgments']) == 20
    assert all(set(item) == {'observation_id', 'code', 'language', 'start', 'end'} for item in stored['judgments'])
    assert stored['outcome'] == 'possible_semantic_shift' and stored['status'] == 'succeeded'
    assert 'cushion note' not in str(stored)


def test_e3_a_smaller_change_is_no_shift_signal(env):
    b, w = env.fixture_g(detection=('negative',) * 3 + ('positive',) * 4 + ('neutral', 'ambiguous', 'unresolved'))
    result, _, _ = run(env, w, b)
    # 3 / 8 = 37.5; X = 3 × 8 − 2 × 8 = 8; 800 < 1280; change 800 / 64 = 12.5.
    assert result['coding']['detection']['negative_share'] == 37.5
    assert result['comparison'] == {'state': 'assessed', 'baseline_window_id': b, 'change_points': 12.5, 'direction': 'increase'}
    assert result['outcome'] == 'no_shift_signal' and result['alert_id'] is None and alerts(env) == 0


@pytest.mark.parametrize('minimum, outcome', [(20, 'possible_semantic_shift'), (21, 'no_shift_signal')])
def test_e4_the_crossing_edge_is_inclusive(env, minimum, outcome):
    b = env.coded('06:00', ('negative',) + ('positive',) * 4, first=1)
    w = env.coded('07:00', ('negative',) * 2 + ('positive',) * 3, first=101)
    result, _, _ = run(env, w, b, definition=replace(D, minimum_change_points=minimum))
    # X = 2 × 5 − 1 × 5 = 5; 100 × 5 = 500 against 20 × 25 = 500 (crosses) and 21 × 25 = 525 (does not).
    assert result['outcome'] == outcome and result['comparison']['change_points'] == 20
    assert alerts(env) == (1 if outcome == 'possible_semantic_shift' else 0)


def test_e5_exchanged_codings_are_a_decrease(env):
    b, w = env.fixture_g(baseline=G_DETECTION, detection=G_BASELINE)
    result, _, _ = run(env, w, b)
    assert result['outcome'] == 'possible_semantic_shift'
    assert result['comparison'] == {'state': 'assessed', 'baseline_window_id': b, 'change_points': -37.5, 'direction': 'decrease'}
    assert alerts(env) == 1


def test_e6_the_change_comes_from_counts_not_from_rounded_shares(env):
    b = env.coded('06:00', ('negative', 'positive', 'positive'), first=1)
    w = env.coded('07:00', ('negative', 'negative', 'positive'), first=101)
    result, _, _ = run(env, w, b, definition=replace(D, minimum_resolved_posts=3))
    assert result['coding']['baseline']['negative_share'] == 33.33 and result['coding']['detection']['negative_share'] == 66.67
    # 100 × (2 × 3 − 1 × 3) / 9 = 33.333…, not 66.67 − 33.33 = 33.34.
    assert result['comparison']['change_points'] == 33.33 and result['outcome'] == 'possible_semantic_shift'


def test_e7_equal_codings_have_no_direction(env):
    b, w = env.fixture_g(detection=G_BASELINE)
    result, _, _ = run(env, w, b)
    assert result['comparison'] == {'state': 'assessed', 'baseline_window_id': b, 'change_points': 0, 'direction': 'none'}
    assert result['outcome'] == 'no_shift_signal' and alerts(env) == 0


def test_e8_a_window_below_the_minimum_is_not_assessable_and_its_codes_are_shown(env):
    b = env.coded('06:00', G_BASELINE, first=1)
    w = env.coded('07:00', ('negative', 'negative', 'positive', 'neutral', 'ambiguous'), first=101)
    result, _, _ = run(env, w, b)
    assert (result['status'], result['outcome'], result['usable']) == ('succeeded', 'not_assessable', True)
    assert 'coded_sample_below_minimum' in result['limitations']
    assert result['comparison'] == {'state': 'not_assessable', 'baseline_window_id': b, 'change_points': None, 'direction': None}
    assert result['coding']['detection']['resolved'] == 4 and result['coding']['detection']['coded'] == 5
    assert len(result['judgments']) == 15 and alerts(env) == 0


@pytest.mark.parametrize('detection, expected', [
    (G_DETECTION, 'possible_semantic_shift'),  # 2 of 10 = 20 %: accepted
    (('negative',) * 5 + ('positive', 'neutral', 'ambiguous', 'unresolved', 'unresolved'), 'not_assessable'),  # 3 of 10 = 30 %
])
def test_e9_the_unresolved_limit_counts_ambiguous_and_unresolved_posts(env, detection, expected):
    b, w = env.fixture_g(detection=detection)
    result, _, _ = run(env, w, b)
    assert result['outcome'] == expected
    assert ('coding_unresolved_limit_exceeded' in result['limitations']) is (expected == 'not_assessable')


def test_e10_ten_unresolved_posts_have_no_share(env):
    b, w = env.fixture_g(detection=('unresolved',) * 10)
    result, _, _ = run(env, w, b, definition=replace(D, maximum_unresolved_percent=100))
    assert result['coding']['detection'] == {'negative': 0, 'positive': 0, 'neutral': 0, 'ambiguous': 0, 'unresolved': 10, 'resolved': 0, 'coded': 10,
                                             'negative_share': None, 'languages': KO10}
    assert result['outcome'] == 'not_assessable' and 'coded_sample_below_minimum' in result['limitations']
    assert 'coding_unresolved_limit_exceeded' not in result['limitations']


@pytest.mark.parametrize('english, expected', [(1, 'possible_semantic_shift'), (2, 'not_assessable')])
def test_e11_the_language_edge(env, english, expected):
    b, w = env.fixture_g(w_languages=['ko'] * (10 - english) + ['en'] * english)
    result, model, _ = run(env, w, b)
    # 100 × |1 × 10 − 0 × 10| = 1000 ≤ 10 × 100 (comparable); 2000 > 1000 (incomparable).
    assert result['outcome'] == expected and result['status'] == 'succeeded' and len(model.calls) == 1
    assert ('language_mix_incomparable' in result['limitations']) is (english == 2)
    assert alerts(env) == (0 if english == 2 else 1)
    assert env.liability(result['operation_id']) == {'admission': 'settled', 'entries': ['usage']}


def test_e12_undetermined_counts_as_its_own_language(env):
    b, w = env.fixture_g(b_languages=['ko'] * 5 + ['ja'] * 5, w_languages=['ko'] * 5 + ['undetermined'] * 5)
    result, _, _ = run(env, w, b)
    assert result['coding']['detection']['languages'] == {'ko': 5, 'ja': 0, 'en': 0, 'other': 0, 'undetermined': 5}
    assert result['outcome'] == 'not_assessable' and 'language_mix_incomparable' in result['limitations']


def test_e13_a_stricter_minimum_never_adds_an_alert(env):
    b, w = env.fixture_g()
    result, _, _ = run(env, w, b, definition=replace(D, minimum_change_points=38))
    assert result['outcome'] == 'no_shift_signal' and result['comparison']['change_points'] == 37.5 and alerts(env) == 0


@pytest.mark.parametrize('detection, expected', [
    (('negative',) * 5 + ('positive', 'neutral', 'ambiguous', 'unresolved', 'unresolved'), True),  # 2 unresolved + 1 ambiguous = 30 %
    (('negative',) * 5 + ('positive', 'positive', 'neutral', 'unresolved', 'unresolved'), False),  # 2 unresolved + 0 ambiguous = 20 %
])
def test_e115_ambiguous_and_unresolved_together(env, detection, expected):
    b, w = env.fixture_g(detection=detection)
    result, _, _ = run(env, w, b)
    assert ('coding_unresolved_limit_exceeded' in result['limitations']) is expected
    assert result['method']['unresolved_limit_counts'] == 'ambiguous and unresolved posts'


@pytest.mark.parametrize('case, baseline, detection, changes, expected', [
    ('unresolved 0, one ambiguous', G_BASELINE[:8] + ('negative', 'positive'), ('negative',) * 5 + ('positive',) * 4 + ('ambiguous',),
     {'maximum_unresolved_percent': 0}, 'coding_unresolved_limit_exceeded'),
    ('unresolved 0, none', G_BASELINE[:8] + ('negative', 'positive'), ('negative',) * 6 + ('positive',) * 4, {'maximum_unresolved_percent': 0}, 'possible_semantic_shift'),
    ('change 100, shares 0 and 100', ('positive',) * 5, ('negative',) * 5, {'minimum_change_points': 100}, 'possible_semantic_shift'),
    ('change 100, shares 0 and 87.5', ('positive',) * 8, ('negative',) * 7 + ('positive',), {'minimum_change_points': 100}, 'no_shift_signal'),
    ('change 20, 2 then 1 of 5', ('negative',) * 2 + ('positive',) * 3, ('negative',) + ('positive',) * 4, {}, 'possible_semantic_shift'),
])
def test_e137_each_edge_of_zero_and_one_hundred(env, case, baseline, detection, changes, expected):
    b = env.coded('06:00', baseline, first=1)
    w = env.coded('07:00', detection, first=101)
    result, _, _ = run(env, w, b, definition=replace(D, **changes))
    assert expected in (result['outcome'], *result['limitations']), case
    if case == 'change 20, 2 then 1 of 5':
        assert result['comparison']['change_points'] == -20 and result['comparison']['direction'] == 'decrease'


@pytest.mark.parametrize('english, expected', [(0, True), (1, False)])
def test_e137_language_difference_zero(env, english, expected):
    b, w = env.fixture_g(w_languages=['ko'] * (10 - english) + ['en'] * english)
    result, _, _ = run(env, w, b, definition=replace(D, maximum_language_difference_points=0))
    assert ('language_mix_incomparable' in result['limitations']) is not expected


def test_e124_the_order_of_the_output_has_no_effect(env):
    b, w = env.fixture_g()
    stored = []
    for index, order in enumerate((None, lambda items: items[::-1], lambda items: items[7:] + items[:7])):
        # Each owner has another output bound, so each assessment is new; the windows and the inputs are the same.
        owner, _, model = env.owner(max_output_tokens=9000 + index)
        model.output = env.output(order=order)
        result = owner.assess(w, b, OPERATOR, request_id=f'order-{index}')
        row = env.stored(result['assessment_id'])
        stored.append((row['judgments'], result['coding'], row['input_digest'], row['detection_input_ids'], row['baseline_input_ids']))
    assert len(stored) == 3 and stored[0] == stored[1] == stored[2]
    assert len(stored[0][0]) == 20


def test_e54_a_changed_definition_makes_a_second_assessment(env):
    b, w = env.fixture_g()
    first, model, _ = run(env, w, b)
    second, other, _ = run(env, w, b, request_id='r2', definition=replace(D, minimum_change_points=38))
    assert second['assessment_id'] != first['assessment_id'] and len(model.calls) == len(other.calls) == 1
    assert second['outcome'] == 'no_shift_signal'
    reread = env.read(env.owner()[0], first['assessment_id'])
    assert reread['outcome'] == 'possible_semantic_shift' and reread['method'] == first['method']


@pytest.mark.parametrize('version', [V1, LIVE_PAGE])
def test_versions_store_their_method_version(env, version):
    b, w = env.fixture_g()
    result, _, _ = run(env, w, b, version=version)
    assert result['method']['version'] == version and result['outcome'] == 'possible_semantic_shift'
