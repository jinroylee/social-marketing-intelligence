"""S09 AC5, AC8, AC12: runtime polling through run_due and the volume handler (simulated HTTP)."""

from datetime import timedelta

import pytest
from psycopg.types.json import Jsonb

from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.polling import RecentPolling
from runtime_support import RUNTIME, Clock, Harness, settings
from test_live_recent import boundary, enabled, response, setup_polling
from test_recent_monitoring import NOW, OPERATOR, READER, SETTINGS

METHOD = 'distinct-post-volume-v1'


def _mkdir(path):
    path.mkdir(parents=True, exist_ok=True)
    return path


class Monitoring:
    """Recent topics with operator activations and a runtime-authorized poller and volume owner."""

    def __init__(self, stack, tmp_path, monkeypatch, *, topics=('cushion',), config=None, replies=None):
        self.clock = Clock(NOW + timedelta(minutes=1))
        self.recent, self.operator_poller, self.costs = setup_polling(stack, _mkdir(tmp_path / 'monitoring'), clock=self.clock)
        for key in topics:
            if key != 'cushion':
                self.recent.configure(key, {**SETTINGS, 'query': key}, OPERATOR, expected_version=0, request_id='topic-' + key)
                self.operator_poller.activate(key, OPERATOR, expected_topic_version=1, first_window_end=NOW.isoformat(),
                                              request_id='activate-' + key)
        self.replies = replies if replies is not None else []
        self.sent = boundary(monkeypatch, self.replies)
        self.polling = RecentPolling(self.recent, config=config if config is not None else enabled(), workers=frozenset({RUNTIME.actor_id}))
        self.alerts = QuantitativeAlerts(self.recent, threshold=VolumeThreshold(2, 3, 2), automations=frozenset({RUNTIME.actor_id}))
        self.alerts.migrate()

    def owners(self):
        return {'polling': self.polling, 'recent': self.recent, 'alerts': self.alerts}

    def reply(self, n=1, *, advance=0):
        def answer():
            # Each simulated request takes `advance` seconds, so the shared source cooldown passes.
            self.clock.advance(advance)
            return 200, response()
        for _ in range(n):
            self.replies.append(answer)


def _assessments(db):
    with db.connect() as connection:
        return connection.execute('SELECT detection_window_id,baseline_window_id FROM monitoring_volume_assessments').fetchall()


def test_r5_max_polls_bounds_calls_and_the_next_topic_is_polled_next_tick(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch, topics=('cushion', 'serum', 'toner'))
    m.reply(3, advance=3)
    with h.runtime(settings(components=('polling',), max_polls=2), clock=m.clock, **m.owners()) as rt:
        first = rt.tick(RUNTIME)
        assert first['components']['polling']['attempted'] == 2
        assert len(m.sent) == 2
        second = rt.tick(RUNTIME)
    assert second['components']['polling']['attempted'] == 1
    assert len(m.sent) == 3
    collected = {key for key in ('cushion', 'serum', 'toner') if m.polling.read(key, READER)['occurrences']}
    assert collected == {'cushion', 'serum', 'toner'}


def test_r57_simulated_x_route_reports_the_gate_and_collects_nothing(stack, tmp_path, monkeypatch):
    from smi_monitoring.polling import LiveXConfig
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch, config=LiveXConfig())
    with h.runtime(settings(components=('polling',), max_polls=1), clock=m.clock, **m.owners()) as rt:
        component = rt.tick(RUNTIME)['components']['polling']
    assert (component['state'], component['reason'], component['waiting']) == ('waiting', 'live_x_disabled', 1)
    assert m.sent == []
    assert m.recent.read_topic('cushion', READER)['windows'] == []


def _collect_two(h, m, rt):
    """Collect B (12:00) then D (13:00) through the runtime."""
    m.reply(2)
    rt.tick(RUNTIME)
    m.clock.advance(3600)
    return rt.tick(RUNTIME)


def test_r55_volume_detects_each_window_once_with_the_exact_request_id(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling', 'volume'), max_polls=1), clock=m.clock, **m.owners()) as rt:
        m.reply(1)
        first = rt.tick(RUNTIME)
        assert first['components']['volume']['state'] == 'waiting'
        assert first['components']['volume']['reason'] == 'volume_baseline_unavailable'
        m.clock.advance(3600)
        m.reply(1)
        second = rt.tick(RUNTIME)
        assert second['components']['volume']['attempted'] == 1
        m.clock.advance(60)
        third = rt.tick(RUNTIME)
    assert third['components']['volume']['attempted'] == 0
    occurrences = sorted(m.polling.read('cushion', READER)['occurrences'], key=lambda o: o['window_end'])
    baseline, detection = (o['window_id'] for o in occurrences)
    assert [(str(r['detection_window_id']), str(r['baseline_window_id'])) for r in _assessments(h.db)] == [(detection, baseline)]
    request = f'runtime-volume:{METHOD}:{detection}:{baseline}'
    assert m.alerts.requested([request], READER) == {request}
    reopened = m.alerts.detect(detection, baseline, RUNTIME, request_id=request)
    assert len(_assessments(h.db)) == 1
    assert reopened['assessment_id']


def test_r65_a_window_collected_before_a_process_death_is_handled_after_restart(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling',), max_polls=1), clock=m.clock, **m.owners()) as rt:
        _collect_two(h, m, rt)
    assert _assessments(h.db) == []
    sent = len(m.sent)
    with h.runtime(settings(components=('polling', 'volume'), max_polls=1), clock=m.clock, **m.owners()) as restarted:
        first = restarted.tick(RUNTIME)
        second = restarted.tick(RUNTIME)
    assert len(m.sent) == sent
    assert first['components']['volume']['attempted'] == 1
    assert second['components']['volume']['attempted'] == 0
    assert len(_assessments(h.db)) == 1


def test_r66_a_window_of_an_earlier_activation_is_never_a_baseline(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling', 'volume'), max_polls=1), clock=m.clock, **m.owners()) as rt:
        m.reply(1)
        rt.tick(RUNTIME)
        m.operator_poller.deactivate('cushion', OPERATOR)
        m.clock.advance(3600)
        end = (NOW + timedelta(hours=1)).isoformat()
        m.operator_poller.activate('cushion', OPERATOR, expected_topic_version=1, first_window_end=end, request_id='activate-2')
        m.reply(1)
        result = rt.tick(RUNTIME)
    assert result['components']['volume']['attempted'] == 0
    assert (result['components']['volume']['state'], result['components']['volume']['reason']) == ('waiting', 'volume_baseline_unavailable')
    assert _assessments(h.db) == []
    occurrences = m.polling.read('cushion', READER)['occurrences']
    assert len({o['activation_id'] for o in occurrences}) == 2


def test_volume_stops_starting_detections_at_the_time_budget(stack, tmp_path, monkeypatch):
    from runtime_support import Monotonic
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling',), max_polls=1), clock=m.clock, **m.owners()) as rt:
        _collect_two(h, m, rt)
    mono = Monotonic()
    original = m.alerts.requested

    def requested(ids, actor):
        mono.value += 100
        return original(ids, actor)
    m.alerts.requested = requested
    with h.runtime(settings(components=('volume',), max_seconds=1), clock=m.clock, monotonic=mono, **m.owners()) as rt:
        component = rt.tick(RUNTIME)['components']['volume']
    assert (component['attempted'], component['waiting'], component['state']) == (0, 1, 'waiting')
    assert _assessments(h.db) == []


def test_volume_owner_refusal_counts_the_window_failed_and_skips_it_in_this_instance(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch)
    m.alerts = QuantitativeAlerts(m.recent, threshold=None, automations=frozenset({RUNTIME.actor_id}))
    with h.runtime(settings(components=('polling',), max_polls=1), clock=m.clock, **m.owners()) as rt:
        _collect_two(h, m, rt)
    with h.runtime(settings(components=('volume',)), clock=m.clock, **m.owners()) as rt:
        first = rt.tick(RUNTIME)['components']['volume']
        second = rt.tick(RUNTIME)['components']['volume']
    assert (first['failed'], first['reason'], first['state']) == (1, 'volume_threshold_unconfigured', 'healthy')
    assert second['failed'] == 0


@pytest.mark.parametrize('actor_kind', ['human', 'automation'])
def test_volume_authority_is_only_the_configured_automation(stack, tmp_path, monkeypatch, actor_kind):
    from smi_ingestion.evidence import EvidenceError
    from smi_ingestion.evidence_sets import ActorContext
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling',), max_polls=1), clock=m.clock, **m.owners()) as rt:
        _collect_two(h, m, rt)
    detection, baseline = (o['window_id'] for o in sorted(m.polling.read('cushion', READER)['occurrences'], key=lambda o: o['window_end'], reverse=True))
    with pytest.raises(EvidenceError, match='monitoring_operator_required'):
        m.alerts.detect(detection, baseline, ActorContext('local', 'local-other', actor_kind), request_id='x')


@pytest.mark.parametrize('error', [RuntimeError('simulated owner defect'), OSError('simulated local file error')], ids=['RuntimeError', 'OSError'])
def test_g1_ac5_a_detect_exception_fails_only_that_window_and_it_is_not_called_again(stack, tmp_path, monkeypatch, error):
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch)
    with h.runtime(settings(components=('polling',), max_polls=1), clock=m.clock, **m.owners()) as rt:
        _collect_two(h, m, rt)
        m.reply(1)
        m.clock.advance(3600)
        rt.tick(RUNTIME)
    ends = sorted(m.polling.read('cushion', READER)['occurrences'], key=lambda o: o['window_end'])
    first, second, third = (o['window_id'] for o in ends)
    original, called = m.alerts.detect, []

    def detect(detection, baseline, actor, *, request_id):
        called.append(detection)
        if detection == second:
            raise error
        return original(detection, baseline, actor, request_id=request_id)
    m.alerts.detect = detect
    with h.runtime(settings(components=('volume',)), clock=m.clock, **m.owners()) as rt:
        result = rt.tick(RUNTIME)
        again = rt.tick(RUNTIME)
    volume = result['components']['volume']
    assert (volume['state'], volume['attempted'], volume['failed'], volume['reason']) == ('healthy', 1, 1, 'runtime_item_failed')
    assert [(str(r['detection_window_id']), str(r['baseline_window_id'])) for r in _assessments(h.db)] == [(third, second)]
    assert again['components']['volume']['failed'] == 0
    assert called == [second, third]



def _clone_older_unpaired_windows(db, count, cadence_minutes=60):
    """Add `count` collected windows of the same topic and activation, older than B and two cadences apart."""
    with db.connect() as connection:
        base = connection.execute("SELECT * FROM monitoring_poll_occurrences WHERE state='collected' ORDER BY window_end LIMIT 1").fetchone()
        window = connection.execute('SELECT * FROM monitoring_windows WHERE id=%s', (base['window_id'],)).fetchone()
        connection.execute(
            "WITH series AS (SELECT n, gen_random_uuid() AS wid, %s::timestamptz - (n * 2 * %s) * interval '1 minute' AS ending "
            "FROM generate_series(1, %s) AS n), "
            "windows AS (INSERT INTO monitoring_windows(id,topic_id,revision_id,window_start,window_end,coverage,acquisition,collected_by,imported_at) "
            "SELECT wid,%s,%s,ending - interval '2 hours',ending,%s,%s,%s,%s FROM series RETURNING id,window_end) "
            "INSERT INTO monitoring_poll_occurrences(id,activation_id,workspace_id,topic_key,window_end,topic_revision_id,state,acquisition,"
            "initiated_by,actor_kind,recorded_at,window_id) SELECT gen_random_uuid(),%s,%s,%s,window_end,%s,'collected','{}',%s,%s,now(),id FROM windows",
            (window['window_end'], cadence_minutes, count, window['topic_id'], window['revision_id'], Jsonb(window['coverage']),
             Jsonb(window['acquisition']), window['collected_by'], window['imported_at'],
             base['activation_id'], base['workspace_id'], base['topic_key'], base['topic_revision_id'], base['initiated_by'], base['actor_kind']))
        return connection.execute("SELECT count(*) AS n FROM monitoring_poll_occurrences WHERE state='collected'").fetchone()['n']


def test_ac8_windows_beyond_5000_saved_windows_are_still_detected(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    m = Monitoring(stack, tmp_path, monkeypatch)
    # B and D are collected first (the polling owner keeps at most 1000 attempts per topic, so the 5000 older
    # same-topic windows are added afterwards); then the volume component must still find (D, B).
    with h.runtime(settings(components=('polling',), max_polls=1), clock=m.clock, **m.owners()) as rt:
        _collect_two(h, m, rt)
    assert _clone_older_unpaired_windows(h.db, 5000) == 5002
    with h.runtime(settings(components=('volume',)), clock=m.clock, **m.owners()) as rt:
        result = rt.tick(RUNTIME)
        again = rt.tick(RUNTIME)
    newest = sorted(m.polling.read('cushion', READER)['occurrences'], key=lambda o: o['window_end'], reverse=True)[:2]
    detection, baseline = (o['window_id'] for o in newest)
    assert result['components']['volume']['attempted'] == 1
    assert [(str(r['detection_window_id']), str(r['baseline_window_id'])) for r in _assessments(h.db)] == [(detection, baseline)]
    request = f'runtime-volume:{METHOD}:{detection}:{baseline}'
    assert m.alerts.requested([request], READER) == {request}
    assert again['components']['volume']['attempted'] == 0
