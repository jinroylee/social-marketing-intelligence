"""Save-first application composition for campaign recommendations and discovery."""

import hashlib
import json
import uuid

from psycopg.types.json import Jsonb

from smi_campaigns import CampaignStore
from smi_campaigns import reads as campaign_reads
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext

from ..store import AcquisitionTasks
from ..notifications import CompletionInbox

NOT_RECORDED = {'status': 'not_recorded', 'reason': None, 'task_id': None}
NOT_APPLICABLE = {'status': 'not_applicable', 'reason': None, 'task_id': None}
REGENERATION_UNREADABLE = 'campaign_regeneration_unreadable'


def _readable_outcome(outcome) -> bool:
    return isinstance(outcome, dict) and isinstance(outcome.get('status'), str) and all(
        campaign_reads.readable_count(value) if key == 'version' else value is None or isinstance(value, str)
        for key, value in outcome.items() if key != 'status')


def campaign_request_records(campaigns: CampaignStore, tasks: AcquisitionTasks, request_id: str) -> frozenset[tuple[str, str | None]]:
    """Return each S12 record of the workspace that holds ``request_id`` as ``(kind, campaign_id)``; no write.

    The campaign records come from ``smi_campaigns.reads.request_records``. A regeneration
    request is ``('regeneration', None)``: its request IDs are unique in the workspace.
    """
    records: frozenset[tuple[str, str | None]] = campaign_reads.request_records(campaigns, request_id)
    with tasks.db.connect() as connection:
        row = connection.execute('SELECT 1 FROM campaign_regeneration_requests WHERE workspace_id=%s AND request_id=%s',
                                 (tasks.workspace_id, request_id)).fetchone()
    return records | {('regeneration', None)} if row else records


class CampaignRecommendations:
    """Return a durable supported result independently of enrichment admission."""

    def __init__(self, campaigns: CampaignStore, tasks: AcquisitionTasks):
        self.campaigns, self.tasks = campaigns, tasks

    def recommend(self, campaign_id: str, brief_id: str, actor: ActorContext, *, ranked: bool = False, **options) -> dict:
        """Save through the campaign owner, then admit that exact coverage need.

        Retrying the same request reopens the saved decision before task admission;
        the shortlist identity also owns retries after interruption between commits.
        """
        operation = self.campaigns.recommend_ranked if ranked else self.campaigns.recommend
        saved = operation(campaign_id, brief_id, actor, **options)
        if saved.get('shortlist_id'):
            self.tasks.submit_campaign_discovery(saved['shortlist_id'], actor, include_synthetic=options.get('include_synthetic', False))
        return saved

    def recommend_with_disposition(self, campaign_id: str, brief_id: str, actor: ActorContext, *, ranked: bool = False,
                                   **options) -> dict:
        """Save through the campaign owner, then admit once; the saved result never depends on admission.

        Returns ``{'saved': <owner result>, 'replay': bool, 'disposition': dict | None}``.
        ``replay`` is true when the campaign already held this ``request_id``; a replay
        makes no admission and reports the current disposition. For a new request,
        every exception of the admission after the save commit (owner code, database,
        ``OSError`` or other) gives ``NOT_RECORDED``; ``admit`` can record it later.
        ``disposition`` is ``None`` when no shortlist was saved.
        """
        # A replay is the same request of the same method; another method's record is not a replay of this one.
        replay = bool(campaign_reads.recorded_requests(self.campaigns, campaign_id, options['request_id']) & {'ranking' if ranked else 'shortlist'})
        operation = self.campaigns.recommend_ranked if ranked else self.campaigns.recommend
        saved = operation(campaign_id, brief_id, actor, **options)
        replay = replay or saved.get('status') == 'duplicate'
        shortlist_id = saved.get('shortlist_id')
        if not shortlist_id:
            return {'saved': saved, 'replay': replay, 'disposition': None}
        if replay:
            return {'saved': saved, 'replay': replay, 'disposition': self.disposition(shortlist_id, actor)}
        try:
            self.tasks.submit_campaign_discovery(shortlist_id, actor, include_synthetic=options.get('include_synthetic', False))
        except Exception:
            # The shortlist committed first; a failed admission stays visible as not_recorded.
            return {'saved': saved, 'replay': replay, 'disposition': dict(NOT_RECORDED)}
        return {'saved': saved, 'replay': replay, 'disposition': self.disposition(shortlist_id, actor)}

    def disposition(self, shortlist_id: str, actor: ActorContext) -> dict:
        """Return ``{status, reason, task_id}`` of one shortlist's discovery admission; no write.

        A human revision is ``not_applicable``; a generated revision without a
        disposition row is ``not_recorded``; otherwise the task owner's stored
        ``not_needed``, ``refused`` (with its reason) or ``submitted`` (with its task).
        """
        identity = campaign_reads.shortlist_identity(self.campaigns, shortlist_id, actor)
        if identity['status'] != 'generated':
            return dict(NOT_APPLICABLE)
        row = self.tasks.read_campaign_discovery(identity['shortlist_id'], actor)
        if row is None:
            return dict(NOT_RECORDED)
        return {'status': row['status'], 'reason': row['reason'], 'task_id': row['task_id']}

    def admit(self, shortlist_id: str, actor: ActorContext) -> dict:
        """Record the missing admission of a ``not_recorded`` shortlist once; every other state returns unchanged.

        Owner, authority and database exceptions of the admission propagate and
        leave the state ``not_recorded``. A completed admission is never repeated.
        """
        current = self.disposition(shortlist_id, actor)
        if current['status'] != 'not_recorded':
            return current
        self.tasks.submit_campaign_discovery(shortlist_id, actor)
        return self.disposition(shortlist_id, actor)

    def read(self, shortlist_id: str, actor: ActorContext, *, include_synthetic: bool = False) -> dict:
        """Reopen the immutable shortlist with current enrichment progress."""
        return {'shortlist': self.campaigns.read_shortlist(shortlist_id, actor, include_synthetic=include_synthetic),
                'enrichment': self.tasks.read_campaign_discovery(shortlist_id, actor)}

    def regeneration_offer(self, event_id: str, actor: ActorContext) -> dict:
        """Compose current campaign context and source-free action history for a completion."""
        event = CompletionInbox(self.tasks.db, self.tasks.workspace_id).read(event_id, actor)
        discovery = event['campaign_discovery']
        if discovery is None:
            raise EvidenceError('campaign_discovery_completion_not_found')
        source = self.campaigns.read_shortlist_context(discovery['shortlist_id'], actor)
        campaign = source['campaign']
        with self.tasks.db.connect() as connection:
            requests = connection.execute('SELECT request_id FROM campaign_regeneration_requests WHERE event_id=%s AND workspace_id=%s ORDER BY recorded_at,request_id',
                                          (event_id, self.tasks.workspace_id)).fetchall()
        return {'event': event, 'campaign': campaign, 'source_shortlist_id': discovery['shortlist_id'],
                'ranked': source['ranked'],
                'actions': [self.read_regeneration(r['request_id'], actor) for r in requests]}

    def offer_view(self, event_id: str, actor: ActorContext) -> dict:
        """The source-free offer for the S12 reads: like ``regeneration_offer``, but the campaign is ``campaign_reads.offer_context``.

        It reads no brief document, profile or interpretation JSON, so a tampered stored
        value there cannot fail the read (S12-R1-C6).
        """
        event = CompletionInbox(self.tasks.db, self.tasks.workspace_id).read(event_id, actor)
        discovery = event['campaign_discovery']
        if discovery is None:
            raise EvidenceError('campaign_discovery_completion_not_found')
        context = campaign_reads.offer_context(self.campaigns, discovery['shortlist_id'], actor)
        with self.tasks.db.connect() as connection:
            requests = connection.execute('SELECT request_id FROM campaign_regeneration_requests WHERE event_id=%s AND workspace_id=%s ORDER BY recorded_at,request_id',
                                          (event_id, self.tasks.workspace_id)).fetchall()
        return {'event': event, 'campaign': context, 'source_shortlist_id': discovery['shortlist_id'], 'ranked': context['ranked'],
                'actions': [self.read_regeneration(r['request_id'], actor) for r in requests]}

    def read_regeneration(self, request_id: str, actor: ActorContext) -> dict:
        """Reopen human attribution and the exact source-free assessment outcome."""
        actor.require_workspace(self.tasks.workspace_id)
        with self.tasks.db.connect() as connection:
            row = connection.execute('SELECT request_id,event_id,source_shortlist_id,body::text AS body,initiator_id,producer_id,ranked,'
                                     'outcome::text AS outcome,recorded_at FROM campaign_regeneration_requests WHERE workspace_id=%s AND request_id=%s',
                                     (self.tasks.workspace_id, request_id)).fetchone()
        if row is None:
            raise EvidenceError('campaign_regeneration_not_found')
        # Stored JSON is decoded from text, so a tampered value reads as unreadable instead of raising.
        body, _ = campaign_reads.decode_stored(row['body'], lambda value: isinstance(value, dict), REGENERATION_UNREADABLE)
        outcome, _ = campaign_reads.decode_stored(row['outcome'], lambda value: value is None or _readable_outcome(value),
                                                  REGENERATION_UNREADABLE)
        return {'request_id': row['request_id'], 'event_id': str(row['event_id']),
                'source_shortlist_id': str(row['source_shortlist_id']), 'body': body,
                'initiator': {'actor_id': row['initiator_id'], 'kind': 'human'},
                'producer': {'actor_id': row['producer_id'], 'kind': 'automation'}, 'ranked': row['ranked'],
                'outcome': outcome, 'recorded_at': row['recorded_at'].isoformat()}

    def regenerate(self, event_id: str, actor: ActorContext, *, producer: ActorContext, brief_id: str,
                   expected_brief_version: int, expected_shortlist_version: int, request_id: str,
                   interpretation_id: str | None = None, include_synthetic: bool = False) -> dict:
        """Assess current context only after an explicit human action, then save a successor.

        Persist the exact body, actual actors and server-owned nested retry identity
        before assessment. Completed retries reopen before current brief/source checks;
        no transaction or lock spans model I/O. Campaigns fence both heads and support.
        An event has at most one successor: a new request for an event whose earlier
        request saved a successor returns that outcome with ``status: 'duplicate'`` and
        the earlier ``request_id`` when both heads are current, else the head conflict,
        and saves nothing. A failed discovery admission after the successor save does
        not fail the action (see ``recommend_with_disposition``).
        """
        actor.require_workspace(self.tasks.workspace_id)
        producer.require_workspace(self.tasks.workspace_id)
        if actor.kind != 'human':
            raise EvidenceError('human_action_required')
        if producer.kind != 'automation':
            raise EvidenceError('automation_action_required')
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 200:
            raise EvidenceError('invalid_regeneration_request_id')
        event_id, brief_id = str(uuid.UUID(event_id)), str(uuid.UUID(brief_id))
        body = {'event_id': event_id, 'brief_id': brief_id, 'expected_brief_version': expected_brief_version,
                'expected_shortlist_version': expected_shortlist_version, 'interpretation_id': interpretation_id,
                'include_synthetic': include_synthetic, 'initiator': {'actor_id': actor.actor_id, 'kind': actor.kind},
                'producer': {'actor_id': producer.actor_id, 'kind': producer.kind}}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        with self.tasks.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))',
                               (f'regeneration:{self.tasks.workspace_id}:{request_id}',))
            row = connection.execute('SELECT * FROM campaign_regeneration_requests WHERE workspace_id=%s AND request_id=%s',
                                     (self.tasks.workspace_id, request_id)).fetchone()
            if row:
                if row['request_digest'] != digest:
                    raise EvidenceError('campaign_regeneration_request_conflict')
                if row['outcome'] is not None:
                    return row['outcome']
                source_id, ranked, nested = str(row['source_shortlist_id']), row['ranked'], row['recommendation_request_id']
            else:
                self.tasks.authority.require_campaign(producer)
                event = CompletionInbox(self.tasks.db, self.tasks.workspace_id).read(event_id, actor)
                discovery = event['campaign_discovery']
                if discovery is None or discovery['regeneration_href'] is None:
                    raise EvidenceError('campaign_regeneration_unavailable')
                source_id = discovery['shortlist_id']
                source = self.campaigns.read_shortlist_context(source_id, actor)
                earlier = self._saved_successor(connection, event_id)
                if earlier is not None:
                    campaign = source['campaign']
                    require_current = (('brief_version_conflict', campaign['briefs'][0]['version'] == expected_brief_version),
                                       ('shortlist_version_conflict', campaign['shortlist_version'] == expected_shortlist_version))
                    for code, current in require_current:
                        if not current:
                            raise EvidenceError(code)
                    return {**earlier['outcome'], 'status': 'duplicate', 'request_id': earlier['request_id']}
                ranked = source['ranked']
                nested = 'regeneration:' + str(uuid.uuid4())
                connection.execute('INSERT INTO campaign_regeneration_requests(workspace_id,request_id,event_id,source_shortlist_id,request_digest,body,initiator_id,producer_id,ranked,recommendation_request_id) '
                                   'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                                   (self.tasks.workspace_id, request_id, event_id, source_id, digest, Jsonb(body), actor.actor_id, producer.actor_id, ranked, nested))
        source = self.campaigns.read_shortlist_context(source_id, actor)
        saved = self.recommend_with_disposition(source['campaign']['campaign_id'], brief_id, producer, ranked=ranked,
            expected_brief_version=expected_brief_version, expected_shortlist_version=expected_shortlist_version,
            request_id=nested, interpretation_id=interpretation_id, include_synthetic=include_synthetic)['saved']
        outcome = {key: saved[key] for key in ('status', 'shortlist_id', 'version', 'assessment_id', 'reason', 'operation_id') if key in saved}
        # Concurrent retries may observe an in-flight ranked claim. Only its owner
        # or a later completed reopen records a terminal result.
        if outcome['status'] != 'in_progress':
            with self.tasks.db.connect() as connection:
                connection.execute('UPDATE campaign_regeneration_requests SET outcome=%s WHERE workspace_id=%s AND request_id=%s AND outcome IS NULL',
                                   (Jsonb(outcome), self.tasks.workspace_id, request_id))
            return self.read_regeneration(request_id, actor)['outcome']
        return outcome

    def _saved_successor(self, connection, event_id: str) -> dict | None:
        """Return the earliest request of this event whose recorded outcome saved a successor, else ``None``."""
        rows = connection.execute('SELECT request_id,outcome::text AS outcome FROM campaign_regeneration_requests '
                                  'WHERE workspace_id=%s AND event_id=%s AND outcome IS NOT NULL ORDER BY recorded_at,request_id',
                                  (self.tasks.workspace_id, event_id)).fetchall()
        for row in rows:
            outcome, readable = campaign_reads.decode_stored(row['outcome'], _readable_outcome, REGENERATION_UNREADABLE)
            if readable and outcome.get('shortlist_id'):
                return {'request_id': row['request_id'], 'outcome': outcome}
        return None
