"""S11-A04: equal handles and native numbers in different route namespaces stay separate in three reads (AC11, R66)."""

from datetime import datetime, UTC
import json

from smi_ingestion.adapters.bright_data import BrightDataTikTokMapper
from smi_ingestion.adapters.keyword_fixture import KeywordFixtureMapper
from smi_ingestion.adapters.tiktok_keyword import FORMAT, TikTokKeywordMapper
from smi_ingestion.adapters.tiktok_oembed import TikTokOEmbedMapper
from smi_ingestion.adapters.tiktok_web import TikTokWebMapper
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import RawObservation, SourcePolicy
from smi_ingestion.references import parse_reference
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications, KnowledgeQueries, QueryScope
from test_publications import HUMAN, WORKER, ingest_account


CLOCK = datetime(2026, 10, 31, tzinfo=UTC)
VIDEO = 'https://www.tiktok.com/@brand/video/123'


def observation(adapter, format_version, coverage, synthetic, reference=VIDEO, retain=True):
    from smi_ingestion.references import parse_reference
    return RawObservation('obs', 'run', 'key', adapter, 'provider', format_version, parse_reference(reference), 'application/json',
                          None, None, CLOCK, SourcePolicy('c', True, retain, True), synthetic, 'hash', None, coverage)


def batches():
    fixture = {'account': {'id': '456', 'handle': 'brand'},
               'video': {'id': '123', 'author_id': '456', 'caption': 'Night serum', 'published_at': '2026-10-30T00:00:00Z'}}
    keyword = observation('offline-keyword-json', 'v1', {'discovery': {'selection_status': 'matched'}}, True)
    live = observation('brightdata-tiktok-keyword', FORMAT, {'discovery': {'selection_status': 'matched'}}, False)
    live_payload = json.dumps([{'url': VIDEO, 'post_id': '123', 'profile_id': '456', 'account_id': 'brand', 'profile_username': 'brand',
                                'description': 'Night serum', 'create_time': '2026-10-30T00:00:00Z'}]).encode()
    item = {'id': '123', 'desc': 'Night serum', 'createTime': '1780233600', 'author': {'id': '456', 'uniqueId': 'brand'},
            'stats': {'playCount': 1, 'diggCount': 1, 'commentCount': 1, 'shareCount': 1}}
    page = ('<!doctype html><script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">'
            + json.dumps({'__DEFAULT_SCOPE__': {'webapp.video-detail': {'statusCode': 0, 'itemInfo': {'itemStruct': item}}}}) + '</script>')
    web = observation('tiktok-web', 'embedded-html-v1', {'outcome': 'resolved'}, False, retain=False)
    oembed = observation('tiktok-oembed', 'oembed-json-v1', {'outcome': 'resolved'}, False, retain=False)
    oembed_payload = json.dumps({'type': 'video', 'provider_name': 'TikTok', 'author_name': 'brand', 'author_url': 'https://www.tiktok.com/@brand',
                                 'title': 't', 'html': '<blockquote data-video-id="123">x</blockquote>'}).encode()
    profile = RawObservation('obs', 'run', 'key', 'brightdata-tiktok', 'brightdata', 'brightdata-tiktok-v1',
                             parse_reference('https://www.tiktok.com/@brand'), 'application/json', None, None, CLOCK,
                             SourcePolicy('c', True, True, True), False, 'hash', None, {'outcome': 'resolved', 'dataset_kind': 'profile'})
    profile_payload = json.dumps([{'account_id': '456', 'url': 'https://www.tiktok.com/@brand', 'nickname': 'Brand'}]).encode()
    return {'offline-keyword:public': (KeywordFixtureMapper().normalize(keyword, json.dumps(fixture).encode()), 'offline-keyword-json:v1', True),
            'brightdata:tiktok-posts': (TikTokKeywordMapper().normalize(live, live_payload), 'brightdata-tiktok-keyword:v2', False),
            'web:public': (TikTokWebMapper().normalize(web, page.encode()), 'tiktok-web:v2', False),
            'tiktok:public': (BrightDataTikTokMapper().normalize(profile, profile_payload), 'brightdata-tiktok:v2', False),
            'oembed': (TikTokOEmbedMapper().normalize(oembed, oembed_payload), 'tiktok-oembed:v1', False)}


def publish_all(stack):
    db = stack[0]
    publications = KnowledgePublications(db)
    publications.migrate()
    for index, (name, (batch, mapper_key, synthetic)) in enumerate(batches().items()):
        run_id, saved = ingest_account(stack, native_id=f'carrier-{index}', synthetic=synthetic)
        CanonicalWriter(db).apply(saved.id, batch, mapper_key)
        if not batch.entities:
            assert name == 'oembed', 'only the oEmbed result writes no entity'
            continue
        publications.publish(IngestedEvidence(db).select_run(run_id, HUMAN, include_synthetic=True), WORKER,
                             request_id='namespaces-' + name, include_synthetic=True)


def test_r66_external_identities_keep_one_row_per_namespace(stack):
    publish_all(stack)
    with stack[0].connect() as connection:
        rows = connection.execute("SELECT namespace,kind FROM external_identities WHERE native_id IN ('123','456') ORDER BY namespace,kind").fetchall()
    content = sorted(row['namespace'] for row in rows if row['kind'] == 'content')
    assert content == ['brightdata:tiktok-posts', 'offline-keyword:public', 'web:public']
    accounts = sorted(row['namespace'] for row in rows if row['kind'] == 'account')
    assert accounts == ['brightdata:tiktok-posts', 'offline-keyword:public', 'tiktok:public', 'web:public']


def test_r66_account_support_keeps_one_subject_per_namespace(stack):
    publish_all(stack)
    queries = KnowledgeQueries(stack[0])
    result = queries.search(QueryScope(), HUMAN, request_id='namespaces', include_synthetic=True)
    keys = [key for member in queries.account_support(result, HUMAN)['members'] for key in member['account_keys']
            if key['native_id'] == '456']
    assert keys
    assert sorted({key['namespace'] for key in keys}) == ['brightdata:tiktok-posts', 'offline-keyword:public', 'tiktok:public', 'web:public']
    assert len({(key['namespace'], key['native_id']) for key in keys}) == 4


def test_r66_graph_keeps_separate_entities_with_no_edge_between_namespaces(stack):
    from smi_knowledge.graph import GraphScope, KnowledgeGraph

    publish_all(stack)
    graph = KnowledgeGraph(stack[0])
    graph.migrate()
    result = graph.search(GraphScope(kinds=('account',)), HUMAN, request_id='graph-namespaces', include_synthetic=True)
    # S11-HG9: the graph check covers the routes whose policy retains data (the two keyword routes).
    retained = {'brightdata:tiktok-posts', 'offline-keyword:public'}
    brand = [entity for entity in result['entities'] if entity['identity']['native_id'] == '456'
             and entity['identity']['namespace'] in retained]
    assert sorted(entity['identity']['namespace'] for entity in brand) == sorted(retained)
    for entity in brand:
        detail = graph.read(result['search_id'], HUMAN, entity_id=entity['entity_id'], include_synthetic=True)
        assert detail['neighbors'], 'the account has its post as a neighbor'
        assert {neighbor['identity']['namespace'] for neighbor in detail['neighbors']} == {entity['identity']['namespace']}
