"""H2-A4: the review-commit pause test's verdict depends only on its own database's sessions."""

import psycopg
import pytest

from conftest import DSN
from foreign_advisory_support import foreign_waiters, overlap_two_runs
# Aliased so pytest does not collect the original a second time in this module.
from test_operational_reviews import test_record_holds_full_input_policy_through_its_commit as held_through_commit

PAUSE_KEY = 937438


def foreign_waiter(key):
    """Keep a session of the maintenance database waiting on the advisory key.

    The lock is private to this run (see foreign_advisory_support.foreign_waiters), so holding
    it cannot block another role's suite that runs this file at the same time.
    """
    return foreign_waiters(key, waiters=1)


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


def test_A7_foreign_waiter_still_matches_a_key_only_probe():
    """The private lock keeps what the A4 tests rely on: a key-only probe sees the foreign waiter."""
    with foreign_waiter(PAUSE_KEY), psycopg.connect(DSN) as observer:
        waiting = observer.execute(
            "SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND objid=%s AND NOT granted", (PAUSE_KEY,)).fetchone()[0]
    assert waiting >= 1
