"""Completion identities retain no source text; owners supply current support."""

import hashlib
import json
from typing import Any

from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.event_pages import EventSource, canonical_uuid, event_ref, event_refs, unreadable
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import marked_cursor
from smi_knowledge import KnowledgePublications

from ..store import AcquisitionTasks

_EVENTS = EventSource(events='task_completion_events', owner='acquisition_tasks', link='task_id', event='id', subject='task_id', outcome='outcome')
_COVERAGE = ('requested_inputs', 'collected_observations', 'ingested_observations', 'quarantined_observations', 'published_members', 'remaining_inputs')


class CompletionInbox:
    """Reopen the newest 100 logical task completions in one trusted workspace."""

    def __init__(self, db: Database, workspace_id: str = 'local'):
        self.db, self.workspace_id = db, workspace_id

    def reconcile(self, actor: ActorContext) -> dict[str, int]:
        """Idempotently backfill terminal tasks in this workspace after an upgrade."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            created = connection.execute(
                'INSERT INTO task_completion_events(task_id,created_at) '
                'SELECT id,coalesce(finished_at,submitted_at) FROM acquisition_tasks '
                'WHERE workspace_id=%s AND outcome IS NOT NULL ORDER BY id '
                'ON CONFLICT (task_id) DO NOTHING RETURNING id', (self.workspace_id,),
            ).fetchall()
        return {'created_events': len(created)}

    def list(self, actor: ActorContext) -> list[dict[str, Any]]:
        """Return source-free messages with links checked against current policy."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            rows = connection.execute(
                'SELECT e.* FROM task_completion_events e JOIN acquisition_tasks t ON t.id=e.task_id '
                'WHERE t.workspace_id=%s ORDER BY e.created_at DESC,e.id DESC LIMIT 100',
                (self.workspace_id,),
            ).fetchall()
        return [self._view(row, actor) for row in rows]

    def read(self, event_id: str, actor: ActorContext) -> dict[str, Any]:
        """Reopen one completion; foreign-workspace identities are unavailable."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            row = connection.execute(
                'SELECT e.* FROM task_completion_events e JOIN acquisition_tasks t ON t.id=e.task_id '
                'WHERE e.id=%s AND t.workspace_id=%s', (event_id, self.workspace_id),
            ).fetchone()
        if row is None:
            raise EvidenceError('completion_event_not_found')
        return self._view(row, actor)

    def read_task(self, task_id: str, actor: ActorContext) -> dict[str, Any] | None:
        """Read one task's logical completion even beyond the newest-100 inbox window."""
        actor.require_workspace(self.workspace_id)
        AcquisitionTasks(self.db, self.workspace_id).read(task_id, actor)
        with self.db.connect() as connection:
            row = connection.execute('SELECT e.* FROM task_completion_events e JOIN acquisition_tasks t ON t.id=e.task_id WHERE t.id=%s AND t.workspace_id=%s',
                                     (task_id, self.workspace_id)).fetchone()
        return self._view(row, actor) if row else None

    def _view(self, row, actor):
        task = AcquisitionTasks(self.db, self.workspace_id).read(str(row['task_id']), actor)
        publications = []
        available = unavailable = 0
        for publication_id in task['publication_ids']:
            publication = KnowledgePublications(self.db, self.workspace_id).read(publication_id, actor, purpose='display', include_synthetic=True)
            count = sum(m['availability'] == 'available' and m['support_status'] == 'current' for m in publication['members'])
            denied = len(publication['members']) - count
            available += count
            unavailable += denied
            publications.append({'publication_id': publication_id,
                                 'href': f'/knowledge/publications/{publication_id}?include_synthetic=yes' if count else None,
                                 'available_members': count, 'unavailable_members': denied})
        label = {'usable_update': 'Usable update completed.', 'partial_update': 'Partial update completed.',
                 'no_usable_update': 'No usable update.', 'failure': 'Task failed.'}[task['outcome']]
        coverage = task['coverage']
        publication_message = (f'Published members: {coverage["published_members"]}; currently available: {available}.'
                               if coverage.get('published_members') else 'No new publication.')
        message = f'{label} {publication_message} Remaining inputs: {coverage.get("remaining_inputs", "unknown")}.'
        if task['failure']:
            message += f' Failure: {task["failure"]["phase"]} / {task["failure"]["code"]}.'
        if unavailable:
            message += f' Support unavailable: {unavailable} member(s).'
        campaign = None
        if task['origin'] == 'campaign' and task['scope_version'] == 'campaign-coverage-discovery-v1':
            can_regenerate = task['outcome'] in {'usable_update', 'partial_update'} and available > 0
            campaign = {'campaign_id': task['scope']['campaign_id'], 'shortlist_id': task['scope']['shortlist_id'],
                        'regeneration_href': f"/inbox/{row['id']}/regenerate" if can_regenerate else None,
                        'reason': None if can_regenerate else 'published_support_unavailable' if available == 0 and task['publication_ids'] else 'no_new_usable_evidence'}
        return {'event_id': str(row['id']), 'task_id': task['task_id'], 'task_href': f'/tasks/{task["task_id"]}',
                'created_at': row['created_at'].isoformat(), 'outcome': task['outcome'], 'message': message,
                'coverage': coverage, 'failure': task['failure'], 'publications': publications, 'campaign_discovery': campaign,
                'current_coverage': {'available_members': available, 'unavailable_members': unavailable}}

    def event_refs(self, actor: ActorContext, *, before: str | None = None, limit: int) -> dict[str, Any]:
        """Return ``{refs, next_before}``: one page of source-free completion references, newest first (S29)."""
        return event_refs(self.db, self.workspace_id, _EVENTS, actor, before=before, limit=limit)

    def event_item(self, event_id: str, actor: ActorContext) -> dict[str, Any] | None:
        """Return the inbox item of one completion ID, or None for an unknown ID and an ID of another workspace (S29).

        ``history`` holds the stored counts and the failure; ``availability`` holds the current support of each publication.
        A stored value that cannot be read is the unreadable marker in its own key. ``owners`` holds the freshness metadata
        of the read for the caller that composes a governed reply; the item writes no row of this owner.
        """
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            found = event_ref(connection, self.workspace_id, _EVENTS, event_id)
            if found is None:
                return None
            reference, task_id = found
            task = marked_cursor(connection).execute('SELECT origin,scope_version,scope,coverage,failure_phase,failure_code,now() AS checked_at '
                                                     'FROM acquisition_tasks WHERE id=%s', (task_id,)).fetchone()
            identities = [str(row['publication_id']) for row in connection.execute(
                'SELECT publication_id FROM acquisition_task_publications WHERE task_id=%s ORDER BY publication_id', (task_id,)).fetchall()]
            support = KnowledgePublications(self.db, self.workspace_id).current_members(identities, actor, include_synthetic=True, connection=connection)
        publications = [_publication(identity, support['publications'].get(identity)) for identity in identities]
        available = sum(p['available_members'] for p in publications if type(p['available_members']) is int)
        unavailable = sum(p['unavailable_members'] for p in publications if type(p['unavailable_members']) is int)
        coverage = task['coverage'] if isinstance(task['coverage'], dict) else None
        failure = {'phase': task['failure_phase'], 'code': task['failure_code']} if task['failure_code'] else None
        item = {**{key: reference[key] for key in ('event_id', 'created_at', 'outcome', 'subject_id')}, 'owner_kind': 'task_completion',
                'href': f'/tasks/{task_id}',
                'history': {**{key: _count(coverage.get(key)) if coverage is not None else unreadable() for key in _COVERAGE}, 'failure': failure},
                'availability': {'available_members': available, 'unavailable_members': unavailable, 'publications': publications},
                'campaign': _campaign(task, reference['outcome'], available, bool(identities))}
        state = hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()
        owners = {'tasks': {'checked_at': task['checked_at'], 'frontier': state, 'expiries': []}}
        return {**item, 'owners': {**owners, 'ingestion': support['owner']} if support['owner'] else owners}


def _count(value: Any) -> Any:
    """A stored count, None for an absent one, or the unreadable marker."""
    return value if value is None or (type(value) is int and 0 <= value <= 2**53 - 1) else unreadable()


def _publication(identity: str, members: dict[str, int] | None) -> dict[str, Any]:
    """One publication with its member counts; the address needs one available member, as in the older completion view."""
    counts: dict[str, Any] = {**members} if members else {'available_members': unreadable(), 'unavailable_members': unreadable()}
    return {'publication_id': identity, 'href': f'/knowledge/publications/{identity}?include_synthetic=yes' if members and members['available_members'] else None,
            **counts}


def _campaign(task: dict[str, Any], outcome: Any, available: int, published: bool) -> dict[str, Any] | None:
    """The campaign part of an automatic campaign discovery with the offer rule of the older completion view; else None."""
    if task['origin'] != 'campaign' or task['scope_version'] != 'campaign-coverage-discovery-v1':
        return None
    scope = task['scope'] if isinstance(task['scope'], dict) else {}
    offer = outcome in {'usable_update', 'partial_update'} and available > 0
    return {**{key: canonical_uuid(scope.get(key)) or unreadable() for key in ('campaign_id', 'shortlist_id')}, 'offer_open': offer,
            'reason': None if offer else 'published_support_unavailable' if available == 0 and published else 'no_new_usable_evidence'}
