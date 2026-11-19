"""Support for the A4/A5 isolation tests: foreign-database advisory waiters (not a test module)."""

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import ExitStack, contextmanager
import threading
import time

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from conftest import DSN

# The server's maintenance database. Every role's suite runs the isolation tests, so several
# runs can use it at the same time: each run's lock must be its own (see foreign_waiters).
FOREIGN_DATABASE = 'postgres'
ENTER_SECONDS = 10
RELEASE_SECONDS = 10
STOP_SECONDS = 5
STEP_SECONDS = 10

LOCK = 'SELECT pg_advisory_lock(%s, %s)'
UNLOCK = 'SELECT pg_advisory_unlock(%s, %s)'


@contextmanager
def foreign_waiters(key, waiters):
    """Hold advisory ``key`` in a different database of the same server, with ``waiters`` sessions queued.

    The lock is the two-int advisory key ``(holder backend pid, key)``. pg_locks shows it with
    ``objid = key``, so a probe that matches the key in any database still sees the foreign
    waiters, and they count as ungranted advisory locks in an any-database count. The holder's
    pid is unique among live sessions of the server, so concurrent runs (other role suites)
    never hold or wait on the same lock.

    Every wait is bounded: connect (``connect_timeout``), the holder's acquire (``lock_timeout``),
    queueing (``ENTER_SECONDS``) and release (``RELEASE_SECONDS``). A missed deadline fails with
    an AssertionError; waiter backends that are still waiting are then cancelled, and terminated
    if a cancel does not end them within ``STOP_SECONDS``. The thread pool is never joined
    without a limit.
    """
    with psycopg.connect(DSN, connect_timeout=ENTER_SECONDS) as probe:
        assert probe.execute('SELECT current_database()').fetchone()[0] != FOREIGN_DATABASE
    foreign = make_conninfo(**{**conninfo_to_dict(DSN), 'dbname': FOREIGN_DATABASE,
                               'connect_timeout': str(ENTER_SECONDS)})
    pool = ThreadPoolExecutor(max_workers=waiters, thread_name_prefix='foreign-waiter')
    pending = {}
    with ExitStack() as sessions:
        holder = sessions.enter_context(psycopg.connect(foreign, autocommit=True))
        holder.execute(f"SET lock_timeout = '{ENTER_SECONDS}s'")
        lock = (holder.info.backend_pid, key)
        queued = [sessions.enter_context(psycopg.connect(foreign, autocommit=True)) for _ in range(waiters)]
        # Read pids now: a session's connection belongs to its worker thread once submitted.
        queued = [(session, session.info.backend_pid) for session in queued]
        holder.execute(LOCK, lock)
        try:
            pending = {pool.submit(session.execute, LOCK, lock): (session, pid) for session, pid in queued}
            deadline = time.monotonic() + ENTER_SECONDS
            while holder.execute(
                    "SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND classid=%s::oid AND objid=%s"
                    " AND objsubid=2 AND NOT granted"
                    " AND database=(SELECT oid FROM pg_database WHERE datname=current_database())",
                    lock).fetchone()[0] < waiters:
                assert time.monotonic() < deadline, f'foreign sessions did not start waiting within {ENTER_SECONDS}s'
                time.sleep(0.01)
            yield
        finally:
            try:
                holder.execute(UNLOCK, lock)
                _release(pending, lock)
            finally:
                _stop(foreign, pending, pool)


def _release(pending, lock):
    """Let each queued session take the lock in turn and release it, within ``RELEASE_SECONDS``."""
    remaining, deadline = dict(pending), time.monotonic() + RELEASE_SECONDS
    while remaining:
        done, _ = wait(remaining, timeout=max(0.0, deadline - time.monotonic()), return_when=FIRST_COMPLETED)
        assert done, f'{len(remaining)} foreign waiter(s) did not take the lock within {RELEASE_SECONDS}s of its release'
        for future in done:
            session, _ = remaining.pop(future)
            future.result()
            session.execute(UNLOCK, lock)


def _stop(foreign, pending, pool):
    """End waiter statements that are still running (cancel, then terminate), each step bounded."""
    for signal in ('pg_cancel_backend', 'pg_terminate_backend'):
        running = [future for future in pending if not future.done()]
        if not running:
            break
        with psycopg.connect(foreign, autocommit=True) as control:
            control.execute(f'SELECT {signal}(pid) FROM unnest(%s::int[]) AS pid',
                            ([pending[future][1] for future in running],))
        wait(running, timeout=STOP_SECONDS)
    pool.shutdown(wait=False, cancel_futures=True)
    stuck = sum(not future.done() for future in pending)
    assert not stuck, f'{stuck} foreign waiter statement(s) still running after cancel and terminate'


def overlap_two_runs(monkeypatch, helper):
    """Run two instances of ``helper()`` the way two concurrent role suites do, with bounded waits.

    Run A enters and holds; run B enters while A is still inside; A exits while B is inside;
    then B exits. Every step has a ``STEP_SECONDS`` deadline. If a step misses it, every
    session the two runs opened is terminated so their threads end, and the test fails with
    the step that missed its deadline. Each run's own exception is re-raised.
    """
    connect, pids, guard = psycopg.connect, [], threading.Lock()

    def recording(*args, **kwargs):
        session = connect(*args, **kwargs)
        with guard:
            pids.append(session.info.backend_pid)
        return session
    monkeypatch.setattr(psycopg, 'connect', recording)

    runs = {name: {'entered': threading.Event(), 'leave': threading.Event()} for name in 'AB'}

    def run(state):
        with helper():
            state['entered'].set()
            if not state['leave'].wait(4 * STEP_SECONDS):
                raise AssertionError('overlap driver never released this run')

    # Futures carry each run's exception to the main thread; the pool is never joined without a limit.
    pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix='overlap')
    futures, missed = {}, None
    try:
        futures['A'] = pool.submit(run, runs['A'])
        if not runs['A']['entered'].wait(STEP_SECONDS):
            missed = 'run A did not enter'
        else:
            futures['B'] = pool.submit(run, runs['B'])
            if not runs['B']['entered'].wait(STEP_SECONDS):
                missed = 'run B did not enter while run A held its foreign lock'
            runs['A']['leave'].set()
            if wait([futures['A']], timeout=STEP_SECONDS).not_done and missed is None:
                missed = 'run A did not exit while run B held its foreign lock'
            runs['B']['leave'].set()
            if wait([futures['B']], timeout=STEP_SECONDS).not_done and missed is None:
                missed = 'run B did not exit'
    finally:
        for state in runs.values():
            state['leave'].set()
        if any(not future.done() for future in futures.values()):
            with connect(DSN, autocommit=True) as killer:
                # Only sessions of this role: another role's backend is never signalled.
                killer.execute('SELECT pg_terminate_backend(pid) FROM pg_stat_activity'
                               ' WHERE pid = ANY(%s::int[]) AND usename = current_user', (pids,))
            wait(futures.values(), timeout=STEP_SECONDS)
        pool.shutdown(wait=False, cancel_futures=True)
    assert missed is None, f'{missed} within {STEP_SECONDS}s'
    assert all(future.done() for future in futures.values()), 'overlapping runs still running after termination'
    for future in futures.values():
        future.result()
