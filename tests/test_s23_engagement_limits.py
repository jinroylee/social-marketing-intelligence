"""S23 engagement owner: comparability, window limitations and engagement damage (AC3, AC5; real PostgreSQL).

Windows come from `RecentMonitoring.poll` (offline) and from the S19 shared live-shaped builder
(live pair L). Each SQL change names the producer of the row it changes.
"""

from dataclasses import replace

import pytest

from s23_support import D, F_BASELINE, Engagement, Post, at
from smi_ingestion.adapters import capabilities
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.alerts import store as volume_store
from smi_monitoring.engagement import LIVE_PAGE, V1
from smi_monitoring.engagement import method as engagement_method
from smi_monitoring.recent.documents import recorded_window
from smi_monitoring.recent.rules import StateUnreadable
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
DETECTION = (10, 12, 15, 20, 22)


def assess(owner, detection, baseline, request_id='r1'):
    return owner.assess(detection, baseline, OPERATOR, request_id=request_id)


def reconfigure(env, version, **settings):
    """Make the next revision of `cushion` through `RecentMonitoring.configure`."""
    env.settings = {**env.settings, **settings}
    env.topics['cushion'] = env.settings
    env.recent.configure('cushion', env.settings, OPERATOR, expected_version=version, request_id=f'revision-{version + 1}')


def test_e14_one_native_id_in_both_windows(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('1', 10), *env.posts((12, 15, 20, 22), first=102)])
    result = assess(env.owner(), w, b)
    assert (result['outcome'], result['limitations'], result['comparison']) == ('not_assessable', ['native_publication_incomparable'], None)


def test_e17_a_window_of_another_topic(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    env.add_topic('pillow', env.settings)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', env.posts(DETECTION, first=101), topic='pillow')
    assert assess(env.owner(), w, b)['limitations'] == ['topic_incomparable']


def test_e18_unequal_window_lengths(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    reconfigure(env, 1, window_minutes=120)
    w = env.window('08:00', env.posts(DETECTION, first=101))
    assert assess(env.owner(), w, b)['limitations'] == ['windows_incomparable']


def test_e19_a_live_detection_against_an_offline_baseline(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.live('07:00', DETECTION, first=101)
    result = assess(env.owner(version=LIVE_PAGE), w, b)
    assert 'route_incomparable' in result['limitations'] and result['outcome'] == 'not_assessable'


def test_e20_no_baseline_is_a_durable_limitation(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    _, w = env.fixture_f()
    result = assess(env.owner(), w, None)
    assert (result['limitations'], result['alert_id'], result['windows']['baseline']) == (['baseline_missing'], None, None)
    assert env.table_rows()['monitoring_engagement_alerts'] == 0


def test_e21_v1_needs_a_complete_collection(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1), coverage='partial')
    w = env.window('07:00', env.posts(DETECTION, first=101))
    assert assess(env.owner(), w, b)['limitations'] == ['collection_incomplete']
    # The product version keeps the v1 rule for an offline window (`not_live`).
    assert assess(env.owner(version=LIVE_PAGE), w, b, 'r2')['limitations'] == ['collection_incomplete']


def test_e38_live_pair_under_the_live_page_version(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.live_pair()
    result = assess(env.owner(version=LIVE_PAGE), w, b)
    comparison = result['comparison']
    assert result['outcome'] == 'significant_change' and result['limitations'] == []
    assert (comparison['baseline']['value'], comparison['detection']['value']) == (3, 30)
    assert (comparison['age_basis'], comparison['label']) == ('receipt_upper_bound', 'young_age')
    assert comparison['baseline']['median_age_seconds'] == comparison['detection']['median_age_seconds'] == 3600


def test_e39_live_pair_under_the_rejected_decision_version(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.live_pair()
    result = assess(env.owner(version=V1), w, b)
    assert (result['outcome'], result['limitations']) == ('not_assessable', ['collection_incomplete', 'measurement_time_unknown'])


@pytest.mark.parametrize('side', ['w', 'b'])
def test_e22_e23_a_saturated_live_window(stack, tmp_path, side):
    env = Engagement(stack, tmp_path)
    b, w = env.live_pair(**{f'{side}_pagination_remaining': True})
    assert assess(env.owner(version=LIVE_PAGE), w, b)['limitations'] == ['collection_saturated']


def test_e24_an_incomplete_live_window(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.live_pair()
    # The producer of the window is `save_collection_in_transaction` (S19 builder); the test changes its receipt count.
    env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{returned_records}','4') WHERE id=%s", w)
    assert assess(env.owner(version=LIVE_PAGE), w, b)['limitations'] == ['collection_incomplete']


def test_e24_d10_an_incomplete_live_window_with_no_recorded_retrieval_time(stack, tmp_path):
    # S23-D10 (1): with no recorded `retrieved_at`, each live member has an unknown time as well.
    env = Engagement(stack, tmp_path)
    b, w = env.live_pair()
    env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{returned_records}','4') - 'retrieved_at' WHERE id=%s", w)
    assert assess(env.owner(version=LIVE_PAGE), w, b)['limitations'] == ['collection_incomplete', 'measurement_time_unknown']


def test_e25_e132_an_unknown_measurement_time(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', [Post('101', 10, measured=False), *env.posts((12, 15, 20, 22), first=102)])
    assert assess(env.owner(), w, b)['limitations'] == ['measurement_time_unknown']
    # E132: an in-band capture of the same post does not hide the unknown time of its other capture.
    w2 = env.window('08:00', [Post('205', 10), Post('205', 12, measured=False), *env.posts((12, 15, 20, 22), first=201)])
    assert assess(env.owner(), w2, w, 'r2')['limitations'] == ['measurement_time_unknown']


def test_e26_a_null_publication_time(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    # No producer writes a null `published_at` (`save_collection` counts such a record as unassessable); the test writes it.
    env.sql("UPDATE recent_x_observations SET published_at=NULL WHERE native_id='1'")
    assert assess(env.owner(), w, b)['limitations'] == ['measurement_time_unknown']


def test_e33_e34_age_tolerance_and_the_cadence(stack, tmp_path):
    env = Engagement(stack, tmp_path, settings={'cadence_minutes': 10, 'window_minutes': 10})
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('06:10', env.posts(DETECTION, first=101))
    no_delay = replace(D, indexing_delay_seconds=0)
    assert assess(env.owner(definition=no_delay), w, b)['limitations'] == ['age_tolerance_exceeds_cadence']
    delay = replace(D, indexing_delay_seconds=300)
    result = assess(env.owner(definition=delay), w, b, 'r2')
    assert result['limitations'] == [] and result['outcome'] == 'significant_change'


def test_e35_e36_the_s11_capability_of_the_route(stack, tmp_path, monkeypatch):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    # E36: the offline route is not in the S11 registry, so no capability limitation.
    assert assess(env.owner(), w, b)['limitations'] == []
    entry = capabilities.replace_entry(capabilities.entry('x-recent-search'), route_id='offline-x-json', metrics=('x_public_reply_count',))
    monkeypatch.setitem(capabilities._BY_ID, 'offline-x-json', entry)
    result = assess(env.owner(definition=replace(D, minimum_increase=6)), w, b, 'r2')
    assert result['limitations'] == ['metric_capability_absent']
    # The live route has the like metric in its installed entry.
    assert 'x_public_like_count' in capabilities.entry('x-recent-search').metrics


def test_e37_process_denial_at_assess_time(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    env.recent.set_policy({'context_id': 'offline-x', 'can_process': False, 'can_display': True, 'can_retain': True, 'expires_at': None,
                           'revoked': False}, OPERATOR, expected_version=1)
    result = assess(env.owner(), w, b)
    assert (result['outcome'], result['limitations'], result['comparison']) == ('not_assessable', ['source_support_unavailable'], None)


def test_e99_both_owners_call_one_comparability_function(stack, tmp_path, monkeypatch):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    reconfigure(env, 1, max_records=50)
    w = env.window('07:00', env.posts(DETECTION, first=101))
    engagement = assess(env.owner(), w, b)
    volume = QuantitativeAlerts(env.recent, threshold=VolumeThreshold(1, 1, 2), clock=env.clock)
    volume.migrate()
    detected = volume.detect(w, b, OPERATOR, request_id='v1')
    assert engagement['limitations'] == ['max_records_incomparable']
    assert 'max_records_incomparable' in detected['limitations']
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        pair = [recorded_window(moment.window(identity, 'process')) for identity in (b, w)]
    assert volume_store.comparability(*pair) == ['max_records_incomparable', 'max_records_incomparable']
    # The engagement owner calls the function of the volume owner; a changed function changes both owners.
    calls = []
    original = volume_store.comparability

    def spy(baseline, detection):
        calls.append((baseline and baseline['window_id'], detection['window_id']))
        return [*original(baseline, detection), 'query_incomparable']

    monkeypatch.setattr(volume_store, 'comparability', spy)
    changed = assess(env.owner(definition=replace(D, minimum_increase=6)), w, b, 'r2')
    # One call for the evaluation at assess time and one for the read that returns the document.
    assert calls == [(b, w), (b, w)] and changed['limitations'] == ['max_records_incomparable', 'query_incomparable']
    assert engagement_method.volume_store is volume_store


@pytest.mark.parametrize('case', ['overlap', 'self', 'reversed'])
def test_e134_overlap_self_and_reversed_pairs_are_saved(stack, tmp_path, case):
    env = Engagement(stack, tmp_path, settings={'cadence_minutes': 60, 'window_minutes': 120})
    b = env.window('06:00', env.posts(F_BASELINE, first=1))
    w = env.window('07:00', env.posts(DETECTION, first=101))
    owner = env.owner()
    detection, baseline, expected = {'overlap': (w, b, ['windows_incomparable']),
                                     'self': (w, w, ['native_publication_incomparable', 'windows_incomparable']),
                                     'reversed': (b, w, ['windows_incomparable'])}[case]
    result = assess(owner, detection, baseline)
    assert result['limitations'] == expected and result['outcome'] == 'not_assessable'
    assert env.table_rows() == {'monitoring_engagement_assessments': 1, 'monitoring_engagement_requests': 1, 'monitoring_engagement_alerts': 0}


def damaged_after_save(env, statement, *values, owner=None):
    """Save fixture F, apply one SQL change, then check the no-row refusal of a new pair and the null comparison of the saved pair."""
    owner = owner or env.owner()
    saved = assess(owner, env.w, env.b)
    env.sql(statement, *values)
    before = env.table_rows()
    with pytest.raises(StateUnreadable):
        assess(owner, env.w, None, 'r-new')
    assert env.table_rows() == before
    read = env.read(owner, saved['assessment_id'])
    assert read['comparison'] is None and read['outcome'] == 'significant_change'
    return saved, read


@pytest.fixture
def env_f(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    env.b, env.w = env.fixture_f()
    return env


@pytest.mark.parametrize('stored', ['9999-12-31T23:59:59-05:00', '0001-01-01T00:00:00+05:00'])
def test_e30_e31_a_measurement_time_outside_python_is_damage(env_f, stored):
    # The producer of the capture is `RecentMonitoring.poll`; the test writes the time.
    damaged_after_save(env_f, "UPDATE recent_x_observations SET metric_measured_at=%s::timestamptz WHERE native_id='101'", stored)


@pytest.mark.parametrize('value', ['10000000000000000', '"5"', '-1', '1e400', '9' * 5000, 'true', 'null', '5.0', '2.5', '[5]', '{}', '1000000000000001'])
def test_e32_e123_a_damaged_like_count(env_f, value):
    # The producer of the body is `RecentMonitoring.poll`; the test writes the value.
    damaged_after_save(env_f, "UPDATE recent_x_observations SET body=jsonb_set(body,'{metrics,like_count}',%s::jsonb) WHERE native_id='101'", value)


@pytest.mark.parametrize('metrics', ['[]', 'null', '"x"', None])
def test_e123_damaged_metrics_documents(env_f, metrics):
    # The producer of the body is `RecentMonitoring.poll`; the test writes `body.metrics` or removes it.
    if metrics is None:
        damaged_after_save(env_f, "UPDATE recent_x_observations SET body=body-'metrics' WHERE native_id='101'")
    else:
        damaged_after_save(env_f, "UPDATE recent_x_observations SET body=jsonb_set(body,'{metrics}',%s::jsonb) WHERE native_id='101'", metrics)


def test_e123_the_largest_like_count_is_a_value(env_f):
    owner = env_f.owner()
    # The producer of the body is `RecentMonitoring.poll`; the test writes 10^15.
    env_f.sql("UPDATE recent_x_observations SET body=jsonb_set(body,'{metrics,like_count}','1000000000000000') WHERE native_id='105'")
    result = assess(owner, env_f.w, env_f.b)
    assert result['comparison']['detection']['value'] == 15 and result['outcome'] == 'significant_change'


@pytest.mark.parametrize('cadence', ['"60"', 'true', '60.0', '0', '-1', '1441', '1e400', '9' * 5000])
def test_e120_a_damaged_cadence(env_f, cadence):
    owner = env_f.owner()
    _, read = damaged_after_save(
        # The producer of the revision is `RecentMonitoring.configure`; the test writes `cadence_minutes`.
        env_f, "UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{cadence_minutes}',%s::jsonb)", cadence, owner=owner)
    assert read['current_support'] == 'available'
    points = env_f.points(owner, (env_f.b, env_f.w))
    assert points[env_f.w]['value'] is None and points[env_f.w]['reason'] == 'window_unreadable'


@pytest.mark.parametrize(('field', 'value'), [('route', '[]'), ('route', '{}'), ('route', '5'), ('route', 'true'), ('synthetic', '"false"')])
def test_e121_a_damaged_route_or_synthetic_flag(env_f, field, value):
    # The producer of the window is `RecentMonitoring.poll`; the test writes one acquisition value.
    damaged_after_save(env_f, "UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,ARRAY[%s],%s::jsonb) WHERE id=%s", field, value, env_f.w)


def test_e121_a_long_route_text_is_incomparable_not_damage(env_f):
    # The producer of the window is `RecentMonitoring.poll`; the test writes a 5,000-character route.
    env_f.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{route}',to_jsonb(repeat('r',5000))) WHERE id=%s", env_f.w)
    result = assess(env_f.owner(), env_f.w, env_f.b)
    assert result['limitations'] == ['route_incomparable']


def test_e122_the_damage_of_a_measurement_time_leaves_the_volume_method(env_f):
    volume = QuantitativeAlerts(env_f.recent, threshold=VolumeThreshold(1, 1, 2), clock=env_f.clock)
    volume.migrate()
    before = volume.detect(env_f.w, env_f.b, OPERATOR, request_id='v1')
    # The producer of the capture is `RecentMonitoring.poll`; the test writes a time that Python cannot hold.
    env_f.sql("UPDATE recent_x_observations SET metric_measured_at='9999-12-31T23:59:59-05:00'::timestamptz WHERE native_id='101'")
    after = volume.detect(env_f.w, env_f.b, OPERATOR, request_id='v2')
    assert (after['assessment_id'], after['outcome'], after['comparison']) == (before['assessment_id'], before['outcome'], before['comparison'])
    fresh = volume.detect(env_f.w, None, OPERATOR, request_id='v3')
    assert fresh['limitations'] == ['baseline_missing']
    with pytest.raises(StateUnreadable):
        assess(env_f.owner(), env_f.w, env_f.b)


def test_e129_live_publication_after_the_receipt_is_a_known_negative_age(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.live_pair()
    # The producer of the capture is the S19 builder; the test moves one publication time after the receipt time.
    env.sql("UPDATE recent_x_observations SET published_at=%s WHERE native_id='101'", at('08:00'))
    result = assess(env.owner(version=LIVE_PAGE), w, b)
    assert result['limitations'] == ['engagement_sample_below_minimum']
    assert 'measurement_time_unknown' not in result['limitations']
