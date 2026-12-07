"""The governed S12 reads R13 (one comparison candidate page) and R14 (one shortlist revision with one page of its selected items) (AC5, AC6, AC7, AC11).

Each read composes the campaign owner's governed view (``smi_campaigns.reads``) with
the owner validity metadata of every support row of every candidate of the
comparison, selected or not, through ``compose_governed``. Invalid owner metadata
withholds the data. Text is cut at 500 code points and account-key fields at 100,
each cut marked in ``truncated_fields``. ``data.result_statement`` has the ten AC7 keys
in every state; a value that depends on a withdrawn or unreadable input is null.

A page holds at most ``limit`` items and stops before the next item would make the
response larger than 1,048,576 bytes; it holds at least one item, and ``next_cursor``
then names its last item, so the next page starts at the first item that it did not
hold (S12-R2-C2).
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from smi_campaigns import reads as campaign_reads

from ..api.contracts import ApiRead, compose_governed, encoded, read_data_budget
from ..api.router import Route
from .commands import canonical_uuid, owner_call
from .faults import invalid
from .text import GOVERNED_CUT, cut

if TYPE_CHECKING:
    from . import DecisionWorkspace

DEFAULT_LIMIT = 20
ACCOUNT_KEY_CUT = 100
LIMITS = ('bounded_current_knowledge', 'no_audience_fee_or_sales_evidence', 'no_creator_availability', 'no_campaign_effectiveness',
          'synthetic_support_excluded')
UNRANKED_ORDER = 'unranked_order'
_LIMIT = re.compile(r'[1-9][0-9]?')
_POSITION = re.compile(r'0|[1-9][0-9]?')
_BOOLEAN = {'true': True, 'false': False}


def _one(document: dict, key: str) -> str | None:
    values = document.get(key)
    if values is None:
        return None
    if len(values) != 1:
        raise invalid()
    return values[0]


def _synthetic(document: dict) -> bool:
    value = _one(document, 'synthetic')
    if value is not None and value not in _BOOLEAN:
        raise invalid()
    return _BOOLEAN.get(value or 'false', False)


def comparison_query(document: dict, bound: int = campaign_reads.COMPARISON_PAGE_LIMIT) -> tuple[bool, int | None, int]:
    """Parse ``synthetic`` (``true``/``false``), ``cursor`` (a position or rank index 0-99) and ``limit`` (1 to ``bound``, default 20), each at most once."""
    if set(document) - {'synthetic', 'cursor', 'limit'}:
        raise invalid()
    limit, cursor = _one(document, 'limit'), _one(document, 'cursor')
    if limit is not None and (not _LIMIT.fullmatch(limit) or int(limit) > bound):
        raise invalid()
    if cursor is not None and not _POSITION.fullmatch(cursor):
        raise invalid()
    return _synthetic(document), int(cursor) if cursor is not None else None, int(limit) if limit is not None else DEFAULT_LIMIT


def _mark(holder: dict, *fields: str) -> None:
    holder['truncated_fields'] = sorted(set(holder.get('truncated_fields', ())) | set(fields))


def _cut_account(item: dict) -> None:
    """Cut each account-key field to 100 code points; the item lists ``account_key.<field>`` in ``truncated_fields``."""
    key = item.get('account_key')
    if not isinstance(key, dict) or 'state' in key:
        return
    long = [field for field, value in key.items() if isinstance(value, str) and len(value) > ACCOUNT_KEY_CUT]
    if long:
        item['account_key'] = {field: value[:ACCOUNT_KEY_CUT] if field in long else value for field, value in key.items()}
        _mark(item, *(f'account_key.{field}' for field in long))


def _cut_reason(item: dict) -> None:
    # The S10 excerpt treats ``reason`` as a code outside judgment lists; a selected item's reason is human text.
    if isinstance(item.get('reason'), str) and len(item['reason']) > GOVERNED_CUT:
        item['reason'] = item['reason'][:GOVERNED_CUT]
        _mark(item, 'reason')


def result_statement(facts: dict, *, decision: dict, selected_count: int | None, empty_reason: Any, method_version: Any,
                     ranking_profile: Any, evidence: Any, unranked: bool) -> dict[str, Any]:
    """The ten AC7 keys of one result from the owner's statement facts; every status path uses this one function."""
    freshness = facts['freshness'] or dict.fromkeys(('fresh_candidates', 'stale_candidates', 'unknown_capture_candidates'))
    return {'decision': decision,
            'population': {'candidate_count': facts['candidate_count'], 'selected_count': selected_count,
                           'excluded_count': facts['excluded_count'], 'deferred_count': facts['deferred_count'],
                           'empty_reason': empty_reason},
            'market_coverage': facts['market'], 'source_coverage': facts['source_coverage'], 'time_window': facts['time_window'],
            'method_versions': {'method_version': method_version, 'criteria_profile_version': facts['criteria_profile_version'],
                                'criteria_interpretation_id': facts['criteria_interpretation_id'],
                                'scope_compiler': facts['scope_compiler'], 'coverage_profile': facts['coverage_profile'],
                                'ranking_profile': ranking_profile},
            'evidence': evidence, 'uncertainty': sorted(set(facts['unknowns']) | set(facts['diagnostics'])),
            'freshness': {**freshness, 'checked_at': facts['decided_at']},
            'limits': [*LIMITS, *((UNRANKED_ORDER,) if unranked else ())]}


def _governed(view: dict, data: dict, metadata: dict, actions: tuple[str, ...]) -> ApiRead:
    result = compose_governed(data, view['owners'], metadata=metadata, request_time=view['checked_at'])
    return dataclasses.replace(result, allowed_actions=actions) if result.content_state == 'governed' else result


def _fitted(result: ApiRead, key: str, cursor: Callable[[list, int], str]) -> ApiRead:
    """Keep the longest prefix of ``data[key]`` that fits the response bound, at least one item (S12-R2-C2).

    ``cursor(items, held)`` gives the ``next_cursor`` after the first ``held`` items. A
    withheld read and a page that fits stay unchanged.
    """
    if result.content_state != 'governed':
        return result
    data, items = result.data, result.data[key]
    budget = read_data_budget(result.frontier or {}, result.allowed_actions)
    # A cursor is 0 to 99: the JSON '"99"' has the 4 bytes of 'null', so this header size is the largest for every cursor.
    used, held = len(encoded({**data, key: [], 'next_cursor': '99'})), 0
    for item in items:
        size = len(encoded(item)) + (1 if held else 0)
        if held and used + size > budget:
            break
        used, held = used + size, held + 1
    if held == len(items):
        return result
    return dataclasses.replace(result, data={**data, key: items[:held], 'next_cursor': cursor(items, held)})


class Governed:
    """The R13 and R14 executors over one ``DecisionWorkspace``."""

    def __init__(self, workspace: DecisionWorkspace):
        self.w = workspace

    # R13
    def comparison(self, context, query: tuple) -> ApiRead:
        comparison_id, (synthetic, cursor, limit) = query
        view = owner_call(campaign_reads.read_comparison_page, self.w.campaigns, comparison_id, self.w.reviewer(),
                          include_synthetic=synthetic, after=cursor, limit=limit)
        if view['outcome'] == 'withheld':
            return ApiRead({}, content_state='withheld', metadata=view['metadata'], request_time=view['checked_at'])
        comparison, facts = view['comparison'], view['statement']
        statement = result_statement(
            {**facts, 'decided_at': comparison['prepared_at']},
            decision={'comparison_id': comparison['comparison_id'], 'method_version': comparison['method_version'], 'ranking': 'unranked'},
            selected_count=None, empty_reason=None, method_version=comparison['method_version'], ranking_profile=None,
            evidence=facts['evidence_counts'], unranked=True)
        data = cut({**comparison, 'candidates': view['candidates'],
                    'next_cursor': str(view['next_after']) if view['next_after'] is not None else None,
                    'result_statement': statement}, GOVERNED_CUT)
        for item in data['candidates']:
            _cut_account(item)
        metadata = {'selection': {'kind': 'comparison', 'comparison_id': comparison_id}, 'reason': 'unavailable'}
        return _fitted(_governed(view, data, metadata, ('recommend', 'inspect_candidate')), 'candidates',
                       lambda items, held: str(items[held - 1]['position']))

    def _successors(self, shortlist: dict, reviewer) -> list[str]:
        """Curations that name this revision as source and the regeneration successors of its discovery completion."""
        versions = {shortlist_id: version for version, shortlist_id in shortlist['curation_successors']}
        discovery = owner_call(self.w.tasks.read_campaign_discovery, shortlist['shortlist_id'], reviewer)
        event = owner_call(self.w.inbox.read_task, discovery['task_id'], reviewer) if discovery and discovery['task_id'] else None
        if event is not None and event['campaign_discovery'] is not None:
            offer = owner_call(self.w.recommendations.offer_view, event['event_id'], reviewer)
            for action in offer['actions']:
                outcome = action['outcome']
                successor = outcome.get('shortlist_id') if isinstance(outcome, dict) and 'state' not in outcome else None
                if successor and successor not in versions:
                    versions[successor] = owner_call(campaign_reads.shortlist_identity, self.w.campaigns, successor, reviewer)['version']
        return sorted(versions, key=lambda shortlist_id: versions[shortlist_id])

    # R14
    def shortlist(self, context, query: tuple) -> ApiRead:
        shortlist_id, (synthetic, cursor, limit) = query
        reviewer = self.w.reviewer()
        view = owner_call(campaign_reads.read_shortlist_view, self.w.campaigns, shortlist_id, reviewer, include_synthetic=synthetic,
                          after=cursor, limit=limit)
        if view['outcome'] == 'withheld':
            return ApiRead({}, content_state='withheld', metadata=view['metadata'], request_time=view['checked_at'])
        shortlist, facts = dict(view['shortlist']), view['statement']
        disposition = owner_call(self.w.recommendations.disposition, shortlist_id, reviewer)
        successors = self._successors(shortlist, reviewer)
        del shortlist['curation_successors']
        next_after = shortlist.pop('next_after')
        label = campaign_reads.method_label(shortlist['method_version'])
        summary = shortlist['selection_summary']
        readable_summary = isinstance(summary, dict) and 'state' not in summary
        ranking = shortlist['ranking_assessment']
        ranking_profile = ranking.get('ranking_profile') if isinstance(ranking, dict) else None
        statement = result_statement(
            {**facts, 'decided_at': shortlist['recorded_at']},
            decision={'shortlist_id': shortlist_id, 'version': shortlist['version'], 'status': shortlist['status'], 'method_label': label,
                      'producer_kind': shortlist['actor_kind']},
            selected_count=shortlist['selected_count'], empty_reason=summary.get('empty_reason') if readable_summary else None,
            method_version=shortlist['method_version'],
            ranking_profile=ranking_profile.get('version') if isinstance(ranking_profile, dict) else None,
            evidence=facts['evidence_ids'], unranked=label == 'automated_deterministic_unranked')
        data = cut({**shortlist, 'producer': {'actor_id': shortlist['recorded_by'], 'kind': shortlist['actor_kind']},
                    'method_label': label, 'successor_shortlist_ids': successors, 'disposition': disposition,
                    'next_cursor': str(next_after) if next_after is not None else None, 'result_statement': statement}, GOVERNED_CUT)
        for item in data['selected']:
            _cut_account(item)
            _cut_reason(item)
        actions = (*(('curate',) if shortlist['version'] == shortlist['current_shortlist_version'] else ()),
                   *(('retry_discovery_admission',) if disposition['status'] == 'not_recorded' else ()), 'open_comparison')
        metadata = {'selection': {'kind': 'shortlist', 'shortlist_id': shortlist_id}, 'reason': 'unavailable'}
        # The R14 cursor is the rank index; a legacy human revision has no position.
        start = 0 if cursor is None else cursor + 1
        return _fitted(_governed(view, data, metadata, actions), 'selected', lambda items, held: str(start + held - 1))

    def routes(self) -> tuple[Route, ...]:
        """R13 and R14; parsers validate the path ID and every query key before an owner call."""
        def parse_comparison(document, captures):
            return canonical_uuid(captures['comparison_id']), comparison_query(document)

        def parse_shortlist(document, captures):
            return canonical_uuid(captures['shortlist_id']), comparison_query(document, campaign_reads.SHORTLIST_PAGE_LIMIT)
        return (Route('GET', '/comparisons/(?P<comparison_id>[^/]+)', parse_comparison, self.comparison, reasons=True),
                Route('GET', '/shortlists/(?P<shortlist_id>[^/]+)', parse_shortlist, self.shortlist, reasons=True))


def routes(workspace: DecisionWorkspace) -> tuple[Route, ...]:
    """The governed read registrations of one decision workspace."""
    return Governed(workspace).routes()
