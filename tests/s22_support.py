"""Shared builders of the S22 M2 tests: real alerts, KB support and the M2 routes over the real owners.

Each alert, window, capture, KB publication, investigation and promotion is made by its real
owner. A test that writes a damaged stored value says so beside the write. Nothing here makes a
network, provider or model call; `forbidden_ports` counts any such call.
"""

import json
import socket
import uuid
from contextlib import contextmanager

from psycopg import sql

from smi_ingestion.evidence import EvidenceStore
from smi_monitoring.context import AlertInvestigations
from smi_monitoring.promotion import MonitoringPromotion
from smi_review.api.contracts import PresentationSettings
from smi_review.api.router import ApiRouter
from smi_review.investigation_reads import InvestigationReads
from smi_review.monitoring_reads import MonitoringReads
from s20_support import UNREADABLE, set_stored
from test_quantitative_alerts import alerts, collect_pair
from test_recent_monitoring import OPERATOR, READER

__all__ = ['UNREADABLE', 'set_stored', 'OPERATOR', 'READER']
# The tables that a refused command must not change, and that a read must not change (E49, E51).
OWNER_TABLES = ('monitoring_alert_investigations', 'monitoring_promotions', 'monitoring_promoted_captures', 'knowledge_query_results',
                'knowledge_query_members', 'knowledge_publications', 'knowledge_publication_support', 'knowledge_publication_interpretations',
                'knowledge_assertions', 'source_observations', 'ingestion_runs', 'derivations', 'field_assertions', 'metric_observations',
                'source_observation_dependencies', 'recent_x_observations', 'monitoring_windows', 'monitoring_window_members', 'monitoring_topics',
                'monitoring_topic_revisions', 'monitoring_source_policies', 'monitoring_poll_activations', 'campaigns', 'acquisition_tasks')


def tables(db, names=OWNER_TABLES):
    """Return the text of every row of each installed table of `names`."""
    with db.connect() as connection:
        result = {}
        for table in names:
            if connection.execute('SELECT to_regclass(%s) AS t', (table,)).fetchone()['t'] is None:
                continue
            query = sql.SQL('SELECT t::text AS t FROM {} t ORDER BY 1').format(sql.Identifier(table))
            result[table] = [row['t'] for row in connection.execute(query).fetchall()]
    return result


def execute(db, statement, parameters=()):
    """Run one SQL statement of a test that writes a value; return the changed row count."""
    with db.connect() as connection:
        return connection.execute(statement, parameters).rowcount


def rows(db, statement, parameters=()):
    with db.connect() as connection:
        return connection.execute(statement, parameters).fetchall()


class M2:
    """The M2 routes (and the M1 routes, for MR5 and MR8) over real owners; `get` and `post` return `(status, body)`."""

    def __init__(self, recent, *, operator=True, actor=OPERATOR, max_age=30, volume=None, controversy=None):
        self.recent, self.db, self.operator, self.actor, self.max_age = recent, recent.db, operator, actor, max_age
        self.investigations = AlertInvestigations(recent)
        self.investigations.migrate()
        self.promotions = MonitoringPromotion(recent, EvidenceStore(recent.db, None))
        self.promotions.migrate()
        self.volume, self.controversy = volume or self.investigations.quantitative, controversy or self.investigations.semantic
        # The routes are built once, so that each owner schema exists before a test takes its first digest.
        from smi_monitoring import MonitoringStore
        from test_s19_live_windows import polling
        m2 = InvestigationReads(recent, self.investigations, self.promotions, lambda: actor, monitoring_operator=operator)
        m1 = MonitoringReads(recent, polling(recent), self.volume, self.controversy, MonitoringStore(self.db), lambda: actor, monitoring_operator=operator)
        self._routes = (*m2.routes(), *m1.routes())

    def routes(self):
        return self._routes

    def send(self, method, path, raw=b''):
        router = ApiRouter(actor=self.actor, csrf='t', routes=self.routes(), presentation=PresentationSettings(self.max_age, min(15, self.max_age)))
        response = router.handle(method, '/api/v1/monitoring' + path, body=raw, csrf_tokens=('t',))
        assert len(response.body) <= 1_048_576
        return response.status, json.loads(response.body)

    def get(self, path):
        status, body = self.send('GET', path)
        assert status == 200, body
        return body

    def data(self, path):
        return self.get(path)['data']

    def error(self, path):
        status, body = self.send('GET', path)
        return status, body['error']['reason']

    def post(self, path, payload, *, request_id=None, envelope=None):
        document = {'request_id': request_id or str(uuid.uuid4()), 'payload': payload, **(envelope or {})}
        return self.send('POST', path, json.dumps(document).encode())

    def receipt(self, path, payload, **options):
        status, body = self.post(path, payload, **options)
        assert status == 200, body
        assert body['data'] == body['receipt']
        return body['data']

    def refusal(self, path, payload, **options):
        """Return `(status, reason, retry kind)` of one refused command and prove that it changed no owner row (E51)."""
        before = tables(self.db)
        status, body = self.post(path, payload, **options)
        assert tables(self.db) == before
        return status, body['error']['reason'], body['error']['retry_kind']

    # The M2 addresses.

    def investigate(self, method, alert_id, synthetic=False, **options):
        return self.receipt(f'/alerts/{method}/{alert_id}/investigations', {'include_synthetic': synthetic}, **options)

    def promote(self, window_id, ids, **options):
        return self.receipt(f'/windows/{window_id}/promotions', {'observation_ids': list(ids)}, **options)

    def investigation(self, investigation_id, synthetic=None):
        return self.data(f'/alert-investigations/{investigation_id}' + (f'?synthetic={synthetic}' if synthetic else ''))

    def follow(self, path, name, limit):
        """Return the items of each page from the first page to a null cursor."""
        items, cursor = [], None
        for _ in range(200):
            data = self.data(path + f'?limit={limit}' + (f'&cursor={cursor}' if cursor else ''))
            items += data[name]
            cursor = data['next_cursor']
            if cursor is None:
                return items
        raise AssertionError('no last page')


def volume_case(stack, tmp_path, **options):
    """A volume alert of the standard pair (baseline 1 post, detection 4 posts); return `(m2, alert, baseline, detection)`."""
    recent, baseline, detection = collect_pair(stack, tmp_path)
    owner = alerts(recent)
    alert = owner.detect(detection, baseline, OPERATOR, request_id='volume')
    assert alert['alert_id'] is not None
    return M2(recent, volume=owner, **options), alert, baseline, detection


def controversy_case(stack, tmp_path, **options):
    """A controversy alert of one window of 3 captures; return `(m2, alert, window)`."""
    from test_semantic_alerts import collected, semantic
    recent, window = collected(stack, tmp_path)
    owner, _, model = semantic(recent)
    alert = owner.detect(window, OPERATOR, request_id='semantic')
    assert alert['alert_id'] is not None and len(model.calls) == 1
    model.on_call = lambda: (_ for _ in ()).throw(AssertionError('a read or command called the detection model'))
    return M2(recent, controversy=owner, **options), alert, window


def case(method, stack, tmp_path, **options):
    """`(m2, alert, window IDs in the order of the stored dependencies)` of one method."""
    if method == 'volume':
        m2, alert, baseline, detection = volume_case(stack, tmp_path, **options)
        return m2, alert, [baseline, detection]
    m2, alert, window = controversy_case(stack, tmp_path, **options)
    return m2, alert, [window]


def promotion_case(stack, tmp_path, **options):
    """A window of 2 promotable captures at the verification clock (`test_monitoring_promotion.prepared`); return `(m2, window)`."""
    from test_monitoring_promotion import prepared
    recent, _, window = prepared(stack, tmp_path, **{k: options.pop(k) for k in ('records', 'settings') if k in options})
    return M2(recent, **options), window


_CATALOG: list = []


def kb_post(stack, label, caption, **options):
    """Publish one post with its caption and its supported claims of the F12 catalog (`decisions_support.publish_post`)."""
    from decisions_support import CATALOG_K, publish_post, register_catalog
    from smi_knowledge import KnowledgePublications
    db = stack[0]
    KnowledgePublications(db).migrate()
    if (db.schema, 'catalog') not in _CATALOG:
        register_catalog(db, CATALOG_K)
        _CATALOG.append((db.schema, 'catalog'))
    return publish_post(stack, label, label + '-creator', caption, captured_days=options.pop('captured_days', 2),
                        published_days=options.pop('published_days', 5), **options)


def kb_account(stack, request_id, native_id='cushion-context', **options):
    """Publish one account whose native ID holds the topic wording (`test_knowledge_queries.publish_account`)."""
    from test_knowledge_queries import publish_account
    return publish_account(stack, request_id, native_id=native_id, **options)


@contextmanager
def forbidden_ports(monkeypatch):
    """Count each call of a source, transport or model port; the block must make none (E98)."""
    from smi_campaigns.responses.http import ResponsesHTTPTransport
    from smi_ingestion.adapters.bright_data import BrightDataTransport
    from smi_ingestion.adapters.tiktok_oembed import TikTokOEmbedTransport
    from smi_ingestion.adapters.tiktok_web import TikTokWebTransport
    counts = {'external': 0, 'model': 0, 'acquisition': 0}

    def fail(name):
        def forbidden(*args, **kwargs):
            counts[name] += 1
            raise AssertionError(name + ' port is forbidden')
        return forbidden

    connect = socket.socket.connect

    def local_only(sock, address):
        if isinstance(address, tuple) and address[0] not in {'127.0.0.1', 'localhost', '::1'}:
            return fail('external')()
        return connect(sock, address)

    monkeypatch.setattr(socket.socket, 'connect', local_only)
    monkeypatch.setattr(ResponsesHTTPTransport, 'create', fail('model'))
    for transport, method in ((BrightDataTransport, 'fetch'), (BrightDataTransport, 'fetch_profile_field'), (BrightDataTransport, 'fetch_detail'), (BrightDataTransport, 'progress'),
                              (BrightDataTransport, 'snapshot'), (TikTokOEmbedTransport, 'fetch'), (TikTokWebTransport, 'fetch')):
        monkeypatch.setattr(transport, method, fail('acquisition'))
    yield counts
    assert counts == {'external': 0, 'model': 0, 'acquisition': 0}


def kb_metric_account(stack, request_id, native_id):
    """Publish one account with a handle and one metric (`test_knowledge_queries` metric-only producer, with a handle)."""
    from datetime import UTC, datetime

    from smi_ingestion.canonical import CanonicalWriter
    from smi_ingestion.contracts import ExternalKey, FieldCandidate, MetricCandidate, NormalizedBatch
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications
    from test_publications import HUMAN, WORKER, ingest_account
    db = stack[0]
    run_id, observation = ingest_account(stack, native_id=native_id)
    key = ExternalKey('test', 'public', 'account', native_id)
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((key,), (FieldCandidate(key, 'handle', 'not_returned', None, '$.handle'),), (
        MetricCandidate(key, 'test.followers.v1', 'followers', 17, '17', 'exact', 'count', datetime(2026, 10, 1, tzinfo=UTC), '$.followers'),
    )), 'metrics:v2')
    publications = KnowledgePublications(db)
    publications.migrate()
    publication = publications.publish(IngestedEvidence(db).select_run(run_id, HUMAN), WORKER, request_id=request_id)
    return publication, observation


# The stored times of a KB member that the knowledge readers decode (S22-R1 C1). Each entry gives the table and the rows
# of one source observation (`%(observation)s`); `knowledge_query_results` names every saved result.
KB_TIMES = {
    'source_observations.captured_at': ('source_observations', 'captured_at', 'id=%(observation)s'),
    'source_observations.source_as_of': ('source_observations', 'source_as_of', 'id=%(observation)s'),
    'source_observations.ingested_at': ('source_observations', 'ingested_at', 'id=%(observation)s'),
    'derivations.created_at': ('derivations', 'created_at', 'observation_id=%(observation)s'),
    'knowledge_publications.published_at': ('knowledge_publications', 'published_at', 'TRUE'),
    'metric_observations.measured_at': ('metric_observations', 'measured_at', 'derivation_id IN (SELECT id FROM derivations WHERE observation_id=%(observation)s)'),
    'knowledge_query_results.queried_at': ('knowledge_query_results', 'queried_at', 'TRUE'),
}
UNREADABLE_TIMES = ('infinity', '9999-12-31T23:59:59-05:00')


def damage_time(db, name, observation, value):
    """Write one stored time that Python cannot hold into the rows of `KB_TIMES[name]`; return the function that repairs them.

    The owners wrote the rows; the test writes only this one value. At least one row must change.
    """
    from psycopg import sql
    table, column, where = KB_TIMES[name]
    selected = sql.SQL(where)
    kept = rows(db, sql.SQL('SELECT id, {}::text AS v FROM {} WHERE ').format(sql.Identifier(column), sql.Identifier(table)) + selected,
                {'observation': observation})
    assert kept, name
    update = sql.SQL('UPDATE {} SET {}=%(value)s::timestamptz WHERE ').format(sql.Identifier(table), sql.Identifier(column)) + selected
    execute(db, update, {'observation': observation, 'value': value})

    def repair():
        for row in kept:
            execute(db, sql.SQL('UPDATE {} SET {}=%s::timestamptz WHERE id=%s').format(sql.Identifier(table), sql.Identifier(column)), (row['v'], row['id']))
    return repair
