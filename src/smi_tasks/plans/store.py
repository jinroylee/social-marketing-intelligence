"""The only writer and the tolerant reader of the three acquisition plan tables.

``load`` reads one task with its plan, steps and decisions in one statement. ``plan_view`` projects those rows; a stored
value that is not readable becomes ``UNREADABLE`` for the smallest member that holds it and never raises. ``move`` is the
only change of a step: it writes one decision row and then the step row, and the first writer of a state wins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
import uuid

from psycopg import sql
from psycopg.types.json import Jsonb

from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.keyword_fixture import ROUTE
from smi_ingestion.adapters.tiktok_keyword import ROUTE as LIVE_ROUTE
from smi_ingestion.stored_json import bounded, marked_cursor

from .. import runnable
from ..supplementation import policy as detail_policy
from . import codes

UNREADABLE = {'state': 'unreadable', 'code': 'task_value_unreadable'}
PLANNED_ROUTES = frozenset({ROUTE, LIVE_ROUTE})
MAX_POINTS = 31_536_000
MAX_COUNT = 2**53 - 1
MAX_REFERENCES = 100
BOUND_COUNTS = ('requests', 'pages', 'records', 'bytes')
AVOIDANCE_COUNTS = ('matched', 'other_namespace', 'unavailable', 'superseded')
FIELD_SUPPORT_KEYS = ('requested', 'returned', 'records', 'fields', 'unresolved', 'unsupported')
EMPTY_SUPPORT: dict[str, list[dict[str, Any]]] = {'basis': [], 'matched': [], 'collected': []}
_CONTENT = ('reason', 'stop_class', 'source_outcome', 'estimate', 'avoidance', 'bounds', 'support', 'operation_id')
_JSON = frozenset({'estimate', 'avoidance', 'bounds', 'support', 'target'})


class _Unreadable(Exception):
    """A stored value does not have the shape that its writer gives."""


@dataclass
class Rows:
    """The stored rows of one task from one database snapshot. ``plan`` is null when the task has none."""

    task: dict[str, Any]
    plan: dict[str, Any] | None = None
    steps: dict[int, dict[str, Any]] = field(default_factory=dict)
    decisions: list[dict[str, Any]] = field(default_factory=list)


def is_unreadable(value: Any) -> bool:
    return value == UNREADABLE


def migrate(db: Any) -> None:
    """Create the three tables when they do not exist. No row of another table changes."""
    with db.connect() as connection:
        connection.execute(Path(__file__).with_name('schema.sql').read_text())


_PLAN = ('id', 'revision', 'method_version', 'scope_digest', 'capability', 'selection_policy', 'value_policy', 'created_at')
_STEP = ('number', 'kind', 'route', 'purpose', 'field', 'target', 'state', 'reason', 'stop_class', 'source_outcome', 'field_support', 'field_state',
         'estimate', 'bounds', 'avoidance', 'support', 'operation_id', 'updated_at')
_DECISION = ('step_number', 'state', 'reason', 'stop_class', 'source_outcome', 'estimate', 'avoidance', 'bounds', 'support',
             'operation_id', 'recorded_at')


def _columns(alias: str, names: tuple[str, ...]) -> sql.Composable:
    return sql.SQL(',').join(sql.SQL('{}.{} AS {}').format(sql.Identifier(alias), sql.Identifier(name), sql.Identifier(f'{alias}_{name}'))
                             for name in names)


def _part(row: dict[str, Any], alias: str, names: tuple[str, ...]) -> dict[str, Any]:
    return {name: row[f'{alias}_{name}'] for name in names}


def load(connection: Any, workspace_id: str, task_id: str) -> Rows | None:
    """Read one task and its plan rows in one statement, or None for a task that the workspace does not have.

    One statement is one snapshot: the state of a step always agrees with its decision rows.
    """
    query = sql.SQL(
        'SELECT {task},t.outcome,t.scope,t.limits,t.supplementation,t.supplementation IS NOT NULL AS has_document,'
        '{plan},{step},{decision} '
        'FROM acquisition_tasks t LEFT JOIN acquisition_plans p ON p.task_id=t.id AND p.revision='
        '(SELECT max(q.revision) FROM acquisition_plans q WHERE q.task_id=t.id) '
        'LEFT JOIN acquisition_plan_steps s ON s.plan_id=p.id '
        'LEFT JOIN acquisition_plan_decisions d ON d.plan_id=s.plan_id AND d.step_number=s.number '
        'WHERE t.id=%s AND t.workspace_id=%s ORDER BY s.number,d.recorded_at,array_position(%s::text[],d.state)').format(
            task=sql.SQL(runnable.COLUMNS), plan=_columns('p', _PLAN), step=_columns('s', _STEP), decision=_columns('d', _DECISION))
    with marked_cursor(connection) as cursor:
        found = cursor.execute(query, (task_id, workspace_id, list(codes.STEP_STATES))).fetchall()
    if not found:
        return None
    first = found[0]
    rows = Rows({key: value for key, value in first.items() if key[:2] not in {'p_', 's_', 'd_'}})
    if first['p_id'] is not None:
        rows.plan = _part(first, 'p', _PLAN)
    for row in found:
        if row['s_number'] is not None:
            rows.steps.setdefault(row['s_number'], _part(row, 's', _STEP))
        if row['d_state'] is not None:
            rows.decisions.append(_part(row, 'd', _DECISION))
    return rows


# --- Writes. Each caller holds the fenced transaction of the task. ---

def insert_plan(connection: Any, workspace_id: str, task_id: str, scope: dict[str, Any], actor: Any, steps: list[dict[str, Any]]) -> None:
    """Write the one plan of a task with its steps and the decision rows in ``step['decisions']`` (each a state and a time or null)."""
    plan_id = str(uuid.uuid4())
    pinned = [Jsonb(scope[key]) if scope.get(key) is not None else None for key in ('capability', 'selection_policy', 'supplementation_policy')]
    connection.execute(
        'INSERT INTO acquisition_plans(id,workspace_id,task_id,revision,method_version,scope_digest,capability,selection_policy,value_policy,'
        "recorded_by,actor_kind) VALUES (%s,%s,%s,1,%s,%s,%s,%s,%s,%s,'automation')",
        (plan_id, workspace_id, task_id, codes.PLAN_METHOD_VERSION, scope['execution_digest'], *pinned, actor.actor_id))
    for step in steps:
        connection.execute(
            'INSERT INTO acquisition_plan_steps(plan_id,number,kind,route,purpose,field,target,state,reason,stop_class,source_outcome,'
            'estimate,avoidance,bounds,support,operation_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
            (plan_id, step['number'], step['kind'], step['route'], step['purpose'], step['field'], _json(step['target']), step['state'],
             *_content(step)))
        for state, reason, recorded_at in step['decisions']:
            _insert_decision(connection, plan_id, step['number'], state, {**step, 'reason': reason}, recorded_at)


def _json(value: Any) -> Jsonb | None:
    return Jsonb(value) if value is not None else None


def _content(values: dict[str, Any]) -> list[Any]:
    return [_json(values[key]) if key in _JSON else values[key] for key in _CONTENT]


def _insert_decision(connection: Any, plan_id: str, number: int, state: str, values: dict[str, Any], recorded_at: datetime | None = None) -> bool:
    return connection.execute(
        'INSERT INTO acquisition_plan_decisions(plan_id,step_number,state,reason,stop_class,source_outcome,estimate,avoidance,bounds,support,'
        'operation_id,recorded_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,coalesce(%s,now())) '
        'ON CONFLICT (plan_id,step_number,state) DO NOTHING RETURNING state',
        (plan_id, number, state, *_content(values), recorded_at)).fetchone() is not None


def move(connection: Any, rows: Rows, number: int, state: str, reason: str | None, *, stop_class: str | None = None, **changes: Any) -> bool:
    """Move one step and write its decision row in the transaction of the caller; return whether this call wrote.

    An illegal move, a repeat of the present state and an absent step write nothing and raise nothing. A step whose stored
    state is not readable moves only to ``stopped``. ``rows`` gives the plan and the values that the step keeps; the state
    comes from the row that this call locks. A kept value that is not readable is replaced by its empty form.
    """
    if rows.plan is None:
        return False
    plan_id = str(rows.plan['id'])
    current = connection.execute('SELECT state FROM acquisition_plan_steps WHERE plan_id=%s AND number=%s FOR UPDATE', (plan_id, number)).fetchone()
    if current is None or state not in codes.MOVES.get(current['state'], frozenset({'stopped'})):
        return False
    stored = step_view(rows, number)
    kept = {key: None if is_unreadable(stored[key]) else stored[key] for key in _CONTENT}
    if kept['estimate'] is None:
        kept['estimate'] = estimate(stored['kind'] if stored['kind'] in codes.STEP_KINDS else codes.BROAD)
    if kept['support'] is None:
        kept['support'] = EMPTY_SUPPORT
    values = {**kept, 'source_outcome': None, **changes, 'reason': reason, 'stop_class': stop_class}
    field_state, field_support = values.pop('field_state', None), _json(values.pop('field_support', None))
    if not _insert_decision(connection, plan_id, number, state, values):
        return False
    connection.execute(
        'UPDATE acquisition_plan_steps SET state=%s,reason=%s,stop_class=%s,source_outcome=%s,estimate=%s,avoidance=%s,bounds=%s,support=%s,'
        'operation_id=%s,field_state=coalesce(%s,field_state),field_support=coalesce(%s,field_support),updated_at=now() WHERE plan_id=%s AND number=%s',
        (state, *_content(values), field_state, field_support, plan_id, number))
    return True


def estimate(kind: str, policy: dict[str, Any] | None = None, marginal: int | None = None) -> dict[str, Any]:
    """The value estimate of a new step. The points of a detail step are those of the operator and not a measured fact."""
    policy = policy or {}
    return {'basis': codes.ESTIMATE_BASES[kind], 'policy_version': policy.get('version'), 'expected': policy.get('expected_information_value'),
            'minimum': policy.get('minimum_information_value'), 'marginal': marginal}


# --- Reads. Each function returns a value or ``UNREADABLE``. ---

def _need(condition: Any) -> None:
    if not condition:
        raise _Unreadable


def _guard(check: Any, value: Any) -> Any:
    try:
        _need(bounded(value))
        return check(value)
    except (_Unreadable, ValueError, TypeError, OverflowError):
        return dict(UNREADABLE)


def _count(value: Any, maximum: int = MAX_COUNT) -> int:
    _need(type(value) is int and 0 <= value <= maximum)
    return value


def _text(value: Any, maximum: int = 200) -> str:
    _need(isinstance(value, str) and 1 <= len(value) <= maximum)
    return value


def _member(allowed: Any) -> Any:
    def check(value: Any) -> str:
        _need(isinstance(value, str) and value in allowed)
        return value
    return check


def _optional(check: Any) -> Any:
    return lambda value: None if value is None else check(value)


def _object(value: Any) -> dict[str, Any]:
    _need(isinstance(value, dict))
    return value


def _keys(value: Any, keys: tuple[str, ...]) -> dict[str, Any]:
    _need(isinstance(value, dict) and set(value) == set(keys))
    return value


def instant(value: Any) -> str:
    """A stored time as UTC text. A time that has no UTC date in the range of Python is not readable."""
    _need(isinstance(value, datetime) and value.utcoffset() is not None)
    return value.astimezone(UTC).isoformat()


def _estimate(value: Any) -> dict[str, Any]:
    _keys(value, ('basis', 'policy_version', 'expected', 'minimum', 'marginal'))
    _member(codes.ESTIMATE_BASES.values())(value['basis'])
    _optional(_text)(value['policy_version'])
    for key in ('expected', 'minimum', 'marginal'):
        _optional(lambda points: _count(points, MAX_POINTS))(value[key])
    return value


def _bounds(value: Any) -> dict[str, Any]:
    _keys(value, ('basis', *BOUND_COUNTS, 'charge_units', 'charge_basis'))
    _member(codes.BOUND_BASES)(value['basis'])
    for key in BOUND_COUNTS:
        _count(value[key])
    _optional(_text)(value['charge_units'])
    _optional(_member((codes.CHARGE_BASIS,)))(value['charge_basis'])
    return value


def _avoidance(value: Any) -> dict[str, Any]:
    _keys(value, (*AVOIDANCE_COUNTS, 'reusable', 'reason'))
    for key in AVOIDANCE_COUNTS:
        _count(value[key])
    _need(type(value['reusable']) is bool)
    _member(codes.AVOIDANCE_REASONS)(value['reason'])
    return value


def _target(value: Any) -> dict[str, Any]:
    _keys(value, ('profile_url', 'native_id'))
    _text(value['profile_url'])
    _text(value['native_id'])
    return value


def _identity(value: Any) -> str:
    _need(isinstance(value, str) and str(uuid.UUID(value)) == value)
    return value


def references(value: Any) -> list[dict[str, Any]]:
    """One stored support list: at most 100 exact references, each observation one time."""
    _need(isinstance(value, list) and len(value) <= MAX_REFERENCES)
    for entry in value:
        _keys(entry, ('observation_id', 'derivation_id', 'assertion_ids', 'metric_ids'))
        _need(isinstance(entry['assertion_ids'], list) and isinstance(entry['metric_ids'], list))
        for identity in (entry['observation_id'], entry['derivation_id'], *entry['assertion_ids'], *entry['metric_ids']):
            _identity(identity)
    _need(len({entry['observation_id'] for entry in value}) == len(value))
    return value


def readable_references(value: Any) -> list[dict[str, Any]] | None:
    """A stored support list, or None when it is not readable."""
    found = _guard(references, value)
    return None if is_unreadable(found) else found


def _support(value: Any) -> dict[str, Any]:
    _keys(value, tuple(EMPTY_SUPPORT))
    return {key: references(value[key]) for key in EMPTY_SUPPORT}


_CHECKS: dict[str, Any] = {
    'kind': _member(codes.STEP_KINDS), 'route': _text, 'purpose': _member(codes.STEP_PURPOSES.values()),
    'field': _optional(_member(codes.DETAIL_FIELDS)), 'target': _optional(_target), 'state': _member(codes.STEP_STATES),
    'stop_class': _optional(_member(codes.STOP_CLASSES)), 'source_outcome': _optional(_member(codes.SOURCE_OUTCOMES)),
    'field_state': _optional(_member(codes.FIELD_STATES)), 'estimate': _estimate, 'bounds': _optional(_bounds),
    'avoidance': _optional(_avoidance), 'support': _support, 'operation_id': _optional(_text), 'updated_at': instant, 'recorded_at': instant}


def _checked(row: dict[str, Any]) -> dict[str, Any]:
    """Check each member of one step or decision row. A reason that is not readable also hides the class of a stopped step."""
    view = {key: _guard(_CHECKS[key], value) if key in _CHECKS else value for key, value in row.items()}
    reason = _member(codes.PLAN_REASONS) if row['state'] != 'planned' else _optional(_member(codes.PLAN_REASONS))
    view['reason'] = _guard(reason, row['reason'])
    if is_unreadable(view['reason']) and row['state'] == 'stopped':
        view['stop_class'] = dict(UNREADABLE)
    return view


def decision_of(state: Any) -> Any:
    """``stop`` for a stopped step, null for a planned step, ``retrieve`` for each other state."""
    if is_unreadable(state):
        return dict(UNREADABLE)
    return {'planned': None, 'stopped': 'stop'}.get(state, 'retrieve')


def _tally(items: Any, key: str, counts: tuple[str, ...]) -> list[str]:
    """The names of a stored list of counts: each item has the closed keys, and each name occurs one time."""
    _need(isinstance(items, list) and len(items) <= MAX_REFERENCES)
    for item in items:
        _keys(item, (key, *counts))
        _text(item[key])
        for count in counts:
            _count(item[count])
    names = [item[key] for item in items]
    _need(len(set(names)) == len(names))
    return names


def _support_names(field_name: str, version: Any) -> list[list[str]]:
    """The lists of requested names that a step of this field can have. A version that is not readable allows each version."""
    if field_name == codes.FIELD:
        return [[codes.FIELD]]
    versions = detail_policy.DETAIL_NAMES if version is None else {version: detail_policy.DETAIL_NAMES.get(version, {})}
    return [list(fields[field_name]) for fields in versions.values() if field_name in fields]


def _unsupported_names(route: Any) -> list[list[str]]:
    """The lists of unsupported names that a step of this route can have. A route that is not readable allows each detail route.

    The registry has no history: a changed list of an entry needs a rule here for the rows of before the change.
    """
    routes = codes.DETAIL_ROUTES if is_unreadable(route) else (route,) if route in codes.DETAIL_ROUTES else ()
    return [list(capabilities.entry(name).unavailable_fields) for name in routes]


def _field_support(value: Any, field_name: Any, version: Any, route: Any, records: int | None) -> dict[str, Any]:
    """Stored field support with its state. Its counts must agree with each other and with the names of the policy version.

    It must also agree with its step: with the ``route``, and with the saved record bound when ``records`` is not null.
    """
    _keys(value, FIELD_SUPPORT_KEYS)
    _member(codes.DETAIL_FIELDS)(field_name)
    _need(_count(value['requested'], detail_policy.KIND_RECORDS[field_name]) >= 1)
    _need(records is None or value['requested'] == records)
    _count(value['returned'], value['requested'])
    _count(value['records'], value['returned'])
    _need(_tally(value['fields'], 'name', codes.FIELD_STATES) in _support_names(field_name, version))
    _need(all(sum(item[state] for state in codes.FIELD_STATES) == value['records'] for item in value['fields']))
    _need(set(_tally(value['unresolved'], 'reason', ('count',))) <= set(codes.UNRESOLVED_REASONS))
    _need(all(item['count'] for item in value['unresolved']))
    _need(value['records'] + sum(item['count'] for item in value['unresolved']) == value['returned'])
    _need(value['unsupported'] in _unsupported_names(route))
    return {'state': codes.RECORDED if value['returned'] else codes.NO_ROWS_RETURNED, **{key: value[key] for key in FIELD_SUPPORT_KEYS}}


def _legacy_field_support() -> dict[str, Any]:
    return {'state': codes.LEGACY_UNRECORDED, **dict.fromkeys(FIELD_SUPPORT_KEYS)}


def _field_support_view(row: dict[str, Any], view: dict[str, Any]) -> dict[str, Any] | None:
    """The field support of one step: null for a step with no counted response, and a marker for a step that an older build stored."""
    if view['kind'] == codes.BROAD or row['field_state'] is None and row['state'] != 'completed':
        return None
    if row['field_support'] is None:
        return _legacy_field_support()
    version = None if is_unreadable(view['estimate']) else view['estimate']['policy_version'] or ''
    records = None if view['bounds'] is None or is_unreadable(view['bounds']) else view['bounds']['records']
    found: dict[str, Any] = _guard(lambda value: _field_support(value, view['field'], version, view['route'], records), row['field_support'])
    return found


def step_view(rows: Rows, number: int) -> dict[str, Any]:
    """One stored step with its checked members and the time of the decision for its present state.

    ``earlier_unknown`` is null here: its value comes from other tasks, and ``AcquisitionPlan.read`` adds it.
    """
    row = rows.steps[number]
    checked = _checked(row)
    view: dict[str, Any] = {}
    for key, value in checked.items():
        view[key] = value
        if key == 'field_support':
            view.update(field_support=_field_support_view(row, checked), earlier_unknown=None)
    recorded = [row['recorded_at'] for row in rows.decisions if row['step_number'] == number and row['state'] == view['state']]
    return {**view, 'decision': decision_of(view['state']),
            'decided_at': _guard(instant, recorded[0]) if recorded else dict(UNREADABLE)}


def is_readable(step: dict[str, Any]) -> bool:
    return not any(is_unreadable(value) for value in step.values())


def plan_is_readable(rows: Rows) -> bool:
    """Whether the plan row names the installed method; each other member of the row has its own check."""
    plan = rows.plan
    return (plan is not None and plan['method_version'] == codes.PLAN_METHOD_VERSION and type(plan['revision']) is int
            and plan['revision'] >= 1 and isinstance(plan['scope_digest'], str) and len(plan['scope_digest']) == 64)


def legacy_step(document: Any) -> dict[str, Any]:
    """The nickname fill document of ``acquisition_tasks.supplementation`` as step 2; an absent member is null.

    ``document`` must be an object. The decision and the stop class come from the same rules as those of a plan step.
    """
    policy = document.get('policy')
    checks = document.get('checks') if isinstance(document.get('checks'), dict) else {}
    state = _guard(_member(codes.STEP_STATES[1:]), document.get('state'))
    reason = _guard(_member(codes.PLAN_REASONS), document.get('reason'))
    outcome = _guard(_optional(_member(codes.SOURCE_OUTCOMES)), document.get('source_outcome'))
    stopped = None
    if state == 'stopped':
        stopped = dict(UNREADABLE) if is_unreadable(reason) else codes.stop_class(
            reason, age=checks.get('freshness') if isinstance(checks.get('freshness'), str) else None,
            source_outcome=outcome if isinstance(outcome, str) else None, strict=False) or dict(UNREADABLE)

    def points(value: Any) -> dict[str, Any]:
        found = estimate(codes.DETAIL, _object(value))
        found['marginal'] = found['expected'] if state in ('selected', 'returned') else None
        return _estimate(found)

    def support(value: Any) -> dict[str, Any]:
        return {'basis': references(value.get('basis') or []), 'matched': [], 'collected': references(value.get('support') or [])}

    def decided(value: Any) -> str:
        return instant(datetime.fromisoformat(_text(value)))

    return {'number': 2, 'kind': codes.DETAIL, 'route': _guard(_optional(lambda value: _text(_object(value).get('route'))), policy),
            'purpose': codes.STEP_PURPOSES[codes.DETAIL], 'field': codes.FIELD, 'target': None, 'state': state, 'reason': reason,
            'stop_class': stopped, 'source_outcome': outcome,
            'field_support': _legacy_field_support() if state == 'completed' else None, 'earlier_unknown': None, 'field_state': None, 'estimate': _guard(_optional(points), policy),
            'bounds': None, 'avoidance': None, 'support': _guard(support, {key: document.get(key) for key in ('basis', 'support')}),
            'operation_id': _guard(_optional(_text), document.get('operation_id')), 'updated_at': None,
            'decision': decision_of(state),
            'decided_at': _guard(_optional(decided), document.get('decided_at'))}


def plan_view(rows: Rows) -> dict[str, Any] | None:
    """The plan of one task without its support counts: null for a task with no plan method, else the read of the contract."""
    task, plan = rows.task, rows.plan
    scope = task['scope'] if isinstance(task['scope'], dict) else {}
    empty: dict[str, Any] = {'state': 'not_started', 'method_version': None, 'revision': None, 'scope_digest': None, 'capability': None,
             'selection_policy': None, 'value_policy': None, 'created_at': None, 'steps': [], 'decisions': []}
    if plan is None:
        route = scope.get('route')
        if not isinstance(route, str):
            return dict(UNREADABLE)
        if route not in PLANNED_ROUTES:
            return None
        if task['outcome'] is None:
            return empty
        if not task['has_document']:
            return {**empty, 'state': 'not_recorded'}
        document = task['supplementation']
        if not isinstance(document, dict):
            return dict(UNREADABLE)
        return {**empty, 'state': 'legacy', 'method_version': codes.LEGACY_METHOD_VERSION,
                'value_policy': _guard(_optional(_object), document.get('policy')), 'steps': [legacy_step(document)]}
    if not plan_is_readable(rows):
        return dict(UNREADABLE)
    steps = [step_view(rows, number) for number in sorted(rows.steps)]
    if task['outcome'] is None and task['status'] == 'waiting' and steps and steps[0]['kind'] == codes.BROAD and steps[0]['state'] == 'selected':
        reason = _wait_reason(task)
        steps[0].update(reason=reason, stop_class=codes.stop_class(reason, strict=False))
    return {'state': 'recorded', 'method_version': plan['method_version'], 'revision': plan['revision'], 'scope_digest': plan['scope_digest'],
            **{key: _guard(_optional(_object), plan[key]) for key in ('capability', 'selection_policy', 'value_policy')},
            'created_at': _guard(instant, plan['created_at']), 'steps': steps, 'decisions': [_checked(row) for row in rows.decisions]}


def earlier_unknown(connection: Any, workspace_id: str, task_id: str, field_name: str, limit: int) -> int:
    """Count the earlier tasks whose detail step for this field ended with an unknown response.

    Only the ``limit`` newest tasks that came before this one with the same approved native ID are read.
    """
    found = connection.execute(
        'WITH earlier AS (SELECT t.id FROM acquisition_tasks t JOIN acquisition_tasks c ON c.id=%s AND c.workspace_id=t.workspace_id '
        "WHERE t.workspace_id=%s AND t.scope->'profile_supplement'->>'native_id'=c.scope->'profile_supplement'->>'native_id' "
        'AND (t.submitted_at,t.id)<(c.submitted_at,c.id) ORDER BY t.submitted_at DESC,t.id DESC LIMIT %s) '
        'SELECT count(*) AS n FROM earlier e WHERE EXISTS(SELECT 1 FROM acquisition_plans p JOIN acquisition_plan_steps s ON s.plan_id=p.id '
        "WHERE p.task_id=e.id AND s.kind='detail' AND s.field=%s AND s.stop_class='response_unknown')",
        (task_id, workspace_id, limit, field_name)).fetchone()
    return int(found['n'])


def _wait_reason(task: dict[str, Any]) -> str:
    """The code that holds a waiting task; a code that is not known or not readable is ``unclassified_wait``."""
    code, _ = runnable.waiting_code(task)
    return code if isinstance(code, str) and code in codes.WAIT_REASONS else codes.UNCLASSIFIED_WAIT

