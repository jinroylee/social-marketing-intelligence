"""Compose governed alert and KB readers without copying source-derived facts."""

import uuid
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import psycopg
from psycopg.types.json import Jsonb

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED, bounded, marked_cursor
from smi_knowledge import KnowledgePublications, KnowledgeQueries, QueryScope
from smi_monitoring.alerts import QuantitativeAlerts
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.contracts import require
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.recent.documents import iso, window_damaged
from smi_monitoring.recent.route import fingerprint
from smi_monitoring.recent.rules import StateUnreadable, policy_readable
from smi_monitoring.semantic import SemanticAlerts
from smi_monitoring.semantic import codes as controversy_codes
from smi_monitoring.semantic.shift import SemanticShift
from smi_monitoring.semantic.shift.method import shift_damaged


UNCERTAINTY = ('Literal topic matching provides possible context only. Co-occurrence establishes neither causation '
               'nor entity equivalence. No complete market coverage, verified controversy, semantic relevance or change explanation is established.')
FINDING_MATCHES = 'Existing permitted KB support matches the frozen topic wording; inspect its independent source dates and claims below.'
FINDING_NONE = 'No matching permitted published KB context was selected. The knowledge gap remains unresolved.'
MAX_INVESTIGATIONS = 5000
# The knowledge owner refusals that keep their meaning in a read; every other failure of the pinned result is damage.
_KNOWLEDGE_REFUSALS = frozenset({'knowledge_query_result_not_found', 'synthetic_evidence_excluded'})
# The failures of a KB read that mean a damaged stored value: the decoder refuses a value, the stored form is not one that
# the owner writes, or the value is deeper than the read bound. `psycopg.DataError` is a stored time that Python cannot
# hold (`infinity`, a year after 9999); it is the one database error here, so a lost connection or a lock failure stays a fault.
_DAMAGE = (ValueError, TypeError, KeyError, AttributeError, RecursionError, psycopg.DataError)
# The stored columns of one investigation that a read gives.
# The three alert kinds (S24 AC11). A volume alert and a semantic shift alert have a detection and a baseline window.
AlertKind = Literal['quantitative', 'semantic', 'semantic_shift']
_PAIR_KINDS = ('quantitative', 'semantic_shift')
_ROW = ('SELECT id,alert_kind,alert_id,query_result_id,recent_dependencies,method_version,include_synthetic,explanation_withheld,recorded_by,'
        'actor_kind,recorded_at FROM monitoring_alert_investigations WHERE id=%s AND workspace_id=%s FOR UPDATE')


def _readable_loss(moment, window: dict) -> bool:
    """Whether a snapshot window shows a loss of support that does not depend on a damaged value (S22-R1D1).

    A readable loss is a capture whose body the recent owner removed with a stored reason (`state` is the
    stored purge reason, for example `source_withdrawn`), or a source policy of the window or of a capture
    that can be read and does not permit process, display or retain at the snapshot time. A policy that
    cannot be read and a policy reference that is not text are damage, not loss.
    """
    captures = window['observations']
    if any(capture['body'] is None and capture['state'] not in ('available', 'permission_denied') for capture in captures):
        return True
    configuration = window['configuration']
    references = [configuration.get('source_policy_id') if isinstance(configuration, dict) else None, *(capture['policy_context_id'] for capture in captures)]
    for reference in {reference for reference in references if isinstance(reference, str)}:
        row = moment.policy(reference)
        if row is not None and policy_readable(row['document'], row['context_id']) and not all(moment.allows(reference, purpose) for purpose in ('process', 'display', 'retain')):
            return True
    return False


def explanation_state(withheld: bool, lost: bool, damaged: bool) -> str:
    """Return the state of a derived explanation in the order of S22 AC4.

    `withheld` is the stored flag, `lost` says that a readable state denies one original
    dependency, and `damaged` says that a dependency cannot be checked because a stored value
    cannot be read. The flag or lost support gives `withheld`, also beside damage (S22-G8);
    damage alone gives `unreadable`; else the state is `shown`.
    """
    if withheld or lost:
        return 'withheld'
    return 'unreadable' if damaged else 'shown'


class AlertInvestigations:
    """Save one bounded existing-KB selection beside a retained volume, controversy or semantic shift alert.

    Only public local readers are composed. No model, acquisition, task, campaign
    or topic-mutation dependency is accepted. Source locks last through commits.
    """

    method_version = 'literal-alert-context-v1'

    def __init__(self, recent: RecentMonitoring):
        self.recent = recent
        self.db, self.workspace_id = recent.db, recent.workspace_id
        self.quantitative = QuantitativeAlerts(recent)
        self.semantic = SemanticAlerts(recent)
        self.shift = SemanticShift(recent)
        self.queries = KnowledgeQueries(self.db, self.workspace_id)
        self.publications = KnowledgePublications(self.db, self.workspace_id)

    def migrate(self) -> None:
        """Install the source-free context manifest after the owning reader schemas."""
        self.quantitative.migrate()
        self.semantic.migrate()
        self.shift.migrate()
        self.queries.migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def _reader(self, kind):
        readers = {'quantitative': self.quantitative, 'semantic': self.semantic, 'semantic_shift': self.shift}
        require(kind in readers, 'invalid_alert_kind')
        return readers[kind]

    def _assessment_id(self, connection, kind, alert_id):
        """The assessment ID of an alert, or the not-found code of its owner; read no window, capture, policy or KB value."""
        found = self._reader(kind).alert_assessment(connection, alert_id)
        require(found is not None, volume_codes.MONITORING_ALERT_NOT_FOUND if kind == 'quantitative' else controversy_codes.MONITORING_SEMANTIC_ALERT_NOT_FOUND)
        return found

    def alert(self, moment, kind: str, alert_id: str) -> dict:
        """Return the alert of a recent snapshot: `{assessment, windows, damaged}`.

        `assessment` is the `assessment(moment, id)` document of the alert owner (marked values).
        `windows` maps `detection` and `baseline` (volume and semantic shift) or `window`
        (controversy) to the display document of `RecentSnapshot.window`, or None for a missing
        baseline. `damaged` is the damaged-window predicate of the recent owner over these windows;
        for a semantic shift alert it is the one damage rule of the shift owner, `shift_damaged`.
        Raise the not-found code of the alert owner for an unknown alert.
        """
        assessment = self._reader(kind).assessment(moment, self._assessment_id(moment.connection, kind, alert_id))
        if kind in _PAIR_KINDS:
            identities = {name: window and window['window_id'] for name, window in assessment['windows'].items()}
        else:
            identities = {'window': assessment['window']['window_id']}
        windows = {name: moment.window(identity) if identity else None for name, identity in identities.items()}
        rule = shift_damaged if kind == 'semantic_shift' else window_damaged
        damaged = any(window is not None and rule(window, moment.policy) for window in windows.values())
        return {'assessment': assessment, 'windows': windows, 'damaged': damaged}

    @staticmethod
    def _alert_lost(moment, alert: dict) -> bool:
        """Whether one or more original dependencies of the alert lost support (S22 AC4, S22-R1D1).

        When no alert window is damaged, `current_support` and `usable` of the alert owner decide. The alert
        owner gives such values also for a damaged window, so for a damaged alert they are no evidence: then
        only a readable loss in an alert window decides (`_readable_loss`). Damage alone is not loss.
        """
        if not alert['damaged']:
            assessment = alert['assessment']
            return not (assessment['current_support'] == 'available' and assessment.get('usable', True) is True)
        return any(_readable_loss(moment, window) for window in alert['windows'].values() if window is not None)

    def save(self, kind: AlertKind, alert_id: str, actor: ActorContext, *, request_id: str,
             include_synthetic: bool = False, connection=None) -> tuple[str, bool]:
        """Save one investigation and return `(investigation_id, new)`; a replay gives the saved ID and `False`.

        The order is: arguments, knowledge frontier lock, recent workspace lock, alert existence,
        the `alert-context` lock and the saved request, damaged alert windows (`StateUnreadable`),
        alert support, the limit of 5,000, then the KB query. A KB query that meets a stored value
        that its owner cannot decode (`_DAMAGE`) raises `StateUnreadable` and writes no row; its
        refusals (`EvidenceError`) keep their meaning (S22-R1D2). The existence and saved-request
        checks read no window, capture, policy or KB value, so an exact replay is not refused for
        a damaged or withdrawn window and reads no KB result. A caller ``connection`` keeps the
        locks through the caller's commit.
        """
        actor.require_workspace(self.workspace_id)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200, 'invalid_alert_investigation_request')
        require(type(include_synthetic) is bool, 'invalid_synthetic_selection')
        try:
            alert_id = str(uuid.UUID(alert_id))
        except (TypeError, ValueError, AttributeError):
            require(False, 'invalid_monitoring_alert_id')
        digest = fingerprint({'kind': kind, 'alert': alert_id, 'actor': actor.actor_id,
            'actor_kind': actor.kind, 'synthetic': include_synthetic, 'method': self.method_version})
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            # Search and promotion both compose the frontier before recent policy;
            # acquiring it after the alert read would invert promotion's order.
            self.publications.lock_current(actor, connection=connection)
            self.recent.snapshot(connection, reconcile=False)
            self._assessment_id(connection, kind, alert_id)
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'alert-context:{self.workspace_id}',))
            row = connection.execute('SELECT id,request_digest FROM monitoring_alert_investigations WHERE workspace_id=%s AND request_id=%s',
                                     (self.workspace_id, request_id)).fetchone()
            if row:
                require(row['request_digest'] == digest, 'alert_investigation_request_conflict')
                return str(row['id']), False
            moment = self.recent.snapshot(connection)
            alert = self.alert(moment, kind, alert_id)
            if alert['damaged']:
                raise StateUnreadable
            require(not self._alert_lost(moment, alert), 'alert_context_support_unavailable')
            count = connection.execute('SELECT count(*) AS n FROM monitoring_alert_investigations WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']
            require(count < MAX_INVESTIGATIONS, 'alert_investigation_limit')
            windows = alert['windows']
            window = windows['detection'] if kind in _PAIR_KINDS else windows['window']
            dependencies = [{'window_id': w['window_id'], 'observation_ids': [o['observation_id'] for o in w['observations']]}
                            for w in windows.values() if w]
            investigation_id = str(uuid.uuid4())
            try:
                with connection.transaction():
                    query = self.queries.search(QueryScope(text=window['configuration']['query'], limit=20), actor,
                        request_id='alert-context:' + investigation_id, purpose='display', include_synthetic=include_synthetic, connection=connection)
            except _DAMAGE as error:
                raise StateUnreadable from error
            connection.execute('INSERT INTO monitoring_alert_investigations(id,workspace_id,request_id,request_digest,alert_kind,alert_id,query_result_id,recent_dependencies,method_version,include_synthetic,recorded_by,actor_kind,recorded_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                (investigation_id, self.workspace_id, request_id, digest, kind, alert_id, query['result_id'], Jsonb(dependencies), self.method_version, include_synthetic, actor.actor_id, actor.kind, datetime.now(timezone.utc)))
            return investigation_id, True

    def investigate(self, kind: AlertKind, alert_id: str, actor: ActorContext, *, request_id: str, include_synthetic: bool = False) -> dict:
        """Pin at most 20 context members within 5,000 combined inspections.

        The query uses the alert's frozen detection-topic wording across existing
        KB platforms; it does not infer entity identity. Changed request inputs or
        producer conflict. New requests may select newer committed publications.
        `save` makes the checks and the row; the result is the `read` of the row in the same transaction.
        """
        with self.db.connect() as connection:
            investigation_id, _ = self.save(kind, alert_id, actor, request_id=request_id, include_synthetic=include_synthetic, connection=connection)
            return self._legacy(connection, self.record(self.recent.snapshot(connection), investigation_id, actor, include_synthetic), actor)

    def page(self, moment, kind: str, alert_id: str, before: tuple[str, str] | None, limit: int) -> tuple[list[dict], int]:
        """Return one page of the investigations of one alert, newest first, and the count of all of them.

        Each row has `investigation_id`, `recorded_at` (`DAMAGED` for a time that Python cannot
        hold), `recorded_by`, `actor_kind`, `method_version`, `include_synthetic`,
        `explanation_withheld` and `position`, the microseconds of `recorded_at` as text.
        `before` is `(position, investigation_id)` of the last row of the page before. The page
        reads no KB, alert or recent value and writes nothing.
        """
        values = {'workspace': self.workspace_id, 'kind': kind, 'alert': alert_id, 'position': before and before[0], 'id': before and before[1], 'limit': limit}
        cursor = marked_cursor(moment.connection)
        rows = cursor.execute('SELECT id::text AS investigation_id,recorded_at,recorded_by,actor_kind,method_version,include_synthetic,explanation_withheld,'
                              'trunc(extract(epoch FROM recorded_at)*1000000)::text AS position FROM monitoring_alert_investigations '
                              'WHERE workspace_id=%(workspace)s AND alert_kind=%(kind)s AND alert_id=%(alert)s::uuid '
                              'AND (%(position)s::text IS NULL OR (trunc(extract(epoch FROM recorded_at)*1000000),id)<(%(position)s::numeric,%(id)s::uuid)) '
                              'ORDER BY recorded_at DESC,id DESC LIMIT %(limit)s', values).fetchall()
        count = cursor.execute('SELECT count(*) AS n FROM monitoring_alert_investigations WHERE workspace_id=%(workspace)s AND alert_kind=%(kind)s '
                               'AND alert_id=%(alert)s::uuid', values).fetchone()['n']
        return rows, count

    def _knowledge(self, connection, result_id: str, actor: ActorContext, include_synthetic: bool) -> tuple[Any, Any]:
        """Return `(query, statuses)` of the pinned KB result, or `(DAMAGED, DAMAGED)` when the knowledge owner cannot read it.

        A value that the decoder refuses, a stored time that Python cannot hold, a stored form that the
        owner cannot use and a value deeper than the read bound are damage (`_DAMAGE`); the not-found
        and synthetic refusals keep their meaning.
        """
        try:
            with connection.transaction():
                query = self.queries.read(result_id, actor, include_synthetic=include_synthetic, connection=connection)
                statuses = self.queries.statuses(query['result_id'], actor, include_synthetic=include_synthetic, connection=connection)
        except EvidenceError as error:
            if error.code in _KNOWLEDGE_REFUSALS:
                raise
            return DAMAGED, DAMAGED
        except _DAMAGE:
            return DAMAGED, DAMAGED
        needed = [query['scope'], query['coverage'], query['unknowns'],
                  *(member.get(key) for member in query['members'] for key in ('coverage', 'assertions', 'metrics'))]
        return (query, statuses) if all(bounded(value) for value in needed) else (DAMAGED, DAMAGED)

    def _lost_member(self, connection, result_id: str, actor: ActorContext, include_synthetic: bool) -> bool:
        """Whether a readable member of an unreadable pinned KB result has lost support (S22-GF3, S22-GF4).

        `KnowledgeQueries.member_support` checks each member alone, so a member whose stored policy
        cannot be read is damaged only for itself. A readable member that is revoked or denied, is
        superseded or has a claim that is not supported is lost support. A check that fails
        finds no lost support: the result stays damage.
        """
        try:
            with connection.transaction():
                support = self.queries.member_support(result_id, actor, include_synthetic=include_synthetic, connection=connection)
        except EvidenceError as error:
            if error.code in _KNOWLEDGE_REFUSALS:
                raise
            return False
        except _DAMAGE:
            return False
        names = ('can_process', 'can_display', 'can_retain', 'current', 'claims_supported')
        return any(member['readable'] and not all(member[name] for name in names) for member in support.values())

    def record(self, moment, investigation_id: str, actor: ActorContext, include_synthetic: bool) -> dict:
        """Return one saved investigation at the moment of a recent snapshot, with the state of its explanation (S22 AC3, AC4).

        The keys are the stored `investigation_id`, `alert_kind`, `alert_id`, `include_synthetic`,
        `method_version`, `recorded_by`, `actor_kind`, `recorded_at` and `recent_dependencies`
        (marked values), `alert` (see `alert`), `knowledge` (the `KnowledgeQueries.read` result or
        `DAMAGED`), `permitted` (observation ID to the four current permissions of a shown member,
        or `DAMAGED`), `explanation_state`, `explanation` (null unless `shown`), `gaps` (`DAMAGED`
        when the KB result cannot be read) and `uncertainty`. Lost support stores the withheld
        flag (`explanation_state`); damage alone stores nothing. Raise `alert_investigation_not_found`
        and `synthetic_evidence_excluded`.
        """
        actor.require_workspace(self.workspace_id)
        connection = moment.connection
        row = marked_cursor(connection).execute(_ROW, (investigation_id, self.workspace_id)).fetchone()
        require(row is not None, 'alert_investigation_not_found')
        require(not row['include_synthetic'] or include_synthetic, 'synthetic_evidence_excluded')
        alert = self.alert(moment, row['alert_kind'], str(row['alert_id']))
        query, statuses = self._knowledge(connection, str(row['query_result_id']), actor, include_synthetic)
        lost = self._alert_lost(moment, alert)
        permitted: Any = DAMAGED
        if query is not DAMAGED:
            permitted = {key: all(status.get(p, False) for p in ('can_process', 'can_display', 'can_retain', 'current')) for key, status in statuses.items()}
            required_claims = {identity for member in query['manifest'] for identity in member['interpretation_ids']}
            supported_claims = {claim['id'] for claim in query['interpretations'] if claim['state'] == 'supported'}
            lost = lost or not all(permitted.values()) or not required_claims <= supported_claims
        else:
            lost = lost or self._lost_member(connection, str(row['query_result_id']), actor, include_synthetic)
        state = explanation_state(row['explanation_withheld'], lost, alert['damaged'] or query is DAMAGED)
        if state == 'withheld' and not row['explanation_withheld']:
            connection.execute('UPDATE monitoring_alert_investigations SET explanation_withheld=TRUE WHERE id=%s', (row['id'],))
        selected = None if query is DAMAGED else len(query['manifest'])
        explanation = None if state != 'shown' else {
            'basis': 'bounded_literal_context_juxtaposition', 'selected_context_members': selected,
            'alert_outcome': alert['assessment']['outcome'], 'finding': FINDING_MATCHES if selected else FINDING_NONE, 'uncertainty': UNCERTAINTY}
        return {'investigation_id': str(row['id']), 'alert_kind': row['alert_kind'], 'alert_id': str(row['alert_id']),
                'include_synthetic': row['include_synthetic'], 'method_version': row['method_version'], 'recorded_by': row['recorded_by'],
                'actor_kind': row['actor_kind'], 'recorded_at': row['recorded_at'], 'recent_dependencies': row['recent_dependencies'],
                'alert': alert, 'knowledge': query, 'permitted': permitted, 'explanation_state': state, 'explanation': explanation,
                'gaps': DAMAGED if selected is None else [] if selected else ['existing_kb_context_missing'], 'uncertainty': UNCERTAINTY}

    def _legacy(self, connection, record: dict, actor: ActorContext) -> dict:
        """The installed `investigate` and `read` result of one `record`.

        `recent_evidence` is the text document of the public `read_alert`; it shows values and
        decides nothing. A member that is not shown keeps its installed source-free stub.
        """
        evidence = self._reader(record['alert_kind']).read_alert(record['alert_id'], actor, connection=connection)
        query, permitted = record['knowledge'], record['permitted']
        context = query if query is DAMAGED else {**query, 'members': [member if permitted[member['observation_id']] else {
            **{key: member[key] for key in ('observation_id', 'publication_id', 'derivation_id', 'assertion_ids', 'metric_ids')}, 'availability': 'unavailable',
            'support_status': member['support_status'], 'freshness': {'state': 'unknown'}, 'unknowns': ['context_support_unavailable']}
            for member in query['members']], 'interpretations': [claim for claim in query['interpretations'] if permitted[claim['observation_id']]]}
        return {'investigation_id': record['investigation_id'], 'alert_kind': record['alert_kind'], 'alert_id': record['alert_id'],
                'recent_evidence': evidence, 'recent_dependencies': record['recent_dependencies'], 'knowledge_context': context,
                'explanation': record['explanation'], 'explanation_withheld': record['explanation_state'] == 'withheld',
                'gaps': record['gaps'], 'uncertainty': UNCERTAINTY, 'method_version': record['method_version'], 'recorded_by': record['recorded_by'],
                'actor_kind': record['actor_kind'], 'recorded_at': iso(record['recorded_at'])}

    def read(self, investigation_id: str, actor: ActorContext, *, include_synthetic: bool = False) -> dict:
        """Reopen exact dependencies; observed policy loss permanently withholds explanation.

        Damage alone gives no explanation and stores no flag (S22 AC4); see `record`.
        """
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            return self._legacy(connection, self.record(self.recent.snapshot(connection), investigation_id, actor, include_synthetic), actor)
