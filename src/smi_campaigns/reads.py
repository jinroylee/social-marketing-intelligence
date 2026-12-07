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
