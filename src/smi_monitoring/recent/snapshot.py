"""One locked read moment of the recent workspace, with the validity of everything that it returned."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from smi_ingestion.stored_json import DAMAGED, marked_cursor, text_cursor
from smi_monitoring.contracts import require
from smi_monitoring.recent import codes as recent_codes

from .documents import iso, observation_document, window_document
from .route import instant
from .rules import MAX_OBSERVATIONS, MAX_POLICIES, MAX_TOPIC_REVISIONS, MAX_TOPICS, MAX_WINDOWS, policy_allows, policy_readable

if TYPE_CHECKING:
    from .store import RecentMonitoring

PURPOSES = ('process', 'display', 'retain')
# The position of a stored time in a page: the microseconds from the epoch as text, `Infinity` or `-Infinity`.
_POSITION = "trunc(extract(epoch FROM {0})*1000000)::text"
_WINDOW = ('SELECT w.*,r.version AS topic_version,r.document AS configuration,t.topic_key,' + _POSITION.format('w.window_end') + ' AS position '
           'FROM monitoring_windows w JOIN monitoring_topics t ON t.id=w.topic_id JOIN monitoring_topic_revisions r ON r.id=w.revision_id '
           'WHERE t.workspace_id=%s ')


def _context(row: dict) -> Any:
    configuration = row['configuration']
    return configuration.get('source_policy_id') if isinstance(configuration, dict) else None


class RecentSnapshot:
    """Read recent rows for one dependent local read under the workspace lock of the caller's transaction.

    `now` is one value of the owner clock, taken after the lock. It decides reconciliation,
    permission and expiry in this read. A damaged stored value is `DAMAGED` in the returned
    rows; no read raises for it. `validity` covers each policy and capture that `window`,
    `members`, `captures` and `capture` returned. Do no external I/O while it is open.
    With `as_text` a capture or window document holds text in place of `DAMAGED`; the older
    reads and the English pages use it, and `validity` does not cover it.
    """

    def __init__(self, owner: RecentMonitoring, connection: Any, *, reconcile: bool = True):
        self.owner, self.connection, self.workspace_id = owner, connection, owner.workspace_id
        owner._lock(connection)
        self.now: datetime = owner._now()
        if reconcile:
            owner._reconcile(connection, self.now)
        self._cursor, self._text = marked_cursor(connection), text_cursor(connection)
        self._policies: dict[str, dict | None] = {}
        self._used: dict[str, set[str]] = {}
        self._members: dict[str, tuple] = {}
        self._available: set[str] = set()

    def _rows(self, query: str, *values: Any, as_text: bool = False) -> list[dict]:
        return (self._text if as_text else self._cursor).execute(query, values).fetchall()

    def _count(self, query: str, *values: Any) -> int:
        return self._rows(query, *values)[0]['n']

    # Source policies.

    def policy(self, context_id: Any) -> dict | None:
        """Return the stored policy row (`context_id`, `version`, `document`, `stored`), or None for an unknown context."""
        if not isinstance(context_id, str):
            return None
        if context_id not in self._policies:
            rows = self._rows('SELECT context_id,version,document,document::text AS stored FROM monitoring_source_policies '
                              'WHERE workspace_id=%s AND context_id=%s', self.workspace_id, context_id)
            self._policies[context_id] = rows[0] if rows else None
        return self._policies[context_id]

    def allows(self, context_id: Any, purpose: str) -> bool:
        """Return whether the current policy permits `purpose` at `now`; an unknown or unreadable policy permits nothing."""
        row = self.policy(context_id)
        return row is not None and policy_allows(row['document'], row['context_id'], purpose, self.now)

    def policies(self) -> tuple[list[dict], int]:
        """Return at most fifty policy rows by context ID and the count of all."""
        rows = self._rows('SELECT context_id,version,document FROM monitoring_source_policies WHERE workspace_id=%s ORDER BY context_id LIMIT %s',
                          self.workspace_id, MAX_POLICIES)
        return rows, self._count('SELECT count(*) AS n FROM monitoring_source_policies WHERE workspace_id=%s', self.workspace_id)

    # Topics and settings.

    def topics(self) -> tuple[list[dict], int]:
        """Return at most fifty topic rows by key and the count of all."""
        rows = self._rows('SELECT id,topic_key,version FROM monitoring_topics WHERE workspace_id=%s ORDER BY topic_key LIMIT %s',
                          self.workspace_id, MAX_TOPICS)
        return rows, self._count('SELECT count(*) AS n FROM monitoring_topics WHERE workspace_id=%s', self.workspace_id)

    def topic(self, key: str) -> dict:
        """Return one topic row, or raise `monitoring_topic_not_found`."""
        rows = self._rows('SELECT id,topic_key,version FROM monitoring_topics WHERE workspace_id=%s AND topic_key=%s', self.workspace_id, key)
        require(bool(rows), recent_codes.MONITORING_TOPIC_NOT_FOUND)
        return rows[0]

    def revisions(self, topic: dict) -> tuple[list[dict], int]:
        """Return the newest revisions (at most one hundred) and the count of all."""
        rows = self._rows('SELECT id,version,document,request_id,recorded_by,recorded_at FROM monitoring_topic_revisions WHERE topic_id=%s '
                          'ORDER BY version DESC LIMIT %s', topic['id'], MAX_TOPIC_REVISIONS)
        return rows, self._count('SELECT count(*) AS n FROM monitoring_topic_revisions WHERE topic_id=%s', topic['id'])

    def current(self, topic: dict) -> dict | None:
        """Return the revision row of the current topic version, or None when no revision has that version."""
        rows = self._rows('SELECT id,version,document,request_id,recorded_by,recorded_at FROM monitoring_topic_revisions WHERE topic_id=%s AND version=%s',
                          topic['id'], topic['version'])
        return rows[0] if rows else None

    def settings(self, topic: dict) -> dict | None:
        """Return the current settings, or None when they cannot be read or name no stored policy."""
        row = self.owner.current_revision(self.connection, topic)
        return row and row['document']

    def permitted(self, settings: dict) -> bool:
        """Return whether the policy of the settings permits a collection (process and retain)."""
        return all(self.allows(settings['source_policy_id'], purpose) for purpose in ('process', 'retain'))

    def accepts_topic(self) -> bool:
        """Return whether `configure` can create a topic: a policy is stored and the topic limit is not reached."""
        return self.policies()[1] > 0 and self.topics()[1] < MAX_TOPICS

    def accepts_revision(self, topic: dict) -> bool:
        """Return whether `configure` can add a revision of the topic: the revision limit is not reached."""
        return topic['version'] < MAX_TOPIC_REVISIONS

    def accepts_collection(self, topic: dict, settings: dict | None) -> bool:
        """Return whether `poll` can save a new window: readable settings, permission and both row limits."""
        return (settings is not None and self.permitted(settings) and self.window_count(topic) < MAX_WINDOWS
                and self.observation_count() < MAX_OBSERVATIONS)

    # Windows and captures.

    def window_count(self, topic: dict) -> int:
        """Count every window of one topic."""
        return self.owner.window_count(self.connection, topic['id'])

    def observation_count(self) -> int:
        """Count every retained capture record of the workspace."""
        return self.owner.observation_count(self.connection)

    def window_at(self, topic: dict, end: datetime) -> str | None:
        """Return the ID of the window of the topic at `end`, or None."""
        rows = self._rows('SELECT id FROM monitoring_windows WHERE topic_id=%s AND window_end=%s', topic['id'], end)
        return str(rows[0]['id']) if rows else None

    def windows(self, topic: dict, *, before: str | None, limit: int) -> list[dict]:
        """Return stored window rows, newest end first, after the page position `before` (see `position` of each row)."""
        return self._rows(_WINDOW + 'AND w.topic_id=%s AND (%s::text IS NULL OR trunc(extract(epoch FROM w.window_end)*1000000)<%s::numeric) '
                          'ORDER BY w.window_end DESC LIMIT %s', self.workspace_id, topic['id'], before, before, limit)

    def window_spans(self, topic: dict) -> list[dict]:
        """Return the lineage of every window of the topic, oldest end first, with no capture and no permission.

        Each row has `window_id`, `topic_version`, `window_start`, `window_end`, the pinned
        `cadence_minutes`, and the stored `synthetic` flag and `route` of the acquisition. A
        value that cannot be read is `DAMAGED`. The window limit of the topic bounds the list.
        """
        return self._rows("SELECT w.id::text AS window_id,r.version AS topic_version,w.window_start,w.window_end,r.document->'cadence_minutes' AS cadence_minutes,"
                          "w.acquisition->'synthetic' AS synthetic,w.acquisition->'route' AS route FROM monitoring_windows w "
                          "JOIN monitoring_topic_revisions r ON r.id=w.revision_id WHERE w.topic_id=%s ORDER BY w.window_end", topic['id'])

    def history_frontier(self, topic: dict, position: str, read_time: str) -> str:
        """Return the SHA-256 of what can change in the windows that a history cursor still has to show.

        `position` and `read_time` are microseconds from the epoch. The covered windows end
        before `position` and were imported at or before `read_time`. The digest holds the
        stored text of each source policy that they name and the count of their distinct
        captures with no body. Thus a new window or a new policy does not change it, and a
        withdrawal, a purge or a policy change in the covered windows does. A window that is
        imported after the read at the same clock value is also covered: the clock cannot
        tell the two apart.
        """
        covered = self._rows('SELECT w.id,w.revision_id FROM monitoring_windows w WHERE w.topic_id=%s AND isfinite(w.window_end) '
                             'AND trunc(extract(epoch FROM w.window_end)*1000000)<%s::numeric AND trunc(extract(epoch FROM w.imported_at)*1000000)<=%s::numeric',
                             topic['id'], position, read_time)
        contexts = self._rows("SELECT DISTINCT document->>'source_policy_id' AS context_id FROM monitoring_topic_revisions "
                              "WHERE id=ANY(%s) AND jsonb_typeof(document->'source_policy_id')='string' ORDER BY 1", [row['revision_id'] for row in covered])
        policies = [(row['context_id'], self.policy(row['context_id'])) for row in contexts]
        purged = self._count('SELECT count(DISTINCT o.id) AS n FROM recent_x_observations o JOIN monitoring_window_members m ON m.observation_id=o.id '
                             'WHERE m.window_id=ANY(%s) AND o.body IS NULL', [row['id'] for row in covered])
        text = json.dumps({'policies': [[context, row and row['stored']] for context, row in policies], 'purged': purged},
                          sort_keys=True, ensure_ascii=False, separators=(',', ':'))
        return hashlib.sha256(text.encode()).hexdigest()

    def last_window(self, topic: dict) -> dict | None:
        """Return the row of the window with the latest import, then the latest end, or None."""
        rows = self._rows(_WINDOW + 'AND w.topic_id=%s ORDER BY w.imported_at DESC,w.window_end DESC LIMIT 1', self.workspace_id, topic['id'])
        return rows[0] if rows else None

    def window(self, window_id: str, purpose: str = 'display', *, offset: int = 0, limit: int | None = None, as_text: bool = False) -> dict:
        """Return the `read_window` document; `observations` is the page of members from `offset`, or every member."""
        rows = self._rows(_WINDOW + 'AND w.id=%s', self.workspace_id, window_id, as_text=as_text)
        require(bool(rows), recent_codes.MONITORING_WINDOW_NOT_FOUND)
        row = rows[0]
        members = self._rows('SELECT o.* FROM recent_x_observations o JOIN monitoring_window_members m ON m.observation_id=o.id WHERE m.window_id=%s '
                             'ORDER BY o.native_id,o.capture_id LIMIT %s OFFSET %s', window_id, limit, offset, as_text=as_text)
        context = _context(row)
        if not as_text:
            self._use(context, purpose)
        permissions = {use: self.allows(context, use) for use in PURPOSES}
        return window_document(row, [self._observation(member, purpose, as_text) for member in members], permissions, purpose)

    def window_facts(self, window_id: str) -> dict:
        """Return `{topic_version, member_count, policy_readable}` of one window of the workspace."""
        rows = self._rows(_WINDOW + 'AND w.id=%s', self.workspace_id, window_id)
        require(bool(rows), recent_codes.MONITORING_WINDOW_NOT_FOUND)
        policy = self.policy(_context(rows[0]))
        return {'topic_version': rows[0]['topic_version'],
                'member_count': self._count('SELECT count(*) AS n FROM monitoring_window_members WHERE window_id=%s', window_id),
                'policy_readable': policy is not None and policy_readable(policy['document'], policy['context_id'])}

    def capture_count(self, topic: dict) -> int:
        """Count the distinct captures of the topic."""
        return self._rows('SELECT count(DISTINCT m.observation_id) AS n FROM monitoring_window_members m JOIN monitoring_windows w ON w.id=m.window_id '
                          'WHERE w.topic_id=%s', topic['id'])[0]['n']

    def captures(self, topic: dict, *, offset: int, limit: int, purpose: str = 'display', as_text: bool = False) -> list[dict]:
        """Return distinct captures of the topic: `captured_at` descending with null last, then the ID."""
        rows = self._rows('SELECT o.* FROM recent_x_observations o WHERE o.workspace_id=%s AND EXISTS (SELECT 1 FROM monitoring_window_members m '
                          'JOIN monitoring_windows w ON w.id=m.window_id WHERE m.observation_id=o.id AND w.topic_id=%s) '
                          'ORDER BY o.captured_at DESC NULLS LAST,o.id LIMIT %s OFFSET %s', self.workspace_id, topic['id'], limit, offset, as_text=as_text)
        return [self._observation(row, purpose, as_text) for row in rows]

    def capture(self, observation_id: str, purpose: str = 'display', *, as_text: bool = False) -> dict:
        """Return one capture, or raise `recent_x_observation_not_found`."""
        rows = self._rows('SELECT * FROM recent_x_observations WHERE id=%s AND workspace_id=%s', observation_id, self.workspace_id, as_text=as_text)
        require(bool(rows), recent_codes.RECENT_X_OBSERVATION_NOT_FOUND)
        return self._observation(rows[0], purpose, as_text)

    def _observation(self, row: dict, purpose: str, as_text: bool) -> dict:
        context = row['policy_context_id']
        permitted = self.allows(context, purpose) and self.allows(context, 'retain')
        if as_text:
            return observation_document(row, permitted)
        self._use(context, purpose)
        self._members[str(row['id'])] = (row['body'] is not None, row['purged_reason'], row['retain_until'])
        if permitted and row['body'] is not None:
            self._available.add(str(row['id']))
        return observation_document(row, permitted)

    def _use(self, context_id: Any, purpose: str) -> None:
        if self.policy(context_id) is not None:
            self._used.setdefault(context_id, set()).add(purpose)

    def validity(self) -> dict:
        """Return `{checked_at, frontier, expiries}` of everything that this moment returned so far.

        `expiries` holds the expiry of each used policy that permits its purpose and the
        retention end of each capture with a body that the caller can use. `frontier` is the
        SHA-256 of the member states in read order and of the stored text of each used policy.
        """
        policies = {context: self._policies[context] for context in sorted(self._used)}
        expiries = []
        for context, row in policies.items():
            if row is not None and any(self.allows(context, purpose) for purpose in self._used[context]) and row['document']['expires_at'] is not None:
                expiries.append(instant(row['document']['expires_at']))
        expiries += [until for identity, (_, _, until) in self._members.items() if identity in self._available and until is not DAMAGED]
        states = [[identity, present, reason, repr(until) if until is DAMAGED else iso(until)] for identity, (present, reason, until) in self._members.items()]
        text = json.dumps({'members': states, 'policies': [[context, row and row['stored']] for context, row in policies.items()]},
                          sort_keys=True, ensure_ascii=False, separators=(',', ':'))
        return {'checked_at': self.now, 'frontier': hashlib.sha256(text.encode()).hexdigest(), 'expiries': expiries}
