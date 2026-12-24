"""The S14 internal agent tools: an in-process adapter with MCP-shaped descriptors and results (S14-Q1, AC10-AC13).

``AgentTools.describe()`` lists the descriptors of ``TOOLS``; ``AgentTools.call(context,
name, arguments)`` returns one tool result and never raises. Trusted host code builds the
``ToolContext``: the agent actor, the human requester, the workspace, a correlation ID and the
exact scope that the requester entered. No ``/api/v1`` route serves a tool.

Check order of ``call``: the name bound (a string of at most 128 characters, else
``tool_not_found`` with no name in the result), ``HUMAN_ONLY`` (``human_action_required``),
``TOOLS`` (else ``tool_not_found``), then every argument against the closed input schema. Each
tool then calls one public owner with the context actor. The adapter holds no SQL and stores
no tool result. Every owner code maps by ``tool_error``; every other exception is
``unavailable`` with reason null. A result above 1,048,576 encoded bytes is
``tool_result_too_large`` (S14-Q6).
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from smi_campaigns import CampaignStore
from smi_costs import UsageAccounting
from smi_campaigns import reads as campaign_reads
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_knowledge import KnowledgeQueries, QueryScope
from smi_knowledge.graph import KnowledgeGraph
from smi_tasks import AcquisitionTasks, CampaignRecommendations
from smi_tasks.assistant import AssistantEnrichment

from ..api.contracts import encoded
from ..research_reads import scope_review
from ..spending_reads import marked

TOOLS = ('knowledge.search', 'knowledge.read', 'campaign.recommend', 'enrichment.propose', 'enrichment.submit', 'proposal.read',
         'task.status', 'task.events', 'graph.read', 'cost.allowance')
HUMAN_ONLY = ('proposal.approve', 'campaign.regenerate')
TOOL_ERRORS = ('tool_not_found', 'human_action_required', 'invalid_tool_arguments', 'agent_scope_not_human_supplied', 'not_found',
               'conflict', 'refused', 'tool_result_too_large', 'unavailable')
MAX_NAME = 128
MAX_RESULT_BYTES = 1_048_576
MAX_CURSOR = 2_147_483_647
MAX_COUNT = 9_007_199_254_740_991
SCOPE_KEYS = ('intent', 'subject_ids', 'search_query', 'published_from', 'published_before')
_REASON = re.compile(r'[a-z][a-z0-9_]{0,79}')
_CONFLICTS = frozenset({'proposal_approval_required', 'proposal_input_changed', 'proposal_already_approved'})

_UUID = {'type': 'string', 'format': 'uuid'}
_TEXT = {'type': 'string', 'maxLength': 1000}
_STRINGS = {'type': 'array', 'items': {'type': 'string', 'maxLength': 500}, 'maxItems': 30}


def _schema(required: dict[str, dict], optional: dict[str, dict] | None = None) -> dict:
    return {'type': 'object', 'properties': {**required, **(optional or {})}, 'required': list(required), 'additionalProperties': False}


SCHEMAS = {
    'knowledge.search': _schema({'request_id': _UUID, 'text': _TEXT},
                                {'limit': {'type': 'integer', 'minimum': 1, 'maximum': 20},
                                 'max_age_seconds': {'type': 'integer', 'minimum': 0, 'maximum': MAX_COUNT}}),
    'knowledge.read': _schema({'result_id': _UUID}),
    'campaign.recommend': _schema({'request_id': _UUID, 'campaign_id': _UUID, 'brief_id': _UUID,
                                   'expected_brief_version': {'type': 'integer', 'minimum': 1, 'maximum': MAX_COUNT},
                                   'expected_shortlist_version': {'type': 'integer', 'minimum': 0, 'maximum': MAX_COUNT}}),
    'enrichment.propose': _schema({'request_id': _UUID, 'answer_id': _UUID, 'intent': {'type': 'string', 'enum': ['refresh', 'fill', 'expansion']},
                                   'subject_ids': _STRINGS, 'search_query': {'type': 'string', 'maxLength': 500},
                                   'published_from': {'type': 'string', 'maxLength': 100}, 'published_before': {'type': 'string', 'maxLength': 100}}),
    'enrichment.submit': _schema({'request_id': _UUID, 'proposal_id': _UUID, 'approval_id': _UUID,
                                  'scope_digest': {'type': 'string', 'maxLength': 64}}),
    'proposal.read': _schema({'proposal_id': _UUID}),
    'task.status': _schema({'task_id': _UUID}),
    'task.events': _schema({'task_id': _UUID}, {'after': {'type': 'integer', 'minimum': 0, 'maximum': MAX_CURSOR},
                                                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100}}),
    'graph.read': _schema({'search_id': _UUID}, {'entity_id': {'type': 'string', 'maxLength': 500}}),
    'cost.allowance': _schema({'scope_id': {'type': 'string', 'minLength': 1, 'maxLength': 200}}),
}
DESCRIPTIONS = {
    'knowledge.search': 'Search published knowledge with explicit text and a limit; saves one read-only query result for this request ID.',
    'knowledge.read': 'Reopen one saved knowledge query result under the current display policy.',
    'campaign.recommend': 'Generate one deterministic shortlist revision for the current brief and admit its coverage need once. '
                          'It never regenerates and never ranks.',
    'enrichment.propose': 'Save an enrichment proposal for review with the exact scope that the human requester entered. '
                          'It saves a proposal only and grants no approval; a human must approve it.',
    'enrichment.submit': 'Submit one task from a proposal that has a saved human approval. It needs a saved human approval '
                         'and never approves.',
    'proposal.read': 'Read the exact scope, limits, approval and task status of one proposal.',
    'task.status': 'Read the status of one acquisition task.',
    'task.events': 'Read the retained progress events of one acquisition task after a sequence number.',
    'graph.read': 'Reopen one saved knowledge graph search, optionally for one entity.',
    'cost.allowance': 'Read the allowance of one stored cost scope: actual, outstanding and available amounts, the block and its limits. '
                      'It records no usage, evidence or setting.',
}


@dataclass(frozen=True)
class ToolContext:
    """The trusted context of one tool call; only host code builds it (S14-Q2).

    ``agent`` is an automation actor; ``requester`` is the human who supplied ``supplied_scope``
    (the exact scope keys that the human entered), or None. Raises ``ValueError`` for another shape.
    """

    agent: ActorContext
    requester: ActorContext | None
    workspace_id: str
    correlation_id: str
    supplied_scope: Mapping[str, Any] | None = None

    def __post_init__(self):
        if (self.agent.kind != 'automation' or self.agent.workspace_id != self.workspace_id
                or self.requester is not None and (self.requester.kind != 'human' or self.requester.workspace_id != self.workspace_id)
                or str(uuid.UUID(self.correlation_id)) != self.correlation_id):
            raise ValueError('invalid tool context')


class ToolFault(Exception):
    """One tool error: a code of ``TOOL_ERRORS`` and an owner reason or null."""

    def __init__(self, code: str, reason: str | None = None):
        super().__init__(code)
        self.code, self.reason = code, reason


def tool_error(code: str) -> ToolFault:
    """Map one owner code by the first rule that applies (AC13); the reason is the owner code when it is well formed."""
    reason = code if isinstance(code, str) and _REASON.fullmatch(code) else None
    if not isinstance(code, str):
        return ToolFault('unavailable')
    if code.endswith('_not_found'):
        return ToolFault('not_found', reason)
    if code.endswith('_conflict') or code in _CONFLICTS:
        return ToolFault('conflict', reason)
    if code.endswith(('_required', '_disabled', '_unavailable', '_excluded')):
        return ToolFault('refused', reason)
    if code.startswith('invalid_'):
        return ToolFault('invalid_tool_arguments', reason)
    return ToolFault('unavailable', reason)


def _storable(value: str) -> bool:
    try:
        value.encode()
    except UnicodeEncodeError:
        return False
    return '\x00' not in value


def _fits(schema: dict, value: Any) -> bool:
    """Whether ``value`` matches one property schema of the closed subset that ``SCHEMAS`` uses; walks no nesting it does not declare."""
    kind = schema['type']
    if kind == 'string':
        if (not isinstance(value, str) or not schema.get('minLength', 0) <= len(value) <= schema.get('maxLength', 1000)
                or not _storable(value)):
            return False
        if 'enum' in schema and value not in schema['enum']:
            return False
        if schema.get('format') == 'uuid':
            try:
                return str(uuid.UUID(value)) == value
            except ValueError:
                return False
        return True
    if kind == 'integer':
        return type(value) is int and schema['minimum'] <= value <= schema['maximum']
    if kind == 'array':
        return isinstance(value, list) and len(value) <= schema['maxItems'] and all(_fits(schema['items'], item) for item in value)
    return False


def check_arguments(name: str, arguments: Any) -> dict:
    """The arguments of ``name`` when they match its closed schema, else ``invalid_tool_arguments``."""
    schema = SCHEMAS[name]
    if (not isinstance(arguments, dict) or not all(isinstance(key, str) for key in arguments)
            or not set(schema['required']) <= set(arguments) <= set(schema['properties'])
            or not all(_fits(schema['properties'][key], value) for key, value in arguments.items())):
        raise ToolFault('invalid_tool_arguments')
    return arguments


class AgentTools:
    """The tool adapter over the public owners that trusted host code composes."""

    def __init__(self, tasks: AcquisitionTasks, enrichment: AssistantEnrichment, queries: KnowledgeQueries, graph: KnowledgeGraph,
                 campaigns: CampaignStore, recommendations: CampaignRecommendations, *, costs: UsageAccounting | None = None):
        self.tasks, self.enrichment, self.queries, self.graph = tasks, enrichment, queries, graph
        self.campaigns, self.recommendations, self.costs = campaigns, recommendations, costs
        self._tools: dict[str, Callable[[ToolContext, dict], dict]] = {
            'knowledge.search': self._search, 'knowledge.read': self._read, 'campaign.recommend': self._recommend,
            'enrichment.propose': self._propose, 'enrichment.submit': self._submit, 'proposal.read': self._proposal,
            'task.status': self._status, 'task.events': self._events, 'graph.read': self._graph, 'cost.allowance': self._allowance}

    @staticmethod
    def describe() -> list[dict]:
        """The descriptors of ``TOOLS``: ``name``, ``description`` and the JSON Schema ``inputSchema``."""
        return [{'name': name, 'description': DESCRIPTIONS[name], 'inputSchema': SCHEMAS[name]} for name in TOOLS]

    def call(self, context: ToolContext, name: Any, arguments: Any) -> dict:
        """Run one tool and return its result; no exception leaves this method."""
        known = isinstance(name, str) and len(name) <= MAX_NAME and (name in TOOLS or name in HUMAN_ONLY)
        tool = name if known else None
        correlation = context.correlation_id if isinstance(context, ToolContext) else None
        try:
            if not isinstance(context, ToolContext):
                raise ToolFault('unavailable')
            if tool is None:
                raise ToolFault('tool_not_found')
            if tool in HUMAN_ONLY:
                raise ToolFault('human_action_required')
            content = self._tools[tool](context, check_arguments(tool, arguments))
            result = {'isError': False, 'structuredContent': {'tool': tool, 'correlation_id': correlation, **content}}
            if len(encoded(result)) > MAX_RESULT_BYTES:
                raise ToolFault('tool_result_too_large')
            return result
        except ToolFault as fault:
            return _failure(tool, correlation, fault.code, fault.reason)
        except EvidenceError as error:
            mapped = tool_error(error.code)
            return _failure(tool, correlation, mapped.code, mapped.reason)
        except Exception:
            return _failure(tool, correlation, 'unavailable', None)

    # Reads.

    def _read(self, context: ToolContext, arguments: dict) -> dict:
        return {'data': self.queries.read(arguments['result_id'], context.agent, purpose='display', include_synthetic=False)}

    def _graph(self, context: ToolContext, arguments: dict) -> dict:
        return {'data': self.graph.read(arguments['search_id'], context.agent, entity_id=arguments.get('entity_id'), include_synthetic=False)}

    def _status(self, context: ToolContext, arguments: dict) -> dict:
        return {'data': self.tasks.status(arguments['task_id'], context.agent)}

    def _events(self, context: ToolContext, arguments: dict) -> dict:
        return {'data': self.tasks.events(arguments['task_id'], context.agent, after_sequence=arguments.get('after', 0),
                                          limit=arguments.get('limit', 50))}

    def _allowance(self, context: ToolContext, arguments: dict) -> dict:
        """The S1 allowance view of one stored scope (S26 AC19); an unreadable value is the S1 marker in a success result."""
        if self.costs is None:
            raise ToolFault('unavailable')
        return {'data': marked(self.costs.allowance_view(arguments['scope_id'], context.agent))}

    def _synthetic(self, proposal_id: str, actor: ActorContext) -> None:
        """Refuse a proposal of a journey saved with ``include_synthetic`` true (S14-G4)."""
        journey = self.enrichment.find_journey(proposal_id, actor)
        if journey is not None and journey['include_synthetic']:
            raise EvidenceError('synthetic_evidence_excluded')

    def _proposal(self, context: ToolContext, arguments: dict) -> dict:
        self._synthetic(arguments['proposal_id'], context.agent)
        data, _ = scope_review(self.tasks, self.enrichment, arguments['proposal_id'], context.agent)
        return {'data': data}

    # Commands. The owner request identity is ``tool:<tool name>:<request_id>``.

    def _search(self, context: ToolContext, arguments: dict) -> dict:
        scope = QueryScope(text=arguments['text'], limit=arguments.get('limit', 20), max_age_seconds=arguments.get('max_age_seconds'))
        result = self.queries.search(scope, context.agent, request_id='tool:knowledge.search:' + arguments['request_id'],
                                     purpose='display', include_synthetic=False)
        return {'receipt': {'result_id': result['result_id'], 'status': 'read'}}

    def _recommend(self, context: ToolContext, arguments: dict) -> dict:
        identity = 'tool:campaign.recommend:' + arguments['request_id']
        held = {campaign for _, campaign in campaign_reads.request_records(self.campaigns, identity)}
        if held - {arguments['campaign_id']}:
            raise ToolFault('conflict', 'tool_request_conflict')
        try:
            result = self.recommendations.recommend_with_disposition(
                arguments['campaign_id'], arguments['brief_id'], context.agent, ranked=False, request_id=identity,
                expected_brief_version=arguments['expected_brief_version'], expected_shortlist_version=arguments['expected_shortlist_version'],
                include_synthetic=False, unique_in_workspace=True)
        except EvidenceError as error:
            # The owner refuses under its lock an identity that a revision of another campaign holds (a concurrent call saved it
            # after the preflight). When this campaign holds no revision of the identity, the refusal is that case.
            if (error.code == 'shortlist_request_conflict'
                    and 'shortlist' not in campaign_reads.recorded_requests(self.campaigns, arguments['campaign_id'], identity)):
                raise ToolFault('conflict', 'tool_request_conflict') from None
            raise
        saved, disposition = result['saved'], result['disposition']
        shortlist_id = saved.get('shortlist_id')
        if result['replay'] and shortlist_id and disposition and disposition['status'] == 'not_recorded':
            try:
                disposition = self.recommendations.admit(shortlist_id, context.agent)
            except Exception:
                disposition = {'status': 'not_recorded', 'reason': None, 'task_id': None}
        return {'receipt': {'shortlist_id': shortlist_id, 'version': saved.get('version'),
                            'status': 'duplicate' if result['replay'] else saved['status'], 'disposition': disposition}}

    def _propose(self, context: ToolContext, arguments: dict) -> dict:
        supplied = context.supplied_scope
        if context.requester is None or supplied is None or any(
                key not in supplied or _scope_value(arguments[key]) != _scope_value(supplied[key]) for key in SCOPE_KEYS):
            raise ToolFault('agent_scope_not_human_supplied')
        journey = self.enrichment.propose(
            arguments['answer_id'], context.requester, request_id='tool:enrichment.propose:' + arguments['request_id'],
            intent=arguments['intent'], subject_ids=tuple(arguments['subject_ids']), search_query=arguments['search_query'],
            published_from=arguments['published_from'], published_before=arguments['published_before'], include_synthetic=False)
        proposal = journey['proposal']
        return {'receipt': {'journey_id': journey['journey_id'], 'proposal_id': proposal['proposal_id'] if proposal else None,
                            'scope_digest': proposal['scope_digest'] if proposal else None, 'status': journey['status']}}

    def _submit(self, context: ToolContext, arguments: dict) -> dict:
        self._synthetic(arguments['proposal_id'], context.agent)
        task = self.tasks.submit_approved(arguments['proposal_id'], context.agent, approval_id=arguments['approval_id'],
                                          scope_digest=arguments['scope_digest'], request_id='tool:enrichment.submit:' + arguments['request_id'])
        return {'receipt': {'task_id': task['task_id'], 'status': task['status']}}


def _scope_value(value: Any) -> Any:
    """A scope value for exact comparison: a list and a tuple of the same strings in the same order are equal; nothing is normalized."""
    return tuple(value) if isinstance(value, (list, tuple)) else value


def _failure(tool: str | None, correlation: str | None, code: str, reason: str | None) -> dict:
    return {'isError': True, 'structuredContent': {'tool': tool, 'correlation_id': correlation, 'error': {'code': code, 'reason': reason}}}
