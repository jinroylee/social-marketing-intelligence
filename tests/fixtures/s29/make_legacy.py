"""Write the base inbox page fixtures of S29 AC20 from real owner rows (run before the first edit of the code).

Run it with the test database wrapper: ``uv run --locked python -m pytest -q tests/fixtures/s29/make_legacy.py``. pytest collects
this file only when the command names it.

It renders ``GET /inbox`` and ``GET /inbox/{id}`` through the real ``ReviewApp`` for each case of ``s29_support.CASES``. The base
is the commit ``BASE``, which has S23, S24 and S27. The script first checks that ``inbox_views.py`` and the owners are the
files of the base. It writes:

- ``legacy-<case>.html`` and ``legacy-<case>-detail.html`` (each case with a completion);
- ``legacy-not-found.html`` and ``legacy-malformed.html``;
- ``legacy-statuses.json``: the base answer of each method on the inbox addresses;
- ``base-owner-results.json``: the results of the owner methods that stay (E15) and the output of the three commands (E163);
- ``base-configuration.json``: the configuration digests and the readiness rows that stay (E34, AC22);
- ``MANIFEST.sha256``: the base commit and the digest of each file.

Each identity has a stable name and each event a fixed time, so a second run gives equal files. After the removal of
``inbox_views.py`` the script cannot render the pages again; the committed files are the record.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from smi_review.configuration import PilotConfig, readiness
from s29_support import CASES, build_case, owner_results
from test_cli import _cli
from test_review import running

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
BASE = '60598d0d49bd9dda7d0ff3929e288d3c1369aa3a'
UNCHANGED = ('src/smi_review/inbox_views.py', 'src/smi_review/app.py', 'src/smi_tasks/notifications/store.py', 'src/smi_monitoring/alerts/store.py',
             'src/smi_monitoring/semantic/store.py', 'src/smi_monitoring/engagement/store.py', 'src/smi_monitoring/semantic/shift/store.py',
             'src/smi_review/configuration/settings.py', 'src/smi_review/configuration/readiness.py')
UNKNOWN = '00000000-0000-4000-8000-000000000029'
WRITTEN: dict[str, bytes] = {}
OWNERS: dict[str, dict] = {}

# Configuration documents that have none of the S29 keys; the digest of each stays (E34).
DOCUMENTS = {
    'empty': {'version': 1},
    'operators': {'version': 1, 'review': {'schedule_operator': True, 'monitoring_operator': True, 'spending_operator': True}},
    'routes': {'version': 1, 'routes': {'email': {'mode': 'provider', 'credential_env': 'PILOT_EMAIL'}, 'x_recent': {'mode': 'provider'}}},
    'runtime': {'version': 1, 'runtime': {'automation_id': 'runtime', 'components': ['tasks'], 'restart_policy': 'never', 'max_backoff_seconds': 60,
                                          'tick': {'max_tasks': 5, 'max_polls': 5, 'max_concurrency': 1, 'max_seconds': 60}}},
}


def git(*arguments: str) -> str:
    return subprocess.run([shutil.which('git') or 'git', *arguments], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def stable_output(case, text: str) -> str:
    return re.sub(r'("support_digest": ")[0-9a-f]{64}"', r'\1<64 hex characters>"', case.stable(text))


def test_the_code_is_the_base():
    assert git('diff', '--name-only', BASE, '--', *UNCHANGED) == ''


@pytest.mark.parametrize('key', list(CASES))
def test_render(stack, tmp_path, monkeypatch, key):
    case = build_case(key, stack, tmp_path, monkeypatch)
    response = case.app.handle('GET', '/inbox')
    assert response.status == 200
    WRITTEN[f'legacy-{key}.html'] = case.stable(response.body.decode()).encode()
    for event in case.app.inbox.list(case.app.actor)[:1]:
        response = case.app.handle('GET', '/inbox/' + event['event_id'])
        assert response.status == 200
        WRITTEN[f'legacy-{key}-detail.html'] = case.stable(response.body.decode()).encode()
    OWNERS[key] = owner_results(case)
    if key == 'task-usable':
        [event] = case.app.inbox.list(case.app.actor)
        commands = {'list-inbox': ('list-inbox',), 'inspect-completion': ('inspect-completion', event['event_id']),
                    'reconcile-completions': ('reconcile-completions',), 'inspect-unknown': ('inspect-completion', UNKNOWN)}
        OWNERS['commands'] = {}
        for name, arguments in commands.items():
            process = _cli(case.app.inbox.db, stack[1].root, *arguments)
            OWNERS['commands'][name] = {'code': process.returncode, 'stdout': stable_output(case, process.stdout), 'stderr': process.stderr}


def test_refusals(stack, tmp_path, monkeypatch):
    app = build_case('empty', stack, tmp_path, monkeypatch).app
    statuses = {}
    for name, path in (('not-found', '/inbox/' + UNKNOWN), ('malformed', '/inbox/not-a-completion')):
        response = app.handle('GET', path)
        WRITTEN[f'legacy-{name}.html'], statuses[name] = response.body, response.status
    with running(app) as url:
        parts = urlsplit(url)
        for method in ('GET', 'POST', 'PUT', 'DELETE', 'HEAD'):
            for path in ('/inbox', f'/inbox/{UNKNOWN}', '/inbox/', f'/inbox/{UNKNOWN}/regenerate'):
                connection = HTTPConnection(parts.hostname, parts.port, timeout=10)
                connection.request(method, path, headers={'Host': parts.netloc, 'Origin': url, 'Content-Type': 'application/x-www-form-urlencoded'},
                                   body='csrf=' + app.csrf if method == 'POST' else None)
                statuses[f'{method} {path.replace(UNKNOWN, "<id>")}'] = connection.getresponse().status
                connection.close()
    WRITTEN['legacy-statuses.json'] = (json.dumps(statuses, indent=1, sort_keys=True) + '\n').encode()


def test_configuration(stack):
    result = {}
    for name, document in DOCUMENTS.items():
        config = PilotConfig.from_document(document, base=Path('/s29'))
        rows = readiness(config, environ={'PILOT_EMAIL': 'fake-credential'}, database=stack[0])
        rows['routes'].pop('email')
        result[name] = {'digest': config.digest, 'readiness': rows}
    WRITTEN['base-configuration.json'] = (json.dumps(result, indent=1, sort_keys=True) + '\n').encode()


def test_write_the_files():
    assert set(OWNERS) == {*CASES, 'commands'}
    WRITTEN['base-owner-results.json'] = (json.dumps(OWNERS, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode()
    for name, body in WRITTEN.items():
        (HERE / name).write_bytes(body)
    lines = [f'# base {BASE}', *(f'{hashlib.sha256(body).hexdigest()}  {name}' for name, body in sorted(WRITTEN.items()))]
    (HERE / 'MANIFEST.sha256').write_text('\n'.join(lines) + '\n', encoding='utf-8')
