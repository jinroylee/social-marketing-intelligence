"""Run integrity, static checks and every collectable test with framed outcomes."""

from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys

import psycopg

if __package__ in {None, ''}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.check_test_integrity import Parser
from tools.h1.events import Runner
from tools.h1.guard import inspect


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


def main(argv=None) -> int:
    """Run the shared stages; only the recorder requests a separate framing file."""
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--static', action='store_true')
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
    for stage, command in (
        ('lint', [sys.executable, '-m', 'ruff', 'check', 'src', 'tests', 'tools']),
        ('docs', [sys.executable, str(root / 'tools/check_docs.py')]),
    ):
        code = runner.run(stage, command, cwd=root)
        if code:
            return runner.finish(code)
    node = shutil.which('node')
    try:
        version = subprocess.run([node, '--version'], capture_output=True, check=True) if node else None
        if version is None or int(version.stdout.strip().removeprefix(b'v').split(b'.')[0]) < 22:
            raise ValueError
    except (OSError, ValueError, subprocess.CalledProcessError):
        runner.write(b'Node.js 22 or newer is required. Install Node and rerun the shared check.\n', stderr=True)
        return runner.finish(1)
    tests = sorted(str(path) for path in (root / 'tests/client').glob('*.test.mjs'))
    if not tests:
        runner.write(b'Client module tests are missing.\n', stderr=True)
        return runner.finish(1)
    for stage, command in (
        ('client_catalog', [node, str(root / 'tools/check_client.mjs')]),
        ('node', [node, '--test', *tests]),
    ):
        code = runner.run(stage, command, cwd=root)
        if code:
            return runner.finish(code)
    if args.static:
        return runner.finish(0)
    runner.event(kind='start', stage='database')
    captured = io.StringIO()
    with contextlib.redirect_stderr(captured):
        ready = database_ready()
    runner.write(captured.getvalue().encode(), stderr=True)
    runner.event(kind='end', stage='database', exit_code=0 if ready else 1)
    if not ready:
        return runner.finish(1)
    return runner.finish(runner.run('python', [sys.executable, '-m', 'pytest', '-q', '--tb=short',
        '--maxfail=0', '--continue-on-collection-errors'], cwd=root))


if __name__ == '__main__':
    raise SystemExit(main())
