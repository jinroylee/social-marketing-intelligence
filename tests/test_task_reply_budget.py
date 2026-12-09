"""The S13 reads under the S12 reply budget (AC5, E83, IMPLEM-020): one registration path, the capped lists and the properties.

The properties use the shared edge-case strategies (``tests/edge_cases``): the limit values of
C2.4/C2.7 against the TR1 owner and the TR3 route, the stored-JSON tamper values of C3.7 in the
waiting progress, and the admitted scope text at its largest in 1-, 4- and 6-byte JSON characters
(U+0001 is 6 bytes as ``\\u0001``). Expected values are literals or follow an independent rule
that the strategy states.
"""

from __future__ import annotations

import json

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from edge_cases import composition, hostile
from smi_ingestion.evidence import EvidenceError
from task_events_support import HUMAN, SimulatedWait, campaign_task, review_app, run, sql

MIB = 1_048_576
READ_PATTERNS = {'/tasks', '/tasks/(?P<task_id>[^/]+)', '/tasks/(?P<task_id>[^/]+)/events', '/tasks/(?P<task_id>[^/]+)/lineage'}
# Each capped list of an S13 read (AC5): the route, the path of the list, its identity keys, its count and truncated keys.
CAPPED_LISTS = {
    ('/tasks/(?P<task_id>[^/]+)', ('attempts',), frozenset({'attempt_id'}), 'attempt_count', 'attempts_truncated'),
    ('/tasks/(?P<task_id>[^/]+)', ('publication_ids',), frozenset(), 'publication_count', 'publications_truncated'),
    ('/tasks/(?P<task_id>[^/]+)/lineage', ('support',), frozenset({'observation_id', 'derivation_id'}), 'support_visible', 'support_truncated'),
    ('/tasks/(?P<task_id>[^/]+)/lineage', ('publications',), frozenset({'publication_id'}), 'publication_count', 'publications_truncated'),
    ('/tasks/(?P<task_id>[^/]+)/lineage', ('attempts',), frozenset({'attempt_id'}), 'attempt_count', 'attempts_truncated'),
}
CODES = {'/tasks': 'task_list_unreadable', '/tasks/(?P<task_id>[^/]+)': 'task_status_unreadable',
         '/tasks/(?P<task_id>[^/]+)/events': 'task_events_unreadable', '/tasks/(?P<task_id>[^/]+)/lineage': 'task_lineage_unreadable'}


def routes():
    from smi_review.task_reads import TaskReads
    return TaskReads(None, None, lambda: None).routes()


def size(body):
    return len(json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode())


def get(app, path):
    response = app.api.handle('GET', '/api/v1' + path)
    return response.status, json.loads(response.body)


def test_e83_every_s13_route_registers_through_the_reply_budget():
    from smi_review.decisions import reply

    found = routes()
    assert {route.pattern for route in found} == READ_PATTERNS
    assert {route.method for route in found} == {'GET'} and all(route.reasons for route in found)
    assert [route.pattern for route in found if not isinstance(route.execute, reply.Bounded)] == []
    assert {route.pattern: route.execute.shape.code for route in found} == CODES
    listed = {(route.pattern, capped.path, capped.identity, capped.count, capped.truncated)
              for route in found for capped in route.execute.shape.lists}
    assert listed == CAPPED_LISTS
    [paged] = [route for route in found if route.execute.shape.page is not None]
    assert (paged.pattern, paged.execute.shape.page, paged.execute.shape.longest_cursor) == (
        '/tasks', 'tasks', '00000000-0000-0000-0000-000000000000')


def test_e83_the_capped_list_flag_follows_the_budget_and_a_near_miss_count_fails():
    """A capped support list cut by the budget is flagged; a count of all items (the near miss) would flag a full list too."""
    from smi_review.api.contracts import ApiRead
    from smi_review.decisions import reply
    from smi_review.task_reads import TR4_SHAPE

    item = {'observation_id': 'o', 'derivation_id': 'd', 'run_id': 'r' * 300_000, 'state': 'usable'}
    data = {'support': [item] * 5, 'support_count': 9, 'support_visible': 5, 'support_truncated': False, 'support_restricted': 4,
            'publications': [], 'publication_count': 0, 'publications_truncated': False, 'attempts': [], 'attempt_count': 0,
            'attempts_truncated': False}
    fitted = reply.bounded(ApiRead(data), TR4_SHAPE).data
    assert len(fitted['support']) == 5 and fitted['support_truncated'] is False
    assert fitted['support'][0]['run_id'] == {'state': 'unreadable', 'code': 'task_lineage_unreadable'}
    near_miss = reply.bounded(ApiRead(data), reply.ReplyShape('x', lists=(reply.CappedList(
        ('support',), frozenset({'observation_id', 'derivation_id'}), 'support_count', 'support_truncated'),))).data
    assert near_miss['support_truncated'] is True


def test_c2_4_tr1_owner_limit_property(stack, tmp_path):
    tasks, campaign, _, _ = campaign_task(stack, tmp_path)
    for index in range(100):
        tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id=f'b{index}')

    @given(composition.around_bound())
    @example(True)
    @example(2**63)
    def check(limit):
        # Independent rule: an int that is not a bool, from 1 to 100.
        if type(limit) is int and 1 <= limit <= 100:
            assert len(tasks.page(HUMAN, limit=limit)['tasks']) == limit
        else:
            with pytest.raises(EvidenceError, match='invalid_task_list_query'):
                tasks.page(HUMAN, limit=limit)
    check()


def test_c2_7_tr3_route_limit_property(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    app = review_app(tasks)

    @given(composition.around_bound())
    def check(limit):
        status, body = get(app, f'/tasks/{task_id}/events?limit={limit}')
        if type(limit) is int and 1 <= limit <= 100:
            assert status == 200 and len(body['data']['events']) == min(limit, 8)
        else:
            assert (status, body['error']['code']) == (400, 'invalid_request')
    check()


def test_c3_7_tampered_waiting_progress_reads_200_within_the_budget(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id, collector=SimulatedWait('provider_pending'))
    app = review_app(tasks)

    @given(st.sampled_from(['code', 'reason', 'resumable', 'retry_not_before']), st.sampled_from(sorted(hostile.TAMPER_VALUES)))
    def check(field, name):
        sql(tasks, "UPDATE acquisition_tasks SET progress=jsonb_build_object('phase','waiting','code','provider_pending') WHERE id=%s",
            (task_id,))
        sql(tasks, 'UPDATE acquisition_tasks SET progress=jsonb_set(progress,%s,%s::jsonb) WHERE id=%s',
            ([field], hostile.TAMPER_VALUES[name], task_id))
        for path in (f'/tasks/{task_id}', '/tasks', f'/tasks/{task_id}/lineage?synthetic=true'):
            status, body = get(app, path)
            assert status == 200 and size(body) <= MIB, (path, body)
        waiting = get(app, f'/tasks/{task_id}')[1]['data']['waiting']
        # Independent rule: only a tamper of a field other than the code keeps the installed wait code.
        assert waiting['code'] == ('provider_pending' if field in {'resumable', 'retry_not_before'} else 'unclassified_wait')
        # Only the JSON boolean true in ``resumable`` makes the wait resumable (no worker holds this task).
        assert waiting['resumable'] is (field == 'resumable' and name == 'boolean')
    check()


SCOPE_CHARS = st.sampled_from(['a', '\x01', '\U0001f600'])


def test_c2_10_admitted_scope_text_at_its_largest_fits_tr2(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    app = review_app(tasks)

    @given(SCOPE_CHARS, st.integers(0, 1000), st.integers(0, 30), st.integers(0, 500))
    @example('\x01', 1000, 30, 500)
    @example('\U0001f600', 1000, 30, 500)
    def check(char, purpose, queries, query_length):
        sql(tasks, "UPDATE acquisition_tasks SET scope=scope || jsonb_build_object('purpose',repeat(%s,%s),"
                   "'search_queries',(SELECT coalesce(jsonb_agg(repeat(%s,%s)),'[]') FROM generate_series(1,%s)),"
                   "'subject_ids',(SELECT coalesce(jsonb_agg(repeat(%s,99) || g),'[]') FROM generate_series(1,%s) g)) WHERE id=%s",
            (char, purpose, char, query_length, queries, char, queries, task_id))
        status, body = get(app, f'/tasks/{task_id}')
        assert status == 200 and size(body) <= MIB
        scope = body['data']['scope']
        # Independent rule: every admitted scope fits whole, so nothing becomes unreadable.
        assert scope['purpose'] == char * purpose and len(scope['search_queries']) == queries
        assert 'unreadable' not in json.dumps(body['data'])
    check()
