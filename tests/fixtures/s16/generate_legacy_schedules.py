"""Write the S16 parity oracle: the retired `/schedules` page of `schedule_views.settings` at `5967f3cb` (AC13).

Run from the repository root: `uv run --locked python tests/fixtures/s16/generate_legacy_schedules.py`. The script extracts `src`
of that commit with `git archive` into a temporary directory, imports `smi_review.schedule_views` from there (not from the
working tree, where S16 removes it) and writes `legacy-schedules-<state>.html` beside this file for the five AC13 states. The
inputs have the shape of `ScheduledDiscovery.read` at that commit; `tests/test_discovery_parity.py` reads the files and proves
the D1 place of each parity map item with real D1 bodies.
"""

from __future__ import annotations

import importlib
import io
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

BASE = '5967f3cb'
HERE = Path(__file__).parent
CSRF = 'csrf-token-fixture'
OCCURRENCE_TASK_ID = 'dd09daec-b1fe-402b-b5b6-9de10ec66d87'
DOCUMENT = {'timezone': 'Asia/Seoul', 'daily_at': '09:00', 'lookback_days': 7, 'daily_allowance': 50,
            'keywords': [{'key': 'sunscreen', 'query': 'sunscreen review', 'subject_ids': ['product:sunscreen']}]}
LIVE_AUTHORITY = {'route': 'brightdata-tiktok-keyword', 'route_version': 'brightdata-keyword-v1',
                  'limits': {'max_bytes': 1048576, 'max_pages': 10, 'max_records': 10, 'max_requests': 10}}
COUNTS = {'new_posts': 1, 'known_refreshes': 0, 'deduplicated_posts': 0, 'limit_excluded_posts': 2, 'ineligible_posts': 0}


def _version(number: int, authority=None) -> dict:
    return {'version': number, 'document': DOCUMENT, 'digest': f'digest-{number}', 'operator_id': 'task-marketer',
            'recorded_at': f'2026-10-0{number}T00:00:00+00:00', 'route_authority': authority}


def _allowance(version: int) -> dict:
    return {'accounting_day': '2026-10-05', 'accounting_timezone': 'Asia/Seoul', 'day_start': '2026-10-04T15:00:00+00:00',
            'day_end': '2026-10-05T15:00:00+00:00', 'limit': 50, 'allowance_version': version, 'used': 1, 'remaining': 49,
            'enforcement': 'atomic_unique_new_posts', 'counts': COUNTS}


def _occurrences() -> list[dict]:
    initiator = {'actor_id': 'local-runtime', 'kind': 'automation'}
    return [{'occurrence_id': 'd2b0a343-233d-40ca-91a7-c3caefe30f5d', 'configuration_version': 2, 'keyword_key': 'sunscreen',
             'accounting_day': '2026-10-05', 'context': {}, 'status': 'submitted', 'reason': None, 'initiator': initiator,
             'recorded_at': '2026-10-05T00:00:00+00:00', 'task_id': OCCURRENCE_TASK_ID,
             'task': {'task_id': OCCURRENCE_TASK_ID, 'status': 'queued', 'outcome': None}},
            {'occurrence_id': 'a5b0a343-233d-40ca-91a7-c3caefe30f5e', 'configuration_version': 1, 'keyword_key': 'sunscreen',
             'accounting_day': '2026-10-04', 'context': {}, 'status': 'refused', 'reason': 'offline_task_route_unconfigured',
             'initiator': initiator, 'recorded_at': '2026-10-04T00:00:00+00:00', 'task_id': None, 'task': None}]


def _schedule(versions: list[dict], *, allowance=None, occurrences=(), last_tick=None) -> dict:
    return {'workspace_id': 'local', 'version': versions[-1]['version'] if versions else 0,
            'document': versions[-1]['document'] if versions else None, 'accounting_timezone': 'Asia/Seoul' if versions else None,
            'last_tick_at': last_tick, 'cadence': 'daily-local-v1', 'live_activation': bool(versions and versions[-1]['route_authority']),
            'allowance_enforcement': 'atomic_unique_new_posts', 'daily_allowance': allowance, 'catch_up': 'current_day_only',
            'configurations': versions, 'occurrences': list(occurrences)}


def states() -> dict[str, tuple[dict, bool, dict | None, str | None]]:
    """The five AC13 states: (owner read, operator role, submitted form, error code)."""
    offline = _schedule([_version(1), _version(2)], allowance=_allowance(2), occurrences=_occurrences(),
                        last_tick='2026-10-05T00:00:00+00:00')
    live = _schedule([_version(1), _version(2), _version(3, LIVE_AUTHORITY)], allowance=_allowance(3),
                     last_tick='2026-10-05T00:00:00+00:00')
    configured = _schedule([_version(1)], allowance=_allowance(1), occurrences=_occurrences()[1:], last_tick='2026-10-04T00:00:00+00:00')
    submitted = {'expected_version': ['0'], 'timezone': ['Asia/Seoul'], 'daily_at': ['07:15'], 'lookback_days': ['12'],
                 'daily_allowance': ['60'], 'execution_mode': ['offline'],
                 'keywords': ['[{"key": "sunscreen", "query": "aster review", "subject_ids": ["product:sunscreen"]}]']}
    return {'unconfigured': (_schedule([]), True, None, None), 'offline': (offline, True, None, None),
            'live': (live, True, None, None), 'no-operator': (configured, False, None, None),
            'conflict': (_schedule([_version(1)], allowance=_allowance(1), last_tick='2026-10-04T00:00:00+00:00'), True, submitted,
                         'schedule_configuration_conflict')}


def main() -> None:
    archive = subprocess.run([shutil.which('git') or 'git', 'archive', '--format=tar', BASE, 'src'], check=True, capture_output=True).stdout
    with tempfile.TemporaryDirectory() as directory:
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(directory, filter='data')
        sys.path.insert(0, str(Path(directory) / 'src'))
        views = importlib.import_module('smi_review.schedule_views')
        if not str(views.__file__).startswith(directory):
            raise SystemExit('schedule_views was not imported from the base commit')
        for name, (schedule, operator, submitted, error) in states().items():
            html = views.settings(schedule, CSRF, operator, submitted, error)
            (HERE / f'legacy-schedules-{name}.html').write_text(html + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
