"""M2 AC1, AC2, AC6 and AC9: the model references of the file, their resolution at the start and the effective digest.

Rows: E1, E3, E4, E13 to E18, E19 and E20 to E28 through the variable, E29 to E37, E42 to E46.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import shutil
from collections import Counter
from collections.abc import Mapping
from itertools import combinations
from pathlib import Path

import pytest

from m2_support import (CREDENTIAL, INSTALLED, N, REFUSED_ENDPOINTS, V, W, EndpointConnection, Features, file_f, file_g, responses_body)
from smi_review.configuration import ConfigurationError, PilotConfig, compose, readiness
from test_pilot_configuration import write_config

ROOT = Path(__file__).parents[1]
DEFAULT = 'https://api.openai.com/v1'


def load(document):
    return PilotConfig.from_document(document, base=Path('/m2'))


def refused(call) -> str:
    with pytest.raises(ConfigurationError) as caught:
        call()
    assert caught.value.__cause__ is None and (caught.value.__context__ is None or caught.value.__suppress_context__)
    return str(caught.value)


def start(document, environ):
    return compose(load(document), environ=environ)


def without(environ, *names):
    return {name: value for name, value in environ.items() if name not in names}


# AC1: the references at the load.

@pytest.mark.parametrize('extra', [{'model': INSTALLED}, {'model_version': INSTALLED}, {'model_contract_version': 'openai-x'}])
@pytest.mark.parametrize('enabled', [True, False])
def test_e13_a_model_name_in_the_file_and_a_reference(extra, enabled):
    document = file_g(route={'enabled': enabled})
    document['routes']['model']['contract'] |= extra
    assert refused(lambda: load(document)) == 'incompatible_model_source:routes.model'


@pytest.mark.parametrize('enabled', [True, False])
def test_e14_a_model_reference_needs_a_contract_table(enabled):
    document = file_g(route={'enabled': enabled})
    del document['routes']['model']['contract']
    assert refused(lambda: load(document)) == 'model_contract_required:routes.model'


@pytest.mark.parametrize('references', [('model_env',), ('endpoint_env',), ('model_env', 'endpoint_env')])
@pytest.mark.parametrize('mode', ['simulated', None])
def test_e14_the_simulated_mode_has_no_model_reference(references, mode):
    for document in (file_g(references=references), {'version': 1, 'routes': {'model': {name: 'LLM_X' for name in references}}}):
        document['routes']['model'].pop('mode', None)
        if mode:
            document['routes']['model']['mode'] = mode
        assert refused(lambda document=document: load(document)) == 'incompatible_simulation:routes.model'


@pytest.mark.parametrize('key', ['model_env', 'endpoint_env'])
@pytest.mark.parametrize('value', ['', 'a b', '1A', 7, 'A' * 129, True, ['A'], 'https://h.example/v1'])
def test_e15_the_form_of_a_reference(key, value):
    assert refused(lambda: load(file_g(route={key: value}))) == f'invalid_secret_reference:routes.model.{key}'


def test_e15_only_the_model_route_has_the_references():
    for route in ('x_recent', 'brightdata_keyword', 'brightdata_profile', 'email'):
        for key in ('model_env', 'endpoint_env'):
            assert refused(lambda route=route, key=key: load({'version': 1, 'routes': {route: {key: 'LLM_X'}}})) == f'unknown_key:routes.{route}'
    for key in ('endpoint', 'model'):
        assert refused(lambda key=key: load(file_f(route={key: N}))) == 'unknown_key:routes.model'
    for key, value in (('endpoint', N), ('model_contract', 'operator_declared'), ('model_env', 'LLM_X'), ('execution_mode', 'provider')):
        for document in (file_f(contract={key: value}), file_g(contract={key: value})):
            assert refused(lambda document=document: load(document)) == 'unknown_key:routes.model.contract'


@pytest.mark.parametrize('name', ['LLM_API_KEY', 'M2_DATABASE', 'X_KEY', 'MAIL_KEY'])
def test_e16_a_reference_to_the_variable_of_a_secret(name):
    for key in ('model_env', 'endpoint_env'):
        document = file_g(route={key: name}, database={'url_env': 'M2_DATABASE'})
        document['routes'] |= {'x_recent': {'credential_env': 'X_KEY'}, 'email': {'credential_env': 'MAIL_KEY'}}
        assert refused(lambda document=document: load(document)) == f'secret_in_model_setting:routes.model.{key}'


def test_e17_the_load_reads_no_variable(tmp_path, monkeypatch):
    class Unread(Mapping):
        def __getitem__(self, name):
            raise AssertionError('The load read a variable')
        __iter__ = __len__ = lambda self: self['any']
    path = write_config(tmp_path, file_g())
    monkeypatch.setattr(os, 'environ', Unread())
    config = PilotConfig.load(path)
    monkeypatch.undo()
    assert (config.model_references.model_env, config.model_references.endpoint_env) == ('LLM_MODEL', 'LLM_ENDPOINT')
    assert config.model_endpoint is None and 'LLM' not in repr(config)


@pytest.mark.parametrize('key', ['scope_id', 'rate_version', 'input_weight', 'cached_weight', 'cache_write_weight', 'output_weight', 'max_input_tokens',
                                 'max_output_tokens', 'max_request_bytes', 'max_response_bytes', 'timeout_seconds', 'measurement_policy'])
def test_e36_each_of_the_twelve_keys_is_required(key):
    assert len(file_g()['routes']['model']['contract']) == 12
    assert refused(lambda: load(file_g(without=(key,)))) == 'invalid_owner_configuration:routes.model.contract'


@pytest.mark.parametrize(('key', 'good', 'bad'), [
    ('max_input_tokens', (1, 271999, 1000000), (0, 1000001, True, '5')), ('max_output_tokens', (1, 10000), (0, 10001)),
    ('max_request_bytes', (1, 1000000), (0, 1000001)), ('max_response_bytes', (1, 1000000), (0, 1000001)), ('timeout_seconds', (1, 30), (0, 31)),
    *((f'{name}_weight', ('0.0001', '1000'), ('0', '-1', '1000.1', 'x')) for name in ('input', 'cached', 'cache_write', 'output')),
    ('measurement_policy', ('verified-model-context-v1',), ('synthetic-transport-input-bound-v1', 'x')), ('scope_id', ('s' * 200,), ('', 's' * 201)),
    ('rate_version', ('r',), ('', 'r' * 201))])
def test_e36_the_bounds_of_the_contract_with_a_model_reference(key, good, bad):
    for value in good:
        load(file_g(contract={key: value}))
    for value in bad:
        assert refused(lambda value=value: load(file_g(contract={key: value}))) == 'invalid_owner_configuration:routes.model.contract', value


@pytest.mark.parametrize('document', [file_f(contract={'max_input_tokens': 10000}), file_f(without=('model_contract_version',)), file_f(without=('model',)),
                                      file_f(contract={'model': 'gpt-5.5', 'model_version': 'gpt-5.5'})])
def test_e37_a_file_with_a_model_name_keeps_the_installed_contract(document):
    assert refused(lambda: load(document)) == 'invalid_owner_configuration:routes.model.contract'
    document['routes']['model']['endpoint_env'] = 'LLM_ENDPOINT'
    assert refused(lambda: load(document)) == 'invalid_owner_configuration:routes.model.contract'


# AC2: the resolution.

@pytest.mark.parametrize('enabled', [True, False])
@pytest.mark.parametrize('name', ['LLM_MODEL', 'LLM_ENDPOINT'])
def test_e18_an_absent_or_empty_variable(enabled, name):
    for environ in (without(V, name), {**V, name: ''}):
        assert refused(lambda environ=environ: start(file_g(route={'enabled': enabled}), environ)) == f'missing_model_setting:{name}'


def test_e18_a_disabled_route_without_a_contract_resolves_its_endpoint():
    document = {'version': 1, 'routes': {'model': {'mode': 'provider', 'endpoint_env': 'LLM_ENDPOINT'}}}
    assert refused(lambda: start(document, {})) == 'missing_model_setting:LLM_ENDPOINT'
    assert start(document, V).config.model_endpoint == N


@pytest.mark.parametrize(('value', 'text'), [(DEFAULT, DEFAULT), (DEFAULT + '/', DEFAULT), ('https://api.openai.com:443/v1', DEFAULT), (N, N), (N + '/', N),
                                             ('https://127.0.0.1:8443/v1', 'https://127.0.0.1:8443/v1')])
def test_e19_the_endpoint_of_the_composition(value, text):
    composed = start(file_g(), {**V, 'LLM_ENDPOINT': value})
    assert composed.config.model_endpoint == text and composed.app.campaigns.model_route.endpoint == (None if text == DEFAULT else text)


@pytest.mark.parametrize('value', [value for value in REFUSED_ENDPOINTS if value], ids=ascii)
def test_e20_to_e28_a_refused_endpoint_stops_the_start(value):
    assert refused(lambda: start(file_g(), {**V, 'LLM_ENDPOINT': value})) == 'invalid_model_endpoint:LLM_ENDPOINT'


@pytest.mark.parametrize('value', ['m' * 201, 'gpt-5.5\n', 'gpt-5.5 ', ' ', 'gpt\0', 'gpt\udcff', 'gpt 5', 'gpt\x7f', '모델'], ids=ascii)
def test_e29_a_refused_model_name(value):
    assert refused(lambda: start(file_g(), {**V, 'LLM_MODEL': value})) == 'invalid_model_name:LLM_MODEL'


@pytest.mark.parametrize('value', ['gpt-5.5', 'openai/gpt-5.5', 'ft:gpt-5.4-mini:org::id', 'm' * 200, '!', '~'])
def test_e30_each_name_in_the_form_starts(value):
    route = start(file_g(), {**V, 'LLM_MODEL': value}).app.campaigns.model_route
    assert (route.model, route.model_version, route.model_contract) == (value, value, 'operator_declared')
    assert route.document()['model'] == value


def test_e30_the_code_unsupported_model_does_not_exist():
    assert subprocess.run([shutil.which('git') or 'git', 'grep', '-q', 'unsupported_model', '--', 'src/'], cwd=ROOT, check=False).returncode == 1


@pytest.mark.parametrize(('name', 'value'), [
    ('LLM_MODEL', CREDENTIAL), ('LLM_MODEL', 'x' + CREDENTIAL + 'y'), ('LLM_ENDPOINT', f'https://gateway.example.com/{CREDENTIAL}/v1'), ('LLM_ENDPOINT', CREDENTIAL),
    ('LLM_MODEL', 'mail-value'), ('LLM_ENDPOINT', 'https://h.example/mail-value/v1'), ('LLM_MODEL', 'postgresql://u:p@127.0.0.1/x')])
def test_e31_a_value_that_holds_a_declared_secret(name, value):
    document = file_g(database={'url_env': 'M2_DATABASE'})
    document['routes']['email'] = {'credential_env': 'MAIL_KEY'}
    environ = {**V, 'MAIL_KEY': 'mail-value', 'M2_DATABASE': 'postgresql://u:p@127.0.0.1/x', name: value}
    assert refused(lambda: start(document, environ)) == f'secret_in_model_setting:{name}'
    assert start(document, {**environ, name: V[name]})


def test_e32_the_order_of_the_checks():
    environ = {'LLM_MODEL': ' ', 'LLM_ENDPOINT': 'x'}
    assert refused(lambda: start(file_g(), environ)) == 'missing_secret:LLM_API_KEY'
    assert refused(lambda: start(file_g(), environ | {'LLM_API_KEY': CREDENTIAL})) == 'invalid_model_name:LLM_MODEL'
    assert refused(lambda: start(file_g(), environ | {'LLM_API_KEY': CREDENTIAL, 'LLM_MODEL': 'gpt-5.5'})) == 'invalid_model_endpoint:LLM_ENDPOINT'


def test_e35_a_change_of_the_file_changes_the_mark_and_not_the_start():
    for contract, mark in (({}, None), ({'max_input_tokens': 271999}, 'operator_declared'), ({'max_input_tokens': 272001}, 'operator_declared'),
                           ({'max_output_tokens': 1}, None), ({'cache_write_weight': '1.0'}, None), ({'cache_write_weight': '1.25'}, 'operator_declared')):
        assert start(file_g(contract=contract), W).app.campaigns.model_route.model_contract == mark, contract


# AC2 and AC6: the entry points.

COMMANDS = {
    'review': (['smi-review', '--config', '{path}'], 1, ['invalid_model_endpoint:LLM_ENDPOINT']),
    'migrate': (['smi-ingest', '--config', '{path}', 'migrate'], 1, ['invalid_model_endpoint', 'LLM_ENDPOINT']),
    'set-cost-ceiling': (['smi-ingest', '--config', '{path}', 'set-cost-ceiling', '--scope-id', 'pilot-model', '--amount', '1', '--currency', 'USD',
                          '--period-start', '2026-12-01T00:00:00+00:00', '--period-end', '2026-12-31T00:00:00+00:00', '--no-paused'], 1, ['configuration_error']),
    'tick': (['smi-runtime', 'tick', '--config', '{path}'], 1, ['invalid_model_endpoint']),
}


@pytest.mark.parametrize('command', COMMANDS)
@pytest.mark.parametrize('wrong', [{'LLM_ENDPOINT': 'https://api.openai.com'}, {'LLM_ENDPOINT': 'https://SENSITIVE-VALUE@h.example/v1'},
                                   {'LLM_MODEL': 'SENSITIVE VALUE'}], ids=['no path', 'user', 'model'])
def test_e33_e34_each_entry_point_stops_before_a_write(command, wrong, stack, tmp_path):
    argv, code, words = COMMANDS[command]
    schema = stack[0].schema + '_absent'
    document = file_g(database={'url_env': 'M2_DATABASE', 'schema': schema}, runtime={
        'automation_id': 'm2-runtime', 'components': ['schedule'], 'restart_policy': 'on-failure', 'max_backoff_seconds': 600,
        'tick': {'max_tasks': 1, 'max_polls': 1, 'max_concurrency': 1, 'max_seconds': 60}})
    document['local'] |= {'evidence_dir': 'own-evidence'}
    path = write_config(tmp_path, document)
    result = subprocess.run([shutil.which('uv') or 'uv', 'run', '--locked', *(part.format(path=path) for part in argv)], cwd=ROOT, capture_output=True, text=True, timeout=60,
                            env={**os.environ, **V, **wrong, 'M2_DATABASE': stack[0].dsn}, check=False)
    output = result.stdout + result.stderr
    assert result.returncode == code, output
    if 'LLM_MODEL' in wrong:
        words = [word.replace('invalid_model_endpoint', 'invalid_model_name').replace('LLM_ENDPOINT', 'LLM_MODEL') for word in words]
    assert all(word in output for word in words), output
    assert 'SENSITIVE' not in output and CREDENTIAL not in output and 'Traceback' not in output
    with stack[0].connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM information_schema.schemata WHERE schema_name=%s', (schema,)).fetchone()['n'] == 0
    # The fixture `stack` makes `evidence`.
    assert sorted(item.name for item in tmp_path.iterdir()) == ['evidence', 'pilot.toml']


def test_e33_no_text_of_the_composition_holds_a_value(caplog):
    caplog.set_level(logging.DEBUG)
    for name, value in (('LLM_ENDPOINT', 'https://SENSITIVE-VALUE@h.example/v1'), ('LLM_MODEL', 'SENSITIVE VALUE')):
        with pytest.raises(ConfigurationError) as caught:
            start(file_g(), {**V, name: value})
        error = caught.value
        assert 'SENSITIVE' not in repr(error) + str(error) + repr(vars(error)) + caplog.text
    composed = start(file_g(), V)
    assert CREDENTIAL not in repr(composed) + repr(composed.config) + repr(composed.config.model_route) and 'gateway' not in repr(composed)


# AC6 and AC9: the digest.

def test_e1_e4_the_three_variables_do_not_change_a_file_without_a_reference(stack, monkeypatch):
    from fixtures.s29.make_legacy import DOCUMENTS
    recorded = json.loads((ROOT / 'tests/fixtures/s29/base-configuration.json').read_text())
    for name, value in V.items():
        monkeypatch.setenv(name, value)
    for name, value in DOCUMENTS.items():
        config = load_base(value)
        rows = readiness(config, environ={'PILOT_EMAIL': 'fake-credential', **V}, database=stack[0])
        rows['routes'].pop('email')
        assert {'digest': config.digest, 'readiness': rows} == recorded[name]
    bare = PilotConfig.from_document({'version': 1})
    composed = compose(bare)
    assert composed.config is bare and composed.app.campaigns.model_route is None and composed.app.workspace.configuration_digest == bare.digest


def load_base(document):
    return PilotConfig.from_document(document, base=Path('/s29'))


def test_the_digest_of_file_f_is_the_digest_of_the_base():
    # Recorded at the ticket base 5510b8e7 with the unchanged code.
    assert load(file_f()).digest == start(file_f(), V).config.digest == '81b637dd6b4000af7ca8aa53200acb0fcddcfec2ff5e83008b10903679a3eb79'


def test_e42_each_setting_has_its_own_digest():
    renamed = file_g(route={'endpoint_env': 'OTHER_ENDPOINT'})
    digests = [load(file_f()).digest, *(start(file_g(), {**V, **change}).config.digest for change in (
        {}, {'LLM_ENDPOINT': 'https://other.example.com:8443/openai/v1'}, {'LLM_ENDPOINT': 'https://gateway.example.com:8444/openai/v1'},
        {'LLM_ENDPOINT': 'https://gateway.example.com:8443/openai/v2'}, {'LLM_MODEL': 'gpt-5.6'})), start(renamed, {**V, 'OTHER_ENDPOINT': N}).config.digest]
    assert len(set(digests)) == 7
    declared, resolved = load(file_g()), start(file_g(), V)
    assert declared.digest not in digests and declared.digest == load(file_g()).digest
    assert resolved.app.workspace.configuration_digest == resolved.readiness()['configuration_digest'] == resolved.config.digest
    # Each combination of the references has its own digest, also with the values of the defaults.
    assert len({start(file_g(references=names), W).config.digest for count in (0, 1, 2) for names in combinations(('model_env', 'endpoint_env'), count)}) == 4


def test_e43_the_credential_and_the_last_slash_are_not_in_the_digest():
    first = start(file_g(), V).config.digest
    assert first == start(file_g(), {**V, 'LLM_API_KEY': 'another-synthetic-key'}).config.digest == start(file_g(), {**V, 'LLM_ENDPOINT': N + '/'}).config.digest
    assert start(file_g(), W).config.digest == start(file_g(), {**W, 'LLM_ENDPOINT': 'https://api.openai.com:443/v1'}).config.digest


class Changing(dict):
    """An environment that counts the lookups of each name, and gives the value of `later` from the second lookup on."""

    def __init__(self, values, later=()):
        super().__init__(values)
        self.later, self.lookups = dict(later), Counter()

    def _look(self, name, default=None):
        self.lookups[name] += 1
        return self.later[name] if self.lookups[name] > 1 and name in self.later else super().get(name, default)

    def get(self, name, default=None):
        return self._look(name, default)

    def __getitem__(self, name):
        return self._look(name) if name in self else super().__getitem__(name)


@pytest.mark.parametrize('call', [compose, readiness])
def test_ac2_each_model_reference_is_read_one_time(call):
    """C1: the value that passed the checks is the value in the route, the transport and the digest."""
    config, other = load(file_g()), {'LLM_MODEL': CREDENTIAL, 'LLM_ENDPOINT': 'x'}
    expected, environ = call(config, environ=V), Changing(V, other)
    result = call(config, environ=environ)
    assert (environ.lookups['LLM_MODEL'], environ.lookups['LLM_ENDPOINT']) == (1, 1)
    if call is readiness:
        assert result == expected
        return
    app = result.app
    assert (app.campaigns.model_route.model, result.config.model_endpoint, result.config.digest) == ('gpt-5.5', N, expected.config.digest)
    transport = app.campaigns.model_transport
    assert (transport._host, transport._port, transport._path) == ('gateway.example.com', 8443, '/openai/v1')


def test_e46_the_schema_and_the_database_identity_stay_in_the_digest():
    declared = load(file_g())
    identity = (('dbname', 'x'), ('host', '127.0.0.1'))
    changed = declared.override({'database': {'schema': 's'}}, database_identity=identity)
    digests = {compose(config, environ={**V, 'LLM_ENDPOINT': endpoint}).config.digest for config in (declared, declared.override({'database': {'schema': 's'}}), changed)
               for endpoint in (N, DEFAULT)}
    assert len(digests) == 6
    # An override of a resolved configuration starts from the declared one again.
    assert compose(declared, environ=V).config.override({}).digest == declared.digest


def test_e3_a_file_that_names_openai_api_key(stack, tmp_path):
    features = Features(stack, tmp_path)
    connection = EndpointConnection(features.answer)
    app = features.app(file_f(features.db, reference='OPENAI_API_KEY'), connection, {'OPENAI_API_KEY': 'other-synthetic-key', 'LLM_API_KEY': 'unread'})
    assert features.run(app, 'criteria').outcome == ('succeeded', None)
    assert connection.calls[0]['headers']['Authorization'] == 'Bearer other-synthetic-key'


def test_e44_a_later_change_of_the_environment_has_no_effect(stack, tmp_path, monkeypatch):
    features = Features(stack, tmp_path)
    for name, value in {**V, 'M2_DATABASE': stack[0].dsn}.items():
        monkeypatch.setenv(name, value)
    composed = compose(load(file_g(features.db)))
    before = composed.readiness()
    monkeypatch.setenv('LLM_MODEL', 'gpt-later')
    monkeypatch.setenv('LLM_ENDPOINT', 'https://later.example/v1')
    monkeypatch.setenv('LLM_API_KEY', 'later-synthetic-key')
    connection = EndpointConnection(lambda request: responses_body(model=request['model']))
    composed.app.campaigns.model_transport.connection_factory = connection
    assert features.run(composed.app, 'criteria').outcome == ('succeeded', None)
    call = connection.calls[0]
    assert (call['host'], call['body']['model'], call['headers']['Authorization']) == ('gateway.example.com', 'gpt-5.5', f'Bearer {CREDENTIAL}')
    assert composed.readiness()['configuration_digest'] == before['configuration_digest']


def test_e45_a_runtime_tick_and_the_capability_read_hold_the_resolved_digest(stack, tmp_path):
    from smi_runtime import migrate
    features = Features(stack, tmp_path)
    migrate(features.db)
    runtime = {'automation_id': 'm2-runtime', 'components': ['schedule'], 'restart_policy': 'on-failure', 'max_backoff_seconds': 600,
               'tick': {'max_tasks': 1, 'max_polls': 1, 'max_concurrency': 1, 'max_seconds': 60}}
    composed = compose(load(file_g(features.db, runtime=runtime)), environ={**V, 'M2_DATABASE': stack[0].dsn})
    with composed.runtime() as owner:
        owner.tick(owner.actor)
        owner.wait()
    stored = {row['configuration_digest'] for row in features.rows('SELECT configuration_digest FROM runtime_instances')}
    capability = json.loads(composed.app.api.handle('GET', '/api/v1/source-capabilities').body)
    assert stored == {composed.config.digest} != {load(file_g(features.db, runtime=runtime)).digest}
    assert composed.config.digest in json.dumps(capability)
