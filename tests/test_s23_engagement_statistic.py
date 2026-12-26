"""S23 engagement owner: the sample, the statistic and the decision (AC3, AC4; real PostgreSQL).

Fixture F and the other windows come from `RecentMonitoring.poll` with offline fixture files
(`s23_support`). Expected values are literals of the contract rows.
"""

import hashlib
import json
from dataclasses import replace

import pytest

from s23_support import D, F_BASELINE, F_DETECTION, Engagement, Post, at, support_ids_of
from smi_monitoring.engagement import LIVE_PAGE, V1
from smi_monitoring.history.store import valid_point
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io


def assess(env, owner, detection, baseline, request_id='r1'):
    return owner.assess(detection, baseline, OPERATOR, request_id=request_id)


def sides(result):
    comparison = result['comparison']
    return comparison['baseline'], comparison['detection']


@pytest.mark.parametrize('version', [V1, LIVE_PAGE])
def test_e1_e40_fixture_f_is_a_significant_change_in_both_versions(stack, tmp_path, version):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    result = assess(env, env.owner(version=version), w, b)
    assert result['outcome'] == 'significant_change' and result['limitations'] == []
    baseline, detection = sides(result)
    assert {key: baseline[key] for key in ('value', 'sample', 'missing', 'out_of_band', 'median_age_seconds')} == {
        'value': 3, 'sample': 5, 'missing': 0, 'out_of_band': 0, 'median_age_seconds': 3600}
    assert {key: detection[key] for key in ('value', 'sample', 'missing', 'out_of_band', 'median_age_seconds')} == {
        'value': 15, 'sample': 5, 'missing': 0, 'out_of_band': 0, 'median_age_seconds': 3600}
    assert type(baseline['value']) is int and type(detection['median_age_seconds']) is int
    comparison = result['comparison']
    assert (comparison['increase'], comparison['ratio']) == (12, 5) and type(comparison['ratio']) is int
    assert {key: comparison[key] for key in ('statistic', 'metric', 'unit', 'age_basis', 'label')} == {
        'statistic': 'median', 'metric': 'like_count', 'unit': 'likes', 'age_basis': 'measured', 'label': 'matched_age'}
    assert support_ids_of(env, b, baseline) and support_ids_of(env, w, detection)
    assert result['current_support'] == 'available' and result['alert_id'] and result['notification_id']
    assert result['method'] == {'name': 'matched_age_native_engagement', 'version': version, 'definition': {
        'platform': 'x', 'metric': 'like_count', 'unit': 'likes', 'statistic': 'median', 'reference_age_seconds': 3600, 'age_tolerance_seconds': 900,
        'indexing_delay_seconds': 600, 'minimum_sample_posts': 3, 'minimum_increase': 5, 'minimum_ratio': 2, 'missing_value_policy': 'exclude'},
        'significance': 'configured_threshold_signal', 'uncertainty': 'sample_not_population'}
    assert set(result) == {'assessment_id', 'alert_id', 'notification_id', 'outcome', 'current_support', 'limitations', 'comparison', 'method',
                           'windows', 'recorded_by', 'actor_kind', 'recorded_at'}
    assert result['windows']['baseline']['window_id'] == b and result['windows']['detection']['window_id'] == w
    assert (result['recorded_by'], result['actor_kind']) == ('monitoring-operator', 'human')


def test_ac4_the_input_digest_holds_only_ids_values_and_microsecond_ages(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    owner = env.owner()
    saved = assess(env, owner, w, b)

    def part(window_id, likes):
        values = {row['native_id']: row for row in env.members(window_id)}
        members = sorted([values[native]['observation_id'], value, 3600 * 10**6] for native, value in likes.items())
        return {'members': members, 'missing': 0, 'out_of_band': 0}

    expected = hashlib.sha256(json.dumps({'baseline': part(b, dict(zip(('1', '2', '3', '4', '5'), F_BASELINE, strict=True))),
                                          'detection': part(w, dict(zip(('101', '102', '103', '104', '105'), (10, 12, 15, 20, 22), strict=True)))},
                                         sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    [row] = env.rows('SELECT input_digest FROM monitoring_engagement_assessments WHERE id=%s', saved['assessment_id'])
    assert row['input_digest'] == expected
    # A null baseline is null in the digest.
    alone = assess(env, owner, w, None, 'r2')
    [row] = env.rows('SELECT input_digest FROM monitoring_engagement_assessments WHERE id=%s', alone['assessment_id'])
    assert row['input_digest'] == hashlib.sha256(json.dumps({'baseline': None, 'detection': part(w, dict(zip(('101', '102', '103', '104', '105'), (10, 12, 15, 20, 22), strict=True)))},
                                                            sort_keys=True, separators=(',', ':')).encode()).hexdigest()


@pytest.mark.parametrize(('detection', 'outcome', 'value', 'increase'), [
    ((6, 7, 7, 8, 9), 'no_change', 7, 4),            # E2: 14 < 6 + 10
    ((6, 7, 8, 9, 10), 'significant_change', 8, 5),  # E3: 16 >= 6 + 10 and 16 >= 2 x 6
    ((10, 12, 15, 21, 22), 'significant_change', 15, 12),  # E7: one value 21 in place of 20 leaves the median
])
def test_e2_e3_e7_decision_edges_of_fixture_f(stack, tmp_path, detection, outcome, value, increase):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f(detection=detection)
    result = assess(env, env.owner(), w, b)
    assert result['outcome'] == outcome
    assert result['comparison']['detection']['value'] == value and result['comparison']['increase'] == increase


def test_e4_e127_half_medians_are_json_floats(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((2, 3), first=1))
    w = env.window('07:00', env.posts((10, 11), first=101))
    owner = env.owner(definition=replace(D, minimum_sample_posts=2))
    result = assess(env, owner, w, b)
    baseline, detection = sides(result)
    assert (baseline['value'], detection['value']) == (2.5, 10.5) and type(baseline['value']) is float
    assert result['comparison']['increase'] == 8 and type(result['comparison']['increase']) is int
    assert result['comparison']['ratio'] == 4.2 and result['outcome'] == 'significant_change'
    assert json.dumps(baseline['value']) == '2.5'


def test_e127_whole_median_of_an_even_sample_is_an_integer(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((2, 3), first=1))
    w = env.window('07:00', env.posts((4, 6), first=101))
    owner = env.owner(definition=replace(D, minimum_sample_posts=2, minimum_increase=1))
    result = assess(env, owner, w, b)
    baseline, detection = sides(result)
    assert detection['value'] == 5 and type(detection['value']) is int and json.dumps(detection['value']) == '5'
    assert baseline['value'] == 2.5 and result['comparison']['increase'] == 2.5
    # E125 (b) of the same shape: 10 >= 5 + 2 and 10 >= 2 x 5.
    assert result['outcome'] == 'significant_change'


@pytest.mark.parametrize(('baseline', 'detection', 'outcome', 'ratio', 'increase'), [
    ((0, 0, 0), (5, 5, 5), 'significant_change', None, 5),  # E5: 10 >= 0 + 10 and 10 >= 0
    ((0, 0, 0), (4, 4, 4), 'no_change', None, 4),           # E6: 8 < 0 + 10
    ((0, 0, 0), (0, 0, 0), 'no_change', None, 0),           # E126 (a)
    ((0, 0, 0), (0, 0, 10), 'no_change', None, 0),          # E126 (c): the detection median is 0
    ((10, 10, 10), (16, 16, 16), 'no_change', 1.6, 6),      # E125 (a): 32 < 2 x 20
])
def test_e5_e6_e125_e126_zero_and_ratio_edges(stack, tmp_path, baseline, detection, outcome, ratio, increase):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f(baseline, detection)
    result = assess(env, env.owner(), w, b)
    assert result['outcome'] == outcome
    assert result['comparison']['ratio'] == ratio and result['comparison']['increase'] == increase


@pytest.mark.parametrize(('baseline', 'detection', 'outcome'), [
    ((2, 3), (5, 5), 'significant_change'),  # E125 (b)
    ((2, 3), (4, 5), 'no_change'),           # E125 (c): 9 < 10
])
def test_e125_ratio_boundary_with_minimum_increase_1(stack, tmp_path, baseline, detection, outcome):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(baseline, first=1))
    w = env.window('07:00', env.posts(detection, first=101))
    owner = env.owner(definition=replace(D, minimum_sample_posts=2, minimum_increase=1))
    assert assess(env, owner, w, b)['outcome'] == outcome


def test_e8_one_baseline_post_out_of_band_leaves_a_subset(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    posts = env.posts(F_BASELINE, first=1)
    posts[3].age = 5000
    b = env.window('06:00', posts)
    w = env.window('07:00', env.posts((10, 12, 15, 20, 22), first=101))
    result = assess(env, env.owner(), w, b)
    baseline, _ = sides(result)
    assert (baseline['sample'], baseline['out_of_band'], baseline['missing']) == (4, 1, 0)
    ids = support_ids_of(env, b, baseline)
    likes = {row['observation_id']: row['likes'] for row in env.members(b)}
    assert {likes[identity] for identity in ids} == {1, 2, 3, 100} < set(F_BASELINE)
    assert baseline['value'] == 2.5


@pytest.mark.parametrize(('ages', 'sample', 'out'), [
    ((2700, 4500, 3600, 3600, 3600), 5, 0),  # E9: both band edges are in band
    ((4501, 3600, 3600, 3600, 3600), 4, 1),  # E10: one second past the edge
    ((2699, 3600, 3600, 3600, 3600), 4, 1),  # E10 variant at the lower edge
    ((4500.000001, 3600, 3600, 3600, 3600), 4, 1),  # E128: 4,500.000001 s is out of band
])
def test_e9_e10_e128_band_edges(stack, tmp_path, ages, sample, out):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post(str(101 + i), value, age) for i, (value, age) in enumerate(zip((10, 12, 15, 20, 22), ages, strict=True))])
    detection = sides(assess(env, env.owner(), w, b))[1]
    assert (detection['sample'], detection['out_of_band']) == (sample, out)


def test_e128_tolerance_zero_needs_the_exact_age(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    exact = replace(D, age_tolerance_seconds=0)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('101', 10, 3600.000001), *env.posts((12, 15, 20, 22), first=102)])
    detection = sides(assess(env, env.owner(definition=exact), w, b))[1]
    assert (detection['sample'], detection['out_of_band']) == (4, 1)


def test_e11_baseline_below_the_minimum_sample(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', [*env.posts((1, 2), first=1), Post('3', 3, 5000)])
    w = env.window('07:00', env.posts((10, 12, 15, 20, 22), first=101))
    result = assess(env, env.owner(), w, b)
    assert (result['outcome'], result['limitations'], result['comparison']) == ('not_assessable', ['engagement_sample_below_minimum'], None)
    assert result['alert_id'] is None


def test_e12_a_full_window_of_100_posts(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(range(100), first=1))
    w = env.window('07:00', env.posts(range(100, 200), first=1001))
    result = assess(env, env.owner(), w, b)
    baseline, detection = sides(result)
    assert baseline['sample'] == detection['sample'] == 100
    assert len(support_ids_of(env, b, baseline)) == 100 and len(support_ids_of(env, w, detection)) == 100
    assert (baseline['value'], detection['value']) == (49.5, 149.5)


def test_e13_out_of_band_posts_do_not_block_a_full_sample(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    five = replace(D, minimum_sample_posts=5)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [*env.posts((10, 12, 15, 20, 22), first=101), *env.posts((1, 1, 1, 1, 1), first=201, age=6000)])
    result = assess(env, env.owner(definition=five), w, b)
    detection = sides(result)[1]
    assert (detection['sample'], detection['out_of_band'], result['outcome']) == (5, 5, 'significant_change')


def test_e15_two_captures_of_one_post_count_once_with_the_newer_measurement(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('101', 10, 3500), Post('101', 12, 3600), *env.posts((12, 15, 20, 22), first=102)])
    detection = sides(assess(env, env.owner(), w, b))[1]
    assert detection['sample'] == 5 and detection['missing'] == 0 and detection['out_of_band'] == 0
    likes = {row['observation_id']: (row['native_id'], row['likes']) for row in env.members(w)}
    assert ('101', 12) in {likes[identity] for identity in support_ids_of(env, w, detection)}
    assert ('101', 10) not in {likes[identity] for identity in detection['support_ids']}


def test_e16_e118_equal_measurement_times_take_the_smallest_capture_id(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('101', 10, 3600, capture='b'), Post('101', 12, 3600, capture='a'), *env.posts((12, 15, 20, 22), first=102)])
    detection = sides(assess(env, env.owner(), w, b))[1]
    chosen = {row['capture_id']: row['observation_id'] for row in env.members(w) if row['native_id'] == '101'}
    assert chosen['a'] in support_ids_of(env, w, detection) and chosen['b'] not in detection['support_ids']


def test_e118_code_point_order_of_labels_and_the_uuid_tie(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    # Four posts with the labels `B`, `a`, `_x`, `1`; post 105 has two captures with the same label and measurement time.
    w = env.window('07:00', [Post('101', 10, capture='B'), Post('102', 12, capture='a'), Post('103', 15, capture='_x'), Post('104', 20, capture='1'),
                             Post('105', 30, capture='a'), Post('105', 40, capture='a')])
    detection = sides(assess(env, env.owner(), w, b))[1]
    ids = support_ids_of(env, w, detection)
    assert ids == sorted(ids) and len(ids) == 5
    twins = sorted((row['observation_id'], row['likes']) for row in env.members(w) if row['native_id'] == '105')
    assert twins[0][0] in ids and twins[1][0] not in ids
    # The smaller observation UUID wins; its value is the one counted.
    values = sorted([10, 12, 15, 20, twins[0][1]])
    assert detection['value'] == values[2]


def test_e117_capture_labels_never_become_support_ids(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', [Post(str(i + 1), value, capture=f'cap-{i + 1}') for i, value in enumerate(F_BASELINE)])
    w = env.window('07:00', [Post(str(i + 101), value, capture=f'cap-{i + 1}') for i, value in enumerate((10, 12, 15, 20, 22))])
    owner = env.owner()
    result = assess(env, owner, w, b)
    for window_id, side in zip((b, w), sides(result), strict=True):
        ids = support_ids_of(env, window_id, side)
        assert not any(identity.startswith('cap-') for identity in ids)
    points = env.points(owner, (b, w))
    assert all(valid_point(point, 'likes') for point in points.values())
    assert all(point['reason'] is None for point in points.values())
    assert [point['value'] for point in points.values()] == [3, 15]


def test_e27_e124_exclude_policy_counts_a_missing_value(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('101', None, metrics={'repost_count': 4}), *env.posts((12, 15, 20, 22), first=102)])
    result = assess(env, env.owner(), w, b)
    detection = sides(result)[1]
    assert (detection['sample'], detection['missing'], result['outcome']) == (4, 1, 'significant_change')


def test_e28_withhold_policy_withholds_the_window(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    withhold = replace(D, missing_value_policy='withhold')
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('101', None, metrics={'repost_count': 4}), *env.posts((12, 15, 20, 22), first=102)])
    result = assess(env, env.owner(definition=withhold), w, b)
    assert (result['outcome'], result['limitations']) == ('not_assessable', ['metric_value_missing'])


def _affected_pair(env, side, *, lost_body):
    """Return `(detection, baseline)`: the `side` window holds a post with no `like_count`, then an unknown time or a lost body."""
    first = 101 if side == 'detection' else 1
    posts = [Post(str(first), None, metrics={'repost_count': 4}), Post(str(first + 1), 10, measured=lost_body), *env.posts((15, 20, 22), first=first + 2)]
    if side == 'detection':
        pair = env.window('07:00', posts), env.window('06:00', env.posts(F_BASELINE, first=1))
    else:
        pair = env.window('07:00', env.posts(F_DETECTION, first=101)), env.window('06:00', posts)
    if lost_body:
        # The producer of the capture is `RecentMonitoring.poll`; the test purges it as the retention rule does.
        env.sql("UPDATE recent_x_observations SET body=NULL,purged_reason='retention_expired' WHERE native_id=%s", str(first + 1))
    return pair


@pytest.mark.parametrize('side', ['detection', 'baseline'])
@pytest.mark.parametrize('version', [V1, LIVE_PAGE])
@pytest.mark.parametrize(('lost_body', 'expected'), [(False, ['measurement_time_unknown', 'metric_value_missing']),
                                                     (True, ['metric_value_missing', 'source_support_unavailable'])])
def test_e28_a_missing_value_is_listed_beside_an_unknown_time(stack, tmp_path, side, version, lost_body, expected):
    # S23-r1 C1: under `withhold`, a missing value gives `metric_value_missing` whatever other limitation the window has (AC3, Q6).
    env = Engagement(stack, tmp_path)
    w, b = _affected_pair(env, side, lost_body=lost_body)
    result = assess(env, env.owner(definition=replace(D, missing_value_policy='withhold'), version=version), w, b)
    assert (result['outcome'], result['limitations'], result['comparison']) == ('not_assessable', expected, None)


def test_e29_reposts_and_replies_never_enter_the_sample(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post(str(101 + i), None, metrics={'repost_count': 50, 'reply_count': 60}) for i in range(5)])
    result = assess(env, env.owner(), w, b)
    assert result['limitations'] == ['engagement_sample_below_minimum'] and result['comparison'] is None
    points = env.points(env.owner(), (w,))
    assert points[w]['value'] is None and points[w]['reason'] == 'assessment_not_usable'


def test_e124_missing_fields_is_not_read(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('101', 7), Post('102', None, metrics={'repost_count': 1}), *env.posts((15, 20, 22), first=103)])
    # The producer of the rows is `RecentMonitoring.poll`; the test writes the `missing_fields` lists.
    env.sql("UPDATE recent_x_observations SET missing_fields='[\"like_count\"]' WHERE native_id='101'")
    env.sql("UPDATE recent_x_observations SET missing_fields='[]' WHERE native_id='102'")
    result = assess(env, env.owner(), w, b)
    detection = sides(result)[1]
    assert (detection['sample'], detection['missing']) == (4, 1)
    likes = {row['observation_id']: row['likes'] for row in env.members(w)}
    assert 7 in {likes[identity] for identity in support_ids_of(env, w, detection)}


def test_e129_negative_age_is_known_and_out_of_band(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    # Published 06:45, measured 06:15 (age -1,800 s), captured 06:45:01 or later.
    w = env.window('07:00', [Post('100', 9, age=-1800, published=at('06:45')), *env.posts((10, 12, 15, 20, 22), first=101)])
    result = assess(env, env.owner(), w, b)
    detection = sides(result)[1]
    assert (detection['sample'], detection['out_of_band']) == (5, 1)
    assert 'measurement_time_unknown' not in result['limitations'] and detection['median_age_seconds'] >= 0


def test_e130_an_in_band_capture_wins_over_an_out_of_band_capture(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('105', 10, 3600), Post('105', 12, 5000), *env.posts((12, 15, 20, 22), first=101)])
    detection = sides(assess(env, env.owner(), w, b))[1]
    assert (detection['sample'], detection['out_of_band'], detection['missing']) == (5, 0, 0)
    likes = {row['observation_id']: (row['native_id'], row['likes']) for row in env.members(w)}
    assert ('105', 10) in {likes[identity] for identity in support_ids_of(env, w, detection)}


def test_e131_a_newer_in_band_capture_without_a_value_is_missing(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('105', 10, 3600), Post('105', None, 3650, metrics={'repost_count': 1}), *env.posts((12, 15, 20, 22), first=101)])
    detection = sides(assess(env, env.owner(), w, b))[1]
    assert (detection['sample'], detection['missing'], detection['out_of_band']) == (4, 1, 0)


def test_e133_native_identity_is_the_exact_string(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('0000123', 10), Post('123', 12), *env.posts((15, 20, 22), first=101)])
    result = assess(env, env.owner(), w, b)
    detection = sides(result)[1]
    assert detection['sample'] == 5 and result['limitations'] == []
    natives = {row['observation_id']: row['native_id'] for row in env.members(w)}
    assert {'0000123', '123'} <= {natives[identity] for identity in support_ids_of(env, w, detection)}
    # B holds `123` and W holds `0000123`: two posts, so the pair is comparable (G15).
    b2 = env.window('08:00', [Post('123', 1, published=at('07:31')), *env.posts((2, 3, 4), first=201)])
    w2 = env.window('09:00', [Post('0000123', 10, published=at('08:31')), *env.posts((12, 15, 20, 22), first=301)])
    assert assess(env, env.owner(), w2, b2, 'r2')['limitations'] == []
    # The control: the exact same string in both windows is `native_publication_incomparable`.
    w3 = env.window('10:00', [Post('0000123', 10, published=at('09:31')), *env.posts((12, 15, 20, 22), first=401)])
    assert assess(env, env.owner(), w3, w2, 'r3')['limitations'] == ['native_publication_incomparable']


def test_e150_offsets_and_the_session_time_zone_do_not_change_ages_or_the_digest(stack, tmp_path, monkeypatch):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', [Post(str(i + 1), value, spelling=spelling) for i, (value, spelling) in enumerate(zip(F_BASELINE, ('+09:00', '-05:00', 'Z', '+00:00', '+09:00'), strict=True))])
    w = env.window('07:00', [Post(str(i + 101), value, spelling=spelling) for i, (value, spelling) in enumerate(zip((10, 12, 15, 20, 22), ('Z', '-05:00', '+09:00', 'Z', '-05:00'), strict=True))])
    owner = env.owner()
    saved = assess(env, owner, w, b)
    assert sides(saved)[0]['median_age_seconds'] == 3600 and sides(saved)[1]['median_age_seconds'] == 3600
    original = env.db.connect

    def seoul():
        connection = original()
        connection.execute("SET TimeZone TO 'Asia/Seoul'")
        return connection

    monkeypatch.setattr(env.db, 'connect', seoul)
    assert env.rows('SHOW TimeZone')[0]['TimeZone'] == 'Asia/Seoul'
    again = env.read(owner, saved['assessment_id'])
    assert again['limitations'] == [] and again['comparison'] == saved['comparison']
    # A second pair assessed in the Seoul session stores the same digest as a UTC evaluation of the same windows.
    seoul_saved = assess(env, env.owner(definition=replace(D, minimum_increase=6)), w, b, 'r2')
    digests = env.rows('SELECT input_digest FROM monitoring_engagement_assessments WHERE id IN (%s,%s)', saved['assessment_id'], seoul_saved['assessment_id'])
    assert len({row['input_digest'] for row in digests}) == 1
