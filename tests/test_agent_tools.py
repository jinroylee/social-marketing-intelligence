"""S14 internal agent tools (AC10-AC13): descriptors, the call order, the owner mapping and the error boundary.

Each tool row calls ``AgentTools.call`` in process with a ``ToolContext`` that the test (the trusted host)
builds. Every record comes from the public owners; SQL appears only in row counts. A refusal writes no row
(``snapshot`` digests every table before and after).
"""

from __future__ import annotations

import ast
import inspect
import textwrap
import uuid

import pytest

from decisions_support import (Api, build_f12, completed_offer, make_app, restart, snapshot, sql, start)
from smi_ingestion.evidence import EvidenceError
from smi_review.api.contracts import encoded
from smi_review.research_reads import A1_REASONS, a1_fault
from smi_review.tools import HUMAN_ONLY, TOOL_ERRORS, TOOLS, AgentTools, ToolContext, tool_error
from test_research_commands import R, a1_app, approve, enrich, saved_journey
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive

CORRELATION = 'c0000000-0000-4000-8000-000000000014'
FORBIDDEN = ('actor', 'origin', 'role', 'model', 'route', 'approver', 'workspace_id', 'include_synthetic')


def rid() -> str:
    return str(uuid.uuid4())


def tools(app) -> AgentTools:
    return AgentTools(app.tasks, app.enrichment, app.queries, app.graph, app.campaigns, app.recommendations)


def context(app, *, requester=HUMAN, supplied=None) -> ToolContext:
    return ToolContext(app.worker, requester, app.worker.workspace_id, CORRELATION, supplied)


def human_scope(**changes) -> dict:
    return {'intent': 'expansion', 'subject_ids': ['product:sunscreen'], 'search_query': 'sunscreen review',
            'published_from': '2026-10-01T00:00:00Z', 'published_before': '2026-10-10T00:00:00Z', **changes}


def error(result: dict):
    assert result['isError'] is True, result
    return result['structuredContent']['error']['code'], result['structuredContent']['error']['reason']


def plain_answer(app, question='Which sunscreen reviews are known now?', request_id='plain'):
    """A non-synthetic answer with empty published support: a visible knowledge gap that a tool may propose for."""
    answer = app.assistant.ask(question, HUMAN, request_id=request_id)
    assert answer['status'] == 'empty'
    return answer


def propose(agent, app, answer_id, request_id=R, supplied=None, **changes):
    scope = human_scope(**changes)
    return agent.call(context(app, supplied=scope if supplied is None else supplied), 'enrichment.propose',
                      {'request_id': request_id, 'answer_id': answer_id, **scope})


def counts(db) -> dict:
    return sql(db, 'SELECT (SELECT count(*) FROM enrichment_approvals) AS approvals, (SELECT count(*) FROM acquisition_tasks) AS tasks, '
                   '(SELECT count(*) FROM shortlist_revisions) AS shortlists, '
                   '(SELECT count(*) FROM campaign_regeneration_requests) AS regenerations')[0]


class Untouchable:
    """An owner stub that fails a row when the adapter reaches it."""

    def __getattr__(self, name):
        raise AssertionError(f'owner reached: {name}')


def test_ac10_descriptors_list_exactly_the_tools_with_closed_schemas():
    described = AgentTools.describe()
    assert [item['name'] for item in described] == list(TOOLS)
    assert not set(HUMAN_ONLY) & {item['name'] for item in described}
    for item in described:
        assert set(item) == {'name', 'description', 'inputSchema'} and item['inputSchema']['additionalProperties'] is False
        assert not set(FORBIDDEN) & set(item['inputSchema']['properties'])
    text = {item['name']: item['description'] for item in described}
    assert 'saves a proposal only and grants no approval' in text['enrichment.propose']
    assert 'needs a saved human approval' in text['enrichment.submit']
    assert TOOL_ERRORS == ('tool_not_found', 'human_action_required', 'invalid_tool_arguments', 'agent_scope_not_human_supplied',
                           'not_found', 'conflict', 'refused', 'tool_result_too_large', 'unavailable')


@pytest.mark.parametrize('name', ['x' * 1_048_577, 'x' * 129, 'x' * 128, 5, None])
def test_e66_name_bound_is_checked_before_any_owner_and_holds_no_name(name):
    agent = AgentTools(*[Untouchable()] * 6)
    from smi_ingestion.evidence_sets import ActorContext
    context = ToolContext(ActorContext('local', 'agent', 'automation'), None, 'local', CORRELATION)
    result = agent.call(context, name, {})
    assert error(result) == ('tool_not_found', None) and result['structuredContent']['tool'] is None
    assert len(encoded(result)) < 1024


@pytest.mark.parametrize(('name', 'expected'), [
    ('proposal.approve', 'human_action_required'), ('campaign.regenerate', 'human_action_required'),
    ('Proposal.Approve', 'tool_not_found'), ('proposal.approve ', 'tool_not_found'), ('proposal.approve\x00', 'tool_not_found'),
    ('enrichment.submit.v2', 'tool_not_found')])
def test_e31_e61_human_only_and_unknown_names_are_refused_before_the_arguments(name, expected):
    agent = AgentTools(*[Untouchable()] * 6)
    from smi_ingestion.evidence_sets import ActorContext
    context = ToolContext(ActorContext('local', 'agent', 'automation'), None, 'local', CORRELATION)
    result = agent.call(context, name, {'force': True})
    assert error(result) == (expected, None)
    assert result['structuredContent']['tool'] == (name if expected == 'human_action_required' else None)


def test_e23_e24_e26_e34_ac10_arguments_outside_the_schema_are_refused_before_any_owner():
    agent = AgentTools(*[Untouchable()] * 6)
    from smi_ingestion.evidence_sets import ActorContext
    context = ToolContext(ActorContext('local', 'agent', 'automation'), HUMAN, 'local', CORRELATION, human_scope())
    nested: list = []
    for _ in range(10_000):
        nested = [nested]
    task = rid()
    proposal = {'request_id': R, 'proposal_id': rid(), 'approval_id': rid(), 'scope_digest': 'a' * 64}
    recommend = {'request_id': R, 'campaign_id': rid(), 'brief_id': rid(), 'expected_brief_version': 1, 'expected_shortlist_version': 0}
    refused = [
        ('task.status', {'task_id': nested}), ('enrichment.propose', {'request_id': R, 'answer_id': rid(), **human_scope(subject_ids=[nested])}),
        ('task.events', {'task_id': task, 'after': 2_147_483_648}), ('task.events', {'task_id': task, 'after': 10 ** 4300 - 1}),
        ('task.events', {'task_id': task, 'after': -1}), ('task.events', {'task_id': task, 'limit': 101}),
        ('task.events', {'task_id': task, 'after': True}),
        ('campaign.recommend', {**recommend, 'expected_brief_version': 10 ** 400}),
        ('enrichment.submit', {**proposal, 'scope_digest': 64}), ('enrichment.submit', {**proposal, 'proposal_id': None}),
        ('enrichment.submit', {**proposal, 'force': True}), ('enrichment.submit', {**proposal, 'request_id': R.upper()}),
        ('enrichment.propose', {'request_id': R, 'answer_id': rid(), **human_scope(search_query='a\x00b')}),
        ('enrichment.propose', {'request_id': R, 'answer_id': rid(), **human_scope(subject_ids=['\ud800'])}),
        ('task.status', {}), ('task.status', [task]), ('knowledge.search', {'request_id': R, 'text': 'aster', 'limit': 21}),
        ('knowledge.search', {'request_id': R, 'text': 'aster', 'limit': 0}),
        *[('campaign.recommend', {**recommend, key: True}) for key in ('regenerate', 'event_id', 'offer')],
        *[('enrichment.submit', {**proposal, key: 'x'}) for key in FORBIDDEN],
    ]
    for name, arguments in refused:
        result = agent.call(context, name, arguments)
        assert error(result) == ('invalid_tool_arguments', None), (name, list(arguments) if isinstance(arguments, dict) else arguments)
        assert result['structuredContent']['tool'] == name and len(encoded(result)) < 1024


def test_ac13_owner_codes_map_by_the_first_rule_that_applies():
    expected = {'proposal_not_found': ('not_found', 'proposal_not_found'), 'task_request_conflict': ('conflict', 'task_request_conflict'),
                'proposal_approval_required': ('conflict', 'proposal_approval_required'),
                'proposal_input_changed': ('conflict', 'proposal_input_changed'),
                'proposal_already_approved': ('conflict', 'proposal_already_approved'),
                'proposal_human_approval_required': ('refused', 'proposal_human_approval_required'),
                'live_discovery_disabled': ('refused', 'live_discovery_disabled'),
                'synthetic_evidence_excluded': ('refused', 'synthetic_evidence_excluded'),
                'model_route_unavailable': ('refused', 'model_route_unavailable'),
                'invalid_keyword_discovery_scope': ('invalid_tool_arguments', 'invalid_keyword_discovery_scope'),
                'workspace_access_denied': ('unavailable', 'workspace_access_denied'),
                'Not A Code': ('unavailable', None), 'x' * 81: ('unavailable', None)}
    for code, mapped in expected.items():
        fault = tool_error(code)
        assert (fault.code, fault.reason) == mapped and fault.code in TOOL_ERRORS


OWNER_COMMANDS = [('smi_tasks.store', 'AcquisitionTasks', ('approve_proposal', 'submit_approved', 'save_proposal')),
                  ('smi_tasks.assistant', 'AssistantEnrichment', ('propose', 'approve', 'submit'))]


def _raised_codes() -> set[str]:
    import importlib
    codes: set[str] = set()
    for module, owner, names in OWNER_COMMANDS:
        cls = getattr(importlib.import_module(module), owner)
        for name in names:
            tree = ast.parse(textwrap.dedent(inspect.getsource(getattr(cls, name))))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and getattr(node.func, 'id', getattr(node.func, 'attr', None)) in {'EvidenceError', 'require'}:
                    codes.update(arg.value for arg in node.args if isinstance(arg, ast.Constant) and isinstance(arg.value, str))
    return codes


def test_e43_every_owner_command_code_maps_in_a1_and_in_the_tool_boundary():
    codes = _raised_codes()
    assert {'proposal_approval_required', 'task_request_conflict', 'proposal_scope_conflict'} <= codes
    for code in codes:
        fault = a1_fault(EvidenceError(code))
        given = (fault.detail or {}).get('reason')
        assert given in A1_REASONS if code in A1_REASONS else given is None, code
        assert tool_error(code).code in TOOL_ERRORS, code


def test_e01_to_e05_ac12_scope_must_equal_the_human_scope_code_point_for_code_point(stack, tmp_path):
    journey, _, _, app, api = saved_journey(stack, tmp_path)
    agent = tools(app)
    answer = plain_answer(app)
    db = journey.tasks.db
    mismatches = [({'search_query': 'aster'}, {'search_query': 'asterisk'}), ({'search_query': 'asterisk'}, {'search_query': 'aster'}),
                  ({'search_query': 'Café'}, {'search_query': 'Café'}), ({'search_query': 'ASTER'}, {'search_query': 'ＡＳＴＥＲ'}),
                  ({'search_query': 'straße'}, {'search_query': 'STRASSE'}), ({'search_query': 'İstanbul'}, {'search_query': 'i̇stanbul'}),
                  ({'subject_ids': ['product:a', 'product:b']}, {'subject_ids': ['product:b', 'product:a']}),
                  ({'intent': 'fill'}, {'intent': 'expansion'})]
    before = snapshot(db)
    for supplied, sent in mismatches:
        result = propose(agent, app, answer['answer_id'], rid(), supplied=human_scope(**supplied), **sent)
        assert error(result) == ('agent_scope_not_human_supplied', None), sent
    for missing in ({'requester': None, 'supplied': human_scope()}, {'requester': HUMAN, 'supplied': None}):
        result = agent.call(context(app, **missing), 'enrichment.propose', {'request_id': rid(), 'answer_id': answer['answer_id'], **human_scope()})
        assert error(result) == ('agent_scope_not_human_supplied', None)
    assert snapshot(db) == before
    # E01: CJK text is saved byte for byte and AR2 shows it unchanged.
    result = propose(agent, app, answer['answer_id'], R, search_query='Aster는', subject_ids=['Asterの新作'])
    assert result['isError'] is False and result['structuredContent']['receipt']['status'] == 'saved', result
    receipt = result['structuredContent']['receipt']
    assert set(receipt) == {'journey_id', 'proposal_id', 'scope_digest', 'status'}
    status, read = api.get(f"/proposals/{receipt['proposal_id']}")
    assert status == 200 and read['data']['search_query'] == 'Aster는' and read['data']['subject_ids'] == ['Asterの新作']
    assert read['data']['approval'] is None and read['data']['proposer']['kind'] == 'automation'
    # The exact retry is a duplicate with the same IDs.
    again = propose(agent, app, answer['answer_id'], R, search_query='Aster는', subject_ids=['Asterの新作'])
    assert again['structuredContent']['receipt'] == {**receipt, 'status': 'duplicate'}


def test_ac11_ac12_e63_e49_submit_needs_a_human_approval_and_one_approval_admits_one_task(stack, tmp_path):
    journey, _, _, app, api = saved_journey(stack, tmp_path)
    agent = tools(app)
    db = journey.tasks.db
    receipt = propose(agent, app, plain_answer(app)['answer_id'])['structuredContent']['receipt']
    proposal_id, digest = receipt['proposal_id'], receipt['scope_digest']
    before = snapshot(db)
    unapproved = agent.call(context(app), 'enrichment.submit', {'request_id': rid(), 'proposal_id': proposal_id, 'approval_id': rid(),
                                                                'scope_digest': digest})
    assert error(unapproved) == ('conflict', 'proposal_approval_required') and snapshot(db) == before
    for name in ('proposal.approve', 'campaign.regenerate'):
        assert error(agent.call(context(app), name, {'proposal_id': proposal_id}))[0] == 'human_action_required'
    assert snapshot(db) == before
    approval = approve(api, proposal_id, digest)[1]['receipt']['approval_id']
    changed = agent.call(context(app), 'enrichment.submit', {'request_id': rid(), 'proposal_id': proposal_id, 'approval_id': approval,
                                                             'scope_digest': 'f' * 64})
    assert error(changed) == ('conflict', 'proposal_scope_conflict') and counts(db)['tasks'] == 0
    # E63: the human submits with request A; the tool with request B is a conflict; one task.
    status, human = api.post(f'/proposals/{proposal_id}/submission', {'request_id': rid(), 'payload': {'scope_digest': digest, 'approval_id': approval}})
    assert status == 200 and human['receipt']['status'] == 'accepted'
    other = agent.call(context(app), 'enrichment.submit', {'request_id': rid(), 'proposal_id': proposal_id, 'approval_id': approval,
                                                           'scope_digest': digest})
    assert error(other) == ('conflict', 'task_request_conflict') and counts(db)['tasks'] == 1
    task_id = human['receipt']['task_id']
    # E49: the read tools write no row.
    before = snapshot(db)
    read = agent.call(context(app), 'proposal.read', {'proposal_id': proposal_id})
    assert read['isError'] is False and read['structuredContent']['data']['task']['task_id'] == task_id
    assert agent.call(context(app), 'task.status', {'task_id': task_id})['structuredContent']['data']['task_id'] == task_id
    events = agent.call(context(app), 'task.events', {'task_id': task_id, 'after': 0, 'limit': 100})['structuredContent']['data']
    assert [event['phase'] for event in events['events']] == ['accepted']
    assert error(agent.call(context(app), 'task.status', {'task_id': rid()})) == ('not_found', 'acquisition_task_not_found')
    assert error(agent.call(context(app), 'knowledge.read', {'result_id': rid()}))[0] == 'not_found'
    app.graph.migrate()
    before = snapshot(db)
    assert error(agent.call(context(app), 'graph.read', {'search_id': rid()})) == ('not_found', 'graph_search_not_found')
    assert error(agent.call(context(app), 'graph.read', {'search_id': rid(), 'entity_id': 'x'})) == ('invalid_tool_arguments', 'invalid_graph_entity')
    assert error(agent.call(context(app), 'proposal.read', {'proposal_id': rid()})) == ('not_found', 'enrichment_proposal_not_found')
    assert snapshot(db) == before


def test_ac11_e69_tool_submit_admits_from_a_saved_human_approval_and_binds_its_target(stack, tmp_path):
    journey, _, _, app, api = saved_journey(stack, tmp_path)
    agent = tools(app)
    db = journey.tasks.db
    proposals = []
    for index in range(2):
        answer = plain_answer(app, f'Which sunscreen reviews are known now {index}?', f'plain-{index}')
        receipt = propose(agent, app, answer['answer_id'], rid())['structuredContent']['receipt']
        approval = approve(api, receipt['proposal_id'], receipt['scope_digest'])[1]['receipt']['approval_id']
        proposals.append({'proposal_id': receipt['proposal_id'], 'approval_id': approval, 'scope_digest': receipt['scope_digest']})
    first = agent.call(context(app), 'enrichment.submit', {'request_id': R, **proposals[0]})
    assert first['isError'] is False and first['structuredContent']['receipt']['status'] == 'accepted', first
    task_id = first['structuredContent']['receipt']['task_id']
    assert app.tasks.read(task_id, HUMAN)['initiator']['actor_id'] == app.worker.actor_id
    again = tools(a1_app(journey)).call(context(app), 'enrichment.submit', {'request_id': R, **proposals[0]})
    assert again['structuredContent']['receipt'] == {'task_id': task_id, 'status': 'duplicate'}
    before = snapshot(db)
    assert error(agent.call(context(app), 'enrichment.submit', {'request_id': R, **proposals[1]})) == ('conflict', 'task_request_conflict')
    assert snapshot(db) == before and counts(db)['tasks'] == 1
    # The propose request identity binds its answer.
    answers = [plain_answer(app, f'Which sunscreen reviews are new {index}?', f'bind-{index}')['answer_id'] for index in range(2)]
    assert propose(agent, app, answers[0], 'b1000000-0000-4000-8000-000000000001')['isError'] is False
    before = snapshot(db)
    assert error(propose(agent, app, answers[1], 'b1000000-0000-4000-8000-000000000001')) == ('conflict', 'assistant_enrichment_request_conflict')
    assert snapshot(db) == before


def test_e64_g4_tools_refuse_a_journey_saved_with_synthetic_evidence(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    agent = tools(app)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    approval = approve(api, receipt['proposal_id'], receipt['scope_digest'])[1]['receipt']['approval_id']
    before = snapshot(journey.tasks.db)
    assert error(agent.call(context(app), 'proposal.read', {'proposal_id': receipt['proposal_id']})) == ('refused', 'synthetic_evidence_excluded')
    submitted = agent.call(context(app), 'enrichment.submit', {'request_id': rid(), 'proposal_id': receipt['proposal_id'],
                                                               'approval_id': approval, 'scope_digest': receipt['scope_digest']})
    assert error(submitted) == ('refused', 'synthetic_evidence_excluded') and snapshot(journey.tasks.db) == before
    # A synthetic answer cannot be proposed for by a tool: the tool never sends include_synthetic.
    refused = propose(agent, app, answer['answer_id'], rid())
    assert error(refused)[0] in {'refused', 'invalid_tool_arguments', 'not_found', 'unavailable'} and snapshot(journey.tasks.db) == before


def test_e51_tool_faults_are_unavailable_with_reason_null_and_never_raise(stack, tmp_path, monkeypatch):
    journey, _, _, app, api = saved_journey(stack, tmp_path)
    agent = tools(app)
    receipt = propose(agent, app, plain_answer(app)['answer_id'])['structuredContent']['receipt']
    approval = approve(api, receipt['proposal_id'], receipt['scope_digest'])[1]['receipt']['approval_id']
    from smi_tasks import OfflineRoute

    def unreadable(self):
        raise OSError('simulated manifest read failure')
    monkeypatch.setattr(OfflineRoute, 'snapshot', unreadable)
    before = snapshot(journey.tasks.db)
    result = agent.call(context(app), 'enrichment.submit', {'request_id': rid(), 'proposal_id': receipt['proposal_id'],
                                                            'approval_id': approval, 'scope_digest': receipt['scope_digest']})
    assert error(result) == ('unavailable', None) and snapshot(journey.tasks.db) == before

    class Broken:
        def status(self, *args, **kwargs):
            raise TypeError('simulated owner defect')
    broken = AgentTools(Broken(), app.enrichment, app.queries, app.graph, app.campaigns, app.recommendations)
    assert error(broken.call(context(app), 'task.status', {'task_id': rid()})) == ('unavailable', None)
    assert error(agent.call(None, 'task.status', {'task_id': rid()})) == ('unavailable', None)


def test_e22_result_above_the_budget_is_tool_result_too_large(stack, tmp_path):
    journey, _, _, app, _ = saved_journey(stack, tmp_path)

    class Large:
        def read(self, *args, **kwargs):
            return {'members': ['x' * 1_048_576]}
    agent = AgentTools(app.tasks, app.enrichment, Large(), app.graph, app.campaigns, app.recommendations)
    result = agent.call(context(app), 'knowledge.read', {'result_id': rid()})
    assert error(result) == ('tool_result_too_large', None) and result['structuredContent']['tool'] == 'knowledge.read'
    assert len(encoded(result)) < 1024


def test_e14_e67_knowledge_search_repeats_its_saved_result_after_restart(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    agent = tools(app)
    db = fixture.db
    for limit in (1, 20):
        result = agent.call(context(app), 'knowledge.search', {'request_id': rid(), 'text': 'skincare', 'limit': limit})
        assert result['isError'] is False and result['structuredContent']['receipt']['status'] == 'read'
    first = agent.call(context(app), 'knowledge.search', {'request_id': R, 'text': 'skincare', 'limit': 1})['structuredContent']['receipt']
    assert app.queries.read(first['result_id'], app.worker)['members']
    restarted = restart(app, fixture)
    again = tools(restarted).call(context(restarted), 'knowledge.search', {'request_id': R, 'text': 'skincare', 'limit': 1})
    assert again['structuredContent']['receipt'] == first
    empty = 'e0000000-0000-4000-8000-000000000002'
    nothing = tools(restarted).call(context(restarted), 'knowledge.search', {'request_id': empty, 'text': 'zzzz-unmatched'})['structuredContent']['receipt']
    assert app.queries.read(nothing['result_id'], app.worker)['members'] == []
    assert tools(restarted).call(context(restarted), 'knowledge.search', {'request_id': empty, 'text': 'zzzz-unmatched'})['structuredContent']['receipt'] == nothing
    before = snapshot(db)
    changed = tools(restarted).call(context(restarted), 'knowledge.search', {'request_id': R, 'text': 'other', 'limit': 1})
    assert error(changed) == ('conflict', 'knowledge_query_request_conflict') and snapshot(db) == before
    read = tools(restarted).call(context(restarted), 'knowledge.read', {'result_id': first['result_id']})
    assert read['isError'] is False and read['structuredContent']['data']['result_id'] == first['result_id']


def _recommend(agent, app, campaign, request_id=R, **changes):
    return agent.call(context(app), 'campaign.recommend', {'request_id': request_id, 'campaign_id': campaign['campaign_id'],
                                                           'brief_id': campaign['brief_id'], 'expected_brief_version': 1,
                                                           'expected_shortlist_version': 0, **changes})


@pytest.mark.parametrize('fails_again', [False, True])
def test_e68_recommend_replay_records_a_missing_admission_once(stack, tmp_path, fails_again):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    campaign = start(Api(app), fixture.brief())

    def lost(*args, **kwargs):
        raise OSError('simulated admission failure after the shortlist commit')
    app.tasks.submit_campaign_discovery = lost
    first = _recommend(tools(app), app, campaign)
    receipt = first['structuredContent']['receipt']
    assert first['isError'] is False and receipt['status'] == 'generated' and receipt['disposition']['status'] == 'not_recorded', first
    restarted = restart(app, fixture)
    if fails_again:
        restarted.tasks.submit_campaign_discovery = lost
        restarted.recommendations.tasks = restarted.tasks
    retry = _recommend(tools(restarted), restarted, campaign)['structuredContent']['receipt']
    assert retry['status'] == 'duplicate' and retry['shortlist_id'] == receipt['shortlist_id']
    if fails_again:
        assert retry['disposition']['status'] == 'not_recorded' and counts(fixture.db)['tasks'] == 0
        return
    assert retry['disposition']['status'] == 'submitted' and retry['disposition']['task_id']
    assert counts(fixture.db)['shortlists'] == 1 and counts(fixture.db)['tasks'] == 1
    second = _recommend(tools(restarted), restarted, campaign)['structuredContent']['receipt']
    assert second == retry and counts(fixture.db)['tasks'] == 1


def test_e69_e61_recommend_identity_binds_its_campaign_and_never_regenerates(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    client = Api(app)
    first, second = start(client, fixture.brief()), start(client, fixture.brief())
    receipt = _recommend(tools(app), app, first)['structuredContent']['receipt']
    assert receipt['status'] == 'generated' and receipt['disposition']['status'] == 'submitted'
    before = snapshot(fixture.db)
    for current in (app, restart(app, fixture)):
        assert error(_recommend(tools(current), current, second)) == ('conflict', 'tool_request_conflict')
    assert snapshot(fixture.db) == before
    for key in ('regenerate', 'event_id', 'offer'):
        assert error(_recommend(tools(app), app, first, rid(), **{key: True}))[0] == 'invalid_tool_arguments'
    assert snapshot(fixture.db) == before


def test_e61_campaign_regenerate_is_human_only_even_with_a_completed_offer(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    offer = completed_offer(app, fixture, Api(app))
    before = counts(fixture.db)
    result = tools(app).call(context(app), 'campaign.regenerate', {'event_id': offer['event_id']})
    assert error(result) == ('human_action_required', None) and counts(fixture.db) == before
