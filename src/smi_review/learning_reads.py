"""The S30 P1 measurement and learning reads LR1-LR5 and commands LC1-LC3 under ``/api/v1`` (S30 AC3-AC13).

Every route registers through ``decisions.reply`` (a read with its ``ReplyShape``, a command behind the admission
check with the reason ``invalid_learning_payload``). Executors call only the public owners: the planning owner
(``CampaignPlanning``) and the quality owner (``OperationalReviews``). This module holds no SQL.

An owner gives a stored value that its producer does not write as ``stored_json.DAMAGED`` (planning and campaign
reads) or as the quality owner marker; only here it becomes the P1 unreadable marker. Each refusal has a reason of
``P1_REASONS`` (or null) with one status, error code and retry kind. LR1, LR2, LR4 and every receipt are source-free;
LR3 and LR5 are governed. Every command writes as the server actor with ``include_synthetic=False``.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import psycopg

from smi_campaigns.planning import CampaignPlanning, DecisionNote, MeasurementPlan
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED

from .api import codes as api_codes
from .api.contracts import (MAX_DISPLAY_AGE_SECONDS, ApiFault, ApiRead, compose_governed, encoded, owner_metadata_valid,
                            read_data_budget, utc)
from .api.router import Route
from .decisions import reply
from .decisions.faults import invalid
from .quality import OperationalReviews
from .quality.store import STATE_UNREADABLE as REVIEW_STATE_UNREADABLE

VALUE_UNREADABLE = 'learning_value_unreadable'
INVALID_LEARNING_PAYLOAD = 'invalid_learning_payload'
INVALID_LEARNING_CURSOR = 'invalid_learning_cursor'
LEARNING_REQUEST_CONFLICT = 'learning_request_conflict'
LEARNING_STATE_UNREADABLE = 'learning_state_unreadable'
REVIEW_SUPPORT_UNAVAILABLE = 'review_support_unavailable'
HUMAN_ACTION_REQUIRED = 'human_action_required'
# The closed P1 reason list, in the order of the P1 reason table.
P1_REASONS = ('campaign_not_found', 'campaign_brief_not_found', 'shortlist_not_found', 'operational_review_not_found',
              'knowledge_answer_not_found', 'monitoring_semantic_alert_not_found', 'planning_request_conflict', LEARNING_REQUEST_CONFLICT,
              'review_request_conflict', 'measurement_plan_version_conflict', 'decision_note_version_conflict', 'brief_version_conflict',
              'planning_reference_mismatch', 'decision_note_support_unavailable', REVIEW_SUPPORT_UNAVAILABLE,
              'review_requires_current_kb_recommendation', 'review_result_support_unavailable_or_empty', LEARNING_STATE_UNREADABLE,
              'operational_review_packet_limit', 'measurement_product_scope_invalid', 'measurement_plan_requires_gaps',
              'invalid_measurement_plan', 'invalid_decision_note', 'invalid_decision_note_support', INVALID_LEARNING_PAYLOAD,
              INVALID_LEARNING_CURSOR, 'synthetic_evidence_excluded', HUMAN_ACTION_REQUIRED)
NOT_FOUND_REASONS = ('campaign_not_found', 'campaign_brief_not_found', 'shortlist_not_found', 'operational_review_not_found',
                     'knowledge_answer_not_found', 'monitoring_semantic_alert_not_found', 'synthetic_evidence_excluded')
REQUEST_CONFLICT_REASONS = ('planning_request_conflict', LEARNING_REQUEST_CONFLICT, 'review_request_conflict',
                            'measurement_plan_version_conflict', 'decision_note_version_conflict', 'brief_version_conflict',
                            'planning_reference_mismatch', 'decision_note_support_unavailable', REVIEW_SUPPORT_UNAVAILABLE,
                            'review_requires_current_kb_recommendation', 'review_result_support_unavailable_or_empty')
RECONCILIATION_REASONS = (LEARNING_STATE_UNREADABLE, 'operational_review_packet_limit')
INVALID_REASONS = ('measurement_product_scope_invalid', 'measurement_plan_requires_gaps', 'invalid_measurement_plan',
                   'invalid_decision_note', 'invalid_decision_note_support', INVALID_LEARNING_PAYLOAD, INVALID_LEARNING_CURSOR)
# Owner codes that name a P1 reason other than themselves.
OWNER_REASONS = {'planning_state_unreadable': LEARNING_STATE_UNREADABLE, REVIEW_STATE_UNREADABLE: LEARNING_STATE_UNREADABLE}
RESULT_KINDS = ('recommendation', 'answer', 'semantic_alert')
ACTIONS = ('save_plan', 'add_note', 'export_packet')
# The owner request ID prefixes (S30 "Owner request ID").
PLAN_REQUEST, NOTE_REQUEST, PACKET_REQUEST = 'p1:plan:', 'p1:note:', 'p1:packet:'
SUBMISSION = 'operator_tool'
ORIGINAL_LANGUAGE = 'not_recorded'
PLAN_TEXT_FIELDS = ('objective', 'outcome_definition', 'intended_source', 'source_owner', 'listing', 'currency', 'period', 'baseline',
                    'matching_approach', 'attribution_assumptions')
REQUIRED_PLAN_FIELDS = ('objective', 'outcome_definition')
PLAN_FIELDS = ('objective', 'outcome_definition', 'product_ids', 'gaps', 'intended_source', 'source_owner', 'listing', 'currency',
               'period', 'baseline', 'matching_approach', 'attribution_assumptions')
# P1 field bounds (S30-Q3), in code points of the value as it arrives.
MAX_PLAN_TEXT = 2_000
MAX_PRODUCTS, MAX_PRODUCT = 50, 200
MAX_GAPS, MAX_GAP = 20, 500
MAX_NOTE = 4_000
MAX_SUPPORT_IDS = 100
MAX_HEAD = 2_147_483_647
# Capped lists and the LR5 cut (S30 AC3, AC9).
MAX_SHORTLISTS = 50
MAX_MEMBERSHIP = 200
MAX_RECORDS = 50
MAX_REVIEW_ITEMS = 200
MAX_SOURCES = 100
TEXT_CUT = 2_000
HISTORY_LIMIT, HISTORY_DEFAULT = 20, 10
PACKET_LIMIT, PACKET_DEFAULT = 50, 20
# The 29 code points of Python `str.isspace` (S30 "Blank text"); `learning-form.mjs` has the same list.
BLANK_CODE_POINTS = frozenset([*range(0x09, 0x0E), *range(0x1C, 0x21), 0x85, 0xA0, 0x1680, *range(0x2000, 0x200B), 0x2028, 0x2029, 0x202F,
                               0x205F, 0x3000])

_DECIMAL = re.compile(r'[1-9][0-9]{0,9}')
_LIMIT = re.compile(r'[1-9][0-9]?')


def unreadable() -> dict[str, str]:
    """The P1 unreadable marker."""
    return reply.unreadable(VALUE_UNREADABLE)


def _owner_marker(value: Any) -> bool:
    return isinstance(value, dict) and value == {'state': 'unreadable', 'code': REVIEW_STATE_UNREADABLE}


def marked(value: Any) -> Any:
    """``value`` with each owner sentinel (``DAMAGED`` or the quality owner marker) replaced by the P1 unreadable marker."""
    if value is DAMAGED or _owner_marker(value):
        return unreadable()
    if isinstance(value, dict):
        return {key: marked(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [marked(item) for item in value]
    return value


def not_found(reason: str) -> ApiFault:
    """404 ``not_found`` with the reason of the read (the shared rule of M1)."""
    return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': reason})


def unavailable(post: bool) -> ApiFault:
    """503 ``unavailable`` with reason null: a database error, a missing table or an unlisted owner code."""
    retry = api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE if post else api_codes.RETRY_SAME_READ
    return ApiFault(api_codes.UNAVAILABLE, 503, retry, detail={'reason': None})


def p1_reason(code: str) -> str | None:
    """The P1 reason of one owner code, or None when the code is not listed."""
    if code.startswith('invalid_measurement_plan.'):
        return 'invalid_measurement_plan'
    code = OWNER_REASONS.get(code, code)
    return code if code in P1_REASONS else None


def p1_fault(code: str, *, post: bool) -> ApiFault:
    """The fixed error of one owner code by the P1 reason table; an unlisted code is 503 with reason null."""
    reason = p1_reason(code)
    if reason in NOT_FOUND_REASONS:
        return not_found(reason)
    if reason in REQUEST_CONFLICT_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': reason})
    if reason in RECONCILIATION_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_OPERATOR_RECONCILIATION, detail={'reason': reason})
    if reason in INVALID_REASONS:
        return invalid(reason)
    if reason == HUMAN_ACTION_REQUIRED:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail={'reason': reason})
    return unavailable(post)


def owner_call(operation: Callable[..., Any], *args: Any, post: bool = False, **options: Any) -> Any:
    """Run one owner call; an owner code maps by the P1 reason table, a database failure is 503 with reason null."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise p1_fault(error.code, post=post) from None
    except psycopg.Error:
        raise unavailable(post) from None


# Parsers. A GET checks its query keys, then the path value, then `campaign`, `limit` and `cursor`.

def canonical(value: Any) -> bool:
    """Whether ``value`` is a canonical lowercase UUID string."""
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def blank(value: str) -> bool:
    """Whether a string is empty or holds only the code points of ``BLANK_CODE_POINTS``."""
    return all(ord(character) in BLANK_CODE_POINTS for character in value)


def _text(value: Any, longest: int) -> bool:
    return isinstance(value, str) and 1 <= len(value) <= longest and not blank(value)


def _texts(value: Any, shortest: int, most: int, longest: int) -> bool:
    return (isinstance(value, list) and shortest <= len(value) <= most and all(_text(item, longest) for item in value)
            and len(set(value)) == len(value))


def _query(document: dict, allowed: tuple[str, ...]) -> dict[str, str]:
    if not set(document) <= set(allowed) or any(len(values) != 1 for values in document.values()):
        raise invalid()
    return {name: values[0] for name, values in document.items()}


def _limit(query: dict[str, str], default: int, most: int) -> int:
    raw = query.get('limit', str(default))
    if not _LIMIT.fullmatch(raw) or int(raw) > most:
        raise invalid()
    return int(raw)


def _path(captures: dict, key: str, reason: str) -> str:
    if not canonical(captures[key]):
        raise not_found(reason)
    return captures[key]


def context_query(document: dict, captures: dict) -> str:
    """LR1: no query key; the canonical campaign ID."""
    _query(document, ())
    return _path(captures, 'campaign_id', 'campaign_not_found')


def history_query(document: dict, captures: dict) -> tuple[str, int | None, int]:
    """LR2 and LR3: optional ``cursor`` (a version from 1 to 2,147,483,647) and ``limit`` (1-20, default 10)."""
    query = _query(document, ('cursor', 'limit'))
    campaign_id = _path(captures, 'campaign_id', 'campaign_not_found')
    limit = _limit(query, HISTORY_DEFAULT, HISTORY_LIMIT)
    before = None
    if 'cursor' in query:
        raw = query['cursor']
        if not _DECIMAL.fullmatch(raw) or int(raw) > MAX_HEAD:
            raise invalid(INVALID_LEARNING_CURSOR)
        before = int(raw)
    return campaign_id, before, limit


def packets_query(document: dict, captures: dict) -> tuple[str | None, str | None, int]:
    """LR4: optional ``campaign`` (a canonical UUID), ``cursor`` (a canonical packet ID) and ``limit`` (1-50, default 20)."""
    query = _query(document, ('campaign', 'cursor', 'limit'))
    campaign = query.get('campaign')
    if campaign is not None and not canonical(campaign):
        raise invalid()
    limit = _limit(query, PACKET_DEFAULT, PACKET_LIMIT)
    cursor = query.get('cursor')
    if cursor is not None and not canonical(cursor):
        raise invalid(INVALID_LEARNING_CURSOR)
    return campaign, cursor, limit


def packet_query(document: dict, captures: dict) -> str:
    """LR5: no query key; the canonical packet ID."""
    _query(document, ())
    return _path(captures, 'packet_id', 'operational_review_not_found')


def _refused() -> ApiFault:
    return invalid(INVALID_LEARNING_PAYLOAD)


def _head(document: dict) -> int:
    head = document['expected_head']
    if type(head) is not int or not 0 <= head <= MAX_HEAD:
        raise _refused()
    return head


def plan_command(document: dict, captures: dict) -> dict:
    """LC1 body: exactly ``request_id``, ``expected_head`` and ``payload`` (``brief_id``, ``shortlist_id``, ``plan`` with the 12 fields)."""
    if set(document) != {'request_id', 'expected_head', 'payload'}:
        raise _refused()
    head, payload = _head(document), document['payload']
    if not isinstance(payload, dict) or set(payload) != {'brief_id', 'shortlist_id', 'plan'} or not canonical(payload['brief_id']) \
            or not canonical(payload['shortlist_id']):
        raise _refused()
    plan = payload['plan']
    if not isinstance(plan, dict) or set(plan) != set(PLAN_FIELDS):
        raise _refused()
    for name in PLAN_TEXT_FIELDS:
        if not (_text(plan[name], MAX_PLAN_TEXT) or plan[name] is None and name not in REQUIRED_PLAN_FIELDS):
            raise _refused()
    if not _texts(plan['product_ids'], 0, MAX_PRODUCTS, MAX_PRODUCT) or not _texts(plan['gaps'], 1, MAX_GAPS, MAX_GAP):
        raise _refused()
    return {'request_id': document['request_id'], 'expected_head': head, 'brief_id': payload['brief_id'], 'shortlist_id': payload['shortlist_id'],
            'plan': plan, 'campaign_id': _path(captures, 'campaign_id', 'campaign_not_found')}


def note_command(document: dict, captures: dict) -> dict:
    """LC2 body: exactly ``request_id``, ``expected_head`` and ``payload`` (``shortlist_id``, ``text``, ``support_ids``)."""
    if set(document) != {'request_id', 'expected_head', 'payload'}:
        raise _refused()
    head, payload = _head(document), document['payload']
    if not isinstance(payload, dict) or set(payload) != {'shortlist_id', 'text', 'support_ids'} or not canonical(payload['shortlist_id']) \
            or not _text(payload['text'], MAX_NOTE):
        raise _refused()
    support = payload['support_ids']
    if not isinstance(support, list) or len(support) > MAX_SUPPORT_IDS or not all(canonical(s) for s in support) or len(set(support)) != len(support):
        raise _refused()
    return {'request_id': document['request_id'], 'expected_head': head, 'shortlist_id': payload['shortlist_id'], 'text': payload['text'],
            'support_ids': support, 'campaign_id': _path(captures, 'campaign_id', 'campaign_not_found')}


def _document_fits(item: dict, budget: int) -> dict:
    """One LR2 item whose plan fields fit ``budget`` bytes: when the item alone cannot fit, its largest plan fields become the marker.

    ``reply.bounded`` fits an item only at its top level, which would mark the whole ``document``; AC4 needs only the
    value that cannot fit marked and the other fields shown. This changes no page membership (the page cut stays in
    ``reply.bounded``).
    """
    if len(encoded(item)) <= budget or not isinstance(item.get('document'), dict):
        return item
    document = dict(item['document'])
    result = {**item, 'document': document}
    for name in sorted(document, key=lambda key: len(encoded(document[key])), reverse=True):
        if len(encoded(result)) <= budget:
            break
        document[name] = unreadable()
    return result


def _cut(value: Any, path: str, cuts: list[str]) -> Any:
    if isinstance(value, str) and len(value) > TEXT_CUT:
        cuts.append(path)
        return value[:TEXT_CUT]
    return value


def _governed_groups(data: dict, groups: dict[str, Any], metadata: dict) -> ApiRead:
    """One governed read over owner groups: the frontier key of each group holds the frontier of each owner of that group.

    Any refused group (``None``) or broken owner value gives a withheld read with only ``metadata``. The checked time is
    the earliest owner checked time; it is also the request time, so a skewed process clock does not withhold the read.
    """
    owners = [owner for group in groups.values() if group is not None for owner in group.values()]
    if not owners or any(group is None for group in groups.values()) or not all(owner_metadata_valid(owner) for owner in owners):
        return ApiRead({}, content_state='withheld', metadata=metadata)
    checked = min(utc(owner['checked_at']) for owner in owners)
    expiries = tuple(utc(expiry) for owner in owners for expiry in owner['expiries'])
    return ApiRead(data, content_state='governed', checked_at=checked,
                   frontier={key: {name: owner['frontier'] for name, owner in group.items()} for key, group in groups.items()},
                   display_valid_until=min(expiries, default=checked + timedelta(seconds=MAX_DISPLAY_AGE_SECONDS)),
                   dependency_expiries=expiries, metadata=metadata, request_time=checked)


def _capped(path: tuple[str, ...], identity: frozenset[str], count: str, truncated: str) -> reply.CappedList:
    return reply.CappedList(path, identity, count, truncated)


SHAPES = {
    'campaign': reply.ReplyShape(VALUE_UNREADABLE, lists=(_capped(('shortlists',), frozenset({'shortlist_id'}), 'shortlist_count',
                                                                  'shortlists_truncated'),)),
    'plans': reply.ReplyShape(VALUE_UNREADABLE, 'plans', VALUE_UNREADABLE, lambda query, items, held: str(items[held - 1]['version']), str(MAX_HEAD)),
    'notes': reply.ReplyShape(VALUE_UNREADABLE, 'notes', VALUE_UNREADABLE, lambda query, items, held: str(items[held - 1]['version']), str(MAX_HEAD)),
    'packets': reply.ReplyShape(VALUE_UNREADABLE, 'packets', VALUE_UNREADABLE, lambda query, items, held: items[held - 1]['packet_id'],
                                str(uuid.UUID(int=0))),
    'packet': reply.ReplyShape(VALUE_UNREADABLE, lists=(
        _capped(('membership',), frozenset(), 'membership_count', 'membership_truncated'),
        _capped(('records',), frozenset({'record_id', 'version', 'reviewer', 'purged'}), 'record_count', 'records_truncated'),
        _capped(('review_items',), frozenset({'item_id'}), 'review_item_count', 'review_items_truncated'),
        _capped(('sources',), frozenset({'observation_id', 'available'}), 'source_count', 'sources_truncated'))),
}


def export_offered(shortlist: dict) -> bool:
    """S30-G16: a generated current-knowledge shortlist with a readable selection of at least one candidate."""
    count = shortlist['selected_count']
    return (shortlist['status'] == 'generated' and shortlist['source_mode'] == 'current_knowledge' and type(count) is int and count > 0)


def _record(record: dict) -> dict:
    attribution = record['attribution']
    readable = isinstance(attribution, dict) and not _owner_marker(attribution)
    reviewed = attribution.get('reviewed_item_ids') if readable else None

    def field(name):
        return attribution.get(name, DAMAGED) if readable else DAMAGED
    return {'record_id': record['record_id'], 'version': record['version'], 'reviewer': field('reviewer'), 'reviewed_at': field('reviewed_at'),
            'method_version': field('method_version'),
            'reviewed_item_count': len(reviewed) if isinstance(reviewed, list) else DAMAGED,
            'translators': field('translators'), 'recorded_at': record['recorded_at'], 'purged': record['purged']}


def packet_data(packet: dict) -> dict:
    """The LR5 envelope of one ``preview`` packet (S30 AC9): capped lists, the 2,000-code-point cut and the fixed values."""
    cuts: list[str] = []
    membership = packet['membership']
    readable = isinstance(membership, list)
    records = sorted(packet['records'], key=lambda record: record['version'], reverse=True)
    review = packet['review']
    items: list[dict[str, Any]] | object | None = None
    if isinstance(review, dict) and not _owner_marker(review):
        items = [{'item_id': item.get('item_id'), 'label': item.get('label'),
                  'translation': _cut(item.get('translation'), f'review_items[{index}].translation', cuts),
                  'translator': item.get('translator'), 'ambiguity': item.get('ambiguity'), 'material_error': item.get('material_error'),
                  'error': _cut(item.get('error'), f'review_items[{index}].error', cuts),
                  'correction': _cut(item.get('correction'), f'review_items[{index}].correction', cuts)}
                 for index, item in enumerate(review['items'][:MAX_REVIEW_ITEMS])]
    elif review is not None:
        items = DAMAGED
    sources = []
    for index, source in enumerate(packet['sources'][:MAX_SOURCES]):
        texts = [{'support_id': text.get('support_id'), 'field': text.get('field'),
                  'original_text': _cut(text.get('original_text'), f'sources[{index}].texts[{position}].original_text', cuts),
                  'original_language': ORIGINAL_LANGUAGE, 'source_published_at': text.get('source_published_at')}
                 for position, text in enumerate(source.get('texts') or [])]
        sources.append({'observation_id': source['observation_id'], 'available': source['available'], 'texts': texts})
    item_count = len(review['items']) if isinstance(items, list) else 0 if items is None else DAMAGED
    return {'packet_id': packet['packet_id'], 'rubric': packet['rubric'], 'result_kind': packet['result_kind'], 'result_id': packet['result_id'],
            'exported_by': packet['exported_by'], 'exported_at': packet['exported_at'], 'available': packet['available'],
            'recording_status': packet['recording_status'],
            'membership': membership[:MAX_MEMBERSHIP] if readable else DAMAGED,
            'membership_count': len(membership) if readable else DAMAGED,
            'membership_truncated': len(membership) > MAX_MEMBERSHIP if readable else DAMAGED,
            'denominators': packet['denominators'], 'quality': packet['quality'], 'label_counts': packet['label_counts'],
            'records': [_record(record) for record in records[:MAX_RECORDS]], 'record_count': len(records),
            'records_truncated': len(records) > MAX_RECORDS,
            'review_items': items, 'review_item_count': item_count,
            'review_items_truncated': item_count > MAX_REVIEW_ITEMS if type(item_count) is int else DAMAGED,
            'sources': sources, 'source_count': len(packet['sources']), 'sources_truncated': len(packet['sources']) > MAX_SOURCES,
            'submission': SUBMISSION, 'truncated_fields': sorted(cuts)}


class LearningReads:
    """The P1 adapter over the public planning and quality owners."""

    def __init__(self, planning: CampaignPlanning, reviews: OperationalReviews, actor: Callable[[], ActorContext]):
        self.planning, self.reviews, self.actor = planning, reviews, actor

    def _guard(self, request_id: str, kind: str, campaign_id: str | None) -> Callable[[Any], None]:
        """The request rule (S30-G6): one P1 request ID names one command on one target; it runs on the owner transaction."""
        def check(connection) -> None:
            holders = (self.planning.request_holder(request_id, connection=connection)
                       | self.reviews.request_holder(request_id, connection=connection))
            if any(held != (kind, campaign_id) for held in holders):
                raise EvidenceError(LEARNING_REQUEST_CONFLICT)
        return check

    def _lock(self, request_id: str) -> Callable[[Any], None]:
        """The lock half of the request rule (S30-GF2): the request lock only, no decision; LC3 takes it first in its transaction."""
        def lock(connection) -> None:
            self.planning.request_lock(request_id, connection=connection)
        return lock

    # Reads.

    def campaign(self, context, campaign_id: str) -> ApiRead:
        """LR1: the source-free campaign context, the packet count of each shortlist and the offered actions."""
        actor = self.actor()
        found = owner_call(self.planning.context, campaign_id, actor)
        counts = owner_call(self.reviews.packet_counts, 'recommendation', [s['shortlist_id'] for s in found['shortlists']], actor)
        shortlists = [{**shortlist, 'export_offered': export_offered(shortlist), 'packet_count': counts.get(shortlist['shortlist_id'], 0)}
                      for shortlist in found['shortlists']]
        offered = {'save_plan': found['current_brief_shortlist'] and found['brief_readable'], 'add_note': found['shortlist_count'] > 0,
                   'export_packet': any(shortlist['export_offered'] for shortlist in shortlists)}
        allowed = tuple(action for action in ACTIONS if offered[action])
        data = {'campaign_id': campaign_id, 'brief': found['brief'], 'shortlists': shortlists, 'shortlist_count': found['shortlist_count'],
                'shortlists_truncated': found['shortlist_count'] > MAX_SHORTLISTS, 'plan_head': found['plan_head'],
                'note_head': found['note_head'], 'allowed_actions': list(allowed)}
        return ApiRead(marked(data), allowed_actions=allowed)

    def plans(self, context, query: tuple[str, int | None, int]) -> ApiRead:
        """LR2: one page of plan revisions, newest first; a stored value is shown in full unless it alone cannot fit (the reply rule)."""
        campaign_id, before, limit = query
        page = owner_call(self.planning.plan_page, campaign_id, self.actor(), before=before, limit=limit)
        header = {'plans': [], 'plan_count': page['plan_count'], 'next_cursor': str(MAX_HEAD)}
        budget = read_data_budget(None, ()) - len(encoded(header)) - len(encoded(unreadable()))
        plans = [_document_fits(plan, budget) for plan in marked(page['plans'])]
        data = {'plans': plans, 'plan_count': page['plan_count'],
                'next_cursor': str(plans[-1]['version']) if page['more'] and plans else None}
        return ApiRead(data)

    def notes(self, context, query: tuple[str, int | None, int]) -> ApiRead:
        """LR3: one page of decision notes, governed by the owners of the shortlists of its notes (``shortlist:<id>``)."""
        campaign_id, before, limit = query
        page = owner_call(self.planning.note_page, campaign_id, self.actor(), before=before, limit=limit)
        notes = marked(page['notes'])
        data = {'notes': notes, 'note_count': page['note_count'], 'next_cursor': str(notes[-1]['version']) if page['more'] and notes else None}
        if not notes:
            return ApiRead(data)
        return _governed_groups(data, page['owners'], {'selection': {'kind': 'learning_notes', 'campaign_id': campaign_id},
                                                       'reason': 'unavailable'})

    def packets(self, context, query: tuple[str | None, str | None, int]) -> ApiRead:
        """LR4: one page of the packets of the workspace (no synthetic packet), newest first by ``(exported_at, packet_id)``."""
        campaign, cursor, limit = query
        page = owner_call(self.reviews.packet_page, self.actor(), campaign_id=campaign, before=cursor, limit=limit)
        if page is None:
            raise invalid(INVALID_LEARNING_CURSOR)
        packets = marked(page['packets'])
        data = {'packets': packets, 'packet_count': page['packet_count'],
                'next_cursor': packets[-1]['packet_id'] if page['more'] and packets else None}
        return ApiRead(data)

    def packet(self, context, packet_id: str) -> ApiRead:
        """LR5: the packet preview envelope, governed by ``support`` and ``knowledge`` or by ``recent_x``."""
        found = owner_call(self.reviews.preview, packet_id, self.actor())
        owners = found['owners']
        data = marked(packet_data(found['packet']))
        request_time = (min(utc(owner['checked_at']) for owner in owners.values())
                        if owners and all(owner_metadata_valid(owner) for owner in owners.values()) else None)
        return compose_governed(data, owners, metadata={'selection': {'kind': 'learning_packet', 'packet_id': packet_id}, 'reason': 'unavailable'},
                                request_time=request_time)

    # Commands.

    def save_plan(self, context, command: dict) -> ApiRead:
        """LC1: append a proposed plan revision through ``CampaignPlanning.save_plan``."""
        plan = command['plan']
        document = MeasurementPlan(**{**plan, 'product_ids': tuple(plan['product_ids']), 'gaps': tuple(plan['gaps'])})
        result = owner_call(self.planning.save_plan, command['campaign_id'], command['brief_id'], command['shortlist_id'], document,
                            self.actor(), expected_version=command['expected_head'], request_id=PLAN_REQUEST + command['request_id'],
                            guard=self._guard(command['request_id'], 'plan', command['campaign_id']), post=True)
        receipt = {'status': result['status'], 'plan_id': result['plan_id'], 'version': result['version']}
        return ApiRead(receipt, receipt=receipt)

    def add_note(self, context, command: dict) -> ApiRead:
        """LC2: append a human decision note through ``CampaignPlanning.add_note``."""
        result = owner_call(self.planning.add_note, command['campaign_id'], command['shortlist_id'],
                            DecisionNote(command['text'], tuple(command['support_ids'])), self.actor(),
                            expected_version=command['expected_head'], request_id=NOTE_REQUEST + command['request_id'],
                            guard=self._guard(command['request_id'], 'note', command['campaign_id']), post=True)
        receipt = {'status': result['status'], 'note_id': result['note_id'], 'version': result['version']}
        return ApiRead(receipt, receipt=receipt)

    def export_command(self, document: dict, captures: dict) -> dict:
        """LC3 body: exactly ``request_id`` and ``payload`` (``result_kind``, ``result_id``); then the server actor must be human (S30-Q4)."""
        payload = document.get('payload')
        if set(document) != {'request_id', 'payload'} or not isinstance(payload, dict) or set(payload) != {'result_kind', 'result_id'} \
                or payload['result_kind'] not in RESULT_KINDS or not canonical(payload['result_id']):
            raise _refused()
        if self.actor().kind != 'human':
            raise p1_fault(HUMAN_ACTION_REQUIRED, post=True)
        return {'request_id': document['request_id'], 'result_kind': payload['result_kind'], 'result_id': payload['result_id']}

    def export(self, context, command: dict) -> ApiRead:
        """LC3: export one review packet through ``OperationalReviews.export_with_disposition``; no review record is written."""
        # S30-GF2: the request lock comes first in the owner transaction; the conflict decision stays at the guard.
        result = owner_call(self.reviews.export_with_disposition, command['result_kind'], command['result_id'], self.actor(),
                            request_id=PACKET_REQUEST + command['request_id'], include_synthetic=False,
                            guard=self._guard(command['request_id'], 'packet', None),
                            lock=self._lock(command['request_id']), post=True)
        if result['disposition'] == 'support_unavailable':
            raise p1_fault(REVIEW_SUPPORT_UNAVAILABLE, post=True)
        receipt = {'status': result['disposition'], 'packet_id': result['packet_id']}
        return ApiRead(receipt, receipt=receipt)

    def routes(self) -> tuple[Route, ...]:
        """LR1-LR5 and LC1-LC3, each through the S12 reply path."""
        campaign = '/learning/campaigns/(?P<campaign_id>[^/]+)'
        return (reply.read(campaign, context_query, self.campaign, SHAPES['campaign']),
                reply.read(campaign + '/plans', history_query, self.plans, SHAPES['plans']),
                reply.read(campaign + '/notes', history_query, self.notes, SHAPES['notes']),
                reply.read('/learning/packets', packets_query, self.packets, SHAPES['packets']),
                reply.read('/learning/packets/(?P<packet_id>[^/]+)', packet_query, self.packet, SHAPES['packet']),
                reply.command(campaign + '/plans', plan_command, self.save_plan, INVALID_LEARNING_PAYLOAD),
                reply.command(campaign + '/notes', note_command, self.add_note, INVALID_LEARNING_PAYLOAD),
                reply.command('/learning/packets', self.export_command, self.export, INVALID_LEARNING_PAYLOAD))
