"""Durable question claims with source-free exact-support selection and metered dispatch."""

import hashlib
import json
import uuid
from typing import Any
from contextlib import nullcontext
from pathlib import Path

from psycopg import DataError
from psycopg.types.datetime import TimestamptzLoader
from psycopg.types.json import Jsonb, set_json_loads

from smi_campaigns.responses import ResponsesRoute, ResponsesTransport, execute_request
from smi_costs import UsageAccounting
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED, marked_loads
from smi_knowledge import KnowledgeQueries, QueryScope

from .context import CONTEXT_VERSION, INVALID_QUESTION_CONTEXT, QuestionContext
from .answers import LIMITS, METHOD_VERSION, SCHEMA_VERSION, request_document, require, support_facts, validate
from smi_costs import codes as cost_codes


class _MarkedTimestamptzLoader(TimestamptzLoader):
    """A stored time that Python cannot hold (``infinity``, year 10000) loads as ``DAMAGED``, never as a driver error."""

    def load(self, data: Any) -> Any:
        try:
            return super().load(data)
        except DataError:
            return DAMAGED


def _iso(value: Any) -> Any:
    """The ISO text of a stored time, None, or ``DAMAGED``."""
    return value if value is None or value is DAMAGED else value.isoformat()


class KnowledgeAssistant:
    """Ask one bounded published-KB question; exact request retries never redispatch.

    Compose the existing retrieval and shared Responses/accounting ports without
    acquisition authority. Configuration is trusted constructor input. Persist only
    the human question, exact support identities and source-free outcome metadata.
    """

    def __init__(self, db: Database, workspace_id: str = 'local', *, model_route: ResponsesRoute | None = None,
                 model_transport: ResponsesTransport | None = None, model_credential: str | None = None):
        self.db, self.workspace_id = db, workspace_id
        self.queries = KnowledgeQueries(db, workspace_id)
        self.model_route, self.model_transport, self.model_credential = model_route, model_transport, model_credential

    def migrate(self) -> None:
        """Install answer storage after knowledge and shared cost migrations."""
        self.queries.migrate()
        UsageAccounting(self.db, self.workspace_id).migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def ask(self, question: str, actor: ActorContext, *, request_id: str, scope: QueryScope | None = None,
            include_synthetic: bool = False, context: QuestionContext | None = None) -> dict:
        """Save/reopen one human question, with visible no-support/config/failure outcomes.

        ``context`` (S15 AC5) holds prior human questions of one conversation as context references.
        They enter the model input and the request digest, never the scope, the support or the
        allowed output IDs. Without context the request document and digest are as before S15.

        At most 20 published members and 100 exact facts enter one model call; JSON
        input is bounded to 128 KiB plus the route's whole-request bound. Interrupted
        claims remain in progress, never automatically reissued. A new request is
        explicit new work; neither questions nor evidence can authorize enrichment.
        """
        actor.require_workspace(self.workspace_id)
        require(actor.kind == 'human', 'human_action_required')
        try:
            require(isinstance(question, str) and bool(question.strip()) and '\x00' not in question
                    and len(question.encode('utf-8')) <= 4000, 'invalid_knowledge_question')
            require(isinstance(request_id, str) and bool(request_id.strip()) and '\x00' not in request_id
                    and len(request_id.encode('utf-8')) <= 200, 'invalid_answer_request_id')
        except UnicodeError:
            raise EvidenceError('invalid_knowledge_question') from None
        scope = scope if scope is not None else QueryScope(limit=20, max_age_seconds=2592000)
        require(isinstance(scope, QueryScope) and scope.limit <= 20 and type(include_synthetic) is bool, 'invalid_answer_scope')
        require(context is None or isinstance(context, QuestionContext), INVALID_QUESTION_CONTEXT)
        request = {'question': question, 'scope': scope.document(), 'synthetic': include_synthetic, 'actor': actor.actor_id, 'method': METHOD_VERSION}
        if context is not None:
            request['context_digest'] = context.digest()
        digest = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
        config = {'method_version': METHOD_VERSION, 'schema_version': SCHEMA_VERSION,
                  'member_limit': 20, 'fact_limit': 100, 'input_byte_limit': 131072, 'model_status': 'not_requested'}
        if context is not None:
            config.update(context_version=CONTEXT_VERSION, context_digest=context.digest(), context_items=len(context.items),
                          context_bytes=context.item_bytes())
        with self.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'knowledge-answer:{self.workspace_id}:{request_id}',))
            prior = connection.execute('SELECT * FROM knowledge_answers WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if prior:
                compatible = prior['request_digest'] == digest
                if scope.legacy_document() is not None:
                    legacy = {'question': question, 'scope': scope.legacy_document(), 'synthetic': include_synthetic, 'actor': actor.actor_id, 'method': METHOD_VERSION}
                    compatible |= prior['request_digest'] == hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()
                require(compatible, 'answer_request_conflict')
                answer_id = str(prior['id'])
            else:
                answer_id = str(uuid.uuid4())
                from smi_knowledge import KnowledgeStore
                from smi_knowledge.queries import derive_scope

                compiled = scope
                if not (scope.text.strip() or scope.logical_terms or scope.derived_targets or scope.continuation):
                    knowledge = KnowledgeStore(self.db, self.workspace_id)
                    contexts = tuple(knowledge.catalog_context(c['catalog_id'], actor, connection=connection)
                                     for c in knowledge.list_catalogs(actor, connection=connection))
                    compiled = derive_scope(question=question, catalog_contexts=contexts, controls=scope)
                query = self.queries.search(compiled, actor, request_id='answer:' + answer_id,
                    include_synthetic=include_synthetic, connection=connection)
                config.update(query_result_id=query['result_id'], scope_digest=query['coverage']['scope_digest'],
                              scope_compiler=query['scope']['compiler_version'], catalog_contexts=query['scope']['catalog_contexts'])
                facts, truncated = support_facts(query)
                if facts and self.model_route is not None:
                    config.update(self.model_route.claimed())
                connection.execute('INSERT INTO knowledge_answers(id,workspace_id,request_id,request_digest,question,requested_by,query_result_id,include_synthetic,input_support_ids,input_truncated,status,configuration) '
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'in_progress',%s)",
                    (answer_id, self.workspace_id, request_id, digest, question, actor.actor_id, query['result_id'], include_synthetic,
                     [f['support_id'] for f in facts], truncated, Jsonb(config)))
        if prior:
            return self.read(answer_id, actor, include_synthetic=include_synthetic)
        outcome: dict[str, Any] = {'status': 'empty', 'reason': 'no_permitted_published_facts', 'limitation': 'missing_information'}
        if facts:
            try:
                route, transport, credential = self.model_route, self.model_transport, self.model_credential
                if route is None or transport is None:
                    raise EvidenceError('model_route_unavailable')
                if not isinstance(credential, str) or not credential.strip():
                    raise EvidenceError('model_credential_unavailable')
                config = {**config, **route.document(), 'model_status': 'requested'}
                require(getattr(transport, 'execution_mode', 'simulated') == route.execution_mode, 'model_transport_classification_mismatch')
                if route.execution_mode == 'provider':
                    require(getattr(transport, 'enabled', False) is True, 'model_live_disabled')
                request = request_document(route, question, facts, context.documents() if context is not None else None)
                require(len(request['input'][0]['content'][0]['text'].encode('utf-8')) <= 131072, 'answer_context_bound_exceeded')
                with self.db.connect() as connection:
                    connection.execute('UPDATE knowledge_answers SET configuration=%s WHERE id=%s', (Jsonb(config), answer_id))
                def attach_operation(operation_id):
                    with self.db.connect() as connection:
                        connection.execute('UPDATE knowledge_answers SET operation_id=%s WHERE id=%s', (operation_id, answer_id))
                # The initiating human is the actual cost actor; generated authorship
                # is separately labelled by the method, not a forged human statement.
                outcome = execute_request(route, transport, credential,
                    UsageAccounting(self.db, self.workspace_id), actor, operation_request='answer:' + answer_id,
                    method_version=METHOD_VERSION, request=request,
                    validate=lambda response: validate(response, {f['support_id'] for f in facts}), attach_operation=attach_operation,
                    dispatch_guard=lambda connection: None if self._inputs_permitted(query['result_id'], actor,
                        [f['support_id'] for f in facts], include_synthetic, connection) else 'answer_support_changed_before_dispatch')
            except EvidenceError as error:
                code = str(error)
                outcome = {'status': 'meter_failure' if code in cost_codes.METER_FAILURE_REASONS else 'blocked', 'reason': code}
            except Exception:
                outcome = {'status': 'transport_uncertain', 'reason': 'model_transport_outcome_unknown'}
        with self.db.connect() as connection:
            # Lock all actual inputs, including unselected evidence that influenced
            # relevance, across publication. New KB publications never replace them.
            if outcome['status'] == 'succeeded' and not self._inputs_permitted(
                    query['result_id'], actor, [f['support_id'] for f in facts], include_synthetic, connection):
                outcome = {**outcome, 'status': 'stale', 'reason': 'answer_support_changed', 'support_ids': []}
            connection.execute('UPDATE knowledge_answers SET status=%s,reason=%s,limitation=%s,configuration=%s,usage=%s,selected_support_ids=%s,finished_at=now() WHERE id=%s',
                (outcome['status'], outcome.get('reason'), outcome.get('limitation'), Jsonb(config), Jsonb(outcome.get('usage')),
                 outcome.get('support_ids', []), answer_id))
        return self.read(answer_id, actor, include_synthetic=include_synthetic)

    def remove_question(self, answer_id: str, actor: ActorContext, *, connection) -> bool:
        """Remove the question words of one conversation-turn answer (S15 AC10, S15-G2), in the caller transaction.

        Accept only an answer whose request ID starts with ``k1:turn:`` (else ``knowledge_answer_not_found``).
        Set ``question`` to the empty text and ``question_removed_at``, and remove the question words of the
        pinned query result through ``KnowledgeQueries.remove_question_words``. The status, support IDs, usage,
        cost operation and ``scope_digest`` stay. Return False when the question was already removed (no change).
        """
        actor.require_workspace(self.workspace_id)
        # Only null or not null matters: a damaged stored time is not decoded (as ``read``, it is a removed question).
        row = connection.execute("SELECT id,query_result_id,question_removed_at IS NOT NULL AS removed FROM knowledge_answers "
                                 "WHERE id=%s AND workspace_id=%s AND request_id LIKE 'k1:turn:%%' FOR UPDATE",
                                 (answer_id, self.workspace_id)).fetchone()
        require(row is not None, 'knowledge_answer_not_found')
        if row['removed']:
            return False
        connection.execute("UPDATE knowledge_answers SET question='',question_removed_at=now() WHERE id=%s", (answer_id,))
        self.queries.remove_question_words(str(row['query_result_id']), actor, connection=connection)
        return True

    def find_answers(self, request_ids, actor: ActorContext, *, connection=None) -> dict[str, str]:
        """The answer ID of each saved request ID of the workspace (a request ID without an answer is absent)."""
        actor.require_workspace(self.workspace_id)
        identities = list(dict.fromkeys(request_ids))
        if not identities:
            return {}
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            rows = connection.execute('SELECT id,request_id FROM knowledge_answers WHERE workspace_id=%s AND request_id = ANY(%s)',
                                      (self.workspace_id, identities)).fetchall()
        return {row['request_id']: str(row['id']) for row in rows}

    def _inputs_permitted(self, query_id, actor, input_ids, include_synthetic, connection):
        query = self.queries.read(query_id, actor, include_synthetic=include_synthetic, connection=connection)
        statuses = self.queries.statuses(query_id, actor, include_synthetic=include_synthetic, connection=connection)
        facts, _ = support_facts(query)
        return self._permitted(statuses, indexed=query['method_version'] != 'published-literal-query-v1') and set(input_ids) <= {f['support_id'] for f in facts}

    @staticmethod
    def _permitted(statuses, *, indexed):
        return all(s['can_process'] and s['can_display'] and (not indexed or s['can_retain']) and s['current'] for s in statuses.values())

    def read(self, answer_id: str, actor: ActorContext, *, include_synthetic: bool = False, connection=None, ordered_locks: bool = False) -> dict:
        """Reopen immutable model/support context, withholding dependent selection on policy loss.

        An optional caller transaction retains source-policy locks through dependent local saves.
        Source values/dates always come from the exact query's current public read.
        Requiring every input to remain permitted prevents unselected withdrawn text
        from surviving indirectly in a generated selection. No new search or I/O.
        ``ordered_locks`` goes to ``KnowledgeQueries.read``.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            # Stored JSON and times decode with marked loaders: a damaged number, nesting or time is ``DAMAGED``, never a
            # driver error. A damaged non-null ``question_removed_at`` is a removed question.
            cursor = connection.cursor()
            set_json_loads(marked_loads, cursor)
            cursor.adapters.register_loader('timestamptz', _MarkedTimestamptzLoader)
            row = cursor.execute('SELECT * FROM knowledge_answers WHERE id=%s AND workspace_id=%s', (answer_id, self.workspace_id)).fetchone()
            require(row is not None, 'knowledge_answer_not_found')
            require(not row['include_synthetic'] or include_synthetic, 'synthetic_evidence_excluded')
            query_id = str(row['query_result_id'])
            query = self.queries.read(query_id, actor, include_synthetic=include_synthetic, connection=connection, ordered_locks=ordered_locks)
            statuses = self.queries.statuses(query_id, actor, include_synthetic=include_synthetic, connection=connection)
            facts, _ = support_facts(query)
            by_id = {f['support_id']: f for f in facts}
            input_ids = [str(i) for i in row['input_support_ids']]
            selected = [str(i) for i in row['selected_support_ids']]
            usable = row['status'] == 'succeeded' and self._permitted(statuses, indexed=query['method_version'] != 'published-literal-query-v1') and all(i in by_id for i in input_ids)
            missing = sorted({u for m in query['members'] for u in m['unknowns']})
            limits = [*LIMITS, *query['unknowns']]
            if row['input_truncated']:
                limits.append('model_input_fact_limit_reached')
            if any(m['freshness']['state'] == 'stale' for m in query['members']):
                limits.append('stale_source_capture')
            if (usable or row['status'] == 'empty') and row['limitation'] in {'missing_information', 'ambiguous_question'}:
                limits.append(row['limitation'])
            if not usable and row['status'] == 'succeeded':
                limits.append('answer_input_support_unavailable_or_superseded')
            # Selected IDs encode a source-derived judgment; withhold that judgment
            # whenever any actual input loses policy, retaining only input lineage.
            removed = row['question_removed_at'] is not None
            return {'answer_id': answer_id, 'question': None if removed else row['question'],
                'question_state': 'removed' if removed else 'kept', 'request_id': row['request_id'], 'include_synthetic': row['include_synthetic'],
                'requested_by': {'actor_id': row['requested_by'], 'kind': 'human'},
                'generated_by': {'actor_id': 'knowledge-answer-model', 'kind': 'automation'},
                'answer_basis': 'model_selected_exact_published_findings', 'status': row['status'], 'reason': row['reason'],
                'usable': usable, 'limitation': row['limitation'] if usable or row['status'] == 'empty' else None,
                'configuration': row['configuration'], 'operation_id': str(row['operation_id']) if row['operation_id'] else None,
                'usage': row['usage'], 'knowledge_query': query, 'input_support_ids': input_ids,
                'selected_support_ids': selected if usable else [], 'findings': [by_id[i] for i in selected] if usable else [],
                'missing_information': missing, 'limits': sorted(set(limits)),
                'recorded_at': _iso(row['recorded_at']), 'finished_at': _iso(row['finished_at'])}
