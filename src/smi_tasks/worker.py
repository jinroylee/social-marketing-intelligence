"""Fenced task execution composed from public ingestion/publication operations."""

from collections.abc import Callable
from contextlib import nullcontext
from functools import partial
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid
from typing import Any

from psycopg.types.json import Jsonb, set_json_loads

from smi_costs import UsageAccounting, SyntheticOperationAdapter, SyntheticResult, DeferredProviderOperationAdapter, DeferredProviderResult
from smi_ingestion.adapters import capabilities, selection
from smi_ingestion.adapters.json_fixture import JsonFixtureMapper
from smi_ingestion.adapters.keyword_fixture import ROUTE, KeywordFixtureCollector, KeywordFixtureMapper, validate_keyword_scope
from smi_ingestion.adapters.local import LocalFileCollector
from smi_ingestion.adapters.tiktok_keyword import (ROUTE as LIVE_ROUTE, LiveDiscoveryConfig,
    LiveDiscoveryUnavailable, TikTokKeywordCollector, TikTokKeywordMapper)
from smi_ingestion.adapters.registry import AdapterRegistry
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import Collector, RunLimits
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError, EvidenceStore
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.runner import IngestionRunner
from smi_ingestion.support import IngestedEvidence, SupportReference
from smi_knowledge import InterpretationFailure, KnowledgePublications, KnowledgeStore

from . import progress as task_events
from .store import AcquisitionTasks
from .plans import AcquisitionPlan
from .plans.codes import DETAIL_ROUTE
from .supplementation.policy import is_installed
from smi_ingestion.adapters.bright_data import BrightDataDetailMapper, BrightDataNicknameMapper
from .discovery import DiscoveryHistory
from .contracts import OfflineRoute, execution_configuration_digest
from .lineage import SOURCE_CAPABILITY_CHANGED
from smi_ingestion.stored_json import tolerant_loads
from .execution import TaskExecution
from .schedules.allowance import ScheduledPostAllowance


class _ObserverFailure(Exception):
    def __init__(self, cause: Exception):
        self.cause = cause


class _CostDispatchBlocked(RuntimeError):
    def __init__(self, result):
        self.result = result


class _ControlledCollector:
    """Composition of exact task authority, execution fencing and one-use cost control."""

    def __init__(self, collector, accounting, control, attempt, execution, schedule_context=None):
        self.collector, self.accounting, self.control = collector, accounting, control
        self.attempt, self.execution = attempt, execution
        self.schedule_context = schedule_context

    def collect(self, manifest, checkpoint, limits):
        # One invocation may make at most one bounded provider request, including waits.
        # The persisted checkpoint identifies that dispatch across worker recovery.
        identity = hashlib.sha256(json.dumps(checkpoint, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        live = manifest['adapter'] == LIVE_ROUTE
        if live:
            self.collector.require_available(manifest)
            self.collector.check_checkpoint(checkpoint)
            self.collector.require_due(checkpoint)
            if self.schedule_context and checkpoint.get('phase', 'start') == 'start':
                # A pending snapshot already has a paid dispatch identity. Its GET
                # recovery remains metered; only new POST work stops at this cap.
                with self.execution.transaction('scheduled_dispatch') as connection:
                    allowance = ScheduledPostAllowance(self.accounting.db, self.accounting.workspace_id).read(
                        self.schedule_context['accounting_day'], self.execution.actor, connection=connection)
                    if allowance is None or allowance['remaining'] == 0:
                        raise LiveDiscoveryUnavailable('scheduled_daily_new_post_allowance_exhausted')
        adapter_class = DeferredProviderOperationAdapter if live else SyntheticOperationAdapter
        adapter = adapter_class(self.accounting, self.control['scope_id'], max_units=self.control['max_units'])

        def call(bound):
            batch = self.collector.collect(manifest, checkpoint, RunLimits(1, limits.max_pages, limits.max_records, limits.max_bytes))
            requests = sum(item.request_attempts for item in batch.items) if batch.items else batch.request_attempts
            return DeferredProviderResult(batch) if live else SyntheticResult(batch, requests)

        result = adapter.execute(self.execution.actor, request_id=f'task:{self.execution.task_id}:{identity}', method='brightdata-keyword-http-v1' if live else 'fixture-dispatch-v1' if manifest['adapter'] == 'fixture-json' else 'keyword-dispatch-v1', call=call,
                                 task_id=self.execution.task_id, attempt_id=str(self.attempt['id']), transaction=self.execution.transaction,
                                 operation_actor=ActorContext(self.accounting.workspace_id, self.attempt['producer_id'], self.attempt['producer_kind']))
        if result['status'] != 'executed':
            raise _CostDispatchBlocked(result)
        return result['value']


def _capability_refusal(row) -> str | None:
    """Compare an intact capability pin (or the version-1 baseline) with the installed entry.

    A scope that fails its execution digest is left to the installed digest check, so a
    hand-edited scope keeps ``task_configuration_changed`` (S11-G16).
    """
    scope = dict(row['scope'])
    route = scope.get('route')
    if route in {ROUTE, LIVE_ROUTE}:
        digest = scope.pop('execution_digest', None)
        if digest != execution_configuration_digest(scope, row['limits'], row['manifest_path']):
            return None
    pinned = scope.get('capability')
    try:
        current = capabilities.entry(route)
    except EvidenceError:
        return SOURCE_CAPABILITY_CHANGED
    if pinned is None:
        expected = capabilities.BASELINE_DIGESTS.get(str(route))
    elif (not isinstance(pinned, dict) or pinned.get('registry_version') != capabilities.REGISTRY_VERSION
          or pinned.get('route') != route):
        return SOURCE_CAPABILITY_CHANGED
    else:
        expected = pinned.get('entry_digest')
    if current.digest() != expected or (route in {ROUTE, LIVE_ROUTE} and capabilities.KEYWORD_DISCOVERY not in current.operations):
        return SOURCE_CAPABILITY_CHANGED
    return None


class _PlannedCollector:
    """The runner port of the task plan: each collection call executes the next plan step."""

    def __init__(self, plan: AcquisitionPlan):
        self.plan = plan

    def collect(self, manifest, checkpoint, limits):
        return self.plan.execute_next(manifest, checkpoint, limits)


class OfflineTaskWorker:
    """Execute/resume one admitted task using configured offline capabilities or the explicitly gated live query route.

    ``on_progress`` observes source-free task snapshots after owner commits. Its
    exceptions propagate, leaving committed work recoverable. Publication commit
    notification precedes task acknowledgment. One task owns a PostgreSQL session;
    all owner mutations use its connection, so session loss fences late results.
    ``on_execution`` exposes a trusted disconnect handle. ``before_commit`` is a
    trusted source-free interruption/diagnostic port inside owner transactions.
    """

    def __init__(self, db: Database, evidence_root: Path, workspace_id: str = 'local', *,
                 collector: Collector | None = None, on_progress: Callable[[dict[str, Any]], None] | None = None,
                 on_execution: Callable[[TaskExecution], None] | None = None,
                 before_commit: Callable[[str], None] | None = None,
                 clock: Callable[[], datetime] | None = None, live_discovery: LiveDiscoveryConfig | None = None):
        self.db, self.workspace_id = db, workspace_id
        self.tasks = AcquisitionTasks(db, workspace_id)
        self.evidence = EvidenceStore(db, evidence_root)
        self.on_progress = on_progress
        self.on_execution, self.before_commit = on_execution, before_commit
        self.collector = collector
        self.live_discovery = live_discovery or LiveDiscoveryConfig()
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.history = DiscoveryHistory(db, workspace_id)
        self.costs = UsageAccounting(db, workspace_id, task_attribution=self.tasks.resolve_cost_attribution)

    def _controlled(self, collector, control, attempt, execution, scope):
        return _ControlledCollector(collector, self.costs, control, attempt, execution, scope.get('schedule')) if control else collector

    def _notify(self, execution, *, phase=None, publication_id=None):
        if self.on_progress:
            view = self.tasks.read(execution.task_id, execution.actor)
            if phase:
                view['progress'] = {'phase': phase, 'publication_id': publication_id}
            try:
                self.on_progress(view)
            except Exception as error:
                raise _ObserverFailure(error) from error

    def _checkpoint(self, execution, attempt_id, phase, coverage, *, observation_id=None,
                    support=None, failure_phase=None, failure_code=None, waiting=None, connection=None):
        progress = {'phase': phase}
        if observation_id:
            progress['observation_id'] = observation_id
        status = 'publishing' if phase in {'publication_prepared', 'interpretation_prepared'} else 'waiting' if waiting else 'ingesting'
        if waiting:
            progress.update(waiting)
        caller_connection = connection
        with nullcontext(connection) if connection is not None else execution.transaction('checkpoint') as connection:
            if support and 'interpretation' not in coverage:
                knowledge = KnowledgeStore(self.db, self.workspace_id)
                catalogs = knowledge.list_catalogs(execution.actor, connection=connection)
                coverage['interpretation'] = {
                    'status': 'pending', 'request_id': f'task:{execution.task_id}', 'method_version': knowledge.method_version,
                    'catalogs': [{'catalog_id': c['catalog_id'], 'digest': c['digest']} for c in sorted(catalogs, key=lambda c: c['catalog_id'])],
                    'run_ids': [], 'interpretation_ids': [], 'coverage': {}}
            connection.execute('UPDATE acquisition_tasks SET status=%s,progress=%s,coverage=%s,failure_phase=%s,failure_code=%s WHERE id=%s',
                               (status, Jsonb(progress), Jsonb(coverage), failure_phase, failure_code, execution.task_id))
            attempt = connection.execute('SELECT phases,recovery_count FROM acquisition_attempts WHERE id=%s', (attempt_id,)).fetchone()
            connection.execute('UPDATE acquisition_attempts SET phases=%s WHERE id=%s', (Jsonb((attempt['phases'] + [phase])[-100:]), attempt_id))
            if support is not None:
                connection.execute('UPDATE acquisition_attempts SET publication_support=%s WHERE id=%s', (Jsonb([asdict(s) for s in support]), attempt_id))
            # One event per committed effect: an observation commit by its observation, another checkpoint by its handoff.
            effect = f'{phase}:{attempt_id}:{observation_id}' if observation_id else f'{phase}:{attempt_id}:{attempt["recovery_count"]}'
            task_events.record(connection, execution.task_id, phase, effect, attempt_id=attempt_id, execution_id=execution.execution_id,
                               code=(waiting.get('code') or waiting.get('reason')) if waiting else None)
        if caller_connection is None:
            self._notify(execution)

    def _refuse_before_dispatch(self, connection, execution, row, code):
        """End a task before its next dispatch: no new attempt, run, request, cost operation or observation."""
        scope = row['scope'] if isinstance(row['scope'], dict) else {}
        # A tuple compares by equality, so a stored list or object route cannot raise here.
        discovery = scope.get('route') in (ROUTE, LIVE_ROUTE) or 'discovery' in scope or not isinstance(row['scope'], dict)
        references = scope.get('references')
        requested = 1 if discovery else len(references) if isinstance(references, list) else 0
        coverage = row['coverage'] or {'collected_observations': 0, 'ingested_observations': 0, 'published_members': 0,
                    'requested_inputs': requested, 'remaining_inputs': requested,
                    'scope': 'bounded_query_discovery' if discovery else 'bounded_requested_input', 'market_coverage': 'unknown'}
        connection.execute("UPDATE acquisition_tasks SET status='failed',outcome='failure',progress=%s,coverage=%s,failure_phase='collection',failure_code=%s,finished_at=now() WHERE id=%s",
                           (Jsonb({'phase': 'completed'}), Jsonb(coverage), code, row['id']))
        connection.execute('INSERT INTO task_completion_events(task_id,created_at) SELECT id,finished_at FROM acquisition_tasks WHERE id=%s ON CONFLICT (task_id) DO NOTHING', (row['id'],))
        task_events.record(connection, execution.task_id, 'completed', 'completed', execution_id=execution.execution_id, code=code)
        AcquisitionPlan(self.db, self.workspace_id).fail(execution.task_id, connection)
        # run_one reopens the committed terminal row after the ownership session is released.
        return {'outcome': None}

    def _finish(self, execution, attempt_id, coverage, *, outcome, failure_phase=None, failure_code=None, publication_id=None):
        with execution.transaction('completion') as connection:
            if outcome == 'failure':
                AcquisitionPlan(self.db, self.workspace_id).fail(execution.task_id, connection)
            self.history.complete(execution.task_id, execution.actor, outcome=outcome,
                failure={'phase': failure_phase, 'code': failure_code} if failure_code else None,
                publication_id=publication_id, coverage=coverage, connection=connection)
            connection.execute("UPDATE acquisition_tasks SET status=%s,outcome=%s,progress=%s,coverage=%s,failure_phase=%s,failure_code=%s,finished_at=now() WHERE id=%s",
                               ('failed' if outcome == 'failure' else 'completed', outcome, Jsonb({'phase': 'completed'}), Jsonb(coverage), failure_phase, failure_code, execution.task_id))
            phases = connection.execute('SELECT phases FROM acquisition_attempts WHERE id=%s', (attempt_id,)).fetchone()['phases']
            connection.execute('UPDATE acquisition_attempts SET finished_at=now(),phases=%s WHERE id=%s', (Jsonb((phases + ['completed'])[-100:]), attempt_id))
            connection.execute('INSERT INTO task_completion_events(task_id,created_at) SELECT id,finished_at FROM acquisition_tasks WHERE id=%s ON CONFLICT (task_id) DO NOTHING', (execution.task_id,))
            task_events.record(connection, execution.task_id, 'completed', 'completed', attempt_id=attempt_id,
                               execution_id=execution.execution_id, code=failure_code)
        self._notify(execution)

    @staticmethod
    def _coverage(report, requested_inputs, discovery=False, live=False):
        coverage = {'collected_observations': report['observations'], 'ingested_observations': report['applied'],
                'published_members': 0, 'quarantined_observations': report['quarantined'],
                'requested_inputs': requested_inputs,
                'remaining_inputs': max(0, requested_inputs - report['observations']) + report['quarantined'] + report['pending'],
                'input_coverage': report['coverage'], 'scope': 'bounded_requested_input', 'market_coverage': 'unknown',
                'requests_used': report['requests_used'], 'bytes_used': report['bytes_used'], 'issues': report['issues'],
                'unresolved': report['unresolved'], 'missing_fields': report['missing_fields']}
        if live:
            results = report.get('source_results', [])
            selected = sum(r.get('eligible_records', 0) for r in results)
            admitted = min(report['applied'], selected)
            coverage.update(returned_records=sum(r.get('returned_records', 0) for r in results) if all(r['returned_records_known'] for r in results) and (results or report['coverage'] == 'complete_for_requested_input') else None,
                selection_eligible_records=selected, eligible_records=admitted, admitted_records=admitted,
                failed_records=sum(r.get('returned_records', 0) for r in results if r['mapping_status'] == 'quarantined'),
                published_records=0, unchanged_records=0,
                source_missing_fields=sorted({field for r in results for field in r['unavailable_fields']}))
        if discovery:
            coverage.update(scope='bounded_query_discovery',
                            remaining_inputs=report['quarantined'] + report['pending'] + int(report['coverage'] != 'complete_for_requested_input'),
                            latest_captured_at=report['latest_captured_at'],
                            unassessable_records=sum(issue['code'] == 'discovery_selection_unassessable' for issue in report['issues']))
        return coverage

    def run_one(self, task_id: str, actor: ActorContext) -> dict[str, Any]:
        """Resume the same attempt/run/support, or reopen a terminal outcome.

        Admission authority and scope remain those saved on the task. Recovery
        records its actual actor and never grants a new attempt or broader scope.
        """
        actor.require_workspace(self.workspace_id)
        if actor.kind != 'automation':
            raise EvidenceError('task_worker_authority_required')
        task_id = str(uuid.UUID(task_id))

        def before_commit(phase):
            if self.before_commit:
                try:
                    self.before_commit(phase)
                except Exception as error:
                    raise _ObserverFailure(error) from error

        try:
            with TaskExecution(self.db, self.workspace_id, task_id, actor, before_commit=before_commit) as execution:
                if not execution.acquired or execution.terminal:
                    return self.tasks.read(task_id, actor)
                if self.on_execution:
                    self.on_execution(execution)
                result = self._run_one(execution)
        except _ObserverFailure as error:
            raise error.cause
        # Waiting/recoverable reads must observe the released ownership session.
        return self.tasks.read(task_id, actor) if result['outcome'] is None else result

    def _run_one(self, execution):
        task_id, actor = execution.task_id, execution.actor
        with execution.transaction('attempt') as connection:
            # Only this cursor decodes tolerantly; an unreadable stored scope ends the task, not the worker.
            cursor = connection.cursor()
            set_json_loads(tolerant_loads, cursor)
            row = cursor.execute('SELECT * FROM acquisition_tasks WHERE id=%s AND workspace_id=%s FOR UPDATE', (task_id, self.workspace_id)).fetchone()
            cursor.close()
            if row['outcome'] is not None:
                return self.tasks.read(task_id, actor)
            if not isinstance(row['scope'], dict) or not isinstance(row['scope'].get('route'), str):
                return self._refuse_before_dispatch(connection, execution, row, 'task_configuration_changed')
            if row['origin'] not in {'campaign', 'assistant', 'schedule'} or row['scope']['route'] not in {'fixture-json', ROUTE, LIVE_ROUTE}:
                raise EvidenceError('unsupported_task_origin_or_route')
            if row['status'] == 'queued':
                refusal = _capability_refusal(row)
                if refusal:
                    return self._refuse_before_dispatch(connection, execution, row, refusal)
                run_id = self.evidence.start_run(Path(row['manifest_path']), row['manifest_hash'], row['scope']['route'], RunLimits(**row['limits']), connection=connection, workspace_id=self.workspace_id)
                attempt_id = str(uuid.uuid4())
                attempt = connection.execute('INSERT INTO acquisition_attempts(id,task_id,number,run_id,producer_id,producer_kind) VALUES (%s,%s,1,%s,%s,%s) RETURNING *',
                                             (attempt_id, task_id, run_id, actor.actor_id, actor.kind)).fetchone()
                connection.execute("UPDATE acquisition_tasks SET status='collecting',progress=%s WHERE id=%s", (Jsonb({'phase': 'collecting'}), task_id))
                task_events.record(connection, task_id, 'collecting', f'collecting:{attempt_id}', attempt_id=attempt_id,
                                   execution_id=execution.execution_id)
            else:
                attempt = connection.execute('SELECT * FROM acquisition_attempts WHERE task_id=%s ORDER BY number DESC LIMIT 1', (task_id,)).fetchone()
                if attempt is None:
                    raise EvidenceError('task_execution_incomplete')
                attempt_id, run_id = str(attempt['id']), str(attempt['run_id'])
                resumed_by = (attempt['resumed_by'] + [{'actor_id': actor.actor_id, 'kind': actor.kind}])[-20:]
                connection.execute('UPDATE acquisition_attempts SET resumed_by=%s,recovery_count=recovery_count+1 WHERE id=%s',
                                   (Jsonb(resumed_by), attempt_id))
                task_events.record(connection, task_id, 'resumed', f'resumed:{attempt_id}:{attempt["recovery_count"] + 1}',
                                   attempt_id=attempt_id, execution_id=execution.execution_id)
        live = row['scope']['route'] == LIVE_ROUTE
        discovery = row['scope']['route'] in {ROUTE, LIVE_ROUTE}
        requested_inputs = 1 if discovery else len(row['scope']['references'])
        phase = 'collection'
        coverage = row['coverage'] or {'collected_observations': 0, 'ingested_observations': 0, 'published_members': 0,
                                       'requested_inputs': requested_inputs, 'remaining_inputs': requested_inputs,
                                       'scope': 'bounded_query_discovery' if discovery else 'bounded_requested_input', 'market_coverage': 'unknown'}
        failed_phase, code = row['failure_phase'], row['failure_code']
        plan = None
        try:
            OfflineRoute(Path(row['manifest_path']), row['scope']['route_version'], RunLimits(**row['limits'])).validate()
            control = self.costs.route_control(row['scope']['route'], actor)
            if discovery:
                scope = dict(row['scope'])
                digest = scope.pop('execution_digest', None)
                if digest != execution_configuration_digest(scope, row['limits'], row['manifest_path']):
                    raise EvidenceError('task_configuration_changed')
                if live and row['origin'] == 'schedule':
                    authority = {key: scope[key] for key in ('route', 'route_version', 'manifest_hash', 'discovery_context')}
                    for key in ('discovery_policy', 'supplementation_policy'):
                        if key in scope:
                            authority[key] = scope[key]
                    recorded = scope['schedule'].get('route_authority') or {}
                    # Authority activated before S11 records no pin or policy (legacy rule, S11-G10/G11).
                    for key in ('capability', 'selection_policy'):
                        if key in scope and key in recorded:
                            authority[key] = scope[key]
                    authority.update(limits=row['limits'], manifest_path=row['manifest_path'])
                    if row['scope_version'] != 'schedule-live-v1' or scope['schedule'].get('route_authority') != authority:
                        raise EvidenceError('live_schedule_authority_required')
                validate_keyword_scope(scope['discovery'])
                base_collector = TikTokKeywordCollector(scope['discovery'], self.live_discovery, cost_configured=control is not None, clock=self.clock,
                    selection=scope.get('selection_policy')) if live else self.collector or KeywordFixtureCollector(scope['discovery'], scope['route_version'],
                    scope.get('selection_policy'))
                mapper = TikTokKeywordMapper() if live else KeywordFixtureMapper()
                collector = self._controlled(base_collector, control, attempt, execution, row['scope'])
                plan = AcquisitionPlan(self.db, self.workspace_id, primary=collector, evidence=self.evidence, costs=self.costs,
                    config=self.live_discovery, clock=self.clock, inspect=lambda: runner.inspect(run_id))
                collector = _PlannedCollector(plan)
                with execution.transaction('discovery_decision') as connection:
                    decision = self.history.decide(task_id, row['scope'], row['limits'], f'{scope['route']}:{mapper.version}',
                        actor, now=self.clock(), connection=connection)
                    plan.prepare(execution, attempt, now=self.clock(), connection=connection)
                if decision == 'skip':
                    coverage.update(collected_observations=0, ingested_observations=0, published_members=0,
                        remaining_inputs=0, requests_used=0, bytes_used=0, retrieval_skipped=True)
                    with execution.transaction('discovery_skipped') as connection:
                        self.evidence.advance(run_id, {}, complete=True, connection=connection)
                        self.evidence.finish(run_id, 'completed', connection=connection)
                    self._finish(execution, attempt_id, coverage, outcome='no_usable_update')
                    return self.tasks.read(task_id, actor)
            else:
                mapper = JsonFixtureMapper()
                collector = self._controlled(self.collector or LocalFileCollector('fixture-json'), control, attempt, execution, row['scope'])
            registry = AdapterRegistry()
            if live and row['scope'].get('supplementation_policy') and row['scope'].get('profile_supplement'):
                registry.register('brightdata-tiktok-profile', collector, BrightDataNicknameMapper())
                policy = row['scope']['supplementation_policy']
                if policy['route'] == DETAIL_ROUTE and is_installed(policy['version'], policy['field'], policy['route']):
                    registry.register(DETAIL_ROUTE, collector, BrightDataDetailMapper())
            registry.register(row['scope']['route'], collector, mapper)
            runner = IngestionRunner(self.evidence, CanonicalWriter(self.db), registry)
            publications = KnowledgePublications(self.db, self.workspace_id)
            phase = 'publication'
            with execution.transaction('publication_recovery') as connection:
                published = self.tasks.read_committed_publication(task_id, actor, connection=connection)
            if not published:
                if attempt['publication_support'] is None:
                    phase = 'collection'
                    with Path(row['manifest_path']).open('rb') as source:
                        raw = source.read(1_048_577)
                    if hashlib.sha256(raw).hexdigest() != row['manifest_hash']:
                        raise EvidenceError('input_changed')
                    _, _, manifest = OfflineRoute(Path(row['manifest_path']), row['scope']['route_version'], RunLimits(**row['limits'])).snapshot()
                    if manifest['adapter'] != row['scope']['route']:
                        raise EvidenceError('unsupported_task_route')

                    def committed(commit_phase, observation_id):
                        counts = self._coverage(runner.inspect(run_id), requested_inputs, discovery, live)
                        self._checkpoint(execution, attempt_id, commit_phase, counts, observation_id=observation_id)

                    admission = partial(ScheduledPostAllowance(self.db, self.workspace_id).admit, row['scope']['schedule']['occurrence_id']) if row['origin'] == 'schedule' else None
                    try:
                        report = runner.resume(run_id, on_commit=committed, transaction=execution.transaction, admission=admission,
                            policy_version=row['scope'].get('discovery_policy', {}).get('processing_revision', 'canonical-v1'))
                    except OSError:
                        # A failed save of the detail response stops only that step; the broad evidence still publishes.
                        if plan is None or not plan.evidence_not_saved():
                            raise
                        report = runner.inspect(run_id)
                    phase = 'ingestion'
                    coverage = self._coverage(report, requested_inputs, discovery, live)
                    if report['waiting']:
                        self._checkpoint(execution, attempt_id, 'waiting', coverage, waiting=report['waiting'])
                        return self.tasks.read(task_id, actor)
                    if discovery and row['scope'].get('selection_policy') is not None and (report['issues'] or report['status'] != 'completed'):
                        # A run that stopped at a limit or failed records its not-collected candidates (S11-HG1).
                        limited = any(issue['code'] in {'record_limit_reached', 'request_limit_reached'} for issue in report['issues'])
                        with execution.transaction('selection_omissions') as connection:
                            self.evidence.close_selection(run_id, selection.NOT_COLLECTED_RUN_LIMIT if limited
                                                          else selection.NOT_COLLECTED_RUN_FAILED, connection=connection)
                    failed_phase = code = None
                    if plan and plan.complete(report) == 'source_failure':
                        failed_phase, code = 'collection', 'supplementary_source_failure'
                    if report['issues'] or report['status'] != 'completed':
                        code = report['issues'][0]['code'] if report['issues'] else 'incomplete_input'
                        failed_phase = 'collection' if code.startswith('provider_snapshot_') else 'ingestion' if report['quarantined'] or code == 'processing_not_permitted' else 'collection'
                    support = IngestedEvidence(self.db, self.workspace_id).select_run(run_id, actor, include_synthetic=True)
                    phase = 'publication'
                    with execution.transaction('selection') as connection:
                        if discovery:
                            self.history.record_support(task_id, support, actor, connection=connection)
                        new_support = publications.unpublished(support, actor, include_synthetic=True, connection=connection)
                        coverage.update(eligible_members=len(support), unchanged_members=len(support) - len(new_support),
                                        ineligible_observations=report['applied'] - len(support), unpublished_members=len(new_support))
                        if live:
                            coverage.update(eligible_records=len(support), admitted_records=len(support),
                                            unchanged_records=len(support) - len(new_support))
                        support = new_support
                        self._checkpoint(execution, attempt_id, 'publication_prepared', coverage, support=support,
                                         failure_phase=failed_phase, failure_code=code, connection=connection)
                    self._notify(execution)
                else:
                    phase = 'publication'
                    support = tuple(SupportReference(s['observation_id'], s['derivation_id'], tuple(s['assertion_ids']), tuple(s['metric_ids'])) for s in attempt['publication_support'])
                if not support:
                    self._finish(execution, attempt_id, coverage, outcome='failure' if code else 'no_usable_update', failure_phase=failed_phase, failure_code=code)
                    return self.tasks.read(task_id, actor)
                if 'interpretation' not in coverage:
                    # Interrupted tasks from before support preparation can acquire
                    # their first interpretation frontier, never replace one.
                    self._checkpoint(execution, attempt_id, 'publication_prepared', coverage, support=support,
                                     failure_phase=failed_phase, failure_code=code)
                interpretation = coverage['interpretation']
                if interpretation['status'] == 'pending':
                    phase = 'interpretation'
                    knowledge = KnowledgeStore(self.db, self.workspace_id)
                    if interpretation['method_version'] != knowledge.method_version:
                        raise EvidenceError('knowledge_preparation_method_changed')
                    with execution.transaction('interpretation') as connection:
                        try:
                            prepared = knowledge.prepare_support(support, tuple(c['catalog_id'] for c in interpretation['catalogs']),
                                actor, request_id=interpretation['request_id'], include_synthetic=True, connection=connection)
                        except InterpretationFailure as error:
                            prepared = {'status': 'interpretation_failed', 'failure_code': error.code,
                                        'coverage': {'members': len(support), 'failed_catalogs': len(interpretation['catalogs'])}}
                        committed_interpretation = {**interpretation, **prepared,
                            'producer': {'actor_id': actor.actor_id, 'kind': actor.kind}}
                        committed_coverage = {**coverage, 'interpretation': committed_interpretation}
                        if committed_interpretation['status'] == 'interpretation_failed' and code is None:
                            failed_phase, code = 'interpretation', committed_interpretation['failure_code']
                        self._checkpoint(execution, attempt_id, 'interpretation_prepared', committed_coverage,
                                         failure_phase=failed_phase, failure_code=code, connection=connection)
                    coverage, interpretation = committed_coverage, committed_interpretation
                    self._notify(execution)
                producer = ActorContext(self.workspace_id, interpretation['producer']['actor_id'], interpretation['producer']['kind'])
                phase = 'publication'
                with execution.transaction('publication') as connection:
                    published = publications.publish(support, producer, request_id=f'task:{task_id}',
                        interpretation_ids=tuple(interpretation['interpretation_ids']), include_synthetic=True, connection=connection)
                    if published['status'] != 'published':
                        raise EvidenceError('publication_request_conflict')
                    # This task-owned receipt shares the actual publication commit;
                    # a public caller choosing the request text cannot create it.
                    connection.execute('INSERT INTO acquisition_task_publications(task_id,publication_id) VALUES (%s,%s)',
                                       (task_id, published['publication_id']))
                    task_events.record(connection, task_id, 'publication_committed', f'publication_committed:{published["publication_id"]}',
                                       attempt_id=attempt_id, execution_id=execution.execution_id, publication_id=published['publication_id'])
                self._notify(execution, phase='publication_committed', publication_id=published['publication_id'])
                coverage['published_members'] = len(support)
                if live:
                    coverage['published_records'] = len(support)
            else:
                coverage['published_members'] = published['coverage']['members']
            if live:
                coverage['published_records'] = coverage['published_members']
            coverage['unpublished_members'] = 0
            self._finish(execution, attempt_id, coverage, outcome='partial_update' if code else 'usable_update',
                         failure_phase=failed_phase, failure_code=code, publication_id=published['publication_id'])
        except LiveDiscoveryUnavailable as unavailable:
            self._checkpoint(execution, attempt_id, 'waiting', coverage, waiting={'reason': str(unavailable), 'resumable': True,
                **({'retry_not_before': unavailable.retry_not_before} if unavailable.retry_not_before else {})})
        except _CostDispatchBlocked as blocked:
            result = blocked.result
            coverage = self._coverage(runner.inspect(run_id), requested_inputs, discovery, live)
            self._checkpoint(execution, attempt_id, 'waiting', coverage,
                             waiting={'reason': result['reason'], 'operation_id': result['operation_id'],
                                      'resumable': result['status'] == 'refused', 'allowance': result['allowance']})
        except (EvidenceError, OSError, ValueError, KeyError, TypeError) as error:
            code = error.code if isinstance(error, EvidenceError) else 'offline_input_unavailable'
            if discovery and row['scope'].get('selection_policy') is not None:
                # A failure the worker raises after the run started also closes the selection (S11-HG1).
                with execution.transaction('selection_omissions') as connection:
                    self.evidence.close_selection(run_id, selection.NOT_COLLECTED_RUN_FAILED, connection=connection)
            self._finish(execution, attempt_id, coverage, outcome='failure', failure_phase=phase, failure_code=code)
        return self.tasks.read(task_id, actor)
