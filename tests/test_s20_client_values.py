"""S20 AC19: the recorded client stubs hold the shape of real M1 responses (E91, E92).

`tests/client/monitoring-values.mjs` holds one recorded response of each M1 read and command, and some states
that the screen tests need. This test makes the same responses from real PostgreSQL rows and compares each key,
each list shape and each JSON type. A difference writes the new recording to the temporary folder of the test.
"""

import json
import shutil
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest

from live_x_support import BASELINE_END, DETECTION_END, live_reply, posts_in, save_live_window, x_post
from s20_support import M1, NEUTRAL, live_topic
from s24_support import coder, shift
from smi_monitoring.engagement import LIVE_PAGE, EngagementAlerts, EngagementDefinition
from smi_monitoring.recent.route import instant
from smi_monitoring.semantic.shift import PRODUCT_METHOD_VERSION, SemanticShiftDefinition
from test_monitoring_planning import SCOPE, campaigns as shared_campaigns, monitoring as shared_monitoring
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io
from test_s19_live_volume import offline_window
from test_s19_live_windows import WORKER, simulate
from test_s20_monitoring_limits import snapshots
from test_source_capabilities_api import composed, get as read_source

no_external_io = recent_no_external_io
campaigns, monitoring = shared_campaigns, shared_monitoring
ROOT = Path(__file__).parents[1]
# The age band 1 h to 4 h holds both windows of the recorded engagement pair (ages 1.5 h and 3.5 h at the receipt time).
ENGAGEMENT = EngagementDefinition(platform='x', metric='like_count', unit='likes', statistic='median', reference_age_seconds=9000,
                                  age_tolerance_seconds=5400, indexing_delay_seconds=3600, minimum_sample_posts=3, minimum_increase=5,
                                  minimum_ratio=2, missing_value_policy='exclude')
# S24 (T11): the shift definition of the recorded pair. With three posts in each window, two resolved posts are enough.
SHIFT = SemanticShiftDefinition(minimum_resolved_posts=2, maximum_unresolved_percent=50, minimum_change_points=20, maximum_language_difference_points=100)
# The code and the language of each post of the engagement pair: B has no negative post, W has two of two resolved posts.
SHIFT_PLAN = {'cushion live 700': ('positive', 'ko'), 'cushion live 701': ('positive', 'en'), 'cushion live 702': ('neutral', 'ja'),
              'cushion live 800': ('negative', 'ko'), 'cushion live 801': ('negative', 'en'), 'cushion live 802': ('ambiguous', 'undetermined')}
NODE = shutil.which('node') or 'node'
HEADER = '''/** One recorded real response of each M1 read and command, and some states that the screen tests need (S20 AC19).
 *
 * `tests/test_s20_client_values.py` made these envelopes from real PostgreSQL rows. It makes them again in each run and
 * compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
'''


def record(m1, tmp_path, monkeypatch):
    """Return the named envelopes of one journey: two topics, periodic and manual windows, attempts and assessments."""
    out, recent = {}, m1.recent

    def keep(name, reply):
        status, out[name] = reply
        return status, out[name]

    def get(name, path):
        status, body = keep(name, m1._send('GET', path))
        assert status == 200, body
        return body['data']

    def post(name, path, payload, **options):
        status, body = keep(name, m1.post(path, payload, **options))
        assert status == 200, body
        return body['data']

    get('topicsEmptyHistory', '/topics')
    get('topicNew', '/topics/cushion')
    post('configured', '/topics/serum/revisions', {**NEUTRAL, 'query': 'serum'}, send_head=True)
    status, _ = keep('versionConflict', m1.configure('serum', head=None, query='toner'))
    assert status == 409
    baseline = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2))
    detection = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100), pagination_remaining=True)
    post('activated', '/topics/cushion/activation', {'first_window_end': '2026-10-28T11:00:00+00:00', 'confirmed': True}, head=1)
    for hours, first in ((1, 300), (2, 400)):
        end = (recent.clock() + timedelta(hours=1)).replace(minute=0)
        recent.clock.advance(hours=1)
        simulate(monkeypatch, [live_reply(posts_in(end.isoformat(), 3, first=first))])
        assert m1.polling.run_due(WORKER)['status'] == 'collected', hours
    recent.clock.advance(hours=1)
    simulate(monkeypatch, [(500, b'{}', {})])
    m1.polling.run_due(WORKER)
    get('topicActive', '/topics/cushion')
    activation = out['activated']['data']['activation_id']
    post('paused', '/topics/cushion/pause', {'activation_id': activation})
    post('pausedAgain', '/topics/cushion/pause', {'activation_id': activation})
    offline = offline_window(recent, tmp_path, '2026-10-28T09:00:00Z', 2, 900)
    post('collected', '/topics/cushion/collections', {'window_end': '2026-10-28T09:00:00Z'}, head=1)
    post('assessedVolume', '/assessments/volume', {'detection_window_id': detection, 'baseline_window_id': baseline})
    single = post('assessedVolumeAlone', '/assessments/volume', {'detection_window_id': offline, 'baseline_window_id': None})
    post('assessedControversy', '/assessments/controversy', {'window_id': detection})
    status, _ = keep('refused', m1.post('/topics/cushion/collections', {'window_end': '2026-10-28T09:07:00Z'}, head=1))
    assert status == 400
    get('topics', '/topics')
    get('topic', '/topics/cushion')
    get('windows', '/topics/cushion/windows')
    get('windowsPage', '/topics/cushion/windows?limit=2')
    captured = get('captures', '/topics/cushion/captures')
    get('window', '/windows/' + detection)
    get('windowOffline', '/windows/' + offline)
    get('windowPeriodic', '/windows/' + out['windows']['data']['windows'][0]['window_id'])
    get('capture', '/captures/' + captured['captures'][0]['observation_id'])
    get('historyVolume', '/assessments?method=volume')
    get('historyControversy', '/assessments?method=controversy&topic=cushion')
    volume, controversy = out['assessedVolume']['data']['assessment_id'], out['assessedControversy']['data']['assessment_id']
    get('volume', '/assessments/volume/' + volume)
    get('volumeAlone', '/assessments/volume/' + single['assessment_id'])
    get('controversy', '/assessments/controversy/' + controversy)
    # S23 E107 (T12): MR1, MC7, MR7 and MR8 with a configured engagement owner over live pair L shaped windows.
    m1.engagement = EngagementAlerts(recent, definition=ENGAGEMENT, clock=recent.clock, method_version=LIVE_PAGE)
    m1.engagement.migrate()
    receipt_time = instant('2026-10-28T07:00:00Z')
    pair = [save_live_window(recent, OPERATOR, end, [x_post(first + i, published, f'cushion live {first + i}',
                                                            public_metrics={'like_count': likes, 'repost_count': 0, 'reply_count': 0})
                                                     for i, likes in enumerate(values)], now=receipt_time)
            for end, published, first, values in (('2026-10-28T04:00:00+00:00', '2026-10-28T03:30:00Z', 700, (2, 3, 4)),
                                                  ('2026-10-28T06:00:00+00:00', '2026-10-28T05:30:00Z', 800, (20, 30, 40)))]
    get('topicsEngagement', '/topics')
    engaged = post('assessedEngagement', '/assessments/engagement', {'detection_window_id': pair[1], 'baseline_window_id': pair[0]})
    get('historyEngagement', '/assessments?method=engagement')
    get('engagement', '/assessments/engagement/' + engaged['assessment_id'])
    # S24 (T11): MR1, MR2, MC8, MR7 and MR8 with a configured semantic shift owner over the same pair, then a snapshot of W.
    m1.semantic_shift, _, model = shift(recent, definition=SHIFT, version=PRODUCT_METHOD_VERSION)
    model.output = coder(SHIFT_PLAN)
    get('topicsShift', '/topics')
    get('topicShift', '/topics/cushion')
    shifted = post('assessedSemanticShift', '/assessments/semantic_shift', {'detection_window_id': pair[1], 'baseline_window_id': pair[0]})
    snapshot = post('assessedShiftSnapshot', '/assessments/semantic_shift', {'detection_window_id': pair[1], 'baseline_window_id': None})
    get('historySemanticShift', '/assessments?method=semantic_shift')
    get('semanticShift', '/assessments/semantic_shift/' + shifted['assessment_id'])
    get('semanticShiftSnapshot', '/assessments/semantic_shift/' + snapshot['assessment_id'])
    keep('notFound', m1._send('GET', '/topics/unknown-topic'))
    recent.withdraw('100', OPERATOR)
    get('volumeLost', '/assessments/volume/' + volume)
    get('controversyLost', '/assessments/controversy/' + controversy)
    members = get('windowLost', '/windows/' + detection)['members']
    get('captureLost', '/captures/' + next(row['observation_id'] for row in members if row['state'] != 'available'))
    recent.withdraw('800', OPERATOR)
    get('engagementLost', '/assessments/engagement/' + engaged['assessment_id'])
    get('semanticShiftLost', '/assessments/semantic_shift/' + shifted['assessment_id'])
    return out


def shape(value):
    """The JSON shape of a value: the keys of an object, the shape of each list item one time, and the type of a leaf.

    JSON has one number type, and Node writes ``5.0`` as ``5``, so an int and a float have one name.
    """
    if isinstance(value, dict):
        return {name: shape(item) for name, item in sorted(value.items())}
    if isinstance(value, list):
        return sorted({json.dumps(shape(item), sort_keys=True) for item in value})
    return 'number' if type(value) in (int, float) else type(value).__name__


def recorded():
    script = "import('./tests/client/monitoring-values.mjs').then(m => process.stdout.write(JSON.stringify(m.RECORDED)))"
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


@pytest.fixture
def question(monitoring):
    store = monitoring[0]
    store.start(SCOPE, OPERATOR, request_id='s20-values')
    return snapshots(store)


@pytest.fixture
def real(question, stack, tmp_path, monkeypatch):
    status, capability = read_source(composed(stack, tmp_path, monkeypatch).app, '/api/v1/source-capabilities/x-recent-search')
    assert status == 200
    return {**record(M1(live_topic(stack, tmp_path)), tmp_path, monkeypatch), 'snapshots': question, 'capability': capability}


def test_e91_e92_the_recorded_values_have_the_real_shape(real, tmp_path):
    document = json.dumps(real, indent=1, ensure_ascii=False)
    (tmp_path / 'monitoring-values.mjs').write_text(f'{HEADER}export const RECORDED = {document};\n', encoding='utf-8')
    stored = recorded()
    assert list(stored) == list(real), f'write the new recording from {tmp_path}'
    different = [name for name in real if shape(stored[name]) != shape(real[name])]
    assert different == [], f'write the new recording from {tmp_path}'


def test_e92_the_shape_sees_a_missing_key_and_another_type():
    base = {'a': [{'b': 1}, {'b': 2}], 'c': None}
    assert shape(base) == shape({'a': [{'b': 7}], 'c': None})
    for changed in ({'a': [{'b': 1}]}, {'a': [{'b': '1'}], 'c': None}, {'a': [{'b': 1}, {}], 'c': None}, {'a': [{'b': True}], 'c': None}):
        assert shape(base) != shape(changed)
