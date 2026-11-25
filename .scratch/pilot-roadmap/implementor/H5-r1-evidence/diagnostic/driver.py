"""Diagnostic only: run one parallel subset with -n N while sampling docker stats and PostgreSQL sessions every second."""
import json, os, subprocess, sys, threading, time
import psycopg
from psycopg.conninfo import conninfo_to_dict
workers, out = sys.argv[1], sys.argv[2]
modules = sys.argv[3:]
dsn = os.environ['SMI_TEST_DATABASE_URL']; base = conninfo_to_dict(dsn)['dbname']
pattern = base.replace('_', r'\_') + r'\_gw%'
stop = threading.Event(); samples = []
def sample_db():
    with psycopg.connect(dsn, autocommit=True) as c:
        while not stop.is_set():
            row = c.execute("SELECT count(*), count(*) FILTER (WHERE datname LIKE %s), "
                            "(SELECT count(*) FROM pg_database WHERE datname LIKE %s), "
                            "(SELECT setting::int FROM pg_settings WHERE name='max_connections') FROM pg_stat_activity",
                            (pattern, pattern)).fetchone()
            per = dict(c.execute("SELECT datname, count(*) FROM pg_stat_activity WHERE datname LIKE %s GROUP BY 1", (pattern,)).fetchall())
            samples.append({'t': time.time(), 'kind': 'db', 'sessions': row[0], 'worker_sessions': row[1],
                            'worker_databases': row[2], 'max_connections': row[3],
                            'max_per_worker': max(per.values()) if per else 0})
            time.sleep(1)
def sample_docker():
    while not stop.is_set():
        r = subprocess.run(['docker', 'stats', '--no-stream', '--format', '{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}|{{.PIDs}}'],
                           capture_output=True, text=True)
        samples.append({'t': time.time(), 'kind': 'docker', 'rows': r.stdout.strip().splitlines()})
threads = [threading.Thread(target=sample_db, daemon=True), threading.Thread(target=sample_docker, daemon=True)]
[t.start() for t in threads]
events = f'{out}/events-n{workers}.jsonl'
env = {**os.environ, 'H5_DIAG_EVENTS': events, 'PYTHONPATH': os.pathsep.join([os.path.dirname(__file__), 'tests'])}
started = time.time()
r = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'xdist', '-p', 'worker_databases', '-p', 'h5_diag_plugin',
                    '-n', workers, '--tb=line', *modules], env=env, capture_output=True, text=True)
ended = time.time(); time.sleep(2); stop.set(); [t.join(timeout=5) for t in threads]
summary = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
json.dump({'workers': workers, 'started': started, 'ended': ended, 'exit': r.returncode, 'summary': summary, 'samples': samples},
          open(f'{out}/samples-n{workers}.json', 'w'))
db = [s for s in samples if s['kind'] == 'db']
resets = [json.loads(l) for l in open(events)] if os.path.exists(events) else []
print(f'n={workers} exit={r.returncode} seconds={ended-started:.0f} summary="{summary}"')
print(f'  peak sessions={max(s["sessions"] for s in db)} peak worker sessions={max(s["worker_sessions"] for s in db)} '
      f'peak per worker={max(s["max_per_worker"] for s in db)} worker databases max={max(s["worker_databases"] for s in db)} '
      f'max_connections={db[0]["max_connections"]}')
print(f'  resets={sum(1 for e in resets if e["reset"])} failed/error reports={sum(1 for e in resets if e["outcome"] != "passed")}')
