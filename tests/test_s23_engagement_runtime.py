"""S23 AC8 and G23 to G25: the runtime engagement component over real PostgreSQL and simulated X HTTPS.

Each window comes from `RecentPolling.run_due` through the runtime (or a polling-only runtime) with a
simulated reply; nothing calls a provider. Each SQL change names the producer of the row it changes.
"""

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import psycopg
from psycopg import sql
import pytest

from live_x_support import x_post
from runtime_support import RUNTIME, Clock, Harness, settings
from s23_support import D
from smi_costs import CostScope, UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.engagement import LIVE_PAGE, EngagementAlerts
from smi_monitoring.polling import RecentPolling
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.recent.rules import StateUnreadable
from smi_runtime import LocalRuntime
from test_costs import END as PERIOD_END, START as PERIOD_START
from test_live_recent import boundary, enabled
from test_recent_monitoring import END, NOW, OPERATOR, POLICY, READER, SETTINGS, fixture_route

# Window and cadence 60 minutes, so neighbour windows do not overlap and a live pair is assessable.
TOPIC = {**SETTINGS, 'window_minutes': 60}
BASELINE_LIKES, DETECTION_LIKES = (2, 3, 4), (20, 30, 40)


class Live:
    """One activated topic `cushion` polled by the runtime automation; the engagement owner runs at LIVE_PAGE with definition D."""

    def __init__(self, stack, tmp_path, monkeypatch, *, definition=D):
        self.db = stack[0]
        self.clock = Clock(NOW + timedelta(minutes=1))
        self.recent = RecentMonitoring(self.db, route=fixture_route(tmp_path), operators=frozenset({OPERATOR.actor_id}), clock=self.clock)
        self.recent.migrate()
        self.recent.set_policy(POLICY, OPERATOR, expected_version=0)
        self.recent.configure('cushion', TOPIC, OPERATOR, expected_version=0, request_id='topic-1')
        costs = UsageAccounting(self.db)
        costs.migrate()
        costs.configure_scope(CostScope('recent-x', 'x', 'recent-search', 'metered', 'USD', PERIOD_START, PERIOD_END,
            unit='declared-post-bound', unit_rate='0.005', rate_version='test-only', measurement_basis='provider_reported'), OPERATOR)
        costs.configure_route('x-recent-search', 'recent-x', OPERATOR, max_units=10)
        costs.configure_ceiling('recent-x', OPERATOR, amount='10', currency='USD', period_start=PERIOD_START, period_end=PERIOD_END)
        self.polling = RecentPolling(self.recent, config=enabled(), workers=frozenset({RUNTIME.actor_id}))
        self.polling.migrate()
        self.polling.activate('cushion', OPERATOR, expected_topic_version=1, first_window_end=END, request_id='activate-1')
        self.replies, self.native = [], 0
        self.sent = boundary(monkeypatch, self.replies)
        self.alerts = QuantitativeAlerts(self.recent, threshold=VolumeThreshold(2, 3, 2), automations=frozenset({RUNTIME.actor_id}))
        self.alerts.migrate()
        self.engagement = self.owner(definition=definition)
        self.engagement.migrate()

    def owner(self, *, definition=D):
        """A new engagement owner over its own recent owner, as another process composes it."""
        recent = RecentMonitoring(self.db, operators=self.recent.operators, clock=self.clock)
        return EngagementAlerts(recent, definition=definition, clock=self.clock, method_version=LIVE_PAGE, automations=frozenset({RUNTIME.actor_id}))

    def owners(self, **changes):
        return {'polling': self.polling, 'recent': self.recent, 'alerts': self.alerts, 'engagement': self.engagement, **changes}

    def reply(self, likes):
        """Queue one reply: one post for each value of `likes`, published 3,600 s before the receipt time."""
        def answer():
            published = (self.clock() - timedelta(seconds=3600)).isoformat().replace('+00:00', 'Z')
            data = []
            for value in likes:
                self.native += 1
                data.append(x_post(self.native, published, f'cushion live {self.native}',
                                   public_metrics={'like_count': value, 'repost_count': 0, 'reply_count': 0}))
            return 200, {'data': data, 'meta': {'result_count': len(data)}}
        self.replies.append(answer)

    def windows(self):
        """Return the collected window IDs, oldest first."""
        return [o['window_id'] for o in sorted(self.polling.read('cushion', READER)['occurrences'], key=lambda o: o['window_end'])
                if o['window_id']]

    def rows(self, table):
        with self.db.connect() as connection:
            return connection.execute(sql.SQL('SELECT * FROM {}').format(sql.Identifier(table))).fetchall()

    def engagement_rows(self):
        return (len(self.rows('monitoring_engagement_assessments')), len(self.rows('monitoring_engagement_alerts')))


def request_id(detection, baseline):
    return f'runtime-engagement:{LIVE_PAGE}:{detection}:{baseline}'


def collect_two(live, rt):
    """Collect B (12:00) then W (13:00) through the runtime; return the second tick result."""
    live.reply(BASELINE_LIKES)
    rt.tick(RUNTIME)
    live.clock.advance(3600)
    live.reply(DETECTION_LIKES)
    return rt.tick(RUNTIME)


def collect_with_polling_only(h, live):
    with h.runtime(settings(components=('polling',), max_polls=1), clock=live.clock, **live.owners()) as rt:
        collect_two(live, rt)
    baseline, detection = live.windows()
    return baseline, detection


# E82, AC8: volume and engagement in one tick, the exact request ID, no second call.

def test_e82_volume_and_engagement_each_assess_the_new_window_once(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling', 'volume', 'engagement'), max_polls=1), clock=live.clock, **live.owners()) as rt:
        live.reply(BASELINE_LIKES)
        first = rt.tick(RUNTIME)
        live.clock.advance(3600)
        live.reply(DETECTION_LIKES)
        second = rt.tick(RUNTIME)
        live.clock.advance(60)
        third = rt.tick(RUNTIME)
    first_engagement = first['components']['engagement']
    assert (first_engagement['state'], first_engagement['reason'], first_engagement['waiting']) == ('waiting', 'engagement_baseline_unavailable', 1)
    assert first['components']['volume']['reason'] == 'volume_baseline_unavailable'
    baseline, detection = live.windows()
    engagement = second['components']['engagement']
    assert (engagement['state'], engagement['attempted'], engagement['failed'], engagement['reason']) == ('healthy', 1, 0, None)
    assert second['components']['volume']['attempted'] == 1
    assert list(second['components']) == ['polling', 'volume', 'engagement']
    assessments = live.rows('monitoring_engagement_assessments')
    assert [(str(r['detection_window_id']), str(r['baseline_window_id']), r['outcome'], r['recorded_by'], r['actor_kind'])
            for r in assessments] == [(detection, baseline, 'significant_change', 'local-runtime', 'automation')]
    assert len(live.rows('monitoring_engagement_alerts')) == 1
    assert len(live.rows('monitoring_volume_assessments')) == 1
    request = request_id(detection, baseline)
    assert request == f'runtime-engagement:matched-age-engagement-live-page-v1:{detection}:{baseline}'
    assert live.engagement.requested([request], READER) == {request}
    assert [r['request_id'] for r in live.rows('monitoring_engagement_requests')] == [request]
    assert third['components']['engagement']['attempted'] == 0
    assert live.engagement_rows() == (1, 1)


def test_e82_variant_a_restarted_runtime_assesses_a_window_collected_before_the_restart(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    baseline, detection = collect_with_polling_only(h, live)
    assert live.engagement_rows() == (0, 0)
    sent = len(live.sent)
    with h.runtime(settings(components=('polling', 'engagement'), max_polls=1), clock=live.clock, **live.owners()) as rt:
        first = rt.tick(RUNTIME)
        second = rt.tick(RUNTIME)
    assert len(live.sent) == sent
    assert first['components']['engagement']['attempted'] == 1
    assert second['components']['engagement']['attempted'] == 0
    assert [str(r['detection_window_id']) for r in live.rows('monitoring_engagement_assessments')] == [detection]


# E144 (G25): the engagement step walks the windows itself.

def test_e144_engagement_without_volume_pairs_windows_and_waits_for_the_others(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling', 'engagement'), max_polls=1), clock=live.clock, **live.owners()) as rt:
        live.reply(BASELINE_LIKES)
        first = rt.tick(RUNTIME)
        live.clock.advance(3600)
        live.reply(DETECTION_LIKES)
        second = rt.tick(RUNTIME)
        # A skipped cadence: the polling owner writes `next_window_end`; this statement moves it one cadence on.
        with live.db.connect() as connection:
            connection.execute("UPDATE monitoring_poll_activations SET next_window_end=next_window_end + interval '60 minutes'")
        live.clock.advance(7200)
        live.reply(DETECTION_LIKES)
        third = rt.tick(RUNTIME)
    no_previous, paired, after_gap = (first['components']['engagement'], second['components']['engagement'], third['components']['engagement'])
    assert (no_previous['state'], no_previous['reason'], no_previous['attempted']) == ('waiting', 'engagement_baseline_unavailable', 0)
    assert (paired['state'], paired['attempted']) == ('healthy', 1)
    assert (after_gap['state'], after_gap['reason'], after_gap['attempted'], after_gap['waiting']) == ('waiting', 'engagement_baseline_unavailable', 0, 1)
    assert 'volume' not in third['components']
    windows = live.windows()
    assert len(windows) == 3
    assert [(str(r['detection_window_id']), str(r['baseline_window_id'])) for r in live.rows('monitoring_engagement_assessments')] == [(windows[1], windows[0])]
    assert live.rows('monitoring_volume_assessments') == []


def test_e144_variant_engagement_alone_assesses_saved_windows_with_no_polling(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    baseline, detection = collect_with_polling_only(h, live)
    with h.runtime(settings(components=('engagement',)), clock=live.clock, **live.owners(polling=live.polling)) as rt:
        result = rt.tick(RUNTIME)
    assert list(result['components']) == ['engagement']
    assert result['components']['engagement']['attempted'] == 1
    assert [r['request_id'] for r in live.rows('monitoring_engagement_requests')] == [request_id(detection, baseline)]


# E120 runtime part (G4): a damaged cadence gives no pair.

DAMAGED_CADENCES = ['"60"', 'true', '60.0', '0', '-1', '1441', '1e400', '9' * 5000, 'null', '[60]']


@pytest.mark.parametrize('value', DAMAGED_CADENCES, ids=lambda v: v if len(v) < 10 else '5000-digits')
def test_e120_a_damaged_cadence_gives_no_pair_and_waits(stack, tmp_path, monkeypatch, value):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    real = live.polling.run_due

    def run_due(actor):
        result = real(actor)
        if result['status'] == 'collected' and len(live.windows()) == 2:
            # The recent owner writes the revision document; this statement damages its cadence after W is collected.
            with live.db.connect() as connection:
                connection.execute("UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{cadence_minutes}',%s::jsonb)", (value,))
        return result
    live.polling.run_due = run_due
    with h.runtime(settings(components=('polling', 'engagement'), max_polls=1), clock=live.clock, **live.owners()) as rt:
        result = collect_two(live, rt)
    engagement = result['components']['engagement']
    assert (engagement['state'], engagement['reason'], engagement['attempted'], engagement['failed']) == (
        'waiting', 'engagement_baseline_unavailable', 0, 0)
    assert live.engagement_rows() == (0, 0)


def test_e120_control_the_valid_cadence_edges_pair(stack, tmp_path, monkeypatch):
    # Cadence 60 is the stored value of the fixture; the pair forms with it (the control of the damaged forms).
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling', 'engagement'), max_polls=1), clock=live.clock, **live.owners()) as rt:
        result = collect_two(live, rt)
    assert result['components']['engagement']['attempted'] == 1


def test_e120_cadence_rule_accepts_only_integers_1_to_1440():
    from smi_runtime.runtime import _cadence
    assert [_cadence({'cadence_minutes': value}) for value in (1, 60, 1440)] == [1, 60, 1440]
    for value in (0, 1441, -1, True, False, 60.0, '60', None, [60], float('inf'), 10**400):
        assert _cadence({'cadence_minutes': value}) is None, value
    for document in (None, [], 'x', 5, {}):
        assert _cadence(document) is None


# E83, E143 (G24, G24b): a failed engagement item fails only that window.

def _failing_owner(live, error, called):
    original = live.engagement.assess

    def assess(detection, baseline, actor, *, request_id):
        called.append(detection)
        if error is not None:
            raise error
        return original(detection, baseline, actor, request_id=request_id)
    live.engagement.assess = assess


def test_e83_a_state_unreadable_item_fails_only_that_window_and_the_volume_step_runs(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    called = []
    _failing_owner(live, StateUnreadable(), called)
    with h.runtime(settings(components=('polling', 'volume', 'engagement'), max_polls=1), clock=live.clock, **live.owners()) as rt:
        result = collect_two(live, rt)
        again = rt.tick(RUNTIME)
        health = rt.health(RUNTIME)
    engagement = result['components']['engagement']
    assert (engagement['state'], engagement['failed'], engagement['attempted'], engagement['reason']) == ('healthy', 1, 0, 'runtime_item_failed')
    assert result['components']['volume']['attempted'] == 1
    assert len(live.rows('monitoring_volume_assessments')) == 1
    assert live.engagement_rows() == (0, 0)
    assert again['components']['engagement']['failed'] == 0
    assert len(called) == 1
    stored = health['instances'][0]['components']['engagement']
    assert (stored['enabled'], stored['state'], stored['reason']) == (True, 'healthy', None)


@pytest.mark.parametrize('error,reason', [
    (EvidenceError('monitoring_assessment_limit'), 'monitoring_assessment_limit'),
    (EvidenceError('monitoring_detection_request_limit'), 'monitoring_detection_request_limit'),
    (EvidenceError('engagement_definition_unconfigured'), 'engagement_definition_unconfigured'),
    (EvidenceError('detection_request_conflict'), 'detection_request_conflict'),
    (EvidenceError('monitoring_window_not_found'), 'monitoring_window_not_found'),
    (EvidenceError('zzz_unregistered_code'), 'runtime_item_failed'),
    (RuntimeError('simulated owner defect'), 'runtime_item_failed'),
    (ValueError('simulated value defect'), 'runtime_item_failed'),
    (psycopg.OperationalError('simulated lost connection'), 'runtime_item_failed'),
], ids=lambda v: v if isinstance(v, str) else type(v).__name__)
def test_e143_each_raised_assess_is_an_item_failure_with_its_stored_reason(stack, tmp_path, monkeypatch, error, reason):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    baseline, detection = collect_with_polling_only(h, live)
    called = []
    _failing_owner(live, error, called)
    with h.runtime(settings(components=('volume', 'engagement')), clock=live.clock, **live.owners()) as rt:
        first = rt.tick(RUNTIME)
        second = rt.tick(RUNTIME)
    engagement = first['components']['engagement']
    assert (engagement['state'], engagement['failed'], engagement['attempted'], engagement['reason']) == ('healthy', 1, 0, reason)
    assert first['failed'] == 1
    assert first['components']['volume']['attempted'] == 1
    assert (second['components']['engagement']['failed'], second['components']['engagement']['attempted']) == (0, 0)
    assert called == [detection]


def test_e143_the_real_unconfigured_owner_stores_its_code_and_is_not_called_again(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    collect_with_polling_only(h, live)
    unconfigured = live.owner(definition=None)
    with h.runtime(settings(components=('engagement',)), clock=live.clock, **live.owners(engagement=unconfigured)) as rt:
        first = rt.tick(RUNTIME)['components']['engagement']
        second = rt.tick(RUNTIME)['components']['engagement']
    assert (first['state'], first['failed'], first['reason']) == ('healthy', 1, 'engagement_definition_unconfigured')
    assert second['failed'] == 0
    assert live.engagement_rows() == (0, 0)


def test_e143_a_failed_window_does_not_stop_the_next_window(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling',), max_polls=1), clock=live.clock, **live.owners()) as rt:
        collect_two(live, rt)
        live.clock.advance(3600)
        live.reply(DETECTION_LIKES)
        rt.tick(RUNTIME)
    first, second, third = live.windows()
    original, called = live.engagement.assess, []

    def assess(detection, baseline, actor, *, request_id):
        called.append(detection)
        if detection == second:
            raise RuntimeError('simulated owner defect')
        return original(detection, baseline, actor, request_id=request_id)
    live.engagement.assess = assess
    with h.runtime(settings(components=('engagement',)), clock=live.clock, **live.owners()) as rt:
        result = rt.tick(RUNTIME)['components']['engagement']
        again = rt.tick(RUNTIME)['components']['engagement']
    assert (result['state'], result['attempted'], result['failed'], result['reason']) == ('healthy', 1, 1, 'runtime_item_failed')
    assert [(str(r['detection_window_id']), str(r['baseline_window_id'])) for r in live.rows('monitoring_engagement_assessments')] == [(third, second)]
    assert (again['attempted'], again['failed']) == (0, 0)
    assert called == [second, third]


@pytest.mark.parametrize('site', ['engagement.requested', 'polling.collected_windows', 'recent.read_topic'])
def test_ac8_a_raised_candidate_read_fails_the_whole_component_and_counts_nothing(stack, tmp_path, monkeypatch, site):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    collect_with_polling_only(h, live)
    owner, method = site.split('.')
    target = {'engagement': live.engagement, 'polling': live.polling, 'recent': live.recent}[owner]

    def raised(*args, **kwargs):
        raise psycopg.OperationalError('simulated lost connection')
    monkeypatch.setattr(target, method, raised)
    with h.runtime(settings(components=('engagement',)), clock=live.clock, **live.owners()) as rt:
        component = rt.tick(RUNTIME)['components']['engagement']
    assert (component['state'], component['reason'], component['failed']) == ('failing', 'runtime_component_failed', 0)


def test_ac8_the_engagement_step_stops_starting_assessments_at_the_time_budget(stack, tmp_path, monkeypatch):
    from runtime_support import Monotonic
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    collect_with_polling_only(h, live)
    mono, original = Monotonic(), live.engagement.requested

    def requested(ids, actor):
        mono.value += 100
        return original(ids, actor)
    live.engagement.requested = requested
    with h.runtime(settings(components=('engagement',), max_seconds=1), clock=live.clock, monotonic=mono, **live.owners()) as rt:
        component = rt.tick(RUNTIME)['components']['engagement']
    assert (component['attempted'], component['waiting'], component['state']) == (0, 1, 'waiting')
    assert live.engagement_rows() == (0, 0)


@pytest.mark.parametrize('page', [2, 1000], ids=['page-boundary', 'one-page-control'])
def test_ac8_a_deadline_at_a_page_boundary_counts_the_unread_pair(stack, tmp_path, monkeypatch, page):
    # S23-r1 C4: a pair on a page after the deadline counts as waiting (S09 AC5 count rule, S23 AC8, C2.8).
    from runtime_support import Monotonic
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling',), max_polls=1), clock=live.clock, **live.owners()) as rt:
        collect_two(live, rt)
        live.clock.advance(3600)
        live.reply(DETECTION_LIKES)
        rt.tick(RUNTIME)
    first, second, third = live.windows()
    live.engagement.assess(second, first, RUNTIME, request_id=request_id(second, first))
    monkeypatch.setattr('smi_runtime.runtime.VOLUME_PAGE', page)
    mono, original, reads = Monotonic(), live.engagement.requested, []

    def requested(ids, actor):
        if not reads:
            mono.value += 100  # The deadline passes during the first read of the first tick.
        reads.append(list(ids))
        return original(ids, actor)
    live.engagement.requested = requested
    with h.runtime(settings(components=('engagement',), max_seconds=1), clock=live.clock, monotonic=mono, **live.owners()) as rt:
        late = rt.tick(RUNTIME)['components']['engagement']
        assert (late['attempted'], late['waiting'], late['state']) == (0, 1, 'waiting')
        assert live.engagement_rows()[0] == 1
        later = rt.tick(RUNTIME)['components']['engagement']
    assert (later['attempted'], later['waiting'], later['state']) == (1, 0, 'healthy')
    assert sorted((str(r['detection_window_id']), str(r['baseline_window_id'])) for r in live.rows('monitoring_engagement_assessments')) == sorted(
        [(second, first), (third, second)])


# E49 (S23-A03): two runtime instances tick the same new window.

def test_e49_two_runtime_instances_give_one_assessment_and_one_alert(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    collect_with_polling_only(h, live)
    barrier = threading.Barrier(2)
    owners = [live.owner(), live.owner()]
    for owner in owners:
        original = owner.assess

        def assess(detection, baseline, actor, *, request_id, _original=original):
            barrier.wait(timeout=30)  # both instances reach the call before either takes the workspace lock
            return _original(detection, baseline, actor, request_id=request_id)
        owner.assess = assess
    runtimes = [h.runtime(settings(components=('engagement',)), clock=live.clock, digest=f'instance-{n}', **live.owners(engagement=owner))
                for n, owner in enumerate(owners)]

    def tick(rt):
        with rt:
            return rt.tick(RUNTIME)['components']['engagement']
    # The pool re-raises the error of a thread in this thread.
    with ThreadPoolExecutor(max_workers=len(runtimes)) as pool:
        futures = [pool.submit(tick, rt) for rt in runtimes]
        results = [future.result(timeout=90) for future in futures]
    assert [(c['attempted'], c['failed'], c['state']) for c in results] == [(1, 0, 'healthy'), (1, 0, 'healthy')]
    assert live.engagement_rows() == (1, 1)
    assert len(live.rows('monitoring_engagement_requests')) == 1
    with live.db.connect() as connection:
        instances = connection.execute('SELECT count(*) AS n FROM runtime_instances').fetchone()['n']
    assert instances >= 2


# E50: a fault during the runtime tick rolls back; a restart assesses once.

def test_e50_a_failed_alert_insert_in_a_tick_rolls_back_and_a_restart_assesses_once(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    with live.db.connect() as connection:
        # A fault-only trigger of the test; no product code writes it.
        connection.execute("CREATE FUNCTION s23_runtime_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 's23 fault'; END $$")
        connection.execute('CREATE TRIGGER s23_runtime_fault BEFORE INSERT ON monitoring_engagement_alerts FOR EACH ROW EXECUTE FUNCTION s23_runtime_fail()')
    with h.runtime(settings(components=('polling', 'engagement'), max_polls=1), clock=live.clock, **live.owners()) as rt:
        result = collect_two(live, rt)
        again = rt.tick(RUNTIME)
    engagement = result['components']['engagement']
    assert (engagement['state'], engagement['failed'], engagement['reason']) == ('healthy', 1, 'runtime_item_failed')
    assert again['components']['engagement']['failed'] == 0
    assert live.engagement_rows() == (0, 0)
    assert live.rows('monitoring_engagement_requests') == []
    with live.db.connect() as connection:
        connection.execute('DROP TRIGGER s23_runtime_fault ON monitoring_engagement_alerts')
    restarted_owner = live.owner()
    with h.runtime(settings(components=('engagement',)), clock=live.clock, **live.owners(engagement=restarted_owner)) as restarted:
        first = restarted.tick(RUNTIME)['components']['engagement']
        second = restarted.tick(RUNTIME)['components']['engagement']
    assert (first['attempted'], first['failed'], second['attempted']) == (1, 0, 0)
    assert live.engagement_rows() == (1, 1)


# E142 (G23): the composed runtime calls `assess` as its automation.

def test_e142_the_composed_runtime_assesses_as_its_automation(stack, tmp_path, monkeypatch):
    from smi_review.configuration import PilotConfig, compose
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    baseline, detection = collect_with_polling_only(h, live)
    text = f"""version = 1
[database]
schema = "{live.db.schema}"
[monitoring.engagement]
metric = "like_count"
unit = "likes"
statistic = "median"
reference_age_seconds = 3600
age_tolerance_seconds = 900
indexing_delay_seconds = 600
minimum_sample_posts = 3
minimum_increase = 5
minimum_ratio = 2
missing_value_policy = "exclude"
[runtime]
automation_id = "local-runtime"
components = ["engagement"]
restart_policy = "on-failure"
max_backoff_seconds = 600
[runtime.tick]
max_tasks = 3
max_polls = 2
max_concurrency = 2
max_seconds = 30
"""
    path = tmp_path / 'pilot.toml'
    path.write_text(text)
    composed = compose(PilotConfig.load(path), environ={}, dsn=live.db.dsn)
    runtime = composed.runtime(clock=live.clock)
    assert isinstance(runtime, LocalRuntime)
    other = ActorContext('local', 'local-other', 'automation')
    with pytest.raises(EvidenceError) as caught:
        runtime.engagement.assess(detection, baseline, other, request_id='other-automation')
    assert caught.value.code == 'monitoring_operator_required'
    runtime.migrate()
    with runtime:
        component = runtime.tick(RUNTIME)['components']['engagement']
    assert (component['attempted'], component['failed']) == (1, 0)
    assert [(r['recorded_by'], r['actor_kind']) for r in live.rows('monitoring_engagement_assessments')] == [('local-runtime', 'automation')]
    assert [r['request_id'] for r in live.rows('monitoring_engagement_requests')] == [request_id(detection, baseline)]
