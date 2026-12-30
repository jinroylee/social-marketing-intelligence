"""Controlled reference run of the literal retrieval in a disposable schema; no external provider I/O."""

from __future__ import annotations

import argparse
import cProfile
import io
import pstats
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceStore
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.retrieval.candidates import LiteralCandidates, OVERLAP_SQL
from smi_ingestion.support import SupportReference
from smi_knowledge import Catalog, KnowledgePublications, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.queries import derive_scope

# This shared fixture uses public ingestion/canonical/publication operations only.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
from support.retrieval import RetrievalFixture

ALTERNATIVE_SQL = (
    'WITH requested AS (SELECT * FROM jsonb_to_recordset(%s) AS x(position int,observation_id uuid,derivation_id uuid,assertion_ids uuid[],metric_ids uuid[])) '
    'SELECT DISTINCT t.row_id AS id FROM benchmark_postings t JOIN requested x ON x.derivation_id=t.derivation_id '
    "WHERE t.term=ANY(%s::text[]) AND ((t.kind='field' AND t.row_id=ANY(x.assertion_ids)) OR (t.kind='metric' AND t.row_id=ANY(x.metric_ids)))"
)


def posting_hits(connection, document, terms):
    return {str(row['id']) for row in connection.execute(ALTERNATIVE_SQL, (Jsonb(document), terms)).fetchall()}


def summary(samples):
    values = sorted(s['seconds'] for s in samples)
    return {'samples': len(values), 'p50_seconds': statistics.median(values),
            'p95_seconds': values[math.ceil(len(values) * .95) - 1], 'max_seconds': max(values),
            'errors': sum(s['error'] is not None for s in samples),
            'max_inspections': max(s.get('inspections', 0) for s in samples),
            'selected_counts': sorted({s.get('selected', 0) for s in samples})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--samples', type=int, default=20)
    parser.add_argument('--warmups', type=int, default=5)
    args = parser.parse_args()
    if args.samples < 20 or args.warmups < 5:
        parser.error('reference run requires at least 20 fresh samples and 5 warmups')
    dsn = os.environ.get('SMI_TEST_DATABASE_URL', 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi')
    schema = 'benchmark_' + uuid.uuid4().hex
    report = {'started_at': datetime.now(timezone.utc).isoformat(), 'fixture': {'published_posts': 1000, 'publications': 200},
              'hardware': {'platform': platform.platform(), 'cpu_count': os.cpu_count(), 'machine': platform.machine(), 'cpu_brand': subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'], capture_output=True, text=True, check=False).stdout.strip() if sys.platform == 'darwin' else platform.processor(), 'load': list(os.getloadavg())},
              'budget_p95_seconds': 2.0, 'timing': 'complete fresh KnowledgeQueries.search including materialization, saved manifest, reopening and commit',
              'excluded': ['fixture construction', 'model/provider I/O'], 'cold_definition': 'first observation after fixture build; OS/database caches not flushed',
              'samples': {}, 'cold': {}, 'warmups': {}, 'errors': []}
    original = LiteralCandidates._term_hits
    actor, producer = ActorContext('local', 'benchmark-human', 'human'), ActorContext('local', 'benchmark-worker', 'automation')
    with psycopg.connect(dsn) as connection:
        connection.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    try:
        db = Database(dsn, schema)
        db.migrate()
        evidence = EvidenceStore(db, None)
        fixture = RetrievalFixture(db, evidence, actor, producer)
        knowledge = KnowledgeStore(db)
        knowledge.register_catalog(Catalog.from_document({'catalog_id': 'benchmark', 'version': 'v1',
            'brands': [{'id': 'aster', 'name': 'Aster', 'aliases': ['Aster', '별']}], 'products': [], 'topics': []}), actor)
        contexts = (knowledge.catalog_context('benchmark', actor),)
        old, _, _ = fixture.batch(['한국화장품 스킨케어 common', 'ヒーロークッション common', 'oldlatinrare skincare common', 'Aster common', 'common baseline'],
                                  account='old-relevant', catalog_ids=('benchmark',))
        for batch in range(1, 200):
            captured = None if batch % 17 == 0 else datetime(2099, 1, 1, tzinfo=timezone.utc) if batch % 19 == 0 else datetime(2026, 10, 1, tzinfo=timezone.utc)
            fixture.batch(['common unrelated'] * 5, account='prolific' if batch <= 30 else f'account-{batch}', captured_at=captured)
            if batch % 50 == 0:
                print(f'fixture publications={batch + 1}', flush=True)
        withdrawn = fixture.posts[-1]
        evidence.revoke(withdrawn.id)
        unpublished, _, _ = fixture.batch(['notpublishedunique'] * 5, account='unpublished', publish=False)
        with db.connect() as connection:
            connection.execute('CREATE TABLE benchmark_postings(term text NOT NULL,row_id uuid NOT NULL,derivation_id uuid NOT NULL,kind text NOT NULL,PRIMARY KEY(term,kind,row_id))')
            for table, kind in (('field_assertions', 'field'), ('metric_observations', 'metric')):
                connection.execute(f'INSERT INTO benchmark_postings SELECT unnest(retrieval_terms),id,derivation_id,%s FROM {table}', (kind,))
            for table in ('benchmark_postings', 'field_assertions', 'metric_observations', 'source_observations', 'knowledge_publications', 'knowledge_publication_support', 'knowledge_assertions'):
                connection.execute(f'ANALYZE {table}')
            report['database'] = {'version': connection.execute('SELECT version() AS v').fetchone()['v'],
                'settings': {setting: connection.execute('SHOW ' + setting).fetchone()[setting] for setting in ('shared_buffers', 'effective_cache_size', 'work_mem', 'random_page_cost', 'effective_io_concurrency', 'jit')},
                'sessions': connection.execute('SELECT count(*) AS n FROM pg_stat_activity WHERE datname=current_database()').fetchone()['n']}
            report['index_sizes_bytes'] = {'gin': sum(connection.execute('SELECT pg_relation_size(%s::regclass) AS n', (name,)).fetchone()['n'] for name in ('field_retrieval_terms', 'metric_retrieval_terms')),
                'postings_table_and_indexes': connection.execute("SELECT pg_total_relation_size('benchmark_postings') AS n").fetchone()['n']}
            report['index_sizes_bytes']['gin_term_arrays'] = sum(connection.execute(f'SELECT coalesce(sum(pg_column_size(retrieval_terms)),0) AS n FROM {table}').fetchone()['n'] for table in ('field_assertions', 'metric_observations'))
            report['index_sizes_bytes']['gin_arrays_plus_indexes'] = report['index_sizes_bytes']['gin'] + report['index_sizes_bytes']['gin_term_arrays']
            candidates = fixture.publications.eligibility_window(actor, frontier=200, after=[201, -1], limit=2500, include_synthetic=False, connection=connection)
            document = [{'position': i, **asdict(SupportReference(c['observation_id'], c['derivation_id'], tuple(c['assertion_ids']), tuple(c['metric_ids'])))} for i, c in enumerate(candidates)]
            report['plans'] = {}
            for name, statement, params in (('gin', OVERLAP_SQL, (Jsonb(document), ['w:oldlatinrare'], ['w:oldlatinrare'])),
                                           ('postings', ALTERNATIVE_SQL, (Jsonb(document), ['w:oldlatinrare']))):
                report['plans'][name] = connection.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) ' + statement, params).fetchone()['QUERY PLAN']
        query = KnowledgeQueries(db)
        scopes = {name: derive_scope(question=question, catalog_contexts=contexts, controls=QueryScope(limit=20)) for name, question in (
            ('old_ko', '한국화장품'), ('old_ja', 'ヒーロークッション'), ('old_latin', 'oldlatinrare'), ('common', 'common'),
            ('exact_target', 'Aster'), ('no_match', 'absentunfindable'), ('unpublished_negative', 'notpublishedunique'))}
        scopes['withdrawn_negative'] = QueryScope(text='post-999', limit=20)
        scopes['prolific_accounts'] = QueryScope(logical_terms=('oldlatinrare',), selection_mode='accounts', limit=20)
        scopes['unknown_dates'] = QueryScope(logical_terms=('common',), captured_from='2026-09-01T00:00:00+00:00', limit=20)
        forbidden = {withdrawn.id, *(o.id for o in unpublished)}
        expected = {'old_ko': old[0].id, 'old_ja': old[1].id, 'old_latin': old[2].id, 'exact_target': old[3].id}
        counter = 0
        def sample(name, backend, request_id=None):
            nonlocal counter
            counter += 1
            LiteralCandidates._term_hits = staticmethod(original if backend == 'gin' else posting_hits)
            started = time.perf_counter()
            record = {'error': None}
            try:
                result = query.search(scopes[name], actor, request_id=request_id or f'benchmark:{name}:{backend}:{counter}')
                elapsed = time.perf_counter() - started
                ids = [m['observation_id'] for m in result['manifest']]
                assert not forbidden.intersection(ids)
                if name in expected:
                    assert ids == [expected[name]], (name, ids)
                if name in {'no_match', 'unpublished_negative', 'withdrawn_negative'}:
                    assert not ids
                if name == 'common':
                    assert len(ids) == 20
                if name == 'prolific_accounts':
                    projected = query.account_support(result, actor)
                    accounts = [m['account_keys'][0]['native_id'] for m in projected['members']]
                    assert accounts[0] == 'old-relevant' and accounts.count('prolific') <= 3
                if name == 'unknown_dates':
                    assert all(m['captured_at'] is not None for m in result['members'])
                work = result['coverage']['metadata_inspections'] + result['coverage']['candidate_inspections']
                assert work <= scopes[name].scan_bound
                record.update(seconds=elapsed, selected=len(ids), inspections=work, observations=ids, coverage=result['coverage'])
            except Exception as error:
                record.update(seconds=time.perf_counter() - started, error=type(error).__name__ + ':' + str(error))
                report['errors'].append({'category': name, 'backend': backend, **record})
            return record
        for name in scopes:
            report['cold'][name] = {backend: sample(name, backend) for backend in ('gin', 'postings')}
            report['warmups'][name] = {backend: [] for backend in ('gin', 'postings')}
            report['samples'][name] = {backend: [] for backend in ('gin', 'postings')}
            for number in range(args.warmups + args.samples):
                for backend in (('gin', 'postings') if number % 2 == 0 else ('postings', 'gin')):
                    record = sample(name, backend)
                    report['warmups' if number < args.warmups else 'samples'][name][backend].append(record)
            # Same semantics must produce exactly the same pinned order.
            assert report['samples'][name]['gin'][0].get('observations') == report['samples'][name]['postings'][0].get('observations')
            print(name, {backend: summary(records) for backend, records in report['samples'][name].items()}, flush=True)
            args.output.write_text(json.dumps(report, indent=2))
        # End-to-end inherited callers use this same full fixture, outside timings.
        from smi_assistant import KnowledgeAssistant
        from smi_campaigns import Brief, CampaignStore, Criterion

        LiteralCandidates._term_hits = staticmethod(original)
        assistant = KnowledgeAssistant(db)
        assistant.migrate()
        answer = assistant.ask('Which oldlatinrare accounts?', actor, request_id='reference-human-question')
        assert [m['observation_id'] for m in answer['knowledge_query']['manifest']] == [old[2].id]
        campaign_store = CampaignStore(db)
        campaign_store.migrate()
        campaign = campaign_store.start(Brief('benchmark', 'aster', (), 'oldlatinrare skincare', 'unspecified', ('test',),
            (Criterion('brand', 'Aster mention', 'brand_mention', 'aster', False),)), actor, request_id='reference-campaign')
        comparison = campaign_store.prepare_current_comparison(campaign['campaign_id'], campaign['brief_id'], producer, request_id='reference-comparison')
        view = campaign_store.read_comparison(comparison['comparison_id'], actor)
        assert 'old-relevant' in {candidate['account_key']['native_id'] for candidate in view['candidates']}
        assert len(view['knowledge_query']['manifest']) <= 100
        report['inherited_callers'] = {'question_observations': [m['observation_id'] for m in answer['knowledge_query']['manifest']],
            'question_scope': answer['knowledge_query']['scope'], 'comparison_accounts': len(view['candidates']),
            'comparison_old_account_included': True, 'comparison_retrieval': view['knowledge_query']['coverage']}
        profile = cProfile.Profile()
        phase_times = {}
        patches = [(KnowledgeStore, 'retrieval_candidates'), (KnowledgePublications, 'eligibility_window'),
                   (KnowledgePublications, 'read_members'), (KnowledgeQueries, 'read')]
        saved = []
        def trace_phase(function, label):
            def traced(*arguments, **keywords):
                start = time.perf_counter()
                try:
                    return function(*arguments, **keywords)
                finally:
                    stats = phase_times.setdefault(label, {'seconds': 0, 'calls': 0})
                    stats['seconds'] += time.perf_counter() - start
                    stats['calls'] += 1
            return traced
        for owner, name in patches:
            function = getattr(owner, name)
            saved.append((owner, name, function))
            setattr(owner, name, trace_phase(function, owner.__name__ + '.' + name))
        try:
            profile.runcall(sample, 'common', 'gin')
        finally:
            for owner, name, function in saved:
                setattr(owner, name, function)
        stream = io.StringIO()
        pstats.Stats(profile, stream=stream).strip_dirs().sort_stats('cumulative').print_stats(25)
        report['profile'] = {'category': 'common fresh request; separate profiled diagnostic, inclusive nested phase times',
                             'phases': phase_times, 'stats': stream.getvalue()}
        first_retry = sample('old_latin', 'gin', request_id='retry-only')
        report['retry_cache'] = {'first': first_retry, 'retries': [sample('old_latin', 'gin', request_id='retry-only') for _ in range(10)]}
        report['summary'] = {name: {backend: summary(records) for backend, records in samples.items()} for name, samples in report['samples'].items()}
        report['passed'] = not report['errors'] and all(value['gin']['p95_seconds'] <= 2.0 for value in report['summary'].values())
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        args.output.write_text(json.dumps(report, indent=2))
        return 0 if report['passed'] else 1
    finally:
        LiteralCandidates._term_hits = staticmethod(original)
        with psycopg.connect(dsn) as connection:
            connection.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))


if __name__ == '__main__':
    raise SystemExit(main())
