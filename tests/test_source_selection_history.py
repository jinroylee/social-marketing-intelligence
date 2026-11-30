"""S11 discovery history compares the selection policy and capability pin (S11-G13) and legacy rows (AC9)."""

from dataclasses import replace
from datetime import datetime, timezone

import pytest

from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.keyword_fixture import KeywordFixtureCollector
from smi_tasks import AcquisitionTasks, DiscoveryPolicy, OfflineTaskWorker
from smi_tasks.discovery import SelectionPolicy
from test_keyword_discovery import approved_task, discovery_setup
from test_tasks import HUMAN, WORKER


POLICY = {'version': 'pilot-selection-1', 'method': 'bounded-recency-engagement-v1', 'recency_rule': 'published_at_desc',
          'recency_bucket_days': 1, 'engagement_rule': 'route_primary_metric_desc', 'trend_baseline': 'none',
          'unknown_disposition': 'after_known'}
NOW = '2026-10-04T13:00:00+00:00'


class Source:
    """The real fixture collector with the task's pinned policy, counting simulated source requests."""

    def __init__(self, task):
        scope = task['scope']
        self.source = KeywordFixtureCollector(scope['discovery'], scope['route_version'], scope.get('selection_policy'))
        self.requests = 0

    def collect(self, manifest, checkpoint, limits):
        self.requests += 1
        return self.source.collect(manifest, checkpoint, limits)


def history(stack, tmp_path, policy):
    tasks, evidence, _ = discovery_setup(stack, tmp_path)
    route = replace(tasks.route, discovery_policy=DiscoveryPolicy(max_capture_age_seconds=86400),
                    selection=SelectionPolicy(**policy) if policy else None)
    return AcquisitionTasks(tasks.db, route=route, authority=tasks.authority), evidence


def run(tasks, evidence, task_id):
    source = Source(tasks.read(task_id, HUMAN))
    result = OfflineTaskWorker(tasks.db, evidence.root, collector=source,
                               clock=lambda: datetime.fromisoformat(NOW).astimezone(timezone.utc)).run_one(task_id, WORKER)
    return result, source.requests


def test_r73_same_policy_and_pin_with_fresh_published_captures_is_skipped_and_not_started(stack, tmp_path):
    tasks, evidence = history(stack, tmp_path, POLICY)
    first, _ = run(tasks, evidence, approved_task(tasks, request_id='first'))
    assert first['outcome'] == 'usable_update' and first['selection']['status'] == 'recorded'
    second, requests = run(tasks, evidence, approved_task(tasks, request_id='second'))
    assert requests == 0
    assert second['discovery_history']['decision'] == 'skip'
    assert second['discovery_history']['reason'] == 'unchanged_fresh_published'
    assert second['coverage']['retrieval_skipped'] is True
    assert second['selection'] == {'status': 'not_started', 'policy': POLICY, 'capability': capabilities.pin('offline-keyword-json'),
                                   'ranked_count': 0, 'omissions': []}


def test_r74_a_different_policy_gives_a_new_retrieval(stack, tmp_path):
    tasks, evidence = history(stack, tmp_path, POLICY)
    run(tasks, evidence, approved_task(tasks, request_id='first'))
    changed = AcquisitionTasks(tasks.db, route=replace(tasks.route, selection=SelectionPolicy(**{**POLICY, 'recency_bucket_days': 7})),
                               authority=tasks.authority)
    second, requests = run(changed, evidence, approved_task(changed, request_id='second'))
    assert requests >= 1
    assert second['discovery_history']['decision'] == 'retrieve'
    assert second['discovery_history']['reason'] == 'retrieval_or_processing_context_changed'


def test_r74_no_policy_after_a_policy_gives_a_new_retrieval(stack, tmp_path):
    tasks, evidence = history(stack, tmp_path, POLICY)
    run(tasks, evidence, approved_task(tasks, request_id='first'))
    plain = AcquisitionTasks(tasks.db, route=replace(tasks.route, selection=None), authority=tasks.authority)
    second, _ = run(plain, evidence, approved_task(plain, request_id='second'))
    assert second['discovery_history']['reason'] == 'retrieval_or_processing_context_changed'


def test_r74_a_different_entry_digest_gives_a_new_retrieval(stack, tmp_path, monkeypatch):
    tasks, evidence = history(stack, tmp_path, POLICY)
    run(tasks, evidence, approved_task(tasks, request_id='first'))
    entry = capabilities.entry('offline-keyword-json')
    monkeypatch.setitem(capabilities._BY_ID, 'offline-keyword-json', capabilities.replace_entry(entry, limits=(('max_corpus_records', 100),)))
    second, _ = run(tasks, evidence, approved_task(tasks, request_id='second'))
    assert second['discovery_history']['reason'] == 'retrieval_or_processing_context_changed'
    assert second['scope']['capability']['entry_digest'] != capabilities.BASELINE_DIGESTS['offline-keyword-json']


def test_r75_history_recorded_before_s11_counts_as_no_policy_and_the_baseline_pin(stack, tmp_path):
    tasks, evidence = history(stack, tmp_path, None)
    first_id = approved_task(tasks, request_id='first')
    run(tasks, evidence, first_id)
    # Fault setup only: a history row written by the base commit has no selection or capability keys.
    with tasks.db.connect() as connection:
        connection.execute("UPDATE discovery_history SET retrieval_context=retrieval_context - 'selection_policy' - 'capability' WHERE task_id=%s",
                           (first_id,))
        stored = connection.execute('SELECT retrieval_context FROM discovery_history WHERE task_id=%s', (first_id,)).fetchone()['retrieval_context']
    assert not {'selection_policy', 'capability'} & set(stored)
    second, requests = run(tasks, evidence, approved_task(tasks, request_id='second'))
    assert requests == 0
    assert second['discovery_history']['reason'] == 'unchanged_fresh_published'


def test_r75_near_miss_a_legacy_entry_does_not_match_a_policy_task(stack, tmp_path):
    tasks, evidence = history(stack, tmp_path, None)
    first_id = approved_task(tasks, request_id='first')
    run(tasks, evidence, first_id)
    with tasks.db.connect() as connection:
        connection.execute("UPDATE discovery_history SET retrieval_context=retrieval_context - 'selection_policy' - 'capability' WHERE task_id=%s",
                           (first_id,))
    ranked = AcquisitionTasks(tasks.db, route=replace(tasks.route, selection=SelectionPolicy(**POLICY)), authority=tasks.authority)
    second, _ = run(ranked, evidence, approved_task(ranked, request_id='second'))
    assert second['discovery_history']['reason'] == 'retrieval_or_processing_context_changed'


def test_r52_legacy_schema_task_keeps_its_digest_dispatches_and_reads_legacy_unrecorded(stack, tmp_path):
    from test_tasks import setup_task, submit

    tasks, campaign, evidence, _ = setup_task(stack, tmp_path, legacy_schema=True)
    existing = submit(tasks, campaign)
    with tasks.db.connect() as connection:
        before = connection.execute('SELECT request_digest,scope FROM acquisition_tasks WHERE id=%s', (existing['task_id'],)).fetchone()
    tasks.migrate()
    with tasks.db.connect() as connection:
        after = connection.execute('SELECT request_digest,scope FROM acquisition_tasks WHERE id=%s', (existing['task_id'],)).fetchone()
    assert after == before
    assert tasks.read(existing['task_id'], HUMAN)['selection'] == {'status': 'legacy_unrecorded'}
    done = OfflineTaskWorker(tasks.db, evidence.root).run_one(existing['task_id'], WORKER)
    assert done['outcome'] == 'usable_update'
    assert done['selection'] == {'status': 'legacy_unrecorded'}


@pytest.mark.parametrize('scope_version', ['legacy proposal'])
def test_r52_supplied_reference_scope_serialization_is_unchanged(stack, tmp_path, scope_version):
    from smi_tasks import EnrichmentProposal
    from test_tasks import setup_task

    tasks, _, _, _ = setup_task(stack, tmp_path)
    saved = tasks.save_proposal(EnrichmentProposal('Fill subject gaps', 'fill', ('account:new',)), WORKER, request_id='supplied')
    scope = tasks.read_proposal(saved['proposal_id'], HUMAN)['scope']
    assert not {'capability', 'selection_policy', 'execution_digest'} & set(scope)
    assert scope['route'] == 'fixture-json'
