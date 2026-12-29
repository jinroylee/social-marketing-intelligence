"""S11 source capability registry: exact installed entries, digests, reads and agreement rows."""

import ast
import hashlib
import json
from pathlib import Path

import pytest

from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.capabilities import SourceCapabilities
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext


ROOT = Path(__file__).parents[1]
ACTOR = ActorContext('local', 'local-reviewer', 'human')
ORDER = ['fixture-json', 'fixture-html', 'snapshot-json', 'offline-keyword-json', 'brightdata-tiktok-keyword',
         'brightdata-tiktok', 'brightdata-tiktok-profile', 'brightdata-tiktok-detail', 'tiktok-oembed', 'tiktok-web', 'x-recent-search', 'monitoring-x']
POST_FIELDS = ['author_account', 'caption', 'handle', 'published_at']
def times(published, captured, measured):
    return {'published_at': published, 'captured_at': captured, 'measured_at': measured}


X_METRICS = ['x_public_like_count', 'x_public_reply_count', 'x_public_repost_count']
X_UNAVAILABLE = ['author_account', 'creator', 'product_association']

# AC1: the literal contract table. Values are written out, not read from the registry (C8.2).
EXPECTED = {
    'fixture-json': (['reference_lookup'], 'tiktok', 'fixture:public', POST_FIELDS, [], ['synthetic.views.v1'],
                     times('returned', 'source_record', 'source_as_of_or_captured_at'),
                     {'max_manifest_items': 100, 'max_manifest_bytes': 1048576}, 'manifest', 'task_supplied_reference', True),
    'fixture-html': (['reference_lookup'], 'tiktok', 'fixture:public', POST_FIELDS, [], ['synthetic.views.v1'],
                     times('returned', 'source_record', 'source_as_of_or_captured_at'), {}, 'manifest', 'not_task_integrated', False),
    'snapshot-json': (['snapshot_import'], 'tiktok', 'web:public', POST_FIELDS + ['url'], [],
                      ['tiktok.web.comments.v1', 'tiktok.web.likes.v1', 'tiktok.web.shares.v1', 'tiktok.web.views.v1'],
                      times('returned', 'source_record', 'captured_at'), {'max_snapshot_bytes': 16777216},
                      'recorded_export', 'not_task_integrated', False),
    'offline-keyword-json': (['keyword_discovery'], 'tiktok', 'offline-keyword:public', POST_FIELDS, [], ['synthetic.views.v1'],
                             times('returned', 'source_record', 'source_as_of_or_captured_at'),
                             {'max_corpus_records': 100, 'max_corpus_bytes': 1048576, 'records_per_request': 1},
                             'manifest', 'task_discovery', True),
    'brightdata-tiktok-keyword': (['keyword_discovery'], 'tiktok', 'brightdata:tiktok-posts', POST_FIELDS,
                                  ['collect_count', 'comment_count', 'create_time', 'description', 'digg_count', 'play_count',
                                   'post_id', 'profile_id', 'profile_username'],
                                  ['brightdata.tiktok.play_count.v1', 'brightdata.tiktok.collect_count.v1',
                                   'brightdata.tiktok.comment_count.v1', 'brightdata.tiktok.digg_count.v1'],
                                  times('returned', 'unknown', 'unknown'),
                                  {'records_per_request': 1, 'max_request_body_bytes': 8192, 'max_response_bytes': 65536},
                                  'manifest', 'task_discovery', True),
    'brightdata-tiktok': (['profile_lookup'], 'tiktok', 'tiktok:public',
                          ['author_account', 'biography', 'caption', 'handle', 'nickname', 'post_url', 'profile_url', 'published_at'], [],
                          ['brightdata.collect_count.v1', 'brightdata.comment_count.v1', 'brightdata.digg_count.v1',
                           'brightdata.followers.v1', 'brightdata.following.v1', 'brightdata.likes.v1', 'brightdata.play_count.v1',
                           'brightdata.share_count.v1', 'brightdata.videos_count.v1'],
                          times('returned', 'retrieval_clock', 'captured_at'),
                          {'max_profiles': 3, 'max_posts': 10, 'max_paid_requests': 6, 'max_http_requests': 24, 'max_response_bytes': 262144},
                          'brightdata-unpublished-local-prototype-unverified', 'not_task_integrated', False),
    'brightdata-tiktok-profile': (['profile_field_supplement'], 'tiktok', 'tiktok:public', ['nickname'],
                                  ['account_equivalence_unestablished', 'biography', 'profile_metrics'], [],
                                  times('not_returned', 'unknown', 'not_applicable'),
                                  {'max_requests': 1, 'max_response_bytes': 262144}, 'manifest', 'task_supplementation', True),
    'brightdata-tiktok-detail': (['profile_field_supplement'], 'tiktok', 'tiktok:public', ['author_account', 'post_url', 'published_at'],
                                 ['account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history', 'nickname'],
                                 ['brightdata.collect_count.v1', 'brightdata.comment_count.v1', 'brightdata.digg_count.v1',
                                  'brightdata.followers.v1', 'brightdata.following.v1', 'brightdata.likes.v1', 'brightdata.play_count.v1',
                                  'brightdata.share_count.v1', 'brightdata.videos_count.v1'],
                                 times('returned', 'unknown', 'unknown'),
                                 {'max_requests': 1, 'max_records': 10, 'max_response_bytes': 262144}, 'manifest', 'task_supplementation', True),
    'tiktok-oembed': (['reference_lookup'], 'tiktok', None, [],
                      ['audience_geography', 'engagement_counts', 'follower_count', 'post_history', 'sales_outcomes', 'view_count'], [],
                      times('not_returned', 'retrieval_clock', 'not_applicable'),
                      {'max_references': 10, 'max_attempts_per_reference': 2, 'max_http_attempts': 10, 'max_response_bytes': 65536},
                      'tiktok-oembed-reference-only', 'not_task_integrated', False),
    'tiktok-web': (['reference_lookup'], 'tiktok', 'web:public', POST_FIELDS + ['url'], ['comparison_grade_post_history'],
                   ['tiktok.web.comments.v1', 'tiktok.web.likes.v1', 'tiktok.web.saves.v1', 'tiktok.web.shares.v1', 'tiktok.web.views.v1'],
                   times('returned', 'retrieval_clock', 'captured_at'),
                   {'max_references': 10, 'max_http_attempts': 10, 'max_response_bytes': 1048576},
                   'tiktok-web-local-experiment', 'not_task_integrated', False),
    'x-recent-search': (['recent_search'], 'x', 'public', ['caption', 'published_at'], X_UNAVAILABLE, X_METRICS,
                        times('returned', 'unknown', 'unknown'),
                        {'max_requests': 1, 'max_records': 10, 'max_request_bytes': 2048, 'max_response_bytes': 65536, 'max_window_days': 7},
                        'monitoring_source_policy', 'monitoring', False),
    'monitoring-x': (['capture_promotion'], 'x', 'public', ['author_account', 'caption', 'published_at'], X_UNAVAILABLE, X_METRICS,
                     times('returned', 'source_record', 'source_record'), {'max_records_per_run': 1},
                     'monitoring_source_policy', 'monitoring', False),
}
KEYS = ('operations', 'platform', 'native_namespace', 'fields', 'unavailable_fields', 'metrics', 'time_semantics',
        'limits', 'policy_basis', 'task_integration', 'acquires_task_records')
SUPPLEMENT = {'field': 'nickname', 'subject': 'account', 'billing': 'shared_cost_scope_with:brightdata-tiktok-keyword',
              'parent_scope': 'original_run_remaining', 'policy_version': 'missing-nickname-v1'}
DETAIL_SUPPLEMENT = {'field': 'profile_metrics|post_history', 'subject': 'account', 'billing': 'shared_cost_scope_with:brightdata-tiktok-keyword',
                     'parent_scope': 'original_run_remaining', 'policy_version': 'supplementary-detail-v1'}


def canonical_digest(value):
    """Independent canonical JSON digest from the contract definition."""
    text = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def test_ac1_entries_are_the_twelve_installed_routes_in_order():
    entries = capabilities.entries()
    assert [entry['route_id'] for entry in entries] == ORDER
    assert len(entries) == 12


@pytest.mark.parametrize('route_id', ORDER)
def test_ac1_entry_has_exact_keys_and_contract_values(route_id):
    entry = {item['route_id']: item for item in capabilities.entries()}[route_id]
    assert set(entry) == {'route_id', 'registry_version', 'label', *KEYS, 'supplement', 'entry_digest'}
    assert entry['registry_version'] == 'source-capabilities-v1'
    assert isinstance(entry['label'], str) and entry['label'].strip()
    assert tuple(entry[key] for key in KEYS) == EXPECTED[route_id]
    assert entry['supplement'] == {'brightdata-tiktok-profile': SUPPLEMENT, 'brightdata-tiktok-detail': DETAIL_SUPPLEMENT}.get(route_id)


def test_ac1_only_the_two_keyword_routes_discover():
    discovering = [entry['route_id'] for entry in capabilities.entries() if 'keyword_discovery' in entry['operations']]
    assert discovering == ['offline-keyword-json', 'brightdata-tiktok-keyword']


@pytest.mark.parametrize('route_id', ORDER)
def test_entry_digest_is_canonical_json_of_material_keys(route_id):
    entry = {item['route_id']: item for item in capabilities.entries()}[route_id]
    material = {key: entry[key] for key in ('route_id', *KEYS, 'supplement')}
    assert entry['entry_digest'] == canonical_digest(material)
    assert len(entry['entry_digest']) == 64 and entry['entry_digest'] == entry['entry_digest'].lower()


def test_baseline_digests_equal_the_installed_version_one_entries():
    assert capabilities.REGISTRY_VERSION == 'source-capabilities-v1'
    assert {entry['route_id']: entry['entry_digest'] for entry in capabilities.entries()} == capabilities.BASELINE_DIGESTS


def test_r50_label_change_is_not_material_and_field_change_is():
    entry = capabilities.entry('offline-keyword-json')
    relabelled = capabilities.replace_entry(entry, label='Renamed offline keyword fixture')
    assert relabelled.digest() == entry.digest()
    changed = capabilities.replace_entry(entry, fields=('caption',))
    assert changed.digest() != entry.digest()


def test_entries_are_copies_that_callers_cannot_change():
    first = capabilities.entries()
    first[0]['fields'].append('invented')
    first[0]['limits']['max_manifest_items'] = 1
    assert capabilities.entries()[0]['fields'] == POST_FIELDS
    assert capabilities.entries()[0]['limits']['max_manifest_items'] == 100


def facets(route):
    return {'installed': True, 'configuration': 'not_configurable', 'missing_prerequisites': [],
            'manifest_check': 'not_applicable', 'permission': 'unrecorded', 'access': 'not_applicable',
            'activation': 'not_applicable', 'route': route}


def counting_reader():
    calls = []

    def readiness():
        calls.append(1)
        return {route: facets(route) for route in ORDER}
    return readiness, calls


def test_ac3_read_returns_entry_plus_readiness_with_one_reader_call():
    reader, calls = counting_reader()
    read = SourceCapabilities('local', reader).read('tiktok-web', ACTOR)
    assert calls == [1]
    assert read['readiness'] == facets('tiktok-web')
    assert {k: v for k, v in read.items() if k != 'readiness'} == capabilities.entry('tiktok-web').document()


def test_ac3_read_all_calls_reader_once_and_keeps_order():
    reader, calls = counting_reader()
    reads = SourceCapabilities('local', reader).read_all(ACTOR)
    assert calls == [1]
    assert [read['route_id'] for read in reads] == ORDER
    assert all(read['readiness']['route'] == read['route_id'] for read in reads)


@pytest.mark.parametrize('route', ['brightdata-tiktok-profile ', 'monitoring_x', '', 'BRIGHTDATA-TIKTOK', 'x-recent-searc',
                                   'ｆｉｘｔｕｒｅ-json', 'fixture-json\x00', None, 7])
def test_r38_unknown_route_is_refused_before_readiness(route):
    reader, calls = counting_reader()
    with pytest.raises(EvidenceError) as error:
        SourceCapabilities('local', reader).read(route, ACTOR)
    assert error.value.code == 'unknown_source_route'
    assert calls == []


@pytest.mark.parametrize('actor', [ActorContext('other', 'local-reviewer', 'human'), ActorContext('local', ' ', 'human')])
def test_ac3_foreign_workspace_is_denied_before_any_read(actor):
    reader, calls = counting_reader()
    service = SourceCapabilities('local', reader)
    for call in (lambda: service.read('tiktok-web', actor), lambda: service.read_all(actor)):
        with pytest.raises(EvidenceError) as error:
            call()
        assert error.value.code == 'workspace_access_denied'
    assert calls == []


def test_ac3_registry_module_opens_no_file_network_or_database(monkeypatch):
    import builtins
    import socket
    import urllib.request

    def forbidden(*args, **kwargs):
        raise AssertionError('registry read must not open a file, socket or connection')
    monkeypatch.setattr(builtins, 'open', forbidden)
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(urllib.request.OpenerDirector, 'open', forbidden)
    reader, calls = counting_reader()
    assert len(SourceCapabilities('local', reader).read_all(ACTOR)) == 12
    assert calls == [1]


@pytest.mark.parametrize('module', ['src/smi_review/proposal_views.py', 'src/smi_review/task_views.py',
                                    'src/smi_tasks/assistant/__init__.py', 'src/smi_review/research_reads.py', 'src/smi_review/tools/__init__.py'])
def test_ac12_capability_consumers_import_no_adapter_module(module):
    tree = ast.parse((ROOT / module).read_text(encoding='utf-8'))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            imported.append(('.' * node.level) + (node.module or ''))
    assert imported, 'the module has imports to check'
    assert not [name for name in imported if name.startswith('smi_ingestion.adapters') or '.adapters' in name]


def test_ac12_import_check_near_miss_detects_an_adapter_import():
    tree = ast.parse('from smi_ingestion.adapters.keyword_fixture import ROUTE\n')
    names = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    assert [name for name in names if name.startswith('smi_ingestion.adapters')] == ['smi_ingestion.adapters.keyword_fixture']


def test_r48_installed_constants_agree_with_registry():
    from smi_ingestion.adapters import bright_data, keyword_fixture, tiktok_keyword, tiktok_oembed, tiktok_web
    from smi_ingestion.adapters.json_fixture import JsonFixtureMapper
    from smi_ingestion.evidence_sets import snapshot
    from smi_monitoring.polling import route as x_route
    from smi_review.configuration.readiness import SOURCE_CONTRACTS
    from smi_tasks.supplementation.policy import SupplementationPolicy
    def entry(route):
        return capabilities.entry(route).document()
    assert {adapter for adapter, *_ in SOURCE_CONTRACTS.values()} == {'x-recent-search', 'brightdata-tiktok-keyword',
                                                                      'brightdata-tiktok-profile'}
    assert all(capabilities.entry(adapter) for adapter, *_ in SOURCE_CONTRACTS.values())
    assert x_route.ROUTE == 'x-recent-search'
    limits = entry('x-recent-search')['limits']
    assert (x_route.BOUNDS['max_requests'], x_route.MAX_RECORDS, x_route.MAX_BYTES, x_route.BOUNDS['max_request_bytes']) == (
        limits['max_requests'], limits['max_records'], limits['max_response_bytes'], limits['max_request_bytes'])
    assert tiktok_keyword.ROUTE == 'brightdata-tiktok-keyword' and keyword_fixture.ROUTE == 'offline-keyword-json'
    policy = SupplementationPolicy(expected_information_value=1, minimum_information_value=1)
    supplement = entry('brightdata-tiktok-profile')['supplement']
    assert (policy.route, policy.field, policy.version) == ('brightdata-tiktok-profile', supplement['field'], supplement['policy_version'])
    profile = entry('brightdata-tiktok')['limits']
    assert (profile['max_profiles'], profile['max_posts'], profile['max_paid_requests'],
                                                 profile['max_http_requests'], profile['max_response_bytes']) == (bright_data._MAX_PROFILES, bright_data._MAX_POSTS, bright_data._MAX_PAID_REQUESTS, bright_data._MAX_HTTP_REQUESTS,
            bright_data._MAX_RESPONSE_BYTES)
    assert entry('brightdata-tiktok-profile')['limits']['max_response_bytes'] == bright_data._MAX_RESPONSE_BYTES
    web = entry('tiktok-web')['limits']
    assert (
        web['max_references'], web['max_http_attempts'], web['max_response_bytes']) == (tiktok_web._MAX_REFERENCES, tiktok_web._MAX_ATTEMPTS, tiktok_web._MAX_RESPONSE_BYTES)
    assert sorted(tiktok_oembed._UNAVAILABLE_FIELDS) == entry('tiktok-oembed')['unavailable_fields']
    assert entry('snapshot-json')['limits']['max_snapshot_bytes'] == snapshot.MAX_SNAPSHOT_BYTES
    assert sorted(f'tiktok.web.{name}.v1' for name in snapshot.METRICS) == entry('snapshot-json')['metrics']
    assert sorted(f'tiktok.web.{name}.v1' for name in tiktok_web._POST_METRICS.values()) == entry('tiktok-web')['metrics']
    assert JsonFixtureMapper.namespace == entry('fixture-json')['native_namespace']
    assert keyword_fixture.KeywordFixtureMapper.namespace == entry('offline-keyword-json')['native_namespace']


def test_r48_agreement_check_near_miss_fails_on_a_changed_copy():
    changed = dict(capabilities.entry('x-recent-search').document()['limits'], max_records=11)
    from smi_monitoring.polling import route as x_route
    assert changed['max_records'] != x_route.MAX_RECORDS


@pytest.mark.parametrize('route,expected', [
    ('fixture-json', (False, 'supplied-reference-fixture-v1', 'keyword_discovery_unavailable_supplied_reference_route')),
    ('offline-keyword-json', (True, 'literal-caption-subject-time-v1', None)),
    ('brightdata-tiktok-keyword', (True, 'brightdata-keyword-caption-time-v1', None)),
])
def test_r47_r51_offline_route_capability_values_unchanged_and_read_from_registry(tmp_path, route, expected):
    from smi_tasks import OfflineRoute
    manifest = tmp_path / 'manifest.json'
    if route == 'fixture-json':
        document = {'adapter': route, 'synthetic': True, 'items': []}
    elif route == 'offline-keyword-json':
        document = {'adapter': route, 'synthetic': True, 'response_path': 'r.json', 'response_sha256': '0' * 64}
    else:
        document = {'adapter': route, 'provider_id': 'brightdata', 'format_version': 'tiktok-posts-2026-10-23',
                    'synthetic': False, 'policy': {'context_id': 'c', 'can_process': True, 'can_retain': True, 'can_display': True}}
    manifest.write_text(json.dumps(document))
    result = OfflineRoute(manifest).capability()
    assert list(result) == ['route', 'query_discovery', 'method', 'unavailable_reason']
    assert result == {'route': route, 'query_discovery': expected[0], 'method': expected[1], 'unavailable_reason': expected[2]}
    assert result['method'] == capabilities.TASK_METHODS[route]
