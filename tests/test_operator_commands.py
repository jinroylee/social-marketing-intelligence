"""Shipped operator controls, persisted owners and counted fake HTTP over real PostgreSQL."""

from datetime import timedelta
import json
import subprocess
import sys
from urllib.parse import parse_qs, urlparse
from urllib.request import OpenerDirector

import pytest

from smi_costs import UsageAccounting
from smi_ingestion.cli import main
from smi_ingestion.evidence import EvidenceError
from smi_review.configuration import ConfigurationError, PilotConfig, compose
from support.clock import BASE
from test_pilot_configuration import config_document, write_config, shipped_server
from test_recent_monitoring import POLICY, SETTINGS, no_external_io as no_external_io
from test_publications import HUMAN


START, END = (BASE - timedelta(days=1)).isoformat(), (BASE + timedelta(days=1)).isoformat()
SECRET = 'secret-token-S03-sentinel'
HANDLE = 'provider-handle-S03-sentinel'


def definitions():
    period = {'classification': 'metered', 'currency': 'USD', 'period_start': START, 'period_end': END}
    return {
        'MODEL': {**period, 'scope_id': 'pilot-model', 'provider': 'fixture-local', 'service': 'responses-fixture',
            'unit': 'weighted_token', 'rate_version': 'fixture-rates-v1', 'unit_rate': '0.001'},
        'X': {**period, 'scope_id': 'recent-x', 'provider': 'x', 'service': 'recent-search',
            'unit': 'declared-post-bound', 'rate_version': 'x-test-v1', 'unit_rate': '0.005',
            'measurement_basis': 'provider_reported'},
    }


def invoke(capsys, path, *args, expected=0):
    assert main(['--config', str(path), *args]) == expected
    captured = capsys.readouterr()
    assert not captured.err
    assert SECRET not in captured.out and HANDLE not in captured.out
    return json.loads(captured.out)


def ceiling(capsys, path, scope, *, amount='100', pause='--no-paused', expected=0):
    return invoke(capsys, path, 'set-cost-ceiling', '--scope-id', scope, '--amount', amount,
        '--currency', 'USD', '--period-start', START, '--period-end', END, pause, expected=expected)


@pytest.fixture
def operator(stack, tmp_path, monkeypatch, capsys):
    db = stack[0]
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    monkeypatch.setenv('PILOT_X_TOKEN', SECRET)
    doc = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema},
        'local': {'actor_id': HUMAN.actor_id, 'evidence_dir': str(tmp_path / HANDLE / 'absent')},
        'review': {'monitoring_operator': True}, 'cost_scopes': definitions(),
        'routes': {'x_recent': {'mode': 'provider', 'enabled': True, 'operation_authorized': True,
            'source_use_authorized': True, 'credential_env': 'PILOT_X_TOKEN'}}}
    path = write_config(tmp_path, doc)
    assert invoke(capsys, path, 'migrate') == {'status': 'migrated'}
    return path, doc


def test_named_definitions_are_strict_canonical_and_apply_only_explicit_section(operator, capsys):
    path, doc = operator
    first = PilotConfig.load(path)
    app = compose(first).app
    assert app.costs.list(app.actor) == []
    assert app.recent_polling.read('cushion', app.actor)['activations'] == []
    with pytest.raises(EvidenceError, match='cost_scope_not_found'):
        app.costs.scope('pilot-model', app.actor)
    compose(first).readiness()
    assert invoke(capsys, path, 'configure-cost-scope', '--section', 'MODEL') == {'status': 'configured'}
    assert not first.evidence_dir.exists()
    assert app.costs.scope('pilot-model', app.actor)['operator_id'] == HUMAN.actor_id
    with pytest.raises(EvidenceError, match='cost_scope_not_found'):
        app.costs.scope('recent-x', app.actor)
    doc['cost_scopes']['MODEL']['unit_rate'] = '0.0010'
    path = write_config(path.parent, doc)
    assert PilotConfig.load(path).digest == first.digest
    doc['cost_scopes']['MODEL']['unit_rate'] = '0.002'
    assert PilotConfig.load(write_config(path.parent, doc)).digest != first.digest


@pytest.mark.parametrize('change', [
    {'unknown': 'private'}, {'unit_rate': 0.1}, {'unit_rate': True}, {'period_start': 1},
    {'period_end': START}, {'currency': 'usd'}, {'measurement_basis': 'untrusted'}, {'scope_id': []},
])
def test_all_named_definitions_validate_before_any_command(tmp_path, change):
    scope = {**definitions()['MODEL'], **change}
    with pytest.raises(ConfigurationError):
        PilotConfig.load(write_config(tmp_path, {'version': 1, 'cost_scopes': {'UNSELECTED': scope}}))


def test_immutable_retries_conflicts_and_invalid_bounds_survive_reconstruction(operator, capsys):
    path, doc = operator
    for _ in range(2):
        invoke(capsys, path, 'configure-cost-scope', '--section', 'MODEL')
    app = compose(PilotConfig.load(path)).app
    original = app.costs.scope('pilot-model', app.actor)
    for _ in range(2):
        assert invoke(capsys, path, 'bind-cost-route', '--adapter', 'fixture-json', '--scope-id', 'pilot-model',
            '--max-units', '1') == {'status': 'bound', 'max_units': '1'}
    binding = app.costs.route_control('fixture-json', app.actor)
    doc['cost_scopes']['MODEL']['unit_rate'] = '0.002'
    path = write_config(path.parent, doc)
    assert invoke(capsys, path, 'configure-cost-scope', '--section', 'MODEL', expected=1)['code'] == 'cost_scope_conflict'
    invoke(capsys, path, 'configure-cost-scope', '--section', 'X')
    assert invoke(capsys, path, 'bind-cost-route', '--adapter', 'fixture-json', '--scope-id', 'recent-x',
        '--max-units', '1', expected=1)['code'] == 'cost_route_conflict'
    for bound in ('2', '1.1', 'NaN'):
        invoke(capsys, path, 'bind-cost-route', '--adapter', 'fixture-json', '--scope-id', 'pilot-model',
            '--max-units', bound, expected=1)
    reconstructed = compose(PilotConfig.load(path)).app
    assert reconstructed.costs.scope('pilot-model', reconstructed.actor) == original
    assert reconstructed.costs.route_control('fixture-json', reconstructed.actor) == binding
    assert reconstructed.costs.list(reconstructed.actor) == []
    assert not PilotConfig.load(path).evidence_dir.exists()


def setup_x(capsys, path):
    app = compose(PilotConfig.load(path)).app
    app.recent.set_policy(POLICY, app.actor, expected_version=0)
    app.recent.configure('cushion', {**SETTINGS, 'cadence_minutes': 1}, app.actor,
        expected_version=0, request_id='topic-S03')
    invoke(capsys, path, 'configure-cost-scope', '--section', 'X')
    invoke(capsys, path, 'bind-cost-route', '--adapter', 'x-recent-search', '--scope-id', 'recent-x', '--max-units', '10')
    ceiling(capsys, path, 'recent-x')
    return app


def activate(capsys, path, end, **options):
    return invoke(capsys, path, 'activate-x-topic', '--topic-key', 'cushion', '--expected-topic-version', '1',
        '--first-window-end', end, '--request-id', 'activation-S03', **options)


def counted_http(monkeypatch, *, uncertain=False, lost=False):
    calls = []
    def send(opener, request, data=None, timeout=None):
        import io
        calls.append((request, timeout))
        if lost:
            from urllib.error import URLError
            raise URLError(SECRET + HANDLE)
        params = parse_qs(urlparse(request.full_url).query)
        assert params['max_results'] == ['10'] and 'next_token' not in params
        assert timeout == 15
        published = params['start_time'][0]
        records = [{'id': str(10000 + len(calls) * 10 + i), 'text': 'A cushion ' + HANDLE,
                    'created_at': published, 'public_metrics': {}} for i in range(10)]
        body = {'data': records, 'meta': {'next_token': HANDLE, 'result_count': 10}}
        reply = io.BytesIO(json.dumps(body).encode())
        reply.status, reply.headers = (202 if uncertain else 200), {}
        return reply
    monkeypatch.setattr(OpenerDirector, 'open', send)
    return calls


def test_bounded_due_passes_bind_real_route_and_persist_deactivation(operator, capsys, monkeypatch, verification_clock, caplog):
    path, doc = operator
    app = setup_x(capsys, path)
    calls = counted_http(monkeypatch)
    assert invoke(capsys, path, 'run-x-due', '--once') == {'status': 'not_due'}
    assert calls == []
    first_end = (BASE - timedelta(minutes=5)).replace(second=0, microsecond=0).isoformat()
    activated = activate(capsys, path, first_end)
    duplicate = activate(capsys, path, first_end)
    assert duplicate == {**activated, 'status': 'duplicate'}
    assert activate(capsys, path, (BASE - timedelta(minutes=4)).replace(second=0, microsecond=0).isoformat(), expected=1)['code'] == 'monitoring_poll_activation_conflict'
    activation = app.recent_polling.read('cushion', app.actor)['activations'][0]
    results = []
    for _ in range(3):
        results.append(invoke(capsys, path, 'run-x-due', '--once'))
        verification_clock.advance(seconds=2)
    assert [r['status'] for r in results] == ['collected'] * 3
    assert len(calls) == 3
    reopened = compose(PilotConfig.load(path)).app
    recorded = reopened.recent_polling.read('cushion', reopened.actor)
    assert len(recorded['occurrences']) == 3
    assert {o['activation_id'] for o in recorded['occurrences']} == {activated['activation_id']}
    assert {o['topic_revision_id'] for o in recorded['occurrences']} == {activation['topic_revision_id']}
    assert {o['initiated_by'] for o in recorded['occurrences']} == {reopened.worker.actor_id}
    assert {o['dispatched_by'] for o in recorded['occurrences']} == {reopened.worker.actor_id}
    assert {o['actor_kind'] for o in recorded['occurrences']} == {'automation'}
    assert activation['activated_by'] == HUMAN.actor_id
    assert len(reopened.recent.read_topic('cushion', reopened.actor)['windows']) == 3
    for result in results:
        cost = reopened.costs.read(result['operation_id'], reopened.actor)
        assert cost['actor'] == {'actor_id': reopened.worker.actor_id, 'kind': 'automation'}
        assert cost['scope']['operator_id'] == HUMAN.actor_id
        window = reopened.recent.read_window(result['window_id'], reopened.actor)
        assert len(window['observations']) == 10
        assert window['acquisition']['requests'] == 1
        assert window['acquisition']['sampling']['file_record_limit'] == 10
    allowance = invoke(capsys, path, 'read-allowance', '--scope-id', 'recent-x')
    assert allowance['outstanding_amount'] == '0.15'
    assert reopened.costs.route_control('x-recent-search', reopened.actor) == {'adapter_id': 'x-recent-search', 'scope_id': 'recent-x', 'max_units': '10'}
    assert 'cost_route_binding_missing' not in compose(PilotConfig.load(path)).readiness()['routes']['x_recent']['missing_prerequisites']
    for _ in range(2):
        assert invoke(capsys, path, 'deactivate-x-topic', '--topic-key', 'cushion') == {'status': 'deactivated'}
    disabled = compose(PilotConfig.load(path)).app
    assert disabled.recent_polling.read('cushion', disabled.actor)['activations'][0]['enabled'] is False
    verification_clock.advance(minutes=10)
    assert invoke(capsys, path, 'run-x-due', '--once') == {'status': 'not_due'}
    assert len(calls) == 3
    assert disabled.costs.allowance('recent-x', disabled.actor)['outstanding_amount'] == '0.15'
    assert not PilotConfig.load(path).evidence_dir.exists()
    assert SECRET not in caplog.text and HANDLE not in caplog.text


def test_capture_conflict_preserves_owner_reason_and_fences_retry(operator, capsys, monkeypatch, caplog):
    import io

    path, doc = operator
    setup_x(capsys, path)
    first_end = (BASE - timedelta(minutes=5)).replace(second=0, microsecond=0).isoformat()
    activate(capsys, path, first_end)
    calls = []
    texts = ('cushion source-text-' + SECRET, 'cushion source-text-' + HANDLE)

    def conflicting_reply(opener, request, data=None, timeout=None):
        calls.append(request)
        published = parse_qs(urlparse(request.full_url).query)['start_time'][0]
        records = [{'id': '12345', 'text': text, 'created_at': published, 'public_metrics': {}}
                   for text in texts]
        reply = io.BytesIO(json.dumps({'data': records, 'meta': {'result_count': 2}}).encode())
        reply.status, reply.headers = 200, {}
        return reply

    monkeypatch.setattr(OpenerDirector, 'open', conflicting_reply)
    result = invoke(capsys, path, 'run-x-due', '--once', expected=1)
    reconstructed = compose(PilotConfig.load(path)).app
    occurrences = reconstructed.recent_polling.read('cushion', reconstructed.actor)['occurrences']
    assert len(occurrences) == 1
    occurrence = occurrences[0]
    assert occurrence['state'] == 'discarded' and occurrence['reason'] == 'recent_x_capture_conflict'
    assert result['occurrence_id'] == occurrence['id']
    assert invoke(capsys, path, 'run-x-due', '--once', expected=1) == result
    assert len(calls) == 1
    captured = capsys.readouterr()
    diagnostics = captured.out + captured.err + caplog.text + json.dumps(result)
    assert captured.err == ''
    assert all(text not in diagnostics for text in (*texts, SECRET, HANDLE))
    assert result['status'] == 'discarded' and result['reason'] == 'recent_x_capture_conflict'


@pytest.mark.parametrize('lost', [False, True])
def test_unknown_dispatch_retry_and_ceiling_update_never_redispatch_or_release(operator, capsys, monkeypatch, verification_clock, lost):
    path, doc = operator
    app = setup_x(capsys, path)
    calls = counted_http(monkeypatch, uncertain=True, lost=lost)
    activate(capsys, path, (BASE - timedelta(minutes=5)).replace(second=0, microsecond=0).isoformat())
    first = invoke(capsys, path, 'run-x-due', '--once', expected=2)
    assert first['status'] == 'uncertain'
    original = app.costs.allowance('recent-x', app.actor)
    assert original['outstanding_amount'] == '0.05'
    ceiling(capsys, path, 'recent-x', amount='200', pause='--paused')
    assert invoke(capsys, path, 'read-allowance', '--scope-id', 'recent-x')['paused'] is True
    ceiling(capsys, path, 'recent-x', amount='300')
    verification_clock.advance(minutes=10)
    assert invoke(capsys, path, 'run-x-due', '--once', expected=2) == first
    assert len(calls) == 1
    reopened = compose(PilotConfig.load(path)).app
    assert len(reopened.costs.list(reopened.actor)) == 1
    assert reopened.costs.allowance('recent-x', reopened.actor)['outstanding_amount'] == '0.05'
    assert reopened.recent.read_topic('cushion', reopened.actor)['windows'] == []
    measured = BASE + timedelta(seconds=1)
    reopened.costs.reconcile_usage(first['operation_id'], reopened.actor,
        reconciliation_id='S03-final', measurement_id='S03-bill', units=2, rate_version='x-test-v1',
        measured_at=measured.isoformat(), provenance='simulated-operator-final-report',
        reconciled_at=(measured + timedelta(seconds=1)).isoformat(), evidence_id='simulated-final-report',
        outcome='succeeded', settle_admission=True, commitment_ids=(), uncertainty_ids=(),
        measurement_basis='provider_reported')
    assert invoke(capsys, path, 'read-allowance', '--scope-id', 'recent-x')['outstanding_amount'] == '0'
    assert invoke(capsys, path, 'run-x-due', '--once', expected=2) == first
    assert len(calls) == 1


def test_ceiling_is_mutable_and_fresh_read_preserves_meter_health_and_validation(operator, capsys):
    path, doc = operator
    invoke(capsys, path, 'configure-cost-scope', '--section', 'MODEL')
    ceiling(capsys, path, 'pilot-model', amount='2')
    app = compose(PilotConfig.load(path)).app
    original = app.costs.allowance('pilot-model', app.actor)
    assert invoke(capsys, path, 'set-cost-ceiling', '--scope-id', 'pilot-model', '--amount', '5',
        '--currency', 'EUR', '--period-start', START, '--period-end', END, '--no-paused', expected=1)['code'] == 'cost_ceiling_scope_mismatch'
    assert app.costs.allowance('pilot-model', app.actor) == original
    operation = app.costs.begin_operation('pilot-model', app.worker, request_id='test-health', method='simulated-test')
    app.costs.record_uncertainty(operation['operation_id'], app.worker, measurement_id='test-meter-failure',
        state='meter_failure', measured_at=BASE.isoformat(), provenance='simulated-test', reason=HANDLE)
    assert ceiling(capsys, path, 'pilot-model', amount='200', pause='--paused')['paused'] is True
    changed = ceiling(capsys, path, 'pilot-model', amount='300')
    assert changed['ceiling_amount'] == '300' and changed['paused'] is False
    assert changed['blocked_reason'] == 'cost_coverage_unavailable'
    assert invoke(capsys, path, 'read-allowance', '--scope-id', 'pilot-model') == changed
    reconstructed = compose(PilotConfig.load(path)).app
    assert reconstructed.costs.read(operation['operation_id'], reconstructed.actor)['limits']['meter_health'] == 'failed'
    assert len(reconstructed.costs.list(reconstructed.actor)) == 1


@pytest.mark.parametrize('args', [
    ['configure-cost-scope', '--section', 'MODEL', '--actor', SECRET],
    ['configure-cost-scope', '--section', 'MODEL', '--act', SECRET],
    ['read-allowance', '--scope-id', 'pilot-model', '--workspace-id', SECRET],
    ['run-x-due', '--once', '--worker-id', HANDLE],
    ['activate-x-topic', '--expected-topic-version', SECRET],
    ['set-cost-ceiling', '--scope-id', 'pilot-model', '--amount', SECRET],
    ['run-x-due'], ['--actor', SECRET, 'run-x-due', '--once'],
])
def test_parse_failures_reject_identity_and_never_echo_input(operator, capsys, args, caplog):
    path, doc = operator
    before = compose(PilotConfig.load(path)).app
    with pytest.raises(SystemExit) as error:
        main(['--config', str(path), *args])
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {'status': 'failed', 'code': 'invalid_arguments'}
    assert captured.err == '' and SECRET not in caplog.text and HANDLE not in caplog.text
    assert before.costs.list(before.actor) == []


@pytest.mark.parametrize('pause', [[], ['--paused', '--no-paused']])
def test_ceiling_requires_exactly_one_pause_state_before_mutation(operator, capsys, pause):
    path, doc = operator
    invoke(capsys, path, 'configure-cost-scope', '--section', 'MODEL')
    with pytest.raises(SystemExit):
        main(['--config', str(path), 'set-cost-ceiling', '--scope-id', 'pilot-model', '--amount', '1',
            '--currency', 'USD', '--period-start', START, '--period-end', END, *pause])
    capsys.readouterr()
    app = compose(PilotConfig.load(path)).app
    assert app.costs.allowance('pilot-model', app.actor)['ceiling_amount'] is None


@pytest.mark.parametrize('error_type', [EvidenceError, RuntimeError])
def test_safe_configuration_database_owner_failures_and_cli_abbreviations(operator, capsys, monkeypatch, caplog, error_type):
    path, doc = operator
    assert main(['run-x-due', '--once']) == 1
    assert json.loads(capsys.readouterr().out)['code'] == 'configuration_required'
    assert invoke(capsys, path, 'configure-cost-scope', '--section', HANDLE, expected=1)['code'] == 'cost_definition_not_found'
    assert invoke(capsys, path, 'read-allowance', '--scope-id', HANDLE, expected=1)['code'] == 'cost_scope_not_found'
    assert invoke(capsys, path, 'deactivate-x-topic', '--topic-key', HANDLE, expected=1)['status'] == 'failed'
    assert main(['--conf', str(path), '--sch', doc['database']['schema'], 'configure-cost-scope', '--sec', 'MODEL']) == 0
    assert json.loads(capsys.readouterr().out)['status'] == 'configured'
    assert ceiling(capsys, path, 'pilot-model', amount=SECRET, expected=1)['code'] == 'invalid_cost_decimal'
    invalid = path.parent / HANDLE
    invalid.write_text('bad = [' + SECRET)
    assert invoke(capsys, invalid, 'run-x-due', '--once', expected=1)['code'] == 'configuration_error'
    assert main(['--config', str(path), '--dsn', 'postgresql://user:' + SECRET + '@127.0.0.1:1/' + HANDLE,
        'read-allowance', '--scope-id', 'pilot-model']) == 1
    output = capsys.readouterr()
    assert json.loads(output.out)['code'] == 'database_error'
    assert SECRET not in output.out + output.err + caplog.text and HANDLE not in output.out + output.err + caplog.text
    def unexpected(*args, **kwargs):
        raise error_type(HANDLE + SECRET)
    monkeypatch.setattr(UsageAccounting, 'allowance', unexpected)
    assert invoke(capsys, path, 'read-allowance', '--scope-id', 'pilot-model', expected=1)['code'] == 'operator_command_failed'


@pytest.mark.process_clock
def test_command_created_model_controls_enable_shipped_three_journeys(stack, tmp_path, capsys, monkeypatch):
    from test_assistant import publish
    from test_current_comparisons import current_campaign
    from test_review import form, request
    from decisions_support import body as api_body, heads
    from test_client_foundation import exchange
    from smi_monitoring import MonitoringStore
    from smi_tasks import AcquisitionTasks
    from smi_tasks.assistant import AssistantEnrichment
    db = stack[0]
    store, campaign = current_campaign(stack, original_input='Prefer skincare creators')
    publication, observation = publish(stack, value='Known skincare creator', captured_at=BASE)
    costs = UsageAccounting(db)
    costs.migrate()
    MonitoringStore(db).migrate()
    from smi_assistant import KnowledgeAssistant
    AssistantEnrichment(KnowledgeAssistant(db), AcquisitionTasks(db)).migrate()
    doc = config_document(db)
    doc['local']['catalog_id'] = store.read_campaign(campaign['campaign_id'], HUMAN)['briefs'][0]['document']['catalog_id']
    doc['cost_scopes'] = definitions()
    doc['conversations'] = {'enabled': True, 'retention_days': 30, 'draft_retention_days': 7, 'max_context_turns': 10, 'max_context_bytes': 16384}
    path = write_config(tmp_path, doc)
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    assert 'cost_scope_missing' in compose(PilotConfig.load(path)).readiness()['routes']['model']['missing_prerequisites']
    for command in (['configure-cost-scope', '--section', 'MODEL'],
                    ['set-cost-ceiling', '--scope-id', 'pilot-model', '--amount', '100', '--currency', 'USD',
                     '--period-start', START, '--period-end', END, '--no-paused']):
        result = subprocess.run([sys.executable, '-m', 'smi_ingestion', '--config', str(path), *command],
                                capture_output=True, text=True, timeout=15)
        assert result.returncode == 0, result.stdout
        assert result.stderr == '' and json.loads(result.stdout)['status'] in {'configured', 'allowance'}
    with shipped_server(path, db) as url:
        csrf = {'X-CSRF-Token': json.loads(exchange(url)[2])['data']['csrf_token']}
        status, _, read = exchange(url, 'GET', '/api/v1/briefs/' + campaign['brief_id'])
        assert status == 200 and 'interpret_criteria' in json.loads(read)['allowed_actions'], read
        base = '/api/v1/campaigns/' + campaign['campaign_id']
        interpretation_action = base + '/interpretations'
        status, _, page = exchange(url, 'POST', interpretation_action, api_body(target=campaign['brief_id'], expected_head=1), headers=csrf)
        assert status == 200, page
        history = store.read_campaign(campaign['campaign_id'], HUMAN)
        interpretation = history['interpretations'][0]
        assert interpretation['status'] == 'succeeded'
        action = base + '/recommendations'
        fields = api_body(target=campaign['brief_id'], expected_head=heads(1, 0),
                          payload={'method': 'ranked', 'interpretation_id': interpretation['interpretation_id']})
        status, headers, page = exchange(url, 'POST', action, fields, headers=csrf)
        assert status == 200, page
        saved = store.read_shortlist(json.loads(page)['receipt']['shortlist_id'], HUMAN)
        assert saved['selected'] and saved['ranking_assessment']['configuration']['execution_mode'] == 'simulated'
        assert saved['ranking_assessment']['configuration']['model'] == 'pilot-fixture-responses-v1'
        assert saved['ranking_assessment']['candidates'][0]['input']['observations'] == [observation.id]
        assert saved['ranking_assessment']['candidates'][0]['input']['support_manifest'][0]['publication_id'] == publication['publication_id']
        comparison = store.read_comparison(saved['comparison_id'], HUMAN)
        assert comparison['criteria_interpretation_id'] == interpretation['interpretation_id']
        # S15: the question form is retired; the question runs through CC1, CC2 and CC3 and CR3 shows the answer.
        import uuid
        migrated = subprocess.run([sys.executable, '-m', 'smi_ingestion', '--config', str(path), 'migrate'], capture_output=True, text=True, timeout=60)
        assert migrated.returncode == 0, migrated.stdout
        with pytest.raises(StopIteration):
            form(request(url, path='/knowledge/questions')[2], '/knowledge/questions')
        status, _, page = exchange(url, 'POST', '/api/v1/conversations', {'request_id': str(uuid.uuid4()), 'payload': {}}, headers=csrf)
        assert status == 200, page
        conversation = json.loads(page)['data']['conversation_id']
        status, _, page = exchange(url, 'POST', f'/api/v1/conversations/{conversation}/turns', {'request_id': str(uuid.uuid4()), 'expected_head': 0,
                                   'payload': {'input': 'Which creator is known?', 'draft_version': None}}, headers=csrf)
        assert status == 200, page
        turn = json.loads(page)['data']['turn_id']
        status, _, page = exchange(url, 'POST', f'/api/v1/conversation-turns/{turn}/answer', {'request_id': str(uuid.uuid4()), 'payload': {}}, headers=csrf)
        assert status == 200, page
        answer = json.loads(exchange(url, 'GET', f'/api/v1/conversation-turns/{turn}')[2])['data']['answer']
        assert [finding['value'] for finding in answer['findings']] == ['Known skincare creator'] and answer['model_version'] == 'pilot-fixture-v1', answer
        status, headers, body = request(url, path='/readiness')
        assert status == 200 and headers['Cache-Control'] == 'no-store'
        projection = json.loads(body)
        assert projection['routes']['model']['state'] == 'local_prerequisites_satisfied'
        assert request(url, path='/readiness', headers={'Host': 'evil.invalid'})[0] == 403
    assert costs.allowance('pilot-model', HUMAN)['actual_amount'] == '0.006'
    assert len(store.read_campaign(campaign['campaign_id'], HUMAN)['interpretations']) == 1
