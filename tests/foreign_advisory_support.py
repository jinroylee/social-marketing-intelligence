"""Support for the A4/A5 isolation tests: foreign-database advisory waiters (not a test module)."""

import threading

import psycopg

from conftest import DSN

STEP_SECONDS = 10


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

    runs = {name: {'entered': threading.Event(), 'leave': threading.Event(), 'error': None} for name in 'AB'}

    def run(state):
        try:
            with helper():
                state['entered'].set()
                if not state['leave'].wait(4 * STEP_SECONDS):
                    raise AssertionError('overlap driver never released this run')
        except BaseException as error:  # noqa: BLE001 - reported from the main thread below
            state['error'] = error

    threads = {name: threading.Thread(target=run, args=(state,), daemon=True, name=f'overlap-{name}')
               for name, state in runs.items()}
    missed = None
    try:
        threads['A'].start()
        if not runs['A']['entered'].wait(STEP_SECONDS):
            missed = 'run A did not enter'
        else:
            threads['B'].start()
            if not runs['B']['entered'].wait(STEP_SECONDS):
                missed = 'run B did not enter while run A held its foreign lock'
            runs['A']['leave'].set()
            threads['A'].join(STEP_SECONDS)
            if missed is None and threads['A'].is_alive():
                missed = 'run A did not exit while run B held its foreign lock'
            runs['B']['leave'].set()
            threads['B'].join(STEP_SECONDS)
            if missed is None and threads['B'].is_alive():
                missed = 'run B did not exit'
    finally:
        for state in runs.values():
            state['leave'].set()
        if any(thread.is_alive() for thread in threads.values()):
            with connect(DSN, autocommit=True) as killer:
                # Only sessions of this role: another role's backend is never signalled.
                killer.execute('SELECT pg_terminate_backend(pid) FROM pg_stat_activity'
                               ' WHERE pid = ANY(%s::int[]) AND usename = current_user', (pids,))
            for thread in threads.values():
                thread.join(STEP_SECONDS)
    assert missed is None, f'{missed} within {STEP_SECONDS}s'
    assert not any(thread.is_alive() for thread in threads.values()), 'overlapping runs still running after termination'
    for state in runs.values():
        if state['error'] is not None:
            raise state['error']
