"""H2-A4: the review-commit pause test's verdict depends only on its own database's sessions."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import time

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo
import pytest

from conftest import DSN
from foreign_advisory_support import overlap_two_runs
# Aliased so pytest does not collect the original a second time in this module.
from test_operational_reviews import test_record_holds_full_input_policy_through_its_commit as held_through_commit

PAUSE_KEY = 937438
# The server's maintenance database: never used by any role's suite, so holding the key there
# cannot block another suite that observes its own database correctly.
FOREIGN_DATABASE = 'postgres'


@contextmanager
def foreign_waiter(key):
    """Keep a session of a different database on the same server waiting on the advisory key."""
    with psycopg.connect(DSN) as probe:
        assert probe.execute('SELECT current_database()').fetchone()[0] != FOREIGN_DATABASE
    foreign = make_conninfo(**{**conninfo_to_dict(DSN), 'dbname': FOREIGN_DATABASE})
    with psycopg.connect(foreign, autocommit=True) as holder, \
            psycopg.connect(foreign, autocommit=True) as waiter, ThreadPoolExecutor(max_workers=1) as pool:
        holder.execute('SELECT pg_advisory_lock(%s)', (key,))
        waiting = pool.submit(waiter.execute, 'SELECT pg_advisory_lock(%s)', (key,))
        try:
            deadline = time.monotonic() + 10
            while not holder.execute(
                    "SELECT EXISTS (SELECT FROM pg_locks WHERE locktype='advisory' AND objid=%s AND NOT granted"
                    " AND database=(SELECT oid FROM pg_database WHERE datname=current_database()))",
                    (key,)).fetchone()[0]:
                assert time.monotonic() < deadline, 'foreign session did not start waiting'
                time.sleep(0.01)
            yield
        finally:
            holder.execute('SELECT pg_advisory_unlock(%s)', (key,))
            waiting.result(timeout=10)
            waiter.execute('SELECT pg_advisory_unlock(%s)', (key,))


@pytest.mark.parametrize('kind', ['answer', 'recommendation'])
def test_A4_commit_pause_ignores_another_databases_waiter(stack, kind):
    with foreign_waiter(PAUSE_KEY):
        held_through_commit(stack, kind)


@pytest.mark.parametrize('kind', ['answer', 'recommendation'])
def test_A4_unblocked_mutation_still_fails(stack, kind, monkeypatch):
    """Control: a source-policy mutation that is not held by the paused commit still fails."""
    monkeypatch.setattr(stack[1], 'revoke', lambda *args, **kwargs: None)
    with pytest.raises(AssertionError, match='source policy mutation escaped the review commit'):
        held_through_commit(stack, kind)


def test_A7_two_overlapping_runs_hold_and_release_within_deadlines(monkeypatch):
    """H2-A7: two role suites run this file at the same time against one server."""
    overlap_two_runs(monkeypatch, lambda: foreign_waiter(PAUSE_KEY))
