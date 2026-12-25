"""Source-free campaign index/overview reads and the governed evidence of one comparison candidate.

These functions implement the public ``CampaignStore`` ports ``campaign_page``,
``read_campaign_overview`` and ``read_candidate_evidence``. Stored JSON is decoded
from its text form so that tampered documents (huge integers, deep nesting) become
documented ``unreadable`` items instead of driver or loader exceptions.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from contextlib import nullcontext
from datetime import datetime
from typing import TYPE_CHECKING, Any

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext, EvidenceSetReader
from smi_ingestion.stored_json import DAMAGED, cut_deep, marked_loads
from smi_ingestion.support import IngestedEvidence, SupportReference
from smi_knowledge import KnowledgeQueries, KnowledgeStore

if TYPE_CHECKING:
    from .store import CampaignStore

PAGE_LIMIT = 100
MEMBER_LIMIT = 100
JUDGMENT_STATES = frozenset({'satisfied', 'not_satisfied_on_evidence', 'unknown'})
# Stored campaign documents, profiles, bodies and account keys nest a few levels; deeper values are unreadable.
STORED_DEPTH = 32
_UNREADABLE: Any = object()

# Member reasons, the selection exclusion code and unreadable codes of the inspector read.
SOURCE_POLICY_DENIED = 'source_policy_denied'
SUPERSEDED_REVIEW_REQUIRED = 'superseded_review_required'
SOURCE_POLICY_UNREADABLE = 'source_policy_unreadable'
SYNTHETIC_EVIDENCE_EXCLUDED = 'synthetic_evidence_excluded'
CAMPAIGN_BRIEF_UNREADABLE = 'campaign_brief_unreadable'
CANDIDATE_BODY_UNREADABLE = 'candidate_body_unreadable'
CANDIDATE_IDENTITY_UNREADABLE = 'candidate_identity_unreadable'


def _too_deep(value: Any) -> bool:
    pending = [(value, 1)]
    while pending:
        item, depth = pending.pop()
        if isinstance(item, (dict, list)):
            if depth > STORED_DEPTH:
                return True
            pending.extend((child, depth + 1) for child in (item.values() if isinstance(item, dict) else item))
    return False


def _decode(raw: Any) -> Any:
    """Decode stored JSON text; a value the loader cannot represent or nested deeper than ``STORED_DEPTH`` is unreadable."""
    if raw is None:
        return None
    try:
        value = json.loads(raw)
    except (ValueError, RecursionError, TypeError):
        return _UNREADABLE
    return _UNREADABLE if _too_deep(value) else value


def _strings(value: Any, *keys: str) -> bool:
    return isinstance(value, dict) and all(isinstance(value.get(key), str) for key in keys)


def _readable_brief(document: Any) -> bool:
    return (_strings(document, 'objective', 'brand_id', 'target_market', 'catalog_id')
            and isinstance(document.get('criteria'), list)
            and all(_strings(c, 'id', 'label', 'kind', 'operator', 'unknown_handling') and type(c.get('required')) is bool
                    and (c.get('value') is None or isinstance(c.get('value'), str)) for c in document['criteria']))


def _readable_body(body: Any) -> bool:
    return (isinstance(body, dict) and isinstance(body.get('judgments'), list) and isinstance(body.get('unknowns'), list)
            and all(isinstance(u, str) for u in body['unknowns'])
            and all(_strings(j, 'criterion_id', 'label', 'unknown_handling', 'review_status', 'state') and j['state'] in JUDGMENT_STATES
                    and type(j.get('required')) is bool and isinstance(j.get('support_ids'), list)
                    and ('reason' not in j or isinstance(j['reason'], str))
                    and all(isinstance(s, str) for s in j['support_ids']) for j in body['judgments']))


def _readable_account(key: Any) -> bool:
    return _strings(key, 'platform', 'namespace', 'kind', 'native_id') and len(key) == 4


def _uuid(value: Any) -> bool:
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def campaign_page(store: CampaignStore, actor: ActorContext, *, after=None, limit: int = 25) -> dict[str, Any]:
    """Return one keyset page of campaign heads in ``created_at`` descending, ``id`` ascending order.

    ``after`` is ``None`` or ``(created_at, campaign_id)`` of the last item already
    returned; ``limit`` is 1-100. Bad bounds raise ``invalid_campaign_page`` before
    any database access. A campaign whose current brief document fails the detail's
    document rule (``_readable_brief``) is ``{campaign_id, unreadable: 'campaign_brief_unreadable'}``. The result also
    carries the transaction database time and the keyset of the last item.
    """
    actor.require_workspace(store.workspace_id)
    if type(limit) is not int or not 1 <= limit <= PAGE_LIMIT:
        raise EvidenceError('invalid_campaign_page')
    if after is not None and (not isinstance(after, tuple) or len(after) != 2 or not isinstance(after[0], datetime)
                              or after[0].utcoffset() is None or not _uuid(after[1])):
        raise EvidenceError('invalid_campaign_page')
    query = ('SELECT c.id,c.created_at,c.owner_id,c.brief_version,c.shortlist_version,b.document::text AS document '
             'FROM campaigns c JOIN campaign_briefs b ON b.campaign_id=c.id AND b.version=c.brief_version WHERE c.workspace_id=%s ')
    parameters: list[Any] = [store.workspace_id]
    if after is not None:
        query += 'AND (c.created_at<%s OR (c.created_at=%s AND c.id>%s)) '
        parameters += [after[0], after[0], after[1]]
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        rows = connection.execute(query + 'ORDER BY c.created_at DESC,c.id LIMIT %s', (*parameters, limit + 1)).fetchall()
    items = []
    for row in rows[:limit]:
        document = _decode(row['document'])
        if not _readable_brief(document):
            items.append({'campaign_id': str(row['id']), 'unreadable': CAMPAIGN_BRIEF_UNREADABLE})
            continue
        items.append({'campaign_id': str(row['id']), 'created_at': row['created_at'].isoformat(), 'owner_id': row['owner_id'],
                      'brief_version': row['brief_version'], 'shortlist_version': row['shortlist_version'],
                      'objective': document['objective'], 'brand_id': document['brand_id'], 'target_market': document['target_market']})
    last = rows[limit - 1] if len(rows) > limit else None
    return {'campaigns': items, 'checked_at': checked_at,
            'next_after': (last['created_at'], str(last['id'])) if last is not None else None}


def read_campaign_overview(store: CampaignStore, campaign_id: str, actor: ActorContext) -> dict[str, Any]:
    """Reopen campaign heads, brief history, comparison candidates and shortlist metadata.

    Source-free: no governed owner read, no purge and no write. Candidate lists hold
    only ``candidate_id`` and ``position``. A brief whose document or profile cannot
    be read is ``{id, version, unreadable}``. ``checked_at`` is the transaction time.
    """
    actor.require_workspace(store.workspace_id)
    if not _uuid(campaign_id):
        raise EvidenceError('campaign_not_found')
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        campaign = connection.execute('SELECT * FROM campaigns WHERE id=%s AND workspace_id=%s',
                                      (campaign_id, store.workspace_id)).fetchone()
        if campaign is None:
            raise EvidenceError('campaign_not_found')
        briefs = connection.execute('SELECT id,version,document::text AS document,executable_profile::text AS profile,recorded_by,recorded_at '
                                    'FROM campaign_briefs WHERE campaign_id=%s ORDER BY version', (campaign_id,)).fetchall()
        comparisons = connection.execute('SELECT id,brief_id,prepared_at,prepared_by,knowledge_query_result_id FROM comparison_drafts '
                                         'WHERE campaign_id=%s ORDER BY prepared_at,id', (campaign_id,)).fetchall()
        candidates = connection.execute('SELECT c.id,c.comparison_id,c.position FROM comparison_candidates c JOIN comparison_drafts d '
                                        'ON d.id=c.comparison_id WHERE d.campaign_id=%s ORDER BY c.position,c.id', (campaign_id,)).fetchall()
        shortlists = connection.execute('SELECT id,comparison_id,brief_id,version,status,recorded_by,actor_kind,method_version,'
                                        'source_shortlist_id,recorded_at FROM shortlist_revisions WHERE campaign_id=%s ORDER BY version',
                                        (campaign_id,)).fetchall()
    brief_items = []
    for brief in briefs:
        document, profile = _decode(brief['document']), _decode(brief['profile'])
        if not _readable_brief(document) or profile is _UNREADABLE or not (profile is None or isinstance(profile, dict)):
            brief_items.append({'id': str(brief['id']), 'version': brief['version'], 'unreadable': CAMPAIGN_BRIEF_UNREADABLE})
            continue
        brief_items.append({'id': str(brief['id']), 'version': brief['version'], 'document': document, 'executable_profile': profile,
                            'recorded_by': brief['recorded_by'], 'recorded_at': brief['recorded_at'].isoformat()})
    return {'campaign_id': campaign_id, 'owner_id': campaign['owner_id'], 'created_at': campaign['created_at'].isoformat(),
            'brief_version': campaign['brief_version'], 'shortlist_version': campaign['shortlist_version'], 'briefs': brief_items,
            'comparisons': [{'id': str(c['id']), 'brief_id': str(c['brief_id']), 'prepared_at': c['prepared_at'].isoformat(),
                             'prepared_by': c['prepared_by'],
                             'source_mode': 'frozen_dataset' if c['knowledge_query_result_id'] is None else 'current_knowledge',
                             'candidates': [{'candidate_id': str(k['id']), 'position': k['position']} for k in candidates
                                            if k['comparison_id'] == c['id']]} for c in comparisons],
            'shortlists': [{'id': str(s['id']), 'comparison_id': str(s['comparison_id']), 'brief_id': str(s['brief_id']),
                            'version': s['version'], 'status': s['status'], 'recorded_by': s['recorded_by'], 'actor_kind': s['actor_kind'],
                            'method_version': s['method_version'],
                            'source_shortlist_id': str(s['source_shortlist_id']) if s['source_shortlist_id'] else None,
                            'recorded_at': s['recorded_at'].isoformat()} for s in shortlists],
            'checked_at': checked_at}


def campaign_validity(connection, candidate_id: str) -> dict[str, Any]:
    """Return the campaigns owner metadata of one candidate in the caller transaction.

    ``checked_at`` is the transaction database time; ``frontier`` is an opaque
    digest of the candidate's purge state (its stored body present or purged);
    ``expiries`` is empty because campaign records have no display deadline.
    """
    checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
    purged = connection.execute('SELECT body IS NULL AS purged FROM comparison_candidates WHERE id=%s', (candidate_id,)).fetchone()['purged']
    return {'checked_at': checked_at, 'frontier': hashlib.sha256(json.dumps([candidate_id, purged]).encode()).hexdigest(), 'expiries': []}


def _owner(result: Any) -> dict[str, Any]:
    """Project the metadata of one owner result as returned; the composer checks every value."""
    if not isinstance(result, dict):
        return {'checked_at': None, 'frontier': None, 'expiries': None}
    return {'checked_at': result.get('checked_at'), 'frontier': result.get('frontier'), 'expiries': result.get('expiries')}


def _withheld(candidate_id: str, checked_at: datetime, reason: str, **fields: Any) -> dict[str, Any]:
    return {'outcome': 'withheld', 'checked_at': checked_at,
            'data': {'selection': {'kind': 'comparison_candidate', 'candidate_id': candidate_id}, 'reason': reason, **fields}}


def _human(brief: dict | None, brief_id: str) -> dict[str, Any]:
    document = _decode(brief['document']) if brief else _UNREADABLE
    if brief is None or not _readable_brief(document):
        return {'brief_id': brief_id, 'unreadable': CAMPAIGN_BRIEF_UNREADABLE}
    return {'brief_id': brief_id, 'version': brief['version'], 'recorded_by': brief['recorded_by'],
            'recorded_at': brief['recorded_at'].isoformat(),
            'criteria': [{'criterion_id': c['id'], 'label': c['label'], 'kind': c['kind'], 'value': c.get('value'),
                          'operator': c['operator'], 'required': c['required'], 'unknown_handling': c['unknown_handling']}
                         for c in document['criteria']]}


def _member_state(state: dict, knowledge: dict[str, str], interpretations: list[str]) -> tuple[str, str | None]:
    if not state['readable']:
        return 'unavailable', SOURCE_POLICY_UNREADABLE
    if not (state['can_display'] and state['can_retain']):
        return 'unavailable', SOURCE_POLICY_DENIED
    if any(knowledge.get(i) != 'supported' for i in interpretations):
        return 'unavailable', SUPERSEDED_REVIEW_REQUIRED
    if not state['current']:
        return 'review_required', SUPERSEDED_REVIEW_REQUIRED
    return 'available', None


def _availability(members: list[dict]) -> str | None:
    if not members:
        return None
    states = [m['availability'] for m in members]
    if all(s == 'unavailable' for s in states):
        return 'unavailable'
    if 'unavailable' in states:
        return 'partial'
    return 'review_required' if 'review_required' in states else 'available'


def read_candidate_evidence(store: CampaignStore, candidate_id: str, actor: ActorContext, *, include_synthetic: bool = False,
                            connection=None) -> dict[str, Any]:
    """Compose the governed evidence of one comparison candidate for display.

    Members are the distinct observations of the candidate's support rows in
    first-row order; at most 100 are returned, read and listed. Content-free
    owner validity covers every support row: a synthetic member withholds the
    selection and a retention loss purges the copied body through the existing
    campaign purge, also beyond the first 100. The result ``outcome`` is
    ``governed`` (with ``owners``: the checked time, frontier and expiry list
    exactly as each owner returned them, for ``campaigns``, ``ingestion`` and,
    when a returned member has an interpretation, ``knowledge``), ``empty`` (no
    support, source-free) or ``withheld`` (only source-free metadata). Only the
    returned members whose interpretations the knowledge owner still supports
    are nominated (``display_ids``) for the ingestion expiry list. All owner
    reads join one transaction; ``checked_at`` is its database time.
    """
    actor.require_workspace(store.workspace_id)
    if type(include_synthetic) is not bool:
        raise EvidenceError('invalid_synthetic_visibility')
    if not _uuid(candidate_id):
        raise EvidenceError('comparison_candidate_not_found')
    with nullcontext(connection) if connection is not None else store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        row = connection.execute(
            'SELECT c.id,c.comparison_id,c.origin,c.account_key::text AS account_key,d.campaign_id,d.brief_id,d.dataset_id,'
            'd.knowledge_query_result_id,d.criteria_interpretation_id FROM comparison_candidates c '
            'JOIN comparison_drafts d ON d.id=c.comparison_id JOIN campaigns k ON k.id=d.campaign_id '
            'WHERE c.id=%s AND k.workspace_id=%s', (candidate_id, store.workspace_id)).fetchone()
        if row is None:
            raise EvidenceError('comparison_candidate_not_found')
        supports = connection.execute('SELECT id,candidate_id,observation_id,source_assertion_id,interpretation_id FROM comparison_support '
                                      'WHERE candidate_id=%s ORDER BY id', (candidate_id,)).fetchall()
        brief = connection.execute('SELECT id,version,document::text AS document,recorded_by,recorded_at FROM campaign_briefs WHERE id=%s',
                                   (row['brief_id'],)).fetchone()
        order = list(dict.fromkeys(str(s['observation_id']) for s in supports))
        frozen = row['knowledge_query_result_id'] is None
        interpretation_ids = list(dict.fromkeys(str(s['interpretation_id']) for s in supports if s['interpretation_id'] is not None))
        knowledge = KnowledgeQueries(store.db, store.workspace_id).validity(
            interpretation_ids, actor, include_synthetic=include_synthetic, connection=connection) if interpretation_ids else None
        states = knowledge['states'] if knowledge else {}
        returned = order[:MEMBER_LIMIT]
        # Only members the knowledge owner still supports may bound the deadline (AC5 Expiries).
        withdrawn = {str(s['observation_id']) for s in supports
                     if s['interpretation_id'] is not None and states.get(str(s['interpretation_id'])) != 'supported'}
        display_ids = [o for o in returned if o not in withdrawn]
        validity = None
        try:
            if frozen and not order:
                # The dataset checks precede the member checks, also for a candidate without support (S10-R1-C4).
                EvidenceSetReader(store.db, store.workspace_id).check_dataset(
                    row['dataset_id'], actor, include_synthetic=include_synthetic, connection=connection)
            elif frozen:
                validity = EvidenceSetReader(store.db, store.workspace_id).validity(
                    row['dataset_id'], order, actor, include_synthetic=include_synthetic, connection=connection,
                    display_ids=display_ids)
            elif order:
                pairs = KnowledgeQueries(store.db, store.workspace_id).support_references(
                    str(row['knowledge_query_result_id']), order, actor, include_synthetic=include_synthetic, connection=connection)
                validity = IngestedEvidence(store.db, store.workspace_id).validity(
                    pairs, actor, include_synthetic=include_synthetic, connection=connection, display_ids=display_ids)
        except EvidenceError as error:
            if error.code == SYNTHETIC_EVIDENCE_EXCLUDED:
                return _withheld(candidate_id, checked_at, 'restricted', exclusion=SYNTHETIC_EVIDENCE_EXCLUDED)
            if error.code == 'evidence_set_incomplete':
                return _withheld(candidate_id, checked_at, 'unavailable')
            raise
        if validity is not None:
            # A readable policy without retention purges the copied body; an unreadable one purges nothing.
            store._purge(connection, supports, {o: {'can_retain': not s['readable'] or s['can_retain']}
                                                for o, s in validity['members'].items()})
        body_text = connection.execute('SELECT body::text AS body FROM comparison_candidates WHERE id=%s', (candidate_id,)).fetchone()['body']
        members = []
        for observation_id in returned:
            rows = [s for s in supports if str(s['observation_id']) == observation_id]
            assertions = list(dict.fromkeys(str(s['source_assertion_id']) for s in rows if s['source_assertion_id'] is not None))
            interpretations = list(dict.fromkeys(str(s['interpretation_id']) for s in rows if s['interpretation_id'] is not None))
            availability, reason = _member_state(validity['members'][observation_id], states, interpretations) if validity else ('available', None)
            members.append({'observation_id': observation_id, 'assertion_ids': assertions, 'interpretation_ids': interpretations,
                            'availability': availability, 'reason': reason})
        observed, interpretation_items = _values(store, members, validity, actor, include_synthetic, connection)
        if members and all(m['availability'] == 'unavailable' for m in members):
            return _withheld(candidate_id, checked_at, 'restricted', availability='unavailable', members=members)
        owners = {'campaigns': _owner(campaign_validity(connection, candidate_id))}
        if validity is not None:
            owners['ingestion'] = _owner(validity)
        if knowledge is not None and any(m['interpretation_ids'] for m in members):
            owners['knowledge'] = _owner(knowledge)
    account = _decode(row['account_key'])
    selection: dict[str, Any] = {'kind': 'comparison_candidate', 'candidate_id': candidate_id, 'comparison_id': str(row['comparison_id']),
                                 'campaign_id': str(row['campaign_id'])}
    if _readable_account(account):
        selection.update(account_key=account, origin=row['origin'])
    else:
        selection['unreadable'] = CANDIDATE_IDENTITY_UNREADABLE
    body = _decode(body_text)
    truncated = len(order) > MEMBER_LIMIT
    if body_text is None:
        body_state = 'purged'
    elif not _readable_body(body):
        body_state = 'unreadable'
    elif truncated:
        body_state = 'withheld_truncated'
    elif any(m['availability'] == 'unavailable' for m in members):
        body_state = 'withheld_member_unavailable'
    elif any(m['availability'] == 'review_required' for m in members):
        body_state = 'withheld_review_required'
    else:
        body_state = 'shown'
    judgments = [{key: j[key] for key in ('criterion_id', 'label', 'state', 'required', 'unknown_handling', 'support_ids',
                                          'review_status', 'reason') if key in j} for j in body['judgments']] if body_state == 'shown' else None
    profile = None
    if row['criteria_interpretation_id'] is not None:
        generated = store.read_interpretation(str(row['criteria_interpretation_id']), actor)
        profile = {'interpretation_id': str(row['criteria_interpretation_id']),
                   'criteria': (generated.get('executable_profile') or {}).get('criteria')}
    data = {'selection': selection, 'availability': _availability(members), 'members': members, 'observed': observed,
            'derived': {'interpretations': interpretation_items, 'judgments': judgments,
                        'unknowns': list(body['unknowns']) if body_state == 'shown' else None, 'criteria_profile': profile},
            'body_state': body_state, 'human': _human(brief, str(row['brief_id'])),
            'conflicts': [j for j in judgments or () if j['state'] == 'not_satisfied_on_evidence'],
            'total_members': len(order), 'returned_members': len(returned), 'truncated': truncated}
    if not order:
        return {'outcome': 'empty', 'checked_at': checked_at, 'data': data}
    return {'outcome': 'governed', 'checked_at': checked_at, 'owners': owners, 'data': data}


def _values(store: CampaignStore, members: list[dict], validity: dict | None, actor: ActorContext, include_synthetic: bool,
            connection) -> tuple[list[dict], list[dict]]:
    """Read display values of available members; a member denied at read time becomes unavailable."""
    available = [m for m in members if m['availability'] == 'available']
    observed: list[dict] = []
    references = tuple(SupportReference(m['observation_id'], validity['members'][m['observation_id']]['derivation_id'],
                                        tuple(m['assertion_ids'])) for m in available if m['assertion_ids']) if validity else ()
    values = {v['observation_id']: v for v in IngestedEvidence(store.db, store.workspace_id).read(
        references, actor, purpose='display', include_synthetic=include_synthetic, connection=connection,
        published_at=True)} if references else {}
    for member in available:
        value = values.get(member['observation_id'])
        if value is not None and value['availability'] != 'available':
            member['availability'], member['reason'] = 'unavailable', SOURCE_POLICY_DENIED
    claims = [i for m in members if m['availability'] == 'available' for i in m['interpretation_ids']]
    interpretations = KnowledgeStore(store.db, store.workspace_id).read_interpretations(
        tuple(claims), actor, purpose='display', include_synthetic=include_synthetic, connection=connection) if claims else []
    by_id = {c['id']: c for c in interpretations}
    for member in members:
        if member['availability'] == 'available' and any(by_id[i]['state'] != 'supported' for i in member['interpretation_ids']):
            member['availability'], member['reason'] = 'unavailable', SUPERSEDED_REVIEW_REQUIRED
    for member in members:
        value = values.get(member['observation_id'])
        if member['availability'] != 'available' or value is None:
            continue
        assertions = {a['assertion_id']: a for a in value['assertions']}
        for assertion_id in member['assertion_ids']:
            item = assertions[assertion_id]
            observed.append({'observation_id': member['observation_id'], 'assertion_id': assertion_id, 'field': item['field'],
                             'state': item['state'], 'value': item['value'], 'locator': item['locator'],
                             'source_reference': value['source_reference'], 'provider': value['provider'],
                             'published_at': item['published_at'], 'captured_at': value['captured_at'], 'source_as_of': value['source_as_of'],
                             'ingested_at': value['ingested_at'], 'derived_at': value['method']['derived_at']})
    items = [{'interpretation_id': c['id'], 'method': c['method_version'], 'state': c['state'], 'predicate': c['predicate'],
              'value': c['value'], 'supporting_assertion_ids': [c['source_assertion_id']], 'derived_at': c['recorded_at']}
             for m in members if m['availability'] == 'available' for c in (by_id[i] for i in m['interpretation_ids'])]
    return observed, items


# --- S12 source-free decision reads ----------------------------------------------------------------------------------

# The client safe-integer bound; a stored count above it, negative or not an integer is unreadable.
MAX_READABLE_COUNT = 9_007_199_254_740_991
HISTORY_LIMIT = 50
BRIEF_INTERPRETATION_LIMIT = 20
SHORTLIST_UNREADABLE = 'shortlist_unreadable'
BRIEF_KEYS = ('catalog_id', 'brand_id', 'product_ids', 'objective', 'target_market', 'platforms', 'criteria',
              'known_accounts', 'context', 'publication_from', 'publication_to', 'original_input')
# Saved method versions and their display label keys; a null method is a legacy revision.
METHOD_LABELS = {'current-kb-deterministic-shortlist-v1': 'automated_deterministic_unranked',
                 'current-kb-supported-ranking-responses-v1': 'automated_model_ranked',
                 'human-shortlist-curation-v1': 'human_curated'}


def readable_count(value: Any) -> bool:
    """Return whether a stored count is an integer from 0 to the client safe-integer bound (booleans are not counts)."""
    return type(value) is int and 0 <= value <= MAX_READABLE_COUNT


def unreadable(code: str) -> dict[str, str]:
    """The value that replaces a whole stored JSON value which the S12 reads cannot decode."""
    return {'state': 'unreadable', 'code': code}


def method_label(method_version: Any) -> str:
    """Map a saved shortlist method version to its label key; ``unrecorded`` for a legacy or unknown method."""
    return METHOD_LABELS.get(method_version, 'unrecorded') if isinstance(method_version, str) else 'unrecorded'


def _readable_profile(profile: Any) -> bool:
    return profile is None or (isinstance(profile, dict) and isinstance(profile.get('criteria'), list)
                               and all(_strings(c, 'id', 'label', 'kind') and type(c.get('required')) is bool for c in profile['criteria']))


def _readable_summary(summary: Any) -> bool:
    return summary is None or (isinstance(summary, dict) and all(
        readable_count(value) if key.endswith('_count') else value is None or isinstance(value, str) for key, value in summary.items()))


def decode_stored(raw: Any, readable, code: str) -> tuple[Any, bool]:
    """Decode one stored value; return ``(value, True)`` or ``(unreadable(code), False)``."""
    value = _decode(raw)
    return (value, True) if value is not _UNREADABLE and readable(value) else (unreadable(code), False)


def _campaign_row(connection, store: CampaignStore, campaign_id: str):
    row = connection.execute('SELECT id,brief_version,shortlist_version FROM campaigns WHERE id=%s AND workspace_id=%s',
                             (campaign_id, store.workspace_id)).fetchone() if _uuid(campaign_id) else None
    if row is None:
        raise EvidenceError('campaign_not_found')
    return row


def campaign_heads(store: CampaignStore, campaign_id: str, actor: ActorContext) -> dict[str, Any]:
    """Return the current ``brief_version`` and ``shortlist_version`` of one campaign; no write."""
    actor.require_workspace(store.workspace_id)
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        row = _campaign_row(connection, store, campaign_id)
    return {'campaign_id': campaign_id, 'brief_version': row['brief_version'], 'shortlist_version': row['shortlist_version'],
            'checked_at': checked_at}


def shortlist_identity(store: CampaignStore, shortlist_id: str, actor: ActorContext) -> dict[str, Any]:
    """Return the source-free identity of one shortlist revision and the current campaign heads.

    Keys: ``shortlist_id``, ``campaign_id``, ``comparison_id``, ``brief_id``, ``version``,
    ``status``, ``actor_kind``, ``method_version``, ``brief_version``, ``shortlist_version``.
    An unknown or malformed ID raises ``shortlist_not_found``.
    """
    actor.require_workspace(store.workspace_id)
    with store.db.connect() as connection:
        row = connection.execute(
            'SELECT r.id,r.campaign_id,r.comparison_id,r.brief_id,r.version,r.status,r.actor_kind,r.method_version,'
            'c.brief_version,c.shortlist_version FROM shortlist_revisions r JOIN campaigns c ON c.id=r.campaign_id '
            'WHERE r.id=%s AND c.workspace_id=%s', (shortlist_id, store.workspace_id)).fetchone() if _uuid(shortlist_id) else None
    if row is None:
        raise EvidenceError('shortlist_not_found')
    return {'shortlist_id': shortlist_id, 'campaign_id': str(row['campaign_id']), 'comparison_id': str(row['comparison_id']),
            'brief_id': str(row['brief_id']), 'version': row['version'], 'status': row['status'], 'actor_kind': row['actor_kind'],
            'method_version': row['method_version'], 'brief_version': row['brief_version'], 'shortlist_version': row['shortlist_version']}


def recorded_requests(store: CampaignStore, campaign_id: str, request_id: str) -> frozenset[str]:
    """Return which campaign records already hold ``request_id``: ``brief``, ``interpretation``, ``comparison``, ``shortlist``, ``ranking``.

    Commands use it to tell an exact retry from a new request; the owner operations
    still decide the outcome of both.
    """
    with store.db.connect() as connection:
        _campaign_row(connection, store, campaign_id)
        rows = connection.execute(
            "SELECT 'brief' AS kind FROM campaign_briefs WHERE campaign_id=%(c)s AND request_id=%(r)s "
            "UNION ALL SELECT 'interpretation' FROM campaign_criteria_interpretations WHERE campaign_id=%(c)s AND request_id=%(r)s "
            "UNION ALL SELECT 'comparison' FROM comparison_drafts WHERE campaign_id=%(c)s AND request_id=%(r)s "
            "UNION ALL SELECT 'shortlist' FROM shortlist_revisions WHERE campaign_id=%(c)s AND request_id=%(r)s "
            "UNION ALL SELECT 'ranking' FROM campaign_ranking_assessments WHERE campaign_id=%(c)s AND request_id=%(r)s",
            {'c': campaign_id, 'r': request_id}).fetchall()
    return frozenset(row['kind'] for row in rows)


def request_records(store: CampaignStore, request_id: str) -> frozenset[tuple[str, str]]:
    """Return each campaign record of this workspace that holds ``request_id`` as ``(kind, campaign_id)``.

    ``kind`` is ``campaign``, ``brief``, ``interpretation``, ``comparison``, ``shortlist`` or
    ``ranking``. The S12 commands use it to refuse a request ID that another command, another
    R5 method or another campaign holds; the owner operations still decide a replay of their own.
    Server-made nested IDs (``recommendation:``, ``ranking:``, ``regeneration:``) never equal a UUID.
    """
    with store.db.connect() as connection:
        rows = connection.execute(
            "SELECT 'campaign' AS kind, c.id::text AS campaign_id FROM campaigns c WHERE c.workspace_id=%(w)s AND c.request_id=%(r)s "
            "UNION ALL SELECT 'brief', t.campaign_id::text FROM campaign_briefs t JOIN campaigns c ON c.id=t.campaign_id "
            "WHERE c.workspace_id=%(w)s AND t.request_id=%(r)s "
            "UNION ALL SELECT 'interpretation', t.campaign_id::text FROM campaign_criteria_interpretations t "
            "JOIN campaigns c ON c.id=t.campaign_id WHERE c.workspace_id=%(w)s AND t.request_id=%(r)s "
            "UNION ALL SELECT 'comparison', t.campaign_id::text FROM comparison_drafts t JOIN campaigns c ON c.id=t.campaign_id "
            "WHERE c.workspace_id=%(w)s AND t.request_id=%(r)s "
            "UNION ALL SELECT 'shortlist', t.campaign_id::text FROM shortlist_revisions t JOIN campaigns c ON c.id=t.campaign_id "
            "WHERE c.workspace_id=%(w)s AND t.request_id=%(r)s "
            "UNION ALL SELECT 'ranking', t.campaign_id::text FROM campaign_ranking_assessments t JOIN campaigns c ON c.id=t.campaign_id "
            "WHERE c.workspace_id=%(w)s AND t.request_id=%(r)s",
            {'w': store.workspace_id, 'r': request_id}).fetchall()
    return frozenset((row['kind'], row['campaign_id']) for row in rows)


def _history_bounds(before: Any, limit: Any) -> None:
    if type(limit) is not int or not 1 <= limit <= HISTORY_LIMIT or before is not None and (type(before) is not int or before < 1):
        raise EvidenceError('invalid_history_page')


def brief_page(store: CampaignStore, campaign_id: str, actor: ActorContext, *, before: int | None = None,
               limit: int = 20) -> dict[str, Any]:
    """Return brief versions below ``before`` (all when ``None``), newest first; ``limit`` is 1-50.

    Each item is ``{brief_id, version, status ('current'|'superseded'), recorded_by,
    actor_kind, recorded_at, objective, target_market}``; an unreadable document puts the
    unreadable value in ``objective`` and ``target_market``. ``next_before`` is the version
    of the last item when an older version exists, else ``None``.
    """
    actor.require_workspace(store.workspace_id)
    _history_bounds(before, limit)
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        campaign = _campaign_row(connection, store, campaign_id)
        rows = connection.execute('SELECT id,version,document::text AS document,recorded_by,recorded_at FROM campaign_briefs '
                                  'WHERE campaign_id=%s AND (%s::int IS NULL OR version<%s) ORDER BY version DESC LIMIT %s',
                                  (campaign_id, before, before, limit + 1)).fetchall()
    items = []
    for row in rows[:limit]:
        document, readable = decode_stored(row['document'], _readable_brief, CAMPAIGN_BRIEF_UNREADABLE)
        items.append({'brief_id': str(row['id']), 'version': row['version'],
                      'status': 'current' if row['version'] == campaign['brief_version'] else 'superseded',
                      'recorded_by': row['recorded_by'], 'actor_kind': 'human', 'recorded_at': row['recorded_at'].isoformat(),
                      'objective': document['objective'] if readable else document,
                      'target_market': document['target_market'] if readable else document})
    return {'briefs': items, 'next_before': rows[limit - 1]['version'] if len(rows) > limit else None, 'checked_at': checked_at}


def shortlist_page(store: CampaignStore, campaign_id: str, actor: ActorContext, *, before: int | None = None,
                   limit: int = 20) -> dict[str, Any]:
    """Return shortlist revisions below ``before``, newest first; ``limit`` is 1-50.

    Each item is ``{shortlist_id, comparison_id, brief_id, version, status, recorded_by,
    actor_kind, recorded_at, method_label, selection_summary, source_shortlist_id}``;
    an unreadable summary is ``{state: 'unreadable', code: 'shortlist_unreadable'}``.
    """
    actor.require_workspace(store.workspace_id)
    _history_bounds(before, limit)
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        _campaign_row(connection, store, campaign_id)
        rows = connection.execute('SELECT id,comparison_id,brief_id,version,status,recorded_by,actor_kind,recorded_at,method_version,'
                                  'selection_summary::text AS summary,source_shortlist_id FROM shortlist_revisions '
                                  'WHERE campaign_id=%s AND (%s::int IS NULL OR version<%s) ORDER BY version DESC LIMIT %s',
                                  (campaign_id, before, before, limit + 1)).fetchall()
    items = [{'shortlist_id': str(row['id']), 'comparison_id': str(row['comparison_id']), 'brief_id': str(row['brief_id']),
              'version': row['version'], 'status': row['status'], 'recorded_by': row['recorded_by'], 'actor_kind': row['actor_kind'],
              'recorded_at': row['recorded_at'].isoformat(), 'method_label': method_label(row['method_version']),
              'selection_summary': decode_stored(row['summary'], _readable_summary, SHORTLIST_UNREADABLE)[0],
              'source_shortlist_id': str(row['source_shortlist_id']) if row['source_shortlist_id'] else None}
             for row in rows[:limit]]
    return {'shortlists': items, 'next_before': rows[limit - 1]['version'] if len(rows) > limit else None, 'checked_at': checked_at}


def _brief_row(connection, store: CampaignStore, brief_id: str):
    row = connection.execute('SELECT b.id,b.campaign_id,b.version,b.document::text AS document,b.executable_profile::text AS profile,'
                             'b.recorded_by,b.recorded_at,c.brief_version FROM campaign_briefs b JOIN campaigns c ON c.id=b.campaign_id '
                             'WHERE b.id=%s AND c.workspace_id=%s', (brief_id, store.workspace_id)).fetchone() if _uuid(brief_id) else None
    if row is None:
        raise EvidenceError('campaign_brief_not_found')
    return row


def _interpretation_items(rows) -> list[dict[str, Any]]:
    return [{'interpretation_id': str(row['id']), 'status': row['status'], 'reason': row['reason'],
             'recorded_at': row['recorded_at'].isoformat(), 'finished_at': row['finished_at'].isoformat() if row['finished_at'] else None}
            for row in rows]


def interpretation_page(store: CampaignStore, brief_id: str, actor: ActorContext, *, after: str | None = None,
                        limit: int = 20) -> dict[str, Any]:
    """Return the interpretation outcomes of one brief, newest first by ``(recorded_at, id)``; ``limit`` is 1-50.

    ``after`` is the ID of the last outcome of the previous page; an ID that is not an
    outcome of this brief raises ``invalid_interpretation_cursor``. Items are
    ``{interpretation_id, status, reason, recorded_at, finished_at}``.
    """
    actor.require_workspace(store.workspace_id)
    _history_bounds(None, limit)
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        _brief_row(connection, store, brief_id)
        anchor = None
        if after is not None:
            anchor = connection.execute('SELECT recorded_at,id FROM campaign_criteria_interpretations WHERE id=%s AND brief_id=%s',
                                        (after, brief_id)).fetchone() if _uuid(after) else None
            if anchor is None:
                raise EvidenceError('invalid_interpretation_cursor')
        rows = connection.execute('SELECT id,status,reason,recorded_at,finished_at FROM campaign_criteria_interpretations '
                                  'WHERE brief_id=%s AND (%s::timestamptz IS NULL OR (recorded_at,id)<(%s,%s::uuid)) '
                                  'ORDER BY recorded_at DESC,id DESC LIMIT %s',
                                  (brief_id, anchor and anchor['recorded_at'], anchor and anchor['recorded_at'], anchor and anchor['id'],
                                   limit + 1)).fetchall()
    items = _interpretation_items(rows[:limit])
    return {'interpretations': items, 'next_after': items[-1]['interpretation_id'] if len(rows) > limit else None,
            'checked_at': checked_at}


RANKING_HISTORY_LIMIT = 20
INTERPRETATION_CONFIGURATION_KEYS = ('model', 'model_version', 'method_version', 'schema_version', 'execution')
RANKING_CONFIGURATION_KEYS = ('method_version', 'schema_version', 'ranking_profile', 'model', 'model_version', 'execution_mode')
USAGE_KEYS = ('input_tokens', 'output_tokens', 'total_tokens', 'cached_tokens', 'cache_write_tokens', 'reasoning_tokens')


def _readable_interpretation_configuration(configuration: Any) -> bool:
    return isinstance(configuration, dict) and all(_optional(configuration.get(key), lambda v: isinstance(v, str))
                                                   for key in INTERPRETATION_CONFIGURATION_KEYS)


def _readable_usage(usage: Any) -> bool:
    return isinstance(usage, dict) and all(_optional(usage.get(key), readable_count) for key in USAGE_KEYS)


def _projected(raw: Any, readable, code: str, keys: tuple[str, ...]) -> Any:
    """A stored JSON object read as text: SQL or JSON null is null, a readable object keeps only ``keys``, else the unreadable value."""
    if raw is None or raw == 'null':
        return None
    value, ok = decode_stored(raw, readable, code)
    return {key: value.get(key) for key in keys} if ok else value


def comparison_page(store: CampaignStore, campaign_id: str, actor: ActorContext, *, after: str | None = None,
                    limit: int = 20) -> dict[str, Any]:
    """Return the comparisons of one campaign, newest first by ``(prepared_at, id)``, and its newest ranking assessments (S12-P2, S12-P3).

    ``limit`` is 1-50. ``after`` is the ID of the last comparison of the previous page; an
    ID that is not a comparison of this campaign raises ``invalid_comparison_cursor``.
    Comparison items are ``{comparison_id, brief_id, source_mode, method_version,
    prepared_by, actor_kind, prepared_at}``. ``ranking_assessments`` holds the 20 newest
    assessments by ``(recorded_at, id)``, newest first, each ``{assessment_id,
    comparison_id, shortlist_id, status, reason, configuration, operation_id, recorded_at,
    finished_at}``; ``configuration`` keeps ``RANKING_CONFIGURATION_KEYS``, is null when
    none was stored and is the ``ranking_assessment_unreadable`` value when it cannot be
    read. ``ranking_assessment_count`` counts all assessments of the campaign.
    """
    actor.require_workspace(store.workspace_id)
    _history_bounds(None, limit)
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        _campaign_row(connection, store, campaign_id)
        anchor = None
        if after is not None:
            anchor = connection.execute('SELECT prepared_at,id FROM comparison_drafts WHERE id=%s AND campaign_id=%s',
                                        (after, campaign_id)).fetchone() if _uuid(after) else None
            if anchor is None:
                raise EvidenceError('invalid_comparison_cursor')
        rows = connection.execute('SELECT id,brief_id,method_version,prepared_by,actor_kind,prepared_at,knowledge_query_result_id '
                                  'FROM comparison_drafts WHERE campaign_id=%s AND '
                                  '(%s::timestamptz IS NULL OR (prepared_at,id)<(%s,%s::uuid)) ORDER BY prepared_at DESC,id DESC LIMIT %s',
                                  (campaign_id, anchor and anchor['prepared_at'], anchor and anchor['prepared_at'], anchor and anchor['id'],
                                   limit + 1)).fetchall()
        rankings = connection.execute('SELECT id,comparison_id,shortlist_id,status,reason,configuration::text AS configuration,operation_id,'
                                      'recorded_at,finished_at FROM campaign_ranking_assessments WHERE campaign_id=%s '
                                      'ORDER BY recorded_at DESC,id DESC LIMIT %s', (campaign_id, RANKING_HISTORY_LIMIT)).fetchall()
        count = connection.execute('SELECT count(*) AS n FROM campaign_ranking_assessments WHERE campaign_id=%s',
                                   (campaign_id,)).fetchone()['n']
    items = [{'comparison_id': str(row['id']), 'brief_id': str(row['brief_id']),
              'source_mode': 'frozen_dataset' if row['knowledge_query_result_id'] is None else 'current_knowledge',
              'method_version': row['method_version'], 'prepared_by': row['prepared_by'], 'actor_kind': row['actor_kind'],
              'prepared_at': row['prepared_at'].isoformat()} for row in rows[:limit]]
    assessments = [{'assessment_id': str(row['id']), 'comparison_id': str(row['comparison_id']),
                    'shortlist_id': str(row['shortlist_id']) if row['shortlist_id'] else None, 'status': row['status'], 'reason': row['reason'],
                    'configuration': _projected(row['configuration'], _readable_ranking, RANKING_ASSESSMENT_UNREADABLE, RANKING_CONFIGURATION_KEYS),
                    'operation_id': str(row['operation_id']) if row['operation_id'] else None, 'recorded_at': row['recorded_at'].isoformat(),
                    'finished_at': row['finished_at'].isoformat() if row['finished_at'] else None} for row in rankings]
    return {'comparisons': items, 'next_after': items[-1]['comparison_id'] if len(rows) > limit else None,
            'ranking_assessments': assessments, 'ranking_assessment_count': count, 'checked_at': checked_at}


def read_interpretation_view(store: CampaignStore, interpretation_id: str, actor: ActorContext) -> dict[str, Any]:
    """Reopen one interpretation outcome for R12 with only the columns it returns, read as text (S12-R1-C6).

    The result has ``interpretation_id``, ``campaign_id``, ``brief_id``, ``brief_version``,
    ``status``, ``reason``, ``generated_by``, ``executable_profile``, ``configuration``,
    ``operation_id``, ``usage``, ``recorded_at`` and ``finished_at``. A profile that the
    loader rule cannot read (``criteria`` not a list included) is ``{state: 'unreadable',
    code: 'campaign_brief_unreadable'}``. ``configuration`` keeps
    ``INTERPRETATION_CONFIGURATION_KEYS`` and ``usage`` keeps ``USAGE_KEYS``; each is null
    when none was stored and that unreadable value when it cannot be read (S12-parity).
    The brief document is not read. Raises ``criteria_interpretation_not_found``.
    """
    actor.require_workspace(store.workspace_id)
    with store.db.connect() as connection:
        row = connection.execute(
            'SELECT i.id,i.campaign_id,i.brief_id,b.version,i.status,i.reason,i.recorded_at,i.finished_at,'
            'i.executable_profile::text AS profile,i.configuration::text AS configuration,i.usage::text AS usage,i.operation_id '
            'FROM campaign_criteria_interpretations i JOIN campaigns c ON c.id=i.campaign_id '
            'JOIN campaign_briefs b ON b.id=i.brief_id WHERE i.id=%s AND c.workspace_id=%s',
            (interpretation_id, store.workspace_id)).fetchone() if _uuid(interpretation_id) else None
    if row is None:
        raise EvidenceError('criteria_interpretation_not_found')
    return {'interpretation_id': str(row['id']), 'campaign_id': str(row['campaign_id']), 'brief_id': str(row['brief_id']),
            'brief_version': row['version'], 'status': row['status'], 'reason': row['reason'],
            'generated_by': {'actor_id': 'campaign-criteria-model', 'kind': 'automation'},
            'executable_profile': decode_stored(row['profile'], _readable_profile, CAMPAIGN_BRIEF_UNREADABLE)[0],
            'configuration': _projected(row['configuration'], _readable_interpretation_configuration, CAMPAIGN_BRIEF_UNREADABLE,
                                        INTERPRETATION_CONFIGURATION_KEYS),
            'operation_id': str(row['operation_id']) if row['operation_id'] else None,
            'usage': _projected(row['usage'], _readable_usage, CAMPAIGN_BRIEF_UNREADABLE, USAGE_KEYS),
            'recorded_at': row['recorded_at'].isoformat(), 'finished_at': row['finished_at'].isoformat() if row['finished_at'] else None}


def offer_context(store: CampaignStore, shortlist_id: str, actor: ActorContext) -> dict[str, Any]:
    """The source-free context of a regeneration offer for one source shortlist; it reads no stored JSON (S12-R1-C6).

    The result is ``{campaign_id, shortlist_version, brief_id, brief_version, ranked,
    interpretations}``: the current brief and the succeeded interpretations of that brief as
    ``{interpretation_id, recorded_at}``, oldest first. Raises ``shortlist_not_found``.
    """
    actor.require_workspace(store.workspace_id)
    with store.db.connect() as connection:
        row = connection.execute(
            'SELECT r.campaign_id,c.shortlist_version,b.id AS brief_id,b.version AS brief_version,'
            'EXISTS(SELECT 1 FROM campaign_ranking_assessments a WHERE a.shortlist_id=r.id) AS ranked '
            'FROM shortlist_revisions r JOIN campaigns c ON c.id=r.campaign_id '
            'JOIN campaign_briefs b ON b.campaign_id=c.id AND b.version=c.brief_version WHERE r.id=%s AND c.workspace_id=%s',
            (shortlist_id, store.workspace_id)).fetchone() if _uuid(shortlist_id) else None
        if row is None:
            raise EvidenceError('shortlist_not_found')
        interpretations = connection.execute(
            "SELECT id,recorded_at FROM campaign_criteria_interpretations WHERE campaign_id=%s AND brief_id=%s AND status='succeeded' "
            'ORDER BY recorded_at,id', (row['campaign_id'], row['brief_id'])).fetchall()
    return {'campaign_id': str(row['campaign_id']), 'shortlist_version': row['shortlist_version'], 'brief_id': str(row['brief_id']),
            'brief_version': row['brief_version'], 'ranked': row['ranked'],
            'interpretations': [{'interpretation_id': str(i['id']), 'recorded_at': i['recorded_at'].isoformat()} for i in interpretations]}


def read_brief(store: CampaignStore, brief_id: str, actor: ActorContext) -> dict[str, Any]:
    """Reopen one exact brief version with the 20 newest interpretation outcomes and the count of all of them.

    ``document`` holds only the brief document keys (``BRIEF_KEYS``). A document or
    profile that the loader rule cannot read is ``{state: 'unreadable', code:
    'campaign_brief_unreadable'}``. No write and no governed read.
    """
    actor.require_workspace(store.workspace_id)
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        row = _brief_row(connection, store, brief_id)
        count = connection.execute('SELECT count(*) AS n FROM campaign_criteria_interpretations WHERE brief_id=%s', (brief_id,)).fetchone()['n']
        newest = connection.execute('SELECT id,status,reason,recorded_at,finished_at FROM campaign_criteria_interpretations WHERE brief_id=%s '
                                    'ORDER BY recorded_at DESC,id DESC LIMIT %s', (brief_id, BRIEF_INTERPRETATION_LIMIT)).fetchall()
    document, readable = decode_stored(row['document'], _readable_brief, CAMPAIGN_BRIEF_UNREADABLE)
    if readable:
        document = {key: document[key] for key in BRIEF_KEYS if key in document}
    return {'brief_id': brief_id, 'campaign_id': str(row['campaign_id']), 'version': row['version'], 'document': document,
            'executable_profile': decode_stored(row['profile'], _readable_profile, CAMPAIGN_BRIEF_UNREADABLE)[0],
            'recorded_by': row['recorded_by'], 'recorded_at': row['recorded_at'].isoformat(), 'current_brief_version': row['brief_version'],
            'interpretations': [{key: item[key] for key in ('interpretation_id', 'status', 'reason')} for item in _interpretation_items(newest)],
            'interpretation_count': count, 'interpretations_truncated': count > BRIEF_INTERPRETATION_LIMIT, 'checked_at': checked_at}


# --- S12 governed decision reads (comparison page and shortlist view) ---------------------------------------------------

COMPARISON_PAGE_LIMIT = 23
SHORTLIST_PAGE_LIMIT = 23
# The largest position and rank cursor of the S12 page reads, the same domain as the version cursors (S12-R3-B2).
MAX_POSITION = 2_147_483_647
COMPARISON_UNREADABLE = 'comparison_unreadable'
RANKING_ASSESSMENT_UNREADABLE = 'ranking_assessment_unreadable'
RETRIEVAL_FIELDS = ('scope_digest', 'scan_bound', 'metadata_inspections', 'candidate_inspections', 'publications_scanned',
                    'publication_limit', 'publication_limit_reached', 'result_limit_reached', 'member_limit', 'account_limit',
                    'account_limit_reached')
_RETRIEVAL_FLAGS = frozenset({'publication_limit_reached', 'result_limit_reached', 'account_limit_reached'})
CRITERION_KEYS = ('label', 'kind', 'value', 'required', 'operator', 'unknown_handling', 'importance')
JUDGMENT_KEYS = ('criterion_id', 'state', 'review_status', 'support_ids')
# R14 judgment references carry no support IDs: the selection cites its own, and R13 lists each judgment's (S12-R1-C8 page budget).
RATIONALE_KEYS = ('criterion_id', 'state', 'review_status')
EXCLUDED, DEFERRED = 'excluded_on_required_evidence', 'deferred_unknown_requirements'
FRESHNESS_KEYS = ('fresh_candidates', 'stale_candidates', 'unknown_capture_candidates')


def support_state(body_present: bool, dependencies, statuses: dict, claims, purpose: str = 'display') -> str:
    """Return the one support state of a comparison candidate: ``available``, ``review_required`` or ``unavailable``.

    ``dependencies`` are the candidate's ``comparison_support`` rows, ``statuses`` the
    current source health per observation (``can_<purpose>``, ``current``) and
    ``claims`` the IDs of the interpretations the knowledge owner still supports. A
    purged body, a denied purpose or a withdrawn interpretation is unavailable; a
    superseded derivation needs review. ``CampaignStore.read_comparison``, the S12
    comparison page and the S12 shortlist view all use this rule.
    """
    states = [statuses[str(s['observation_id'])] for s in dependencies]
    if not body_present or any(not s[f'can_{purpose}'] for s in states):
        return 'unavailable'
    if any(not s['current'] for s in states):
        return 'review_required'
    if any(s['interpretation_id'] is not None and str(s['interpretation_id']) not in claims for s in dependencies):
        return 'unavailable'
    return 'available'


def gated_coverage(coverage: Any, states) -> Any:
    """Gate a saved coverage assessment by current support: ``inputs`` and ``result`` only while every candidate is available."""
    if coverage is None:
        return None
    available = all(state == 'available' for state in states)
    return {**coverage, 'support_state': 'available' if available else 'unavailable',
            'inputs': coverage['inputs'] if available else None, 'result': coverage['result'] if available else None}


def shortlist_execution_profile(base: Any, *, ranking: dict | None, method_version: Any, ordering: Any,
                                source_shortlist_id: Any) -> Any:
    """Compose the execution profile of one revision from its comparison profile.

    ``ranking`` is ``None`` or ``{'configuration': dict, 'assessed': bool}`` of the revision's
    ranking assessment. A curation (``source_shortlist_id``) records the human order.
    """
    profile = base
    if ranking is not None:
        configuration = ranking['configuration']
        profile = {**(profile or {}), 'method_version': configuration.get('method_version'),
                   'ranking': 'validated_llm_assessment' if ranking['assessed'] else 'not_assessed_empty_batch',
                   'ranking_profile': configuration.get('ranking_profile'), 'ordering': ordering}
    if source_shortlist_id is not None:
        profile = {**(profile or {}), 'method_version': method_version, 'ranking': 'human_selection', 'ordering': ordering,
                   'source_shortlist_id': str(source_shortlist_id)}
    return profile


def _optional(value: Any, check) -> bool:
    return value is None or check(value)


def _readable_coverage(coverage: Any) -> bool:
    if not isinstance(coverage, dict) or not readable_count(coverage.get('candidate_count')):
        return False
    retrieval = coverage.get('retrieval')
    return (_optional(coverage.get('candidate_limit'), readable_count)
            and _optional(coverage.get('candidate_limit_reached'), lambda v: type(v) is bool)
            and _optional(coverage.get('discovery_seeds'), lambda v: isinstance(v, list))
            and all(_optional(coverage.get(key), lambda v: isinstance(v, str))
                    for key in ('ordering', 'ranking', 'requested_publication_from', 'requested_publication_to'))
            and _optional(coverage.get('execution_profile'), lambda v: isinstance(v, dict))
            and _optional(retrieval, lambda r: isinstance(r, dict) and all(
                _optional(r.get(key), (lambda v: type(v) is bool) if key in _RETRIEVAL_FLAGS
                          else (lambda v: isinstance(v, str)) if key == 'scope_digest' else readable_count)
                for key in RETRIEVAL_FIELDS)
                and _optional(r.get('diagnostics'), lambda v: isinstance(v, list) and all(isinstance(d, str) for d in v))))


def _aware_time(value: Any) -> bool:
    try:
        return isinstance(value, str) and datetime.fromisoformat(value.replace('Z', '+00:00')).tzinfo is not None
    except ValueError:
        return False


def _source_dates(value: Any) -> bool:
    """The shape that ``coverage.assess`` reads: a list of objects, each with ``captured_at`` null or an aware ISO time."""
    return isinstance(value, list) and all(
        isinstance(d, dict) and 'captured_at' in d and (d['captured_at'] is None or _aware_time(d['captured_at'])) for d in value)


def _readable_candidate_body(body: Any, current: bool = False) -> bool:
    """A body that the governed reads and the freshness rule can read; a current-knowledge body needs its ``source_dates`` (S12-R1-C5)."""
    return (_readable_body(body) and _optional(body.get('assessment'), lambda v: isinstance(v, str))
            and _optional(body.get('observations'), lambda v: isinstance(v, list) and all(isinstance(o, str) for o in v))
            and (_source_dates(body.get('source_dates')) if current else _optional(body.get('source_dates'), _source_dates)))


def _readable_coverage_assessment(value: Any) -> bool:
    if value is None:
        return True
    if not isinstance(value, dict) or not isinstance(value.get('result'), dict) or not isinstance(value.get('inputs'), dict):
        return False
    result = value['result']
    return (type(result.get('sufficient')) is bool and isinstance(result.get('reasons'), list)
            and all(isinstance(r, str) for r in result['reasons'])
            and all(readable_count(v) for k, v in result.items() if k.endswith('_candidates'))
            and isinstance(value['inputs'].get('candidate_ids'), list) and isinstance(value.get('profile'), dict))


def _readable_ranking(configuration: Any) -> bool:
    return (isinstance(configuration, dict) and isinstance(configuration.get('method_version'), str)
            and isinstance(configuration.get('ranking_profile'), dict)
            and all(_optional(configuration.get(key), lambda v: isinstance(v, str))
                    for key in ('schema_version', 'model', 'model_version', 'execution_mode')))


def _readable_codes(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _comparison_validity(connection, comparison_id: str) -> dict[str, Any]:
    """The campaigns owner metadata of a whole comparison: the purge state of every candidate (``campaign_validity`` per comparison)."""
    checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
    rows = connection.execute('SELECT id,body IS NULL AS purged FROM comparison_candidates WHERE comparison_id=%s ORDER BY id',
                              (comparison_id,)).fetchall()
    state = [[str(row['id']), row['purged']] for row in rows]
    return {'checked_at': checked_at, 'frontier': hashlib.sha256(json.dumps([comparison_id, state]).encode()).hexdigest(), 'expiries': []}


class _Withheld(Exception):
    def __init__(self, reason: str, **fields: Any):
        super().__init__(reason)
        self.reason, self.fields = reason, fields


def _open_comparison(store: CampaignStore, connection, comparison_id: str, actor: ActorContext, include_synthetic: bool) -> dict[str, Any]:
    """Reopen one pinned comparison with current support health on the caller transaction.

    Stored JSON is decoded from text. Each candidate gets the shared ``support_state``;
    its body is kept only while available. The retention purge of ``read_comparison``
    applies. Returns the draft row, decoded values, candidates, support rows, supported
    claims, the knowledge query scope and the owner validity metadata over every
    support row of every candidate. A synthetic result without visibility, or an
    incomplete frozen dataset, raises ``_Withheld``.
    """
    draft = connection.execute(
        'SELECT d.id,d.campaign_id,d.brief_id,d.knowledge_run_id,d.knowledge_query_result_id,d.dataset_id,d.method_version,'
        'd.coverage::text AS coverage,d.prepared_by,d.actor_kind,d.prepared_at,d.criteria_interpretation_id,'
        'COALESCE(i.executable_profile,b.executable_profile)::text AS profile,b.version AS brief_version,b.document::text AS document '
        'FROM comparison_drafts d JOIN campaigns c ON c.id=d.campaign_id JOIN campaign_briefs b ON b.id=d.brief_id '
        'LEFT JOIN campaign_criteria_interpretations i ON i.id=d.criteria_interpretation_id WHERE d.id=%s AND c.workspace_id=%s',
        (comparison_id, store.workspace_id)).fetchone() if _uuid(comparison_id) else None
    if draft is None:
        raise EvidenceError('comparison_not_found')
    current = draft['knowledge_query_result_id'] is not None
    try:
        if current:
            knowledge = KnowledgeQueries(store.db, store.workspace_id).read(
                str(draft['knowledge_query_result_id']), actor, purpose='display', include_synthetic=include_synthetic, connection=connection)
        else:
            knowledge = store.knowledge.read(str(draft['knowledge_run_id']), actor, purpose='display', include_synthetic=include_synthetic)
        claims = {c['id']: c for c in knowledge['interpretations'] if c['state'] == 'supported'}
        statuses = store._statuses(draft, actor, include_synthetic=include_synthetic, connection=connection)
    except EvidenceError as error:
        if error.code == SYNTHETIC_EVIDENCE_EXCLUDED:
            raise _Withheld('restricted', exclusion=SYNTHETIC_EVIDENCE_EXCLUDED) from None
        raise
    supports = store._support(connection, comparison_id)
    store._purge(connection, supports, statuses)
    rows = connection.execute('SELECT id,position,account_key::text AS account_key,account_id,origin,body::text AS body '
                              'FROM comparison_candidates WHERE comparison_id=%s ORDER BY position', (comparison_id,)).fetchall()
    candidates = []
    for row in rows:
        cid = str(row['id'])
        dependencies = [s for s in supports if str(s['candidate_id']) == cid]
        state = support_state(row['body'] is not None, dependencies, statuses, claims)
        body, readable = (decode_stored(row['body'], lambda value: _readable_candidate_body(value, current), CANDIDATE_BODY_UNREADABLE)
                          if state == 'available' else (None, True))
        account, _ = decode_stored(row['account_key'], _readable_account, CANDIDATE_IDENTITY_UNREADABLE)
        candidates.append({'candidate_id': cid, 'position': row['position'], 'origin': row['origin'], 'support_state': state,
                           'account_key': account, 'account_id': str(row['account_id']) if row['account_id'] else None,
                           'body': body, 'body_readable': readable, 'dependencies': dependencies})
    coverage, _ = decode_stored(draft['coverage'], _readable_coverage, COMPARISON_UNREADABLE)
    profile, _ = decode_stored(draft['profile'], _readable_profile, CAMPAIGN_BRIEF_UNREADABLE)
    document, _ = decode_stored(draft['document'], _readable_brief, CAMPAIGN_BRIEF_UNREADABLE)
    return {'draft': draft, 'current': current, 'coverage': coverage, 'profile': profile, 'document': document,
            'scope': knowledge.get('scope') if current else None, 'claims': claims, 'supports': supports, 'candidates': candidates,
            'owners': _support_owners(store, connection, draft, supports, actor, include_synthetic)}


def _support_owners(store: CampaignStore, connection, draft, supports, actor: ActorContext, include_synthetic: bool) -> dict[str, Any]:
    """Owner validity over every support row of the comparison, with the ports of ``read_candidate_evidence``."""
    order = list(dict.fromkeys(str(s['observation_id']) for s in supports))
    interpretation_ids = list(dict.fromkeys(str(s['interpretation_id']) for s in supports if s['interpretation_id'] is not None))
    queries = KnowledgeQueries(store.db, store.workspace_id)
    knowledge = queries.validity(interpretation_ids, actor, include_synthetic=include_synthetic,
                                 connection=connection) if interpretation_ids else None
    states = knowledge['states'] if knowledge else {}
    withdrawn = {str(s['observation_id']) for s in supports
                 if s['interpretation_id'] is not None and states.get(str(s['interpretation_id'])) != 'supported'}
    display_ids = [o for o in order if o not in withdrawn]
    validity = None
    try:
        if draft['knowledge_query_result_id'] is None and not order:
            EvidenceSetReader(store.db, store.workspace_id).check_dataset(draft['dataset_id'], actor, include_synthetic=include_synthetic,
                                                                          connection=connection)
        elif draft['knowledge_query_result_id'] is None:
            validity = EvidenceSetReader(store.db, store.workspace_id).validity(
                draft['dataset_id'], order, actor, include_synthetic=include_synthetic, connection=connection, display_ids=display_ids)
        elif order:
            pairs = queries.support_references(str(draft['knowledge_query_result_id']), order, actor, include_synthetic=include_synthetic,
                                               connection=connection)
            validity = IngestedEvidence(store.db, store.workspace_id).validity(
                pairs, actor, include_synthetic=include_synthetic, connection=connection, display_ids=display_ids)
    except EvidenceError as error:
        if error.code == SYNTHETIC_EVIDENCE_EXCLUDED:
            raise _Withheld('restricted', exclusion=SYNTHETIC_EVIDENCE_EXCLUDED) from None
        if error.code == 'evidence_set_incomplete':
            raise _Withheld('unavailable') from None
        raise
    owners = {'campaigns': _owner(_comparison_validity(connection, str(draft['id'])))}
    if validity is not None:
        owners['ingestion'] = _owner(validity)
    if knowledge is not None:
        owners['knowledge'] = _owner(knowledge)
    return owners


def _criteria(profile: Any) -> Any:
    if not isinstance(profile, dict) or 'criteria' not in profile:
        return profile
    return [{'criterion_id': c['id'], **{key: c.get(key) for key in CRITERION_KEYS}} for c in profile['criteria']]


def _profile_without_criteria(profile: Any) -> Any:
    """The pinned profile without ``criteria``; an unreadable or legacy null profile stays unchanged."""
    if not isinstance(profile, dict) or 'criteria' not in profile:
        return profile
    return {key: value for key, value in profile.items() if key != 'criteria'}


def _projected_coverage(coverage: Any) -> Any:
    """The AC6 coverage fields; the discovery seeds are counted, never copied."""
    if not isinstance(coverage, dict) or 'candidate_count' not in coverage:
        return coverage
    retrieval = coverage.get('retrieval')
    return {'retrieval': {key: retrieval.get(key) for key in RETRIEVAL_FIELDS} if isinstance(retrieval, dict) else None,
            'candidate_count': coverage['candidate_count'], 'candidate_limit': coverage.get('candidate_limit'),
            'candidate_limit_reached': coverage.get('candidate_limit_reached'),
            'discovery_seed_count': len(coverage.get('discovery_seeds') or ()), 'ordering': coverage.get('ordering'),
            'ranking': coverage.get('ranking')}


def _criterion_ids(view: dict) -> list[str] | None:
    criteria = _criteria(view['profile'])
    return [c['criterion_id'] for c in criteria] if isinstance(criteria, list) else None


def _candidate_item(candidate: dict, order: list[str] | None) -> dict[str, Any]:
    """One comparison page item; a candidate that is not available has no governed values."""
    item = {key: candidate[key] for key in ('candidate_id', 'position', 'origin', 'support_state', 'account_id', 'account_key')}
    governed = ('assessment', 'judgments', 'unknowns', 'observation_ids', 'source_dates')
    body = candidate['body']
    if body is None:
        return {**item, **dict.fromkeys(governed)}
    if not candidate['body_readable']:
        return {**item, **dict.fromkeys(governed, body)}
    judgments = {j['criterion_id']: {key: j[key] for key in JUDGMENT_KEYS} for j in body['judgments']}
    ordered = [judgments[c] for c in order if c in judgments] if order is not None else list(judgments.values())
    return {**item, 'assessment': body.get('assessment'), 'judgments': ordered,
            'unknowns': [u for u in body['unknowns'] if not u.startswith('criterion:')],
            'observation_ids': body.get('observations'), 'source_dates': body.get('source_dates')}


def _freshness(view: dict, assessed_at: datetime) -> dict[str, Any] | None:
    """Capture freshness of the comparison by the installed coverage rule, at the decision time; ``None`` unless every candidate is available."""
    from .coverage import assess

    candidates = view['candidates']
    if not view['current'] or not all(c['support_state'] == 'available' and c['body_readable'] for c in candidates):
        return None
    result = assess([{'id': c['candidate_id'], 'body': c['body']} for c in candidates], str(view['draft']['id']), assessed_at)['result']
    return {key: result[key] for key in FRESHNESS_KEYS}


def _statement_inputs(view: dict, decided_at: datetime) -> dict[str, Any]:
    """Source facts of the result statement that do not depend on the shortlist revision."""
    from .coverage import PROFILE

    draft, coverage, document, candidates = view['draft'], view['coverage'], view['document'], view['candidates']
    readable_coverage = isinstance(coverage, dict) and 'candidate_count' in coverage
    execution = coverage.get('execution_profile') or {} if readable_coverage else {}
    retrieval = coverage.get('retrieval') if readable_coverage else None
    complete = all(c['support_state'] == 'available' and c['body_readable'] for c in candidates)
    assessments = [c['body'].get('assessment') for c in candidates] if complete else None
    available = [c for c in candidates if c['support_state'] == 'available']
    rows = [s for c in available for s in c['dependencies']]
    profile = view['profile'] if isinstance(view['profile'], dict) and 'criteria' in view['profile'] else {}
    return {'candidate_count': len(candidates),
            'excluded_count': assessments.count(EXCLUDED) if assessments is not None else None,
            'deferred_count': assessments.count(DEFERRED) if assessments is not None else None,
            'market': ({'target_market': document['target_market'], 'platforms': document.get('platforms')}
                       if 'objective' in document else {'target_market': None, 'platforms': None}),
            'source_coverage': _projected_coverage(coverage) if readable_coverage else None,
            'time_window': {'publication_from': coverage.get('requested_publication_from') if readable_coverage else None,
                            'publication_to': coverage.get('requested_publication_to') if readable_coverage else None,
                            'max_age_seconds': (view['scope'] or {}).get('max_age_seconds')},
            'criteria_profile_version': profile.get('criteria_profile_version'),
            'criteria_interpretation_id': str(draft['criteria_interpretation_id']) if draft['criteria_interpretation_id'] else None,
            'scope_compiler': execution.get('scope_compiler'),
            'coverage_profile': PROFILE['version'] if view['current'] else None,
            'evidence_counts': {'observation_count': len({str(s['observation_id']) for s in rows}),
                                'assertion_count': len({str(s['source_assertion_id']) for s in rows if s['source_assertion_id']}),
                                'interpretation_count': len({str(s['interpretation_id']) for s in rows if s['interpretation_id']})},
            'diagnostics': sorted(set(retrieval.get('diagnostics') or ())) if isinstance(retrieval, dict) else [],
            'freshness': _freshness(view, decided_at)}


def _unknown_codes(candidates) -> list[str]:
    return sorted({u for c in candidates if c['support_state'] == 'available' and c['body_readable'] and c['body'] is not None
                   for u in c['body']['unknowns'] if not u.startswith('criterion:')})


def _withheld_view(checked_at: datetime, selection: dict, withheld: _Withheld) -> dict[str, Any]:
    return {'outcome': 'withheld', 'checked_at': checked_at, 'metadata': {'selection': selection, 'reason': withheld.reason, **withheld.fields}}


def read_comparison_page(store: CampaignStore, comparison_id: str, actor: ActorContext, *, include_synthetic: bool = False,
                         after: int | None = None, limit: int = 20) -> dict[str, Any]:
    """Return one governed candidate page of one comparison, in ``position`` order after ``after``.

    ``limit`` is 1-23; ``after`` is ``None`` or the position (0 to 2,147,483,647) of the last candidate
    of the previous page. Bad bounds raise ``invalid_comparison_page``. The result is
    ``{outcome: 'governed', checked_at, owners, comparison, candidates, next_after,
    statement}`` or ``{outcome: 'withheld', checked_at, metadata}``. ``owners`` covers
    every support row of every candidate; ``statement`` holds the source facts of the
    whole comparison. Stored JSON that the loader rule cannot read is
    ``{state: 'unreadable', code}`` in place of the stored value. The support state is
    the one ``support_state`` rule; the read writes only the retention purge.
    """
    actor.require_workspace(store.workspace_id)
    if (type(include_synthetic) is not bool or type(limit) is not int or not 1 <= limit <= COMPARISON_PAGE_LIMIT
            or after is not None and (type(after) is not int or not 0 <= after <= MAX_POSITION)):
        raise EvidenceError('invalid_comparison_page')
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        try:
            view = _open_comparison(store, connection, comparison_id, actor, include_synthetic)
        except _Withheld as withheld:
            return _withheld_view(checked_at, {'kind': 'comparison', 'comparison_id': comparison_id}, withheld)
    draft, order = view['draft'], _criterion_ids(view)
    following = [c for c in view['candidates'] if after is None or c['position'] > after]
    page = following[:limit]
    profile = view['profile']
    comparison = {'comparison_id': comparison_id, 'campaign_id': str(draft['campaign_id']), 'brief_id': str(draft['brief_id']),
                  'brief_version': draft['brief_version'],
                  'source_mode': 'current_knowledge' if view['current'] else 'frozen_dataset', 'method_version': draft['method_version'],
                  'prepared_by': draft['prepared_by'], 'actor_kind': draft['actor_kind'], 'prepared_at': draft['prepared_at'].isoformat(),
                  'criteria_interpretation_id': str(draft['criteria_interpretation_id']) if draft['criteria_interpretation_id'] else None,
                  'criteria_profile_version': profile.get('criteria_profile_version') if isinstance(profile, dict) and 'criteria' in profile else None,
                  'criteria': _criteria(profile), 'coverage': _projected_coverage(view['coverage'])}
    statement = {**_statement_inputs(view, draft['prepared_at']), 'unknowns': _unknown_codes(view['candidates'])}
    return {'outcome': 'governed', 'checked_at': checked_at, 'owners': view['owners'], 'comparison': comparison,
            'candidates': [_candidate_item(c, order) for c in page],
            'next_after': page[-1]['position'] if len(following) > limit else None, 'statement': statement}


def _criterion_code(code: Any) -> bool:
    return isinstance(code, str) and code.startswith('criterion:')


def _rationale(judgments: list[dict], order: list[str] | None, acknowledged: Any) -> list[dict[str, Any]]:
    """The judgment references of one selected item in criteria order; ``acknowledged`` is true when the revision acknowledges ``criterion:<id>``."""
    codes = set(acknowledged) if isinstance(acknowledged, list) else set()
    refs = {j['criterion_id']: {**{key: j[key] for key in RATIONALE_KEYS}, 'acknowledged': f"criterion:{j['criterion_id']}" in codes}
            for j in judgments}
    return [refs[c] for c in order if c in refs] if order is not None else list(refs.values())


def read_shortlist_view(store: CampaignStore, shortlist_id: str, actor: ActorContext, *, include_synthetic: bool = False,
                        after: int | None = None, limit: int = 20) -> dict[str, Any]:
    """Reopen one shortlist revision as a governed view with one page of its selected items (S12-R1-C8).

    The result is ``{outcome: 'governed', checked_at, owners, shortlist, statement}`` or
    ``{outcome: 'withheld', checked_at, metadata}``. ``shortlist`` has the
    ``read_shortlist`` keys (``ranking_assessment`` as source-free metadata with its
    ``review_required``), plus ``curation_successors`` (``[version, shortlist_id]`` of each
    revision that names this one as its source), ``selected_count`` and ``next_after``.
    ``selected`` is one page in rank order: ``limit`` is 1-23 and ``after`` is ``None`` or
    the rank index (0 to 2,147,483,647) of the last item of the previous page; bad bounds raise
    ``invalid_shortlist_page``. ``criteria`` comes one time, in the shape of the R13
    ``criteria`` (``{criterion_id, label, kind, value, required, operator, unknown_handling,
    importance}``), and ``executable_profile`` holds the other profile keys only. Each
    ``rationale`` item is the judgment reference ``{criterion_id, state, review_status,
    acknowledged}`` in criteria order; ``gaps`` and ``acknowledged_unknowns``
    hold no ``criterion:<id>`` code, because the judgment with that ID and state
    ``unknown`` states it. ``review_required``, ``selected_count`` and the statement cover
    every selected item. Selected items keep IDs, account key and position; their reason,
    rationale, gaps, support manifest and evidence are null unless the candidate is
    available. A stored value that the loader rule cannot read is ``{state: 'unreadable',
    code}``. No write except the retention purge.
    """
    actor.require_workspace(store.workspace_id)
    if type(include_synthetic) is not bool:
        raise EvidenceError('invalid_synthetic_visibility')
    if (type(limit) is not int or not 1 <= limit <= SHORTLIST_PAGE_LIMIT
            or after is not None and (type(after) is not int or not 0 <= after <= MAX_POSITION)):
        raise EvidenceError('invalid_shortlist_page')
    with store.db.connect() as connection:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        revision = connection.execute(
            'SELECT r.id,r.campaign_id,r.brief_id,r.comparison_id,r.version,r.status,r.source_shortlist_id,r.recorded_by,r.actor_kind,'
            'r.recorded_at,r.method_version,r.ordering,r.selection_summary::text AS summary,r.coverage_assessment::text AS coverage,'
            'c.shortlist_version FROM shortlist_revisions r JOIN campaigns c ON c.id=r.campaign_id WHERE r.id=%s AND c.workspace_id=%s',
            (shortlist_id, store.workspace_id)).fetchone() if _uuid(shortlist_id) else None
        if revision is None:
            raise EvidenceError('shortlist_not_found')
        try:
            view = _open_comparison(store, connection, str(revision['comparison_id']), actor, include_synthetic)
        except _Withheld as withheld:
            return _withheld_view(checked_at, {'kind': 'shortlist', 'shortlist_id': shortlist_id}, withheld)
        rows = connection.execute('SELECT candidate_id,reason,reason_basis,reason_withdrawn,position,support_ids,'
                                  'acknowledged_unknowns::text AS acknowledged FROM shortlist_selections WHERE revision_id=%s '
                                  'ORDER BY position NULLS LAST,id', (shortlist_id,)).fetchall()
        ranking = connection.execute('SELECT id,status,reason,configuration::text AS configuration,candidate_ids,recorded_at,finished_at,'
                                     "configuration->>'method_version' AS ranking_method,(configuration->'ranking_profile')::text AS ranking_profile "
                                     'FROM campaign_ranking_assessments WHERE shortlist_id=%s', (shortlist_id,)).fetchone()
        successors = connection.execute('SELECT id,version FROM shortlist_revisions WHERE source_shortlist_id=%s ORDER BY version',
                                        (shortlist_id,)).fetchall()
    candidates = {c['candidate_id']: c for c in view['candidates']}
    claims, order = view['claims'], _criterion_ids(view)
    selected = []
    for row in rows:
        candidate = candidates[str(row['candidate_id'])]
        state = 'unavailable' if row['reason_withdrawn'] else candidate['support_state']
        body = candidate['body'] if state == 'available' else None
        unreadable_body = body is not None and not candidate['body_readable']
        support_ids = [str(s) for s in row['support_ids']]
        cited = {str(s['interpretation_id']) for s in candidate['dependencies'] if s['interpretation_id'] is not None}
        acknowledged = decode_stored(row['acknowledged'], _readable_codes, SHORTLIST_UNREADABLE)[0]
        selected.append({'candidate_id': candidate['candidate_id'], 'account_key': candidate['account_key'],
                         'account_id': candidate['account_id'], 'reason': row['reason'] if state == 'available' else None,
                         'reason_basis': row['reason_basis'], 'reason_state': state, 'position': row['position'],
                         'gaps': (body if unreadable_body else [u for u in body['unknowns'] if not _criterion_code(u)])
                         if body is not None else None,
                         'support_manifest': (body if unreadable_body else body.get('support_manifest')) if body is not None else None,
                         'rationale': (body if unreadable_body else _rationale(body['judgments'], order, acknowledged))
                         if body is not None else None,
                         'support_ids': support_ids,
                         'acknowledged_unknowns': [c for c in acknowledged if not _criterion_code(c)] if isinstance(acknowledged, list)
                         else acknowledged,
                         'evidence': [claims[i] for i in support_ids if i in cited and i in claims] if state == 'available' else None,
                         'review_required': state != 'available'})
    states = [c['support_state'] for c in view['candidates']]
    assessment, configuration = None, None
    if ranking is not None:
        configuration, readable = decode_stored(ranking['configuration'], _readable_ranking, RANKING_ASSESSMENT_UNREADABLE)
        ids = {str(i) for i in ranking['candidate_ids']}
        assessment = configuration if not readable else {
            'assessment_id': str(ranking['id']), 'status': ranking['status'], 'reason': ranking['reason'],
            **{key: configuration.get(key) for key in ('method_version', 'schema_version', 'ranking_profile', 'model', 'model_version',
                                                       'execution_mode')},
            'review_required': any(c['support_state'] != 'available' for c in view['candidates'] if c['candidate_id'] in ids),
            'recorded_at': ranking['recorded_at'].isoformat(), 'finished_at': ranking['finished_at'].isoformat() if ranking['finished_at'] else None}
        # The execution profile needs only the method and the ranking profile; PostgreSQL extracts them, so a tamper of another key keeps them.
        profile = _decode(ranking['ranking_profile'])
        configuration = {'configuration': {'method_version': ranking['ranking_method'],
                                           'ranking_profile': profile if isinstance(profile, dict) else None}, 'assessed': bool(ids)}
    coverage_assessment, readable = decode_stored(revision['coverage'], _readable_coverage_assessment, SHORTLIST_UNREADABLE)
    coverage = view['coverage']
    base = coverage.get('execution_profile') if isinstance(coverage, dict) and 'candidate_count' in coverage else None
    shortlist = {'shortlist_id': shortlist_id, 'campaign_id': str(revision['campaign_id']), 'brief_id': str(revision['brief_id']),
                 'comparison_id': str(revision['comparison_id']), 'version': revision['version'], 'status': revision['status'],
                 'source_shortlist_id': str(revision['source_shortlist_id']) if revision['source_shortlist_id'] else None,
                 'recorded_by': revision['recorded_by'], 'actor_kind': revision['actor_kind'], 'recorded_at': revision['recorded_at'].isoformat(),
                 'method_version': revision['method_version'], 'ordering': revision['ordering'],
                 'selection_summary': decode_stored(revision['summary'], _readable_summary, SHORTLIST_UNREADABLE)[0],
                 # The criteria come one time, in the R13 item shape; the profile keeps its other keys (S12 GF1).
                 'criteria': _criteria(view['profile']), 'executable_profile': _profile_without_criteria(view['profile']),
                 'execution_profile': shortlist_execution_profile(base, ranking=configuration, method_version=revision['method_version'],
                                                                  ordering=revision['ordering'],
                                                                  source_shortlist_id=revision['source_shortlist_id']),
                 'ranking_assessment': assessment, 'coverage': _projected_coverage(coverage),
                 'coverage_assessment': gated_coverage(coverage_assessment, states) if readable else coverage_assessment,
                 'current_shortlist_version': revision['shortlist_version'], 'exploratory': True,
                 'review_required': any(s['review_required'] for s in selected),
                 'curation_successors': [[row['version'], str(row['id'])] for row in successors]}
    cited_rows = [s for item in selected if item['reason_state'] == 'available'
                  for s in candidates[item['candidate_id']]['dependencies']]
    available_selected = [candidates[item['candidate_id']] for item in selected if item['reason_state'] == 'available']
    statement = {**_statement_inputs(view, revision['recorded_at']), 'unknowns': _unknown_codes(available_selected),
                 'evidence_ids': sorted({str(value) for s in cited_rows
                                         for value in (s['observation_id'], s['source_assertion_id'], s['interpretation_id']) if value})}
    start = 0 if after is None else after + 1
    page = selected[start:start + limit]
    shortlist.update(selected=page, selected_count=len(selected),
                     next_after=start + limit - 1 if len(selected) > start + limit else None)
    return {'outcome': 'governed', 'checked_at': checked_at, 'owners': view['owners'], 'shortlist': shortlist, 'statement': statement}


# S30 learning reads. Each returns ``stored_json.DAMAGED`` in place of a stored value that its producer does not write;
# only the P1 adapter (``smi_review.learning_reads``) turns it into the P1 unreadable marker.

def _decoded(raw: Any) -> Any:
    """Decode stored JSON text with ``marked_loads``; a container deeper than the decode bound damages only its own field."""
    return DAMAGED if raw is None else marked_loads(cut_deep(raw))


def _text_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def learning_brief(raw: Any) -> tuple[dict[str, Any], bool]:
    """The P1 fields of one stored brief document (``objective``, ``product_ids``) and whether the plan check can read it.

    A field that is not of its type is ``DAMAGED``. The plan check needs a readable ``objective``, ``brand_id``,
    ``catalog_id`` and ``product_ids``.
    """
    document = _decoded(raw)
    if not isinstance(document, dict):
        return {'objective': DAMAGED, 'product_ids': DAMAGED}, False
    objective = document.get('objective')
    products = document.get('product_ids')
    fields = {'objective': objective if isinstance(objective, str) else DAMAGED,
              'product_ids': list(products) if isinstance(products, list) and _text_list(products) else DAMAGED}
    readable = (DAMAGED not in fields.values() and isinstance(document.get('brand_id'), str)
                and isinstance(document.get('catalog_id'), str))
    return fields, readable


def _selected_count(raw: Any, rows: int) -> Any:
    """The ``selected_count`` of a saved ``selection_summary``; a legacy null summary counts the saved selection rows."""
    if raw is None:
        return rows
    summary = _decoded(raw)
    count = summary.get('selected_count') if isinstance(summary, dict) else None
    return count if readable_count(count) else DAMAGED


def learning_context(store: CampaignStore, campaign_id: str, actor: ActorContext, *, connection, limit: int = 50) -> dict[str, Any]:
    """Return the source-free P1 campaign context (S30 LR1) in the caller transaction; no write and no validity port.

    Keys: ``campaign_id``, ``brief`` (``brief_id``, ``version``, ``objective``, ``product_ids`` of the current brief),
    ``brief_readable``, ``shortlists`` (the ``limit`` newest by version: ``shortlist_id``, ``version``, ``status``,
    ``brief_id``, ``actor_kind``, ``method_version``, ``source_mode`` and ``selected_count``), ``shortlist_count``
    (every shortlist of the campaign) and ``current_brief_shortlist`` (a shortlist of any age has the current brief).
    An unknown or malformed ID raises ``campaign_not_found``.
    """
    actor.require_workspace(store.workspace_id)
    row = connection.execute(
        'SELECT b.id AS brief_id,b.version,b.document::text AS document,'
        '(SELECT count(*) FROM shortlist_revisions r WHERE r.campaign_id=c.id) AS shortlist_count,'
        'EXISTS(SELECT 1 FROM shortlist_revisions r WHERE r.campaign_id=c.id AND r.brief_id=b.id) AS current_shortlist '
        'FROM campaigns c JOIN campaign_briefs b ON b.campaign_id=c.id AND b.version=c.brief_version '
        'WHERE c.id=%s AND c.workspace_id=%s', (campaign_id, store.workspace_id)).fetchone() if _uuid(campaign_id) else None
    if row is None:
        raise EvidenceError('campaign_not_found')
    rows = connection.execute(
        'SELECT r.id,r.version,r.status,r.brief_id,r.actor_kind,r.method_version,d.knowledge_query_result_id IS NOT NULL AS current,'
        'r.selection_summary::text AS summary,(SELECT count(*) FROM shortlist_selections s WHERE s.revision_id=r.id) AS selections '
        'FROM shortlist_revisions r JOIN comparison_drafts d ON d.id=r.comparison_id WHERE r.campaign_id=%s '
        'ORDER BY r.version DESC LIMIT %s', (campaign_id, limit)).fetchall()
    fields, readable = learning_brief(row['document'])
    return {'campaign_id': campaign_id, 'brief': {'brief_id': str(row['brief_id']), 'version': row['version'], **fields},
            'brief_readable': readable,
            'shortlists': [{'shortlist_id': str(r['id']), 'version': r['version'], 'status': r['status'], 'brief_id': str(r['brief_id']),
                            'actor_kind': r['actor_kind'], 'method_version': r['method_version'],
                            'source_mode': 'current_knowledge' if r['current'] else 'frozen_dataset',
                            'selected_count': _selected_count(r['summary'], r['selections'])} for r in rows],
            'shortlist_count': row['shortlist_count'], 'current_brief_shortlist': row['current_shortlist']}


def shortlist_owners(store: CampaignStore, connection, shortlist_id: str, actor: ActorContext) -> dict[str, Any] | None:
    """Return the validity metadata of every support row of one shortlist, in the caller transaction (S30 LR3).

    The owners are those of ``read_candidate_evidence`` (``campaigns``, ``ingestion`` or the frozen dataset, ``knowledge``)
    over the support rows of the selected candidates. A shortlist with no support row gives one entry
    ``{"support": {checked_at: transaction time, frontier: "none", expiries: []}}``. ``None`` means that an owner
    refused the support (a synthetic or incomplete dataset): the caller withholds the read.
    """
    actor.require_workspace(store.workspace_id)
    draft = connection.execute('SELECT d.id,d.dataset_id,d.knowledge_query_result_id FROM shortlist_revisions r '
                               'JOIN comparison_drafts d ON d.id=r.comparison_id JOIN campaigns c ON c.id=r.campaign_id '
                               'WHERE r.id=%s AND c.workspace_id=%s', (shortlist_id, store.workspace_id)).fetchone() if _uuid(shortlist_id) else None
    if draft is None:
        raise EvidenceError('shortlist_not_found')
    supports = connection.execute('SELECT DISTINCT s.observation_id,s.source_assertion_id,s.interpretation_id FROM comparison_support s '
                                  'JOIN shortlist_selections selected ON selected.candidate_id=s.candidate_id WHERE selected.revision_id=%s '
                                  'ORDER BY s.observation_id,s.source_assertion_id,s.interpretation_id', (shortlist_id,)).fetchall()
    if not supports:
        checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
        return {'support': {'checked_at': checked_at, 'frontier': 'none', 'expiries': []}}
    try:
        return _support_owners(store, connection, draft, supports, actor, False)
    except _Withheld:
        return None
