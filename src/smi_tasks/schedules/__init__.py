"""Versioned registered keyword authority and bounded daily task composition."""

from collections.abc import Callable
from datetime import datetime, time, timedelta, timezone
import uuid
import hashlib
import json
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any
from zoneinfo import ZoneInfo

from psycopg.types.json import Jsonb, set_json_loads

from .allowance import ScheduledPostAllowance
from .stored import UNPARSED, allowance_valid, bounded, day as stored_day, instant, parse_instant, readable_zone, unreadable
from .timezones import ACCOUNTING_TIMEZONE_SET

from smi_ingestion.adapters.tiktok_keyword import ROUTE as LIVE_ROUTE
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import marked_loads

if TYPE_CHECKING:
    from smi_tasks import AcquisitionTasks


# The largest number of keywords of one configuration (S16-A01); the D1 adapter and the client read it.
KEYWORD_LIMIT = 10
# The D1 document bound (S16-Q4): the largest encoded document that a D1 command accepts and a read shows.
DOCUMENT_BYTES = 262_144
DOCUMENT_KEYS = ('timezone', 'daily_at', 'lookback_days', 'daily_allowance', 'keywords')
# The closed reasons of a tick that creates no occurrence, in the order of the owner rule (S16-G6).
NO_KEYWORDS, BEFORE_DAILY_AT, ALREADY_CREATED_TODAY = 'no_keywords', 'before_daily_at', 'already_created_today'
NO_OCCURRENCE_REASONS = (NO_KEYWORDS, BEFORE_DAILY_AT, ALREADY_CREATED_TODAY)
SCHEDULE_STATE_UNREADABLE = 'schedule_state_unreadable'
MAX_VERSION = 2_147_483_647
_DAILY_AT = re.compile(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]')
_KEY = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}')
# Tolerant selects: times as text, so a stored time that Python cannot hold never raises in the driver.
_VERSION_SQL = ('SELECT version,document,digest,operator_id,recorded_at::text AS recorded_at,route_authority '
                'FROM keyword_schedule_configurations WHERE workspace_id=%s AND version=%s')
_VERSIONS_SQL = ('SELECT version,document,digest,operator_id,recorded_at::text AS recorded_at,route_authority '
                 'FROM keyword_schedule_configurations WHERE workspace_id=%s ORDER BY version')
_OCCURRENCES_SQL = ('SELECT id,configuration_version,keyword_key,accounting_day::text AS accounting_day,context,status,reason,'
                    'initiator_id,initiator_kind,recorded_at::text AS recorded_at,task_id FROM keyword_schedule_occurrences '
                    'WHERE workspace_id=%s ORDER BY accounting_day DESC,keyword_key LIMIT 100')
_OCCURRENCE_SQL = ('SELECT id,configuration_version,keyword_key,accounting_day::text AS accounting_day,context,status,reason,'
                   'initiator_id,initiator_kind,recorded_at::text AS recorded_at,task_id FROM keyword_schedule_occurrences '
                   'WHERE id=%s AND workspace_id=%s')


class ScheduleConflict(EvidenceError):
    """``schedule_configuration_conflict`` with the expected and the current version (a D1 head conflict)."""

    def __init__(self, expected: int, current: int):
        super().__init__('schedule_configuration_conflict')
        self.expected, self.current = expected, current


def configuration_mode(route_authority: Any) -> str:
    """The one mode predicate of a stored ``route_authority`` (S16 gap 3, S16-G1).

    None is ``offline``; an intact object of bounded depth (``stored.bounded``) whose ``route`` is a
    non-empty string is ``live``; every other value (``{}``, ``[]``, a scalar, an object without
    ``route``, a damaged or too deep object) is ``unreadable``. ``authority_view`` shows only a ``live`` value.
    """
    if route_authority is None:
        return 'offline'
    if (isinstance(route_authority, dict) and bounded(route_authority) and isinstance(route_authority.get('route'), str)
            and route_authority['route']):
        return 'live'
    return 'unreadable'


def mode_value(mode: str) -> Any:
    """A mode for a read or a receipt: ``live``, ``offline`` or the unreadable value."""
    return unreadable() if mode == 'unreadable' else mode


def _count(value: Any, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def keyword_valid(keyword: Any) -> bool:
    """Whether one keyword entry passes the owner rules (shape, ``key``, ``query``, ``subject_ids``); uniqueness is separate."""
    return (isinstance(keyword, dict) and set(keyword) == {'key', 'query', 'subject_ids'}
            and isinstance(keyword['key'], str) and _KEY.fullmatch(keyword['key']) is not None
            and isinstance(keyword['query'], str) and bool(keyword['query'].strip()) and len(keyword['query']) <= 500
            and isinstance(keyword['subject_ids'], list) and 1 <= len(keyword['subject_ids']) <= 30
            and all(isinstance(s, str) and s.strip() and len(s) <= 500 for s in keyword['subject_ids'])
            and len(set(keyword['subject_ids'])) == len(keyword['subject_ids']))


def keywords_valid(keywords: Any) -> bool:
    """Whether the keyword list passes the owner rules: at most ``KEYWORD_LIMIT`` valid entries with unique keys and queries."""
    if not isinstance(keywords, list) or len(keywords) > KEYWORD_LIMIT:
        return False
    keys, queries = set(), set()
    for keyword in keywords:
        if not keyword_valid(keyword) or keyword['key'] in keys or keyword['query'].strip().casefold() in queries:
            return False
        keys.add(keyword['key'])
        queries.add(keyword['query'].strip().casefold())
    return True


def field_valid(name: str, value: Any) -> bool:
    """Whether one document field other than ``timezone`` passes the owner rule."""
    if name == 'daily_at':
        return isinstance(value, str) and _DAILY_AT.fullmatch(value) is not None
    if name == 'lookback_days':
        return _count(value, 1, 30)
    if name == 'daily_allowance':
        return allowance_valid(value)
    return keywords_valid(value)


def document_bytes(document: Any) -> int:
    """The encoded size of a document: UTF-8 JSON without spaces and without ASCII escapes (the D1 response encoding)."""
    return len(json.dumps(document, ensure_ascii=False, separators=(',', ':')).encode())


def document_view(document: Any) -> Any:
    """A stored document for a read: each field that the owner rules refuse is the unreadable value, and a document
    above ``DOCUMENT_BYTES`` is the unreadable value as a whole (S16 AC14, S16-Q4).

    The damage check comes before the byte measure: a field that is damaged or deeper than ``stored.MAX_DEPTH``
    (``stored.bounded``) counts as the unreadable value, so the measure never encodes a damaged value.
    """
    if not isinstance(document, dict) or set(document) != set(DOCUMENT_KEYS):
        return unreadable()
    view = {name: document[name] if bounded(document[name]) else unreadable() for name in DOCUMENT_KEYS}
    if document_bytes(view) > DOCUMENT_BYTES:
        return unreadable()
    if document_readable(view):
        return view
    return {name: view[name] if (readable_zone(view[name]) is not None if name == 'timezone' else field_valid(name, view[name]))
            else unreadable() for name in DOCUMENT_KEYS}


def document_readable(document: Any) -> bool:
    """Whether a stored document is readable state: it passes every owner rule (``_validate``) and is at most
    ``DOCUMENT_BYTES`` encoded bytes (S16-R1-C2). The measure runs after ``_validate``, so it encodes only an owner-valid
    document, never a damaged value. The commands (``_command``, ``tick``) refuse a current document that is not readable."""
    try:
        ScheduledDiscovery._validate(document)
    except EvidenceError:
        return False
    return document_bytes(document) <= DOCUMENT_BYTES


def authority_view(route_authority: Any) -> Any:
    """A stored ``route_authority`` for a read: null, a live authority (``configuration_mode`` ``live``) unchanged, else the
    unreadable value (S16-R1-C3: also an empty object, an object without ``route`` and an empty route)."""
    if route_authority is None:
        return None
    return route_authority if configuration_mode(route_authority) == 'live' else unreadable()


def request_digest(body: dict[str, Any]) -> str:
    """The D1 request digest: sha256 of the canonical JSON of the received body (sorted keys, no spaces, UTF-8)."""
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def migrate(db: Database) -> None:
    """Install schedule-owned configuration and occurrence history after task tables."""
    with db.connect() as connection:
        connection.execute(Path(__file__).with_name('schema.sql').read_text())


def require_occurrence(workspace_id: str, occurrence_id: str, actor: ActorContext, *, connection) -> dict[str, Any]:
    """Reopen schedule-owned authority on the admission transaction; caller text grants none."""
    actor.require_workspace(workspace_id)
    row = connection.execute('SELECT * FROM keyword_schedule_occurrences WHERE id=%s AND workspace_id=%s FOR UPDATE',
                             (occurrence_id, workspace_id)).fetchone()
    if row is None:
        raise EvidenceError('schedule_occurrence_not_found')
    if row['initiator_id'] != actor.actor_id or row['initiator_kind'] != actor.kind:
        raise EvidenceError('schedule_occurrence_actor_conflict')
    if row['status'] == 'refused':
        raise EvidenceError('schedule_occurrence_refused')
    return row['context']


class ScheduledDiscovery:
    """Configure and tick one local daily keyword schedule; collection stays in the worker.

    The task owner is injected so schedule SQL remains here and task admission is
    composed through its public interface. The clock is trusted operator wiring.
    """

    def __init__(self, tasks: 'AcquisitionTasks', *, clock: Callable[[], datetime] | None = None):
        self.tasks = tasks
        self.db, self.workspace_id = tasks.db, tasks.workspace_id
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def migrate(self) -> None:
        """Install only schedule-owned tables; task migrations must already be installed."""
        migrate(self.db)

    def _now(self) -> datetime:
        now = self.clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise EvidenceError('invalid_schedule_clock')
        return now.astimezone(timezone.utc)

    @staticmethod
    def _validate(document: dict[str, Any]) -> dict[str, Any]:
        if (not isinstance(document, dict) or set(document) != set(DOCUMENT_KEYS) or not isinstance(document['timezone'], str)
                or not all(field_valid(name, document[name]) for name in DOCUMENT_KEYS[1:])):
            raise EvidenceError('invalid_keyword_schedule')
        if readable_zone(document['timezone']) is None:
            raise EvidenceError('invalid_keyword_schedule_timezone')
        return json.loads(json.dumps(document))

    def configure(self, document: dict[str, Any], actor: ActorContext, *, expected_version: int, live: bool = False) -> dict[str, Any]:
        """Save a successor configuration under operator authority, retaining every old version.

        The accounting timezone is fixed by the first configuration. Stable keyword
        keys and day identities survive query edits, removal and later re-registration.
        Explicit live activation pins exact operator route configuration; the default
        saves offline authority, independently of the process route or runtime gates.
        """
        actor.require_workspace(self.workspace_id)
        self.tasks.authority.require_schedule_operator(actor)
        document = self._validate(document)
        if type(expected_version) is not int or expected_version < 0:
            raise EvidenceError('schedule_configuration_conflict')
        if type(live) is not bool:
            raise EvidenceError('invalid_live_schedule_activation')
        route_authority = None
        if live:
            if self.tasks.live_discovery_enabled is not True:
                raise EvidenceError('live_discovery_disabled')
            if self.tasks.route is None:
                raise EvidenceError('offline_task_route_unconfigured')
            route_authority = self.tasks.route.discovery_authority()
            if route_authority['route'] != LIVE_ROUTE:
                raise EvidenceError('live_schedule_route_required')
        digest_input = {'document': document, 'route_authority': route_authority} if live else document
        digest = hashlib.sha256(json.dumps(digest_input, sort_keys=True).encode()).hexdigest()
        with self.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', ('keyword-schedule:' + self.workspace_id,))
            connection.execute('INSERT INTO keyword_schedules(workspace_id,accounting_timezone) VALUES (%s,%s) ON CONFLICT DO NOTHING',
                               (self.workspace_id, document['timezone']))
            schedule = connection.execute('SELECT * FROM keyword_schedules WHERE workspace_id=%s FOR UPDATE', (self.workspace_id,)).fetchone()
            if schedule['current_version'] != expected_version:
                raise EvidenceError('schedule_configuration_conflict')
            if schedule['accounting_timezone'] != document['timezone']:
                raise EvidenceError('schedule_accounting_timezone_fixed')
            now = self._now()
            if schedule['last_tick_at'] and now < schedule['last_tick_at']:
                raise EvidenceError('schedule_clock_regressed')
            version = expected_version + 1
            connection.execute('INSERT INTO keyword_schedule_configurations(workspace_id,version,document,digest,operator_id,recorded_at,route_authority) VALUES (%s,%s,%s,%s,%s,%s,%s)',
                               (self.workspace_id, version, Jsonb(document), digest, actor.actor_id, now, Jsonb(route_authority)))
            connection.execute('UPDATE keyword_schedules SET current_version=%s WHERE workspace_id=%s', (version, self.workspace_id))
            ScheduledPostAllowance.configure_day(connection, self.workspace_id, now.astimezone(ZoneInfo(document['timezone'])).date(), document, version)
        return self.read(actor)

    def save_settings(self, document: dict[str, Any], actor: ActorContext, *, expected_version: int, request_id: str) -> dict[str, Any]:
        """DC1: save the settings and keywords as a new offline version; the mode never changes (S16-Q1).

        Refused while the mode is live (``schedule_live_activation_active``). Returns the D1
        receipt ``{status, version, mode}`` with status ``saved`` or ``duplicate``.
        """
        document = self._validate(document)
        body = {'command': 'configure', 'document': document, 'expected_head': expected_version}
        return self._command('configure', body, actor, expected_version, request_id, document=document)

    def change_activation(self, actor: ActorContext, *, expected_version: int, live: bool, request_id: str) -> dict[str, Any]:
        """DC2: save the current document again with the live route authority (``live``) or with none (offline).

        Returns the D1 receipt ``{status, version, mode}`` with status ``activated``,
        ``deactivated`` or ``duplicate``. Offline is accepted when only the mode is unreadable.
        """
        if type(live) is not bool:
            raise EvidenceError('invalid_live_schedule_activation')
        body = {'command': 'activation', 'expected_head': expected_version, 'mode': 'live' if live else 'offline'}
        return self._command('activation', body, actor, expected_version, request_id, live=live)

    def _command(self, command: str, body: dict[str, Any], actor: ActorContext, expected_version: int, request_id: str, *,
                 document: dict[str, Any] | None = None, live: bool = False) -> dict[str, Any]:
        """The D1 command order (S16 AC4): authority, the saved request, the timezone, unreadable state, the head, the rules, the clock."""
        actor.require_workspace(self.workspace_id)
        self.tasks.authority.require_schedule_operator(actor)
        if type(expected_version) is not int or not 0 <= expected_version <= MAX_VERSION:
            raise EvidenceError('invalid_schedule_head')
        try:
            if not isinstance(request_id, str) or str(uuid.UUID(request_id)) != request_id:
                raise ValueError('request id')
        except ValueError:
            raise EvidenceError('invalid_schedule_request') from None
        identity, digest = f'd1:{command}:{request_id}', request_digest(body)
        with self.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', ('keyword-schedule:' + self.workspace_id,))
            cursor = connection.cursor()
            set_json_loads(marked_loads, cursor)
            saved = cursor.execute('SELECT version,request_digest,route_authority FROM keyword_schedule_configurations '
                                   'WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, identity)).fetchone()
            if saved is not None:
                if saved['request_digest'] != digest:
                    raise EvidenceError('schedule_request_conflict')
                return {'status': 'duplicate', 'version': saved['version'], 'mode': mode_value(configuration_mode(saved['route_authority']))}
            schedule = cursor.execute('SELECT accounting_timezone,current_version,last_tick_at::text AS last_tick_at '
                                      'FROM keyword_schedules WHERE workspace_id=%s FOR UPDATE', (self.workspace_id,)).fetchone()
            version = schedule['current_version'] if schedule else 0
            current = cursor.execute(_VERSION_SQL, (self.workspace_id, version)).fetchone() if version else None
            if document is not None and document['timezone'] not in ACCOUNTING_TIMEZONE_SET and (
                    schedule is None or document['timezone'] != schedule['accounting_timezone']):
                raise EvidenceError('invalid_keyword_schedule_timezone')
            mode = configuration_mode(current['route_authority']) if current else None
            last_tick = parse_instant(schedule['last_tick_at']) if schedule else None
            damaged = schedule is not None and (readable_zone(schedule['accounting_timezone']) is None or last_tick is UNPARSED or current is None
                                                or not document_readable(current['document']) or not isinstance(parse_instant(current['recorded_at']), datetime))
            if damaged or mode == 'unreadable' and (command == 'configure' or live):
                raise EvidenceError(SCHEDULE_STATE_UNREADABLE)
            if expected_version != version:
                raise ScheduleConflict(expected_version, version)
            route_authority = None
            if document is not None:
                if mode == 'live':
                    raise EvidenceError('schedule_live_activation_active')
                if schedule is not None and schedule['accounting_timezone'] != document['timezone']:
                    raise EvidenceError('schedule_accounting_timezone_fixed')
                saved_document, status = document, 'saved'
            else:
                if current is None:
                    raise EvidenceError('keyword_schedule_unconfigured')
                if mode == ('live' if live else 'offline'):
                    raise EvidenceError('schedule_activation_unchanged')
                if live:
                    route_authority = self._live_authority()
                saved_document, status = json.loads(json.dumps(current['document'])), 'activated' if live else 'deactivated'
            now = self._now()
            if isinstance(last_tick, datetime) and now < last_tick:
                raise EvidenceError('schedule_clock_regressed')
            saved_version = self._insert(connection, saved_document, route_authority, actor, now, version, identity, digest)
        return {'status': status, 'version': saved_version, 'mode': 'live' if route_authority is not None else 'offline'}

    def _live_authority(self) -> dict[str, Any]:
        """The live route authority of a live save, behind the live gates (the rule of ``configure``)."""
        if self.tasks.live_discovery_enabled is not True:
            raise EvidenceError('live_discovery_disabled')
        if self.tasks.route is None:
            raise EvidenceError('offline_task_route_unconfigured')
        route_authority = self.tasks.route.discovery_authority()
        if route_authority['route'] != LIVE_ROUTE:
            raise EvidenceError('live_schedule_route_required')
        return route_authority

    def _insert(self, connection, document: dict[str, Any], route_authority: dict[str, Any] | None, actor: ActorContext, now: datetime,
                version: int, identity: str | None, digest: str | None) -> int:
        """Insert the next version with its request identity and pin the cap of the current day (the rule of ``configure``)."""
        digest_input = {'document': document, 'route_authority': route_authority} if route_authority is not None else document
        configuration_digest = hashlib.sha256(json.dumps(digest_input, sort_keys=True).encode()).hexdigest()
        connection.execute('INSERT INTO keyword_schedules(workspace_id,accounting_timezone) VALUES (%s,%s) ON CONFLICT DO NOTHING',
                           (self.workspace_id, document['timezone']))
        connection.execute('INSERT INTO keyword_schedule_configurations(workspace_id,version,document,digest,operator_id,recorded_at,route_authority,'
                           'request_id,request_digest) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                           (self.workspace_id, version + 1, Jsonb(document), configuration_digest, actor.actor_id, now, Jsonb(route_authority),
                            identity, digest))
        connection.execute('UPDATE keyword_schedules SET current_version=%s WHERE workspace_id=%s', (version + 1, self.workspace_id))
        ScheduledPostAllowance.configure_day(connection, self.workspace_id, now.astimezone(ZoneInfo(document['timezone'])).date(), document, version + 1)
        return version + 1

    def read(self, actor: ActorContext) -> dict[str, Any]:
        """Read current settings, immutable versions and the latest 100 occurrence dispositions.

        A damaged stored value reads as the unreadable value (S16 AC14). ``occurrence_count``
        counts every occurrence and ``configuration_count`` every version of the workspace.
        """
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            cursor = connection.cursor()
            set_json_loads(marked_loads, cursor)
            schedule = cursor.execute('SELECT accounting_timezone,current_version,last_tick_at::text AS last_tick_at FROM keyword_schedules WHERE workspace_id=%s',
                                      (self.workspace_id,)).fetchone()
            configurations = cursor.execute(_VERSIONS_SQL, (self.workspace_id,)).fetchall()
            occurrences = cursor.execute(_OCCURRENCES_SQL, (self.workspace_id,)).fetchall()
            occurrence_count = cursor.execute('SELECT count(*) AS n FROM keyword_schedule_occurrences WHERE workspace_id=%s',
                                              (self.workspace_id,)).fetchone()['n']
            zone = readable_zone(schedule['accounting_timezone']) if schedule else None
            daily_allowance = None
            if schedule:
                daily_allowance = ScheduledPostAllowance(self.db, self.workspace_id).read(
                    self._now().astimezone(zone).date(), actor, connection=connection) if zone else unreadable()
        versions = [self._version(row) for row in configurations]
        current = configurations[-1]['route_authority'] if configurations else None
        return {'workspace_id': self.workspace_id, 'version': schedule['current_version'] if schedule else 0,
                'document': versions[-1]['document'] if versions else None,
                'accounting_timezone': (schedule['accounting_timezone'] if zone else unreadable()) if schedule else None,
                'last_tick_at': instant(schedule['last_tick_at']) if schedule else None,
                'cadence': 'daily-local-v1', 'live_activation': bool(configurations) and configuration_mode(current) == 'live',
                'allowance_enforcement': 'atomic_unique_new_posts', 'daily_allowance': daily_allowance,
                'catch_up': 'current_day_only', 'configurations': versions, 'configuration_count': len(versions),
                'occurrences': [self._occurrence(row, actor) for row in occurrences], 'occurrence_count': occurrence_count}

    def read_configuration(self, version: int, actor: ActorContext) -> dict[str, Any]:
        """Read one configuration version (DR2); an unknown version is ``schedule_configuration_not_found``."""
        actor.require_workspace(self.workspace_id)
        if type(version) is not int or not 1 <= version <= MAX_VERSION:
            raise EvidenceError('invalid_schedule_configuration_version')
        with self.db.connect() as connection:
            cursor = connection.cursor()
            set_json_loads(marked_loads, cursor)
            row = cursor.execute(_VERSION_SQL, (self.workspace_id, version)).fetchone()
        if row is None:
            raise EvidenceError('schedule_configuration_not_found')
        return self._version(row)

    @staticmethod
    def _version(row) -> dict[str, Any]:
        return {'version': row['version'], 'document': document_view(row['document']), 'digest': row['digest'],
                'operator_id': row['operator_id'], 'recorded_at': instant(row['recorded_at']),
                'route_authority': authority_view(row['route_authority']), 'mode': mode_value(configuration_mode(row['route_authority']))}

    def read_occurrence(self, occurrence_id: str, actor: ActorContext) -> dict[str, Any]:
        """Reopen an exact historical occurrence beyond the bounded recent list."""
        actor.require_workspace(self.workspace_id)
        occurrence_id = str(uuid.UUID(occurrence_id))
        with self.db.connect() as connection:
            cursor = connection.cursor()
            set_json_loads(marked_loads, cursor)
            row = cursor.execute(_OCCURRENCE_SQL, (occurrence_id, self.workspace_id)).fetchone()
        if row is None:
            raise EvidenceError('schedule_occurrence_not_found')
        return self._occurrence(row, actor)

    def _occurrence(self, row, actor):
        task_id = str(row['task_id']) if row['task_id'] else None
        context = row['context']
        return {'occurrence_id': str(row['id']), 'configuration_version': row['configuration_version'],
                'keyword_key': row['keyword_key'], 'accounting_day': stored_day(row['accounting_day']),
                'context': context if isinstance(context, dict) and bounded(context) else unreadable(), 'status': row['status'], 'reason': row['reason'],
                'initiator': {'actor_id': row['initiator_id'], 'kind': row['initiator_kind']},
                'recorded_at': instant(row['recorded_at']), 'task_id': task_id,
                'task': self.tasks.read(task_id, actor) if task_id else None}

    def tick(self, actor: ActorContext, *, readable_mode: bool = False) -> dict[str, Any]:
        """Acknowledge at most ten current-day occurrences atomically, without collection.

        Earlier unticked days are never replayed. Refused occurrences keep their
        disposition for that day; edits and restarts cannot retry them as new work.
        A current state that cannot be read (a head without its version row, a document that
        ``document_readable`` refuses, accounting timezone, last tick, recorded time, or a damaged
        or too deep ``route_authority``) is ``schedule_state_unreadable``
        before any write. When the tick
        creates no occurrence, ``no_occurrence_reason`` is ``no_keywords``,
        ``before_daily_at`` or ``already_created_today`` (in this order); else it is None.
        With ``readable_mode`` (the D1 command DC3), a stored ``route_authority`` whose mode is
        ``unreadable`` is also ``schedule_state_unreadable``; without it, such an authority keeps
        the rule before S16 (a refused occurrence).
        """
        actor.require_workspace(self.workspace_id)
        self.tasks.authority.require_schedule_tick(actor)
        created = []
        with self.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', ('keyword-schedule:' + self.workspace_id,))
            schedule = connection.execute('SELECT accounting_timezone,current_version,last_tick_at::text AS last_tick_at '
                                          'FROM keyword_schedules WHERE workspace_id=%s FOR UPDATE', (self.workspace_id,)).fetchone()
            if schedule is None:
                raise EvidenceError('keyword_schedule_unconfigured')
            # Both stored jsonb values are read as text and decoded by the damage-aware loader.
            configuration = connection.execute('SELECT version,document::text AS document,digest,recorded_at::text AS recorded_at,'
                                               'route_authority::text AS route_authority FROM keyword_schedule_configurations '
                                               'WHERE workspace_id=%s AND version=%s',
                                               (self.workspace_id, schedule['current_version'])).fetchone()
            if configuration is None:  # S16-R1-C4: a head without its version row is unreadable state
                raise EvidenceError(SCHEDULE_STATE_UNREADABLE)
            document = marked_loads(configuration['document'])
            authority = marked_loads(configuration['route_authority']) if configuration['route_authority'] is not None else None
            zone = readable_zone(schedule['accounting_timezone'])
            last_tick, recorded = parse_instant(schedule['last_tick_at']), parse_instant(configuration['recorded_at'])
            # An intact authority that is not live keeps the rule before S16 for the runtime tick (a refused occurrence).
            if (zone is None or last_tick is UNPARSED or not isinstance(recorded, datetime) or not document_readable(document)
                    or authority is not None and not bounded(authority)
                    or readable_mode and configuration_mode(authority) == 'unreadable'):
                raise EvidenceError(SCHEDULE_STATE_UNREADABLE)
            now = self._now()
            if now < recorded or (isinstance(last_tick, datetime) and now < last_tick):
                raise EvidenceError('schedule_clock_regressed')
            day = now.astimezone(zone).date()
            ScheduledPostAllowance.configure_day(connection, self.workspace_id, day, document, configuration['version'])
            # fold=0 chooses the earlier overlap; UTC roundtrip shifts a gap forward.
            due_local = datetime.combine(day, time.fromisoformat(document['daily_at']), zone)
            due = due_local.astimezone(timezone.utc)
            missed = max(0, (day - last_tick.astimezone(zone).date()).days - 1) if isinstance(last_tick, datetime) else 0
            connection.execute('UPDATE keyword_schedules SET last_tick_at=%s WHERE workspace_id=%s', (now, self.workspace_id))
            if now >= due:
                for keyword in document['keywords']:
                    prior = connection.execute('SELECT id FROM keyword_schedule_occurrences WHERE workspace_id=%s AND accounting_day=%s AND keyword_key=%s',
                                               (self.workspace_id, day, keyword['key'])).fetchone()
                    if prior:
                        continue
                    occurrence_id = str(uuid.uuid4())
                    context = {'occurrence_id': occurrence_id, 'configuration_version': configuration['version'],
                               'configuration_digest': configuration['digest'], 'keyword_key': keyword['key'], 'keyword': keyword,
                               'cadence': 'daily-local-v1', 'daily_at': document['daily_at'], 'accounting_day': day.isoformat(),
                               'accounting_timezone': schedule['accounting_timezone'], 'day_boundary': 'local-midnight-v1',
                               'day_start': datetime.combine(day, time(), zone).astimezone(timezone.utc).isoformat(),
                               'day_end': datetime.combine(day + timedelta(days=1), time(), zone).astimezone(timezone.utc).isoformat(),
                               'due_at': due.isoformat(), 'published_from': (due_local - timedelta(days=document['lookback_days'])).astimezone(timezone.utc).isoformat(),
                               'published_before': due.isoformat(), 'daily_allowance': document['daily_allowance'],
                               'allowance_version': configuration['version'], 'allowance_enforcement': 'atomic_unique_new_posts'}
                    if authority is not None:
                        context['route_authority'] = authority
                    connection.execute('INSERT INTO keyword_schedule_occurrences(id,workspace_id,configuration_version,keyword_key,accounting_day,context,initiator_id,initiator_kind,status,recorded_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                                       (occurrence_id, self.workspace_id, configuration['version'], keyword['key'], day, Jsonb(context), actor.actor_id, actor.kind, 'pending', now))
                    status, reason, task_id = 'submitted', None, None
                    try:
                        admission = self.tasks.submit_scheduled(occurrence_id, actor, connection=connection)
                        task_id = admission['task_id']
                    except EvidenceError as error:
                        status, reason = 'refused', error.code
                    connection.execute('UPDATE keyword_schedule_occurrences SET status=%s,reason=%s,task_id=%s WHERE id=%s',
                                       (status, reason, task_id, occurrence_id))
                    created.append(occurrence_id)
            reason = None
            if not created:
                reason = NO_KEYWORDS if not document['keywords'] else BEFORE_DAILY_AT if now < due else ALREADY_CREATED_TODAY
        view = self.read(actor)
        return {'created_occurrences': [self.read_occurrence(occurrence_id, actor) for occurrence_id in created],
                'missed_days_not_replayed': missed, 'no_occurrence_reason': reason, 'schedule': view}
