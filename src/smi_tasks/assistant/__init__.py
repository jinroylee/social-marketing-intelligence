"""Explicit human-scoped enrichment of a saved assistant knowledge gap."""

import hashlib
import json
from pathlib import Path
import uuid

from psycopg import sql
from psycopg.types.json import Jsonb, set_json_loads

from smi_assistant import KnowledgeAssistant
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext

from ..contracts import EnrichmentProposal
from ..proposals import loads as stored_loads
from ..store import AcquisitionTasks
from ..notifications import CompletionInbox


class AssistantEnrichment:
    """Compose answer, exact proposal approval, separate task submission, task status and actual completion.

    Gap classification supplies a source-free purpose template. The human supplies
    exact subjects, query and publication window; no model gets acquisition authority.
    This owner writes only its linkage schema and calls the existing public owners.
    """

    def __init__(self, assistant: KnowledgeAssistant, tasks: AcquisitionTasks):
        if (assistant.workspace_id != tasks.workspace_id
                or (assistant.db.dsn, assistant.db.schema) != (tasks.db.dsn, tasks.db.schema)):
            raise EvidenceError('assistant_enrichment_context_mismatch')
        self.assistant, self.tasks = assistant, tasks

    def migrate(self) -> None:
        """Install source-free journey claims after the answer and task owners."""
        self.assistant.migrate()
        self.tasks.migrate()
        with self.tasks.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def _answer(self, answer_id, actor, include_synthetic, *, requester_only=False):
        """The answer read with ``include_synthetic``, for its human requester only.

        Checks the workspace, the visibility type and the human kind, then reads the answer and refuses
        another actor with ``answer_requester_required``. ``requester_only`` reads with synthetic evidence
        visible, so the check of the requester never applies the visibility of ``include_synthetic``.
        """
        actor.require_workspace(self.tasks.workspace_id)
        if type(include_synthetic) is not bool:
            raise EvidenceError('invalid_enrichment_visibility')
        if actor.kind != 'human':
            raise EvidenceError('human_action_required')
        answer = self.assistant.read(answer_id, actor, include_synthetic=include_synthetic or requester_only)
        if answer['requested_by']['actor_id'] != actor.actor_id:
            raise EvidenceError('answer_requester_required')
        return answer

    @staticmethod
    def _gap(answer):
        if answer['status'] == 'empty':
            return 'missing_published_information'
        if answer['status'] != 'succeeded':
            return None
        if not answer['usable']:
            return 'published_support_unavailable'
        if 'stale_source_capture' in answer['limits']:
            return 'stale_published_information'
        if answer['limitation'] == 'ambiguous_question':
            return 'ambiguous_question_requires_explicit_scope'
        if answer['limitation'] == 'missing_information':
            return 'missing_published_information'
        return None

    def context(self, answer_id: str, actor: ActorContext, *, include_synthetic: bool = False, limit: int = 100) -> dict:
        """Reopen one asker's answer, current gap, the newest ``limit`` (1-100) saved journeys and their count; do no work.

        ``include_synthetic`` applies to the answer read only; each journey reads the answer
        with its own saved synthetic choice (S14-G4). Stored JSON is decoded as ``_row`` decodes it.
        """
        if type(limit) is not int or not 1 <= limit <= 100:
            raise EvidenceError('invalid_enrichment_journey_limit')
        answer = self._answer(answer_id, actor, include_synthetic)
        with self.tasks.db.connect() as connection:
            cursor = connection.cursor()
            set_json_loads(stored_loads, cursor)
            rows = cursor.execute('SELECT * FROM assistant_enrichment_requests WHERE workspace_id=%s AND answer_id=%s ORDER BY created_at DESC,id DESC LIMIT %s',
                                  (self.tasks.workspace_id, answer_id, limit)).fetchall()
            cursor.close()
            count = connection.execute('SELECT count(*) AS n FROM assistant_enrichment_requests WHERE workspace_id=%s AND answer_id=%s',
                                       (self.tasks.workspace_id, answer_id)).fetchone()['n']
        answers = {include_synthetic: answer}
        journeys = []
        for row in rows:
            if row['include_synthetic'] not in answers:
                answers[row['include_synthetic']] = self._answer(answer_id, actor, row['include_synthetic'])
            journeys.append(self._journey(row, actor, answers[row['include_synthetic']]))
        return {'answer': answer, 'gap': self._gap(answer), 'journeys': journeys, 'journey_count': count}

    def propose(self, answer_id: str, actor: ActorContext, *, request_id: str, intent: str,
                subject_ids: tuple[str, ...], search_query: str, published_from: str,
                published_before: str, include_synthetic: bool = False) -> dict:
        """Save an exact bounded keyword proposal for review, never approve or submit.

        A durable server-owned nested identity recovers interruption between the
        linkage claim and proposal save. After the workspace, actor and requester
        checks, exact retries reopen existing revisions before the synthetic visibility, gap and
        route checks; a changed scope, actor or synthetic choice conflicts. The first
        save stores ``include_synthetic``; later reads of the journey use it (S14-G4).
        The result is the journey with ``status`` ``saved`` (this call saved or linked the
        proposal) or ``duplicate``. A stored body that no longer parses raises
        ``assistant_proposal_not_saved``.
        """
        # The workspace, actor and requester checks come first and need no synthetic visibility. The saved request
        # comes next, so an exact replay or a changed body (also a changed synthetic choice) is never hidden by a
        # check of current state; the visibility of the read, the gap and the route apply to a new request only (S14 AC5).
        self._answer(answer_id, actor, include_synthetic, requester_only=True)
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 200:
            raise EvidenceError('invalid_enrichment_request_id')
        answer_id = str(uuid.UUID(answer_id))
        body = {'answer_id': answer_id, 'actor_id': actor.actor_id, 'intent': intent,
                'subject_ids': subject_ids, 'search_query': search_query, 'published_from': published_from,
                'published_before': published_before, 'include_synthetic': include_synthetic}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        with self.tasks.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'assistant-enrichment:{self.tasks.workspace_id}:{request_id}',))
            row = self._row(connection, 'request_id', request_id)
            if row:
                if row['request_digest'] != digest:
                    raise EvidenceError('assistant_enrichment_request_conflict')
            else:
                gap = self._gap(self._answer(answer_id, actor, include_synthetic))
                if gap is None:
                    raise EvidenceError('assistant_knowledge_gap_required')
                if self.tasks.route is None or not self.tasks.route.capability()['query_discovery']:
                    raise EvidenceError('assistant_keyword_discovery_unavailable')
                proposal = EnrichmentProposal(f'Investigate assistant knowledge gap: {gap}', intent,
                    subject_ids, (search_query,), published_from, published_before)
                proposal.validate()
                connection.execute('INSERT INTO assistant_enrichment_requests(id,workspace_id,request_id,request_digest,answer_id,requester_id,include_synthetic,gap,proposal_body,proposal_request_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                    (str(uuid.uuid4()), self.tasks.workspace_id, request_id, digest, answer_id, actor.actor_id, include_synthetic, gap,
                     Jsonb(proposal.document()), 'assistant-proposal:' + str(uuid.uuid4())))
                row = {**self._row(connection, 'request_id', request_id), 'new': True}
        status = 'saved' if row.get('new') or row['proposal_id'] is None else 'duplicate'
        if row['proposal_id'] is None:
            proposer = ActorContext(self.tasks.workspace_id, 'knowledge-enrichment-assistant', 'automation')
            saved = self.tasks.find_proposal(row['proposal_request_id'], proposer)
            if saved is None:
                try:
                    revision = EnrichmentProposal.from_document(row['proposal_body'])
                except EvidenceError:
                    raise EvidenceError('assistant_proposal_not_saved') from None
                saved = self.tasks.save_proposal(revision, proposer, request_id=row['proposal_request_id'])
            with self.tasks.db.connect() as connection:
                connection.execute('UPDATE assistant_enrichment_requests SET proposal_id=%s WHERE id=%s AND proposal_id IS NULL', (saved['proposal_id'], row['id']))
        return {**self.read(str(row['id']), actor), 'status': status}

    def _row(self, connection, column: str, value: str):
        """One journey row of the workspace by ``id``, ``request_id`` or ``proposal_id``.

        Stored JSON is decoded with ``smi_tasks.proposals.loads``: an oversized or non-finite number or
        a refused nesting becomes the ``DAMAGED`` marker, never an exception and never text.
        """
        cursor = connection.cursor()
        set_json_loads(stored_loads, cursor)
        query = sql.SQL('SELECT * FROM assistant_enrichment_requests WHERE {}=%s AND workspace_id=%s').format(sql.Identifier(column))
        row = cursor.execute(query, (value, self.tasks.workspace_id)).fetchone()
        cursor.close()
        return row

    def find_journey(self, proposal_id: str, actor: ActorContext) -> dict | None:
        """The journey that saved a proposal: ``{journey_id, answer_id, requester_id, include_synthetic}``, or None.

        A supplied proposal (saved through ``POST /proposals``) has no journey. A database where this owner
        is not migrated (a task-only installation) holds no journey either. Reads no answer and grants nothing.
        """
        actor.require_workspace(self.tasks.workspace_id)
        try:
            proposal_id = str(uuid.UUID(proposal_id))
        except (ValueError, TypeError, AttributeError):
            return None
        with self.tasks.db.connect() as connection:
            if connection.execute("SELECT to_regclass('assistant_enrichment_requests') IS NULL AS absent").fetchone()['absent']:
                return None
            row = connection.execute('SELECT id,answer_id,requester_id,include_synthetic FROM assistant_enrichment_requests WHERE proposal_id=%s AND workspace_id=%s',
                                     (proposal_id, self.tasks.workspace_id)).fetchone()
        return {'journey_id': str(row['id']), 'answer_id': str(row['answer_id']), 'requester_id': row['requester_id'],
                'include_synthetic': row['include_synthetic']} if row else None

    def read(self, journey_id: str, actor: ActorContext) -> dict:
        """Reopen exact proposal/task and durable current-policy completion without executing.

        The answer is read with the synthetic choice that the first save stored (S14-G4).
        """
        actor.require_workspace(self.tasks.workspace_id)
        try:
            journey_id = str(uuid.UUID(journey_id))
        except (ValueError, TypeError, AttributeError):
            raise EvidenceError('assistant_enrichment_not_found') from None
        with self.tasks.db.connect() as connection:
            row = self._row(connection, 'id', journey_id)
        if row is None:
            raise EvidenceError('assistant_enrichment_not_found')
        return self._journey(row, actor, self._answer(str(row['answer_id']), actor, row['include_synthetic']))

    def _journey(self, row, actor: ActorContext, answer: dict) -> dict:
        proposal = self.tasks.read_proposal(str(row['proposal_id']), actor) if row['proposal_id'] else None
        task_id = proposal['approval']['task_id'] if proposal and proposal['approval'] else None
        task = self.tasks.read(task_id, actor) if task_id else None
        completion = CompletionInbox(self.tasks.db, self.tasks.workspace_id).read_task(task_id, actor) if task_id else None
        return {'journey_id': str(row['id']), 'answer': answer, 'gap': row['gap'], 'request_id': row['request_id'],
                'proposal': proposal, 'task': task, 'completion': completion, 'created_at': row['created_at'].isoformat(),
                'pending_scope': row['proposal_body'] if proposal is None else None, 'include_synthetic': row['include_synthetic']}

    def _saved(self, journey_id: str, actor: ActorContext) -> dict:
        journey = self.read(journey_id, actor)
        if journey['proposal'] is None:
            raise EvidenceError('assistant_proposal_not_saved')
        return journey

    def approve(self, journey_id: str, actor: ActorContext, *, scope_digest: str, request_id: str) -> dict:
        """Record an actual configured human approval of the exact saved revision; create no task.

        Needs the requester of the answer and a configured approver. The task owner's
        approval request identity makes an exact retry a ``duplicate``. The result is the
        journey with ``status`` (``approved`` or ``duplicate``) and ``approval_id``.
        """
        journey = self._saved(journey_id, actor)
        approval = self.tasks.approve_proposal(journey['proposal']['proposal_id'], actor, scope_digest=scope_digest, request_id=request_id)
        return {**self.read(journey_id, actor), 'status': approval['status'], 'approval_id': approval['approval_id']}

    def submit(self, journey_id: str, actor: ActorContext, *, approval_id: str, scope_digest: str, request_id: str) -> dict:
        """Submit one task from a saved human approval of the journey's revision; execute nothing.

        Needs the requester of the answer. One approval admits at most one task: another
        request ID for the same approval raises ``task_request_conflict``. The result is the
        journey with ``status`` (``accepted`` or ``duplicate``) and ``task_id``.
        """
        journey = self._saved(journey_id, actor)
        task = self.tasks.submit_approved(journey['proposal']['proposal_id'], actor, approval_id=approval_id,
                                          scope_digest=scope_digest, request_id=request_id)
        return {**self.read(journey_id, actor), 'status': task['status'], 'task_id': task['task_id']}
