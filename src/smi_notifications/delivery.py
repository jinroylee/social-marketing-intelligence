"""One finite run over the due email deliveries of a workspace (S29 AC9).

The run holds the send lock on its own session, so one process sends at a time and a stopped process releases the lock.
An attempt has three commits: ``prepared``, ``dispatched`` (from ``on_dispatch``, in the session of the lock) and the result.
A later run thus knows what a stopped process did: an attempt in ``prepared`` sent no content and can be tried again; an
attempt in ``dispatched`` can have sent its message, so its delivery becomes ``uncertain`` and is never tried again.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime
from typing import Any

from psycopg.types.json import Jsonb

from smi_ingestion.db import Database
from smi_ingestion.event_pages import utc_text
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import marked_cursor

from . import codes
from .contracts import ChannelSettings, Unpicklable, digest_bytes, normal_address, pinned_document, usable_credential
from .store import ACCESS_DENIED, current_version, lock_commands, pinned_recipient, storage
from .template import MessageFacts, render
from .transport import Endpoint, Envelope, SendResult, SimulatedTransport, SmtpTransport, Transport

_COUNTED = {codes.ACCEPTED: 'accepted', codes.WAITING: 'retried', codes.FAILED: 'failed', codes.UNCERTAIN: 'uncertain'}
_ENDS_CALL = (codes.AUTHENTICATION_REFUSED, codes.PROTOCOL_UNSUPPORTED)


def send_lock_name(workspace_id: str) -> str:
    return f'notification-send:{workspace_id}'


class _LockLost(Exception):
    """The attempt is not ``prepared`` now, or this process does not hold the send lock now."""


class Delivery(Unpicklable):
    """The sender of one workspace. It holds the credential; no text form of it shows a value.

    ``channel`` is the running channel configuration; its credential flag is computed here from ``credential``.
    ``transport`` replaces the transport of both modes in a test.
    """

    def __init__(self, db: Database, workspace_id: str = 'local', *, channel: ChannelSettings | None = None, credential: str | None = None,
                 transport: Transport | None = None, automations: Iterable[str] = ()):
        self.db, self.workspace_id = db, workspace_id
        self.channel = replace(channel or ChannelSettings(), credential_available=usable_credential(credential))
        self._credential, self._transport, self.automations = credential, transport, frozenset(automations)

    def __repr__(self) -> str:
        return 'Delivery(...)'

    def run_due(self, actor: ActorContext, *, deadline: float, now: Callable[[], float]) -> dict[str, Any]:
        """Resolve each interrupted attempt, then start at most ``batch_size`` attempts of due deliveries.

        ``now`` reads the monotonic clock and ``deadline`` is a value of it. The result is ``{attempted, accepted, retried,
        failed, uncertain, waiting, next_due, reason}``: the state changes of this call, the deliveries that wait after it,
        and the earliest readable time of one of them while the channel is active.
        """
        actor.require_workspace(self.workspace_id)
        if actor.kind != 'automation' or actor.actor_id not in self.automations:
            raise EvidenceError(ACCESS_DENIED)
        counts = dict.fromkeys(('attempted', 'accepted', 'retried', 'failed', 'uncertain'), 0)
        with self._send_lock() as session:
            if session is None:
                reason: str | None = codes.DELIVERY_BUSY
            else:
                self._resolve(counts)
                reason = self._send_due(session, counts, deadline, now)
        waiting, next_due = self._waiting()
        return {**counts, 'waiting': waiting, 'next_due': next_due if reason is None or reason in _ENDS_CALL else None, 'reason': reason}

    @contextmanager
    def _send_lock(self) -> Iterator[Any]:
        """The session that holds the send lock, or None when another process holds it."""
        session = self.db.connect()
        try:
            session.commit()
            session.autocommit = True
            granted = session.execute('SELECT pg_try_advisory_lock(hashtextextended(%s,0)) AS granted', (send_lock_name(self.workspace_id),)).fetchone()['granted']
            yield session if granted else None
        finally:
            session.close()

    def _waiting(self) -> tuple[int, str | None]:
        with storage(self.db) as connection:
            row = marked_cursor(connection).execute(
                'SELECT count(*) AS n,min(d.next_attempt_at) FILTER (WHERE isfinite(d.next_attempt_at)) AS due FROM notification_deliveries d '
                'JOIN notification_events e ON e.id=d.event_id WHERE e.workspace_id=%s AND d.state=%s', (self.workspace_id, codes.WAITING)).fetchone()
        due = utc_text(row['due']) if isinstance(row['due'], datetime) else None
        return row['n'], due if isinstance(due, str) else None

    # Interrupted attempts.

    def _resolve(self, counts: dict[str, int]) -> None:
        """End each attempt that a stopped process left open, in each channel state. The send lock proves that no process works on it."""
        with storage(self.db) as connection:
            lock_commands(connection, self.workspace_id)
            rows = connection.execute(
                'SELECT d.id,d.attempt_count,a.state,a.dispatched_at IS NOT NULL AS dispatched FROM notification_deliveries d '
                'JOIN notification_events e ON e.id=d.event_id LEFT JOIN notification_attempts a ON a.delivery_id=d.id AND a.number=d.attempt_count '
                'WHERE e.workspace_id=%s AND d.state=%s ORDER BY d.id FOR UPDATE OF d', (self.workspace_id, codes.SENDING)).fetchall()
            for row in rows:
                # Without its attempt row nothing proves that no message left the process.
                certain = row['state'] == codes.PREPARED or (row['state'] == codes.FINISHED and not row['dispatched'])
                result = SendResult(codes.INTERRUPTED_BEFORE_DISPATCH, codes.CLASS_RETRY, {}) if certain else \
                    SendResult(codes.INTERRUPTED_AFTER_DISPATCH, codes.CLASS_UNCERTAIN, {})
                connection.execute('UPDATE notification_attempts SET state=%s,code=%s,finished_at=now() WHERE delivery_id=%s AND number=%s AND state<>%s',
                                   (codes.FINISHED, result.code, row['id'], row['attempt_count'], codes.FINISHED))
                self._apply(connection, row['id'], row['attempt_count'], result, counts)

    # Attempts.

    def _send_due(self, session: Any, counts: dict[str, int], deadline: float, now: Callable[[], float]) -> str | None:
        """Send due deliveries one after the other; return the reason that ended the call, or None."""
        while True:
            prepared, reason = self._prepare(counts, deadline, now)
            if prepared is None:
                return reason
            counts['attempted'] += 1
            result = self._submit(session, prepared)
            self._finish(prepared, result, counts)
            if result.code in _ENDS_CALL:
                return result.code

    def _prepare(self, counts: dict[str, int], deadline: float, now: Callable[[], float]) -> tuple[dict[str, Any] | None, str | None]:
        """Commit the ``prepared`` attempt of the next due delivery, or return None with the state that stops the call.

        A delivery whose message cannot be made again as it was pinned becomes ``failed`` with no attempt row.
        """
        while True:
            with storage(self.db) as connection:
                lock_commands(connection, self.workspace_id)
                version = current_version(connection, self.workspace_id)
                state, reason = self.channel.state(version)
                if state != codes.ACTIVE or version is None:
                    return None, reason if state == codes.BLOCKED else state
                current = pinned_document(version['document'])
                if current is None:
                    return None, codes.CONFIGURATION_CHANGED  # the activated copy is damaged, so the running file differs from it
                if counts['attempted'] >= current['batch_size']:
                    return None, None
                row = marked_cursor(connection).execute(
                    'SELECT d.id,d.message_id,d.template_version,d.body_digest,d.created_at,d.attempt_count,e.owner_kind,e.outcome,'
                    'e.owner_event_id::text AS owner_event_id,e.event_created_at,o.message_id AS original_message_id,p.document,'
                    '(SELECT max(a.number) FROM notification_attempts a WHERE a.delivery_id=d.id) AS last_number '
                    'FROM notification_deliveries d JOIN notification_events e ON e.id=d.event_id LEFT JOIN notification_deliveries o ON o.id=d.original_id '
                    'LEFT JOIN notification_preferences p ON p.workspace_id=e.workspace_id AND p.version=d.preference_version '
                    'WHERE e.workspace_id=%s AND d.state=%s AND (d.next_attempt_at IS NULL OR d.next_attempt_at<=now()) '
                    'ORDER BY d.next_attempt_at NULLS FIRST,d.id LIMIT 1 FOR UPDATE OF d', (self.workspace_id, codes.WAITING)).fetchone()
                if row is None:
                    return None, None
                document = pinned_document(row['document'])
                content = _message(row, document)
                if document is None or content is None:
                    connection.execute('UPDATE notification_deliveries SET state=%s,reason=%s,next_attempt_at=NULL,finished_at=now() WHERE id=%s',
                                       (codes.FAILED, codes.MESSAGE_REFUSED, row['id']))
                    counts['failed'] += 1
                    continue
                if deadline - now() < document['timeout_seconds'] + 1:
                    return None, None
                number = max(row['attempt_count'], row['last_number'] or 0) + 1
                connection.execute('INSERT INTO notification_attempts(delivery_id,number,state,prepared_at) VALUES (%s,%s,%s,now())',
                                   (row['id'], number, codes.PREPARED))
                connection.execute('UPDATE notification_deliveries SET state=%s,reason=NULL,next_attempt_at=NULL,attempt_count=%s WHERE id=%s',
                                   (codes.SENDING, number, row['id']))
            return {'id': row['id'], 'number': number, 'mode': current['mode'],
                    'envelope': Envelope(document['sender'], document['recipient'], content),
                    'endpoint': Endpoint(current['host'], current['port'], current['security'], current['username'], document['timeout_seconds'])}, None

    def _submit(self, session: Any, prepared: Mapping[str, Any]) -> SendResult:
        """Call the transport with no open transaction; an exception of it has the result of the point that the attempt reached."""
        dispatched = False

        def on_dispatch() -> None:
            nonlocal dispatched
            # This statement runs in the session of the lock: without that session, or after another process ended the
            # attempt, it changes no row, and the message does not leave.
            changed = session.execute(
                "UPDATE notification_attempts SET state=%s,dispatched_at=now() WHERE delivery_id=%s AND number=%s AND state=%s AND EXISTS "
                "(SELECT 1 FROM pg_locks WHERE locktype='advisory' AND pid=pg_backend_pid() AND granted)",
                (codes.DISPATCHED, prepared['id'], prepared['number'], codes.PREPARED)).rowcount
            if changed != 1:
                raise _LockLost
            dispatched = True
        transport = self._transport or (SimulatedTransport() if prepared['mode'] == codes.SIMULATED else SmtpTransport())
        try:
            return transport.send(prepared['envelope'], endpoint=prepared['endpoint'], credential=self._credential, on_dispatch=on_dispatch)
        except Exception:  # its text can hold an address or a server reply, so nothing of it is kept
            if dispatched:
                return SendResult(codes.ACCEPTANCE_UNKNOWN, codes.CLASS_UNCERTAIN, {})
            return SendResult(codes.CONNECTION_FAILED, codes.CLASS_RETRY, {})

    def _finish(self, prepared: Mapping[str, Any], result: SendResult, counts: dict[str, int]) -> None:
        """Commit the result of an attempt; an attempt that another process ended keeps its result."""
        receipt = {'point': result.receipt.get('point'), 'reply_code': result.receipt.get('reply_code'),
                   'simulated': result.receipt.get('simulated', prepared['mode'] == codes.SIMULATED)}
        with storage(self.db) as connection:
            lock_commands(connection, self.workspace_id)
            connection.execute('SELECT id FROM notification_deliveries WHERE id=%s FOR UPDATE', (prepared['id'],))
            changed = connection.execute('UPDATE notification_attempts SET state=%s,code=%s,receipt=%s,finished_at=now() WHERE delivery_id=%s AND number=%s '
                                         'AND state<>%s', (codes.FINISHED, result.code, Jsonb(receipt), prepared['id'], prepared['number'], codes.FINISHED))
            if changed.rowcount:
                self._apply(connection, prepared['id'], prepared['number'], result, counts)

    def _apply(self, connection: Any, delivery_id: Any, number: int, result: SendResult, counts: dict[str, int]) -> None:
        """Move a ``sending`` delivery to the state of its result."""
        state, reason, wait = self._next_state(connection, delivery_id, number, result)
        changed = connection.execute(
            'UPDATE notification_deliveries SET state=%(s)s,reason=%(r)s,next_attempt_at=now()+make_interval(secs=>%(w)s),'
            'finished_at=CASE WHEN %(w)s::float8 IS NULL THEN now() END WHERE id=%(i)s AND state=%(sending)s',
            {'s': state, 'r': reason, 'w': wait, 'i': delivery_id, 'sending': codes.SENDING})
        if changed.rowcount and state in _COUNTED:
            counts[_COUNTED[state]] += 1

    def _next_state(self, connection: Any, delivery_id: Any, number: int, result: SendResult) -> tuple[str, str, float | None]:
        """The state, the reason and the wait in seconds (only for ``waiting``) after a result."""
        if result.result_class != codes.CLASS_RETRY:
            state = {codes.CLASS_ACCEPTED: codes.ACCEPTED, codes.CLASS_FINAL: codes.FAILED}.get(result.result_class, codes.UNCERTAIN)
            return state, result.code, None
        stored = marked_cursor(connection).execute(
            'SELECT p.document FROM notification_deliveries d JOIN notification_events e ON e.id=d.event_id JOIN notification_preferences p '
            'ON p.workspace_id=e.workspace_id AND p.version=d.preference_version WHERE d.id=%s', (delivery_id,)).fetchone()
        pinned = pinned_document(stored['document']) if stored else None
        version = current_version(connection, self.workspace_id)
        if version is not None and version['state'] == codes.DISABLED:
            return codes.CANCELLED, codes.RECIPIENT_DISABLED, None
        recipient = pinned_recipient(version['document']) if version is not None else None
        if pinned is not None and recipient is not None and normal_address(pinned['recipient']) != recipient:
            return codes.CANCELLED, codes.RECIPIENT_REPLACED, None
        if pinned is None:
            return codes.WAITING, result.code, 0.0  # the next run checks the pinned document and ends the delivery
        if number >= pinned['max_attempts']:
            return codes.FAILED, codes.ATTEMPT_LIMIT_REACHED, None
        return codes.WAITING, result.code, float(min(pinned['retry_base_seconds'] * 2 ** (number - 1), pinned['retry_max_seconds']))


def _message(row: Mapping[str, Any], document: Mapping[str, Any] | None) -> bytes | None:
    """The message of a delivery when it is equal to the pinned one, else None."""
    if document is None or not isinstance(row['created_at'], datetime) or not isinstance(row['event_created_at'], datetime):
        return None
    try:
        content = render(row['template_version'], document, MessageFacts(row['owner_kind'], row['outcome'], row['owner_event_id'], row['event_created_at'],
                                                                         row['created_at'], row['message_id'], row['original_message_id']))
    except (KeyError, OverflowError, UnicodeError):
        return None
    return content if digest_bytes(content) == row['body_digest'] else None
