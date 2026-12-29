"""Existing-KB alert context through public persisted operations and HTTP."""

import pytest

from test_recent_monitoring import OPERATOR, READER, no_external_io as recent_no_external_io
from test_quantitative_alerts import alerts, collect_pair
from test_knowledge_queries import publish_account
from test_campaigns import campaigns as campaigns_fixture

from support.clock import BASE

pytestmark = pytest.mark.clock_sensitive


no_external_io = recent_no_external_io
campaigns = campaigns_fixture


@pytest.fixture(params=['quantitative', 'semantic'])
def alert_case(request, stack, tmp_path):
    if request.param == 'quantitative':
        recent, baseline, detection = collect_pair(stack, tmp_path)
        alert = alerts(recent).detect(detection, baseline, OPERATOR, request_id='volume')
    else:
        from test_semantic_alerts import collected, semantic
        recent, window = collected(stack, tmp_path)
        owner, _, model = semantic(recent)
        alert = owner.detect(window, OPERATOR, request_id='semantic')
        assert len(model.calls) == 1
        model.on_call = lambda: pytest.fail('Investigation called the detection model')
    return request.param, recent, alert


@pytest.fixture
def forbidden_transports(alert_case, monkeypatch):
    """Count forbidden calls at actual provider HTTP I/O seams after alert setup."""
    from smi_campaigns.responses.http import ResponsesHTTPTransport
    from smi_ingestion.adapters.bright_data import BrightDataTransport
    from smi_ingestion.adapters.tiktok_oembed import TikTokOEmbedTransport
    from smi_ingestion.adapters.tiktok_web import TikTokWebTransport
    import socket
    counts = {'external': 0, 'model': 0, 'acquisition': 0}

    def fail(name):
        def forbidden(*args, **kwargs):
            counts[name] += 1
            raise AssertionError(name + ' transport is forbidden during investigation')
        return forbidden

    connect = socket.socket.connect

    def local_only(sock, address):
        if isinstance(address, tuple) and address[0] not in {'127.0.0.1', 'localhost', '::1'}:
            return fail('external')()
        return connect(sock, address)

    monkeypatch.setattr(socket.socket, 'connect', local_only)
    monkeypatch.setattr(ResponsesHTTPTransport, 'create', fail('model'))
    for transport, method in ((BrightDataTransport, 'fetch'), (BrightDataTransport, 'fetch_profile_field'), (BrightDataTransport, 'fetch_detail'),
                              (BrightDataTransport, 'progress'), (BrightDataTransport, 'snapshot'),
                              (TikTokOEmbedTransport, 'fetch'), (TikTokWebTransport, 'fetch')):
        monkeypatch.setattr(transport, method, fail('acquisition'))
    yield counts
    assert counts == {'external': 0, 'model': 0, 'acquisition': 0}


def test_alert_context_pins_bounded_existing_kb_separately_from_recent_evidence(stack, tmp_path):
    from smi_monitoring.context import AlertInvestigations
    recent, baseline, detection = collect_pair(stack, tmp_path)
    alert = alerts(recent).detect(detection, baseline, OPERATOR, request_id='volume')
    publication, _ = publish_account(stack, 'old-context', native_id='cushion-context')
    owner = AlertInvestigations(recent)
    owner.migrate()
    saved = owner.investigate('quantitative', alert['alert_id'], READER, request_id='explain')
    assert saved['recent_evidence']['alert_id'] == alert['alert_id']
    assert saved['knowledge_context']['manifest'][0]['publication_id'] == publication['publication_id']
    assert saved['knowledge_context']['scope']['text'] == 'cushion'
    assert saved['knowledge_context']['scope']['limit'] == 20
    assert saved['knowledge_context']['members'][0]['captured_at'] == '2026-10-01T00:00:00+00:00'
    assert saved['explanation']['selected_context_members'] == 1
    assert 'causation' in saved['explanation']['uncertainty']
    assert 'entity equivalence' in saved['explanation']['uncertainty']
    assert saved['recent_dependencies'][1]['window_id'] == detection
    assert len(saved['recent_dependencies'][1]['observation_ids']) == 4
    publish_account(stack, 'later-context', native_id='cushion-later')
    reopened = AlertInvestigations(recent).read(saved['investigation_id'], READER)
    assert reopened['knowledge_context']['manifest'] == saved['knowledge_context']['manifest']
    assert reopened['explanation'] == saved['explanation']
    newer = owner.investigate('quantitative', alert['alert_id'], READER, request_id='new-investigation')
    assert len(newer['knowledge_context']['manifest']) == 2


def test_http_alert_opens_bounded_investigation_and_preserves_restart_and_errors(alert_case, forbidden_transports, stack, campaigns):
    import uuid
    from smi_monitoring.context import AlertInvestigations
    from smi_review import ReviewApp
    from decisions_support import HttpApi
    from s22_support import tables
    from test_review import request, running
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    publish_account(stack, 'context', native_id='cushion-<unsafe>')
    prefix = '/monitoring/alerts/' if kind == 'quantitative' else '/monitoring/semantic-alerts/'
    path = prefix + alert['alert_id']
    # S22 AC15: the alert address serves the shell; IR1 reads the alert and IC1 saves the investigation.
    action = f"/monitoring/alerts/{'volume' if kind == 'quantitative' else 'controversy'}/{alert['alert_id']}/investigations"
    request_id = str(uuid.uuid4())
    app = ReviewApp(stack[0], READER.actor_id, monitoring_clock=recent.clock)
    with running(app) as url:
        client = HttpApi(app, url)
        status, _, page = request(url, path=path)
        assert status == 200 and '<section data-monitoring ' in page
        status, offer = client.get(action)
        assert status == 200 and offer['allowed_actions'] == ['investigate_alert']
        before = tables(recent.db)
        for authority in ('actor_id', 'query', 'campaign_id', 'topic_key', 'enrichment', 'model', 'search_query'):
            status, body = client.post(action, {'request_id': request_id, 'payload': {'include_synthetic': False, authority: 'forged'}})
            # The shared router refuses an actor key before the parser, with reason null.
            assert (status, body['error']['reason']) == (400, None if authority == 'actor_id' else 'invalid_monitoring_request'), authority
        assert tables(recent.db) == before
        # The refused bodies did not take the request ID: the same ID saves the investigation, and its exact resend replays it.
        status, body = client.post(action, {'request_id': request_id, 'payload': {'include_synthetic': False}})
        assert status == 200 and body['data']['status'] == 'recorded', body
        saved = body['data']['investigation_id']
        status, retry = client.post(action, {'request_id': request_id, 'payload': {'include_synthetic': False}})
        assert status == 200 and retry['data'] == {**body['data'], 'status': 'duplicate'}
    restarted = ReviewApp(stack[0], READER.actor_id, monitoring_clock=recent.clock)
    with running(restarted) as url:
        status, _, page = request(url, path='/monitoring/alert-investigations/' + saved)
        assert status == 200 and '<section data-monitoring ' in page
        # The server page holds no source value, so neither the raw nor the escaped native ID.
        assert 'cushion-<unsafe>' not in page and 'cushion-&lt;unsafe&gt;' not in page
        status, body = HttpApi(restarted, url).get('/monitoring/alert-investigations/' + saved)
        assert status == 200
        record = body['data']
        # The three parts of the old page: the recent monitoring evidence, the existing KB context and the derived explanation.
        assert record['alert']['alert_id'] == alert['alert_id'] and record['recent_dependencies']
        assert record['knowledge']['member_count'] == 1 and record['explanation_state'] == 'shown'
        assert 'cushion-<unsafe>' in [item['native_id'] for item in record['knowledge']['assertions']]
        assert record['knowledge']['members'][0]['captured_at'].startswith('2026-10-01')
        assert record['alert']['recorded_at'].startswith('2026-10-28')
        # The literal context uncertainty (no causation, no entity equivalence) is the code of the catalog text.
        assert record['uncertainty'] == 'literal_context_only'
    from smi_tasks import AcquisitionTasks
    assert AcquisitionTasks(stack[0]).list(READER) == []
    assert campaigns[0].list_campaigns(READER) == []


def test_missing_context_is_an_exact_saved_gap_without_external_fallback(alert_case, forbidden_transports, stack):
    from smi_monitoring.context import AlertInvestigations
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    saved = owner.investigate(kind, alert['alert_id'], READER, request_id='missing')
    assert saved['knowledge_context']['manifest'] == []
    assert saved['gaps'] == ['existing_kb_context_missing']
    assert 'gap remains unresolved' in saved['explanation']['finding']
    publish_account(stack, 'new-context', native_id='cushion-new')
    assert owner.read(saved['investigation_id'], READER)['knowledge_context']['manifest'] == []
    assert owner.investigate(kind, alert['alert_id'], READER, request_id='missing')['explanation'] == saved['explanation']
    assert len(owner.investigate(kind, alert['alert_id'], READER, request_id='fresh')['knowledge_context']['manifest']) == 1


@pytest.mark.parametrize('permission', ['can_process', 'can_display', 'can_retain'])
def test_recent_dependency_loss_withholds_explanation_permanently_but_keeps_lineage(alert_case, forbidden_transports, stack, permission):
    from smi_monitoring.context import AlertInvestigations
    from test_recent_monitoring import POLICY
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    publish_account(stack, 'context', native_id='cushion-context')
    saved = owner.investigate(kind, alert['alert_id'], READER, request_id='saved')
    recent.set_policy({**POLICY, permission: False}, OPERATOR, expected_version=1)
    denied = owner.read(saved['investigation_id'], READER)
    assert denied['explanation'] is None and denied['explanation_withheld'] is True
    assert denied['recent_dependencies'] == saved['recent_dependencies']
    assert denied['knowledge_context']['manifest'] == saved['knowledge_context']['manifest']
    windows = denied['recent_evidence']['windows'].values() if kind == 'quantitative' else [denied['recent_evidence']['window']]
    assert all(o['body'] is None for window in windows for o in window['observations'])
    recent.set_policy(POLICY, OPERATOR, expected_version=2)
    assert owner.investigate(kind, alert['alert_id'], READER, request_id='saved')['explanation'] is None


def test_kb_withdrawal_or_derivation_supersession_never_substitutes_new_context(alert_case, forbidden_transports, stack):
    from smi_monitoring.context import AlertInvestigations
    from smi_ingestion.canonical import CanonicalWriter
    from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    _, observation = publish_account(stack, 'context', native_id='cushion-original')
    saved = owner.investigate(kind, alert['alert_id'], READER, request_id='saved')
    key = ExternalKey('test', 'public', 'account', 'cushion-original')
    CanonicalWriter(stack[0]).apply(observation.id, NormalizedBatch((key,), (
        FieldCandidate(key, 'handle', 'observed', 'CORRECTED_SOURCE_VALUE', '$.handle'),
    ), ()), 'corrected:v2')
    superseded = owner.read(saved['investigation_id'], READER)
    assert superseded['explanation'] is None
    assert superseded['knowledge_context']['manifest'] == saved['knowledge_context']['manifest']
    publish_account(stack, 'replacement', native_id='cushion-replacement')
    stack[1].revoke(observation.id)
    denied = owner.read(saved['investigation_id'], READER)
    assert denied['explanation'] is None
    assert denied['knowledge_context']['manifest'] == saved['knowledge_context']['manifest']
    assert 'cushion-original' not in str(denied['knowledge_context'])
    assert 'CORRECTED_SOURCE_VALUE' not in str(denied)
    assert len(owner.investigate(kind, alert['alert_id'], READER, request_id='new')['knowledge_context']['manifest']) == 1


def test_kb_policy_expiry_withholds_explanation_even_after_trusted_clock_recovery(alert_case, forbidden_transports, stack, monkeypatch):
    from datetime import datetime, timedelta
    from smi_ingestion import evidence as source_time
    from smi_ingestion.contracts import SourcePolicy
    from smi_monitoring.context import AlertInvestigations
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    expiry = BASE + timedelta(days=1)
    publish_account(stack, 'expiring', native_id='cushion-expiring', policy=SourcePolicy('expiring', True, True, True, expires_at=expiry))
    saved = owner.investigate(kind, alert['alert_id'], READER, request_id='expiring')

    class ExpiredClock(datetime):
        @classmethod
        def now(cls, tz=None):
            value = expiry + timedelta(seconds=1)
            return value.astimezone(tz) if tz else value.replace(tzinfo=None)

    with monkeypatch.context() as time:
        time.setattr(source_time, 'datetime', ExpiredClock)
        expired = owner.read(saved['investigation_id'], READER)
        assert expired['explanation'] is None
        assert 'cushion-expiring' not in str(expired['knowledge_context'])
    reopened = owner.read(saved['investigation_id'], READER)
    assert reopened['explanation'] is None
    assert reopened['knowledge_context']['manifest'] == saved['knowledge_context']['manifest']


def test_saved_context_keeps_exact_dependencies_after_native_withdrawal(alert_case, forbidden_transports, stack):
    from smi_monitoring.context import AlertInvestigations
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    saved = owner.investigate(kind, alert['alert_id'], READER, request_id='saved')
    # For semantic detection this is an unresolved actual model input.
    recent.withdraw('13', OPERATOR)
    reopened = owner.read(saved['investigation_id'], READER)
    assert reopened['explanation'] is None
    assert reopened['recent_dependencies'] == saved['recent_dependencies']
    assert reopened['knowledge_context']['result_id'] == saved['knowledge_context']['result_id']


def test_context_requires_explicit_synthetic_selection_and_protects_retry_and_workspace(alert_case, forbidden_transports, stack):
    from concurrent.futures import ThreadPoolExecutor
    from smi_ingestion.evidence import EvidenceError
    from smi_ingestion.evidence_sets import ActorContext
    from smi_monitoring.context import AlertInvestigations
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications
    from test_publications import HUMAN, WORKER, ingest_account
    run_id, _ = ingest_account(stack, native_id='cushion-development', synthetic=True)
    KnowledgePublications(stack[0]).publish(IngestedEvidence(stack[0]).select_run(run_id, HUMAN, include_synthetic=True), WORKER, request_id='development', include_synthetic=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: owner.investigate(kind, alert['alert_id'], READER, request_id='concurrent'), range(2)))
    assert results[0]['investigation_id'] == results[1]['investigation_id']
    assert results[0]['knowledge_context']['manifest'] == []
    with pytest.raises(EvidenceError, match='request_conflict'):
        owner.investigate(kind, alert['alert_id'], OPERATOR, request_id='concurrent')
    with pytest.raises(EvidenceError, match='request_conflict'):
        owner.investigate(kind, alert['alert_id'], READER, request_id='concurrent', include_synthetic=True)
    saved = owner.investigate(kind, alert['alert_id'], READER, request_id='synthetic', include_synthetic=True)
    assert len(saved['knowledge_context']['manifest']) == 1
    with pytest.raises(EvidenceError, match='synthetic_evidence_excluded'):
        owner.read(saved['investigation_id'], READER)
    assert owner.read(saved['investigation_id'], READER, include_synthetic=True)['explanation'] == saved['explanation']
    with pytest.raises(EvidenceError, match='workspace'):
        owner.read(saved['investigation_id'], ActorContext('foreign', READER.actor_id, 'human'))
    with pytest.raises(EvidenceError, match='not_found'):
        AlertInvestigations(type(recent)(stack[0], 'foreign')).read(saved['investigation_id'], ActorContext('foreign', 'reader', 'human'))


def test_context_is_bounded_and_excludes_unpublished_or_unmatched_support(alert_case, forbidden_transports, stack):
    from smi_monitoring.context import AlertInvestigations
    from test_publications import ingest_account
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    for i in range(21):
        publish_account(stack, str(i), native_id=f'cushion-{i}')
    publish_account(stack, 'unrelated', native_id='unrelated-context')
    ingest_account(stack, native_id='cushion-unpublished')
    saved = owner.investigate(kind, alert['alert_id'], READER, request_id='bounded')
    assert len(saved['knowledge_context']['manifest']) == 20
    assert saved['knowledge_context']['coverage']['result_limit_reached'] is True
    assert saved['knowledge_context']['coverage']['publications_scanned'] == 22
    assert 'cushion-unpublished' not in str(saved)
    assert 'unrelated-context' not in str(saved)


def test_failed_context_commit_rolls_back_its_query_and_exact_retry_can_recover(alert_case, forbidden_transports, stack, monkeypatch):
    import uuid
    import psycopg
    from smi_ingestion.evidence import EvidenceError
    from smi_knowledge import KnowledgeQueries
    from smi_monitoring.context import AlertInvestigations
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    with stack[0].connect() as connection:
        connection.execute("CREATE FUNCTION fail_context() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'simulated context failure'; END $$")
        connection.execute('CREATE TRIGGER fail_context BEFORE INSERT ON monitoring_alert_investigations FOR EACH ROW EXECUTE FUNCTION fail_context()')
    identities = iter([uuid.UUID('10000000-0000-0000-0000-000000000001'), uuid.UUID('10000000-0000-0000-0000-000000000002')])
    with monkeypatch.context() as randomness:
        randomness.setattr(uuid, 'uuid4', lambda: next(identities))
        with pytest.raises(psycopg.Error):
            owner.investigate(kind, alert['alert_id'], READER, request_id='recover')
    with pytest.raises(EvidenceError, match='not_found'):
        owner.read('10000000-0000-0000-0000-000000000001', READER)
    with pytest.raises(EvidenceError, match='not_found'):
        KnowledgeQueries(stack[0]).read('10000000-0000-0000-0000-000000000002', READER)
    with stack[0].connect() as connection:
        connection.execute('DROP TRIGGER fail_context ON monitoring_alert_investigations')
    saved = owner.investigate(kind, alert['alert_id'], READER, request_id='recover')
    assert owner.read(saved['investigation_id'], READER)['explanation'] == saved['explanation']


@pytest.mark.parametrize('policy_owner', ['recent', 'knowledge'])
def test_source_mutation_waits_for_context_commit_then_withholds_explanation(alert_case, forbidden_transports, stack, policy_owner):
    from concurrent.futures import ThreadPoolExecutor
    import time
    from smi_monitoring.context import AlertInvestigations
    from test_recent_monitoring import POLICY
    kind, recent, alert = alert_case
    owner = AlertInvestigations(recent)
    owner.migrate()
    _, observation = publish_account(stack, 'context', native_id='cushion-context')
    with stack[0].connect() as connection:
        connection.execute("CREATE FUNCTION pause_context() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN PERFORM pg_advisory_xact_lock(937432); RETURN NEW; END $$")
        connection.execute('CREATE TRIGGER pause_context BEFORE INSERT ON monitoring_alert_investigations FOR EACH ROW EXECUTE FUNCTION pause_context()')
    with stack[0].connect() as gate, ThreadPoolExecutor(max_workers=2) as pool:
        gate.execute('SELECT pg_advisory_xact_lock(937432)')
        investigation = pool.submit(owner.investigate, kind, alert['alert_id'], READER, request_id='race')
        # pg_locks/pg_stat_activity are cluster-wide: observe only sessions of this test's own database.
        deadline = time.monotonic() + 30
        pid = None
        while time.monotonic() < deadline:
            with stack[0].connect() as diagnostic:
                row = diagnostic.execute("SELECT pid FROM pg_locks WHERE locktype='advisory' AND objid=937432 AND NOT granted AND pid IN (SELECT pid FROM pg_stat_activity WHERE datname=current_database())").fetchone()
            if row:
                pid = row['pid']
                break
            time.sleep(0.01)
        if pid is None:
            gate.commit()
        assert pid is not None, 'investigation did not reach injected commit pause'
        mutation = (pool.submit(recent.set_policy, {**POLICY, 'can_process': False}, OPERATOR, expected_version=1)
                    if policy_owner == 'recent' else pool.submit(stack[1].revoke, observation.id))
        # A mutation that finishes before the gate commits was not held, so stop waiting then.
        deadline, blocked = time.monotonic() + 30, False
        while time.monotonic() < deadline and not mutation.done():
            with stack[0].connect() as diagnostic:
                blocked = diagnostic.execute('SELECT EXISTS (SELECT 1 FROM pg_stat_activity WHERE datname=current_database() AND %s=ANY(pg_blocking_pids(pid))) AS blocked', (pid,)).fetchone()['blocked']
            if blocked:
                break
            time.sleep(0.01)
        gate.commit()
        saved = investigation.result(timeout=5)
        mutation.result(timeout=5)
        assert blocked, 'source mutation escaped dependent context commit'
    assert saved['explanation'] is not None
    assert owner.read(saved['investigation_id'], READER)['explanation'] is None


@pytest.mark.parametrize('kind', ['quantitative', 'semantic'])
def test_investigation_and_promotion_complete_concurrently_with_atomic_policy_inheritance(stack, tmp_path, kind):
    from concurrent.futures import ThreadPoolExecutor
    from datetime import timedelta
    import time
    from smi_knowledge import KnowledgePublications
    from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
    from smi_monitoring.context import AlertInvestigations
    from test_monitoring_promotion import prepared
    from test_recent_monitoring import POLICY, fixture_route
    from test_semantic_alerts import semantic

    recent, promotion, window = prepared(stack, tmp_path)
    if kind == 'quantitative':
        end = recent.clock() - timedelta(hours=2)
        recent.route = fixture_route(tmp_path, [{'capture_id': 'baseline', 'native_id': '1', 'text': 'cushion baseline',
            'published_at': (end - timedelta(minutes=90)).isoformat(),
            'captured_at': (end - timedelta(hours=1)).isoformat(), 'metric_measured_at': None, 'metrics': {}}])
        baseline = recent.poll('cushion', end.isoformat(), OPERATOR)['window_id']
        detector = QuantitativeAlerts(recent, threshold=VolumeThreshold(1, 1, 2), clock=recent.clock)
        detector.migrate()
        alert = detector.detect(window['window_id'], baseline, OPERATOR, request_id='volume')
    else:
        detector, _, model = semantic(recent)
        alert = detector.detect(window['window_id'], OPERATOR, request_id='semantic')
        model.on_call = lambda: pytest.fail('Context/promotion must not invoke the model')
    owner = AlertInvestigations(recent)
    owner.migrate()

    def blocked_by(gate, pid):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            gate.execute('SELECT pg_stat_clear_snapshot()')
            row = gate.execute('SELECT pid FROM pg_stat_activity WHERE %s=ANY(pg_blocking_pids(pid))', (pid,)).fetchone()
            if row:
                return row['pid']
            time.sleep(0.01)
        raise AssertionError('public operation did not reach the coordinated lock wait')

    with stack[0].connect() as gate, ThreadPoolExecutor(max_workers=2) as pool:
        gate.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', ('alert-context:local',))
        investigation = pool.submit(owner.investigate, kind, alert['alert_id'], READER, request_id='concurrent')
        try:
            context_pid = blocked_by(gate, gate.info.backend_pid)
            promoted = pool.submit(promotion.promote, window['window_id'],
                (window['observations'][0]['observation_id'],), OPERATOR, request_id='concurrent')
            blocked_by(gate, context_pid)
        finally:
            gate.commit()
        context = investigation.result(timeout=8)
        result = promoted.result(timeout=8)
    assert result['status'] == 'published'
    assert context['explanation'] is not None
    assert owner.read(context['investigation_id'], READER)['knowledge_context']['manifest'] == context['knowledge_context']['manifest']
    publication_id = result['items'][0]['publication_id']
    publications = KnowledgePublications(stack[0])
    assert publications.read(publication_id, READER, include_synthetic=True)['members'][0]['availability'] == 'available'
    recent.set_policy({**POLICY, 'can_process': False}, OPERATOR, expected_version=1)
    assert owner.read(context['investigation_id'], READER)['explanation'] is None
    assert publications.read(publication_id, READER, purpose='process', include_synthetic=True)['members'][0]['availability'] == 'unavailable'
    assert promotion.promote(window['window_id'], (window['observations'][0]['observation_id'],),
        OPERATOR, request_id='concurrent') == result
