"""The source-free S12 reads R9, R10, R11, R12, R15-R19 (AC8, AC10, AC16 and the S12 parity rules).

Each read composes public owner reads, writes nothing, cuts text at 2,000 code
points (``text.cut``) and keeps ``document.original_input`` of R9 uncut. History pages
take a decimal version cursor (R10, R11) or the last interpretation or comparison ID
(R17, R19). Each read registers through ``reply.read``, so its reply fits 1 MiB
(S12-R3-B1). R15 lists the 20 newest succeeded interpretations and the 20 newest actions
with their counts (S12-R3-B3); R18 lists at most 50 catalogs and at most 50 brands,
products, topics and markers of one catalog (S12-P4), and R19 the 20 newest ranking
assessments, each with its count.
"""

from __future__ import annotations

import re
import uuid
from typing import TYPE_CHECKING

import psycopg

from smi_campaigns import reads as campaign_reads
from smi_ingestion.evidence import EvidenceError
from smi_knowledge.extraction import CAPTION_MARKERS
from smi_tasks.campaigns import REGENERATION_UNREADABLE

from ..api.contracts import ApiRead
from ..api.router import Route
from . import reply
from .commands import TEXT_BOUNDS, canonical_uuid, owner_call
from .faults import campaign_fault, invalid, unavailable
from .text import cut

if TYPE_CHECKING:
    from . import DecisionWorkspace

DEFAULT_LIMIT = 20
OFFER_LIST_LIMIT = 20
CATALOG_LIST_LIMIT = 50
_LIMIT = re.compile(r'[1-9][0-9]?')
# The capped header lists (S12-gate8): each stays a list under the reply budget, with its identity keys.
_INTERPRETATIONS = reply.CappedList(('interpretations',), frozenset({'interpretation_id'}), 'interpretation_count', 'interpretations_truncated')
_OFFER_LISTS = (reply.CappedList(('campaign', 'interpretations'), frozenset({'interpretation_id'}), 'interpretation_count',
                                 'interpretations_truncated'),
                reply.CappedList(('actions',), frozenset({'request_id'}), 'action_count', 'actions_truncated'))
_CATALOGS = (reply.CappedList(('catalogs',), frozenset({'catalog_id'}), 'catalog_count', 'catalogs_truncated'),
             reply.CappedList(('brands',), frozenset({'brand_id'}), 'brand_count', 'brands_truncated'),
             reply.CappedList(('products',), frozenset({'product_id', 'brand_id'}), 'product_count', 'products_truncated'),
             reply.CappedList(('topics',), frozenset({'topic_id'}), 'topic_count', 'topics_truncated'),
             reply.CappedList(('markers',), frozenset({'marker'}), 'marker_count', 'markers_truncated'))
_RANKINGS = reply.CappedList(('ranking_assessments',), frozenset({'assessment_id', 'comparison_id', 'shortlist_id'}),
                             'ranking_assessment_count', 'ranking_assessments_truncated')


def _one(document: dict, key: str) -> str | None:
    values = document.get(key)
    if values is None:
        return None
    if len(values) != 1:
        raise invalid()
    return values[0]


def page_query(document: dict, *, version_cursor: bool) -> tuple[str | int | None, int]:
    """Parse ``cursor`` and ``limit`` (1-50, default 20); a version cursor is 1 to 2,147,483,647, else an interpretation UUID."""
    if set(document) - {'cursor', 'limit'}:
        raise invalid()
    limit, raw = _one(document, 'limit'), _one(document, 'cursor')
    if limit is not None and (not _LIMIT.fullmatch(limit) or int(limit) > campaign_reads.HISTORY_LIMIT):
        raise invalid()
    cursor: str | int | None = None
    if raw is not None and version_cursor:
        cursor = reply.decimal_cursor(raw, 1)
    elif raw is not None:
        cursor = canonical_uuid(raw)
    return cursor, int(limit) if limit is not None else DEFAULT_LIMIT


def _no_query(document: dict) -> None:
    if document:
        raise invalid()


def options_query(document: dict) -> str | None:
    """Parse the optional R18 ``catalog_id``: one value that is not blank and has at most 100 code points."""
    if set(document) - {'catalog_id'}:
        raise invalid()
    catalog_id = _one(document, 'catalog_id')
    if catalog_id is not None and (not catalog_id.strip() or len(catalog_id) > TEXT_BOUNDS['catalog_id']):
        raise invalid()
    return catalog_id


def _capped(name: str, count: str, items: list) -> dict:
    """A catalog list of R18: the first 50 items, the count and the truncated flag."""
    return {name: items[:CATALOG_LIST_LIMIT], count: len(items), f'{name}_truncated': len(items) > CATALOG_LIST_LIMIT}


class History:
    """The source-free S12 read executors over one ``DecisionWorkspace``."""

    def __init__(self, workspace: DecisionWorkspace):
        self.w = workspace

    # R9
    def brief(self, context, brief_id: str) -> ApiRead:
        reviewer = self.w.reviewer()
        found = owner_call(campaign_reads.read_brief, self.w.campaigns, brief_id, reviewer)
        checked_at = found.pop('checked_at')
        found['interpretation_route'] = owner_call(self.w.campaigns.interpretation_capability, reviewer)
        data = reply.brief_data(found)
        current = data['version'] == data['current_brief_version']
        return ApiRead(data, reply.R9_ACTIONS if current else (), request_time=checked_at)

    # R10
    def briefs(self, context, query: tuple) -> ApiRead:
        campaign_id, (cursor, limit) = query
        page = owner_call(campaign_reads.brief_page, self.w.campaigns, campaign_id, self.w.reviewer(), before=cursor, limit=limit)
        data = {'briefs': page['briefs'], 'next_cursor': str(page['next_before']) if page['next_before'] else None}
        return ApiRead(cut(data), request_time=page['checked_at'])

    # R11
    def shortlists(self, context, query: tuple) -> ApiRead:
        campaign_id, (cursor, limit) = query
        page = owner_call(campaign_reads.shortlist_page, self.w.campaigns, campaign_id, self.w.reviewer(), before=cursor, limit=limit)
        data = {'shortlists': page['shortlists'], 'next_cursor': str(page['next_before']) if page['next_before'] else None}
        return ApiRead(cut(data), request_time=page['checked_at'])

    # R12
    def interpretation(self, context, interpretation_id: str) -> ApiRead:
        reviewer = self.w.reviewer()
        found = owner_call(campaign_reads.read_interpretation_view, self.w.campaigns, interpretation_id, reviewer)
        brief = owner_call(campaign_reads.read_brief, self.w.campaigns, found['brief_id'], reviewer)
        profile = found['executable_profile']
        # A readable profile has a criteria list; an unreadable one stays one unreadable value (S12-R1-C6).
        generated = ([c for c in profile['criteria'] if c.get('basis') == 'model_generated'] if isinstance(profile.get('criteria'), list)
                     else profile) if isinstance(profile, dict) else []
        human = brief['document'].get('criteria') if 'objective' in brief['document'] else brief['document']
        selectable = found['status'] == 'succeeded' and found['brief_version'] == brief['current_brief_version']
        data = {'interpretation_id': found['interpretation_id'], 'campaign_id': found['campaign_id'], 'brief_id': found['brief_id'],
                'brief_version': found['brief_version'], 'status': found['status'], 'reason': found['reason'],
                'human_criteria': human, 'generated_criteria': generated, 'producer': found['generated_by'],
                'configuration': found['configuration'], 'operation_id': found['operation_id'], 'usage': found['usage'],
                'recorded_at': found['recorded_at'], 'finished_at': found['finished_at'], 'selectable': selectable}
        return ApiRead(cut(data), ('select_interpretation',) if selectable else ())

    # R15
    def offer(self, context, event_id: str) -> ApiRead:
        offer = owner_call(self.w.recommendations.offer_view, event_id, self.w.reviewer())
        event, campaign = offer['event'], offer['campaign']
        successor = next((a['outcome']['shortlist_id'] for a in offer['actions']
                          if isinstance(a['outcome'], dict) and a['outcome'].get('shortlist_id')), None)
        # The owner lists both oldest first; R15 shows the 20 newest of each, newest first.
        interpretations, actions = campaign['interpretations'], offer['actions']
        data = {'event_id': event['event_id'], 'task_id': event['task_id'], 'outcome': event['outcome'],
                'source_shortlist_id': offer['source_shortlist_id'], 'method': 'ranked' if offer['ranked'] else 'deterministic',
                'campaign': {**{key: campaign[key] for key in ('campaign_id', 'brief_version', 'shortlist_version', 'brief_id')},
                             'interpretations': interpretations[::-1][:OFFER_LIST_LIMIT], 'interpretation_count': len(interpretations),
                             'interpretations_truncated': len(interpretations) > OFFER_LIST_LIMIT},
                'successor_shortlist_id': successor,
                'actions': [{key: a[key] for key in ('request_id', 'initiator', 'producer', 'recorded_at', 'outcome')}
                            for a in actions[::-1][:OFFER_LIST_LIMIT]],
                'action_count': len(actions), 'actions_truncated': len(actions) > OFFER_LIST_LIMIT}
        offered = event['campaign_discovery']['regeneration_href'] is not None and successor is None
        return ApiRead(cut(data), ('accept_regeneration',) if offered else ())

    # R16
    def regeneration(self, context, request_id: str) -> ApiRead:
        return ApiRead(cut(owner_call(self.w.recommendations.read_regeneration, request_id, self.w.reviewer())))

    # R17
    def interpretations(self, context, query: tuple) -> ApiRead:
        brief_id, (cursor, limit) = query
        page = owner_call(campaign_reads.interpretation_page, self.w.campaigns, brief_id, self.w.reviewer(), after=cursor, limit=limit)
        return ApiRead(cut({'interpretations': page['interpretations'], 'next_cursor': page['next_after']}), request_time=page['checked_at'])

    # R18
    def brief_options(self, context, catalog_id: str | None) -> ApiRead:
        """The catalogs of a new brief and the choices of one catalog (R18, S12-P1, S12-P4).

        ``default_catalog_id`` is the configured one, else the first registered. The brands,
        products and topics are of ``catalog_id``, else of the default when it is registered;
        an unknown ``catalog_id`` is 404. Names come from the catalog; aliases are not sent.
        """
        reviewer = self.w.reviewer()
        catalogs = owner_call(self.w.knowledge.list_catalogs, reviewer)
        default = self.w.default_catalog_id or (catalogs[0]['catalog_id'] if catalogs else None)
        chosen = catalog_id or (default if any(c['catalog_id'] == default for c in catalogs) else None)
        document = self._catalog(chosen, reviewer) if chosen is not None else {'brands': [], 'products': [], 'topics': []}
        data = {'default_catalog_id': default,
                **_capped('catalogs', 'catalog_count', [{'catalog_id': c['catalog_id']} for c in catalogs]),
                'catalog_id': chosen,
                **_capped('brands', 'brand_count', [{'brand_id': b['id'], 'name': b['name']} for b in document['brands']]),
                **_capped('products', 'product_count', [{'product_id': p['id'], 'name': p['name'], 'brand_id': p['brand_id'],
                                                         'specificity': p['specificity']} for p in document['products']]),
                **_capped('topics', 'topic_count', [{'topic_id': t['id'], 'name': t['name']} for t in document['topics']]),
                **_capped('markers', 'marker_count', [{'marker': marker} for marker in CAPTION_MARKERS])}
        return ApiRead(cut(data))

    def _catalog(self, catalog_id: str, reviewer) -> dict:
        """The stored catalog document; an unknown catalog is 404, and a stored document that fails the owner check is 503."""
        try:
            return self.w.knowledge.catalog(catalog_id, reviewer).document
        except EvidenceError as error:
            # The request is valid; only a catalog that the owner cannot read is a server-side failure.
            raise (campaign_fault(error) if error.code == 'knowledge_catalog_not_found' else unavailable()) from None
        except (psycopg.Error, OSError):
            raise unavailable() from None

    # R19
    def comparisons(self, context, query: tuple) -> ApiRead:
        """The comparisons of one campaign, newest first, and its 20 newest ranking assessments with their count (S12-P2, S12-P3)."""
        campaign_id, (cursor, limit) = query
        page = owner_call(campaign_reads.comparison_page, self.w.campaigns, campaign_id, self.w.reviewer(), after=cursor, limit=limit)
        assessments, count = page['ranking_assessments'], page['ranking_assessment_count']
        data = {'comparisons': page['comparisons'], 'next_cursor': page['next_after'], 'ranking_assessments': assessments,
                'ranking_assessment_count': count, 'ranking_assessments_truncated': count > len(assessments)}
        return ApiRead(cut(data), request_time=page['checked_at'])

    def routes(self) -> tuple[Route, ...]:
        """R9-R12 and R15-R19; parsers validate every path ID and query key before an owner call."""
        def exact(capture):
            def parse(document, captures):
                _no_query(document)
                return canonical_uuid(captures[capture])
            return parse

        def paged(capture, version_cursor):
            def parse(document, captures):
                return canonical_uuid(captures[capture]), page_query(document, version_cursor=version_cursor)
            return parse

        brief, shortlist = campaign_reads.CAMPAIGN_BRIEF_UNREADABLE, campaign_reads.SHORTLIST_UNREADABLE
        longest_version, longest_id = str(reply.MAX_CURSOR), str(uuid.UUID(int=0))

        def version(query, items, held):
            return str(items[held - 1]['version'])

        return (reply.read('/briefs/(?P<brief_id>[^/]+)', exact('brief_id'), self.brief, reply.ReplyShape(brief, lists=(_INTERPRETATIONS,))),
                reply.read('/campaigns/(?P<campaign_id>[^/]+)/briefs', paged('campaign_id', True), self.briefs,
                           reply.ReplyShape(brief, 'briefs', brief, version, longest_version)),
                reply.read('/campaigns/(?P<campaign_id>[^/]+)/shortlists', paged('campaign_id', True), self.shortlists,
                           reply.ReplyShape(shortlist, 'shortlists', shortlist, version, longest_version)),
                reply.read('/interpretations/(?P<interpretation_id>[^/]+)', exact('interpretation_id'), self.interpretation,
                           reply.ReplyShape(brief)),
                reply.read('/regeneration-offers/(?P<event_id>[^/]+)', exact('event_id'), self.offer,
                           reply.ReplyShape(REGENERATION_UNREADABLE, lists=_OFFER_LISTS)),
                reply.read('/regenerations/(?P<request_id>[^/]+)', exact('request_id'), self.regeneration,
                           reply.ReplyShape(REGENERATION_UNREADABLE)),
                reply.read('/briefs/(?P<brief_id>[^/]+)/interpretations', paged('brief_id', False), self.interpretations,
                           reply.ReplyShape(brief, 'interpretations', brief, lambda query, items, held: items[held - 1]['interpretation_id'],
                                            longest_id)),
                reply.read('/brief-options', lambda document, captures: options_query(document), self.brief_options,
                           reply.ReplyShape(brief, lists=_CATALOGS)),
                reply.read('/campaigns/(?P<campaign_id>[^/]+)/comparisons', paged('campaign_id', False), self.comparisons,
                           reply.ReplyShape(campaign_reads.COMPARISON_UNREADABLE, 'comparisons', campaign_reads.COMPARISON_UNREADABLE,
                                            lambda query, items, held: items[held - 1]['comparison_id'], longest_id, lists=(_RANKINGS,))))
