"""The S15 conversation reads CR1-CR4 and commands CC1-CC6 under ``/api/v1`` (S15 AC3-AC12).

Every route registers through ``decisions.reply`` (a read with its ``ReplyShape``, a command
behind the admission check), so ``Route.reasons`` is set and the reply budget fits every read.
Parsers check each path ID, query key and body value before an owner call. Executors call only
the public conversation owner and the validity ports. Owner codes map through ``k1_fault`` to a
fixed error with a reason of ``K1_REASONS`` or null.

CR1, CR2 and every receipt are source-free. CR3 and CR4 hold the answer projection
(``answer``); only a governed answer (turn state ``complete`` or ``partial`` and findings) holds
source values, composed over every actual input of the answer with ``compose_governed``. Any other
answer projection has ``findings`` ``[]``.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from typing import Any

import psycopg

from smi_assistant.answers import support_facts
from smi_assistant.conversations import ConversationConflict, Conversations
from smi_assistant.conversations import codes as k1
from smi_assistant.conversations.model import MAX_TEXT_BYTES, MAX_TITLE_CODE_POINTS, MAX_TURNS, MAX_VERSION, is_blank
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import intact
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgeQueries

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead, compose_governed, owner_metadata_valid, utc
from .api.router import Route
from .decisions import reply
from .decisions.commands import canonical_uuid
from .decisions.faults import head_conflict, invalid, unavailable
from .decisions.text import cut

NOT_FOUND_REASONS = (k1.CONVERSATION_NOT_FOUND, k1.CONVERSATION_TURN_NOT_FOUND, k1.KNOWLEDGE_ANSWER_NOT_FOUND)
CONFLICT_REASONS = (k1.CONVERSATION_REQUEST_CONFLICT, k1.CONVERSATION_HEAD_CONFLICT, k1.CONVERSATION_DRAFT_CONFLICT,
                    k1.CONVERSATION_DELETED, k1.CONVERSATION_EXPIRED, k1.CONVERSATION_TURN_LIMIT_REACHED,
                    k1.CONVERSATION_TURN_CANCELLED, k1.CONVERSATION_TURN_PREPARING)
RECONCILIATION_REASONS = (k1.CONVERSATION_STATE_UNREADABLE,)
INVALID_REASONS = (k1.INVALID_CONVERSATION_REQUEST, k1.INVALID_CONVERSATION_INPUT, k1.INVALID_CONVERSATION_TITLE,
                   k1.INVALID_CONVERSATION_DRAFT, k1.INVALID_CONVERSATION_HEAD, k1.INVALID_CONVERSATION_CURSOR,
                   k1.DELETION_CONFIRMATION_REQUIRED, k1.SYNTHETIC_EVIDENCE_EXCLUDED)
CONFIGURATION_REASONS = (k1.CONVERSATION_PERSISTENCE_DISABLED, k1.HUMAN_ACTION_REQUIRED)
# The closed reason list of every K1 error, in contract order; the client map CONVERSATION_REASON_TEXT has one entry for each.
K1_REASONS = (*NOT_FOUND_REASONS, *CONFLICT_REASONS, *RECONCILIATION_REASONS, *INVALID_REASONS, *CONFIGURATION_REASONS)

UNREADABLE = k1.K1_VALUE_UNREADABLE
WITHDRAWN = 'answer_source_withdrawn'
TEXT_CUT = 2_000
INPUT_CAP = 100
FINDING_KEYS = ('support_id', 'kind', 'value', 'observation_id', 'publication_id', 'captured_at', 'source_as_of', 'freshness')
# The key of the owner `detail` that names a finding of each kind (the `label` of the projection).
LABEL_KEYS = {'assertion': 'field', 'interpretation': 'predicate', 'metric': 'definition'}
CONFIGURATION_KEYS = ('scope_digest', 'scope_compiler', 'method_version', 'schema_version', 'model', 'model_version', 'context_digest')
_LIMIT = re.compile(r'[1-9][0-9]{0,1}')
_BOOLEAN = {'true': True, 'false': False}
_LONGEST_ID = str(uuid.UUID(int=0))

CR1_SHAPE = reply.ReplyShape(UNREADABLE, 'conversations', UNREADABLE, lambda query, items, held: items[held - 1]['conversation_id'], _LONGEST_ID)
CR2_SHAPE = reply.ReplyShape(UNREADABLE, 'turns', UNREADABLE, lambda query, items, held: str(items[0]['ordinal']), str(MAX_TURNS))
_ANSWER_LISTS: tuple[tuple[str, frozenset[str], str, str], ...] = (('findings', frozenset({'support_id'}), 'finding_count', 'findings_truncated'),
                 ('input_support_ids', frozenset(), 'input_support_count', 'input_support_truncated'))
CR3_SHAPE = reply.ReplyShape(UNREADABLE, lists=tuple(reply.CappedList(('answer', path), identity, count, truncated)
                                                     for path, identity, count, truncated in _ANSWER_LISTS))
CR4_SHAPE = reply.ReplyShape(UNREADABLE, lists=tuple(reply.CappedList((path,), identity, count, truncated)
                                                     for path, identity, count, truncated in _ANSWER_LISTS))
SHAPES = {'conversations': CR1_SHAPE, 'conversation': CR2_SHAPE, 'turn': CR3_SHAPE, 'answer': CR4_SHAPE}


def k1_fault(error: EvidenceError) -> ApiFault:
    """Map one owner code: the listed codes first, then the ``not_found`` and ``invalid_`` prefixes, else 503 ``unavailable``."""
    code = error.code
    if isinstance(error, ConversationConflict):
        return head_conflict(code, error.expected, error.current)
    if code in NOT_FOUND_REASONS:
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': code})
    if code in CONFLICT_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': code})
    if code in RECONCILIATION_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_OPERATOR_RECONCILIATION, detail={'reason': code})
    if code in INVALID_REASONS:
        return invalid(code)
    if code in CONFIGURATION_REASONS:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail={'reason': code})
    if code.endswith('not_found'):
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': None})
    if code.startswith('invalid_'):
        return invalid()
    return unavailable()


def read_call(operation: Callable[..., Any], *args, **options) -> Any:
    """Run one owner read; an owner code maps by ``k1_fault``, a database or file error is 503 with reason null."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise k1_fault(error) from None
    except (psycopg.Error, OSError):
        raise unavailable() from None


def command_call(operation: Callable[..., Any], *args, **options) -> Any:
    """Run one owner command; an owner code maps by ``k1_fault``. Any other failure reaches the router (503, retry
    ``unknown-external-response``), because the command may have written."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise k1_fault(error) from None


# Parsers.

def _query(document: dict, keys: set[str]) -> dict[str, str]:
    if set(document) - keys or any(len(values) != 1 for values in document.values()):
        raise invalid()
    return {key: values[0] for key, values in document.items()}


def _limit(raw: str | None, default: int, largest: int) -> int:
    if raw is None:
        return default
    if not _LIMIT.fullmatch(raw) or int(raw) > largest:
        raise invalid()
    return int(raw)


def conversations_query(document: dict, captures: dict) -> dict[str, Any]:
    """CR1: ``limit`` (1-50, default 20) and ``cursor`` (the conversation ID of the last item)."""
    query = _query(document, {'limit', 'cursor'})
    limit = _limit(query.get('limit'), 20, 50)
    cursor = canonical_uuid(query['cursor'], k1.INVALID_CONVERSATION_CURSOR) if 'cursor' in query else None
    return {'limit': limit, 'cursor': cursor}


def conversation_query(document: dict, captures: dict) -> dict[str, Any]:
    """CR2: ``limit`` (1-20, default 20) and ``before`` (a decimal ordinal 1-501)."""
    conversation_id = canonical_uuid(captures['conversation_id'])
    query = _query(document, {'limit', 'before'})
    limit = _limit(query.get('limit'), 20, 20)
    before = None
    if 'before' in query:
        raw = query['before']
        if not re.fullmatch(r'[1-9][0-9]{0,2}', raw) or int(raw) > MAX_TURNS + 1:
            raise invalid(k1.INVALID_CONVERSATION_CURSOR)
        before = int(raw)
    return {'conversation_id': conversation_id, 'limit': limit, 'before': before}


def turn_query(document: dict, captures: dict) -> str:
    """CR3: no query key."""
    _query(document, set())
    return canonical_uuid(captures['turn_id'])


def answer_query(document: dict, captures: dict) -> dict[str, Any]:
    """CR4: ``synthetic`` (``true``/``false``, default ``false``)."""
    answer_id = canonical_uuid(captures['answer_id'])
    query = _query(document, {'synthetic'})
    if query.get('synthetic', 'false') not in _BOOLEAN:
        raise invalid()
    return {'answer_id': answer_id, 'synthetic': _BOOLEAN[query.get('synthetic', 'false')]}


def _version(value: Any, reason: str) -> int:
    """An integer 0 to 2,147,483,647; a boolean is never an integer."""
    if type(value) is not int or not 0 <= value <= MAX_VERSION:
        raise invalid(reason)
    return value


def _body(document: dict, keys: frozenset[str], optional: frozenset[str] = frozenset(), *,
          head_reason: str | None = None) -> tuple[str, dict, int | None]:
    """A K1 body: ``request_id``, an object ``payload`` with ``keys`` (and any of ``optional``) and, with ``head_reason``, ``expected_head``.

    A missing, extra or wrongly typed key is ``invalid_conversation_request``; ``expected_head`` is refused with ``head_reason``.
    """
    allowed = {'request_id', 'payload'} | ({'expected_head'} if head_reason else set())
    if set(document) - allowed or 'payload' not in document:
        raise invalid(k1.INVALID_CONVERSATION_REQUEST)
    head = None
    if head_reason is not None:
        if 'expected_head' not in document:
            raise invalid(head_reason)
        head = _version(document['expected_head'], head_reason)
    payload = document['payload']
    if not isinstance(payload, dict) or not keys <= set(payload) <= keys | optional:
        raise invalid(k1.INVALID_CONVERSATION_REQUEST)
    return canonical_uuid(document['request_id']), payload, head


def _text(value: Any, reason: str, *, blank: bool) -> str:
    """A human text: a string of at most 4,000 UTF-8 bytes; not blank unless ``blank``."""
    if not isinstance(value, str) or len(value.encode()) > MAX_TEXT_BYTES or not blank and is_blank(value):
        raise invalid(reason)
    return value


def create_command(document: dict, captures: dict) -> dict:
    """CC1: optional ``title`` (1-120 code points, not blank, or null) and optional ``include_synthetic`` (boolean)."""
    request_id, payload, _ = _body(document, frozenset(), frozenset({'title', 'include_synthetic'}))
    title = payload.get('title')
    if title is not None and (not isinstance(title, str) or is_blank(title) or len(title) > MAX_TITLE_CODE_POINTS):
        raise invalid(k1.INVALID_CONVERSATION_TITLE)
    synthetic = payload.get('include_synthetic', False)
    if type(synthetic) is not bool:
        raise invalid(k1.INVALID_CONVERSATION_REQUEST)
    return {'request_id': request_id, 'title': title, 'include_synthetic': synthetic}


def send_command(document: dict, captures: dict) -> dict:
    """CC2: ``expected_head`` and payload exactly ``input`` and ``draft_version`` (integer or null)."""
    conversation_id = canonical_uuid(captures['conversation_id'])
    request_id, payload, head = _body(document, frozenset({'input', 'draft_version'}), head_reason=k1.INVALID_CONVERSATION_HEAD)
    draft = payload['draft_version']
    return {'conversation_id': conversation_id, 'request_id': request_id, 'expected_head': head,
            'input': _text(payload['input'], k1.INVALID_CONVERSATION_INPUT, blank=False),
            'draft_version': None if draft is None else _version(draft, k1.INVALID_CONVERSATION_DRAFT)}


def turn_command(document: dict, captures: dict) -> dict:
    """CC3 and CC4: payload ``{}``."""
    turn_id = canonical_uuid(captures['turn_id'])
    _body(document, frozenset())
    return {'turn_id': turn_id}


def draft_command(document: dict, captures: dict) -> dict:
    """CC5: ``expected_head`` (the draft version) and payload exactly ``text`` (blank text allowed)."""
    conversation_id = canonical_uuid(captures['conversation_id'])
    request_id, payload, version = _body(document, frozenset({'text'}), head_reason=k1.INVALID_CONVERSATION_DRAFT)
    return {'conversation_id': conversation_id, 'request_id': request_id, 'expected_version': version,
            'text': _text(payload['text'], k1.INVALID_CONVERSATION_DRAFT, blank=True)}


def deletion_command(document: dict, captures: dict) -> dict:
    """CC6: payload exactly ``confirmed`` (a boolean). The owner checks ``confirmed is True`` after the existence and the
    saved deletion request (contract AC10), so ``false`` reaches the owner."""
    conversation_id = canonical_uuid(captures['conversation_id'])
    request_id, payload, _ = _body(document, frozenset({'confirmed'}))
    if type(payload['confirmed']) is not bool:
        raise invalid(k1.INVALID_CONVERSATION_REQUEST)
    return {'conversation_id': conversation_id, 'request_id': request_id, 'confirmed': payload['confirmed']}


def receipt(found: dict) -> ApiRead:
    """The K1 receipt: status, IDs, head, draft version and turn state only."""
    data = {key: found.get(key) for key in ('status', 'conversation_id', 'turn_id', 'answer_id', 'head', 'draft_version', 'state')}
    return ApiRead(data, receipt=data)


# The answer projection (CR3 and CR4).

def _marker() -> dict[str, str]:
    return reply.unreadable(UNREADABLE)


def _typed(value: Any, *kinds: type) -> Any:
    """``value`` when it is intact and of one of ``kinds`` (``type(None)`` allows null), else the unreadable value."""
    return value if intact(value) and any(type(value) is kind for kind in kinds) else _marker()


def _codes(value: Any) -> Any:
    return value if isinstance(value, list) and all(isinstance(item, str) for item in value) else _marker()


def projection(answer: dict) -> dict:
    """The source-free part of the answer projection; ``findings`` is ``[]`` until the governed read adds it."""
    configuration = answer.get('configuration')
    settings = configuration if isinstance(configuration, dict) else {}
    nullable = (str, type(None))
    inputs = answer['input_support_ids']
    query = answer.get('knowledge_query')
    data = {'answer_id': answer['answer_id'], 'status': _typed(answer.get('status'), str), 'reason': _typed(answer.get('reason'), *nullable),
            'usable': _typed(answer.get('usable'), bool), 'limitation': _typed(answer.get('limitation'), *nullable),
            'limits': _codes(answer.get('limits')), 'findings': [], 'finding_count': 0, 'findings_truncated': False,
            'withheld_reason': WITHDRAWN if answer.get('status') == 'succeeded' and answer.get('usable') is not True else None,
            'missing_information': _codes(answer.get('missing_information')),
            'query_result_id': query.get('result_id') if isinstance(query, dict) else _marker(),
            'input_support_ids': inputs[:INPUT_CAP], 'input_support_count': len(inputs), 'input_support_truncated': len(inputs) > INPUT_CAP,
            'selected_support_ids': answer['selected_support_ids'],
            'operation_id': answer.get('operation_id'), 'recorded_at': _typed(answer.get('recorded_at'), str),
            'finished_at': _typed(answer.get('finished_at'), *nullable),
            'answer_basis': answer.get('answer_basis'), 'requested_by': answer.get('requested_by')}
    for key in CONFIGURATION_KEYS:
        # A missing key (an answer saved before the key existed) is null; a damaged or wrongly typed value is unreadable.
        data[key] = _typed(settings.get(key), *nullable) if isinstance(configuration, dict) else _marker()
    return data


def _finding(finding: dict) -> dict:
    """One finding of the governed read: the owner values and the ``label`` that names the value. ``label`` is a text key of
    ``cut``, so a long name is cut as a source text."""
    detail = finding.get('detail')
    label = detail.get(LABEL_KEYS.get(finding['kind'])) if isinstance(detail, dict) else None
    return cut({**{name: finding.get(name) for name in FINDING_KEYS}, 'label': _typed(label, str)}, TEXT_CUT)


def _usable(member: dict | None, derivation_id: str, include_synthetic: bool) -> bool:
    return (member is not None and member['derivation_id'] == derivation_id and member['readable'] and member['can_process']
            and member['can_display'] and member['can_retain'] and member['current'] and (include_synthetic or not member['synthetic']))


class ConversationReads:
    """The CR1-CR4 and CC1-CC6 executors for the actor that ``reviewer`` gives at request time."""

    def __init__(self, conversations: Conversations, reviewer: Callable[[], ActorContext]):
        self.conversations, self.reviewer = conversations, reviewer

    # Reads.

    def list(self, context, query: dict) -> ApiRead:
        page = read_call(self.conversations.list, self.reviewer(), limit=query['limit'], cursor=query['cursor'])
        return ApiRead({'conversations': [cut(item, TEXT_CUT) for item in page['conversations']], 'next_cursor': page['next_cursor']})

    def conversation(self, context, query: dict) -> ApiRead:
        found = read_call(self.conversations.read, query['conversation_id'], self.reviewer(), limit=query['limit'], before=query['before'])
        return ApiRead(found)

    def turn(self, context, turn_id: str) -> ApiRead:
        actor = self.reviewer()
        found = read_call(self.conversations.turn, turn_id, actor)
        answer, synthetic = found.pop('answer'), found.pop('include_synthetic')
        found.pop('answer_id')
        if answer is None:
            return ApiRead({**found, 'answer': None})
        if not isinstance(answer, dict):
            return ApiRead({**found, 'answer': _marker()})
        return self._governed(found, 'answer', answer, found['state'], actor, synthetic, {'kind': 'conversation_turn', 'turn_id': turn_id})

    def answer(self, context, query: dict) -> ApiRead:
        actor = self.reviewer()
        found = read_call(self.conversations.answer, query['answer_id'], actor, include_synthetic=query['synthetic'])
        answer, state = found['answer'], found['state']
        extra = {'question': found['question'], 'question_state': answer.get('question_state'),
                 'include_synthetic': answer.get('include_synthetic'), 'turn': found['turn']}
        return self._governed(extra, None, answer, state, actor, query['synthetic'], {'kind': 'answer', 'answer_id': query['answer_id']})

    def _governed(self, data: dict, key: str | None, answer: dict, state: str, actor: ActorContext, synthetic: bool, selection: dict) -> ApiRead:
        """Add the answer projection at ``key`` (or merged at the top); compose the governed read for a governed answer."""
        projected = projection(answer)

        def placed(answer_data: dict) -> dict:
            return {**data, key: answer_data} if key else {**answer_data, **data}

        findings = answer.get('findings') if isinstance(answer.get('findings'), list) else []
        if state not in {'complete', 'partial'} or not findings:
            return ApiRead(placed(projected))
        withdrawn = placed({**projected, 'withheld_reason': WITHDRAWN})
        try:
            owners = self._owners(answer, actor, synthetic)
        except EvidenceError as error:
            if error.code in {'ingested_support_not_found', 'knowledge_interpretation_not_found'}:
                return ApiRead(withdrawn)
            raise k1_fault(error) from None
        except psycopg.Error:
            raise unavailable() from None
        if owners is None:
            return ApiRead(withdrawn)
        shown = [_finding(finding) for finding in findings]
        governed = placed({**projected, 'findings': shown, 'finding_count': len(shown), 'findings_truncated': False})
        # The request time is the owner transaction time (the S10 rule), so a skewed process clock does not withhold the read.
        request_time = (min(utc(owner['checked_at']) for owner in owners.values())
                        if all(owner_metadata_valid(owner) for owner in owners.values()) else None)
        result = compose_governed(governed, owners, metadata={'selection': selection, 'reason': 'unavailable'}, request_time=request_time)
        return ApiRead(withdrawn) if result.content_state == 'withheld' else result

    def _owners(self, answer: dict, actor: ActorContext, synthetic: bool) -> dict[str, Any] | None:
        """The validity metadata of every actual input of the answer (selected or not), or None when one input is not usable."""
        query = answer['knowledge_query']
        facts = {fact['support_id']: fact for fact in support_facts(query)[0]}
        if not all(support_id in facts for support_id in answer['input_support_ids']):
            return None
        inputs = [facts[support_id] for support_id in answer['input_support_ids']]
        derivations: dict[str, str] = {member['observation_id']: member['derivation_id'] for member in query['members']}
        if not all(fact['observation_id'] in derivations for fact in inputs):
            return None
        pairs = list(dict.fromkeys((fact['observation_id'], derivations[fact['observation_id']]) for fact in inputs))
        interpretations = list(dict.fromkeys(fact['support_id'] for fact in inputs if fact['kind'] == 'interpretation'))
        owner = self.conversations
        validity = IngestedEvidence(owner.db, owner.workspace_id).validity(pairs, actor, include_synthetic=synthetic)
        members = validity['members']
        if not all(_usable(members.get(observation), derivation, synthetic) for observation, derivation in pairs):
            return None
        owners: dict[str, Any] = {'ingestion': {'checked_at': validity['checked_at'], 'frontier': validity['frontier'],
                                                'expiries': [members[o]['expires_at'] for o, _ in pairs if members[o]['expires_at'] is not None]}}
        if interpretations:
            knowledge = KnowledgeQueries(owner.db, owner.workspace_id).validity(interpretations, actor, include_synthetic=synthetic)
            if any(state != 'supported' for state in knowledge['states'].values()):
                return None
            owners['knowledge'] = {'checked_at': knowledge['checked_at'], 'frontier': knowledge['frontier'], 'expiries': knowledge['expiries']}
        return owners

    # Commands.

    def create(self, context, command: dict) -> ApiRead:
        return receipt(command_call(self.conversations.create, self.reviewer(), request_id=command['request_id'], title=command['title'],
                                    include_synthetic=command['include_synthetic']))

    def send(self, context, command: dict) -> ApiRead:
        return receipt(command_call(self.conversations.send, command['conversation_id'], self.reviewer(), request_id=command['request_id'],
                                    expected_head=command['expected_head'], input=command['input'], draft_version=command['draft_version']))

    def prepare(self, context, command: dict) -> ApiRead:
        return receipt(command_call(self.conversations.prepare, command['turn_id'], self.reviewer()))

    def cancel(self, context, command: dict) -> ApiRead:
        return receipt(command_call(self.conversations.cancel, command['turn_id'], self.reviewer()))

    def save_draft(self, context, command: dict) -> ApiRead:
        return receipt(command_call(self.conversations.save_draft, command['conversation_id'], self.reviewer(),
                                    request_id=command['request_id'], expected_version=command['expected_version'], text=command['text']))

    def delete(self, context, command: dict) -> ApiRead:
        return receipt(command_call(self.conversations.delete, command['conversation_id'], self.reviewer(),
                                    request_id=command['request_id'], confirmed=command['confirmed']))

    def begin(self) -> None:
        """The owner's first step of each K1 command (storage, authority, expiry), before the body is parsed (contract AC10, E109)."""
        command_call(self.conversations.begin, self.reviewer())

    def routes(self) -> tuple[Route, ...]:
        conversation = '/conversations/(?P<conversation_id>[^/]+)'
        turn = '/conversation-turns/(?P<turn_id>[^/]+)'
        return (reply.read('/conversations', conversations_query, self.list, CR1_SHAPE),
                reply.read(conversation, conversation_query, self.conversation, CR2_SHAPE),
                reply.read(turn, turn_query, self.turn, CR3_SHAPE),
                reply.read('/answers/(?P<answer_id>[^/]+)', answer_query, self.answer, CR4_SHAPE),
                reply.command('/conversations', create_command, self.create, k1.INVALID_CONVERSATION_TITLE, first=self.begin),
                reply.command(f'{conversation}/turns', send_command, self.send, k1.INVALID_CONVERSATION_INPUT, first=self.begin),
                reply.command(f'{turn}/answer', turn_command, self.prepare, k1.INVALID_CONVERSATION_REQUEST, first=self.begin),
                reply.command(f'{turn}/cancellation', turn_command, self.cancel, k1.INVALID_CONVERSATION_REQUEST, first=self.begin),
                reply.command(f'{conversation}/draft', draft_command, self.save_draft, k1.INVALID_CONVERSATION_DRAFT, first=self.begin),
                reply.command(f'{conversation}/deletion', deletion_command, self.delete, k1.INVALID_CONVERSATION_REQUEST, first=self.begin))

