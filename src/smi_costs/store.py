"""PostgreSQL accounting owner; external meters supply explicit synthetic inputs."""

from collections.abc import Callable
from contextlib import contextmanager
from datetime import UTC, datetime
from decimal import Context, Decimal, localcontext
from pathlib import Path
from typing import Any
import json
import re
import uuid

from psycopg import sql
from psycopg.types.json import Jsonb

from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext

from . import ledger
from .contracts import CostScope, amount, decimal, text, timestamp
from .reconciliation import reconcile_usage, recover_meter
from smi_costs import codes as cost_codes

# The declared units of each route that can have a binding. The CHECK of ``cost_route_controls`` has the same rule.
_ROUTE_UNITS = {'fixture-json': 1, 'offline-keyword-json': 1, 'brightdata-tiktok-keyword': 1, 'brightdata-tiktok-profile': 1,
                'brightdata-tiktok-detail': 10, 'x-recent-search': 10}
_TIKTOK_ROUTES = frozenset({'brightdata-tiktok-keyword', 'brightdata-tiktok-profile', 'brightdata-tiktok-detail'})


class UsageAccounting:
    """Persist source-free costs and authoritative bounded synthetic allowance in one workspace.

    Inject the task owner's public attribution resolver when creating task-linked
    operations. Reads need no resolver; immutable attribution remains auditable.
    """

    def __init__(self, db: Database, workspace_id: str = 'local', *, task_attribution: Callable[[str, str, ActorContext], dict[str, str]] | None = None):
        self.db, self.workspace_id, self.task_attribution = db, workspace_id, task_attribution

    def migrate(self) -> None:
        """Install the independent accounting schema idempotently."""
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def configure_scope(self, scope: CostScope, actor: ActorContext) -> dict:
        """Persist immutable operator configuration; conflicting reuse is rejected."""
        actor.require_workspace(self.workspace_id, importing=True)
        document = scope.document()
        with self.db.connect() as connection:
            connection.execute('INSERT INTO cost_scopes(workspace_id,scope_id,configuration,operator_id) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING',
                               (self.workspace_id, scope.scope_id, Jsonb(document), actor.actor_id))
            prior = connection.execute('SELECT configuration FROM cost_scopes WHERE workspace_id=%s AND scope_id=%s', (self.workspace_id, scope.scope_id)).fetchone()
            if prior['configuration'] != document:
                raise EvidenceError(cost_codes.COST_SCOPE_CONFLICT)
        return document

    def _lock_scope(self, connection, scope_id):
        row = connection.execute('SELECT scope_id FROM cost_scopes WHERE workspace_id=%s AND scope_id=%s FOR UPDATE',
                                 (self.workspace_id, scope_id)).fetchone()
        if row is None:
            raise EvidenceError(cost_codes.COST_SCOPE_NOT_FOUND)

    def configure_route(self, adapter_id: str, scope_id: str, actor: ActorContext, *, max_units: str | Decimal | int) -> dict:
        """Bind an installed route immutably to its trusted one-attempt declared bound."""
        actor.require_workspace(self.workspace_id, importing=True)
        units = decimal(max_units)
        if adapter_id not in _ROUTE_UNITS or units != _ROUTE_UNITS[adapter_id]:
            raise EvidenceError(cost_codes.UNSUPPORTED_COST_ROUTE_CONTRACT)
        with self.db.connect() as connection:
            self._lock_scope(connection, scope_id)
            if adapter_id in _TIKTOK_ROUTES:
                scope = self._scope(connection, scope_id)
                if (scope.get('measurement_basis') != 'provider_reported' or scope['provider'] != 'brightdata'
                        or scope['service'] != 'tiktok-keyword' or scope['unit'] != 'declared-record-bound'):
                    raise EvidenceError(cost_codes.UNSUPPORTED_COST_ROUTE_CONTRACT)
            if adapter_id == 'x-recent-search':
                scope = self._scope(connection, scope_id)
                if (scope.get('measurement_basis') != 'provider_reported' or scope['provider'] != 'x'
                        or scope['service'] != 'recent-search' or scope['unit'] != 'declared-post-bound'):
                    raise EvidenceError(cost_codes.UNSUPPORTED_COST_ROUTE_CONTRACT)
            connection.execute('INSERT INTO cost_route_controls(workspace_id,adapter_id,scope_id,max_units,operator_id) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING',
                               (self.workspace_id, adapter_id, scope_id, units, actor.actor_id))
            prior = connection.execute('SELECT * FROM cost_route_controls WHERE workspace_id=%s AND adapter_id=%s',
                                       (self.workspace_id, adapter_id)).fetchone()
            if prior['scope_id'] != scope_id or prior['max_units'] != units:
                raise EvidenceError(cost_codes.COST_ROUTE_CONFLICT)
        return {'adapter_id': adapter_id, 'scope_id': scope_id, 'max_units': amount(units)}

    def route_control(self, adapter_id: str, actor: ActorContext) -> dict | None:
        """Read persisted operator binding; callers cannot omit it on recovery."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            row = connection.execute('SELECT * FROM cost_route_controls WHERE workspace_id=%s AND adapter_id=%s',
                                     (self.workspace_id, adapter_id)).fetchone()
        return {'adapter_id': adapter_id, 'scope_id': row['scope_id'], 'max_units': amount(row['max_units'])} if row else None

    def configure_ceiling(self, scope_id: str, actor: ActorContext, *, amount: str | Decimal | int,
                          currency: str, period_start: str, period_end: str, paused: bool = False) -> dict:
        """Set trusted metered control for the exact immutable currency and period."""
        actor.require_workspace(self.workspace_id, importing=True)
        value = decimal(amount)
        if type(paused) is not bool:
            raise EvidenceError(cost_codes.INVALID_COST_PAUSE)
        with self.db.connect() as connection:
            self._lock_scope(connection, scope_id)
            scope = self._scope(connection, scope_id)
            if scope['classification'] != 'metered':
                raise EvidenceError(cost_codes.COST_SCOPE_NOT_METERED)
            if (currency != scope['currency'] or timestamp(period_start) != timestamp(scope['period_start'])
                    or timestamp(period_end) != timestamp(scope['period_end'])):
                raise EvidenceError(cost_codes.COST_CEILING_SCOPE_MISMATCH)
            connection.execute('INSERT INTO cost_ceilings(workspace_id,scope_id,amount,paused,operator_id) VALUES (%s,%s,%s,%s,%s) '
                               'ON CONFLICT (workspace_id,scope_id) DO UPDATE SET amount=excluded.amount,paused=excluded.paused,operator_id=excluded.operator_id,updated_at=now()',
                               (self.workspace_id, scope_id, value, paused, actor.actor_id))
            return self._allowance(connection, scope_id)

    def allowance(self, scope_id: str, actor: ActorContext) -> dict:
        """Read authoritative full-scope spend and all unresolved commitments."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            self._lock_scope(connection, scope_id)
            return self._allowance(connection, scope_id)

    def _allowance(self, connection, scope_id):
        scope = self._scope(connection, scope_id)
        terms = ledger.STRICT.terms(_python_fields(scope, ledger.SCOPE_SCALARS))
        control = connection.execute('SELECT * FROM cost_ceilings WHERE workspace_id=%s AND scope_id=%s',
                                     (self.workspace_id, scope_id)).fetchone()
        entries = connection.execute('SELECT e.measurement_id,e.kind,e.body FROM cost_entries e JOIN cost_operations o ON o.id=e.operation_id '
                                     'WHERE o.workspace_id=%s AND o.scope_id=%s', (self.workspace_id, scope_id)).fetchall()
        reconciliations = connection.execute('SELECT r.body FROM cost_reconciliations r JOIN cost_operations o ON o.id=r.operation_id '
                                            'WHERE o.workspace_id=%s AND o.scope_id=%s', (self.workspace_id, scope_id)).fetchall()
        recoveries = connection.execute('SELECT r.body FROM cost_meter_recoveries r JOIN cost_operations o ON o.id=r.operation_id '
                                       'WHERE o.workspace_id=%s AND o.scope_id=%s', (self.workspace_id, scope_id)).fetchall()
        pending = connection.execute("SELECT a.reserved_amount FROM cost_admissions a JOIN cost_operations o ON o.id=a.operation_id "
                                     "WHERE o.workspace_id=%s AND o.scope_id=%s AND a.state='dispatched'", (self.workspace_id, scope_id)).fetchall()
        figures = ledger.allowance_figures(
            terms['classification'], _strict_control(control), [_strict_entry(e, terms['currency']) for e in entries],
            ledger.resolved_ids(_strict_ids(r['body'], key) for r in reconciliations for key in ('commitment_ids', 'uncertainty_ids')),
            ledger.resolved_ids(_strict_ids(r['body'], 'failure_ids') for r in recoveries),
            [None if p['reserved_amount'] is None else _strict_numeric(p['reserved_amount']) for p in pending])
        return {'scope_id': scope_id, 'currency': scope['currency'], 'period_start': scope['period_start'], 'period_end': scope['period_end'],
                'classification': scope['classification'], 'ceiling_amount': amount(control['amount']) if control else None,
                'paused': control['paused'] if control else False,
                'operator_id': control['operator_id'] if control else None,
                'updated_at': control['updated_at'].isoformat() if control else None,
                'actual_amount': amount(figures['actual']), 'outstanding_amount': amount(figures['outstanding']),
                'declared_commitment_amount': amount(figures['declared']),
                'available_amount': ledger.shown(figures['available']), 'over_ceiling_amount': ledger.shown(figures['over']),
                'enforced_monetary_control': figures['enforced'], 'blocked_reason': figures['blocked_reason']}

    # Tolerant S1 reads (S26 AC6). Each runs in one REPEATABLE READ, READ ONLY snapshot and takes no row lock. The SQL
    # selects each known JSON field as its type and text, so no stored document is decoded in Python; a value that its
    # producer does not write is ``ledger.UNREADABLE`` in its own field.

    def stored_scopes(self, actor: ActorContext, definitions: tuple[tuple[str, dict], ...] = (), *, excluded: tuple[str, ...] = (),
                      limit: int = 50) -> dict:
        """Read the stored state of each trusted definition and the stored scopes that no definition names.

        ``definitions`` holds ``(scope_id, document)`` pairs. ``state`` is ``configured`` when the stored configuration equals
        the document (SQL jsonb ``=``), ``not_configured`` without a stored scope, UNREADABLE when the stored configuration
        is not an object or a known field fails its reader, else ``differs``. ``others`` holds at most ``limit`` stored
        scopes by ``scope_id`` in code point order that neither ``definitions`` nor ``excluded`` names, each with its
        configuration and allowance view.
        """
        actor.require_workspace(self.workspace_id)
        with self._snapshot() as (connection, checked):
            views: dict[str, dict] = {}
            states = []
            for scope_id, document in definitions:
                row = connection.execute(sql.SQL('SELECT configuration = %s::jsonb AS same, {} FROM cost_scopes WHERE workspace_id=%s AND scope_id=%s')
                                         .format(_json_select('configuration', 'c', ledger.SCOPE_SCALARS)),
                                         (json.dumps(document), self.workspace_id, scope_id)).fetchone()
                if row is None:
                    states.append({'state': 'not_configured', 'allowance': None})
                    continue
                if row['same']:
                    state = 'configured'
                else:
                    kind, fields = _json_fields(row, 'c', ledger.SCOPE_SCALARS)
                    decoded = ledger.TOLERANT.scope(kind, fields)
                    state = ledger.UNREADABLE if any(v is ledger.UNREADABLE for v in decoded.values()) else 'differs'
                states.append({'state': state, 'allowance': self._scope_view(connection, scope_id, checked, views)})
            named = sorted({scope_id for scope_id, _ in definitions} | set(excluded))
            total = connection.execute('SELECT count(*) AS n FROM cost_scopes WHERE workspace_id=%s AND NOT (scope_id = ANY(%s))',
                                       (self.workspace_id, named)).fetchone()['n']
            rows = connection.execute('SELECT scope_id FROM cost_scopes WHERE workspace_id=%s AND NOT (scope_id = ANY(%s)) '
                                      'ORDER BY scope_id COLLATE "C" LIMIT %s', (self.workspace_id, named, limit)).fetchall()
            others = []
            for row in rows:
                view = self._scope_view(connection, row['scope_id'], checked, views)
                others.append({'scope_id': view['scope_id'], 'configuration': views[row['scope_id'] + '\x00scope'], 'allowance': view})
        return {'definitions': states, 'others': others, 'other_count': total, 'checked_at': checked.isoformat()}

    def allowance_view(self, scope_id: str, actor: ActorContext) -> dict:
        """The tolerant allowance view of one stored scope (S26 AC12); an unknown scope raises ``cost_scope_not_found``."""
        actor.require_workspace(self.workspace_id)
        with self._snapshot() as (connection, checked):
            return self._scope_view(connection, scope_id, checked, {})

    def operation_view(self, operation_id: str, actor: ActorContext) -> dict:
        """The tolerant view of one operation: each key of ``read``, its scope's allowance view and its result statement."""
        actor.require_workspace(self.workspace_id)
        try:
            operation_id = str(uuid.UUID(operation_id))
        except (ValueError, TypeError, AttributeError):
            raise EvidenceError(cost_codes.COST_OPERATION_NOT_FOUND) from None
        with self._snapshot() as (connection, checked):
            view = self._operation_view(connection, operation_id, checked, {})
        if view is None:
            raise EvidenceError(cost_codes.COST_OPERATION_NOT_FOUND)
        return view

    def operation_page(self, actor: ActorContext, *, scope_id: str | None = None, after: tuple[int, int, str] | None = None,
                       limit: int = 25) -> dict | None:
        """One page of operation views, newest ``created_at`` first, then ``operation_id`` descending.

        ``after`` is ``(rank, microseconds, operation_id)`` of the last row of the previous page (rank 1 for ``infinity``,
        -1 for ``-infinity``, else 0). The result is None when ``after`` names no stored operation that the scope filter
        keeps. An unknown ``scope_id`` raises ``cost_scope_not_found``. ``positions`` holds the order key of each row.
        """
        actor.require_workspace(self.workspace_id)
        with self._snapshot() as (connection, checked):
            if scope_id is not None and connection.execute('SELECT 1 FROM cost_scopes WHERE workspace_id=%s AND scope_id=%s',
                                                           (self.workspace_id, scope_id)).fetchone() is None:
                raise EvidenceError(cost_codes.COST_SCOPE_NOT_FOUND)
            filtered = sql.SQL('workspace_id=%s AND (%s::text IS NULL OR scope_id=%s)')
            arguments = (self.workspace_id, scope_id, scope_id)
            if after is not None:
                found = connection.execute(sql.SQL('SELECT 1 FROM cost_operations WHERE {f} AND id=%s AND {r}=%s AND {m}=%s')
                                           .format(f=filtered, r=_ORDER_RANK, m=_ORDER_MICROS),
                                           (*arguments, after[2], after[0], after[1])).fetchone()
                if found is None:
                    return None
            total = connection.execute(sql.SQL('SELECT count(*) AS n FROM cost_operations WHERE {}').format(filtered), arguments).fetchone()['n']
            condition = sql.SQL(' AND ({r}, {m}, id) < (%s, %s, %s::uuid)').format(r=_ORDER_RANK, m=_ORDER_MICROS) if after is not None else sql.SQL('')
            rows = connection.execute(sql.SQL('SELECT id, {r} AS rank, {m} AS micros FROM cost_operations WHERE {f}{c} '
                                              'ORDER BY rank DESC, micros DESC, id DESC LIMIT %s').format(r=_ORDER_RANK, m=_ORDER_MICROS, f=filtered, c=condition),
                                      (*arguments, *(after if after is not None else ()), limit + 1)).fetchall()
            views: dict[str, dict] = {}
            operations = [self._operation_view(connection, str(row['id']), checked, views) for row in rows[:limit]]
        return {'operations': operations, 'operation_count': total, 'more': len(rows) > limit,
                'positions': [(row['rank'], int(row['micros']), str(row['id'])) for row in rows[:limit]], 'checked_at': checked.isoformat()}

    def task_operation_views(self, task_id: str, actor: ActorContext) -> dict:
        """The newest 100 operation views of one exact task, the allowance view of each scope that they name and the coverage."""
        actor.require_workspace(self.workspace_id)
        try:
            task_id = str(uuid.UUID(task_id))
        except (ValueError, TypeError, AttributeError):
            raise EvidenceError(cost_codes.COST_TASK_ATTRIBUTION_NOT_FOUND) from None
        with self._snapshot() as (connection, checked):
            rows = connection.execute('SELECT id, scope_id FROM cost_operations WHERE workspace_id=%s AND task_id=%s '
                                      'ORDER BY created_at DESC,id DESC LIMIT 101', (self.workspace_id, task_id)).fetchall()
            views: dict[str, dict] = {}
            operations = [self._operation_view(connection, str(row['id']), checked, views) for row in rows[:100]]
            scopes = sorted({row['scope_id'] for row in rows[:100]})
            allowances = [self._scope_view(connection, scope_id, checked, views) for scope_id in scopes]
        return {'operations': operations, 'allowances': allowances, 'truncated': len(rows) > 100, 'limit': 100,
                'coverage': 'recorded_attribution_only' if rows else 'unknown', 'checked_at': checked.isoformat()}

    def scope_request(self, request_id: str, actor: ActorContext) -> dict | None:
        """The saved claim of one operator form request ID, ``ledger.UNREADABLE`` when a column fails its reader, or None."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            return self._claim(connection, request_id)

    def configure_scope_request(self, scope: CostScope, actor: ActorContext, *, request_id: str, request_digest: str,
                                definition: str, definition_digest: str) -> dict:
        """Claim one operator form request ID and persist the scope in one transaction (S26 AC7).

        A held request ID returns ``{outcome: 'held', claim}`` with the saved claim (or UNREADABLE) and writes nothing.
        Otherwise the scope is inserted like ``configure_scope``: ``configured`` for a new scope, ``unchanged`` when the
        stored configuration equals the document by the SQL jsonb ``=`` (a damaged stored document is a difference and is
        not decoded). A different stored document raises ``cost_scope_conflict`` and the transaction keeps no claim.
        """
        actor.require_workspace(self.workspace_id, importing=True)
        document = scope.document()
        with self.db.connect() as connection:
            claimed = connection.execute('INSERT INTO cost_scope_requests(workspace_id,request_id,scope_id,definition,definition_digest,'
                                         "request_digest,outcome,operator_id) VALUES (%s,%s,%s,%s,%s,%s,'configured',%s) "
                                         'ON CONFLICT DO NOTHING RETURNING request_id',
                                         (self.workspace_id, request_id, scope.scope_id, definition, definition_digest, request_digest,
                                          actor.actor_id)).fetchone()
            if claimed is None:
                return {'outcome': 'held', 'claim': self._claim(connection, request_id)}
            inserted = connection.execute('INSERT INTO cost_scopes(workspace_id,scope_id,configuration,operator_id) VALUES (%s,%s,%s,%s) '
                                          'ON CONFLICT DO NOTHING RETURNING scope_id',
                                          (self.workspace_id, scope.scope_id, Jsonb(document), actor.actor_id)).fetchone()
            if inserted is None:
                same = connection.execute('SELECT configuration = %s::jsonb AS same FROM cost_scopes WHERE workspace_id=%s AND scope_id=%s',
                                          (json.dumps(document), self.workspace_id, scope.scope_id)).fetchone()
                if not same['same']:
                    raise EvidenceError(cost_codes.COST_SCOPE_CONFLICT)
                connection.execute("UPDATE cost_scope_requests SET outcome='unchanged' WHERE workspace_id=%s AND request_id=%s",
                                   (self.workspace_id, request_id))
            claim = self._claim(connection, request_id)
        return {'outcome': 'configured' if inserted is not None else 'unchanged', 'claim': claim}

    def _claim(self, connection, request_id):
        row = connection.execute(sql.SQL('SELECT request_id, scope_id, definition, definition_digest, request_digest, outcome, operator_id, {} '
                                         'FROM cost_scope_requests WHERE workspace_id=%s AND request_id=%s').format(_time('recorded_at')),
                                 (self.workspace_id, request_id)).fetchone()
        if row is None:
            return None
        values = {name: ledger.text(('string', row[name])) for name in ('scope_id', 'definition', 'operator_id')}
        values.update({name: row[name] if _DIGEST.fullmatch(row[name]) else ledger.UNREADABLE for name in ('definition_digest', 'request_digest')})
        values['outcome'] = ledger.closed(frozenset({'configured', 'unchanged'}))(('string', row['outcome']))
        values['recorded_at'] = _time_value(row, 'recorded_at')
        if any(value is ledger.UNREADABLE for value in values.values()):
            return ledger.UNREADABLE
        return {'request_id': row['request_id'], **values}

    @contextmanager
    def _snapshot(self):
        with self.db.connect() as connection:
            connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            checked = connection.execute('SELECT transaction_timestamp() AS t').fetchone()['t'].astimezone(UTC)
            yield connection, checked

    def _scope_view(self, connection, scope_id, checked, views):
        """The allowance view of one scope in this snapshot; ``views`` caches it by scope ID (and its decoded scope)."""
        if scope_id in views:
            return views[scope_id]
        row = connection.execute(sql.SQL('SELECT {}, operator_id, {} FROM cost_scopes WHERE workspace_id=%s AND scope_id=%s')
                                 .format(_json_select('configuration', 'c', ledger.SCOPE_SCALARS), _time('created_at')),
                                 (self.workspace_id, scope_id)).fetchone()
        if row is None:
            raise EvidenceError(cost_codes.COST_SCOPE_NOT_FOUND)
        kind, fields = _json_fields(row, 'c', ledger.SCOPE_SCALARS)
        scope = ledger.TOLERANT.scope(kind, fields)
        control = connection.execute(sql.SQL('SELECT amount::text AS amount, paused, operator_id, {} FROM cost_ceilings '
                                             'WHERE workspace_id=%s AND scope_id=%s').format(_time('updated_at')),
                                     (self.workspace_id, scope_id)).fetchone()
        figure_fields = ('amount', 'units', 'currency', 'reason')
        entries = connection.execute(sql.SQL('SELECT e.measurement_id, e.kind, {} FROM cost_entries e '
                                             'JOIN cost_operations o ON o.workspace_id=e.workspace_id AND o.id=e.operation_id '
                                             'WHERE o.workspace_id=%s AND o.scope_id=%s').format(_json_select('e.body', 'b', figure_fields)),
                                     (self.workspace_id, scope_id)).fetchall()
        reconciliations = connection.execute(sql.SQL('SELECT {} FROM cost_reconciliations r '
                                                     'JOIN cost_operations o ON o.workspace_id=r.workspace_id AND o.id=r.operation_id '
                                                     'WHERE o.workspace_id=%s AND o.scope_id=%s')
                                             .format(_json_select('r.body', 'b', (), ledger.RECONCILIATION_LISTS)),
                                             (self.workspace_id, scope_id)).fetchall()
        recoveries = connection.execute(sql.SQL('SELECT {} FROM cost_meter_recoveries r '
                                                'JOIN cost_operations o ON o.workspace_id=r.workspace_id AND o.id=r.operation_id '
                                                'WHERE o.workspace_id=%s AND o.scope_id=%s').format(_json_select('r.body', 'b', (), ledger.RECOVERY_LISTS)),
                                        (self.workspace_id, scope_id)).fetchall()
        pending = connection.execute("SELECT a.reserved_amount::text AS reserved FROM cost_admissions a JOIN cost_operations o "
                                     "ON o.workspace_id=a.workspace_id AND o.id=a.operation_id "
                                     "WHERE o.workspace_id=%s AND o.scope_id=%s AND a.state='dispatched'", (self.workspace_id, scope_id)).fetchall()
        operations = connection.execute('SELECT count(*) AS n FROM cost_operations WHERE workspace_id=%s AND scope_id=%s',
                                        (self.workspace_id, scope_id)).fetchone()['n']
        decoded = [ledger.TOLERANT.figure_entry(e['kind'], _identity(e, 'measurement_id'), *_json_fields(e, 'b', figure_fields), scope['currency'])
                   for e in entries]
        lists = [_json_fields(r, 'b', (), ledger.RECONCILIATION_LISTS)[1] for r in reconciliations]
        resolved = ledger.resolved_ids(ledger.id_list(*fields[name]) for fields in lists for name in ledger.RECONCILIATION_LISTS)
        recovered = ledger.resolved_ids(ledger.id_list(*_json_fields(r, 'b', (), ledger.RECOVERY_LISTS)[1]['failure_ids']) for r in recoveries)
        figures = ledger.allowance_figures(
            scope['classification'],
            {'amount': ledger.numeric(_column(control['amount'])), 'paused': control['paused']} if control else None,
            decoded, resolved, recovered, [None if p['reserved'] is None else ledger.numeric(_column(p['reserved'])) for p in pending])

        def size(values):
            return ledger.UNREADABLE if values is ledger.UNREADABLE else len(values)
        unknown = ledger.UNREADABLE if ledger.UNREADABLE in (figures['open_uncertainty'], figures['open_commitments']) else bool(
            figures['open_uncertainty'] or figures['open_commitments'])
        view = {'scope_id': ledger.text(_column(scope_id)), 'currency': scope['currency'], 'period_start': scope['period_start'], 'period_end': scope['period_end'],
                'classification': scope['classification'],
                'ceiling_amount': ledger.shown(ledger.numeric(_column(control['amount']))) if control else None,
                'paused': control['paused'] if control else False,
                'operator_id': ledger.text(_column(control['operator_id'])) if control else None,
                'updated_at': _time_value(control, 'updated_at') if control else None,
                'actual_amount': ledger.shown(figures['actual']), 'outstanding_amount': ledger.shown(figures['outstanding']),
                'declared_commitment_amount': ledger.shown(figures['declared']),
                'available_amount': ledger.shown(figures['available']), 'over_ceiling_amount': ledger.shown(figures['over']),
                'enforced_monetary_control': figures['enforced'], 'blocked_reason': figures['blocked_reason'],
                'operation_count': operations, 'entry_count': len(entries), 'reconciliation_count': len(reconciliations),
                'meter_recovery_count': len(recoveries), 'unresolved_commitment_count': size(figures['open_commitments']),
                'unresolved_uncertainty_count': size(figures['open_uncertainty']),
                'unrecovered_meter_failure_count': size(figures['open_failures']), 'unknown_cost': unknown,
                'checked_at': checked.isoformat()}
        # S26-GF7: `versions` names the scope configuration, not keys of the view.
        versions = {'rate_version': scope['rate_version'], 'measurement_basis': scope['measurement_basis'],
                    'enforcement_basis': ledger.enforcement_basis(scope, figures['enforced'])}
        view['result_statement'] = ledger.scope_statement(view, ledger.decision(view, scope, checked), versions)
        views[scope_id] = view
        shown_scope = {name: ledger.shown(value) for name, value in scope.items() if name != 'measurement_basis' or fields['measurement_basis'] != ledger.MISSING}
        views[scope_id + '\x00scope'] = {**shown_scope, 'operator_id': ledger.text(_column(row['operator_id'])),
                                         'configured_at': _time_value(row, 'created_at')}
        return view

    def _operation_view(self, connection, operation_id, checked, views):
        row = connection.execute(sql.SQL('SELECT id, request_id, scope_id, actor_id, actor_kind, method, task_id, attempt_id, {} '
                                         'FROM cost_operations WHERE workspace_id=%s AND id=%s').format(_time('created_at')),
                                 (self.workspace_id, operation_id)).fetchone()
        if row is None:
            return None
        allowance = self._scope_view(connection, row['scope_id'], checked, views)
        scope_display = views[row['scope_id'] + '\x00scope']
        terms = {name: scope_display.get(name, 'synthetic') for name in ('classification', 'currency', 'service', 'provider', 'measurement_basis')}
        terms.update(period_start=scope_display['period_start'], period_end=scope_display['period_end'], rate_version=scope_display['rate_version'])
        admission = connection.execute('SELECT max_units::text AS max_units, reserved_amount::text AS reserved_amount, state, reason '
                                       'FROM cost_admissions WHERE workspace_id=%s AND operation_id=%s', (self.workspace_id, operation_id)).fetchone()
        entry_fields = (*ledger.ENTRY_SCALARS,)
        entries = connection.execute(sql.SQL('SELECT measurement_id, kind, {}, {} FROM cost_entries WHERE workspace_id=%s AND operation_id=%s '
                                             'ORDER BY recorded_at, measurement_id')
                                     .format(_json_select('body', 'b', entry_fields, (), ledger.ENTRY_ACTORS), _time('recorded_at')),
                                     (self.workspace_id, operation_id)).fetchall()
        reconciliations = connection.execute(
            sql.SQL('SELECT reconciliation_id, measurement_id, {}, {} FROM cost_reconciliations WHERE workspace_id=%s AND operation_id=%s '
                    'ORDER BY recorded_at, reconciliation_id')
            .format(_json_select('body', 'b', ledger.RECONCILIATION_SCALARS, ledger.RECONCILIATION_LISTS, ledger.OPERATOR_ACTORS), _time('recorded_at')),
            (self.workspace_id, operation_id)).fetchall()
        recoveries = connection.execute(
            sql.SQL('SELECT recovery_id, {}, {} FROM cost_meter_recoveries WHERE workspace_id=%s AND operation_id=%s ORDER BY recorded_at, recovery_id')
            .format(_json_select('body', 'b', ledger.RECOVERY_SCALARS, ledger.RECOVERY_LISTS, ledger.OPERATOR_ACTORS), _time('recorded_at')),
            (self.workspace_id, operation_id)).fetchall()
        decoder = ledger.TOLERANT
        entry_views, figure_entries = [], []
        for e in entries:
            kind, fields = _json_fields(e, 'b', entry_fields, (), ledger.ENTRY_ACTORS)
            body = decoder.body(kind, fields, ledger.ENTRY_REQUIRED[e['kind']], ledger.ENTRY_OPTIONAL.get(e['kind'], ()), ledger.ENTRY_READERS)
            if e['kind'] in ('forecast', 'commitment') and kind == 'object' and not ledger.currency_matches(fields['currency'], terms['currency']):
                body = {name: ledger.UNREADABLE for name in body}
            measurement_id = _identity(e, 'measurement_id')
            entry_views.append({'measurement_id': measurement_id, 'kind': e['kind'], **{k: ledger.shown(v) for k, v in body.items()},
                                'recorded_at': _time_value(e, 'recorded_at')})
            figure_entries.append(decoder.figure_entry(e['kind'], measurement_id, kind, fields, terms['currency']))
        reconciliation_views, figure_reconciliations = [], []
        for r in reconciliations:
            kind, fields = _json_fields(r, 'b', ledger.RECONCILIATION_SCALARS, ledger.RECONCILIATION_LISTS, ledger.OPERATOR_ACTORS)
            body = decoder.body(kind, fields, ledger.RECONCILIATION_REQUIRED, ledger.RECONCILIATION_OPTIONAL, ledger.RECONCILIATION_READERS)
            measurement_id = _identity(r, 'measurement_id')
            reconciliation_views.append({'reconciliation_id': _identity(r, 'reconciliation_id'), 'measurement_id': measurement_id, **body,
                                         'recorded_at': _time_value(r, 'recorded_at')})
            figure_reconciliations.append({'measurement_id': measurement_id, 'settle_admission': body['settle_admission'],
                                           'commitment_ids': body['commitment_ids'], 'uncertainty_ids': body['uncertainty_ids'],
                                           'outcome': body['outcome']})
        recovery_views = []
        for r in recoveries:
            kind, fields = _json_fields(r, 'b', ledger.RECOVERY_SCALARS, ledger.RECOVERY_LISTS, ledger.OPERATOR_ACTORS)
            body = decoder.body(kind, fields, ledger.RECOVERY_REQUIRED, ledger.RECOVERY_OPTIONAL, ledger.RECOVERY_READERS)
            recovery_views.append({'recovery_id': _identity(r, 'recovery_id'), **body, 'recorded_at': _time_value(r, 'recorded_at')})
        decoded_admission = None
        if admission is not None:
            decoded_admission = {'max_units': ledger.numeric(_column(admission['max_units']), True),
                                 'reserved_amount': None if admission['reserved_amount'] is None else ledger.numeric(_column(admission['reserved_amount'])),
                                 'state': ledger.closed(ledger.ADMISSION_STATES)(_column(admission['state'])),
                                 'reason': None if admission['reason'] is None else ledger.text(_column(admission['reason']))}
        scope_terms = {**terms, 'measurement_basis': scope_display.get('measurement_basis', 'synthetic')}
        figures = _operation_figures(operation_id, scope_terms, decoded_admission, figure_entries, figure_reconciliations,
                                           [{'failure_ids': view['failure_ids']} for view in recovery_views], allowance['enforced_monetary_control'])
        provider_reported = figures['provider_reported']
        view = {'operation_id': operation_id, 'workspace_id': self.workspace_id, 'request_id': ledger.text(_column(row['request_id'])),
                'scope': scope_display, 'actor': {'actor_id': ledger.text(_column(row['actor_id'])),
                                                  'kind': ledger.closed(ledger.ACTOR_KINDS)(_column(row['actor_kind']))},
                'method': ledger.text(_column(row['method'])),
                'task_id': str(row['task_id']) if row['task_id'] else None, 'attempt_id': str(row['attempt_id']) if row['attempt_id'] else None,
                'created_at': _time_value(row, 'created_at'), 'entries': entry_views, 'reconciliations': reconciliation_views,
                'unresolved': figures['unresolved'], 'meter_recoveries': recovery_views,
                'limits': {'known_unit_bound': ledger.shown(decoded_admission['max_units']) if decoded_admission else None,
                           'known_charge_bound': ledger.shown(decoded_admission['reserved_amount']) if decoded_admission else None,
                           'bound_status': figures['bound_status'], 'billing_lag_bound': None, 'billing_state': figures['billing_state'],
                           'meter_health': figures['meter_health'], 'enforcement_basis': figures['enforcement_basis'],
                           'zero_overshoot_guaranteed': False},
                'actuals': {'amount': ledger.shown(figures['total']),
                            'synthetic': ledger.UNREADABLE if provider_reported is ledger.UNREADABLE else not provider_reported,
                            'commercial_charge': ledger.UNREADABLE if provider_reported is ledger.UNREADABLE else None if provider_reported else False},
                'forecasts': {'amount': ledger.shown(figures['forecasts'])}, 'commitments': {'amount': ledger.shown(figures['commitments'])},
                'coverage': {'status': figures['status'], 'unknown_cost': figures['unknown_cost']},
                'admission': {k: ledger.shown(v) for k, v in decoded_admission.items()} if decoded_admission else None,
                'allowance': allowance, 'enforced_monetary_control': allowance['enforced_monetary_control']}
        view['result_statement'] = ledger.operation_statement(view)
        return view

    def begin_operation(self, scope_id: str, actor: ActorContext, *, request_id: str, method: str,
                        task_id: str | None = None, attempt_id: str | None = None) -> dict:
        """Bind stable retries to service, actual actor/method and exact optional attempt."""
        actor.require_workspace(self.workspace_id)
        text(scope_id, 'scope_id')
        text(request_id, 'request_id')
        text(method, 'method')
        if (task_id is None) != (attempt_id is None):
            raise EvidenceError(cost_codes.COST_TASK_ATTEMPT_REQUIRED)
        # The check above makes attempt_id a string whenever task_id is one; the second test states it for the type checker.
        if task_id is not None and attempt_id is not None:
            if self.task_attribution is None:
                raise EvidenceError(cost_codes.COST_TASK_RESOLVER_UNCONFIGURED)
            attribution = self.task_attribution(task_id, attempt_id, actor)
            task_id, attempt_id = attribution['task_id'], attribution['attempt_id']
        with self.db.connect() as connection:
            self._scope(connection, scope_id)
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'cost-operation:{self.workspace_id}:{request_id}',))
            prior = connection.execute('SELECT * FROM cost_operations WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            values = (scope_id, actor.actor_id, actor.kind, method, task_id, attempt_id)
            if prior:
                previous = tuple(str(prior[k]) if prior[k] is not None else None for k in ('scope_id', 'actor_id', 'actor_kind', 'method', 'task_id', 'attempt_id'))
                if previous != values:
                    raise EvidenceError(cost_codes.COST_OPERATION_CONFLICT)
                operation_id = str(prior['id'])
            else:
                operation_id = str(uuid.uuid4())
                connection.execute('INSERT INTO cost_operations(id,workspace_id,request_id,scope_id,actor_id,actor_kind,method,task_id,attempt_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                                   (operation_id, self.workspace_id, request_id, *values))
        return self.read(operation_id, actor)

    def scope(self, scope_id: str, actor: ActorContext) -> dict:
        """Read one immutable workspace scope without creating operations or controls."""
        actor.require_workspace(self.workspace_id)
        text(scope_id, 'scope_id')
        with self.db.connect() as connection:
            return self._scope(connection, scope_id)

    def _scope(self, connection, scope_id: str) -> dict:
        row = connection.execute('SELECT configuration,operator_id,created_at FROM cost_scopes WHERE workspace_id=%s AND scope_id=%s', (self.workspace_id, scope_id)).fetchone()
        if row is None:
            raise EvidenceError(cost_codes.COST_SCOPE_NOT_FOUND)
        return {**row['configuration'], 'operator_id': row['operator_id'], 'configured_at': row['created_at'].isoformat()}

    def record_usage(self, operation_id: str, actor: ActorContext, *, measurement_id: str,
                     units: str | Decimal | int, rate_version: str, measured_at: str, provenance: str) -> dict:
        """Derive one exact synthetic amount from an explicit versioned rate and units."""
        operation = self.read(operation_id, actor)
        if operation['scope'].get('measurement_basis') == 'provider_reported':
            raise EvidenceError(cost_codes.PROVIDER_REPORT_REQUIRED)
        body = self._usage_body(operation['scope'], units, rate_version, measured_at, provenance)
        return self._record(operation['operation_id'], actor, measurement_id, 'usage', body)

    def _usage_body(self, scope, units, rate_version, measured_at, provenance):
        if scope['classification'] != 'metered':
            raise EvidenceError(cost_codes.COST_SCOPE_NOT_METERED)
        if rate_version != scope['rate_version']:
            raise EvidenceError(cost_codes.COST_RATE_VERSION_MISMATCH)
        units = decimal(units)
        at = timestamp(measured_at)
        if not timestamp(scope['period_start']) <= at < timestamp(scope['period_end']):
            raise EvidenceError(cost_codes.COST_MEASUREMENT_OUTSIDE_PERIOD)
        text(provenance, 'provenance')
        with localcontext(Context(prec=80)):
            charge = units * Decimal(scope['unit_rate'])
        return {'units': amount(units), 'unit': scope['unit'], 'unit_rate': scope['unit_rate'],
                'rate_version': rate_version, 'amount': amount(charge), 'measured_at': at.isoformat(),
                'provenance': provenance, 'synthetic': scope.get('measurement_basis', 'synthetic') == 'synthetic',
                **({'measurement_basis': 'provider_reported', 'report_basis': 'operator_final_attestation'}
                   if scope.get('measurement_basis') == 'provider_reported' else {})}

    def reconcile_usage(self, operation_id: str, actor: ActorContext, *, reconciliation_id: str,
                        measurement_id: str, units: str | Decimal | int, rate_version: str,
                        measured_at: str, provenance: str, reconciled_at: str, evidence_id: str,
                        outcome: str, settle_admission: bool = False,
                        commitment_ids: tuple[str, ...] = (), uncertainty_ids: tuple[str, ...] = (),
                        measurement_basis: str = 'synthetic') -> dict:
        """Record final usage with an explicit matching basis and settle named liabilities.

        A human operator attests the exact final report and outcome, including a
        measured zero for confirmed uncharged failure. Ambiguity is not final
        evidence. Provider reports require explicit provider basis and remain
        operator attestations rather than independently verified invoices. This
        resolves accounting only; it grants no transport retry.
        """
        return reconcile_usage(self, operation_id, actor, reconciliation_id=reconciliation_id,
                               measurement_id=measurement_id, units=units, rate_version=rate_version,
                               measured_at=measured_at, provenance=provenance, reconciled_at=reconciled_at,
                               evidence_id=evidence_id, outcome=outcome, settle_admission=settle_admission,
                               commitment_ids=commitment_ids, uncertainty_ids=uncertainty_ids, measurement_basis=measurement_basis)

    def recover_meter(self, operation_id: str, actor: ActorContext, *, recovery_id: str,
                      failure_ids: tuple[str, ...], recovered_at: str, provenance: str, evidence_id: str,
                      measurement_basis: str = 'synthetic') -> dict:
        """Attest restored expected-meter health after named failures have final accounting.

        This human-only record clears exactly those failures. It neither releases
        liabilities nor changes classification, ceiling, rate or retry authority.
        """
        return recover_meter(self, operation_id, actor, recovery_id=recovery_id, failure_ids=failure_ids,
                             recovered_at=recovered_at, provenance=provenance, evidence_id=evidence_id, measurement_basis=measurement_basis)

    def _context(self, operation_id: str, actor: ActorContext, measured_at: str, provenance: str) -> tuple[dict, dict]:
        operation = self.read(operation_id, actor)
        at = timestamp(measured_at)
        scope = operation['scope']
        if not timestamp(scope['period_start']) <= at < timestamp(scope['period_end']):
            raise EvidenceError(cost_codes.COST_MEASUREMENT_OUTSIDE_PERIOD)
        text(provenance, 'provenance')
        return operation, {'measured_at': at.isoformat(), 'provenance': provenance}

    def record_forecast(self, operation_id: str, actor: ActorContext, *, measurement_id: str,
                        amount: str | Decimal | int, currency: str, measured_at: str,
                        provenance: str, assumptions: str) -> dict:
        """Retain a separate estimate with explicit assumptions, never actual usage."""
        text(assumptions, 'assumptions')
        return self._estimate(operation_id, actor, measurement_id, 'forecast', amount, currency,
                              measured_at, provenance, {'assumptions': assumptions})

    def record_commitment(self, operation_id: str, actor: ActorContext, *, measurement_id: str,
                          amount: str | Decimal | int, currency: str, measured_at: str, provenance: str) -> dict:
        """Record a declared outstanding synthetic commitment; grants no admission."""
        return self._estimate(operation_id, actor, measurement_id, 'commitment', amount, currency,
                              measured_at, provenance, {})

    def _estimate(self, operation_id, actor, measurement_id, kind, value, currency, measured_at, provenance, extra):
        operation, body = self._context(operation_id, actor, measured_at, provenance)
        if currency != operation['scope']['currency']:
            raise EvidenceError(cost_codes.COST_CURRENCY_MISMATCH)
        if kind == 'commitment' and operation['scope']['classification'] != 'metered':
            raise EvidenceError(cost_codes.COST_SCOPE_NOT_METERED)
        body.update(amount=amount(decimal(value)), currency=currency, **extra)
        return self._record(operation['operation_id'], actor, measurement_id, kind, body)

    def record_uncertainty(self, operation_id: str, actor: ActorContext, *, measurement_id: str,
                           state: str, measured_at: str, provenance: str, reason: str) -> dict:
        """Retain unknown coverage or expected-meter failure without reclassifying scope."""
        if not isinstance(state, str) or state not in {'unknown', 'meter_failure'}:
            raise EvidenceError(cost_codes.INVALID_COST_UNCERTAINTY)
        text(reason, 'reason')
        operation, body = self._context(operation_id, actor, measured_at, provenance)
        if state == 'meter_failure' and operation['scope']['classification'] != 'metered':
            raise EvidenceError(cost_codes.COST_SCOPE_NOT_METERED)
        return self._record(operation['operation_id'], actor, measurement_id, state, {**body, 'reason': reason})

    def _record(self, operation_id: str, actor: ActorContext, measurement_id: str, kind: str, body: dict) -> dict:
        actor.require_workspace(self.workspace_id)
        text(measurement_id, 'measurement_id')
        with self.db.connect() as connection:
            operation = connection.execute('SELECT scope_id FROM cost_operations WHERE workspace_id=%s AND id=%s',
                                           (self.workspace_id, operation_id)).fetchone()
            self._lock_scope(connection, operation['scope_id'])
            return self._insert_entry(connection, operation_id, actor, measurement_id, kind, body)

    def _insert_entry(self, connection, operation_id, actor, measurement_id, kind, body):
        body = {**body, 'recorder': {'actor_id': actor.actor_id, 'kind': actor.kind}}
        connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'cost-measurement:{self.workspace_id}:{measurement_id}',))
        prior = connection.execute('SELECT * FROM cost_entries WHERE workspace_id=%s AND measurement_id=%s', (self.workspace_id, measurement_id)).fetchone()
        if prior:
            if str(prior['operation_id']) != operation_id or prior['kind'] != kind or prior['body'] != body:
                raise EvidenceError(cost_codes.COST_MEASUREMENT_CONFLICT)
            return {'status': 'duplicate', 'measurement_id': measurement_id}
        connection.execute('INSERT INTO cost_entries(workspace_id,measurement_id,operation_id,kind,body) VALUES (%s,%s,%s,%s,%s)',
                           (self.workspace_id, measurement_id, operation_id, kind, Jsonb(body)))
        return {'status': 'recorded', 'measurement_id': measurement_id}

    def list(self, actor: ActorContext, *, task_id: str | None = None) -> list[dict]:
        """Return the newest 100 workspace operations, optionally for one exact task."""
        actor.require_workspace(self.workspace_id)
        if task_id is not None:
            try:
                task_id = str(uuid.UUID(task_id))
            except (ValueError, TypeError, AttributeError):
                raise EvidenceError(cost_codes.COST_TASK_ATTRIBUTION_NOT_FOUND) from None
        with self.db.connect() as connection:
            rows = connection.execute('SELECT id FROM cost_operations WHERE workspace_id=%s AND (%s::uuid IS NULL OR task_id=%s::uuid) ORDER BY created_at DESC,id DESC LIMIT 100',
                                      (self.workspace_id, task_id, task_id)).fetchall()
        return [self.read(str(row['id']), actor) for row in rows]

    def task_operations(self, task_id: str, actor: ActorContext) -> dict:
        """Read the newest 100 exact task operations with explicit coverage limits.

        Missing attribution is unknown cost, never a measured zero. Immutable
        task/attempt links need no task import or resolver for this read.
        """
        actor.require_workspace(self.workspace_id)
        try:
            task_id = str(uuid.UUID(task_id))
        except (ValueError, TypeError, AttributeError):
            raise EvidenceError(cost_codes.COST_TASK_ATTRIBUTION_NOT_FOUND) from None
        with self.db.connect() as connection:
            rows = connection.execute('SELECT id FROM cost_operations WHERE workspace_id=%s AND task_id=%s '
                                      'ORDER BY created_at DESC,id DESC LIMIT 101', (self.workspace_id, task_id)).fetchall()
        return {'operations': [self.read(str(row['id']), actor) for row in rows[:100]],
                'truncated': len(rows) > 100, 'limit': 100, 'coverage': 'recorded_attribution_only' if rows else 'unknown'}

    def read(self, operation_id: str, actor: ActorContext) -> dict:
        """Reopen attributed synthetic actuals separately from nonactual cost states."""
        actor.require_workspace(self.workspace_id)
        try:
            operation_id = str(uuid.UUID(operation_id))
        except (ValueError, TypeError, AttributeError):
            raise EvidenceError(cost_codes.COST_OPERATION_NOT_FOUND) from None
        with self.db.connect() as connection:
            row = connection.execute('SELECT * FROM cost_operations WHERE workspace_id=%s AND id=%s', (self.workspace_id, operation_id)).fetchone()
            if row is None:
                raise EvidenceError(cost_codes.COST_OPERATION_NOT_FOUND)
            # Keep the displayed admission and full-scope totals on the same
            # stable ledger frontier as a concurrent reservation settlement.
            self._lock_scope(connection, row['scope_id'])
            scope = self._scope(connection, row['scope_id'])
            admission = connection.execute('SELECT max_units,reserved_amount,state,reason FROM cost_admissions WHERE workspace_id=%s AND operation_id=%s', (self.workspace_id, operation_id)).fetchone()
            allowance = self._allowance(connection, row['scope_id'])
            entries = connection.execute('SELECT * FROM cost_entries WHERE workspace_id=%s AND operation_id=%s ORDER BY recorded_at,measurement_id', (self.workspace_id, operation_id)).fetchall()
            reconciliations = connection.execute('SELECT * FROM cost_reconciliations WHERE workspace_id=%s AND operation_id=%s ORDER BY recorded_at,reconciliation_id', (self.workspace_id, operation_id)).fetchall()
            recoveries = connection.execute('SELECT * FROM cost_meter_recoveries WHERE workspace_id=%s AND operation_id=%s ORDER BY recorded_at,recovery_id', (self.workspace_id, operation_id)).fetchall()
        terms = ledger.STRICT.terms(_python_fields(scope, ledger.SCOPE_SCALARS))
        figures = _operation_figures(
            operation_id, terms, _strict_admission(admission), [_strict_entry(e, terms['currency']) for e in entries],
            [{'measurement_id': r['measurement_id'],
              'settle_admission': ledger.STRICT.read(ledger.boolean, ledger.from_python(r['body'].get('settle_admission'), 'settle_admission' in r['body'])),
              'commitment_ids': _strict_ids(r['body'], 'commitment_ids'), 'uncertainty_ids': _strict_ids(r['body'], 'uncertainty_ids')}
             for r in reconciliations],
            [{'failure_ids': _strict_ids(r['body'], 'failure_ids')} for r in recoveries], allowance['enforced_monetary_control'])
        entries = [{'measurement_id': e['measurement_id'], 'kind': e['kind'], **e['body'], 'recorded_at': e['recorded_at'].isoformat()} for e in entries]
        provider_reported = figures['provider_reported']
        return {'operation_id': operation_id, 'workspace_id': self.workspace_id, 'request_id': row['request_id'],
                'scope': scope, 'actor': {'actor_id': row['actor_id'], 'kind': row['actor_kind']}, 'method': row['method'],
                'task_id': str(row['task_id']) if row['task_id'] else None, 'attempt_id': str(row['attempt_id']) if row['attempt_id'] else None,
                'created_at': row['created_at'].isoformat(), 'entries': entries,
                'reconciliations': [{'reconciliation_id': r['reconciliation_id'], 'measurement_id': r['measurement_id'],
                                     **r['body'], 'recorded_at': r['recorded_at'].isoformat()} for r in reconciliations],
                'unresolved': figures['unresolved'],
                'meter_recoveries': [{'recovery_id': r['recovery_id'], **r['body'],
                                     'recorded_at': r['recorded_at'].isoformat()} for r in recoveries],
                'limits': {'known_unit_bound': amount(admission['max_units']) if admission else None,
                           'known_charge_bound': amount(admission['reserved_amount']) if admission and admission['reserved_amount'] is not None else None,
                           'bound_status': figures['bound_status'], 'billing_lag_bound': None, 'billing_state': figures['billing_state'],
                           'meter_health': figures['meter_health'], 'enforcement_basis': figures['enforcement_basis'],
                           'zero_overshoot_guaranteed': False},
                'actuals': {'amount': ledger.shown(figures['total']), 'synthetic': not provider_reported,
                            'commercial_charge': None if provider_reported else False},
                'forecasts': {'amount': ledger.shown(figures['forecasts'])}, 'commitments': {'amount': ledger.shown(figures['commitments'])},
                'coverage': {'status': figures['status'], 'unknown_cost': figures['unknown_cost']},
                'admission': {k: amount(v) if isinstance(v, Decimal) else v for k, v in admission.items()} if admission else None,
                'allowance': allowance, 'enforced_monetary_control': allowance['enforced_monetary_control']}


# Strict decoding: the decoded row of a strict read becomes the inputs of the ledger figures; a value that its
# producer does not write raises ``ledger.DamagedValue`` before any caller acts on it.

def _python_fields(document, scalars):
    holder = document if isinstance(document, dict) else {}
    fields = {}
    for path in scalars:
        keys = path if isinstance(path, tuple) else (path,)
        value, present = holder, True
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                value, present = None, False
                break
        fields[path] = ledger.from_python(value, present)
    return fields


def _operation_figures(*args: Any) -> dict[str, Any]:
    """``ledger.operation_figures`` with the registry subset of meter failure reasons; the strict and tolerant reads use it."""
    return ledger.operation_figures(*args, meter_reasons=cost_codes.METER_FAILURE_REASONS)


def _strict_entry(row, scope_currency):
    body = row['body']
    return ledger.STRICT.figure_entry(row['kind'], row['measurement_id'], ledger.from_python(body)[0],
                                      _python_fields(body, ledger.ENTRY_SCALARS), scope_currency)


def _strict_ids(body, key):
    holder = body if isinstance(body, dict) else {}
    return ledger.STRICT.check(ledger.id_list(*ledger.python_ids(holder.get(key), key in holder)))


def _strict_numeric(value):
    return ledger.STRICT.read(ledger.numeric, ('string', str(value)) if isinstance(value, Decimal) else ledger.from_python(value))


def _strict_control(control):
    if control is None:
        return None
    return {'amount': _strict_numeric(control['amount']), 'paused': control['paused']}


def _strict_admission(admission):
    if admission is None:
        return None
    return {'max_units': _strict_numeric(admission['max_units']),
            'reserved_amount': None if admission['reserved_amount'] is None else _strict_numeric(admission['reserved_amount']),
            'state': ledger.STRICT.read(ledger.closed(ledger.ADMISSION_STATES), ledger.from_python(admission['state']))}


# Tolerant fetch (S26 AC6): SQL that selects each known field of a JSON column as its ``jsonb_typeof`` and its ``#>>``
# text, each ID list as its type, its length and the type and text of its first 202 elements, and each actor record as
# its type, its two fields and its key count. Field paths are fixed names of this module, never request input.

_DIGEST = re.compile(r'[0-9a-f]{64}')
_ORDER_RANK = sql.SQL("(CASE WHEN created_at = 'infinity' THEN 1 WHEN created_at = '-infinity' THEN -1 ELSE 0 END)")
_ORDER_MICROS = sql.SQL('(CASE WHEN isfinite(created_at) THEN trunc(EXTRACT(EPOCH FROM created_at) * 1000000) ELSE 0 END)')
_ELEMENTS = sql.SQL("jsonb_array_elements(CASE WHEN jsonb_typeof({v}) = 'array' THEN {v} ELSE '[]'::jsonb END) WITH ORDINALITY AS a(v, i)")


def _path(path):
    keys = path if isinstance(path, tuple) else (path,)
    return sql.Literal('{' + ','.join(keys) + '}')


def _json_select(column, alias, scalars=(), lists=(), actors=()):
    """The select list of the tolerant fetch rule (AC6) for one JSON column; ``column`` is a fixed expression of this module.

    Each output name starts with ``alias``; ``_json_fields`` reads them back. No item selects the whole column.
    """
    document = sql.SQL(column)

    def name(suffix):
        return sql.Identifier(alias + suffix)
    parts = [sql.SQL('jsonb_typeof({}) AS {}').format(document, name('__kind'))]
    for index, path in enumerate(scalars):
        parts.append(sql.SQL('jsonb_typeof({} #> {}) AS {}').format(document, _path(path), name(f'_s{index}_t')))
        parts.append(sql.SQL('{} #>> {} AS {}').format(document, _path(path), name(f'_s{index}_v')))
    fetched = sql.Literal(ledger.FETCHED_IDS)
    for index, key in enumerate(lists):
        value = sql.SQL('({} -> {})').format(document, sql.Literal(key))
        source = _ELEMENTS.format(v=value)
        parts.append(sql.SQL('jsonb_typeof({}) AS {}').format(value, name(f'_l{index}_t')))
        parts.append(sql.SQL("CASE WHEN jsonb_typeof({v}) = 'array' THEN jsonb_array_length({v}) END AS {n}").format(v=value, n=name(f'_l{index}_n')))
        parts.append(sql.SQL('(SELECT array_agg(jsonb_typeof(v) ORDER BY i) FROM {s} WHERE i <= {m}) AS {n}')
                     .format(s=source, m=fetched, n=name(f'_l{index}_k')))
        parts.append(sql.SQL("(SELECT array_agg(v #>> '{{}}' ORDER BY i) FROM {s} WHERE i <= {m}) AS {n}")
                     .format(s=source, m=fetched, n=name(f'_l{index}_e')))
    for index, key in enumerate(actors):
        value = sql.SQL('({} -> {})').format(document, sql.Literal(key))
        parts.append(sql.SQL('jsonb_typeof({}) AS {}').format(value, name(f'_a{index}_t')))
        for part in ('actor_id', 'kind'):
            parts.append(sql.SQL('jsonb_typeof({} -> {}) AS {}').format(value, sql.Literal(part), name(f'_a{index}_{part}_t')))
            parts.append(sql.SQL('{} ->> {} AS {}').format(value, sql.Literal(part), name(f'_a{index}_{part}_v')))
        parts.append(sql.SQL("CASE WHEN jsonb_typeof({v}) = 'object' THEN (SELECT count(*) FROM jsonb_object_keys({v})) END AS {n}")
                     .format(v=value, n=name(f'_a{index}_n')))
    return sql.SQL(', ').join(parts)


def _json_fields(row, alias, scalars=(), lists=(), actors=()):
    """The document type and the field map that ``_json_select`` selected for one row."""
    fields = {}
    for index, path in enumerate(scalars):
        fields[path] = (row[f'{alias}_s{index}_t'], row[f'{alias}_s{index}_v'])
    for index, name in enumerate(lists):
        length = row[f'{alias}_l{index}_n']
        kinds, elements = row[f'{alias}_l{index}_k'] or [], row[f'{alias}_l{index}_e'] or []
        fields[name] = (row[f'{alias}_l{index}_t'], length, list(zip(kinds, elements, strict=True)) if length is not None else None)
    for index, name in enumerate(actors):
        keys = row[f'{alias}_a{index}_n']
        fields[name] = ((row[f'{alias}_a{index}_t'], None), (row[f'{alias}_a{index}_actor_id_t'], row[f'{alias}_a{index}_actor_id_v']),
                        (row[f'{alias}_a{index}_kind_t'], row[f'{alias}_a{index}_kind_v']), None if keys is None else int(keys))
    return row[f'{alias}__kind'], fields


def _time(column):
    """A time column as its text ``<column>_text``: the driver never decodes a stored time that Python cannot hold.

    The other name keeps ``ORDER BY <column>`` on the stored time, so a damaged row stays at its place.
    """
    return sql.SQL('{c}::text AS {t}').format(c=sql.Identifier(column), t=sql.Identifier(column + '_text'))


def _time_value(row, column):
    found = ledger.time(_column(row[column + '_text']))
    return found if found is ledger.UNREADABLE else datetime.fromisoformat(found).isoformat()


def _identity(row, column):
    """An identity column by the text rule of its producer."""
    return ledger.text(_column(row[column]))


def _column(value):
    """A text, numeric or boolean column value as a JSON value for the readers."""
    return ('null', None) if value is None else ('string', value) if isinstance(value, str) else ledger.from_python(value)
