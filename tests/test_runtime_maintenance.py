"""S09 AC9: bounded lifecycle maintenance through the existing expire, reconcile and reconcile-knowledge operations."""

from datetime import timedelta
import json
import os
from pathlib import Path
import uuid

import pytest
from psycopg.types.json import Jsonb

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import EvidenceSetReader, SnapshotImporter
from smi_knowledge import Catalog, KnowledgeStore
from smi_runtime import MaintenanceBounds
from runtime_support import RUNTIME, START, Clock, Harness, Spy, settings
from test_cli import _cli
from test_evidence_sets import DATASET, HUMAN as SET_HUMAN, MANIFEST, POLICY

EXAMPLES = Path(__file__).parents[1] / 'examples' / 'synthetic'
CATALOG = Catalog.load(Path(__file__).parents[1] / 'examples/catalogs/beauty-v1.json')


class Lifecycle:
    """Real observations, orphan files and dataset knowledge for one maintenance runtime."""

    def __init__(self, stack, tmp_path, *, max_items=10, cadence=3600, knowledge=True):
        self.harness = Harness(stack, tmp_path)
        self.db, self.evidence, self.runner = stack[0], stack[1], stack[2]
        self.clock = Clock()
        self.bounds = MaintenanceBounds(cadence_seconds=cadence, max_items=max_items)
        self.knowledge = KnowledgeStore(self.db)
        self.knowledge.migrate()
        if knowledge:
            SnapshotImporter(self.evidence).import_snapshot(MANIFEST, SET_HUMAN, POLICY)
            self.knowledge.register_catalog(CATALOG, SET_HUMAN)
            self.run = self.knowledge.prepare(DATASET, CATALOG.document['catalog_id'], SET_HUMAN)

    def runtime(self, **owners):
        return self.harness.runtime(settings(components=('maintenance',), maintenance=self.bounds), clock=self.clock,
                                    evidence=self.evidence, knowledge=self.knowledge, evidence_sets=EvidenceSetReader(self.db), **owners)

    def expired(self, n=1):
        """Ingest `n` observations with payload files and a past retention deadline."""
        ids = []
        for _ in range(n):
            run = self.runner.ingest(EXAMPLES / 'json-manifest.json')
            with self.db.connect() as connection:
                for row in connection.execute('SELECT id,policy FROM source_observations WHERE run_id=%s', (run['run_id'],)).fetchall():
                    connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s',
                                       (Jsonb({**row['policy'], 'expires_at': '2000-01-01T00:00:00+00:00'}), row['id']))
                    ids.append(str(row['id']))
        return ids

    def orphan(self):
        path = self.evidence.root / f'{uuid.uuid4()}.bin'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'orphan')
        os.utime(path, (1, 1))
        return path

    def withdraw(self):
        first = self.knowledge.evidence.read(DATASET, SET_HUMAN)['members'][0]
        with self.db.connect() as connection:
            connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s',
                               (Jsonb({**first['policy'], 'can_retain': False}), first['observation_id']))
            return connection.execute("SELECT count(*) AS n FROM knowledge_assertions WHERE observation_id=%s AND support_state<>'withdrawn'",
                                      (first['observation_id'],)).fetchone()['n']

    def runs(self):
        with self.db.connect() as connection:
            return connection.execute('SELECT * FROM runtime_maintenance_runs ORDER BY finished_at,id').fetchall()


def _counts(run):
    return {k: run[k] for k in ('expired', 'removed_orphan_files', 'purged_interpretations', 'remaining')}


def test_r50_one_run_removes_the_expired_payload_and_purges_withdrawn_interpretations(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, max_items=1000)
    (observation,) = life.expired(1)
    payload = Path(life.evidence.get(observation).payload_path)
    assert payload.exists()
    purgeable = life.withdraw()
    assert purgeable >= 1
    with life.runtime() as rt:
        result = rt.tick(RUNTIME)
        health = rt.health(RUNTIME)
    assert result['components']['maintenance']['attempted'] == 1
    assert result['components']['maintenance']['state'] == 'healthy'
    assert not payload.exists()
    with life.db.connect() as connection:
        assert connection.execute('SELECT payload_path FROM source_observations WHERE id=%s', (observation,)).fetchone()['payload_path'] is None
    assert health['maintenance']['expired'] >= 1
    assert health['maintenance']['purged_interpretations'] == purgeable
    assert health['maintenance']['remaining'] is False
    assert health['maintenance']['datasets_reconciled'] == 1


def test_r13_expiry_backlog_is_bounded_per_run(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, max_items=2, knowledge=False)
    ids = life.expired(5)
    assert len(ids) == 5
    with life.runtime() as rt:
        for _ in range(3):
            rt.tick(RUNTIME)
            life.clock.advance(3600)
    assert [(r['expired'], r['remaining']) for r in life.runs()] == [(2, True), (2, True), (1, False)]


def test_r63_each_stage_has_its_own_bound_so_a_continuous_expiry_backlog_cannot_stall_reconciliation(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, max_items=2)
    orphan = life.orphan()
    purgeable = life.withdraw()
    with life.runtime() as rt:
        for _ in range(2):
            life.expired(2)
            rt.tick(RUNTIME)
            life.clock.advance(3600)
    first, second = life.runs()
    assert (first['expired'], first['removed_orphan_files'], first['purged_interpretations']) == (2, 1, min(2, purgeable))
    assert first['remaining'] is True
    assert (second['expired'], second['removed_orphan_files'], second['remaining']) == (2, 0, True)
    assert not orphan.exists()
    assert first['expired'] + first['removed_orphan_files'] + first['purged_interpretations'] <= 3 * 2


def _knowledge_spy(purgeable):
    """Stub datasets with `purgeable` interpretations each; reconcile purges up to its limit."""
    calls = []

    def reconcile(dataset, actor, *, include_synthetic, limit):
        calls.append((dataset, limit))
        taken = min(purgeable[dataset], limit)
        purgeable[dataset] -= taken
        return taken
    sets = Spy(list_sets=lambda actor, include_synthetic: [{'dataset_id': d} for d in sorted(purgeable, reverse=True)])
    return Spy(reconcile=reconcile, reconcile_support_runs=0), sets, calls


def test_r64_a_partially_purged_dataset_resumes_at_its_cursor(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, max_items=2, knowledge=False)
    knowledge, sets, calls = _knowledge_spy({'D1': 3, 'D2': 1})
    with life.harness.runtime(settings(components=('maintenance',), maintenance=life.bounds), clock=life.clock,
                              evidence=life.evidence, knowledge=knowledge, evidence_sets=sets) as rt:
        for _ in range(3):
            rt.tick(RUNTIME)
            life.clock.advance(3600)
    runs = life.runs()
    # Ruling G1-R64: the D2 call is on the last dataset and uses exactly the remaining bound, so the cursor
    # returns to the first dataset and run 3 starts at D1.
    assert [(r['purged_interpretations'], r['remaining'], r['dataset_cursor']) for r in runs] == [
        (2, True, 'D1'), (2, True, None), (0, False, None)]
    assert calls == [('D1', 2), ('D1', 2), ('D2', 1), ('D1', 2), ('D2', 2)]
    assert [r['datasets_reconciled'] for r in runs] == [1, 2, 2]


def test_g1_r64_only_the_last_dataset_returns_the_cursor_to_the_first(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, max_items=2, knowledge=False)
    knowledge, sets, calls = _knowledge_spy({'D1': 1, 'D2': 1, 'D3': 3})
    with life.harness.runtime(settings(components=('maintenance',), maintenance=life.bounds), clock=life.clock,
                              evidence=life.evidence, knowledge=knowledge, evidence_sets=sets) as rt:
        for _ in range(3):
            rt.tick(RUNTIME)
            life.clock.advance(3600)
    runs = life.runs()
    # D2 is not the last dataset: using the remaining bound there keeps the cursor at D2.
    # D3 is the last dataset: using exactly the remaining bound there returns the cursor to the first dataset.
    assert [(r['purged_interpretations'], r['dataset_cursor']) for r in runs] == [(2, 'D2'), (2, None), (1, None)]
    assert calls == [('D1', 2), ('D2', 1), ('D2', 2), ('D3', 2), ('D1', 2), ('D2', 2), ('D3', 2)]


def test_r64_variant_a_dataset_with_nothing_to_purge_counts_zero_and_the_cursor_wraps(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, max_items=2, knowledge=False)
    knowledge, sets, calls = _knowledge_spy({'D1': 0, 'D2': 0, 'D3': 1})
    with life.harness.runtime(settings(components=('maintenance',), maintenance=life.bounds), clock=life.clock,
                              evidence=life.evidence, knowledge=knowledge, evidence_sets=sets) as rt:
        rt.tick(RUNTIME)
    (run,) = life.runs()
    assert (run['purged_interpretations'], run['datasets_reconciled'], run['dataset_cursor'], run['remaining']) == (1, 3, None, False)


def test_r51_cadence_and_the_workspace_lock_prevent_a_second_run(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, knowledge=False)
    with life.runtime() as rt:
        first = rt.tick(RUNTIME)['components']['maintenance']
        life.clock.advance(60)
        second = rt.tick(RUNTIME)['components']['maintenance']
    assert first['attempted'] == 1
    assert second['attempted'] == 0
    assert second['next_due'] == (START + timedelta(seconds=3600)).isoformat()
    assert len(life.runs()) == 1
    life.clock.advance(3600)
    holder = life.db.connect()
    holder.commit()
    holder.autocommit = True
    holder.execute('SELECT pg_advisory_lock(hashtextextended(%s,0))', ('runtime-maintenance:local',))
    try:
        with life.runtime() as other:
            busy = other.tick(RUNTIME)['components']['maintenance']
    finally:
        holder.close()
    assert (busy['state'], busy['busy'], busy['reason'], busy['attempted']) == ('busy', 1, 'runtime_maintenance_busy', 0)
    assert len(life.runs()) == 1


def test_maintenance_local_failure_is_recorded_unsuccessful_and_backs_off(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, knowledge=False)
    failing = Spy(expire=OSError('disk'), reconcile_orphans=0)
    with life.harness.runtime(settings(components=('maintenance',), maintenance=life.bounds), clock=life.clock,
                              evidence=failing, knowledge=life.knowledge, evidence_sets=EvidenceSetReader(life.db)) as rt:
        component = rt.tick(RUNTIME)['components']['maintenance']
    assert (component['state'], component['failed'], component['reason']) == ('failing', 1, 'runtime_component_failed')
    (run,) = life.runs()
    assert run['succeeded'] is False


@pytest.mark.parametrize('limit', [0, -1, True, 1.5, '2'])
def test_maintenance_limits_must_be_positive_integers(stack, tmp_path, limit):
    db, evidence = stack[0], stack[1]
    knowledge = KnowledgeStore(db)
    knowledge.migrate()
    for call in (lambda: evidence.expire(limit=limit), lambda: evidence.reconcile_orphans(limit=limit),
                 lambda: knowledge.reconcile('missing', SET_HUMAN, limit=limit)):
        with pytest.raises(EvidenceError, match='invalid_maintenance_limit'):
            call()


def test_limits_bound_each_operation_and_expire_workspace_filter_excludes_other_workspaces(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, knowledge=False)
    ids = life.expired(3)
    with life.db.connect() as connection:
        connection.execute("UPDATE ingestion_runs SET workspace_id='other' WHERE id=(SELECT run_id FROM source_observations WHERE id=%s)", (ids[0],))
    assert life.evidence.expire(limit=1, workspace_id='local') == 1
    assert life.evidence.expire(workspace_id='local') == 1
    assert life.evidence.expire(workspace_id='local') == 0
    for _ in range(3):
        life.orphan()
    assert life.evidence.reconcile_orphans(limit=2) == 2
    assert life.evidence.reconcile_orphans(limit=2) == 1
    assert life.evidence.expire() == 1


def test_r39_existing_cli_commands_keep_their_unbounded_all_workspace_output(stack, tmp_path):
    life = Lifecycle(stack, tmp_path)
    ids = life.expired(2)
    with life.db.connect() as connection:
        connection.execute("UPDATE ingestion_runs SET workspace_id='other' WHERE id=(SELECT run_id FROM source_observations WHERE id=%s)", (ids[0],))
    life.orphan()
    life.orphan()
    purgeable = life.withdraw()
    root = life.evidence.root
    expired = _cli(life.db, root, 'expire')
    reconciled = _cli(life.db, root, 'reconcile')
    knowledge = _cli(life.db, root, 'reconcile-knowledge', DATASET, '--actor', SET_HUMAN.actor_id)
    assert [p.returncode for p in (expired, reconciled, knowledge)] == [0, 0, 0]
    assert json.loads(expired.stdout) == {'status': 'expired', 'count': 2}
    assert json.loads(reconciled.stdout) == {'status': 'reconciled', 'removed_orphan_files': 2}
    assert json.loads(knowledge.stdout) == {'status': 'reconciled', 'purged_interpretations': purgeable}


def test_r51_variant_a_run_completed_between_the_cadence_read_and_the_lock_is_not_repeated(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, knowledge=False)
    a, b = life.runtime().start(), life.runtime().start()
    try:
        original, reads = b.store.last_maintenance, []

        def racing(connection):
            value = original(connection)
            reads.append(value)
            if len(reads) == 1:
                a.tick(RUNTIME)  # another instance completes a full run after b's first read
            return value
        b.store.last_maintenance = racing
        component = b.tick(RUNTIME)['components']['maintenance']
    finally:
        a.stop()
        b.stop()
    assert len(life.runs()) == 1
    assert (component['attempted'], component['failed']) == (0, 0)
    assert component['next_due'] == (START + timedelta(seconds=3600)).isoformat()


def test_ac5_a_stage_evidence_error_counts_the_run_failed_and_the_tick_unsuccessful(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, knowledge=False)
    failing = Spy(expire=EvidenceError('workspace_access_denied'), reconcile_orphans=0)
    with life.harness.runtime(settings(components=('maintenance',), maintenance=life.bounds), clock=life.clock,
                              evidence=failing, knowledge=life.knowledge, evidence_sets=EvidenceSetReader(life.db)) as rt:
        result = rt.tick(RUNTIME)
        health = rt.health(RUNTIME)
    component = result['components']['maintenance']
    assert (component['state'], component['reason'], component['failed']) == ('blocked', 'workspace_access_denied', 1)
    assert result['failed'] == 1
    assert health['instances'][0]['last_successful_tick_at'] is None
    (run,) = life.runs()
    assert run['succeeded'] is False
