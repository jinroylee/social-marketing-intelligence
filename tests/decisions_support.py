"""Shared S12 test fixtures: F12 and its variants built by the real producers, the API client and the test seams.

Every campaign, publication and interpretation row comes from a public owner
operation (row E46): ``EvidenceStore`` and ``CanonicalWriter.apply`` ingest each post,
``KnowledgeStore.prepare_support`` (the S06 caption interpretation) interprets it, and
``KnowledgePublications.publish`` publishes it with its supported interpretation IDs.
Campaign records come from the S12 routes. Discovery tasks run through
``OfflineTaskWorker`` over the simulated ``offline-keyword-json`` route.
"""

from __future__ import annotations

import copy
import hashlib
import json
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from psycopg import sql as psql

from smi_campaigns import CampaignStore
from smi_ingestion.db import Database
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch, ObservationDraft, RunLimits, SourcePolicy, SourceReference
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import Catalog, KnowledgePublications, KnowledgeStore
from smi_review import ReviewApp
from smi_review.preferences import LocalePreferences
from smi_tasks import AcquisitionTasks, OfflineRoute, OfflineTaskWorker
from support.clock import BASE
from test_client_foundation import exchange
from test_review import running

HUMAN = ActorContext('local', 'local-marketer', 'human')
SERVER_AUTOMATION = ActorContext('local', 'local-rule-preparation', 'automation')
PUBLISHER = ActorContext('local', 'f12-publisher', 'automation')
TASK_WORKER = ActorContext('local', 'offline-task-worker', 'automation')

F12_CATALOG_ID = 'k-f12'
BRAND_B1, BRAND_B2, PRODUCT_P1, PRODUCT_P2, TOPIC_T1 = 'b1-orbelle', 'b2-quintara', 'p1-lumen-serum', 'p2-velvet-balm', 't1-glow-routine'
CATALOG_K = {'catalog_id': F12_CATALOG_ID, 'version': 'v1',
             'brands': [{'id': BRAND_B1, 'name': 'Orbelle', 'aliases': ['Orbelle']}, {'id': BRAND_B2, 'name': 'Quintara', 'aliases': ['Quintara']}],
             'products': [{'id': PRODUCT_P1, 'brand_id': BRAND_B1, 'name': 'Lumen Serum', 'specificity': 'family', 'aliases': ['Lumen Serum']},
                          {'id': PRODUCT_P2, 'brand_id': BRAND_B1, 'name': 'Velvet Balm', 'specificity': 'family', 'aliases': ['Velvet Balm']}],
             'topics': [{'id': TOPIC_T1, 'name': 'Glow routine', 'aliases': ['glowroutine']}]}
# Fixture accounts: (native ID, caption, capture age in days or None for unknown, publication age in days, has a handle).
ACCOUNTS = {'a1': ('a1-creator', 'Orbelle skincare daily routine', 2, 5, True),
            'a2': ('a2-creator', 'Orbelle skincare first look', 3, 6, False),
            'a3': ('a3-creator', 'Orbelle skincare archive', None, 60, True),
            'a4': ('a4-creator', 'Quintara skincare launch', 40, 45, True)}
A5 = ('a5-creator', 'Orbelle skincare new drop', 1, 4, True)
DISCOVERED = 'creator-1'
UNREADABLE_DEPTH_TABLES = ()


def criterion(identifier: str, label: str, kind: str, value: str | None, *, required: bool = False,
              unknown_handling: str = 'acknowledge') -> dict[str, Any]:
    return {'id': identifier, 'label': label, 'kind': kind, 'value': value, 'required': required, 'operator': 'include',
            'unknown_handling': unknown_handling}


def w1(platform: str = 'instagram', **changes) -> dict[str, Any]:
    """Brief W1 of fixture F12 as a JSON brief document."""
    return {'catalog_id': F12_CATALOG_ID, 'brand_id': BRAND_B1, 'product_ids': [PRODUCT_P1], 'objective': 'Orbelle skincare', 'target_market': 'KR',
            'platforms': [platform],
            'criteria': [criterion('c-brand', 'Brand mention', 'brand_mention', BRAND_B1, required=True),
                         criterion('c-product', 'Product mention', 'product_mention', PRODUCT_P1),
                         criterion('c-fee', 'Fee', 'fee', None)], **changes}


def migrate(db) -> None:
    """Install every owner schema that ``ReviewApp`` and the task worker use."""
    KnowledgePublications(db).migrate()
    CampaignStore(db).migrate()
    AcquisitionTasks(db).migrate()
    LocalePreferences(db).migrate()


def register_catalog(db, document: dict[str, Any]) -> None:
    KnowledgeStore(db).register_catalog(Catalog.from_document(copy.deepcopy(document)), HUMAN)


def policy() -> SourcePolicy:
    """Every F12 policy: process, retain and display allowed; expiry one hour after the current time."""
    return SourcePolicy('f12', True, True, True, expires_at=datetime.now(UTC) + timedelta(hours=1))


def publish_post(stack, label: str, native_id: str, caption: str, *, captured_days: int | None, published_days: int,
                 handle: bool = True, platform: str = 'instagram', namespace: str = 'public', synthetic: bool = False,
                 catalog_id: str = F12_CATALOG_ID) -> dict[str, Any]:
    """Ingest one post of one account, interpret its caption (S06) and publish it with its supported claims.

    Returns ``{observation_id, publication_id, interpretation_ids}`` (supported claims only).
    """
    db, evidence, _, _ = stack
    captured = BASE - timedelta(days=captured_days) if captured_days is not None else None
    run_id = evidence.start_run(Path(f'{label}.json'), 'f12-' + label, 'offline-test', RunLimits())
    observation = evidence.save(run_id, 0, ObservationDraft(
        f'{label}-post', 'offline-test', 'simulated-source', 'v1', SourceReference(f'https://example.test/post/{label}'),
        b'{}', 'application/json', captured, None, policy(), synthetic, {'scope': 'one_post'}), {'index': 1}, complete=True)
    account = ExternalKey(platform, namespace, 'account', native_id)
    post = ExternalKey(platform, namespace, 'content', f'{label}-post')
    published = (BASE - timedelta(days=published_days)).isoformat()
    fields = [FieldCandidate(post, 'author_account', 'observed', {'platform': platform, 'namespace': namespace, 'kind': 'account',
                                                                  'native_id': native_id}, '$.author'),
              FieldCandidate(post, 'caption', 'observed', caption, '$.caption'),
              FieldCandidate(post, 'published_at', 'observed', published, '$.published_at')]
    if handle:
        fields.append(FieldCandidate(account, 'handle', 'observed', native_id, '$.handle'))
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((account, post), tuple(fields), ()), 'f12:v1')
    evidence.finish(run_id, 'completed')
    support = IngestedEvidence(db).select_run(run_id, HUMAN, include_synthetic=synthetic)
    knowledge = KnowledgeStore(db)
    prepared = knowledge.prepare_support(support, (catalog_id,), PUBLISHER, request_id='f12:' + label, include_synthetic=synthetic)
    claims = knowledge.read_interpretations(tuple(prepared['interpretation_ids']), HUMAN, include_synthetic=synthetic)
    supported = tuple(c['id'] for c in claims if c['state'] == 'supported')
    publication = KnowledgePublications(db).publish(support, PUBLISHER, request_id='f12:' + label, interpretation_ids=supported,
                                                    include_synthetic=synthetic)
    return {'observation_id': observation.id, 'publication_id': publication['publication_id'], 'interpretation_ids': list(supported),
            'claims': {(c['predicate'], json.dumps(c['value'], sort_keys=True)) for c in claims if c['state'] == 'supported'}}


@dataclass
class F12:
    """One built fixture: its database, evidence root, platform, optional discovery route and the literal account table."""

    stack: Any
    tmp_path: Path
    platform: str
    route: OfflineRoute | None
    posts: dict[str, dict] = field(default_factory=dict)

    @property
    def db(self):
        return self.stack[0]

    @property
    def evidence(self):
        return self.stack[1]

    def brief(self, **changes) -> dict[str, Any]:
        return w1(self.platform, **changes)


def discovery_route(tmp_path: Path, records: list[dict] | None = None) -> OfflineRoute:
    """The F12-tiktok route: ``offline-keyword-json`` with process and retain allowed, over one simulated response."""
    response = tmp_path / 'discovery-response.json'
    response.write_text(json.dumps({'records': records if records is not None else [discovered_record()]}))
    manifest = tmp_path / 'discovery-manifest.json'
    manifest.write_text(json.dumps({
        'adapter': 'offline-keyword-json', 'provider_id': 'offline-synthetic', 'format_version': 'v1', 'synthetic': True,
        'captured_at': (BASE - timedelta(days=1)).isoformat(),
        'policy': {'context_id': 'offline', 'can_process': True, 'can_retain': True, 'can_display': True},
        'response_path': response.name, 'response_sha256': hashlib.sha256(response.read_bytes()).hexdigest()}))
    return OfflineRoute(manifest)


def discovered_record(native_id: str = 'discovered-post', caption: str = 'Orbelle Lumen Serum skincare') -> dict[str, Any]:
    """One simulated source record of the synthetic account ``creator-1`` that matches the W1 discovery query."""
    return {'account': {'id': DISCOVERED},
            'video': {'id': native_id, 'author_id': DISCOVERED, 'caption': caption,
                      'published_at': (BASE - timedelta(days=2)).isoformat().replace('+00:00', 'Z')},
            'subjects': ['product:' + PRODUCT_P1], 'captured_at': (BASE - timedelta(days=1)).isoformat().replace('+00:00', 'Z'),
            'reference': f'synthetic://video/{native_id}'}


def build_f12(stack, tmp_path: Path, *, platform: str = 'instagram', sufficient: bool = False, large: int = 0,
              route: bool | None = None) -> F12:
    """Build F12 (``instagram``), F12-tiktok (``platform='tiktok'``), F12-sufficient and F12-large.

    ``large`` adds that many newer publications of other accounts that match W1 by the
    literal term ``skincare`` and have no supported ``brand_mention`` of B1.
    """
    db = stack[0]
    migrate(db)
    register_catalog(db, CATALOG_K)
    fixture = F12(stack, tmp_path, platform, discovery_route(tmp_path) if (route if route is not None else platform == 'tiktok') else None)
    accounts = dict(ACCOUNTS, **({'a5': A5} if sufficient else {}))
    for label, (native_id, caption, captured, published, handle) in accounts.items():
        fixture.posts[label] = publish_post(stack, label, native_id, caption, captured_days=captured, published_days=published,
                                            handle=handle, platform=platform)
    for index in range(large):
        publish_post(stack, f'large-{index}', f'large-creator-{index}', f'Daily skincare note {index}', captured_days=1,
                     published_days=1, platform=platform)
    return fixture


def fixture_ids(fixture: F12) -> dict[str, str]:
    """Literal fixture identities: native IDs per account label and observation IDs (``a1.observation``)."""
    ids = {label: values[0] for label, values in {**ACCOUNTS, 'a5': A5}.items()}
    ids.update({f'{label}.observation': post['observation_id'] for label, post in fixture.posts.items()})
    return ids


# --- Server, client and restart -------------------------------------------------------------------------------------

def make_app(fixture: F12, *, offline_route=None, **options) -> ReviewApp:
    """Build ``ReviewApp`` on the fixture database; F12-tiktok passes its discovery route unless ``offline_route`` is given."""
    route = offline_route if offline_route is not None else fixture.route
    return ReviewApp(fixture.db, offline_route=route, display_max_age_seconds=30, revalidation_interval_seconds=15, **options)


def restart(app: ReviewApp, fixture: F12, **options) -> ReviewApp:
    """A new server process on the same database: a new application, a new CSRF token, the same route configuration."""
    return make_app(fixture, offline_route=app.tasks.route, **options)


class Api:
    """In-process ``/api/v1`` client: commands carry the app CSRF token; results are ``(status, body)``."""

    def __init__(self, app: ReviewApp):
        self.app = app

    def get(self, path: str) -> tuple[int, dict]:
        response = self.app.api.handle('GET', '/api/v1' + path)
        return response.status, json.loads(response.body)

    def post(self, path: str, document: Any = None, *, raw: bytes | None = None, csrf: bool = True) -> tuple[int, dict]:
        body = raw if raw is not None else json.dumps(document, ensure_ascii=False).encode()
        response = self.app.api.handle('POST', '/api/v1' + path, body=body, csrf_tokens=(self.app.csrf,) if csrf else ())
        return response.status, json.loads(response.body)

    def command(self, path: str, *, target=None, expected_head=None, payload=None, request_id: str | None = None) -> tuple[int, dict]:
        return self.post(path, body(target=target, expected_head=expected_head, payload=payload, request_id=request_id))


class HttpApi(Api):
    """The same client over the loopback HTTP server (Host, Origin and length checks included)."""

    def __init__(self, app: ReviewApp, url: str):
        super().__init__(app)
        self.url = url

    def get(self, path: str) -> tuple[int, dict]:
        status, _, raw = exchange(self.url, 'GET', '/api/v1' + path)
        return status, json.loads(raw)

    def post(self, path: str, document: Any = None, *, raw: bytes | None = None, csrf: bool = True,
             headers: dict | None = None) -> tuple[int, dict]:
        payload = raw if raw is not None else json.dumps(document, ensure_ascii=False).encode()
        status, _, response = exchange(self.url, 'POST', '/api/v1' + path, raw=payload,
                                       headers={**({'X-CSRF-Token': self.app.csrf} if csrf else {}), **(headers or {})})
        return status, json.loads(response)


@contextmanager
def served(app: ReviewApp):
    """Serve ``app`` on loopback and yield an ``HttpApi`` client."""
    with running(app) as url:
        yield HttpApi(app, url)


def api(app: ReviewApp) -> Api:
    return Api(app)


def body(*, target=None, expected_head=None, payload=None, request_id: str | None = None) -> dict[str, Any]:
    """One S12 command body with exactly the four envelope keys."""
    return {'request_id': request_id or str(uuid.uuid4()), 'target': target, 'expected_head': expected_head,
            'payload': {} if payload is None else payload}


def heads(brief_version: int, shortlist_version: int) -> dict[str, int]:
    return {'brief_version': brief_version, 'shortlist_version': shortlist_version}


def start(client: Api, brief: dict, **options) -> dict:
    """R1; returns the receipt and fails the test on another status."""
    status, result = client.command('/campaigns', payload={'brief': brief}, **options)
    assert status == 200, result
    return result['receipt']


def recommend(client: Api, campaign: dict, *, method: str = 'deterministic', brief_version: int = 1, shortlist_version: int = 0,
              interpretation_id=None, request_id: str | None = None) -> tuple[int, dict]:
    """R5 on the campaign's brief with the given heads."""
    return client.command(f"/campaigns/{campaign['campaign_id']}/recommendations", target=campaign['brief_id'],
                          expected_head=heads(brief_version, shortlist_version),
                          payload={'method': method, 'interpretation_id': interpretation_id}, request_id=request_id)


def run_discovery(fixture: F12, task_id: str) -> dict:
    """Run one admitted coverage task with the offline worker and simulated source input."""
    return OfflineTaskWorker(fixture.db, fixture.evidence.root).run_one(task_id, TASK_WORKER)


def completion_event(app: ReviewApp) -> dict:
    """The newest completion event that offers regeneration."""
    return next(e for e in app.inbox.list(HUMAN) if e['campaign_discovery'] and e['campaign_discovery']['regeneration_href'])


def completed_offer(app: ReviewApp, fixture: F12, client: Api, *, method: str = 'deterministic') -> dict:
    """F12-tiktok journey: R1, R5 (submitted), the coverage task completes; returns campaign, shortlist, task and event IDs."""
    campaign = start(client, fixture.brief())
    status, result = recommend(client, campaign, method=method)
    assert status == 200 and result['receipt']['disposition']['status'] == 'submitted', result
    completed = run_discovery(fixture, result['receipt']['disposition']['task_id'])
    assert completed['outcome'] in {'usable_update', 'partial_update'}, completed['outcome']
    return {**campaign, 'shortlist_id': result['receipt']['shortlist_id'], 'task_id': completed['task_id'],
            'event_id': completion_event(app)['event_id']}


# --- Test seams ------------------------------------------------------------------------------------------------------

class FaultyRoute(OfflineRoute):
    """The admission fault seam: ``snapshot()`` calls are counted over the server life (1-based).

    A call whose number is in ``fail_calls`` raises ``error``; every other call returns
    the wrapped F12-tiktok manifest.
    """

    def __init__(self, route: OfflineRoute, fail_calls, error: BaseException):
        object.__setattr__(self, 'manifest_path', route.manifest_path)
        for name in ('version', 'limits', 'discovery_policy', 'supplementation', 'selection'):
            object.__setattr__(self, name, getattr(route, name))
        object.__setattr__(self, 'fail_calls', frozenset(fail_calls))
        object.__setattr__(self, 'error', error)
        object.__setattr__(self, 'calls', [])

    def snapshot(self):
        self.calls.append(len(self.calls) + 1)
        if len(self.calls) in self.fail_calls:
            raise self.error
        return super().snapshot()


def deny_campaign_authority(app: ReviewApp):
    """The authority seam: remove every campaign automation; returns the previous authority to restore."""
    import dataclasses
    previous = app.tasks.authority
    app.tasks.authority = dataclasses.replace(previous, campaign_automations=frozenset())
    return previous


def automation_reviewer(app: ReviewApp) -> None:
    """The reviewer actor seam: the configured reviewer becomes an automation actor."""
    app.actor = ActorContext('local', 'local-marketer', 'automation')


# --- Database observation ---------------------------------------------------------------------------------------------

def tables(db) -> list[str]:
    with db.connect() as connection:
        schema = connection.execute('SELECT current_schema() AS s').fetchone()['s']
        rows = connection.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=%s AND table_type='BASE TABLE' "
                                  'ORDER BY table_name', (schema,)).fetchall()
    return [row['table_name'] for row in rows]


def snapshot(db) -> dict[str, str]:
    """A digest of every row of every table (row text in a stable order); equal digests mean byte-identical contents."""
    result = {}
    with db.connect() as connection:
        for table in tables(db):
            rows = connection.execute(psql.SQL('SELECT t::text AS row FROM {} t').format(psql.Identifier(table))).fetchall()
            result[table] = hashlib.sha256('\n'.join(sorted(r['row'] for r in rows)).encode()).hexdigest()
    return result


def counts(db) -> dict[str, int]:
    with db.connect() as connection:
        return {table: connection.execute(psql.SQL('SELECT count(*) AS n FROM {}').format(psql.Identifier(table))).fetchone()['n']
                for table in tables(db)}


def sql(db, statement: str | psql.Composable, parameters=()) -> list[dict]:
    with db.connect() as connection:
        cursor = connection.execute(statement, parameters)
        return cursor.fetchall() if cursor.description else []


# --- Worst brief K15 --------------------------------------------------------------------------------------------------

EMOJI = '😀'


def k15_catalog() -> dict[str, Any]:
    """Catalog K15: a 100-code-point brand ID and 50 distinct 100-code-point product IDs of that brand (4-byte characters)."""
    brand = EMOJI * 100
    products = [EMOJI * 98 + f'{index:02d}' for index in range(50)]
    return {'catalog_id': EMOJI * 100, 'version': 'v1', 'brands': [{'id': brand, 'name': 'K15 brand', 'aliases': ['K15 brand']}],
            'products': [{'id': p, 'brand_id': brand, 'name': f'K15 product {i}', 'specificity': 'family', 'aliases': [f'K15 product {i}']}
                         for i, p in enumerate(products)], 'topics': []}


def worst_brief() -> dict[str, Any]:
    """The worst valid brief of row E15: every AC8 bound at its maximum with 4-byte characters."""
    catalog = k15_catalog()
    return {'catalog_id': catalog['catalog_id'], 'brand_id': catalog['brands'][0]['id'], 'product_ids': [p['id'] for p in catalog['products']],
            'objective': EMOJI * 2_000, 'target_market': EMOJI * 2_000,
            'platforms': [EMOJI * 49 + str(index) for index in range(10)],
            'criteria': [{'id': EMOJI * 98 + f'{index:02d}', 'label': EMOJI * 500, 'kind': 'custom', 'value': EMOJI * 500,
                          'required': False, 'operator': 'include', 'unknown_handling': 'acknowledge'} for index in range(50)],
            'known_accounts': [{'platform': EMOJI * 100, 'namespace': EMOJI * 100, 'kind': 'account', 'native_id': EMOJI * 97 + f'{index:03d}'}
                               for index in range(100)],
            'context': {key: EMOJI * 2_000 for key in ('campaign_dates', 'budget', 'currency', 'audience_detail')},
            'original_input': EMOJI * 20_000}


class _Borrowed:
    """One unit of work on a held connection: commit or roll back on exit, never close."""

    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self.connection

    def __exit__(self, kind, value, traceback):
        if kind is None:
            self.connection.commit()
        else:
            self.connection.rollback()


class HeldDatabase(Database):
    """A ``Database`` that lends one held connection to each ``connect()``, for a long serial owner loop.

    A new connection per owner call would use up the local TCP ports for tens of thousands of calls.
    """

    def __init__(self, db):
        super().__init__(db.dsn, db.schema)
        self.held = Database.connect(self)

    def connect(self):
        return _Borrowed(self.held)

    def close(self) -> None:
        self.held.close()


def many_interpretations(app: ReviewApp, campaign: dict, count: int) -> None:
    """Record ``count`` blocked outcomes through ``CampaignStore.interpret_criteria`` (no model route), one after another."""
    db = HeldDatabase(app.campaigns.db)
    try:
        store = CampaignStore(db, app.campaigns.workspace_id)
        for _ in range(count):
            store.interpret_criteria(campaign['campaign_id'], campaign['brief_id'], app.actor, expected_version=1,
                                     request_id=str(uuid.uuid4()))
    finally:
        db.close()


def model_options(db) -> dict[str, Any]:
    """Trusted ``ReviewApp`` options for the simulated ranking model: metered cost scope, route and a ranking transport."""
    from test_criteria_interpretation import configured
    from test_ranked_recommendations import RankingTransport
    store, _, _ = configured((CampaignStore(db),))
    return {'model_route': store.model_route, 'model_transport': RankingTransport(), 'model_credential': store.model_credential}


# --- Governed reads (R13, R14) ------------------------------------------------------------------------------------------

MIB = 1_048_576
UNREADABLE_VALUES = ['9' * 5_000, '-' + '9' * 5_000, '9' * 4_300, '-' + '9' * 4_300, '1' + '0' * 400, '-1' + '0' * 400, '1e400', '-1',
                     '9007199254740992', 'true', '"x"', '[' * 33 + ']' * 33, '[' * 10_000 + ']' * 10_000]


def compare(client: Api, campaign: dict, *, interpretation_id: str | None = None, brief_version: int = 1) -> str:
    """R4 on the campaign's brief; returns the comparison ID."""
    status, result = client.command(f"/campaigns/{campaign['campaign_id']}/comparisons", target=campaign['brief_id'],
                                    expected_head=brief_version, payload={'interpretation_id': interpretation_id})
    assert status == 200, result
    return result['receipt']['comparison_id']


def curate(client: Api, shortlist_id: str, selections: list[dict], *, shortlist_version: int) -> dict:
    """R6 with ``confirmed: true``; returns the receipt."""
    status, result = client.command(f'/shortlists/{shortlist_id}/curations', expected_head=shortlist_version,
                                    payload={'selections': selections, 'confirmed': True})
    assert status == 200, result
    return result['receipt']


def all_candidates(client: Api, comparison_id: str, *, limit: int = 23) -> list[dict]:
    """Every R13 candidate of one comparison, page by page."""
    items, cursor = [], None
    while True:
        status, page = client.get(f'/comparisons/{comparison_id}?limit={limit}' + (f'&cursor={cursor}' if cursor is not None else ''))
        assert status == 200, page
        items += page['data']['candidates']
        cursor = page['data']['next_cursor']
        if cursor is None:
            return items


def by_native(items: list[dict]) -> dict[str, dict]:
    """Index R13 candidates or R14 selected items by the native ID of their account key."""
    return {item['account_key']['native_id']: item for item in items}


def deny(db, observation_id: str, permission: str = 'can_display') -> None:
    """Withdraw one source permission of one observation through its stored policy (the S10 tamper path)."""
    sql(db, psql.SQL("UPDATE source_observations SET policy=jsonb_set(policy,{},'false') WHERE id=%s").format(
        psql.Literal('{' + permission + '}')), (observation_id,))


def interpretation_options(db, criteria: list[dict]) -> dict[str, Any]:
    """Trusted ``ReviewApp`` options for a simulated Responses interpretation that returns ``criteria``."""
    from test_criteria_interpretation import configured
    store, _, transport = configured((CampaignStore(db),))
    transport.output = {'criteria': criteria}
    return {'model_route': store.model_route, 'model_transport': transport, 'model_credential': store.model_credential}


C_TOPIC = {'id': 'c-topic', 'label': 'Glow routine topic', 'kind': 'topic_mention', 'value': TOPIC_T1, 'required': False,
           'operator': 'include', 'unknown_handling': 'acknowledge'}


def full_gaps(item: dict) -> list[str]:
    """The full unknown list of one R14 selected item: its ``gaps``, then ``criterion:<id>`` for each judgment with state ``unknown``."""
    return [*item['gaps'], *(f"criterion:{j['criterion_id']}" for j in item['rationale'] or () if j['state'] == 'unknown')]


def confirmable(item: dict, reason: str = 'Fits the brief') -> dict:
    """An R6 selection of one available R14 selected item that cites its support and acknowledges its gaps."""
    return {'candidate_id': item['candidate_id'], 'reason': reason, 'support_ids': item['support_ids'],
            'acknowledged_unknowns': full_gaps(item)}


def all_selected(client: Api, shortlist_id: str, *, limit: int = 23) -> list[dict]:
    """Every R14 selected item of one shortlist revision, page by page."""
    items, cursor = [], None
    while True:
        status, page = client.get(f'/shortlists/{shortlist_id}?limit={limit}' + (f'&cursor={cursor}' if cursor is not None else ''))
        assert status == 200, page
        items += page['data']['selected']
        cursor = page['data']['next_cursor']
        if cursor is None:
            return items
