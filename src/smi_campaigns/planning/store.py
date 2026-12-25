"""Human planning revisions with pinned campaign context and dependent note cleanup."""

import hashlib
import json
import uuid
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext, EvidenceSetReader
from smi_ingestion.stored_json import DAMAGED, cut_deep, marked_loads, readable_time
from smi_knowledge import KnowledgeStore

from .. import reads as campaign_reads
from ..contracts import require, text
from ..reads import learning_brief
from ..store import CampaignStore
from .contracts import DecisionNote, MeasurementPlan

PLANNING_STATE_UNREADABLE = "planning_state_unreadable"
# The P1 owner request IDs (S30 "Owner request ID"); `request_holder` reads them.
PLAN_REQUEST = "p1:plan:"
NOTE_REQUEST = "p1:note:"
CONTEXT_SHORTLISTS = 50
# The refusals of `KnowledgeStore.catalog` for a catalog that is gone or that `Catalog.from_document` does not accept, without the
# `invalid_catalog*` codes of the same function.
CATALOG_REFUSALS = frozenset({"knowledge_catalog_not_found", "unsupported_catalog_version", "duplicate_catalog_reference", "catalog_brand_not_found",
                              "invalid_product_specificity"})
PLAN_TEXT_FIELDS = ("objective", "outcome_definition", "intended_source", "source_owner", "listing", "currency", "period", "baseline",
                    "matching_approach", "attribution_assumptions")
REQUIRED_PLAN_FIELDS = ("objective", "outcome_definition")
PLAN_LIST_FIELDS = ("product_ids", "gaps")
# The 12 plan fields in the order of `MeasurementPlan`.
PLAN_FIELDS = ("objective", "outcome_definition", "product_ids", "gaps", "intended_source", "source_owner", "listing", "currency", "period",
               "baseline", "matching_approach", "attribution_assumptions")


def plan_fields(raw):
    """The 12 plan fields of one stored plan ``document`` by the S30 document reader (G19).

    A column that does not decode or is not an object gives ``DAMAGED`` for each field. Else each field is read alone:
    a text field is a string (or null when optional), a list field is a list of strings; another value is ``DAMAGED``.
    Other keys are not read.
    """
    document = marked_loads(cut_deep(raw)) if raw is not None else DAMAGED
    if not isinstance(document, dict):
        return dict.fromkeys(PLAN_FIELDS, DAMAGED)
    fields = {}
    for name in PLAN_FIELDS:
        value = document.get(name, DAMAGED)
        if name in PLAN_LIST_FIELDS:
            readable = isinstance(value, list) and all(isinstance(item, str) for item in value)
        else:
            readable = isinstance(value, str) or (value is None and name not in REQUIRED_PLAN_FIELDS)
        fields[name] = value if readable else DAMAGED
    return fields


def _known(read):
    """The shortlist read of ``_shortlist_read``; its owner refusal is raised here."""
    if isinstance(read, Exception):
        raise read
    return read


def _instant(value):
    """The ISO text of a stored time; a time that SQL gave as null (``readable_time``) is ``DAMAGED``."""
    return value.isoformat() if value is not None else DAMAGED


def _canonical(value):
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def hashed(document):
    return hashlib.sha256(json.dumps(document, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


class CampaignPlanning:
    """Persist proposed plans and immutable human notes, never commercial outcomes."""

    def __init__(self, db: Database, workspace_id: str = "local"):
        self.db = db
        self.workspace_id = workspace_id
        self.campaigns = CampaignStore(db, workspace_id)
        self.evidence = EvidenceSetReader(db, workspace_id)
        self.knowledge = KnowledgeStore(db, workspace_id)

    def migrate(self):
        """Install planning records after campaign tables exist."""
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name("schema.sql").read_text())

    def _write_context(self, actor, expected_version, request_id):
        actor.require_workspace(self.workspace_id)
        require(actor.kind == "human", "human_action_required")
        require(type(expected_version) is int and expected_version >= 0, "invalid_planning_version")
        require(text(request_id) and len(request_id) <= 200, "invalid_planning_request_id")

    def _campaign(self, connection, campaign_id, *, lock=False):
        row = connection.execute("SELECT id,brief_version FROM campaigns WHERE id=%s AND workspace_id=%s" + (" FOR UPDATE" if lock else ""),
                                 (campaign_id, self.workspace_id)).fetchone()
        require(row is not None, "campaign_not_found")
        return row

    @staticmethod
    def _head(connection, table, campaign_id):
        # Table names come only from fixed method constants, never submitted fields.
        return connection.execute(f"SELECT coalesce(max(version),0) AS version FROM {table} WHERE campaign_id=%s", (campaign_id,)).fetchone()["version"]

    def save_plan(self, campaign_id, brief_id, shortlist_id, plan: MeasurementPlan, actor: ActorContext, *, expected_version: int, request_id: str,
                  guard=None):
        """Append proposed intent for an exact current brief/relevant shortlist.

        Order (S30 PO1): the campaign lock, ``guard(connection)`` when given, the saved request (an exact replay is
        ``duplicate`` before any current-state check), the shortlist reference, the head, the brief, then the stored
        brief and catalog (PO2: ``planning_state_unreadable`` when they cannot be read) and the products.
        """
        self._write_context(actor, expected_version, request_id)
        document = plan.document()
        hashed_request = hashed({"brief_id": brief_id, "shortlist_id": shortlist_id, "plan": document, "expected_version": expected_version})
        with self.db.connect() as connection:
            campaign = self._campaign(connection, campaign_id, lock=True)
            if guard is not None:
                guard(connection)
            prior = self._prior(connection, "measurement_plan_revisions", campaign_id, request_id)
            if prior:
                require(prior["request_digest"] == hashed_request and prior["recorded_by"] == actor.actor_id, "planning_request_conflict")
                return {"status": "duplicate", "plan_id": str(prior["id"]), "version": prior["version"]}
            reference = self.campaigns.shortlist_support(shortlist_id, actor, connection=connection)
            require(reference["campaign_id"] == campaign_id and reference["brief_id"] == brief_id, "planning_reference_mismatch")
            require(self._head(connection, "measurement_plan_revisions", campaign_id) == expected_version, "measurement_plan_version_conflict")
            brief = connection.execute("SELECT version,document::text AS document FROM campaign_briefs WHERE id=%s AND campaign_id=%s",
                                       (brief_id, campaign_id)).fetchone()
            require(brief is not None, "campaign_brief_not_found")
            require(brief["version"] == campaign["brief_version"], "brief_version_conflict")
            allowed, scoped = self._plan_scope(brief["document"], actor)
            require(set(plan.product_ids) <= allowed and (not scoped or set(plan.product_ids) <= set(scoped)), "measurement_product_scope_invalid")
            plan_id, version = str(uuid.uuid4()), expected_version + 1
            connection.execute("INSERT INTO measurement_plan_revisions(id,campaign_id,brief_id,shortlist_id,version,document,request_id,request_digest,recorded_by) "
                               "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                               (plan_id, campaign_id, brief_id, shortlist_id, version, Jsonb(document), request_id, hashed_request, actor.actor_id))
        return {"status": "proposed", "plan_id": plan_id, "version": version}

    def _plan_scope(self, raw_brief, actor):
        """The catalog products of the brief brand and the brief products (PO2); a document that cannot be read is ``planning_state_unreadable``."""
        brief = marked_loads(cut_deep(raw_brief))
        _, readable = learning_brief(raw_brief)
        require(readable, PLANNING_STATE_UNREADABLE)
        try:
            catalog = self.knowledge.catalog(brief["catalog_id"], actor).document
        except EvidenceError as error:
            # A missing catalog or a stored catalog that `Catalog.from_document` refuses cannot be read.
            require(error.code not in CATALOG_REFUSALS and not error.code.startswith("invalid_catalog"), PLANNING_STATE_UNREADABLE)
            raise
        except (psycopg.DataError, ValueError, TypeError, KeyError):
            raise EvidenceError(PLANNING_STATE_UNREADABLE) from None
        products = catalog.get("products") if isinstance(catalog, dict) else None
        require(isinstance(products, list) and all(isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("brand_id"), str)
                                                   for p in products), PLANNING_STATE_UNREADABLE)
        return {p["id"] for p in products if p["brand_id"] == brief["brand_id"]}, brief["product_ids"]

    def add_note(self, campaign_id, shortlist_id, note: DecisionNote, actor: ActorContext, *, expected_version: int, request_id: str, guard=None):
        """Append feedback with cited selected-set support and conservative copied-text policy.

        Order (S30 PO1): the campaign lock, ``guard(connection)`` when given, the saved request, the shortlist reference,
        the head, the support state, then the citations. The shortlist read itself comes before the transaction
        (``_shortlist_read``); its refusal is raised at its place in this order.
        """
        self._write_context(actor, expected_version, request_id)
        read = self._shortlist_read(shortlist_id, actor)
        document = note.document()
        hashed_request = hashed({"shortlist_id": shortlist_id, "note": document, "expected_version": expected_version})
        with self.db.connect() as connection:
            self._campaign(connection, campaign_id, lock=True)
            if guard is not None:
                guard(connection)
            prior = self._prior(connection, "decision_note_revisions", campaign_id, request_id)
            if prior:
                require(prior["request_digest"] == hashed_request and prior["recorded_by"] == actor.actor_id, "planning_request_conflict")
                return {"status": "duplicate", "note_id": str(prior["id"]), "version": prior["version"]}
            reference = self.campaigns.shortlist_support(shortlist_id, actor, connection=connection)
            require(reference["campaign_id"] == campaign_id, "planning_reference_mismatch")
            require(self._head(connection, "decision_note_revisions", campaign_id) == expected_version, "decision_note_version_conflict")
            statuses = reference["statuses"]
            for dependency in reference["dependencies"]:
                state = statuses[dependency["observation_id"]]
                require(state["can_process"] and state["can_display"] and state["can_retain"] and state["current"], "decision_note_support_unavailable")
            shortlist = _known(read)
            require(not shortlist["review_required"], "decision_note_support_unavailable")
            allowed = {claim["id"] for selected in shortlist["selected"] for claim in selected["evidence"]}
            require(set(note.support_ids) <= allowed, "invalid_decision_note_support")
            note_id, version = str(uuid.uuid4()), expected_version + 1
            connection.execute("INSERT INTO decision_note_revisions(id,campaign_id,shortlist_id,version,text,support_ids,request_id,request_digest,recorded_by) "
                               "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                               (note_id, campaign_id, shortlist_id, version, note.text, list(document["support_ids"]), request_id, hashed_request, actor.actor_id))
            # The key check of each row locks its `knowledge_assertions` row: take them in ID order, the order of the
            # reads of LR3 and LR5 (E179, S30-D1). A row without an interpretation locks none.
            for d in sorted(reference["dependencies"], key=lambda d: (d["interpretation_id"] is None, d["interpretation_id"] or "",
                                                                       d["observation_id"], d["source_assertion_id"] or "")):
                connection.execute("INSERT INTO decision_note_support(note_id,observation_id,source_assertion_id,interpretation_id) VALUES (%s,%s,%s,%s)",
                                   (note_id, d["observation_id"], d["source_assertion_id"], d["interpretation_id"]))
        return {"status": "recorded", "note_id": note_id, "version": version}

    def _shortlist_read(self, shortlist_id, actor):
        """``CampaignStore.read_shortlist`` on its own connection, or the owner refusal to raise at the place of the read.

        A frozen knowledge-run shortlist reads through knowledge and ingestion owners that open their own connections. In
        a transaction that holds the support locks and the installed retention purge of a revoke, those reads would wait for
        it forever; before the transaction they commit their own purge, as the read of the base page did. LC2 and LR3 use
        this read, so it asks for the ordered locks of a saved query (E179).
        """
        try:
            return self.campaigns.read_shortlist(shortlist_id, actor, ordered_locks=True)
        except (EvidenceError, ValueError) as error:
            return error

    @staticmethod
    def _prior(connection, table, campaign_id, request_id):
        # Table names come only from fixed method constants. Only text and integer columns are read, so a damaged stored
        # document or time of the saved request cannot stop its replay.
        return connection.execute(f"SELECT id,version,request_digest,recorded_by FROM {table} WHERE campaign_id=%s AND request_id=%s",
                                  (campaign_id, request_id)).fetchone()

    def request_lock(self, request_id, *, connection):
        """Take the P1 request lock ``learning-request:<workspace>:<request_id>`` until the caller transaction ends; no read.

        LC3 takes it first in its transaction, before the source locks of its result read (S30-GF2, G25); a second call in
        the same transaction does not wait.
        """
        connection.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"learning-request:{self.workspace_id}:{request_id}",))

    def request_holder(self, request_id, *, connection):
        """Take the P1 request lock and return each ``(kind, campaign_id)`` of this workspace that holds the P1 request ID.

        ``kind`` is ``plan`` (owner request ID ``p1:plan:<request_id>``) or ``note`` (``p1:note:<request_id>``). The lock
        ``learning-request:<workspace>:<request_id>`` lasts until the caller transaction ends (S30-G6).
        """
        self.request_lock(request_id, connection=connection)
        rows = connection.execute(
            "SELECT 'plan' AS kind,p.campaign_id::text AS campaign_id FROM measurement_plan_revisions p JOIN campaigns c ON c.id=p.campaign_id "
            "WHERE c.workspace_id=%(w)s AND p.request_id=%(plan)s UNION ALL "
            "SELECT 'note',n.campaign_id::text FROM decision_note_revisions n JOIN campaigns c ON c.id=n.campaign_id "
            "WHERE c.workspace_id=%(w)s AND n.request_id=%(note)s",
            {"w": self.workspace_id, "plan": PLAN_REQUEST + request_id, "note": NOTE_REQUEST + request_id}).fetchall()
        return frozenset((row["kind"], row["campaign_id"]) for row in rows)

    def _campaign_row(self, connection, campaign_id):
        row = connection.execute("SELECT id FROM campaigns WHERE id=%s AND workspace_id=%s", (campaign_id, self.workspace_id)).fetchone() \
            if _canonical(campaign_id) else None
        require(row is not None, "campaign_not_found")

    def context(self, campaign_id, actor: ActorContext):
        """Return the source-free P1 campaign context (S30 LR1) from one snapshot: ``learning_context`` and the two heads.

        One REPEATABLE READ transaction, so the brief, the shortlists and the heads are of one moment. No write.
        """
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            found = campaign_reads.learning_context(self.campaigns, campaign_id, actor, connection=connection, limit=CONTEXT_SHORTLISTS)
            return {**found, "plan_head": self._head(connection, "measurement_plan_revisions", campaign_id),
                    "note_head": self._head(connection, "decision_note_revisions", campaign_id)}

    def plan_page(self, campaign_id, actor: ActorContext, *, before=None, limit=10):
        """Return plan revisions below version ``before``, newest first (S30 LR2); no write.

        Keys: ``plans`` (each ``plan_id``, ``version``, ``brief_id``, ``shortlist_id``, ``status``, ``outcome_access``,
        ``outcomes``, ``document`` (the 12 plan fields), ``recorded_by``, ``recorded_at``), ``plan_count`` and ``more``.
        A stored value that its producer does not write is ``DAMAGED`` at its own field.
        """
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            self._campaign_row(connection, campaign_id)
            rows = connection.execute(
                sql.SQL("SELECT id,brief_id,shortlist_id,version,status,document::text AS document,recorded_by,"
                        "{} AS recorded_at FROM measurement_plan_revisions "
                        "WHERE campaign_id=%s AND (%s::int IS NULL OR version<%s) ORDER BY version DESC LIMIT %s").format(readable_time("recorded_at")),
                (campaign_id, before, before, limit + 1)).fetchall()
            count = connection.execute("SELECT count(*) AS n FROM measurement_plan_revisions WHERE campaign_id=%s", (campaign_id,)).fetchone()["n"]
        return {"plans": [{"plan_id": str(r["id"]), "version": r["version"], "brief_id": str(r["brief_id"]), "shortlist_id": str(r["shortlist_id"]),
                           "status": r["status"], "outcome_access": "not_verified", "outcomes": None, "document": plan_fields(r["document"]),
                           "recorded_by": r["recorded_by"], "recorded_at": _instant(r["recorded_at"])} for r in rows[:limit]],
                "plan_count": count, "more": len(rows) > limit}

    def note_page(self, campaign_id, actor: ActorContext, *, before=None, limit=10):
        """Return decision notes below version ``before``, newest first, with their governed owners (S30 LR3).

        Keys: ``notes`` (each ``note_id``, ``version``, ``shortlist_id``, ``basis``, ``support_state``, ``text`` (only when
        ``available``), ``support_ids``, ``recorded_by``, ``recorded_at``), ``note_count``, ``more`` and ``owners``
        (``shortlist:<id>`` to the ``shortlist_owners`` entry of each shortlist of the page, ``None`` for a refused one).
        The installed retention purge stays: a retention loss sets the stored text to NULL. One transaction holds the
        support reads, the owners and the note rows; the source locks of the support reads come before the note row
        update. The shortlist read of each shortlist of the page comes before it (``_shortlist_read``), and a shortlist
        that a note of a later version adds between the two reads counts as one that requires review.
        """
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            self._campaign_row(connection, campaign_id)
            page = connection.execute("SELECT shortlist_id FROM decision_note_revisions WHERE campaign_id=%s AND (%s::int IS NULL OR version<%s) "
                                      "ORDER BY version DESC LIMIT %s", (campaign_id, before, before, limit)).fetchall()
        reads = {shortlist_id: self._shortlist_read(shortlist_id, actor) for shortlist_id in dict.fromkeys(str(r["shortlist_id"]) for r in page)}
        with self.db.connect() as connection:
            self._campaign_row(connection, campaign_id)
            rows = connection.execute(
                sql.SQL("SELECT id,shortlist_id,version,text,basis,support_ids,recorded_by,"
                        "{} AS recorded_at FROM decision_note_revisions "
                        "WHERE campaign_id=%s AND (%s::int IS NULL OR version<%s) ORDER BY version DESC LIMIT %s").format(readable_time("recorded_at")),
                (campaign_id, before, before, limit + 1)).fetchall()
            count = connection.execute("SELECT count(*) AS n FROM decision_note_revisions WHERE campaign_id=%s", (campaign_id,)).fetchone()["n"]
            more, rows = len(rows) > limit, rows[:limit]
            shortlists, owners = {}, {}
            for shortlist_id in dict.fromkeys(str(r["shortlist_id"]) for r in rows):
                statuses = self.campaigns.shortlist_support(shortlist_id, actor, connection=connection)["statuses"]
                owners["shortlist:" + shortlist_id] = campaign_reads.shortlist_owners(self.campaigns, connection, shortlist_id, actor)
                review = _known(reads[shortlist_id])["review_required"] if shortlist_id in reads else True
                shortlists[shortlist_id] = (statuses, review)
            notes = []
            for note in rows:
                statuses, review = shortlists[str(note["shortlist_id"])]
                dependencies = connection.execute("SELECT observation_id FROM decision_note_support WHERE note_id=%s", (note["id"],)).fetchall()
                states = [statuses[str(d["observation_id"])] for d in dependencies]
                text = note["text"]
                if any(not state["can_retain"] for state in states):
                    connection.execute("UPDATE decision_note_revisions SET text=NULL WHERE id=%s", (note["id"],))
                    text = None
                state = "available"
                if text is None or any(not s["can_display"] for s in states):
                    state = "unavailable"
                elif any(not s["current"] for s in states) or review:
                    state = "review_required"
                notes.append({"note_id": str(note["id"]), "version": note["version"], "shortlist_id": str(note["shortlist_id"]), "basis": note["basis"],
                              "support_state": state, "text": text if state == "available" else None,
                              "support_ids": [str(s) for s in note["support_ids"]], "recorded_by": note["recorded_by"],
                              "recorded_at": _instant(note["recorded_at"])})
        return {"notes": notes, "note_count": count, "more": more, "owners": owners}

    def read(self, campaign_id, actor: ActorContext):
        """Read immutable plan/note history with current-policy text overlays and cleanup."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            self._campaign(connection, campaign_id)
            plans = connection.execute("SELECT * FROM measurement_plan_revisions WHERE campaign_id=%s ORDER BY version", (campaign_id,)).fetchall()
            notes = connection.execute("SELECT * FROM decision_note_revisions WHERE campaign_id=%s ORDER BY version", (campaign_id,)).fetchall()
        output = []
        for note in notes:
            shortlist = self.campaigns.read_shortlist(str(note["shortlist_id"]), actor)
            with self.db.connect() as connection:
                statuses = self.campaigns.shortlist_support(str(note["shortlist_id"]), actor, connection=connection)["statuses"]
                dependencies = connection.execute("SELECT observation_id FROM decision_note_support WHERE note_id=%s", (note["id"],)).fetchall()
                states = [statuses[str(d["observation_id"])] for d in dependencies]
                if any(not state["can_retain"] for state in states):
                    connection.execute("UPDATE decision_note_revisions SET text=NULL WHERE id=%s", (note["id"],))
                    note["text"] = None
            state = "available"
            if note["text"] is None or any(not s["can_display"] for s in states):
                state = "unavailable"
            elif any(not s["current"] for s in states) or shortlist["review_required"]:
                state = "review_required"
            output.append({"note_id": str(note["id"]), "shortlist_id": str(note["shortlist_id"]), "version": note["version"], "basis": note["basis"],
                           "text": note["text"] if state == "available" else None, "support_state": state, "support_ids": [str(s) for s in note["support_ids"]],
                           "recorded_by": note["recorded_by"], "recorded_at": note["recorded_at"].isoformat()})
        return {"campaign_id": campaign_id, "plan_version": plans[-1]["version"] if plans else 0, "note_version": notes[-1]["version"] if notes else 0,
                "plans": [{"plan_id": str(p["id"]), "brief_id": str(p["brief_id"]), "shortlist_id": str(p["shortlist_id"]), "version": p["version"],
                           "document": p["document"], "status": p["status"], "outcome_access": "not_verified", "outcomes": None,
                           "recorded_by": p["recorded_by"], "recorded_at": p["recorded_at"].isoformat()} for p in plans], "notes": output}
