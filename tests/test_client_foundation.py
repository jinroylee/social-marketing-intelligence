"""Versioned adapters and actual HTTP-fed Node client with real PostgreSQL owners."""

from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
import json
from pathlib import Path
import shutil
import subprocess
from urllib.parse import urlsplit
import uuid

import pytest

from smi_costs import CostScope
from smi_review import ReviewApp
from smi_review.api import ApiFault, ApiRead, ApiRouter, PresentationSettings, RequestContext, Route
from smi_review.api.contracts import MAX_BYTES, RETRY_KINDS, envelope, parse_json
from smi_review.configuration import ConfigurationError, PilotConfig, compose
from test_campaigns import campaigns as campaigns_fixture
from test_recent_monitoring import no_external_io as no_external_io
from test_review import running

campaigns = campaigns_fixture
ROOT = Path(__file__).parents[1]
NOW = datetime.now(timezone.utc)
SECRET = 'private-response-S04-sentinel'


def exchange(url, method='GET', path='/api/v1/bootstrap', document=None, *, raw=None, headers=None):
    address = urlsplit(url)
    body = raw if raw is not None else json.dumps(document).encode() if document is not None else None
    defaults = {'Origin': url, 'Content-Type': 'application/json'} if method == 'POST' else {}
    connection = HTTPConnection(address.hostname, address.port, timeout=15)
    connection.request(method, path, body, {**defaults, **(headers or {})})
    response = connection.getresponse()
    result = response.status, dict(response.getheaders()), response.read()
    connection.close()
    return result


def command(**changes):
    return {'request_id': str(uuid.uuid4()), 'target': 'test-scope', 'expected_head': 0,
            'payload': {'scope_id': 'test-scope'}, **changes}


def parse_test_command(document, captures):
    if (set(document) != {'request_id', 'target', 'expected_head', 'payload'}
            or type(document['expected_head']) is not int or document['expected_head'] != 0
            or not isinstance(document['target'], str) or not 1 <= len(document['target']) <= 100
            or not isinstance(document['payload'], dict) or set(document['payload']) != {'scope_id'}
            or document['payload']['scope_id'] != document['target']):
        raise ApiFault()
    return document['target']


@pytest.fixture
def api_app(campaigns):
    app = ReviewApp(campaigns[0].db, 'foundation-human', monitoring_operator=True)
    app.costs.migrate()
    calls = []
    def save(context, scope_id):
        calls.append(context)
        scope = CostScope(scope_id, 'local-fixture', 'client-proof', 'metered', 'USD',
            (NOW - timedelta(days=1)).isoformat(), (NOW + timedelta(days=1)).isoformat(),
            unit='fixture-unit', rate_version='fixture-v1', unit_rate='0')
        saved = app.costs.configure_scope(scope, context.actor)
        return ApiRead({'scope_id': saved['scope_id'], 'actor_id': context.actor.actor_id},
                       receipt={'scope_id': saved['scope_id']})
    app.api = ApiRouter(actor=app.actor, csrf=app.csrf, capabilities=frozenset({'monitoring_operator'}),
        routes=(Route('POST', '/test-command', parse_test_command, save),))
    with running(app) as url:
        yield app, url, calls


def test_http_fed_actual_modules_locale_identity_and_real_owner_command(api_app):
    app, url, calls = api_app
    result = subprocess.run([shutil.which('node'), str(ROOT / 'tests/client/http-integration.mjs'), url],
                            capture_output=True, text=True, timeout=25)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == 'HTTP-fed modules, locale/control identity and trusted command path passed.'
    assert result.stderr == ''
    assert len(calls) == 2 and all(call.actor == app.actor for call in calls)
    assert app.costs.scope('client-http-scope', app.actor)['operator_id'] == 'foundation-human'
    assert app.costs.list(app.actor) == []


def test_bootstrap_is_source_free_no_store_and_production_has_no_command(api_app):
    app, url, calls = api_app
    for locale in ('en', 'ko'):
        status, headers, raw = exchange(url, path='/api/v1/bootstrap?locale=' + locale)
        body = json.loads(raw)
        assert status == 200 and headers['Cache-Control'] == 'no-store'
        assert "connect-src 'self'" in headers['Content-Security-Policy']
        assert "default-src 'none'" in headers['Content-Security-Policy']
        assert body['content_state'] == 'source_free' and body['display_valid_until'] is None and body['frontier'] is None
        assert body['data']['locale'] == locale and body['data']['capabilities'] == ['monitoring_operator']
        assert 'request_id' not in body and body['allowed_actions'] == []
    production = ReviewApp(app.costs.db, 'foundation-human')
    with running(production) as installed:
        status, _, raw = exchange(installed, 'POST', '/api/v1/test-command', command(), headers={'X-CSRF-Token': production.csrf})
        assert status == 404 and json.loads(raw)['error']['code'] == 'not_found'
    assert calls == []


def test_s29_the_capabilities_hold_the_notification_operator_when_it_is_set(campaigns):
    app = ReviewApp(campaigns[0].db, 'foundation-human', monitoring_operator=True, notification_operator=True)
    with running(app) as url:
        status, _, raw = exchange(url, path='/api/v1/bootstrap?locale=en')
    assert status == 200 and json.loads(raw)['data']['capabilities'] == ['monitoring_operator', 'notification_operator']


@pytest.mark.parametrize('path,headers,expected', [
    ('/api/v1/bootstrap', {'Host': 'foreign.invalid'}, 403),
    ('/api/v1/bootstrap?locale=jp', {}, 400),
    ('/api/v1/bootstrap?locale=en&locale=ko', {}, 400),
    ('/api/v1/bootstrap?actor=forged', {}, 400),
    ('/api/v1/readiness', {}, 404),
    ('/static/client/../app.py', {}, 404),
    ('/static/client/navigation.json', {}, 404),
])
def test_fixed_get_routes_and_unknown_locale_authority(api_app, path, headers, expected):
    _, url, calls = api_app
    status, _, raw = exchange(url, path=path, headers=headers)
    assert status == expected and calls == []
    if path.startswith('/api/v1'):
        assert json.loads(raw)['kind'] == 'error'


@pytest.mark.parametrize('change', [
    {'actor': SECRET}, {'workspace_id': SECRET}, {'capabilities': ['anything']},
    {'payload': {'scope_id': 'test-scope', 'actor_id': SECRET}}, {'payload': {'scope_id': 'test-scope', 'source_route': SECRET}},
    {'origin': SECRET}, {'request_id': SECRET}, {'expected_head': True}, {'target': []},
])
def test_forged_or_malformed_commands_do_not_dispatch(api_app, change, caplog):
    app, url, calls = api_app
    status, _, raw = exchange(url, 'POST', '/api/v1/test-command', command(**change), headers={'X-CSRF-Token': app.csrf})
    assert status == 400 and json.loads(raw)['error']['code'] == 'invalid_request'
    assert calls == [] and SECRET.encode() not in raw and SECRET not in caplog.text


@pytest.mark.parametrize('raw', [
    b'[]', b'null', b'<html>private-response-S04-sentinel</html>', b'\xff',
    b'{"request_id":"x","request_id":"y"}', b'{"payload":{"x":NaN}}', b'{"payload":{"x":1e9999}}',
    ('{"payload":' * 33 + '0' + '}' * 33).encode(),
])
def test_invalid_json_never_dispatches(api_app, raw):
    app, url, calls = api_app
    status, _, body = exchange(url, 'POST', '/api/v1/test-command', raw=raw, headers={'X-CSRF-Token': app.csrf})
    assert status == 400 and calls == [] and SECRET.encode() not in body


@pytest.mark.parametrize('headers,status', [
    ({}, 403), ({'X-CSRF-Token': 'wrong'}, 403), ({'X-CSRF-Token': 'é'}, 403),
    ({'Origin': 'http://foreign.invalid'}, 403), ({'Origin': ''}, 403),
    ({'Sec-Fetch-Site': 'cross-site'}, 403), ({'Content-Type': 'text/plain'}, 415),
    ({'Content-Length': str(MAX_BYTES + 1)}, 413), ({'Transfer-Encoding': 'chunked'}, 400),
])
def test_http_write_security_rejects_before_owner(api_app, headers, status):
    app, url, calls = api_app
    supplied = {'X-CSRF-Token': app.csrf, **headers} if headers else {}
    if headers.get('X-CSRF-Token') is None and status == 403 and headers:
        supplied['X-CSRF-Token'] = app.csrf
    actual, _, body = exchange(url, 'POST', '/api/v1/test-command', command(), headers=supplied)
    assert actual == status and json.loads(body)['kind'] == 'error' and calls == []


def test_json_depth_boundary_and_governed_projection_never_invents_a_lease(api_app):
    app, _, _ = api_app
    payload = 0
    for _ in range(31):
        payload = [payload]
    parse_json(json.dumps({'payload': payload}).encode())
    with pytest.raises(ApiFault):
        parse_json(json.dumps({'payload': [payload]}).encode())
    context = RequestContext(app.actor, frozenset())
    read = ApiRead({'caption': SECRET}, content_state='governed', checked_at=NOW,
        frontier={'evidence': 'opaque'}, display_valid_until=NOW + timedelta(minutes=5),
        dependency_expiries=(NOW + timedelta(seconds=4),))
    body = envelope(read, context, now=NOW, settings=PresentationSettings())
    assert body['display_valid_until'] == (NOW + timedelta(seconds=4)).isoformat()
    invalid = ApiRead({'caption': SECRET}, content_state='governed', receipt={'caption': SECRET}, metadata={'record_id': str(uuid.uuid4())})
    closed = envelope(invalid, context, now=NOW, settings=PresentationSettings(), request_id=str(uuid.uuid4()))
    assert closed['content_state'] == 'withheld' and 'receipt' not in closed and SECRET not in json.dumps(closed)


@pytest.mark.parametrize('retry_kind', sorted(RETRY_KINDS))
def test_fixed_retry_errors_preserve_all_six_kinds(api_app, retry_kind):
    app, _, _ = api_app
    def failure(context, command):
        raise ApiFault('conflict', 409, retry_kind)
    router = ApiRouter(actor=app.actor, csrf=app.csrf, routes=(Route('POST', '/conflict', parse_test_command, failure),))
    document = command()
    body = json.loads(router.handle('POST', '/api/v1/conflict', body=json.dumps(document).encode(), csrf_tokens=[app.csrf]).body)
    assert body['request_id'] == document['request_id']
    assert body['error']['retry_kind'] == retry_kind


def test_post_effect_output_failure_preserves_identity_and_never_suggests_a_new_operation(api_app):
    app, _, _ = api_app
    committed = []
    def effect(context, command):
        committed.append(command)
        return ApiRead({'invalid': float('nan')})
    router = ApiRouter(actor=app.actor, csrf=app.csrf, routes=(Route('POST', '/effect', parse_test_command, effect),))
    document = command()
    response = router.handle('POST', '/api/v1/effect', body=json.dumps(document).encode(), csrf_tokens=[app.csrf])
    body = json.loads(response.body)
    assert response.status == 503 and len(committed) == 1
    assert body['request_id'] == document['request_id'] and body['error']['retry_kind'] == 'unknown-external-response'


@pytest.mark.parametrize('review', [
    {'display_max_age_seconds': True}, {'revalidation_interval_seconds': 0}, {'display_max_age_seconds': 301},
    {'display_max_age_seconds': 10, 'revalidation_interval_seconds': 11},
])
def test_freshness_configuration_is_strict(review):
    with pytest.raises(ConfigurationError):
        PilotConfig.from_document({'version': 1, 'review': review})


def test_effective_bounds_enter_digest_and_safe_bootstrap(stack):
    base = PilotConfig.from_document({'version': 1})
    changed = base.override({'review': {'display_max_age_seconds': 20, 'revalidation_interval_seconds': 5}})
    assert changed.digest != base.digest
    app = compose(changed, dsn=stack[0].dsn).app
    body = json.loads(app.api.handle('GET', '/api/v1/bootstrap').body)
    assert body['data']['presentation'] == {'display_max_age_seconds': 20, 'revalidation_interval_seconds': 5}


@pytest.mark.parametrize('duplicate,value', [('Host', None), ('Origin', None), ('X-CSRF-Token', None), ('Content-Type', 'application/json')])
def test_duplicate_security_headers_never_dispatch(api_app, duplicate, value):
    app, url, calls = api_app
    address = urlsplit(url)
    connection = HTTPConnection(address.hostname, address.port, timeout=15)
    raw = json.dumps(command()).encode()
    supplied = {'Host': address.netloc, 'Origin': url, 'X-CSRF-Token': app.csrf, 'Content-Type': 'application/json', 'Content-Length': str(len(raw))}
    connection.putrequest('POST', '/api/v1/test-command', skip_host=True)
    for name, current in supplied.items():
        connection.putheader(name, current)
        if name == duplicate:
            connection.putheader(name, current if value is None else value)
    connection.endheaders(raw)
    response = connection.getresponse()
    assert response.status == (415 if duplicate == 'Content-Type' else 403)
    assert json.loads(response.read())['kind'] == 'error' and calls == []
    connection.close()
