"""S18 graph screen server side: GC1 and GR1 over loopback HTTP (AC3, AC4, AC13).

Row IDs refer to `.scratch/pilot-roadmap/contracts/S18-contract.md`. The fixture F1 of `tests/test_graph_pages.py` is made by the
real owners (E89); requests go through the loopback server, so Host, Origin, length and CSRF checks run (catalog C6.10).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import threading
import uuid
from pathlib import Path

import pytest

from smi_review import ReviewApp
from decisions_support import Api, HttpApi, snapshot
from test_client_foundation import exchange
from test_graph_owner_s18 import (EMPTY_SCOPE, FORTY_ONE, HEADER_KEYS, TAMPERED_SCOPES, UNDECODABLE_TIMES, UNREADABLE_KEYS, tamper,
                                  tamper_created_at, tamper_scope)
from test_graph_pages import F1, Builder, rows
from test_review import request, running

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


@pytest.mark.parametrize('value', UNDECODABLE_TIMES)
def test_c5_gr1_undecodable_created_at_is_200_unreadable(served, value):
    f1, client, _ = served
    search_id = saved(client)
    tamper_created_at(f1.db, search_id, value)
    before = snapshot(f1.db)
    status, document = client.get(f'{SEARCHES}/{search_id}')
    assert status == 200 and set(document['data']) == UNREADABLE_KEYS
    assert document['data']['status'] == 'stored_state_unreadable' and document['content_state'] == 'source_free'
    assert snapshot(f1.db) == before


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


def test_s18_signoff_pr_branch_read_of_a_foreign_workspace_is_404(served, stack):
    """Sign-off lost check of the base journey test (``request(url, path=selection)[0] == 404`` in a foreign workspace): the
    edited line reads GR1; this reads the PR branch page of the same root, which the own workspace serves (a positive control)."""
    f1, client, _ = served
    path = f'{SEARCHES}/{saved(client)}/pages'
    status, seed = client.get(path)
    assert status == 200, seed
    root = seed['data']['nodes'][0]['entity_id']
    status, branch = client.get(f'{path}?root={root}')
    assert status == 200 and branch['data']['status'] in {'ok', 'empty'}, branch
    with running(ReviewApp(stack[0], workspace_id='foreign')) as url:
        status, document = HttpApi(client.app, url).get(f'{path}?root={root}')
    # The PR error shape of S17 (``test_graph_pages.py``): the code, no data, no echo of the root.
    assert status == 404 and document['kind'] == 'error' and document['error']['code'] == 'not_found', document
    assert document['data'] == {} and root not in json.dumps(document)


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


# AC2 retirement (after the AC14 parity tests of `tests/test_graph_parity.py`) ----------------------------------------

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = 'abcdef01-2345-4678-89ab-cdef01234567'


@pytest.fixture
def no_owner_call(monkeypatch):
    """Record each `KnowledgeGraph` call: a retired route must call none."""
    from smi_knowledge.graph import KnowledgeGraph

    calls = []
    for name in ('save', 'search', 'read', 'page', 'header'):
        monkeypatch.setattr(KnowledgeGraph, name, lambda *args, _name=name, **kwargs: calls.append(_name))
    return calls


@pytest.mark.parametrize('spelling', [CANONICAL.upper(), CANONICAL.replace('-', ''), '{' + CANONICAL + '}', 'urn:uuid:' + CANONICAL, CANONICAL])
def test_e120_old_detail_url_in_each_uuid_spelling_is_303_to_the_screen(served, no_owner_call, spelling):
    f1, _, url = served
    before = search_rows(f1.db)
    status, headers, body = request(url, path=f'/knowledge/graph/{spelling}')
    assert status == 303 and headers['Location'] == f'/knowledge/graph?search={CANONICAL}' and body == ''
    assert search_rows(f1.db) == before and no_owner_call == []


def test_e120_unknown_and_foreign_searches_are_303_without_a_lookup(served, stack):
    f1, client, _ = served
    search_id = saved(client, {'text': 'Aster'})
    with running(ReviewApp(stack[0], actor_id=ACTOR, workspace_id='foreign')) as foreign:
        for target in (search_id, str(uuid.uuid4())):
            status, headers, _ = request(foreign, path=f'/knowledge/graph/{target}')
            assert status == 303 and headers['Location'] == f'/knowledge/graph?search={target}'


@pytest.mark.parametrize(('method', 'path'), [
    ('GET', '/knowledge/graph/abc'), ('GET', f'/knowledge/graph/{CANONICAL}/'), ('GET', f'/knowledge/graph/{CANONICAL}/x'),
    ('GET', f'/knowledge/graph/{CANONICAL[:-1]}'), ('GET', f'/knowledge/graph/{CANONICAL}0'),
    ('POST', f'/knowledge/graph/{CANONICAL}'), ('POST', '/knowledge/graph'),
])
def test_e120_other_paths_and_both_posts_are_404_with_no_row(served, no_owner_call, method, path):
    f1, client, url = served
    before = search_rows(f1.db)
    fields = {'csrf': client.app.csrf, 'request_id': 'retired', 'text': 'Aster', 'kinds': 'account'} if method == 'POST' else None
    status, headers, _ = request(url, method, path, fields)
    assert status == 404 and 'Location' not in headers
    assert search_rows(f1.db) == before and no_owner_call == []


def test_e86_old_bookmark_with_navigation_keys_drops_every_key(served, no_owner_call):
    _, _, url = served
    query = f'entity={"a" * 64}&include_synthetic=yes&previous={"b" * 64}&max_hops=2'
    status, headers, _ = request(url, path=f'/knowledge/graph/{CANONICAL}?{query}')
    assert status == 303 and headers['Location'] == f'/knowledge/graph?search={CANONICAL}'
    assert no_owner_call == []


def test_ac2_graph_get_serves_the_translated_shell_and_no_legacy_view(served, no_owner_call):
    _, _, url = served
    for path in ('/knowledge/graph', f'/knowledge/graph?search={CANONICAL}&select=e:{"a" * 64}'):
        status, headers, page = request(url, path=path)
        assert status == 200 and headers['Content-Type'].startswith('text/html')
        assert '<section data-graph-screen class="graph-screen"></section>' in page and 'data-workspace-detail' in page
        assert '<form' not in page and 'Search entities' not in page and 'name="csrf"' not in page
    assert no_owner_call == []
    assert not (ROOT / 'src/smi_review/graph_views.py').exists()
    source = (ROOT / 'src/smi_review/app.py').read_text(encoding='utf-8')
    assert 'graph_views' not in source


# AC1: file set, ADR and CSP -------------------------------------------------------------------------------------------

STATIC_FILES = {
    'review.css', 'client/AGENTS.md', 'client/CLAUDE.md', 'client/api.mjs', 'client/catalogs.mjs', 'client/composer.mjs',
    'client/conversations.mjs', 'client/decision-briefs.mjs', 'client/decision-results.mjs', 'client/decision-text.mjs',
    'client/decision-ui.mjs', 'client/decisions.mjs', 'client/discovery.mjs', 'client/entry.mjs', 'client/freshness.mjs',
    'client/i18n.mjs', 'client/navigation.json', 'client/registry.mjs', 'client/research.mjs', 'client/schedule-form.mjs',
    'client/shell.mjs', 'client/tasks.mjs', 'client/workspace.mjs',
    'client/graph.mjs', 'client/graph-state.mjs', 'client/graph-layout.mjs', 'client/graph-display.mjs',
    'client/monitoring.mjs', 'client/monitoring-form.mjs', 'client/monitoring-display.mjs',
    'client/monitoring-history.mjs', 'client/monitoring-history-view.mjs', 'client/monitoring-history-display.mjs',
    'client/spending.mjs', 'client/spending-form.mjs', 'client/spending-display.mjs',
    'client/learning.mjs', 'client/learning-form.mjs', 'client/learning-display.mjs',
    'client/investigation-form.mjs', 'client/investigation.mjs', 'client/investigation-display.mjs',
    'client/inbox.mjs', 'client/inbox-form.mjs', 'client/inbox-display.mjs',
}


def test_e95_static_file_set_is_the_base_set_plus_the_four_graph_modules():
    listed = subprocess.run([shutil.which('git') or 'git', 'ls-files', 'src/smi_review/static/'], cwd=ROOT, capture_output=True, text=True, check=True,
                            timeout=60, stdin=subprocess.DEVNULL).stdout.split()
    assert {path.removeprefix('src/smi_review/static/') for path in listed} == STATIC_FILES
    from smi_review.http import BUNDLED_ASSETS

    assert {f'/static/client/{name}' for name in ('graph.mjs', 'graph-state.mjs', 'graph-layout.mjs', 'graph-display.mjs')} <= set(BUNDLED_ASSETS)


def test_ac1_adr_0025_has_each_labelled_item_and_the_rule():
    text = (ROOT / 'docs/adr/0025-graph-layout-and-client-state.md').read_text(encoding='utf-8')
    assert re.search(r'^Decision: the graph screen uses a hand-built SVG layout and camera in repository modules\. Each node is one DOM element '
                     r'with one accessible name\.', text, re.M)
    assert re.search(r'^Spike input: S17 fixture pages: one seed page .* and two branches .* that share one entity', text, re.M)
    assert re.search(r'^Spike result: \S', text, re.M)
    used = re.search(r'^Time used: (\d+(?:\.\d+)?) working days?\.$', text, re.M)
    assert used and 0 <= float(used[1]) <= 3
    assert re.search(r'^Library: none\. Version: the repository commit\. Licence: the repository licence\. Third-party SHA-256: none\.$', text, re.M)
    assert 'No third-party layout code is in the repository. The screen fetches no library and loads nothing from the network.' in text


def test_ac1_csp_header_is_the_base_text(served):
    _, _, url = served
    status, headers, _ = request(url, path='/knowledge/graph')
    assert status == 200
    assert headers['Content-Security-Policy'] == ("default-src 'none'; style-src 'self'; script-src 'self'; form-action 'self'; "
                                                  "frame-ancestors 'none'; base-uri 'none'; connect-src 'self'")


# S18 gatefix: router order (S18-GF9) and the retired form POST (S18-GF10) ----------------------------------------------------

@pytest.mark.parametrize(('raw', 'reason'), [
    # The envelope keys and `request_id` of the shared router come first: reason null, also when the payload breaks the writer rule.
    ('{"request_id": "NOT-A-UUID", "payload": {"text": "a\\u0000b"}}', None),
    ('{"request_id": "%s", "payload": {"text": "a\\u0000b"}, "extra": 1}', None),
    ('{"payload": {"text": "a\\u0000b"}}', None),
    # Inside `payload` the writer rule comes before the payload keys and types.
    ('{"request_id": "%s", "payload": {"text": "a\\u0000b", "extra": 1}}', 'invalid_graph_scope'),
    ('{"request_id": "%s", "payload": {"text": "a\\u0000b", "member_limit": true}}', 'invalid_graph_scope'),
    # Control: keys and types alone give reason null.
    ('{"request_id": "%s", "payload": {"text": "ab", "extra": 1}}', None),
])
def test_gf9_gc1_checks_the_envelope_then_the_writer_rule_then_payload_keys(served, raw, reason):
    f1, client, _ = served
    body = raw.replace('%s', str(uuid.uuid4())).encode()
    refused(client.post(SEARCHES, raw=body), reason=reason)
    assert search_rows(f1.db) == 0


def test_gf10_post_knowledge_graph_is_404_with_a_valid_token_and_a_body_after_the_shared_checks(served, no_owner_call):
    f1, client, url = served
    before = search_rows(f1.db)
    # A valid CSRF token with a non-empty form body: 404, no Location, no row, no owner call.
    status, headers, _ = request(url, 'POST', '/knowledge/graph', {'csrf': client.app.csrf, 'text': 'Aster'})
    assert status == 404 and 'Location' not in headers
    # The shared checks run first: a JSON body gets the shared media type refusal, not the route answer.
    status, _, _ = exchange(url, 'POST', '/knowledge/graph', {'text': 'Aster'}, headers={'X-CSRF-Token': client.app.csrf})
    assert status == 415
    # The shared checks run first: a wrong token is the shared CSRF refusal, not 404.
    status, _, _ = request(url, 'POST', '/knowledge/graph', {'csrf': 'wrong', 'text': 'Aster'})
    assert status == 422
    assert search_rows(f1.db) == before and no_owner_call == []
