"""One full managed run: the python stage command of tools/check.py, then its coverage stage, each timed."""
import os, subprocess, sys, tempfile, time
from pathlib import Path
root = Path.cwd(); sys.path.insert(0, str(root))
import tools.check as c
base = sys.argv[1]
with tempfile.TemporaryDirectory(prefix='smi-h5-full-') as name:
    run = Path(name); xml = run / 'coverage.xml'
    env = {**os.environ, 'COVERAGE_FILE': str(run / '.coverage'), 'SMI_CHECK_BASE': base}
    for stage, command in (('python', c.pytest_command(root, xml)), ('coverage', c.coverage_command(xml, base))):
        print(f'== {stage}: {" ".join(command[:3])} ... ({len(command)} arguments)', flush=True)
        started = time.monotonic()
        code = subprocess.run(command, cwd=root, env=env).returncode
        print(f'== {stage} exit={code} seconds={time.monotonic() - started:.1f}', flush=True)
        if code:
            sys.exit(code)
