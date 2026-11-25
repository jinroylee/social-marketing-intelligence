"""Run integrity, static checks and every collectable test with framed outcomes."""

from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import psycopg

if __package__ in {None, ''}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.check_test_integrity import Parser
from tools.h1.events import Runner
from tools.h1.guard import inspect

# Changed-line coverage threshold of the coverage stage, in percent.
COVERAGE_FAIL_UNDER = 90
# Directories whose Python files are changed files for the types stage.
CHANGED_ROOTS = ('src/', 'tools/')

# Each static tool runs as a module of the project interpreter and prints its locked version first.
_TYPES = '''import importlib.metadata as m, pathlib, re, subprocess, sys
from tools.check import changed_python_files
try:
    files = changed_python_files(pathlib.Path.cwd(), sys.argv[1])
except (OSError, subprocess.CalledProcessError):
    print('Changed Python files are unavailable from Git.', file=sys.stderr)
    sys.exit(2)
print(f"mypy {m.version('mypy')}: {len(files)} changed Python files", flush=True)
if files:
    from mypy import api
    out, err, code = api.run(files)
    sys.stdout.write(out)
    sys.stderr.write(err)
    # mypy only warns about configuration errors (an unknown key, an invalid value); the stage fails on any of
    # them, while mypy's own nonzero code still wins.
    sys.exit(code or (2 if re.search(r'^[^\\n]+: \\[mypy\\]: ', err, re.MULTILINE) else 0))
'''
_IMPORTS = '''import importlib.metadata as m, sys
print(f"import-linter {m.version('import-linter')}", flush=True)
from importlinter.cli import lint_imports_command
lint_imports_command(['--no-cache'], prog_name='lint-imports')
'''
_COVERAGE = '''import importlib.metadata as m, runpy, sys
print(f"diff-cover {m.version('diff-cover')}", flush=True)
sys.argv = ['diff-cover', *sys.argv[1:]]
runpy.run_module('diff_cover.diff_cover_tool', run_name='__main__', alter_sys=True)
'''


def database_ready() -> bool:
    """Check the test database once without revealing connection details."""
    dsn = os.environ.get('SMI_TEST_DATABASE_URL', 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi')
    try:
        with psycopg.connect(dsn, connect_timeout=3) as connection:
            connection.execute('SELECT 1')
    except (psycopg.Error, ValueError):
        print("Test PostgreSQL is unavailable. Start it with 'docker compose up -d --wait postgres' "
              'or configure SMI_TEST_DATABASE_URL.', file=sys.stderr)
        return False
    return True


def changed_python_files(root: Path, base: str) -> list[str]:
    """Return the changed Python files under ``src/`` and ``tools/``, sorted.

    A file is changed when it was added, modified or renamed (its new path) between ``base`` and the
    working tree, compared directly without a merge base, or when it is untracked and not ignored.
    Deleted paths are left out. Raises ``subprocess.CalledProcessError`` or ``OSError`` when Git fails.
    """
    git = shutil.which('git')
    if git is None:
        raise OSError('git is not on PATH')

    def names(*args: str) -> list[str]:
        output = subprocess.run([git, '-C', str(root), *args], capture_output=True, check=True).stdout
        return [os.fsdecode(name) for name in output.split(b'\0') if name]

    paths = names('diff', '--name-only', '-z', '--no-ext-diff', '--diff-filter=d', base, '--')
    paths += names('ls-files', '-z', '--others', '--exclude-standard', '--', *CHANGED_ROOTS)
    return sorted({path for path in paths
                   if path.endswith('.py') and path.startswith(CHANGED_ROOTS) and (root / path).is_file()})


def types_command(base: str) -> list[str]:
    """Return the types stage command: mypy on the files that ``changed_python_files`` gives, or 0 files.

    The child runs in the repository root, computes the changed files itself and exits 2 when Git fails.
    """
    return [sys.executable, '-c', _TYPES, base]


def imports_command() -> list[str]:
    """Return the imports stage command: import-linter with the tracked contracts and no cache."""
    return [sys.executable, '-c', _IMPORTS]


def worker_count() -> int:
    """Return the worker count of a ``--parallel`` run: a quarter of the CPU count, at least 1 and at most 3."""
    return min(3, max(1, (os.cpu_count() or 1) // 4))


def pytest_command(root: Path, coverage_xml: Path, *, parallel: bool = False) -> list[str]:
    """Return the python stage command; every collected test runs and coverage is measured.

    The stage is serial by default (decision H5-N1): through Docker Desktop's port forwarding, the suite's connection
    churn in parallel runs makes the host-to-container forwarder drop new connections. ``parallel`` (the
    ``--parallel`` option) adds ``-n <worker_count()> --dist loadgroup``; it needs a test PostgreSQL that runs
    natively. The worker database plugin is loaded explicitly when the checked tree has ``tests/worker_databases.py``.
    """
    plugins = ['-p', 'xdist', '-p', 'pytest_cov']
    if (root / 'tests/worker_databases.py').is_file():
        plugins += ['-p', 'worker_databases']
    workers = ['-n', str(worker_count()), '--dist', 'loadgroup'] if parallel else []
    return [sys.executable, '-m', 'pytest', *plugins, *workers, '-q', '--tb=short', '--maxfail=0',
            '--continue-on-collection-errors', '--cov', f'--cov-report=xml:{coverage_xml}']


def coverage_command(coverage_xml: Path, base: str) -> list[str]:
    """Return the coverage stage command: diff-cover of the changed lines against ``base``, directly."""
    return [sys.executable, '-c', _COVERAGE, str(coverage_xml), f'--compare-branch={base}',
            '--diff-range-notation=..', '--include-untracked', '--total-percent-float',
            f'--fail-under={COVERAGE_FAIL_UNDER}']


def main(argv=None) -> int:
    """Run the shared stages; only the recorder requests a separate framing file."""
    parser = Parser(description=__doc__, allow_abbrev=False)
    # --static has no python stage, so --parallel cannot apply: the pair is refused as invalid input (H5-R1-C7).
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--static', action='store_true')
    modes.add_argument('--parallel', action='store_true')
    parser.add_argument('--base')
    parser.add_argument('--events-file', type=Path)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    try:
        runner = Runner(args.events_file)
    except OSError:
        print('Check event output is unavailable.', file=sys.stderr)
        return 2
    runner.event(kind='start', stage='guard')
    result = inspect(root, args.base)
    runner.write(f'comparison base={result.base or "unresolved"} head={result.head}\n'.encode())
    for violation in result.violations:
        runner.write((violation.render() + '\n').encode())
    runner.event(kind='end', stage='guard', exit_code=result.exit_code)
    if result.exit_code:
        return runner.finish(result.exit_code)
    # Descendant repository-check invocations keep the same chosen baseline.
    os.environ['SMI_CHECK_BASE'] = result.base
    with tempfile.TemporaryDirectory(prefix='smi-check-') as name:
        temporary = Path(name)
        with _environment(MYPY_CACHE_DIR=str(temporary / 'mypy'), COVERAGE_FILE=str(temporary / '.coverage')):
            return runner.finish(_stages(runner, root, result.base, temporary, args.static, args.parallel))


@contextlib.contextmanager
def _environment(**values: str):
    """Set ``values`` in ``os.environ`` for the stage children and restore the previous values afterwards."""
    previous = {key: os.environ.get(key) for key in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _stages(runner: Runner, root: Path, base: str, temporary: Path, static: bool, parallel: bool = False) -> int:
    """Run every stage after the guard in order; tool caches and coverage files stay in ``temporary``."""
    code = runner.run('lint', [sys.executable, '-m', 'ruff', 'check', 'src', 'tests', 'tools'], cwd=root)
    if code:
        return code
    for stage, command in (
        ('types', types_command(base)),
        ('imports', imports_command()),
        ('docs', [sys.executable, str(root / 'tools/check_docs.py')]),
    ):
        code = runner.run(stage, command, cwd=root)
        if code:
            return code
    node = shutil.which('node')
    try:
        if node is None:
            raise ValueError
        version = subprocess.run([node, '--version'], capture_output=True, check=True)
        if int(version.stdout.strip().removeprefix(b'v').split(b'.')[0]) < 22:
            raise ValueError
    except (OSError, ValueError, subprocess.CalledProcessError):
        runner.write(b'Node.js 22 or newer is required. Install Node and rerun the shared check.\n', stderr=True)
        return 1
    tests = sorted(str(path) for path in (root / 'tests/client').glob('*.test.mjs'))
    if not tests:
        runner.write(b'Client module tests are missing.\n', stderr=True)
        return 1
    for stage, command in (
        ('client_catalog', [node, str(root / 'tools/check_client.mjs')]),
        ('node', [node, '--test', *tests]),
    ):
        code = runner.run(stage, command, cwd=root)
        if code:
            return code
    if static:
        return 0
    runner.event(kind='start', stage='database')
    captured = io.StringIO()
    with contextlib.redirect_stderr(captured):
        ready = database_ready()
    runner.write(captured.getvalue().encode(), stderr=True)
    runner.event(kind='end', stage='database', exit_code=0 if ready else 1)
    if not ready:
        return 1
    coverage_xml = temporary / 'coverage.xml'
    code = runner.run('python', pytest_command(root, coverage_xml, parallel=parallel), cwd=root)
    if code:
        return code
    return runner.run('coverage', coverage_command(coverage_xml, base), cwd=root)


if __name__ == '__main__':
    raise SystemExit(main())
