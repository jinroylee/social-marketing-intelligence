"""Append-only locale preference of each local actor; presentation state, never evidence or authority."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext

LOCALES = ('en', 'ko')
PREFERENCE_CONFLICT = 'locale_preference_conflict'


class LocalePreferences:
    """Read and save one locale preference per ``(workspace_id, actor_id)``.

    Each save appends version ``expected_head + 1`` under a per-actor transaction
    lock. A request ID identifies one save: the same ID with the same locale
    returns the original version (``duplicate``), with another locale it conflicts.
    A stale ``expected_head`` conflicts. The table is created only by ``migrate``.
    """

    def __init__(self, db: Database, workspace_id: str = 'local'):
        self.db = db
        self.workspace_id = workspace_id

    def migrate(self) -> None:
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def read(self, actor: ActorContext) -> dict[str, Any]:
        """Return the head ``{locale, version}``; a stored value other than en/ko gives ``locale: None``."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            row = connection.execute('SELECT locale,version FROM review_locale_preferences WHERE workspace_id=%s AND actor_id=%s '
                                     'ORDER BY version DESC LIMIT 1', (self.workspace_id, actor.actor_id)).fetchone()
        if row is None:
            return {'locale': None, 'version': None}
        return {'locale': row['locale'] if row['locale'] in LOCALES else None, 'version': row['version']}

    def save(self, actor: ActorContext, *, request_id: str, expected_head: int | None, locale: str) -> dict[str, Any]:
        """Append one revision; return the receipt ``{status, locale, version}`` and the transaction time."""
        actor.require_workspace(self.workspace_id)
        if locale not in LOCALES or not (expected_head is None or type(expected_head) is int and expected_head >= 1):
            raise EvidenceError('invalid_locale_preference')
        with self.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))',
                               (f'review-locale:{self.workspace_id}:{actor.actor_id}',))
            checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
            prior = connection.execute('SELECT locale,version FROM review_locale_preferences WHERE workspace_id=%s AND actor_id=%s '
                                       'AND request_id=%s', (self.workspace_id, actor.actor_id, request_id)).fetchone()
            if prior is not None:
                if prior['locale'] != locale:
                    raise EvidenceError(PREFERENCE_CONFLICT)
                return {'status': 'duplicate', 'locale': locale, 'version': prior['version'], 'checked_at': checked_at}
            head = connection.execute('SELECT max(version) AS version FROM review_locale_preferences WHERE workspace_id=%s '
                                      'AND actor_id=%s', (self.workspace_id, actor.actor_id)).fetchone()['version']
            if head != expected_head:
                raise EvidenceError(PREFERENCE_CONFLICT)
            version = (head or 0) + 1
            connection.execute('INSERT INTO review_locale_preferences(workspace_id,actor_id,version,locale,request_id) '
                               'VALUES (%s,%s,%s,%s,%s)', (self.workspace_id, actor.actor_id, version, locale, request_id))
        return {'status': 'saved', 'locale': locale, 'version': version, 'checked_at': checked_at}
