"""M2 AC3, AC4 and AC5: the base form of an endpoint (E19 to E28, E52), the two marks (E35) and the stored form of a route."""

from __future__ import annotations

from dataclasses import asdict, replace

import pytest

from m2_support import (CREDENTIAL, INSTALLED, INSTALLED_VERSION, N, REFUSED_ENDPOINTS, EndpointConnection, responses_body, route_f)
from smi_campaigns.responses import ResponsesHTTPTransport, endpoint_text
from smi_ingestion.evidence import EvidenceError

DEFAULT = 'https://api.openai.com/v1'
LONG = 'https://gateway.example.com/' + 'a' * (200 - len('https://gateway.example.com/'))
ACCEPTED = {
    DEFAULT: DEFAULT, DEFAULT + '/': DEFAULT, 'https://api.openai.com:443/v1': DEFAULT, 'https://api.openai.com:443/v1/': DEFAULT, N: N, N + '/': N,
    'https://127.0.0.1:8443/v1': None, 'https://localhost/v1': None, 'https://h.example:1/v1': None, 'https://h.example:65535/v1': None,
    'https://' + 'a' * 63 + '.example/v1': None, 'https://a-b.example/v1': None, 'https://gateway.example.com/responses-api/v1': None,
    'https://gateway.example.com/v1/responses/eu': None, 'https://h.example/A.b_c~d-9/...': None, LONG: None, LONG + '/': LONG,
}


@pytest.mark.parametrize('value', ACCEPTED, ids=range(len(ACCEPTED)))
def test_e19_an_accepted_base_address_and_its_text(value):
    assert len(LONG) == 200 and endpoint_text(value) == (ACCEPTED[value] or value)
    assert endpoint_text(endpoint_text(value)) == endpoint_text(value)


@pytest.mark.parametrize('value', [*REFUSED_ENDPOINTS, 7, b'https://api.openai.com/v1', None, ['https://api.openai.com/v1']], ids=repr)
def test_e20_to_e28_e52_a_refused_base_address(value):
    connection = EndpointConnection(lambda request: b'')
    with pytest.raises(EvidenceError) as caught:
        ResponsesHTTPTransport(enabled=True, endpoint=value, connection_factory=connection)
    assert str(caught.value) == 'model_endpoint_invalid' and connection.calls == []


@pytest.mark.parametrize(('endpoint', 'host', 'port', 'path'), [
    (None, 'api.openai.com', None, '/v1/responses'), (DEFAULT, 'api.openai.com', None, '/v1/responses'),
    ('https://api.openai.com:443/v1/', 'api.openai.com', None, '/v1/responses'), (N, 'gateway.example.com', 8443, '/openai/v1/responses'),
    ('https://gateway.example.com/v1', 'gateway.example.com', None, '/v1/responses')])
def test_e2_e5_e52_the_one_request_goes_to_the_endpoint(endpoint, host, port, path):
    connection = EndpointConnection(lambda request: responses_body())
    options = {} if endpoint is None else {'endpoint': endpoint}
    transport = ResponsesHTTPTransport(enabled=True, connection_factory=connection, **options)
    assert transport.create({'model': 'm'}, credential=CREDENTIAL, timeout_seconds=30, max_response_bytes=100000) == responses_body()
    assert connection.calls == [{'host': host, 'port': port, 'timeout': 30, 'method': 'POST', 'path': path, 'body': {'model': 'm'}, 'closed': True,
                                 'headers': {'Authorization': f'Bearer {CREDENTIAL}', 'Content-Type': 'application/json', 'Accept': 'application/json',
                                             'Connection': 'close'}}]
    # The factory of the installed fakes takes the host and `timeout` only.
    assert ('port' in connection.options[0]) is (port is not None)


def unresolved(**changes):
    return replace(route_f(), model='', model_version='', model_contract_version=None, **changes)


@pytest.mark.parametrize(('changes', 'model', 'verified'), [
    ({}, INSTALLED, True), ({'max_input_tokens': 271999}, INSTALLED, False), ({'max_input_tokens': 272001}, INSTALLED, False),
    ({'max_output_tokens': 1}, INSTALLED, True), ({'max_output_tokens': 10000}, INSTALLED, True), ({'cache_write_weight': '1.0'}, INSTALLED, True),
    ({'cache_write_weight': '1.25'}, INSTALLED, False), ({}, 'gpt-5.5', False), ({}, INSTALLED + '-x', False), ({}, INSTALLED.upper(), False)])
def test_e35_the_mark_of_a_selected_model(changes, model, verified):
    route = unresolved(**changes).with_model(model)
    assert (route.model, route.model_version) == (model, model)
    assert (route.model_contract, route.model_contract_version) == ((None, INSTALLED_VERSION) if verified else ('operator_declared', None))
    document = route.document()
    assert document.get('model_contract') == (None if verified else 'operator_declared') and document['measurement_policy'] == 'verified-model-context-v1'
    if verified:
        assert route == replace(route_f(), **changes)


def test_an_unresolved_route_is_no_valid_route():
    with pytest.raises(EvidenceError, match='model_configuration_invalid'):
        unresolved().document()


@pytest.mark.parametrize('changes', [{'max_input_tokens': 10000}, {'model_contract_version': None}, {'model': 'gpt-5.5', 'model_version': 'gpt-5.5'},
                                     {'model_contract_version': 'x'}, {'cache_write_weight': '1.25'}])
def test_e37_a_route_without_a_mark_keeps_the_installed_contract(changes):
    with pytest.raises(EvidenceError, match='model_verified_bounds_unavailable'):
        replace(route_f(), **changes).document()


@pytest.mark.parametrize(('changes', 'reason'), [
    ({'model_contract': 'verified'}, 'model_configuration_invalid'), ({'model_contract': 'x'}, 'model_configuration_invalid'),
    ({'model_contract': 'operator_declared'}, 'model_configuration_invalid'), ({'endpoint': DEFAULT}, 'model_configuration_invalid'),
    ({'endpoint': N + '/'}, 'model_configuration_invalid'), ({'endpoint': 'http://h.example/v1'}, 'model_configuration_invalid'),
    ({'endpoint': 7}, 'model_configuration_invalid'),
    ({'model_contract': 'operator_declared', 'model_contract_version': None, 'measurement_policy': 'x'}, 'model_verified_bounds_unavailable'),
    ({'model_contract': 'operator_declared', 'model_contract_version': None, 'max_input_tokens': 1000001}, 'model_bounds_invalid')])
def test_a_route_refuses_another_form_of_the_two_values(changes, reason):
    with pytest.raises(EvidenceError, match=reason):
        replace(route_f(), **changes).document()


def test_an_absent_value_stays_absent_in_each_stored_form():
    installed = {name: value for name, value in asdict(route_f()).items() if name not in ('endpoint', 'model_contract')}
    assert len(installed) == 16 and route_f().configuration() == installed
    assert route_f().document() == {**installed, 'provider': 'openai-responses', 'execution': 'provider_enabled'}
    assert replace(route_f(), endpoint=N).configuration() == {**installed, 'endpoint': N}
    declared = unresolved().with_model('gpt-5.5')
    assert declared.configuration() == {**installed, 'model': 'gpt-5.5', 'model_version': 'gpt-5.5', 'model_contract_version': None,
                                        'model_contract': 'operator_declared'}
