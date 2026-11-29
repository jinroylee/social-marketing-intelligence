"""H4 rows on real PostgreSQL: the date-window filter before the member cap (E11) and stored policy tamper (E24)."""

from datetime import UTC, datetime

import pytest

from edge_cases import hostile
from edge_cases.metamorphic import assert_cap_after_filter
from smi_knowledge import KnowledgeQueries, QueryScope
from support.retrieval import RetrievalFixture
from test_publications import HUMAN, WORKER
from test_s07_r1_fixes import dated

JANUARY = '2026-01-15T00:00:00+00:00'
JUNE = '2026-06-15T00:00:00+00:00'


def test_e11_publication_window_precedes_member_cap(stack):
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    # Rank order is capture recency, newest first: p0 and p1 are outside the window and rank first.
    posts = [dated(data, 'common', f'account-{number}', JANUARY if number < 2 else JUNE,
                   captured_at=datetime(2026, 9, 30 - number, tzinfo=UTC)) for number in range(5)]
    order = [post.id for post in posts]
    inside = set(order[2:])
    scope = QueryScope(publication_from='2026-06-01T00:00:00+00:00', publication_to='2026-06-30T00:00:00+00:00', limit=2)
    result = KnowledgeQueries(stack[0]).search(scope, HUMAN, request_id='h4-e11')
    members = [member['observation_id'] for member in result['members']]
    cap_then_filter = assert_cap_after_filter(members, order, lambda identity: identity in inside, scope.limit)
    assert cap_then_filter == []
    assert len(members) == 2
    assert set(members) <= inside
    coverage = result['coverage']
    assert coverage['nonmatching_members'] == 2
    assert coverage['matched_members'] == 2
    assert coverage['result_limit_reached'] is True


def depth_of(value):
    depth = 0
    while isinstance(value, list):
        depth += 1
        value = value[0] if value else None
    return depth


DECODED = {
    'digits_4300': 10**4299, 'digits_4300_negative': -(10**4299), 'power_400': 10**400, 'power_400_negative': -(10**400),
    'float_1e400': 10**400, 'instant_late': '9999-12-31T23:59:59-05:00', 'instant_early': '0001-01-01T00:00:00+05:00',
    'boolean': True, 'string': 'x',
}


@pytest.mark.parametrize('name', list(hostile.TAMPER_VALUES))
def test_e24_postgresql_tamper_values(stack, record_property, name):
    value = hostile.TAMPER_VALUES[name]
    with stack[0].connect() as connection:
        text = connection.execute('SELECT (%s::jsonb)::text AS value', (value,)).fetchone()['value']
        assert isinstance(text, str)
        cursor = connection.execute('SELECT %s::jsonb AS value', (value,))
        if name in {'digits_5000', 'digits_5000_negative'}:
            with pytest.raises(ValueError):
                cursor.fetchone()
        elif name == 'depth_10000':
            try:
                decoded = cursor.fetchone()['value']
            except RecursionError:
                outcome = 'RecursionError'
            else:
                assert depth_of(decoded) == 10000
                outcome = 'returned'
            record_property('depth_10000_jsonb_decode', outcome)
            print(f'depth_10000_jsonb_decode={outcome}')
        elif name == 'depth_5000':
            assert depth_of(cursor.fetchone()['value']) == 5000
        else:
            assert cursor.fetchone()['value'] == DECODED[name]
