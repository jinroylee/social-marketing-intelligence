"""The event port that each alert owner gives to the inbox (S29): source-free references and one item with its current facts.

The caller is an alert owner with its ``EventSource``. This module holds no method rule: the owner gives the assessment
document of its own read and the facts that its fixed message states.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from smi_ingestion.event_pages import EventSource, event_ref, event_refs
from smi_ingestion.evidence_sets import ActorContext

SYNTHETIC, SUPPLIED = 'synthetic', 'supplied'


def alert_source(events: str, assessments: str) -> EventSource:
    """The event source of an alert table: the event ID is the notification ID and the subject is the alert."""
    return EventSource(events=events, owner=assessments, link='assessment_id', event='notification_id', subject='id', optional=True)


def sample(synthetic: bool) -> str:
    """The sample kind of a message."""
    return SYNTHETIC if synthetic else SUPPLIED


def alert_refs(owner: Any, source: EventSource, actor: ActorContext, *, before: str | None, limit: int) -> dict[str, Any]:
    """The ``event_refs`` page of an alert owner."""
    return event_refs(owner.db, owner.workspace_id, source, actor, before=before, limit=limit)


def alert_item(owner: Any, source: EventSource, actor: ActorContext, event_id: str, *, kind: str, href: str, subject: str = 'alert_id',
               read: Callable[[Any, str], dict], facts: Callable[[dict], dict | None]) -> dict[str, Any] | None:
    """The inbox item of one alert, read at one moment of the recent owner; None for an unknown ID.

    ``facts`` is null when the current support is unavailable or a value cannot be read. ``owners`` holds the freshness
    metadata of the read for the caller that composes a governed reply.
    """
    actor.require_workspace(owner.workspace_id)
    with owner.db.connect() as connection:
        found = event_ref(connection, owner.workspace_id, source, event_id)
        if found is None:
            return None
        reference, assessment_id = found
        moment = owner.recent.snapshot(connection)
        assessment = read(moment, assessment_id)
        support = assessment['current_support']
        shown = facts(assessment) if support == 'available' else None
        return {'event_id': reference['event_id'], 'owner_kind': kind, 'created_at': reference['created_at'], 'outcome': reference['outcome'],
                'subject_id': reference['subject_id'], 'href': href + str(assessment[subject]), 'history': None,
                'availability': {'current_support': support, 'facts': shown}, 'campaign': None, 'owners': {'recent_x': moment.validity()}}
