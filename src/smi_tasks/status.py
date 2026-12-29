"""The S13 task list page (TR1) and status read (TR2) of the task owner.

Both reads compute the T1 state with ``progress.state`` over the same SQL inputs.
They write no row. A stored value of a wrong type reads as null (a scalar or count)
or as the unreadable value (an object or a list), so the read never raises for it
(S13-G20). Only closed codes and the human-entered scope text leave this module.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from psycopg import sql
from psycopg.types.json import set_json_loads

from smi_ingestion.adapters.keyword_fixture import ROUTE
from smi_ingestion.adapters.local import parse_time
from smi_ingestion.adapters.tiktok_keyword import ROUTE as LIVE_ROUTE
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import tolerant_loads

from . import progress, runnable
from .lineage import COVERAGE_KEYS
from .plans import codes as plan_codes

STATUSES = frozenset({'queued', 'collecting', 'ingesting', 'publishing', 'waiting', 'completed', 'failed'})
OUTCOMES = frozenset({'usable_update', 'partial_update', 'no_usable_update', 'failure'})
ORIGINS = frozenset({'campaign', 'assistant', 'schedule'})
LIST_LIMIT = 100
HEADER_LIMIT = 20
VERSION_LENGTH = 200
MAX_COUNT = 2**53 - 1
LIMIT_KEYS = ('max_requests', 'max_pages', 'max_records', 'max_bytes')
HISTORY_KEYS = ('decision', 'reason', 'decided_at', 'prior_task_id', 'prior_publication_id', 'publication_id', 'processing_complete', 'outcome')
ALLOWANCE_KEYS = ('accounting_day', 'accounting_timezone', 'limit', 'used', 'remaining', 'enforcement')
# The progress phases that a task stores, and the status fallback of an empty progress, as TR2 `progress.phase`.
PROGRESS_PHASES = frozenset(progress.PHASES) | STATUSES
INTERPRETATION_STATUSES = frozenset({'pending', 'prepared', 'no_catalogs', 'interpretation_failed'})
# TR2 shows these members of a plan step. The target, the operation ID and the support IDs stay with the plan owner.
PLAN_STEP_KEYS = ('number', 'kind', 'route', 'purpose', 'field', 'namespace', 'state', 'decision', 'reason', 'stop_class', 'source_outcome',
                  'field_support', 'earlier_unknown', 'estimate', 'bounds', 'avoidance', 'support_count', 'available_count', 'decided_at')
INTERPRETATION_COUNTS = ('processed', 'missing_caption', 'zero_matches', 'not_retained')


def _count(value: Any) -> int | None:
    return value if type(value) is int and 0 <= value <= MAX_COUNT else None


def page_query(status, outcome, origin, campaign_id, cursor, limit) -> None:
    """Refuse a task list query before any SQL: ``invalid_task_list_query``."""
    if (status is not None and (not isinstance(status, str) or status not in STATUSES)
            or outcome is not None and (not isinstance(outcome, str) or outcome not in OUTCOMES)
            or origin is not None and (not isinstance(origin, str) or origin not in ORIGINS)
            or campaign_id is not None and progress.canonical_task_id(campaign_id) is None
            or cursor is not None and progress.canonical_task_id(cursor) is None
            or type(limit) is not int or not 1 <= limit <= LIST_LIMIT):
        raise EvidenceError(progress.INVALID_TASK_LIST_QUERY)


def page(db, workspace_id: str, *, status=None, outcome=None, origin=None, campaign_id=None, cursor=None, limit=25) -> dict[str, Any]:
    """TR1: the matching tasks, ``submitted_at`` then task ID descending, strictly after ``cursor``; at most ``limit``."""
    page_query(status, outcome, origin, campaign_id, cursor, limit)
    where: list[sql.Composable] = [sql.SQL('t.workspace_id=%s')]
    params: list[Any] = [workspace_id]
    for column, value in (('status', status), ('outcome', outcome), ('origin', origin), ('campaign_id', campaign_id)):
        if value is not None:
            where.append(sql.SQL('t.{}=%s').format(sql.Identifier(column)))
            params.append(value)
    with db.connect() as connection:
        if cursor is not None:
            after = connection.execute('SELECT submitted_at FROM acquisition_tasks WHERE id=%s AND workspace_id=%s',
                                       (cursor, workspace_id)).fetchone()
            if after is None:
                raise EvidenceError(progress.INVALID_TASK_LIST_QUERY)
            where.append(sql.SQL('(t.submitted_at,t.id) < (%s,%s::uuid)'))
            params += [after['submitted_at'], cursor]
        query = sql.SQL('SELECT {},{} AS running FROM acquisition_tasks t WHERE {} ORDER BY t.submitted_at DESC,t.id DESC LIMIT %s').format(
            sql.SQL(progress.STATE_COLUMNS), sql.SQL(runnable.RUNNING), sql.SQL(' AND ').join(where))
        rows = connection.execute(query, (*params, limit + 1)).fetchall()
    tasks = [progress.list_item(row) for row in rows[:limit]]
    return {'tasks': tasks, 'next_cursor': tasks[-1]['task_id'] if len(rows) > limit else None}


# The closed shape of each projected scope key (AC7, S13-R1-C56). A stored value of another shape reads as null, so
# no key other than the human-entered purpose, search_queries and discovery.query can hold free text, a path or a URL.
TASK_ROUTES = frozenset({'fixture-json', ROUTE, LIVE_ROUTE})
INTENTS = frozenset({'refresh', 'fill', 'expansion'})
_HEX64 = re.compile('[0-9a-f]{64}')
# An identifier: a version, subject, platform, keyword or actor ID with no space, slash, backslash or quote.
_IDENTIFIER = re.compile('[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}')


def _identifier(value: Any) -> str | None:
    return value if isinstance(value, str) and _IDENTIFIER.fullmatch(value) else None


def _hex64(value: Any) -> str | None:
    return value if isinstance(value, str) and _HEX64.fullmatch(value) else None


def _member(allowed: frozenset[str]):
    return lambda value: value if isinstance(value, str) and value in allowed else None


def _time(value: Any) -> str | None:
    """A stored timezone-aware ISO 8601 time, as stored."""
    if not isinstance(value, str) or len(value) > 100:
        return None
    try:
        return value if parse_time(value) is not None else None
    except (ValueError, EvidenceError):
        return None


def _day(value: Any) -> str | None:
    try:
        return value if isinstance(value, str) and date.fromisoformat(value).isoformat() == value else None
    except ValueError:
        return None


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _each(check):
    return lambda value: [check(item) for item in value] if isinstance(value, list) else None


_FORMS = {'route': _member(TASK_ROUTES), 'route_version': _identifier, 'manifest_hash': _hex64, 'execution_digest': _hex64,
          'campaign_id': progress.canonical_task_id, 'brief_id': progress.canonical_task_id, 'brief_version': _count,
          'shortlist_id': progress.canonical_task_id, 'purpose': _text, 'intent': _member(INTENTS), 'subject_ids': _each(_identifier),
          'search_queries': _each(_text), 'published_from': _time, 'published_before': _time, 'platforms': _each(_identifier),
          'unsearched_platforms': _each(_identifier), 'coverage_profile': _identifier, 'coverage_assessed_at': _time, 'catalog_digest': _hex64}
_DISCOVERY_FORMS = {'query': _text, 'subject_ids': _each(_identifier), 'published_from': _time, 'published_before': _time}
_SCHEDULE_FORMS = {'occurrence_id': progress.canonical_task_id, 'configuration_version': _count, 'keyword_key': _identifier,
                   'accounting_day': _day, 'operator_id': _identifier}
SCOPE_KEYS, DISCOVERY_KEYS, SCHEDULE_KEYS = tuple(_FORMS), tuple(_DISCOVERY_FORMS), tuple(_SCHEDULE_FORMS)


def closed_scope(stored: dict[str, Any]) -> dict[str, Any]:
    """The closed projection of a stored scope object, shared by TR2 ``scope`` and TR4 ``authority``.

    A key is present when it is stored; its value is the stored value when it has the closed shape of that key, else null.
    """
    scope = {key: form(stored[key]) for key, form in _FORMS.items() if key in stored}
    for key, forms in (('discovery', _DISCOVERY_FORMS), ('schedule', _SCHEDULE_FORMS)):
        if isinstance(stored.get(key), dict):
            scope[key] = {name: form(stored[key][name]) for name, form in forms.items() if name in stored[key]}
    return scope


def _scope(stored: Any) -> Any:
    """TR2 ``scope``: the closed projection; the manifest references only as their count."""
    if not isinstance(stored, dict):
        return unreadable()
    scope = closed_scope(stored)
    if 'references' in stored:
        scope['reference_count'] = len(stored['references']) if isinstance(stored['references'], list) else None
    return scope


def unreadable() -> dict[str, str]:
    return {'state': 'unreadable', 'code': progress.TASK_VALUE_UNREADABLE}


def _limits(stored: Any) -> Any:
    if not isinstance(stored, dict):
        return unreadable()
    return {key: _count(stored.get(key)) for key in LIMIT_KEYS}


# The old task page showed what the stored coverage covers. TR2 keeps these facts as closed values.
COVERAGE_STATEMENTS = {'scope': frozenset({'bounded_query_discovery', 'bounded_requested_input'}), 'market_coverage': frozenset({'unknown'})}


def _coverage(stored: Any) -> Any:
    if not isinstance(stored, dict):
        return unreadable()
    projected: dict[str, Any] = {}
    for key in COVERAGE_KEYS:
        if key in stored:
            value = stored[key]
            projected[key] = (value if type(value) is bool else None) if key == 'retrieval_skipped' else _count(value)
    for key, allowed in COVERAGE_STATEMENTS.items():
        if key in stored:
            value = stored[key]
            projected[key] = value if type(value) is str and value in allowed else None
    return projected


def _interpretation(stored: Any) -> dict[str, Any] | None:
    """The interpretation panel of the old task page: status and the six counts."""
    interpretation = stored.get('interpretation') if isinstance(stored, dict) else None
    if not isinstance(interpretation, dict) or not isinstance(interpretation.get('status'), str) \
            or interpretation['status'] not in INTERPRETATION_STATUSES:
        return None
    coverage = interpretation.get('coverage')
    counts: dict[str, Any] = coverage if isinstance(coverage, dict) else {}
    catalogs, claims = interpretation.get('catalogs'), interpretation.get('interpretation_ids')
    published = bool(_count(stored.get('published_members')))
    return {'status': interpretation['status'], 'catalog_count': len(catalogs) if isinstance(catalogs, list) else None,
            **{key: _count(counts.get(key, 0)) for key in INTERPRETATION_COUNTS},
            'published_claims': (len(claims) if isinstance(claims, list) else None) if published else 0}


def _progress(stored_type: str | None, view: dict[str, Any]) -> dict[str, Any]:
    """TR2 ``progress``: unreadable for a stored value that is not a JSON object; JSON null and ``{}`` keep the status fallback."""
    if stored_type not in (None, 'object', 'null'):
        return unreadable()
    phase = view.get('phase')
    return {'phase': phase if isinstance(phase, str) and phase in PROGRESS_PHASES else 'unknown'}


def _waiting(row) -> dict[str, Any] | None:
    """TR2 ``waiting``: the installed waiting-code rule; resumable only when no live session holds the task (S13-G12, G13, G23)."""
    if row['status'] != 'waiting':
        return None
    code, excluded = runnable.waiting_code(row)
    if excluded is not None or code not in progress.EVENT_CODES:
        code = progress.UNCLASSIFIED_WAIT
    resumable = (code in runnable.RETRYABLE_WAIT_CODES and row['resumable_type'] == 'boolean' and row['resumable'] == 'true'
                 and not row['running'])
    due = runnable.instant(row['not_before']) if row['has_not_before'] and row['not_before_type'] == 'string' else None
    return {'code': code, 'resumable': resumable, 'retry_not_before': due.isoformat() if due else None}


def _closed(value: Any, keys: tuple[str, ...]) -> dict[str, Any] | None:
    return {key: value[key] for key in keys if key in value} if isinstance(value, dict) else None


def _counts(value: Any) -> dict[str, int | None] | None:
    return {str(key): _count(count) for key, count in value.items()} if isinstance(value, dict) else None


def _allowance(value: Any) -> dict[str, Any] | None:
    allowance = _closed(value, ALLOWANCE_KEYS)
    if allowance is None:
        return None
    allowance['counts'] = _counts(value.get('counts'))
    if 'occurrence_counts' in value:
        allowance['occurrence_counts'] = _counts(value['occurrence_counts'])
    return allowance


def _version(value: Any) -> Any:
    """A stored version text of 1 to 200 characters, else the unreadable value of that one member."""
    return value if isinstance(value, str) and 1 <= len(value) <= VERSION_LENGTH else unreadable()


def _plan(plan: Any, stored: dict[str, Any], coverage: Any, terminal: bool) -> Any:
    """TR2 ``plan``: the source-free projection of ``AcquisitionPlan.read`` and, for a recorded plan of a terminal task, its statement."""
    if plan is None or plan == unreadable():
        return plan
    steps = [{key: step[key] for key in PLAN_STEP_KEYS} for step in plan['steps']]
    policy = plan['value_policy'] if any(step['kind'] == plan_codes.DETAIL for step in steps) else None
    version = policy.get('version') if isinstance(policy, dict) and policy != unreadable() else policy
    version = None if version is None else _version(version)
    return {'state': plan['state'], 'method_version': plan['method_version'], 'revision': plan['revision'], 'value_policy_version': version,
            'steps': steps, 'result_statement': _statement(plan, steps, version, stored, coverage)
            if terminal and plan['state'] == 'recorded' else None}


def _statement(plan: dict[str, Any], steps: list[dict[str, Any]], policy_version: Any, stored: dict[str, Any], coverage: Any) -> dict[str, Any]:
    """The ten result items of a finished plan. Counts come from stored coverage and present support; no item claims a market fact."""
    scope = stored['scope'] if isinstance(stored['scope'], dict) else {}
    found = scope.get('discovery')
    discovery: dict[str, Any] = found if isinstance(found, dict) else {}
    subjects = discovery.get('subject_ids')
    counts: dict[str, Any] = coverage if isinstance(coverage, dict) else {}

    def pinned(value: Any, key: str) -> Any:
        if value is None:
            return None
        return _version(value.get(key))

    def total(key: str) -> Any:
        values = [step[key] for step in steps]
        return sum(values) if all(type(value) is int for value in values) else unreadable()

    avoidance = next((step['avoidance'] for step in steps if step['kind'] == plan_codes.DETAIL), None)
    compared = avoidance.get('reason') if isinstance(avoidance, dict) else None
    completed = bool(steps) and all(step['state'] == 'completed' for step in steps)
    items: dict[str, tuple[str, dict[str, Any]]] = {
        'decision': ('plan_completed' if completed else 'plan_stopped',
                     {'steps': [{key: step[key] for key in ('number', 'state', 'stop_class')} for step in steps]}),
        'population': ('approved_query_sample', {'route': _member(TASK_ROUTES)(scope.get('route')),
                                                 'subject_count': len(subjects) if isinstance(subjects, list) else None}),
        'market_coverage': ('unknown', {}),
        'source_coverage': ('bounded_sample', {key: _count(counts.get(key)) for key in ('requests_used', 'returned_records', 'published_members')}),
        'time_window': ('publication_window', {key: _time(discovery.get(key)) for key in ('published_from', 'published_before')}),
        'method_versions': ('registered', {'plan': plan['method_version'], 'capability_registry': pinned(plan['capability'], 'registry_version'),
                                           'selection_policy': pinned(plan['selection_policy'], 'version'), 'value_policy': policy_version}),
        'evidence': ('support_counts', {key: total(key) for key in ('support_count', 'available_count')}),
        'uncertainty': ('estimate_not_measurement', {}),
        'freshness': (compared if isinstance(compared, str) and compared in plan_codes.AGE_REASONS.values() else 'not_compared', {}),
        'limits': ('hard_limits', {key: _count(stored['limits'].get(key)) if isinstance(stored['limits'], dict) else None for key in LIMIT_KEYS})}
    return {name: {'code': code, 'data': data} for name, (code, data) in items.items()}


def status(tasks, task_id: Any, actor) -> dict[str, Any]:
    """TR2: the source-free status of one task with its T1 state and the AC12 parity facts."""
    from .notifications import CompletionInbox

    actor.require_workspace(tasks.workspace_id)
    task_id = progress.canonical_task_id(task_id)
    if task_id is None:
        raise EvidenceError('acquisition_task_not_found')
    with tasks.db.connect() as connection:
        cursor = connection.cursor()
        set_json_loads(tolerant_loads, cursor)
        query = sql.SQL('SELECT {},t.workspace_id,t.origin,t.campaign_id,t.outcome,t.finished_at,{},t.initiator_id,t.initiator_kind,'
                        't.scope_version,t.scope,t.limits,t.attempt_limit,t.coverage,t.failure_phase,t.failure_code,t.execution_actor '
                        'FROM acquisition_tasks t WHERE t.id=%s AND t.workspace_id=%s').format(sql.SQL(runnable.COLUMNS),
                                                                                               sql.SQL(progress.STATE_FACTS))
        row = cursor.execute(query, (task_id, tasks.workspace_id)).fetchone()
        cursor.close()
        if row is None:
            raise EvidenceError('acquisition_task_not_found')
        attempts = connection.execute('SELECT id,number,run_id,recovery_count,started_at,finished_at FROM acquisition_attempts '
                                      'WHERE task_id=%s ORDER BY started_at DESC,id DESC LIMIT %s', (task_id, HEADER_LIMIT)).fetchall()
        attempt_count = connection.execute('SELECT count(*) AS n FROM acquisition_attempts WHERE task_id=%s', (task_id,)).fetchone()['n']
        publications = connection.execute('SELECT publication_id FROM acquisition_task_publications WHERE task_id=%s '
                                          'ORDER BY publication_id LIMIT %s', (task_id, HEADER_LIMIT)).fetchall()
        publication_count = connection.execute('SELECT count(*) AS n FROM acquisition_task_publications WHERE task_id=%s',
                                               (task_id,)).fetchone()['n']
        head = connection.execute('SELECT coalesce(max(sequence),0) AS head FROM task_progress_events WHERE task_id=%s',
                                  (task_id,)).fetchone()['head']
    terminal = row['status'] in {'completed', 'failed'}
    owned = row['running'] and not terminal
    view = tasks.read(task_id, actor)
    # The owner coverage holds the committed publication after G1 adoption (S13-G1); a stored value that is not
    # an object keeps the unreadable value, because the owner reads it as {}.
    coverage = view['coverage'] if isinstance(row['coverage'], dict) else row['coverage']
    completion = CompletionInbox(tasks.db, tasks.workspace_id).read_task(task_id, actor) if row['outcome'] is not None else None
    offer = completion['campaign_discovery'] if completion else None
    return {**progress.list_item(row), 'workspace_id': tasks.workspace_id,
            'initiator': progress.known_actor({'actor_id': row['initiator_id'], 'kind': row['initiator_kind']}),
            'proposal_approval': view['proposal_approval'], 'scope_version': row['scope_version'], 'scope': _scope(row['scope']),
            'limits': _limits(row['limits']), 'attempt_limit': _count(row['attempt_limit']),
            'execution': {'state': view['execution']['state'], 'owner': progress.known_actor(row['execution_actor']) if owned else None},
            'failure': {'phase': row['failure_phase'] if row['failure_phase'] in progress.FAILURE_PHASES else None,
                        'code': progress.failure_code(row['failure_code'])} if row['failure_code'] is not None else None,
            'waiting': _waiting(row), 'historical_coverage': _coverage(coverage),
            'attempts': [{'attempt_id': str(a['id']), 'number': a['number'], 'run_id': str(a['run_id']), 'recovery_count': a['recovery_count'],
                          'started_at': progress.utc(a['started_at']), 'finished_at': progress.utc(a['finished_at'])} for a in attempts],
            'attempt_count': attempt_count, 'attempts_truncated': attempt_count > len(attempts),
            'publication_ids': [str(p['publication_id']) for p in publications], 'publication_count': publication_count,
            'publications_truncated': publication_count > len(publications),
            'completion': {'event_id': completion['event_id'],
                           'regeneration_offered': bool(offer and offer.get('regeneration_href'))} if completion else None,
            'head': head, 'progress': _progress(row['progress_type'], view['progress']),
            'interpretation': _interpretation(coverage),
            'discovery_history': _closed(view['discovery_history'], HISTORY_KEYS), 'daily_allowance': _allowance(view['daily_allowance']),
            'plan': _plan(view['plan'], row, coverage, terminal)}
