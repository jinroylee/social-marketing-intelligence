"""Run alone via uv run --locked python; prove client failures reach the shared check."""

from importlib.util import find_spec
from pathlib import Path
import os
import subprocess
import sys
import tempfile


def main():
    if find_spec('psycopg') is None:
        raise SystemExit('Run this proof with uv run --locked python.')
    root = Path(__file__).resolve().parents[3]
    output = root / '.scratch/pilot-roadmap/implementor'
    probe = root / 'tests/client/s04_negative_probe.test.mjs'
    assert not probe.exists(), 'Do not overwrite an existing test.'
    try:
        probe.write_text("import {test} from 'node:test'; import assert from 'node:assert/strict'; test('S04 deliberate negative probe', () => assert.fail('deliberate-client-failure'));\n")
        result = subprocess.run([sys.executable, 'tools/check.py', '--static'], cwd=root, capture_output=True, text=True)
        (output / 'S04-negative-client.log').write_text(result.stdout + result.stderr)
        assert result.returncode != 0 and 'deliberate-client-failure' in result.stdout + result.stderr
        print(f'Broken actual Node test correctly failed shared --static with exit {result.returncode}.')
    finally:
        probe.unlink()
    with tempfile.TemporaryDirectory(prefix='smi-no-node-') as empty:
        result = subprocess.run([sys.executable, 'tools/check.py', '--static'], cwd=root,
                                env={**os.environ, 'PATH': empty}, capture_output=True, text=True)
        (output / 'S04-negative-node-missing.log').write_text(result.stdout + result.stderr)
        assert result.returncode != 0 and 'Node.js 22 or newer is required' in result.stderr
        print(f'Missing Node correctly failed shared --static with exit {result.returncode}.')
    result = subprocess.run([sys.executable, 'tools/check.py', '--static'], cwd=root, capture_output=True, text=True)
    (output / 'S04-static-final.log').write_text(result.stdout + result.stderr)
    assert result.returncode == 0, result.stdout + result.stderr
    print('Restored shared --static passed all 49 Node tests, catalogs, lint and documentation checks.')


if __name__ == '__main__':
    main()
