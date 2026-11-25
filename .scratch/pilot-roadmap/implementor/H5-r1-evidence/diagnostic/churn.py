import os, threading, time, psycopg, collections
dsn = os.environ['SMI_TEST_DATABASE_URL']
for workers in (6, 12, 24):
    errors = collections.Counter(); ok = [0]; lock = threading.Lock()
    def work():
        for _ in range(150):
            try:
                with psycopg.connect(dsn, connect_timeout=10) as c:
                    c.execute('select 1')
                with lock: ok[0] += 1
            except psycopg.Error as e:
                with lock: errors[str(e).split(':')[-1].strip()[:60]] += 1
    started = time.monotonic()
    threads = [threading.Thread(target=work) for _ in range(workers)]
    [t.start() for t in threads]; [t.join() for t in threads]
    print(f'workers={workers} ok={ok[0]} failed={sum(errors.values())} seconds={time.monotonic()-started:.1f} {dict(errors)}')
with psycopg.connect(dsn) as c:
    print('max_connections', c.execute('show max_connections').fetchone()[0])
