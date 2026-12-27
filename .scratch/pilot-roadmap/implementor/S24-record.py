"""Record the installed M1, M2 and inbox answers of one fixed database state (S24 AC17, row E86).

Usage, from the worktree root, through the test database wrapper for `record`:

    uv run --locked python .scratch/pilot-roadmap/implementor/S24-record.py record OUT.json
    uv run --locked python .scratch/pilot-roadmap/implementor/S24-record.py compare BASE.json OTHER.json

`record` builds one fixed state in a new test schema and writes the answers of the public routes of
`ReviewApp` (`ReviewApp.handle`, the entry of the HTTP server) as JSON. It runs inside pytest, so the
shared fixtures of `tests/conftest.py` apply (the test schema, the verification clock and the guard
against external I/O). The verification clock base is fixed, and each UUID that `uuid.uuid4` makes
comes from a counter, so two runs give the same state.

The state: the topic `cushion` (cadence and window 60 minutes) with three offline windows from
`RecentMonitoring.poll`: B (06:00, five posts), W (07:00, five posts) and X (08:00, twelve posts),
with likes and measurement times. Through the commands of `ReviewApp`: a volume assessment of W
alone (`baseline_missing`), a volume assessment of X against W (an alert), a controversy assessment
of X (an alert; the simulated `Model` transport of `tests/test_semantic_alerts.py`), an engagement
assessment of W against B (an alert), and one investigation of the volume alert and one of the
controversy alert (IC1). The owner clock is then fixed at 2026-10-28T09:00Z for every read.

The record: MR1, MR2, MR7 and MR8 of each installed method, MR10 of each installed series, IR1 of
both investigated alerts, IR2 of both investigations and the text of `/inbox`.

`compare` applies the compare rule of AC17: the API bodies are equal as JSON values and `/inbox` is
equal as text, except `methods.semantic_shift`, the `metrics` entry of `coded_negative_share` when it
is configured, `correlation_id`, `checked_at`, `display_valid_until`, the time values inside
`frontier`, and the IDs and times of the rows that the script creates. Each UUID text is an ID of a
row that the script creates (the schema is new); `compare` gives each one a label in the order of its
first occurrence, so equal records stay equal when the counter of the UUIDs moves. It exits 0 when
the records are equal and 1 with the paths of the differences when they are not.

Nothing here makes a network, provider or model call. The script uses only public constructors,
public routes and the shared test builders, so it runs unchanged after S24.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TESTS = ROOT / 'tests'
OUTPUT = 'S24_RECORD_OUT'
# The verification clock base of the record (tests/support/clock.py reads it at import).
CLOCK_BASE = '2026-10-28T09:00:00+00:00'
# The owner clock of every read.
READ_AT = '2026-10-28T09:00:00+00:00'
# The installed series of MR10 at the base. `coded_negative_share` has no method there.
SERIES = ('posts', 'controversy_inputs', 'matched_age_likes')
READ_TIME_KEYS = ('correlation_id', 'checked_at', 'display_valid_until')
UUID_TEXT = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
TIME_TEXT = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})')

if __name__ != '__main__':
    # Inside pytest: the guard of the shared tests against external I/O applies to the record.
    from test_recent_monitoring import no_external_io  # noqa: F401


# --- The record (runs inside pytest) -----------------------------------------------------------

def check(condition: bool, detail) -> None:
    """Stop the record with `detail` when the fixed state is not the expected one."""
    if not condition:
        raise AssertionError(detail)


def test_record(stack, tmp_path, monkeypatch):
    """Build the fixed state through the real owners and routes, then write the answers to `$S24_RECORD_OUT`."""
    import uuid
    from datetime import datetime

    from smi_campaigns import CampaignStore
    from smi_campaigns.responses import ResponsesRoute
    from smi_costs import CostScope, UsageAccounting
    from smi_knowledge import KnowledgeStore
    from smi_monitoring import MonitoringStore
    from smi_monitoring.alerts import VolumeThreshold
    from smi_monitoring.semantic import ControversyThreshold
    from smi_review import ReviewApp
    from smi_tasks import AcquisitionTasks
    from s23_support import D, Engagement
    from test_recent_monitoring import OPERATOR
    from test_s19_live_semantic import positions
    from test_semantic_alerts import Model

    numbers = iter(range(1, 1_000_000))
    monkeypatch.setattr(uuid, 'uuid4', lambda: uuid.UUID(int=next(numbers)))

    env = Engagement(stack, tmp_path)
    db = env.db
    for owner in (KnowledgeStore(db), CampaignStore(db), AcquisitionTasks(db), MonitoringStore(db)):
        owner.migrate()
    b, w = env.fixture_f()
    x = env.window('08:00', env.posts([1] * 12, first=201))

    costs = UsageAccounting(db)
    costs.migrate()
    start, end = '2026-10-27T00:00:00+00:00', '2026-10-30T00:00:00+00:00'
    costs.configure_scope(CostScope('semantic-model', 'synthetic-openai', 'responses-simulation', 'metered', 'USD', start, end,
                                    unit='weighted_token', rate_version='synthetic-rates-v1', unit_rate='0.001'), OPERATOR)
    costs.configure_ceiling('semantic-model', OPERATOR, amount='10000', currency='USD', period_start=start, period_end=end)
    route = ResponsesRoute('synthetic-responses-model-v1', 'synthetic-model-revision-v1', 'semantic-model', 'synthetic-rates-v1',
                           '1', '0.5', '1.5', '2', 4000, 500, 100000, 20000, 2, 'synthetic-transport-input-bound-v1')
    model = Model()
    model.output = positions(2, 2)

    env.clock.at = datetime.fromisoformat(READ_AT)
    app = ReviewApp(db, OPERATOR.actor_id, monitoring_operator=True, monitoring_clock=env.clock,
                    monitoring_threshold=VolumeThreshold(1, 3, 2), monitoring_controversy_threshold=ControversyThreshold(2, 2),
                    model_route=route, model_transport=model, model_credential='synthetic-test-key', monitoring_engagement_definition=D)

    def api(method, path, document=None):
        body = b'' if document is None else json.dumps(document).encode()
        response = app.handle(method, '/api/v1' + path) if method == 'GET' else app.api.handle(method, '/api/v1' + path, body=body,
                                                                                                  csrf_tokens=(app.csrf,))
        found = json.loads(response.body)
        check(response.status == 200, (path, found))
        return found

    def command(path, payload, request_id):
        # Fixed request IDs (UUID texts), so each receipt is the same in each run.
        return api('POST', path, {'request_id': request_id, 'payload': payload})['data']

    alone = command('/monitoring/assessments/volume', {'detection_window_id': w, 'baseline_window_id': None}, '6f1c2a40-0000-4000-8000-000000002401')
    volume = command('/monitoring/assessments/volume', {'detection_window_id': x, 'baseline_window_id': w}, '6f1c2a40-0000-4000-8000-000000002402')
    controversy = command('/monitoring/assessments/controversy', {'window_id': x}, '6f1c2a40-0000-4000-8000-000000002403')
    engagement = command('/monitoring/assessments/engagement', {'detection_window_id': w, 'baseline_window_id': b}, '6f1c2a40-0000-4000-8000-000000002404')
    check(bool(volume['alert_id'] and controversy['alert_id'] and engagement['alert_id']), (volume, controversy, engagement))
    check(len(model.calls) == 1, 'one controversy model call')
    investigations = {method: command(f'/monitoring/alerts/{method}/{receipt["alert_id"]}/investigations', {'include_synthetic': True},
                                      '6f1c2a40-0000-4000-8000-0000000024' + ('05' if method == 'volume' else '06'))
                      for method, receipt in (('volume', volume), ('controversy', controversy))}

    answers = {'mr1': api('GET', '/monitoring/topics'), 'mr2': api('GET', '/monitoring/topics/cushion')}
    for method, receipts in (('volume', (alone, volume)), ('controversy', (controversy,)), ('engagement', (engagement,))):
        answers[f'mr7_{method}'] = api('GET', f'/monitoring/assessments?method={method}')
        for index, receipt in enumerate(receipts):
            answers[f'mr8_{method}_{index}'] = api('GET', f'/monitoring/assessments/{method}/{receipt["assessment_id"]}')
    for metric in SERIES:
        answers[f'mr10_{metric}'] = api('GET', f'/monitoring/topics/cushion/history?metric={metric}')
    for method, receipt in (('volume', volume), ('controversy', controversy)):
        answers[f'ir1_{method}'] = api('GET', f'/monitoring/alerts/{method}/{receipt["alert_id"]}/investigations')
        answers[f'ir2_{method}'] = api('GET', f'/monitoring/alert-investigations/{investigations[method]["investigation_id"]}?synthetic=true')
    inbox = app.handle('GET', '/inbox')
    check(inbox.status == 200, '/inbox')
    answers['inbox'] = inbox.body.decode('utf-8')
    check(len(model.calls) == 1, 'a read called the model')
    Path(os.environ[OUTPUT]).write_text(json.dumps(answers, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')


# --- The compare rule of AC17 ------------------------------------------------------------------

def comparable(answers: dict) -> dict:
    """Return the record with each value that AC17 lets differ replaced by a fixed text."""
    labels: dict[str, str] = {}

    def label(match: re.Match) -> str:
        return labels.setdefault(match.group(0), f'<id {len(labels) + 1}>')

    def frontier(value):
        if isinstance(value, dict):
            return {key: frontier(item) for key, item in sorted(value.items())}
        if isinstance(value, list):
            return [frontier(item) for item in value]
        if isinstance(value, str) and TIME_TEXT.fullmatch(value):
            return '<frontier time>'
        return value

    def walk(value, path=()):
        if isinstance(value, dict):
            result = {}
            for key in sorted(value):
                item = value[key]
                if key in READ_TIME_KEYS:
                    result[key] = '<read time>'
                elif key == 'frontier':
                    result[key] = walk(frontier(item), (*path, key))
                elif key == 'semantic_shift' and path[-1:] == ('methods',):
                    continue
                elif key == 'metrics' and isinstance(item, list):
                    result[key] = [walk(entry, (*path, key)) for entry in item
                                   if not (isinstance(entry, dict) and entry.get('metric_key') == 'coded_negative_share' and entry.get('state') == 'available')]
                else:
                    result[key] = walk(item, (*path, key))
            return result
        if isinstance(value, list):
            return [walk(item, path) for item in value]
        if isinstance(value, str):
            return UUID_TEXT.sub(label, value)
        return value

    return {key: walk(answers[key], (key,)) for key in sorted(answers)}


def differences(left, right, path='') -> list[str]:
    """Return the paths at which two JSON values differ (at most the first 50)."""
    if isinstance(left, dict) and isinstance(right, dict):
        found = []
        for key in sorted(set(left) | set(right)):
            found += differences(left.get(key, '<absent>'), right.get(key, '<absent>'), f'{path}.{key}')
        return found[:50]
    if isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
        found = []
        for index, (a, b) in enumerate(zip(left, right, strict=True)):
            found += differences(a, b, f'{path}[{index}]')
        return found[:50]
    if isinstance(left, str) and isinstance(right, str) and '\n' in left + right:
        lines_a, lines_b = left.splitlines(), right.splitlines()
        return [f'{path} line {n + 1}: {a!r} != {b!r}' for n, (a, b) in enumerate(zip(lines_a, lines_b, strict=False)) if a != b][:20] + (
            [f'{path}: {len(lines_a)} lines != {len(lines_b)} lines'] if len(lines_a) != len(lines_b) else [])
    return [] if left == right else [f'{path}: {json.dumps(left)[:200]} != {json.dumps(right)[:200]}']


# --- Command line ------------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == 'record':
        os.environ[OUTPUT] = str(Path(argv[1]).resolve())
        os.environ['SMI_TEST_CLOCK_BASE'] = CLOCK_BASE
        os.environ.pop('SMI_TEST_CLOCK_SHIFT_DAYS', None)
        sys.path.insert(0, str(TESTS))
        import pytest
        return pytest.main([str(Path(__file__).resolve()), '-q', '-p', 'no:cacheprovider', '-p', 'conftest',
                            f'--rootdir={ROOT}', '-c', str(ROOT / 'pyproject.toml'), '-k', 'test_record'])
    if len(argv) == 3 and argv[0] == 'compare':
        base, other = (json.loads(Path(name).read_text(encoding='utf-8')) for name in argv[1:])
        found = differences(comparable(base), comparable(other))
        if not found:
            print(f'equal by the compare rule of AC17 ({len(base)} answers)')
            return 0
        print('not equal by the compare rule of AC17:')
        print('\n'.join(found))
        return 1
    print(__doc__.split('\n\n')[1], file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
