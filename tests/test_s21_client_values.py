"""S21 AC16, E110: the recorded MR10 answers of the client tests hold the shape of real answers of the fixture H1.

`tests/client/monitoring-history-values.mjs` holds the answers. This test makes them again from real PostgreSQL rows and compares each
key, each list shape and each JSON type. A difference writes the new recording to the temporary folder of the test.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from s21_support import H1_TABLE, OPERATOR, POLICY, brief, h1, stub_point
from test_recent_monitoring import no_external_io as recent_no_external_io
from test_s20_client_values import shape

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'
SENTINEL = 987654321
HEADER = '''/** Recorded real answers of MR10 for the fixture H1 of the S21 contract, and of MR5 for two of its windows (E110).
 *
 * `tests/test_s21_client_values.py` made these envelopes from real PostgreSQL rows. It makes them again in each run and
 * compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
'''


def record(history):
    """Return the named envelopes of H1: the pages, the metrics, one assessment of each method, a stub series and two losses of support."""
    out = {'page': history.page(limit=12, metric='posts')}
    windows = {row['interval_end'][11:16]: row['window_id'] for row in out['page']['data']['intervals'] if row['window_id']}
    for name, size in (('three', 3), ('six', 6)):
        cursor, pages = None, []
        while cursor is not None or not pages:
            pages.append(history.page(limit=size, **({} if cursor is None else {'cursor': cursor})))
            cursor = pages[-1]['data']['next_cursor']
        out |= {f'{name}{number}': page for number, page in enumerate(pages, 1)}
    out['notInstalled'] = history.page(metric='coded_negative_share')
    out['window'], out['windowLatest'] = history.get('/windows/' + windows['06:00']), history.get('/windows/' + windows['12:00'])
    history.assess(windows['08:00'], windows['06:00'])
    history.judge(windows['08:00'])
    out['assessed'], out['inputs'] = history.page(), history.page(metric='controversy_inputs')

    def read_points(moment, _topic, window_ids):
        """One point with a sentinel value and one support ID for the 06:00 window; the values are those of a stub method."""
        member = moment.window(windows['06:00'])['observations'][0]['observation_id']
        return {windows['06:00']: stub_point(SENTINEL, 'likes', numerator=None, denominator=1, support_ids=[member], measurement_age_seconds=600)}

    history.history.register('stub_metric', 'stub-v1', read_points, unit='likes')
    out['stub'] = history.page(metric='stub_metric')
    history.recent.withdraw('1', OPERATOR)
    out['withdrawn'], out['windowWithdrawn'] = history.page(), history.get('/windows/' + windows['06:00'])
    out['stubWithdrawn'] = history.page(metric='stub_metric')
    history.recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
    out['revoked'] = history.page()
    return out


def recorded():
    script = "import('./tests/client/monitoring-history-values.mjs').then(m => process.stdout.write(JSON.stringify(m.HISTORY)))"
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


@pytest.fixture
def real(stack, tmp_path):
    return record(h1(stack, tmp_path))


def test_e110_the_recorded_answers_have_the_real_shape(real, tmp_path):
    document = json.dumps(real, indent=1, ensure_ascii=False)
    (tmp_path / 'monitoring-history-values.mjs').write_text(f'{HEADER}export const HISTORY = {document};\n', encoding='utf-8')
    stored = recorded()
    assert list(stored) == list(real), f'write the new recording from {tmp_path}'
    assert [name for name in real if shape(stored[name]) != shape(real[name])] == [], f'write the new recording from {tmp_path}'
    # The recorded H1 has the literal rows of the contract, so a client test over it starts from E01.
    for answers in (stored, real):
        assert [brief(row) for row in answers['page']['data']['intervals']] == H1_TABLE
    assert [row['point']['value'] for row in real['revoked']['data']['intervals'] if row['window_id']] == [None] * 4
    assert SENTINEL in [row['point']['value'] for row in real['stub']['data']['intervals'] if row['window_id']]
