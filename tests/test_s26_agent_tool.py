"""S26 AC19: the read tool ``cost.allowance`` (E107, E154) over the real cost owner and real PostgreSQL."""

from __future__ import annotations

import pytest

from smi_costs import CostScope, UsageAccounting
from smi_ingestion.evidence_sets import ActorContext
from smi_review.tools import TOOLS, AgentTools, ToolContext

from s26_ledger import END, START, build
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive
CORRELATION = 'c0000000-0000-4000-8000-000000000026'
MARK = {'state': 'unreadable', 'code': 'spending_value_unreadable'}
AGENT = ActorContext('local', 'agent', 'automation')


class Untouchable:
    def __getattr__(self, name):
        raise AssertionError(f'owner reached: {name}')


def agent(costs=None) -> AgentTools:
    owners = [Untouchable()] * 6
    return AgentTools(*owners) if costs is None else AgentTools(*owners, costs=costs)


def context() -> ToolContext:
    return ToolContext(AGENT, HUMAN, 'local', CORRELATION)


def error(result):
    assert result['isError'] is True
    return result['structuredContent']['error']['code'], result['structuredContent']['error']['reason']


@pytest.fixture
def ledger(stack, tmp_path):
    return build(stack, tmp_path)


def test_e107_the_tool_returns_the_allowance_view(ledger):
    assert 'cost.allowance' in TOOLS
    described = {item['name']: item for item in AgentTools.describe()}['cost.allowance']
    assert described['inputSchema']['properties'] == {'scope_id': {'type': 'string', 'minLength': 1, 'maxLength': 200}}
    assert described['inputSchema']['required'] == ['scope_id'] and described['inputSchema']['additionalProperties'] is False
    result = agent(ledger.costs).call(context(), 'cost.allowance', {'scope_id': 'fixture-oct'})
    assert result['isError'] is False
    data = result['structuredContent']['data']
    expected = ledger.costs.allowance_view('fixture-oct', HUMAN)
    assert {k: v for k, v in data.items() if k not in ('checked_at', 'result_statement')} == {
        k: v for k, v in expected.items() if k not in ('checked_at', 'result_statement')}
    assert data['actual_amount'] == '0.25' and data['blocked_reason'] == 'cost_coverage_unavailable'
    assert result['structuredContent']['tool'] == 'cost.allowance' and result['structuredContent']['correlation_id'] == CORRELATION


@pytest.mark.parametrize('name', ['cost.reconcile', 'cost.recover_meter', 'cost.record_usage', 'cost.configure_scope'])
def test_e107_no_tool_writes_the_ledger(name):
    result = agent(Untouchable()).call(context(), name, {'scope_id': 'fixture-oct'})
    assert error(result) == ('tool_not_found', None)


@pytest.mark.parametrize('arguments', [{'request_id': 'c0000000-0000-4000-8000-000000000001', 'scope_id': 'a'}, {'scope_id': 'x' * 201},
                                       {'scope_id': ''}, {}, {'scope_id': 5}, {'scope_id': 'a\x00b'}, {'scope_id': '\ud800'}, ['a']])
def test_e154_arguments_outside_the_schema_are_refused_before_the_owner(arguments):
    result = agent(Untouchable()).call(context(), 'cost.allowance', arguments)
    assert error(result) == ('invalid_tool_arguments', None)


def test_e154_scope_of_200_code_points_reaches_the_owner_and_unknown_is_not_found(ledger):
    tools = agent(ledger.costs)
    assert error(tools.call(context(), 'cost.allowance', {'scope_id': 'é' * 200})) == ('not_found', 'cost_scope_not_found')
    other = UsageAccounting(ledger.costs.db, 'other')
    other.configure_scope(CostScope('foreign', 'synthetic-local', 'm', 'metered', 'USD', START, END, unit='u', rate_version='v1',
                                    unit_rate='1'), ActorContext('other', 'h', 'human'))
    assert error(tools.call(context(), 'cost.allowance', {'scope_id': 'foreign'})) == ('not_found', 'cost_scope_not_found')


def test_e154_damaged_ceiling_is_a_success_with_the_marker(ledger):
    with ledger.costs.db.connect() as connection:
        connection.execute("UPDATE cost_ceilings SET amount='NaN' WHERE scope_id='fixture-oct'")
    result = agent(ledger.costs).call(context(), 'cost.allowance', {'scope_id': 'fixture-oct'})
    assert result['isError'] is False
    assert result['structuredContent']['data']['ceiling_amount'] == MARK
    assert result['structuredContent']['data']['available_amount'] == MARK


def test_ac19_without_a_cost_owner_the_tool_is_unavailable():
    assert error(agent().call(context(), 'cost.allowance', {'scope_id': 'fixture-oct'})) == ('unavailable', None)
