"""H2-A5: lock-coordination test verdicts depend only on sessions of their own database."""

import threading
import time

import psycopg
import pytest

from conftest import DSN
from foreign_advisory_support import foreign_waiters as shared_foreign_waiters, overlap_two_runs
# Aliased so pytest does not collect the originals a second time in this module.
from test_alert_investigations import alert_case as alert_case, forbidden_transports as forbidden_transports
from test_alert_investigations import test_source_mutation_waits_for_context_commit_then_withholds_explanation as context_commit
from test_current_comparisons import test_publication_and_withdrawal_cannot_pass_a_comparison_commit_in_flight as comparison_commit
from test_quantitative_alerts import test_policy_mutation_waits_until_atomic_alert_commit_then_hides_the_claim as alert_commit
from test_recommendations import test_recommendation_holds_source_and_brief_locks_until_shortlist_commit as shortlist_commit
from test_semantic_alerts import test_policy_mutation_waits_until_semantic_final_alert_commit as semantic_commit


def foreign_waiters(key, waiters=3):
    """Hold the advisory key in the maintenance database with three sessions waiting on it.

    Three waiters satisfy both an any-database advisory-waiter probe and an any-database
    "at least three ungranted locks, one advisory" count. The lock is private to this run
    (see foreign_advisory_support.foreign_waiters), so concurrent role suites do not meet.
    """
    return shared_foreign_waiters(key, waiters)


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


def test_A7_foreign_waiters_still_match_any_database_probes():
    """The private lock keeps what the A5 tests rely on: key-only probes see three foreign waiters."""
    with foreign_waiters(937430), psycopg.connect(DSN) as observer:
        any_database = observer.execute(
            "SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND objid=937430 AND NOT granted").fetchone()[0]
        own_database = observer.execute(
            "SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND objid=937430 AND NOT granted"
            " AND pid IN (SELECT pid FROM pg_stat_activity WHERE datname=current_database())").fetchone()[0]
    assert any_database >= 3
    assert own_database == 0
