"""The conversation owner: saved threads, turns, context members and drafts (S15 AC1–AC11).

Each command takes the request lock and then the conversation lock, and checks in this order:
authority, existence, the saved request, then the current state (IMPLEM-019, catalog C6.9).
Every command first expires old rows in its own transaction. A read writes no row and shows no
human text of an expired row. Answers stay with ``KnowledgeAssistant``; this owner stores only
the human input, the context references and their bounds.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from psycopg import sql

from smi_assistant.context import MAX_CONTEXT_BYTES as PORT_CONTEXT_BYTES
from smi_assistant.context import ContextItem, QuestionContext, context_digest
from smi_assistant.store import KnowledgeAssistant
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext

from . import codes
from .model import (FIRST_INPUT_CUT, MAX_CONTEXT_BYTES, MAX_CONTEXT_TURNS, MAX_TURNS, MAX_VERSION, UNREADABLE_ANSWER, Candidate, ConversationSettings, select_context,
                    turn_state, valid_draft, valid_input, valid_title, version_value)

UNREADABLE = {'state': 'unreadable', 'code': codes.K1_VALUE_UNREADABLE}
RETENTION_ACTOR = 'conversation-retention'
MAX_EXPIRY_LIMIT = 10_000
# Python holds a time from year 1 to 9999; a stored time outside these bounds reads as unreadable (as S14).
_LOW, _HIGH = '0002-01-01 00:00+00', '9999-12-30 00:00+00'


def _readable(expression: sql.Composable) -> sql.Composed:
    """Whether a time expression is inside the readable range (null for a null time)."""
    return sql.SQL('({e} BETWEEN {low}::timestamptz AND {high}::timestamptz)').format(e=expression, low=sql.Literal(_LOW), high=sql.Literal(_HIGH))


def _guarded(expression: sql.Composable, name: str, *terms: sql.Composable) -> sql.Composed:
    """Select a time as ``name`` when readable, else null, and the flag ``<name>__damaged``.

    ``terms`` are the stored times that ``expression`` is computed from (the two terms of an effective expiry). A
    damaged term makes the value unreadable also when the result is readable; a null term is no term.
    """
    readable = sql.SQL(' AND ').join([_readable(expression), *(sql.SQL('({t} IS NULL OR {r})').format(t=t, r=_readable(t)) for t in terms)])
    return sql.SQL('CASE WHEN {r} THEN {e} END AS {a}, ({e} IS NOT NULL AND NOT coalesce({r}, false)) AS {d}').format(
        r=readable, e=expression, a=sql.Identifier(name), d=sql.Identifier(name + '__damaged'))


class ConversationConflict(EvidenceError):
    """A head or draft version conflict with the expected and the current value."""

    def __init__(self, code: str, expected: int, current: int):
        super().__init__(code)
        self.expected, self.current = expected, current


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise EvidenceError(code)


def _uuid(value: Any) -> str | None:
    try:
        return value if isinstance(value, str) and str(uuid.UUID(value)) == value else None
    except ValueError:
        return None


def _identity(value: Any, code: str) -> str:
    """The canonical UUID text of ``value``, else the owner code ``code``."""
    identity = _uuid(value)
    if identity is None:
        raise EvidenceError(code)
    return identity


def _digest(document: dict) -> str:
    return hashlib.sha256(json.dumps(document, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _times(table: str, *columns: str) -> sql.Composed:
    """Select each time column of ``table`` with ``_guarded``."""
    return sql.SQL(', ').join(_guarded(sql.Identifier(table, column), column) for column in columns)


def _time(row: dict, column: str, prefix: str = '') -> Any:
    """The ISO text of a time column read by ``_times``, null, or the unreadable value."""
    if row[prefix + column + '__damaged']:
        return dict(UNREADABLE)
    value = row[prefix + column]
    return value.isoformat() if value is not None else None


def _bounded(value: Any, low: int, high: int) -> Any:
    return value if type(value) is int and low <= value <= high else dict(UNREADABLE)


class Conversations:
    """Saved conversations of human actors of one workspace.

    ``settings`` is the ``[conversations]`` section or None. With storage off (None or ``enabled``
    false) each operation except ``answer`` and ``expire`` raises ``conversation_persistence_disabled``.
    """

    def __init__(self, db: Database, workspace_id: str, assistant: KnowledgeAssistant, settings: ConversationSettings | None):
        if assistant.workspace_id != workspace_id:
            raise ValueError('conversation_workspace_mismatch')
        self.db, self.workspace_id, self.assistant, self.settings = db, workspace_id, assistant, settings
        self.retention = ActorContext(workspace_id, RETENTION_ACTOR, 'automation')

    @property
    def enabled(self) -> bool:
        return self.settings is not None and self.settings.enabled

    def migrate(self) -> None:
        """Install the four conversation tables after the answer storage."""
        self.assistant.migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    # Shared rules.

    def _start(self, actor: ActorContext) -> ConversationSettings:
        """Storage, then authority: the workspace and a human actor. Return the settings in force."""
        settings = self.settings
        if settings is None or not settings.enabled:
            raise EvidenceError(codes.CONVERSATION_PERSISTENCE_DISABLED)
        actor.require_workspace(self.workspace_id)
        _require(actor.kind == 'human', codes.HUMAN_ACTION_REQUIRED)
        return settings

    def begin(self, actor: ActorContext) -> ConversationSettings:
        """The first step of each command (CC1-CC6): storage, authority, then ``expire()`` with no limit; return the settings.

        The K1 routes call it before they parse the body, so a later refusal, also a parse refusal, keeps this expiry.
        """
        settings = self._start(actor)
        self.expire()
        return settings

    def _conversation_expiry(self, alias: str = 'c') -> sql.Composable:
        """The effective expiry of a conversation: the earlier of the stored date and the last activity plus the current retention."""
        stored = sql.Identifier(alias, 'expires_at')
        if self.settings is None or not self.settings.enabled:
            return stored
        return sql.SQL('LEAST({stored}, {activity} + make_interval(days => {days}))').format(
            stored=stored, activity=sql.Identifier(alias, 'last_activity_at'), days=sql.Literal(self.settings.retention_days))

    def _draft_expiry(self, alias: str = 'd') -> sql.Composable:
        stored = sql.Identifier(alias, 'expires_at')
        if self.settings is None or not self.settings.enabled:
            return stored
        return sql.SQL('LEAST({stored}, {saved} + make_interval(days => {days}))').format(
            stored=stored, saved=sql.Identifier(alias, 'saved_at'), days=sql.Literal(self.settings.draft_retention_days))

    @contextmanager
    def _transaction(self) -> Iterator[Any]:
        with self.db.connect() as connection:
            yield connection

    def _lock(self, connection, key: str) -> None:
        connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (key,))

    def _request_lock(self, connection, command: str, request_id: str) -> None:
        self._lock(connection, f'k1-request:{self.workspace_id}:{command}:{request_id}')

    def _conversation_lock(self, connection, conversation_id: str) -> None:
        self._lock(connection, f'k1-conversation:{self.workspace_id}:{conversation_id}')

    def _conversation(self, connection, conversation_id: str, actor: ActorContext) -> dict:
        """The conversation row of ``actor`` with its effective expiry flag, else ``conversation_not_found``.

        Times are read only as range flags, so a tampered time never raises at the driver.
        """
        identity = _identity(conversation_id, codes.CONVERSATION_NOT_FOUND)
        row = connection.execute(sql.SQL(
            'SELECT c.id, c.state, c.head, c.include_synthetic, ({expiry} <= now()) AS expired, '
            'NOT coalesce({created} AND {activity} AND {stored}, false) AS times_damaged, '
            'd.version AS draft_version FROM assistant_conversations c LEFT JOIN conversation_drafts d ON d.conversation_id = c.id '
            'WHERE c.id = %s AND c.workspace_id = %s AND c.actor_id = %s').format(
            expiry=self._conversation_expiry(), created=_readable(sql.Identifier('c', 'created_at')),
            activity=_readable(sql.Identifier('c', 'last_activity_at')), stored=_readable(sql.Identifier('c', 'expires_at'))),
            (identity, self.workspace_id, actor.actor_id)).fetchone()
        _require(row is not None, codes.CONVERSATION_NOT_FOUND)
        return row

    @staticmethod
    def _current(row: dict) -> None:
        """The state checks of a command after the saved request: removed, expired, unreadable."""
        _require(row['state'] != 'deleted', codes.CONVERSATION_DELETED)
        _require(row['state'] != 'expired' and not row['expired'], codes.CONVERSATION_EXPIRED)
        _require(not row['times_damaged'] and type(row['head']) is int and 0 <= row['head'] <= MAX_TURNS, codes.CONVERSATION_STATE_UNREADABLE)
        version = row['draft_version']
        _require(version is None or type(version) is int and 0 <= version < MAX_VERSION, codes.CONVERSATION_STATE_UNREADABLE)

    def _turn_row(self, connection, turn_id: str, actor: ActorContext) -> dict:
        identity = _identity(turn_id, codes.CONVERSATION_TURN_NOT_FOUND)
        row = connection.execute(sql.SQL(
            'SELECT t.id, t.conversation_id, t.input, t.context_max_turns, t.context_max_bytes, c.include_synthetic, {times} FROM conversation_turns t '
            'JOIN assistant_conversations c ON c.id = t.conversation_id WHERE t.id = %s AND t.workspace_id = %s AND c.actor_id = %s').format(
            times=_times('t', 'preparation_started_at', 'cancelled_at')), (identity, self.workspace_id, actor.actor_id)).fetchone()
        _require(row is not None, codes.CONVERSATION_TURN_NOT_FOUND)
        return row

    # Expiry (AC10).

    def expire(self, *, limit: int | None = None) -> dict[str, int]:
        """Remove expired rows in database time, one item per transaction; return the counts of this call.

        ``conversations``: conversations removed (state ``expired``); ``drafts``: drafts of remaining
        conversations whose text this call set to null; ``answers``: answers whose question this call removed
        (of removed conversations and of turn answers without a turn). ``limit`` N (1–10,000) limits one call to at
        most N conversations, N drafts and N answers without a turn; ``answers`` can be larger than N, because it also
        counts each answer of a removed conversation.
        """
        _require(limit is None or type(limit) is int and 1 <= limit <= MAX_EXPIRY_LIMIT, codes.INVALID_EXPIRY_LIMIT)
        bound = sql.SQL('') if limit is None else sql.SQL(' LIMIT {}').format(sql.Literal(limit))
        counts = {'conversations': 0, 'drafts': 0, 'answers': 0}
        expiry, draft_expiry = self._conversation_expiry(), self._draft_expiry()
        with self.db.connect() as connection:
            rows = connection.execute(sql.SQL(
                "SELECT c.id FROM assistant_conversations c WHERE c.workspace_id = %s AND c.state = 'active' AND {e} <= now() "
                'ORDER BY {e}, c.id{bound}').format(e=expiry, bound=bound), (self.workspace_id,)).fetchall()
            connection.commit()
            for row in rows:
                conversation_id = str(row['id'])
                self._conversation_lock(connection, conversation_id)
                current = connection.execute(sql.SQL("SELECT c.id FROM assistant_conversations c WHERE c.id = %s AND c.state = 'active' "
                                                     'AND {e} <= now()').format(e=expiry), (conversation_id,)).fetchone()
                if current is not None:
                    counts['answers'] += self._remove(connection, conversation_id, 'expired')
                    counts['conversations'] += 1
                connection.commit()
            drafts = connection.execute(sql.SQL(
                "SELECT d.conversation_id FROM conversation_drafts d JOIN assistant_conversations c ON c.id = d.conversation_id "
                "WHERE d.workspace_id = %s AND c.state = 'active' AND NOT ({e} <= now()) AND d.text <> '' AND {de} <= now() "
                'ORDER BY {de}, d.conversation_id{bound}').format(e=expiry, de=draft_expiry, bound=bound), (self.workspace_id,)).fetchall()
            connection.commit()
            for row in drafts:
                conversation_id = str(row['conversation_id'])
                self._conversation_lock(connection, conversation_id)
                changed = connection.execute(sql.SQL(
                    "UPDATE conversation_drafts d SET text = NULL, expired_at = now() WHERE d.conversation_id = %s AND d.text <> '' "
                    'AND {de} <= now()').format(de=draft_expiry), (conversation_id,)).rowcount
                counts['drafts'] += changed
                connection.commit()
            orphans = connection.execute(sql.SQL(
                "SELECT a.id FROM knowledge_answers a WHERE a.workspace_id = %s AND a.request_id LIKE 'k1:turn:%%' "
                'AND a.question_removed_at IS NULL AND NOT EXISTS (SELECT 1 FROM conversation_turns t '
                "WHERE t.workspace_id = a.workspace_id AND a.request_id = 'k1:turn:' || t.id::text) ORDER BY a.id{bound}").format(bound=bound),
                (self.workspace_id,)).fetchall()
            connection.commit()
            for row in orphans:
                if self.assistant.remove_question(str(row['id']), self.retention, connection=connection):
                    counts['answers'] += 1
                connection.commit()
        return counts

    def _remove(self, connection, conversation_id: str, state: str, request_id: str | None = None, digest: str | None = None) -> int:
        """Delete the turns, members and draft of one conversation, remove each turn answer question; return the answers changed."""
        turns = [str(row['id']) for row in connection.execute('SELECT id FROM conversation_turns WHERE conversation_id = %s', (conversation_id,))]
        answers = self.assistant.find_answers(['k1:turn:' + turn for turn in turns], self.retention, connection=connection)
        changed = sum(self.assistant.remove_question(answer, self.retention, connection=connection) for answer in answers.values())
        connection.execute('DELETE FROM turn_context_members WHERE turn_id = ANY(%s::uuid[])', (turns,))
        connection.execute('DELETE FROM conversation_turns WHERE conversation_id = %s', (conversation_id,))
        connection.execute('DELETE FROM conversation_drafts WHERE conversation_id = %s', (conversation_id,))
        connection.execute('UPDATE assistant_conversations SET title = NULL, state = %s, removed_at = now(), deletion_request_id = %s, '
                           'deletion_digest = %s WHERE id = %s', (state, request_id, digest, conversation_id))
        return changed

    # Commands (AC3, AC4, AC6, AC9, AC10).

    def create(self, actor: ActorContext, *, request_id: str, title: str | None = None, include_synthetic: bool = False) -> dict:
        """CC1: save an active conversation with head 0, or reopen the exact saved request (``duplicate``)."""
        settings = self.begin(actor)
        _require(valid_title(title), codes.INVALID_CONVERSATION_TITLE)
        _require(type(include_synthetic) is bool and isinstance(request_id, str) and 0 < len(request_id) <= 200, codes.INVALID_CONVERSATION_REQUEST)
        identity, digest = 'k1:create:' + request_id, _digest({'actor': actor.actor_id, 'title': title, 'synthetic': include_synthetic})
        with self._transaction() as connection:
            self._request_lock(connection, 'create', request_id)
            prior = connection.execute('SELECT id, request_digest, head FROM assistant_conversations WHERE workspace_id = %s AND request_id = %s',
                                       (self.workspace_id, identity)).fetchone()
            if prior is not None:
                _require(prior['request_digest'] == digest, codes.CONVERSATION_REQUEST_CONFLICT)
                return self._receipt('duplicate', conversation_id=str(prior['id']), head=_bounded(prior['head'], 0, MAX_TURNS))
            conversation_id = str(uuid.uuid4())
            connection.execute('INSERT INTO assistant_conversations (id, workspace_id, actor_id, request_id, request_digest, title, include_synthetic, '
                               "state, head, created_at, last_activity_at, expires_at) VALUES (%s,%s,%s,%s,%s,%s,%s,'active',0,now(),now(),"
                               'now() + make_interval(days => %s))',
                               (conversation_id, self.workspace_id, actor.actor_id, identity, digest, title, include_synthetic, settings.retention_days))
            connection.execute("INSERT INTO conversation_drafts (conversation_id, workspace_id, version, text) VALUES (%s,%s,0,'')",
                               (conversation_id, self.workspace_id))
        return self._receipt('created', conversation_id=conversation_id, head=0, draft_version=0)

    def send(self, conversation_id: str, actor: ActorContext, *, request_id: str, expected_head: int, input: str,
             draft_version: int | None) -> dict:
        """CC2: accept one turn at ``expected_head`` and fix its context window; no model call."""
        settings = self.begin(actor)
        _require(valid_input(input), codes.INVALID_CONVERSATION_INPUT)
        _require(version_value(expected_head), codes.INVALID_CONVERSATION_HEAD)
        _require(draft_version is None or version_value(draft_version), codes.INVALID_CONVERSATION_DRAFT)
        _require(isinstance(request_id, str) and 0 < len(request_id) <= 200, codes.INVALID_CONVERSATION_REQUEST)
        identity = 'k1:send:' + request_id
        with self._transaction() as connection:
            self._request_lock(connection, 'send', request_id)
            row = self._conversation(connection, conversation_id, actor)
            conversation_id = str(row['id'])
            self._conversation_lock(connection, conversation_id)
            row = self._conversation(connection, conversation_id, actor)
            digest = _digest({'actor': actor.actor_id, 'conversation_id': conversation_id, 'input': input, 'expected_head': expected_head,
                              'draft_version': draft_version})
            prior = connection.execute('SELECT id, conversation_id, ordinal, request_digest FROM conversation_turns WHERE workspace_id = %s AND request_id = %s',
                                       (self.workspace_id, identity)).fetchone()
            if prior is not None:
                _require(prior['request_digest'] == digest, codes.CONVERSATION_REQUEST_CONFLICT)
                return self._receipt('duplicate', conversation_id=conversation_id, turn_id=str(prior['id']),
                                     head=_bounded(prior['ordinal'], 1, MAX_TURNS), draft_version=row['draft_version'], state='accepted')
            self._current(row)
            head = row['head']
            _require(head < MAX_TURNS, codes.CONVERSATION_TURN_LIMIT_REACHED)
            if expected_head != head:
                raise ConversationConflict(codes.CONVERSATION_HEAD_CONFLICT, expected_head, head)
            turn_id = str(uuid.uuid4())
            window = connection.execute(sql.SQL('SELECT id, ordinal, input, {cancelled} FROM conversation_turns WHERE conversation_id = %s '
                                                'ORDER BY ordinal DESC LIMIT %s').format(cancelled=_times('conversation_turns', 'cancelled_at')),
                                        (conversation_id, settings.max_context_turns)).fetchall()
            # A damaged stored time or ordinal of a prior turn is damaged state: no context is fixed from it.
            _require(all(not t['cancelled_at__damaged'] and _bounded(t['ordinal'], 1, MAX_TURNS) == t['ordinal'] for t in window),
                     codes.CONVERSATION_STATE_UNREADABLE)
            answers = self.assistant.find_answers(['k1:turn:' + str(t['id']) for t in window], actor, connection=connection)
            candidates = [Candidate(str(t['id']), t['ordinal'], t['input'], t['cancelled_at'] is not None, answers.get('k1:turn:' + str(t['id'])))
                          for t in window]
            parent = connection.execute('SELECT id FROM conversation_turns WHERE conversation_id = %s AND ordinal = %s', (conversation_id, head)).fetchone()
            connection.execute('INSERT INTO conversation_turns (id, conversation_id, workspace_id, ordinal, request_id, request_digest, input, '
                               'parent_turn_id, context_max_turns, context_max_bytes, older_omitted_count, accepted_at) '
                               'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now())',
                               (turn_id, conversation_id, self.workspace_id, head + 1, identity, digest, input, parent['id'] if parent else None,
                                settings.max_context_turns, settings.max_context_bytes, head - len(window)))
            for position, (candidate, disposition, reason, size) in enumerate(select_context(candidates, settings.max_context_bytes), start=1):
                connection.execute('INSERT INTO turn_context_members (turn_id, position, member_turn_id, member_ordinal, disposition, reason, item_bytes, '
                                   'answer_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)',
                                   (turn_id, position, candidate.turn_id, candidate.ordinal, disposition, reason, size, candidate.answer_id))
            connection.execute('UPDATE assistant_conversations SET head = %s, last_activity_at = now(), expires_at = now() + make_interval(days => %s) '
                               'WHERE id = %s', (head + 1, settings.retention_days, conversation_id))
            version = row['draft_version']
            if draft_version is not None and draft_version == version:
                version += 1
                connection.execute("UPDATE conversation_drafts SET text = '', version = %s, saved_at = now(), "
                                   'expires_at = now() + make_interval(days => %s), expired_at = NULL WHERE conversation_id = %s',
                                   (version, settings.draft_retention_days, conversation_id))
        return self._receipt('accepted', conversation_id=conversation_id, turn_id=turn_id, head=head + 1, draft_version=version, state='accepted')

    def prepare(self, turn_id: str, actor: ActorContext) -> dict:
        """CC3: fix the context, mark the preparation start, then ask the answer owner once with no open transaction."""
        settings = self.begin(actor)
        with self._transaction() as connection:
            turn = self._turn_row(connection, turn_id, actor)
            turn_id, conversation_id = str(turn['id']), str(turn['conversation_id'])
            self._conversation_lock(connection, conversation_id)
            turn = self._turn_row(connection, turn_id, actor)
            self._current(self._conversation(connection, conversation_id, actor))
            _require(not turn['cancelled_at__damaged'] and not turn['preparation_started_at__damaged'], codes.CONVERSATION_STATE_UNREADABLE)
            # The stored acceptance bounds fix the context; a value outside the settings range is damaged state.
            _require(_bounded(turn['context_max_turns'], 0, MAX_CONTEXT_TURNS) == turn['context_max_turns']
                     and _bounded(turn['context_max_bytes'], 0, MAX_CONTEXT_BYTES) == turn['context_max_bytes'], codes.CONVERSATION_STATE_UNREADABLE)
            _require(turn['cancelled_at'] is None, codes.CONVERSATION_TURN_CANCELLED)
            if turn['preparation_started_at'] is not None:
                answer_id = self.assistant.find_answers(['k1:turn:' + turn_id], actor, connection=connection).get('k1:turn:' + turn_id)
                _require(answer_id is not None, codes.CONVERSATION_TURN_PREPARING)
                return self._receipt('duplicate', conversation_id=conversation_id, turn_id=turn_id, answer_id=answer_id,
                                     state=self._state(connection, turn, answer_id, actor))
            items = self._fix_context(connection, turn, actor)
            connection.execute('UPDATE conversation_turns SET preparation_started_at = now(), context_digest = %s WHERE id = %s',
                               (context_digest([item.document() for item in items]), turn_id))
            connection.execute('UPDATE assistant_conversations SET last_activity_at = now(), expires_at = now() + make_interval(days => %s) '
                               'WHERE id = %s', (settings.retention_days, conversation_id))
            question, synthetic = turn['input'], turn['include_synthetic']
        context = QuestionContext(tuple(items)) if items else None
        answer = self.assistant.ask(question, actor, request_id='k1:turn:' + turn_id, include_synthetic=synthetic, context=context)
        with self._transaction() as connection:
            if connection.execute('SELECT 1 FROM conversation_turns WHERE id = %s', (turn_id,)).fetchone() is None:
                self.assistant.remove_question(answer['answer_id'], self.retention, connection=connection)
                connection.commit()
                raise EvidenceError(codes.CONVERSATION_TURN_NOT_FOUND)
            turn = self._turn_row(connection, turn_id, actor)
            state = self._state(connection, turn, answer['answer_id'], actor)
        return self._receipt('prepared', conversation_id=conversation_id, turn_id=turn_id, answer_id=answer['answer_id'], state=state)

    def _fix_context(self, connection, turn: dict, actor: ActorContext) -> list:
        """At preparation: mark included members whose turn is now cancelled and fix the answer IDs (AC5, S15-R1-C3).

        No byte bound applies again: the send-time bound reserved the answer-ID bytes, so the included items fit the
        context port. A stored context above the port bound is damaged state: ``conversation_state_unreadable`` before any
        write, so the turn never starts a preparation that ``ask`` would refuse.
        """
        members = connection.execute(sql.SQL('SELECT m.position, m.member_turn_id, m.member_ordinal, m.disposition, t.input, {cancelled} '
                                             'FROM turn_context_members m JOIN conversation_turns t ON t.id = m.member_turn_id '
                                             'WHERE m.turn_id = %s AND m.disposition <> %s ORDER BY m.position').format(
                                                 cancelled=_times('t', 'cancelled_at')), (turn['id'], 'omitted')).fetchall()
        _require(all(_bounded(m['member_ordinal'], 1, MAX_TURNS) == m['member_ordinal'] and not m['cancelled_at__damaged'] for m in members),
                 codes.CONVERSATION_STATE_UNREADABLE)
        answers = self.assistant.find_answers(['k1:turn:' + str(m['member_turn_id']) for m in members], actor, connection=connection)
        fixed = []
        for member in members:
            item = ContextItem(member['member_ordinal'], member['input'], answers.get('k1:turn:' + str(member['member_turn_id'])))
            cancelled = member['disposition'] == 'cancelled' or member['cancelled_at'] is not None
            fixed.append((member['position'], 'cancelled' if cancelled else 'included', item))
        items = sorted((item for _, disposition, item in fixed if disposition == 'included'), key=lambda item: item.ordinal)
        _require(sum(item.item_bytes() for item in items) <= PORT_CONTEXT_BYTES, codes.CONVERSATION_STATE_UNREADABLE)
        for position, disposition, item in fixed:
            connection.execute('UPDATE turn_context_members SET disposition = %s, reason = NULL, item_bytes = %s, answer_id = %s '
                               'WHERE turn_id = %s AND position = %s', (disposition, item.item_bytes(), item.answer_id, turn['id'], position))
        return items

    def cancel(self, turn_id: str, actor: ActorContext) -> dict:
        """CC4: cancel a turn whose preparation did not start; a second cancel is ``duplicate``."""
        self.begin(actor)
        with self._transaction() as connection:
            turn = self._turn_row(connection, turn_id, actor)
            turn_id, conversation_id = str(turn['id']), str(turn['conversation_id'])
            self._conversation_lock(connection, conversation_id)
            turn = self._turn_row(connection, turn_id, actor)
            self._current(self._conversation(connection, conversation_id, actor))
            _require(not turn['cancelled_at__damaged'] and not turn['preparation_started_at__damaged'], codes.CONVERSATION_STATE_UNREADABLE)
            if turn['cancelled_at'] is not None:
                return self._receipt('duplicate', conversation_id=conversation_id, turn_id=turn_id, state='cancelled')
            _require(turn['preparation_started_at'] is None, codes.CONVERSATION_TURN_PREPARING)
            connection.execute('UPDATE conversation_turns SET cancelled_at = now() WHERE id = %s', (turn_id,))
        return self._receipt('cancelled', conversation_id=conversation_id, turn_id=turn_id, state='cancelled')

    def save_draft(self, conversation_id: str, actor: ActorContext, *, request_id: str, expected_version: int, text: str) -> dict:
        """CC5: save the draft text at ``expected_version``; the head never changes."""
        settings = self.begin(actor)
        _require(valid_draft(text) and version_value(expected_version), codes.INVALID_CONVERSATION_DRAFT)
        _require(isinstance(request_id, str) and 0 < len(request_id) <= 200, codes.INVALID_CONVERSATION_REQUEST)
        identity = 'k1:draft:' + request_id
        with self._transaction() as connection:
            self._request_lock(connection, 'draft', request_id)
            row = self._conversation(connection, conversation_id, actor)
            conversation_id = str(row['id'])
            self._conversation_lock(connection, conversation_id)
            row = self._conversation(connection, conversation_id, actor)
            digest = _digest({'actor': actor.actor_id, 'conversation_id': conversation_id, 'text': text, 'expected_version': expected_version})
            prior = connection.execute('SELECT conversation_id, request_digest, version FROM conversation_drafts WHERE workspace_id = %s AND request_id = %s',
                                       (self.workspace_id, identity)).fetchone()
            if prior is not None:
                _require(prior['request_digest'] == digest, codes.CONVERSATION_REQUEST_CONFLICT)
                return self._receipt('duplicate', conversation_id=conversation_id, draft_version=_bounded(prior['version'], 0, MAX_VERSION))
            self._current(row)
            version = row['draft_version']
            if expected_version != version:
                raise ConversationConflict(codes.CONVERSATION_DRAFT_CONFLICT, expected_version, version)
            connection.execute('UPDATE conversation_drafts SET text = %s, version = %s, saved_at = now(), expires_at = now() + make_interval(days => %s), '
                               'expired_at = NULL, request_id = %s, request_digest = %s WHERE conversation_id = %s',
                               (text, version + 1, settings.draft_retention_days, identity, digest, conversation_id))
            connection.execute('UPDATE assistant_conversations SET last_activity_at = now(), expires_at = now() + make_interval(days => %s) WHERE id = %s',
                               (settings.retention_days, conversation_id))
        return self._receipt('saved', conversation_id=conversation_id, draft_version=version + 1)

    def delete(self, conversation_id: str, actor: ActorContext, *, request_id: str, confirmed: bool) -> dict:
        """CC6: remove the turns, members, draft and title, and the question of each turn answer, in one transaction."""
        self.begin(actor)
        _require(isinstance(request_id, str) and 0 < len(request_id) <= 200 and type(confirmed) is bool, codes.INVALID_CONVERSATION_REQUEST)
        identity = 'k1:delete:' + request_id
        with self._transaction() as connection:
            self._request_lock(connection, 'delete', request_id)
            row = self._conversation(connection, conversation_id, actor)
            conversation_id = str(row['id'])
            self._conversation_lock(connection, conversation_id)
            row = self._conversation(connection, conversation_id, actor)
            digest = _digest({'actor': actor.actor_id, 'conversation_id': conversation_id})
            prior = connection.execute('SELECT id, deletion_digest FROM assistant_conversations WHERE workspace_id = %s AND deletion_request_id = %s',
                                       (self.workspace_id, identity)).fetchone()
            if prior is not None:
                _require(prior['deletion_digest'] == digest, codes.CONVERSATION_REQUEST_CONFLICT)
                return self._receipt('duplicate', conversation_id=conversation_id)
            _require(confirmed is True, codes.DELETION_CONFIRMATION_REQUIRED)
            self._current(row)
            self._remove(connection, conversation_id, 'deleted', identity, digest)
        return self._receipt('deleted', conversation_id=conversation_id)

    @staticmethod
    def _receipt(status: str, *, conversation_id=None, turn_id=None, answer_id=None, head=None, draft_version=None, state=None) -> dict:
        return {'status': status, 'conversation_id': conversation_id, 'turn_id': turn_id, 'answer_id': answer_id, 'head': head,
                'draft_version': draft_version, 'state': state}

    # Reads (AC3, AC7, AC8).

    def _now(self, connection) -> datetime:
        return connection.execute('SELECT now() AS now').fetchone()['now']

    def _answer(self, connection, answer_id: str | None, actor: ActorContext, synthetic: bool) -> Any:
        """The answer read of a turn: None (no row), the ``KnowledgeAssistant.read`` result, or ``UNREADABLE_ANSWER``."""
        if answer_id is None:
            return None
        try:
            return self.assistant.read(answer_id, actor, include_synthetic=synthetic, connection=connection)
        except EvidenceError:
            return UNREADABLE_ANSWER

    @staticmethod
    def _state_of(turn: dict, answer: Any, now: datetime) -> str:
        if isinstance(answer, dict):
            try:
                recorded = datetime.fromisoformat(answer['recorded_at'])
            except (TypeError, ValueError, KeyError):
                return 'unavailable'
            answer = {**answer, 'recorded_at': recorded}
        timing = {key: turn.get(key) for key in ('cancelled_at', 'preparation_started_at')}
        if turn.get('cancelled_at__damaged') or turn.get('preparation_started_at__damaged'):
            return 'unavailable'
        return turn_state(timing, answer, now)

    def _state(self, connection, turn: dict, answer_id: str | None, actor: ActorContext) -> str:
        return self._state_of(turn, self._answer(connection, answer_id, actor, turn['include_synthetic']), self._now(connection))

    def _draft_state(self, row: dict, prefix: str = 'draft_') -> str:
        text, expired = row[prefix + 'text'], row[prefix + 'is_expired']
        if row[prefix + 'expired_at'] is not None or row[prefix + 'expired_at__damaged'] or text and expired:
            return 'expired'
        return 'saved' if text else 'empty'

    def _conversation_select(self) -> sql.Composed:
        """The conversation columns with guarded times, the effective expiry and the draft columns (prefix ``draft_``)."""
        return sql.SQL(
            'SELECT c.id, c.state, c.title, c.include_synthetic, c.head, c.request_id, {ct}, ({e} <= now()) AS expired, {ee}, '
            'd.version AS draft_version, d.text AS draft_text, ({de} <= now()) IS TRUE AS draft_is_expired, {ds}, {dx}, {dd} '
            'FROM assistant_conversations c LEFT JOIN conversation_drafts d ON d.conversation_id = c.id').format(
            ct=_times('c', 'created_at', 'last_activity_at'), e=self._conversation_expiry(),
            ee=_guarded(self._conversation_expiry(), 'effective_expires_at', sql.Identifier('c', 'expires_at'), sql.Identifier('c', 'last_activity_at')),
            de=self._draft_expiry(), ds=_guarded(sql.Identifier('d', 'saved_at'), 'draft_saved_at'),
            dx=_guarded(self._draft_expiry(), 'draft_expires_at', sql.Identifier('d', 'expires_at'), sql.Identifier('d', 'saved_at')),
            dd=_guarded(sql.Identifier('d', 'expired_at'), 'draft_expired_at'))

    def _draft(self, row: dict) -> dict | None:
        if row['draft_version'] is None and row['draft_text'] is None:
            return None
        state = self._draft_state(row)
        return {'state': state, 'version': _bounded(row['draft_version'], 0, MAX_VERSION),
                'text': row['draft_text'] if state == 'saved' else '' if state == 'empty' else None,
                'saved_at': _time(row, 'saved_at', 'draft_'), 'expires_at': _time(row, 'expires_at', 'draft_')}

    def list(self, actor: ActorContext, *, limit: int = 20, cursor: str | None = None) -> dict:
        """CR1: active, unexpired conversations of ``actor``, newest first by ``(created_at, id)``."""
        self._start(actor)
        _require(type(limit) is int and 1 <= limit <= 50, codes.INVALID_CONVERSATION_CURSOR)
        base = self._conversation_select()
        live = sql.SQL("c.workspace_id = %s AND c.actor_id = %s AND c.state = 'active' AND NOT ({e} <= now())").format(e=self._conversation_expiry())
        with self.db.connect() as connection:
            after = sql.SQL('')
            parameters: list[Any] = [self.workspace_id, actor.actor_id]
            if cursor is not None:
                identity = _identity(cursor, codes.INVALID_CONVERSATION_CURSOR)
                position = connection.execute(sql.SQL('SELECT c.id FROM assistant_conversations c WHERE c.id = %s AND {live}').format(live=live),
                                              [identity, *parameters]).fetchone()
                _require(position is not None, codes.INVALID_CONVERSATION_CURSOR)
                after = sql.SQL(' AND (c.created_at, c.id) < (SELECT p.created_at, p.id FROM assistant_conversations p WHERE p.id = %s)')
                parameters.append(identity)
            rows = connection.execute(sql.SQL('{base} WHERE {live}{after} ORDER BY c.created_at DESC, c.id DESC LIMIT %s').format(
                base=base, live=live, after=after), [*parameters, limit + 1]).fetchall()
            first = {str(r['conversation_id']): r['input'] for r in connection.execute(
                'SELECT conversation_id, input FROM conversation_turns WHERE conversation_id = ANY(%s::uuid[]) AND ordinal = 1',
                ([str(r['id']) for r in rows[:limit]],))}
        items = [{'conversation_id': str(r['id']), 'title': r['title'], 'first_input': first[str(r['id'])][:FIRST_INPUT_CUT] if str(r['id']) in first else None,
                  'include_synthetic': r['include_synthetic'], 'head': _bounded(r['head'], 0, MAX_TURNS), 'created_at': _time(r, 'created_at'),
                  'last_activity_at': _time(r, 'last_activity_at'), 'expires_at': _time(r, 'effective_expires_at'),
                  'draft_state': self._draft_state(r) if r['draft_version'] is not None else 'empty'} for r in rows[:limit]]
        return {'conversations': items, 'next_cursor': items[-1]['conversation_id'] if len(rows) > limit else None}

    def read(self, conversation_id: str, actor: ActorContext, *, limit: int = 20, before: int | None = None) -> dict:
        """CR2: the conversation log; a removed or expired conversation shows its state and no human text."""
        self._start(actor)
        _require(type(limit) is int and 1 <= limit <= 20, codes.INVALID_CONVERSATION_CURSOR)
        _require(before is None or type(before) is int and 1 <= before <= MAX_TURNS + 1, codes.INVALID_CONVERSATION_CURSOR)
        with self.db.connect() as connection:
            self._conversation(connection, conversation_id, actor)
            row = connection.execute(sql.SQL('{base} WHERE c.id = %s').format(base=self._conversation_select()), (conversation_id,)).fetchone()
            data = {'conversation_id': str(row['id']), 'state': row['state'], 'title': None, 'include_synthetic': row['include_synthetic'],
                    'head': _bounded(row['head'], 0, MAX_TURNS), 'created_at': _time(row, 'created_at'),
                    'last_activity_at': _time(row, 'last_activity_at'), 'expires_at': _time(row, 'effective_expires_at'),
                    'draft': None, 'turns': [], 'turn_count': 0, 'next_cursor': None}
            if row['state'] == 'active' and row['expired']:
                data['state'] = 'expired'
            if data['state'] != 'active':
                return data
            data.update(title=row['title'], draft=self._draft(row))
            data['turn_count'] = connection.execute('SELECT count(*) AS n FROM conversation_turns WHERE conversation_id = %s',
                                                    (conversation_id,)).fetchone()['n']
            turns = connection.execute(sql.SQL(
                'SELECT t.id, t.ordinal, t.input, t.parent_turn_id, t.older_omitted_count, {times}, '
                "(SELECT count(*) FROM turn_context_members m WHERE m.turn_id = t.id AND m.disposition = 'included') AS context_included, "
                "(SELECT count(*) FROM turn_context_members m WHERE m.turn_id = t.id AND m.disposition = 'omitted') AS context_omitted, "
                "(SELECT count(*) FROM turn_context_members m WHERE m.turn_id = t.id AND m.disposition = 'cancelled') AS context_cancelled "
                'FROM conversation_turns t WHERE t.conversation_id = %s AND t.ordinal < %s ORDER BY t.ordinal DESC LIMIT %s').format(
                times=_times('t', 'accepted_at', 'preparation_started_at', 'cancelled_at')),
                (conversation_id, before if before is not None else MAX_TURNS + 1, limit)).fetchall()
            turns.reverse()
            answers = self.assistant.find_answers(['k1:turn:' + str(t['id']) for t in turns], actor, connection=connection)
            now = self._now(connection)
            for t in turns:
                answer_id = answers.get('k1:turn:' + str(t['id']))
                answer = self._answer(connection, answer_id, actor, row['include_synthetic'])
                data['turns'].append({
                    'turn_id': str(t['id']), 'ordinal': _bounded(t['ordinal'], 1, MAX_TURNS), 'input': t['input'],
                    'parent_turn_id': str(t['parent_turn_id']) if t['parent_turn_id'] else None, 'accepted_at': _time(t, 'accepted_at'),
                    'preparation_started_at': _time(t, 'preparation_started_at'), 'state': self._state_of(t, answer, now), 'answer_id': answer_id,
                    'context_included': t['context_included'], 'context_omitted': t['context_omitted'], 'context_cancelled': t['context_cancelled'],
                    'older_omitted_count': _bounded(t['older_omitted_count'], 0, MAX_TURNS)})
            smallest = turns[0]['ordinal'] if turns else None
            older = smallest is not None and connection.execute('SELECT 1 FROM conversation_turns WHERE conversation_id = %s AND ordinal < %s LIMIT 1',
                                                                (conversation_id, smallest)).fetchone() is not None
            data['next_cursor'] = str(smallest) if older and type(smallest) is int and 1 <= smallest <= MAX_TURNS else None
        return data

    def turn(self, turn_id: str, actor: ActorContext) -> dict:
        """CR3 owner part: the turn, its context and the answer read (``answer``: None, a read result or ``UNREADABLE_ANSWER``).

        An expired conversation whose rows are not yet removed shows no input. ``include_synthetic`` is the conversation choice.
        """
        self._start(actor)
        with self.db.connect() as connection:
            identity = _identity(turn_id, codes.CONVERSATION_TURN_NOT_FOUND)
            t = connection.execute(sql.SQL(
                'SELECT t.id, t.conversation_id, t.ordinal, t.input, t.older_omitted_count, t.context_digest, t.context_max_turns, '
                't.context_max_bytes, c.include_synthetic, ({e} <= now()) AS expired, {times} FROM conversation_turns t '
                'JOIN assistant_conversations c ON c.id = t.conversation_id WHERE t.id = %s AND t.workspace_id = %s AND c.actor_id = %s').format(
                e=self._conversation_expiry(), times=_times('t', 'accepted_at', 'preparation_started_at', 'cancelled_at')),
                (identity, self.workspace_id, actor.actor_id)).fetchone()
            _require(t is not None, codes.CONVERSATION_TURN_NOT_FOUND)
            members = connection.execute('SELECT m.position, m.member_turn_id, m.member_ordinal, m.disposition, m.reason, m.item_bytes, m.answer_id, '
                                         'mt.input FROM turn_context_members m LEFT JOIN conversation_turns mt ON mt.id = m.member_turn_id '
                                         'WHERE m.turn_id = %s ORDER BY m.position', (identity,)).fetchall()
            answer_id = self.assistant.find_answers(['k1:turn:' + identity], actor, connection=connection).get('k1:turn:' + identity)
            answer = self._answer(connection, answer_id, actor, t['include_synthetic'])
            state = self._state_of(t, answer, self._now(connection))
        hidden = bool(t['expired'])
        return {'turn_id': identity, 'conversation_id': str(t['conversation_id']), 'ordinal': _bounded(t['ordinal'], 1, MAX_TURNS),
                'input': None if hidden else t['input'], 'state': state, 'accepted_at': _time(t, 'accepted_at'),
                'preparation_started_at': _time(t, 'preparation_started_at'), 'cancelled_at': _time(t, 'cancelled_at'),
                'context': {'members': [{'position': _bounded(m['position'], 1, MAX_CONTEXT_TURNS), 'turn_id': str(m['member_turn_id']),
                                         'ordinal': _bounded(m['member_ordinal'], 1, MAX_TURNS), 'disposition': m['disposition'],
                                         'reason': m['reason'], 'item_bytes': _bounded(m['item_bytes'], 0, MAX_VERSION),
                                         'answer_id': str(m['answer_id']) if m['answer_id'] else None, 'input': None if hidden else m['input']}
                                        for m in members],
                            'older_omitted_count': _bounded(t['older_omitted_count'], 0, MAX_TURNS), 'digest': t['context_digest'],
                            'max_turns': _bounded(t['context_max_turns'], 0, MAX_CONTEXT_TURNS),
                            'max_bytes': _bounded(t['context_max_bytes'], 0, MAX_CONTEXT_BYTES)},
                'answer_id': answer_id, 'answer': answer, 'include_synthetic': t['include_synthetic']}

    def answer(self, answer_id: str, actor: ActorContext, *, include_synthetic: bool = False) -> dict:
        """CR4 owner part: the answer read, its question state, the turn of ``actor`` and the answer state (also with storage off).

        A turn answer (request ID ``k1:turn:``) of another requester is ``knowledge_answer_not_found``; every other
        answer of the workspace stays visible to each human of the workspace.
        """
        actor.require_workspace(self.workspace_id)
        _require(actor.kind == 'human', codes.HUMAN_ACTION_REQUIRED)
        identity = _identity(answer_id, codes.KNOWLEDGE_ANSWER_NOT_FOUND)
        with self.db.connect() as connection:
            found = self.assistant.read(identity, actor, include_synthetic=include_synthetic, connection=connection)
            request_id = found.get('request_id')
            turn, expired = None, False
            if isinstance(request_id, str) and request_id.startswith('k1:turn:'):
                _require(found['requested_by']['actor_id'] == actor.actor_id, codes.KNOWLEDGE_ANSWER_NOT_FOUND)
                turn_identity = _uuid(request_id.removeprefix('k1:turn:'))
                row = connection.execute(sql.SQL('SELECT t.id, t.conversation_id, ({e} <= now()) AS expired FROM conversation_turns t '
                                                 'JOIN assistant_conversations c ON c.id = t.conversation_id '
                                                 'WHERE t.id = %s AND c.actor_id = %s').format(e=self._conversation_expiry()),
                                         (turn_identity, actor.actor_id)).fetchone() if turn_identity else None
                if row is not None:
                    turn, expired = {'conversation_id': str(row['conversation_id']), 'turn_id': str(row['id'])}, bool(row['expired'])
            state = self._state_of({'cancelled_at': None, 'preparation_started_at': None}, found, self._now(connection))
        return {'answer': found, 'question': None if expired else found['question'], 'turn': turn, 'state': state}
