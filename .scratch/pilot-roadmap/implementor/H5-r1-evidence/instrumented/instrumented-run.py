"""One instrumented full parallel run: the python stage command of tools/check.py plus a test trace and samplers.

Hard wall-clock limit over pytest's own process group (SIGTERM, then SIGKILL after 15 s, exit 124). One sampler
connection reads pg_stat_activity every 0.25 s; host TCP states on port 6543 are read every 0.5 s.
"""
import json, os, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
import psycopg
root = Path.cwd(); sys.path.insert(0, str(root))
import tools.check as c
limit, out = float(sys.argv[1]), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
dsn = os.environ['SMI_TEST_DATABASE_URL']
stop = threading.Event(); samples = []
def sample_db():
    with psycopg.connect(dsn, autocommit=True) as connection:
        while not stop.is_set():
            total, = connection.execute('SELECT count(*) FROM pg_stat_activity').fetchone()
            samples.append({'t': time.time(), 'kind': 'db', 'sessions': total})
            time.sleep(0.25)
def sample_tcp():
    while not stop.is_set():
        lines = subprocess.run(['netstat', '-an', '-p', 'tcp'], capture_output=True, text=True).stdout.splitlines()
        states = {}
        for line in lines:
            parts = line.split()
            if len(parts) >= 6 and (parts[3].endswith('.6543') or parts[4].endswith('.6543')):
                states[parts[-1]] = states.get(parts[-1], 0) + 1
        samples.append({'t': time.time(), 'kind': 'tcp', 'states': states})
        time.sleep(0.5)
threads = [threading.Thread(target=sample_db, daemon=True), threading.Thread(target=sample_tcp, daemon=True)]
[t.start() for t in threads]
with tempfile.TemporaryDirectory(prefix='smi-h5-trace-') as name:
    xml = Path(name) / 'coverage.xml'
    command = [*c.pytest_command(root, xml), '-p', 'h5_trace_plugin']
    env = {**os.environ, 'COVERAGE_FILE': str(Path(name) / '.coverage'), 'H5_TRACE_DIRECTORY': str(out),
           'PYTHONPATH': os.pathsep.join([str(Path(__file__).resolve().parent), str(root / 'tests')])}
    started = time.time()
    process = subprocess.Popen(command, cwd=root, env=env, start_new_session=True,
                               stdout=open(out / 'pytest.log', 'w'), stderr=subprocess.STDOUT)
    code = None
    try:
        code = process.wait(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL); process.wait()
        code = 124
    ended = time.time()
stop.set(); [t.join(timeout=5) for t in threads]
json.dump({'started': started, 'ended': ended, 'exit': code, 'samples': samples}, open(out / 'samples.json', 'w'))
print(f'== instrumented python stage exit={code} seconds={ended - started:.1f}', flush=True)
print(open(out / 'pytest.log').read().strip().splitlines()[-1], flush=True)
sys.exit(code)
