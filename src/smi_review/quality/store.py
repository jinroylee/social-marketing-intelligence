"""Bounded review records composed through source-owning public operations."""

import hashlib
import json
import uuid
from pathlib import Path

from psycopg import sql
from psycopg.types.json import Jsonb

from smi_assistant import KnowledgeAssistant
from smi_campaigns import CampaignStore
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import bounded, cut_deep, marked_loads, readable_time
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgeQueries
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.semantic import SemanticAlerts

from .sources import answer_findings, permitted, query_sources, require
from .records import LABELS, assessment, template, timestamp, validate

BOUNDS = {'record_limit': 50, 'workspace_packet_limit': 5000, 'review_byte_limit': 262144}
STATE_UNREADABLE = 'operational_review_state_unreadable'
# The P1 owner request ID of a packet export (S30 "Owner request ID"); `request_holder` reads it.
PACKET_REQUEST = 'p1:packet:'
MANIFEST_KEYS = ('membership', 'input_support_ids', 'dependencies', 'versions', 'result_context')
# Tolerant fetches (S30 QO4): JSON columns as text and times by `readable_time`, so a damaged row never raises in the driver.
_PACKET = sql.SQL('SELECT id,request_digest,result_kind,result_id,include_synthetic,manifest::text AS manifest,exported_by,'
                  '{} AS exported_at FROM operational_review_packets ').format(readable_time('exported_at'))
_RECORDS = sql.SQL('SELECT id,version,attribution::text AS attribution,body::text AS body,purged,'
                   '{} AS recorded_at FROM operational_review_records WHERE packet_id=%s ORDER BY version').format(readable_time('recorded_at'))


def unreadable():
    """The owner marker of one stored value that its producer does not write; the CLI prints it, the P1 adapter maps it."""
    return {'state': 'unreadable', 'code': STATE_UNREADABLE}


def _stored(raw):
    """A decoded stored JSON value, or None when it does not decode or is deeper than the stored bound."""
    value = marked_loads(cut_deep(raw))
    return value if bounded(value) else None


def _ids(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def manifest(raw):
    """The five manifest keys of one stored packet; a key that cannot be read is the owner marker (``membership`` must hold strings).

    Each key is read alone (S30-GF1): ``bounded`` applies to the value of each key, so a damaged or too deep value is the
    marker at that key only and the other keys stay readable.
    """
    document = marked_loads(cut_deep(raw))
    document = document if isinstance(document, dict) else {}
    result = {key: document[key] if key in document and bounded(document[key]) else unreadable() for key in MANIFEST_KEYS}
    if not _ids(result['membership']):
        result['membership'] = unreadable()
    return result


def _reviewed(value, membership):
    """Whether ``value`` names each reviewed item one time and only members of the packet (the rule of ``records.validate``)."""
    return _ids(value) and 0 < len(set(value)) == len(value) and (not isinstance(membership, list) or set(value) <= set(membership))


def _translator(value):
    return (isinstance(value, dict) and set(value) == {'actor_id', 'kind', 'method_version', 'model_version'}
            and isinstance(value['actor_id'], str) and isinstance(value['method_version'], str)
            and (value['kind'] == 'human' and value['model_version'] is None or value['kind'] == 'automation' and isinstance(value['model_version'], str)))


def _item(value):
    return (isinstance(value, dict) and set(value) == {'item_id', 'translation', 'translator', 'label', 'ambiguity', 'material_error', 'error', 'correction'}
            and value['label'] in LABELS and isinstance(value['translation'], str) and type(value['material_error']) is bool
            and all(value[key] is None or isinstance(value[key], str) for key in ('ambiguity', 'error', 'correction'))
            and (not value['material_error'] or value['error'] is not None) and _translator(value['translator']))


def _usefulness(value):
    return value is None or (isinstance(value, dict) and set(value) == {'useful', 'rationale', 'task_seconds', 'inspected_posts'}
                             and type(value['useful']) is bool and isinstance(value['rationale'], str)
                             and type(value['task_seconds']) in (int, float) and type(value['inspected_posts']) is int)


def _body(raw, membership):
    """A stored review body in the shape that ``records.validate`` writes, else None. It applies no length limit of its own."""
    body = _stored(raw)
    readable = (isinstance(body, dict) and set(body) == {'reviewer', 'attested', 'reviewed_at', 'method_version', 'denominator', 'items', 'marketer_usefulness'}
                and isinstance(body['reviewer'], str) and body['attested'] is True and timestamp(body['reviewed_at'])
                and isinstance(body['method_version'], str) and type(body['denominator']) is int
                and isinstance(body['items'], list) and all(_item(item) for item in body['items'])
                and _reviewed([item['item_id'] for item in body['items']], membership) and _usefulness(body['marketer_usefulness']))
    return body if readable else None


def _attribution(raw, membership):
    """The attribution of one stored record; a key that ``records.validate`` does not write so is the owner marker at that key."""
    stored = _stored(raw)
    if not isinstance(stored, dict):
        return unreadable()
    readable = {'reviewer': lambda v: isinstance(v, str), 'reviewed_at': timestamp, 'method_version': lambda v: isinstance(v, str),
                'reviewed_item_ids': lambda v: _reviewed(v, membership), 'denominator': lambda v: type(v) is int,
                'translators': lambda v: isinstance(v, list) and all(_translator(item) for item in v)}
    return {key: stored[key] if key in stored and check(stored[key]) else unreadable() for key, check in readable.items()}


def _instant(value):
    return value.isoformat() if value is not None else unreadable()


def digest(document):
    return hashlib.sha256(json.dumps(document, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def identity(value):
    try:
        return str(uuid.UUID(value))
    except (TypeError, ValueError, AttributeError):
        require(False, 'invalid_review_identity')


class OperationalReviews:
    """Export and reopen one exact result without making automatic quality judgments.

    Actors are trusted local attribution, not hosted identity verification. Pass a
    configured recent reader to preserve its retention clock. No transport, model
    credential, source route or acquisition authority is accepted by this owner.
    """

    def __init__(self, db, workspace_id='local', *, recent: RecentMonitoring | None = None):
        self.db, self.workspace_id = db, workspace_id
        self.campaigns = CampaignStore(db, workspace_id)
        self.assistant = KnowledgeAssistant(db, workspace_id)
        self.queries = KnowledgeQueries(db, workspace_id)
        require(recent is None or (recent.db is db and recent.workspace_id == workspace_id), 'review_reader_context_mismatch')
        self.semantic = SemanticAlerts(recent if recent is not None else RecentMonitoring(db, workspace_id))

    def migrate(self):
        """Install review-only storage after result owners have been migrated."""
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def _view(self, connection, kind, result_id, actor, synthetic):
        # Each packet operation asks for the ordered locks of the saved query, so none of them can deadlock with another
        # packet operation or a P1 read of the same support (E179, S30-D2).
        if kind == 'answer':
            result = self.assistant.read(result_id, actor, include_synthetic=synthetic, connection=connection, ordered_locks=True)
            query = result['knowledge_query']
            statuses = self.queries.statuses(query['result_id'], actor, include_synthetic=synthetic, connection=connection)
            return {'membership': result['selected_support_ids'], 'input_support_ids': result['input_support_ids'],
                'dependencies': query['manifest'], 'versions': result['configuration'],
                'result_context': {'query_result_id': query['result_id'], 'recorded_at': result['recorded_at'],
                    'method_version': result['configuration']['method_version'], 'requested_by': result['requested_by'],
                    'generated_by': result['generated_by']},
                'result': {'findings': answer_findings(result), 'limits': result['limits']},
                'sources': query_sources(query, statuses), 'available': result['usable'] and permitted(statuses),
                'can_retain': all(s['can_retain'] for s in statuses.values())}
        if kind == 'recommendation':
            # The first read takes the locks of the saved query for the whole transaction, so the second one does not ask.
            result = self.campaigns.read_shortlist(result_id, actor, include_synthetic=synthetic, connection=connection, ordered_locks=True)
            comparison = self.campaigns.read_comparison(result['comparison_id'], actor, include_synthetic=synthetic, connection=connection)
            require(result['status'] == 'generated' and comparison['source_mode'] == 'current_knowledge', 'review_requires_current_kb_recommendation')
            query = comparison['knowledge_query']
            statuses = self.queries.statuses(query['result_id'], actor, include_synthetic=synthetic, connection=connection)
            ranking = result['ranking_assessment']
            return {'membership': [s['candidate_id'] for s in result['selected']],
                'input_support_ids': list(dict.fromkeys(i for m in query['manifest']
                    for key in ('assertion_ids', 'metric_ids', 'interpretation_ids') for i in m[key])),
                'dependencies': query['manifest'], 'versions': ranking['configuration'] if ranking else result['execution_profile'],
                'result_context': {key: result[key] for key in ('campaign_id', 'brief_id', 'comparison_id', 'method_version', 'recorded_at', 'recorded_by', 'actor_kind')},
                'result': {'selected': result['selected'], 'ranking': ranking, 'coverage': result['coverage']},
                'sources': query_sources(query, statuses),
                'available': permitted(statuses) and not result['review_required'] and not (ranking and ranking['review_required']),
                'can_retain': all(s['can_retain'] for s in statuses.values())}
        require(kind == 'semantic_alert', 'invalid_operational_review_kind')
        result = self.semantic.read_alert(result_id, actor, connection=connection)
        window = result['window']
        sources = []
        for observation in window['observations']:
            item = {key: observation.get(key) for key in ('observation_id', 'native_id', 'captured_at', 'published_at', 'imported_at')}
            available = all(window['current_permissions'].values()) and observation['body'] is not None
            item.update(available=available, texts=[], spans=[])
            if available:
                item.update(source_reference=observation['source_reference'],
                    texts=[{'support_id': observation['observation_id'], 'field': 'text', 'original_text': observation['body']['text']}],
                    spans=[{key: j[key] for key in ('start', 'end', 'excerpt')} for j in result['judgments']
                           if j['observation_id'] == observation['observation_id']])
            sources.append(item)
        return {'membership': [j['observation_id'] for j in result['judgments']],
            'input_support_ids': result['input_observation_ids'],
            'dependencies': [{'window_id': window['window_id'], 'observation_ids': result['input_observation_ids']}],
            'versions': {**result['configuration'], 'semantic_method': result['method']},
            'result_context': {'assessment_id': result['assessment_id'], 'window_id': window['window_id'],
                'input_digest': result['input_digest'], 'recorded_at': result['recorded_at'],
                'recorded_by': result['recorded_by'], 'actor_kind': result['actor_kind'], 'generated_by': result['generated_by']},
            'result': {'judgments': result['judgments'], 'comparison': result['comparison'], 'limitations': result['limitations'],
                'coverage': window['coverage'], 'window_start': window['window_start'], 'window_end': window['window_end']},
            'sources': sources, 'available': result['usable'],
            'can_retain': window['current_permissions']['retain'] and all(o['body'] is not None for o in window['observations'])}

    def _start(self, kind, result_id, actor, request_id, include_synthetic):
        actor.require_workspace(self.workspace_id)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200 and '\x00' not in request_id, 'invalid_review_request')
        require(type(include_synthetic) is bool, 'invalid_synthetic_selection')
        require(kind in {'answer', 'recommendation', 'semantic_alert'}, 'invalid_operational_review_kind')
        result_id = identity(result_id)
        return result_id, digest({'kind': kind, 'result_id': result_id, 'actor': actor.actor_id,
            'actor_kind': actor.kind, 'synthetic': include_synthetic})

    def _saved(self, connection, request_id, request_digest):
        row = connection.execute(_PACKET + sql.SQL('WHERE workspace_id=%s AND request_id=%s'), (self.workspace_id, request_id)).fetchone()
        if row:
            require(row['request_digest'] == request_digest, 'review_request_conflict')
        return row

    def _create(self, connection, kind, result_id, actor, view, request_id, request_digest, include_synthetic):
        """Purge on retention loss and return None when the result support is not available; else write and return the packet row."""
        if not view['available']:
            if not view['can_retain']:
                connection.execute('UPDATE operational_review_records SET body=NULL,purged=TRUE WHERE packet_id IN '
                    '(SELECT id FROM operational_review_packets WHERE workspace_id=%s AND result_kind=%s AND result_id=%s)',
                    (self.workspace_id, kind, result_id))
            return None
        require(bool(view['membership']), 'review_result_support_unavailable_or_empty')
        count = connection.execute('SELECT count(*) AS n FROM operational_review_packets WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']
        require(count < BOUNDS['workspace_packet_limit'], 'operational_review_packet_limit')
        record = {key: view[key] for key in MANIFEST_KEYS}
        packet_id = str(uuid.uuid4())
        connection.execute('INSERT INTO operational_review_packets(id,workspace_id,request_id,request_digest,result_kind,result_id,include_synthetic,manifest,exported_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
            (packet_id, self.workspace_id, request_id, request_digest, kind, result_id, include_synthetic, Jsonb(record), actor.actor_id))
        return connection.execute(_PACKET + sql.SQL('WHERE id=%s'), (packet_id,)).fetchone()

    def export(self, kind, result_id, actor: ActorContext, *, request_id, include_synthetic=False):
        """Pin one result's exact membership; fresh original text and unanswered human fields.

        Exact request retries reopen the same packet. This local export does not
        manage external copies; retain them only within the source-permitted review
        environment and reopen before use. Missing support grants no quality pass.
        """
        result_id, request_digest = self._start(kind, result_id, actor, request_id, include_synthetic)
        with self.db.connect() as connection:
            view = self._view(connection, kind, result_id, actor, include_synthetic)
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'operational-review:{self.workspace_id}',))
            row = self._saved(connection, request_id, request_digest)
            if not row:
                row = self._create(connection, kind, result_id, actor, view, request_id, request_digest, include_synthetic)
                if row is None:
                    return {'packet_id': None, 'result_kind': kind, 'result_id': result_id,
                        'recording_status': 'support_unavailable', 'available': False, 'sources': [], 'result': None,
                        'bounds': dict(BOUNDS), 'quality': assessment(None, 0)[0]}
            return self._read(connection, row, view)

    def export_with_disposition(self, kind, result_id, actor: ActorContext, *, request_id, include_synthetic=False, guard=None, lock=None):
        """Export one packet and return ``{disposition, packet_id}`` with ``exported``, ``duplicate`` or ``support_unavailable`` (S30 QO1).

        Order: the forms, ``lock(connection)`` when given (the caller's lock only, first in the transaction, so it comes
        before every source lock; S30-GF2), the saved request of ``request_id`` (read before any result read, so an exact
        replay is ``duplicate`` after the result changed), the result (``_view``), the workspace lock, ``guard(connection)``
        when given, the saved request again (a concurrent first request), the availability, the membership and the limit.
        ``support_unavailable`` commits the retention cleanup and writes no packet. ``export`` keeps its own order.
        """
        result_id, request_digest = self._start(kind, result_id, actor, request_id, include_synthetic)
        with self.db.connect() as connection:
            if lock is not None:
                lock(connection)
            row = self._saved(connection, request_id, request_digest)
            if row:
                return {'disposition': 'duplicate', 'packet_id': str(row['id'])}
            view = self._view(connection, kind, result_id, actor, include_synthetic)
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'operational-review:{self.workspace_id}',))
            if guard is not None:
                guard(connection)
            row = self._saved(connection, request_id, request_digest)
            if row:
                return {'disposition': 'duplicate', 'packet_id': str(row['id'])}
            row = self._create(connection, kind, result_id, actor, view, request_id, request_digest, include_synthetic)
            return {'disposition': 'support_unavailable', 'packet_id': None} if row is None else {'disposition': 'exported', 'packet_id': str(row['id'])}

    def _read(self, connection, row, view):
        # Source locks acquired by the owning reader precede packet/record locks.
        # Re-read rows under those locks so a concurrent purge cannot leak a copy.
        connection.execute('SELECT id FROM operational_review_packets WHERE id=%s FOR UPDATE', (row['id'],))
        if not view['can_retain']:
            connection.execute('UPDATE operational_review_records SET body=NULL,purged=TRUE WHERE packet_id=%s', (row['id'],))
        records = connection.execute(_RECORDS, (row['id'],)).fetchall()
        pinned = manifest(row['manifest'])
        membership = pinned['membership']
        selected = len(membership) if isinstance(membership, list) else unreadable()
        latest = records[-1] if records else None
        attributions = [_attribution(r['attribution'], membership) for r in records]
        raw = latest['body'] if latest and view['available'] and not latest['purged'] else None
        body = _body(raw, membership) if raw is not None else None
        damaged = raw is not None and body is None
        quality, counts = assessment(body, selected)
        if damaged:
            quality.update(translation_assisted=unreadable(), marketer_usefulness=unreadable())
            counts = {label: unreadable() for label in counts}
        submitted = 0
        if latest:
            reviewed = attributions[-1].get('reviewed_item_ids')
            submitted = len(reviewed) if isinstance(reviewed, list) else unreadable()
        return {'packet_id': str(row['id']), 'rubric': 'operational-result-review-v1',
            'bounds': dict(BOUNDS),
            'result_kind': row['result_kind'], 'result_id': str(row['result_id']), **pinned,
            'exported_by': row['exported_by'], 'exported_at': _instant(row['exported_at']),
            'available': view['available'], 'sources': view['sources'],
            'recording_status': 'recorded' if body or damaged else 'pending' if view['available'] else 'support_unavailable',
            'result': view['result'] if view['available'] else None, 'review': unreadable() if damaged else body,
            'review_template': template(membership) if isinstance(membership, list) else unreadable(),
            'records': [{'record_id': str(r['id']), 'version': r['version'], 'attribution': a,
                'recorded_at': _instant(r['recorded_at']), 'purged': r['purged']} for r, a in zip(records, attributions, strict=True)],
            'pending_fields': {'translation': None, 'translator': None, 'reviewer': None, 'reviewed_at': None,
                'label': None, 'material_error': None, 'correction': None, 'marketer_usefulness': None},
            'quality': quality, 'label_counts': counts,
            'denominators': {'selected': selected, 'submitted': submitted,
                'countable': unreadable() if damaged else len(body['items']) if body else 0,
                'unavailable': 0 if view['available'] else selected}}

    def record(self, packet_id, review, actor: ActorContext, *, request_id, include_synthetic=False):
        """Append an explicitly attributed translation-assisted review under current policy.

        Supply actual reviewer time, translations and translator/method versions;
        no automatic human input or truth validation is supplied. New requests
        append corrections without rewriting earlier receipts. Retention loss
        purges all source-dependent copies on export/record/read; safe attribution
        and exact reviewed membership remain. External exports are operator-owned.
        A packet whose stored membership cannot be read raises ``operational_review_state_unreadable`` and writes nothing.
        """
        actor.require_workspace(self.workspace_id)
        require(actor.kind == 'human', 'human_action_required')
        require(type(include_synthetic) is bool, 'invalid_synthetic_selection')
        packet_id = identity(packet_id)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200 and '\x00' not in request_id, 'invalid_review_request')
        with self.db.connect() as connection:
            row = connection.execute(_PACKET + sql.SQL('WHERE id=%s AND workspace_id=%s'), (packet_id, self.workspace_id)).fetchone()
            require(row is not None, 'operational_review_not_found')
            require(not row['include_synthetic'] or include_synthetic, 'synthetic_evidence_excluded')
            view = self._view(connection, row['result_kind'], str(row['result_id']), actor, include_synthetic)
            current = self._read(connection, row, view)
            if not view['available']:
                return current
            membership = current['membership']
            require(isinstance(membership, list), STATE_UNREADABLE)
            attribution = validate(review, membership, actor)
            require(len(json.dumps(review, ensure_ascii=False, allow_nan=False).encode()) <= BOUNDS['review_byte_limit'], 'invalid_review_size')
            request_digest = digest(review)
            prior = connection.execute('SELECT request_digest FROM operational_review_records WHERE packet_id=%s AND request_id=%s', (packet_id, request_id)).fetchone()
            if prior:
                require(prior['request_digest'] == request_digest, 'review_record_request_conflict')
            else:
                require(len(current['records']) < BOUNDS['record_limit'], 'operational_review_record_limit')
                connection.execute('INSERT INTO operational_review_records(id,packet_id,version,request_id,request_digest,attribution,body) VALUES (%s,%s,%s,%s,%s,%s,%s)',
                    (uuid.uuid4(), packet_id, len(current['records']) + 1, request_id, request_digest, Jsonb(attribution), Jsonb(review)))
                current = self._read(connection, row, view)
            return current

    def _packet(self, connection, packet_id, include_synthetic):
        row = connection.execute(_PACKET + sql.SQL('WHERE id=%s AND workspace_id=%s'), (packet_id, self.workspace_id)).fetchone()
        require(row is not None, 'operational_review_not_found')
        require(not row['include_synthetic'] or include_synthetic, 'synthetic_evidence_excluded')
        return row

    def read(self, packet_id, actor: ActorContext, *, include_synthetic=False):
        """Recheck every original result input before reopening text or annotations."""
        actor.require_workspace(self.workspace_id)
        require(type(include_synthetic) is bool, 'invalid_synthetic_selection')
        packet_id = identity(packet_id)
        with self.db.connect() as connection:
            row = self._packet(connection, packet_id, include_synthetic)
            view = self._view(connection, row['result_kind'], str(row['result_id']), actor, include_synthetic)
            return self._read(connection, row, view)

    def preview(self, packet_id, actor: ActorContext):
        """Return ``{packet, owners}``: the ``read`` projection and the validity metadata of its inputs, in one transaction (S30 QO2).

        ``owners`` holds ``support`` and ``knowledge`` for an answer or a recommendation (a ``knowledge`` or ``support``
        entry with no input is ``{checked_at: transaction time, frontier: "none", expiries: []}``) and ``recent_x`` for a
        semantic alert. A packet exported with synthetic evidence is ``synthetic_evidence_excluded``. The source locks
        of the result readers come before the packet row lock, as in ``read``.
        """
        actor.require_workspace(self.workspace_id)
        packet_id = identity(packet_id)
        with self.db.connect() as connection:
            row = self._packet(connection, packet_id, False)
            view = self._view(connection, row['result_kind'], str(row['result_id']), actor, False)
            owners = self._owners(connection, row['result_kind'], view, actor)
            return {'packet': self._read(connection, row, view), 'owners': owners}

    def _owners(self, connection, kind, view, actor):
        if kind == 'semantic_alert':
            moment = self.semantic.recent.snapshot(connection)
            for observation_id in view['input_support_ids']:
                moment.capture(observation_id)
            return {'recent_x': moment.validity()}
        none = {'checked_at': connection.execute('SELECT now() AS now').fetchone()['now'], 'frontier': 'none', 'expiries': []}
        pairs = list(dict.fromkeys((s['observation_id'], s['derivation_id']) for s in view['sources']))
        interpretations = list(dict.fromkeys(i for m in view['dependencies'] for i in m['interpretation_ids']))
        owners = {'support': none, 'knowledge': none}
        if pairs:
            found = IngestedEvidence(self.db, self.workspace_id).validity(pairs, actor, include_synthetic=False, connection=connection)
            owners['support'] = {key: found[key] for key in ('checked_at', 'frontier', 'expiries')}
        if interpretations:
            found = self.queries.validity(interpretations, actor, include_synthetic=False, connection=connection)
            owners['knowledge'] = {key: found[key] for key in ('checked_at', 'frontier', 'expiries')}
        return owners

    def packet_page(self, actor: ActorContext, *, campaign_id=None, before=None, limit=20):
        """Return the packets of the workspace that were not exported with synthetic evidence, newest first by ``(exported_at, id)`` (S30 QO3).

        ``campaign_id`` keeps the packets whose stored ``manifest #>> '{result_context,campaign_id}'`` equals it (text).
        ``before`` is the packet ID of the last item of the previous page; ``None`` is returned when the same query does
        not list it. Keys: ``packets`` (each ``packet_id``, ``result_kind``, ``result_id``, ``campaign_id`` (null for an
        answer or an alert, the owner marker when damaged), ``exported_by``, ``exported_at``, ``membership_count``,
        ``record_count``), ``packet_count`` and ``more``. No write; JSON values are read in SQL.
        """
        actor.require_workspace(self.workspace_id)
        values = {'w': self.workspace_id, 'campaign': campaign_id, 'cursor': before, 'limit': limit + 1}
        keep = sql.SQL("p.workspace_id=%(w)s AND NOT p.include_synthetic AND (%(campaign)s::text IS NULL "
                       "OR p.manifest #>> '{result_context,campaign_id}' = %(campaign)s::text)")
        with self.db.connect() as connection:
            connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            if before is not None and connection.execute(sql.SQL('SELECT 1 FROM operational_review_packets p WHERE p.id=%(cursor)s::uuid AND ') + keep,
                                                         values).fetchone() is None:
                return None
            rows = connection.execute(sql.SQL(
                "SELECT p.id,p.result_kind,p.result_id,p.exported_by,") + readable_time('p', 'exported_at') + sql.SQL(" AS exported_at,"
                "jsonb_typeof(p.manifest #> '{result_context,campaign_id}') AS campaign_type,p.manifest #>> '{result_context,campaign_id}' AS campaign_id,"
                "CASE WHEN jsonb_typeof(p.manifest->'membership')='array' THEN jsonb_array_length(p.manifest->'membership') END AS membership_count,"
                "(SELECT count(*) FROM operational_review_records r WHERE r.packet_id=p.id) AS record_count "
                "FROM operational_review_packets p WHERE ") + keep + sql.SQL(" AND (%(cursor)s::uuid IS NULL OR (p.exported_at,p.id) < "
                "(SELECT c.exported_at,c.id FROM operational_review_packets c WHERE c.id=%(cursor)s::uuid)) "
                "ORDER BY p.exported_at DESC,p.id DESC LIMIT %(limit)s"), values).fetchall()
            count = connection.execute(sql.SQL('SELECT count(*) AS n FROM operational_review_packets p WHERE ') + keep, values).fetchone()['n']
        packets = [{'packet_id': str(r['id']), 'result_kind': r['result_kind'], 'result_id': str(r['result_id']),
                    'campaign_id': (r['campaign_id'] if r['campaign_type'] == 'string' else unreadable()) if r['result_kind'] == 'recommendation' else None,
                    'exported_by': r['exported_by'], 'exported_at': _instant(r['exported_at']),
                    'membership_count': r['membership_count'] if r['membership_count'] is not None else unreadable(),
                    'record_count': r['record_count']} for r in rows[:limit]]
        return {'packets': packets, 'packet_count': count, 'more': len(rows) > limit}

    def packet_counts(self, kind, result_ids, actor: ActorContext):
        """Count the packets of each result ID of one kind that were not exported with synthetic evidence; a result with none is absent."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            rows = connection.execute('SELECT result_id::text AS result_id,count(*) AS n FROM operational_review_packets WHERE workspace_id=%s '
                                      'AND result_kind=%s AND result_id=ANY(%s::uuid[]) AND NOT include_synthetic GROUP BY result_id',
                                      (self.workspace_id, kind, list(result_ids))).fetchall()
        return {row['result_id']: row['n'] for row in rows}

    def request_holder(self, request_id, *, connection):
        """Return ``{("packet", None)}`` when a packet of this workspace holds the owner request ID ``p1:packet:<request_id>``, else an empty set."""
        row = connection.execute('SELECT 1 FROM operational_review_packets WHERE workspace_id=%s AND request_id=%s',
                                 (self.workspace_id, PACKET_REQUEST + request_id)).fetchone()
        return frozenset({('packet', None)}) if row else frozenset()
