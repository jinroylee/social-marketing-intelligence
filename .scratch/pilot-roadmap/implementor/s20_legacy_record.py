"""One-time recorder of `tests/fixtures/s20`: the legacy monitoring pages at the S20 base, and the M1 answers over the same rows.

The view functions of the retired pages were unchanged since `f42c03f8` when this ran. Each page is the full reply of `ReviewApp.handle`,
with the CSRF token replaced. Copy this file to `tests/` for a run: it imports the test support modules there. `m1.json` holds, for each state, the real M1 answers by route, and the answer of a refused command.
"""

import json
import uuid
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from live_x_support import BASELINE_END, DETECTION_END, live_reply, posts_in, save_live_window
from s20_support import M1, live_topic
from smi_monitoring.recent import RecentMonitoring
from smi_review import ReviewApp
from support.clock import Clock
from live_x_support import CLOCK
from test_recent_monitoring import OPERATOR, POLICY, SETTINGS, fixture_route, no_external_io as recent_no_external_io
from test_s19_live_semantic import positions
from test_s19_live_volume import offline_window
from test_s19_live_windows import WORKER, simulate

no_external_io = recent_no_external_io
TARGET = Path(__file__).parent / 'fixtures/s20'


class Recorder:
    def __init__(self, stack, recent):
        from smi_campaigns import CampaignStore
        from smi_knowledge import KnowledgeStore
        from smi_monitoring import MonitoringStore
        from smi_tasks import AcquisitionTasks
        for owner in (KnowledgeStore, CampaignStore, AcquisitionTasks, MonitoringStore):
            owner(stack[0]).migrate()
        self.recent, self.m1, self.db = recent, M1(recent), stack[0]
        TARGET.mkdir(parents=True, exist_ok=True)
        self.document = json.loads((TARGET / 'm1.json').read_text()) if (TARGET / 'm1.json').exists() else {}

    def app(self, *, operator=True, thresholds=True):
        owner = self.m1.controversy
        options = {'monitoring_threshold': self.m1.volume.threshold, 'monitoring_controversy_threshold': owner.threshold, 'model_route': owner.model_route,
                   'model_transport': owner.model_transport, 'model_credential': owner.model_credential} if thresholds else {}
        return ReviewApp(self.db, OPERATOR.actor_id, monitoring_operator=operator, monitoring_clock=self.recent.clock, recent_x_route=self.recent.route, **options)

    def keep(self, state, path, reads, *, form=None, status=200, command=None, **options):
        app = self.app(**options)
        reply = app.handle('GET', path) if form is None else app.handle('POST', path, {'csrf': [app.csrf], **{k: [v] for k, v in form.items()}})
        assert reply.status == status, (state, reply.status, reply.body[-600:])
        body = reply.body if isinstance(reply.body, str) else reply.body.decode()
        (TARGET / f'legacy-{state}.html').write_text(body.replace(app.csrf, 'CSRF'), encoding='utf-8')
        entry = {'reads': {}}
        self.m1.operator = options.get('operator', True)
        saved = self.m1.volume.threshold, self.m1.controversy.threshold
        if options.get('thresholds') is False:
            self.m1.volume.threshold = self.m1.controversy.threshold = None
        for route in reads:
            entry['reads']['/monitoring' + route] = self.m1.get(route)
        if command:
            target, payload, extra = command
            code, answer = self.m1.post(target, payload, **extra)
            assert code >= 400, answer
            entry['command'] = {'path': '/monitoring' + target, 'payload': payload, 'answer': answer}
        self.m1.operator = True
        self.m1.volume.threshold, self.m1.controversy.threshold = saved
        self.document[state] = entry

    def topic(self, extra=''):
        return ['/topics', '/topics/cushion', '/topics/cushion/windows', '/topics/cushion/captures' + extra, '/assessments?method=volume&topic=cushion',
                '/assessments?method=controversy&topic=cushion']

    def save(self):
        (TARGET / 'm1.json').write_text('{\n' + ',\n'.join(
            json.dumps(state) + ': ' + json.dumps(entry, ensure_ascii=False, separators=(',', ':')) for state, entry in self.document.items()) + '\n}\n', encoding='utf-8')


def text(settings):
    return json.dumps(settings, indent=2)


def test_record_the_empty_states(stack, tmp_path):
    recent = RecentMonitoring(stack[0], route=fixture_route(tmp_path), operators=frozenset({OPERATOR.actor_id}), clock=Clock(CLOCK))
    recent.migrate()
    recent.set_policy(POLICY, OPERATOR, expected_version=0)
    recorder = Recorder(stack, recent)
    recorder.keep('topics-empty', '/monitoring/topics', ['/topics', '/snapshots'])
    recorder.save()


def test_record_the_other_states(stack, tmp_path, monkeypatch):
    recent = live_topic(stack, tmp_path)
    recorder = Recorder(stack, recent)
    m1, keep, topic = recorder.m1, recorder.keep, recorder.topic
    keep('topic-new', '/monitoring/topics/cushion', topic())
    m1.configure('serum', query='serum')
    keep('topics-two', '/monitoring/topics', ['/topics', '/snapshots'])
    keep('topics-reader', '/monitoring/topics', ['/topics', '/snapshots'], operator=False)
    long = {**SETTINGS, 'query': 'q' * 201}
    keep('topics-refused', '/monitoring/topics', ['/topics', '/snapshots'], status=422, command=('/topics/toner/revisions', long, {'send_head': True}),
         form={'topic_key': 'toner', 'settings': text(long), 'request_id': 'kept-request', 'expected_version': '0'})
    baseline = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2))
    detection = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100))
    m1.receipt('/topics/cushion/activation', {'first_window_end': '2026-10-28T11:00:00+00:00', 'confirmed': True}, head=1)
    recent.clock.advance(hours=1)
    simulate(monkeypatch, [live_reply(posts_in(recent.clock().replace(minute=0).isoformat(), 3, first=300))])
    assert m1.polling.run_due(WORKER)['status'] == 'collected'
    recent.clock.advance(hours=1)
    simulate(monkeypatch, [(500, b'{}', {})])
    m1.polling.run_due(WORKER)
    keep('topic-active', '/monitoring/topics/cushion', topic())
    stale = {**SETTINGS, 'query': 'cushion two'}
    keep('topic-refused-poll', '/monitoring/topics/cushion/poll', topic(), status=422, form={'window_end': '2026-10-28T09:07:00Z'},
         command=('/topics/cushion/collections', {'window_end': '2026-10-28T09:07:00Z'}, {'head': 1}))
    activation = m1.data('/topics/cushion')['activations'][0]['activation_id']
    m1.receipt('/topics/cushion/pause', {'activation_id': activation})
    assert m1.configure(head=1, query='cushion', max_records=10, cadence_minutes=60)[0] == 200
    keep('topic-paused', '/monitoring/topics/cushion', topic())
    keep('topic-refused-save', '/monitoring/topics/cushion', topic(), status=409, command=('/topics/cushion/revisions', stale, {'head': 1}),
         form={'topic_key': 'cushion', 'settings': text(stale), 'request_id': 'kept-request', 'expected_version': '1'})

    crossing = m1.assess(detection, baseline)['assessment_id']
    alone = m1.assess(detection)['assessment_id']
    alert = m1.judge(detection)['assessment_id']
    m1.model.output = positions(1, 0)
    quiet = m1.judge(baseline)['assessment_id']
    route = m1.controversy.model_route
    m1.controversy.model_route = replace(route, max_request_bytes=100)
    offline = offline_window(recent, tmp_path, '2026-10-28T07:00:00Z', 2, 900)
    blocked = m1.controversy.detect(offline, OPERATOR, request_id='s20-blocked')
    assert blocked['status'] == 'blocked'
    m1.controversy.model_route = route
    missing = str(uuid.UUID(int=7))
    keep('volume-operator', '/monitoring/assessments', ['/assessments?method=volume', *topic()])
    keep('volume-unconfigured', '/monitoring/assessments', ['/assessments?method=volume', *topic()], thresholds=False)
    keep('volume-refused', '/monitoring/assessments', ['/assessments?method=volume', *topic()], status=404,
         form={'request_id': 'kept-request', 'detection_window_id': missing, 'baseline_window_id': baseline},
         command=('/assessments/volume', {'detection_window_id': missing, 'baseline_window_id': baseline}, {}))
    keep('controversy-operator', '/monitoring/semantic-assessments', ['/assessments?method=controversy', *topic()])
    keep('controversy-unconfigured', '/monitoring/semantic-assessments', ['/assessments?method=controversy', *topic()], thresholds=False)
    keep('controversy-refused', '/monitoring/semantic-assessments', ['/assessments?method=controversy', *topic()], status=404,
         form={'request_id': 'kept-request', 'window_id': missing}, command=('/assessments/controversy', {'window_id': missing}, {}))
    volume = lambda state, name, windows=(): keep(state, '/monitoring/assessments/' + name, ['/assessments/volume/' + name, *('/windows/' + w for w in windows)])
    semantic = lambda state, name, windows=(): keep(state, '/monitoring/semantic-assessments/' + name,
                                                    ['/assessments/controversy/' + name, *('/windows/' + w for w in windows)])
    volume('volume-assessment-crossing', crossing, (detection, baseline))
    volume('volume-assessment-alone', alone, (detection,))
    semantic('controversy-assessment-alert', alert, (detection,))
    semantic('controversy-assessment-quiet', quiet, (baseline,))
    semantic('controversy-assessment-blocked', blocked['assessment_id'], (offline,))
    member = next(row for row in m1.data('/windows/' + detection)['members'] if row['native_id'] == '101')['observation_id']
    keep('capture-available', '/monitoring/observations/' + member, ['/captures/' + member])
    gone = next(row for row in m1.data('/windows/' + detection)['members'] if row['native_id'] == '100')['observation_id']
    recent.withdraw('100', OPERATOR)
    keep('capture-withdrawn', '/monitoring/observations/' + gone, ['/captures/' + gone])
    volume('volume-assessment-lost', crossing, (detection, baseline))
    semantic('controversy-assessment-lost', alert, (detection,))
    for hour in range(5):
        end = (recent.clock().replace(hour=0, minute=0) + timedelta(hours=hour)).isoformat()
        save_live_window(recent, OPERATOR, end, posts_in(end, 10, first=1000 + 100 * hour))
    keep('topic-second-page', '/monitoring/topics/cushion?offset=50', topic())
    # The old page holds 50 captures and an M1 page 25, so the second old page is the third M1 page.
    for cursor in ('25', '50'):
        route = '/topics/cushion/captures?cursor=' + cursor
        recorder.document['topic-second-page']['reads']['/monitoring' + route] = m1.get(route)
    recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
    keep('capture-denied', '/monitoring/observations/' + member, ['/captures/' + member])
    recorder.save()
