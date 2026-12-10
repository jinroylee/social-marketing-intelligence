"""The S13 TR4 composition: the task lineage with the current state of its support items (AC6).

``current`` composes ``TaskLineage.read`` with the validity ports of the ingestion owner
(``IngestedEvidence.validity``) and the knowledge owner (``KnowledgeQueries.validity``).
It writes no task row. The source owner may purge expired or withdrawn source data
while it checks validity, as its other reads do. Both ports are called with synthetic
visibility, and this module leaves out synthetic items itself when ``include_synthetic``
is false, so that a synthetic task is a restricted read and not an error.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgeQueries

from .. import progress
from ..status import closed_scope
from ..store import AcquisitionTasks

SHOWN_SUPPORT = 100
CHECKED_SUPPORT = 10_000
HEADER_LIMIT = 20
LIMIT_KEYS = ('max_requests', 'max_pages', 'max_records', 'max_bytes')
AUTHORITY_SCOPE_KEYS = ('route', 'route_version', 'campaign_id', 'brief_id', 'brief_version', 'shortlist_id', 'schedule')
RUN_KEYS = ('run_id', 'status', 'input_complete', 'requests_used', 'bytes_used', 'records_used', 'issue_count', 'counts', 'waiting')


def _count(value: Any) -> int | None:
    return value if type(value) is int and 0 <= value <= 2**53 - 1 else None


def _pairs(stored: Any) -> list[tuple[str, str]]:
    """The (observation_id, derivation_id) pairs of a stored support list; an item of a wrong shape is not support."""
    pairs = []
    for item in stored if isinstance(stored, list) else []:
        if isinstance(item, dict):
            observation, derivation = progress.canonical_task_id(item.get('observation_id')), progress.canonical_task_id(item.get('derivation_id'))
            if observation and derivation:
                pairs.append((observation, derivation))
    return pairs


def _calls(pairs: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """Split the checked pairs into validity calls in which each observation occurs at most once (S13-R1-C7).

    The k-th pair of one observation goes to call k, so pairs with unique observations make one call. Each call
    holds at most ``CHECKED_SUPPORT`` pairs because the read checks at most that many pairs.
    """
    calls: list[list[tuple[str, str]]] = []
    seen: dict[str, int] = {}
    for pair in pairs:
        index = seen.get(pair[0], 0)
        seen[pair[0]] = index + 1
        if index == len(calls):
            calls.append([])
        calls[index].append(pair)
    return calls


def _usable(member: dict | None, include_synthetic: bool) -> bool:
    return (member is not None and member['readable'] and member['can_process'] and member['can_display'] and member['can_retain']
            and member['current'] and (include_synthetic or not member['synthetic']))


def _attempt(attempt: dict) -> dict[str, Any]:
    run = attempt['run']
    sources = {(o['source']['adapter'], o['source']['provider'], o['source']['format_version']) for o in run.get('observations', [])}
    resumed = attempt['resumed_by'] if isinstance(attempt['resumed_by'], list) else []
    phases = attempt['phases'] if isinstance(attempt['phases'], list) else []
    return {'attempt_id': attempt['attempt_id'], 'number': attempt['number'], 'run_id': run['run_id'],
            'recovery_count': attempt['recovery_count'], 'started_at': attempt['started_at'], 'finished_at': attempt['finished_at'],
            'producer': progress.known_actor(attempt['producer']), 'resumed_by': [progress.known_actor(a) for a in resumed[-20:]],
            'phases': [p if isinstance(p, str) and p in progress.PHASES else 'unknown' for p in phases[-100:]],
            'run': {**{key: run[key] for key in RUN_KEYS},
                    'sources': [{'adapter': a, 'provider': p, 'format_version': f} for a, p, f in sorted(sources, key=str)]}}


def _authority(installed: dict[str, Any], stored_scope: Any) -> dict[str, Any]:
    """The installed authority with its scope keys in the closed shape of TR2 ``scope`` and the initiator as a known actor."""
    closed = closed_scope(stored_scope if isinstance(stored_scope, dict) else {})
    authority = {key: closed.get(key) if key in AUTHORITY_SCOPE_KEYS else value for key, value in installed.items()}
    return authority | {'initiator': progress.known_actor(installed.get('initiator'))}


def current(lineage, task_id: str, actor: ActorContext, *, include_synthetic: bool) -> dict[str, Any]:
    """Return ``{'outcome', 'owners', 'data'}`` for TR4, or ``{'outcome': 'withheld', 'reason'}``.

    ``owners`` holds the metadata of each validity port that the read called; a task with
    no support item and no publication member calls none (a source-free read). Each owner
    ``checked_at`` is the time of its own transaction; the TR4 executor uses the earliest
    one as the request time.
    """
    trace = lineage.read(task_id, actor, include_synthetic=include_synthetic)
    task = AcquisitionTasks(lineage.db, lineage.workspace_id).read(task_id, actor)
    attempts = sorted(trace['attempts'], key=lambda a: (a['started_at'], a['attempt_id']), reverse=True)
    runs: dict[tuple[str, str], str] = {}
    items: list[tuple[str, str]] = []
    for attempt in trace['attempts']:
        for pair in _pairs(attempt['prepared_support']):
            runs.setdefault(pair, attempt['run']['run_id'])
            items.append(pair)
    for publication in trace['publications']:
        items += _pairs(publication['support'])
    items = list(dict.fromkeys(items))
    checked = items if len(items) <= CHECKED_SUPPORT else items[:SHOWN_SUPPORT]
    owners: dict[str, Any] = {}
    shown: list[dict[str, Any]] = []
    restricted = 0
    expiries: list[str] = []
    try:
        if checked:
            answers: dict[tuple[str, str], Any] = {}
            results = []
            for call in _calls(checked):
                validity = IngestedEvidence(lineage.db, lineage.workspace_id).validity(call, actor, include_synthetic=True)
                results.append(validity)
                answers.update({pair: validity['members'].get(pair[0]) for pair in call})
            for observation_id, derivation_id in checked:
                member = answers[(observation_id, derivation_id)]
                if member is None or member['derivation_id'] != derivation_id or not _usable(member, include_synthetic):
                    restricted += 1
                    continue
                if len(shown) < SHOWN_SUPPORT:
                    shown.append({'observation_id': observation_id, 'derivation_id': derivation_id, 'run_id': runs.get((observation_id, derivation_id)),
                                  'state': 'usable'})
                    if member['expires_at'] is not None:
                        expiries.append(member['expires_at'])
            # One owner entry for all calls: the earliest check time and one frontier digest over the call frontiers.
            frontier = results[0]['frontier'] if len(results) == 1 else hashlib.sha256(
                json.dumps([r['frontier'] for r in results]).encode()).hexdigest()
            owners['ingestion'] = {'checked_at': min(r['checked_at'] for r in results), 'frontier': frontier, 'expiries': expiries}
        coverage = task['coverage'].get('interpretation') if isinstance(task['coverage'], dict) else None
        claims = coverage.get('interpretation_ids') if isinstance(coverage, dict) else None
        interpretation_ids = list(dict.fromkeys(i for i in claims if progress.canonical_task_id(i)))[:CHECKED_SUPPORT] if isinstance(claims, list) else []
        if interpretation_ids:
            knowledge = KnowledgeQueries(lineage.db, lineage.workspace_id).validity(interpretation_ids, actor, include_synthetic=True)
            owners['knowledge'] = {'checked_at': knowledge['checked_at'], 'frontier': knowledge['frontier'], 'expiries': knowledge['expiries']}
    except EvidenceError as error:
        if error.code in {'ingested_support_not_found', 'knowledge_interpretation_not_found'}:
            return {'outcome': 'withheld', 'reason': 'unavailable'}
        raise
    publications = [{'publication_id': p['publication_id'], 'availability': p['availability'],
                     'available_members': p['current_support']['available_members'],
                     'unavailable_members': p['current_support']['unavailable_members']} for p in trace['publications']]
    limits = trace['limits']
    visible = len(checked) - restricted + len(items) - len(checked)
    data = {'task_id': trace['task_id'], 'authority': _authority(trace['authority'], task['scope']),
            'limits': {key: _count(limits.get(key)) for key in LIMIT_KEYS} if isinstance(limits, dict) else
            {'state': 'unreadable', 'code': progress.TASK_VALUE_UNREADABLE},
            'stages': trace['stages'], 'attempts': [_attempt(a) for a in attempts[:HEADER_LIMIT]], 'attempt_count': len(attempts),
            'attempts_truncated': len(attempts) > HEADER_LIMIT, 'publications': publications[:HEADER_LIMIT],
            'publication_count': len(publications), 'publications_truncated': len(publications) > HEADER_LIMIT,
            'support': shown, 'support_count': len(items), 'support_restricted': restricted,
            # The items not left out: the usable checked items and the items not checked. The list is truncated when it
            # holds fewer; this is also the count of the reply-budget CappedList, so a budget cut sets the same flag.
            'support_visible': visible, 'support_truncated': len(shown) < visible,
            'costs_href': f'/tasks/{trace["task_id"]}/costs', 'include_synthetic': include_synthetic}
    return {'outcome': 'governed', 'owners': owners, 'data': data}
