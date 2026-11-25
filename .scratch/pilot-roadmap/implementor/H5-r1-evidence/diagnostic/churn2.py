import os, sys, time, threading, collections, multiprocessing as mp
import psycopg
def proc(dsn, seconds, q):
    errors = collections.Counter(); ok = [0]; lock = threading.Lock(); end = time.monotonic() + seconds
    held = [psycopg.connect(dsn) for _ in range(3)]  # long-lived sessions, like fixtures and pools
    def work():
        while time.monotonic() < end:
            try:
                with psycopg.connect(dsn, connect_timeout=10) as c:
                    c.execute('select pg_sleep(0.01)')
                with lock: ok[0] += 1
            except psycopg.Error as e:
                with lock: errors[str(e).strip().splitlines()[0][-60:]] += 1
    ts = [threading.Thread(target=work) for _ in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    [c.close() for c in held]
    q.put((ok[0], dict(errors)))
if __name__ == '__main__':
    dsn = os.environ['SMI_TEST_DATABASE_URL']; q = mp.Queue()
    for procs in (12, 24):
        ps = [mp.Process(target=proc, args=(dsn, 30, q)) for _ in range(procs)]
        [p.start() for p in ps]; results = [q.get() for _ in ps]; [p.join() for p in ps]
        total = collections.Counter()
        for _, e in results: total.update(e)
        print(f'processes={procs} ok={sum(r[0] for r in results)} failed={sum(total.values())} {dict(total)}', flush=True)
