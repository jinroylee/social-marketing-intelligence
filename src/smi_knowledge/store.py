"""Knowledge-owned persistence with exact support and source-policy dependencies."""

from __future__ import annotations

import hashlib
import json
import uuid
from contextlib import nullcontext
from dataclasses import asdict
from pathlib import Path
from typing import Any, Literal

from psycopg.types.json import Jsonb

from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext, EvidenceSetReader
from smi_ingestion.support import IngestedEvidence, SupportReference

from .catalog import Catalog
from .extraction import METHOD_VERSION, extract, validate_support

SUPPORT_PAGE = 500  # The observations of one maintenance transaction.


class InterpretationFailure(EvidenceError):
    """A deterministic claim failure; source/ownership/database failures stay separate."""


def _references(document):
    return tuple(SupportReference(r['observation_id'], r['derivation_id'], tuple(r['assertion_ids']), tuple(r['metric_ids']))
                 for r in document)


class KnowledgeStore:
    """Persist immutable references and provisional caption interpretations."""

    method_version = METHOD_VERSION

    def __init__(self, db: Database, workspace_id: str = "local"):
        self.db = db
        self.workspace_id = workspace_id
        self.evidence = EvidenceSetReader(db, workspace_id)

    def migrate(self) -> None:
        """Install knowledge-owned tables after the ingestion schema exists."""
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name("schema.sql").read_text())

    def register_catalog(self, catalog: Catalog, actor: ActorContext) -> dict[str, Any]:
        """Register attributable human references; changed catalogs need a new ID."""
        actor.require_workspace(self.workspace_id, importing=True)
        validated = Catalog.from_document(catalog.document)
        if validated.digest != catalog.digest:
            raise EvidenceError("catalog_mutated")
        document = validated.document
        with self.db.connect() as connection:
            # Catalogs can share business IDs, so serialize reference registration per workspace.
            connection.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"knowledge-catalog:{self.workspace_id}",))
            existing = connection.execute(
                "SELECT digest FROM knowledge_catalogs WHERE workspace_id=%s AND catalog_id=%s",
                (self.workspace_id, document["catalog_id"]),
            ).fetchone()
            if existing:
                if existing["digest"] != catalog.digest:
                    raise EvidenceError("catalog_version_conflict")
                return {"status": "duplicate", "catalog_id": document["catalog_id"]}
            for group, table, key in (("brands", "knowledge_brands", "brand_id"),
                                      ("products", "knowledge_products", "product_id")):
                for entry in document[group]:
                    # Table/column names are fixed module constants, never catalog values.
                    row = connection.execute(
                        f"SELECT * FROM {table} WHERE workspace_id=%s AND {key}=%s",
                        (self.workspace_id, entry["id"]),
                    ).fetchone()
                    if row:
                        if row["preferred_name"] != entry["name"] or (group == "products" and row["brand_id"] != entry["brand_id"]):
                            raise EvidenceError("knowledge_reference_conflict")
                        continue
                    if group == "brands":
                        connection.execute(
                            "INSERT INTO knowledge_brands(workspace_id,brand_id,preferred_name,recorded_by) VALUES (%s,%s,%s,%s)",
                            (self.workspace_id, entry["id"], entry["name"], actor.actor_id),
                        )
                    else:
                        connection.execute(
                            "INSERT INTO knowledge_products(workspace_id,product_id,brand_id,preferred_name,recorded_by) VALUES (%s,%s,%s,%s,%s)",
                            (self.workspace_id, entry["id"], entry["brand_id"], entry["name"], actor.actor_id),
                        )
            connection.execute(
                "INSERT INTO knowledge_catalogs(workspace_id,catalog_id,digest,document,recorded_by) VALUES (%s,%s,%s,%s,%s)",
                (self.workspace_id, document["catalog_id"], catalog.digest, Jsonb(document), actor.actor_id),
            )
        return {"status": "registered", "catalog_id": document["catalog_id"], "digest": catalog.digest}

    def catalog(self, catalog_id: str, actor: ActorContext) -> Catalog:
        """Read the exact registered interpretation configuration in the actor's workspace."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT document FROM knowledge_catalogs WHERE workspace_id=%s AND catalog_id=%s",
                (self.workspace_id, catalog_id),
            ).fetchone()
        if row is None:
            raise EvidenceError("knowledge_catalog_not_found")
        return Catalog.from_document(row["document"])

    def catalog_context(self, catalog_id: str, actor: ActorContext, *, connection=None) -> dict[str, Any]:
        """Read one exact human catalog with registration attribution for composition.

        Names and product/brand associations are human configuration, not source
        verification. A caller transaction can share the read with pinned support.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute("SELECT catalog_id,digest,document,recorded_by,recorded_at FROM knowledge_catalogs "
                                     "WHERE workspace_id=%s AND catalog_id=%s", (self.workspace_id, catalog_id)).fetchone()
            if row is None:
                raise EvidenceError("knowledge_catalog_not_found")
            return {**row, "recorded_at": row["recorded_at"].isoformat()}

    def list_catalogs(self, actor: ActorContext, *, connection=None) -> list[dict[str, Any]]:
        """List workspace catalogs; a caller transaction pins the registration frontier."""
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            connection.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"knowledge-catalog:{self.workspace_id}",))
            rows = connection.execute("SELECT catalog_id,digest,recorded_by,recorded_at FROM knowledge_catalogs "
                                      "WHERE workspace_id=%s ORDER BY recorded_at,catalog_id", (self.workspace_id,)).fetchall()
        return [{**row, "recorded_at": row["recorded_at"].isoformat()} for row in rows]

    def prepare_support(self, support: tuple[SupportReference, ...], catalog_ids: tuple[str, ...], actor: ActorContext, *,
                        request_id: str, connection=None, include_synthetic: bool = False) -> dict[str, Any]:
        """Interpret exact ingested support atomically, without creating a frozen dataset.

        Workspace/catalog/method/request identity pins ordered support and synthetic
        mode. Equal retries reopen the original IDs, including purged tombstones;
        changed support conflicts. Only explicit new requests perform new work.
        The caller connection retains policy locks and can fence a task checkpoint.
        """
        actor.require_workspace(self.workspace_id)
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 200:
            raise EvidenceError('invalid_preparation_request_id')
        if (not isinstance(catalog_ids, tuple) or any(not isinstance(i, str) or not i for i in catalog_ids)
                or len(set(catalog_ids)) != len(catalog_ids)):
            raise EvidenceError('invalid_catalog_selection')
        if type(include_synthetic) is not bool:
            raise EvidenceError('invalid_synthetic_visibility')
        if not isinstance(support, tuple) or not 1 <= len(support) <= 100 or len({r.observation_id for r in support}) != len(support):
            raise EvidenceError('invalid_support_selection')
        document = json.loads(json.dumps([asdict(r) for r in support]))
        producer = {'actor_id': actor.actor_id, 'kind': actor.kind}
        digest = hashlib.sha256(json.dumps([document, sorted(catalog_ids), include_synthetic, producer], sort_keys=True).encode()).hexdigest()
        runs, claim_ids = [], list[str]()
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            # Keep an idle non-autocommit caller's transaction outside the batch savepoint.
            connection.execute('SELECT 1')
            # One savepoint covers every catalog, including work preceding a failed claim.
            with connection.transaction():
                members = None
                if not catalog_ids:
                    IngestedEvidence(self.db, self.workspace_id).read(
                        support, actor, purpose='process', include_synthetic=include_synthetic, connection=connection)
                for catalog_id in sorted(catalog_ids):
                    key = f'knowledge-support:{self.workspace_id}:{catalog_id}:{METHOD_VERSION}:{request_id}'
                    connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (key,))
                for catalog_id in sorted(catalog_ids):
                    catalog = self.catalog_context(catalog_id, actor, connection=connection)
                    rules = Catalog.from_document(catalog['document'])
                    existing = connection.execute(
                        'SELECT id,coverage,support FROM knowledge_runs WHERE workspace_id=%s AND dataset_id IS NULL '
                        'AND catalog_id=%s AND method_version=%s AND request_id=%s',
                        (self.workspace_id, catalog_id, METHOD_VERSION, request_id)).fetchone()
                    if existing:
                        if existing['support'] != document or existing['coverage']['support_digest'] != digest:
                            raise EvidenceError('knowledge_preparation_request_conflict')
                        run_id, coverage = str(existing['id']), existing['coverage']
                    else:
                        if members is None:
                            members = IngestedEvidence(self.db, self.workspace_id).read(
                                support, actor, purpose='process', include_synthetic=include_synthetic, connection=connection)
                        if any(m['availability'] != 'available' or m['support_status'] != 'current' for m in members):
                            raise EvidenceError('knowledge_support_changed')
                        coverage = {'members': len(support), 'processed': 0, 'missing_caption': 0, 'zero_matches': 0,
                                    'not_retained': 0, 'interpretations': 0, 'support_digest': digest,
                                    'include_synthetic': include_synthetic, 'producer': producer}
                        prepared: list[tuple] = []
                        for member in members:
                            if not member['policy']['can_retain']:
                                coverage['not_retained'] += 1
                                continue
                            captions = [a for a in member['assertions'] if a['field'] == 'caption' and a['state'] == 'observed']
                            if not captions:
                                coverage['missing_caption'] += 1
                                continue
                            count = 0
                            for caption in captions:
                                if not isinstance(caption['value'], str):
                                    raise InterpretationFailure('invalid_interpretation_caption')
                                try:
                                    claims = extract(caption['value'], rules)
                                    for claim in claims:
                                        validate_support(claim, caption['value'])
                                except EvidenceError as error:
                                    if error.code not in {'invalid_interpretation_support', 'invalid_interpretation_value'}:
                                        raise
                                    raise InterpretationFailure(error.code) from error
                                prepared.extend((member, caption, claim) for claim in claims)
                                count += len(claims)
                            coverage['processed'] += 1
                            coverage['zero_matches'] += int(count == 0)
                        coverage['interpretations'] = len(prepared)
                        if len(claim_ids) + len(prepared) > 1000:
                            raise InterpretationFailure('interpretation_selection_limit')
                        run_id = str(uuid.uuid4())
                        connection.execute(
                            'INSERT INTO knowledge_runs(id,workspace_id,support,catalog_id,method_version,request_id,recorded_by,coverage) '
                            'VALUES (%s,%s,%s,%s,%s,%s,%s,%s)',
                            (run_id, self.workspace_id, Jsonb(document), catalog_id, METHOD_VERSION, request_id, actor.actor_id, Jsonb(coverage)))
                        for member, caption, claim in prepared:
                            connection.execute(
                                'INSERT INTO knowledge_assertions(id,run_id,subject_id,source_assertion_id,observation_id,'
                                'predicate,value,basis,span_start,span_end,excerpt) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                                (str(uuid.uuid4()), run_id, caption['subject_id'], caption['assertion_id'], member['observation_id'],
                                 claim.predicate, Jsonb(claim.value), 'derived', claim.start, claim.end, claim.excerpt))
                    metadata = self.preparation_metadata(run_id, actor, connection=connection)
                    claim_ids.extend(metadata['interpretation_ids'])
                    if len(claim_ids) > 1000:
                        raise InterpretationFailure('interpretation_selection_limit')
                    if metadata['interpretation_ids']:
                        self.read_interpretations(tuple(metadata['interpretation_ids']), actor, purpose='process',
                                                  include_synthetic=include_synthetic, connection=connection)
                    runs.append({'run_id': run_id, 'catalog_id': catalog_id, 'digest': catalog['digest'], 'coverage': coverage})
        counts = {name: sum(r['coverage'][name] for r in runs)
                  for name in ('processed', 'missing_caption', 'zero_matches', 'not_retained', 'interpretations')}
        return {'status': 'prepared' if catalog_ids else 'no_catalogs', 'method_version': METHOD_VERSION,
                'run_ids': [r['run_id'] for r in runs], 'interpretation_ids': claim_ids,
                'coverage': {'members': len(support), 'catalogs': runs, **counts}}

    def preparation_metadata(self, run_id: str, actor: ActorContext, *, connection=None) -> dict[str, Any]:
        """Read source-free original run/claim lineage, even after policy withdrawal."""
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            run = connection.execute('SELECT r.*,c.digest AS catalog_digest FROM knowledge_runs r JOIN knowledge_catalogs c '
                                     'ON c.workspace_id=r.workspace_id AND c.catalog_id=r.catalog_id WHERE r.id=%s AND r.workspace_id=%s',
                                     (run_id, self.workspace_id)).fetchone()
            if run is None:
                raise EvidenceError('knowledge_run_not_found')
            claims = connection.execute('SELECT id FROM knowledge_assertions WHERE run_id=%s '
                                        'ORDER BY observation_id,source_assertion_id,span_start,span_end,predicate,id', (run_id,)).fetchall()
        return {'run_id': str(run['id']), 'dataset_id': run['dataset_id'], 'support': run['support'],
                'catalog_id': run['catalog_id'], 'catalog_digest': run['catalog_digest'],
                'method_version': run['method_version'], 'request_id': run['request_id'],
                'recorded_by': run['recorded_by'], 'interpretation_ids': [str(c['id']) for c in claims]}

    def reconcile(self, dataset_id: str, actor: ActorContext, *, include_synthetic: bool = False, limit: int | None = None) -> int:
        """Purge retained interpretation values/excerpts whose support no longer permits retention.

        ``limit`` purges at most that many interpretations (in assertion ID order);
        without it every eligible interpretation of the dataset is purged.
        """
        actor.require_workspace(self.workspace_id)
        if limit is not None and (type(limit) is not int or limit < 1):
            raise EvidenceError('invalid_maintenance_limit')
        with self.db.connect() as connection:
            statuses = self.evidence.statuses(dataset_id, actor, include_synthetic=include_synthetic, connection=connection)
            withdrawn = [obs for obs, state in statuses.items() if not state["can_retain"]]
            return self._purge_withdrawn(connection, withdrawn, limit=limit)

    def reconcile_support_runs(self, actor: ActorContext, *, include_synthetic: bool = False, limit: int | None = None) -> int:
        """Purge the interpretation copies of task-built runs whose source no longer permits retention; return their number.

        A task-built run has no dataset. The call reads the copies in pages of at most ``SUPPORT_PAGE`` observations in ID
        order, each page in its own transaction, until ``limit`` copies are purged or no page is left. A synthetic source
        without ``include_synthetic``, a source that the workspace does not have and a policy that is not readable purge
        nothing. The run, its support and each publication membership stay. A purged copy never returns.
        """
        actor.require_workspace(self.workspace_id)
        if limit is not None and (type(limit) is not int or limit < 1):
            raise EvidenceError('invalid_maintenance_limit')
        if type(include_synthetic) is not bool:
            raise EvidenceError('invalid_synthetic_visibility')
        evidence = IngestedEvidence(self.db, self.workspace_id)
        purged, after = 0, uuid.UUID(int=0)
        while limit is None or purged < limit:
            with self.db.connect() as connection:
                rows = connection.execute(
                    "SELECT a.observation_id,array_agg(DISTINCT s.item->>'derivation_id') AS derivation_ids FROM knowledge_assertions a "
                    'JOIN knowledge_runs r ON r.id=a.run_id LEFT JOIN LATERAL jsonb_array_elements(r.support) AS s(item) '
                    "ON s.item->>'observation_id'=a.observation_id::text WHERE r.workspace_id=%s AND r.dataset_id IS NULL "
                    "AND a.support_state<>'withdrawn' AND a.observation_id>%s GROUP BY a.observation_id ORDER BY a.observation_id LIMIT %s",
                    (self.workspace_id, after, SUPPORT_PAGE)).fetchall()
                known = evidence.known_pairs([(str(row['observation_id']), derivation) for row in rows for derivation in row['derivation_ids']],
                                             actor, include_synthetic=include_synthetic, connection=connection)
                if known:
                    members = evidence.validity(tuple(dict(known).items()), actor, include_synthetic=include_synthetic,
                                                connection=connection)['members']
                    lost = [identity for identity, member in members.items() if member['readable'] and not member['can_retain']]
                    purged += self._purge_withdrawn(connection, lost, limit=None if limit is None else limit - purged)
            if len(rows) < SUPPORT_PAGE:
                break
            after = rows[-1]['observation_id']
        return purged

    def _purge_withdrawn(self, connection, observation_ids, *, limit=None):
        if not observation_ids:
            return 0
        # Disjoint public claim selections still share the same source copies.
        # Lock all affected copies in one order before purging any of them. A copy that is already purged gets no lock:
        # concurrent readers can share it.
        selected = connection.execute(
            'SELECT a.id FROM knowledge_assertions a JOIN knowledge_runs r ON r.id=a.run_id '
            "WHERE r.workspace_id=%s AND a.observation_id=ANY(%s::uuid[]) AND a.support_state<>'withdrawn' "
            'ORDER BY a.id FOR UPDATE OF a',
            (self.workspace_id, sorted(observation_ids))).fetchall()
        if limit is None:
            result = connection.execute(
                "UPDATE knowledge_assertions a SET value=NULL,excerpt=NULL,support_state='withdrawn' "
                "FROM knowledge_runs r WHERE r.id=a.run_id AND r.workspace_id=%s "
                "AND a.observation_id=ANY(%s::uuid[]) AND a.support_state<>'withdrawn'",
                (self.workspace_id, sorted(observation_ids)))
            return result.rowcount
        result = connection.execute(
            "UPDATE knowledge_assertions SET value=NULL,excerpt=NULL,support_state='withdrawn' WHERE id IN ("
            "SELECT id FROM knowledge_assertions WHERE id=ANY(%s::uuid[]) AND support_state<>'withdrawn' ORDER BY id LIMIT %s)",
            ([row['id'] for row in selected], limit))
        return result.rowcount

    def prepare(
        self, dataset_id: str, catalog_id: str, actor: ActorContext, *, include_synthetic: bool = False,
        request_id: str = "initial",
    ) -> dict[str, Any]:
        """Prepare one immutable request; use a new request ID for an explicit refresh."""
        actor.require_workspace(self.workspace_id)
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 200:
            raise EvidenceError("invalid_preparation_request_id")
        catalog = self.catalog(catalog_id, actor)
        source = self.evidence.read(dataset_id, actor, purpose="process", include_synthetic=include_synthetic)
        self.reconcile(dataset_id, actor, include_synthetic=include_synthetic)
        prepared = []
        coverage = {"dataset_digest": source["digest"], "members": source["coverage"]["total_members"],
                    "processed": 0, "unavailable": 0, "not_retained": 0, "superseded": 0}
        for member in source["members"]:
            if member["availability"] != "available":
                coverage["unavailable"] += 1
                continue
            if not member["policy"]["can_retain"]:
                coverage["not_retained"] += 1
                continue
            if member["support_status"] != "current":
                coverage["superseded"] += 1
                continue
            caption = next((a for a in member["assertions"] if a["field"] == "caption" and a["state"] == "observed"), None)
            if caption is None:
                coverage["unavailable"] += 1
                continue
            claims = extract(caption["value"], catalog)
            for claim in claims:
                validate_support(claim, caption["value"])
            prepared.append((member, caption, claims))
            coverage["processed"] += 1
        with self.db.connect() as connection:
            key = f"knowledge:{self.workspace_id}:{dataset_id}:{catalog_id}:{METHOD_VERSION}:{request_id}"
            connection.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (key,))
            existing = connection.execute(
                "SELECT id FROM knowledge_runs WHERE workspace_id=%s AND dataset_id=%s AND catalog_id=%s "
                "AND method_version=%s AND request_id=%s",
                (self.workspace_id, dataset_id, catalog_id, METHOD_VERSION, request_id),
            ).fetchone()
            if existing:
                return {"status": "duplicate", "run_id": str(existing["id"]), "request_id": request_id}
            statuses = self.evidence.statuses(dataset_id, actor, include_synthetic=include_synthetic, connection=connection)
            for member, _, _ in prepared:
                state = statuses[member["observation_id"]]
                if not (state["can_process"] and state["can_retain"] and state["current"]):
                    raise EvidenceError("knowledge_support_changed")
            run_id = str(uuid.uuid4())
            connection.execute(
                "INSERT INTO knowledge_runs(id,workspace_id,dataset_id,catalog_id,method_version,request_id,recorded_by,coverage) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (run_id, self.workspace_id, dataset_id, catalog_id, METHOD_VERSION, request_id, actor.actor_id, Jsonb(coverage)),
            )
            for member, caption, claims in prepared:
                for claim in claims:
                    connection.execute(
                        "INSERT INTO knowledge_assertions(id,run_id,subject_id,source_assertion_id,observation_id,"
                        "predicate,value,basis,span_start,span_end,excerpt) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        (str(uuid.uuid4()), run_id, caption["subject_id"], caption["assertion_id"], member["observation_id"],
                         claim.predicate, Jsonb(claim.value), "derived", claim.start, claim.end, claim.excerpt),
                    )
        return {"status": "prepared", "run_id": run_id, "method_version": METHOD_VERSION, "request_id": request_id,
                "interpretations": sum(len(claims) for _, _, claims in prepared), "coverage": coverage}

    def read(
        self, run_id: str, actor: ActorContext, *, purpose: Literal["display", "process"] = "display",
        include_synthetic: bool = False,
    ) -> dict[str, Any]:
        """Read supported interpretations or tombstones after policy cleanup; never substitute support."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            run = connection.execute("SELECT * FROM knowledge_runs WHERE id=%s AND workspace_id=%s",
                                     (run_id, self.workspace_id)).fetchone()
        if run is None:
            raise EvidenceError("knowledge_run_not_found")
        if run['dataset_id'] is None:
            with self.db.connect() as connection:
                source = IngestedEvidence(self.db, self.workspace_id).read(
                    _references(run['support']), actor, purpose=purpose, include_synthetic=include_synthetic, connection=connection)
                metadata = self.preparation_metadata(run_id, actor, connection=connection)
                claims = self.read_interpretations(tuple(metadata['interpretation_ids']), actor, purpose=purpose,
                                                  include_synthetic=include_synthetic, connection=connection)
            return {'run_id': run_id, 'dataset_id': None, 'catalog_id': run['catalog_id'],
                    'method_version': run['method_version'], 'request_id': run['request_id'], 'recorded_by': run['recorded_by'],
                    'recorded_at': run['recorded_at'].isoformat(), 'preparation_coverage': run['coverage'],
                    'current_coverage': {'total_members': len(source),
                                         'unavailable': sum(m['availability'] != 'available' for m in source)},
                    'interpretations': claims}
        self.reconcile(run["dataset_id"], actor, include_synthetic=include_synthetic)
        dataset = self.evidence.read(run["dataset_id"], actor, purpose=purpose, include_synthetic=include_synthetic)
        members = {m["observation_id"]: m for m in dataset["members"]}
        with self.db.connect() as connection:
            rows = connection.execute("SELECT * FROM knowledge_assertions WHERE run_id=%s ORDER BY observation_id,span_start,predicate,id",
                                      (run_id,)).fetchall()
        output = []
        for row in rows:
            member = members[str(row["observation_id"])]
            item: dict[str, Any] = {"id": str(row["id"]), "subject_id": str(row["subject_id"]),
                                    "source_assertion_id": str(row["source_assertion_id"]), "observation_id": str(row["observation_id"])}
            if row["support_state"] == "withdrawn" or member["availability"] != "available":
                item.update(state="unavailable", reason="source_support_withdrawn_or_denied")
            elif member["support_status"] != "current":
                item.update(state="review_required", reason="source_support_superseded")
            else:
                item.update(state="supported", predicate=row["predicate"], value=row["value"], basis=row["basis"],
                            span={"start": row["span_start"], "end": row["span_end"], "text": row["excerpt"]},
                            review_status=row["review_status"], source_reference=member["source_reference"],
                            captured_at=member["captured_at"],
                            published_at=next((a["value"] for a in member["assertions"] if a["field"] == "published_at" and a["state"] == "observed"), None),
                            recorded_at=row["recorded_at"].isoformat())
            output.append(item)
        return {"run_id": run_id, "dataset_id": run["dataset_id"], "catalog_id": run["catalog_id"],
                "method_version": run["method_version"], "request_id": run["request_id"], "recorded_by": run["recorded_by"],
                "recorded_at": run["recorded_at"].isoformat(), "preparation_coverage": run["coverage"],
                "current_coverage": dataset["coverage"], "interpretations": output}

    def read_interpretations(
        self, interpretation_ids: tuple[str, ...], actor: ActorContext, *,
        purpose: Literal["display", "process"] = "display", include_synthetic: bool = False, connection=None,
    ) -> list[dict[str, Any]]:
        """Read exact interpretation identities and reconcile their original dependencies.

        A caller-owned transaction holds support and assertion locks through a
        dependent publication commit. No interpretation values are copied there.
        """
        actor.require_workspace(self.workspace_id)
        if purpose not in {"display", "process"}:
            raise EvidenceError("invalid_evidence_purpose")
        if len(interpretation_ids) > 1000 or len(set(interpretation_ids)) != len(interpretation_ids):
            raise EvidenceError("invalid_interpretation_selection")
        if not interpretation_ids:
            return []
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            selection = ("SELECT a.*,r.dataset_id,r.support,r.catalog_id,r.method_version,r.recorded_by,r.request_id "
                         "FROM knowledge_assertions a JOIN knowledge_runs r ON r.id=a.run_id "
                         "WHERE r.workspace_id=%s AND a.id=ANY(%s::uuid[]) ORDER BY a.id")
            rows = connection.execute(selection, (self.workspace_id, list(interpretation_ids))).fetchall()
            if len(rows) != len(interpretation_ids):
                raise EvidenceError("knowledge_interpretation_not_found")
            sources, statuses = {}, {}
            for run_id, run in {str(r['run_id']): r for r in rows}.items():
                selected_observations = {str(r['observation_id']) for r in rows if str(r['run_id']) == run_id}
                if run['dataset_id'] is not None:
                    support = self.evidence.support_references(run['dataset_id'], selected_observations, actor, connection=connection)
                else:
                    support = tuple(r for r in _references(run['support']) if r.observation_id in selected_observations)
                members = IngestedEvidence(self.db, self.workspace_id).read(
                    support, actor, purpose=purpose, include_synthetic=include_synthetic, connection=connection)
                statuses[run_id] = {m['observation_id']: {**m['policy'], 'current': m['support_status'] == 'current'} for m in members}
                sources[run_id] = {m['observation_id']: m for m in members}
            withdrawn = {str(r['observation_id']) for r in rows
                         if not statuses[str(r['run_id'])][str(r['observation_id'])]['can_retain']}
            self._purge_withdrawn(connection, withdrawn)
            # Source locks precede copy locks, matching preparation/publication.
            # Refresh values after locking so a concurrent tombstone stays final.
            # Readers share the rows: they never wait for each other, and a purge waits for them.
            rows = connection.execute(selection + ' FOR SHARE OF a', (self.workspace_id, list(interpretation_ids))).fetchall()
            output = {}
            for row in rows:
                observation_id = str(row["observation_id"])
                state = statuses[str(row['run_id'])][observation_id]
                member = sources[str(row['run_id'])][observation_id]
                item = {"id": str(row["id"]), "subject_id": str(row["subject_id"]), "run_id": str(row["run_id"]),
                        "source_assertion_id": str(row["source_assertion_id"]), "observation_id": observation_id,
                        "catalog_id": row["catalog_id"], "method_version": row["method_version"],
                        "recorded_by": row["recorded_by"], "recorded_at": row["recorded_at"].isoformat()}
                if not state["can_retain"] or row["support_state"] == "withdrawn" or member["availability"] != "available":
                    item.update(state="unavailable", reason="source_support_withdrawn_or_denied")
                elif not state["current"]:
                    item.update(state="review_required", reason="source_support_superseded")
                else:
                    item.update(state="supported", predicate=row["predicate"], value=row["value"], basis=row["basis"],
                                span={"start": row["span_start"], "end": row["span_end"], "text": row["excerpt"]},
                                review_status=row["review_status"], source_reference=member["source_reference"],
                                captured_at=member["captured_at"],
                                published_at=next((a["value"] for a in member["assertions"] if a["field"] == "published_at" and a["state"] == "observed"), None))
                output[item["id"]] = item
        return [output[identity] for identity in interpretation_ids]

    def retrieval_candidates(self, candidates, scope, actor, *, purpose, include_synthetic, reference_time, connection):
        """Inspect exact publication-selected claims and source features in one batch.

        Source permission/derivation locks precede interpretation locks. Return no
        claim values: targets qualify only through selected supported assertions.
        The caller charges one inspection for each nominated support bundle.
        """
        from smi_ingestion.retrieval import LiteralCandidates
        from smi_ingestion.retrieval.terms import contains

        actor.require_workspace(self.workspace_id)
        references = tuple(SupportReference(c['observation_id'], c['derivation_id'], tuple(c['assertion_ids']), tuple(c['metric_ids'])) for c in candidates)
        features = LiteralCandidates(self.db, self.workspace_id).inspect(references, actor, logical_terms=scope.logical_terms,
            literal=scope.text, purpose=purpose, include_synthetic=include_synthetic, captured_from=scope.captured_from,
            captured_to=scope.captured_to, publication_from=scope.publication_from, publication_to=scope.publication_to,
            matching_profile=scope.matching_profile, reference_time=reference_time, connection=connection)
        withdrawn = {c['observation_id'] for c, f in zip(candidates, features) if not f['retain']}
        self._purge_withdrawn(connection, withdrawn)
        restrictions = [{'position': i, 'publication_id': c['publication_id'], 'observation_id': c['observation_id'], 'assertion_ids': c['assertion_ids']} for i, c in enumerate(candidates) if features[i]['eligible']]
        rows = connection.execute('WITH requested AS (SELECT * FROM jsonb_to_recordset(%s) AS x(position int,publication_id uuid,observation_id uuid,assertion_ids uuid[])) '
            'SELECT x.position,a.*,r.catalog_id,r.method_version FROM requested x '
            'JOIN knowledge_publication_interpretations p ON p.publication_id=x.publication_id '
            'JOIN knowledge_assertions a ON a.id=p.interpretation_id AND a.observation_id=x.observation_id AND a.source_assertion_id=ANY(x.assertion_ids) '
            'JOIN knowledge_runs r ON r.id=a.run_id AND r.workspace_id=%s ORDER BY a.id FOR UPDATE OF a',
            (Jsonb(restrictions), self.workspace_id)).fetchall()
        for feature in features:
            feature.update(target_hit=False, interpretation_ids=[])
        for row in rows:
            feature = features[row['position']]
            if (not feature['eligible'] or row['support_state'] != 'active' or row['source_assertion_id'].__str__() not in feature['observed_assertion_ids']):
                continue
            feature['interpretation_ids'].append(str(row['id']))
            value = row['value']
            if value is None:
                continue
            targets = {(row['catalog_id'], kind, value[key]) for kind, key in (('brand', 'brand_id'), ('product', 'product_id'), ('topic', 'topic_id')) if key in value}
            feature['target_hit'] |= bool(targets.intersection(scope.derived_targets))
            feature['literal_hit'] |= bool(scope.text) and contains(value, scope.text)
        return features

    def review_packet(self, run_id: str, actor: ActorContext, *, include_synthetic: bool = False) -> dict[str, Any]:
        """Generate a policy-checked review packet; translations and human labels begin pending."""
        result = self.read(run_id, actor, include_synthetic=include_synthetic)
        if result['dataset_id'] is None:
            run = self.preparation_metadata(run_id, actor)
            source = {'dataset_id': None, 'digest': result['preparation_coverage']['support_digest'],
                      'members': IngestedEvidence(self.db, self.workspace_id).read(
                          _references(run['support']), actor, include_synthetic=include_synthetic)}
        else:
            source = self.evidence.read(result["dataset_id"], actor, include_synthetic=include_synthetic)
        items = []
        for member in source["members"]:
            supported = [a for a in result["interpretations"] if a["observation_id"] == member["observation_id"] and a["state"] == "supported"]
            if member["availability"] != "available" or not member["policy"]["can_retain"]:
                items.append({"observation_id": member["observation_id"], "state": "unavailable"})
                continue
            caption = next((a for a in member["assertions"] if a["field"] == "caption" and a["state"] == "observed"), None)
            if caption is None:
                continue
            items.append({"observation_id": member["observation_id"], "source_reference": member["source_reference"],
                          "source_assertion_id": caption["assertion_id"], "original_caption": caption["value"],
                          "support_status": member["support_status"],
                          "proposed_interpretations": supported, "translation": None, "translator_method": None,
                          "review": {"label": None, "material": None, "reviewer": None, "ambiguity": None}})
        return {"rubric": "caption-support-review-v1", "method_version": result["method_version"],
                "dataset_id": source["dataset_id"], "digest": source["digest"],
                "review_status": "pending_translation_assisted_review", "reference_provenance": "provisional_development_set",
                "labels": ["supported", "unsupported", "ambiguous", "not_assessable"], "items": items,
                "synthetic_challenges": [
                    {"caption": "ヒーロークッションは使っていません。", "case": "negation", "expected_limit": "Mention does not imply use or endorsement."},
                    {"caption": "ヒーロークッションとブラッククッションを比較。", "case": "comparison", "expected_limit": "Two mentions do not identify a winner."},
                    {"caption": "ヒーロークッションかもしれない。", "case": "uncertainty", "expected_limit": "Literal matching cannot resolve uncertain product identity."},
                ]}
