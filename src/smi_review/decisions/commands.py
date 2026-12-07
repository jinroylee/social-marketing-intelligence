"""Parsers and executors of the eight S12 command routes R1-R8 (AC1, AC2, AC4, AC8, AC9, AC10).

Each parser checks the whole command body before any owner call: the four envelope
keys, the target, the expected head and the payload, and for R1/R2 every brief bound
and the brief total (S12-R3-C2). Every command registers through ``reply.command``, so
the whole body is storable text first, and R6 refuses repeated IDs (S12-R3 writer rule).
Executors call one owner operation, map each owner refusal with ``faults``, and return
a receipt of IDs, versions, statuses and codes only. Every command passes
``include_synthetic=False``; no body field selects an actor, a method default or a task authority.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any
import uuid

import psycopg

from smi_campaigns import Brief, Selection
from smi_campaigns import reads as campaign_reads
from smi_campaigns.contracts import CONTEXT_FIELDS
from smi_campaigns.reads import MAX_READABLE_COUNT
from smi_ingestion.evidence import EvidenceError
from smi_tasks import campaign_request_records

from ..api.contracts import ApiFault, ApiRead
from ..api.router import Route
from . import reply
from .faults import HEAD_CONFLICTS, campaign_fault, head_conflict, invalid, unavailable

if TYPE_CHECKING:
    from . import DecisionWorkspace

ENVELOPE_KEYS = frozenset({'request_id', 'target', 'expected_head', 'payload'})
HEAD_KEYS = frozenset({'brief_version', 'shortlist_version'})
METHODS = ('deterministic', 'ranked')
# AC8 brief bounds in code points (text) or entries (lists).
TEXT_BOUNDS = {'objective': 2_000, 'target_market': 2_000, 'original_input': 20_000, 'catalog_id': 100, 'brand_id': 100}
CRITERION_BOUNDS = {'id': 100, 'label': 500, 'value': 500}
ACCOUNT_FIELDS = ('platform', 'namespace', 'kind', 'native_id')
LIST_BOUNDS = {'criteria': 50, 'product_ids': 50, 'platforms': 10, 'known_accounts': 100}
ITEM_BOUNDS = {'product_ids': 100, 'platforms': 50}
CONTEXT_BOUND = 2_000


def canonical_uuid(value: Any, reason: str | None = None) -> str:
    """Return ``value`` when it is a canonical lowercase UUID string, else raise 400."""
    try:
        if isinstance(value, str) and str(uuid.UUID(value)) == value:
            return value
    except ValueError:
        pass
    raise invalid(reason)


def owner_call(operation: Callable[..., Any], *args, **options) -> Any:
    """Run one owner operation; an owner code maps by AC3, and every other failure is 503 with reason null."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise campaign_fault(error) from None
    except (psycopg.Error, OSError):
        raise unavailable() from None


def _longer(value: Any, bound: int) -> bool:
    return isinstance(value, str) and len(value) > bound


def _entries(document: dict, key: str) -> list:
    values = document.get(key)
    return values if isinstance(values, list) else []


def check_brief(document: Any, recorded_by: str) -> Brief:
    """Check every AC8 bound of a brief document, parse it with the campaign owner, then check the brief total; never cut input.

    A value or list above its bound is 400 with reason ``invalid_brief.<field>``; an
    unknown top-level key is ``invalid_brief``. Types and catalog membership stay
    with ``Brief.from_document`` and ``CampaignStore``. A brief whose exact read (R9)
    by ``recorded_by`` would pass 1 MiB is 400 ``invalid_brief`` (S12-R3-C2).
    """
    if not isinstance(document, dict) or not document.keys() <= set(campaign_reads.BRIEF_KEYS):
        raise invalid('invalid_brief')
    for key, bound in TEXT_BOUNDS.items():
        if _longer(document.get(key), bound):
            raise invalid(f'invalid_brief.{key}')
    for key, bound in LIST_BOUNDS.items():
        values = document.get(key)
        if isinstance(values, list) and (len(values) > bound or any(_longer(v, ITEM_BOUNDS.get(key, 0)) for v in values
                                                                    if key in ITEM_BOUNDS)):
            raise invalid(f'invalid_brief.{key}')
    for criterion in _entries(document, 'criteria'):
        for field, bound in CRITERION_BOUNDS.items():
            if isinstance(criterion, dict) and _longer(criterion.get(field), bound):
                raise invalid(f'invalid_brief.criterion_{field}')
    for account in _entries(document, 'known_accounts'):
        for field in ACCOUNT_FIELDS:
            if isinstance(account, dict) and _longer(account.get(field), 100):
                raise invalid(f'invalid_brief.known_account_{field}')
    context = document.get('context')
    if isinstance(context, dict) and (not context.keys() <= CONTEXT_FIELDS or any(_longer(v, CONTEXT_BOUND) for v in context.values())):
        raise invalid('invalid_brief.context')
    brief = owner_call(Brief.from_document, document)
    if not reply.brief_fits(brief.document(), recorded_by):
        raise invalid('invalid_brief')
    return brief


def _head(value: Any, minimum: int) -> int:
    # A conflict echoes the sent head, so it must stay a safe integer for the client (S12-GC1).
    if type(value) is not int or not minimum <= value <= MAX_READABLE_COUNT:
        raise invalid()
    return value


def envelope(document: dict, *, target: bool, head: str | None) -> dict:
    """Check the four command keys; ``target`` is a brief UUID or null; ``head`` is None, 'brief', 'shortlist' or 'both'."""
    if set(document) != ENVELOPE_KEYS or not isinstance(document['payload'], dict):
        raise invalid()
    if target:
        brief_id = canonical_uuid(document['target'])
    elif document['target'] is not None:
        raise invalid()
    else:
        brief_id = None
    expected = document['expected_head']
    if head is None:
        if expected is not None:
            raise invalid()
    elif head == 'brief':
        expected = _head(expected, 1)
    elif head == 'shortlist':
        expected = _head(expected, 0)
    else:
        if not isinstance(expected, dict) or set(expected) != HEAD_KEYS:
            raise invalid()
        expected = {'brief_version': _head(expected['brief_version'], 1), 'shortlist_version': _head(expected['shortlist_version'], 0)}
    return {'request_id': document['request_id'], 'brief_id': brief_id, 'expected': expected, 'payload': document['payload']}


def _interpretation(payload: dict, keys: frozenset[str]) -> str | None:
    if set(payload) != keys:
        raise invalid()
    value = payload['interpretation_id']
    return None if value is None else canonical_uuid(value)


def retry_path(shortlist_id: str) -> str:
    return f'/api/v1/shortlists/{shortlist_id}/discovery-admission'


def disposition_read(receipt: dict, disposition: dict | None, shortlist_id: str | None) -> ApiRead:
    """A command result whose ``retry_discovery_admission`` action and link exist only for ``not_recorded``."""
    retry = disposition is not None and disposition['status'] == 'not_recorded' and shortlist_id is not None
    links = {'retry_discovery_admission': retry_path(shortlist_id)} if retry and shortlist_id else {}
    return ApiRead({**receipt, 'links': links}, ('retry_discovery_admission',) if retry else (), receipt=receipt)


class Commands:
    """The R1-R8 executors over one ``DecisionWorkspace``."""

    def __init__(self, workspace: DecisionWorkspace):
        self.w = workspace

    def _heads(self, campaign_id: str) -> dict:
        return owner_call(campaign_reads.campaign_heads, self.w.campaigns, campaign_id, self.w.reviewer())

    def _conflict(self, error: EvidenceError, campaign_id: str, expected: int | dict) -> ApiFault:
        """Map a head conflict with the sent and current value of the named head; any other code by AC3."""
        head = HEAD_CONFLICTS.get(error.code)
        if head is None:
            return campaign_fault(error)
        sent = expected[head] if isinstance(expected, dict) else expected
        return head_conflict(error.code, sent, self._heads(campaign_id)[head])

    def _fenced(self, campaign_id: str, expected: int | dict, operation: Callable[..., Any], *args, **options) -> Any:
        try:
            return operation(*args, **options)
        except EvidenceError as error:
            raise self._conflict(error, campaign_id, expected) from None
        except (psycopg.Error, OSError):
            raise unavailable() from None

    def _own_request(self, request_id: str, reason: str, kinds: frozenset[str], campaign_id: str | None) -> None:
        """Refuse a request ID that another command, R5 method or campaign holds: 409 with ``reason`` (AC2).

        A record of one of ``kinds`` in ``campaign_id`` (any campaign when it is None) is this
        command's own; the owner operation then decides a replay or a changed body.
        """
        records = owner_call(campaign_request_records, self.w.campaigns, self.w.tasks, request_id)
        if any(kind not in kinds or campaign_id is not None and held != campaign_id for kind, held in records):
            raise campaign_fault(EvidenceError(reason))

    def _replay(self, campaign_id: str, request_id: str, kinds: set[str]) -> bool:
        return bool(owner_call(campaign_reads.recorded_requests, self.w.campaigns, campaign_id, request_id) & kinds)

    # R1
    def parse_start(self, document: dict, captures: dict) -> dict:
        command = envelope(document, target=False, head=None)
        if set(command['payload']) != {'brief'}:
            raise invalid()
        return {**command, 'brief': check_brief(command['payload']['brief'], self.w.reviewer().actor_id)}

    def start(self, context, command: dict) -> ApiRead:
        # An R1 replay holds one campaign record and the first brief of that same campaign.
        held = {campaign for kind, campaign in owner_call(campaign_request_records, self.w.campaigns, self.w.tasks, command['request_id'])
                if kind == 'campaign'}
        self._own_request(command['request_id'], 'campaign_request_conflict', frozenset({'campaign', 'brief'}),
                          held.pop() if len(held) == 1 else '')
        result = owner_call(self.w.campaigns.start, command['brief'], self.w.reviewer(), request_id=command['request_id'])
        receipt = {key: result[key] for key in ('status', 'campaign_id', 'brief_id', 'brief_version')}
        return ApiRead(dict(receipt), receipt=receipt)

    # R2
    def parse_revise(self, document: dict, captures: dict) -> dict:
        command = envelope(document, target=False, head='brief')
        if set(command['payload']) != {'brief'}:
            raise invalid()
        return {**command, 'campaign_id': canonical_uuid(captures['campaign_id']),
                'brief': check_brief(command['payload']['brief'], self.w.reviewer().actor_id)}

    def revise(self, context, command: dict) -> ApiRead:
        self._own_request(command['request_id'], 'campaign_request_conflict', frozenset({'brief'}), command['campaign_id'])
        result = self._fenced(command['campaign_id'], command['expected'], self.w.campaigns.revise_brief, command['campaign_id'],
                              command['brief'], self.w.reviewer(), expected_version=command['expected'], request_id=command['request_id'])
        receipt = {key: result[key] for key in ('status', 'brief_id', 'brief_version')}
        return ApiRead(dict(receipt), receipt=receipt)

    # R3
    def parse_interpret(self, document: dict, captures: dict) -> dict:
        command = envelope(document, target=True, head='brief')
        if command['payload']:
            raise invalid()
        return {**command, 'campaign_id': canonical_uuid(captures['campaign_id'])}

    def interpret(self, context, command: dict) -> ApiRead:
        self._own_request(command['request_id'], 'criteria_interpretation_request_conflict', frozenset({'interpretation'}),
                          command['campaign_id'])
        replay = self._replay(command['campaign_id'], command['request_id'], {'interpretation'})
        result = self._fenced(command['campaign_id'], command['expected'], self.w.campaigns.interpret_criteria, command['campaign_id'],
                              command['brief_id'], self.w.reviewer(), expected_version=command['expected'], request_id=command['request_id'])
        receipt = {'status': 'duplicate' if replay else result['status'], 'interpretation_id': result['interpretation_id'],
                   'reason': result['reason']}
        return ApiRead(dict(receipt), receipt=receipt)

    # R4
    def parse_compare(self, document: dict, captures: dict) -> dict:
        command = envelope(document, target=True, head='brief')
        return {**command, 'campaign_id': canonical_uuid(captures['campaign_id']),
                'interpretation_id': _interpretation(command['payload'], frozenset({'interpretation_id'}))}

    def compare(self, context, command: dict) -> ApiRead:
        campaign_id = command['campaign_id']
        self._own_request(command['request_id'], 'comparison_request_conflict', frozenset({'comparison'}), campaign_id)
        # The owner fences the target brief only; a new request also fences the sent head.
        if not self._replay(campaign_id, command['request_id'], {'comparison'}):
            current = self._heads(campaign_id)['brief_version']
            if current != command['expected']:
                raise head_conflict('brief_version_conflict', command['expected'], current)
        result = self._fenced(campaign_id, command['expected'], self.w.campaigns.prepare_current_comparison, campaign_id,
                              command['brief_id'], self.w.automation, request_id=command['request_id'], include_synthetic=False,
                              interpretation_id=command['interpretation_id'])
        # The owner digest holds no head. A saved comparison was fenced on the version of its target brief,
        # so a replay with another head is a changed body (S12-R1-C1).
        if result['status'] == 'duplicate' and self._brief_version(command['brief_id']) != command['expected']:
            raise campaign_fault(EvidenceError('comparison_request_conflict'))
        receipt = {'status': result['status'], 'comparison_id': result['comparison_id']}
        return ApiRead(dict(receipt), receipt=receipt)

    # R5
    def parse_recommend(self, document: dict, captures: dict) -> dict:
        command = envelope(document, target=True, head='both')
        payload = command['payload']
        if set(payload) - {'method', 'interpretation_id'}:
            raise invalid()
        if not isinstance(payload.get('method'), str) or payload['method'] not in METHODS:
            raise invalid('invalid_recommendation_method')
        if 'interpretation_id' not in payload:
            raise invalid()
        return {**command, 'campaign_id': canonical_uuid(captures['campaign_id']), 'method': payload['method'],
                'interpretation_id': _interpretation(payload, frozenset({'method', 'interpretation_id'}))}

    def recommend(self, context, command: dict) -> ApiRead:
        expected = command['expected']
        ranked = command['method'] == 'ranked'
        self._own_request(command['request_id'], 'ranking_request_conflict' if ranked else 'shortlist_request_conflict',
                          frozenset({'ranking' if ranked else 'shortlist'}), command['campaign_id'])
        result = self._fenced(command['campaign_id'], expected, self.w.recommendations.recommend_with_disposition, command['campaign_id'],
                              command['brief_id'], self.w.automation, ranked=ranked,
                              expected_brief_version=expected['brief_version'], expected_shortlist_version=expected['shortlist_version'],
                              request_id=command['request_id'], interpretation_id=command['interpretation_id'], include_synthetic=False)
        saved, disposition = result['saved'], result['disposition']
        status = 'duplicate' if result['replay'] else saved['status']
        shortlist_id = saved.get('shortlist_id')
        if command['method'] == 'deterministic':
            receipt = {'status': status, 'shortlist_id': shortlist_id, 'version': saved['version'], 'disposition': disposition}
        else:
            version = owner_call(campaign_reads.shortlist_identity, self.w.campaigns, shortlist_id, self.w.reviewer())['version'] if shortlist_id else None
            receipt = {'status': status, 'assessment_id': saved['assessment_id'], 'shortlist_id': shortlist_id, 'version': version,
                       'reason': saved['reason'], 'disposition': disposition}
        return disposition_read(receipt, disposition, shortlist_id)

    # R6
    def parse_curate(self, document: dict, captures: dict) -> dict:
        command = envelope(document, target=False, head='shortlist')
        payload = command['payload']
        if payload.get('confirmed') is not True:
            raise invalid('human_review_acknowledgement_required')
        if set(payload) != {'selections', 'confirmed'} or not isinstance(payload['selections'], list):
            raise invalid()
        # Without repeats both lists are bounded by the candidate's own evidence IDs and unknown codes (S12-R3-C1).
        if any(isinstance(item, dict) and (reply.repeats(item.get('support_ids')) or reply.repeats(item.get('acknowledged_unknowns')))
               for item in payload['selections']):
            raise invalid('invalid_selection')
        selections = tuple(owner_call(Selection.from_document, item) for item in payload['selections'])
        return {**command, 'shortlist_id': canonical_uuid(captures['shortlist_id']), 'selections': selections}

    def curate(self, context, command: dict) -> ApiRead:
        reviewer = self.w.reviewer()
        source = owner_call(campaign_reads.shortlist_identity, self.w.campaigns, command['shortlist_id'], reviewer)
        self._own_request(command['request_id'], 'shortlist_request_conflict', frozenset({'shortlist'}), source['campaign_id'])
        try:
            result = self.w.campaigns.save_shortlist(source['comparison_id'], command['selections'], reviewer, confirmed=True,
                expected_version=command['expected'], request_id=command['request_id'], include_synthetic=False,
                source_shortlist_id=command['shortlist_id'])
        except EvidenceError as error:
            # The brief head of a curation is the brief that the source revision pinned.
            pinned = {'shortlist_version': command['expected'],
                      'brief_version': self._brief_version(source['brief_id']) if error.code == 'brief_version_conflict' else 0}
            raise self._conflict(error, source['campaign_id'], pinned) from None
        except (psycopg.Error, OSError):
            raise unavailable() from None
        receipt = {key: result[key] for key in ('status', 'shortlist_id', 'version')}
        return ApiRead(dict(receipt), receipt=receipt)

    def _brief_version(self, brief_id: str) -> int:
        return owner_call(campaign_reads.read_brief, self.w.campaigns, brief_id, self.w.reviewer())['version']

    # R7
    def parse_admit(self, document: dict, captures: dict) -> dict:
        command = envelope(document, target=False, head=None)
        if command['payload']:
            raise invalid()
        return {**command, 'shortlist_id': canonical_uuid(captures['shortlist_id'])}

    def admit(self, context, command: dict) -> ApiRead:
        # R7 records no request; any record of its request ID belongs to another command.
        self._own_request(command['request_id'], 'shortlist_request_conflict', frozenset(), None)
        disposition = owner_call(self.w.recommendations.admit, command['shortlist_id'], self.w.automation)
        return disposition_read({'disposition': disposition}, disposition, command['shortlist_id'])

    # R8
    def parse_accept(self, document: dict, captures: dict) -> dict:
        command = envelope(document, target=True, head='both')
        return {**command, 'event_id': canonical_uuid(captures['event_id']),
                'interpretation_id': _interpretation(command['payload'], frozenset({'interpretation_id'}))}

    def accept(self, context, command: dict) -> ApiRead:
        reviewer, expected, request_id = self.w.reviewer(), command['expected'], command['request_id']
        self._own_request(request_id, 'campaign_regeneration_request_conflict', frozenset({'regeneration'}), None)
        try:
            self.w.recommendations.read_regeneration(request_id, reviewer)
            replay = True
        except EvidenceError:
            replay = False
        if not replay:
            # A new request with stale heads is refused before the owner records the request body.
            campaign = owner_call(self.w.recommendations.regeneration_offer, command['event_id'], reviewer)['campaign']
            current = {'brief_version': campaign['briefs'][0]['version'], 'shortlist_version': campaign['shortlist_version']}
            if current['brief_version'] != expected['brief_version'] or campaign['briefs'][0]['id'] != command['brief_id']:
                raise head_conflict('brief_version_conflict', expected['brief_version'], current['brief_version'])
            if current['shortlist_version'] != expected['shortlist_version']:
                raise head_conflict('shortlist_version_conflict', expected['shortlist_version'], current['shortlist_version'])
            campaign_id = campaign['campaign_id']
        else:
            campaign_id = None
        try:
            outcome = self.w.recommendations.regenerate(command['event_id'], reviewer, producer=self.w.automation,
                brief_id=command['brief_id'], expected_brief_version=expected['brief_version'],
                expected_shortlist_version=expected['shortlist_version'], request_id=request_id,
                interpretation_id=command['interpretation_id'], include_synthetic=False)
        except EvidenceError as error:
            if campaign_id is None or error.code not in HEAD_CONFLICTS:
                raise campaign_fault(error) from None
            raise self._conflict(error, campaign_id, expected) from None
        except (psycopg.Error, OSError):
            raise unavailable() from None
        successor = outcome.get('shortlist_id')
        disposition = owner_call(self.w.recommendations.disposition, successor, self.w.automation) if successor else None
        receipt = {'status': 'duplicate' if replay or outcome['status'] == 'duplicate' else outcome['status'],
                   'regeneration_request_id': outcome.get('request_id', request_id), 'successor_shortlist_id': successor,
                   'reason': outcome.get('reason'), 'disposition': disposition}
        return disposition_read(receipt, disposition, successor)

    def routes(self) -> tuple[Route, ...]:
        """R1-R8; each S12 route reports ``error.reason`` on every refusal, and text that storage cannot keep is refused first."""
        command = reply.command
        return (command('/campaigns', self.parse_start, self.start, 'invalid_brief'),
                command('/campaigns/(?P<campaign_id>[^/]+)/briefs', self.parse_revise, self.revise, 'invalid_brief'),
                command('/campaigns/(?P<campaign_id>[^/]+)/interpretations', self.parse_interpret, self.interpret),
                command('/campaigns/(?P<campaign_id>[^/]+)/comparisons', self.parse_compare, self.compare),
                command('/campaigns/(?P<campaign_id>[^/]+)/recommendations', self.parse_recommend, self.recommend),
                command('/shortlists/(?P<shortlist_id>[^/]+)/curations', self.parse_curate, self.curate, 'invalid_selection'),
                command('/shortlists/(?P<shortlist_id>[^/]+)/discovery-admission', self.parse_admit, self.admit),
                command('/regeneration-offers/(?P<event_id>[^/]+)/accept', self.parse_accept, self.accept))
