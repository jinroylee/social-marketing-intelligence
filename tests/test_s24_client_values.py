"""S24 E98: the recorded client stubs of the semantic shift views hold the shape of real answers of the installed application.

`tests/client/monitoring-shift-values.mjs` holds MR8, MR10 and IR1 of the alert of E1 over fixture G, MR8 of the second case of
E11 (`language_mix_incomparable`), and MR8, MR10 and IR1 after E59 (one withdrawn `unresolved` post of W). This test makes them
again from real PostgreSQL rows through the real routes of `ReviewApp` and compares each key, each list shape and each JSON type.
A difference writes the new recording to the temporary folder of the test. The MR1, MR2, MR7 and MC8 stubs are in
`tests/client/monitoring-values.mjs` (T11).
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from s24_support import G_BASELINE, G_DETECTION, Shift
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io
from test_s20_client_values import shape
from test_s24_app import app_of, mc8, migrate_pages, read

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'
HEADER = '''/** Recorded real answers of the semantic shift views (S24 E98): MR8, MR10 and IR1 of the alert of E1, MR8 of the second case of
 * E11, and MR8, MR10 and IR1 after E59.
 *
 * `tests/test_s24_client_values.py` made these envelopes from real PostgreSQL rows through the routes of `ReviewApp`. It makes them
 * again in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
'''


def record(env, stack):
    """Return the named envelopes: E1 (`assessment`, `history`, `investigations`), E11 (`incomparable`) and E59 (`lost...`)."""
    migrate_pages(stack, monitoring=True)
    app = app_of(env)
    saved = mc8(app, env.w, env.b)
    assert saved['outcome'] == 'possible_semantic_shift' and saved['alert_id']
    out = {'assessment': read(app, '/monitoring/assessments/semantic_shift/' + saved['assessment_id']),
           'history': read(app, '/monitoring/topics/cushion/history?metric=coded_negative_share&limit=12'),
           'investigations': read(app, f'/monitoring/alerts/semantic_shift/{saved["alert_id"]}/investigations')}
    # E11, second case: B 10 `ko`; W 8 `ko` and 2 `en`; the maximum language difference of D is 10 points.
    baseline = env.coded('08:00', G_BASELINE, first=201)
    detection = env.coded('09:00', G_DETECTION, first=301, languages=['ko'] * 8 + ['en'] * 2)
    app.test_model.output = env.output()
    other = mc8(app, detection, baseline)
    assert other['outcome'] == 'not_assessable' and other['alert_id'] is None
    out['incomparable'] = read(app, '/monitoring/assessments/semantic_shift/' + other['assessment_id'])
    assert 'language_mix_incomparable' in out['incomparable']['data']['limitations']
    # E59: post 110 of W is `unresolved`.
    env.recent.withdraw('110', OPERATOR)
    out['lost'] = read(app, '/monitoring/assessments/semantic_shift/' + saved['assessment_id'])
    out['lostHistory'] = read(app, '/monitoring/topics/cushion/history?metric=coded_negative_share&limit=12')
    out['lostInvestigations'] = read(app, f'/monitoring/alerts/semantic_shift/{saved["alert_id"]}/investigations')
    assert (out['lost']['data']['usable'], out['lost']['data']['comparison']['state']) == (False, 'withheld')
    return out


def recorded():
    script = "import('./tests/client/monitoring-shift-values.mjs').then(m => process.stdout.write(JSON.stringify(m.SHIFT)))"
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


@pytest.fixture
def env(stack, tmp_path):
    env = Shift(stack, tmp_path)
    env.b, env.w = env.fixture_g()
    return env


def test_e98_the_recorded_shift_answers_have_the_real_shape(env, stack, tmp_path):
    real = record(env, stack)
    document = json.dumps(real, indent=1, ensure_ascii=False)
    (tmp_path / 'monitoring-shift-values.mjs').write_text(f'{HEADER}export const SHIFT = {document};\n', encoding='utf-8')
    stored = recorded()
    assert list(stored) == list(real), f'write the new recording from {tmp_path}'
    assert [name for name in real if shape(stored[name]) != shape(real[name])] == [], f'write the new recording from {tmp_path}'
    # The recorded E1 has the literal values of the contract, so a client test over it starts from E1.
    for answers in (stored, real):
        coding = answers['assessment']['data']['coding']
        assert (coding['baseline']['negative_share'], coding['detection']['negative_share']) == (25, 62.5)
        assert (coding['baseline']['resolved'], coding['detection']['resolved']) == (8, 8)
        assert answers['assessment']['data']['comparison']['change_points'] == 37.5
        assert answers['assessment']['data']['judgment_count'] == 20
