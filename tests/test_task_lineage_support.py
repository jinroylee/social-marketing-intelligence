"""S13 TR4 support bounds (AC6, S13-G14, G16, G18): the 100 shown items, the 10,000 checked items and the restricted count.

The support items are real observations and derivations that the ingestion owner saves and
maps in one run. The task's prepared support names them by SQL (a tamper row of
``acquisition_attempts.publication_support``), because the offline route admits at most
100 records in one run.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from psycopg.types.json import Jsonb

from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch, ObservationDraft, RunLimits, SourcePolicy, SourceReference
from smi_ingestion.support import IngestedEvidence
from task_events_support import HUMAN, campaign_task, run, served_tasks, sql

MIB = 1_048_576


def ingested_pairs(tasks, evidence, count):
    """Save and map ``count`` synthetic observations in one run; return their (observation_id, derivation_id) pairs in order."""
    run_id = evidence.start_run(Path('bulk.json'), 'bulk-' + str(count), 'offline-test', RunLimits(max_requests=count + 1, max_pages=count + 1, max_records=count + 1, max_bytes=10 * count + 10))
    policy = SourcePolicy('bulk', True, True, True)
    writer, pairs = CanonicalWriter(tasks.db), []
    with tasks.db.connect() as connection:
        for index in range(count):
            draft = ObservationDraft(f'bulk-{index}', 'offline-test', 'simulated-source', 'v1', SourceReference(f'https://example.test/{index}'),
                                     b'{}', 'application/json', None, None, policy, True, {'scope': 'one_account'})
            observation = evidence.save(run_id, index, draft, {'index': index + 1}, complete=index == count - 1, connection=connection,
                                        retain_payload=False)
            account = ExternalKey('instagram', 'public', 'account', f'bulk-{index}')
            batch = NormalizedBatch((account,), (FieldCandidate(account, 'handle', 'observed', f'bulk-{index}', '$.handle'),), ())
            pairs.append((observation.id, writer.apply(observation.id, batch, 'bulk:v1', connection=connection)['derivation_id']))
    evidence.finish(run_id, 'completed')
    return pairs


def prepared(tasks, task_id, pairs):
    support = [{'observation_id': o, 'derivation_id': d} for o, d in pairs]
    sql(tasks, 'UPDATE acquisition_attempts SET publication_support=%s WHERE task_id=%s AND number=1', (Jsonb(support), task_id))


def published_task(stack, tmp_path):
    """An F13 task that published its one member; returns (tasks, evidence, task_id, that member's pair)."""
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    [first] = tasks.read(task_id, HUMAN)['attempts'][0]['publication_support']
    return tasks, evidence, task_id, (first['observation_id'], first['derivation_id'])


class Spy:
    """Records the number of pairs of each ``IngestedEvidence.validity`` call."""

    def __init__(self, monkeypatch):
        self.sizes, original = [], IngestedEvidence.validity

        def recorded(owner, references, *args, **kwargs):
            self.sizes.append(len(references))
            return original(owner, references, *args, **kwargs)
        monkeypatch.setattr(IngestedEvidence, 'validity', recorded)


def lineage(client, task_id):
    status, body = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
    assert status == 200 and body['content_state'] == 'governed', body
    assert len(json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode()) <= MIB
    return body


def test_e11_worst_tr4_fits_with_3000_items_and_20_full_attempts(stack, tmp_path):
    from test_task_status import add_attempts

    tasks, evidence, task_id, first = published_task(stack, tmp_path)
    pairs = [first, *ingested_pairs(tasks, evidence, 2999)]
    prepared(tasks, task_id, pairs)
    add_attempts(tasks, evidence, task_id, 19)
    phases = Jsonb(['canonical_committed'] * 100)
    resumed = Jsonb([{'actor_id': 'w' * 200, 'kind': 'automation'}] * 20)
    sql(tasks, 'UPDATE acquisition_attempts SET phases=%s,resumed_by=%s WHERE task_id=%s', (phases, resumed, task_id))
    with served_tasks(tasks) as client:
        data = lineage(client, task_id)['data']
    assert (len(data['support']), data['support_count'], data['support_truncated'], data['support_restricted']) == (100, 3000, True, 0)
    assert [(s['observation_id'], s['derivation_id']) for s in data['support']] == pairs[:100]
    assert (data['attempt_count'], len(data['attempts'])) == (20, 20)
    assert all(len(a['phases']) == 100 and len(a['resumed_by']) == 20 for a in data['attempts'])
    assert 'unreadable' not in json.dumps(data)


@pytest.mark.parametrize(('count', 'truncated'), [(150, True), (110, False)])
def test_e77_revoked_items_are_left_out_before_the_first_100(stack, tmp_path, count, truncated):
    tasks, evidence, task_id, first = published_task(stack, tmp_path)
    pairs = [first, *ingested_pairs(tasks, evidence, count - 1)]
    prepared(tasks, task_id, pairs)
    for observation_id, _ in pairs[:10]:
        evidence.revoke(observation_id)
    with served_tasks(tasks) as client:
        data = lineage(client, task_id)['data']
    assert [(s['observation_id'], s['derivation_id']) for s in data['support']] == pairs[10:110]
    assert (data['support_count'], data['support_restricted'], data['support_truncated']) == (count, 10, truncated)


def test_e75_above_10000_items_only_the_first_100_are_checked(stack, tmp_path, monkeypatch):
    tasks, evidence, task_id, first = published_task(stack, tmp_path)
    pairs = [first, *ingested_pairs(tasks, evidence, 10_000)]
    for position in (5, 50):
        evidence.revoke(pairs[position - 1][0])
    spy = Spy(monkeypatch)
    with served_tasks(tasks) as client:
        prepared(tasks, task_id, pairs)
        above = lineage(client, task_id)['data']
        assert spy.sizes == [100]
        assert (above['support_count'], len(above['support']), above['support_restricted'], above['support_truncated']) == (10_001, 98, 2, True)
        # Control: 10,000 items are all checked in one call.
        prepared(tasks, task_id, pairs[:10_000])
        control = lineage(client, task_id)['data']
        assert spy.sizes == [100, 10_000]
        assert (control['support_count'], len(control['support']), control['support_restricted'], control['support_truncated']) == (
            10_000, 100, 2, True)
    assert [(s['observation_id'], s['derivation_id']) for s in control['support']][:3] == [pairs[0], pairs[1], pairs[2]]
    assert pairs[4] not in [(s['observation_id'], s['derivation_id']) for s in control['support']]


@pytest.mark.clock_sensitive
def test_e76_an_expired_member_policy_reads_200_and_leaves_the_task_tables_unchanged(stack, tmp_path):
    """S13-G17: TR4 and TR2 after the member policy `expires_at` has passed; only the source owner may remove the expired row.

    The support validity port reads the real time (it is not one of the `verification_clock` modules), so the
    policy expires a few seconds after the run and the test waits until that time has passed.
    """
    import time
    from datetime import UTC, datetime, timedelta

    from task_events_support import table_rows

    expires = datetime.now(UTC) + timedelta(seconds=4)
    policy = {'context_id': 'expiring', 'can_process': True, 'can_display': True, 'can_retain': True, 'expires_at': expires.isoformat()}
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path, policy=policy)
    run(tasks, evidence, task_id)
    with served_tasks(tasks) as client:
        status, current = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
        assert status == 200 and current['data']['support_count'] == 1 and len(current['data']['support']) == 1
        assert datetime.now(UTC) < expires, 'the run took longer than the policy lifetime'
        while datetime.now(UTC) <= expires + timedelta(milliseconds=200):
            time.sleep(0.1)
        before = table_rows(tasks)
        status, lineage = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
        assert status == 200, lineage
        status, task = client.get(f'/tasks/{task_id}')
        assert status == 200, task
        assert table_rows(tasks) == before
    # The historical outcome stays; the expired member is no longer current support.
    assert (task['data']['state'], task['data']['outcome']) == ('completed_usable', 'usable_update')
    assert task['data']['historical_coverage']['published_members'] == 1
    assert lineage['data']['support'] == [] and lineage['data']['support_restricted'] == 1
    assert lineage['data']['support_count'] == 1 and lineage['data']['publication_count'] == 1


# S13-R1-C7: two derivations of one observation are two support items -------------------------------------------------


def test_e78_two_derivations_of_one_observation_are_two_items(stack, tmp_path, monkeypatch):
    tasks, evidence, task_id, first = published_task(stack, tmp_path)
    [(observation, derivation)] = ingested_pairs(tasks, evidence, 1)
    account = ExternalKey('instagram', 'public', 'account', 'bulk-0')
    changed = NormalizedBatch((account,), (FieldCandidate(account, 'handle', 'observed', 'bulk-0-changed', '$.handle'),), ())
    newer = CanonicalWriter(tasks.db).apply(observation, changed, 'bulk:v2')['derivation_id']
    assert newer != derivation
    prepared(tasks, task_id, [first, (observation, derivation), (observation, newer)])
    spy = Spy(monkeypatch)
    with served_tasks(tasks) as client:
        data = lineage(client, task_id)['data']
    assert (data['support_count'], data['support_restricted'], data['support_visible'], data['support_truncated']) == (3, 1, 2, False)
    assert [(s['observation_id'], s['derivation_id']) for s in data['support']] == [first, (observation, newer)]
    # Each validity call names an observation at most once.
    assert spy.sizes == [2, 1]
