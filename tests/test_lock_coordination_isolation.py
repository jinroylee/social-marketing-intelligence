"""H2-A5: lock-coordination test verdicts depend only on sessions of their own database."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack, contextmanager
import threading
import time

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo
import pytest

from conftest import DSN
from foreign_advisory_support import overlap_two_runs
# Aliased so pytest does not collect the originals a second time in this module.
from test_alert_investigations import alert_case as alert_case, forbidden_transports as forbidden_transports
from test_alert_investigations import test_source_mutation_waits_for_context_commit_then_withholds_explanation as context_commit
from test_current_comparisons import test_publication_and_withdrawal_cannot_pass_a_comparison_commit_in_flight as comparison_commit
from test_quantitative_alerts import test_policy_mutation_waits_until_atomic_alert_commit_then_hides_the_claim as alert_commit
from test_recommendations import test_recommendation_holds_source_and_brief_locks_until_shortlist_commit as shortlist_commit
from test_semantic_alerts import test_policy_mutation_waits_until_semantic_final_alert_commit as semantic_commit

# The server's maintenance database: never used by any role's suite.
FOREIGN_DATABASE = 'postgres'


@contextmanager
def foreign_waiters(key, waiters=3):
    """Hold the advisory key in a different database of the same server, with sessions waiting on it.

    Three waiters satisfy both an any-database advisory-waiter probe and an any-database
    "at least three ungranted locks, one advisory" count.
    """
    with psycopg.connect(DSN) as probe:
        assert probe.execute('SELECT current_database()').fetchone()[0] != FOREIGN_DATABASE
    foreign = make_conninfo(**{**conninfo_to_dict(DSN), 'dbname': FOREIGN_DATABASE})
    with ExitStack() as sessions, ThreadPoolExecutor(max_workers=waiters) as pool:
        holder = sessions.enter_context(psycopg.connect(foreign, autocommit=True))
        waiting = [sessions.enter_context(psycopg.connect(foreign, autocommit=True)) for _ in range(waiters)]
        holder.execute('SELECT pg_advisory_lock(%s)', (key,))
        pending = [pool.submit(session.execute, 'SELECT pg_advisory_lock(%s)', (key,)) for session in waiting]
        try:
            deadline = time.monotonic() + 10
            while holder.execute(
                    "SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND objid=%s AND NOT granted"
                    " AND database=(SELECT oid FROM pg_database WHERE datname=current_database())",
                    (key,)).fetchone()[0] < waiters:
                assert time.monotonic() < deadline, 'foreign sessions did not start waiting'
                time.sleep(0.01)
            yield
        finally:
            holder.execute('SELECT pg_advisory_unlock(%s)', (key,))
            # Waiters acquire one at a time in any order; release each as soon as it holds the key.
            owners = dict(zip(pending, waiting, strict=True))
            for future in as_completed(owners, timeout=30):
                future.result()
                owners[future].execute('SELECT pg_advisory_unlock(%s)', (key,))


def racing_writes_in_flight(monkeypatch, *targets):
    """Replace calls made from worker threads with in-flight no-ops that take no locks.

    Main-thread setup calls still reach the original, so only the raced write (or the paused
    writer) submitted by the test is affected.
    """
    for owner, name in targets:
        original = getattr(owner, name)
        def replacement(*args, _original=original, **kwargs):
            if threading.current_thread() is threading.main_thread():
                return _original(*args, **kwargs)
            time.sleep(2)
        monkeypatch.setattr(owner, name, replacement)


def recent_policy():
    from smi_monitoring.recent.store import RecentMonitoring
    return RecentMonitoring, 'set_policy'


def evidence_revoke():
    from smi_ingestion.evidence import EvidenceStore
    return EvidenceStore, 'revoke'


# Blocked-check sites: tests/test_quantitative_alerts.py:296/308, tests/test_semantic_alerts.py:521/533,
# tests/test_alert_investigations.py:329/342.

def test_A5_quantitative_pause_ignores_another_databases_waiters(stack, tmp_path):
    with foreign_waiters(937430):
        alert_commit(stack, tmp_path)


def test_A5_quantitative_unblocked_policy_still_fails(stack, tmp_path, monkeypatch):
    racing_writes_in_flight(monkeypatch, recent_policy())
    with pytest.raises(AssertionError, match='policy mutation escaped the detector commit transaction'):
        alert_commit(stack, tmp_path)


def test_A5_quantitative_pause_probe_needs_its_own_writer(stack, tmp_path, monkeypatch):
    from smi_monitoring.alerts import QuantitativeAlerts
    racing_writes_in_flight(monkeypatch, (QuantitativeAlerts, 'detect'))
    with foreign_waiters(937430), pytest.raises(AssertionError, match='detector did not reach injected commit pause'):
        alert_commit(stack, tmp_path)


def test_A5_semantic_pause_ignores_another_databases_waiters(stack, tmp_path):
    with foreign_waiters(937431):
        semantic_commit(stack, tmp_path)


def test_A5_semantic_unblocked_policy_still_fails(stack, tmp_path, monkeypatch):
    racing_writes_in_flight(monkeypatch, recent_policy())
    with pytest.raises(AssertionError, match='policy mutation escaped semantic finalization commit'):
        semantic_commit(stack, tmp_path)


def test_A5_semantic_pause_probe_needs_its_own_writer(stack, tmp_path, monkeypatch):
    from smi_monitoring.semantic import SemanticAlerts
    racing_writes_in_flight(monkeypatch, (SemanticAlerts, 'detect'))
    with foreign_waiters(937431), pytest.raises(AssertionError, match='assessment did not reach injected finalization pause'):
        semantic_commit(stack, tmp_path)


@pytest.mark.parametrize('policy_owner', ['recent', 'knowledge'])
def test_A5_context_pause_ignores_another_databases_waiters(alert_case, forbidden_transports, stack, policy_owner):
    with foreign_waiters(937432):
        context_commit(alert_case, forbidden_transports, stack, policy_owner)


@pytest.mark.parametrize('policy_owner', ['recent', 'knowledge'])
def test_A5_context_unblocked_mutation_still_fails(alert_case, forbidden_transports, stack, policy_owner, monkeypatch):
    racing_writes_in_flight(monkeypatch, recent_policy(), evidence_revoke())
    with pytest.raises(AssertionError, match='source mutation escaped dependent context commit'):
        context_commit(alert_case, forbidden_transports, stack, policy_owner)


@pytest.mark.parametrize('policy_owner', ['recent', 'knowledge'])
def test_A5_context_pause_probe_needs_its_own_writer(alert_case, forbidden_transports, stack, policy_owner, monkeypatch):
    from smi_monitoring.context import AlertInvestigations
    racing_writes_in_flight(monkeypatch, (AlertInvestigations, 'investigate'))
    with foreign_waiters(937432), pytest.raises(AssertionError, match='investigation did not reach injected commit pause'):
        context_commit(alert_case, forbidden_transports, stack, policy_owner)


# Count-based sites: tests/test_current_comparisons.py:235/244 and tests/test_recommendations.py:176/186.
# Foreign waiters can end both waits early: the gate probe matches a foreign advisory waiter, and the
# ">= 3 ungranted" count is met by foreign sessions alone.

def test_A5_comparison_pause_ignores_another_databases_waiters(stack):
    with foreign_waiters(140014):
        comparison_commit(stack)


def test_A5_comparison_gate_probe_needs_its_own_writer(stack, monkeypatch):
    from smi_campaigns import CampaignStore
    monkeypatch.setattr(CampaignStore, 'prepare_current_comparison', lambda *args, **kwargs: {})
    with foreign_waiters(140014), pytest.raises(AssertionError, match='comparison did not reach commit gate'):
        comparison_commit(stack)


def test_A5_comparison_wait_count_needs_its_own_writes(stack, monkeypatch):
    from smi_knowledge import KnowledgePublications
    racing_writes_in_flight(monkeypatch, evidence_revoke(), (KnowledgePublications, 'publish'))
    with foreign_waiters(140014), pytest.raises(AssertionError, match='source/publication writes did not wait for comparison commit'):
        comparison_commit(stack)


def test_A5_shortlist_pause_ignores_another_databases_waiters(stack):
    with foreign_waiters(150015):
        shortlist_commit(stack)


def test_A5_shortlist_gate_probe_needs_its_own_writer(stack, monkeypatch):
    import test_recommendations
    monkeypatch.setattr(test_recommendations, 'recommend', lambda *args, **kwargs: {})
    with foreign_waiters(150015), pytest.raises(AssertionError, match='recommendation did not reach shortlist commit gate'):
        shortlist_commit(stack)


def test_A5_shortlist_wait_count_needs_its_own_writes(stack, monkeypatch):
    from smi_campaigns import CampaignStore
    racing_writes_in_flight(monkeypatch, evidence_revoke(), (CampaignStore, 'revise_brief'))
    with foreign_waiters(150015), pytest.raises(AssertionError, match='brief/source updates did not wait for shortlist commit'):
        shortlist_commit(stack)


# H2-A7: two role suites run this file at the same time against one server.

def test_A7_two_overlapping_runs_hold_and_release_within_deadlines(monkeypatch):
    overlap_two_runs(monkeypatch, lambda: foreign_waiters(937430))
