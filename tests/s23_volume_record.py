"""Record the volume M1 answers of one fixed database state (S23 AC15, row E92).

The record holds the bodies of MC5 (`POST /monitoring/assessments/volume`), MR7
`GET /monitoring/assessments?method=volume`, MR8 of the volume assessments and MR10
`GET /monitoring/topics/cushion/history?metric=posts`. Each body comes from the real M1
routes over the real owners, with one fixed clock. The state is fixed: the owners make it,
and each UUID that they make while they build it comes from a counter.

The base record was written at the S23 ticket base ``03400ef7e483d04f492b765ee41441cfb0e66faf``
with the test database wrapper: ``uv run --locked pytest -q tests/s23_volume_record.py``.
pytest collects this file only when the command names it, and the writer refuses to run at
another commit. ``tests/test_s23_installed_behaviour.py`` records the same bodies again and
compares them with the committed record. Do not change the fixed state.

Nothing here makes a network, provider or model call.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from pathlib import Path

from s21_support import History, topic
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
BASE = '03400ef7e483d04f492b765ee41441cfb0e66faf'
RECORD = ROOT / 'tests' / 'fixtures' / 's23' / 'base-volume-record.json'
# The request ID of the one MC5 call; a fixed value, so the receipt does not change.
MC5_REQUEST = '6f1c2a40-0000-4000-8000-000000000023'
# The keys of the envelope that hold the read time; AC15 lets them differ.
READ_TIME_KEYS = ('correlation_id', 'checked_at', 'display_valid_until')


def _counter_uuids(monkeypatch):
    """Make `uuid.uuid4` give 1, 2, 3, ... as UUIDs while the fixed state is built."""
    numbers = iter(range(1, 1_000_000))
    monkeypatch.setattr(uuid, 'uuid4', lambda: uuid.UUID(int=next(numbers)))


def record(stack, tmp_path, monkeypatch) -> dict:
    """Build the fixed state through the real owners, then return the recorded M1 bodies.

    The state: the topic `cushion` (cadence and window 60 minutes) at 2026-10-28T05:30Z, three
    offline windows that `RecentMonitoring.poll` imports (06:00 with 2 posts, 07:00 with 8 posts,
    08:00 with 1 post) and one saved volume assessment (07:00 alone, `baseline_missing`). Then one
    MC5 call assesses 07:00 against 06:00 (a crossing with an alert).
    """
    with monkeypatch.context() as patch:
        _counter_uuids(patch)
        history = History(topic(stack, tmp_path))
        baseline = history.offline(tmp_path, '06:00', 2, 1)
        detection = history.offline(tmp_path, '07:00', 8, 10)
        history.offline(tmp_path, '08:00', 1, 30)
        saved = history.volume.detect(detection, None, OPERATOR, request_id='s23-base-alone')['assessment_id']
    mc5_status, mc5 = history.post('/assessments/volume', {'detection_window_id': detection, 'baseline_window_id': baseline}, request_id=MC5_REQUEST)
    assert mc5_status == 200, mc5
    created = mc5['data']['assessment_id']
    return {'mc5': mc5,
            'mr7': history.get('/assessments?method=volume'),
            'mr8_created': history.get(f'/assessments/volume/{created}'),
            'mr8_saved': history.get(f'/assessments/volume/{saved}'),
            'mr10_posts': history.page(metric='posts')}


def comparable(answers: dict) -> dict:
    """Return the record with each value that AC15 lets differ replaced by a fixed text.

    These are the read-time keys of each envelope, the values inside `frontier`, and the IDs and
    times of the rows that MC5 creates (the assessment, its alert and its notification).
    """
    created = answers['mr8_created']['data']
    ids = {value: f'<mc5 {name}>' for name in ('assessment_id', 'alert_id', 'notification_id') if isinstance(value := created.get(name), str)}

    def walk(value, key=None):
        if isinstance(value, dict):
            result = {}
            for name, item in value.items():
                if name in READ_TIME_KEYS:
                    result[name] = '<read time>'
                elif name == 'frontier' and isinstance(item, dict):
                    result[name] = {owner: '<frontier>' for owner in item}
                else:
                    result[name] = walk(item, name)
            return result
        if isinstance(value, list):
            return [walk(item) for item in value]
        if isinstance(value, str) and value in ids:
            return ids[value]
        return value

    result = walk(answers)
    mc5_assessment = result['mr8_created']['data']
    result['mr8_created']['data'] = {**mc5_assessment, 'recorded_at': '<mc5 time>'}
    return result


def test_write_base_record(stack, tmp_path, monkeypatch):
    """Write the base record; run only at the ticket base (see the module text)."""
    head = subprocess.run([shutil.which('git') or 'git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    assert head == BASE, f'the base record is written at the S23 base {BASE}, not at {head}'
    answers = record(stack, tmp_path, monkeypatch)
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    RECORD.write_text(json.dumps(answers, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
