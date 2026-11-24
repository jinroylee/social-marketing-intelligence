"""S09 AC2, AC13: the `smi-runtime` command line, refusals and the installed entry point."""

import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from smi_runtime.cli import main
from runtime_support import Harness

ROOT = Path(__file__).parents[1]
SCRIPT = Path(sys.executable).parent / 'smi-runtime'


def run(argv, **kwargs):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(argv, **kwargs)
    return code, out.getvalue()


def write_config(tmp_path, *, runtime=True, manifest=None, components='["tasks"]', evidence='evidence', interval=60):
    lines = ['version = 1', '[local]', f'evidence_dir = "{tmp_path / evidence}"', '[defaults]', f'runtime_interval_seconds = {interval}']
    if manifest:
        lines += ['[offline]', f'manifest = "{manifest}"']
    if runtime:
        lines += ['[runtime]', 'automation_id = "local-runtime"', f'components = {components}', 'restart_policy = "on-failure"',
                  'max_backoff_seconds = 60', '[runtime.tick]', 'max_tasks = 3', 'max_polls = 2', 'max_concurrency = 2', 'max_seconds = 30']
    path = tmp_path / 'runtime.toml'
    path.write_text('\n'.join(lines) + '\n')
    return path


def _no_compose(*args, **kwargs):
    raise AssertionError('argument errors must refuse before composition or database access')


@pytest.mark.parametrize('argv', [
    ['tick', '--conf', 'f.toml'], ['ti', '--config', 'f.toml'], ['--config', 'f.toml', 'tick'], ['tick'],
    ['status', '--config', 'f.toml'], ['tick', '--config'], ['tick', '--config', 'f.toml', '--dsn', "host='unterminated"],
    ['tick', '--config', 'f.toml', '--extra'], ['TICK', '--config', 'f.toml'], ['run', '--confi', 'f.toml'],
    ['health', '--sch', 'x', '--config', 'f.toml'], [], ['tick', '--config', 'f.toml', 'extra'],
])
def test_r16_abbreviated_or_invalid_arguments_exit_2_before_any_access(argv):
    code, out = run(argv, compose=_no_compose)
    assert (code, json.loads(out)) == (2, {'status': 'failed', 'code': 'invalid_arguments'})


def test_r16_variant_real_process_refuses_abbreviations_with_exit_2(tmp_path):
    result = subprocess.run([sys.executable, '-m', 'smi_runtime', 'tick', '--conf', str(tmp_path / 'x.toml')],
                            capture_output=True, text=True, timeout=30, cwd=tmp_path)
    assert (result.returncode, json.loads(result.stdout), result.stderr) == (2, {'status': 'failed', 'code': 'invalid_arguments'}, '')


@pytest.mark.parametrize('command', ['tick', 'run'])
def test_r41_missing_runtime_table_is_blocked_without_database_access(tmp_path, command):
    config = write_config(tmp_path, runtime=False)
    code, out = run([command, '--config', str(config), '--dsn', 'postgresql://nobody@127.0.0.1:1/none'], compose=_no_compose)
    assert (code, json.loads(out)) == (1, {'status': 'blocked', 'code': 'runtime_unconfigured'})
    assert not (tmp_path / 'evidence').exists()


def test_r41_refusals_leave_the_database_unchanged(stack, tmp_path):
    db = stack[0]
    config = write_config(tmp_path, runtime=False, evidence='cli-evidence')
    code, out = run(['tick', '--config', str(config), '--dsn', db.dsn, '--schema', db.schema])
    assert code == 1 and json.loads(out)['code'] == 'runtime_unconfigured'
    code, out = run(['tick', '--conf', str(config), '--dsn', db.dsn, '--schema', db.schema])
    assert code == 2
    with db.connect() as connection:
        assert connection.execute("SELECT to_regclass('runtime_instances') AS t").fetchone()['t'] is None
    assert not (tmp_path / 'cli-evidence').exists()


def test_configuration_errors_print_their_fixed_code(tmp_path):
    path = tmp_path / 'bad.toml'
    path.write_text('version = 1\n[runtime]\nautomation_id = "x"\ncomponents = ["delivery"]\n')
    code, out = run(['tick', '--config', str(path)], compose=_no_compose)
    assert (code, json.loads(out)) == (1, {'status': 'failed', 'code': 'runtime_component_uninstalled'})


def test_unexpected_errors_are_sanitized(tmp_path):
    config = write_config(tmp_path)

    def broken(config, *, dsn=None):
        raise RuntimeError('postgresql://secret@host/db raw failure')
    code, out = run(['tick', '--config', str(config)], compose=broken)
    assert (code, json.loads(out)) == (1, {'status': 'failed', 'code': 'runtime_command_failed'})
    assert 'secret' not in out


def test_r40_help_and_import_write_nothing(tmp_path):
    code, out = run(['--help'], compose=_no_compose)
    assert code == 0 and out.startswith('usage: smi-runtime')
    result = subprocess.run([sys.executable, '-c', 'import smi_runtime, smi_runtime.cli'], capture_output=True, text=True,
                            timeout=30, cwd=tmp_path)
    assert result.returncode == 0 and list(tmp_path.iterdir()) == []


def test_r40_health_command_reads_without_writing_or_creating_the_evidence_directory(stack, tmp_path):
    h = Harness(stack, tmp_path)
    db = h.db
    with h.runtime():
        pass
    config = write_config(tmp_path, evidence='never-created')
    with db.connect() as connection:
        before = connection.execute('SELECT * FROM runtime_instances').fetchall()
    code, out = run(['health', '--config', str(config), '--dsn', db.dsn, '--schema', db.schema])
    assert code == 0
    health = json.loads(out)
    assert [i['state'] for i in health['instances']] == ['stopped']
    with db.connect() as connection:
        assert connection.execute('SELECT * FROM runtime_instances').fetchall() == before
    assert not (tmp_path / 'never-created').exists()


def test_tick_command_runs_one_finite_tick_waits_and_stops(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ids = h.queue(2)
    h.runtime()  # migrate
    config = write_config(tmp_path, manifest=h.manifest)
    code, out = run(['tick', '--config', str(config), '--dsn', h.db.dsn, '--schema', h.db.schema])
    assert code == 0
    result = json.loads(out)
    assert set(result) == {'attempted', 'busy', 'waiting', 'failed', 'next_due', 'components'}
    assert result['components']['tasks']['attempted'] == 2
    from test_tasks import HUMAN
    assert all(h.tasks.read(task, HUMAN)['status'] == 'completed' for task in ids)
    assert all(h.tasks.read(task, HUMAN)['execution']['owner'] == {'actor_id': 'local-runtime', 'kind': 'automation'} for task in ids)
    with h.db.connect() as connection:
        (row,) = connection.execute('SELECT * FROM runtime_instances').fetchall()
    assert row['stopped_at'] is not None


def test_r43_installed_entry_point_ignores_a_foreign_virtual_environment(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(1)
    h.runtime()
    foreign = tmp_path / 'foreign'
    (foreign / 'bin').mkdir(parents=True)
    for name in ('python', 'python3', 'uv', 'smi-runtime'):
        shim = foreign / 'bin' / name
        shim.write_text('#!/bin/sh\nexit 97\n')
        shim.chmod(0o755)
    config = write_config(tmp_path, manifest=h.manifest)
    env = {**os.environ, 'VIRTUAL_ENV': str(foreign), 'PATH': f'{foreign / "bin"}{os.pathsep}{os.environ["PATH"]}'}
    assert SCRIPT.exists()
    result = subprocess.run([str(SCRIPT), 'tick', '--config', str(config), '--dsn', h.db.dsn, '--schema', h.db.schema],
                            capture_output=True, text=True, timeout=120, env=env, cwd=ROOT)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)['components']['tasks']['attempted'] == 1


def test_ac14_smi_ingest_migrate_installs_the_runtime_tables_additively(stack, tmp_path):
    from test_cli import _cli
    db = stack[0]
    for _ in range(2):
        result = _cli(db, tmp_path / 'migrate-evidence', 'migrate')
        assert result.returncode == 0, result.stderr
    with db.connect() as connection:
        for table in ('runtime_instances', 'runtime_component_states', 'runtime_maintenance_runs'):
            assert connection.execute('SELECT to_regclass(%s) AS t', (table,)).fetchone()['t'] is not None
