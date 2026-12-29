"""S11-A01: each registry entry agrees with the receipt of its real collector and mapper on simulated I/O (AC2)."""

from datetime import datetime, UTC
import json

import pytest

from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.bright_data import (BrightDataNicknameMapper, BrightDataProfileFieldCollector, BrightDataTikTokCollector,
                                                BrightDataTikTokMapper, BrightDataTransport)
from smi_ingestion.adapters.html_fixture import HtmlFixtureMapper
from smi_ingestion.adapters.json_fixture import JsonFixtureMapper
from smi_ingestion.adapters.keyword_fixture import KeywordFixtureCollector, KeywordFixtureMapper
from smi_ingestion.adapters.local import LocalFileCollector
from smi_ingestion.adapters.tiktok_oembed import OEmbedHTTPResponse, TikTokOEmbedCollector, TikTokOEmbedMapper
from smi_ingestion.adapters.tiktok_web import TikTokWebCollector, TikTokWebMapper, WebHTTPResponse
from smi_ingestion.contracts import RawObservation, RunLimits
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets.snapshot import normalize_record


CLOCK = datetime(2026, 10, 31, 12, tzinfo=UTC)
LIMITS = RunLimits(max_requests=100, max_pages=100, max_records=100)


def observed(draft):
    return RawObservation('obs', 'run', draft.source_item_key, draft.adapter_id, draft.provider_id, draft.format_version,
                          draft.reference, draft.media_type, draft.captured_at, draft.source_as_of, CLOCK, draft.policy,
                          draft.synthetic, 'hash', None, draft.coverage)


def drain(collector, manifest, limits=LIMITS, calls=100):
    drafts, checkpoint, attempts = [], {}, 0
    for _ in range(calls):
        batch = collector.collect(manifest, checkpoint, limits)
        drafts += list(batch.items)
        attempts += batch.request_attempts
        checkpoint = batch.next_checkpoint
        if batch.complete or batch.waiting:
            break
    return drafts, attempts


def compare(route, drafts, batches, *, source_capture=None, allow_empty=False):
    """The AC2 comparison: fields, metrics, unavailable fields, namespaces and the captured_at rule."""
    entry = capabilities.entry(route).document()
    assert drafts, 'the collector produced a receipt'
    fields = {f.field for batch in batches for f in batch.fields if not f.field.startswith('metric:')}
    metrics = {m.definition for batch in batches for m in batch.metrics}
    namespaces = {key.namespace for batch in batches for key in batch.entities}
    unavailable = {name for draft in drafts for name in draft.coverage.get('unavailable_fields', [])}
    assert fields <= set(entry['fields'])
    assert metrics <= set(entry['metrics'])
    assert unavailable <= set(entry['unavailable_fields'])
    if entry['native_namespace'] is None:
        assert namespaces == set()
    else:
        assert namespaces <= {entry['native_namespace']}
    if not allow_empty:
        assert fields and namespaces, 'the mapper returned at least one field and entity (C8.3)'
    rule = entry['time_semantics']['captured_at']
    for draft in drafts:
        if rule == 'unknown':
            assert draft.captured_at is None
        elif rule == 'retrieval_clock':
            assert draft.captured_at == CLOCK
        else:
            assert draft.captured_at == (source_capture(draft) if source_capture else draft.captured_at)
    return entry


def fixture_record(native_id, **video):
    return {'account': {'id': 'a-' + native_id, 'handle': 'h' + native_id},
            'video': {'id': native_id, 'author_id': 'a-' + native_id, 'caption': 'Night serum routine',
                      'published_at': '2026-10-30T10:00:00Z', 'metrics': {'views': 5}, **video},
            'subjects': ['brand-a'], 'captured_at': '2026-10-31T00:00:00Z', 'reference': f'synthetic://video/{native_id}'}


def test_fixture_json_receipt(tmp_path):
    (tmp_path / 'a.json').write_text(json.dumps(fixture_record('1')))
    (tmp_path / 'b.json').write_text(json.dumps(fixture_record('2')))
    manifest = {'adapter': 'fixture-json', 'provider_id': 'offline', 'format_version': 'v1', 'synthetic': True, '_base': str(tmp_path),
                'policy': {'context_id': 'c', 'can_process': True, 'can_retain': True, 'can_display': True},
                'items': [{'path': 'a.json', 'captured_at': '2026-10-31T00:00:00Z'}, {'path': 'b.json'}]}
    drafts, _ = drain(LocalFileCollector('fixture-json'), manifest)
    batches = [JsonFixtureMapper().normalize(observed(d), d.payload) for d in drafts]
    captures = {d.source_item_key: d.captured_at for d in drafts}
    entry = compare('fixture-json', drafts, batches, source_capture=lambda d: captures[d.source_item_key])
    assert [d.captured_at for d in drafts] == [datetime(2026, 10, 31, tzinfo=UTC), None]
    assert len(manifest['items']) <= entry['limits']['max_manifest_items']


def test_fixture_html_receipt(tmp_path):
    (tmp_path / 'p.html').write_text('<article data-platform="tiktok" data-author-id="a1" data-video-id="v1" '
                                     'data-published-at="2026-10-01T00:00:00Z"><span class="handle">h</span>'
                                     '<p class="caption">c</p><span class="views">12</span></article>')
    manifest = {'adapter': 'fixture-html', 'provider_id': 'offline', 'format_version': 'v1', 'synthetic': True, '_base': str(tmp_path),
                'policy': {'context_id': 'c', 'can_process': True, 'can_retain': True, 'can_display': True},
                'items': [{'path': 'p.html', 'captured_at': '2026-10-31T00:00:00Z'}]}
    drafts, _ = drain(LocalFileCollector('fixture-html'), manifest)
    batches = [HtmlFixtureMapper().normalize(observed(d), d.payload) for d in drafts]
    compare('fixture-html', drafts, batches)


def keyword_manifest(tmp_path, records):
    import hashlib
    response = tmp_path / 'r.json'
    response.write_text(json.dumps({'records': records}))
    return {'adapter': 'offline-keyword-json', 'provider_id': 'offline', 'format_version': 'v1', 'synthetic': True, '_base': str(tmp_path),
            'response_path': 'r.json', 'response_sha256': hashlib.sha256(response.read_bytes()).hexdigest(),
            'policy': {'context_id': 'c', 'can_process': True, 'can_retain': True, 'can_display': True}}


SCOPE = {'query': 'serum', 'subject_ids': ['brand-a'], 'published_from': '2026-10-01T00:00:00Z',
         'published_before': '2026-11-01T00:00:00Z'}


def test_offline_keyword_receipt_and_per_call_bound(tmp_path):
    manifest = keyword_manifest(tmp_path, [fixture_record('1'), fixture_record('2')])
    collector = KeywordFixtureCollector(SCOPE, 'v1')
    entry = capabilities.entry('offline-keyword-json').document()
    first = collector.collect(manifest, {}, LIMITS)
    assert len(first.items) <= entry['limits']['records_per_request']
    drafts, _ = drain(collector, manifest)
    batches = [KeywordFixtureMapper().normalize(observed(d), d.payload) for d in drafts]
    compare('offline-keyword-json', drafts, batches, source_capture=lambda d: datetime(2026, 10, 31, tzinfo=UTC))


def test_r61_offline_keyword_record_without_capture_is_valid_under_source_record(tmp_path):
    record = fixture_record('1')
    record.pop('captured_at')
    manifest = keyword_manifest(tmp_path, [record])
    drafts, _ = drain(KeywordFixtureCollector(SCOPE, 'v1'), manifest)
    batches = [KeywordFixtureMapper().normalize(observed(d), d.payload) for d in drafts]
    compare('offline-keyword-json', drafts, batches, source_capture=lambda d: None)
    assert drafts[0].captured_at is None


def test_offline_keyword_corpus_above_the_limit_is_refused(tmp_path):
    entry = capabilities.entry('offline-keyword-json').document()
    manifest = keyword_manifest(tmp_path, [fixture_record(str(i)) for i in range(entry['limits']['max_corpus_records'] + 1)])
    with pytest.raises(EvidenceError) as error:
        KeywordFixtureCollector(SCOPE, 'v1').collect(manifest, {}, LIMITS)
    assert error.value.code == 'invalid_discovery_response'


def test_brightdata_keyword_receipt_and_request_bounds(monkeypatch):
    import io
    from urllib.request import OpenerDirector
    from smi_ingestion.adapters.tiktok_keyword import LiveDiscoveryConfig, TikTokKeywordCollector, TikTokKeywordMapper

    sent = []

    def send(opener, request, data=None, timeout=None):
        sent.append(request)
        body = io.BytesIO(json.dumps([{'url': 'https://www.tiktok.com/@example/video/1234', 'post_id': '1234', 'profile_id': '9876',
                                       'account_id': 'example', 'profile_username': 'example', 'description': 'Night serum routine',
                                       'create_time': '2026-10-30T00:00:00Z', 'play_count': 42}]).encode())
        body.status, body.headers = 200, {}
        return body
    monkeypatch.setattr(OpenerDirector, 'open', send)
    config = LiveDiscoveryConfig(enabled=True, operation_authorized=True, source_use_authorized=True, api_key='k')
    collector = TikTokKeywordCollector(SCOPE, config, cost_configured=True, clock=lambda: CLOCK)
    manifest = {'adapter': 'brightdata-tiktok-keyword', 'policy': {'context_id': 'c', 'can_process': True, 'can_retain': True, 'can_display': True}}
    drafts, attempts = drain(collector, manifest)
    batches = [TikTokKeywordMapper().normalize(observed(d), d.payload) for d in drafts]
    entry = compare('brightdata-tiktok-keyword', drafts, batches)
    body = json.loads(sent[0].data)
    assert body['input'][0]['num_of_posts'] == body['limit_per_input'] == entry['limits']['records_per_request']
    assert len(sent[0].data) <= entry['limits']['max_request_body_bytes']
    assert len(sent) == 1 and attempts <= 1


class BrightDataFake:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []

    def fetch(self, dataset_id, profile_url, num_of_posts, token, max_bytes):
        self.calls.append(max_bytes)
        return self.responses.pop(0)

    def progress(self, snapshot_id, token):
        return self.responses.pop(0)

    def snapshot(self, snapshot_id, token, max_bytes):
        return self.responses.pop(0)


PROFILE = 'https://www.tiktok.com/@synthetic_fixture_account'


def test_brightdata_profile_lookup_receipt_and_bounds():
    from smi_ingestion.adapters.bright_data import BrightDataHTTPResponse

    profile = BrightDataHTTPResponse(200, json.dumps([{'account_id': '123456789', 'url': PROFILE, 'nickname': 'n', 'biography': 'b',
                                                       'followers': 1, 'following': 2, 'likes': 3, 'videos_count': 4}]).encode())
    posts = BrightDataHTTPResponse(200, json.dumps([{'post_id': '7553300000000000000', 'profile_url': PROFILE,
        'post_url': PROFILE + '/video/7553300000000000000', 'description': 'c', 'create_time': '2026-09-01T12:00:00Z',
        'play_count': 0, 'comment_count': 2, 'share_count': 1, 'digg_count': 1, 'collect_count': 1, 'profile_id': '123456789'}]).encode())
    transport = BrightDataFake(profile, posts)
    collector = BrightDataTikTokCollector(transport, lambda: CLOCK, lambda: 'token')
    drafts, _ = drain(collector, {'adapter': 'brightdata-tiktok', 'references': [PROFILE], 'num_of_posts': 10})
    batches = [BrightDataTikTokMapper().normalize(observed(d), d.payload) for d in drafts]
    entry = compare('brightdata-tiktok', drafts, batches)
    assert len(transport.calls) <= entry['limits']['max_paid_requests']
    assert all(cap <= entry['limits']['max_response_bytes'] for cap in transport.calls)


def test_brightdata_profile_field_supplement_receipt(monkeypatch):
    from smi_ingestion.adapters.bright_data import BrightDataHTTPResponse

    caps = []

    def fetch_profile_field(self, url, token, max_bytes):
        caps.append(max_bytes)
        return BrightDataHTTPResponse(200, json.dumps([{'account_id': '123456789', 'url': PROFILE, 'nickname': 'Creator'}]).encode())
    monkeypatch.setattr(BrightDataTransport, 'fetch_profile_field', fetch_profile_field)
    collector = BrightDataProfileFieldCollector({'profile_url': PROFILE, 'native_id': '123456789'}, 'token', clock=lambda: CLOCK)
    manifest = {'policy': {'context_id': 'c', 'can_process': True, 'can_retain': True, 'can_display': True}}
    drafts, _ = drain(collector, manifest)
    batches = [BrightDataNicknameMapper().normalize(observed(d), d.payload) for d in drafts]
    entry = compare('brightdata-tiktok-profile', drafts, batches)
    assert len(caps) <= entry['limits']['max_requests'] and caps[0] <= entry['limits']['max_response_bytes']


def test_oembed_receipt_writes_no_entity():
    calls = []

    class Fake:
        def fetch(self, url, max_bytes):
            calls.append(max_bytes)
            return OEmbedHTTPResponse(200, json.dumps({'type': 'video', 'provider_name': 'TikTok', 'author_name': 'x',
                'author_url': PROFILE, 'title': 't', 'html': '<blockquote data-video-id="1234567890">x</blockquote>'}).encode())
    drafts, _ = drain(TikTokOEmbedCollector(Fake(), lambda: CLOCK), {'adapter': 'tiktok-oembed', 'references': [PROFILE + '/video/1234567890']})
    batches = [TikTokOEmbedMapper().normalize(observed(d), d.payload) for d in drafts]
    entry = compare('tiktok-oembed', drafts, batches, allow_empty=True)
    assert all(not batch.entities and not batch.fields for batch in batches)
    assert all(cap <= entry['limits']['max_response_bytes'] for cap in calls)
    assert len(calls) <= entry['limits']['max_attempts_per_reference']


def test_tiktok_web_receipt():
    item = {'id': '1234567890', 'desc': 'A public caption', 'createTime': '1780233600',
            'author': {'id': 'stable-creator-id', 'uniqueId': 'example_creator'},
            'stats': {'playCount': 101, 'diggCount': 12, 'commentCount': 3, 'shareCount': 4, 'collectCount': 5}}
    page = ('<!doctype html><script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">'
            + json.dumps({'__DEFAULT_SCOPE__': {'webapp.video-detail': {'statusCode': 0, 'itemInfo': {'itemStruct': item}}}}) + '</script>')
    calls = []

    class Fake:
        def fetch(self, url, max_bytes):
            calls.append(max_bytes)
            return WebHTTPResponse(200, page.encode())
    video = 'https://www.tiktok.com/@example_creator/video/1234567890'
    drafts, _ = drain(TikTokWebCollector(Fake(), lambda: CLOCK), {'adapter': 'tiktok-web', 'references': [video]})
    batches = [TikTokWebMapper().normalize(observed(d), d.payload) for d in drafts]
    entry = compare('tiktok-web', drafts, batches)
    assert all(cap <= entry['limits']['max_response_bytes'] for cap in calls)
    assert len(calls) <= entry['limits']['max_http_attempts']


def test_snapshot_mapper_receipt():
    record = {'author': {'platform_id': 'a1', 'handle': 'h'}, 'post_id': 'p1', 'caption': 'c', 'published_at': '2026-10-01T00:00:00Z',
              'url': 'https://www.tiktok.com/@h/video/1', 'metrics': {'views': 1, 'likes': 2}, 'captured_at': '2026-10-02T00:00:00Z'}
    batch = normalize_record(record)
    entry = capabilities.entry('snapshot-json').document()
    assert {f.field for f in batch.fields if not f.field.startswith('metric:')} <= set(entry['fields'])
    assert {m.definition for m in batch.metrics} <= set(entry['metrics'])
    assert {key.namespace for key in batch.entities} == {entry['native_namespace']}


def test_recent_x_promotion_mapper_receipt():
    from smi_monitoring.promotion.mapper import RecentXMapper

    payload = json.dumps({'native_id': '1', 'body': {'text': 't', 'metrics': {'like_count': 1, 'reply_count': 0, 'repost_count': 2}},
                          'published_at': '2026-10-01T00:00:00Z', 'metric_measured_at': None}).encode()
    batch = RecentXMapper().normalize(None, payload)
    for route in ('x-recent-search', 'monitoring-x'):
        entry = capabilities.entry(route).document()
        assert {key.namespace for key in batch.entities} == {entry['native_namespace']}
        assert {key.platform for key in batch.entities} == {entry['platform']}
        assert {m.definition for m in batch.metrics} <= set(entry['metrics'])
    assert {f.field for f in batch.fields} <= set(capabilities.entry('monitoring-x').document()['fields'])
    assert {f.field for f in batch.fields if f.state == 'observed'} <= set(capabilities.entry('x-recent-search').document()['fields'])


def test_c8_4_near_miss_a_wrong_namespace_entry_fails_the_comparison(monkeypatch):
    entry = capabilities.entry('tiktok-web')
    monkeypatch.setitem(capabilities._BY_ID, 'tiktok-web', capabilities.replace_entry(entry, native_namespace='tiktok:public'))
    with pytest.raises(AssertionError):
        test_tiktok_web_receipt()


# S11-R1-C15: collector receipts, limit + 1 inputs and the AC11 minimal results. Literal values are the AC1 table.
X_LIMITS = {'max_requests': 1, 'max_records': 10, 'max_request_bytes': 2048, 'max_response_bytes': 65536}
X_WINDOW = {'settings': {'query': 'cushion'}, 'window_start': '2026-10-28T09:00:00+00:00', 'window_end': '2026-10-28T10:00:00+00:00'}


def test_x_recent_search_collector_receipt_and_limits():
    from live_x_support import CLOCK as X_CLOCK, collect_live, live_reply, posts_in
    from smi_monitoring.polling import route

    records, receipt = collect_live(X_WINDOW, live_reply(posts_in(X_WINDOW['window_end'], 10)), X_CLOCK)
    entry = capabilities.entry('x-recent-search').document()
    assert {key: entry['limits'][key] for key in X_LIMITS} == X_LIMITS
    assert {key: route.BOUNDS[key] for key in X_LIMITS} == X_LIMITS
    assert len(records) == 10 and receipt['requests'] == 1


def test_x_recent_search_one_more_record_is_refused():
    from live_x_support import CLOCK as X_CLOCK, collect_live, live_reply, posts_in

    with pytest.raises(EvidenceError, match='live_x_response_record_limit'):
        collect_live(X_WINDOW, live_reply(posts_in(X_WINDOW['window_end'], 11)), X_CLOCK)


def test_x_recent_search_one_more_request_is_not_sent():
    from live_x_support import CLOCK as X_CLOCK, collect_live, live_reply, posts_in

    # A further page exists; the route sends one request only (collect_live asserts one request).
    records, receipt = collect_live(X_WINDOW, live_reply(posts_in(X_WINDOW['window_end'], 10), pagination_remaining=True), X_CLOCK)
    assert len(records) == 10 and receipt['requests'] == 1


def test_x_recent_search_response_above_the_byte_limit_is_refused():
    from live_x_support import CLOCK as X_CLOCK, collect_live

    with pytest.raises(EvidenceError, match='live_x_response_byte_limit'):
        collect_live(X_WINDOW, (200, b'x' * (X_LIMITS['max_response_bytes'] + 1), {}), X_CLOCK)


def test_x_recent_search_request_one_byte_above_the_limit_is_refused():
    from smi_monitoring.polling.route import XRecentRoute
    from live_x_support import CLOCK as X_CLOCK, SYNTHETIC_CONFIG

    route = XRecentRoute(SYNTHETIC_CONFIG)

    def url(length):
        return route.validate({**X_WINDOW, 'settings': {'query': 'a' * length}}, X_CLOCK)
    length = 1
    while len(url(length).encode()) < X_LIMITS['max_request_bytes']:
        length += 1
    assert len(url(length).encode()) == X_LIMITS['max_request_bytes']
    with pytest.raises(EvidenceError, match='live_x_request_byte_limit'):
        url(length + 1)


@pytest.mark.clock_sensitive
def test_monitoring_x_promotion_receipt_keeps_one_record_per_run(stack, tmp_path):
    from test_monitoring_promotion import OPERATOR, prepared

    recent, promotion, window = prepared(stack, tmp_path)
    assert len(window['observations']) == 2  # one more than max_records_per_run
    result = promotion.promote(window['window_id'], tuple(o['observation_id'] for o in window['observations']), OPERATOR,
                               request_id='receipt')
    entry = capabilities.entry('monitoring-x').document()
    assert entry['limits'] == {'max_records_per_run': 1}
    runs = [stack[2].inspect(item['run_id']) for item in result['items']]
    assert len({item['run_id'] for item in result['items']}) == 2
    assert all(run['records_used'] == 1 and run['limits']['max_records'] == 1 for run in runs)
    # Promotion keeps no payload copy; test_recent_x_promotion_mapper_receipt compares the mapper result.
    assert {stack[1].get(item['observation_id']).adapter_id for item in result['items']} == {'monitoring-x'}


def curated_snapshot(tmp_path):
    import shutil as files
    source = __import__('pathlib').Path(__file__).parents[1] / 'examples/curated/jp-kbeauty-tiktok-2026-10-05'
    target = tmp_path / 'snapshot'
    files.copytree(source, target)
    return target / 'snapshot-manifest.json'


def test_snapshot_json_import_receipt(tmp_path):
    from smi_ingestion.evidence_sets import snapshot

    loaded = snapshot.load_snapshot(curated_snapshot(tmp_path))
    entry = capabilities.entry('snapshot-json').document()
    assert entry['limits'] == {'max_snapshot_bytes': 16777216} and snapshot.MAX_SNAPSHOT_BYTES == 16777216
    batches = [normalize_record(record) for record in loaded.records]
    assert {key.namespace for batch in batches for key in batch.entities} == {entry['native_namespace']}
    assert {m.definition for batch in batches for m in batch.metrics} <= set(entry['metrics'])


@pytest.mark.parametrize('size, code', [(16777216, 'snapshot_digest_mismatch'), (16777217, 'snapshot_too_large')])
def test_snapshot_json_one_byte_above_the_limit_is_refused(tmp_path, size, code):
    from smi_ingestion.evidence_sets import snapshot

    manifest = curated_snapshot(tmp_path)
    document = json.loads(manifest.read_text())
    (manifest.parent / document['snapshot']).write_bytes(b' ' * size)
    with pytest.raises(EvidenceError, match=code):
        snapshot.load_snapshot(manifest)


def test_minimal_url_only_oembed_result_creates_no_entity_field_or_account():
    class Fake:
        def fetch(self, url, max_bytes):
            return OEmbedHTTPResponse(200, json.dumps({'type': 'video', 'provider_name': 'TikTok', 'author_url': PROFILE,
                                                       'html': '<blockquote></blockquote>'}).encode())
    drafts, _ = drain(TikTokOEmbedCollector(Fake(), lambda: CLOCK), {'adapter': 'tiktok-oembed', 'references': [PROFILE + '/video/1234567890']})
    batches = [TikTokOEmbedMapper().normalize(observed(d), d.payload) for d in drafts]
    assert batches and all(not b.entities and not b.fields and not b.metrics for b in batches)
    assert capabilities.entry('tiktok-oembed').document()['native_namespace'] is None


def test_profile_only_brightdata_result_creates_entities_only_in_tiktok_public():
    from smi_ingestion.adapters.bright_data import BrightDataHTTPResponse

    profile = BrightDataHTTPResponse(200, json.dumps([{'account_id': '123456789', 'url': PROFILE, 'nickname': 'n'}]).encode())
    transport = BrightDataFake(profile, BrightDataHTTPResponse(200, b'[]'))
    drafts, _ = drain(BrightDataTikTokCollector(transport, lambda: CLOCK, lambda: 'token'),
                      {'adapter': 'brightdata-tiktok', 'references': [PROFILE], 'num_of_posts': 10})
    batches = [BrightDataTikTokMapper().normalize(observed(d), d.payload) for d in drafts]
    namespaces = {key.namespace for batch in batches for key in batch.entities}
    assert namespaces == {'tiktok:public'} == {capabilities.entry('brightdata-tiktok').document()['native_namespace']}
    assert {key.kind for batch in batches for key in batch.entities} == {'account'}


def test_c15_near_miss_a_wrong_x_limit_fails_the_receipt(monkeypatch):
    entry = capabilities.entry('x-recent-search')
    changed = tuple((key, 2 if key == 'max_requests' else value) for key, value in entry.limits)
    monkeypatch.setitem(capabilities._BY_ID, 'x-recent-search', capabilities.replace_entry(entry, limits=changed))
    with pytest.raises(AssertionError):
        test_x_recent_search_collector_receipt_and_limits()
