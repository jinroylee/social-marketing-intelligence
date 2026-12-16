"""Shared S15 fixtures: a review app with conversation storage, the K1 client calls and the test seams (row E59).

Publications come from ``test_assistant.publish`` (ingestion, canonical mapping and
``KnowledgePublications.publish``); answers come from ``KnowledgeAssistant.ask`` with the
simulated Responses model of ``test_assistant``. Conversations, turns and drafts come only
from the K1 routes or the ``Conversations`` owner. SQL appears only in the tamper, clock and
stored-date rows.
"""

from __future__ import annotations

import json
import threading
import types
import uuid
from contextlib import contextmanager, suppress
from typing import Any

from smi_assistant.conversations import ConversationSettings
from smi_ingestion.evidence_sets import ActorContext

from decisions_support import Api, snapshot, sql
from test_assistant import configured, publish

MARKETER = ActorContext('local', 'local-marketer', 'human')
OTHER = ActorContext('local', 'other', 'human')
AUTOMATION = ActorContext('local', 'conversation-test-automation', 'automation')
SETTINGS = {'enabled': True, 'retention_days': 30, 'draft_retention_days': 7, 'max_context_turns': 10, 'max_context_bytes': 16_384}
CONVERSATION_TABLES = ('assistant_conversations', 'conversation_turns', 'turn_context_members', 'conversation_drafts')
OWNER_TABLES = (*CONVERSATION_TABLES, 'knowledge_answers', 'knowledge_query_results')


def settings(**changes) -> ConversationSettings:
    return ConversationSettings(**{**SETTINGS, **changes})


class Journey:
    """One S15 fixture: the database, the simulated model, the cost owner, an app with storage and its API client."""

    def __init__(self, stack, *, storage: ConversationSettings | None | str = 'default', actor_id: str = MARKETER.actor_id, **options):
        self.stack = stack
        self.db = stack[0]
        self.options = options
        self.assistant, self.costs, self.model = configured(self.db)
        self.restart(storage, actor_id=actor_id)
        self.app.conversations.migrate()

    def restart(self, storage: ConversationSettings | None | str = 'default', *, actor_id: str = MARKETER.actor_id) -> Journey:
        """A new app on the same database and model (a server restart with other settings)."""
        from smi_review import ReviewApp
        self.storage = settings() if storage == 'default' else storage
        self.app = ReviewApp(self.db, actor_id, model_route=self.assistant.model_route, model_transport=self.model,
                             model_credential='synthetic-test-key', conversations=self.storage, **self.options)
        self.api = Api(self.app)
        return self

    @property
    def owner(self):
        return self.app.conversations

    # K1 calls.

    def create(self, *, title=None, synthetic=None, request_id=None) -> tuple[int, dict]:
        payload: dict[str, Any] = {}
        if title is not None:
            payload['title'] = title
        if synthetic is not None:
            payload['include_synthetic'] = synthetic
        return self.api.post('/conversations', {'request_id': request_id or rid(), 'payload': payload})

    def conversation(self, **options) -> str:
        status, body = self.create(**options)
        assert status == 200, body
        return body['data']['conversation_id']

    def send(self, conversation_id: str, text: str, head: int, *, draft_version=None, request_id=None) -> tuple[int, dict]:
        return self.api.post(f'/conversations/{conversation_id}/turns', {
            'request_id': request_id or rid(), 'expected_head': head, 'payload': {'input': text, 'draft_version': draft_version}})

    def turn(self, conversation_id: str, text: str, head: int, **options) -> str:
        status, body = self.send(conversation_id, text, head, **options)
        assert status == 200 and body['data']['status'] == 'accepted', body
        return body['data']['turn_id']

    def prepare(self, turn_id: str) -> tuple[int, dict]:
        return self.api.post(f'/conversation-turns/{turn_id}/answer', {'request_id': rid(), 'payload': {}})

    def cancel(self, turn_id: str) -> tuple[int, dict]:
        return self.api.post(f'/conversation-turns/{turn_id}/cancellation', {'request_id': rid(), 'payload': {}})

    def save(self, conversation_id: str, text: str, version: int, *, request_id=None) -> tuple[int, dict]:
        return self.api.post(f'/conversations/{conversation_id}/draft', {
            'request_id': request_id or rid(), 'expected_head': version, 'payload': {'text': text}})

    def delete(self, conversation_id: str, *, confirmed=True, request_id=None) -> tuple[int, dict]:
        return self.api.post(f'/conversations/{conversation_id}/deletion', {'request_id': request_id or rid(), 'payload': {'confirmed': confirmed}})

    def log(self, conversation_id: str, query: str = '') -> dict:
        status, body = self.api.get(f'/conversations/{conversation_id}{query}')
        assert status == 200, body
        return body['data']

    def sources(self, turn_id: str) -> tuple[int, dict]:
        return self.api.get(f'/conversation-turns/{turn_id}')

    def answered(self, conversation_id: str, text: str, head: int) -> tuple[str, str]:
        """Send and prepare one turn; return its turn ID and answer ID."""
        turn_id = self.turn(conversation_id, text, head)
        status, body = self.prepare(turn_id)
        assert status == 200 and body['data']['status'] == 'prepared', body
        return turn_id, body['data']['answer_id']

    def publish(self, native_id: str = 'account-1', value: str = 'Aster skincare', **options):
        return publish(self.stack, native_id, value, **options)

    def snapshot(self) -> dict[str, str]:
        return snapshot(self.db)

    def sql(self, statement, parameters=()) -> list[dict]:
        return sql(self.db, statement, parameters)

    def count(self, table: str) -> int:
        from psycopg import sql as psql
        return sql(self.db, psql.SQL('SELECT count(*) AS n FROM {}').format(psql.Identifier(table)))[0]['n']


def published(stack, native_id: str, value: str, *, policy=None, synthetic: bool = False):
    """``test_assistant.publish`` with an explicit source policy and synthetic flag (rows E17, E84)."""
    from datetime import UTC, datetime

    from smi_ingestion.canonical import CanonicalWriter
    from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications
    from test_publications import HUMAN, WORKER, ingest_account
    db = stack[0]
    run, observation = ingest_account(stack, native_id=native_id, policy=policy, synthetic=synthetic, captured_at=datetime(2026, 10, 1, tzinfo=UTC))
    key = ExternalKey('test', 'public', 'account', native_id)
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((key,), (FieldCandidate(key, 'display_name', 'observed', value, '$.name'),), ()),
                              'assistant-fixture:v1')
    publications = KnowledgePublications(db)
    publications.migrate()
    publication = publications.publish(IngestedEvidence(db).select_run(run, HUMAN, include_synthetic=synthetic), WORKER, request_id=native_id,
                                       include_synthetic=synthetic)
    return publication, observation


def rid() -> str:
    return str(uuid.uuid4())


def reason(body: dict) -> tuple[str, Any]:
    return body['error']['code'], body['error']['reason']


def select_kinds(model, counts: dict[str, int]) -> None:
    """Make the simulated model select the first ``counts[kind]`` supplied support IDs of each kind."""
    def create(self, request, **bounds):
        self.calls.append(request)
        facts = model_inputs(self)[-1]['support']
        chosen = [fact['support_id'] for kind, count in counts.items() for fact in [f for f in facts if f['kind'] == kind][:count]]
        return json.dumps({'model': 'synthetic-responses-model-v1', 'status': 'completed',
                           'output': [{'type': 'message', 'role': 'assistant', 'status': 'completed', 'content': [
                               {'type': 'output_text', 'text': json.dumps({'support_ids': chosen, 'limitation': 'bounded_support'})}]}],
                           'usage': self.usage}).encode()
    model.create = types.MethodType(create, model)


def model_inputs(model) -> list[dict]:
    """The decoded input JSON of each simulated model call."""
    return [json.loads(call['input'][0]['content'][0]['text']) for call in model.calls]


def owner_rows(db) -> dict[str, str]:
    """The row digests of the conversation tables, ``knowledge_answers`` and ``knowledge_query_results`` (row E42)."""
    every = snapshot(db)
    return {table: every[table] for table in OWNER_TABLES}


def text_hits(db, words) -> list[tuple[str, str, str]]:
    """Every (table, column, word) whose row text holds one of ``words``, case-insensitively, in every table of the schema."""
    from decisions_support import tables
    from psycopg import sql as psql
    hits = []
    with db.connect() as connection:
        for table in tables(db):
            for word in words:
                found = connection.execute(psql.SQL('SELECT count(*) AS n FROM {} t WHERE lower(t::text) LIKE %s').format(psql.Identifier(table)),
                                           ('%' + word.lower() + '%',)).fetchone()['n']
                if found:
                    hits.append((table, word, str(found)))
    return hits


class Barrier:
    """A seam that holds two threads at a named owner step and then releases them together (rows E48-E52)."""

    def __init__(self, parties: int = 2):
        self.barrier = threading.Barrier(parties, timeout=20)

    def wait(self) -> None:
        with suppress(threading.BrokenBarrierError):
            self.barrier.wait()


def together(*calls) -> list[Any]:
    """Run each call in its own thread and return each result (or the owner refusal it raised), in call order."""
    results: list[Any] = [None] * len(calls)

    def run(index, call):
        from smi_ingestion.evidence import EvidenceError
        try:
            results[index] = call()
        except EvidenceError as error:  # an owner refusal; the test inspects its code
            results[index] = error
    threads = [threading.Thread(target=run, args=(index, call)) for index, call in enumerate(calls)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    return results


@contextmanager
def lock_seam(monkeypatch, barrier: Barrier):
    """Hold each caller just before it takes the conversation lock, then release them together."""
    from smi_assistant.conversations.store import Conversations
    original = Conversations._conversation_lock

    def held(self, connection, conversation_id):
        barrier.wait()
        return original(self, connection, conversation_id)
    monkeypatch.setattr(Conversations, '_conversation_lock', held)
    yield
    monkeypatch.setattr(Conversations, '_conversation_lock', original)
