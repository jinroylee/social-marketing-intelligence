"""M2 AC3 to AC5 and AC7 to AC9: the five features with a selected model and endpoint.

Rows: E2, E5 to E12, E37 (the Python route), E47 to E51, E53, E56, E57 and E64. `tests/fixtures/m2/base-features.json` is the committed record of the state before M2.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from m2_support import (CREDENTIAL, FEATURES, INSTALLED, INSTALLED_VERSION, N, USAGE, V, W, EndpointConnection, Features, file_f, file_g, provider_scope, route_f)
from smi_ingestion.evidence import EvidenceError
from smi_monitoring.semantic import ControversyThreshold
from smi_monitoring.semantic import method as controversy_method
from smi_monitoring.semantic.shift import SemanticShiftDefinition
from smi_monitoring.semantic.shift import codes as shift_codes
from smi_monitoring.semantic.shift import method as shift_method
from smi_monitoring.semantic.store import fingerprint
from test_campaigns import BRIEF
from test_publications import HUMAN
from test_recent_monitoring import no_external_io as recent_no_external_io

pytestmark = pytest.mark.clock_sensitive

no_external_io = recent_no_external_io
BASE_FEATURES = json.loads((Path(__file__).parent / 'fixtures/m2/base-features.json').read_text())
DEFAULT = 'https://api.openai.com/v1'
KEYS = ('endpoint', 'model_contract')
CONVERSATIONAL = ('criteria', 'ranking', 'answer')
MONITORING = ('controversy', 'shift')


@pytest.fixture
def features(stack, tmp_path):
    return Features(stack, tmp_path)


@pytest.fixture
def connection(features):
    return EndpointConnection(features.answer)


def marks(row) -> dict:
    return {name: row['configuration'][name] for name in KEYS if name in row['configuration']}


def disposition(features, app, feature, request_id, window=None) -> str:
    window = window or features.window
    if feature == 'controversy':
        return app.semantic_alerts.detect_with_disposition(window, app.actor, request_id=request_id)['status']
    return app.semantic_shift.assess_with_disposition(window, features.baseline, app.actor, request_id=request_id)['status']


@pytest.mark.parametrize('feature', FEATURES)
def test_e5_e6_each_feature_calls_the_endpoint_and_stores_both_values(features, connection, feature):
    app = features.app(file_g(features.db), connection, V)
    attempt = features.run(app, feature)
    assert attempt.outcome == ('succeeded', None) and len(connection.calls) == 1
    call = connection.calls[0]
    assert (call['host'], call['port'], call['method'], call['path']) == ('gateway.example.com', 8443, 'POST', '/openai/v1/responses')
    assert call['headers']['Authorization'] == f'Bearer {CREDENTIAL}' and call['body']['model'] == 'gpt-5.5'
    stored = attempt.row['configuration']
    assert marks(attempt.row) == {'endpoint': N, 'model_contract': 'operator_declared'}
    assert (stored['model'], stored['model_version'], stored['model_contract_version']) == ('gpt-5.5', 'gpt-5.5', None)
    assert features.admission(attempt) == 'settled'


@pytest.mark.parametrize('feature', FEATURES)
def test_e7_the_claim_holds_both_values(features, connection, feature):
    app = features.app(file_g(features.db), connection, V)
    table = FEATURES[feature]

    class Stopped:
        """A transport that stops the process at the first check after the claim."""

        enabled = True

        @property
        def execution_mode(self):
            if features.rows(f"SELECT 1 FROM {table} WHERE status='in_progress'"):  # noqa: S608
                raise KeyboardInterrupt
            return 'provider'

    owner = {'answer': app.assistant, 'controversy': app.semantic_alerts, 'shift': app.semantic_shift}.get(feature, app.campaigns)
    owner.model_transport = Stopped()
    with pytest.raises(KeyboardInterrupt):
        features.run(app, feature)
    row = features.newest(feature)
    assert marks(row) == {'endpoint': N, 'model_contract': 'operator_declared'} and row['configuration']['model'] == 'gpt-5.5'
    assert row['operation_id'] is None and connection.calls == []
    path = {'criteria': f'/interpretations/{row["id"]}', 'answer': f'/answers/{row["id"]}',
            'ranking': f'/campaigns/{features.campaign["campaign_id"]}/comparisons'}.get(feature)
    if path:
        response = app.api.handle('GET', '/api/v1' + path)
        assert response.status == 200 and b'in_progress' in response.body and b'unreadable' not in response.body
        assert b'"endpoint"' not in response.body


@pytest.mark.parametrize('feature', FEATURES)
@pytest.mark.parametrize(('references', 'expected', 'host'), [
    (('endpoint_env',), {'endpoint': N}, 'gateway.example.com'), (('model_env',), {'model_contract': 'operator_declared'}, 'api.openai.com')])
def test_e8_one_reference_gives_one_value(features, connection, feature, references, expected, host):
    attempt = features.run(features.app(file_g(features.db, references=references), connection, V), feature)
    assert marks(attempt.row) == expected and [call['host'] for call in connection.calls] == [host]
    assert connection.calls[0]['path'] == ('/openai/v1/responses' if 'endpoint' in expected else '/v1/responses')
    assert attempt.row['configuration']['model_contract_version'] == (INSTALLED_VERSION if 'endpoint' in expected else None)


@pytest.mark.parametrize('environ', [None, W])
def test_e2_e9_e11_e56_the_installed_model_and_address_change_nothing(features, connection, environ):
    app = features.app(file_f(features.db) if environ is None else file_g(features.db), connection, environ or V)
    assert features.record(app) == BASE_FEATURES
    assert {(call['host'], call['port'], call['path'], call['body']['model']) for call in connection.calls} == {('api.openai.com', None, '/v1/responses', INSTALLED)}
    for text in (json.dumps(BASE_FEATURES), *features.texts()):
        assert '"endpoint"' not in text and 'model_contract"' not in text and '"verified"' not in text


@pytest.mark.parametrize('feature', MONITORING)
def test_e9_e11_a_window_of_file_f_is_a_duplicate(features, connection, feature):
    first = features.run(features.app(file_f(features.db), connection), feature, 'old')
    assert len(connection.calls) == 1
    for document, environ in ((file_f(features.db), None), (file_g(features.db), W), (file_g(features.db), {**W, 'LLM_ENDPOINT': DEFAULT + '/'})):
        app = features.app(document, connection, environ)
        assert [disposition(features, app, feature, request_id) for request_id in ('old', 'new')] == ['duplicate', 'duplicate']
        assert features.run(app, feature, 'another').row == first.row
    assert len(connection.calls) == 1


def test_e10_the_assessment_digests_of_the_base(features, connection):
    window, baseline = '00000000-0000-4000-8000-000000000001', '00000000-0000-4000-8000-000000000002'
    definition = SemanticShiftDefinition(5, 25, 20, 10)

    def controversy(window):
        return fingerprint({'window': window, 'method': controversy_method.method_document(ControversyThreshold(1, 1), controversy_method.LIVE_PAGE_VERSION),
                            'configuration': route_f().configuration()})

    def shift(window, baseline):
        return fingerprint({'detection': window, 'baseline': baseline, 'method': shift_method.method_document(definition, shift_codes.LIVE_PAGE),
                            'configuration': route_f().configuration()})
    assert controversy(window) == 'd47d2d530d344065ec2bcfaa7ce89d466969aa25902ff946bf37513ded9b253b'
    assert shift(window, baseline) == 'b470f8d5a548c1b330bb88ad458650d68522b948d530ac5e761d9f5084222682'
    # The owners store the digest of the same document.
    app = features.app(file_f(features.db), connection)
    assert features.run(app, 'controversy').row['assessment_digest'] == controversy(features.window)
    assert features.run(app, 'shift').row['assessment_digest'] == shift(features.window, features.baseline)


@pytest.mark.parametrize('feature', MONITORING)
@pytest.mark.parametrize('change', [{'LLM_ENDPOINT': N}, {'LLM_MODEL': 'gpt-5.5'}])
def test_e12_another_endpoint_or_model_is_another_assessment(features, connection, feature, change):
    first = features.run(features.app(file_g(features.db), connection, W), feature, 'old')
    app = features.app(file_g(features.db), connection, {**W, **change})
    with pytest.raises(EvidenceError, match='semantic_request_conflict|semantic_shift_request_conflict') as caught:
        features.run(app, feature, 'old')
    assert len(connection.calls) == 1, caught.value
    second = features.run(app, feature, 'new')
    assert second.outcome == ('succeeded', None) and len(connection.calls) == 2
    assert second.row['id'] != first.row['id'] and second.row['assessment_digest'] != first.row['assessment_digest']


def repair(features, attempt) -> None:
    """Reconcile the failed operation with a final report, and recover the meter."""
    oid, costs = str(attempt.row['operation_id']), features.costs
    view = costs.read(oid, HUMAN)
    failure = next(entry for entry in view['entries'] if entry['measurement_id'] in view['unresolved']['meter_failure_ids'])
    at = datetime.fromisoformat(failure['measured_at'])
    basis = {'provenance': 'synthetic-report', 'evidence_id': 'synthetic-report-1', 'measurement_basis': 'provider_reported'}
    costs.reconcile_usage(oid, HUMAN, reconciliation_id='final', measurement_id='final', units='170', rate_version='operator-rates-v1',
                          measured_at=at.isoformat(), reconciled_at=(at + timedelta(seconds=1)).isoformat(), outcome='failed', settle_admission=True,
                          uncertainty_ids=(failure['measurement_id'],), **basis)
    failures = tuple(costs.read(oid, HUMAN)['unresolved']['meter_failure_ids'])
    costs.recover_meter(oid, HUMAN, recovery_id='recovery', failure_ids=failures, recovered_at=(at + timedelta(seconds=2)).isoformat(), **basis)


def without_usage(name):
    return {**USAGE, 'input_tokens_details': {key: value for key, value in USAGE['input_tokens_details'].items() if key != name}}


@pytest.mark.parametrize('changes', [
    {'model': 'gpt-5.5-2026-04-23'}, {'model': 'GPT-5.5'}, {'model': None}, {'usage': None}, {'usage': without_usage('cache_write_tokens')},
    {'service_tier': None}, {'service_tier': 'priority'}])
def test_e47_e48_e49_an_answer_that_the_meter_cannot_use_blocks_the_scope(features, changes):
    replies = [changes, {}, {}]
    connection = EndpointConnection(lambda request: features.answer(request, **replies.pop(0)))
    app = features.app(file_g(features.db), connection, V)
    failed = features.run(app, 'criteria')
    assert failed.row['status'] == 'meter_failure' and len(connection.calls) == 1
    assert marks(failed.row) == {'endpoint': N, 'model_contract': 'operator_declared'}
    assert features.run(app, 'criteria').row == failed.row and len(connection.calls) == 1
    blocked = features.run(app, 'answer', 'blocked')
    assert blocked.outcome == ('blocked', 'cost_coverage_unavailable') and len(connection.calls) == 1
    repair(features, failed)
    assert features.run(app, 'answer', 'after').outcome == ('succeeded', None) and len(connection.calls) == 2


def test_e48_an_alias_that_the_answer_replaces_with_a_dated_name(features):
    replies = [{'model': INSTALLED}, {}]
    connection = EndpointConnection(lambda request: features.answer(request, **replies.pop(0)))
    app = features.app(file_g(features.db), connection, {**V, 'LLM_MODEL': 'gpt-5.4-mini'})
    failed = features.run(app, 'criteria')
    assert failed.row['status'] == 'meter_failure' and connection.calls[0]['body']['model'] == 'gpt-5.4-mini'
    assert features.run(app, 'answer', 'blocked').outcome == ('blocked', 'cost_coverage_unavailable') and len(connection.calls) == 1
    repair(features, failed)
    assert features.run(app, 'answer', 'after').outcome == ('succeeded', None) and len(connection.calls) == 2


@pytest.mark.parametrize(('options', 'reason'), [
    ({'status': 302}, 'model_http_status_302'), ({'status': 404}, 'model_http_status_404'), ({'failure': TimeoutError('SENSITIVE')}, 'model_transport_outcome_unknown'),
    ({'failure': ConnectionResetError('SENSITIVE')}, 'model_transport_outcome_unknown')])
def test_e47_a_failure_of_the_endpoint_goes_to_no_other_host(features, options, reason):
    connection = EndpointConnection(features.answer, **options)
    app = features.app(file_g(features.db), connection, V)
    attempt = features.run(app, 'criteria')
    assert attempt.outcome == ('transport_uncertain', reason) and features.admission(attempt) == 'dispatched'
    assert features.run(app, 'criteria').row == attempt.row
    assert [(call['host'], call['port'], call['closed']) for call in connection.calls] == [('gateway.example.com', 8443, True)]
    assert not any('SENSITIVE' in text for text in features.texts())


@pytest.mark.parametrize('changes', [{'max_input_tokens': 10000}, {'model_contract_version': None}])
def test_e37_a_python_route_outside_the_installed_contract_is_blocked(features, connection, changes):
    app = features.app(file_f(features.db), connection)
    app.campaigns.model_route = replace(app.campaigns.model_route, **changes)
    assert features.run(app, 'criteria').outcome == ('blocked', 'model_verified_bounds_unavailable') and connection.calls == []


def test_e50_two_models_share_the_rates_of_one_scope(features, connection):
    views = []
    for environ, request_id in ((W, 'one'), ({**W, 'LLM_MODEL': 'gpt-5.5'}, 'two')):
        attempt = features.run(features.app(file_g(features.db), connection, environ), 'criteria', request_id)
        assert attempt.outcome == ('succeeded', None) and features.admission(attempt) == 'settled'
        view = features.costs.read(str(attempt.row['operation_id']), HUMAN)
        views.append((view['scope']['rate_version'], view['actuals']['amount'], attempt.row['configuration']['output_weight']))
    # 70 uncached, 20 cached at 0.5, 10 written and 40 output at 2: 170 units at the rate 0.001.
    assert views == [('operator-rates-v1', '0.17', '2')] * 2 and [call['body']['model'] for call in connection.calls] == [INSTALLED, 'gpt-5.5']


def test_e51_a_scope_of_another_provider_admits_no_call(features, connection):
    provider_scope(features.db, scope_id='gateway-model', provider='gateway')
    attempt = features.run(features.app(file_g(features.db, contract={'scope_id': 'gateway-model'}), connection, V), 'criteria')
    assert attempt.outcome == ('blocked', 'model_rate_classification_unavailable') and connection.calls == []


def test_e53_only_the_header_holds_the_credential(features, connection, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    app = features.app(file_g(features.db), connection, V)
    attempts = {feature: features.run(app, feature) for feature in FEATURES}
    texts = [*features.texts(), json.dumps(features.reads(app, attempts)), json.dumps(features.packet(attempts), default=str), caplog.text, *capsys.readouterr(),
             *(json.dumps(attempt.result, default=str) for attempt in attempts.values()), json.dumps([call['body'] for call in connection.calls])]
    assert not any(CREDENTIAL in text or hashlib.sha256(CREDENTIAL.encode()).hexdigest() in text for text in texts)
    assert {call['headers']['Authorization'] for call in connection.calls} == {f'Bearer {CREDENTIAL}'}


def test_e57_the_older_reads_get_no_key_and_the_packet_holds_both(features, connection):
    app = features.app(file_g(features.db), connection, V)
    attempts = {feature: features.run(app, feature) for feature in FEATURES}
    reads = features.reads(app, attempts)
    assert set(reads) == set(BASE_FEATURES['reads'])
    for name in set(reads) - set(MONITORING):
        text = json.dumps(reads[name])
        assert '"endpoint"' not in text and 'model_contract"' not in text and 'gateway.example.com' not in text and 'unreadable' not in text
        assert ('gpt-5.5' in text) is (name not in ('campaign', 'comparison')), name
    for name in MONITORING:
        shown = reads[name]['data']['configuration']
        assert {key: shown[key] for key in KEYS} == {'endpoint': N, 'model_contract': 'operator_declared'} and shown['model_contract_version'] is None
    versions = features.packet(attempts)['versions']
    assert {key: versions[key] for key in KEYS} == {'endpoint': N, 'model_contract': 'operator_declared'}


@pytest.mark.parametrize('stored', ['verified', 'x', None, 7])
def test_ac8_another_stored_mark_is_unreadable(features, connection, stored):
    app = features.app(file_g(features.db), connection, V)
    attempt = features.run(app, 'controversy')
    with features.db.connect() as database:
        database.execute("UPDATE monitoring_semantic_assessments SET configuration=configuration||jsonb_build_object('model_contract',%s::jsonb) WHERE id=%s",
                         (json.dumps(stored), attempt.row['id']))
    response = app.api.handle('GET', f'/api/v1/monitoring/assessments/controversy/{attempt.row["id"]}')
    assert response.status == 200
    assert json.loads(response.body)['data']['configuration']['model_contract'] == {'state': 'unreadable', 'code': 'monitoring_value_unreadable'}


@pytest.mark.parametrize('feature', CONVERSATIONAL)
def test_e64_a_disabled_transport_keeps_both_values(features, connection, feature):
    app = features.app(file_g(features.db), connection, V)
    app.campaigns.model_transport.enabled = False
    attempt = features.run(app, feature)
    assert attempt.outcome == ('blocked', 'model_live_disabled') and connection.calls == []
    assert marks(attempt.row) == {'endpoint': N, 'model_contract': 'operator_declared'}


def test_e64_an_attempt_with_no_input_has_neither_value(features, connection):
    app = features.app(file_g(features.db), connection, V)
    empty = app.campaigns.start(replace(BRIEF, platforms=('absent-platform',)), app.actor, request_id='empty')
    app.campaigns.recommend_ranked(empty['campaign_id'], empty['brief_id'], app.worker, expected_brief_version=1, expected_shortlist_version=0, request_id='empty')
    app.assistant.ask('Which zebra crossing is open?', app.actor, request_id='empty')
    ranking, = features.rows("SELECT * FROM campaign_ranking_assessments WHERE request_id='empty'")
    answer, = features.rows("SELECT * FROM knowledge_answers WHERE request_id='empty'")
    assert ranking['configuration']['model_status'] == 'not_called_empty_batch' and ranking['candidate_ids'] == []
    assert (answer['status'], answer['reason']) == ('empty', 'no_permitted_published_facts')
    assert marks(ranking) == marks(answer) == {} and connection.calls == []
