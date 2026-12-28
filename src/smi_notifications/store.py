"""Registration of owner events, channel versions, attention, send again, clean-up and the reads of the notification owner (S29).

``Notifications`` holds no source value. The composition gives it the event owners as ports with ``event_refs`` and
``event_item``; this package imports none of them and names no table of them.

Lock order: the command lock of the workspace, then rows in ID order. ``sync`` takes it for each new event, the three
commands for their transaction, and ``Delivery`` for the start and the result of an attempt. No operation of this module
takes the send lock, so each of them finishes while a transport call is open.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from smi_ingestion.db import Database
from smi_ingestion.event_pages import INVALID_EVENT_PAGE, canonical_uuid, parse_position, unreadable, utc_text
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED, bounded, marked_cursor

from . import codes
from .contracts import (BOUNDS, UNCONFIGURED_PAGE, ChannelSettings, delivery_key, digest, digest_bytes, is_message_id, message_id, normal_address, pinned_document,
                        reissue_key)
from .template import TEMPLATE_VERSION, MessageFacts, render

ACCESS_DENIED = 'workspace_access_denied'
MAX_VERSION = 2_147_483_646
MAX_ATTEMPTS = 10
MAX_ATTENTION_NEEDED = 25
# The body digest of a delivery that has no message: no message has it, so `run_due` ends the delivery with no attempt.
_NO_MESSAGE = '0' * 64


def migrate(db: Database) -> None:
    """Create the seven tables of this owner; a second call changes nothing."""
    with db.connect() as connection:
        connection.execute(Path(__file__).with_name('schema.sql').read_text())


def command_lock_name(workspace_id: str) -> str:
    return f'notification-command:{workspace_id}'


@contextmanager
def storage(db: Database) -> Iterator[Any]:
    """One transaction of this owner; a database without its tables is ``notification_storage_uninstalled``."""
    try:
        with db.connect() as connection:
            yield connection
    except psycopg.errors.UndefinedTable:
        raise EvidenceError(codes.STORAGE_UNINSTALLED) from None


def lock_commands(connection: Any, workspace_id: str) -> None:
    connection.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', (command_lock_name(workspace_id),))


def current_version(connection: Any, workspace_id: str) -> dict[str, Any] | None:
    """The newest preference version of the workspace, or None."""
    return marked_cursor(connection).execute('SELECT version,state,document,configuration_digest,frontier_at,recorded_by,recorded_at '
                                             'FROM notification_preferences WHERE workspace_id=%s ORDER BY version DESC LIMIT 1', (workspace_id,)).fetchone()


def shown_time(value: Any) -> Any:
    """The UTC text of a stored time, None for an absent one, or the unreadable marker."""
    return None if value is None else unreadable() if value is DAMAGED else utc_text(value)


def _event_time(value: Any) -> datetime | None:
    """The time of a reference: an aware time or its text; None for the marker. Another value raises ``ValueError``."""
    if value == unreadable():
        return None
    moment = datetime.fromisoformat(value) if isinstance(value, str) else value
    if not isinstance(moment, datetime) or moment.utcoffset() is None:
        raise ValueError('not a time')
    return moment.astimezone(UTC)


def checked_reference(reference: Any) -> dict[str, Any] | None:
    """The four values of an owner reference that this owner stores, or None for a reference that it cannot register."""
    try:
        values = {'event_id': canonical_uuid(reference['event_id']), 'subject_id': canonical_uuid(reference['subject_id']),
                  'outcome': reference['outcome'], 'created_at': _event_time(reference['created_at'])}
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    valid = values['event_id'] is not None and values['subject_id'] is not None and values['outcome'] in codes.OUTCOMES
    return values if valid else None


def can_reissue(*, operator: bool, channel_state: str, newest: bool, state: str, attempt_count: Any, attempt_rows: int, dispatched_rows: int) -> bool:
    """Whether a delivery is accepted for a new send, without the bound on the count of reissues (S29 AC10).

    It is the newest delivery of its original and ``uncertain``, ``failed``, or ``cancelled`` with proof that no attempt was
    dispatched: each attempt row is present and none has a dispatch time.
    """
    unsent = state == codes.CANCELLED and attempt_rows == attempt_count and dispatched_rows == 0
    return operator and channel_state == codes.ACTIVE and newest and (state in (codes.UNCERTAIN, codes.FAILED) or unsent)


class Notifications:
    """The notification owner of one workspace.

    ``owners`` maps each owner kind to its event port, in the order of ``codes.OWNER_KINDS``. ``channel`` is the running
    channel configuration. ``operator`` is the notification operator setting of the review application: it permits the human
    actor to configure the channel and to send again. ``automations`` names the runtime actors that may ``sync`` and ``purge``.
    """

    def __init__(self, db: Database, workspace_id: str = 'local', *, owners: Mapping[str, Any] | None = None, channel: ChannelSettings | None = None,
                 operator: bool = False, automations: Iterable[str] = ()):
        self.db, self.workspace_id = db, workspace_id
        given = owners or {}
        self.owners = {kind: given[kind] for kind in codes.OWNER_KINDS if kind in given}
        self.channel = channel or ChannelSettings()
        self.operator, self.automations = operator, frozenset(automations)

    @property
    def batch_size(self) -> int:
        """The rows of one runtime turn: the configured value, or 25 without `[notifications.email]`."""
        return self.channel.document['batch_size'] if self.channel.document is not None else UNCONFIGURED_PAGE

    # Authority.

    def _require_automation(self, actor: ActorContext) -> None:
        actor.require_workspace(self.workspace_id)
        if actor.kind != 'automation' or actor.actor_id not in self.automations:
            raise EvidenceError(ACCESS_DENIED)

    def _require_human(self, actor: ActorContext) -> None:
        actor.require_workspace(self.workspace_id)
        if actor.kind != 'human':
            raise EvidenceError(ACCESS_DENIED)

    def _require_operator(self, actor: ActorContext) -> None:
        self._require_human(actor)
        if not self.operator:
            raise EvidenceError(codes.OPERATOR_REQUIRED)

    # Registration.

    def sync(self, actor: ActorContext, *, limit: int) -> dict[str, Any]:
        """Register the events that have no row: the newest page and one page of the sweep of each owner.

        The result is ``{registered, planned, owners}``. A failure of one owner, or of one reference, does not stop the
        others; a failure of this owner's storage raises. ``limit`` is 1 to 100.
        """
        self._require_automation(actor)
        with storage(self.db) as connection:
            stored = {row['owner_kind']: row for row in connection.execute(
                'SELECT owner_kind,sweep_before FROM notification_sources WHERE workspace_id=%s', (self.workspace_id,)).fetchall()}
        planned, owners = 0, {}
        for kind, owner in self.owners.items():
            result, count = self._sync_owner(kind, owner, actor, limit, stored.get(kind))
            owners[kind], planned = result, planned + count
        return {'registered': sum(result['registered'] for result in owners.values()), 'planned': planned, 'owners': owners}

    def _sync_owner(self, kind: str, owner: Any, actor: ActorContext, limit: int, stored: dict | None) -> tuple[dict[str, Any], int]:
        reasons: set[str] = set()
        before = stored['sweep_before'] if stored and parse_position(stored['sweep_before']) else None
        references: list[Any] = []
        sweep: tuple[str | None, bool] | None = None  # the next position and whether the sweep starts here
        try:
            newest = _page(owner.event_refs(actor, before=None, limit=limit))
            references = newest['refs']
            page = newest
            if before is not None:
                try:
                    page = _page(owner.event_refs(actor, before=before, limit=limit))
                    references = [*references, *(ref for ref in page['refs'] if ref not in references)]
                except EvidenceError as error:
                    if error.code != INVALID_EVENT_PAGE:
                        raise
                    before = None  # the position names no event now; the sweep starts again from the newest page
            sweep = page['next_before'], before is None
        except Exception:  # each failure of an owner port has one reason, and the other kinds continue
            reasons.add(codes.OWNER_UNAVAILABLE)
        registered = planned = failed = 0
        checked = [checked_reference(reference) for reference in references]
        known = self._registered(kind, [reference['event_id'] for reference in checked if reference])
        for reference in checked:
            if reference is None:
                failed += 1
                reasons.add(codes.REFERENCE_INVALID)
            elif reference['event_id'] not in known:
                with storage(self.db) as connection:
                    lock_commands(connection, self.workspace_id)
                    outcome = self._register(connection, kind, reference)
                registered += outcome not in (None, codes.EVENT_CONFLICT)
                planned += outcome == codes.PLANNED
                if outcome == codes.EVENT_CONFLICT:
                    failed += 1
                    reasons.add(codes.EVENT_CONFLICT)
        reason = next((name for name in codes.SYNC_REASONS if name in reasons), None)
        self._save_sweep(kind, sweep, reason)
        completed = sweep is not None and sweep[0] is None
        return {'registered': registered, 'failed': failed, 'sweep_completed': completed, 'reason': reason}, planned

    def _registered(self, kind: str, identities: list[str]) -> set[str]:
        with storage(self.db) as connection:
            return {row['id'] for row in connection.execute(
                'SELECT owner_event_id::text AS id FROM notification_events WHERE workspace_id=%s AND owner_kind=%s AND owner_event_id=ANY(%s::uuid[])',
                (self.workspace_id, kind, identities)).fetchall()}

    def _save_sweep(self, kind: str, sweep: tuple[str | None, bool] | None, reason: str | None) -> None:
        """Save the position after the events of the page are committed; a stop before it repeats the page."""
        with storage(self.db) as connection:
            connection.execute('INSERT INTO notification_sources(workspace_id,owner_kind,sweep_before,sweep_started_at,sweep_completed_at,reason) '
                               'VALUES (%(w)s,%(k)s,NULL,now(),NULL,%(r)s) ON CONFLICT (workspace_id,owner_kind) DO UPDATE SET reason=excluded.reason',
                               {'w': self.workspace_id, 'k': kind, 'r': reason})
            if sweep is not None:
                before, started = sweep
                connection.execute('UPDATE notification_sources SET sweep_before=%(b)s,sweep_started_at=CASE WHEN %(s)s THEN now() ELSE sweep_started_at END,'
                                   'sweep_completed_at=CASE WHEN %(b)s::text IS NULL THEN now() ELSE sweep_completed_at END '
                                   'WHERE workspace_id=%(w)s AND owner_kind=%(k)s', {'b': before, 's': started, 'w': self.workspace_id, 'k': kind})

    def _register(self, connection: Any, kind: str, reference: Mapping[str, Any]) -> str | None:
        """Insert one event with its attention row and, for ``planned``, its delivery, under the command lock.

        Return the disposition, ``notification_event_conflict`` when another kind has the ID, or None when the event has a row.
        """
        found = connection.execute('SELECT owner_kind FROM notification_events WHERE workspace_id=%s AND owner_event_id=%s',
                                   (self.workspace_id, reference['event_id'])).fetchone()
        if found:
            return None if found['owner_kind'] == kind else codes.EVENT_CONFLICT
        version = current_version(connection, self.workspace_id)
        disposition = self._disposition(connection, version, reference['created_at'])
        event = connection.execute(
            'INSERT INTO notification_events(id,workspace_id,owner_kind,owner_event_id,event_created_at,outcome,subject_id,email_disposition,registered_at) '
            'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,now()) RETURNING id,registered_at',
            (str(uuid.uuid4()), self.workspace_id, kind, reference['event_id'], reference['created_at'], reference['outcome'], reference['subject_id'],
             disposition)).fetchone()
        connection.execute('INSERT INTO notification_attention(event_id,state,changed_at) VALUES (%s,%s,now())', (event['id'], codes.UNREAD))
        if disposition == codes.PLANNED and version is not None:
            document = version['document'] if isinstance(version['document'], dict) else {}
            key = delivery_key(self.workspace_id, kind, reference['event_id'], str(document.get('recipient')))
            self._insert_delivery(connection, event['id'], version, key, MessageFacts(
                kind, reference['outcome'], reference['event_id'], reference['created_at'], event['registered_at'], ''))
        return disposition

    def _disposition(self, connection: Any, version: Mapping[str, Any] | None, created_at: datetime | None) -> str:
        if created_at is None:
            return codes.EVENT_TIME_UNREADABLE
        if version is None or version['state'] == codes.DISABLED:
            return codes.CHANNEL_INACTIVE
        # PostgreSQL compares: it holds each time that a damaged frontier can have.
        late = connection.execute('SELECT %s::timestamptz>frontier_at AS late FROM notification_preferences WHERE workspace_id=%s AND version=%s',
                                  (created_at, self.workspace_id, version['version'])).fetchone()['late']
        return codes.PLANNED if late else codes.BEFORE_FRONTIER

    def _insert_delivery(self, connection: Any, event_id: Any, version: Mapping[str, Any], key: str, facts: MessageFacts, *, original: Any = None,
                         number: int = 0, requested_by: str | None = None) -> dict[str, Any]:
        """Insert one ``waiting`` delivery that pins the version, the template and the digest of its message.

        ``facts.created_at`` is the database time of this transaction, which the row also gets. A version whose document or an
        event whose time cannot be read pins no usable digest; ``run_due`` then ends the delivery with no attempt.
        """
        document = pinned_document(version['document'])
        identity = message_id(key, document['sender'] if document else 'unreadable@unreadable.invalid')
        body = _NO_MESSAGE
        if document and isinstance(facts.recorded_at, datetime):
            with suppress(KeyError):  # an outcome that its owner kind does not have has no text
                body = digest_bytes(render(TEMPLATE_VERSION, document, replace(facts, message_id=identity)))
        return connection.execute(
            'INSERT INTO notification_deliveries(id,event_id,channel,delivery_key,message_id,kind,original_id,number,preference_version,template_version,'
            'body_digest,state,next_attempt_at,requested_by,created_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now(),%s,%s) RETURNING id,message_id,number',
            (str(uuid.uuid4()), event_id, codes.EMAIL, key, identity, codes.REISSUE if original else codes.ORIGINAL, original, number, version['version'],
             TEMPLATE_VERSION, body, codes.WAITING, requested_by, facts.created_at)).fetchone()

    # Commands.

    def _saved(self, connection: Any, request_id: str, command: str, target: str | None, payload: Mapping[str, Any]) -> tuple[str, Any] | None:
        """The digest and the stored receipt of an equal saved request; None for a new one; another body is a conflict."""
        row = marked_cursor(connection).execute('SELECT request_digest,receipt FROM notification_requests WHERE workspace_id=%s AND request_id=%s',
                                                (self.workspace_id, request_id)).fetchone()
        if row is None:
            return None
        if row['request_digest'] != digest([command, target, payload]):
            raise EvidenceError(codes.REQUEST_CONFLICT)
        return row['request_digest'], row['receipt']

    def _record(self, connection: Any, request_id: str, command: str, target: str | None, payload: Mapping[str, Any], actor: ActorContext,
                receipt: dict[str, Any]) -> dict[str, Any]:
        connection.execute('INSERT INTO notification_requests(workspace_id,request_id,command,request_digest,receipt,actor_id,recorded_at) '
                           'VALUES (%s,%s,%s,%s,%s,%s,now())',
                           (self.workspace_id, request_id, command, digest([command, target, payload]), Jsonb(receipt), actor.actor_id))
        return receipt

    def mark_read(self, event_id: str, actor: ActorContext, *, state: str, request_id: str) -> dict[str, Any]:
        """Set the attention of one owner event ID; register the event first when it has no row.

        Any human actor of the workspace can call it. It changes no delivery and no owner row.
        """
        self._require_human(actor)
        identity = canonical_uuid(event_id)
        if state not in codes.ATTENTION_STATES or not isinstance(state, str) or canonical_uuid(request_id) != request_id:
            raise EvidenceError(codes.INVALID_PAYLOAD)
        if identity is None:
            raise EvidenceError(codes.EVENT_NOT_FOUND)
        self._require_storage()
        found = None if self._event_kind(identity) else self._owner_reference(identity, actor)
        payload = {'state': state}
        with storage(self.db) as connection:
            lock_commands(connection, self.workspace_id)
            saved = self._saved(connection, request_id, codes.MARK_READ, identity, payload)
            if saved is None and found is not None:
                self._register(connection, *found)
            row = marked_cursor(connection).execute(
                'SELECT a.event_id,a.state,a.changed_at FROM notification_events e JOIN notification_attention a ON a.event_id=e.id '
                'WHERE e.workspace_id=%s AND e.owner_event_id=%s FOR UPDATE OF a', (self.workspace_id, identity)).fetchone()
            current = {'state': row['state'], 'changed_at': shown_time(row['changed_at'])} if row else {'state': unreadable(), 'changed_at': unreadable()}
            if saved is not None:
                return self._duplicate(saved[1], {'event_id': identity, 'attention': current}, _attention_receipt)
            if row is None:
                raise EvidenceError(codes.EVENT_NOT_FOUND)
            status = codes.UNCHANGED
            if row['state'] != state:
                changed = connection.execute('UPDATE notification_attention SET state=%s,changed_by=%s,changed_at=now() WHERE event_id=%s RETURNING changed_at',
                                             (state, actor.actor_id, row['event_id'])).fetchone()
                status, current = codes.RECORDED, {'state': state, 'changed_at': shown_time(changed['changed_at'])}
            return self._record(connection, request_id, codes.MARK_READ, identity, payload, actor, {'status': status, 'event_id': identity, 'attention': current})

    def _require_storage(self) -> None:
        with storage(self.db) as connection:
            connection.execute('SELECT 1 FROM notification_requests LIMIT 0')

    def _event_kind(self, identity: str) -> str | None:
        with storage(self.db) as connection:
            row = connection.execute('SELECT owner_kind FROM notification_events WHERE workspace_id=%s AND owner_event_id=%s', (self.workspace_id, identity)).fetchone()
        return row['owner_kind'] if row else None

    def _owner_reference(self, identity: str, actor: ActorContext) -> tuple[str, dict[str, Any]]:
        """The kind and the reference of an event that has no row, from the first owner in the kind order that has it."""
        failed = False
        for kind, owner in self.owners.items():
            try:
                item = owner.event_item(identity, actor)
            except Exception:  # an owner that fails cannot say whether it has the event
                failed = True
                continue
            reference = checked_reference(item) if item is not None else None
            if reference is not None:
                return kind, reference
            failed = failed or item is not None
        raise EvidenceError(codes.OWNER_UNAVAILABLE if failed else codes.EVENT_NOT_FOUND)

    @staticmethod
    def _duplicate(stored: Any, current: dict[str, Any], readable: Any) -> dict[str, Any]:
        """The saved receipt with the status ``duplicate``; a receipt that cannot be read is made from the current rows."""
        receipt = stored if isinstance(stored, dict) and bounded(stored) and readable(stored) else current
        return {'status': codes.DUPLICATE, **{key: value for key, value in receipt.items() if key != 'status'}}

    def configure_channel(self, actor: ActorContext, *, action: str, configuration_digest: str, expected_version: int, request_id: str) -> dict[str, Any]:
        """Write the next preference version: ``activate`` the running channel document, or ``disable`` the current version.

        The new version of an active channel keeps the frontier; else the frontier is the database time of this transaction,
        so an event at or before it gets no email. A disable and an activation with another recipient cancel the waiting
        deliveries; an attempt in progress decides its own delivery.
        """
        self._require_operator(actor)
        if (action not in codes.ACTIONS or not isinstance(action, str) or type(expected_version) is not int or not 0 <= expected_version <= MAX_VERSION
                or not _digest_text(configuration_digest) or canonical_uuid(request_id) != request_id):
            raise EvidenceError(codes.INVALID_PAYLOAD)
        payload = {'action': action, 'configuration_digest': configuration_digest, 'expected_version': expected_version}
        with storage(self.db) as connection:
            lock_commands(connection, self.workspace_id)
            saved = self._saved(connection, request_id, codes.CONFIGURE_CHANNEL, None, payload)
            version = current_version(connection, self.workspace_id)
            if saved is not None:
                receipt: dict[str, Any] = _version_receipt(version) if version else dict.fromkeys(('version', 'state', 'frontier_at'), unreadable())
                return self._duplicate(saved[1], receipt, _channel_receipt)
            status = self._activate(connection, version, configuration_digest, expected_version, actor) if action == codes.ACTIVATE else \
                self._disable(connection, version, expected_version, actor)
            current = current_version(connection, self.workspace_id)
            if current is None:
                raise EvidenceError(codes.CHANNEL_NOT_CONFIGURED)
            return self._record(connection, request_id, codes.CONFIGURE_CHANNEL, None, payload, actor, {'status': status, **_version_receipt(current)})

    def _activate(self, connection: Any, version: Mapping[str, Any] | None, configuration_digest: str, expected: int, actor: ActorContext) -> str:
        if self.channel.document is None:
            raise EvidenceError(codes.CHANNEL_NOT_CONFIGURED)
        if expected != (version['version'] if version else 0):
            raise EvidenceError(codes.CHANNEL_VERSION_CHANGED)
        if configuration_digest != self.channel.configuration_digest:
            raise EvidenceError(codes.CHANNEL_CONFIGURATION_CHANGED)
        for reason in self.channel.block_reasons:
            raise EvidenceError(reason)
        active = version is not None and version['state'] == codes.ACTIVE
        if version is not None and active and version['configuration_digest'] == configuration_digest:
            return codes.UNCHANGED
        self._insert_version(connection, expected, codes.ACTIVE, dict(self.channel.document), configuration_digest, actor, keep_frontier=active)
        recipient = normal_address(self.channel.document['recipient'])
        waiting = marked_cursor(connection).execute(
            'SELECT d.id,p.document FROM notification_deliveries d JOIN notification_events e ON e.id=d.event_id '
            'LEFT JOIN notification_preferences p ON p.workspace_id=e.workspace_id AND p.version=d.preference_version '
            'WHERE e.workspace_id=%s AND d.state=%s ORDER BY d.id FOR UPDATE OF d', (self.workspace_id, codes.WAITING)).fetchall()
        _cancel(connection, [row['id'] for row in waiting if pinned_recipient(row['document']) not in (None, recipient)], codes.RECIPIENT_REPLACED)
        return codes.RECORDED

    def _disable(self, connection: Any, version: Mapping[str, Any] | None, expected: int, actor: ActorContext) -> str:
        if version is None:
            raise EvidenceError(codes.CHANNEL_NOT_CONFIGURED)
        if expected != version['version']:
            raise EvidenceError(codes.CHANNEL_VERSION_CHANGED)
        if version['state'] != codes.ACTIVE:
            raise EvidenceError(codes.CHANNEL_NOT_ACTIVE)
        connection.execute('INSERT INTO notification_preferences(workspace_id,version,state,document,configuration_digest,frontier_at,recorded_by,recorded_at) '
                           'SELECT workspace_id,version+1,%s,document,configuration_digest,frontier_at,%s,now() FROM notification_preferences '
                           'WHERE workspace_id=%s AND version=%s', (codes.DISABLED, actor.actor_id, self.workspace_id, expected))
        waiting = connection.execute('SELECT d.id FROM notification_deliveries d JOIN notification_events e ON e.id=d.event_id '
                                     'WHERE e.workspace_id=%s AND d.state=%s ORDER BY d.id FOR UPDATE OF d', (self.workspace_id, codes.WAITING)).fetchall()
        _cancel(connection, [row['id'] for row in waiting], codes.RECIPIENT_DISABLED)
        return codes.RECORDED

    def _insert_version(self, connection: Any, previous: int, state: str, document: dict[str, Any], configuration_digest: str, actor: ActorContext, *,
                        keep_frontier: bool) -> None:
        connection.execute(
            'INSERT INTO notification_preferences(workspace_id,version,state,document,configuration_digest,frontier_at,recorded_by,recorded_at) '
            'VALUES (%(w)s,%(p)s+1,%(s)s,%(d)s,%(c)s,CASE WHEN %(k)s THEN (SELECT frontier_at FROM notification_preferences WHERE workspace_id=%(w)s AND version=%(p)s) '
            'ELSE now() END,%(a)s,now())',
            {'w': self.workspace_id, 'p': previous, 's': state, 'd': Jsonb(document), 'c': configuration_digest, 'k': keep_frontier, 'a': actor.actor_id})

    def reissue(self, delivery_id: str, actor: ActorContext, *, request_id: str) -> dict[str, Any]:
        """Plan one new delivery for an event whose newest delivery did not arrive for certain; the runtime sends it."""
        self._require_operator(actor)
        identity = canonical_uuid(delivery_id)
        if canonical_uuid(request_id) != request_id:
            raise EvidenceError(codes.INVALID_PAYLOAD)
        if identity is None:
            raise EvidenceError(codes.DELIVERY_NOT_FOUND)
        with storage(self.db) as connection:
            lock_commands(connection, self.workspace_id)
            found = marked_cursor(connection).execute(
                'SELECT d.id,coalesce(d.original_id,d.id) AS original_id,e.id AS event_id,e.owner_kind,e.owner_event_id::text AS owner_event_id,e.outcome,'
                'e.event_created_at,o.delivery_key,o.message_id,now() AS created_at FROM notification_deliveries d JOIN notification_events e ON e.id=d.event_id '
                'JOIN notification_deliveries o ON o.id=coalesce(d.original_id,d.id) WHERE d.id=%s AND e.workspace_id=%s', (identity, self.workspace_id)).fetchone()
            if found is None:
                raise EvidenceError(codes.DELIVERY_NOT_FOUND)
            saved = self._saved(connection, request_id, codes.SEND_AGAIN, identity, {})
            group = _groups(connection, self.workspace_id, original_id=found['original_id'])
            if saved is not None:
                newest = group[0]
                return self._duplicate(saved[1], {'delivery_id': str(newest['id']), 'original_id': str(found['original_id']), 'number': newest['number'],
                                                  'message_id': newest['message_id']}, _reissue_receipt)
            version = current_version(connection, self.workspace_id)
            state, _ = self.channel.state(version)
            if state != codes.ACTIVE or version is None:
                raise EvidenceError(codes.CHANNEL_NOT_ACTIVE)
            target = next(row for row in group if row['id'] == found['id'])
            if not self._accepts(target, state):
                raise EvidenceError(codes.NOT_REISSUABLE)
            number = len(group)
            if number > _reissue_bound(version):
                raise EvidenceError(codes.REISSUE_LIMIT_REACHED)
            facts = MessageFacts(found['owner_kind'], found['outcome'], found['owner_event_id'], found['event_created_at'], found['created_at'], '',
                                 references=found['message_id'])
            created = self._insert_delivery(connection, found['event_id'], version, reissue_key(found['delivery_key'], number), facts,
                                            original=found['original_id'], number=number, requested_by=actor.actor_id)
            return self._record(connection, request_id, codes.SEND_AGAIN, identity, {}, actor, {
                'status': codes.RECORDED, 'delivery_id': str(created['id']), 'original_id': str(found['original_id']), 'number': number,
                'message_id': created['message_id']})

    def _accepts(self, row: Mapping[str, Any], channel_state: str) -> bool:
        return can_reissue(operator=self.operator, channel_state=channel_state, newest=row['newest'], state=row['state'], attempt_count=row['attempt_count'],
                           attempt_rows=row['attempt_rows'], dispatched_rows=row['dispatched_rows'])

    def _offers(self, row: Mapping[str, Any], channel_state: str, version: Mapping[str, Any] | None) -> bool:
        """``can_reissue`` of the reads: the rule of ``reissue`` with its bound."""
        return version is not None and self._accepts(row, channel_state) and row['reissues'] < _reissue_bound(version)

    # Clean-up.

    def purge(self, actor: ActorContext, *, limit: int) -> dict[str, int]:
        """Delete old attempt rows and old send-again requests, at most ``limit`` of each; keep each event and each delivery.

        A row is old when its delivery finished more than ``retention_days`` of the running configuration ago in database
        time. The attempts of the newest delivery of an original stay while it is ``uncertain`` or ``failed``.
        """
        self._require_automation(actor)
        if type(limit) is not int or limit < 1:
            raise EvidenceError(INVALID_EVENT_PAGE)
        with storage(self.db) as connection:
            if self.channel.document is None or connection.execute('SELECT 1 FROM notification_preferences WHERE workspace_id=%s LIMIT 1',
                                                                   (self.workspace_id,)).fetchone() is None:
                connection.execute('SELECT 1 FROM notification_attempts LIMIT 0')
                return {'attempts': 0, 'requests': 0}
            values = {'w': self.workspace_id, 'days': self.channel.document['retention_days'], 'limit': limit, 'terminal': list(codes.TERMINAL_STATES),
                      'open': [codes.UNCERTAIN, codes.FAILED], 'command': codes.SEND_AGAIN}
            attempts = connection.execute(
                'DELETE FROM notification_attempts WHERE (delivery_id,number) IN (SELECT a.delivery_id,a.number FROM notification_attempts a '
                'JOIN notification_deliveries d ON d.id=a.delivery_id JOIN notification_events e ON e.id=d.event_id '
                'WHERE e.workspace_id=%(w)s AND d.state=ANY(%(terminal)s) AND d.finished_at<now()-make_interval(days=>%(days)s) '
                'AND NOT (d.state=ANY(%(open)s) AND NOT EXISTS (SELECT 1 FROM notification_deliveries n '
                'WHERE n.original_id=coalesce(d.original_id,d.id) AND n.number>d.number)) '
                'ORDER BY d.finished_at,a.delivery_id,a.number LIMIT %(limit)s)', values).rowcount
            requests = connection.execute(
                'DELETE FROM notification_requests WHERE workspace_id=%(w)s AND request_id IN (SELECT r.request_id FROM notification_requests r '
                "JOIN notification_deliveries d ON d.id::text=r.receipt->>'delivery_id' WHERE r.workspace_id=%(w)s AND r.command=%(command)s "
                'AND d.finished_at<now()-make_interval(days=>%(days)s) ORDER BY d.finished_at,r.request_id LIMIT %(limit)s)', values).rowcount
        return {'attempts': attempts, 'requests': requests}

    # Reads. Each public read uses one read-only snapshot.

    @contextmanager
    def _snapshot(self) -> Iterator[Any]:
        with storage(self.db) as connection:
            connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            yield connection

    def checked_at(self) -> datetime:
        """The database time, for the freshness metadata of a governed reply; it needs no table of this owner."""
        with self.db.connect() as connection:
            return connection.execute('SELECT now() AS now').fetchone()['now']

    def states(self, event_ids: Iterable[str]) -> dict[str, dict[str, Any]]:
        """Return ``{owner event ID: {kind, attention, email}}`` for the registered events of the given IDs."""
        with self._snapshot() as connection:
            return {identity: {key: entry[key] for key in ('kind', 'attention', 'email')} for identity, entry in self._events(connection, list(event_ids)).items()}

    def detail(self, event_id: str) -> dict[str, Any] | None:
        """Return the registered event with its attention, its email part and each delivery, or None for an ID with no row.

        ``reference`` holds the stored identity of the event for a caller whose owner read fails.
        """
        with self._snapshot() as connection:
            entry = self._events(connection, [event_id]).get(event_id)
            if entry is None:
                return None
            version = current_version(connection, self.workspace_id)
            state, _ = self.channel.state(version)
            deliveries = []
            for row in reversed(_groups(connection, self.workspace_id, event_id=entry['id'])):
                attempts = marked_cursor(connection).execute('SELECT * FROM notification_attempts WHERE delivery_id=%s ORDER BY number', (row['id'],)).fetchall()
                deliveries.append(self._delivery(row, attempts, self._offers(row, state, version)))
        return {**{key: entry[key] for key in ('kind', 'attention', 'email', 'reference')}, 'deliveries': deliveries}

    def _events(self, connection: Any, identities: list[str]) -> dict[str, dict[str, Any]]:
        rows = marked_cursor(connection).execute(
            'SELECT e.id,e.owner_event_id::text AS owner_event_id,e.owner_kind,e.event_created_at,e.outcome,e.subject_id::text AS subject_id,'
            'e.email_disposition,a.state,a.changed_at,a.changed_by FROM notification_events e LEFT JOIN notification_attention a ON a.event_id=e.id '
            'WHERE e.workspace_id=%s AND e.owner_event_id=ANY(%s::uuid[])', (self.workspace_id, identities)).fetchall()
        newest = {row['event_id']: row for row in _groups(connection, self.workspace_id, event_ids=[row['id'] for row in rows]) if row['newest']}
        result = {}
        for row in rows:
            delivery = newest.get(row['id'])
            email = {'disposition': row['email_disposition'], **dict.fromkeys(('state', 'reason', 'delivery_id', 'attempt_count', 'next_attempt_at',
                                                                               'finished_at', 'simulated'))}
            if delivery:
                email |= {'state': delivery['state'], 'reason': delivery['reason'], 'delivery_id': str(delivery['id']),
                          'attempt_count': delivery['attempt_count'], 'next_attempt_at': shown_time(delivery['next_attempt_at']),
                          'finished_at': shown_time(delivery['finished_at']), 'simulated': _simulated(delivery)}
            # The registration writes `changed_at` with no actor; the state then has no change of a person.
            changed = shown_time(row['changed_at']) if row['changed_by'] is not None else None if row['changed_at'] is not DAMAGED else unreadable()
            result[row['owner_event_id']] = {
                'id': row['id'], 'kind': row['owner_kind'], 'attention': {'state': row['state'] or codes.UNREAD, 'changed_at': changed}, 'email': email,
                'reference': {'event_id': row['owner_event_id'], 'subject_id': row['subject_id'], 'outcome': row['outcome'],
                              'created_at': unreadable() if row['event_created_at'] is None else shown_time(row['event_created_at'])}}
        return result

    @staticmethod
    def _delivery(row: Mapping[str, Any], attempts: list[dict], reissuable: bool) -> dict[str, Any]:
        shown = [{'number': attempt['number'], 'state': attempt['state'], 'code': attempt['code'], **_receipt_values(attempt['receipt']),
                  **{key: shown_time(attempt[key]) for key in ('prepared_at', 'dispatched_at', 'finished_at')}} for attempt in attempts]
        return {'delivery_id': str(row['id']), 'kind': row['kind'], 'number': row['number'], 'state': row['state'], 'reason': row['reason'],
                'message_id': row['message_id'], 'template_version': row['template_version'], 'preference_version': row['preference_version'],
                'requested_by': row['requested_by'], 'attempt_count': row['attempt_count'], 'next_attempt_at': shown_time(row['next_attempt_at']),
                'created_at': shown_time(row['created_at']), 'finished_at': shown_time(row['finished_at']),
                'attempts': shown[-MAX_ATTEMPTS:], 'attempts_truncated': len(shown) > MAX_ATTEMPTS,
                'attempts_purged': row['state'] in codes.TERMINAL_STATES and len(shown) < row['attempt_count'], 'can_reissue': reissuable}

    def channel_status(self) -> dict[str, Any]:
        """Return the channel state, the running configuration, the current version, the counts and the deliveries that need a person.

        This is the one read that holds the two addresses. A database without the tables of this owner is a channel that is
        not activated, with the reason ``notification_storage_uninstalled``.
        """
        document = self.channel.document
        shown = {**{key: document[key] if document else None for key in ('mode', 'sender', 'recipient', 'link_base', 'language')},
                 'configuration_digest': self.channel.configuration_digest}
        try:
            with self._snapshot() as connection:
                version = current_version(connection, self.workspace_id)
                state, reason = self.channel.state(version)
                counts = self._counts(connection)
                needed = [row for row in _groups(connection, self.workspace_id, states=[codes.UNCERTAIN, codes.FAILED]) if row['newest']]
        except EvidenceError as error:
            if error.code != codes.STORAGE_UNINSTALLED:
                raise
            state, _ = self.channel.state(None)
            version, reason, needed = None, codes.STORAGE_UNINSTALLED, []
            counts = dict.fromkeys(('unread', codes.WAITING, codes.SENDING, codes.FAILED, codes.UNCERTAIN), 0)
        needed.sort(key=_needed_order, reverse=True)
        return {'state': state, 'reason': reason, **shown, 'version': version['version'] if version else 0,
                'frontier_at': shown_time(version['frontier_at']) if version else None, 'recorded_by': version['recorded_by'] if version else None,
                'recorded_at': shown_time(version['recorded_at']) if version else None, 'notification_operator': self.operator, 'counts': counts,
                'attention_needed': [{'delivery_id': str(row['id']), 'event_id': row['owner_event_id'], 'state': row['state'], 'reason': row['reason'],
                                      'finished_at': shown_time(row['finished_at']), 'can_reissue': self._offers(row, state, version)}
                                     for row in needed[:MAX_ATTENTION_NEEDED]],
                'attention_needed_truncated': len(needed) > MAX_ATTENTION_NEEDED}

    def _counts(self, connection: Any) -> dict[str, int]:
        unread = connection.execute('SELECT count(*) AS n FROM notification_events e JOIN notification_attention a ON a.event_id=e.id '
                                    'WHERE e.workspace_id=%s AND a.state=%s', (self.workspace_id, codes.UNREAD)).fetchone()['n']
        found = {row['state']: row['n'] for row in connection.execute(
            'SELECT d.state,count(*) AS n FROM notification_deliveries d JOIN notification_events e ON e.id=d.event_id WHERE e.workspace_id=%s '
            'AND NOT EXISTS (SELECT 1 FROM notification_deliveries n WHERE n.original_id=coalesce(d.original_id,d.id) AND n.number>d.number) '
            'GROUP BY d.state', (self.workspace_id,)).fetchall()}
        return {'unread': unread, **{state: found.get(state, 0) for state in (codes.WAITING, codes.SENDING, codes.FAILED, codes.UNCERTAIN)}}


def _page(value: Any) -> dict[str, Any]:
    """A page of an owner port, or ``ValueError`` for another shape."""
    if not isinstance(value, dict) or not isinstance(value.get('refs'), list) or not (value.get('next_before') is None or parse_position(value['next_before'])):
        raise ValueError('not an event page')
    return value


def pinned_recipient(document: Any) -> str | None:
    """The recipient of a stored channel document in its normal form, or None when it cannot be read."""
    recipient = document.get('recipient') if isinstance(document, dict) else None
    return normal_address(recipient) if isinstance(recipient, str) else None


def _cancel(connection: Any, identities: list[Any], reason: str) -> None:
    connection.execute('UPDATE notification_deliveries SET state=%s,reason=%s,next_attempt_at=NULL,finished_at=now() WHERE id=ANY(%s) AND state=%s',
                       (codes.CANCELLED, reason, identities, codes.WAITING))


def _groups(connection: Any, workspace_id: str, **chosen: Any) -> list[dict[str, Any]]:
    """The deliveries of the chosen originals or events, newest number first, with the facts of the send-again rule.

    ``newest`` tells the newest delivery of an original, ``reissues`` counts its reissues, and ``attempt_rows`` and
    ``dispatched_rows`` count the stored attempts.
    """
    conditions = {'original_id': 'coalesce(d.original_id,d.id)=%(original_id)s', 'event_id': 'd.event_id=%(event_id)s',
                  'event_ids': 'd.event_id=ANY(%(event_ids)s)', 'states': 'd.state=ANY(%(states)s)'}
    condition = ' AND '.join(conditions[name] for name in chosen)
    return marked_cursor(connection).execute(
        'SELECT d.*,e.owner_event_id::text AS owner_event_id,g.reissues,d.number=g.last AS newest,t.attempt_rows,t.dispatched_rows,'  # noqa: S608 - fixed conditions
        'l.receipt AS last_receipt,p.document->>\'mode\' AS pinned_mode FROM notification_deliveries d JOIN notification_events e ON e.id=d.event_id '
        'JOIN LATERAL (SELECT max(n.number) AS last,count(*) FILTER (WHERE n.original_id IS NOT NULL) AS reissues FROM notification_deliveries n '
        'WHERE coalesce(n.original_id,n.id)=coalesce(d.original_id,d.id)) g ON true '
        'JOIN LATERAL (SELECT count(*) AS attempt_rows,count(a.dispatched_at) AS dispatched_rows FROM notification_attempts a WHERE a.delivery_id=d.id) t ON true '
        'LEFT JOIN LATERAL (SELECT a.receipt FROM notification_attempts a WHERE a.delivery_id=d.id AND a.receipt IS NOT NULL ORDER BY a.number DESC LIMIT 1) l ON true '
        'LEFT JOIN notification_preferences p ON p.workspace_id=e.workspace_id AND p.version=d.preference_version '
        f'WHERE e.workspace_id=%(workspace)s AND {condition} ORDER BY d.number DESC,d.id DESC', {'workspace': workspace_id, **chosen}).fetchall()


def _simulated(row: Mapping[str, Any]) -> Any:
    """Whether the last attempt was simulated; without a stored attempt, the mode that the delivery pinned."""
    if row['last_receipt'] is not None:
        return _receipt_values(row['last_receipt'])['simulated']
    return row['pinned_mode'] == codes.SIMULATED if row['pinned_mode'] in codes.MODES else unreadable()


def _receipt_values(receipt: Any) -> dict[str, Any]:
    """``reply_code`` and ``simulated`` of a stored attempt receipt; the marker for a value of another form."""
    if receipt is None:
        return {'reply_code': None, 'simulated': None}
    values = receipt if isinstance(receipt, dict) else {}
    code, simulated = values.get('reply_code', DAMAGED), values.get('simulated')
    return {'reply_code': code if code is None or (type(code) is int and 200 <= code <= 599) else unreadable(),
            'simulated': simulated if isinstance(simulated, bool) else unreadable()}


def _needed_order(row: Mapping[str, Any]) -> tuple[bool, bool, datetime | int, str]:
    finished = row['finished_at']
    readable = isinstance(finished, datetime)
    return row['state'] == codes.UNCERTAIN, readable, finished if isinstance(finished, datetime) else 0, str(row['id'])


def _reissue_bound(version: Mapping[str, Any]) -> int:
    document = version['document']
    bound = document.get('max_reissues') if isinstance(document, dict) else None
    return bound if type(bound) is int else 0


def _digest_text(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and set(value) <= set('0123456789abcdef')


def _version_receipt(version: Mapping[str, Any]) -> dict[str, Any]:
    return {'version': version['version'], 'state': version['state'], 'frontier_at': shown_time(version['frontier_at'])}


# The predicates of a saved receipt: each leaf has a form that its command writes. They compare no leaf with the current rows,
# because a saved receipt stays the answer after the state changed.

def _time_or_marker(value: Any) -> bool:
    """Whether a leaf is a text that ``shown_time`` writes, its marker or null."""
    if not isinstance(value, str):
        return value is None or value == unreadable()
    if not value.endswith('+00:00'):
        return False
    try:
        return utc_text(datetime.fromisoformat(value)) == value
    except ValueError:
        return False


def _identity(value: Any) -> bool:
    return isinstance(value, str) and canonical_uuid(value) == value


def _number(value: Any, last: int) -> bool:
    return type(value) is int and 1 <= value <= last


def _attention_receipt(receipt: dict[str, Any]) -> bool:
    attention = receipt.get('attention')
    return (set(receipt) == {'status', 'event_id', 'attention'} and receipt['status'] in (codes.RECORDED, codes.UNCHANGED)
            and _identity(receipt['event_id']) and isinstance(attention, dict)
            and set(attention) == {'state', 'changed_at'} and attention['state'] in codes.ATTENTION_STATES and _time_or_marker(attention['changed_at']))


def _channel_receipt(receipt: dict[str, Any]) -> bool:
    return (set(receipt) == {'status', 'version', 'state', 'frontier_at'} and receipt['status'] in (codes.RECORDED, codes.UNCHANGED)
            and _number(receipt['version'], MAX_VERSION + 1) and receipt['state'] in codes.PREFERENCE_STATES and _time_or_marker(receipt['frontier_at']))


def _reissue_receipt(receipt: dict[str, Any]) -> bool:
    return (set(receipt) == {'status', 'delivery_id', 'original_id', 'number', 'message_id'} and receipt['status'] == codes.RECORDED
            and _identity(receipt['delivery_id']) and _identity(receipt['original_id']) and _number(receipt['number'], BOUNDS['max_reissues'][1])
            and is_message_id(receipt['message_id']))
