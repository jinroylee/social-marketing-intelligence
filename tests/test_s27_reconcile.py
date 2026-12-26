"""S27 AC13 and AC14: the purge of task-built knowledge copies, its command and its maintenance stage."""

from concurrent.futures import ThreadPoolExecutor
import json
import threading
from types import SimpleNamespace

import psycopg
import pytest
from psycopg.types.json import Jsonb

from runtime_support import RUNTIME, Clock, Harness, Spy, settings
from s27_support import execute, query, rows
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext, SnapshotImporter
from smi_knowledge import KnowledgePublications, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_runtime import MaintenanceBounds
from smi_runtime.runtime import CALL_RULES, COUNTS
from support.retrieval import RetrievalFixture
from test_automated_interpretation import discovery
from test_cli import _cli
from test_evidence_sets import DATASET, MANIFEST, POLICY
from test_knowledge import CATALOG, CATALOG_ID
from test_runtime_maintenance import Lifecycle
from test_tasks import HUMAN, WORKER

THREE = 'APRILSKIN Hero Cushion sunscreen'
ONE = 'APRILSKIN'
LINEAGE = ('knowledge_runs', 'knowledge_publications', 'knowledge_publication_support', 'knowledge_publication_interpretations')


class Copies:
    """Support runs of real observations, published with their claims."""

    def __init__(self, stack):
        self.db, self.evidence = stack[0], stack[1]
        self.knowledge = KnowledgeStore(self.db)
        self.knowledge.migrate()
        self.knowledge.register_catalog(CATALOG, HUMAN)
        self.fixture = RetrievalFixture(self.db, self.evidence, HUMAN, WORKER)

    def add(self, *captions, synthetic=False, publish=True):
        observations, _, _ = self.fixture.batch(captions, catalog_ids=(CATALOG_ID,), synthetic=synthetic, publish=publish)
        return [str(observation.id) for observation in observations]

    def policy(self, observation, **values):
        execute(self, 'UPDATE source_observations SET policy=policy||%s WHERE id=%s', (Jsonb(values), observation))

    def withdraw(self, *observations):
        for observation in observations:
            self.policy(observation, can_retain=False)

    def held(self, *observations):
        """The number of copies that still hold a value."""
        found = query(self, "SELECT observation_id::text AS id FROM knowledge_assertions WHERE support_state='active' "
                      'AND value IS NOT NULL AND excerpt IS NOT NULL')
        return sum(not observations or row['id'] in observations for row in found)

    def purge(self, **options):
        return self.knowledge.reconcile_support_runs(HUMAN, **options)


@pytest.fixture
def copies(stack):
    return Copies(stack)


def test_e114_e115_a_withdrawn_source_loses_its_copies_once_and_the_lineage_stays(copies):
    observation, other = copies.add(THREE, ONE)
    assert (copies.held(observation), copies.held(other)) == (3, 1)
    lineage = {table: rows(copies, table) for table in LINEAGE}
    copies.evidence.revoke(observation)
    assert copies.purge() == 3
    purged = query(copies, 'SELECT value,excerpt,support_state FROM knowledge_assertions WHERE observation_id=%s', (observation,))
    assert purged == [{'value': None, 'excerpt': None, 'support_state': 'withdrawn'}] * 3
    assert copies.held(other) == 1
    assert {table: rows(copies, table) for table in LINEAGE} == lineage
    after = rows(copies, 'knowledge_assertions')
    assert copies.purge() == 0 and rows(copies, 'knowledge_assertions') == after


def test_e115_variant_a_purged_copy_does_not_return_when_the_policy_permits_again(copies):
    [observation] = copies.add(THREE)
    copies.withdraw(observation)
    assert copies.purge() == 3
    copies.policy(observation, can_retain=True)
    assert (copies.purge(), copies.held()) == (0, 0)


def test_e116_the_limit_bounds_each_call(copies):
    copies.withdraw(*copies.add(*[ONE] * 5))
    assert [copies.purge(limit=2) for _ in range(4)] == [2, 2, 1, 0]


def test_e116_variant_the_limit_splits_the_copies_of_one_observation(copies):
    copies.withdraw(*copies.add(THREE))
    assert [copies.purge(limit=2) for _ in range(3)] == [2, 1, 0]


def test_e117_a_withdrawn_copy_behind_1001_permitted_observations_is_reached(copies):
    found = [identity for size in [100] * 10 + [2] for identity in copies.add(*[ONE] * size, publish=False)]
    assert len(found) == 1_002
    copies.withdraw(max(found))
    assert copies.purge(limit=1) == 1
    assert (copies.held(max(found)), copies.held()) == (0, 1_001)


def test_e118_a_past_retention_deadline_purges_without_an_expiry_run(copies):
    past, later = copies.add(THREE, ONE)
    copies.policy(past, expires_at='2000-01-01T00:00:00+00:00')
    copies.policy(later, expires_at='2100-01-01T00:00:00+00:00')
    assert (copies.purge(), copies.held(later)) == (3, 1)


@pytest.mark.parametrize(('flag', 'purged'), [('can_process', 0), ('can_display', 0), ('can_retain', 3)])
def test_e119_only_a_retention_denial_purges(copies, flag, purged):
    [observation] = copies.add(THREE)
    copies.policy(observation, **{flag: False})
    assert (copies.purge(), copies.held()) == (purged, 3 - purged)


def test_e120_damaged_members_of_a_page_purge_nothing_and_do_not_stop_the_withdrawn_member(copies):
    text, flag, year, lineage, withdrawn = [copies.add(ONE)[0] for _ in range(5)]
    execute(copies, "UPDATE source_observations SET policy='\"text\"'::jsonb WHERE id=%s", (text,))
    copies.policy(flag, can_retain='false')
    copies.policy(year, expires_at='10000-01-01T00:00:00+00:00')
    execute(copies, "UPDATE knowledge_runs SET support=jsonb_set(support,'{0,derivation_id}','\"00000000-0000-0000-0000-000000000001\"') "
            "WHERE support->0->>'observation_id'=%s", (lineage,))
    copies.withdraw(lineage, withdrawn)
    assert copies.purge() == 1
    assert copies.held(withdrawn) == 0 and copies.held(text, flag, year, lineage) == 4


@pytest.mark.parametrize('support', ['[]', '[null]', '[{"observation_id": 4}]', '[{"derivation_id": "x"}]'])
def test_e120_variant_a_run_with_a_damaged_support_value_stops_no_other_run(copies, support):
    damaged, withdrawn = copies.add(ONE)[0], copies.add(ONE)[0]
    execute(copies, "UPDATE knowledge_runs SET support=%s::jsonb WHERE support->0->>'observation_id'=%s", (support, damaged))
    copies.withdraw(damaged, withdrawn)
    assert (copies.purge(), copies.held(damaged)) == (1, 1)


def test_e121_a_synthetic_copy_needs_the_explicit_flag(copies):
    synthetic, real = copies.add(THREE, synthetic=True)[0], copies.add(ONE)[0]
    copies.withdraw(synthetic, real)
    before = rows(copies, 'source_observations')
    assert (copies.purge(), copies.held(synthetic)) == (1, 3)
    assert [row for row in rows(copies, 'source_observations') if synthetic in row] == [row for row in before if synthetic in row]
    assert (copies.purge(include_synthetic=True), copies.held()) == (3, 0)


def test_e122_the_runs_of_another_workspace_do_not_change(copies):
    copies.withdraw(*copies.add(THREE))
    KnowledgeStore(copies.db, 'other').register_catalog(CATALOG, ActorContext('other', 'x', 'human'))
    execute(copies, "UPDATE knowledge_runs SET workspace_id='other'")
    execute(copies, "UPDATE ingestion_runs SET workspace_id='other'")
    assert (copies.purge(), copies.held()) == (0, 3)
    with pytest.raises(EvidenceError, match='workspace_access_denied'):
        copies.knowledge.reconcile_support_runs(ActorContext('other', 'x', 'human'))


def test_e123_the_copies_of_a_dataset_run_on_the_same_source_are_purged_with_it(copies):
    SnapshotImporter(copies.evidence).import_snapshot(MANIFEST, HUMAN, POLICY)
    copies.knowledge.prepare(DATASET, CATALOG_ID, HUMAN)
    [observation] = [str(row['observation_id']) for row in query(copies, 'SELECT observation_id FROM knowledge_assertions ORDER BY 1 LIMIT 1')]
    with copies.db.connect() as connection:
        support = copies.knowledge.evidence.support_references(DATASET, {observation}, HUMAN, connection=connection)
    copies.knowledge.prepare_support(tuple(support), (CATALOG_ID,), WORKER, request_id='support')
    kinds = query(copies, 'SELECT DISTINCT r.dataset_id IS NULL AS support FROM knowledge_assertions a JOIN knowledge_runs r ON r.id=a.run_id '
                  'WHERE a.observation_id=%s ORDER BY 1', (observation,))
    assert [row['support'] for row in kinds] == [False, True]
    held = copies.held(observation)
    copies.withdraw(observation)
    assert (copies.purge(), copies.held(observation)) == (held, 0)


@pytest.mark.parametrize('limit', [0, -1, True, '2', 1.5])
def test_e124_an_invalid_limit_changes_nothing(copies, limit):
    copies.withdraw(*copies.add(THREE))
    before = rows(copies, 'knowledge_assertions')
    with pytest.raises(EvidenceError, match='invalid_maintenance_limit'):
        copies.purge(limit=limit)
    assert rows(copies, 'knowledge_assertions') == before


def test_e125_readers_and_the_purge_end_without_a_deadlock(copies):
    healthy, withdrawn, purged = [copies.add(THREE)[0] for _ in range(3)]
    copies.withdraw(purged)
    assert copies.purge() == 3
    claims = tuple(str(row['id']) for row in query(copies, 'SELECT id FROM knowledge_assertions ORDER BY id DESC'))
    copies.withdraw(withdrawn)
    barrier = threading.Barrier(4, timeout=20)

    def read(_):
        barrier.wait()
        return copies.knowledge.read_interpretations(claims, HUMAN)

    def purge():
        barrier.wait()
        return copies.purge()

    with ThreadPoolExecutor(4) as pool:
        readers = [pool.submit(read, n) for n in range(3)]
        purge_call = pool.submit(purge)
        purge_call.result(60)
        results = [reader.result(60) for reader in readers]
    for result in results:
        assert {claim['state'] for claim in result} <= {'supported', 'unavailable'} and len(result) == 9
        assert sum(claim['state'] == 'supported' for claim in result) == 3
    assert (copies.held(healthy), copies.held()) == (3, 3)


def test_e126_no_reader_shows_a_withdrawn_value_and_the_task_keeps_its_outcome(stack, tmp_path):
    tasks, evidence, _, completed = discovery(stack, tmp_path)
    knowledge, publications = KnowledgeStore(tasks.db), KnowledgePublications(tasks.db)
    claims = tuple(completed['coverage']['interpretation']['interpretation_ids'])
    found = KnowledgeQueries(tasks.db).search(QueryScope(), HUMAN, request_id='saved', include_synthetic=True)
    assert claims and len(found['members']) == 1
    evidence.revoke(completed['attempts'][0]['publication_support'][0]['observation_id'])
    assert knowledge.reconcile_support_runs(HUMAN, include_synthetic=True) == len(claims)
    results = [knowledge.read_interpretations(claims, HUMAN, include_synthetic=True),
               publications.read(completed['publication_ids'][0], HUMAN, include_synthetic=True),
               KnowledgeQueries(tasks.db).read(found['result_id'], HUMAN, include_synthetic=True), tasks.read(completed['task_id'], HUMAN)]
    text = json.dumps(results, default=str)
    assert 'APRILSKIN' not in text and 'Hero Cushion' not in text
    assert {claim['state'] for claim in results[0]} == {'unavailable'}
    assert (results[3]['outcome'], results[3]['publication_ids']) == (completed['outcome'], completed['publication_ids'])


# AC14: the command ----------------------------------------------------------------------------------------------------

REFUSED = SimpleNamespace(dsn='postgresql://nobody@127.0.0.1:1/none', schema='none')


def command(target, tmp_path, *arguments):
    return _cli(target, tmp_path / 'evidence', 'reconcile-knowledge', *arguments)


def test_e127_the_command_purges_the_task_built_copies(copies, tmp_path):
    synthetic, real = copies.add(THREE, synthetic=True)[0], copies.add(ONE)[0]
    copies.withdraw(synthetic)
    process = command(copies.db, tmp_path, '--task-runs', '--include-synthetic')
    assert (process.returncode, json.loads(process.stdout)) == (0, {'status': 'reconciled', 'purged_interpretations': 3}), process.stderr
    assert copies.held() == copies.held(real) == 1


@pytest.mark.parametrize('arguments', [
    (), ('d1', '--task-runs'), ('d1', '--limit', '2'), ('--task',), ('--task-r',), ('--limit', '2'), ('', '--task-runs'), ('--task-runs', '--lim', '2'),
    *(('--task-runs', '--limit', value) for value in ('0', '-1', 'abc', '1.5', '10001', '9' * 20, '', ' 2', '+2', '٢'))], ids=repr)
def test_e128_e211_e212_invalid_arguments_end_before_any_database_use(tmp_path, arguments):
    process = command(REFUSED, tmp_path, *arguments)
    assert process.returncode == 2
    assert json.loads(process.stdout) == {'status': 'failed', 'code': 'invalid_arguments'}
    assert 'connection' not in process.stdout + process.stderr


def test_e129_e212_the_dataset_call_keeps_its_output_and_effect(copies, tmp_path):
    SnapshotImporter(copies.evidence).import_snapshot(MANIFEST, HUMAN, POLICY)
    copies.knowledge.prepare(DATASET, CATALOG_ID, HUMAN)
    [row] = query(copies, 'SELECT observation_id,count(*) AS n FROM knowledge_assertions GROUP BY 1 ORDER BY 1 LIMIT 1')
    support_copy = copies.add(ONE)[0]
    copies.withdraw(str(row['observation_id']), support_copy)
    process = command(copies.db, tmp_path, DATASET, '--actor', 'local-builder')
    assert (process.returncode, json.loads(process.stdout)) == (0, {'status': 'reconciled', 'purged_interpretations': row['n']}), process.stderr
    assert copies.held(support_copy) == 1
    empty, unknown = command(copies.db, tmp_path, ''), command(copies.db, tmp_path, 'unknown')
    assert (empty.returncode, empty.stdout) == (unknown.returncode, unknown.stdout) and empty.returncode == 1


def test_e212_the_limit_and_the_actor_work_with_the_task_runs(copies, tmp_path):
    copies.withdraw(*copies.add(THREE))
    process = command(copies.db, tmp_path, '--task-runs', '--limit', '2', '--actor', 'x')
    assert (process.returncode, json.loads(process.stdout)['purged_interpretations']) == (0, 2), process.stderr


# AC14: the maintenance stage ------------------------------------------------------------------------------------------

class Stages:
    """A maintenance runtime with scripted dataset copies and real task-built copies."""

    def __init__(self, stack, tmp_path, *, datasets, support, max_items=2, evidence=None):
        self.copies = Copies(stack)
        if support:
            self.copies.withdraw(*self.copies.add(*[ONE] * support))
        self.datasets, self.harness, self.clock = dict(datasets), Harness(stack, tmp_path), Clock()
        self.bounds, self.evidence = MaintenanceBounds(cadence_seconds=3600, max_items=max_items), evidence or stack[1]

    def reconcile(self, dataset, actor, *, include_synthetic, limit):
        taken = min(self.datasets[dataset], limit)
        self.datasets[dataset] -= taken
        return taken

    def run(self, times=1, support=None, before=lambda: None):
        knowledge = Spy(reconcile=self.reconcile, reconcile_support_runs=support or self.copies.knowledge.reconcile_support_runs)
        sets = Spy(list_sets=lambda actor, include_synthetic: [{'dataset_id': d} for d in self.datasets])
        with self.harness.runtime(settings(components=('maintenance',), maintenance=self.bounds), clock=self.clock,
                                  evidence=self.evidence, knowledge=knowledge, evidence_sets=sets) as runtime:
            for _ in range(times):
                before()
                self.component = runtime.tick(RUNTIME)['components']['maintenance']
                self.clock.advance(3600)
        return query(self.copies, 'SELECT * FROM runtime_maintenance_runs ORDER BY finished_at,id')


def test_e130_each_knowledge_stage_has_its_own_bound(stack, tmp_path):
    runs = Stages(stack, tmp_path, datasets={'D1': 2}, support=3).run(2)
    assert [(run['purged_interpretations'], run['remaining']) for run in runs] == [(4, True), (1, False)]
    assert [(run['datasets_reconciled'], run['dataset_cursor']) for run in runs] == [(1, None), (1, None)]


def test_e131_full_expiry_and_dataset_backlogs_do_not_stop_the_support_stage(stack, tmp_path):
    life = Lifecycle(stack, tmp_path, max_items=2, knowledge=False)
    stages = Stages(stack, tmp_path, datasets={'D1': 100}, support=0)

    def backlog():
        life.expired(2)
        stages.copies.withdraw(*stages.copies.add(ONE, ONE))
    runs = stages.run(2, before=backlog)
    assert [(run['expired'], run['purged_interpretations'], run['remaining'], run['dataset_cursor']) for run in runs] == [(2, 4, True, None)] * 2
    assert (stages.copies.held(), stages.datasets) == (0, {'D1': 96})


@pytest.mark.parametrize('error', [psycopg.OperationalError('x'), OSError('x'), EvidenceError('workspace_access_denied')], ids=lambda e: type(e).__name__)
def test_e132_a_failed_support_stage_is_recorded_with_the_earlier_counts(stack, tmp_path, error):
    def fail(*args, **kwargs):
        raise error
    stages = Stages(stack, tmp_path, datasets={'D1': 1}, support=1)
    [run] = stages.run(support=fail)
    assert (run['succeeded'], run['purged_interpretations'], run['datasets_reconciled']) == (False, 1, 1)
    assert (stages.component['failed'], stages.copies.held()) == (1, 1)


def test_e133_the_new_call_site_counts_its_failure():
    assert CALL_RULES['knowledge.reconcile_support_runs'] == COUNTS


@pytest.mark.parametrize(('datasets', 'support', 'purged', 'remaining'), [
    ({'D1': 1}, 2, 3, True), ({}, 2, 2, True), ({'D1': 1}, 1, 2, False), ({'D1': 2}, 0, 2, True), ({}, 0, 0, False)])
def test_e210_remaining_reads_the_counter_of_each_stage(stack, tmp_path, datasets, support, purged, remaining):
    [run] = Stages(stack, tmp_path, datasets=datasets, support=support).run()
    assert (run['purged_interpretations'], run['remaining'], run['succeeded']) == (purged, remaining, True)


def test_ac14_the_runtime_purges_synthetic_copies(stack, tmp_path):
    stages = Stages(stack, tmp_path, datasets={}, support=0)
    stages.copies.withdraw(*stages.copies.add(ONE, synthetic=True))
    [run] = stages.run()
    assert (run['purged_interpretations'], stages.copies.held()) == (1, 0)
