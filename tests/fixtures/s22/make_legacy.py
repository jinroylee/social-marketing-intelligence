"""Write the legacy monitoring page fixtures of S22 AC15 (rows E91 and E93) from real owner rows, at the S22 base commit.

The S22 base is ``1ca76ac785fa34728de4768471ac0b3a241f5586`` (``BASE`` below). Run this script in a checkout of that commit,
with the test database wrapper:

``git worktree add --detach <path> 1ca76ac785fa34728de4768471ac0b3a241f5586``, copy this file to
``<path>/tests/fixtures/s22/``, then in ``<path>``: ``uv run --locked pytest -q tests/fixtures/s22/make_legacy.py``.
pytest collects this file only when the command names it. The script refuses to run at another commit.

It renders the five retired English pages (the window page, the volume and the controversy alert pages, the saved
investigation page and the promotion result page), the refused form pages and the error pages through the real
``ReviewApp`` of the base. The form POSTs are the base form routes. The other rows come from the real producers only.
It writes ``legacy-<state>.html`` for the 21 states of the parity map of the contract, ``legacy-statuses.json`` (the
HTTP status and the request of each state) and ``MANIFEST.sha256``. The first line of each page is an HTML comment that
names the base commit (row E93). The CSRF token of each page is replaced by ``CSRF``. After the removal of the four view
modules the script cannot render the pages again; the committed files are the record.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import uuid
from datetime import timedelta
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, MetricCandidate, NormalizedBatch, ObservationDraft, RunLimits, SourcePolicy, SourceReference
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications, KnowledgeStore
from smi_monitoring.alerts import VolumeThreshold
from smi_review import ReviewApp

from decisions_support import CATALOG_K, publish_post, register_catalog
from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import M1, live_topic
from support.clock import BASE as CLOCK_BASE
from test_knowledge_queries import publish_account
from test_monitoring_promotion import POLICY, prepared
from test_publications import HUMAN, WORKER
from test_recent_monitoring import OPERATOR, READER, no_external_io as recent_no_external_io
from test_s19_live_volume import review_app

no_external_io = recent_no_external_io
HERE = Path(__file__).parent
ROOT = HERE.parents[2]
BASE = '1ca76ac785fa34728de4768471ac0b3a241f5586'
STATES = ('window-operator', 'window-reader', 'window-lost', 'window-refused', 'volume-alert', 'volume-alert-lost', 'volume-refused',
          'controversy-alert', 'controversy-refused', 'investigation-empty', 'investigation-populated', 'investigation-synthetic',
          'investigation-withheld', 'investigation-controversy', 'promotion-published', 'promotion-partial', 'promotion-unavailable',
          'window-empty', 'not-found', 'synthetic-excluded', 'database')


def at_base() -> None:
    head = subprocess.run([shutil.which('git') or 'git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    assert head == BASE, f'the legacy pages are rendered at the S22 base {BASE}, not at {head}'


class Pages:
    """Write each rendered page and its status; the statuses and the manifest hold the pages of each run of this file."""

    def __init__(self):
        path = HERE / 'legacy-statuses.json'
        self.statuses = json.loads(path.read_text()) if path.exists() else {}

    def keep(self, state: str, app: ReviewApp, method: str, path: str, fields: dict | None = None, *, status: int = 200) -> str:
        assert state in STATES, state
        response = app.handle(method, path, None if fields is None else {'csrf': [app.csrf], **{k: v if isinstance(v, list) else [v] for k, v in fields.items()}})
        if response.status == 303 and method == 'POST':
            return response.location
        body = response.body.decode() if isinstance(response.body, bytes) else response.body
        assert response.status == status, (state, response.status, body[-800:])
        page = f'<!-- S22 legacy page rendered by ReviewApp at {BASE}; the CSRF token is replaced by CSRF -->\n' + body.replace(app.csrf, 'CSRF')
        (HERE / f'legacy-{state}.html').write_text(page, encoding='utf-8')
        self.statuses[state] = {'status': response.status, 'request': f'{method} {path}'}
        return body

    def post(self, app: ReviewApp, path: str, fields: dict) -> str:
        response = app.handle('POST', path, {'csrf': [app.csrf], **{k: v if isinstance(v, list) else [v] for k, v in fields.items()}})
        assert response.status == 303, (path, response.status, response.body[-800:])
        return response.location

    def save(self) -> None:
        (HERE / 'legacy-statuses.json').write_text(json.dumps(dict(sorted(self.statuses.items())), indent=1) + '\n', encoding='utf-8')
        names = sorted(path.name for path in HERE.glob('legacy-*'))
        lines = [f'{hashlib.sha256((HERE / name).read_bytes()).hexdigest()}  {name}' for name in names]
        (HERE / 'MANIFEST.sha256').write_text(f'# rendered at {BASE}\n' + '\n'.join(lines) + '\n', encoding='utf-8')


def test_window_and_promotion_pages(stack, tmp_path, monkeypatch):
    """W, R and X: a window of four captures at the verification clock (one withdrawn, one with unknown times), its promotions."""
    at_base()
    now = CLOCK_BASE.replace(minute=0, second=0, microsecond=0)

    def record(native: str, **changes) -> dict:
        return {'capture_id': f'capture-{native}', 'native_id': native, 'text': f'A cushion <sample> {native}',
                'published_at': (now - timedelta(minutes=90)).isoformat(), 'captured_at': (now - timedelta(hours=1)).isoformat(),
                'metric_measured_at': (now - timedelta(hours=1, minutes=5)).isoformat(), 'metrics': {'like_count': 4, 'repost_count': 2}, **changes}

    recent, _, window = prepared(stack, tmp_path, records=[record('11'), record('12'), record('13'),
                                                           record('14', captured_at=None, metric_measured_at=None, metrics={})])
    window_id = window['window_id']
    ids = {item['native_id']: item['observation_id'] for item in window['observations']}
    empty = tmp_path / 'empty.json'
    empty.write_text(json.dumps({'coverage': 'complete', 'records': []}))
    from smi_monitoring.recent import OfflineXRoute
    recent.route = OfflineXRoute(empty)
    empty_id = recent.poll('cushion', (now - timedelta(hours=1)).isoformat(), OPERATOR)['window_id']
    recent.withdraw('13', OPERATOR)
    operator = ReviewApp(stack[0], OPERATOR.actor_id, monitoring_operator=True, monitoring_clock=recent.clock)
    reader = ReviewApp(stack[0], READER.actor_id, monitoring_operator=False, monitoring_clock=recent.clock)
    pages = Pages()
    path = '/monitoring/windows/' + window_id
    pages.keep('window-operator', operator, 'GET', path)
    pages.keep('window-reader', reader, 'GET', path)
    published = pages.post(operator, path + '/promote', {'request_id': 'kept-request', 'selected': [ids['11'], ids['14']]})
    pages.keep('promotion-published', operator, 'GET', published)
    pages.keep('window-refused', operator, 'POST', path + '/promote', {'request_id': 'kept-request', 'selected': [ids['11']]}, status=409)
    partial = pages.post(operator, path + '/promote', {'request_id': 'partial', 'selected': [ids['11'], ids['12'], str(uuid.UUID(int=21)), ids['13']]})
    pages.keep('promotion-partial', operator, 'GET', partial)
    unavailable = pages.post(operator, path + '/promote', {'request_id': 'unavailable', 'selected': [str(uuid.UUID(int=22)), ids['13']]})
    pages.keep('promotion-unavailable', operator, 'GET', unavailable)
    pages.keep('window-empty', operator, 'GET', '/monitoring/windows/' + empty_id)
    pages.keep('not-found', operator, 'GET', '/monitoring/windows/' + str(uuid.UUID(int=23)), status=404)

    def unavailable_database(*args, **kwargs):
        raise psycopg.OperationalError('the local database is not available (simulated)')

    with monkeypatch.context() as patch:
        patch.setattr(operator.recent, 'read_window', unavailable_database)
        pages.keep('database', operator, 'GET', path, status=503)
    recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
    pages.keep('window-lost', operator, 'GET', path)
    pages.save()


def metric_account(stack) -> str:
    """Publish one account with an observed handle, one metric with no time and a source reference that is not http."""
    db, evidence, _, _ = stack
    run_id = evidence.start_run(Path('cushion-metrics.json'), 'cushion-metrics', 'offline-test', RunLimits())
    observation = evidence.save(run_id, 0, ObservationDraft(
        'cushion-metrics', 'offline-test', 'simulated-source', 'v1', SourceReference('local-fixture:cushion-metrics'),
        b'{}', 'application/json', None, None, SourcePolicy('local-test', True, True, True), False, {'scope': 'one_account'}), {'index': 1}, complete=True)
    key = ExternalKey('test', 'public', 'account', 'cushion-metrics')
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((key,), (FieldCandidate(key, 'handle', 'observed', 'cushion-metrics', '$.handle'),), (
        MetricCandidate(key, 'test.followers.v1', 'followers', 17, '17', 'exact', 'count', None, '$.followers'),)), 'offline-test:v1')
    evidence.finish(run_id, 'completed')
    KnowledgePublications(db).publish(IngestedEvidence(db).select_run(run_id, HUMAN), WORKER, request_id='cushion-metrics')
    return observation.id


def withdraw_claims(db, post: dict) -> None:
    """The knowledge owner withdraws the claims of the post; the post keeps its source permission.

    The stored source policy of the post is written two times, as the installed policy tests do: a read of the claims
    while the source denies retention purges them, and a purged claim stays withdrawn after the permission returns.
    """
    with db.connect() as connection:
        policy = connection.execute('SELECT policy FROM source_observations WHERE id=%s', (post['observation_id'],)).fetchone()['policy']
        connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb({**policy, 'can_retain': False}), post['observation_id']))
    KnowledgeStore(db).read_interpretations(tuple(post['interpretation_ids']), HUMAN)
    with db.connect() as connection:
        connection.execute('UPDATE source_observations SET policy=%s WHERE id=%s', (Jsonb(policy), post['observation_id']))


def test_alert_and_investigation_pages(stack, tmp_path):
    """A, C, F, I and X: one saturated live-page window pair, its volume and controversy alerts, existing KB and investigations."""
    at_base()
    recent = live_topic(stack, tmp_path)
    m1 = M1(recent)
    baseline = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2))
    detection = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100), pagination_remaining=True)
    volume = '/monitoring/alerts/' + m1.assess(detection, baseline)['alert_id']
    controversy = '/monitoring/semantic-alerts/' + m1.judge(detection)['alert_id']
    app = review_app(stack, recent, monitoring_operator=True, monitoring_threshold=VolumeThreshold(1, 3, 3))
    pages = Pages()
    pages.keep('investigation-empty', app, 'GET', pages.post(app, volume + '/investigations', {'request_id': 'empty'}))
    pages.keep('volume-alert', app, 'GET', volume)
    pages.keep('controversy-alert', app, 'GET', controversy)
    KnowledgePublications(stack[0]).migrate()
    register_catalog(stack[0], CATALOG_K)
    post = publish_post(stack, 'cushion-routine', 'cushion-routine-creator', 'cushion Orbelle Lumen Serum routine', captured_days=2, published_days=5)
    metrics = metric_account(stack)
    _, account = publish_account(stack, 'cushion-context', native_id='cushion-context')
    pages.keep('investigation-populated', app, 'GET', pages.post(app, volume + '/investigations', {'request_id': 'populated'}))
    pages.keep('investigation-controversy', app, 'GET', pages.post(app, controversy + '/investigations', {'request_id': 'controversy'}))
    withheld = pages.post(app, controversy + '/investigations', {'request_id': 'withheld'})
    publish_post(stack, 'cushion-synthetic', 'cushion-synthetic-creator', 'cushion synthetic routine', captured_days=2, published_days=5, synthetic=True)
    synthetic = pages.post(app, volume + '/investigations', {'request_id': 'synthetic', 'include_synthetic': 'yes'})
    assert synthetic.endswith('?include_synthetic=yes')
    pages.keep('investigation-synthetic', app, 'GET', synthetic)
    pages.keep('synthetic-excluded', app, 'GET', synthetic.split('?')[0], status=422)
    pages.keep('volume-refused', app, 'POST', volume + '/investigations', {'request_id': 'populated', 'include_synthetic': 'yes'}, status=409)
    # Lost support: one capture of the alert window is withdrawn, the account derivation is superseded, the metric
    # account is revoked and the claims of the post are withdrawn while the post keeps its permission.
    recent.withdraw('100', OPERATOR)
    key = ExternalKey('test', 'public', 'account', 'cushion-context')
    CanonicalWriter(stack[0]).apply(account.id, NormalizedBatch((key,), (FieldCandidate(key, 'handle', 'observed', 'cushion-corrected', '$.handle'),), ()),
                                    'corrected:v2')
    stack[1].revoke(metrics)
    withdraw_claims(stack[0], post)
    pages.keep('investigation-withheld', app, 'GET', withheld)
    pages.keep('volume-alert-lost', app, 'GET', volume)
    pages.keep('controversy-refused', app, 'POST', controversy + '/investigations', {'request_id': 'lost'}, status=422)
    pages.save()
