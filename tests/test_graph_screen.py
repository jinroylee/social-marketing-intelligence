"""S18 graph screen server side: GC1 and GR1 over loopback HTTP (AC3, AC4, AC13).

Row IDs refer to `.scratch/pilot-roadmap/contracts/S18-contract.md`. The fixture F1 of `tests/test_graph_pages.py` is made by the
real owners (E89); requests go through the loopback server, so Host, Origin, length and CSRF checks run (catalog C6.10).
"""

from __future__ import annotations

import json
import threading
import uuid

import pytest

from smi_review import ReviewApp
from decisions_support import Api, HttpApi, snapshot
from test_client_foundation import exchange
from test_graph_owner_s18 import EMPTY_SCOPE, FORTY_ONE, HEADER_KEYS, TAMPERED_SCOPES, UNREADABLE_KEYS, tamper, tamper_scope
from test_graph_pages import F1, Builder, rows
from test_review import running

ACTOR = 'local-marketer'
SEARCHES = '/graph/searches'


def search_rows(db):
    return rows(db, 'SELECT count(*) AS n FROM knowledge_graph_searches')[0]['n']


def command(payload=None, **changes):
    return {'request_id': str(uuid.uuid4()), 'payload': {} if payload is None else payload, **changes}


@pytest.fixture
def served(stack):
    """F1 publications, a review app of the local marketer and its loopback client."""
    f1 = F1(stack, search=False)
    app = ReviewApp(stack[0], actor_id=ACTOR)
    with running(app) as url:
        yield f1, HttpApi(app, url), url


def refused(response, status=400, code='invalid_request', reason=None):
    found, document = response
    assert found == status, document
    assert document['kind'] == 'error' and document['error']['code'] == code and document['error']['reason'] == reason, document
    return document


# GC1 (AC3) ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('text', ['Aster는 새 제품', 'Asterの新作', '新作Aster', 'ＡＳＴＥＲ', '', '   ', '!!!', '🙂', '-aster', 'not aster'])
def test_e01_e04_e07_e08_gc1_saves_the_text_and_gr1_echoes_it_byte_identical(served, text):
    f1, client, _ = served
    status, document = client.post(SEARCHES, command({'text': text}))
    assert status == 200, document
    assert document['kind'] == 'command' and document['content_state'] == 'source_free'
    assert set(document['data']) == {'status', 'search_id'} and document['data']['status'] == 'saved'
    assert document['receipt'] == document['data']
    status, header = client.get(f'{SEARCHES}/{document["data"]["search_id"]}')
    assert status == 200 and header['content_state'] == 'source_free'
    assert header['data']['scope']['text'].encode() == text.encode()
    assert header['data']['producer'] == {'actor_id': ACTOR, 'kind': 'human'}


def test_ac3_omitted_payload_keys_take_their_defaults(served):
    f1, client, _ = served
    status, document = client.post(SEARCHES, command({}))
    assert status == 200
    header = client.get(f'{SEARCHES}/{document["data"]["search_id"]}')[1]['data']
    assert header['scope'] == EMPTY_SCOPE and header['include_synthetic'] is False
    status, document = client.post(SEARCHES, command({'text': 'Aster', 'platforms': ['test'], 'namespaces': ['public'], 'kinds': ['brand'],
                                                      'captured_from': '2026-09-01T00:00:00+00:00', 'captured_to': '2026-11-01T00:00:00Z',
                                                      'member_limit': 1, 'entity_limit': 100, 'neighbor_limit': 50, 'include_synthetic': True}))
    assert status == 200, document
    header = client.get(f'{SEARCHES}/{document["data"]["search_id"]}')[1]['data']
    assert header['scope'] == {'text': 'Aster', 'platforms': ['test'], 'namespaces': ['public'], 'kinds': ['brand'],
                               'captured_from': '2026-09-01T00:00:00+00:00', 'captured_to': '2026-11-01T00:00:00Z',
                               'member_limit': 1, 'entity_limit': 100, 'neighbor_limit': 50}


@pytest.mark.parametrize('value', ['1' + '0' * 4300, '-1', '0', '101', 'true', '"5"', '5.0', 'null', '[5]', '1e2'])
def test_e23_gc1_refuses_a_bad_member_limit_with_reason_null(served, value):
    f1, client, _ = served
    raw = json.dumps(command({'member_limit': 0})).replace('"member_limit": 0', f'"member_limit": {value}').encode()
    refused(client.post(SEARCHES, raw=raw))
    assert search_rows(f1.db) == 0


@pytest.mark.parametrize('payload', [{'entity_limit': 0}, {'entity_limit': 101}, {'neighbor_limit': 51}, {'neighbor_limit': False},
                                     {'text': 'a' * 501}, {'text': 7}, {'platforms': 'test'}, {'platforms': ['']}, {'platforms': ['a'] * 11},
                                     {'platforms': ['a' * 101]}, {'namespaces': [7]}, {'kinds': ['robot']}, {'kinds': [None]},
                                     {'captured_from': 7}, {'captured_to': []}, {'include_synthetic': 'true'}, {'include_synthetic': None},
                                     {'actor_id': 'forged'}, {'producer': 'forged'}])
def test_e24_e98_gc1_payload_keys_and_types_give_reason_null(served, payload):
    f1, client, _ = served
    refused(client.post(SEARCHES, command(payload)))
    assert search_rows(f1.db) == 0


def test_ac3_text_counts_code_points(served):
    f1, client, _ = served
    assert client.post(SEARCHES, command({'text': '🙂' * 500}))[0] == 200
    refused(client.post(SEARCHES, command({'text': '🙂' * 501})))


@pytest.mark.parametrize('raw', [
    b'{"request_id": "%s"}',
    b'{"request_id": "%s", "payload": {}, "expected_head": null}',
    b'{"request_id": "%s", "payload": {}, "target": null}',
    b'{"request_id": "%s", "payload": []}',
    b'{"request_id": "%s", "payload": null}',
    b'{"request_id": "%s", "payload": {"text": "a", "text": "b"}}',
    b'{"request_id": "%s", "request_id": "%s", "payload": {}}',
    b'{"request_id": "%s", "payload": {}, "actor_id": "forged"}',
    b'[]',
    b'{"request_id": "NOT-A-UUID", "payload": {}}',
])
def test_e24_gc1_body_shape_gives_reason_null_and_no_row(served, raw):
    f1, client, _ = served
    identity = str(uuid.uuid4()).encode()
    body = raw.replace(b'%s', identity)
    document = refused(client.post(SEARCHES, raw=body))
    assert 'receipt' not in document
    assert search_rows(f1.db) == 0


def test_e26_gc1_body_over_one_mebibyte_is_413_before_the_router(served):
    f1, client, _ = served
    body = json.dumps(command({'text': ''})).encode()
    body = body[:-2] + b' ' * (1_048_577 - len(body)) + body[-2:]
    assert len(body) == 1_048_577
    # The in-process transport of `decisions_support.Api` runs the server length check (the loopback peer closes the socket early).
    status, document = Api(client.app).post(SEARCHES, raw=body)
    assert status == 413 and document['error']['code'] == 'invalid_request' and document['error']['reason'] is None
    assert search_rows(f1.db) == 0


@pytest.mark.parametrize('payload', [{'captured_from': '2026-10-01T00:00:00.' + '1' * 300_000 + '+00:00'}, {'captured_to': FORTY_ONE}])
def test_e27_gc1_forty_character_rule_runs_before_the_owner(served, payload, monkeypatch):
    f1, client, _ = served
    refused(client.post(SEARCHES, command(payload)))
    assert search_rows(f1.db) == 0


def test_e27_control_forty_characters_pass_the_rule(served):
    f1, client, _ = served
    forty = '2026-10-01T00:00:00.00000000000000+00:00'
    assert len(forty) == 40
    status, document = client.post(SEARCHES, command({'captured_from': forty}))
    assert status in {200, 400}
    if status == 400:  # the owner timestamp rule refuses it, never the length rule
        assert document['error']['reason'] == 'invalid_graph_scope'


@pytest.mark.parametrize('raw', [
    '{"request_id": "%s", "payload": {"text": "a\\u0000b"}}',
    '{"request_id": "%s", "payload": {"namespaces": ["a\\ud800"]}}',
    '{"request_id": "%s", "payload": {"platforms": ["\\udfff"]}}',
])
def test_e28_gc1_writer_rule_gives_invalid_graph_scope(served, raw):
    f1, client, _ = served
    refused(client.post(SEARCHES, raw=(raw % uuid.uuid4()).encode()), reason='invalid_graph_scope')
    assert search_rows(f1.db) == 0


@pytest.mark.parametrize('payload', [{'captured_from': '2026-10-01T00:00:00'}, {'captured_from': 'yesterday'},
                                     {'captured_from': '2026-10-02T00:00:00+00:00', 'captured_to': '2026-10-01T00:00:00+00:00'},
                                     {'captured_from': ''}])
def test_e98_gc1_scope_refusals_give_invalid_graph_scope(served, payload):
    f1, client, _ = served
    refused(client.post(SEARCHES, command(payload)), reason='invalid_graph_scope')
    assert search_rows(f1.db) == 0


def test_e98_a_101_character_platform_gives_reason_null(served):
    f1, client, _ = served
    refused(client.post(SEARCHES, command({'platforms': ['p' * 101]})))
    assert search_rows(f1.db) == 0


def test_ac3_csrf_and_origin_refusals(served):
    f1, client, url = served
    refused(client.post(SEARCHES, command(), csrf=False), 403, 'csrf_required')
    refused(client.post(SEARCHES, command(), headers={'X-CSRF-Token': 'wrong'}), 403, 'csrf_required')
    status, _, _ = exchange(url, 'POST', '/api/v1' + SEARCHES, command(), headers={'X-CSRF-Token': client.app.csrf, 'Origin': 'https://evil.test'})
    assert status == 403
    assert search_rows(f1.db) == 0


CHANGES = {'text': 'Aster', 'platforms': ['test'], 'namespaces': ['public'], 'kinds': ['account'], 'captured_from': '2026-09-01T00:00:00+00:00',
           'captured_to': '2026-11-01T00:00:00+00:00', 'member_limit': 5, 'entity_limit': 5, 'neighbor_limit': 5, 'include_synthetic': True}


def test_e59_e58_e99_gc1_replay_and_conflict_for_each_payload_key(served):
    f1, client, _ = served
    first = command({})
    status, saved = client.post(SEARCHES, first)
    assert status == 200 and saved['data']['status'] == 'saved'
    status, again = client.post(SEARCHES, first)
    assert status == 200 and again['data'] == {'status': 'duplicate', 'search_id': saved['data']['search_id']}
    before = snapshot(f1.db)
    assert len(CHANGES) == 10
    for key, value in CHANGES.items():
        document = refused(client.post(SEARCHES, {**first, 'payload': {key: value}}), 409, 'conflict', 'graph_request_conflict')
        assert document['error']['retry_kind'] == 'new-human-request', key
    refused(client.post(SEARCHES, {**first, 'payload': {'member_limit': 0}}))
    assert snapshot(f1.db) == before and search_rows(f1.db) == 1


def test_e55_gc1_exact_replay_over_a_damaged_stored_scope(served):
    f1, client, _ = served
    first = command({})
    search_id = client.post(SEARCHES, first)[1]['data']['search_id']
    for name in ('e50_text_number', 'e52_member_limit_5000_digits', 'e50_extra_key', 'e51_depth_10000'):
        tamper_scope(f1.db, search_id, TAMPERED_SCOPES[name])
        status, again = client.post(SEARCHES, first)
        assert status == 200 and again['data'] == {'status': 'duplicate', 'search_id': search_id}, name
        refused(client.post(SEARCHES, {**first, 'payload': {'text': 'x'}}), 409, 'conflict', 'graph_request_conflict')
    assert search_rows(f1.db) == 1


def test_e60_two_gc1_calls_with_one_request_id_behind_a_barrier(served):
    f1, client, url = served
    body, barrier, answers = command({}), threading.Barrier(2), []

    def send():
        barrier.wait()
        answers.append(HttpApi(client.app, url).post(SEARCHES, body))

    threads = [threading.Thread(target=send) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert [status for status, _ in answers] == [200, 200]
    assert sorted(document['data']['status'] for _, document in answers) == ['duplicate', 'saved']
    assert len({document['data']['search_id'] for _, document in answers}) == 1 and search_rows(f1.db) == 1


def test_ac3_an_unlisted_owner_code_is_503_and_a_request_code_is_400(served, monkeypatch):
    from smi_ingestion.evidence import EvidenceError
    from smi_knowledge.graph import KnowledgeGraph

    f1, client, _ = served
    for code, status, reason in (('invalid_graph_request', 400, 'invalid_graph_request'), ('invalid_knowledge_query_scope', 400, 'invalid_graph_scope'),
                                 ('graph_request_conflict', 409, 'graph_request_conflict'), ('knowledge_query_failed', 503, None)):
        def fail(*args, code=code, **kwargs):
            raise EvidenceError(code)

        monkeypatch.setattr(KnowledgeGraph, 'save', fail)
        document = client.post(SEARCHES, command())[1]
        assert document['error']['reason'] == reason and document['error']['code'] == {400: 'invalid_request', 409: 'conflict',
                                                                                         503: 'unavailable'}[status], code


# GR1 (AC4, AC13) ------------------------------------------------------------------------------------------------------

def saved(client, payload=None):
    status, document = client.post(SEARCHES, command(payload or {}))
    assert status == 200, document
    return document['data']['search_id']


def test_e137_gr1_gives_the_owner_header_and_writes_nothing(served):
    f1, client, _ = served
    search_id = saved(client, {'text': 'Aster'})
    before = snapshot(f1.db)
    status, document = client.get(f'{SEARCHES}/{search_id}')
    assert status == 200 and document['kind'] == 'read' and document['content_state'] == 'source_free'
    assert set(document['data']) == HEADER_KEYS and document['data']['status'] == 'ok' and document['data']['search_id'] == search_id
    assert document['data'] == f1.graph.header(search_id, client.app.actor)
    assert document['allowed_actions'] == [] and document['frontier'] is None
    assert snapshot(f1.db) == before


@pytest.mark.parametrize('name', sorted(TAMPERED_SCOPES))
def test_e50_e51_e52_e103_gr1_damaged_scope_is_200_unreadable(served, name):
    f1, client, _ = served
    search_id = saved(client)
    tamper_scope(f1.db, search_id, TAMPERED_SCOPES[name])
    status, document = client.get(f'{SEARCHES}/{search_id}')
    assert status == 200 and set(document['data']) == UNREADABLE_KEYS
    assert document['data']['status'] == 'stored_state_unreadable' and document['content_state'] == 'source_free'


def test_e53_gr1_echoes_a_far_future_time_as_stored(served):
    f1, client, _ = served
    search_id = saved(client)
    tamper_scope(f1.db, search_id, json.dumps({**EMPTY_SCOPE, 'captured_from': '9999-12-31T23:59:59-05:00'}))
    document = client.get(f'{SEARCHES}/{search_id}')[1]
    assert document['data']['status'] == 'ok' and document['data']['scope']['captured_from'] == '9999-12-31T23:59:59-05:00'


def test_e54_gr1_echoes_a_5000_character_producer_within_the_read_budget(served):
    f1, client, _ = served
    search_id = saved(client)
    tamper(f1.db, 'producer_id', search_id, 'p' * 5000)
    status, document = client.get(f'{SEARCHES}/{search_id}')
    assert status == 200 and document['data']['producer'] == {'actor_id': 'p' * 5000, 'kind': 'human'}


@pytest.mark.parametrize('path', ['/{id_upper}', '/{id_plain}', '/abc', '/{id}?x=1', '/{id}?synthetic=true', '/%7B{id}%7D'])
def test_ac4_gr1_malformed_path_or_any_query_is_400_reason_null(served, path):
    f1, client, _ = served
    search_id = saved(client)
    target = path.format(id=search_id, id_upper=search_id.upper(), id_plain=search_id.replace('-', ''))
    refused(client.get(SEARCHES + target))


def test_ac4_gr1_unknown_and_foreign_search_is_404(served, stack):
    f1, client, _ = served
    search_id = saved(client)
    refused(client.get(f'{SEARCHES}/{uuid.uuid4()}'), 404, 'not_found')
    with running(ReviewApp(stack[0], workspace_id='foreign')) as url:
        refused(HttpApi(client.app, url).get(f'{SEARCHES}/{search_id}'), 404, 'not_found')


def test_ac4_gr1_an_unlisted_owner_code_is_503(served, monkeypatch):
    from smi_ingestion.evidence import EvidenceError
    from smi_knowledge.graph import KnowledgeGraph

    f1, client, _ = served
    search_id = saved(client)

    def fail(*args, **kwargs):
        raise EvidenceError('workspace_access_denied')

    monkeypatch.setattr(KnowledgeGraph, 'header', fail)
    refused(client.get(f'{SEARCHES}/{search_id}'), 503, 'unavailable')


def test_e102_gr1_synthetic_flag_and_synthetic_page_reads(stack):
    builder = Builder(stack)
    builder.post([('post-n', 'author-n', 'Aster')], mentions={('brand_mention', 'brand-aster')})
    app = ReviewApp(stack[0], actor_id=ACTOR)
    with running(app) as url:
        client = HttpApi(app, url)
        plain = saved(client, {'include_synthetic': True})
        assert client.get(f'{SEARCHES}/{plain}')[1]['data']['include_synthetic'] is False
        builder.post([('post-s', 'author-s', 'Aster')], synthetic=True, mentions={('brand_mention', 'brand-aster')})
        synthetic = saved(client, {'include_synthetic': True})
        assert client.get(f'{SEARCHES}/{synthetic}')[1]['data']['include_synthetic'] is True
        status, page = client.get(f'{SEARCHES}/{synthetic}/pages?synthetic=true')
        assert status == 200 and page['data']['status'] == 'ok' and page['data']['nodes']
        assert client.get(f'{SEARCHES}/{synthetic}/pages')[0] != 200


def test_e57_gr1_and_gc1_replay_create_no_directory(served, tmp_path, monkeypatch):
    f1, client, _ = served
    work = tmp_path / 'work'
    work.mkdir()
    monkeypatch.chdir(work)
    first = command({})
    search_id = client.post(SEARCHES, first)[1]['data']['search_id']
    before = snapshot(f1.db)
    client.get(f'{SEARCHES}/{search_id}')
    client.post(SEARCHES, first)
    assert snapshot(f1.db) == before and list(work.iterdir()) == []
