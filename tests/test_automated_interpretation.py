"""Automated caption publication through real owner operations and simulated input."""

import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import subprocess

import psycopg
import pytest
from psycopg.types.json import Jsonb

from smi_campaigns import CampaignStore, Criterion
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext, SnapshotImporter
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import Catalog, KnowledgePublications, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.graph import GraphScope, KnowledgeGraph
from smi_tasks import OfflineTaskWorker, TaskExecutionLost
from test_campaigns import BRIEF
from test_client_foundation import exchange
from test_evidence_sets import DATASET, MANIFEST, POLICY
from test_keyword_discovery import approved_task, discovery_setup, record
from test_knowledge import CATALOG, CATALOG_ID
from test_recent_monitoring import no_external_io as no_external_io
from test_review import running
from test_tasks import HUMAN, WORKER, setup_task, submit


pytestmark = pytest.mark.usefixtures('no_external_io')
CAPTION = '🌸 APRILSKIN Hero Cushion sunscreen review'


class Interrupted(RuntimeError):
    pass


def catalog(knowledge, identifier, *, empty=False):
    document = copy.deepcopy(CATALOG.document)
    document['catalog_id'] = identifier
    if empty:
        document.update(brands=[], products=[], topics=[])
    result = Catalog.from_document(document)
    knowledge.register_catalog(result, HUMAN)
    return result


def discovery(stack, tmp_path, *, records=None, **worker_options):
    tasks, evidence, response = discovery_setup(stack, tmp_path, records or [record('post-1', caption=CAPTION)])
    task_id = approved_task(tasks)
    result = OfflineTaskWorker(tasks.db, evidence.root, **worker_options).run_one(task_id, WORKER)
    return tasks, evidence, response, result


def pause_at(phase):
    def stop(task):
        if task['progress']['phase'] == phase:
            raise Interrupted(phase)
    return stop


def support_for(tasks, result):
    return IngestedEvidence(tasks.db).select_run(result['attempts'][0]['run_id'], HUMAN, include_synthetic=True)


def search(db, request='query', **options):
    return KnowledgeQueries(db).search(QueryScope(**options), HUMAN, request_id=request, include_synthetic=True)


def test_keyword_worker_publishes_exact_multicatalog_claims_for_query_graph_and_campaign(stack, tmp_path):
    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('post-1', caption='🌸 APRILSKIN ヒーロークッション sunscreen review')])
    knowledge = KnowledgeStore(tasks.db)
    second = catalog(knowledge, 'second-catalog')
    task_id = approved_task(tasks)
    completed = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert completed['outcome'] == 'usable_update'
    assert completed['coverage']['requests_used'] == 1
    prepared = completed['coverage']['interpretation']
    assert prepared['status'] == 'prepared'
    assert [c['catalog_id'] for c in prepared['catalogs']] == [CATALOG_ID, second.document['catalog_id']]
    result = search(tasks.db)
    assert len(result['members']) == 1
    assert 'caption_interpretations_not_published' not in result['members'][0]['unknowns']
    claims = result['interpretations']
    assert {c['catalog_id'] for c in claims} == {CATALOG_ID, second.document['catalog_id']}
    caption = next(a for a in result['members'][0]['assertions'] if a['field'] == 'caption')
    assert {c['source_assertion_id'] for c in claims} == {caption['assertion_id']}
    for claim in claims:
        assert claim['state'] == 'supported' and claim['review_status'] == 'provisional'
        assert claim['method_version'] == 'caption-literal-rules-v1'
        assert caption['value'][claim['span']['start']:claim['span']['end']] == claim['span']['text']
    assert next(c for c in claims if c['predicate'] == 'brand_mention')['span'] == {'start': 2, 'end': 11, 'text': 'APRILSKIN'}
    graph = KnowledgeGraph(tasks.db)
    graph.migrate()
    found = graph.search(GraphScope(kinds=('product',)), HUMAN, request_id='graph', include_synthetic=True)
    detail = graph.read(found['search_id'], HUMAN, entity_id=found['entities'][0]['entity_id'], include_synthetic=True)
    assert any(e['basis'] == 'derived' and e['interpretation']['id'] in prepared['interpretation_ids'] for e in detail['relationships'])
    campaigns = CampaignStore(tasks.db)
    campaign = campaigns.start(replace(BRIEF, publication_from=None, publication_to=None, known_accounts=(),
        criteria=(Criterion('brand', 'Brand mention', 'brand_mention', 'aprilskin', True, 'include', 'defer'),)), HUMAN, request_id='supported')
    comparison = campaigns.prepare_current_comparison(campaign['campaign_id'], campaign['brief_id'], WORKER,
        request_id='comparison', include_synthetic=True)
    candidate = campaigns.read_comparison(comparison['comparison_id'], HUMAN, include_synthetic=True)['candidates'][0]
    assert candidate['body']['judgments'][0]['state'] == 'satisfied'
    assert set(candidate['body']['judgments'][0]['support_ids']) <= set(prepared['interpretation_ids'])
    assert KnowledgeQueries(tasks.db).search(QueryScope(), HUMAN, request_id='exclude-synthetic')['members'] == []
    foreign = ActorContext('other', 'other-human', 'human')
    assert KnowledgeQueries(tasks.db, 'other').search(QueryScope(), foreign, request_id='foreign', include_synthetic=True)['members'] == []


@pytest.mark.parametrize('prior_failure', [False, True])
def test_failure_after_first_catalog_rolls_back_all_claims_but_publishes_source(stack, tmp_path, monkeypatch, prior_failure):
    import smi_knowledge.store as module

    records = [record('post-1', caption=CAPTION)]
    if prior_failure:
        records.append(record('invalid', caption=123))
    tasks, evidence, _ = discovery_setup(stack, tmp_path, records)
    catalog(KnowledgeStore(tasks.db), 'second-catalog')
    real_extract, calls = module.extract, []

    def fail_second(caption, rules):
        calls.append(rules.document['catalog_id'])
        if len(calls) == 2:
            raise EvidenceError('invalid_interpretation_support')
        return real_extract(caption, rules)

    monkeypatch.setattr(module, 'extract', fail_second)
    result = OfflineTaskWorker(tasks.db, evidence.root).run_one(approved_task(tasks), WORKER)
    assert len(calls) == 2
    assert result['outcome'] == 'partial_update'
    assert result['coverage']['published_members'] == 1
    prepared = result['coverage']['interpretation']
    assert prepared['status'] == 'interpretation_failed'
    assert prepared['run_ids'] == prepared['interpretation_ids'] == []
    assert result['failure']['phase'] == ('ingestion' if prior_failure else 'interpretation')
    assert result['failure']['code'] == ('discovery_selection_unassessable' if prior_failure else 'invalid_interpretation_support')
    with tasks.db.connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM knowledge_runs').fetchone()['n'] == 0
        assert connection.execute('SELECT count(*) AS n FROM knowledge_assertions').fetchone()['n'] == 0
    selected = search(tasks.db)
    assert len(selected['members']) == 1 and selected['interpretations'] == []
    assert 'caption_interpretations_not_published' in selected['members'][0]['unknowns']


@pytest.mark.parametrize('kind', ['observer', 'database', 'ownership'])
def test_interpretation_interruptions_are_not_deterministic_failures_and_resume(stack, tmp_path, kind):
    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('post-1', caption=CAPTION)])
    task_id, handles = approved_task(tasks), []

    def interrupt(phase):
        if phase != 'interpretation':
            return
        if kind == 'ownership':
            handles[0].disconnect()
        elif kind == 'database':
            raise psycopg.DatabaseError('database interruption')
        else:
            raise Interrupted('before interpretation commit')

    expected = {'observer': Interrupted, 'database': psycopg.DatabaseError, 'ownership': TaskExecutionLost}[kind]
    with pytest.raises(expected):
        OfflineTaskWorker(tasks.db, evidence.root, before_commit=interrupt, on_execution=handles.append).run_one(task_id, WORKER)
    saved = tasks.read(task_id, HUMAN)
    assert saved['outcome'] is None and saved['failure'] is None
    assert saved['coverage']['interpretation']['status'] == 'pending'
    assert 'producer' not in saved['coverage']['interpretation']
    with tasks.db.connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM knowledge_assertions').fetchone()['n'] == 0
    recovered = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, ActorContext('local', 'successor', 'automation'))
    assert recovered['outcome'] == 'usable_update'
    assert recovered['coverage']['interpretation']['producer']['actor_id'] == 'successor'
    for run_id in recovered['coverage']['interpretation']['run_ids']:
        assert KnowledgeStore(tasks.db).preparation_metadata(run_id, HUMAN)['recorded_by'] == 'successor'
    assert recovered['coverage']['requests_used'] == 1


@pytest.mark.parametrize('phase', ['publication_prepared', 'interpretation_prepared', 'publication_committed'])
@pytest.mark.parametrize('outcome', ['prepared', 'no_catalogs', 'interpretation_failed'])
def test_crash_recovery_keeps_catalogs_claims_receipt_producer_and_no_acquisition(stack, tmp_path, monkeypatch, phase, outcome):
    tasks, evidence, response = discovery_setup(stack, tmp_path, [record('post-1', caption=CAPTION)])
    if outcome == 'no_catalogs':
        with tasks.db.connect() as connection:
            connection.execute('DELETE FROM knowledge_catalogs')
    elif outcome == 'interpretation_failed':
        import smi_knowledge.store as module

        def fail(caption, rules):
            raise EvidenceError('invalid_interpretation_support')

        monkeypatch.setattr(module, 'extract', fail)
    task_id = approved_task(tasks)
    with pytest.raises(Interrupted):
        OfflineTaskWorker(tasks.db, evidence.root, on_progress=pause_at(phase)).run_one(task_id, WORKER)
    before = tasks.read(task_id, HUMAN)
    if phase == 'publication_prepared':
        assert 'producer' not in before['coverage']['interpretation']
    catalog(KnowledgeStore(tasks.db), 'later-catalog')
    response.unlink()
    recovered = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, ActorContext('local', 'successor', 'automation'))
    assert recovered['outcome'] == ('partial_update' if outcome == 'interpretation_failed' else 'usable_update')
    prepared = recovered['coverage']['interpretation']
    assert prepared['status'] == outcome
    assert prepared['catalogs'] == before['coverage']['interpretation']['catalogs']
    assert len(prepared['run_ids']) == (1 if outcome == 'prepared' else 0)
    if phase != 'publication_prepared':
        assert prepared == before['coverage']['interpretation']
    assert recovered['attempts'][0]['attempt_id'] == before['attempts'][0]['attempt_id']
    assert recovered['attempts'][0]['run_id'] == before['attempts'][0]['run_id']
    assert recovered['coverage']['requests_used'] == 1
    receipt = tasks.read_committed_publication(task_id, HUMAN)
    assert receipt['interpretation_ids'] == prepared['interpretation_ids']
    expected_producer = 'successor' if phase == 'publication_prepared' else WORKER.actor_id
    assert receipt['producer'] == prepared['producer'] == {'actor_id': expected_producer, 'kind': 'automation'}
    for run_id in prepared['run_ids']:
        assert KnowledgeStore(tasks.db).preparation_metadata(run_id, HUMAN)['recorded_by'] == expected_producer
    assert receipt['support'] == recovered['attempts'][0]['publication_support']
    assert recovered['attempts'][0]['producer'] == {'actor_id': WORKER.actor_id, 'kind': 'automation'}
    assert recovered['attempts'][0]['resumed_by'][-1] == {'actor_id': 'successor', 'kind': 'automation'}
    assert OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER) == recovered
    with tasks.db.connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM knowledge_runs').fetchone()['n'] == len(prepared['run_ids'])
        assert connection.execute('SELECT count(*) AS n FROM knowledge_assertions').fetchone()['n'] == len(prepared['interpretation_ids'])
        assert connection.execute('SELECT count(*) AS n FROM acquisition_task_publications').fetchone()['n'] == 1
        assert connection.execute('SELECT count(*) AS n FROM task_completion_events').fetchone()['n'] == 1


def test_failed_checkpoint_is_not_reinterpreted_on_resume(stack, tmp_path, monkeypatch):
    import smi_knowledge.store as module

    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('post-1', caption=CAPTION)])
    task_id = approved_task(tasks)
    monkeypatch.setattr(module, 'extract', lambda *_: (_ for _ in ()).throw(EvidenceError('invalid_interpretation_value')))
    with pytest.raises(Interrupted):
        OfflineTaskWorker(tasks.db, evidence.root, on_progress=pause_at('interpretation_prepared')).run_one(task_id, WORKER)
    monkeypatch.setattr(module, 'extract', lambda *_: pytest.fail('failed batch must not rerun'))
    result = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert result['outcome'] == 'partial_update'
    assert result['coverage']['interpretation']['status'] == 'interpretation_failed'


def test_lost_publication_acknowledgment_recovers_original_claim_receipt_after_withdrawal(stack, tmp_path):
    tasks, evidence, response = discovery_setup(stack, tmp_path, [record('post-1', caption=CAPTION)])
    task_id = approved_task(tasks)
    with pytest.raises(Interrupted):
        OfflineTaskWorker(tasks.db, evidence.root, on_progress=pause_at('publication_committed')).run_one(task_id, WORKER)
    original = tasks.read_committed_publication(task_id, HUMAN)
    evidence.revoke(original['support'][0]['observation_id'])
    response.unlink()
    recovered = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, ActorContext('local', 'successor', 'automation'))
    assert recovered['outcome'] == 'usable_update'
    assert tasks.read_committed_publication(task_id, HUMAN) == original
    assert recovered['coverage']['interpretation']['interpretation_ids'] == original['interpretation_ids']
    assert search(tasks.db)['members'] == []


def test_public_claim_publication_cannot_establish_task_receipt(stack, tmp_path):
    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('post-1', caption=CAPTION)])
    task_id = approved_task(tasks)
    with pytest.raises(Interrupted):
        OfflineTaskWorker(tasks.db, evidence.root, on_progress=pause_at('interpretation_prepared')).run_one(task_id, WORKER)
    saved = tasks.read(task_id, HUMAN)
    KnowledgePublications(tasks.db).publish(support_for(tasks, saved), WORKER, request_id=f'task:{task_id}',
        interpretation_ids=tuple(saved['coverage']['interpretation']['interpretation_ids']), include_synthetic=True)
    result = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert result['outcome'] == 'failure' and result['failure']['code'] == 'publication_request_conflict'
    assert result['publication_ids'] == []


@pytest.mark.parametrize('field', ['method_version', 'request_id', 'interpretation_ids', 'run_ids', 'producer', 'catalogs'])
def test_receipt_validates_exact_prepared_interpretation_lineage(stack, tmp_path, field):
    tasks, _, _, completed = discovery(stack, tmp_path)
    coverage = copy.deepcopy(completed['coverage'])
    replacements = {'method_version': 'changed-method', 'request_id': 'changed-request', 'interpretation_ids': [],
                    'run_ids': [], 'producer': {'actor_id': 'impostor', 'kind': 'automation'},
                    'catalogs': [{'catalog_id': CATALOG_ID, 'digest': 'changed-digest'}]}
    coverage['interpretation'][field] = replacements[field]
    with tasks.db.connect() as connection:
        connection.execute('UPDATE acquisition_tasks SET coverage=%s WHERE id=%s', (Jsonb(coverage), completed['task_id']))
    with pytest.raises(EvidenceError, match='publication_request_conflict'):
        tasks.read_committed_publication(completed['task_id'], HUMAN)


def test_claim_limit_is_explicit_failure_without_truncating_a_catalog_batch(stack, tmp_path, monkeypatch):
    import smi_knowledge.store as module

    real_extract = module.extract

    def too_many(caption, rules):
        return (real_extract(caption, rules)[0],) * 1001

    monkeypatch.setattr(module, 'extract', too_many)
    tasks, _, _, completed = discovery(stack, tmp_path)
    assert completed['outcome'] == 'partial_update'
    assert completed['coverage']['interpretation']['failure_code'] == 'interpretation_selection_limit'
    assert completed['coverage']['interpretation']['interpretation_ids'] == []
    with tasks.db.connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM knowledge_runs').fetchone()['n'] == 0


@pytest.mark.parametrize('phase', ['publication_prepared', 'interpretation_prepared'])
def test_source_policy_loss_remains_refusal_not_interpretation_failure(stack, tmp_path, phase):
    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('post-1', caption=CAPTION)])
    task_id = approved_task(tasks)

    def withdraw(task):
        if task['progress']['phase'] == phase:
            evidence.revoke(task['attempts'][0]['publication_support'][0]['observation_id'])

    result = OfflineTaskWorker(tasks.db, evidence.root, on_progress=withdraw).run_one(task_id, WORKER)
    assert result['outcome'] == 'failure'
    assert result['failure'] == ({'phase': 'publication', 'code': 'publication_support_unavailable'} if phase == 'interpretation_prepared'
                                 else {'phase': 'interpretation', 'code': 'knowledge_support_changed'})
    assert result['coverage']['interpretation']['status'] == ('prepared' if phase == 'interpretation_prepared' else 'pending')
    assert result['publication_ids'] == []


def test_concurrent_support_preparation_conflicts_on_changed_input_and_preserves_caller_transaction(stack, tmp_path):
    tasks, _, _, result = discovery(stack, tmp_path)
    knowledge, support = KnowledgeStore(tasks.db), support_for(tasks, result)
    with ThreadPoolExecutor(max_workers=2) as pool:
        reports = list(pool.map(lambda _: knowledge.prepare_support(support, (CATALOG_ID,), WORKER,
            request_id='explicit', include_synthetic=True), range(2)))
    assert reports[0] == reports[1]
    assert reports[0]['interpretation_ids']
    with pytest.raises(EvidenceError, match='knowledge_preparation_request_conflict'):
        knowledge.prepare_support((replace(support[0], assertion_ids=support[0].assertion_ids[:-1]),), (CATALOG_ID,), WORKER,
            request_id='explicit', include_synthetic=True)
    with pytest.raises(EvidenceError, match='knowledge_preparation_request_conflict'):
        knowledge.prepare_support(support, (CATALOG_ID,), WORKER, request_id='explicit')
    for changed_actor in (ActorContext('local', 'different-worker', 'automation'), ActorContext('local', WORKER.actor_id, 'human')):
        with pytest.raises(EvidenceError, match='knowledge_preparation_request_conflict'):
            knowledge.prepare_support(support, (CATALOG_ID,), changed_actor, request_id='explicit', include_synthetic=True)
    catalog(knowledge, 'second-catalog')
    with pytest.raises(EvidenceError, match='knowledge_preparation_request_conflict'):
        knowledge.prepare_support(support, (CATALOG_ID, 'second-catalog'), WORKER, request_id='explicit', include_synthetic=True)
    with pytest.raises(Interrupted):
        with tasks.db.connect() as connection:
            connection.commit()
            knowledge.prepare_support(support, (CATALOG_ID,), WORKER, request_id='caller-rollback', connection=connection, include_synthetic=True)
            raise Interrupted('rollback')
    with tasks.db.connect() as connection:
        assert connection.execute("SELECT count(*) AS n FROM knowledge_runs WHERE request_id='caller-rollback'").fetchone()['n'] == 0


def test_new_support_preparation_enforces_workspace_and_synthetic_boundaries(stack, tmp_path):
    tasks, _, _, completed = discovery(stack, tmp_path)
    knowledge, support = KnowledgeStore(tasks.db), support_for(tasks, completed)
    with pytest.raises(EvidenceError, match='synthetic_evidence_excluded'):
        knowledge.prepare_support(support, (CATALOG_ID,), WORKER, request_id='hidden')
    foreign = ActorContext('other', 'foreign', 'automation')
    with pytest.raises(EvidenceError):
        knowledge.prepare_support(support, (CATALOG_ID,), foreign, request_id='foreign', include_synthetic=True)
    with pytest.raises(EvidenceError, match='ingested_support_not_found'):
        KnowledgeStore(tasks.db, 'other').prepare_support(support, (), foreign, request_id='foreign-support', include_synthetic=True)


def test_real_claim_subset_does_not_depend_on_unselected_synthetic_batch_member(stack, tmp_path):
    tasks, evidence, _, completed = discovery(stack, tmp_path)
    imported = SnapshotImporter(evidence).import_snapshot(MANIFEST, HUMAN, POLICY)
    real_support = IngestedEvidence(tasks.db).select_run(imported['run_id'], HUMAN)[:1]
    synthetic_support = support_for(tasks, completed)
    knowledge = KnowledgeStore(tasks.db)
    prepared = knowledge.prepare_support(real_support + synthetic_support, (CATALOG_ID,), WORKER,
        request_id='mixed-batch', include_synthetic=True)
    all_claims = knowledge.read_interpretations(tuple(prepared['interpretation_ids']), HUMAN, include_synthetic=True)
    real_ids = tuple(c['id'] for c in all_claims if c['observation_id'] == real_support[0].observation_id)
    assert real_ids
    original = knowledge.preparation_metadata(prepared['run_ids'][0], HUMAN)
    published = KnowledgePublications(tasks.db).publish(real_support, WORKER, request_id='real-subset', interpretation_ids=real_ids)
    result = KnowledgeQueries(tasks.db).search(QueryScope(), HUMAN, request_id='real-subset')
    assert {c['id'] for c in result['interpretations']} == set(real_ids)
    evidence.revoke(synthetic_support[0].observation_id)
    claims = KnowledgePublications(tasks.db).read(published['publication_id'], HUMAN)['interpretations']
    assert all(c['state'] == 'supported' for c in claims)
    assert knowledge.preparation_metadata(prepared['run_ids'][0], HUMAN) == original
    with pytest.raises(EvidenceError, match='synthetic_evidence_excluded'):
        knowledge.read(prepared['run_ids'][0], HUMAN)


def test_concurrent_disjoint_claim_reads_purge_all_support_run_copies(stack, tmp_path):
    tasks, evidence, _, completed = discovery(stack, tmp_path)
    knowledge, support = KnowledgeStore(tasks.db), support_for(tasks, completed)
    another = knowledge.prepare_support(support, (CATALOG_ID,), WORKER, request_id='another', include_synthetic=True)
    ids = completed['coverage']['interpretation']['interpretation_ids']
    assert len(ids) > 1
    selected = ((ids[0],), (another['interpretation_ids'][-1],))
    evidence.revoke(support[0].observation_id)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(knowledge.read_interpretations, subset, HUMAN, include_synthetic=True) for subset in selected]
        results = [future.result(timeout=5) for future in futures]
    assert all(claim['state'] == 'unavailable' for result in results for claim in result)
    with tasks.db.connect() as connection:
        copies = connection.execute('SELECT value,excerpt FROM knowledge_assertions').fetchall()
        assert copies and all(c == {'value': None, 'excerpt': None} for c in copies)


def test_successor_selection_precedes_filters_and_keeps_historical_results(stack, tmp_path):
    tasks, _, _, completed = discovery(stack, tmp_path)
    knowledge, publications = KnowledgeStore(tasks.db), KnowledgePublications(tasks.db)
    support = support_for(tasks, completed)
    original = search(tasks.db, 'original', text='aprilskin-hero-cushion')
    assert len(original['members']) == 1
    new = knowledge.prepare_support(support, (CATALOG_ID,), WORKER, request_id='new-rules', include_synthetic=True)
    newer = publications.publish(support, WORKER, request_id='new-publication', interpretation_ids=tuple(new['interpretation_ids']), include_synthetic=True)
    assert len(search(tasks.db, 'newer')['members']) == 1
    assert search(tasks.db, 'newer')['manifest'][0]['publication_id'] == newer['publication_id']
    brand_only = tuple(c['id'] for c in knowledge.read_interpretations(tuple(new['interpretation_ids']), HUMAN, include_synthetic=True)
                       if c['predicate'] == 'brand_mention')
    publications.publish(support, WORKER, request_id='nonmatching-publication', interpretation_ids=brand_only, include_synthetic=True)
    assert search(tasks.db, 'nonmatching', text='aprilskin-hero-cushion')['members'] == []
    empty = catalog(knowledge, 'empty-catalog', empty=True)
    zero = knowledge.prepare_support(support, (empty.document['catalog_id'],), WORKER, request_id='zero-rules', include_synthetic=True)
    assert zero['interpretation_ids'] == [] and zero['coverage']['zero_matches'] == 1
    latest = publications.publish(support, WORKER, request_id='zero-publication', interpretation_ids=(), include_synthetic=True)
    assert search(tasks.db, 'old-claim-filter', text='aprilskin-hero-cushion')['members'] == []
    current = search(tasks.db, 'current')
    assert len(current['members']) == 1 and current['interpretations'] == []
    assert current['manifest'][0]['publication_id'] == latest['publication_id']
    assert KnowledgeQueries(tasks.db).read(original['result_id'], HUMAN, include_synthetic=True)['manifest'] == original['manifest']
    assert KnowledgeQueries(tasks.db).read(original['result_id'], HUMAN, include_synthetic=True)['interpretations'] == original['interpretations']


@pytest.mark.parametrize('change', ['revoke', 'retention', 'expiry'])
@pytest.mark.parametrize('reader', ['claims', 'publication', 'query', 'run'])
def test_support_copy_purge_tombstones_survive_retry_and_policy_restoration(stack, tmp_path, change, reader):
    tasks, evidence, _, completed = discovery(stack, tmp_path)
    knowledge, support = KnowledgeStore(tasks.db), support_for(tasks, completed)
    prepared = completed['coverage']['interpretation']
    result = search(tasks.db)
    with tasks.db.connect() as connection:
        policy = connection.execute('SELECT policy FROM source_observations WHERE id=%s', (support[0].observation_id,)).fetchone()['policy']
        amended = {**policy, **({'can_retain': False} if change == 'retention' else {'expires_at': '2000-01-01T00:00:00Z'})}
        if change != 'revoke':
            connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(amended), support[0].observation_id))
    if change == 'revoke':
        evidence.revoke(support[0].observation_id)
    if reader == 'claims':
        claims = knowledge.read_interpretations(tuple(prepared['interpretation_ids']), HUMAN, include_synthetic=True)
    elif reader == 'publication':
        claims = KnowledgePublications(tasks.db).read(completed['publication_ids'][0], HUMAN, include_synthetic=True)['interpretations']
    elif reader == 'query':
        claims = KnowledgeQueries(tasks.db).read(result['result_id'], HUMAN, include_synthetic=True)['interpretations']
    else:
        claims = knowledge.read(prepared['run_ids'][0], HUMAN, include_synthetic=True)['interpretations']
    assert all(c['state'] == 'unavailable' and 'value' not in c and 'span' not in c for c in claims)
    if change != 'retention':
        assert search(tasks.db, 'after-withdrawal')['members'] == []
    with tasks.db.connect() as connection:
        copies = connection.execute('SELECT value,excerpt,support_state FROM knowledge_assertions').fetchall()
        assert copies and all(c == {'value': None, 'excerpt': None, 'support_state': 'withdrawn'} for c in copies)
        connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(policy), support[0].observation_id))
    retry = knowledge.prepare_support(support, (CATALOG_ID,), WORKER, request_id=f'task:{completed["task_id"]}', include_synthetic=True)
    assert retry['interpretation_ids'] == prepared['interpretation_ids']
    assert all(c['state'] == 'unavailable' for c in knowledge.read_interpretations(tuple(retry['interpretation_ids']), HUMAN, include_synthetic=True))


@pytest.mark.parametrize('scenario', ['no_catalogs', 'missing_caption', 'zero_matches', 'not_retained'])
def test_no_catalog_missing_caption_zero_matches_and_no_retention_are_distinct(stack, tmp_path, scenario):
    payload = {'account': {'id': 'account'}, 'video': {'id': 'post', 'author_id': 'account', 'caption': 'ordinary words'}}
    policy = {'context_id': 'offline', 'can_process': True, 'can_retain': scenario != 'not_retained', 'can_display': True}
    tasks, campaign, evidence, _ = setup_task(stack, tmp_path, payload=payload if scenario != 'missing_caption' else None, policy=policy)
    if scenario == 'no_catalogs':
        with tasks.db.connect() as connection:
            connection.execute('DELETE FROM knowledge_catalogs WHERE catalog_id=%s', (CATALOG_ID,))
    completed = OfflineTaskWorker(tasks.db, evidence.root).run_one(submit(tasks, campaign)['task_id'], WORKER)
    prepared = completed['coverage']['interpretation']
    assert completed['outcome'] == 'usable_update'
    assert prepared['interpretation_ids'] == []
    if scenario == 'no_catalogs':
        assert prepared['status'] == 'no_catalogs' and prepared['catalogs'] == []
    else:
        assert prepared['status'] == 'prepared' and prepared['coverage'][scenario] == 1
    result = search(tasks.db)
    if scenario == 'not_retained':
        assert result['members'] == []
        # Source-only publication/read authority is distinct from retaining an index.
        publication = KnowledgePublications(tasks.db).read(completed['publication_ids'][0], HUMAN, purpose='process', include_synthetic=True)
        assert publication['members'][0]['availability'] == 'available'
        assert publication['interpretations'] == []
    else:
        assert 'caption_interpretations_not_published' in result['members'][0]['unknowns']


def test_upgrade_preserves_frozen_publications_queries_and_mixed_interpretation_reads(stack, tmp_path):
    db, evidence, _, _ = stack
    knowledge = KnowledgeStore(db)
    knowledge.migrate()
    imported = SnapshotImporter(evidence).import_snapshot(MANIFEST, HUMAN, POLICY)
    knowledge.register_catalog(CATALOG, HUMAN)
    frozen = knowledge.prepare(DATASET, CATALOG_ID, WORKER)
    original = knowledge.read(frozen['run_id'], HUMAN)
    claim = original['interpretations'][0]
    support = tuple(r for r in IngestedEvidence(db).select_run(imported['run_id'], HUMAN) if r.observation_id == claim['observation_id'])
    publication = KnowledgePublications(db).publish(support, WORKER, request_id='legacy', interpretation_ids=(claim['id'],))
    query = KnowledgeQueries(db).search(QueryScope(), HUMAN, request_id='legacy')
    with db.connect() as connection:
        connection.execute('DROP INDEX knowledge_support_run_request')
        connection.execute('ALTER TABLE knowledge_runs DROP CONSTRAINT knowledge_run_input')
        connection.execute('ALTER TABLE knowledge_runs DROP COLUMN support')
        connection.execute('ALTER TABLE knowledge_runs ALTER COLUMN dataset_id SET NOT NULL')
    knowledge.migrate()
    knowledge.migrate()
    assert knowledge.read(frozen['run_id'], HUMAN) == original
    assert KnowledgePublications(db).read(publication['publication_id'], HUMAN)['interpretations'][0]['id'] == claim['id']
    assert KnowledgeQueries(db).read(query['result_id'], HUMAN)['manifest'] == query['manifest']
    prepared = knowledge.prepare_support(support, (CATALOG_ID,), WORKER, request_id='support-after-upgrade')
    mixed = knowledge.read_interpretations((claim['id'], *prepared['interpretation_ids']), HUMAN)
    assert mixed[0]['id'] == claim['id'] and all(c['state'] == 'supported' for c in mixed)
    evidence.revoke(claim['observation_id'])
    assert KnowledgePublications(db).read(publication['publication_id'], HUMAN)['interpretations'][0]['state'] == 'unavailable'
    with db.connect() as connection:
        copies = connection.execute('SELECT value,excerpt FROM knowledge_assertions WHERE observation_id=%s', (claim['observation_id'],)).fetchall()
        assert copies and all(c == {'value': None, 'excerpt': None} for c in copies)
    assert all(c['state'] == 'unavailable' for c in knowledge.read_interpretations(tuple(c['id'] for c in mixed), HUMAN))


def test_task_http_coverage_contains_labels_and_counts_without_recovery_ids(stack, tmp_path):
    from smi_review import ReviewApp

    tasks, evidence, _, result = discovery(stack, tmp_path)
    with running(ReviewApp(tasks.db, actor_id=HUMAN.actor_id)) as url:
        status, _, body = exchange(url, path=f'/tasks/{result["task_id"]}')
        client = subprocess.run(['node', str(Path(__file__).with_name('client') / 'task-coverage.mjs'), url, result['task_id']],
                                capture_output=True, text=True, timeout=20)
        assert client.returncode == 0, client.stdout + client.stderr
        assert 'HTTP-fed task coverage labels passed EN/KO/EN' in client.stdout
    assert status == 200
    text = body.decode()
    assert 'data-i18n="task.interpretation.prepared"' in text
    assert 'data-i18n="task.interpretation.published"' in text
    assert CAPTION not in text
    assert all(i not in text for i in result['coverage']['interpretation']['interpretation_ids'])
