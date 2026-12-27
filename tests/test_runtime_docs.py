"""S09 AC13, AC16: documented values equal the code, and the documented service command runs."""

import json
import os
from pathlib import Path
import plistlib
import re
import shlex
import signal
import subprocess
import sys
import time

from smi_runtime import codes
from smi_runtime.settings import BACKOFF_LIMITS, MAINTENANCE_LIMITS, TICK_LIMITS
from smi_tasks import runnable
from runtime_support import Harness

ROOT = Path(__file__).parents[1]
GUIDE = (ROOT / 'docs/user-guide.md').read_text()
DEVELOPMENT = (ROOT / 'docs/development.md').read_text()
TASKS = (ROOT / 'docs/tasks.md').read_text()
MONITORING = (ROOT / 'docs/monitoring.md').read_text()
GAP = 'task-built knowledge runs (dataset_id NULL) are not reconciled by reconcile-knowledge'
CLOSED = '`KnowledgeStore.reconcile_support_runs`'  # The purge that closed the gap (S27).
DOCUMENTED = ['uv', 'run', '--locked', 'smi-runtime', 'run', '--config', 'pilot.toml']


def _block(language):
    blocks = re.findall(rf'```{language}\n(.*?)```', GUIDE, re.S)
    return [b for b in blocks if 'smi-runtime' in b]


def documented_service_commands():
    (plist,) = _block('xml')
    (unit,) = _block('ini')
    launchd = plistlib.loads(plist.encode())
    exec_start = next(line.split('=', 1)[1] for line in unit.splitlines() if line.startswith('ExecStart='))
    restart = next(line.split('=', 1)[1] for line in unit.splitlines() if line.startswith('Restart='))
    return launchd, shlex.split(exec_start), restart


def test_r46_service_definitions_run_the_documented_runtime_command():
    launchd, systemd, restart = documented_service_commands()
    assert launchd['ProgramArguments'] == DOCUMENTED
    assert systemd == DOCUMENTED
    assert launchd['KeepAlive'] == {'SuccessfulExit': False}
    assert restart == 'on-failure'
    rows = re.findall(r'^\| `(on-failure|always|never)` \| (.+?) \| (.+?) \|$', GUIDE, re.M)
    assert [r[0] for r in rows] == list(codes.RESTART_POLICIES)
    assert [r[2] for r in rows] == ['on-failure', 'always', 'no']


def test_r46_the_documented_command_starts_and_stops_cleanly(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.runtime()
    config = tmp_path / 'pilot.toml'
    config.write_text('\n'.join([
        'version = 1', '[local]', f'evidence_dir = "{tmp_path / "service-evidence"}"', '[defaults]', 'runtime_interval_seconds = 1',
        '[runtime]', 'automation_id = "local-runtime"', 'components = ["tasks"]', 'restart_policy = "on-failure"', 'max_backoff_seconds = 60',
        '[runtime.tick]', 'max_tasks = 1', 'max_polls = 1', 'max_concurrency = 1', 'max_seconds = 5']) + '\n')
    _, systemd, _ = documented_service_commands()
    entry = Path(sys.executable).parent / systemd[3]
    argv = [str(entry), *systemd[4:-1], str(config), '--dsn', h.db.dsn, '--schema', h.db.schema]
    process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=tmp_path)
    try:
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            with h.db.connect() as connection:
                if connection.execute('SELECT count(*) AS n FROM runtime_instances WHERE last_tick_at IS NOT NULL').fetchone()['n']:
                    break
            time.sleep(0.1)
        process.send_signal(signal.SIGTERM)
        out, err = process.communicate(timeout=60)
    finally:
        if process.poll() is None:
            process.kill()
    assert process.returncode == 0, err
    assert json.loads(out) == {'status': 'stopped'}
    with h.db.connect() as connection:
        assert connection.execute('SELECT stopped_at FROM runtime_instances').fetchone()['stopped_at'] is not None


def test_r31_documented_bounds_components_and_dispositions_equal_the_code():
    for name, (low, high) in TICK_LIMITS.items():
        assert f'`{name}` ({low}–{high})' in DEVELOPMENT, name
    for name, (low, high) in MAINTENANCE_LIMITS.items():
        assert f'`{name}` ({low}–{high})' in DEVELOPMENT, name
    assert f'`max_backoff_seconds` ({BACKOFF_LIMITS[0]}–{BACKOFF_LIMITS[1]})' in DEVELOPMENT
    components = ', '.join(f'`{c}`' for c in codes.COMPONENTS)
    assert components in DEVELOPMENT
    assert '`schedule`, `tasks`, `polling`, `volume`, `maintenance`' in GUIDE
    for state in sorted(codes.COMPONENT_STATES):
        assert f'`{state}`' in GUIDE, state
    for disposition in sorted(codes.DISPOSITIONS):
        assert f'| `{disposition}` |' in TASKS, disposition
    for code in sorted(runnable.KEYWORD_WAIT_CODES | {'provider_pending'}):
        assert f'`{code}`' in TASKS, code
    assert '`smi_costs.codes.REFUSAL_REASONS`' in TASKS
    assert 'runtime-volume:<method>:<D>:<B>' in MONITORING


def test_r32_old_not_installed_sentences_are_gone_and_readiness_shapes_are_documented():
    for document in (DEVELOPMENT, GUIDE, (ROOT / 'docs/architecture.md').read_text()):
        assert 'Continuous runtime is not installed' not in document
        assert 'kept for S09' not in document
        assert 'continuous runtime are still not installed' not in document
        assert 'No queue consumer, dispatcher, cron service or scheduler daemon is deployed' not in document
    assert '{"installed": true, "state": "blocked", "missing_prerequisites": ["runtime"]}' in DEVELOPMENT
    assert '"state": "configured"' in DEVELOPMENT
    assert '4 × `max_items`' in DEVELOPMENT and '3 × `max_items`' not in DEVELOPMENT + GUIDE


def test_ac16_gap_sentence_agents_pair_and_erd():
    for document in (TASKS, (ROOT / 'src/smi_runtime/AGENTS.md').read_text()):
        assert GAP not in document and CLOSED in document
    assert '`smi-ingest reconcile-knowledge --task-runs`' in TASKS
    link = ROOT / 'src/smi_runtime/CLAUDE.md'
    assert link.is_symlink() and os.readlink(link) == 'AGENTS.md'
    model = (ROOT / 'docs/data-model.md').read_text()
    for table in ('runtime_instances', 'runtime_component_states', 'runtime_maintenance_runs'):
        assert f'{table} {{' in model
    for path, phrase in (('src/smi_tasks/AGENTS.md', 'runtime_automations'), ('src/smi_tasks/schedules/AGENTS.md', 'schedule_automations'),
                         ('src/smi_monitoring/polling/AGENTS.md', 'collected_windows'), ('src/smi_monitoring/alerts/AGENTS.md', 'automations='),
                         ('src/smi_ingestion/AGENTS.md', 'expire(limit=None'), ('src/smi_review/configuration/AGENTS.md', '[runtime]')):
        assert phrase in (ROOT / path).read_text(), path


def test_r30_package_script_and_migration_install_the_runtime():
    pyproject = (ROOT / 'pyproject.toml').read_text()
    assert 'smi-runtime = "smi_runtime.cli:main"' in pyproject
    assert '"src/smi_runtime"' in pyproject
    assert 'migrate_runtime(db)' in (ROOT / 'src/smi_ingestion/cli.py').read_text()


def test_no_active_doc_says_the_continuous_runtime_is_absent():
    stale = {'docs/architecture.md': 'Runtime supervision and email transport stay uninstalled.',
             'docs/campaigns.md': 'Continuous deployment of a scheduler or dispatcher stays future work.',
             'docs/user-guide.md': 'this guide supplies no continuous process'}
    for path, phrase in stale.items():
        assert phrase not in (ROOT / path).read_text(), path
    assert 'Email transport stays uninstalled.' not in (ROOT / 'docs/architecture.md').read_text()
