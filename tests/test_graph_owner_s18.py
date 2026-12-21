"""S18 graph owner additions (AC4, AC13, AC17): `KnowledgeGraph.save`, `KnowledgeGraph.header` and `search` rebuilt on `save`.

Row IDs refer to `.scratch/pilot-roadmap/contracts/S18-contract.md`. The fixture F1 of `tests/test_graph_pages.py` is made by
the real owners (E89). Tampered rows change one stored column with SQL after a real save (catalog C3.7).
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
import uuid
from typing import Any

import pytest
from psycopg import sql as psql

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_knowledge import KnowledgeQueries
from smi_knowledge.graph import GraphScope, KnowledgeGraph
from decisions_support import snapshot
from test_graph_pages import F1, Builder, execute, rows
from test_publications import HUMAN, WORKER

HEADER_KEYS = {'search_id', 'workspace_id', 'status', 'created_at', 'producer', 'method_version', 'traversal_method_version',
               'selection_method_version', 'query_result_id', 'include_synthetic', 'scope'}
UNREADABLE_KEYS = {'search_id', 'workspace_id', 'status', 'checked_at'}
SEARCH_KEYS = {'search_id', 'workspace_id', 'query_result_id', 'method_version', 'selection_method_version', 'created_at', 'producer',
               'scope', 'entities', 'selected', 'requested_entity_id', 'selection_status', 'neighbors', 'relationships', 'traversal',
               'traversal_method_version', 'traversal_coverage', 'manifest', 'coverage', 'current_coverage', 'limitations'}
EMPTY_SCOPE: dict[str, Any] = {'text': '', 'platforms': [], 'namespaces': [], 'kinds': [], 'captured_from': None, 'captured_to': None,
               'member_limit': 100, 'entity_limit': 50, 'neighbor_limit': 20}


def search_rows(db):
    return rows(db, 'SELECT count(*) AS n FROM knowledge_graph_searches')[0]['n']


def tamper_scope(db, search_id, text):
    execute(db, 'UPDATE knowledge_graph_searches SET scope=%s::jsonb WHERE id=%s', (text, search_id))


def tamper(db, column, search_id, value):
    execute(db, psql.SQL('UPDATE knowledge_graph_searches SET {}=%s WHERE id=%s').format(psql.Identifier(column)), (value, search_id))


def code_of(call):
    with pytest.raises(EvidenceError) as raised:
        call()
    return raised.value.code


@pytest.fixture
def f1(stack):
    return F1(stack, search=False)


# AC17: save (E97, E55 owner side) --------------------------------------------------------------------------------------

def test_e97_save_inserts_then_reports_a_replay_then_refuses_a_changed_digest(f1):
    first = f1.graph.save(GraphScope(), HUMAN, request_id='s18-save')
    assert set(first) == {'search_id', 'replayed'} and first['replayed'] is False
    assert str(uuid.UUID(first['search_id'])) == first['search_id']
    assert f1.graph.save(GraphScope(), HUMAN, request_id='s18-save') == {'search_id': first['search_id'], 'replayed': True}
    assert code_of(lambda: f1.graph.save(GraphScope(text='Aster'), HUMAN, request_id='s18-save')) == 'graph_request_conflict'
    assert code_of(lambda: f1.graph.save(GraphScope(), HUMAN, request_id='s18-save', include_synthetic=True)) == 'graph_request_conflict'
    assert code_of(lambda: f1.graph.save(GraphScope(), WORKER, request_id='s18-save')) == 'graph_request_conflict'
    assert search_rows(f1.db) == 1
    # Near miss: another request ID is a new search.
    other = f1.graph.save(GraphScope(), HUMAN, request_id='s18-save-2')
    assert other['replayed'] is False and other['search_id'] != first['search_id'] and search_rows(f1.db) == 2


def test_e97_save_writes_the_row_values_of_the_base_search(f1):
    saved = f1.graph.save(GraphScope(text='Aster', kinds=('brand',)), HUMAN, request_id='s18-row')
    row = rows(f1.db, 'SELECT * FROM knowledge_graph_searches WHERE id=%s', (saved['search_id'],))[0]
    assert row['workspace_id'] == 'local' and row['request_id'] == 's18-row' and row['producer_id'] == HUMAN.actor_id
    assert row['producer_kind'] == 'human' and row['method_version'] == 'published-one-hop-graph-v1'
    assert row['scope'] == {**EMPTY_SCOPE, 'text': 'Aster', 'kinds': ['brand']}
    result = rows(f1.db, 'SELECT request_id FROM knowledge_query_results WHERE id=%s', (row['query_result_id'],))[0]
    assert result['request_id'] == f'graph:{saved["search_id"]}'


@pytest.mark.parametrize('arguments', [
    {'scope': {'text': 'x'}, 'request_id': 'r'},
    {'scope': GraphScope(), 'request_id': ''},
    {'scope': GraphScope(), 'request_id': '   '},
    {'scope': GraphScope(), 'request_id': 'r' * 201},
    {'scope': GraphScope(), 'request_id': 7},
    {'scope': GraphScope(), 'request_id': 'r', 'include_synthetic': 1},
])
def test_e97_save_refuses_bad_arguments_like_the_base_search(f1, arguments):
    scope = arguments.pop('scope')
    assert code_of(lambda: f1.graph.save(scope, HUMAN, **arguments)) == 'invalid_graph_request'
    assert code_of(lambda: f1.graph.search(scope, HUMAN, **arguments)) == 'invalid_graph_request'
    assert search_rows(f1.db) == 0


def test_e97_save_checks_the_workspace_first(f1):
    foreign = ActorContext('other', 'local-marketer', 'human')
    assert code_of(lambda: f1.graph.save(GraphScope(), foreign, request_id='r')) == 'workspace_access_denied'
    assert code_of(lambda: f1.graph.save({'bad': 1}, foreign, request_id='')) == 'workspace_access_denied'
    assert search_rows(f1.db) == 0


@pytest.mark.parametrize('text', ['{"text": 1}', '{"text": "", "platforms": [], "namespaces": [], "kinds": [], "captured_from": null, '
                                  '"captured_to": null, "member_limit": ' + '9' * 5000 + ', "entity_limit": 50, "neighbor_limit": 20}',
                                  '{"text": "", "platforms": [], "namespaces": [], "kinds": [], "captured_from": null, "captured_to": null, '
                                  '"member_limit": 100, "entity_limit": 50, "neighbor_limit": 20, "extra": 1}'])
def test_e55_a_replay_reads_no_stored_scope(f1, text):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='s18-damaged')
    tamper_scope(f1.db, saved['search_id'], text)
    assert f1.graph.save(GraphScope(), HUMAN, request_id='s18-damaged') == {'search_id': saved['search_id'], 'replayed': True}
    assert code_of(lambda: f1.graph.save(GraphScope(text='x'), HUMAN, request_id='s18-damaged')) == 'graph_request_conflict'
    assert search_rows(f1.db) == 1


def test_e60_two_saves_with_one_request_id_behind_a_barrier_give_one_row(f1):
    barrier = threading.Barrier(2)

    def save():
        barrier.wait()
        return KnowledgeGraph(f1.db).save(GraphScope(), HUMAN, request_id='s18-race')

    # `result()` raises the error of a save, so a failed save fails the test.
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(save) for _ in range(2)]
        results = [future.result(timeout=60) for future in futures]
    assert sorted(r['replayed'] for r in results) == [False, True]
    assert len({r['search_id'] for r in results}) == 1 and search_rows(f1.db) == 1


# AC17: search is save then read (E56, E138) ----------------------------------------------------------------------------

def test_e56_search_result_for_a_new_request_and_a_replay_equals_the_read(f1):
    result = f1.graph.search(GraphScope(), HUMAN, request_id='s18-search')
    assert set(result) == SEARCH_KEYS
    assert result == f1.graph.read(result['search_id'], HUMAN)
    assert result['scope'] == EMPTY_SCOPE and result['producer'] == {'actor_id': HUMAN.actor_id, 'kind': 'human'}
    assert result['method_version'] == 'published-one-hop-graph-v1' == result['selection_method_version']
    assert result['selection_status'] == 'not_selected' and result['selected'] is None and result['requested_entity_id'] is None
    assert {e['entity_id'] for e in result['entities']} == set(f1.ids.values())
    assert result['traversal'] == {'max_hops': 1, 'node_limit': 21, 'relationship_limit': 20, 'work_limit': 5000, 'direction': 'both',
                                   'kinds': (), 'platforms': (), 'namespaces': (), 'predicates': (), 'bases': (), 'observation_ids': ()}
    assert result['limitations'] == ['bounded_published_support', 'not_complete_market_coverage',
                                     'adjacency_does_not_establish_identity_equivalence', 'mentions_do_not_establish_use_or_endorsement']
    assert f1.graph.search(GraphScope(), HUMAN, request_id='s18-search') == result
    assert search_rows(f1.db) == 1
    assert code_of(lambda: f1.graph.search(GraphScope(text='Aster'), HUMAN, request_id='s18-search')) == 'graph_request_conflict'
    assert search_rows(f1.db) == 1


def test_e56_search_with_synthetic_visibility_passes_it_to_the_read(stack):
    builder = Builder(stack)
    builder.post([('post-s', 'author-s', 'Aster')], synthetic=True, mentions={('brand_mention', 'brand-aster')})
    result = builder.graph.search(GraphScope(), HUMAN, request_id='s18-synthetic', include_synthetic=True)
    assert result == builder.graph.read(result['search_id'], HUMAN, include_synthetic=True)
    assert result['entities']
    assert code_of(lambda: builder.graph.read(result['search_id'], HUMAN)) == 'synthetic_evidence_excluded'


# AC4 and AC17: header (E137, E50-E54, E102, E103) -----------------------------------------------------------------------

def test_e137_header_gives_the_source_free_header_and_writes_nothing(f1, monkeypatch):
    saved = f1.graph.save(GraphScope(text='Aster', platforms=('test',), captured_from='2026-10-01T00:00:00+00:00'), HUMAN, request_id='h')
    row = rows(f1.db, 'SELECT created_at, query_result_id FROM knowledge_graph_searches WHERE id=%s', (saved['search_id'],))[0]
    before = snapshot(f1.db)
    for name in ('read', 'validity', 'statuses', 'search'):
        monkeypatch.setattr(KnowledgeQueries, name, lambda *a, **k: pytest.fail('header evaluates no source policy'))
    header = f1.graph.header(saved['search_id'], HUMAN)
    assert header == {'search_id': saved['search_id'], 'workspace_id': 'local', 'status': 'ok', 'created_at': row['created_at'].isoformat(),
                      'producer': {'actor_id': HUMAN.actor_id, 'kind': 'human'}, 'method_version': 'published-one-hop-graph-v1',
                      'traversal_method_version': 'bounded-breadth-first-v1', 'selection_method_version': 'published-one-hop-graph-v1',
                      'query_result_id': str(row['query_result_id']), 'include_synthetic': False,
                      'scope': {**EMPTY_SCOPE, 'text': 'Aster', 'platforms': ['test'], 'captured_from': '2026-10-01T00:00:00+00:00'}}
    assert set(header) == HEADER_KEYS
    assert snapshot(f1.db) == before


def test_e137_header_of_an_automation_search_names_the_automation_producer(f1):
    saved = f1.graph.save(GraphScope(), WORKER, request_id='h-worker')
    assert f1.graph.header(saved['search_id'], HUMAN)['producer'] == {'actor_id': WORKER.actor_id, 'kind': 'automation'}


def test_e137_header_refusals(f1):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-refusals')
    before = snapshot(f1.db)
    assert code_of(lambda: f1.graph.header(str(uuid.uuid4()), HUMAN)) == 'graph_search_not_found'
    foreign = KnowledgeGraph(f1.db, 'other')
    assert code_of(lambda: foreign.header(saved['search_id'], ActorContext('other', 'local-marketer', 'human'))) == 'graph_search_not_found'
    for malformed in ('abc', saved['search_id'].upper(), saved['search_id'].replace('-', ''), '', None, 7):
        assert code_of(lambda malformed=malformed: f1.graph.header(malformed, HUMAN)) == 'invalid_graph_selection', malformed
    assert code_of(lambda: f1.graph.header(saved['search_id'], ActorContext('other', 'x', 'human'))) == 'workspace_access_denied'
    assert snapshot(f1.db) == before


def test_e102_header_include_synthetic_follows_the_pinned_result(stack):
    builder = Builder(stack)
    builder.post([('post-n', 'author-n', 'Aster')], mentions={('brand_mention', 'brand-aster')})
    plain = builder.graph.save(GraphScope(), HUMAN, request_id='h-plain')
    plain_visible = builder.graph.save(GraphScope(), HUMAN, request_id='h-plain-visible', include_synthetic=True)
    builder.post([('post-s', 'author-s', 'Aster')], synthetic=True, mentions={('brand_mention', 'brand-aster')})
    synthetic = builder.graph.save(GraphScope(), HUMAN, request_id='h-synthetic', include_synthetic=True)
    assert builder.graph.header(plain['search_id'], HUMAN)['include_synthetic'] is False
    assert builder.graph.header(plain_visible['search_id'], HUMAN)['include_synthetic'] is False
    assert builder.graph.header(synthetic['search_id'], HUMAN)['include_synthetic'] is True
    page = builder.graph.page(synthetic['search_id'], HUMAN, include_synthetic=True)
    assert page['status'] == 'ok' and page['nodes']


def scope_text(**changes):
    import json
    return json.dumps({**EMPTY_SCOPE, **changes})


DEEP = 10_000
FORTY_ONE = '2026-10-01T00:00:00.000000000000000+00:00'
assert len(FORTY_ONE) == 41
TAMPERED_SCOPES = {
    'e50_text_number': '{"text": 1}',
    'e50_text_number_all_keys': scope_text(text=1),
    'e50_extra_key': scope_text(extra=1),
    'e50_missing_key': '{"text": "", "platforms": [], "namespaces": [], "kinds": []}',
    'e50_kind_robot': scope_text(kinds=['robot']),
    'e50_platforms_string': scope_text(platforms='abc'),
    'e50_array': '[]',
    'e50_string': '"scope"',
    'e50_null': 'null',
    'e51_depth_10000': '[' * DEEP + ']' * DEEP,
    'e51_depth_5000': '[' * 5000 + ']' * 5000,
    'e51_depth_17_in_scope': scope_text(platforms=[]).replace('"platforms": []', '"platforms": ' + '[' * 16 + ']' * 16),
    'e52_member_limit_5000_digits': scope_text().replace('"member_limit": 100', '"member_limit": ' + '9' * 5000),
    'e52_member_limit_5000_digits_negative': scope_text().replace('"member_limit": 100', '"member_limit": -' + '9' * 5000),
    'e52_member_limit_4300_digits': scope_text().replace('"member_limit": 100', '"member_limit": ' + '9' * 4300),
    'e52_member_limit_boolean': scope_text(member_limit=True),
    'e103_captured_from_300000_digits': scope_text(captured_from='2026-10-01T00:00:00.' + '1' * 300_000 + '+00:00'),
    'e103_captured_to_41_characters': scope_text(captured_to=FORTY_ONE),
    'e50_captured_order': scope_text(captured_from='2026-10-02T00:00:00+00:00', captured_to='2026-10-01T00:00:00+00:00'),
}


@pytest.mark.parametrize('name', sorted(TAMPERED_SCOPES))
def test_e50_e51_e52_e103_a_damaged_stored_scope_is_unreadable(f1, name):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-damaged')
    tamper_scope(f1.db, saved['search_id'], TAMPERED_SCOPES[name])
    before = snapshot(f1.db)
    header = f1.graph.header(saved['search_id'], HUMAN)
    assert set(header) == UNREADABLE_KEYS
    assert header['status'] == 'stored_state_unreadable' and header['search_id'] == saved['search_id'] and header['workspace_id'] == 'local'
    assert snapshot(f1.db) == before


@pytest.mark.parametrize('changes', [{}, {'captured_from': '9999-12-31T23:59:59-05:00'}, {'captured_to': '2026-10-01T00:00:00.123456+00:00'},
                                     {'platforms': ['a' * 100] * 10}, {'text': '新作Aster'}])
def test_e53_controls_a_valid_stored_scope_is_echoed_as_stored(f1, changes):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-valid')
    tamper_scope(f1.db, saved['search_id'], scope_text(**changes))
    header = f1.graph.header(saved['search_id'], HUMAN)
    assert header['status'] == 'ok' and header['scope'] == {**EMPTY_SCOPE, **changes}


def test_e51_control_the_depth_scan_ignores_brackets_inside_strings(f1):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-brackets')
    tamper_scope(f1.db, saved['search_id'], scope_text(text='[' * 400 + '"\\' + '{' * 50))
    header = f1.graph.header(saved['search_id'], HUMAN)
    assert header['status'] == 'ok' and header['scope']['text'] == '[' * 400 + '"\\' + '{' * 50


def test_e54_a_long_stored_producer_id_is_echoed_whole(f1):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-producer')
    tamper(f1.db, 'producer_id', saved['search_id'], 'p' * 5000)
    header = f1.graph.header(saved['search_id'], HUMAN)
    assert header['status'] == 'ok' and header['producer'] == {'actor_id': 'p' * 5000, 'kind': 'human'}


@pytest.mark.parametrize('column, value', [('producer_id', ''), ('method_version', '')])
def test_e54_an_empty_stored_text_is_unreadable(f1, column, value):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-empty')
    tamper(f1.db, column, saved['search_id'], value)
    assert f1.graph.header(saved['search_id'], HUMAN)['status'] == 'stored_state_unreadable'


def test_e137_a_missing_pinned_result_is_unreadable(f1, monkeypatch):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-missing')

    def missing(*args, **kwargs):
        raise EvidenceError('knowledge_query_result_not_found')

    monkeypatch.setattr(f1.graph.queries, 'support_references', missing)
    assert f1.graph.header(saved['search_id'], HUMAN)['status'] == 'stored_state_unreadable'


def test_e137_another_probe_refusal_reaches_the_caller(f1, monkeypatch):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-other')

    def denied(*args, **kwargs):
        raise EvidenceError('workspace_access_denied')

    monkeypatch.setattr(f1.graph.queries, 'support_references', denied)
    assert code_of(lambda: f1.graph.header(saved['search_id'], HUMAN)) == 'workspace_access_denied'


# S18 round 1, C5: a stored created_at that the driver cannot decode -----------------------------------------------------

# Each value is outside the years 1 to 9999 in every session zone, or not finite.
UNDECODABLE_TIMES = ['infinity', '-infinity', '10000-01-01 00:00:00+00', '0001-01-01 00:00:00+14']
# The last and the first instant that the driver decodes in the session zone, and one microsecond outside each (literal SQL).
SESSION_EDGES = {
    'last': ("UPDATE knowledge_graph_searches SET created_at='9999-12-31 23:59:59.999999'::timestamp AT TIME ZONE current_setting('TimeZone') "
             'WHERE id=%s',
             "UPDATE knowledge_graph_searches SET created_at=('9999-12-31 23:59:59.999999'::timestamp AT TIME ZONE current_setting('TimeZone')) "
             "+ interval '1 microsecond' WHERE id=%s"),
    'first': ("UPDATE knowledge_graph_searches SET created_at='0001-01-01 00:00:00'::timestamp AT TIME ZONE current_setting('TimeZone') "
              'WHERE id=%s',
              "UPDATE knowledge_graph_searches SET created_at=('0001-01-01 00:00:00'::timestamp AT TIME ZONE current_setting('TimeZone')) "
              "- interval '1 microsecond' WHERE id=%s"),
}


def tamper_created_at(db, search_id, value):
    execute(db, 'UPDATE knowledge_graph_searches SET created_at=%s::timestamptz WHERE id=%s', (value, search_id))


@pytest.mark.parametrize('value', UNDECODABLE_TIMES)
def test_c5_header_of_an_undecodable_created_at_is_unreadable(f1, value):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-time')
    tamper_created_at(f1.db, saved['search_id'], value)
    before = snapshot(f1.db)
    header = f1.graph.header(saved['search_id'], HUMAN)
    assert set(header) == UNREADABLE_KEYS
    assert header['status'] == 'stored_state_unreadable' and header['search_id'] == saved['search_id'] and header['workspace_id'] == 'local'
    assert snapshot(f1.db) == before


@pytest.mark.parametrize('edge', sorted(SESSION_EDGES))
def test_c5_controls_a_created_at_at_the_edge_of_the_session_zone_is_echoed(f1, edge):
    saved = f1.graph.save(GraphScope(), HUMAN, request_id='h-edge')
    inside, outside = SESSION_EDGES[edge]
    execute(f1.db, inside, (saved['search_id'],))
    stored = rows(f1.db, 'SELECT created_at FROM knowledge_graph_searches WHERE id=%s', (saved['search_id'],))[0]['created_at']
    header = f1.graph.header(saved['search_id'], HUMAN)
    assert header['status'] == 'ok' and header['created_at'] == stored.isoformat()
    # One microsecond outside the edge does not decode: the header is unreadable.
    execute(f1.db, outside, (saved['search_id'],))
    assert f1.graph.header(saved['search_id'], HUMAN)['status'] == 'stored_state_unreadable'
