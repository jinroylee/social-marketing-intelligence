"""Reproduce S04 shared-check failure gates without changing the product tree."""

from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent


def main():
    paths = subprocess.check_output(
        ['git', 'ls-files', '-z', '--', '.', ':!.scratch'], cwd=ROOT
    ).decode().split('\0')
    with tempfile.TemporaryDirectory(prefix='smi-s04-validator-') as directory:
        copied = Path(directory)
        for name in filter(None, paths):
            relative = Path(name)
            if any(part == '.env' or part.startswith('.env.') for part in relative.parts):
                continue
            source, target = ROOT / relative, copied / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_symlink():
                target.symlink_to(source.readlink())
            else:
                shutil.copy2(source, target)

        # check_docs only needs existence of this linked historical artifact.
        # Never read/copy .scratch source contents into the verification copy.
        receipt = copied / '.scratch/brightdata-source-readiness/api-retry-2026-10-12T092701Z.json'
        receipt.parent.mkdir(parents=True, exist_ok=True)
        receipt.touch()

        def run(label, expected, *, missing_node=False):
            environment = os.environ.copy()
            if missing_node:
                environment['PATH'] = '/usr/bin:/bin'
            result = subprocess.run(
                [sys.executable, str(copied / 'tools/check.py'), '--static'],
                cwd=copied, env=environment, text=True, capture_output=True,
                timeout=120,
            )
            output = result.stdout + result.stderr
            (EVIDENCE / f'S04-validation-{label}.log').write_text(output)
            assert result.returncode == expected, (label, result.returncode)
            if missing_node:
                assert 'Node.js 22 or newer is required' in output
            elif label == 'missing-ko':
                assert 'Client catalog/reference check failed' in output
            elif label == 'broken-client':
                assert 'validator intentional failure' in output
            print(f'{label}: exit {result.returncode} (expected {expected})', flush=True)

        run('baseline', 0)
        client_test = copied / 'tests/client/api.test.mjs'
        original_test = client_test.read_text()
        client_test.write_text(original_test + "\ntest('validator intentional failure', () => assert.fail('validator intentional failure'));\n")
        run('broken-client', 1)
        client_test.write_text(original_test)
        run('restored-client', 0)
        run('missing-node', 1, missing_node=True)

        catalog = copied / 'src/smi_review/static/client/catalogs.mjs'
        original_catalog = catalog.read_text()
        english, korean = original_catalog.split('  ko: Object.freeze({', 1)
        korean = '\n'.join(line for line in korean.split('\n') if "'nav.proposals':" not in line)
        assert korean != original_catalog.split('  ko: Object.freeze({', 1)[1]
        catalog.write_text(english + '  ko: Object.freeze({' + korean)
        run('missing-ko', 1)
        catalog.write_text(original_catalog)
        run('restored-catalog', 0)
    assert subprocess.check_output(['git', 'diff', '--name-only'], cwd=ROOT) == b''
    assert subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT) == b''
    print('Original tracked tree unchanged; isolated copy removed.', flush=True)


if __name__ == '__main__':
    main()
