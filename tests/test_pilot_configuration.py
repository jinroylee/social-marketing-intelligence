"""Pilot contracts through file loading, shipped entry points and public owners."""

from contextlib import contextmanager
from datetime import timedelta
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
from urllib.request import OpenerDirector

import pytest

from smi_costs import CostScope, UsageAccounting
from smi_ingestion.cli import main as ingest_main
from smi_ingestion.db import Database
from smi_monitoring import MonitoringStore
from smi_review.configuration import ConfigurationError, PilotConfig, compose, readiness
from smi_review.server import main as review_main
from smi_tasks import AcquisitionTasks
from smi_tasks.assistant import AssistantEnrichment
from support.clock import BASE
from test_current_comparisons import current_campaign
from test_publications import HUMAN
from test_review import form, request


ROOT = Path(__file__).parents[1]
CRITERION = {'id': 'fixture-topic', 'label': 'Simulated skincare preference', 'kind': 'topic_mention',
             'value': 'skincare', 'required': False, 'operator': 'include', 'unknown_handling': 'acknowledge'}
CONTRACT = {'model': 'pilot-fixture-responses-v1', 'model_version': 'pilot-fixture-v1',
            'scope_id': 'pilot-model', 'rate_version': 'fixture-rates-v1', 'input_weight': '1',
            'cached_weight': '1', 'cache_write_weight': '1', 'output_weight': '1',
            'max_input_tokens': 1000, 'max_output_tokens': 1000, 'max_request_bytes': 200000,
            'max_response_bytes': 200000, 'timeout_seconds': 2,
            'measurement_policy': 'synthetic-transport-input-bound-v1'}


def config_document(db=None, **sections):
    doc = {'version': 1, 'local': {'actor_id': HUMAN.actor_id, 'catalog_id': 'local-brands-v1'},
           'review': {'port': 0}, 'routes': {'model': {'enabled': True, 'mode': 'simulated',
                                                       'contract': CONTRACT, 'criteria': [CRITERION]}}}
    if db:
        doc['database'] = {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema}
    doc.update(sections)
    return doc


def write_config(tmp_path, document):
    def value(v):
        if isinstance(v, dict):
            return '{' + ', '.join(json.dumps(k) + ' = ' + value(x) for k, x in v.items()) + '}'
        if isinstance(v, list):
            return '[' + ', '.join(value(x) for x in v) + ']'
        return json.dumps(v)
    path = tmp_path / 'pilot.toml'
    path.write_text('\n'.join(json.dumps(k) + ' = ' + value(v) for k, v in document.items()) + '\n')
    return path


def seed_model(db, *, basis='synthetic', rate_version='fixture-rates-v1', ceiling=True):
    costs = UsageAccounting(db)
    costs.migrate()
    start, end = (BASE - timedelta(days=1)).isoformat(), (BASE + timedelta(days=1)).isoformat()
    costs.configure_scope(CostScope('pilot-model', 'fixture-local', 'responses-fixture', 'metered', 'USD',
        start, end, unit='weighted_token', rate_version=rate_version, unit_rate='0.001', measurement_basis=basis), HUMAN)
    if ceiling:
        costs.configure_ceiling('pilot-model', HUMAN, amount='100', currency='USD', period_start=start, period_end=end)
    return costs


@contextmanager
def shipped_server(path, db):
    env = {**os.environ, 'PILOT_TEST_DATABASE': db.dsn}
    process = subprocess.Popen([sys.executable, '-m', 'smi_review', '--config', str(path)],
                               cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        assert select.select([process.stdout], [], [], 15)[0], 'shipped server startup timed out'
        line = process.stdout.readline()
        match = re.search(r'http://127\.0\.0\.1:\d+', line)
        assert match, line
        yield match[0]
    finally:
        process.terminate()
        process.communicate(timeout=10)


@pytest.mark.parametrize('doc,reason', [
    ({'version': 2}, 'unsupported_version'),
    ({'version': True}, 'unsupported_version'),
    ({'version': 1, 'unknown-sentinel': 'private-handle'}, 'unknown_key:configuration'),
    ({'version': 1, 'routes': {'x_recent': {'max_records': 11}}}, 'unknown_key:routes.x_recent'),
    ({'version': 1, 'routes': {'x_recent': {'enabled': 1}}}, 'invalid_boolean'),
    ({'version': 1, 'routes': {'x_recent': {'mode': 'maybe'}}}, 'invalid_mode'),
    ({'version': 1, 'review': {'port': True}}, 'invalid_bound'),
    ({'version': 1, 'defaults': {'topic_retention_hours': 721}}, 'invalid_bound'),
    ({'version': 1, 'routes': {'model': {'enabled': True}}}, 'model_contract_required'),
    ({'version': 1, 'routes': {'brightdata_profile': {'enabled': True}}}, 'simulated_route_uninstalled'),
    ({'version': 1, 'routes': {'x_recent': {'credential_env': 'secret value'}}}, 'invalid_secret_reference'),
])
def test_strict_bounded_file_rejects_invalid_effective_settings(tmp_path, doc, reason):
    with pytest.raises(ConfigurationError, match=reason) as raised:
        PilotConfig.load(write_config(tmp_path, doc))
    assert 'private-handle' not in str(raised.value)


def test_bounded_malformed_and_missing_secret_startup_are_named_and_redacted(tmp_path, capsys, monkeypatch):
    path = tmp_path / 'pilot.toml'
    for content, reason in [('secret-value = [', 'configuration_unreadable'), ('x' * 65537, 'configuration_too_large')]:
        path.write_text(content)
        assert review_main(['--config', str(path)]) == 1
        output = capsys.readouterr().out
        assert reason in output and content[:20] not in output
    path = write_config(tmp_path, {'version': 1, 'routes': {'email': {'enabled': False, 'credential_env': 'PILOT_EMAIL_SECRET'}}})
    monkeypatch.delenv('PILOT_EMAIL_SECRET', raising=False)
    config = PilotConfig.load(path)
    assert review_main(['--config', str(path)]) == 1
    assert 'missing_secret:PILOT_EMAIL_SECRET' in capsys.readouterr().out
    assert ingest_main(['--config', str(path), 'readiness']) == 0
    assert 'missing_secret:PILOT_EMAIL_SECRET' in capsys.readouterr().out
    monkeypatch.setenv('PILOT_EMAIL_SECRET', 'credential-sentinel')
    assert 'credential-sentinel' not in repr(config) + json.dumps(readiness(config))
    compose(config)


@pytest.mark.process_clock
def test_shipped_file_server_runs_three_simulated_journeys_with_exact_support(stack, tmp_path):
    from test_assistant import publish
    from decisions_support import body as api_body, heads
    from test_client_foundation import exchange
    db = stack[0]
    store, campaign = current_campaign(stack, original_input='Prefer skincare creators')
    publication, observation = publish(stack, value='Known skincare creator', captured_at=BASE)
    costs = seed_model(db)
    MonitoringStore(db).migrate()
    from smi_assistant import KnowledgeAssistant
    AssistantEnrichment(KnowledgeAssistant(db), AcquisitionTasks(db)).migrate()
    doc = config_document(db)
    doc['local']['catalog_id'] = store.read_campaign(campaign['campaign_id'], HUMAN)['briefs'][0]['document']['catalog_id']
    doc['conversations'] = {'enabled': True, 'retention_days': 30, 'draft_retention_days': 7, 'max_context_turns': 10, 'max_context_bytes': 16384}
    path = write_config(tmp_path, doc)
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
        migrated = subprocess.run([sys.executable, '-m', 'smi_ingestion', '--config', str(path), 'migrate'], capture_output=True, text=True, timeout=60,
                                  env={**os.environ, 'PILOT_TEST_DATABASE': db.dsn})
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


def test_readiness_diagnoses_catalog_accounting_and_database_without_mutations(stack, tmp_path, monkeypatch):
    db = stack[0]
    current_campaign(stack)
    doc = config_document(db)
    doc['local']['catalog_id'] = 'missing-catalog'
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    config = PilotConfig.load(write_config(tmp_path, doc))
    UsageAccounting(db).migrate()
    first = readiness(config)
    missing = first['routes']['model']['missing_prerequisites']
    assert 'catalog_not_registered' in missing and 'cost_scope_missing' in missing
    assert readiness(config) == first
    costs = seed_model(db, rate_version='wrong-version', ceiling=False)
    before = costs.allowance('pilot-model', HUMAN)
    operations_before = costs.list(HUMAN)
    result = readiness(config)
    assert {'cost_scope_contract_mismatch', 'cost_control_missing'} <= set(result['routes']['model']['missing_prerequisites'])
    assert costs.allowance('pilot-model', HUMAN) == before
    assert costs.list(HUMAN) == operations_before
    assert readiness(config, database=Database(db.dsn, 'missing_schema'))['routes']['model']['missing_prerequisites'] == ['database_unavailable_or_unmigrated']
    result = readiness(config, database=Database('postgresql://private:dsn-secret@127.0.0.1:1/private?connect_timeout=1'))
    assert 'database_unavailable_or_unmigrated' in result['routes']['model']['missing_prerequisites']
    assert not any(s in json.dumps(result) for s in ('dsn-secret', str(tmp_path), 'private:'))


def test_live_x_config_and_edits_create_no_activation_or_requests(stack, tmp_path, monkeypatch):
    from test_recent_monitoring import configured
    db = stack[0]
    recent = configured(stack, tmp_path)
    from smi_monitoring.polling import RecentPolling
    RecentPolling(recent).migrate()
    UsageAccounting(db).migrate()
    doc = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema},
           'routes': {'x_recent': {'mode': 'provider', 'enabled': True, 'operation_authorized': True,
                                 'source_use_authorized': True, 'credential_env': 'PILOT_X_TOKEN', 'scope_id': 'absent'}}}
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    monkeypatch.setenv('PILOT_X_TOKEN', 'x-credential-sentinel')
    calls = []
    monkeypatch.setattr(OpenerDirector, 'open', lambda *a, **k: calls.append(a) or pytest.fail('unexpected provider request'))
    config = PilotConfig.load(write_config(tmp_path, doc))
    first = compose(config)
    before = first.app.recent_polling.read('cushion', first.app.actor)
    assert first.app.recent_polling.run_due(first.app.worker) == {'status': 'not_due'}
    for new in (config, config.override({'defaults': {'topic_cadence_minutes': 30}})):
        composed = compose(new)
        projection = composed.readiness()
        assert 'cost_route_binding_missing' in projection['routes']['x_recent']['missing_prerequisites']
        assert composed.app.recent_polling.read('cushion', composed.app.actor) == before
        assert composed.app.recent_polling.run_due(composed.app.worker) == {'status': 'not_due'}
        assert 'x-credential-sentinel' not in repr(composed) + repr(new) + json.dumps(projection)
    assert calls == [] and before['activations'] == []
    assert recent.read_topic('cushion', first.app.actor)['version'] == 1


def test_offline_cli_ignores_configured_live_execution_and_preserves_admitted_scope(stack, tmp_path, monkeypatch, capsys):
    from test_keyword_discovery import approved_task
    from test_live_discovery import live_setup
    tasks, evidence = live_setup(stack, tmp_path)
    task_id = approved_task(tasks)
    before = tasks.read(task_id, HUMAN)['scope']
    doc = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': tasks.db.schema},
           'local': {'evidence_dir': str(evidence.root)}, 'routes': {'brightdata_keyword': {'mode': 'provider', 'enabled': True,
               'operation_authorized': True, 'source_use_authorized': True, 'credential_env': 'PILOT_KEYWORD_TOKEN'}}}
    monkeypatch.setenv('PILOT_TEST_DATABASE', tasks.db.dsn)
    monkeypatch.setenv('PILOT_KEYWORD_TOKEN', 'keyword-sentinel')
    sent = []
    monkeypatch.setattr(OpenerDirector, 'open', lambda *a, **k: sent.append(a) or pytest.fail('offline command made HTTP request'))
    path = write_config(tmp_path, doc)
    assert ingest_main(['--config', str(path), 'run-offline-task', task_id]) == 0
    assert json.loads(capsys.readouterr().out)['progress']['reason'] == 'live_discovery_disabled'
    assert sent == []
    changed = PilotConfig.load(path).override({'defaults': {'topic_retention_hours': 72},
        'offline': {'manifest': str(ROOT / 'examples/synthetic/json-manifest.json'), 'version': 'changed-route-v2'}})
    assert compose(changed).app.tasks.read(task_id, HUMAN)['scope'] == before


class StartupCaptured(Exception):
    """Stop at the public composition boundary after parsing and validation."""


def parsed_startup(monkeypatch, main, argv):
    captured = []

    def capture(config, **options):
        captured.append((config, options))
        raise StartupCaptured()

    target = 'smi_review.server.compose' if main is review_main else 'smi_review.configuration.compose'
    with monkeypatch.context() as patch:
        patch.setattr(target, capture)
        with pytest.raises(StartupCaptured):
            main(argv)
    assert len(captured) == 1
    return captured[0]


def test_explicit_cli_overrides_and_omissions_share_validation_and_digest(tmp_path, monkeypatch, capsys):
    doc = {'version': 1, 'local': {'actor_id': 'configured-reviewer'}, 'review': {'port': 0},
           'routes': {'brightdata_keyword': {'mode': 'provider', 'enabled': True,
              'operation_authorized': True, 'source_use_authorized': True, 'credential_env': 'PILOT_KEYWORD_TOKEN'}}}
    path = write_config(tmp_path, doc)
    kept, options = parsed_startup(monkeypatch, review_main, ['--config', str(path)])
    assert options['dsn'] is None and kept.actor_id == 'configured-reviewer'
    assert kept.route('brightdata_keyword').enabled and kept.route('brightdata_keyword').operation_authorized
    changed, _ = parsed_startup(monkeypatch, review_main,
        ['--config', str(path), '--no-enable-live-discovery', '--actor', 'named-override'])
    assert changed.actor_id == 'named-override'
    assert not changed.route('brightdata_keyword').enabled and changed.route('brightdata_keyword').operation_authorized
    assert changed.digest != kept.digest
    assert PilotConfig.load(path).digest == kept.digest
    path = write_config(tmp_path, {'version': 1, 'review': {'port': 0}})
    assert review_main(['--config', str(path), '--port', '-1']) == 1
    assert 'invalid_bound:review.port' in capsys.readouterr().out


def test_file_manifest_and_actor_are_used_by_shipped_ingestion_and_legacy_flags_work(stack, tmp_path, monkeypatch, capsys):
    from test_tasks import setup_task
    tasks, campaign, evidence, manifest = setup_task(stack, tmp_path)
    path = write_config(tmp_path, {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': tasks.db.schema},
        'local': {'actor_id': 'task-marketer', 'evidence_dir': str(evidence.root)},
        'offline': {'manifest': manifest.name}})
    monkeypatch.setenv('PILOT_TEST_DATABASE', tasks.db.dsn)
    argv = ['--config', str(path), 'submit-campaign-task', campaign['campaign_id'], '--brief-id', campaign['brief_id'],
            '--purpose', 'Configured source-free task', '--request-id', 'configured-submit']
    assert ingest_main(argv) == 0
    first = json.loads(capsys.readouterr().out)
    from test_tasks import HUMAN as TASK_HUMAN
    assert tasks.read(first['task_id'], TASK_HUMAN)['scope']['route'] == 'fixture-json'
    legacy = ['--dsn', tasks.db.dsn, '--schema', tasks.db.schema, 'inspect-task', first['task_id'], '--actor', 'task-marketer']
    assert ingest_main(legacy) == 0
    assert json.loads(capsys.readouterr().out)['task_id'] == first['task_id']
    assert ingest_main(['--config', str(path), 'inspect-task', first['task_id'], '--actor', 'explicit-reviewer']) == 0
    assert json.loads(capsys.readouterr().out)['task_id'] == first['task_id']


def test_catalog_default_change_preserves_older_brief_and_new_form_defaults(stack, tmp_path, monkeypatch):
    from smi_knowledge import Catalog, KnowledgeStore
    from test_campaigns import BRIEF, CATALOG_PATH
    from test_review import running
    from test_assistant import publish
    from decisions_support import body as api_body
    from test_client_foundation import exchange
    db = stack[0]
    store, campaign = current_campaign(stack, original_input='Keep original valid catalog')
    knowledge = KnowledgeStore(db)
    document = Catalog.load(CATALOG_PATH).document
    knowledge.register_catalog(Catalog.from_document({**document, 'catalog_id': 'new-default-catalog'}), HUMAN)
    publish(stack, captured_at=BASE)
    seed_model(db)
    MonitoringStore(db).migrate()
    doc = config_document(db)
    doc['local']['catalog_id'] = 'new-default-catalog'
    doc['review']['monitoring_operator'] = True
    doc['defaults'] = {'topic_cadence_minutes': 17, 'topic_retention_hours': 72}
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    composed = compose(PilotConfig.load(write_config(tmp_path, doc)))
    with running(composed.app) as url:
        assert form(request(url, path='/investigations/new')[2], '/investigations/new')['catalog_id'] == ['new-default-catalog']
        status, _, options = exchange(url, 'GET', '/api/v1/brief-options')
        assert status == 200 and json.loads(options)['data']['default_catalog_id'] == 'new-default-catalog'
        csrf = {'X-CSRF-Token': json.loads(exchange(url)[2])['data']['csrf_token']}
        action = '/api/v1/campaigns/' + campaign['campaign_id'] + '/interpretations'
        assert exchange(url, 'POST', action, api_body(target=campaign['brief_id'], expected_head=1), headers=csrf)[0] == 200
        assert store.read_campaign(campaign['campaign_id'], HUMAN)['briefs'][0]['document']['catalog_id'] == BRIEF.catalog_id
        status, _, topics = exchange(url, 'GET', '/api/v1/monitoring/topics')
        assert status == 200
        settings = json.loads(topics)['data']['defaults']
        assert settings['cadence_minutes'] == 17 and settings['retention_hours'] == 72


def test_distinct_keyword_and_profile_secrets_reach_only_their_http_boundary(stack, tmp_path, monkeypatch):
    from test_supplementation import configured, boundary, target, profile
    from test_keyword_discovery import approved_task, proposal
    from test_live_discovery import post
    from test_tasks import WORKER
    tasks, evidence, _ = configured(stack, tmp_path)
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    doc = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': tasks.db.schema},
        'local': {'evidence_dir': str(evidence.root)}, 'routes': {
            name: {'mode': 'provider', 'enabled': True, 'operation_authorized': True,
                   'source_use_authorized': True, 'credential_env': env}
            for name, env in [('brightdata_keyword', 'PILOT_KEYWORD_TOKEN'), ('brightdata_profile', 'PILOT_PROFILE_TOKEN')]}}
    monkeypatch.setenv('PILOT_TEST_DATABASE', tasks.db.dsn)
    monkeypatch.setenv('PILOT_KEYWORD_TOKEN', 'keyword-only-sentinel')
    monkeypatch.setenv('PILOT_PROFILE_TOKEN', 'profile-only-sentinel')
    monkeypatch.setenv('BRIGHTDATA_API_TOKEN', 'wrong-legacy-profile-sentinel')
    calls = boundary(monkeypatch, [(200, [post()]), (200, [profile()])])
    composed = compose(PilotConfig.load(write_config(tmp_path, doc)))
    completed = composed.task_worker(live=True).run_one(task_id, WORKER)
    assert completed['outcome'] == 'usable_update'
    assert [r.get_header('Authorization') for r in calls] == ['Bearer keyword-only-sentinel', 'Bearer profile-only-sentinel']
    assert not any(s in json.dumps(completed) + repr(composed.live_discovery) for s in ('keyword-only-sentinel', 'profile-only-sentinel'))
    from test_bright_data import _manifest, _profile_response, _posts_response
    responses = [json.loads(_profile_response().body), json.loads(_posts_response().body)]
    calls = boundary(monkeypatch, [(200, r) for r in responses])
    result = composed.runner.ingest(_manifest(tmp_path))
    assert result['status'] == 'completed', result
    assert len(calls) == 2 and all(r.get_header('Authorization') == 'Bearer profile-only-sentinel' for r in calls)
    monkeypatch.delenv('PILOT_PROFILE_TOKEN')
    with pytest.raises(ConfigurationError, match='missing_secret:PILOT_PROFILE_TOKEN'):
        compose(composed.config)
    assert len(calls) == 2


def test_each_declared_secret_is_diagnosed_without_cross_route_substitution(tmp_path):
    doc = {'version': 1, 'routes': {
        'brightdata_keyword': {'mode': 'provider', 'credential_env': 'EXACT_KEYWORD'},
        'brightdata_profile': {'mode': 'provider', 'credential_env': 'EXACT_PROFILE'}}}
    config = PilotConfig.load(write_config(tmp_path, doc))
    result = readiness(config, environ={'EXACT_KEYWORD': 'keyword-sentinel', 'BRIGHTDATA_API_TOKEN': 'wrong-alias'})
    assert result['routes']['brightdata_keyword']['missing_prerequisites'] == []
    assert result['routes']['brightdata_profile']['missing_prerequisites'] == ['missing_secret:EXACT_PROFILE']
    invalid = readiness(config, environ={'EXACT_KEYWORD': 'keyword-sentinel', 'EXACT_PROFILE': 'invalid secret sentinel'})
    assert invalid['routes']['brightdata_profile']['missing_prerequisites'] == ['invalid_secret:EXACT_PROFILE']
    assert not any(s in json.dumps(invalid) for s in ('keyword-sentinel', 'invalid secret sentinel', 'wrong-alias'))
    missing_database = config.override({'database': {'url_env': 'EXACT_DATABASE'}})
    projection = readiness(missing_database, environ={})
    assert 'missing_secret:EXACT_DATABASE' in projection['routes']['model']['missing_prerequisites']
    with pytest.raises(ConfigurationError, match='missing_secret:EXACT_PROFILE'):
        compose(config, environ={'EXACT_KEYWORD': 'keyword-sentinel', 'BRIGHTDATA_API_TOKEN': 'wrong-alias'})
    assert config.digest == PilotConfig.load(tmp_path / 'pilot.toml').digest


def test_accounting_basis_and_binding_mismatch_are_safe_local_diagnostics(stack, tmp_path, monkeypatch):
    from smi_ingestion.evidence_sets import ActorContext
    from smi_ingestion.evidence import EvidenceError
    db = stack[0]
    current_campaign(stack)
    costs = seed_model(db, basis='provider_reported')
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    doc = config_document(db)
    config = PilotConfig.load(write_config(tmp_path, doc))
    assert 'cost_scope_basis_mismatch' in readiness(config)['routes']['model']['missing_prerequisites']
    with pytest.raises(EvidenceError, match='cost_scope_not_found'):
        UsageAccounting(db, 'other-workspace').scope('pilot-model', ActorContext('other-workspace', 'reader', 'human'))
    assert costs.scope('pilot-model', HUMAN)['scope_id'] == 'pilot-model'
    start, end = (BASE - timedelta(days=1)).isoformat(), (BASE + timedelta(days=1)).isoformat()
    for scope in ('bound-x', 'expected-x'):
        costs.configure_scope(CostScope(scope, 'x', 'recent-search', 'metered', 'USD', start, end,
            unit='declared-post-bound', unit_rate='1', rate_version='fixture-only', measurement_basis='provider_reported'), HUMAN)
        costs.configure_ceiling(scope, HUMAN, amount=100, currency='USD', period_start=start, period_end=end)
    costs.configure_route('x-recent-search', 'bound-x', HUMAN, max_units=10)
    config = config.override({'routes': {'x_recent': {'mode': 'provider', 'enabled': True,
        'scope_id': 'expected-x', 'credential_env': 'EXACT_X', 'operation_authorized': True, 'source_use_authorized': True}}})
    before = costs.allowance('bound-x', HUMAN)
    result = readiness(config, environ={'PILOT_TEST_DATABASE': db.dsn, 'EXACT_X': 'provider-handle-sentinel'})
    assert 'cost_route_binding_mismatch' in result['routes']['x_recent']['missing_prerequisites']
    assert result['routes']['x_recent']['live_acceptance'] == 'unverified'
    assert not any(s in json.dumps(result) for s in ('bound-x', 'expected-x', 'provider-handle-sentinel'))
    assert costs.allowance('bound-x', HUMAN) == before


def test_simulated_source_configuration_uses_installed_fixtures_or_rejects(tmp_path):
    config = PilotConfig.from_document({'version': 1, 'routes': {'brightdata_keyword': {'enabled': True}}})
    assert 'offline_keyword_fixture_required' in readiness(config)['routes']['brightdata_keyword']['missing_prerequisites']
    with pytest.raises(ConfigurationError, match='fixture_required:routes.brightdata_keyword'):
        compose(config)
    configured = PilotConfig.from_document({'version': 1, 'routes': {'brightdata_keyword': {'enabled': True}},
        'offline': {'manifest': str(ROOT / 'examples/synthetic/keyword-discovery-manifest.json')}})
    assert compose(configured).app.tasks.route.capability()['route'] == 'offline-keyword-json'
    bad = tmp_path / 'bad-route.json'
    bad.write_text((ROOT / 'examples/synthetic/json-manifest.json').read_text())
    with pytest.raises(ConfigurationError, match='incompatible_route_mode'):
        compose(configured.override({'offline': {'manifest': str(bad)}}))


def test_digest_excludes_secret_values_and_includes_effective_paths_and_flags(tmp_path):
    config = PilotConfig.from_document({'version': 1, 'routes': {'email': {'credential_env': 'EXACT_EMAIL'}}}, base=tmp_path)
    assert compose(config, environ={'EXACT_EMAIL': 'secret-one'}).config.digest == compose(config, environ={'EXACT_EMAIL': 'secret-two'}).config.digest
    moved = PilotConfig.from_document({'version': 1, 'routes': {'email': {'credential_env': 'EXACT_EMAIL'}}}, base=tmp_path / 'moved')
    assert config.digest != moved.digest
    assert config.digest != config.override({'review': {'monitoring_operator': True}}).digest
    assert str(tmp_path) not in repr(config) + json.dumps(readiness(config, environ={'EXACT_EMAIL': 'secret-one'}))


def test_configured_profile_without_reference_never_falls_back_to_keyword_secret(stack, tmp_path, monkeypatch):
    from test_supplementation import configured, boundary, target
    from test_keyword_discovery import approved_task, proposal
    from test_live_discovery import post
    from test_tasks import WORKER
    tasks, evidence, _ = configured(stack, tmp_path)
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    doc = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': tasks.db.schema},
        'local': {'evidence_dir': str(evidence.root)}, 'routes': {
            'brightdata_keyword': {'mode': 'provider', 'enabled': True, 'operation_authorized': True,
                'source_use_authorized': True, 'credential_env': 'EXACT_KEYWORD'},
            'brightdata_profile': {'mode': 'provider', 'enabled': True, 'operation_authorized': True,
                'source_use_authorized': True}}}
    monkeypatch.setenv('PILOT_TEST_DATABASE', tasks.db.dsn)
    monkeypatch.setenv('EXACT_KEYWORD', 'keyword-only-sentinel')
    calls = boundary(monkeypatch, [(200, [post()])])
    composed = compose(PilotConfig.load(write_config(tmp_path, doc)))
    result = composed.task_worker(live=True).run_one(task_id, WORKER)
    assert result['plan']['steps'][1]['reason'] == 'profile_supplementation_authorization_required'
    assert len(calls) == 1 and calls[0].get_header('Authorization') == 'Bearer keyword-only-sentinel'
    assert 'credential_reference_required' in composed.readiness()['routes']['brightdata_profile']['missing_prerequisites']


@pytest.mark.parametrize('section,reason', [
    ({'offline': {'version': 3}}, 'invalid_text:offline.version'),
    ({'offline': {'limits': {'max_requests': True}}}, 'invalid_bound:offline.limits.max_requests'),
    ({'monitoring': {'volume': {'minimum_baseline_posts': 1, 'minimum_increase_posts': 1, 'minimum_ratio': 1}}}, 'invalid_owner_configuration:monitoring.volume'),
    ({'routes': {'x_recent': {'mode': 'provider', 'fixture': 'private-source-handle'}}}, 'incompatible_fixture:routes.x_recent'),
    ({'routes': {'model': {'contract': {**CONTRACT, 'model_contract_version': ['invalid']}}}}, 'invalid_text:routes.model.contract.model_contract_version'),
    ({'routes': {'model': {'contract': {**CONTRACT, 'max_input_tokens': 0}}}}, 'invalid_owner_configuration:routes.model.contract'),
    ({'routes': {'model': {'criteria': [{**CRITERION, 'required': 1}]}}}, 'invalid_owner_configuration:routes.model.criteria'),
    ({'routes': {'model': {'criteria': [CRITERION, CRITERION]}}}, 'invalid_simulation_criteria:routes.model'),
])
def test_nested_invalid_settings_fail_shipped_startup_before_io(tmp_path, capsys, section, reason):
    path = write_config(tmp_path, {'version': 1, **section})
    assert review_main(['--config', str(path)]) == 1
    output = capsys.readouterr().out
    assert reason in output and 'private-source-handle' not in output


def test_accounting_allowance_is_a_local_readiness_prerequisite(stack, tmp_path, monkeypatch):
    db = stack[0]
    store, campaign = current_campaign(stack)
    costs = seed_model(db)
    scope = costs.scope('pilot-model', HUMAN)
    costs.configure_ceiling('pilot-model', HUMAN, amount='0', currency='USD',
        period_start=scope['period_start'], period_end=scope['period_end'])
    doc = config_document(db)
    doc['local']['catalog_id'] = store.read_campaign(campaign['campaign_id'], HUMAN)['briefs'][0]['document']['catalog_id']
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    projection = readiness(PilotConfig.load(write_config(tmp_path, doc)))
    assert projection['routes']['model']['missing_prerequisites'] == ['cost_allowance_exhausted']
    assert costs.list(HUMAN) == []


def test_file_edits_preserve_recorded_window_and_schedule_occurrence_scope(stack, tmp_path, monkeypatch):
    from test_schedules import scheduled, config as schedule_settings
    from test_tasks import HUMAN as TASK_HUMAN, WORKER
    from test_recent_monitoring import configured, OPERATOR, END
    owner, tasks, evidence, _ = scheduled(stack, tmp_path)
    owner.configure(schedule_settings(), TASK_HUMAN, expected_version=0)
    occurrence = owner.tick(WORKER)['created_occurrences'][0]
    recorded = owner.read_occurrence(occurrence['occurrence_id'], TASK_HUMAN)
    task_scope = tasks.read(occurrence['task_id'], TASK_HUMAN)['scope']
    recent = configured(stack, tmp_path)
    window = recent.poll('cushion', END, OPERATOR)
    original = recent.read_window(window['window_id'], OPERATOR)
    monkeypatch.setenv('PILOT_TEST_DATABASE', tasks.db.dsn)
    doc = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': tasks.db.schema},
        'local': {'actor_id': TASK_HUMAN.actor_id, 'evidence_dir': str(evidence.root)},
        'defaults': {'topic_cadence_minutes': 17, 'topic_retention_hours': 72},
        'offline': {'manifest': str(ROOT / 'examples/synthetic/json-manifest.json'), 'version': 'successor-route'}}
    composed = compose(PilotConfig.load(write_config(tmp_path, doc)))
    assert composed.app.schedules.read_occurrence(occurrence['occurrence_id'], TASK_HUMAN)['context'] == recorded['context']
    assert composed.app.tasks.read(occurrence['task_id'], TASK_HUMAN)['scope'] == task_scope
    reopened = composed.app.recent.read_window(window['window_id'], OPERATOR)
    for field in ('topic_revision_id', 'configuration', 'window_start', 'window_end', 'coverage', 'acquisition'):
        assert reopened[field] == original[field]
    assert composed.app.schedules.read(TASK_HUMAN)['version'] == 1


@pytest.mark.parametrize('entrypoint', ['loader', 'review', 'ingestion'])
def test_parser_recursion_is_sanitized_at_loader_and_shipped_entrypoints(tmp_path, entrypoint):
    path = tmp_path / 'nested-private-path.toml'
    content = 'version = 1\nx = ' + '[' * 30000 + '0' + ']' * 30000 + '\n'
    assert len(content.encode()) == 60018
    path.write_text(content)
    if entrypoint == 'loader':
        with pytest.raises(ConfigurationError, match='^configuration_unreadable:configuration$') as raised:
            PilotConfig.load(path)
        output = str(raised.value)
    else:
        module, command = ('smi_review', []) if entrypoint == 'review' else ('smi_ingestion.cli', ['readiness'])
        result = subprocess.run([sys.executable, '-m', module, '--config', str(path), *command],
            cwd=ROOT, capture_output=True, text=True, timeout=15)
        assert result.returncode == 1
        output = result.stdout + result.stderr
        assert 'configuration_unreadable' in output
    assert not any(value in output for value in ('Traceback', 'RecursionError', str(path), content, 'x = ['))


@pytest.mark.parametrize('full,abbreviation,disabled', [
    ('--no-enable-live-discovery', '--no-enable-live', 'enabled'),
    ('--no-authorize-live-operation', '--no-authorize-live-op', 'operation_authorized'),
    ('--no-authorize-source-use', '--no-authorize-source', 'source_use_authorized'),
])
def test_parsed_flag_negative_live_abbreviations_keep_independent_overrides(tmp_path, monkeypatch, full, abbreviation, disabled):
    doc = {'version': 1, 'routes': {'brightdata_keyword': {'mode': 'provider', 'enabled': True,
        'operation_authorized': True, 'source_use_authorized': True}}}
    path = write_config(tmp_path, doc)
    argv = ['--config', str(path), 'run-live-discovery-task', 'task-placeholder']
    omitted, _ = parsed_startup(monkeypatch, ingest_main, argv)
    complete, _ = parsed_startup(monkeypatch, ingest_main, [*argv, full])
    abbreviated, _ = parsed_startup(monkeypatch, ingest_main, [*argv, abbreviation])
    for gate in ('enabled', 'operation_authorized', 'source_use_authorized'):
        assert getattr(omitted.route('brightdata_keyword'), gate) is True
        assert getattr(complete.route('brightdata_keyword'), gate) is (gate != disabled)
        assert getattr(abbreviated.route('brightdata_keyword'), gate) is (gate != disabled)
    assert complete.digest == abbreviated.digest != omitted.digest


def test_parsed_flag_legacy_positive_live_abbreviations_preserve_enablement(monkeypatch):
    monkeypatch.setenv('BRIGHT_DATA_API_TOKEN', 'synthetic-test-token')
    argv = ['run-live-discovery-task', 'task-placeholder']
    omitted, _ = parsed_startup(monkeypatch, ingest_main, argv)
    complete, _ = parsed_startup(monkeypatch, ingest_main, [*argv,
        '--enable-live-discovery', '--authorize-live-operation', '--authorize-source-use'])
    abbreviated, _ = parsed_startup(monkeypatch, ingest_main, [*argv,
        '--enable-live', '--authorize-live-op', '--authorize-source'])
    for gate in ('enabled', 'operation_authorized', 'source_use_authorized'):
        assert getattr(omitted.route('brightdata_keyword'), gate) is False
        assert getattr(complete.route('brightdata_keyword'), gate) is True
        assert getattr(abbreviated.route('brightdata_keyword'), gate) is True
    assert complete.digest == abbreviated.digest != omitted.digest


def test_parsed_flag_review_scalar_abbreviations_match_full_overrides(tmp_path, monkeypatch, capsys):
    path = write_config(tmp_path, {'version': 1, 'local': {'actor_id': 'file-reviewer'}, 'review': {'port': 1234}})
    argv = ['--config', str(path)]
    omitted, _ = parsed_startup(monkeypatch, review_main, argv)
    complete, _ = parsed_startup(monkeypatch, review_main, [*argv, '--port', '4567', '--actor', 'override-reviewer'])
    abbreviated, _ = parsed_startup(monkeypatch, review_main, [*argv, '--por', '4567', '--act', 'override-reviewer'])
    assert (omitted.port, omitted.actor_id) == (1234, 'file-reviewer')
    assert (complete.port, complete.actor_id) == (4567, 'override-reviewer')
    assert (abbreviated.port, abbreviated.actor_id) == (4567, 'override-reviewer')
    assert complete.digest == abbreviated.digest != omitted.digest
    for flag in ('--port', '--por'):
        assert review_main([*argv, flag, '-1']) == 1
        assert 'invalid_bound:review.port' in capsys.readouterr().out


@pytest.mark.parametrize('full,abbreviation,field', [
    ('--no-schedule-operator', '--no-schedule-op', 'schedule_operator'),
    ('--no-monitoring-operator', '--no-monitoring-op', 'monitoring_operator'),
])
def test_parsed_flag_review_boolean_abbreviations_match_full_overrides(tmp_path, monkeypatch, full, abbreviation, field):
    path = write_config(tmp_path, {'version': 1, 'review': {'schedule_operator': True, 'monitoring_operator': True}})
    argv = ['--config', str(path)]
    omitted, _ = parsed_startup(monkeypatch, review_main, argv)
    complete, _ = parsed_startup(monkeypatch, review_main, [*argv, full])
    abbreviated, _ = parsed_startup(monkeypatch, review_main, [*argv, abbreviation])
    assert getattr(omitted, field) is True
    assert getattr(complete, field) is False and getattr(abbreviated, field) is False
    assert complete.digest == abbreviated.digest != omitted.digest


def test_parsed_flag_ingestion_connection_and_limit_abbreviations_match_full_overrides(tmp_path, monkeypatch):
    path = write_config(tmp_path, {'version': 1, 'database': {'schema': 'file_schema'},
        'local': {'evidence_dir': 'file-evidence'}, 'offline': {'limits': {'max_records': 20, 'max_requests': 7, 'max_bytes': 2048}}})
    dsn = 'postgresql://test:test-only@127.0.0.1:6544/override'
    argv = ['--config', str(path)]
    omitted, options = parsed_startup(monkeypatch, ingest_main, [*argv, 'ingest', 'unused-manifest.json'])
    complete, full_options = parsed_startup(monkeypatch, ingest_main, [*argv, '--dsn', dsn, '--schema', 'override_schema',
        '--evidence-dir', str(tmp_path / 'explicit-evidence'), 'ingest', 'unused-manifest.json',
        '--max-records', '5', '--max-requests', '3', '--max-bytes', '1024'])
    abbreviated, short_options = parsed_startup(monkeypatch, ingest_main, [*argv, '--ds', dsn, '--sch', 'override_schema',
        '--evidence-d', str(tmp_path / 'explicit-evidence'), 'ingest', 'unused-manifest.json',
        '--max-rec', '5', '--max-req', '3', '--max-b', '1024'])
    assert options['dsn'] is None and omitted.database_schema == 'file_schema'
    assert (omitted.limits.max_records, omitted.limits.max_requests, omitted.limits.max_bytes) == (20, 7, 2048)
    for config, options in ((complete, full_options), (abbreviated, short_options)):
        assert options['dsn'] == dsn and config.database_schema == 'override_schema'
        assert config.evidence_dir == tmp_path / 'explicit-evidence'
        assert (config.limits.max_records, config.limits.max_requests, config.limits.max_bytes) == (5, 3, 1024)
    assert complete.digest == abbreviated.digest != omitted.digest


@pytest.mark.parametrize('command,actor', [
    (['import-snapshot', 'unused.json'], 'local-builder'),
    (['start-campaign', 'unused.json', '--request-id', 'request'], 'local-marketer'),
    (['save-proposal', 'unused.json', '--request-id', 'request'], 'local-assistant'),
])
def test_command_defaults_and_environment_remain_legacy_when_options_omitted(tmp_path, monkeypatch, command, actor):
    dsn = 'postgresql://test:test-only@127.0.0.1:6544/legacy'
    monkeypatch.setenv('SMI_DATABASE_URL', dsn)
    monkeypatch.setenv('SMI_DATABASE_SCHEMA', 'legacy_schema')
    monkeypatch.setenv('SMI_EVIDENCE_DIR', str(tmp_path / 'legacy-evidence'))
    config, options = parsed_startup(monkeypatch, ingest_main, command)
    assert config.actor_id == actor and options['dsn'] == dsn
    assert config.database_schema == 'legacy_schema'
    assert config.evidence_dir == tmp_path / 'legacy-evidence'


@pytest.mark.parametrize('entrypoint', ['loader', 'review', 'ingestion'])
def test_integer_conversion_failure_is_sanitized_at_shipped_boundaries(tmp_path, entrypoint):
    path = tmp_path / 'integer-private-path.toml'
    content = 'version = 1\n[review]\nport = ' + '9' * 5000 + '\n'
    assert len(content.encode()) < 65536
    path.write_text(content)
    if entrypoint == 'loader':
        with pytest.raises(ConfigurationError, match='^configuration_unreadable:configuration$') as raised:
            PilotConfig.load(path)
        output = str(raised.value)
    else:
        module, command = ('smi_review', []) if entrypoint == 'review' else ('smi_ingestion.cli', ['readiness'])
        result = subprocess.run([sys.executable, '-m', module, '--config', str(path), *command],
            cwd=ROOT, capture_output=True, text=True, timeout=15)
        assert result.returncode == 1
        output = result.stdout + result.stderr
        assert 'configuration_unreadable' in output
        if entrypoint == 'ingestion':
            assert json.loads(result.stdout)['prerequisite'] == 'configuration'
    assert not any(value in output for value in ('Traceback', 'ValueError', str(path), content, '9' * 50))


def deep_directory(tmp_path):
    directory = tmp_path
    while len(str(directory)) <= 320:
        directory /= 'path-segment-' + 'x' * 45
    directory.mkdir(parents=True)
    return directory


@pytest.mark.parametrize('scenario', ['evidence-override', 'review-manifest', 'ingestion-manifest',
                                      'fixture-override', 'file-evidence', 'file-fixture'])
def test_long_filesystem_paths_reach_shipped_composition(tmp_path, monkeypatch, scenario):
    directory = deep_directory(tmp_path)
    manifest = directory / 'manifest.json'
    manifest.write_text((ROOT / 'examples/synthetic/json-manifest.json').read_text())
    fixture = directory / 'recent.json'
    fixture.write_text(json.dumps({'coverage': 'complete', 'records': []}))
    evidence = directory / 'captures'
    doc = {'version': 1}
    if scenario == 'file-evidence':
        doc['local'] = {'evidence_dir': str(evidence)}
    if scenario == 'file-fixture':
        doc['routes'] = {'x_recent': {'enabled': True, 'fixture': str(fixture)}}
    path = write_config(tmp_path, doc)
    argv = ['--config', str(path)]
    main = review_main
    if scenario == 'evidence-override':
        main = ingest_main
        argv += ['--evidence-dir', str(evidence), 'inspect-task', 'unused-task']
    elif scenario == 'review-manifest':
        argv += ['--offline-manifest', str(manifest)]
    elif scenario == 'ingestion-manifest':
        main = ingest_main
        argv += ['save-proposal', 'unused.json', '--request-id', 'request', '--offline-manifest', str(manifest)]
    elif scenario == 'fixture-override':
        argv += ['--recent-x-fixture', str(fixture)]
    config, _ = parsed_startup(monkeypatch, main, argv)
    if scenario in ('evidence-override', 'file-evidence'):
        assert config.evidence_dir == evidence
    elif 'manifest' in scenario:
        assert config.offline_route.manifest_path == manifest
    else:
        assert config.route('x_recent').fixture == fixture
    if scenario.startswith('file-'):
        assert config.digest == PilotConfig.load(path).digest
        if scenario == 'file-evidence':
            doc['local']['evidence_dir'] = str(evidence.relative_to(tmp_path))
        else:
            doc['routes']['x_recent']['fixture'] = str(fixture.relative_to(tmp_path))
        assert PilotConfig.from_document(doc, base=tmp_path).digest == config.digest
    else:
        assert config.digest != PilotConfig.load(path).digest


def test_deep_cwd_default_evidence_path_reaches_database_operation(tmp_path, monkeypatch, capsys):
    directory = deep_directory(tmp_path)
    monkeypatch.chdir(directory)
    monkeypatch.delenv('SMI_EVIDENCE_DIR', raising=False)
    argv = ['--dsn', 'postgresql://test:test-only@127.0.0.1:1/unavailable?connect_timeout=1', 'migrate']
    assert ingest_main(argv) == 1
    assert json.loads(capsys.readouterr().out)['code'] == 'database_error'
    assert not (directory / '.evidence').exists()


@pytest.mark.parametrize('field', ['evidence', 'manifest', 'fixture'])
@pytest.mark.parametrize('value', [42, '   ', 'bad\npath'])
def test_path_validation_retains_type_nonblank_and_control_checks(field, value):
    doc = {'version': 1}
    if field == 'evidence':
        doc['local'] = {'evidence_dir': value}
    elif field == 'manifest':
        doc['offline'] = {'manifest': value}
    else:
        doc['routes'] = {'x_recent': {'fixture': value}}
    with pytest.raises(ConfigurationError, match='invalid_text'):
        PilotConfig.from_document(doc)


def test_path_validation_does_not_widen_short_identifier_bounds():
    with pytest.raises(ConfigurationError, match='invalid_text:local.actor_id'):
        PilotConfig.from_document({'version': 1, 'local': {'actor_id': 'x' * 201}})


@pytest.mark.parametrize('bounds', [None, {}, {'max_requests': 3}, {'max_pages': 2},
                                   {'max_bytes': 512}, {'max_records': 7}])
def test_partial_limits_preserve_each_consumers_omitted_defaults(bounds):
    manifest = ROOT / 'examples/synthetic/json-manifest.json'
    doc = {'version': 1, 'offline': {'manifest': str(manifest)}}
    if bounds is not None:
        doc['offline']['limits'] = bounds
    config = PilotConfig.from_document(doc)
    supplied = bounds or {}
    assert config.limits.max_requests == config.offline_route.limits.max_requests == supplied.get('max_requests', 10)
    assert config.limits.max_pages == config.offline_route.limits.max_pages == supplied.get('max_pages', 10)
    assert config.limits.max_bytes == config.offline_route.limits.max_bytes == supplied.get('max_bytes', 1048576)
    assert config.limits.max_records == supplied.get('max_records', 100)
    assert config.offline_route.limits.max_records == supplied.get('max_records', 10)


def test_partial_limits_retain_task_owner_hard_caps():
    with pytest.raises(ConfigurationError, match='invalid_owner_configuration:offline'):
        PilotConfig.from_document({'version': 1, 'offline': {
            'manifest': str(ROOT / 'examples/synthetic/json-manifest.json'), 'limits': {'max_records': 101}}})


@pytest.mark.parametrize('occupied', [False, True])
def test_composition_and_its_readiness_do_not_materialize_unused_storage(tmp_path, occupied):
    root = tmp_path / 'unused-captures'
    if occupied:
        root.write_text('occupied storage sentinel')
    config = PilotConfig.from_document({'version': 1, 'local': {'evidence_dir': str(root)}})
    composed = compose(config, environ={})
    assert root.exists() is occupied
    assert composed.readiness()['configuration_digest'] == config.digest
    assert root.exists() is occupied
    if occupied:
        assert root.read_text() == 'occupied storage sentinel'


@pytest.mark.parametrize('occupied', [False, True])
def test_configuration_free_server_reaches_serving_without_payload_storage(tmp_path, monkeypatch, occupied):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('SMI_EVIDENCE_DIR', raising=False)
    root = tmp_path / '.evidence'
    if occupied:
        root.write_text('occupied storage sentinel')
    serving = []
    def serve(app, port):
        serving.append((app.actor.actor_id, port))
        raise KeyboardInterrupt()
    monkeypatch.setattr('smi_review.server.make_server', serve)
    assert review_main(['--port', '0']) == 0
    assert serving == [('local-marketer', 0)]
    assert root.exists() is occupied
    if occupied:
        assert root.read_text() == 'occupied storage sentinel'


@pytest.mark.parametrize('command', [['inspect-task', '11111111-1111-1111-1111-111111111111'], ['migrate'], ['readiness']])
@pytest.mark.parametrize('occupied', [False, True])
def test_non_evidence_cli_paths_do_not_require_or_create_payload_storage(tmp_path, monkeypatch, capsys, command, occupied):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('SMI_EVIDENCE_DIR', raising=False)
    root = tmp_path / '.evidence'
    if occupied:
        root.write_text('occupied storage sentinel')
    result = ingest_main(['--dsn', 'postgresql://test:test-only@127.0.0.1:1/unavailable?connect_timeout=1', *command])
    output = json.loads(capsys.readouterr().out)
    if command == ['readiness']:
        assert result == 0 and 'configuration_digest' in output
    else:
        assert result == 1 and output['code'] == 'database_error'
    assert root.exists() is occupied
    if occupied:
        assert root.read_text() == 'occupied storage sentinel'


def test_ingestion_and_worker_use_configured_roots_and_preserve_admitted_limits(stack, tmp_path, monkeypatch, capsys):
    from test_tasks import setup_task, submit, HUMAN as TASK_HUMAN, WORKER
    tasks, campaign, _, manifest = setup_task(stack, tmp_path)
    original = submit(tasks, campaign, request_id='original')
    prior = tasks.read(original['task_id'], TASK_HUMAN)
    ingest_root, worker_root = tmp_path / 'configured-ingest', tmp_path / 'configured-worker'
    doc = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': tasks.db.schema},
        'local': {'actor_id': TASK_HUMAN.actor_id, 'evidence_dir': str(ingest_root)},
        'offline': {'manifest': str(manifest), 'limits': {'max_requests': 3, 'max_pages': 2}}}
    monkeypatch.setenv('PILOT_TEST_DATABASE', tasks.db.dsn)
    path = write_config(tmp_path, doc)
    composed = compose(PilotConfig.load(path))
    assert not ingest_root.exists()
    admitted = composed.app.tasks.submit_campaign(campaign['campaign_id'], composed.app.actor,
        brief_id=campaign['brief_id'], purpose='Configured bounded fixture', request_id='configured')
    saved = tasks.read(admitted['task_id'], TASK_HUMAN)
    assert saved['limits']['max_requests'] == 3 and saved['limits']['max_records'] == 10
    assert saved['limits']['max_pages'] == 2
    assert ingest_main(['--config', str(path), 'ingest', str(manifest)]) == 0
    ingested = json.loads(capsys.readouterr().out)
    assert ingested['status'] == 'completed'
    assert composed.evidence.run(ingested['run_id'])['limits']['max_pages'] == 2
    assert any(p.is_file() for p in ingest_root.rglob('*'))
    successor = composed.config.override({'local': {'evidence_dir': str(worker_root)}, 'offline': {'limits': {'max_records': 7}}})
    worker_composition = compose(successor)
    assert not worker_root.exists()
    assert worker_composition.app.tasks.read(admitted['task_id'], TASK_HUMAN)['limits'] == saved['limits']
    completed = worker_composition.task_worker().run_one(admitted['task_id'], WORKER)
    assert completed['outcome'] == 'usable_update'
    assert any(p.is_file() for p in worker_root.rglob('*'))
    unchanged = tasks.read(original['task_id'], TASK_HUMAN)
    assert unchanged['scope'] == prior['scope'] and unchanged['limits'] == prior['limits']
