"""S23 engagement owner: requests, storage, reads, alerts and notifications (AC2, AC5 to AC7, AC10 owner part; real PostgreSQL).

Each SQL change names the producer of the row it changes. Bulk rows copy a row that the owner wrote
(`s20_support.copy_rows`), so their shape is the installed one.
"""

import threading
from dataclasses import replace
from datetime import timedelta

import psycopg
import pytest

from s20_support import copy_rows
from s23_support import AUTOMATION, D, SECOND_OPERATOR, Engagement, Post
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import DAMAGED
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.engagement import LIVE_PAGE, V1, EngagementAlerts
from smi_monitoring.engagement.store import LIVE_SENTENCE, SUPPORT_LOST, SYNTHETIC_SENTENCE, V1_SENTENCE
from smi_monitoring.recent import RecentMonitoring
from test_recent_monitoring import OPERATOR, POLICY, READER, campaigns, monitoring, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
__all__ = ['campaigns', 'monitoring']
TABLES = ('monitoring_engagement_assessments', 'monitoring_engagement_requests', 'monitoring_engagement_alerts')


@pytest.fixture
def env(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    env.b, env.w = env.fixture_f()
    return env


def assess(owner, detection, baseline, request_id='r1', actor=OPERATOR):
    return owner.assess_with_disposition(detection, baseline, actor, request_id=request_id)


def refused(env, call, code):
    """Return after one call that raises `code` and changes no engagement row."""
    before = env.table_rows()
    with pytest.raises(EvidenceError) as raised:
        call()
    assert raised.value.code == code
    assert env.table_rows() == before


def policy(env, version, **changes):
    env.recent.set_policy({**POLICY, **changes}, OPERATOR, expected_version=version)


# AC2: actor, definition and argument order.

def test_ac2_assess_refusals_in_the_order_of_the_volume_owner(env):
    owner = env.owner()
    refused(env, lambda: owner.assess(env.w, env.b, READER, request_id='r'), 'monitoring_operator_required')
    refused(env, lambda: owner.assess(env.w, env.b, AUTOMATION, request_id='r'), 'monitoring_operator_required')
    refused(env, lambda: env.owner(definition=None).assess('x', env.b, READER, request_id=''), 'monitoring_operator_required')
    refused(env, lambda: env.owner(definition=None).assess('x', env.b, OPERATOR, request_id=''), 'engagement_definition_unconfigured')
    refused(env, lambda: owner.assess('x', env.b, OPERATOR, request_id=''), 'invalid_detection_request')
    refused(env, lambda: owner.assess('x', env.b, OPERATOR, request_id='r' * 201), 'invalid_detection_request')
    refused(env, lambda: owner.assess(env.w, env.b, OPERATOR, request_id=5), 'invalid_detection_request')
    refused(env, lambda: owner.assess('ABC', env.b, OPERATOR, request_id='r'), 'invalid_monitoring_window_id')
    refused(env, lambda: owner.assess(env.w, 7, OPERATOR, request_id='r'), 'invalid_monitoring_window_id')
    assert owner.assess(env.w, env.b, OPERATOR, request_id='r' * 200)['outcome'] == 'significant_change'


def test_e142_g23_a_named_automation_may_assess(env):
    owner = env.owner(automations=frozenset({AUTOMATION.actor_id}))
    result = assess(owner, env.w, env.b, actor=AUTOMATION)
    assert result['status'] == 'assessed' and result['assessment']['actor_kind'] == 'automation'
    other = env.owner(automations=frozenset({'someone-else'}))
    refused(env, lambda: other.assess(env.w, env.b, AUTOMATION, request_id='r2'), 'monitoring_operator_required')


# AC2: requests and pairs.

def test_e43_e45_e46_requests_and_pairs(env):
    owner = env.owner()
    first = assess(owner, env.w, env.b, 'R')
    assert first['status'] == 'assessed'
    b2 = env.window('05:00', env.posts((1, 2, 3), first=301))
    refused(env, lambda: owner.assess(env.w, b2, OPERATOR, request_id='R'), 'detection_request_conflict')  # E43
    refused(env, lambda: owner.assess(env.w, env.b, SECOND_OPERATOR, request_id='R'), 'detection_request_conflict')  # E45
    replay = assess(owner, env.w, env.b, 'R')
    assert replay['status'] == 'duplicate' and replay['assessment']['assessment_id'] == first['assessment']['assessment_id']
    second = assess(owner, env.w, env.b, 'R2')  # E46
    assert second['status'] == 'duplicate' and second['assessment']['assessment_id'] == first['assessment']['assessment_id']
    assert env.table_rows() == {'monitoring_engagement_assessments': 1, 'monitoring_engagement_requests': 2, 'monitoring_engagement_alerts': 1}
    assert owner.requested(['R', 'R2', 'R3', 5], OPERATOR) == frozenset({'R', 'R2'})
    assert owner.requested([], OPERATOR) == frozenset()


def test_e44_a_replay_after_display_denial_is_a_duplicate(env):
    owner = env.owner()
    first = assess(owner, env.w, env.b, 'R')
    policy(env, 1, can_display=False)
    replay = assess(owner, env.w, env.b, 'R')
    assert replay['status'] == 'duplicate' and replay['assessment']['assessment_id'] == first['assessment']['assessment_id']
    assert replay['assessment']['current_support'] == 'unavailable'


def test_e47_the_definition_is_checked_before_the_saved_request(env):
    assess(env.owner(), env.w, env.b, 'R')
    refused(env, lambda: env.owner(definition=None).assess(env.w, env.b, OPERATOR, request_id='R'), 'engagement_definition_unconfigured')


def test_e42_e5_a_changed_definition_makes_a_new_pair(env):
    first = assess(env.owner(), env.w, env.b, 'R')['assessment']
    changed = env.owner(definition=replace(D, minimum_increase=6))
    second = assess(changed, env.w, env.b, 'R2')
    assert second['status'] == 'assessed' and second['assessment']['assessment_id'] != first['assessment_id']
    assert second['assessment']['method']['definition']['minimum_increase'] == 6
    kept = env.read(changed, first['assessment_id'])
    assert kept['method']['definition']['minimum_increase'] == 5 and kept['outcome'] == 'significant_change'


def test_e41_a_saved_live_page_result_keeps_its_version(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.live_pair()
    saved = assess(env.owner(version=LIVE_PAGE), w, b)['assessment']
    read = env.read(env.owner(version=V1), saved['assessment_id'])
    assert read['method']['version'] == LIVE_PAGE and read['outcome'] == 'significant_change'
    assert read['comparison']['label'] == 'young_age' and read['limitations'] == []


def test_e135_g17_an_unknown_or_foreign_window(env, stack, tmp_path):
    owner = env.owner()
    unknown = '00000000-0000-4000-8000-000000000001'
    refused(env, lambda: owner.assess(unknown, env.b, OPERATOR, request_id='R'), 'monitoring_window_not_found')
    refused(env, lambda: owner.assess(env.w, unknown, OPERATOR, request_id='R'), 'monitoring_window_not_found')
    refused(env, lambda: owner.assess(unknown, env.b, OPERATOR, request_id='R'), 'monitoring_window_not_found')
    other = RecentMonitoring(stack[0], 'other', route=env.recent.route, operators=frozenset({'monitoring-operator'}), clock=env.clock)
    other_actor = OPERATOR.__class__('other', 'monitoring-operator', 'human')
    other.set_policy(POLICY, other_actor, expected_version=0)
    other.configure('cushion', env.settings, other_actor, expected_version=0, request_id='other-topic')
    foreign = other.poll('cushion', '2026-10-28T07:00:00+00:00', other_actor)['window_id']
    refused(env, lambda: owner.assess(foreign, env.b, OPERATOR, request_id='R'), 'monitoring_window_not_found')
    assert env.table_rows()['monitoring_engagement_requests'] == 0


# AC2: concurrency (G29) and atomic alerts.

def test_e48_two_threads_at_the_workspace_lock(env):
    owner = env.owner()
    barrier, results, errors = threading.Barrier(2), {}, []

    def call(request_id):
        try:
            barrier.wait(timeout=30)
            results[request_id] = assess(owner, env.w, env.b, request_id)
        except Exception as error:  # noqa: BLE001 - the test reports each thread error
            errors.append(error)

    threads = [threading.Thread(target=call, args=(name,)) for name in ('R1', 'R2')]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    assert errors == []
    assert sorted(result['status'] for result in results.values()) == ['assessed', 'duplicate']
    assert len({result['assessment']['assessment_id'] for result in results.values()}) == 1
    assert env.table_rows() == {'monitoring_engagement_assessments': 1, 'monitoring_engagement_requests': 2, 'monitoring_engagement_alerts': 1}


def test_e49_two_owner_processes_with_the_runtime_request_id(env):
    request = f'runtime-engagement:{LIVE_PAGE}:{env.w}:{env.b}'
    owners = []
    for _ in range(2):
        recent = RecentMonitoring(env.db, operators=env.recent.operators, clock=env.clock)
        owners.append(EngagementAlerts(recent, definition=D, clock=env.clock, method_version=LIVE_PAGE, automations=frozenset({AUTOMATION.actor_id})))
    barrier, results = threading.Barrier(2), []

    def tick(owner):
        barrier.wait(timeout=30)
        results.append(assess(owner, env.w, env.b, request, actor=AUTOMATION))

    owners[0].migrate()
    threads = [threading.Thread(target=tick, args=(owner,)) for owner in owners]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    assert sorted(result['status'] for result in results) == ['assessed', 'duplicate']
    assert env.table_rows() == {'monitoring_engagement_assessments': 1, 'monitoring_engagement_requests': 1, 'monitoring_engagement_alerts': 1}


def test_e50_a_failed_alert_insert_rolls_back_the_assessment(env):
    owner = env.owner()
    # A fault-only trigger of the test; no product code writes it.
    env.sql("CREATE FUNCTION s23_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 's23 fault'; END $$")
    env.sql('CREATE TRIGGER s23_fault BEFORE INSERT ON monitoring_engagement_alerts FOR EACH ROW EXECUTE FUNCTION s23_fail()')
    with pytest.raises(psycopg.Error):
        assess(owner, env.w, env.b, 'R')
    assert env.table_rows() == {'monitoring_engagement_assessments': 0, 'monitoring_engagement_requests': 0, 'monitoring_engagement_alerts': 0}
    env.sql('DROP TRIGGER s23_fault ON monitoring_engagement_alerts')
    restarted = EngagementAlerts(RecentMonitoring(env.db, operators=env.recent.operators, clock=env.clock), definition=D, clock=env.clock)
    assert assess(restarted, env.w, env.b, 'R')['status'] == 'assessed'
    assert env.table_rows() == {'monitoring_engagement_assessments': 1, 'monitoring_engagement_requests': 1, 'monitoring_engagement_alerts': 1}


# AC2: limits (G27).

def fill_assessments(env, count):
    # The producer of the copied row is `EngagementAlerts.assess`; the copies are made by this statement.
    copy_rows(env.db, 'monitoring_engagement_assessments', count, "jsonb_build_object('id',gen_random_uuid(),'pair_digest',gen_random_uuid()::text)")


def fill_requests(env, count):
    # The producer of the copied row is `EngagementAlerts.assess`; the copies are made by this statement.
    copy_rows(env.db, 'monitoring_engagement_requests', count, "jsonb_build_object('request_id','fill-'||n)")


def test_e51_e146_the_assessment_limit(env):
    owner = env.owner()
    assess(owner, env.w, env.b, 'R')
    fill_assessments(env, 4998)
    assert assess(owner, env.w, None, 'R-4999')['status'] == 'assessed'  # the 5,000th
    with env.db.connect() as connection:
        assert not owner.accepts_assessment(env.recent.snapshot(connection))
    refused(env, lambda: owner.assess(env.b, None, OPERATOR, request_id='R-new'), 'monitoring_assessment_limit')
    assert assess(owner, env.w, env.b, 'R')['status'] == 'duplicate'      # exact replay
    assert assess(owner, env.w, env.b, 'R-again')['status'] == 'duplicate'  # new request ID for a saved pair


def test_e52_e146_the_request_limit(env):
    owner = env.owner()
    assess(owner, env.w, env.b, 'R')
    fill_requests(env, 19999)
    with env.db.connect() as connection:
        assert not owner.accepts_assessment(env.recent.snapshot(connection))
    refused(env, lambda: owner.assess(env.w, None, OPERATOR, request_id='R-new'), 'monitoring_detection_request_limit')
    refused(env, lambda: owner.assess(env.w, env.b, OPERATOR, request_id='R-again'), 'monitoring_detection_request_limit')
    assert assess(owner, env.w, env.b, 'R')['status'] == 'duplicate'


def test_ac2_accepts_assessment(env):
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        assert env.owner().accepts_assessment(moment)
        assert not env.owner(definition=None).accepts_assessment(moment)


# AC6: current support, damaged stored values and the input digest.

def test_e84_a_withdrawn_counted_capture(env):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    env.recent.withdraw('103', OPERATOR)
    read = env.read(owner, saved['assessment_id'])
    assert (read['current_support'], read['comparison'], read['outcome']) == ('unavailable', None, 'significant_change')
    assert read['limitations'] == ['source_support_unavailable']
    [notice] = owner.notifications(OPERATOR)
    assert notice['current_support'] == 'unavailable' and notice['message'] == SUPPORT_LOST


def test_e136_g18_display_denial_stores_the_real_outcome(env):
    policy(env, 1, can_display=False)
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    assert saved['outcome'] == 'significant_change' and saved['alert_id']
    assert (saved['current_support'], saved['comparison']) == ('unavailable', None)
    [row] = env.rows('SELECT limitations FROM monitoring_engagement_assessments')
    assert row['limitations'] == []


def test_e137_g19_a_withdrawn_out_of_band_post_withholds_the_comparison(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((1, 2, 3, 4, 100), first=1))
    w = env.window('07:00', [*env.posts((10, 12, 15, 20, 22), first=101), *env.posts((1, 1), first=201, age=6000)])
    owner = env.owner()
    saved = assess(owner, w, b)['assessment']
    assert saved['comparison']['detection']['out_of_band'] == 2
    env.recent.withdraw('201', OPERATOR)
    read = env.read(owner, saved['assessment_id'])
    assert (read['current_support'], read['comparison']) == ('unavailable', None)
    assert env.points(owner, (w,))[w]['reason'] == 'assessment_not_usable'


def test_e138_g20_a_purged_capture_adds_only_the_support_code(env):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    # The producer of the capture is `RecentMonitoring.poll`; the test purges it as the retention rule does.
    env.sql("UPDATE recent_x_observations SET body=NULL,purged_reason='retention_expired' WHERE native_id='102'")
    read = env.read(owner, saved['assessment_id'])
    assert read['limitations'] == ['source_support_unavailable'] and read['comparison'] is None


def test_e66_a_changed_input_digest(env):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    # The producer of the row is `EngagementAlerts.assess`; the test writes the digest.
    env.sql("UPDATE monitoring_engagement_assessments SET input_digest='z'")
    read = env.read(owner, saved['assessment_id'])
    assert read['limitations'] == ['assessment_input_changed'] and read['comparison'] is None and read['current_support'] == 'available'


@pytest.mark.parametrize('stored', ['"x"', '[' * 10000 + ']' * 10000, '[1]'])
def test_e63_a_damaged_limitations_list(env, stored):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    # The producer of the row is `EngagementAlerts.assess`; the test writes the list.
    env.sql('UPDATE monitoring_engagement_assessments SET limitations=%s::jsonb', stored)
    read = env.read(owner, saved['assessment_id'])
    assert read['limitations'] is DAMAGED and read['comparison'] is None


@pytest.mark.parametrize('stored', ['true', '{}', '9' * 5000, '{"version": "matched-age-engagement-v9"}'])
def test_e64_an_unreadable_method_document(env, stored):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    # The producer of the row is `EngagementAlerts.assess`; the test writes the method document.
    env.sql('UPDATE monitoring_engagement_assessments SET method=%s::jsonb', stored)
    read = env.read(owner, saved['assessment_id'])
    assert read['limitations'] == ['method_version_unsupported'] and read['current_support'] == 'unavailable' and read['comparison'] is None


@pytest.mark.parametrize(('key', 'value'), [('reference_age_seconds', '0'), ('age_tolerance_seconds', '3601'), ('minimum_ratio', '1'),
                                            ('metric', '"view_count"'), ('missing_value_policy', '"drop"'), ('minimum_sample_posts', '0'),
                                            ('reference_age_seconds', '"3600"')])
def test_e65_e154_g35_a_refused_stored_definition(env, key, value):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    # The producer of the row is `EngagementAlerts.assess`; the test writes one definition value.
    env.sql("UPDATE monitoring_engagement_assessments SET method=jsonb_set(method,ARRAY['definition',%s],%s::jsonb)", key, value)
    read = env.read(owner, saved['assessment_id'])
    assert read['comparison'] is None and read['outcome'] == 'significant_change' and read['limitations'] == []
    point = env.points(owner, (env.w,))[env.w]
    assert point['value'] == 15 and point['assessment_id'] is None and point['comparison']['state'] == 'not_assessed'
    assert env.newest(owner, [env.w]) == {}


def test_e119_g3_replays_after_damage_return_the_marked_document(env):
    owner = env.owner()
    saved = assess(owner, env.w, env.b, 'R')['assessment']
    for value in ('9' * 5000, '"5"'):
        # The producer of the body is `RecentMonitoring.poll`; the test writes the value.
        env.sql("UPDATE recent_x_observations SET body=jsonb_set(body,'{metrics,like_count}',%s::jsonb) WHERE native_id='101'", value)
        for request in ('R', 'R2'):
            replay = assess(owner, env.w, env.b, request)
            assert replay['status'] == 'duplicate' and replay['assessment']['assessment_id'] == saved['assessment_id']
            assert replay['assessment']['comparison'] is None


def test_e149_g30_policy_expiry_and_retention_by_the_recent_clock(env):
    policy(env, 1, expires_at=(env.clock.at + timedelta(seconds=1)).isoformat())
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    assert saved['current_support'] == 'available' and saved['comparison'] is not None
    env.clock.advance(seconds=2)
    later = assess(env.owner(definition=replace(D, minimum_increase=6)), env.w, env.b, 'R2')['assessment']
    assert later['limitations'] == ['source_support_unavailable'] and later['outcome'] == 'not_assessable'
    read = env.read(owner, saved['assessment_id'])
    assert (read['current_support'], read['comparison']) == ('unavailable', None)


def test_e149_a_past_retention_end_withholds_the_comparison(env):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    # The producer of the capture is `RecentMonitoring.poll`; the test moves its retention end before the clock.
    env.sql("UPDATE recent_x_observations SET retain_until=%s WHERE native_id='104'", env.clock.at - timedelta(seconds=1))
    read = env.read(owner, saved['assessment_id'])
    assert (read['current_support'], read['comparison'], read['limitations']) == ('unavailable', None, ['source_support_unavailable'])


# AC7: alerts and notifications.

def test_ac7_only_a_significant_change_has_an_alert(env):
    owner = env.owner()
    assert assess(owner, env.w, None)['assessment']['alert_id'] is None
    quiet = env.window('08:00', env.posts((10, 12, 15, 20, 22), first=201))
    assert assess(owner, quiet, env.w, 'r2')['assessment']['outcome'] == 'no_change'
    crossed = assess(owner, env.w, env.b, 'r3')['assessment']
    assert env.table_rows()['monitoring_engagement_alerts'] == 1
    [notice] = owner.notifications(OPERATOR)
    assert notice == {'notification_id': crossed['notification_id'], 'alert_id': crossed['alert_id'], 'created_at': crossed['recorded_at'],
                      'href': '/monitoring/engagement-assessments/' + crossed['assessment_id'],
                      'message': V1_SENTENCE.format(b='3', d='15'), 'current_support': 'available', 'kind': 'engagement'}
    with env.db.connect() as connection:
        assert owner.alert_assessment(connection, crossed['alert_id']) == crossed['assessment_id']
        assert owner.alert_assessment(connection, crossed['assessment_id']) is None
    assert owner.read_alert(crossed['alert_id'], READER)['assessment_id'] == crossed['assessment_id']
    with pytest.raises(EvidenceError) as raised:
        owner.read_alert(crossed['assessment_id'], READER)
    assert raised.value.code == 'monitoring_alert_not_found'


def test_e151_g32_the_four_sentences(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    v1 = env.owner()
    assess(v1, w, b)
    assert [notice['message'] for notice in v1.notifications(OPERATOR)] == ['Synthetic sample matched-age engagement threshold crossed: median likes 3 → 15. Market coverage is unknown.']
    live_page = env.owner(version=LIVE_PAGE)
    assess(live_page, w, b, 'r2')
    messages = [notice['message'] for notice in live_page.notifications(OPERATOR)]
    assert 'Synthetic sample engagement threshold crossed: median likes 3 → 15. Market coverage is unknown.' in messages
    lb, lw = env.live('09:00', (2, 3, 4), first=301), env.live('10:00', (20, 30, 40), first=401)
    assess(live_page, lw, lb, 'r3')
    assert live_page.notifications(OPERATOR)[0]['message'] == (
        'X recent-search sample young-age engagement threshold crossed: median likes 3 → 30 (age is an upper bound from the receipt time). '
        'Market coverage is unknown.')
    hb = env.window('11:00', env.posts((2, 3), first=501))
    hw = env.window('12:00', env.posts((10, 11), first=601))
    assess(env.owner(definition=replace(D, minimum_sample_posts=2)), hw, hb, 'r4')
    assert v1.notifications(OPERATOR)[0]['message'] == 'Synthetic sample matched-age engagement threshold crossed: median likes 2.5 → 10.5. Market coverage is unknown.'
    env.recent.withdraw('601', OPERATOR)
    assert v1.notifications(OPERATOR)[0]['message'] == 'Retained X engagement alert. Current support unavailable; no current engagement claim.'
    assert {SUPPORT_LOST, V1_SENTENCE, SYNTHETIC_SENTENCE, LIVE_SENTENCE} == {
        'Retained X engagement alert. Current support unavailable; no current engagement claim.',
        'Synthetic sample matched-age engagement threshold crossed: median likes {b} → {d}. Market coverage is unknown.',
        'Synthetic sample engagement threshold crossed: median likes {b} → {d}. Market coverage is unknown.',
        'X recent-search sample young-age engagement threshold crossed: median likes {b} → {d} (age is an upper bound from the receipt time). Market coverage is unknown.'}


def test_ac7_notifications_keep_the_newest_100(env):
    owner = env.owner()
    assess(owner, env.w, env.b)
    # The producer of the copied rows is `EngagementAlerts.assess`; the copies and their alerts are made by these statements.
    fill_assessments(env, 100)
    env.sql("INSERT INTO monitoring_engagement_alerts(id,assessment_id,notification_id,created_at) SELECT gen_random_uuid(),a.id,gen_random_uuid(),"
            "a.recorded_at-make_interval(secs=>row_number() OVER (ORDER BY a.id)) FROM monitoring_engagement_assessments a "
            "WHERE NOT EXISTS (SELECT 1 FROM monitoring_engagement_alerts l WHERE l.assessment_id=a.id)")
    notices = owner.notifications(OPERATOR)
    assert len(notices) == 100 and env.table_rows()['monitoring_engagement_alerts'] == 101
    assert notices == sorted(notices, key=lambda notice: notice['created_at'], reverse=True)


# AC10 owner part: points and newest assessments.

def test_e87_points_of_fixture_f(env):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    points = env.points(owner, (env.b, env.w))
    assert {key: points[env.b][key] for key in ('value', 'unit', 'bound', 'numerator', 'denominator', 'measurement_age_seconds', 'reason')} == {
        'value': 3, 'unit': 'likes', 'bound': 'exact', 'numerator': None, 'denominator': 5, 'measurement_age_seconds': 3600, 'reason': None}
    assert points[env.b]['assessment_id'] is None and points[env.b]['comparison']['state'] == 'not_assessed'
    assert points[env.w]['assessment_id'] == saved['assessment_id']
    assert points[env.w]['comparison'] == {'state': 'available', 'outcome': 'significant_change', 'assessment_id': saved['assessment_id'], 'baseline_window_id': env.b}
    assert len(points[env.w]['support_ids']) == 5 and set(points[env.w]['support_ids']) <= {row['observation_id'] for row in env.members(env.w)}


def test_e88_e141_points_of_windows_with_a_limitation(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    owner = env.owner(version=LIVE_PAGE)
    two = env.window('06:00', env.posts((1, 2), first=1))
    partial = env.window('07:00', env.posts((1, 2, 3), first=101), coverage='partial')
    saturated = env.live('08:00', (1, 2, 3), first=201, pagination_remaining=True)
    withheld = env.window('09:00', [*env.posts((1, 2, 3), first=301), Post('399', None, metrics={'repost_count': 1})])
    points = env.points(owner, (two, partial, saturated))
    assert all(point['value'] is None and point['reason'] == 'assessment_not_usable' and point['bound'] is None for point in points.values())
    withhold = env.owner(version=LIVE_PAGE, definition=replace(D, missing_value_policy='withhold'))
    assert env.points(withhold, (withheld,))[withheld]['reason'] == 'assessment_not_usable'
    assert env.points(owner, (withheld,))[withheld]['value'] == 2


def test_e139_g21_equal_recorded_at_takes_the_greater_id(env):
    owner = env.owner()
    b2 = env.window('05:00', env.posts((1, 2, 3), first=301))
    ids = {assess(owner, env.w, baseline, f'r-{index}')['assessment']['assessment_id'] for index, baseline in enumerate((env.b, b2))}
    assert len({row['recorded_at'] for row in env.rows('SELECT recorded_at FROM monitoring_engagement_assessments')}) == 1
    newest = env.newest(owner, [env.w])
    assert newest[env.w]['assessment_id'] == max(ids)
    assert env.points(owner, (env.w,))[env.w]['assessment_id'] == max(ids)


def test_e140_g21_a_changed_configured_definition_is_not_assessed(env):
    assess(env.owner(), env.w, env.b)
    changed = env.owner(definition=replace(D, minimum_increase=6))
    point = env.points(changed, (env.w,))[env.w]
    assert point['value'] == 15 and point['assessment_id'] is None and point['comparison']['state'] == 'not_assessed'
    assert env.newest(changed, [env.w]) == {}


def test_e86_the_comparison_of_a_withdrawn_window_is_withheld(env):
    owner = env.owner()
    saved = assess(owner, env.w, env.b)['assessment']
    env.recent.withdraw('101', OPERATOR)
    point = env.points(owner, (env.w,))[env.w]
    assert point['comparison'] == {'state': 'withheld', 'outcome': None, 'assessment_id': saved['assessment_id'], 'baseline_window_id': None}


def test_ac2_page_history_newest_first_with_a_position(env):
    owner = env.owner()
    first = assess(owner, env.w, env.b)['assessment']
    env.clock.advance(seconds=1)
    second = assess(owner, env.w, None, 'r2')['assessment']
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        rows, count = owner.page(moment, limit=1)
        assert count == 2 and [row['assessment_id'] for row in rows] == [second['assessment_id']]
        rest, _ = owner.page(moment, before=(rows[0]['position'], rows[0]['assessment_id']), limit=5)
        assert [row['assessment_id'] for row in rest] == [first['assessment_id']]
        topic = moment.topic('cushion')
        assert owner.page(moment, topic=str(topic['id']))[1] == 2
        assert owner.page(moment, topic='00000000-0000-4000-8000-000000000009') == ([], 0)


def test_ac2_assessment_not_found(env):
    owner = env.owner()
    volume = QuantitativeAlerts(env.recent, threshold=VolumeThreshold(1, 1, 2), clock=env.clock)
    volume.migrate()
    volume_id = volume.detect(env.w, env.b, OPERATOR, request_id='v')['assessment_id']
    for identity in ('00000000-0000-4000-8000-000000000001', volume_id, 'not-a-uuid'):
        with pytest.raises(EvidenceError) as raised:
            env.read(owner, identity)
        assert raised.value.code == 'monitoring_assessment_not_found'


# G26: a database migrated before S23.

def test_e145_g26_reads_without_the_engagement_tables(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    volume = QuantitativeAlerts(env.recent, threshold=VolumeThreshold(1, 1, 2), clock=env.clock)
    volume.migrate()
    owner = env.owner(migrate=False)
    assert owner.requested(['R'], OPERATOR) == frozenset()
    assert owner.notifications(OPERATOR) == []
    assert env.newest(owner, [w]) == {}
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        assert owner.page(moment) == ([], 0)
        assert owner.accepts_assessment(moment) is False
        assert owner.alert_assessment(connection, '00000000-0000-4000-8000-000000000001') is None
        for call, code in ((lambda: owner.assessment(moment, '00000000-0000-4000-8000-000000000001'), 'monitoring_assessment_not_found'),):
            with pytest.raises(EvidenceError) as raised:
                call()
            assert raised.value.code == code
    with pytest.raises(EvidenceError) as raised:
        owner.read_alert('00000000-0000-4000-8000-000000000001', OPERATOR)
    assert raised.value.code == 'monitoring_alert_not_found'
    points = env.points(owner, (b, w))
    assert [point['value'] for point in points.values()] == [3, 15]
    assert all(point['comparison']['state'] == 'not_assessed' for point in points.values())
    assert env.table_rows() == {}
    with pytest.raises(psycopg.errors.UndefinedTable):
        owner.assess(w, b, OPERATOR, request_id='R')
    assert env.table_rows() == {}


def test_ac2_monitoring_store_migrate_installs_the_tables(monitoring):
    """The shared fixture runs `MonitoringStore.migrate` twice; the engagement tables exist and are empty."""
    store, _ = monitoring
    with store.db.connect() as connection:
        for table in TABLES:
            assert connection.execute('SELECT count(*) AS n FROM ' + table).fetchone()['n'] == 0  # noqa: S608 - fixed table names


def test_unconfigured_points_are_empty(env):
    assert env.points(env.owner(definition=None), (env.w,)) == {}
