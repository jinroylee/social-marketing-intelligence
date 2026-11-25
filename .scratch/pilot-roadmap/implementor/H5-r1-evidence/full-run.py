"""One full managed parallel run: the python stage of tools/check.py, then its coverage stage, each timed.

A hard wall-clock limit covers both. pytest runs in its own process group; at the deadline that group gets
SIGTERM and, 15 s later, SIGKILL, and this script exits 124. This script itself always exits, so the
managed wrapper ends its run and its helper normally.
"""
import os, signal, subprocess, sys, tempfile, time
from pathlib import Path
root = Path.cwd(); sys.path.insert(0, str(root))
import tools.check as c
base, limit = sys.argv[1], float(sys.argv[2])
trace = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None  # optional per-test trace directory
deadline = time.monotonic() + limit
with tempfile.TemporaryDirectory(prefix='smi-h5-full-') as name:
    run = Path(name); xml = run / 'coverage.xml'
    env = {**os.environ, 'COVERAGE_FILE': str(run / '.coverage'), 'SMI_CHECK_BASE': base}
    python = c.pytest_command(root, xml)
    if trace is not None:
        trace.mkdir(parents=True, exist_ok=True)
        python += ['-p', 'h5_trace_plugin']
        env.update(H5_TRACE_DIRECTORY=str(trace), PYTHONPATH=os.pathsep.join(
            [str(Path(__file__).resolve().parent / 'instrumented'), str(root / 'tests')]))
    for stage, command in (('python', python), ('coverage', c.coverage_command(xml, base))):
        print(f'== {stage}: {" ".join(command[:3])} ... ({len(command)} arguments)', flush=True)
        started = time.monotonic()
        process = subprocess.Popen(command, cwd=root, env=env, start_new_session=True)
        try:
            code = process.wait(timeout=max(1.0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            print(f'== {stage} exceeded the wall-clock limit of {limit:.0f} s; stopping its process group', flush=True)
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            sys.exit(124)
        print(f'== {stage} exit={code} seconds={time.monotonic() - started:.1f}', flush=True)
        if code:
            sys.exit(code)
