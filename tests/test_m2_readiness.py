"""M2 AC2 and AC6, part B: the readiness row `model` of a file with a model reference. Rows: E34 (readiness), E38 to E41, E44, E53 (readiness)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from datetime import datetime, timedelta, UTC
from pathlib import Path

import pytest

from m2_support import CREDENTIAL, INSTALLED, N, V, W, file_f, file_g
from smi_costs import CostScope, UsageAccounting
from smi_review.configuration import PilotConfig, compose, readiness
from test_pilot_configuration import write_config
from test_publications import HUMAN
from test_review import request, running

ROOT = Path(__file__).parents[1]
DEFAULT = 'https://api.openai.com/v1'
KEYS = ('model', 'endpoint', 'endpoint_default', 'model_contract')
INSTALLED_KEYS = {'mode', 'enabled', 'installed', 'state', 'missing_prerequisites', 'live_acceptance'}


def load(document):
    return PilotConfig.from_document(document, base=Path('/m2'))


def values(projection) -> tuple:
    row = projection['routes']['model']
    return tuple(row[key] for key in KEYS)


@pytest.fixture
def db(stack):
    """A database with a valid cost scope and a ceiling for file F, in a period that holds the present time."""
    costs = UsageAccounting(stack[0])
    costs.migrate()
    now = datetime.now(UTC)
    start, end = (now - timedelta(days=1)).isoformat(), (now + timedelta(days=1)).isoformat()
    for scope_id, rate in (('pilot-model', 'operator-rates-v1'), ('other-rates', 'operator-rates-v2')):
        costs.configure_scope(CostScope(scope_id=scope_id, provider='openai', service='responses', classification='metered', currency='USD', period_start=start,
                                        period_end=end, unit='weighted_token', rate_version=rate, unit_rate='0.001', measurement_basis='provider_reported'), HUMAN)
        costs.configure_ceiling(scope_id, HUMAN, amount='100000', currency='USD', period_start=start, period_end=end)
    return stack[0]


def without(environ, *names):
    return {name: value for name, value in environ.items() if name not in names}


def test_e38_the_resolved_model_and_endpoint(db):
    config = load(file_g())
    shown = readiness(config, environ=V, database=db)
    row = shown['routes']['model']
    assert values(shown) == ('gpt-5.5', N, False, 'operator_declared')
    assert row['live_acceptance'] == 'unverified' and row['missing_prerequisites'] == ['catalog_not_bound'] and row['state'] == 'blocked'
    assert set(row) == INSTALLED_KEYS | set(KEYS)
    assert all(not set(KEYS) & set(other) for name, other in shown['routes'].items() if name != 'model')
    first, second = (readiness(config, environ=environ, database=db) for environ in (W, {**W, 'LLM_ENDPOINT': 'https://api.openai.com:443/v1'}))
    assert values(first) == values(second) == (INSTALLED, DEFAULT, True, 'verified')
    assert first['configuration_digest'] == second['configuration_digest'] != shown['configuration_digest']
    for environ, projection in ((V, shown), (W, first)):
        composed = compose(config, environ=environ)
        assert projection['configuration_digest'] == composed.config.digest != config.digest
    # The resolved composition gives the same row.
    assert readiness(compose(config, environ=V).config, environ={}, database=db)['routes']['model'][KEYS[0]] == 'gpt-5.5'


def test_e39_one_reference(db):
    assert values(readiness(load(file_f(route={'endpoint_env': 'LLM_ENDPOINT'})), environ=V, database=db)) == (INSTALLED, N, False, 'verified')
    assert values(readiness(load(file_g(references=('model_env',))), environ=without(V, 'LLM_ENDPOINT'), database=db)) == ('gpt-5.5', DEFAULT, True, 'operator_declared')


def test_e39_an_endpoint_and_no_contract_table(db):
    config = load({'version': 1, 'routes': {'model': {'mode': 'provider', 'endpoint_env': 'LLM_ENDPOINT'}}})
    for environ, endpoint, default, missing in ((V, N, False, []), ({}, None, None, ['missing_model_setting:LLM_ENDPOINT'])):
        shown = readiness(config, environ=environ, database=db)
        assert values(shown) == (None, endpoint, default, None)
        assert shown['routes']['model']['state'] == 'disabled' and shown['routes']['model']['missing_prerequisites'] == missing


def test_a_file_without_a_model_reference_has_no_new_key(db):
    config = load(file_f())
    shown = readiness(config, environ=V, database=db)
    assert set(shown['routes']['model']) == INSTALLED_KEYS and shown['configuration_digest'] == config.digest


@pytest.mark.parametrize(('environ', 'code', 'expected'), [
    (without(V, 'LLM_MODEL'), 'missing_model_setting:LLM_MODEL', (None, N, False, None)),
    ({**V, 'LLM_MODEL': 'gpt 5'}, 'invalid_model_name:LLM_MODEL', (None, N, False, None)),
    ({**V, 'LLM_ENDPOINT': 'x'}, 'invalid_model_endpoint:LLM_ENDPOINT', ('gpt-5.5', None, None, 'operator_declared')),
    ({**V, 'LLM_ENDPOINT': f'https://h.example/{CREDENTIAL}/v1'}, 'secret_in_model_setting:LLM_ENDPOINT', ('gpt-5.5', None, None, 'operator_declared'))])
def test_e40_a_reference_that_is_not_resolved(db, environ, code, expected):
    config = load(file_g())
    shown = readiness(config, environ=environ, database=db)
    row = shown['routes']['model']
    assert values(shown) == expected
    assert row['state'] == 'blocked' and row['missing_prerequisites'] == sorted(['catalog_not_bound', code])
    assert shown['configuration_digest'] == config.digest
    assert CREDENTIAL not in json.dumps(shown) and 'gpt 5' not in json.dumps(shown)


def test_e40_two_references_that_are_not_resolved_and_a_disabled_route(db):
    codes = ['missing_model_setting:LLM_ENDPOINT', 'missing_model_setting:LLM_MODEL']
    shown = readiness(load(file_g()), environ={'LLM_API_KEY': CREDENTIAL}, database=db)
    assert values(shown) == (None, None, None, None) and shown['routes']['model']['missing_prerequisites'] == ['catalog_not_bound', *codes]
    row = readiness(load(file_g(route={'enabled': False})), environ={'LLM_API_KEY': CREDENTIAL}, database=db)['routes']['model']
    assert row['state'] == 'disabled' and row['missing_prerequisites'] == codes


def test_e40_a_missing_credential_does_not_hide_the_model(db):
    shown = readiness(load(file_g()), environ=without(V, 'LLM_API_KEY'), database=db)
    assert values(shown) == ('gpt-5.5', N, False, 'operator_declared')
    assert shown['routes']['model']['missing_prerequisites'] == ['catalog_not_bound', 'missing_secret:LLM_API_KEY']
    assert shown['configuration_digest'] == compose(load(file_g()), environ=V).config.digest


@pytest.mark.parametrize(('environ', 'code'), [(without(V, 'LLM_MODEL'), 'missing_model_setting:LLM_MODEL'), ({**V, 'LLM_ENDPOINT': 'x'}, 'invalid_model_endpoint:LLM_ENDPOINT')])
def test_e41_the_cost_checks_run_with_the_file_values(db, environ, code):
    shown = readiness(load(file_g(contract={'scope_id': 'other-rates'})), environ=environ, database=db)
    assert shown['routes']['model']['missing_prerequisites'] == sorted(['catalog_not_bound', 'cost_scope_contract_mismatch', code])


def command(path, environ, *flags):
    return subprocess.run([shutil.which('uv') or 'uv', 'run', '--locked', 'smi-ingest', '--config', str(path), *flags, 'readiness'], cwd=ROOT, capture_output=True,
                          text=True, timeout=60, env={**os.environ, **environ}, check=False)


@pytest.mark.parametrize(('change', 'code'), [({'LLM_ENDPOINT': 'https://api.openai.com'}, 'invalid_model_endpoint:LLM_ENDPOINT'),
                                               ({'LLM_ENDPOINT': 'https://SENSITIVE-VALUE@h.example/v1'}, 'invalid_model_endpoint:LLM_ENDPOINT'),
                                               ({'LLM_MODEL': 'SENSITIVE VALUE'}, 'invalid_model_name:LLM_MODEL')], ids=['no path', 'user', 'model'])
def test_e33_e34_the_readiness_command_shows_the_reason_and_writes_nothing(db, tmp_path, change, code):
    schema = db.schema + '_absent'
    document = file_g(database={'url_env': 'M2_DATABASE', 'schema': schema})
    document['local']['evidence_dir'] = 'own-evidence'
    result = command(write_config(tmp_path, document), {**V, **change, 'M2_DATABASE': db.dsn})
    assert result.returncode == 0, result.stderr
    assert code in json.loads(result.stdout)['routes']['model']['missing_prerequisites']
    assert 'SENSITIVE' not in result.stdout + result.stderr and CREDENTIAL not in result.stdout + result.stderr
    with db.connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM information_schema.schemata WHERE schema_name=%s', (schema,)).fetchone()['n'] == 0
    # The fixture `stack` makes `evidence`.
    assert sorted(item.name for item in tmp_path.iterdir()) == ['evidence', 'pilot.toml']


def test_e44_the_server_shows_the_readiness_of_its_start(db, tmp_path, monkeypatch):
    environ = {**V, 'M2_DATABASE': db.dsn}
    path = write_config(tmp_path, file_g(database={'url_env': 'M2_DATABASE', 'schema': db.schema}))
    recorded = command(path, environ)
    assert recorded.returncode == 0, recorded.stderr
    for name, value in environ.items():
        monkeypatch.setenv(name, value)
    with running(compose(PilotConfig.load(path)).app) as url:
        def read():
            status, _, body = request(url, path='/readiness')
            assert status == 200
            return json.loads(body)
        first = read()
        assert first == json.loads(recorded.stdout) and values(first) == ('gpt-5.5', N, False, 'operator_declared')
        monkeypatch.setenv('LLM_MODEL', 'gpt-later')
        monkeypatch.setenv('LLM_ENDPOINT', 'x')
        monkeypatch.delenv('LLM_API_KEY')
        assert read() == first
