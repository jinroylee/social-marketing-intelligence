"""Changed-line coverage of H5 with the stage's own commands on the focused test files.

Runs ``tools/check.py``'s python stage command (serial, ``--cov``) restricted to the focused files, with
``COVERAGE_FILE`` in a temporary directory, then its coverage stage command against the ticket base. A hard
wall-clock limit covers pytest's own process group (SIGTERM, then SIGKILL after 15 s; exit 124).
"""
import os, signal, subprocess, sys, tempfile, time
from pathlib import Path
root = Path.cwd(); sys.path.insert(0, str(root))
import tools.check as c
base, limit, files = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
deadline = time.monotonic() + limit
with tempfile.TemporaryDirectory(prefix='smi-h5-cover-') as name:
    run = Path(name); xml = run / 'coverage.xml'
    env = {**os.environ, 'COVERAGE_FILE': str(run / '.coverage'), 'SMI_CHECK_BASE': base}
    for stage, command in (('python', [*c.pytest_command(root, xml), *files]), ('coverage', c.coverage_command(xml, base))):
        print(f'== {stage}', flush=True)
        process = subprocess.Popen(command, cwd=root, env=env, start_new_session=True)
        try:
            code = process.wait(timeout=max(1.0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL); process.wait()
            sys.exit(124)
        print(f'== {stage} exit={code}', flush=True)
        if stage == 'python' and code:
            print('== python stage failed; coverage still measured for the record', flush=True)
    sys.exit(code)
