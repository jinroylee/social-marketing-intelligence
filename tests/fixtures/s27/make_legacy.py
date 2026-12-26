"""Record keyword tasks of the code before S27 (run before the first product edit of S27).

Run it with the test database wrapper:
``uv run --locked pytest -q tests/fixtures/s27/make_legacy.py``. pytest collects this file only when the command names it.

Each scenario runs the real proposal, approval, schedule and worker code of the base with simulated HTTP. A stop of the
process is an exception at one named commit or in one simulated HTTP call. The recorder then writes each row of each table that
has a row, and the payload files, to ``<scenario>.json``. The text ``@ROOT@`` replaces the temporary directory. ``clock`` is the
Python time of the run: a test must use it again, because the cost period of the fixture is relative to it.

``q16-base.json`` holds the base results of the two cases of S27-Q16, and ``digests.json`` holds base digests with fixed inputs.
``MANIFEST.sha256`` pins each file. The script refuses to run when the product code is not the code of ``BASE``.
"""

from __future__ import annotations

import base64
import hashlib
import json
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest
from psycopg import sql

from smi_tasks import AcquisitionTasks, OfflineTaskWorker, SupplementationPolicy
from smi_tasks.contracts import execution_configuration_digest
from smi_tasks.schedules import ScheduledDiscovery
from support.clock import BASE as CLOCK_BASE
from test_keyword_discovery import approved_task, discovery_setup, proposal
from test_live_discovery import enabled, live_costs, live_setup, post
from test_live_schedules import live_schedule
from test_schedules import Clock, config
from test_supplementation import boundary, configured, profile, target
from test_tasks import HUMAN, WORKER

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
BASE = '2f598bf80b807cba5cd3233719a988787ff4701a'
TOKEN = '@ROOT@'  # noqa: S105 - a path placeholder, not a secret
LIVE = replace(enabled(), profile_supplementation_authorized=True)


class Stopped(BaseException):
    """The simulated end of the worker process."""


def git(*args: str) -> str:
    return subprocess.run([shutil.which('git') or 'git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture(autouse=True)
def base_code():
    assert git('diff', '--name-only', BASE, '--', 'src') == '', 'the product code is not the code of the base'


def stop_at(phase: str, number: int = 1):
    """A ``before_commit`` observer that ends the process at commit ``number`` of ``phase``."""
    seen = []

    def observe(name):
        if name == phase:
            seen.append(name)
            if len(seen) == number:
                raise Stopped(phase)
    return observe


def dump(db, tmp_path) -> dict[str, list]:
    with db.connect() as connection:
        names = [r['table_name'] for r in connection.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() AND table_type='BASE TABLE' ORDER BY 1").fetchall()]
        rows = {name: [r['row'] for r in connection.execute(sql.SQL('SELECT to_jsonb(t)::text AS row FROM {} t ORDER BY 1').format(
            sql.Identifier(name))).fetchall()] for name in names}
    roots = sorted({str(tmp_path), str(tmp_path.resolve())}, key=len, reverse=True)

    def portable(text: str):
        for root in roots:
            text = text.replace(root, TOKEN)
        return json.loads(text)
    return {name: [portable(row) for row in values] for name, values in rows.items() if values}


def record(name: str, db, tmp_path, task_id: str) -> dict:
    files = {str(path.relative_to(tmp_path)): base64.b64encode(path.read_bytes()).decode()
             for path in sorted(tmp_path.rglob('*')) if path.is_file()}
    document = {'base': BASE, 'scenario': name, 'clock': CLOCK_BASE.isoformat(), 'task_id': task_id, 'files': files, 'tables': dump(db, tmp_path)}
    write(f'{name}.json', document)
    return document


def write(name: str, document) -> None:
    (HERE / name).write_text(json.dumps(document, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    names = sorted(path.name for path in HERE.glob('*.json'))
    manifest = ''.join(f'{hashlib.sha256((HERE / n).read_bytes()).hexdigest()}  {n}\n' for n in names)
    (HERE / 'MANIFEST.sha256').write_text(manifest, encoding='utf-8')


def one(document: dict) -> dict:
    return next(t for t in document['tables']['acquisition_tasks'] if t['id'] == document['task_id'])


def worker(tasks, evidence, *, live=LIVE, **options):
    return OfflineTaskWorker(tasks.db, evidence.root, live_discovery=live, **options)


def stopped(tasks, evidence, task_id, observer):
    with pytest.raises(Stopped):
        worker(tasks, evidence, before_commit=observer).run_one(task_id, WORKER)


# scenario, policy changes, replies, stop phase and its number, state and reason of the saved document
INTERRUPTED = [
    ('queued', {}, [], None, 0, None, None),
    ('collecting', {}, [], 'discovery_decision', 1, None, None),
    ('selected', {}, [post()], 'cost_dispatch', 2, 'selected', 'valuable_missing_field'),
    ('returned-pending', {}, [post(), profile()], 'canonical', 2, 'returned', 'awaiting_mapping'),
    ('returned-applied', {}, [post(), profile()], 'supplementation_read', 1, 'returned', 'awaiting_mapping'),
    ('stopped-value', {'expected_information_value': 0}, [post()], 'selection', 1, 'stopped', 'insufficient_information_value'),
    ('publishing-document', {}, [post(), profile()], 'publication', 1, 'completed', 'field_observed'),
]


@pytest.mark.parametrize(('name', 'policy', 'replies', 'phase', 'number', 'state', 'reason'), INTERRUPTED, ids=[i[0] for i in INTERRUPTED])
def test_interrupted(stack, tmp_path, monkeypatch, name, policy, replies, phase, number, state, reason):
    tasks, evidence, _ = configured(stack, tmp_path, **policy)
    calls = boundary(monkeypatch, [(200, [reply]) for reply in replies])
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    if phase:
        stopped(tasks, evidence, task_id, stop_at(phase, number))
    document = record(name, tasks.db, tmp_path, task_id)
    saved = one(document)['supplementation']
    assert (saved and (saved['state'], saved['reason'])) == (state and (state, reason))
    assert one(document)['outcome'] is None and len(calls) == len(replies)


def test_dispatched(stack, tmp_path, monkeypatch):
    """The process ends inside the profile request: the dispatch record is committed and no response came."""
    tasks, evidence, _ = configured(stack, tmp_path)
    replies = [(200, [post()]), (200, [profile()])]
    calls = boundary(monkeypatch, replies)
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    seen = []

    def observe(phase):
        # The first commit after the response of the profile request.
        seen.append(phase)
        if seen.count('supplementation_decision') == 2:
            raise Stopped(phase)
    stopped(tasks, evidence, task_id, observe)
    document = record('dispatched', tasks.db, tmp_path, task_id)
    assert one(document)['supplementation']['state'] == 'selected' and len(calls) == 2
    assert [a['state'] for a in document['tables']['cost_admissions']] == ['dispatched', 'dispatched']


def test_waiting(stack, tmp_path, monkeypatch):
    tasks, evidence, _ = configured(stack, tmp_path)
    boundary(monkeypatch, [])
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    result = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert result['progress']['reason'] == 'live_discovery_disabled'
    assert one(record('waiting', tasks.db, tmp_path, task_id))['supplementation'] is None


def test_waiting_snapshot(stack, tmp_path, monkeypatch):
    tasks, evidence, _ = configured(stack, tmp_path)
    boundary(monkeypatch, [(202, {'snapshot_id': 'sd_safe123'})])
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    result = worker(tasks, evidence).run_one(task_id, WORKER)
    assert result['progress']['code'] == 'provider_pending'
    assert one(record('waiting-snapshot', tasks.db, tmp_path, task_id))['supplementation'] is None


def test_waiting_schedule(stack, tmp_path, monkeypatch):
    """An active live schedule with a pinned policy and no profile target; its task waits before the broad request."""
    _, tasks, evidence = live_schedule(stack, tmp_path)
    tasks = AcquisitionTasks(tasks.db, route=replace(tasks.route, supplementation=SupplementationPolicy()), authority=tasks.authority,
                             live_discovery_enabled=True)
    live_costs(tasks)
    boundary(monkeypatch, [])
    owner = ScheduledDiscovery(tasks, clock=Clock())
    owner.configure(config(), HUMAN, expected_version=0, live=True)
    task_id = owner.tick(WORKER)['created_occurrences'][0]['task_id']
    result = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert result['outcome'] is None
    saved = one(record('waiting-schedule', tasks.db, tmp_path, task_id))['supplementation']
    assert (saved['state'], saved['reason']) == ('stopped', 'profile_target_not_approved')


def test_publishing_without_document(stack, tmp_path, monkeypatch):
    tasks, evidence = live_setup(stack, tmp_path)
    live_costs(tasks)
    boundary(monkeypatch, [(200, [post()])])
    task_id = approved_task(tasks)
    stopped(tasks, evidence, task_id, stop_at('publication'))
    document = record('publishing', tasks.db, tmp_path, task_id)
    assert one(document)['supplementation'] is None and document['tables']['acquisition_attempts'][0]['publication_support']


def test_terminal(stack, tmp_path, monkeypatch):
    tasks, evidence, _ = configured(stack, tmp_path)
    boundary(monkeypatch, [(200, [post()]), (200, [profile()])])
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    assert worker(tasks, evidence).run_one(task_id, WORKER)['outcome'] == 'usable_update'
    assert one(record('terminal', tasks.db, tmp_path, task_id))['supplementation']['reason'] == 'field_observed'


def test_terminal_without_document(stack, tmp_path):
    tasks, evidence, _ = discovery_setup(stack, tmp_path)
    task_id = approved_task(tasks)
    assert OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)['outcome'] == 'usable_update'
    assert one(record('terminal-offline', tasks.db, tmp_path, task_id))['supplementation'] is None


@pytest.mark.parametrize(('age_days', 'freshness'), [(0, 'fresh'), (2, 'stale')])
def test_terminal_supported(stack, tmp_path, monkeypatch, age_days, freshness):
    from datetime import timedelta

    from smi_ingestion.contracts import RunLimits
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications

    tasks, evidence, _ = configured(stack, tmp_path)
    monkeypatch.setenv('BRIGHTDATA_API_TOKEN', 'dummy-secret')
    boundary(monkeypatch, [(200, [profile(nickname='Already known')]), (200, [post()])])
    manifest = tmp_path / 'ordinary-profile.json'
    manifest.write_text(json.dumps({'adapter': 'brightdata-tiktok', 'references': ['https://www.tiktok.com/@example'], 'num_of_posts': 1}))
    report = stack[2].ingest(manifest, RunLimits(max_requests=1))
    KnowledgePublications(tasks.db).publish(IngestedEvidence(tasks.db).select_run(report['run_id'], HUMAN), HUMAN, request_id='ordinary-profile')
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    worker(tasks, evidence, clock=lambda: CLOCK_BASE + timedelta(days=age_days)).run_one(task_id, WORKER)
    saved = one(record(f'terminal-{freshness}', tasks.db, tmp_path, task_id))['supplementation']
    assert (saved['reason'], saved['checks']['freshness']) == ('field_already_supported', freshness)


def q16_case(name, stack, tmp_path, monkeypatch, replies):
    tasks, evidence, costs = configured(stack, tmp_path)
    calls = boundary(monkeypatch, replies)
    clock = [CLOCK_BASE]
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    from datetime import timedelta
    for _ in range(len(replies)):
        result = worker(tasks, evidence, clock=lambda: clock[0]).run_one(task_id, WORKER)
        clock[0] += timedelta(seconds=20)
        if result['outcome'] is not None:
            break
    path = HERE / 'q16-base.json'
    saved = json.loads(path.read_text()) if path.exists() else {'base': BASE}
    coverage = result['coverage']
    saved[name] = {'outcome': result['outcome'], 'failure': result['failure'], 'supplementation': {k: result['supplementation'][k] for k in ('state', 'reason', 'decision')},
                   'http_requests': len(calls), 'publications': len(result['publication_ids']), 'issues': [i['code'] for i in coverage['issues']],
                   'input_coverage': coverage['input_coverage'], 'requests_used': coverage['requests_used'],
                   'returned_records': coverage['returned_records'], 'outstanding_amount': costs.allowance('live-oct', HUMAN)['outstanding_amount']}
    write('q16-base.json', saved)


def test_q16_no_record(stack, tmp_path, monkeypatch):
    q16_case('no_record', stack, tmp_path, monkeypatch, [(200, [])])


def test_q16_failed_record(stack, tmp_path, monkeypatch):
    q16_case('failed_record', stack, tmp_path, monkeypatch,
             [(202, {'snapshot_id': 'sd_safe123'}), (200, {'snapshot_id': 'sd_safe123', 'dataset_id': 'gd_lu702nij2f790tmv9h', 'status': 'failed'})])


def test_digests(stack, tmp_path):
    """Scope and digest values with a fixed manifest path, for the equality check of E151."""
    tasks, _, _ = configured(stack, tmp_path)
    saved = tasks.save_proposal(proposal(profile_supplement=target()), WORKER, request_id='digest')
    scope = {**saved['scope']} if 'scope' in saved else {**tasks.read_proposal(saved['proposal_id'], HUMAN)['scope']}
    scope.pop('execution_digest', None)
    limits = tasks.read_proposal(saved['proposal_id'], HUMAN)['limits']
    write('digests.json', {'base': BASE, 'scope': scope, 'limits': limits,
                           'execution_digest': execution_configuration_digest(scope, limits, '/fixed/manifest.json')})
