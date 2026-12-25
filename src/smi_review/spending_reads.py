"""The S26 S1 spending reads SR1-SR4 and the scope selection command SC1 under ``/api/v1`` (S26 AC2-AC7).

Every route registers through ``decisions.reply`` (a read with its ``ReplyShape``, a command behind the admission
check). Executors call only the public cost owner (``UsageAccounting``), the task owner read (SR4 existence) and the
shared scope selection ``spending_scopes.apply_cost_definition``. This module holds no SQL.

A stored value that its producer does not write reaches this module as the ledger sentinel ``UNREADABLE``; only here it
becomes the S1 unreadable marker. Each refusal has a reason of ``S1_REASONS`` (or null) with one status, error code and
retry kind. Reads are source-free; each runs in one owner snapshot.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import psycopg

from smi_costs import CostScope, UsageAccounting
from smi_costs import codes as cost_codes
from smi_costs.ledger import UNREADABLE, DamagedValue
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead
from .api.router import Route
from .decisions import reply
from .decisions.faults import invalid
from .spending_scopes import (COST_DEFINITION_CHANGED, COST_DEFINITION_NOT_FOUND, COST_SCOPE_REQUEST_CONFLICT,
                              CostDefinitionRefusal, apply_cost_definition, canonical, definition_digest)

VALUE_UNREADABLE = 'spending_value_unreadable'
SPENDING_OPERATOR_REQUIRED = 'spending_operator_required'
INVALID_SPENDING_PAYLOAD = 'invalid_spending_payload'
INVALID_SPENDING_SCOPE = 'invalid_spending_scope'
INVALID_SPENDING_CURSOR = 'invalid_spending_cursor'
# The closed S1 reason list, in the order of the S1 reason table.
S1_REASONS = (SPENDING_OPERATOR_REQUIRED, COST_DEFINITION_NOT_FOUND, cost_codes.COST_OPERATION_NOT_FOUND,
              cost_codes.COST_TASK_ATTRIBUTION_NOT_FOUND, cost_codes.COST_SCOPE_NOT_FOUND, COST_SCOPE_REQUEST_CONFLICT,
              COST_DEFINITION_CHANGED, cost_codes.COST_SCOPE_CONFLICT, INVALID_SPENDING_PAYLOAD, INVALID_SPENDING_SCOPE,
              INVALID_SPENDING_CURSOR)
NOT_FOUND_REASONS = (COST_DEFINITION_NOT_FOUND, cost_codes.COST_OPERATION_NOT_FOUND, cost_codes.COST_TASK_ATTRIBUTION_NOT_FOUND,
                     cost_codes.COST_SCOPE_NOT_FOUND)
REQUEST_CONFLICT_REASONS = (COST_SCOPE_REQUEST_CONFLICT, COST_DEFINITION_CHANGED)
RECONCILIATION_REASONS = (cost_codes.COST_SCOPE_CONFLICT,)
INVALID_REASONS = (INVALID_SPENDING_PAYLOAD, INVALID_SPENDING_SCOPE, INVALID_SPENDING_CURSOR)
# The trusted Python operations and CLI commands that record evidence, recovery and controls; S1 only names them.
TRUSTED_OPERATIONS = ('reconcile_usage', 'recover_meter', 'record_usage', 'configure-cost-scope', 'bind-cost-route', 'set-cost-ceiling')
RECEIPT_STATUSES = ('configured', 'unchanged', 'duplicate')
DEFINITION_STATES = ('configured', 'not_configured', 'differs')
OWNER_REQUEST_PREFIX = 's1:configure-scope:'
MAX_DEFINITIONS = 50
MAX_OTHER_SCOPES = 50
MAX_ENTRIES = 200
MAX_RECONCILIATIONS = 50
MAX_RECOVERIES = 50
MAX_UNRESOLVED = 200
MAX_TASK_OPERATIONS = 100
MAX_LIMIT = 100
DEFAULT_LIMIT = 25
MAX_CURSOR = 160
MAX_TEXT = 200
MIN_MICROS = -211813488000000000
END_MICROS = 9224318016000000000

_LIMIT = re.compile(r'[1-9][0-9]{0,2}')
_DIGEST = re.compile(r'[0-9a-f]{64}')
_BASE64URL = re.compile(r'[A-Za-z0-9_-]+')
_MICROS = re.compile(r'0|-?[1-9][0-9]*')
_UNRESOLVED = ('commitment_ids', 'uncertainty_ids', 'meter_failure_ids')
_SUMMARY = ('operation_id', 'scope_id', 'provider', 'service', 'currency', 'method', 'actor_kind', 'task_id', 'attempt_id', 'created_at',
            'coverage_status', 'unknown_cost', 'billing_state', 'meter_health', 'bound_status', 'enforcement_basis', 'known_charge_bound',
            'admission_state', 'admission_reason', 'actual_amount', 'commitment_amount', 'forecast_amount')


def unreadable() -> dict[str, str]:
    """The S1 unreadable marker."""
    return reply.unreadable(VALUE_UNREADABLE)


def marked(value: Any) -> Any:
    """``value`` with each ledger ``UNREADABLE`` replaced by the S1 unreadable marker."""
    if value is UNREADABLE:
        return unreadable()
    if isinstance(value, dict):
        return {key: marked(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [marked(item) for item in value]
    return value


def s1_fault(reason: str, current_digest: str | None = None) -> ApiFault:
    """The fixed error of one S1 reason (the S1 reason table)."""
    if reason == SPENDING_OPERATOR_REQUIRED:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail={'reason': reason})
    if reason in NOT_FOUND_REASONS:
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': reason})
    if reason in REQUEST_CONFLICT_REASONS:
        # The current digest is the error envelope `data`, so the `error` object keeps its fixed keys.
        data = {'current_digest': current_digest} if reason == COST_DEFINITION_CHANGED and current_digest is not None else None
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': reason}, data=data)
    if reason in RECONCILIATION_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_OPERATOR_RECONCILIATION, detail={'reason': reason})
    if reason in INVALID_REASONS:
        return invalid(reason)
    return unavailable()


def unavailable() -> ApiFault:
    """503 ``unavailable`` with reason null: a database error, a missing table or an unlisted owner code."""
    return ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE, detail={'reason': None})


def owner_call(operation: Callable[..., Any], *args: Any, **options: Any) -> Any:
    """Run one owner call; an owner code of ``S1_REASONS`` maps by the reason table, every other failure is 503."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise s1_fault(error.code) if error.code in S1_REASONS else unavailable() from None
    except (psycopg.Error, DamagedValue):
        raise unavailable() from None


# Parsers. A GET checks its query keys, then the path value, then ``scope``, ``limit`` and ``cursor``.

def _query(document: dict, allowed: tuple[str, ...]) -> dict[str, str]:
    if not set(document) <= set(allowed) or any(len(values) != 1 for values in document.values()):
        raise invalid()
    return {name: values[0] for name, values in document.items()}


def _canonical_id(value: Any) -> bool:
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def _bounded_text(value: Any) -> bool:
    """A string of 1-200 code points that storage keeps: no U+0000 and no lone surrogate."""
    if not isinstance(value, str) or not 1 <= len(value) <= MAX_TEXT or '\x00' in value:
        return False
    try:
        value.encode()
    except UnicodeEncodeError:
        return False
    return True


def encode_cursor(position: tuple[int, int, str]) -> str:
    """The cursor of one row: base64url (no padding) of the canonical JSON of ``[t, operation_id]``."""
    rank, micros, operation_id = position
    moment = 'infinity' if rank == 1 else '-infinity' if rank == -1 else str(micros)
    return base64.urlsafe_b64encode(canonical([moment, operation_id])).decode().rstrip('=')


def decode_cursor(raw: str) -> tuple[int, int, str]:
    """The ``(rank, microseconds, operation_id)`` of one cursor, else 400 ``invalid_spending_cursor``."""
    refused = invalid(INVALID_SPENDING_CURSOR)
    if not 1 <= len(raw) <= MAX_CURSOR or not _BASE64URL.fullmatch(raw):
        raise refused
    try:
        text = base64.urlsafe_b64decode(raw + '=' * (-len(raw) % 4))
        value = json.loads(text.decode())
        # `canonical` raises for a lone surrogate, which the escapes of the JSON text can hold.
        exact = canonical(value) == text
    except ValueError:
        raise refused from None
    if base64.urlsafe_b64encode(text).decode().rstrip('=') != raw or not isinstance(value, list) or len(value) != 2 \
            or not all(isinstance(item, str) for item in value) or not exact:
        raise refused
    moment, operation_id = value
    if not _canonical_id(operation_id):
        raise refused
    if moment in ('infinity', '-infinity'):
        return (1 if moment == 'infinity' else -1, 0, operation_id)
    if len(moment) > 20 or not _MICROS.fullmatch(moment) or not MIN_MICROS <= int(moment) < END_MICROS:
        raise refused
    return (0, int(moment), operation_id)


@dataclass
class Page:
    """One parsed SR2 request; the executor sets ``positions``, the order key of each row, for the reply cursor."""

    scope: str | None
    limit: int
    after: tuple[int, int, str] | None
    positions: list[tuple[int, int, str]] = field(default_factory=list)


def no_query(document: dict, captures: dict) -> None:
    """SR1: no query key."""
    _query(document, ())


def page_query(document: dict, captures: dict) -> Page:
    """SR2: optional ``scope``, ``cursor`` and ``limit``."""
    query = _query(document, ('scope', 'cursor', 'limit'))
    scope = query.get('scope')
    if scope is not None and not _bounded_text(scope):
        raise invalid(INVALID_SPENDING_SCOPE)
    raw = query.get('limit', str(DEFAULT_LIMIT))
    if not _LIMIT.fullmatch(raw) or int(raw) > MAX_LIMIT:
        raise invalid()
    after = decode_cursor(query['cursor']) if 'cursor' in query else None
    return Page(scope, int(raw), after)


def operation_query(document: dict, captures: dict) -> str:
    """SR3: the canonical operation ID; another path value is the not-found of the read."""
    _query(document, ())
    if not _canonical_id(captures['operation_id']):
        raise s1_fault(cost_codes.COST_OPERATION_NOT_FOUND)
    return captures['operation_id']


def task_query(document: dict, captures: dict) -> str:
    """SR4: the canonical task ID; another path value is the not-found of the read."""
    _query(document, ())
    if not _canonical_id(captures['task_id']):
        raise s1_fault(cost_codes.COST_TASK_ATTRIBUTION_NOT_FOUND)
    return captures['task_id']


# Reply shapes.

def _capped(path: tuple[str, ...], identity: str, count: str, truncated: str) -> reply.CappedList:
    return reply.CappedList(path, frozenset({identity}), count, truncated)


SHAPES = {
    'overview': reply.ReplyShape(VALUE_UNREADABLE, lists=(_capped(('definitions',), 'definition', 'definition_count', 'definitions_truncated'),
                                                       _capped(('other_scopes',), 'scope_id', 'other_scope_count', 'other_scopes_truncated'))),
    'operations': reply.ReplyShape(VALUE_UNREADABLE, 'operations', VALUE_UNREADABLE,
                                   lambda query, items, held: encode_cursor(query.positions[held - 1]), 'A' * MAX_CURSOR),
    'operation': reply.ReplyShape(VALUE_UNREADABLE, lists=(_capped(('entries',), 'measurement_id', 'entry_count', 'entries_truncated'),
                                                        _capped(('reconciliations',), 'reconciliation_id', 'reconciliation_count',
                                                                'reconciliations_truncated'),
                                                        _capped(('meter_recoveries',), 'recovery_id', 'meter_recovery_count',
                                                                'meter_recoveries_truncated'),
                                                        # S26-GF3: each `unresolved` ID list is cut on its own; its count and flag
                                                        # are in `unresolved_counts` and `unresolved_truncated`.
                                                        *(reply.CappedList(('unresolved', name), frozenset(), ('unresolved_counts', name),
                                                                           ('unresolved_truncated', name)) for name in _UNRESOLVED))),
    'task': reply.ReplyShape(VALUE_UNREADABLE, lists=(_capped(('operations',), 'operation_id', 'operation_count', 'operations_truncated'),
                                                   _capped(('allowances',), 'scope_id', 'allowance_count', 'allowances_truncated'))),
}


def summary(view: dict) -> dict:
    """The operation summary of SR2 and SR4: each field from the operation view of the same ID."""
    scope, admission = view['scope'], view['admission']
    actor = view['actor']
    return {'operation_id': view['operation_id'], 'scope_id': view['allowance']['scope_id'],
            'provider': scope.get('provider', UNREADABLE), 'service': scope.get('service', UNREADABLE),
            'currency': scope.get('currency', UNREADABLE), 'method': view['method'],
            'actor_kind': actor['kind'] if isinstance(actor, dict) else UNREADABLE,
            'task_id': view['task_id'], 'attempt_id': view['attempt_id'], 'created_at': view['created_at'],
            'coverage_status': view['coverage']['status'], 'unknown_cost': view['coverage']['unknown_cost'],
            'billing_state': view['limits']['billing_state'], 'meter_health': view['limits']['meter_health'],
            'bound_status': view['limits']['bound_status'], 'enforcement_basis': view['limits']['enforcement_basis'],
            'known_charge_bound': view['limits']['known_charge_bound'],
            'admission_state': admission['state'] if admission else None, 'admission_reason': admission['reason'] if admission else None,
            'actual_amount': view['actuals']['amount'], 'commitment_amount': view['commitments']['amount'],
            'forecast_amount': view['forecasts']['amount']}


def task_wait(view: dict) -> dict | None:
    """``{task_id}`` when the operation has a task and its admission was refused or names a refusal or paused reason."""
    admission = view['admission']
    if view['task_id'] is None or not isinstance(admission, dict):
        return None
    if admission['state'] == 'refused' or admission['reason'] in cost_codes.REFUSAL_REASONS | cost_codes.PAUSED_REASONS:
        return {'task_id': view['task_id']}
    return None


class SpendingReads:
    """The S1 adapter over the public cost owner, the task owner read and the shared scope definition function."""

    def __init__(self, costs: UsageAccounting, tasks: Any, actor: Callable[[], ActorContext], *,
                 cost_scopes: tuple[tuple[str, CostScope], ...] = (), spending_operator: bool = False):
        self.costs, self.tasks, self.actor = costs, tasks, actor
        self.cost_scopes, self.spending_operator = tuple(cost_scopes), spending_operator

    def operator(self) -> bool:
        """The one authority predicate of ``can_configure``, ``allowed_actions`` and SC1: the configured human spending operator."""
        return self.spending_operator and self.actor().kind == 'human'

    def overview(self, context, query) -> ApiRead:
        """SR1: the trusted definitions with their stored state and allowance, the other stored scopes and the operator flag."""
        actor = self.actor()
        definitions = sorted(self.cost_scopes, key=lambda pair: pair[0])
        shown = definitions[:MAX_DEFINITIONS]
        stored = owner_call(self.costs.stored_scopes, actor, tuple((scope.scope_id, scope.document()) for _, scope in shown),
                            excluded=tuple(scope.scope_id for _, scope in definitions), limit=MAX_OTHER_SCOPES)
        operator = self.operator()
        rows = []
        for (name, scope), found in zip(shown, stored['definitions'], strict=True):
            document = scope.document()
            rows.append({'definition': name, 'definition_digest': definition_digest(scope), 'scope_id': document['scope_id'],
                         'provider': document['provider'], 'service': document['service'],
                         'classification': document['classification'],
                         'measurement_basis': document.get('measurement_basis', 'synthetic'), 'currency': document['currency'],
                         'period_start': document['period_start'], 'period_end': document['period_end'], 'unit': document['unit'],
                         'rate_version': document['rate_version'], 'unit_rate': document['unit_rate'], 'state': found['state'],
                         'can_configure': operator and found['state'] == 'not_configured', 'allowance': found['allowance']})
        others = stored['others']
        data = {'definitions': rows, 'definition_count': len(definitions), 'definitions_truncated': len(definitions) > len(rows),
                'other_scopes': [{'scope_id': o['scope_id'], 'configuration': o['configuration'], 'allowance': o['allowance']} for o in others],
                'other_scope_count': stored['other_count'], 'other_scopes_truncated': stored['other_count'] > len(others),
                'spending_operator': operator, 'trusted_operations': list(TRUSTED_OPERATIONS)}
        allowed = ('configure_scope',) if any(row['can_configure'] for row in rows) else ()
        return ApiRead(marked(data), allowed_actions=allowed)

    def operations(self, context, query: Page) -> ApiRead:
        """SR2: one page of operation summaries, newest first, for all scopes or one stored scope."""
        page = owner_call(self.costs.operation_page, self.actor(), scope_id=query.scope, after=query.after, limit=query.limit)
        if page is None:
            raise s1_fault(INVALID_SPENDING_CURSOR)
        query.positions = page['positions']
        data = {'scope': query.scope, 'operations': [summary(view) for view in page['operations']],
                'operation_count': page['operation_count'],
                'next_cursor': encode_cursor(page['positions'][-1]) if page['more'] and page['positions'] else None}
        return ApiRead(marked(data))

    def operation(self, context, operation_id: str) -> ApiRead:
        """SR3: one operation with capped lists, its scope allowance, the trusted operation names and the task wait."""
        view = owner_call(self.costs.operation_view, operation_id, self.actor())
        unresolved, counts, cut = view['unresolved'], {}, {}
        listed = {}
        for name in _UNRESOLVED:
            values = unresolved[name]
            counts[name] = UNREADABLE if values is UNREADABLE else len(values)
            listed[name] = values if values is UNREADABLE else values[:MAX_UNRESOLVED]
            cut[name] = UNREADABLE if values is UNREADABLE else len(values) > MAX_UNRESOLVED
        data = {**view, 'entries': view['entries'][:MAX_ENTRIES], 'entry_count': len(view['entries']),
                'entries_truncated': len(view['entries']) > MAX_ENTRIES,
                'reconciliations': view['reconciliations'][:MAX_RECONCILIATIONS], 'reconciliation_count': len(view['reconciliations']),
                'reconciliations_truncated': len(view['reconciliations']) > MAX_RECONCILIATIONS,
                'meter_recoveries': view['meter_recoveries'][:MAX_RECOVERIES], 'meter_recovery_count': len(view['meter_recoveries']),
                'meter_recoveries_truncated': len(view['meter_recoveries']) > MAX_RECOVERIES,
                'unresolved': listed, 'unresolved_counts': counts, 'unresolved_truncated': cut,
                'trusted_operations': list(TRUSTED_OPERATIONS), 'task_wait': task_wait(view)}
        return ApiRead(marked(data))

    def task(self, context, task_id: str) -> ApiRead:
        """SR4: the newest 100 operation summaries of one existing task and the allowance view of each scope that they name."""
        actor = self.actor()
        try:
            self.tasks.read(task_id, actor)
        except EvidenceError:
            raise s1_fault(cost_codes.COST_TASK_ATTRIBUTION_NOT_FOUND) from None
        except psycopg.Error:
            raise unavailable() from None
        found = owner_call(self.costs.task_operation_views, task_id, actor)
        operations = [summary(view) for view in found['operations']]
        data = {'task_id': task_id, 'operations': operations, 'operation_count': len(operations), 'operations_truncated': False,
                'truncated': found['truncated'], 'limit': found['limit'], 'coverage': found['coverage'],
                'allowances': found['allowances'], 'allowance_count': len(found['allowances']), 'allowances_truncated': False}
        return ApiRead(marked(data))

    def configure(self, context, command: dict) -> ApiRead:
        """SC1: select one named trusted definition through the shared operator path; the receipt holds no amount or rate."""
        actor, payload = self.actor(), command['payload']
        definition, digest = payload['definition'], payload['definition_digest']
        request_digest = hashlib.sha256(canonical({'method': 'configure_cost_scope', 'workspace_id': actor.workspace_id,
                                                   'actor_id': actor.actor_id, 'definition': definition,
                                                   'definition_digest': digest})).hexdigest()
        try:
            result = apply_cost_definition(self.cost_scopes, self.costs, actor, definition,
                                           (OWNER_REQUEST_PREFIX + command['request_id'], request_digest, digest))
        except CostDefinitionRefusal as refusal:
            raise s1_fault(refusal.reason, refusal.current_digest) from None
        except EvidenceError as error:
            raise s1_fault(error.code) if error.code == cost_codes.COST_SCOPE_CONFLICT else unavailable() from None
        except psycopg.Error:
            raise unavailable() from None
        receipt = {'status': result['status'], 'request_id': command['request_id'], 'definition': result['definition'],
                   'scope_id': result['scope_id'], 'definition_digest': result['definition_digest'], 'recorded_at': result['recorded_at']}
        return ApiRead(receipt, receipt=receipt)

    def scope_command(self, document: dict, captures: dict) -> dict:
        """SC1 body after the writer rule: (1) the spending operator, (2) the payload keys and types."""
        if not self.operator():
            raise s1_fault(SPENDING_OPERATOR_REQUIRED)
        payload = document.get('payload')
        if set(document) != {'request_id', 'payload'} or not isinstance(payload, dict) \
                or set(payload) != {'definition', 'definition_digest'} or not _bounded_text(payload['definition']) \
                or not isinstance(payload['definition_digest'], str) or not _DIGEST.fullmatch(payload['definition_digest']):
            raise invalid(INVALID_SPENDING_PAYLOAD)
        return {'request_id': document['request_id'], 'payload': payload}

    def routes(self) -> tuple[Route, ...]:
        """SR1-SR4 and SC1, each through the S12 reply path."""
        return (reply.read('/spending', no_query, self.overview, SHAPES['overview']),
                reply.read('/spending/operations', page_query, self.operations, SHAPES['operations']),
                reply.read('/spending/operations/(?P<operation_id>[^/]+)', operation_query, self.operation, SHAPES['operation']),
                reply.read('/spending/tasks/(?P<task_id>[^/]+)', task_query, self.task, SHAPES['task']),
                reply.command('/spending/scopes', self.scope_command, self.configure, INVALID_SPENDING_PAYLOAD))
