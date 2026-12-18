"""The S16 D1 reads DR1-DR3 and commands DC1-DC3 under ``/api/v1`` (S16 AC1, AC2, AC4-AC6, AC14, AC15).

Every route registers through ``decisions.reply`` (a read with its ``ReplyShape``, a command
behind the admission check), so ``Route.reasons`` is set and the reply budget fits every read.
Parsers check the body in the order of the contract (S16-G2) and return only the first failure.
Executors call only the public owners: ``ScheduledDiscovery``, ``AcquisitionTasks`` (the
composed route and ``scheduled_live_authority``) and ``RuntimeStore``. Owner codes map through
``d1_fault`` to a fixed error with a reason of ``D1_REASONS`` or null. Every read and receipt is
source-free: it holds IDs, versions, codes, counts, times and the operator's own settings.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

import psycopg

from smi_ingestion.adapters.selection import TREND_UNKNOWN
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_runtime import RuntimeStore
from smi_tasks import AcquisitionTasks
from smi_tasks.schedules import (DOCUMENT_BYTES, DOCUMENT_KEYS, KEYWORD_LIMIT, MAX_VERSION, ScheduleConflict, ScheduledDiscovery,
                                 document_bytes, field_valid, keywords_valid)
from smi_tasks.schedules.stored import VALUE_UNREADABLE, readable_zone
from smi_tasks.schedules.timezones import ACCOUNTING_TIMEZONES

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead
from .api.router import Route
from .decisions import reply
from .decisions.faults import head_conflict, invalid, unavailable

NOT_FOUND_REASONS = ('schedule_configuration_not_found',)
CONFLICT_REASONS = ('schedule_configuration_conflict', 'schedule_request_conflict', 'schedule_accounting_timezone_fixed',
                    'schedule_live_activation_active', 'schedule_activation_unchanged', 'keyword_schedule_unconfigured',
                    'live_schedule_route_required')
RECONCILIATION_REASONS = ('schedule_clock_regressed', 'schedule_state_unreadable')
INVALID_REASONS = ('invalid_schedule_request', 'invalid_schedule_head', 'invalid_keyword_schedule', 'invalid_keyword_schedule_timezone',
                   'schedule_keyword_limit_exceeded', 'schedule_document_too_large', 'schedule_activation_confirmation_required',
                   'invalid_schedule_configuration_version')
CONFIGURATION_REASONS = ('schedule_operator_authority_required', 'schedule_tick_authority_required', 'live_discovery_disabled',
                         'offline_task_route_unconfigured')
# The closed reason list of every D1 error, in contract order; the client map has one entry for each.
D1_REASONS = (*NOT_FOUND_REASONS, *CONFLICT_REASONS, *RECONCILIATION_REASONS, *INVALID_REASONS, *CONFIGURATION_REASONS)
RECEIPT_STATUSES = ('saved', 'activated', 'deactivated', 'acknowledged', 'duplicate')
LIVE_AUTHORITY_STATES = ('current', 'out_of_date', 'not_live', 'unreadable')
ACTIONS = ('configure_schedule', 'change_activation', 'tick_schedule')

CONFIGURATION_SUMMARIES = 20
DEFAULTS = {'timezone': 'UTC', 'daily_at': '09:00', 'lookback_days': 7, 'daily_allowance': 50, 'keywords': []}
_VERSION_PATH = re.compile(r'[1-9][0-9]{0,9}')

DR1_SHAPE = reply.ReplyShape(VALUE_UNREADABLE, lists=(
    reply.CappedList(('occurrences',), frozenset({'occurrence_id'}), 'occurrence_count', 'occurrences_truncated'),
    reply.CappedList(('configurations',), frozenset({'version'}), 'configuration_count', 'configurations_truncated')))
DR2_SHAPE = reply.ReplyShape(VALUE_UNREADABLE)
DR3_SHAPE = reply.ReplyShape(VALUE_UNREADABLE, lists=(
    reply.CappedList(('instances',), frozenset({'instance_id'}), 'instance_count', 'instances_truncated'),))
SHAPES = {'schedules': DR1_SHAPE, 'configuration': DR2_SHAPE, 'runtime_health': DR3_SHAPE}


def unreadable() -> dict[str, str]:
    """The D1 unreadable value."""
    return reply.unreadable(VALUE_UNREADABLE)


def d1_fault(error: EvidenceError) -> ApiFault:
    """Map one owner code: the listed codes first, then the ``not_found`` and ``invalid_`` prefixes, else 503 ``unavailable``."""
    code = error.code
    if isinstance(error, ScheduleConflict):
        return head_conflict(code, error.expected, error.current)
    if code in NOT_FOUND_REASONS:
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': code})
    if code in CONFLICT_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': code})
    if code in RECONCILIATION_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_OPERATOR_RECONCILIATION, detail={'reason': code})
    if code in INVALID_REASONS:
        return invalid(code)
    if code in CONFIGURATION_REASONS:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail={'reason': code})
    if code.endswith('not_found'):
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': None})
    if code.startswith('invalid_'):
        return invalid()
    return unavailable()


def read_call(operation: Callable[..., Any], *args, **options) -> Any:
    """Run one owner read; an owner code maps by ``d1_fault``, a database or file error is 503 with reason null."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise d1_fault(error) from None
    except (psycopg.Error, OSError):
        raise unavailable() from None


def command_call(operation: Callable[..., Any], *args, **options) -> Any:
    """Run one owner command; an owner code maps by ``d1_fault``. Any other failure reaches the router (503, retry
    ``unknown-external-response``), because the command may have written."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise d1_fault(error) from None


# Parsers.

def no_query(document: dict, captures: dict) -> None:
    """DR1 and DR3: no query key."""
    if document:
        raise invalid()


def configuration_query(document: dict, captures: dict) -> int:
    """DR2: the path version is decimal 1-2,147,483,647 (no sign, no leading zero, at most 10 digits); no query key."""
    if document:
        raise invalid()
    raw = captures['version']
    if not _VERSION_PATH.fullmatch(raw) or int(raw) > MAX_VERSION:
        raise invalid('invalid_schedule_configuration_version')
    return int(raw)


def _envelope(document: dict, *, head: bool) -> tuple[str, dict, int | None]:
    """Steps 2a and 2b: the body shape, then ``expected_head`` (S16-G2). The router has checked the keys and ``request_id``."""
    if 'target' in document or not isinstance(document.get('payload'), dict) or not head and 'expected_head' in document:
        raise invalid('invalid_schedule_request')
    expected = None
    if head:
        expected = document.get('expected_head')
        if type(expected) is not int or not 0 <= expected <= MAX_VERSION:
            raise invalid('invalid_schedule_head')
    return document['request_id'], document['payload'], expected


_TYPES: dict[str, Callable[[Any], bool]] = {
    'timezone': lambda value: isinstance(value, str), 'daily_at': lambda value: isinstance(value, str),
    'lookback_days': lambda value: type(value) is int, 'daily_allowance': lambda value: type(value) is int,
    'keywords': lambda value: isinstance(value, list)}


def configuration_command(document: dict, captures: dict) -> dict:
    """DC1: the request error steps 2-8 of the contract, in order; only the first failure is returned."""
    request_id, payload, head = _envelope(document, head=True)
    if set(payload) != set(DOCUMENT_KEYS) or not all(_TYPES[name](payload[name]) for name in DOCUMENT_KEYS):
        raise invalid('invalid_schedule_request')
    if document_bytes(payload) > DOCUMENT_BYTES:
        raise invalid('schedule_document_too_large')
    if len(payload['keywords']) > KEYWORD_LIMIT:
        raise invalid('schedule_keyword_limit_exceeded')
    if not keywords_valid(payload['keywords']) or not all(field_valid(name, payload[name]) for name in ('lookback_days', 'daily_allowance', 'daily_at')):
        raise invalid('invalid_keyword_schedule')
    if readable_zone(payload['timezone']) is None:
        raise invalid('invalid_keyword_schedule_timezone')
    return {'request_id': request_id, 'expected_head': head, 'document': payload}


def activation_command(document: dict, captures: dict) -> dict:
    """DC2: payload exactly ``mode`` (``live`` or ``offline``) and ``confirmed`` (must be true)."""
    request_id, payload, head = _envelope(document, head=True)
    if set(payload) != {'mode', 'confirmed'} or payload['mode'] not in ('live', 'offline'):
        raise invalid('invalid_schedule_request')
    if payload['confirmed'] is not True:
        raise invalid('schedule_activation_confirmation_required')
    return {'request_id': request_id, 'expected_head': head, 'live': payload['mode'] == 'live'}


def tick_command(document: dict, captures: dict) -> dict:
    """DC3: payload ``{}`` and no ``expected_head``."""
    request_id, payload, _ = _envelope(document, head=False)
    if payload:
        raise invalid('invalid_schedule_request')
    return {'request_id': request_id}


def receipt(status: str, version: Any, mode: Any, *, created: list[str] | None = None, missed: int | None = None,
            reason: str | None = None) -> ApiRead:
    """The D1 receipt: status, version, mode, created occurrence IDs, missed days and the no-occurrence reason only."""
    data = {'status': status, 'version': version, 'mode': mode, 'created_occurrence_ids': created,
            'missed_days_not_replayed': missed, 'no_occurrence_reason': reason}
    return ApiRead(data, receipt=data)


def _owner_unreadable(value: Any) -> Any:
    """Replace each unreadable value of another owner (the runtime record) with the D1 unreadable value."""
    if isinstance(value, dict):
        if set(value) == {'state', 'code'} and value['state'] == 'unreadable':
            return unreadable()
        return {key: _owner_unreadable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_owner_unreadable(item) for item in value]
    return value


class ScheduleReads:
    """The DR1-DR3 and DC1-DC3 executors for the actor that ``reviewer`` gives at request time."""

    def __init__(self, schedules: ScheduledDiscovery, tasks: AcquisitionTasks, runtime: RuntimeStore, reviewer: Callable[[], ActorContext], *,
                 schedule_operator: bool, health_clock: Callable[[], datetime] | None = None):
        self.schedules, self.tasks, self.runtime, self.reviewer = schedules, tasks, runtime, reviewer
        self.schedule_operator = schedule_operator
        self.health_clock = health_clock or (lambda: datetime.now(UTC))

    # Reads.

    def schedule(self, context, query) -> ApiRead:
        """DR1: settings, versions, allowance, occurrences, route basis, live authority and actions."""
        view = read_call(self.schedules.read, self.reviewer())
        versions = view['configurations']
        current = versions[-1] if versions else None
        mode = current['mode'] if current else None
        occurrences = [{'occurrence_id': item['occurrence_id'], 'configuration_version': item['configuration_version'],
                        'keyword_key': item['keyword_key'], 'accounting_day': item['accounting_day'], 'status': item['status'],
                        'reason': item['reason'], 'recorded_at': item['recorded_at'],
                        'task': {'task_id': item['task_id'], 'status': item['task']['status'], 'outcome': item['task']['outcome']}
                        if item['task'] else None}
                       for item in view['occurrences']]
        data = {'version': view['version'], 'accounting_timezone': view['accounting_timezone'], 'cadence': view['cadence'],
                'catch_up': view['catch_up'], 'last_tick_at': view['last_tick_at'], 'mode': mode,
                'live_authority': self._live_authority(current),
                'current': None if current is None else {
                    'version': current['version'], 'document': current['document'], 'digest': current['digest'],
                    'operator_id': current['operator_id'], 'recorded_at': current['recorded_at'], 'route_authority': current['route_authority']},
                'defaults': DEFAULTS, 'keyword_limit': KEYWORD_LIMIT, 'accounting_timezones': list(ACCOUNTING_TIMEZONES),
                'allowance': view['daily_allowance'],
                'occurrences': occurrences, 'occurrence_count': view['occurrence_count'],
                'occurrences_truncated': view['occurrence_count'] > len(occurrences),
                'configurations': [{key: item[key] for key in ('version', 'digest', 'operator_id', 'recorded_at', 'mode')}
                                   for item in reversed(versions[-CONFIGURATION_SUMMARIES:])],
                'configuration_count': view['configuration_count'],
                'configurations_truncated': view['configuration_count'] > CONFIGURATION_SUMMARIES,
                'route_basis': self._route_basis(), 'schedule_operator': self.schedule_operator,
                'live_discovery_enabled': self.tasks.live_discovery_enabled is True}
        return ApiRead(data, allowed_actions=self._actions(view['version'], mode))

    def _actions(self, version: int, mode: Any) -> tuple[str, ...]:
        if not self.schedule_operator:
            return ()
        actions = []
        if version == 0 or mode == 'offline':
            actions.append('configure_schedule')
        if version >= 1:
            actions.append('change_activation')
            if mode in ('live', 'offline'):
                actions.append('tick_schedule')
        return tuple(actions)

    def _live_authority(self, current: dict | None) -> dict[str, Any]:
        """S16-G7: ``current``, ``out_of_date`` (with the refusal code of the next tick), ``not_live`` or ``unreadable``."""
        if current is None or current['mode'] == 'offline':
            return {'state': 'not_live', 'reason': None}
        if current['mode'] != 'live':
            return {'state': 'unreadable', 'reason': None}
        reason = read_call(self.tasks.scheduled_live_authority, current['route_authority'])
        return {'state': 'current' if reason is None else 'out_of_date', 'reason': reason}

    def _route_basis(self) -> dict[str, Any] | None:
        """The composed offline route: its route, version, limits and selection policy; trend is always unknown."""
        route = self.tasks.route
        if route is None:
            return None
        try:
            name: Any = route.snapshot()[2]['adapter']
        except (EvidenceError, OSError):
            name = unreadable()
        return {'route': name, 'route_version': route.version, 'limits': asdict(route.limits),
                'selection_policy': route.selection.document() if route.selection is not None else None, 'trend': TREND_UNKNOWN}

    def configuration(self, context, version: int) -> ApiRead:
        """DR2: one configuration version with its document and authority."""
        return ApiRead(read_call(self.schedules.read_configuration, version, self.reviewer()))

    def runtime_health(self, context, query) -> ApiRead:
        """DR3: the runtime health projection, ``checked_at``, the instance count and the truncated flag."""
        now = self.health_clock()
        health = read_call(self.runtime.health, now)
        count = read_call(self.runtime.instance_count)
        data = _owner_unreadable(health)
        return ApiRead({**data, 'checked_at': now.isoformat(), 'instance_count': count,
                        'instances_truncated': count > len(data['instances'])})

    # Commands.

    def configure(self, context, command: dict) -> ApiRead:
        found = command_call(self.schedules.save_settings, command['document'], self.reviewer(),
                             expected_version=command['expected_head'], request_id=command['request_id'])
        return receipt(found['status'], found['version'], found['mode'])

    def activation(self, context, command: dict) -> ApiRead:
        found = command_call(self.schedules.change_activation, self.reviewer(), expected_version=command['expected_head'],
                             live=command['live'], request_id=command['request_id'])
        return receipt(found['status'], found['version'], found['mode'])

    def tick(self, context, command: dict) -> ApiRead:
        found = command_call(self.schedules.tick, self.reviewer(), readable_mode=True)
        view = found['schedule']
        mode = view['configurations'][-1]['mode'] if view['configurations'] else None
        return receipt('acknowledged', view['version'], mode, created=[item['occurrence_id'] for item in found['created_occurrences']],
                       missed=found['missed_days_not_replayed'], reason=found['no_occurrence_reason'])

    def routes(self) -> tuple[Route, ...]:
        return (reply.read('/schedules', no_query, self.schedule, DR1_SHAPE),
                reply.read('/schedules/configurations/(?P<version>[^/]+)', configuration_query, self.configuration, DR2_SHAPE),
                reply.read('/runtime/health', no_query, self.runtime_health, DR3_SHAPE),
                reply.command('/schedules/configuration', configuration_command, self.configure),
                reply.command('/schedules/activation', activation_command, self.activation),
                reply.command('/schedules/tick', tick_command, self.tick))
