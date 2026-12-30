"""Finite acquisition plans: one approved broad step and at most one detail step over installed routes."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable
from contextlib import nullcontext
from dataclasses import asdict, dataclass, fields, replace
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any
import uuid

from psycopg import Connection

from smi_costs import DeferredProviderOperationAdapter, DeferredProviderResult, UsageAccounting
from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.bright_data import (BrightDataDetailCollector, BrightDataDetailMapper, BrightDataNicknameMapper,
                                                   BrightDataProfileFieldCollector, metric_key)
from smi_ingestion.adapters.keyword_fixture import validate_keyword_scope
from smi_ingestion.adapters.local import parse_time
from smi_ingestion.adapters.tiktok_keyword import ROUTE as LIVE_ROUTE, LiveDiscoveryConfig, usable_credential
from smi_ingestion.contracts import CollectedBatch, Collector, NormalizedBatch, ObservationDraft, RawObservation, RunLimits
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError, EvidenceStore, policy_allows, policy_from_json
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import marked_cursor
from smi_ingestion.support import IngestedEvidence, SupportReference
from smi_knowledge import KnowledgePublications, KnowledgeQueries, QueryScope

from ..contracts import OfflineRoute
from ..discovery import DiscoveryHistory, DiscoveryPolicy, SelectionPolicy
from ..runnable import LIVE_DISCOVERY_CREDENTIALS_REQUIRED
from ..supplementation import policy as detail_policy
from ..supplementation.policy import ProfileSupplement, SupplementationPolicy
from . import codes, store

__all__ = ['AcquisitionPlan']

EARLIER_TASKS = 100
FOLLOWERS = 'brightdata.followers.v1'
POST_METRICS = frozenset({'brightdata.play_count.v1', 'brightdata.digg_count.v1', 'brightdata.comment_count.v1', 'brightdata.share_count.v1',
                          'brightdata.collect_count.v1'})
_STEP_KEYS = frozenset({'kind', 'route', 'query', 'subject_ids', 'published_from', 'published_before', 'field', 'target', 'limits'})
_LIMIT_KEYS = ('max_requests', 'max_pages', 'max_records', 'max_bytes')
# The cost method of the one request of a detail step: of a nickname, and of the kinds `profile_metrics` and `post_history`.
_NICKNAME_METHOD, _DETAIL_METHOD = 'brightdata-profile-nickname-http-v1', 'brightdata-tiktok-detail-http-v1'


@dataclass
class _Comparison:
    """The retained support of the field from each route, compared by exact identity."""

    avoidance: dict[str, Any]
    matched: list[dict[str, Any]]
    denied: bool
    age: str | None


@dataclass
class _Checked:
    """The result of the support checks of the detail step. ``reason`` is null when no check stops the step."""

    reason: str | None
    comparison: _Comparison
    references: tuple[SupportReference, ...]


def _field_support(policy: dict[str, Any], requested: int, batch: NormalizedBatch) -> dict[str, Any]:
    """Count what one detail response gave: the field support of the mapped ``batch`` for the names of the pinned ``policy``.

    ``requested`` is the record bound of the step. An empty batch is the empty list of a source: each
    count is 0. The counts hold no source value and no source identity.
    """
    found = Counter((metric.definition, 'observed') for metric in batch.metrics)
    found.update((field.field, field.state) for field in batch.fields)
    names = detail_policy.requested_names(policy['version'], policy['field'])
    records = len({field.subject for field in batch.fields} | {metric.subject for metric in batch.metrics})
    reasons = Counter(candidate.reason for candidate in batch.unresolved)
    return {'requested': requested, 'returned': records + len(batch.unresolved), 'records': records,
            'fields': [{'name': name, **{state: found[name, state] + found[f'metric:{metric_key(name)}', state] for state in codes.FIELD_STATES}}
                       for name in names],
            'unresolved': [{'reason': reason, 'count': reasons[reason]} for reason in codes.UNRESOLVED_REASONS if reasons[reason]],
            'unsupported': list(capabilities.entry(policy['route']).unavailable_fields)}


def _field_state(support: dict[str, Any]) -> str:
    """The state of the step: only the metric names decide it, or the one name of a nickname.

    One observed count is enough for ``observed``. No row and no returned key give ``not_returned``.
    """
    deciding = [item for item in support['fields'] if metric_key(item['name'])] or support['fields']
    if any(item['observed'] for item in deciding):
        return 'observed'
    return 'not_returned' if not support['returned'] or any(item['not_returned'] for item in deciding) else 'unavailable'


def _selection_keys(checkpoint: dict[str, Any]) -> dict[str, Any]:
    """The broad selection and its frontier, kept at the top of each later run checkpoint.

    The run checkpoint readers find the selection there. A checkpoint without a selection carries nothing, so
    an unpinned run keeps its checkpoint serialization.
    """
    if 'selection' not in checkpoint:
        return {}
    return {key: checkpoint[key] for key in ('selection', 'phase', 'position') if key in checkpoint}


def _documents(references: Iterable[SupportReference]) -> list[dict[str, Any]]:
    return [{**asdict(r), 'assertion_ids': list(r.assertion_ids), 'metric_ids': list(r.metric_ids)} for r in references]


def _references(documents: Iterable[dict[str, Any]]) -> tuple[SupportReference, ...]:
    return tuple(SupportReference(d['observation_id'], d['derivation_id'], tuple(d['assertion_ids']), tuple(d['metric_ids'])) for d in documents)


def _identity(fact: dict[str, Any]) -> tuple[str, str, str, str]:
    """The exact identity of the subject of an assertion or a metric."""
    return fact['platform'], fact['namespace'], fact['kind'], fact['native_id']


def _permitted(manifest: dict[str, Any]) -> bool:
    policy = policy_from_json(manifest['policy'])
    return policy_allows(policy, 'process') and policy_allows(policy, 'retain')


def _broad_result(report: dict[str, Any], complete: bool) -> tuple[str, str]:
    """The terminal state and reason of the broad step from the run report.

    A limit of the run that comes after a complete broad input does not stop the broad step.
    """
    issues = [issue['code'] for issue in report['issues']]
    failed = report['quarantined'] or report['pending'] or any(code not in codes.RUN_LIMIT_CODES for code in issues)
    if complete and not failed:
        return 'completed', 'broad_sample_collected'
    if limit := _limit(report):
        return 'stopped', limit
    return 'stopped', codes.PROCESSING_NOT_PERMITTED if codes.PROCESSING_NOT_PERMITTED in issues else 'broad_source_failure'


def _limit(report: dict[str, Any]) -> str | None:
    return next((issue['code'] for issue in report['issues'] if issue['code'] in codes.RUN_LIMIT_CODES), None)


class AcquisitionPlan:
    """Prepare, execute and read the finite plan of one keyword task.

    ``migrate``, ``read`` and ``check_steps`` need only the database. The worker also binds the broad collector, the evidence
    store, the cost owner, the live configuration, the clock and ``inspect`` (the committed report of the run); ``prepare``
    then binds the fenced execution. Each write joins ``TaskExecution.transaction``, and no collector I/O runs inside one.
    A saved ``selected`` state gives the scope of a step and never the permission to dispatch.
    """

    def __init__(self, db: Database, workspace_id: str = 'local', *, primary: Collector | None = None, evidence: EvidenceStore | None = None,
                 costs: UsageAccounting | None = None, config: LiveDiscoveryConfig | None = None,
                 clock: Callable[[], datetime] | None = None, inspect: Callable[[], dict[str, Any]] | None = None):
        self.db, self.workspace_id = db, workspace_id
        self.support = IngestedEvidence(db, workspace_id)
        self.publications = KnowledgePublications(db, workspace_id)
        self.costs = costs or UsageAccounting(db, workspace_id)
        self.config = config or LiveDiscoveryConfig()
        self._primary, self._evidence, self._clock, self._inspect = primary, evidence, clock, inspect
        self._execution: Any = None
        self._attempt: dict[str, Any] = {}
        self._scope: dict[str, Any] = {}

    def migrate(self) -> None:
        """Create the plan tables after the task tables. A second call changes nothing."""
        store.migrate(self.db)

    # --- Prepare ---

    def prepare(self, execution: Any, attempt: dict[str, Any], *, now: datetime, connection: Connection[Any]) -> dict[str, Any] | None:
        """Write the plan of the task one time and return it; a later call returns the saved plan.

        Call it on the transaction that records the discovery decision. The steps come only from the approved scope. An
        unfinished task with an older nickname fill document gets that document as its detail step. An attempt that has prepared
        publication support gets no plan, and the result is null. ``now`` is the clock of the capture ages when the
        composition gave none.
        """
        self._execution, self._attempt = execution, attempt
        if self._clock is None:
            self._clock = lambda: now
        rows = self._rows(connection)
        self._scope = rows.task['scope']
        if rows.plan is None:
            if attempt.get('publication_support') is not None:
                return None
            store.insert_plan(connection, self.workspace_id, execution.task_id, self._scope, execution.actor,
                              self._new_steps(rows, connection))
        return self.read(execution.task_id, execution.actor, connection=connection)

    def _rows(self, connection: Connection[Any]) -> store.Rows:
        rows = store.load(connection, self.workspace_id, self._execution.task_id)
        if rows is None:
            raise EvidenceError('acquisition_task_not_found')
        return rows

    def _new_steps(self, rows: store.Rows, connection: Connection[Any]) -> list[dict[str, Any]]:
        scope, limits = self._scope, rows.task['limits']
        history = DiscoveryHistory(self.db, self.workspace_id).recorded_decision(self._execution.task_id, self._execution.actor, connection=connection)
        skipped = history[1] if history and history[0] == 'skip' else None
        control = self.costs.route_control(scope['route'], self._execution.actor)
        bounds = {'basis': codes.TASK_LIMIT, 'requests': limits['max_requests'], 'pages': limits['max_pages'], 'records': limits['max_records'],
                  'bytes': limits['max_bytes'], 'charge_units': None, 'charge_basis': None}
        blank = {'stop_class': None, 'source_outcome': None, 'avoidance': None, 'support': store.EMPTY_SUPPORT, 'operation_id': None}
        broad = {**blank, 'number': 1, 'kind': codes.BROAD, 'route': scope['route'], 'purpose': codes.STEP_PURPOSES[codes.BROAD], 'field': None,
                 'target': None, 'estimate': store.estimate(codes.BROAD), 'state': 'selected', 'reason': 'approved_scope',
                 'bounds': {**bounds, **self._charge(control)}}
        if skipped:
            broad.update(state='stopped', reason=skipped, stop_class=codes.stop_class(skipped))
        broad['decisions'] = [(broad['state'], broad['reason'], None)]
        policy = scope.get('supplementation_policy')
        if scope['route'] != LIVE_ROUTE or not policy:
            return [broad]
        detail = {**blank, 'number': 2, 'kind': codes.DETAIL, 'route': policy['route'], 'purpose': codes.STEP_PURPOSES[codes.DETAIL],
                  'field': policy['field'], 'target': scope.get('profile_supplement'), 'estimate': store.estimate(codes.DETAIL, policy),
                  'state': 'planned', 'reason': None, 'bounds': bounds}
        recorded_at = None
        if skipped:
            detail.update(state='stopped', reason='broad_step_not_executed',
                          stop_class=codes.stop_class('broad_step_not_executed', broad_reason=skipped))
        elif rows.task['has_document']:
            if self._broad_input_complete():
                profile = self._profile_observations()
                collected = [r for r in self._collected(connection) if r.observation_id not in profile]
                broad.update(state='completed', reason='broad_sample_collected',
                             support={**store.EMPTY_SUPPORT, 'collected': _documents(collected)},
                             decisions=[('selected', 'approved_scope', None), ('completed', 'broad_sample_collected', None)])
            recorded_at = self._import(rows.task['supplementation'], detail)
        elif not detail['target']:
            detail.update(state='stopped', reason='profile_target_not_approved', stop_class=codes.stop_class('profile_target_not_approved'))
        detail['decisions'] = [(detail['state'], detail['reason'], recorded_at)]
        return [broad, detail]

    @staticmethod
    def _import(document: Any, detail: dict[str, Any]) -> datetime | None:
        """Put the saved nickname fill document in the detail step and return its decision time.

        A document that is not readable gives a stopped step: the task then makes no profile request.
        """
        detail['bounds'] = None
        # The read takes the decision from the state; a damaged saved decision still makes the document not readable here.
        intact = isinstance(document, dict) and document.get('decision') in (None, *codes.DECISIONS)
        saved = store.legacy_step(document) if intact else None
        if saved is None or not store.is_readable(saved) or saved['decided_at'] is None or saved['estimate'] is None:
            detail.update(state='stopped', reason='source_support_unavailable', stop_class=codes.stop_class('source_support_unavailable'))
            return None
        detail.update({key: saved[key] for key in ('state', 'reason', 'stop_class', 'source_outcome', 'estimate', 'support', 'operation_id')})
        return datetime.fromisoformat(saved['decided_at'])

    @staticmethod
    def _charge(control: dict[str, Any] | None) -> dict[str, Any]:
        return {'charge_units': str(control['max_units']), 'charge_basis': codes.CHARGE_BASIS} if control else {'charge_units': None, 'charge_basis': None}

    # --- Execute ---

    def execute_next(self, manifest: dict[str, Any], checkpoint: dict[str, Any], limits: RunLimits) -> CollectedBatch:
        """Make one collection call of the first step that is not terminal.

        The runner calls this as the collector of the task. After the canonical commit of the broad evidence, the next call
        closes the broad step and decides the detail step. A plan or a broad step that is not readable raises
        ``incomplete_input`` before a request; a detail step that is not readable stops with no request.
        """
        if self._primary is None:
            raise EvidenceError('acquisition_plan_collector_required')
        with self.db.connect() as connection:
            rows = self._rows(connection)
        if not store.plan_is_readable(rows) or 1 not in rows.steps or not store.is_readable(store.step_view(rows, 1)):
            raise EvidenceError('incomplete_input')
        detail = rows.steps.get(2)
        # A damaged stored checkpoint can be text: it is not in the phase `select`, and the primary collector refuses it.
        if isinstance(checkpoint, dict) and checkpoint.get('supplementation_phase') == 'select':
            return self._execute_detail(manifest, checkpoint, limits)
        batch = self._primary.collect(manifest, checkpoint, limits)
        if not batch.complete or detail is None or detail['state'] in codes.TERMINAL_STATES:
            return batch
        # A reply with no record ends the input of the run here: the detail step has no broad evidence to use.
        return replace(batch, complete=not batch.items, next_checkpoint={
            'primary': batch.next_checkpoint, 'supplementation_phase': 'select', **_selection_keys(batch.next_checkpoint)})

    def _execute_detail(self, manifest: dict[str, Any], checkpoint: dict[str, Any], limits: RunLimits) -> CollectedBatch:
        """Decide the detail step and append at most one request of its route to the original run."""
        finished = CollectedBatch((), checkpoint, True)
        rows, checked = self._close_broad(manifest)
        if 2 not in rows.steps:
            return finished
        step = store.step_view(rows, 2)
        if not store.is_readable(step):
            self._stop('source_support_unavailable')
            return finished
        if step['state'] in codes.TERMINAL_STATES:
            return finished
        if step['state'] == 'planned':
            if checked is None:
                self._stop('primary_source_failure')
                return finished
            if not self._select(checked, step['estimate'], limits, self._remaining_records(rows)):
                return finished
        permission = self._permission(manifest)
        return self._dispatch(manifest, checkpoint, limits, *permission) if permission else finished

    @property
    def _policy(self) -> dict[str, Any]:
        policy: dict[str, Any] = self._scope['supplementation_policy']
        return policy

    def _remaining_records(self, rows: store.Rows) -> int:
        """The records that the task limit leaves in the run. The limits of one call hold one record and not this number."""
        if self._evidence is None:
            raise EvidenceError('acquisition_plan_run_required')
        return int(rows.task['limits']['max_records'] - self._evidence.run(str(self._attempt['run_id']))['records_used'])

    def _close_broad(self, manifest: dict[str, Any]) -> tuple[store.Rows, _Checked | None]:
        """Save the result of the broad step and, for a planned detail step after a completed one, check its support."""
        with self.db.connect() as connection:
            rows = self._rows(connection)
        is_open = rows.steps[1]['state'] not in codes.TERMINAL_STATES
        if not is_open and (2 not in rows.steps or rows.steps[2]['state'] != 'planned' or rows.steps[1]['state'] == 'stopped'):
            return rows, None
        report = self._report() if is_open else None
        with self._execution.transaction('plan_selection') as connection:
            references = self.support.select_run(str(self._attempt['run_id']), self._execution.actor, connection=connection)
            if report is not None:
                self._finish_broad(connection, rows, report, True)
                rows = self._rows(connection)
            planned = 2 in rows.steps and rows.steps[2]['state'] == 'planned' and rows.steps[1]['state'] == 'completed'
            return rows, self._check_support(connection, manifest, references, recheck=False) if planned else None

    def _report(self) -> dict[str, Any]:
        if self._inspect is None:
            raise EvidenceError('acquisition_plan_run_required')
        return self._inspect()

    def _select(self, checked: _Checked, estimate: dict[str, Any], limits: RunLimits, remaining: int) -> bool:
        """Make the checks after the support checks and save the state that they give; return whether the step is selected.

        The saved record bound is one number for the request, the commitment and the charge, also after another worker.
        """
        reason, control, comparison = checked.reason, None, checked.comparison
        if reason in ('field_already_supported', 'unchanged_evidence'):
            estimate = {**estimate, 'marginal': 0}
        if reason is None and not self._installed():
            reason = 'capability_unavailable'
        if reason is None:
            estimate = {**estimate, 'marginal': estimate['expected']}
            if estimate['expected'] < max(estimate['minimum'], 1):
                reason = 'insufficient_information_value'
        reason = reason or self._gate()
        if reason is None:
            control = self._shared_control()
            reason = None if control else 'shared_cost_configuration_required'
        support = {**store.EMPTY_SUPPORT, 'matched': comparison.matched}
        if reason:
            self._stop(reason, age=comparison.age, estimate=estimate, avoidance=comparison.avoidance, support=support)
            return False
        records = min(detail_policy.KIND_RECORDS[self._policy['field']], remaining)
        with self._execution.transaction('plan_decision') as connection:
            store.move(connection, self._rows(connection), 2, 'selected', 'valuable_missing_field', estimate=estimate,
                       avoidance=comparison.avoidance, support={**support, 'basis': _documents(checked.references)},
                       bounds={'basis': codes.REMAINING, 'requests': min(1, limits.max_requests), 'pages': min(1, limits.max_pages),
                               'records': records, 'bytes': limits.max_bytes, 'charge_units': str(records), 'charge_basis': codes.CHARGE_BASIS})
        return True

    def _permission(self, manifest: dict[str, Any]) -> tuple[dict[str, Any], int] | None:
        """Read the support, the installed kinds, the runtime gates and the cost binding again before a dispatch; a refusal stops the step.

        A request that has a dispatch record continues to the cost admission, which gives its unknown result and sends nothing.
        Return the cost binding and the saved record bound. An imported step has no bounds; its nickname request has one record.
        """
        with self._execution.transaction('plan_permission') as connection:
            step = store.step_view(self._rows(connection), 2)
            checked = self._check_support(connection, manifest, _references(step['support']['basis']), recheck=True)
        if checked.reason:
            changes: dict[str, Any] = {'support': {**step['support'], 'matched': checked.comparison.matched}, 'avoidance': checked.comparison.avoidance}
            if checked.reason == 'field_already_supported':
                changes['estimate'] = {**step['estimate'], 'marginal': 0}
            self._stop(checked.reason, age=checked.comparison.age, **changes)
            return None
        if not self._installed() and not self._was_dispatched():
            self._stop('capability_unavailable')
            return None
        if reason := self._gate():
            self._stop(reason)
            return None
        control = self._shared_control()
        if control is None:
            self._stop('shared_cost_configuration_required')
            return None
        return control, step['bounds']['records'] if step['bounds'] else 1

    def _installed(self) -> bool:
        policy = self._policy
        return detail_policy.is_installed(policy['version'], policy['field'], policy['route'])

    def _was_dispatched(self) -> bool:
        """Whether the detail request of this task has a dispatch record. A refused admission is no dispatch."""
        method = _NICKNAME_METHOD if self._policy['field'] == codes.FIELD else _DETAIL_METHOD
        found = self.costs.task_operations(self._execution.task_id, self._execution.actor)['operations']
        return any(item['method'] == method and item['admission'] and item['admission']['state'] != 'refused' for item in found)

    def _dispatch(self, manifest: dict[str, Any], checkpoint: dict[str, Any], limits: RunLimits, control: dict[str, Any],
                  records: int) -> CollectedBatch:
        """Send the one request of the step with its cost admission. The commitment is the saved record bound in units."""
        execution, attempt = self._execution, self._attempt
        policy, target, token = self._policy, self._scope['profile_supplement'], self._token() or ''
        collector: BrightDataProfileFieldCollector | BrightDataDetailCollector
        if policy['field'] == codes.FIELD:
            operation, method = 'profile', _NICKNAME_METHOD
            collector = BrightDataProfileFieldCollector(target, token, clock=self._now)
        else:
            operation, method = 'detail', _DETAIL_METHOD
            collector = BrightDataDetailCollector(target, policy['field'], records, token, clock=self._now,
                                                  names=detail_policy.requested_names(policy['version'], policy['field']))
        # The checkpoint identifies the one paid request of the step across each recovery.
        identity = hashlib.sha256(json.dumps(checkpoint, sort_keys=True).encode()).hexdigest()
        result = DeferredProviderOperationAdapter(self.costs, control['scope_id'], max_units=str(records)).execute(
            execution.actor, request_id=f'task:{execution.task_id}:{operation}:{identity}', method=method,
            call=lambda bound: DeferredProviderResult(collector.collect(manifest, {}, limits)),
            task_id=execution.task_id, attempt_id=str(attempt['id']), transaction=execution.transaction,
            operation_actor=ActorContext(self.workspace_id, attempt['producer_id'], attempt['producer_kind']))
        if result['status'] != 'executed':
            self._stop(result['reason'], operation_id=result['operation_id'])
            return CollectedBatch((), checkpoint, True)
        batch: CollectedBatch = replace(result['value'], next_checkpoint={**result['value'].next_checkpoint, **_selection_keys(checkpoint)})
        if not batch.items:
            outcome = batch.next_checkpoint['profile_result']
            if outcome == codes.NO_ROWS_RETURNED:
                self._no_rows(records, result['operation_id'])
            else:
                self._stop('source_failure', source_outcome=outcome, operation_id=result['operation_id'])
            return batch
        with execution.transaction('plan_decision') as connection:
            store.move(connection, self._rows(connection), 2, 'returned', 'awaiting_mapping', operation_id=result['operation_id'],
                       **self._mapped(batch.items[0], records))
        return batch

    def _no_rows(self, records: int, operation_id: str) -> None:
        """Complete the step for an empty list: the source gave no row, and no observation is saved."""
        with self._execution.transaction('plan_decision') as connection:
            store.move(connection, self._rows(connection), 2, 'completed', 'field_still_unknown', operation_id=operation_id,
                       **self._measured(NormalizedBatch((), (), ()), records))

    def _now(self) -> datetime:
        return self._clock() if self._clock is not None else datetime.now(UTC)

    def _token(self) -> str | None:
        return self.config.profile_api_key if self.config.profile_api_key is not None else self.config.api_key

    def _measured(self, batch: NormalizedBatch, records: int) -> dict[str, Any]:
        support = _field_support(self._policy, records, batch)
        return {'field_state': _field_state(support), 'field_support': support}

    def _mapped(self, draft: ObservationDraft, records: int) -> dict[str, Any]:
        """The field state and the field support that the mapper of the route gives for this response, or nothing when it refuses it."""
        mapper = BrightDataNicknameMapper() if self._policy['field'] == codes.FIELD else BrightDataDetailMapper()
        observation = RawObservation('', str(self._attempt['run_id']), draft.source_item_key, draft.adapter_id, draft.provider_id,
                                     draft.format_version, draft.reference, draft.media_type, draft.captured_at, draft.source_as_of,
                                     self._now(), draft.policy, draft.synthetic, '', None, draft.coverage)
        try:
            return self._measured(mapper.normalize(observation, draft.payload), records)
        except (EvidenceError, ValueError, KeyError):
            return {}

    def _gate(self) -> str | None:
        reason = self.config.unavailable_reason()
        if reason is None and self.config.profile_supplementation_authorized is not True:
            reason = 'profile_supplementation_authorization_required'
        if reason is None and self._policy['field'] != codes.FIELD and not usable_credential(self._token()):
            reason = LIVE_DISCOVERY_CREDENTIALS_REQUIRED
        return reason

    def _shared_control(self) -> dict[str, Any] | None:
        """The cost binding of the route of the policy when it has the scope of the broad route, else null."""
        control = self.costs.route_control(self._policy['route'], self._execution.actor)
        primary = self.costs.route_control(self._scope['route'], self._execution.actor)
        return control if control and primary and control['scope_id'] == primary['scope_id'] else None

    def _stop(self, reason: str, *, age: str | None = None, source_outcome: str | None = None, **changes: Any) -> None:
        """Stop the detail step. The class comes first: a reason with no class raises before a transaction starts."""
        stop_class = codes.stop_class(reason, age=age, source_outcome=source_outcome)
        with self._execution.transaction('plan_decision') as connection:
            store.move(connection, self._rows(connection), 2, 'stopped', reason, stop_class=stop_class, source_outcome=source_outcome, **changes)

    # --- Compare the retained support ---

    def _knowledge(self, connection: Connection[Any]) -> dict[str, Any]:
        """The bounded literal search for the native ID. A text match selects candidates; the identity check comes later."""
        return KnowledgeQueries(self.db, self.workspace_id).search(
            QueryScope(text=self._scope['profile_supplement']['native_id']), self._execution.actor, purpose='process',
            request_id=f'profile-field:{self._execution.task_id}:{self._execution.execution_id}', connection=connection)

    def _read(self, references: Iterable[SupportReference], connection: Connection[Any]) -> list[dict[str, Any]]:
        """Read exact references in calls of at most 100 with one derivation of each observation."""
        members: list[dict[str, Any]] = []
        waiting = list(dict.fromkeys(references))
        while waiting:
            batch: dict[str, SupportReference] = {}
            for reference in waiting:
                if len(batch) < store.MAX_REFERENCES:
                    batch.setdefault(reference.observation_id, reference)
            members.extend(self.support.read(tuple(batch.values()), self._execution.actor, purpose='process', connection=connection))
            waiting = [reference for reference in waiting if batch.get(reference.observation_id) != reference]
        return members

    def _supports_field(self, member: dict[str, Any]) -> bool:
        """Whether a readable member holds the evidence of the kind for the exact approved identity, by exact text comparison.

        A nickname needs the observed nickname, and ``profile_metrics`` the follower count of the account. ``post_history``
        needs one post with this observed author and at least one of the five post metrics.
        """
        if member['availability'] != 'available':
            return False
        kind = self._policy['field']
        account = ('tiktok', codes.NAMESPACE, 'account', self._scope['profile_supplement']['native_id'])
        if kind == codes.FIELD:
            return any((_identity(a), a['field'], a['state']) == (account, codes.FIELD, 'observed') for a in member['assertions'])
        if kind == detail_policy.PROFILE_METRICS:
            return any((_identity(m), m['definition']) == (account, FOLLOWERS) for m in member['metrics'])
        author = dict(zip(('platform', 'namespace', 'kind', 'native_id'), account, strict=True))
        posts = {_identity(a) for a in member['assertions'] if (a['field'], a['state'], a['value']) == ('author_account', 'observed', author)}
        return any(m['definition'] in POST_METRICS and _identity(m) in posts and _identity(m)[:3] == ('tiktok', codes.NAMESPACE, 'content')
                   for m in member['metrics'])

    def _in_other_namespace(self, member: dict[str, Any]) -> bool:
        native_id = self._scope['profile_supplement']['native_id']
        return member['availability'] == 'available' and any(
            (e['platform'], e['kind'], e['native_id']) == ('tiktok', 'account', native_id) and e['namespace'] != codes.NAMESPACE
            for e in member['assertions'] + member['metrics'])

    def _earlier(self, connection: Connection[Any]) -> tuple[list[tuple[bool, dict[str, Any]]], bool]:
        """The support of the 100 newest earlier tasks with this native ID, each with whether its task finished, and whether more exist.

        The prepared support of a finished task also shows a derivation that is no longer current.
        """
        with marked_cursor(connection) as cursor:
            found = cursor.execute(
                'SELECT a.run_id,a.publication_support,t.outcome IS NOT NULL AND EXISTS(SELECT 1 FROM acquisition_task_publications p '
                'WHERE p.task_id=t.id) AS finished FROM acquisition_tasks t JOIN acquisition_attempts a ON a.task_id=t.id '
                "WHERE t.workspace_id=%s AND t.id<>%s AND t.scope->'profile_supplement'->>'native_id'=%s "
                'ORDER BY t.submitted_at DESC,t.id DESC LIMIT %s',
                (self.workspace_id, self._execution.task_id, self._scope['profile_supplement']['native_id'], EARLIER_TASKS + 1)).fetchall()
        members: list[tuple[bool, dict[str, Any]]] = []
        for task in found[:EARLIER_TASKS]:
            references = self.support.select_run(str(task['run_id']), self._execution.actor, connection=connection)
            if task['finished']:
                references += _references(store.readable_references(task['publication_support']) or [])
            members.extend((task['finished'], member) for member in self._read(references, connection))
        return members, len(found) > EARLIER_TASKS

    def _superseded_publications(self, coverage: dict[str, Any], connection: Connection[Any]) -> list[dict[str, Any]]:
        """The published members that the search left out because their derivation is not current."""
        if not coverage['superseded_members']:
            return []
        frontier = coverage['publication_frontier']
        window = self.publications.eligibility_window(self._execution.actor, frontier=frontier, after=[frontier + 1, -1],
                                                      limit=max(1, coverage['scan_bound'] // 2), include_synthetic=False, connection=connection)
        return [m for m in self._read(_references(c for c in window if c['newest']), connection) if m['support_status'] != 'current']

    def _compare(self, members: list[dict[str, Any]], knowledge: list[dict[str, Any]], earlier: list[tuple[bool, dict[str, Any]]],
                 superseded: list[dict[str, Any]]) -> _Comparison:
        """Compare the members of this run, the search and the earlier tasks. No comparison writes a row."""
        found = {m['observation_id'] for m in knowledge}
        retained = knowledge + superseded + [m for finished, m in earlier if finished or m['observation_id'] in found]
        denied = {m['observation_id'] for m in knowledge + [m for _, m in earlier] if m['availability'] != 'available'}
        unfinished = {m['observation_id'] for finished, m in earlier
                      if not finished and m['observation_id'] not in found and self._supports_field(m)}
        matches = {m['observation_id']: m for m in retained + members if m['support_status'] == 'current' and self._supports_field(m)}
        replaced = {m['observation_id'] for m in retained if m['support_status'] != 'current' and self._supports_field(m)}
        other = {m['observation_id'] for m in retained if self._in_other_namespace(m)}
        age = self._age(m['captured_at'] for m in matches.values()) if matches else None
        reason = ('support_withdrawn' if denied else codes.AGE_REASONS[age] if age else 'support_superseded' if replaced
                  else 'namespace_differs' if other else 'no_support')
        ordered = [matches[key] for key in sorted(matches)][:store.MAX_REFERENCES]
        return _Comparison({'matched': len(matches), 'other_namespace': len(other), 'unavailable': len(denied | unfinished),
                            'superseded': len(replaced), 'reusable': reason == 'fresh_support', 'reason': reason},
                           [{'observation_id': m['observation_id'], 'derivation_id': m['derivation_id'],
                             'assertion_ids': list(m['assertion_ids']), 'metric_ids': list(m['metric_ids'])} for m in ordered], bool(denied), age)

    def _age(self, captures: Iterable[str | None]) -> str:
        """``fresh`` when one capture is fresh, else ``stale`` when one is stale, else ``unknown``."""
        now, maximum = self._now(), self._scope['supplementation_policy']['max_capture_age_seconds']
        ages = [(now - datetime.fromisoformat(value)).total_seconds() for value in captures if value]
        known = [age for age in ages if age >= 0]
        return 'fresh' if any(age <= maximum for age in known) else 'stale' if known else 'unknown'

    def _check_support(self, connection: Connection[Any], manifest: dict[str, Any] | None, references: tuple[SupportReference, ...], *,
                       recheck: bool) -> _Checked:
        """The checks of the detail step that read support, in the order of the contract. The first failure is the reason.

        A ``recheck`` before a dispatch uses the saved basis of the step and does not judge again whether the broad evidence
        is new or how many earlier tasks exist.
        """
        members = self._read(references, connection)
        knowledge = self._knowledge(connection)
        coverage = knowledge['coverage']
        earlier, more = self._earlier(connection)
        comparison = self._compare(members, knowledge['members'], earlier, self._superseded_publications(coverage, connection))
        handle = self._scope['profile_supplement']['profile_url'].split('@')[1]
        native_id = self._scope['profile_supplement']['native_id']
        denied = any(m['availability'] != 'available' for m in members) or bool(members and not (manifest and _permitted(manifest)))
        discovered = any((a['kind'], a['namespace'], a['native_id'], a['field'], a['state'], a['value'])
                         == ('account', 'brightdata:tiktok-posts', native_id, 'handle', 'observed', handle)
                         for m in members if m['availability'] == 'available' for a in m['assertions'])
        reason = None
        if comparison.denied or denied:
            reason = 'source_support_unavailable'
        elif not discovered:
            reason = 'approved_profile_not_discovered'
        elif comparison.matched:
            reason = 'field_already_supported'
        elif coverage['process_denied_members'] or coverage['unavailable_members'] > coverage['superseded_members']:
            reason = 'knowledge_support_unavailable'
        elif coverage['publication_limit_reached'] or coverage['result_limit_reached']:
            reason = 'knowledge_scan_limit'
        elif not recheck and not self.publications.unpublished(references, self._execution.actor, connection=connection):
            reason = 'unchanged_evidence'
        elif not recheck and more:
            reason = 'prior_support_scan_limit'
        return _Checked(reason, comparison, references)

    # --- Complete ---

    def _broad_input_complete(self) -> bool:
        if self._evidence is None:
            return False
        run = self._evidence.run(str(self._attempt['run_id']))
        checkpoint = run['checkpoint']
        return bool(run['input_complete']) or isinstance(checkpoint, dict) and checkpoint.get('supplementation_phase') == 'select'

    def _profile_observations(self) -> set[str]:
        """The observations of the run that the detail step saved. Only the adapter name is read."""
        lineage = self.support.run_lineage(str(self._attempt['run_id']), self._execution.actor, include_synthetic=True)
        return {o['observation_id'] for o in lineage['observations'] if o['source']['adapter'] in codes.DETAIL_ROUTES}

    def _collected(self, connection: Connection[Any]) -> tuple[SupportReference, ...]:
        """The exact applied references of the run."""
        return self.support.select_run(str(self._attempt['run_id']), self._execution.actor, include_synthetic=True, connection=connection)

    def _finish_broad(self, connection: Connection[Any], rows: store.Rows, report: dict[str, Any], complete: bool) -> None:
        """Close an open broad step. The detail step has not run, so the broad step collected each reference of the run."""
        state, reason = _broad_result(report, complete)
        store.move(connection, rows, 1, state, reason, stop_class=codes.stop_class(reason) if state == 'stopped' else None,
                   support={**store.EMPTY_SUPPORT, 'collected': _documents(self._collected(connection))})

    def complete(self, report: dict[str, Any]) -> str | None:
        """Close each step that is not terminal after a run that does not wait; return the reason of the detail step.

        A second call changes nothing and returns the same reason.
        """
        complete = self._broad_input_complete()
        profile = self._profile_observations() if self._scope.get('supplementation_policy') else set()
        with self._execution.transaction('plan_result') as connection:
            rows = self._rows(connection)
            if rows.plan is None:
                return None
            if 1 in rows.steps:
                self._finish_broad(connection, rows, report, complete)
            if 2 in rows.steps and rows.steps[2]['state'] not in codes.TERMINAL_STATES:
                rows = self._rows(connection)
                if rows.steps[2]['state'] == 'returned':
                    self._finish_returned(connection, rows, profile)
                else:
                    self._finish_open_detail(connection, rows, report)
            rows = self._rows(connection)
        return rows.steps[2]['reason'] if 2 in rows.steps else None

    def _finish_open_detail(self, connection: Connection[Any], rows: store.Rows, report: dict[str, Any]) -> None:
        """Stop a detail step that has no response: a run limit, a failed broad step or a broad reply with no record."""
        reason, changes, age = _limit(report), {}, None
        broad = rows.steps.get(1, {}).get('state')
        if reason is None and rows.steps[2]['state'] == 'planned' and broad == 'completed' and not report['issues']:
            references = self.support.select_run(str(self._attempt['run_id']), self._execution.actor, connection=connection)
            if not references:
                checked = self._check_support(connection, None, references, recheck=False)
                reason, age, changes = checked.reason, checked.comparison.age, {'avoidance': checked.comparison.avoidance}
        reason = reason or 'primary_source_failure'
        store.move(connection, rows, 2, 'stopped', reason, stop_class=codes.stop_class(reason, age=age), **changes)

    def _finish_returned(self, connection: Connection[Any], rows: store.Rows, profile: set[str]) -> None:
        """Record what the saved response gave. The present availability of the observation does not change the result."""
        step = rows.steps[2]
        references = tuple(r for r in self._collected(connection) if r.observation_id in profile)
        field_state, reason, outcome = step['field_state'], None, None
        if not profile:
            reason, outcome = 'source_failure', 'evidence_not_saved'
        elif not references:
            reason, outcome = 'source_failure', 'response_not_eligible'
        elif field_state is None and step['bounds'] is None:
            # An imported step has no recorded field state: the saved observation gives it.
            members = self._read(references, connection)
            if any(m['availability'] != 'available' for m in members):
                reason = 'source_support_unavailable'
            else:
                field_state = next((a['state'] for m in members for a in m['assertions'] if a['field'] == codes.FIELD), None)
        if reason is None and field_state not in codes.FIELD_STATES:
            reason, outcome = 'source_failure', 'response_not_eligible'
        if reason:
            store.move(connection, rows, 2, 'stopped', reason, stop_class=codes.stop_class(reason, source_outcome=outcome), source_outcome=outcome)
            return
        view = store.step_view(rows, 2)['support']
        support = store.EMPTY_SUPPORT if store.is_unreadable(view) else view
        store.move(connection, rows, 2, 'completed', 'field_observed' if field_state == 'observed' else 'field_still_unknown',
                   field_state=field_state, support={**support, 'collected': _documents(references)})

    def evidence_not_saved(self) -> bool:
        """Close the detail step after a failed save of its response, or return False when the failure is not that one.

        The step stops, and the run ends with a complete input in the same transaction. The cost commitment stays, and no
        later execution requests the response again.
        """
        if self._evidence is None or self._profile_observations():
            return False
        run_id = str(self._attempt['run_id'])
        checkpoint = self._evidence.run(run_id)['checkpoint']
        with self._execution.transaction('plan_save_failed') as connection:
            rows = self._rows(connection)
            if 2 not in rows.steps or rows.steps[2]['state'] != 'returned':
                return False
            store.move(connection, rows, 2, 'stopped', 'source_failure', source_outcome='evidence_not_saved',
                       stop_class=codes.stop_class('source_failure', source_outcome='evidence_not_saved'))
            self._evidence.advance(run_id, checkpoint, complete=True, connection=connection)
            self._evidence.finish(run_id, 'completed', connection=connection)
        return True

    def fail(self, task_id: str, connection: Connection[Any]) -> None:
        """Stop each open step in the transaction that ends the task as failed. A terminal step does not change."""
        rows = store.load(connection, self.workspace_id, task_id)
        if rows is None:
            return
        for number, reason in ((1, 'broad_source_failure'), (2, 'primary_source_failure')):
            if number in rows.steps:
                store.move(connection, rows, number, 'stopped', reason, stop_class=codes.stop_class(reason))

    # --- Read ---

    def read(self, task_id: str, actor: ActorContext, *, connection: Connection[Any] | None = None) -> dict[str, Any] | None:
        """Read the plan of one task from one snapshot, or null for a task with no plan method.

        A stored value that is not readable shows as the unreadable marker of its smallest member. The support counts come
        from the present support owner, which can purge a source copy that lost its retention; the plan rows do not change.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            rows = store.load(connection, self.workspace_id, task_id)
            if rows is None:
                raise EvidenceError('acquisition_task_not_found')
            plan = store.plan_view(rows)
            if plan is None or store.is_unreadable(plan):
                return plan
            known: dict[str, dict[str, bool] | None] = {}
            for step in plan['steps']:
                self._count_support(step, actor, connection, known)
                if step['field'] in codes.DETAIL_FIELDS and step['field'] != codes.FIELD:
                    step['earlier_unknown'] = store.earlier_unknown(connection, self.workspace_id, task_id, step['field'], EARLIER_TASKS)
                step['namespace'] = codes.NAMESPACE if step['kind'] == codes.DETAIL else None
            for decision in plan['decisions']:
                if not store.is_unreadable(decision['support']) and self._availability(decision['support'], actor, connection, known) is None:
                    decision['support'] = dict(store.UNREADABLE)
        return plan

    def _availability(self, support: dict[str, Any], actor: ActorContext, connection: Connection[Any],
                      known: dict[str, dict[str, bool] | None]) -> dict[str, bool] | None:
        """Whether each observation of a support value can be displayed now; null when the workspace does not have one of the references.

        A reference is its four members: an assertion or a metric of another derivation also makes the value not readable.
        """
        documents = [reference for references in support.values() for reference in references]
        pairs = sorted({(r['observation_id'], r['derivation_id']) for r in documents})
        key = json.dumps(documents, sort_keys=True)
        if key not in known:
            found: dict[str, bool] = {}
            try:
                self.support.require_exact(_references(documents), actor, connection=connection)
                # One observation can have a different derivation in another list; the owner takes one of each in a call.
                while pairs:
                    batch = dict(reversed(pairs))
                    members = self.support.validity(tuple(batch.items()), actor, include_synthetic=True, connection=connection)['members']
                    found.update({identity: member['can_display'] for identity, member in members.items()})
                    pairs = [pair for pair in pairs if batch[pair[0]] != pair[1]]
                known[key] = found
            except EvidenceError:
                known[key] = None
        return known[key]

    def _count_support(self, step: dict[str, Any], actor: ActorContext, connection: Connection[Any],
                       known: dict[str, dict[str, bool] | None]) -> None:
        """Add the two counts of the collected, else the matched, else the basis support of one step."""
        support = step['support']
        available = None if store.is_unreadable(support) else self._availability(support, actor, connection, known)
        if available is None:
            step.update(support=dict(store.UNREADABLE), support_count=dict(store.UNREADABLE), available_count=dict(store.UNREADABLE))
            return
        counted = support['collected'] or support['matched'] or support['basis']
        step.update(support_count=len(counted), available_count=sum(available[r['observation_id']] for r in counted))

    # --- Step authority ---

    def check_steps(self, task_id: str, steps: Any, actor: ActorContext) -> dict[str, Any]:
        """Compare one or two proposed steps with the approved scope of a task. The call writes and starts nothing.

        ``authorized`` gives no new authority: the plan already has these steps. ``successor_required`` names each difference;
        the path for it is a new proposal, its human approval and a new task. A wrong shape raises
        ``invalid_acquisition_plan_steps``, and a task with no readable planned scope raises ``acquisition_plan_not_available``.
        """
        actor.require_workspace(self.workspace_id)
        proposed = _proposed(steps)
        try:
            task_id = str(uuid.UUID(task_id))
        except (ValueError, TypeError, AttributeError):
            raise EvidenceError(codes.PLAN_NOT_AVAILABLE) from None
        with self.db.connect() as connection:
            rows = store.load(connection, self.workspace_id, task_id)
        approved = _approved(rows.task['scope'], rows.task['limits']) if rows else None
        if approved is None:
            raise EvidenceError(codes.PLAN_NOT_AVAILABLE)
        results = [{'number': 1 if step['kind'] == codes.BROAD else 2, 'reasons': _refusals(step, approved)} for step in proposed]
        return {'status': 'successor_required' if any(result['reasons'] for result in results) else 'authorized', 'steps': results}


def _instant(value: Any) -> datetime | None:
    """An ISO time with an offset, or None. Two texts of one instant are equal. The length bound is that of the admission."""
    if not isinstance(value, str) or not 1 <= len(value) <= 100:
        return None
    try:
        return parse_time(value)
    except (EvidenceError, ValueError, OverflowError):
        return None


def _limits(value: Any) -> dict[str, int] | None:
    valid = isinstance(value, dict) and set(value) == set(_LIMIT_KEYS) and all(type(v) is int and v >= 1 for v in value.values())
    return value if valid else None


def _target(value: Any) -> bool:
    return isinstance(value, dict) and set(value) == {'profile_url', 'native_id'} and all(isinstance(v, str) for v in value.values())


def _broad_scope(value: dict[str, Any]) -> bool:
    return (isinstance(value.get('query'), str) and isinstance(value.get('subject_ids'), list)
            and all(isinstance(subject, str) for subject in value['subject_ids'])
            and _instant(value.get('published_from')) is not None and _instant(value.get('published_before')) is not None)


def _proposed(steps: Any) -> list[dict[str, Any]]:
    """Check the closed shape of a proposed list before a comparison."""
    valid = isinstance(steps, list) and 1 <= len(steps) <= 2
    for step in steps if valid else ():
        if not isinstance(step, dict) or set(step) != _STEP_KEYS or not isinstance(step['route'], str) or _limits(step['limits']) is None:
            valid = False
        elif step['kind'] == codes.BROAD:
            valid = valid and _broad_scope(step) and step['field'] is None and step['target'] is None
        elif step['kind'] == codes.DETAIL:
            valid = (valid and all(step[key] is None for key in ('query', 'subject_ids', 'published_from', 'published_before'))
                     and isinstance(step['field'], str) and (step['target'] is None or _target(step['target'])))
        else:
            valid = False
    if not valid or len({step['kind'] for step in steps}) != len(steps):
        raise EvidenceError(codes.INVALID_STEPS)
    return steps


def _pinned(kind: type, value: Any) -> Any:
    """A pinned scope member as its owner type, or None for an absent one. A missing or unknown key raises ``ValueError``."""
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {member.name for member in fields(kind)}:
        raise ValueError
    return kind(**value)


def _approved(scope: Any, limits: Any) -> dict[str, Any] | None:
    """The authority of a stored scope, or None when the scope has no plan method or is not readable.

    A stored scope is readable exactly when the admission validators of its owners accept it. This function has no rule of its
    own for a value that they check. A proposed step does not go through them: its difference is a reason and not a refusal.
    """
    if not isinstance(scope, dict) or not isinstance(scope.get('route'), str) or scope['route'] not in store.PLANNED_ROUTES:
        return None
    if _limits(limits) is None or not isinstance(scope.get('capability', {}), dict) or not isinstance(scope.get('discovery'), dict):
        return None
    try:
        validate_keyword_scope(scope['discovery'])
        policy, target = _pinned(SupplementationPolicy, scope.get('supplementation_policy')), _pinned(ProfileSupplement, scope.get('profile_supplement'))
        OfflineRoute(Path(), scope.get('route_version', ''), RunLimits(**limits), _pinned(DiscoveryPolicy, scope.get('discovery_policy')), policy,
                     _pinned(SelectionPolicy, scope.get('selection_policy'))).validate()
        if target is not None:
            target.validate()
    except (EvidenceError, ValueError, TypeError):
        return None
    detail = {'route': policy.route, 'field': policy.field, 'target': scope.get('profile_supplement')} if policy and scope['route'] == LIVE_ROUTE else None
    return {'route': scope['route'], **scope['discovery'], 'limits': limits, 'detail': detail}


def _refusals(step: dict[str, Any], approved: dict[str, Any]) -> list[str]:
    detail = approved['detail']
    if step['kind'] == codes.BROAD:
        found = {'step_route_not_approved': step['route'] != approved['route'], 'step_query_not_approved': step['query'] != approved['query'],
                 'step_subject_not_approved': step['subject_ids'] != approved['subject_ids'],
                 'step_window_not_approved': any(_instant(step[key]) != _instant(approved[key]) for key in ('published_from', 'published_before'))}
    else:
        found = {'step_route_not_approved': detail is None or step['route'] != detail['route'],
                 'step_field_not_approved': detail is None or step['field'] != detail['field'],
                 'step_identity_not_approved': step['target'] != (detail['target'] if detail else None)}
    found['step_limit_exceeded'] = any(step['limits'][key] > approved['limits'][key] for key in _LIMIT_KEYS)
    return sorted(reason for reason, differs in found.items() if differs)
