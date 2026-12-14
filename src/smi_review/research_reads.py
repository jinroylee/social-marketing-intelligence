"""The S14 scope review reads AR1-AR5 and commands AC1-AC3 under ``/api/v1`` (S14 AC2-AC7).

Every route registers through ``decisions.reply`` (a read with its ``ReplyShape``, a command
behind the admission check), so ``Route.reasons`` is set and the S12 reply budget fits every
read. Parsers check each path ID, query key and body value before an owner call. Executors
call only public owners: ``AcquisitionTasks`` (proposal page, scope review, approval,
submission, task status) and ``AssistantEnrichment`` (journeys). Owner codes map through
``a1_fault`` to a fixed error with a reason of ``A1_REASONS`` or null.

AR1-AR4 are source-free: a proposal holds human-entered scope, route configuration,
limits and IDs. AR5 holds the governed answer evidence of a journey proposal and composes
the ingestion and knowledge validity ports (S10). A command body is exactly ``request_id``
(a canonical lowercase UUID) and ``payload``; the owner request identity is
``a1:<command>:<request_id>``. No command executes the worker.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from typing import Any

import psycopg

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgeQueries
from smi_tasks import AcquisitionTasks, EnrichmentProposal
from smi_tasks import proposals as task_proposals
from smi_tasks.assistant import AssistantEnrichment

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead, compose_governed, owner_metadata_valid, utc
from .api.router import Route
from .decisions import reply
from .decisions.commands import canonical_uuid
from .decisions.faults import invalid, unavailable
from .decisions.text import cut

NOT_FOUND_REASONS = ('enrichment_proposal_not_found', 'assistant_enrichment_not_found', 'knowledge_answer_not_found')
CONFLICT_REASONS = ('proposal_scope_conflict', 'proposal_request_conflict', 'approval_request_conflict', 'proposal_already_approved',
                    'assistant_enrichment_request_conflict', 'task_request_conflict', 'proposal_input_changed',
                    'proposal_approval_required', 'assistant_knowledge_gap_required')
RESUME_REASONS = ('assistant_proposal_not_saved',)
INVALID_REASONS = ('invalid_enrichment_proposal', 'invalid_keyword_discovery_scope', 'synthetic_evidence_excluded',
                   'approval_confirmation_required', 'invalid_proposal_cursor')
CONFIGURATION_REASONS = ('proposal_human_approval_required', 'answer_requester_required', 'human_action_required',
                         'live_discovery_disabled', 'offline_task_route_unconfigured', 'assistant_keyword_discovery_unavailable',
                         'invalid_offline_route')
# The closed reason list of every scope review error; the client map of research.mjs has one entry for each.
A1_REASONS = (*NOT_FOUND_REASONS, *CONFLICT_REASONS, *RESUME_REASONS, *INVALID_REASONS, *CONFIGURATION_REASONS)

FIXTURE_ROUTE = 'fixture-json'
# The installed route codes, as closed display codes; a capability consumer imports no adapter module (S08 AC12).
# tests/test_research_reply_budget.py checks that they equal the adapter route constants.
KEYWORD_ROUTE = 'offline-keyword-json'
LIVE_ROUTE = 'brightdata-tiktok-keyword'
SPENDING_BASIS = {FIXTURE_ROUTE: 'no_external_spend', KEYWORD_ROUTE: 'no_external_spend', LIVE_ROUTE: 'metered_unknown_final_charge'}
SPENDING_BASES = ('no_external_spend', 'metered_unknown_final_charge', 'unknown')
UNCERTAINTY = ('market_coverage_unknown', 'capture_time_unknown', 'final_charge_unknown', 'route_cannot_supply_absent_field',
               'supplied_reference_no_query_discovery')
_ROUTE_UNCERTAINTY = {FIXTURE_ROUTE: ('market_coverage_unknown', 'supplied_reference_no_query_discovery'),
                      KEYWORD_ROUTE: ('market_coverage_unknown', 'route_cannot_supply_absent_field'),
                      LIVE_ROUTE: ('market_coverage_unknown', 'capture_time_unknown', 'final_charge_unknown', 'route_cannot_supply_absent_field')}
ALLOWED_ACTIONS = ('approve', 'submit')
KINDS = ('journey', 'supplied')
UNREADABLE = task_proposals.A1_VALUE_UNREADABLE
PURPOSE_CUT, TEXT_CUT = 1_000, 2_000
PAGE_DEFAULT, JOURNEY_DEFAULT = 25, 100
LATER_QUESTION_HREF = '/knowledge/questions'
AC1_KEYS = frozenset({'intent', 'subject_ids', 'search_query', 'published_from', 'published_before'})
_LIMIT = re.compile(r'[1-9][0-9]{0,2}')
_BOOLEAN = {'true': True, 'false': False}
_LONGEST_ID = str(uuid.UUID(int=0))

AR1_SHAPE = reply.ReplyShape(UNREADABLE, 'proposals', UNREADABLE, lambda query, items, held: items[held - 1]['proposal_id'], _LONGEST_ID)
AR2_SHAPE = reply.ReplyShape(UNREADABLE, lists=(reply.CappedList(('references',), frozenset(), 'reference_count', 'references_truncated'),))
AR3_SHAPE = reply.ReplyShape(UNREADABLE, lists=(reply.CappedList(('journeys',), frozenset({'journey_id'}), 'journey_count', 'journeys_truncated'),))
AR4_SHAPE = reply.ReplyShape(UNREADABLE)
AR5_SHAPE = reply.ReplyShape(UNREADABLE, lists=(reply.CappedList(('findings',), frozenset({'support_id'}), 'finding_count', 'findings_truncated'),))
SHAPES = {'proposals': AR1_SHAPE, 'proposal': AR2_SHAPE, 'enrichments': AR3_SHAPE, 'journey': AR4_SHAPE, 'evidence': AR5_SHAPE}


def a1_fault(error: EvidenceError) -> ApiFault:
    """Map one owner code: the listed codes first, then the ``not_found`` and ``invalid_`` prefixes, else 503 ``unavailable``."""
    code = error.code
    if code in NOT_FOUND_REASONS:
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': code})
    if code in CONFLICT_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': code})
    if code in RESUME_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_EXACT_LOCAL_RESUME, detail={'reason': code})
    if code in INVALID_REASONS:
        return invalid(code)
    if code in CONFIGURATION_REASONS:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail={'reason': code})
    if code.endswith('not_found'):
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': None})
    if code.startswith('invalid_'):
        return invalid()
    return unavailable()


def call(operation: Callable[..., Any], *args, **options) -> Any:
    """Run one owner operation; an owner code maps by ``a1_fault``, a database or file error is 503 with reason null."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise a1_fault(error) from None
    except (psycopg.Error, OSError):
        raise unavailable() from None


def _query(document: dict, keys: set[str]) -> dict[str, str]:
    if set(document) - keys or any(len(values) != 1 for values in document.values()):
        raise invalid()
    return {key: values[0] for key, values in document.items()}


def _limit(raw: str | None, default: int) -> int:
    if raw is None:
        return default
    if not _LIMIT.fullmatch(raw) or int(raw) > 100:
        raise invalid()
    return int(raw)


def spending_basis(route: Any) -> str:
    return SPENDING_BASIS.get(route, 'unknown') if isinstance(route, str) else 'unknown'


def uncertainty(route: Any) -> list[str]:
    return list(_ROUTE_UNCERTAINTY.get(route, ('market_coverage_unknown',)) if isinstance(route, str) else ('market_coverage_unknown',))


def _approver(tasks: AcquisitionTasks, actor: ActorContext) -> bool:
    try:
        tasks.authority.require_approver(actor)
    except EvidenceError:
        return False
    return True


def scope_review(tasks: AcquisitionTasks, enrichment: AssistantEnrichment, proposal_id: str, actor: ActorContext) -> tuple[dict, dict | None]:
    """The AR2 ``data`` of one proposal for ``actor`` and its journey (or None); also the projection of the ``proposal.read`` tool.

    Raises ``EvidenceError`` (``enrichment_proposal_not_found``, a task status code) for the caller to map.
    """
    view = tasks.proposal_view(proposal_id, actor)
    journey = enrichment.find_journey(view['proposal_id'], actor)
    approval = view['approval']
    task_id = approval['task_id'] if approval else None
    task = {'task_id': task_id, 'status': tasks.status(task_id, actor)['status']} if task_id else None
    actions: list[str] = []
    requester = journey is None or (actor.kind == 'human' and journey['requester_id'] == actor.actor_id)
    if view['intact'] and requester:
        if approval is None and _approver(tasks, actor):
            actions.append('approve')
        elif approval is not None and task_id is None:
            actions.append('submit')
    references = view.get('references', view.get('scope'))
    data = {'proposal_id': view['proposal_id'], 'workspace_id': view['workspace_id'], 'kind': 'journey' if journey else 'supplied',
            'journey_id': journey['journey_id'] if journey else None, 'answer_id': journey['answer_id'] if journey else None,
            'created_at': view['created_at'], 'proposer': view['proposer'], 'purpose': _cut(view.get('purpose', view.get('scope')), PURPOSE_CUT)}
    for key in ('intent', 'subject_ids', 'search_query', 'search_queries', 'published_from', 'published_before', 'route', 'route_version'):
        data[key] = view.get(key, view.get('scope'))
    data.update({
        'scope_version': view['scope_version'], 'scope_digest': view['scope_digest'], 'limits': view['limits'],
        'spending_basis': spending_basis(data['route']), 'uncertainty': uncertainty(data['route']),
        'approval': {key: approval[key] for key in ('approval_id', 'approver', 'approved_at')} if approval else None,
        'task': task, 'allowed_actions': actions,
        'references': [_cut(item, TEXT_CUT) for item in references] if isinstance(references, list) else references,
        'reference_count': view.get('reference_count'),
        'references_truncated': isinstance(references, list) and view['reference_count'] > len(references)})
    for key in ('profile_supplement', 'supplementation_policy', 'selection_policy', 'discovery_policy', 'capability'):
        data[key] = view.get(key, view.get('scope'))
    return data, journey


def _pending(body: Any) -> Any:
    """The saved scope of a journey whose proposal is not saved; a stored value of a wrong type reads as unreadable.

    The journey owner decodes the body with ``smi_tasks.proposals.loads``, so an oversized or non-finite number or
    a refused nesting is the ``DAMAGED`` marker (no string, no list of strings) and the scope reads as unreadable.
    """
    if not isinstance(body, dict):
        return task_proposals.unreadable()
    forms = {'purpose': str, 'intent': str, 'subject_ids': list, 'search_queries': list, 'published_from': str, 'published_before': str}
    pending: dict[str, Any] = {}
    for key, kind in forms.items():
        value = body.get(key)
        if value is None:
            pending[key] = None
        elif type(value) is not kind or kind is list and not all(isinstance(item, str) for item in value):
            return task_proposals.unreadable()
        else:
            pending[key] = value
    return cut(pending, TEXT_CUT)


def _cut(value: Any, limit: int) -> Any:
    """A human text value cut at ``limit`` code points; another value unchanged."""
    return value[:limit] if isinstance(value, str) else value


def _strings(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _body(document: dict, payload_keys: frozenset[str], optional: frozenset[str] = frozenset()) -> tuple[str, dict]:
    """The S14 command body: exactly ``request_id`` and ``payload``; the payload holds ``payload_keys`` and may hold ``optional``."""
    if set(document) != {'request_id', 'payload'} or not isinstance(document['payload'], dict):
        raise invalid()
    payload = document['payload']
    if not payload_keys <= set(payload) <= payload_keys | optional:
        raise invalid()
    return canonical_uuid(document['request_id']), payload


def enrichment_command(document: dict, captures: dict) -> dict:
    """AC1: the five scope keys and optional ``include_synthetic``; the exact owner bounds apply before any owner call."""
    answer_id = canonical_uuid(captures['answer_id'])
    request_id, payload = _body(document, AC1_KEYS, frozenset({'include_synthetic'}))
    synthetic = payload.get('include_synthetic', False)
    if (type(synthetic) is not bool or not isinstance(payload['intent'], str) or not _strings(payload['subject_ids'])
            or not all(isinstance(payload[key], str) for key in ('search_query', 'published_from', 'published_before'))):
        raise invalid()
    scope = {'intent': payload['intent'], 'subject_ids': tuple(payload['subject_ids']), 'search_query': payload['search_query'],
             'published_from': payload['published_from'], 'published_before': payload['published_before']}
    try:
        # The owner purpose is a fixed gap template; any valid purpose checks the human scope the same way.
        EnrichmentProposal('scope check', scope['intent'], scope['subject_ids'], (scope['search_query'],),
                           scope['published_from'], scope['published_before']).validate()
    except EvidenceError as error:
        raise a1_fault(error) from None
    return {'answer_id': answer_id, 'request_id': request_id, 'include_synthetic': synthetic, 'scope': scope}


def approval_command(document: dict, captures: dict) -> dict:
    """AC2: payload exactly ``scope_digest`` and ``confirmed`` (``true``)."""
    proposal_id = canonical_uuid(captures['proposal_id'])
    request_id, payload = _body(document, frozenset({'scope_digest', 'confirmed'}))
    if not isinstance(payload['scope_digest'], str) or type(payload['confirmed']) is not bool:
        raise invalid()
    if payload['confirmed'] is not True:
        raise invalid('approval_confirmation_required')
    return {'proposal_id': proposal_id, 'request_id': request_id, 'scope_digest': payload['scope_digest']}


def submission_command(document: dict, captures: dict) -> dict:
    """AC3: payload exactly ``scope_digest`` and ``approval_id`` (a canonical UUID)."""
    proposal_id = canonical_uuid(captures['proposal_id'])
    request_id, payload = _body(document, frozenset({'scope_digest', 'approval_id'}))
    if not isinstance(payload['scope_digest'], str):
        raise invalid()
    return {'proposal_id': proposal_id, 'request_id': request_id, 'scope_digest': payload['scope_digest'],
            'approval_id': canonical_uuid(payload['approval_id'])}


def receipt(status: str, *, proposal_id=None, scope_digest=None, approval_id=None, task_id=None, journey_id=None) -> ApiRead:
    """The S14 receipt: IDs, the digest and the status only."""
    data = {'status': status, 'proposal_id': proposal_id, 'scope_digest': scope_digest, 'approval_id': approval_id,
            'task_id': task_id, 'journey_id': journey_id}
    return ApiRead(data, receipt=data)


class ResearchReads:
    """The AR1-AR5 and AC1-AC3 executors for the actor that ``reviewer`` gives at request time."""

    def __init__(self, tasks: AcquisitionTasks, enrichment: AssistantEnrichment, reviewer: Callable[[], ActorContext]):
        self.tasks, self.enrichment, self.reviewer = tasks, enrichment, reviewer

    # Reads.

    def proposals(self, context, query: dict) -> ApiRead:
        page = call(self.tasks.proposal_page, self.reviewer(), after=query['cursor'], limit=query['limit'])
        return ApiRead({'proposals': [cut(item, PURPOSE_CUT) for item in page['proposals']], 'next_cursor': page['next_cursor']})

    def proposal(self, context, proposal_id: str) -> ApiRead:
        data, _ = call(scope_review, self.tasks, self.enrichment, proposal_id, self.reviewer())
        return ApiRead(data, tuple(data['allowed_actions']))

    def enrichments(self, context, query: dict) -> ApiRead:
        found = call(self.enrichment.context, query['answer_id'], self.reviewer(), include_synthetic=query['synthetic'], limit=query['limit'])
        journeys = [{'journey_id': j['journey_id'], 'proposal_id': j['proposal']['proposal_id'] if j['proposal'] else None,
                     'scope_digest': j['proposal']['scope_digest'] if j['proposal'] else None, 'created_at': j['created_at'],
                     'approved': bool(j['proposal'] and j['proposal']['approval']),
                     'task_id': j['proposal']['approval']['task_id'] if j['proposal'] and j['proposal']['approval'] else None}
                    for j in found['journeys']]
        return ApiRead({'answer_id': query['answer_id'], 'gap': found['gap'], 'journeys': journeys,
                        'journey_count': found['journey_count'], 'journeys_truncated': found['journey_count'] > len(journeys)})

    def journey(self, context, journey_id: str) -> ApiRead:
        actor = self.reviewer()
        found = call(self.enrichment.read, journey_id, actor)
        task_id = found['task']['task_id'] if found['task'] else None
        task = {'task_id': task_id, 'status': call(self.tasks.status, task_id, actor)['status']} if task_id else None
        completion = found['completion']
        answer_id = found['answer']['answer_id']
        return ApiRead({
            'journey_id': found['journey_id'], 'answer_id': answer_id, 'gap': found['gap'], 'include_synthetic': found['include_synthetic'],
            'proposal_id': found['proposal']['proposal_id'] if found['proposal'] else None,
            'pending_scope': _pending(found['pending_scope']) if found['proposal'] is None else None, 'task': task,
            'completion': {'event_id': completion['event_id'], 'outcome': completion['outcome'],
                           'published_count': completion['coverage'].get('published_members', 0),
                           'failure_code': completion['failure']['code'] if completion['failure'] else None,
                           'available_count': completion['current_coverage']['available_members']} if completion else None,
            'later_question_href': LATER_QUESTION_HREF, 'answer_href': f'/knowledge/answers/{answer_id}'})

    def evidence(self, context, proposal_id: str) -> ApiRead:
        """AR5: governed answer evidence of a journey proposal; source-free ``not_applicable`` for a supplied proposal."""
        actor = self.reviewer()
        view = call(self.tasks.proposal_view, proposal_id, actor)
        journey = call(self.enrichment.find_journey, view['proposal_id'], actor)
        if journey is None:
            return ApiRead({'state': 'not_applicable'})
        answer = call(self.enrichment.read, journey['journey_id'], actor)['answer']
        metadata = {'selection': {'kind': 'scope_review', 'proposal_id': proposal_id}}
        findings = answer['findings']
        derivations = {m['observation_id']: m['derivation_id'] for m in answer['knowledge_query']['members']}
        pairs = list(dict.fromkeys((f['observation_id'], derivations[f['observation_id']]) for f in findings
                                   if f['observation_id'] in derivations))
        interpretations = list(dict.fromkeys(f['support_id'] for f in findings if f['kind'] == 'interpretation'))
        if answer['status'] == 'succeeded' and not answer['usable'] or len(pairs) != len({f['observation_id'] for f in findings}):
            return ApiRead({}, content_state='withheld', metadata={**metadata, 'reason': 'restricted'})
        owners: dict[str, Any] = {}
        try:
            if pairs:
                validity = IngestedEvidence(self.tasks.db, self.tasks.workspace_id).validity(
                    pairs, actor, include_synthetic=journey['include_synthetic'])
                members = validity['members']
                if not all(_usable(members.get(observation), derivation, journey['include_synthetic']) for observation, derivation in pairs):
                    return ApiRead({}, content_state='withheld', metadata={**metadata, 'reason': 'restricted'})
                owners['ingestion'] = {'checked_at': validity['checked_at'], 'frontier': validity['frontier'],
                                       'expiries': [members[o]['expires_at'] for o, _ in pairs if members[o]['expires_at'] is not None]}
            if interpretations:
                knowledge = KnowledgeQueries(self.tasks.db, self.tasks.workspace_id).validity(
                    interpretations, actor, include_synthetic=journey['include_synthetic'])
                if any(state != 'supported' for state in knowledge['states'].values()):
                    return ApiRead({}, content_state='withheld', metadata={**metadata, 'reason': 'restricted'})
                owners['knowledge'] = {'checked_at': knowledge['checked_at'], 'frontier': knowledge['frontier'], 'expiries': knowledge['expiries']}
        except EvidenceError as error:
            if error.code in {'ingested_support_not_found', 'knowledge_interpretation_not_found'}:
                return ApiRead({}, content_state='withheld', metadata={**metadata, 'reason': 'unavailable'})
            raise a1_fault(error) from None
        except psycopg.Error:
            raise unavailable() from None
        data = {'answer_id': answer['answer_id'], 'status': answer['status'], 'usable': answer['usable'],
                'limitation': answer['limitation'], 'limits': answer['limits'],
                'findings': [cut({key: f.get(key) for key in FINDING_KEYS}, TEXT_CUT) for f in findings],
                'finding_count': len(findings), 'findings_truncated': False, 'missing_information': answer['missing_information']}
        if not owners:
            return ApiRead(data)
        # The request time is the owner transaction time (the S10 rule), so a skewed process clock does not withhold the read.
        request_time = (min(utc(owner['checked_at']) for owner in owners.values())
                        if all(owner_metadata_valid(owner) for owner in owners.values()) else None)
        return compose_governed(data, owners, metadata={**metadata, 'reason': 'unavailable'}, request_time=request_time)

    # Commands.

    def enrich(self, context, command: dict) -> ApiRead:
        journey = call(self.enrichment.propose, command['answer_id'], self.reviewer(), request_id='a1:enrichment:' + command['request_id'],
                       include_synthetic=command['include_synthetic'], **command['scope'])
        proposal = journey['proposal']
        return receipt(journey['status'], proposal_id=proposal['proposal_id'] if proposal else None,
                       scope_digest=proposal['scope_digest'] if proposal else None, journey_id=journey['journey_id'])

    def _reviewed(self, proposal_id: str, actor: ActorContext) -> dict | None:
        """The journey of a proposal, or None for a supplied proposal.

        The owner writes check that the stored scope, limits and approval read whole (409 ``proposal_input_changed``)
        after the saved request of the request ID, so an exact replay stays ``duplicate`` (S14 AC5).
        """
        return call(self.enrichment.find_journey, proposal_id, actor)

    def approve(self, context, command: dict) -> ApiRead:
        actor = self.reviewer()
        journey = self._reviewed(command['proposal_id'], actor)
        request_id = 'a1:approval:' + command['request_id']
        if journey:
            result = call(self.enrichment.approve, journey['journey_id'], actor, scope_digest=command['scope_digest'], request_id=request_id)
        else:
            result = call(self.tasks.approve_proposal, command['proposal_id'], actor, scope_digest=command['scope_digest'], request_id=request_id)
        return receipt(result['status'], proposal_id=command['proposal_id'], scope_digest=command['scope_digest'],
                       approval_id=result['approval_id'], journey_id=journey['journey_id'] if journey else None)

    def submit(self, context, command: dict) -> ApiRead:
        actor = self.reviewer()
        journey = self._reviewed(command['proposal_id'], actor)
        options = {'approval_id': command['approval_id'], 'scope_digest': command['scope_digest'],
                   'request_id': 'a1:submission:' + command['request_id']}
        if journey:
            result = call(self.enrichment.submit, journey['journey_id'], actor, **options)
        else:
            result = call(self.tasks.submit_approved, command['proposal_id'], actor, **options)
        return receipt(result['status'], proposal_id=command['proposal_id'], scope_digest=command['scope_digest'],
                       approval_id=command['approval_id'], task_id=result['task_id'], journey_id=journey['journey_id'] if journey else None)

    def routes(self) -> tuple[Route, ...]:
        proposal = '/proposals/(?P<proposal_id>[^/]+)'
        answer = '/answers/(?P<answer_id>[^/]+)/enrichments'
        return (reply.read('/proposals', proposals_query, self.proposals, AR1_SHAPE),
                reply.read(proposal, path_query('proposal_id'), self.proposal, AR2_SHAPE),
                reply.read(answer, enrichments_query, self.enrichments, AR3_SHAPE),
                reply.read('/assistant-enrichments/(?P<journey_id>[^/]+)', path_query('journey_id'), self.journey, AR4_SHAPE),
                reply.read(f'{proposal}/evidence', path_query('proposal_id'), self.evidence, AR5_SHAPE),
                reply.command(answer, enrichment_command, self.enrich),
                reply.command(f'{proposal}/approval', approval_command, self.approve),
                reply.command(f'{proposal}/submission', submission_command, self.submit))


FINDING_KEYS = ('support_id', 'kind', 'value', 'observation_id', 'publication_id', 'captured_at', 'source_as_of', 'freshness')


def _usable(member: dict | None, derivation_id: str, include_synthetic: bool) -> bool:
    return (member is not None and member['derivation_id'] == derivation_id and member['readable'] and member['can_process']
            and member['can_display'] and member['can_retain'] and member['current'] and (include_synthetic or not member['synthetic']))


def proposals_query(document: dict, captures: dict) -> dict[str, Any]:
    """AR1: ``limit`` (1-100, default 25) and ``cursor`` (a proposal ID from ``next_cursor``)."""
    query = _query(document, {'limit', 'cursor'})
    cursor = canonical_uuid(query['cursor']) if 'cursor' in query else None
    return {'cursor': cursor, 'limit': _limit(query.get('limit'), PAGE_DEFAULT)}


def path_query(name: str) -> Callable[[dict, dict], str]:
    """AR2, AR4, AR5: no query key; the path ID is a canonical lowercase UUID."""
    def parse(document: dict, captures: dict) -> str:
        _query(document, set())
        return canonical_uuid(captures[name])
    return parse


def enrichments_query(document: dict, captures: dict) -> dict[str, Any]:
    """AR3: ``limit`` (1-100, default 100) and ``synthetic`` (``true``/``false``, default ``false``)."""
    answer_id = canonical_uuid(captures['answer_id'])
    query = _query(document, {'limit', 'synthetic'})
    if query.get('synthetic', 'false') not in _BOOLEAN:
        raise invalid()
    return {'answer_id': answer_id, 'limit': _limit(query.get('limit'), JOURNEY_DEFAULT), 'synthetic': _BOOLEAN[query.get('synthetic', 'false')]}
