"""H5 AC1-AC3: the parallel python stage, one database per pytest-xdist worker and count-based timing tests.

Child pytest runs use small synthetic projects, the real ``tools/check.py`` stage flags and the real
``tests/worker_databases.py`` plugin. Database rows run against the configured test PostgreSQL; their child
worker databases derive from this process's own database and are dropped by the children.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import textwrap

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
import pytest

from conftest import DSN
import worker_databases as W

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tools.check as checks
from tools.stage_evidence import STAGES, load_frames, outcomes, python_counts

CHILD_SECONDS = 300
# Child runs that create and drop worker databases run one at a time on one worker (--dist loadgroup), so the
# suite never creates or drops several databases at once (H5 decision (e)).
CHILD_DATABASES = pytest.mark.xdist_group('h5_child_databases')
NODE_SUMMARY = 'ℹ tests 1\nℹ pass 1\nℹ fail 0\nℹ cancelled 0\n'.encode()


def database_name(dsn: str) -> str:
    return conninfo_to_dict(dsn)['dbname']


def child_environment(**extra: str) -> dict[str, str]:
    """This process's environment for a child pytest run that is not an xdist worker of this run."""
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith('PYTEST_XDIST_') and key not in {W.MARKER, 'PYTEST_ADDOPTS', 'PYTEST_PLUGINS'}}
    environment.update({'SMI_TEST_DATABASE_URL': DSN, 'PYTHONPATH': str(ROOT / 'tests'), **extra})
    return environment


def stage_flags(coverage_xml: Path, workers: str) -> list[str]:
    """The ``--parallel`` python stage arguments of ``tools/check.py`` after the interpreter, with ``workers`` for ``-n``.

    The stage is serial by default (H5-N1); ``tools/check.py --parallel`` adds ``-n <worker_count()> --dist loadgroup``.
    """
    command = checks.pytest_command(ROOT, coverage_xml, parallel=True)
    index = command.index('-n')
    return [*command[1:index + 1], workers, *command[index + 2:]]


def project(tmp_path: Path, files: dict[str, str]) -> Path:
    root = tmp_path / 'project'
    for name, text in files.items():
        path = root / 'tests' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text))
    return root


def run_child(root: Path, arguments: list[str], environment: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Run a child in ``root``; its own coverage data goes beside the project, never into this run's data."""
    environment = dict(environment or child_environment())
    environment['COVERAGE_FILE'] = str(root.parent / '.coverage-child')
    return subprocess.run([sys.executable, *arguments, '-p', 'no:cacheprovider'], cwd=root,
                          env=environment, capture_output=True, text=True, timeout=CHILD_SECONDS)


def summary(result: subprocess.CompletedProcess) -> dict[str, int]:
    counts = python_counts(result.stdout)
    assert counts is not None, result.stdout[-2000:] + result.stderr[-2000:]
    return counts


def collected(root: Path) -> int:
    result = run_child(root, ['-m', 'pytest', '--collect-only', '-q', '-n', '0', '--continue-on-collection-errors'])
    return sum(1 for line in result.stdout.splitlines() if '::' in line)


def drop_child_databases(base: str) -> None:
    """Drop databases that interrupted child runs left in this process's child namespace ``<base>_gw*``.

    Under xdist ``base`` is this worker's own database, and only the one ``h5_child_databases`` group uses
    that namespace, one test at a time.
    """
    with psycopg.connect(DSN, autocommit=True) as connection:
        for name in worker_databases_left(base):
            connection.execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(sql.Identifier(name)))


def worker_databases_left(base: str) -> list[str]:
    pattern = base.replace('_', r'\_') + r'\_gw%'
    with psycopg.connect(DSN) as connection:
        return [row[0] for row in connection.execute('SELECT datname FROM pg_database WHERE datname LIKE %s', (pattern,))]


# --- AC1: every collected item runs; native counters -------------------------------------------------------

def test_r1_the_python_stage_runs_serially_and_keeps_every_test_flag(tmp_path):
    command = checks.pytest_command(ROOT, tmp_path / 'coverage.xml')
    assert command[:3] == [sys.executable, '-m', 'pytest']
    assert '-n' not in command and '--dist' not in command  # H5-N1: serial by default; no variable.
    assert '--maxfail=0' in command and '--continue-on-collection-errors' in command and '--maxfail=1' not in command
    assert command[3:9] == ['-p', 'xdist', '-p', 'pytest_cov', '-p', 'worker_databases']


@CHILD_DATABASES
def test_r2_a_failure_and_a_collection_error_leave_every_other_item_run(tmp_path):
    root = project(tmp_path, {
        'test_ok.py': 'def test_one():\n    pass\n\ndef test_two():\n    pass\n',
        'test_fail.py': 'def test_fails():\n    assert False\n',
        'test_broken.py': 'import h5_module_that_does_not_exist\n\ndef test_never():\n    pass\n'})
    result = run_child(root, stage_flags(tmp_path / 'coverage.xml', '2'))
    counts = summary(result)
    assert result.returncode == 1
    assert (counts['passed'], counts['failed'], counts['errors']) == (2, 1, 1)
    items = sum(counts[key] for key in ('passed', 'failed', 'skipped', 'xfailed', 'xpassed'))
    assert items == collected(root) == 3  # The uncollectable module contributes its error, not items.


@CHILD_DATABASES
def test_r43_a_teardown_error_keeps_passed_and_errors_as_pytest_reports_them(tmp_path):
    root = project(tmp_path, {'test_teardown.py': '''\
        import pytest

        @pytest.fixture
        def resource():
            yield 1
            raise RuntimeError('teardown failed')

        def test_body(resource):
            assert resource == 1
        '''})
    result = run_child(root, stage_flags(tmp_path / 'coverage.xml', '2'))
    counts = summary(result)
    assert result.returncode == 1
    assert (counts['passed'], counts['errors'], counts['failed']) == (1, 1, 0)
    assert collected(root) == 1


@CHILD_DATABASES
def test_r16_support_helpers_are_imported_not_collected_under_xdist(tmp_path):
    root = project(tmp_path, {'test_a.py': 'from a_support import VALUE\n\ndef test_a():\n    assert VALUE == 1\n',
                              'a_support.py': 'VALUE = 1\n\ndef test_hidden():\n    raise AssertionError\n'})
    result = run_child(root, stage_flags(tmp_path / 'coverage.xml', '2'))
    assert result.returncode == 0 and summary(result)['passed'] == 1


@CHILD_DATABASES
def test_r30_explicit_plugins_load_when_plugin_autoload_is_disabled(tmp_path):
    root = project(tmp_path, {'test_a.py': 'import os\n\ndef test_a():\n    assert os.environ["PYTEST_XDIST_WORKER"].startswith("gw")\n'})
    result = run_child(root, stage_flags(tmp_path / 'coverage.xml', '2'),
                       child_environment(PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'))
    assert result.returncode == 0 and summary(result)['passed'] == 1
    assert (tmp_path / 'coverage.xml').is_file()  # pytest-cov ran and wrote the XML where it was told.
    assert not list(root.glob('.coverage*'))


@CHILD_DATABASES
def test_r32_xdist_and_coverage_output_stays_inside_the_python_frame(tmp_path):
    root = project(tmp_path, {'test_a.py': 'def test_a():\n    pass\n'})
    log, frames = tmp_path / 'stdout.log', tmp_path / 'frames.jsonl'
    script = textwrap.dedent(f'''\
        import sys
        sys.path.insert(0, {str(ROOT)!r})
        from tools.stage_runner import Runner
        runner = Runner({str(frames)!r})
        for stage in {STAGES[:STAGES.index('python')]!r}:
            runner.event(kind='start', stage=stage)
            if stage == 'node':
                runner.write({NODE_SUMMARY!r})
            runner.event(kind='end', stage=stage, exit_code=0)
        code = runner.run('python', [sys.executable, *{stage_flags(tmp_path / 'coverage.xml', '2')!r}, '-p', 'no:cacheprovider'], cwd={str(root)!r})
        runner.event(kind='start', stage='coverage')
        runner.event(kind='end', stage='coverage', exit_code=0)
        sys.exit(runner.finish(code))
        ''')
    with log.open('wb') as stdout:
        child = subprocess.run([sys.executable, '-c', script], stdout=stdout, stderr=subprocess.STDOUT,
                               env=child_environment(COVERAGE_FILE=str(tmp_path / '.coverage-child')), timeout=CHILD_SECONDS)
    data, loaded = log.read_bytes(), load_frames(frames)
    start = next(f['offset'] for f in loaded if f['kind'] == 'start' and f['stage'] == 'python')
    end = next(f['offset'] for f in loaded if f['kind'] == 'end' and f['stage'] == 'python')
    for line in (b'bringing up nodes', b'Coverage XML written'):  # xdist start-up and pytest-cov output.
        assert start <= data.index(line) < end, line
    counts, states, valid = outcomes(log, loaded, child.returncode)
    assert child.returncode == 0 and valid and states == {'python': 'completed', 'node': 'completed'}
    assert counts['python']['passed'] == 1


# --- AC2: one database per worker ------------------------------------------------------------------------

def test_ac2_the_worker_database_derives_from_the_configured_database():
    url = W.worker_database({'PYTEST_XDIST_WORKER': 'gw3', 'SMI_TEST_DATABASE_URL': 'postgresql://u:secret@h:1/base'})
    assert (url.name, conninfo_to_dict(url.dsn)['dbname'], conninfo_to_dict(url.dsn)['password']) == ('base_gw3', 'base_gw3', 'secret')
    keys = W.worker_database({'PYTEST_XDIST_WORKER': 'gw0', 'SMI_TEST_DATABASE_URL': 'host=h dbname=review user=r'})
    assert keys.name == 'review_gw0' and conninfo_to_dict(keys.base)['dbname'] == 'review'
    assert W.worker_database({'SMI_TEST_DATABASE_URL': 'dbname=x'}) is None  # Not an xdist worker.
    assert W.worker_database({'PYTEST_XDIST_WORKER': 'gw0', W.MARKER: 'x_gw1'}) is None  # A child keeps its parent's database.


def test_r14_without_createdb_the_run_stops_once_with_the_fixed_message(tmp_path):
    root = project(tmp_path, {'test_a.py': 'def test_a():\n    pass\n',
                              'h5_deny.py': 'import worker_databases\nworker_databases.role_can_create = lambda dsn: False\n'})
    unprinted = 'postgresql://smi:H5-UNPRINTED-SECRET@127.0.0.1:1/smi'
    environment = child_environment(PYTHONPATH=os.pathsep.join([str(ROOT / 'tests'), str(root / 'tests')]))
    environment['SMI_TEST_DATABASE_URL'] = unprinted
    result = run_child(root, ['-m', 'pytest', '-p', 'xdist', '-p', 'worker_databases', '-p', 'h5_deny', '-n', '2', '-q'], environment)
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert output.count(W.MESSAGE) == 1
    assert 'H5-UNPRINTED-SECRET' not in output and '127.0.0.1' not in output
    assert 'passed' not in output  # The run does not fall back to a serial run.


def test_r14_the_privilege_check_reads_the_role_of_the_configured_database():
    with psycopg.connect(DSN) as connection:
        expected = connection.execute('SELECT rolcreatedb OR rolsuper FROM pg_roles WHERE rolname = current_user').fetchone()[0]
    assert W.role_can_create(DSN) is expected


DATABASE_TEST = '''\
    import os
    import psycopg

    def test_database():
        with psycopg.connect(os.environ['SMI_TEST_DATABASE_URL']) as connection:
            current = connection.execute('SELECT current_database()').fetchone()[0]
            pattern = os.environ['H5_BASE_DATABASE'].replace('_', r'\\_') + r'\\_gw%'
            existing = sorted(row[0] for row in connection.execute(
                'SELECT datname FROM pg_database WHERE datname LIKE %s', (pattern,)))
            stale = connection.execute("SELECT to_regclass('public.h5_stale_marker')").fetchone()[0]
        with open(os.environ['H5_REPORT'], 'w') as report:
            report.write(repr((current, os.environ.get('PYTEST_XDIST_WORKER'), existing, stale)))
    '''


def database_report(tmp_path: Path, workers: str | None, *, clear: bool = True) -> tuple:
    if clear:
        drop_child_databases(database_name(DSN))
    root = project(tmp_path, {'test_database.py': DATABASE_TEST})
    report = tmp_path / 'report.txt'
    arguments = ['-m', 'pytest', '-p', 'xdist', '-p', 'worker_databases', '-q', *(['-n', workers] if workers else [])]
    result = run_child(root, arguments, child_environment(H5_BASE_DATABASE=database_name(DSN), H5_REPORT=str(report)))
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    import ast
    return ast.literal_eval(report.read_text())


def test_r25_r28_without_xdist_the_configured_database_is_used_unchanged(tmp_path):
    current, worker, existing, _ = database_report(tmp_path, None)
    assert (current, worker, existing) == (database_name(DSN), None, [])


@CHILD_DATABASES
def test_r25_with_xdist_the_worker_uses_its_own_database(tmp_path):
    current, worker, existing, _ = database_report(tmp_path, '1')
    assert worker == 'gw0' and current == f'{database_name(DSN)}_gw0' and existing == [current]
    assert worker_databases_left(database_name(DSN)) == []  # Dropped at session end.


@CHILD_DATABASES
def test_r7_workers_without_a_test_create_no_database(tmp_path):
    current, worker, existing, _ = database_report(tmp_path, '3')
    assert existing == [current] == [f'{database_name(DSN)}_{worker}']
    assert worker_databases_left(database_name(DSN)) == []


@CHILD_DATABASES
def test_r15_a_database_left_by_an_interrupted_run_is_recreated(tmp_path):
    stale = f'{database_name(DSN)}_gw0'
    drop_child_databases(database_name(DSN))
    with psycopg.connect(DSN, autocommit=True) as connection:
        connection.execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(sql.Identifier(stale)))
        connection.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(stale)))
    try:
        with psycopg.connect(W.worker_database({'PYTEST_XDIST_WORKER': 'gw0', 'SMI_TEST_DATABASE_URL': DSN}).dsn,
                             autocommit=True) as connection:
            connection.execute('CREATE TABLE h5_stale_marker (id int)')
        current, _, _, marker = database_report(tmp_path, '1', clear=False)
        assert current == stale and marker is None
    finally:
        with psycopg.connect(DSN, autocommit=True) as connection:
            connection.execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(sql.Identifier(stale)))


@CHILD_DATABASES
def test_r44_a_lock_of_another_worker_is_absent_from_a_filtered_observation(tmp_path):
    root = project(tmp_path, {'test_locks.py': '''\
        import json, os, time
        from pathlib import Path
        import psycopg

        KEY = 937440
        SYNC = Path(os.environ['H5_SYNC'])
        OWN = "database = (SELECT oid FROM pg_database WHERE datname = current_database())"

        def wait_for(name):
            deadline = time.monotonic() + 60
            while not (SYNC / name).exists():
                assert time.monotonic() < deadline, name
                time.sleep(0.05)

        def test_hold():
            with psycopg.connect(os.environ['SMI_TEST_DATABASE_URL'], autocommit=True) as holder:
                holder.execute('SELECT pg_advisory_lock(%s)', (KEY,))
                current = holder.execute('SELECT current_database()').fetchone()[0]
                (SYNC / 'held').write_text(json.dumps([os.environ['PYTEST_XDIST_WORKER'], current]))
                wait_for('observed')

        def test_observe():
            wait_for('held')
            worker, database = json.loads((SYNC / 'held').read_text())
            try:
                assert worker != os.environ['PYTEST_XDIST_WORKER']
                with psycopg.connect(os.environ['SMI_TEST_DATABASE_URL']) as observer:
                    own = observer.execute(f"SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND objid=%s AND {OWN}", (KEY,)).fetchone()[0]
                    other = observer.execute("SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND objid=%s "
                                             "AND database = (SELECT oid FROM pg_database WHERE datname = %s)", (KEY, database)).fetchone()[0]
                assert (own, other) == (0, 1)
            finally:
                (SYNC / 'observed').write_text('done')
        '''})
    sync = tmp_path / 'sync'
    sync.mkdir()
    result = run_child(root, ['-m', 'pytest', '-p', 'xdist', '-p', 'worker_databases', '-q', '-n', '2'],
                       child_environment(H5_SYNC=str(sync)))
    assert result.returncode == 0 and summary(result)['passed'] == 2, result.stdout[-3000:]


# --- AC3: count-based timing tests ----------------------------------------------------------------------

def test_r35_the_converted_counts_are_deterministic(tmp_path):
    """A count does not depend on load: the same input gives the same count every time."""
    import test_h3_docs_freshness as freshness
    import h3_registry_scan as scan

    def visits(depth):
        tree = freshness.Tree(tmp_path / f'chain{depth}-{len(list(tmp_path.iterdir()))}', {'src/pkg/chain.py': freshness.c5_chain(depth)})
        corpus = freshness.F.Corpus(tree.path, freshness.F.read_listing(tree.path))
        assert corpus.classes  # Parse before counting, as the converted test does.
        seen, base_infos = [], corpus._base_infos
        corpus._base_infos = lambda info: seen.append(info) or base_infos(info)
        corpus.class_has_members(f'C{depth - 1}', ['present']), corpus.keyword_failures(f'D{depth - 1}', 'accepted=1')
        return len(seen)

    import urllib.parse
    spy = 'data:text/javascript,' + urllib.parse.quote(
        'import {isMainThread} from "node:worker_threads"; if (!isMainThread) { const pop = Array.prototype.pop; let n = 0;'
        ' Array.prototype.pop = function () { n += 1; return pop.call(this); };'
        ' process.on("exit", () => process.stderr.write(`steps ${n}\\n`)); }')

    def steps(depth):
        source = 'const v = ' + '`a${' * depth + "'`'" + '}`' * depth + "; const w = 'x';"
        request = json.dumps({'files': [{'name': '<source>', 'source': source}]})
        result = subprocess.run([shutil.which('node'), '--import', spy, str(scan.JS_SCRIPT), str(scan.JS_TOOLS)],
                                input=request, capture_output=True, text=True, encoding='utf-8', check=True)
        reply = json.loads(result.stdout)  # R1-C3: the reader must actually read the source.
        assert 'error' not in reply and [(l, v) for _, l, v in reply['files'][0]['strings']] == [(1, '`'), (1, 'x')], reply
        return int(result.stderr.split()[-1])

    assert [visits(50) for _ in range(3)] == [100] * 3  # Two walks of 50 classes each.
    counts = [steps(40) for _ in range(3)]
    base = steps(0)
    assert len(set(counts)) == 1 and steps(20) - base > 0 and counts[0] - base == 2 * (steps(20) - base)


# --- decision (e): no database churn while other workers run ---------------------------------------------

DATABASE_CHILD_TESTS = (
    'test_r2_a_failure_and_a_collection_error_leave_every_other_item_run',
    'test_r43_a_teardown_error_keeps_passed_and_errors_as_pytest_reports_them',
    'test_r16_support_helpers_are_imported_not_collected_under_xdist',
    'test_r30_explicit_plugins_load_when_plugin_autoload_is_disabled',
    'test_r32_xdist_and_coverage_output_stays_inside_the_python_frame',
    'test_r25_with_xdist_the_worker_uses_its_own_database', 'test_r7_workers_without_a_test_create_no_database',
    'test_r15_a_database_left_by_an_interrupted_run_is_recreated',
    'test_r44_a_lock_of_another_worker_is_absent_from_a_filtered_observation',
    'test_ac2_worker_databases_are_dropped_once_by_the_controller_after_all_workers',
    'test_r1_the_stage_runs_one_xdist_group_on_one_worker',
    'test_ac1_the_isolation_modules_run_on_one_worker')


def test_the_database_creating_child_tests_share_one_xdist_group():
    module = sys.modules[__name__]
    for name in DATABASE_CHILD_TESTS:
        marks = [mark for mark in getattr(module, name).pytestmark if mark.name == 'xdist_group']
        assert [mark.args for mark in marks] == [('h5_child_databases',)], name


@CHILD_DATABASES
def test_r1_the_stage_runs_one_xdist_group_on_one_worker(tmp_path):
    root = project(tmp_path, {'test_group.py': """\
        import os
        import pytest

        @pytest.mark.xdist_group('one')
        @pytest.mark.parametrize('number', range(4))
        def test_member(number):
            with open(os.environ['H5_REPORT'], 'a') as report:
                report.write(os.environ['PYTEST_XDIST_WORKER'] + '\\n')
        """})
    report = tmp_path / 'workers.txt'
    result = run_child(root, stage_flags(tmp_path / 'coverage.xml', '2'), child_environment(H5_REPORT=str(report)))
    workers = report.read_text().split()
    assert result.returncode == 0 and len(workers) == 4 and len(set(workers)) == 1, result.stdout[-2000:]


@CHILD_DATABASES
def test_ac2_worker_databases_are_dropped_once_by_the_controller_after_all_workers(tmp_path):
    """xdist ends an idle worker early; its database stays until the controller drops all of them at the end."""
    root = project(tmp_path, {'test_order.py': """\
        import os
        import time
        import psycopg

        def test_fast():
            pass

        def test_slow():
            own = os.environ['PYTEST_XDIST_WORKER']
            other = os.environ['H5_PREFIX'] + ('gw0' if own == 'gw1' else 'gw1')
            with psycopg.connect(os.environ['SMI_TEST_DATABASE_URL']) as connection:
                exists = lambda: connection.execute('SELECT count(*) FROM pg_database WHERE datname = %s',
                                                    (other,)).fetchone()[0] == 1
                deadline = time.monotonic() + 30
                while not exists():
                    assert time.monotonic() < deadline, 'the other worker never created its database'
                    time.sleep(0.1)
                # The other worker is now idle and shut down early; its database must stay until the run ends.
                until = time.monotonic() + 6
                while time.monotonic() < until:
                    assert exists(), f'{other} was dropped while this worker still runs'
                    time.sleep(0.2)
        """})
    prefix = f'{database_name(DSN)}_'
    drop_child_databases(database_name(DSN))
    result = run_child(root, ['-m', 'pytest', '-p', 'xdist', '-p', 'worker_databases', '-q', '-n', '2'],
                       child_environment(H5_PREFIX=prefix))
    assert result.returncode == 0 and summary(result)['passed'] == 2, result.stdout[-3000:]
    assert worker_databases_left(database_name(DSN)) == []  # The controller dropped both at the end.


# --- decision (l), (n1): isolation modules together; serial stage ---------------------------------------

def test_ac1_the_default_stage_is_serial_whatever_the_cpu_count(monkeypatch):
    """H5-N1: without --parallel the stage never passes -n."""
    commands = set()
    for cpus in (None, 1, 12, 64):
        monkeypatch.setattr(checks.os, 'cpu_count', lambda cpus=cpus: cpus)
        commands.add(tuple(checks.pytest_command(ROOT, Path('coverage.xml'))))
    assert len(commands) == 1 and '-n' not in next(iter(commands)) and '--dist' not in next(iter(commands))


@pytest.mark.parametrize(('cpus', 'workers'), [(None, 1), (1, 1), (4, 1), (7, 1), (8, 2), (12, 3), (16, 3), (64, 3)])
def test_ac1_the_parallel_worker_count_is_a_quarter_of_the_cpus_between_one_and_three(monkeypatch, cpus, workers):
    monkeypatch.setattr(checks.os, 'cpu_count', lambda: cpus)
    assert checks.worker_count() == workers
    command = checks.pytest_command(ROOT, Path('coverage.xml'), parallel=True)
    assert command[command.index('-n') + 1] == str(workers) and command[command.index('--dist') + 1] == 'loadgroup'


@CHILD_DATABASES
def test_ac1_the_isolation_modules_run_on_one_worker(tmp_path):
    """The plugin puts the two foreign-waiter isolation modules into one xdist group without editing them."""
    body = """\
        import os
        import pytest

        @pytest.mark.parametrize('number', range(3))
        def test_member(number):
            with open(os.environ['H5_REPORT'], 'a') as report:
                report.write(os.environ['PYTEST_XDIST_WORKER'] + '\\n')
        """
    root = project(tmp_path, {'test_lock_coordination_isolation.py': body, 'test_operational_reviews_isolation.py': body,
                              'test_other.py': 'def test_other():\n    pass\n'})
    report = tmp_path / 'workers.txt'
    result = run_child(root, stage_flags(tmp_path / 'coverage.xml', '3'), child_environment(H5_REPORT=str(report)))
    workers = report.read_text().split()
    assert result.returncode == 0 and len(workers) == 6 and len(set(workers)) == 1, result.stdout[-2000:]


def test_r41_the_template_count_fails_on_a_reader_error_reply(monkeypatch, tmp_path):
    """R1-C3: a reader that reads nothing (an error reply) must fail the converted template-depth test."""
    import test_h3_registries as registries
    monkeypatch.setattr(registries.scan, 'JS_TOOLS', tmp_path)  # No locked Acorn there: the reader replies an error.
    with pytest.raises((AssertionError, registries.scan.JavaScriptReadError)):
        registries.test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded()
