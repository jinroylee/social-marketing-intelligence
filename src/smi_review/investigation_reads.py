"""The S22 M2 reads IR1-IR4 and commands IC1, IC2 under ``/api/v1/monitoring`` (S22 AC1-AC9).

Every route registers through ``decisions.reply``. Parsers check a request in the order of the
contract and return only the first failure. Executors call only the public owners
``RecentMonitoring`` (one locked ``moment`` for each read), ``AlertInvestigations``,
``MonitoringPromotion`` and the validity ports of ingestion and knowledge. Owner codes map
through ``m2_fault`` to a fixed error with a reason of ``M2_REASONS`` or null. A stored value
that the reader refuses is the M1 unreadable value in its own field, and a stored English
sentence of the context owner leaves this module only as its code.
"""

from __future__ import annotations

import dataclasses
import math
import uuid
from collections.abc import Callable
from typing import Any

import psycopg

from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgeQueries
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.context import AlertInvestigations
from smi_monitoring.context import store as context_owner
from smi_monitoring.promotion import MonitoringPromotion
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.recent import codes as recent_codes
from smi_monitoring.recent.documents import iso
from smi_monitoring.recent.rules import StateUnreadable
from smi_monitoring.semantic import codes as controversy_codes

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead, compose_governed
from .api.router import Route
from .decisions import reply
from .decisions.faults import invalid, unavailable
from .monitoring_reads import (
    _HISTORY_CURSOR, _LONGEST_POSITION, OWNER_REFUSALS, STATE_UNREADABLE, VALUE_UNREADABLE, Page, _canonical, _exact, _payload, codes,
    count, fields, flag, not_found, page_limit, query_keys, text, time, unreadable,
)

NOT_FOUND_REASONS = (volume_codes.MONITORING_ALERT_NOT_FOUND, controversy_codes.MONITORING_SEMANTIC_ALERT_NOT_FOUND, 'alert_investigation_not_found',
                     recent_codes.MONITORING_WINDOW_NOT_FOUND, 'monitoring_promotion_not_found')
CONFLICT_REASONS = ('alert_investigation_request_conflict', 'alert_context_support_unavailable', 'alert_investigation_limit', 'retrieval_support_changed',
                    'synthetic_evidence_excluded', 'promotion_request_conflict', 'monitoring_promotion_limit')
RECONCILIATION_REASONS = (STATE_UNREADABLE,)
INVALID_REASONS = ('invalid_monitoring_request', 'invalid_monitoring_cursor', 'invalid_promotion_selection')
CONFIGURATION_REASONS = (recent_codes.MONITORING_OPERATOR_REQUIRED,)
M2_REASONS = (*NOT_FOUND_REASONS, *CONFLICT_REASONS, *RECONCILIATION_REASONS, *INVALID_REASONS, *CONFIGURATION_REASONS)

# The wire method and the stored alert kind of the context owner (S24 AC11 adds the semantic shift method).
METHODS = {'volume': 'quantitative', 'controversy': 'semantic', 'semantic_shift': 'semantic_shift'}
# The wire method of each stored alert kind.
KIND_METHODS = {kind: method for method, kind in METHODS.items()}
MAX_SELECTION = 20
MAX_PAGE = 50
MAX_TEXT = 2000
MAX_UNKNOWNS = 50
EXPLANATION_STATES = ('shown', 'withheld', 'unreadable')
FINDINGS = {context_owner.FINDING_MATCHES: 'existing_support_matches', context_owner.FINDING_NONE: 'no_matching_support'}
UNCERTAINTY = 'literal_context_only'
BASIS = 'bounded_literal_context_juxtaposition'
GAP = 'existing_kb_context_missing'
SUPPORT_KINDS = ('assertion', 'metric', 'interpretation')
_FIRST_ID = str(uuid.UUID(int=0))
KNOWLEDGE_COVERAGE: dict[str, Callable[[Any], Any]] = {
    'publications_scanned': count, 'publication_limit': count, 'publication_limit_reached': flag, 'metadata_inspections': count,
    'candidate_inspections': count, 'matched_members': count, 'materialized_members': count, 'unavailable_members': count,
    'process_denied_members': count, 'superseded_members': count, 'duplicate_members': count, 'nonmatching_members': count,
    'index_limited_members': count, 'member_limit': count, 'result_limit_reached': flag, 'diagnostics': codes}
CURRENT_COVERAGE: dict[str, Callable[[Any], Any]] = {name: count for name in ('available_members', 'unavailable_members', 'superseded_members')}
ITEM_KEYS = ('monitoring_observation_id', 'state', 'run_id', 'observation_id', 'publication_id')
# The keys of a native account reference value (`author_account`) of the installed mappers.
REFERENCE_KEYS = ('platform', 'namespace', 'kind', 'native_id')
MAX_SAFE_INTEGER = 2**53 - 1


def _paged(page: str) -> reply.ReplyShape:
    return reply.ReplyShape(VALUE_UNREADABLE, page, VALUE_UNREADABLE, lambda query, items, held: query.positions[held - 1],
                            _LONGEST_POSITION + '.' + _FIRST_ID)


def _capped(name: str, identity: str) -> reply.CappedList:
    singular = name[:-1] if name.endswith('s') else name
    return reply.CappedList(('knowledge', name), frozenset({'observation_id', identity}), singular + '_count', name + '_truncated')


SHAPES = {
    'investigations': _paged('investigations'),
    'investigation': reply.ReplyShape(VALUE_UNREADABLE, lists=(
        reply.CappedList(('knowledge', 'support'), frozenset({'observation_id', 'kind', 'id'}), 'support_count', 'support_truncated'),
        _capped('assertions', 'assertion_id'), _capped('metrics', 'metric_id'), _capped('claims', 'claim_id'))),
    'promotions': _paged('promotions'),
    'promotion': reply.ReplyShape(VALUE_UNREADABLE)}


# Faults.

def m2_fault(error: Exception) -> ApiFault:
    """Map one owner refusal: the listed codes first, then the ``not_found`` and ``invalid_`` forms, else 503 ``unavailable``."""
    code: str = STATE_UNREADABLE if isinstance(error, StateUnreadable) else getattr(error, 'code', '')
    if code in NOT_FOUND_REASONS:
        return not_found(code)
    if code in CONFLICT_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': code})
    if code in RECONCILIATION_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_OPERATOR_RECONCILIATION, detail={'reason': code})
    if code in INVALID_REASONS:
        return invalid(code)
    if code in CONFIGURATION_REASONS:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail={'reason': code})
    if code.endswith('not_found'):
        return not_found(None)
    if code.startswith('invalid_'):
        return invalid()
    return unavailable()


def _command(operation: Callable[..., Any], *args: Any, **options: Any) -> Any:
    """Run one owner command. A failure that is not an owner refusal reaches the router (503, retry
    ``unknown-external-response``), because the command may have written."""
    try:
        return operation(*args, **options)
    except OWNER_REFUSALS as error:
        raise m2_fault(error) from None


# Parsers.

def _record(captures: dict, name: str, reason: str) -> str:
    if not _canonical(captures[name]):
        raise not_found(reason)
    return captures[name]


def _alert(captures: dict) -> tuple[str, str]:
    """The wire method and the alert ID; a method that is not known is the volume not-found reason."""
    method = captures['method']
    if method not in METHODS:
        raise not_found(volume_codes.MONITORING_ALERT_NOT_FOUND)
    # Both semantic methods use the installed semantic alert reason (S24 AC11), so M2_REASONS stays 17.
    reason = volume_codes.MONITORING_ALERT_NOT_FOUND if method == 'volume' else controversy_codes.MONITORING_SEMANTIC_ALERT_NOT_FOUND
    return method, _record(captures, 'alert_id', reason)


def _before(query: dict[str, str]) -> tuple[str, str] | None:
    if 'cursor' not in query:
        return None
    parsed = _HISTORY_CURSOR.fullmatch(query['cursor'])
    if parsed is None or not _canonical(parsed[2]):
        raise invalid('invalid_monitoring_cursor')
    return parsed[1], parsed[2]


def alert_query(document: dict, captures: dict) -> Page:
    """IR1: the query keys, the method and alert ID, ``limit`` 1-50 and the position and ID of the last row before."""
    query = query_keys(document, ('cursor', 'limit'))
    method, alert_id = _alert(captures)
    limit = page_limit(query, MAX_PAGE, 25)
    return Page(limit, key=alert_id, method=method, before=_before(query))


def investigation_query(document: dict, captures: dict) -> tuple[str, bool]:
    """IR2: the query key, the investigation ID and ``synthetic`` (``true`` or ``false``, default ``false``)."""
    query = query_keys(document, ('synthetic',))
    investigation_id = _record(captures, 'investigation_id', 'alert_investigation_not_found')
    synthetic = query.get('synthetic', 'false')
    if synthetic not in ('true', 'false'):
        raise invalid()
    return investigation_id, synthetic == 'true'


def promotions_query(document: dict, captures: dict) -> Page:
    """IR3: the query keys, the window ID, ``limit`` 1-50 and the position and ID of the last row before."""
    query = query_keys(document, ('cursor', 'limit'))
    window_id = _record(captures, 'window_id', recent_codes.MONITORING_WINDOW_NOT_FOUND)
    limit = page_limit(query, MAX_PAGE, 25)
    return Page(limit, key=window_id, before=_before(query))


def promotion_query(document: dict, captures: dict) -> str:
    """IR4: no query key and the promotion ID."""
    query_keys(document, ())
    return _record(captures, 'promotion_id', 'monitoring_promotion_not_found')


def investigate_command(document: dict, captures: dict) -> dict:
    """IC1: the path, then a payload of exactly ``{include_synthetic: boolean}``."""
    method, alert_id = _alert(captures)
    payload = _exact(_payload(document, head=False), {'include_synthetic': bool})
    return {'request_id': document['request_id'], 'method': method, 'alert_id': alert_id, 'include_synthetic': payload['include_synthetic']}


def promote_command(document: dict, captures: dict) -> dict:
    """IC2: the path, a payload of exactly ``{observation_ids: list}``, then 1 to 20 different canonical IDs."""
    window_id = _record(captures, 'window_id', recent_codes.MONITORING_WINDOW_NOT_FOUND)
    selection = _exact(_payload(document, head=False), {'observation_ids': list})['observation_ids']
    if not 1 <= len(selection) <= MAX_SELECTION or not all(_canonical(value) for value in selection) or len(set(selection)) != len(selection):
        raise invalid('invalid_promotion_selection')
    return {'request_id': document['request_id'], 'window_id': window_id, 'observation_ids': tuple(selection)}


# Stored values.

def _complete(document: Any, kinds: dict[str, Callable[[Any], Any]]) -> Any:
    """A stored object with every key of ``kinds``, each value through its reader; another form is the unreadable value."""
    if not isinstance(document, dict) or not set(kinds) <= set(document):
        return unreadable()
    return fields(document, kinds)


def _cut(value: Any) -> tuple[Any, bool]:
    """A stored text cut at 2,000 code points, and whether it was cut."""
    return (value[:MAX_TEXT], True) if isinstance(value, str) and len(value) > MAX_TEXT else (value, False)


def _number(value: Any) -> bool:
    """Whether a stored number is one that a JSON client holds exactly: an integer up to 2^53 - 1 or a finite float."""
    if type(value) is int:
        return abs(value) <= MAX_SAFE_INTEGER
    return type(value) is float and math.isfinite(value)


def _value(value: Any, state: Any) -> Any:
    """A stored assertion or claim value in a form that the mappers write: text, a boolean, a number or a native account
    reference; null only when the state is not ``observed``. Another form is the unreadable value."""
    if value is None:
        return unreadable() if state == 'observed' else None
    if isinstance(value, (str, bool)) or _number(value):
        return value
    if isinstance(value, dict) and set(value) == set(REFERENCE_KEYS) and all(isinstance(value[key], str) for key in REFERENCE_KEYS):
        return value
    return unreadable()


def _row(values: dict, cut: tuple[str, ...]) -> dict:
    """``values`` with each text of ``cut`` at 2,000 code points; a cut row has ``truncated: true``."""
    truncated = False
    for name in cut:
        values[name], shortened = _cut(values[name])
        truncated = truncated or shortened
    return {**values, 'truncated': True} if truncated else values


def recent_dependencies(stored: Any) -> Any:
    """The stored window and capture IDs of an investigation, in the stored order; another form is the unreadable value."""
    def readable(entry: Any) -> bool:
        ids = entry.get('observation_ids') if isinstance(entry, dict) else None
        return isinstance(entry, dict) and isinstance(entry.get('window_id'), str) and isinstance(ids, list) and all(isinstance(i, str) for i in ids)
    if not isinstance(stored, list) or not all(readable(entry) for entry in stored):
        return unreadable()
    return [{'window_id': entry['window_id'], 'observation_ids': entry['observation_ids'], 'observation_count': len(entry['observation_ids'])}
            for entry in stored]


def promotion_items(stored: Any) -> Any:
    """The stored items of a promotion in the selection order; a key that the owner did not write is null.

    A stored value that is not a list of objects is the unreadable value; a missing state or a value that is not text is the unreadable value in its field.
    """
    if not isinstance(stored, list) or not all(isinstance(item, dict) for item in stored):
        return unreadable()
    return [{name: unreadable() if name == 'state' and item.get(name) is None or item.get(name) is not None and not isinstance(item.get(name), str)
             else item.get(name) for name in ITEM_KEYS} for item in stored]


def _source_free(member: dict) -> dict:
    return {'observation_id': member['observation_id'], 'publication_id': member['publication_id'], 'derivation_id': member['derivation_id'],
            'availability': 'unavailable', 'support_status': text(member.get('support_status')), 'freshness': {'state': 'unknown', 'reason': None},
            'unknowns': ['context_support_unavailable'], 'unknown_count': 1}


def _shown(member: dict) -> dict:
    method: dict = member['method'] if isinstance(member.get('method'), dict) else {}
    freshness: dict = member['freshness'] if isinstance(member.get('freshness'), dict) else {}
    unknowns = list(dict.fromkeys(code for code in member.get('unknowns', []) if isinstance(code, str)))
    return {'observation_id': member['observation_id'], 'publication_id': member['publication_id'], 'derivation_id': member['derivation_id'],
            'availability': member['availability'], 'support_status': text(member.get('support_status')),
            'freshness': {'state': text(freshness.get('state')), 'reason': freshness.get('reason') if isinstance(freshness.get('reason'), str) else None},
            'unknowns': unknowns[:MAX_UNKNOWNS], 'unknown_count': len(unknowns), 'source_reference': text(member.get('source_reference')),
            'provider': text(member.get('provider')), 'synthetic': flag(member.get('synthetic')),
            **{name: None if member.get(name) is None else time(member.get(name)) for name in ('captured_at', 'source_as_of', 'ingested_at')},
            'mapper_key': text(method.get('mapper_key')), 'policy_version': text(method.get('policy_version')),
            'derived_at': None if method.get('derived_at') is None else time(method.get('derived_at'))}


def _assertion(observation_id: str, row: dict) -> dict:
    return _row({'observation_id': observation_id, 'assertion_id': row['assertion_id'], 'subject_kind': text(row.get('kind')), 'native_id': text(row.get('native_id')),
                 'field': text(row.get('field')), 'state': text(row.get('state')), 'value': _value(row.get('value'), row.get('state'))}, ('native_id', 'value'))


def _metric(observation_id: str, row: dict) -> dict:
    value = row.get('value')
    return {'observation_id': observation_id, 'metric_id': row['metric_id'], 'definition': text(row.get('definition')),
            'value': value if value is None or _number(value) else unreadable(),
            'measured_at': None if row.get('measured_at') is None else time(row.get('measured_at'))}


def _claim(row: dict) -> dict:
    supported = row.get('state') == 'supported'
    span: dict = row['span'] if isinstance(row.get('span'), dict) else {}
    values = {'observation_id': row['observation_id'], 'claim_id': row['id'], 'run_id': text(row.get('run_id')), 'method_version': text(row.get('method_version')),
              'catalog_id': text(row.get('catalog_id')), 'state': text(row.get('state')), 'reason': row.get('reason') if isinstance(row.get('reason'), str) else None,
              'predicate': text(row.get('predicate')) if supported else None, 'value': _value(row.get('value'), 'observed') if supported else None,
              'span_text': text(span.get('text')) if supported else None, 'review_status': text(row.get('review_status')) if supported else None,
              'basis': text(row.get('basis')) if supported else None}
    return _row(values, ('value', 'span_text') if supported else ())


def knowledge_data(query: Any, shown: set[str]) -> Any:
    """The IR2 ``knowledge`` object of one pinned KB result; ``shown`` holds the observation IDs of the shown KB members."""
    if query is DAMAGED:
        return unreadable()
    scope, coverage, stored = query['scope'], query['coverage'], query['unknowns']
    covered = _complete(coverage, KNOWLEDGE_COVERAGE)
    diagnostics = covered['diagnostics'] if isinstance(covered, dict) and isinstance(covered.get('diagnostics'), list) else []
    unknowns = codes(stored)
    if isinstance(unknowns, list):
        unknowns = unknowns + [code for code in diagnostics if code not in unknowns]
    members, support, assertions, metrics, claims = [], [], [], [], []
    for member, reference in zip(query['members'], query['manifest'], strict=True):
        identity = member['observation_id']
        visible = identity in shown
        members.append(_shown(member) if visible else _source_free(member))
        ids = {'assertion': reference['assertion_ids'], 'metric': reference['metric_ids'], 'interpretation': reference['interpretation_ids']}
        support += [{'observation_id': identity, 'kind': kind, 'id': value} for kind in SUPPORT_KINDS for value in sorted(ids[kind])]
        if visible:
            assertions += [_assertion(identity, row) for row in sorted(member.get('assertions', []), key=lambda row: row['assertion_id'])]
            metrics += [_metric(identity, row) for row in sorted(member.get('metrics', []), key=lambda row: row['metric_id'])]
            claims += [_claim(row) for row in sorted((c for c in query['interpretations'] if c['observation_id'] == identity), key=lambda row: row['id'])]
    producer = query['producer'] if isinstance(query['producer'], dict) else {}
    return {'result_id': query['result_id'], 'queried_at': time(query['queried_at']), 'producer_id': text(producer.get('actor_id')),
            'producer_kind': text(producer.get('kind')), 'method_version': text(query['method_version']), 'purpose': text(query['purpose']),
            'scope': {'text': scope['text'], 'limit': scope['limit']} if isinstance(scope, dict) and isinstance(scope.get('text'), str)
            and type(scope.get('limit')) is int else unreadable(),
            'coverage': covered, 'current_coverage': _complete(query['current_coverage'], CURRENT_COVERAGE), 'unknowns': unknowns,
            'members': members, 'member_count': len(members), 'support': support, 'support_count': len(support), 'support_truncated': False,
            'assertions': assertions, 'assertion_count': len(assertions), 'assertions_truncated': False,
            'metrics': metrics, 'metric_count': len(metrics), 'metrics_truncated': False,
            'claims': claims, 'claim_count': len(claims), 'claims_truncated': False}


def explanation_data(explanation: dict | None) -> Any:
    """The derived explanation as codes; an owner sentence or basis that this module does not know is the unreadable value."""
    if explanation is None:
        return None
    return {'basis': BASIS if explanation['basis'] == BASIS else unreadable(), 'finding': FINDINGS.get(explanation['finding'], unreadable()),
            'selected_context_members': explanation['selected_context_members'], 'alert_outcome': text(explanation['alert_outcome'])}


def _receipt(data: dict) -> ApiRead:
    return ApiRead(data, receipt=data)


class InvestigationReads:
    """The IR1-IR4, IC1 and IC2 executors for the actor that ``reviewer`` gives at request time."""

    def __init__(self, recent: RecentMonitoring, investigations: AlertInvestigations, promotions: MonitoringPromotion,
                 reviewer: Callable[[], ActorContext], *, monitoring_operator: bool):
        self.recent, self.investigations, self.promotions, self.reviewer = recent, investigations, promotions, reviewer
        self.monitoring_operator = monitoring_operator

    def _read(self, project: Callable[[Any], ApiRead], *, reconcile: bool = True) -> ApiRead:
        """Project one locked moment of the recent owner; a database failure is 503 with reason null."""
        try:
            with self.recent.moment(self.reviewer(), reconcile=reconcile) as moment:
                return project(moment)
        except OWNER_REFUSALS as error:
            raise m2_fault(error) from None
        except (psycopg.Error, OSError):
            raise unavailable() from None

    def _summary(self, alert: dict, method: str) -> dict[str, Any]:
        """The alert summary of the context owner's `alert` document."""
        assessment, windows = alert['assessment'], alert['windows']
        main = windows['window'] if method == 'controversy' else windows['detection']
        configuration = main['configuration']
        query = configuration.get('query') if isinstance(configuration, dict) else DAMAGED
        baseline = windows.get('baseline')
        return {'method': method, 'alert_id': assessment['alert_id'], 'notification_id': assessment['notification_id'],
                'assessment_id': assessment['assessment_id'], 'outcome': text(assessment['outcome']), 'current_support': assessment['current_support'],
                'usable': assessment.get('usable', True) is True, 'recorded_at': time(assessment['recorded_at']), 'topic_key': text(main['topic_key']),
                'query': unreadable() if not isinstance(query, str) else query if main['support_permitted'] else None,
                'detection_window_id': main['window_id'], 'baseline_window_id': baseline['window_id'] if baseline else None}

    @staticmethod
    def _governed(moment, owners: dict | None, data: dict, selection: dict) -> ApiRead:
        """The one envelope of a governed read: `recent_x` of the moment and `owners`; None withholds the read (AC9)."""
        recent = moment.validity()
        return compose_governed(data, {} if owners is None else {'recent_x': recent, **owners}, metadata={'selection': selection, 'reason': 'unavailable'},
                                request_time=recent['checked_at'])

    # Reads.

    def alert_investigations(self, context, query: Page) -> ApiRead:
        """IR1: the alert summary and one page of its saved investigations; it starts no KB read."""
        def project(moment):
            kind = METHODS[query.method]
            summary = self._summary(self.investigations.alert(moment, kind, query.key), query.method)
            rows, total = self.investigations.page(moment, kind, query.key, query.before, query.limit + 1)
            more, rows = len(rows) > query.limit, rows[:query.limit]
            query.positions = [row['position'] + '.' + row['investigation_id'] for row in rows]
            items = [{'investigation_id': row['investigation_id'], 'recorded_at': time(iso(row['recorded_at'])), 'recorded_by': text(row['recorded_by']),
                      'actor_kind': text(row['actor_kind']), 'method_version': text(row['method_version']), 'include_synthetic': flag(row['include_synthetic']),
                      'explanation_state': 'withheld' if row['explanation_withheld'] is True else 'not_checked'} for row in rows]
            data = {'alert': summary, 'investigations': items, 'investigation_count': total, 'next_cursor': query.positions[-1] if more else None}
            read = self._governed(moment, {}, data, {'kind': 'monitoring_alert_investigations', 'method': query.method, 'alert_id': query.key})
            offered = summary['current_support'] == 'available' and summary['usable'] is True
            return read if read.content_state == 'withheld' else dataclasses.replace(read, allowed_actions=('investigate_alert',) if offered else ())
        return self._read(project)

    def investigation(self, context, query: tuple[str, bool]) -> ApiRead:
        """IR2: one saved investigation with its explanation state, its alert summary and its pinned KB result."""
        investigation_id, synthetic = query

        def project(moment):
            actor = self.reviewer()
            record = self.investigations.record(moment, investigation_id, actor, synthetic)
            method = KIND_METHODS[record['alert_kind']]
            knowledge, permitted = record['knowledge'], record['permitted']
            shown = set() if knowledge is DAMAGED else {
                member['observation_id'] for member in knowledge['members'] if permitted.get(member['observation_id']) and member['availability'] == 'available'}
            gaps = record['gaps']
            data = {'investigation_id': record['investigation_id'], 'include_synthetic': record['include_synthetic'],
                    'method_version': text(record['method_version']), 'recorded_by': text(record['recorded_by']), 'actor_kind': text(record['actor_kind']),
                    'recorded_at': time(iso(record['recorded_at'])), 'alert': self._summary(record['alert'], method),
                    'recent_dependencies': recent_dependencies(record['recent_dependencies']), 'explanation_state': record['explanation_state'],
                    'explanation': explanation_data(record['explanation']), 'gaps': unreadable() if gaps is DAMAGED else gaps,
                    'uncertainty': UNCERTAINTY if record['uncertainty'] == context_owner.UNCERTAINTY else unreadable(),
                    'knowledge': knowledge_data(knowledge, shown)}
            owners = self._knowledge_owners(moment, knowledge, shown, actor, synthetic)
            selection = {'kind': 'alert_investigation', 'investigation_id': investigation_id}
            return self._governed(moment, owners, data, selection)
        return self._read(project)

    def _knowledge_owners(self, moment, knowledge: Any, shown: set[str], actor: ActorContext, synthetic: bool) -> dict | None:
        """The `ingestion` and `knowledge` validity of the shown KB members and their supported claims; None when one is no longer usable."""
        if not shown:
            return {}
        members = [member for member in knowledge['members'] if member['observation_id'] in shown]
        pairs = [(member['observation_id'], member['derivation_id']) for member in members]
        db, workspace = self.recent.db, self.recent.workspace_id
        validity = IngestedEvidence(db, workspace).validity(pairs, actor, include_synthetic=synthetic, connection=moment.connection, display_ids=list(shown))
        states = validity['members']
        if not all(states.get(observation, {}).get(name) is True for observation, _ in pairs
                   for name in ('readable', 'can_process', 'can_display', 'can_retain', 'current')):
            return None
        owners: dict[str, Any] = {'ingestion': {'checked_at': validity['checked_at'], 'frontier': validity['frontier'],
                                                'expiries': [states[o]['expires_at'] for o, _ in pairs if states[o]['expires_at'] is not None]}}
        claims = [claim['id'] for claim in knowledge['interpretations'] if claim['observation_id'] in shown and claim['state'] == 'supported']
        if claims:
            checked = KnowledgeQueries(db, workspace).validity(claims, actor, include_synthetic=synthetic, connection=moment.connection)
            if any(state != 'supported' for state in checked['states'].values()):
                return None
            owners['knowledge'] = {'checked_at': checked['checked_at'], 'frontier': checked['frontier'], 'expiries': checked['expiries']}
        return owners

    def window_promotions(self, context, query: Page) -> ApiRead:
        """IR3: one page of the promotions of a window; the offer needs the operator and process, display and retain."""
        def project(moment):
            window = moment.window(query.key, limit=0)
            rows, total = self.promotions.page(moment, query.key, query.before, query.limit + 1)
            more, rows = len(rows) > query.limit, rows[:query.limit]
            query.positions = [row['position'] + '.' + row['promotion_id'] for row in rows]
            items = [{'promotion_id': row['promotion_id'], 'recorded_at': time(iso(row['recorded_at'])), 'recorded_by': text(row['recorded_by']),
                      'status': text(row['status']), 'item_count': count(row['item_count'], 0, MAX_SELECTION)} for row in rows]
            data = {'window_id': query.key, 'monitoring_operator': self.monitoring_operator, 'promotions': items, 'promotion_count': total,
                    'next_cursor': query.positions[-1] if more else None}
            read = self._governed(moment, {}, data, {'kind': 'monitoring_window_promotions', 'window_id': query.key})
            offered = self.monitoring_operator and all(window['current_permissions'].values())
            return read if read.content_state == 'withheld' else dataclasses.replace(read, allowed_actions=('promote_captures',) if offered else ())
        return self._read(project)

    def promotion(self, context, promotion_id: str) -> ApiRead:
        """IR4: one source-free promotion with its original items."""
        def project(moment):
            row = self.promotions.record(moment.connection, promotion_id)
            items = promotion_items(row['items'])
            return ApiRead({'promotion_id': row['promotion_id'], 'window_id': row['window_id'], 'status': text(row['status']),
                            'recorded_by': text(row['recorded_by']), 'recorded_at': time(row['recorded_at']), 'items': items,
                            'item_count': len(items) if isinstance(items, list) else unreadable()})
        return self._read(project, reconcile=False)

    # Commands.

    def investigate(self, context, command: dict) -> ApiRead:
        """IC1: save one investigation of the alert, or give the saved one of an exact replay."""
        investigation_id, new = _command(self.investigations.save, METHODS[command['method']], command['alert_id'], self.reviewer(),
                                         request_id='m2:investigation:' + command['request_id'], include_synthetic=command['include_synthetic'])
        return _receipt({'status': 'recorded' if new else 'duplicate', 'method': command['method'], 'alert_id': command['alert_id'],
                         'investigation_id': investigation_id, 'include_synthetic': command['include_synthetic']})

    def promote(self, context, command: dict) -> ApiRead:
        """IC2: promote the selected captures, or give the saved promotion of an exact replay."""
        found = _command(self.promotions.promote_with_disposition, command['window_id'], command['observation_ids'], self.reviewer(),
                         request_id='m2:promotion:' + command['request_id'])
        return _receipt({'status': found['status'], 'window_id': found['window_id'], 'promotion_id': found['promotion_id'], 'outcome': found['outcome']})

    def routes(self) -> tuple[Route, ...]:
        """The six M2 routes."""
        alert = '/monitoring/alerts/(?P<method>[^/]+)/(?P<alert_id>[^/]+)/investigations'
        window = '/monitoring/windows/(?P<window_id>[^/]+)/promotions'
        return (reply.read(alert, alert_query, self.alert_investigations, SHAPES['investigations']),
                reply.read('/monitoring/alert-investigations/(?P<investigation_id>[^/]+)', investigation_query, self.investigation, SHAPES['investigation']),
                reply.read(window, promotions_query, self.window_promotions, SHAPES['promotions']),
                reply.read('/monitoring/promotions/(?P<promotion_id>[^/]+)', promotion_query, self.promotion, SHAPES['promotion']),
                reply.command(alert, investigate_command, self.investigate),
                reply.command(window, promote_command, self.promote))
