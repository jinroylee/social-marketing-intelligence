"""S09 AC10–AC12 with real `smi-runtime run` processes: kill at effect boundaries, SIGTERM and restart.

Each child uses only this test's schema. Every wait has a finite deadline.
"""

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


from runtime_support import Harness, LiveHarness
from test_tasks import HUMAN

CHILD = Path(__file__).with_name('runtime_child.py')
DEADLINE = 90


def config(tmp_path, manifest, *, name='runtime.toml', live=False, interval=1):
    lines = ['version = 1', '[local]', f'evidence_dir = "{tmp_path / "child-evidence"}"', '[defaults]',
             f'runtime_interval_seconds = {interval}', '[offline]', f'manifest = "{manifest}"']
    if live:
        lines += ['version = "brightdata-keyword-v1"', '[routes.brightdata_keyword]', 'mode = "provider"', 'enabled = true',
                  'operation_authorized = true', 'source_use_authorized = true', 'credential_env = "S09_SYNTHETIC_PROVIDER_KEY"']
    lines += ['[runtime]', 'automation_id = "local-runtime"', 'components = ["tasks"]', 'restart_policy = "on-failure"',
              'max_backoff_seconds = 60', '[runtime.tick]', 'max_tasks = 3', 'max_polls = 1', 'max_concurrency = 2', 'max_seconds = 30']
    path = tmp_path / name
    path.write_text('\n'.join(lines) + '\n')
    return path


def spawn(db, path, **spec):
    spec['argv'] = ['run', '--config', str(path), '--dsn', db.dsn, '--schema', db.schema]
    env = {**os.environ, 'S09_SYNTHETIC_PROVIDER_KEY': 'synthetic-test-key'}
    return subprocess.Popen([sys.executable, str(CHILD), json.dumps(spec)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, env=env, cwd=Path(__file__).parents[1])


def until(predicate, *, timeout=DEADLINE, what='condition'):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(0.1)
    raise AssertionError(f'timed out waiting for {what}')


def stop(process):
    if process.poll() is None:
        process.send_signal(signal.SIGTERM)
        try:
            process.wait(30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(10)


def observations(db, task_id):
    with db.connect() as connection:
        return connection.execute('SELECT count(*) AS n FROM source_observations o JOIN acquisition_attempts a ON a.run_id=o.run_id '
                                  'WHERE a.task_id=%s', (task_id,)).fetchone()['n']


def instance_states(harness):
    from smi_runtime import RuntimeStore
    from datetime import datetime, timezone
    return [i['state'] for i in RuntimeStore(harness.db).health(datetime.now(timezone.utc))['instances']]


def test_r44_killed_instance_after_the_observation_commit_leaves_one_effect_and_the_other_completes(stack, tmp_path):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    h.runtime()
    path = config(tmp_path, h.manifest)
    marker = tmp_path / 'boundary'
    first = spawn(h.db, path, phase='completion', action='hang', marker=str(marker))
    second = None
    try:
        until(marker.exists, what='the effect boundary')
        second = spawn(h.db, path)
        until(lambda: instance_states(h).count('running') == 2, what='two running instances')
        assert h.tasks.read(task, HUMAN)['execution']['state'] == 'running'
        first.send_signal(signal.SIGKILL)
        first.wait(30)
        until(lambda: h.tasks.read(task, HUMAN)['status'] == 'completed', what='completion by the other instance')
    finally:
        for process in (first, second):
            if process is not None:
                stop(process)
    view = h.tasks.read(task, HUMAN)
    assert view['outcome'] == 'usable_update'
    assert observations(h.db, task) == 1
    assert len(view['attempts']) == 1 and view['attempts'][0]['recovery_count'] == 1
    with h.db.connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM cost_operations WHERE task_id=%s', (task,)).fetchone()['n'] <= 1
        killed = connection.execute('SELECT id,backend_pid FROM runtime_instances WHERE stopped_at IS NULL').fetchall()
        assert len(killed) == 1
        held = connection.execute("SELECT count(*) AS n FROM pg_locks WHERE locktype='advisory' AND pid=%s", (killed[0]['backend_pid'],)).fetchone()['n']
    assert held == 0
    assert sorted(instance_states(h)) == ['stale', 'stopped']


def test_r45_sigterm_finishes_the_executing_task_records_a_stop_and_exits_0(stack, tmp_path):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    h.runtime()
    marker = tmp_path / 'executing'
    result = tmp_path / 'result'
    process = spawn(h.db, config(tmp_path, h.manifest), phase='completion', action='sleep', seconds=2, marker=str(marker), result=str(result))
    try:
        until(marker.exists, what='an executing task')
        process.send_signal(signal.SIGTERM)
        process.wait(DEADLINE)
    finally:
        stop(process)
    assert process.returncode == 0, process.stderr.read()
    assert result.read_text() == '0'
    assert json.loads(process.stdout.read()) == {'status': 'stopped'}
    assert h.tasks.read(task, HUMAN)['status'] == 'completed'
    assert instance_states(h) == ['stopped']


def test_r62_death_after_dispatch_before_a_durable_response_never_reissues(stack, tmp_path):
    from test_live_discovery import live_costs, post
    h = LiveHarness(stack, tmp_path)
    live_costs(h.tasks)
    first_task, second_task = h.queue(2)
    with h.db.connect() as connection:
        connection.execute("UPDATE acquisition_tasks SET submitted_at=submitted_at + interval '1 hour' WHERE id=%s", (second_task,))
    h.runtime()
    path = config(tmp_path, h.tasks.route.manifest_path, live=True)
    marker, first_log, second_log = tmp_path / 'dispatched', tmp_path / 'http-1.log', tmp_path / 'http-2.log'
    with h.db.connect() as connection:
        connection.execute("UPDATE acquisition_tasks SET status='failed',outcome='failure' WHERE id=%s", (second_task,))
    first = spawn(h.db, path, phase='evidence', action='kill', marker=str(marker), http_log=str(first_log), http_reply=[200, [post()]])
    try:
        first.wait(DEADLINE)
    finally:
        stop(first)
    assert first.returncode == -signal.SIGKILL
    assert len(first_log.read_text().splitlines()) == 1
    assert observations(h.db, first_task) == 0
    with h.db.connect() as connection:
        connection.execute("UPDATE acquisition_tasks SET status='queued',outcome=NULL WHERE id=%s", (second_task,))
    second = spawn(h.db, path, http_log=str(second_log), http_reply=[200, [post(post_id='5678', url='https://www.tiktok.com/@example/video/5678')]])
    try:
        until(lambda: h.tasks.read(second_task, HUMAN)['status'] == 'completed', what='the independent task')
        until(lambda: h.tasks.read(first_task, HUMAN)['status'] == 'waiting', what='the uncertain task')
        time.sleep(3)
    finally:
        stop(second)
    view = h.tasks.read(first_task, HUMAN)
    assert view['progress']['reason'] == 'cost_operation_in_flight_or_uncertain'
    assert view['progress']['resumable'] is False
    assert observations(h.db, first_task) == 0
    assert len(second_log.read_text().splitlines()) == 1
    assert view['attempts'][0]['recovery_count'] == 1
    from runtime_support import RUNTIME
    assert first_task not in {t['task_id'] for t in h.runtime_tasks.runnable(RUNTIME, None, 100)['tasks']}
