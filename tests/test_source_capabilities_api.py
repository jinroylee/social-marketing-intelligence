"""S11 public readiness read: /api/v1/source-capabilities through the composed pilot (AC3-AC5, AC12)."""

import json
from urllib.request import OpenerDirector

import pytest

from smi_costs import CostScope, UsageAccounting
from smi_ingestion.adapters import capabilities
from smi_review.configuration import PilotConfig, compose, readiness
from smi_review.configuration.sources import source_facets
from test_costs import END, START
from test_publications import HUMAN


ORDER = [entry['route_id'] for entry in capabilities.entries()]
FACET_KEYS = {'installed', 'configuration', 'missing_prerequisites', 'manifest_check', 'permission', 'access', 'activation'}
PROVIDER = {'mode': 'provider', 'enabled': True, 'operation_authorized': True, 'source_use_authorized': True,
            'credential_env': 'PILOT_BD_TOKEN', 'scope_id': 'live-oct'}


def composed(stack, tmp_path, monkeypatch, routes=None, **sections):
    db = stack[0]
    UsageAccounting(db).migrate()
    doc = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema},
           'local': {'evidence_dir': str(tmp_path / 'evidence')}, 'routes': routes or {}, **sections}
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    monkeypatch.setenv('PILOT_BD_TOKEN', 'bd-credential-sentinel')
    return compose(PilotConfig.from_document(doc, base=tmp_path))


def get(app, target):
    response = app.api.handle('GET', target)
    return response.status, json.loads(response.body)


def bind_costs(db, ceiling='10'):
    costs = UsageAccounting(db)
    costs.migrate()
    costs.configure_scope(CostScope('live-oct', 'brightdata', 'tiktok-keyword', 'metered', 'USD', START, END,
        unit='declared-record-bound', rate_version='operator-test-only', unit_rate='1',
        measurement_basis='provider_reported'), HUMAN)
    costs.configure_route('brightdata-tiktok-keyword', 'live-oct', HUMAN, max_units='1')
    costs.configure_ceiling('live-oct', HUMAN, amount=ceiling, currency='USD', period_start=START, period_end=END)
    return costs


def test_r23_list_read_envelope_and_order(stack, tmp_path, monkeypatch):
    app = composed(stack, tmp_path, monkeypatch).app
    status, body = get(app, '/api/v1/source-capabilities')
    assert status == 200
    assert body['kind'] == 'read' and body['content_state'] == 'source_free'
    assert (body['frontier'], body['display_valid_until'], body['allowed_actions']) == (None, None, [])
    data = body['data']
    assert data['registry_version'] == 'source-capabilities-v1'
    assert data['configuration_digest'] == composed(stack, tmp_path, monkeypatch).config.digest
    assert [route['route_id'] for route in data['routes']] == ORDER
    assert all(set(route['readiness']) == FACET_KEYS for route in data['routes'])
    assert data['routes'][0] == {**capabilities.entry('fixture-json').document(), 'readiness': data['routes'][0]['readiness']}


def test_r23_one_route_read_and_the_undecided_path_is_absent(stack, tmp_path, monkeypatch):
    app = composed(stack, tmp_path, monkeypatch).app
    status, body = get(app, '/api/v1/source-capabilities/tiktok-oembed')
    assert status == 200 and body['data']['route_id'] == 'tiktok-oembed'
    assert body['data']['task_integration'] == 'not_task_integrated' and body['data']['native_namespace'] is None
    assert get(app, '/api/v1/sources')[0] == 404


@pytest.mark.parametrize('target', ['/api/v1/source-capabilities/..%2Fcampaigns', '/api/v1/source-capabilities/a/b',
                                    '/api/v1/source-capabilities/Brightdata-Tiktok-Keyword',
                                    '/api/v1/source-capabilities/brightdata%E2%80%90tiktok-keyword',
                                    '/api/v1/source-capabilities/%EF%BD%86%EF%BD%89%EF%BD%98%EF%BD%94%EF%BD%95%EF%BD%92%EF%BD%85-json',
                                    '/api/v1/source-capabilities/' + 'a' * 65, '/api/v1/source-capabilities/fixture_json',
                                    '/api/v1/source-capabilities/fixture-json%20', '/api/v1/source-capabilities/%00'])
def test_r16_r19_hostile_route_ids_are_invalid_requests(stack, tmp_path, monkeypatch, target):
    status, body = get(composed(stack, tmp_path, monkeypatch).app, target)
    assert status == 400
    assert body['error']['code'] == 'invalid_request'


def test_r19_ten_thousand_character_route_id_is_refused(stack, tmp_path, monkeypatch):
    status, _ = get(composed(stack, tmp_path, monkeypatch).app, '/api/v1/source-capabilities/' + 'a' * 8000)
    assert status == 400


@pytest.mark.parametrize('target', ['/api/v1/source-capabilities?x=1', '/api/v1/source-capabilities?',
                                    '/api/v1/source-capabilities?route=fixture-json', '/api/v1/source-capabilities/fixture-json?x=1',
                                    '/api/v1/source-capabilities/fixture-json?'])
def test_r20_query_keys_are_refused(stack, tmp_path, monkeypatch, target):
    status, body = get(composed(stack, tmp_path, monkeypatch).app, target)
    assert status == 400
    assert (body['error']['code'], body['error']['retry_kind']) == ('invalid_request', 'new-human-request')


def test_r21_well_formed_unknown_route_is_not_found(stack, tmp_path, monkeypatch):
    status, body = get(composed(stack, tmp_path, monkeypatch).app, '/api/v1/source-capabilities/x-recent-searc')
    assert status == 404
    assert (body['error']['code'], body['error']['retry_kind']) == ('not_found', 'same-read')


def test_r22_empty_route_segment_gets_the_router_not_found(stack, tmp_path, monkeypatch):
    status, body = get(composed(stack, tmp_path, monkeypatch).app, '/api/v1/source-capabilities/')
    assert status == 404 and body['error']['code'] == 'not_found'


def test_ac5_existing_routes_keep_accepting_an_empty_query_marker(stack, tmp_path, monkeypatch):
    app = composed(stack, tmp_path, monkeypatch).app
    assert get(app, '/api/v1/bootstrap?')[0] == get(app, '/api/v1/bootstrap')[0] == 200


def test_ac5_response_holds_no_secret_handle_path_or_owner_count(stack, tmp_path, monkeypatch):
    bind_costs(stack[0])
    manifest = tmp_path / 'live-manifest.json'
    manifest.write_text('{}')
    app = composed(stack, tmp_path, monkeypatch, routes={'brightdata_keyword': PROVIDER},
                   offline={'manifest': 'live-manifest.json'}).app
    _, body = get(app, '/api/v1/source-capabilities')
    text = json.dumps(body)
    for forbidden in ('bd-credential-sentinel', 'PILOT_BD_TOKEN', 'PILOT_TEST_DATABASE', 'gd_', 'snapshot_id', 'api.brightdata.com',
                      '/datasets/', str(manifest), 'live-manifest.json', 'live-oct', 'daily_allowance', 'keyword_count'):
        assert forbidden not in text


def test_r57_no_manifest_file_no_network_and_only_the_readiness_reader(stack, tmp_path, monkeypatch):
    holder = composed(stack, tmp_path, monkeypatch, offline={'manifest': 'missing.json'})
    calls = []
    original = holder.readiness

    def counted():
        calls.append(1)
        return original()
    from smi_review.configuration.sources import source_capabilities
    holder.app.workspace.source_capabilities = source_capabilities(holder.config, counted, {})
    monkeypatch.setattr(OpenerDirector, 'open', lambda *a, **k: pytest.fail('unexpected network call'))
    with holder.db.connect() as connection:
        before = connection.execute("SELECT sum(n_tup_ins + n_tup_upd + n_tup_del) AS n FROM pg_stat_user_tables WHERE schemaname=%s",
                                    (holder.db.schema,)).fetchone()['n']
    status, body = get(holder.app, '/api/v1/source-capabilities')
    assert status == 200
    assert calls == [1]
    routes = {route['route_id']: route['readiness'] for route in body['data']['routes']}
    for route in ('offline-keyword-json', 'fixture-json'):
        assert (routes[route]['configuration'], routes[route]['manifest_check']) == ('configured', 'at_task_admission')
    assert not (tmp_path / 'missing.json').exists()
    with holder.db.connect() as connection:
        after = connection.execute("SELECT sum(n_tup_ins + n_tup_upd + n_tup_del) AS n FROM pg_stat_user_tables WHERE schemaname=%s",
                                   (holder.db.schema,)).fetchone()['n']
    assert after == before


def test_r57_offline_routes_without_a_manifest_are_not_configured(stack, tmp_path, monkeypatch):
    _, body = get(composed(stack, tmp_path, monkeypatch).app, '/api/v1/source-capabilities/offline-keyword-json')
    assert body['data']['readiness'] == {'installed': True, 'configuration': 'not_configured', 'missing_prerequisites': [],
                                         'manifest_check': 'at_task_admission', 'permission': 'not_applicable',
                                         'access': 'not_applicable', 'activation': 'not_applicable'}


def test_ac4_not_configurable_routes(stack, tmp_path, monkeypatch):
    _, body = get(composed(stack, tmp_path, monkeypatch).app, '/api/v1/source-capabilities')
    for route in body['data']['routes']:
        if route['route_id'] in {'fixture-html', 'snapshot-json', 'brightdata-tiktok', 'tiktok-oembed', 'tiktok-web', 'monitoring-x'}:
            assert route['readiness'] == {'installed': True, 'configuration': 'not_configurable', 'missing_prerequisites': [],
                                          'manifest_check': 'not_applicable', 'permission': 'unrecorded',
                                          'access': 'not_applicable', 'activation': 'not_applicable'}


def test_r58_facets_follow_each_readiness_call_not_composition_time(stack, tmp_path, monkeypatch):
    costs = bind_costs(stack[0])
    holder = composed(stack, tmp_path, monkeypatch, routes={'brightdata_keyword': PROVIDER})
    _, first = get(holder.app, '/api/v1/source-capabilities/brightdata-tiktok-keyword')
    assert first['data']['readiness']['configuration'] == 'local_prerequisites_satisfied'
    assert first['data']['readiness']['activation'] == 'activated'
    costs.configure_ceiling('live-oct', HUMAN, amount='0.5', currency='USD', period_start=START, period_end=END)
    _, second = get(holder.app, '/api/v1/source-capabilities/brightdata-tiktok-keyword')
    projection = holder.readiness()['routes']['brightdata_keyword']
    assert second['data']['readiness']['configuration'] == projection['state'] == 'blocked'
    assert 'cost_allowance_exhausted' in second['data']['readiness']['missing_prerequisites']
    assert second['data']['readiness']['missing_prerequisites'] == projection['missing_prerequisites']


def test_r70_r71_facets_are_independent_of_each_other(stack, tmp_path, monkeypatch):
    holder = composed(stack, tmp_path, monkeypatch, routes={'brightdata_keyword': PROVIDER})
    satisfied = {'routes': {name: {'state': 'disabled', 'missing_prerequisites': []} for name in ('x_recent', 'brightdata_profile')}}
    satisfied['routes']['brightdata_keyword'] = {'state': 'local_prerequisites_satisfied', 'missing_prerequisites': []}
    facets = source_facets(holder.config, satisfied, {'brightdata_keyword': False})['brightdata-tiktok-keyword']
    assert (facets['configuration'], facets['permission'], facets['access'], facets['activation']) == (
        'local_prerequisites_satisfied', 'recorded', 'unknown', 'not_activated')
    denied = composed(stack, tmp_path, monkeypatch, routes={'brightdata_keyword': {**PROVIDER, 'source_use_authorized': False}})
    _, body = get(denied.app, '/api/v1/source-capabilities/brightdata-tiktok-keyword')
    assert body['data']['readiness']['permission'] == 'denied'
    assert body['data']['readiness']['configuration'] == 'blocked'
    assert 'source_use_authorization_required' in body['data']['readiness']['missing_prerequisites']


def test_ac4_simulated_routes_are_not_applicable_and_never_verified(stack, tmp_path, monkeypatch):
    _, body = get(composed(stack, tmp_path, monkeypatch).app, '/api/v1/source-capabilities')
    for route in body['data']['routes']:
        assert route['readiness']['access'] in {'unknown', 'not_applicable'}
        if route['route_id'] in {'x-recent-search', 'brightdata-tiktok-keyword', 'brightdata-tiktok-profile'}:
            assert (route['readiness']['permission'], route['readiness']['activation']) == ('not_applicable', 'not_applicable')
            assert route['readiness']['configuration'] == 'disabled'


def test_ac3_app_without_composition_reports_configuration_required(stack, tmp_path):
    from smi_review import ReviewApp

    app = ReviewApp(stack[0], 'local-reviewer', 'local')
    status, body = get(app, '/api/v1/source-capabilities')
    assert status == 503 and body['error']['code'] == 'configuration_required'


def test_r56_readiness_output_is_unchanged_without_the_key_and_changes_only_the_digest_with_it(stack, tmp_path, monkeypatch):
    db = stack[0]
    UsageAccounting(db).migrate()
    base = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema}}
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    without = readiness(PilotConfig.from_document(base, base=tmp_path), database=db)
    keyed = readiness(PilotConfig.from_document({**base, 'sources': {'capability_registry': 'source-capabilities-v1'}}, base=tmp_path),
                      database=db)
    assert set(without) == {'configuration_digest', 'routes', 'runtime'}
    assert set(without['routes']) == {'model', 'x_recent', 'brightdata_keyword', 'brightdata_profile', 'email'}
    assert {key: value for key, value in keyed.items() if key != 'configuration_digest'} == {
        key: value for key, value in without.items() if key != 'configuration_digest'}
    assert keyed['configuration_digest'] != without['configuration_digest']


# R56: readiness(D) printed by the base commit 8ca1200 for this exact document (DB-free: every route disabled).
PRE_S11 = json.loads('{"configuration_digest": "6ed0c350a570d6d6d5f43735812ea083586ef4409a5ad07ff40fd82748fa1554", "routes": {"brightdata_keyword": {"enabled": false, "installed": true, "live_acceptance": "not_applicable", "missing_prerequisites": [], "mode": "simulated", "recorded_authority": "required_per_topic_or_schedule_and_task", "state": "disabled"}, "brightdata_profile": {"enabled": false, "installed": true, "live_acceptance": "not_applicable", "missing_prerequisites": [], "mode": "simulated", "state": "disabled"}, "email": {"enabled": false, "installed": false, "live_acceptance": "not_applicable", "missing_prerequisites": ["email_transport_uninstalled"], "mode": "simulated", "state": "disabled"}, "model": {"enabled": false, "installed": true, "live_acceptance": "not_applicable", "missing_prerequisites": [], "mode": "simulated", "state": "disabled", "unsupported_capabilities": ["semantic_detection", "language_understanding", "recommendation_quality"]}, "x_recent": {"enabled": false, "installed": true, "live_acceptance": "not_applicable", "missing_prerequisites": [], "mode": "simulated", "recorded_authority": "required_per_topic_or_schedule_and_task", "state": "disabled"}}, "runtime": {"installed": true, "missing_prerequisites": ["runtime"], "state": "blocked"}}')
LITERAL_DOC = {'version': 1, 'local': {'evidence_dir': '/nonexistent/s11-evidence'}}


def test_r56_literal_pre_s11_projection_holds_without_the_key():
    from pathlib import Path
    assert readiness(PilotConfig.from_document(LITERAL_DOC, base=Path('/nonexistent')), environ={}) == PRE_S11


def test_r56_with_the_key_only_the_digest_differs():
    from pathlib import Path
    keyed = readiness(PilotConfig.from_document({**LITERAL_DOC, 'sources': {'capability_registry': 'source-capabilities-v1'}},
                                                base=Path('/nonexistent')), environ={})
    assert keyed['configuration_digest'] != PRE_S11['configuration_digest']
    assert {k: v for k, v in keyed.items() if k != 'configuration_digest'} == {k: v for k, v in PRE_S11.items() if k != 'configuration_digest'}


def test_r56_near_miss_a_selection_table_changes_the_digest(tmp_path):
    from pathlib import Path
    doc = {**LITERAL_DOC, 'offline': {'selection': {'version': 'v', 'method': 'bounded-recency-engagement-v1', 'recency_rule': 'published_at_desc',
           'recency_bucket_days': 1, 'engagement_rule': 'route_primary_metric_desc', 'trend_baseline': 'none', 'unknown_disposition': 'after_known'}}}
    assert readiness(PilotConfig.from_document(doc, base=Path('/nonexistent')), environ={})['configuration_digest'] != PRE_S11['configuration_digest']
