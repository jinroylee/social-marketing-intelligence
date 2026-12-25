"""S30 test support: real campaign, planning and quality owners over real PostgreSQL, and the P1 routes of a real ``ReviewApp``.

``current(stack, ...)`` builds a campaign whose newest shortlist is a generated current-knowledge recommendation
(``CampaignStore.recommend``) over published accounts with original post texts. ``P1(db)`` sends requests through the
real router (CSRF, body parse, reply budget) and returns the status and the decoded envelope.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from datetime import datetime, UTC
from pathlib import Path

from psycopg import sql

from smi_campaigns.planning import CampaignPlanning
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications
from smi_review.app import ReviewApp
from smi_review.quality import OperationalReviews

from test_campaigns import AUTOMATION
from test_current_comparisons import current_campaign
from test_publications import HUMAN, WORKER, ingest_account

ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'
MARKER = {'state': 'unreadable', 'code': 'learning_value_unreadable'}
# Stored times that PostgreSQL accepts and the driver cannot decode: not finite, or outside the years 1 to 9999.
UNREADABLE_TIMES = ('infinity', '-infinity', '10000-01-01 00:00:00+00', '0001-01-01 00:00:00+00 BC', '9999-12-31 23:59:59-05')


def publish_posts(stack, native_id: str, captions: tuple[str, ...] = (), *, captured_at=datetime(2026, 10, 1, tzinfo=UTC)):
    """Publish one account observation that holds one post subject for each caption (several posts in one observation)."""
    db = stack[0]
    run_id, observation = ingest_account(stack, native_id=native_id, captured_at=captured_at)
    account = ExternalKey('test', 'public', 'account', native_id)
    posts = [ExternalKey('test', 'public', 'content', f'{native_id}-post-{index}') for index in range(len(captions))]
    fields = [FieldCandidate(account, 'display_name', 'observed', native_id, '$.name')]
    fields += [FieldCandidate(post, 'caption', 'observed', caption, f'$.posts[{index}].caption') for index, (post, caption) in enumerate(zip(posts, captions, strict=True))]
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((account, *posts), tuple(fields), ()), 's30-posts:v1')
    publications = KnowledgePublications(db)
    publications.migrate()
    publications.publish(IngestedEvidence(db).select_run(run_id, HUMAN), WORKER, request_id='s30-' + native_id)
    return observation


def recommend(store, campaign, request_id: str = 'recommend', expected_shortlist_version: int = 0) -> str:
    """One generated current-knowledge shortlist of the current brief; returns its ID."""
    return store.recommend(campaign['campaign_id'], campaign['brief_id'], AUTOMATION, expected_brief_version=1,
                           expected_shortlist_version=expected_shortlist_version, request_id=request_id)['shortlist_id']


def current(stack, accounts: dict[str, tuple[str, ...]] | None = None):
    """A campaign with one generated current-knowledge shortlist; returns ``(store, campaign, shortlist_id, observations)``."""
    accounts = accounts if accounts is not None else {'first': ('Aster cushion review',), 'second': ('Second account post',)}
    store, campaign = current_campaign(stack)
    observations = {name: publish_posts(stack, name, captions) for name, captions in accounts.items()}
    return store, campaign, recommend(store, campaign), observations


def build(stack, accounts: dict[str, tuple[str, ...]] | None = None) -> dict:
    """One P1 scenario over ``current``: the owners, the campaign IDs, the generated shortlist and a ``P1`` application."""
    store, campaign, shortlist_id, observations = current(stack, accounts)
    reviews(stack)
    return {'stack': stack, 'db': stack[0], 'store': store, 'campaign': campaign, 'campaign_id': campaign['campaign_id'],
            'brief_id': campaign['brief_id'], 'shortlist_id': shortlist_id, 'observations': observations, 'p1': P1(stack[0])}


def curate(store, shortlist_id: str, request_id: str = 'curate') -> str:
    """A human successor of a generated shortlist (status ``draft``, actor ``human``) with its first selection; returns its ID."""
    from smi_campaigns import Selection
    original = store.read_shortlist(shortlist_id, HUMAN)
    first = original['selected'][0]
    return store.save_shortlist(original['comparison_id'], (Selection(first['candidate_id'], 'Investigate this account.', (), ()),), HUMAN,
                                confirmed=False, expected_version=original['current_shortlist_version'], request_id=request_id,
                                source_shortlist_id=shortlist_id)['shortlist_id']


class Statements:
    """Record the text of each SQL statement that psycopg sends while installed (the E15 and E149 statement log)."""

    def __init__(self, monkeypatch):
        import psycopg
        self.texts: list[str] = []
        original = psycopg.Cursor.execute

        def execute(cursor, query, *args, **options):
            self.texts.append(query.as_string(cursor.connection) if hasattr(query, 'as_string') else str(query))
            return original(cursor, query, *args, **options)
        monkeypatch.setattr(psycopg.Cursor, 'execute', execute)

    def writes(self) -> list[str]:
        return [text for text in self.texts if text.lstrip().split(None, 1)[0].upper() in {'INSERT', 'UPDATE', 'DELETE'}]


def reviews(stack, **options) -> OperationalReviews:
    owner = OperationalReviews(stack[0], **options)
    owner.migrate()
    return owner


def planning(stack) -> CampaignPlanning:
    return CampaignPlanning(stack[0])


class P1:
    """One application with its P1 routes."""

    def __init__(self, db, *, actor_id: str = 'local-marketer', **options):
        self.db = db
        self.app = ReviewApp(db, actor_id, **options)

    def send(self, method: str, path: str, raw: bytes = b'', csrf=None) -> tuple[int, dict]:
        tokens = (self.app.csrf,) if csrf is None else csrf
        response = self.app.api.handle(method, '/api/v1' + path, body=raw, csrf_tokens=tokens)
        return response.status, json.loads(response.body)

    def get(self, path: str) -> tuple[int, dict]:
        return self.send('GET', path)

    def post(self, path: str, document, csrf=None) -> tuple[int, dict]:
        raw = document if isinstance(document, bytes) else json.dumps(document, ensure_ascii=False).encode()
        return self.send('POST', path, raw, csrf)

    def page(self, path: str, method: str = 'GET', form: dict | None = None) -> tuple[int, str]:
        response = self.app.handle(method, path, form)
        return response.status, response.body.decode()


def plan_document(**changes) -> dict:
    """A valid LC1 ``plan`` with every one of the 12 fields."""
    plan = {'objective': 'Measure sales of the hero cushion', 'outcome_definition': 'Orders matched to the campaign window',
            'product_ids': [], 'gaps': ['Order export access is not verified.'], 'intended_source': None, 'source_owner': None,
            'listing': None, 'currency': None, 'period': None, 'baseline': None, 'matching_approach': None, 'attribution_assumptions': None}
    plan.update(changes)
    return plan


def plan_body(brief_id: str, shortlist_id: str, *, head: int = 0, request_id: str | None = None, **changes) -> dict:
    return {'request_id': request_id or str(uuid.uuid4()), 'expected_head': head,
            'payload': {'brief_id': brief_id, 'shortlist_id': shortlist_id, 'plan': plan_document(**changes)}}


def note_body(shortlist_id: str, text: str = 'Human note', *, head: int = 0, request_id: str | None = None, support_ids=()) -> dict:
    return {'request_id': request_id or str(uuid.uuid4()), 'expected_head': head,
            'payload': {'shortlist_id': shortlist_id, 'text': text, 'support_ids': list(support_ids)}}


def packet_body(result_id: str, kind: str = 'recommendation', *, request_id: str | None = None) -> dict:
    return {'request_id': request_id or str(uuid.uuid4()), 'payload': {'result_kind': kind, 'result_id': result_id}}


def reason(envelope: dict):
    return envelope.get('error', {}).get('reason', 'absent')


def counts(db) -> dict[str, int]:
    """The row count of each table that a P1 command can write."""
    tables = ('measurement_plan_revisions', 'decision_note_revisions', 'decision_note_support', 'operational_review_packets',
              'operational_review_records')
    with db.connect() as connection:
        return {table: connection.execute(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(table))).fetchone()['n']
                for table in tables}


def revoke(db, observation_id: str, **change) -> None:
    """Change the stored source policy of one observation (the test seam of the planning and campaign tests)."""
    from psycopg.types.json import Jsonb
    with db.connect() as connection:
        policy = connection.execute('SELECT policy FROM source_observations WHERE id=%s', (observation_id,)).fetchone()['policy']
        connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb({**policy, **change}), observation_id))


def render(view: str, identifier: str | None, routes: dict, locale: str = 'en', actions: list | None = None) -> dict:
    """One P1 view rendered by the real client module from real response bodies (``tests/client/learning-render.mjs``)."""
    process = subprocess.run([NODE, 'tests/client/learning-render.mjs'], cwd=ROOT, capture_output=True, text=True, timeout=120,
                             input=json.dumps({'view': view, 'id': identifier, 'locale': locale, 'routes': routes, 'actions': actions or []},
                                              ensure_ascii=False))
    assert process.returncode == 0, process.stderr[-2000:]
    return json.loads(process.stdout)


__all__ = ['AUTOMATION', 'HUMAN', 'MARKER', 'P1', 'Statements', 'UNREADABLE_TIMES', 'build', 'counts', 'curate', 'current', 'note_body', 'packet_body', 'plan_body', 'plan_document',
           'planning', 'publish_posts', 'reason', 'recommend', 'render', 'reviews', 'revoke']
