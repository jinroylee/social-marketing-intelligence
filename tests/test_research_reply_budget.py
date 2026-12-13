"""The S14 A1 reply budget: every A1 route registers through ``decisions.reply`` and every A1 read fits 1 MiB.

``test_every_a1_route_registers_through_the_reply_path`` holds the one registration path (as S12 does).
``test_every_a1_read_fits_the_budget_for_any_size`` is the property: Hypothesis makes A1 read data with
values and capped lists of any size, and ``reply.bounded`` must keep the encoded data within the budget,
keep each capped list a list with its identity values and set its truncated flag after the budget.
Expected values are literals.
"""

from __future__ import annotations

import json
import uuid

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from smi_review.api.contracts import ApiRead, encoded, read_data_budget
from smi_review.decisions import reply
from smi_review.research_reads import SHAPES, ResearchReads

MIB = 1_048_576
READS = {'/proposals', '/proposals/(?P<proposal_id>[^/]+)', '/answers/(?P<answer_id>[^/]+)/enrichments',
         '/assistant-enrichments/(?P<journey_id>[^/]+)', '/proposals/(?P<proposal_id>[^/]+)/evidence'}
COMMANDS = {'/answers/(?P<answer_id>[^/]+)/enrichments', '/proposals/(?P<proposal_id>[^/]+)/approval',
            '/proposals/(?P<proposal_id>[^/]+)/submission'}
CAPPED = {('proposal', ('references',), frozenset(), 'reference_count', 'references_truncated'),
          ('enrichments', ('journeys',), frozenset({'journey_id'}), 'journey_count', 'journeys_truncated'),
          ('evidence', ('findings',), frozenset({'support_id'}), 'finding_count', 'findings_truncated')}
UNREADABLE = {'state': 'unreadable', 'code': 'a1_value_unreadable'}


def _routes():
    return ResearchReads(None, None, lambda: None).routes()


def test_every_a1_route_registers_through_the_reply_path():
    routes = _routes()
    reads = [route for route in routes if route.method == 'GET']
    commands = [route for route in routes if route.method == 'POST']
    assert {route.pattern for route in reads} == READS and {route.pattern for route in commands} == COMMANDS
    assert len(routes) == 8 and all(route.reasons for route in routes)
    assert [route.pattern for route in reads if not isinstance(route.execute, reply.Bounded)] == []
    assert [route.pattern for route in commands if not isinstance(route.parse, reply.Admitted)] == []
    assert {route.execute.shape for route in reads} == set(SHAPES.values())


def test_every_capped_a1_list_is_declared_in_its_shape():
    declared = {(name, capped.path, capped.identity, capped.count, capped.truncated)
                for name, shape in SHAPES.items() for capped in shape.lists}
    assert declared == CAPPED and all(shape.code == 'a1_value_unreadable' for shape in SHAPES.values())
    assert SHAPES['proposals'].page == 'proposals'


def _item(capped, index: int, size: int):
    if not capped.identity:
        return 'synthetic://' + 'r' * size + str(index)
    return {**{key: str(uuid.UUID(int=index + 1)) for key in sorted(capped.identity)}, 'value': 'v' * size, 'kind': 'brand_mention'}


@settings(max_examples=60, deadline=None, derandomize=True, database=None, suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large])
@given(name=st.sampled_from(sorted(SHAPES)), header=st.integers(0, 1_500_000), size=st.integers(0, 120_000),
       items=st.integers(1, 100), extra=st.integers(0, 5))
def test_every_a1_read_fits_the_budget_for_any_size(name, header, size, items, extra):
    shape = SHAPES[name]
    data: dict = {'proposal_id': str(uuid.UUID(int=7)), 'purpose': 'p' * header, 'scope_digest': 'a' * 64}
    for capped in shape.lists:
        data[capped.path[-1]] = [_item(capped, index, size) for index in range(items)]
        data[capped.count], data[capped.truncated] = items + extra, extra > 0
    if shape.page is not None:
        data.update({shape.page: [{'proposal_id': str(uuid.UUID(int=index + 1)), 'purpose': 'q' * size} for index in range(items)],
                     'next_cursor': None})
    before = json.loads(json.dumps(data))
    result = reply.bounded(ApiRead(data), shape, {'limit': 100, 'after': None}).data
    assert len(encoded(result)) <= read_data_budget(None, ()) < MIB
    assert result['proposal_id'] == before['proposal_id']
    for capped in shape.lists:
        kept = result[capped.path[-1]]
        assert isinstance(kept, list) and len(kept) <= items
        for item, source in zip(kept, before[capped.path[-1]], strict=False):
            if capped.identity:
                assert {key: item[key] for key in capped.identity} == {key: source[key] for key in capped.identity}
            else:
                assert item in (source, UNREADABLE)
        assert result[capped.count] == items + extra and result[capped.truncated] is (len(kept) < items + extra)
    if shape.page is not None:
        page = result[shape.page]
        assert 1 <= len(page) <= items
        assert result['next_cursor'] == (page[-1]['proposal_id'] if len(page) < items else None)


def test_a1_route_codes_equal_the_installed_adapter_routes():
    from smi_ingestion.adapters import keyword_fixture, tiktok_keyword
    from smi_review import research_reads
    assert (research_reads.KEYWORD_ROUTE, research_reads.LIVE_ROUTE) == (keyword_fixture.ROUTE, tiktok_keyword.ROUTE)
    assert set(research_reads.SPENDING_BASIS) == {'fixture-json', keyword_fixture.ROUTE, tiktok_keyword.ROUTE}
