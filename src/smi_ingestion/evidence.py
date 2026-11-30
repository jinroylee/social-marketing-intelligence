"""Durable source-shaped evidence and fetch checkpoints."""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from contextlib import nullcontext
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from psycopg.types.json import Jsonb, set_json_loads

from .contracts import ObservationDraft, RawObservation, RunLimits, SourcePolicy, SourceReference
from .db import Database
from .stored_json import tolerant_loads
from smi_ingestion import codes as wait_codes


class EvidenceError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class CollectionFailure(EvidenceError):
    """A collection failure after the collector computed state that the run keeps: ``frontier`` becomes its checkpoint."""

    def __init__(self, code: str, frontier: dict[str, Any]):
        super().__init__(code)
        self.frontier = frontier


def _instant(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _policy_json(policy: SourcePolicy) -> dict[str, Any]:
    result = asdict(policy)
    if policy.expires_at:
        result["expires_at"] = policy.expires_at.isoformat()
    return result


def policy_from_json(data: dict[str, Any]) -> SourcePolicy:
    """Restore a stored source policy, including its current withdrawal state."""
    return SourcePolicy(
        context_id=data["context_id"],
        can_process=data["can_process"],
        can_retain=data["can_retain"],
        can_display=data["can_display"],
        expires_at=_instant(data.get("expires_at")),
        revoked=data.get("revoked", False),
    )


def readable_policy(raw: Any) -> SourcePolicy | None:
    """Decode stored policy JSON text strictly; ``None`` means it cannot be read.

    Every key that ``policy_from_json`` reads must have its exact type: a string
    context, boolean flags, an optional boolean ``revoked`` and an optional
    ISO instant with an offset that converts to UTC. Oversized integers, deep
    nesting, non-finite numbers and out-of-range instants are unreadable, never
    exceptions. An unreadable policy denies every purpose.
    """
    if not isinstance(raw, str):
        return None
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get('context_id'), str):
        return None
    can_process, can_retain, can_display, revoked = (data.get('can_process'), data.get('can_retain'), data.get('can_display'),
                                                     data.get('revoked', False))
    if not (type(can_process) is type(can_retain) is type(can_display) is type(revoked) is bool):
        return None
    expires = data.get('expires_at')
    deadline = None
    if expires is not None:
        if not isinstance(expires, str):
            return None
        try:
            parsed = datetime.fromisoformat(expires.replace('Z', '+00:00'))
            if parsed.utcoffset() is None:
                return None
            deadline = parsed.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            return None
    return SourcePolicy(context_id=data['context_id'], can_process=bool(can_process), can_retain=bool(can_retain),
                        can_display=bool(can_display), expires_at=deadline, revoked=bool(revoked))


def policy_permits(policy: SourcePolicy, action: str, at: datetime) -> bool:
    """Check one purpose against a supplied instant, such as an owner transaction time."""
    if action not in {"process", "display", "retain"}:
        raise ValueError("invalid_policy_action")
    return not policy.revoked and (policy.expires_at is None or policy.expires_at > at) and bool(getattr(policy, f"can_{action}"))


def policy_allows(policy: SourcePolicy, action: str) -> bool:
    """Check process, display or retention permission at the current time."""
    if action not in {"process", "display", "retain"}:
        raise ValueError("invalid_policy_action")
    return (
        not policy.revoked
        and (policy.expires_at is None or policy.expires_at > datetime.now(timezone.utc))
        and bool(getattr(policy, f"can_{action}"))
    )


def _observation(row: dict[str, Any]) -> RawObservation:
    return RawObservation(
        id=str(row["id"]), run_id=str(row["run_id"]),
        source_item_key=row["source_item_key"], adapter_id=row["adapter_id"],
        provider_id=row["provider_id"], format_version=row["format_version"],
        reference=SourceReference(
            row["reference"], row["platform_hint"], row["resource_kind_hint"],
            row["native_id_hint"], row["handle_hint"]
        ),
        media_type=row["media_type"], captured_at=row["captured_at"],
        source_as_of=row["source_as_of"], ingested_at=row["ingested_at"],
        policy=policy_from_json(row["policy"]), synthetic=row["synthetic"],
        payload_hash=row["payload_hash"], payload_path=row["payload_path"],
        coverage=row["coverage"]
    )


class EvidenceStore:
    """Own normal source captures; a null root permits transient imports only."""

    def __init__(self, db: Database, root: Path | None):
        self.db = db
        self.root = root.resolve() if root is not None else None
        if self.root is not None:
            self.root.mkdir(parents=True, exist_ok=True)

    def start_run(
        self, manifest_path: Path, digest: str, adapter_id: str, limits: RunLimits,
        *, connection=None, workspace_id: str = "local",
    ) -> str:
        """Record acquisition context, optionally in a caller-owned transaction."""
        run_id = str(uuid.uuid4())
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            connection.execute(
                "INSERT INTO ingestion_runs(id, workspace_id, manifest_path, manifest_hash, adapter_id, limits) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (run_id, workspace_id, str(manifest_path.resolve()), digest, adapter_id, Jsonb(asdict(limits)))
            )
        return run_id

    def run(self, run_id: str) -> dict[str, Any]:
        with self.db.connect() as connection:
            # A tampered checkpoint decodes to text or a marker; collectors refuse it as a checkpoint.
            cursor = connection.cursor()
            set_json_loads(tolerant_loads, cursor)
            row = cursor.execute("SELECT * FROM ingestion_runs WHERE id=%s", (run_id,)).fetchone()
        if row is None:
            raise EvidenceError("run_not_found")
        return row

    def pending(self, run_id: str) -> list[RawObservation]:
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM source_observations WHERE run_id=%s AND status='pending' ORDER BY item_index",
                (run_id,)
            ).fetchall()
        return [_observation(row) for row in rows]

    def save(
        self, run_id: str, item_index: int, draft: ObservationDraft,
        checkpoint: dict[str, Any], *, complete: bool = False, connection=None, retain_payload: bool = True,
    ) -> RawObservation:
        """Atomically save evidence, its checkpoint and whether input is complete.

        Omitted completion leaves input resumable. A supplied connection stays
        caller-owned; its caller cleans retained payload files after rollback.
        Already acquired in-memory transfers report zero new requests and may
        omit the raw payload copy with ``retain_payload=False``.
        """
        if not policy_allows(draft.policy, "process"):
            raise EvidenceError("processing_not_permitted")
        if type(draft.request_attempts) is not int or draft.request_attempts < 0:
            raise EvidenceError("invalid_request_attempts")
        with nullcontext(connection) if connection is not None else self.db.connect() as lookup:
            existing = lookup.execute(
                "SELECT * FROM source_observations WHERE run_id=%s AND item_index=%s",
                (run_id, item_index)
            ).fetchone()
            if existing:
                return _observation(existing)
        observation_id = str(uuid.uuid4())
        digest = hashlib.sha256(draft.payload).hexdigest()
        path: Path | None = None
        if draft.policy.can_retain and retain_payload:
            if self.root is None:
                raise EvidenceError("payload_storage_unconfigured")
            path = self.root / f"{observation_id}.bin"
            temporary = self.root / f"{observation_id}.tmp"
            with temporary.open("xb") as output:
                output.write(draft.payload)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, path)
        try:
            with nullcontext(connection) if connection is not None else self.db.connect() as connection:
                run = connection.execute(
                    "SELECT limits,requests_used,bytes_used FROM ingestion_runs WHERE id=%s FOR UPDATE", (run_id,)
                ).fetchone()
                if run is None:
                    raise EvidenceError("run_not_found")
                if run["requests_used"] + draft.request_attempts > run["limits"]["max_requests"]:
                    raise EvidenceError("request_limit_reached")
                row = connection.execute(
                    "INSERT INTO source_observations(" 
                    "id,run_id,item_index,source_item_key,adapter_id,provider_id,format_version,"
                    "reference,platform_hint,resource_kind_hint,native_id_hint,handle_hint,media_type,"
                    "captured_at,source_as_of,policy,synthetic,payload_hash,payload_path,coverage) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                    (observation_id, run_id, item_index, draft.source_item_key, draft.adapter_id,
                     draft.provider_id, draft.format_version, draft.reference.original,
                     draft.reference.platform, draft.reference.resource_kind,
                     draft.reference.native_id_hint, draft.reference.handle_hint,
                     draft.media_type, draft.captured_at, draft.source_as_of,
                     Jsonb(_policy_json(draft.policy)), draft.synthetic, digest,
                     str(path) if path else None, Jsonb(draft.coverage))
                ).fetchone()
                connection.execute(
                    "UPDATE ingestion_runs SET checkpoint=%s, input_complete=%s, records_used=records_used+1, "
                    "bytes_used=bytes_used+%s,requests_used=requests_used+%s,waiting=NULL WHERE id=%s",
                    (Jsonb(checkpoint), complete, len(draft.payload), draft.request_attempts, run_id)
                )
            return _observation(row)
        except Exception:
            if path:
                path.unlink(missing_ok=True)
            raise

    def advance(self, run_id: str, checkpoint: dict[str, Any], *, complete: bool,
                waiting: str | None = None, request_attempts: int = 0, response_bytes: int = 0, connection=None) -> None:
        """Commit a no-observation frontier, including safe pending/ambiguous waits.

        Opaque operation handles stay in ingestion. Ambiguous operations cannot
        resume automatically; a pending adapter promises checkpoint replay safety.
        """
        if (waiting not in {None, wait_codes.PROVIDER_PENDING, wait_codes.PROVIDER_OPERATION_AMBIGUOUS}
                or type(request_attempts) is not int or request_attempts < 0
                or type(response_bytes) is not int or response_bytes < 0
                or (waiting and (complete or not checkpoint or request_attempts < 1))):
            raise EvidenceError('invalid_collection_wait')
        progress = {'code': waiting, 'resumable': waiting == wait_codes.PROVIDER_PENDING} if waiting else None
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            run = connection.execute('SELECT limits,requests_used,bytes_used FROM ingestion_runs WHERE id=%s FOR UPDATE', (run_id,)).fetchone()
            if run is None:
                raise EvidenceError('run_not_found')
            if run['requests_used'] + request_attempts > run['limits']['max_requests']:
                raise EvidenceError('request_limit_reached')
            if run['bytes_used'] + response_bytes > run['limits']['max_bytes']:
                raise EvidenceError('byte_limit_reached')
            connection.execute('UPDATE ingestion_runs SET checkpoint=%s,input_complete=%s,waiting=%s,requests_used=requests_used+%s,bytes_used=bytes_used+%s WHERE id=%s',
                               (Jsonb(checkpoint), complete, Jsonb(progress), request_attempts, response_bytes, run_id))

    def get(self, observation_id: str) -> RawObservation:
        with self.db.connect() as connection:
            row = connection.execute("SELECT * FROM source_observations WHERE id=%s", (observation_id,)).fetchone()
        if row is None:
            raise EvidenceError("observation_not_found")
        return _observation(row)

    def load(self, observation_id: str) -> tuple[RawObservation, bytes]:
        observation = self.get(observation_id)
        if not policy_allows(observation.policy, "process"):
            raise EvidenceError("evidence_unavailable")
        if observation.payload_path is None:
            raise EvidenceError("replay_unavailable")
        path = Path(observation.payload_path)
        if path.parent.resolve() != self.root:
            raise EvidenceError("invalid_payload_path")
        try:
            payload = path.read_bytes()
        except FileNotFoundError as error:
            raise EvidenceError("payload_missing") from error
        if hashlib.sha256(payload).hexdigest() != observation.payload_hash:
            raise EvidenceError("payload_corrupt")
        return observation, payload

    def mark(self, observation_id: str, status: str, *, connection=None) -> None:
        """Set mapping status, optionally within the caller's owner transaction."""
        if status not in {"applied", "quarantined"}:
            raise ValueError("Invalid observation status")
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            connection.execute("UPDATE source_observations SET status=%s WHERE id=%s", (status, observation_id))

    def issue(self, run_id: str, observation_id: str | None, code: str, message: str, *, connection=None) -> None:
        """Record a sanitized run issue, optionally in a caller-owned transaction."""
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            connection.execute(
                "INSERT INTO ingestion_issues(run_id,observation_id,code,message) VALUES (%s,%s,%s,%s)",
                (run_id, observation_id, code, message)
            )

    def close_selection(self, run_id: str, reason: str, *, connection=None) -> None:
        """Record each ranked candidate that a finished run did not collect, with ``reason``, in its checkpoint.

        Only a run whose checkpoint holds a readable selection changes. A candidate that
        already has an omission keeps it, so recovery never duplicates an entry.
        """
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute("SELECT (checkpoint->'selection')::text AS selection,(checkpoint->'position')::text AS position,"
                                     "checkpoint->>'phase' AS phase FROM ingestion_runs WHERE id=%s FOR UPDATE", (run_id,)).fetchone()
            saved = tolerant_loads(row['selection']) if row and row['selection'] is not None else None
            if (not isinstance(saved, dict) or not isinstance(saved.get('ranked'), list)
                    or not isinstance(saved.get('omitted'), list)
                    or not all(type(item) is int for item in saved['ranked'])
                    or not all(isinstance(entry, list) and len(entry) == 2 and type(entry[0]) is int and isinstance(entry[1], str)
                               for entry in saved['omitted'])):
                # An unreadable selection stays as stored; the resume refuses it as a checkpoint.
                return
            position = tolerant_loads(row['position']) if row['position'] is not None else None
            collected = position if type(position) is int else len(saved['ranked']) if row['phase'] == 'completed' else 0
            present = {entry[0] for entry in saved['omitted'] if isinstance(entry, list) and entry}
            added = [[item, reason] for item in saved['ranked'][collected:] if item not in present]
            if added:
                connection.execute("UPDATE ingestion_runs SET checkpoint=jsonb_set(checkpoint, '{selection,omitted}', %s) WHERE id=%s",
                                   (Jsonb(saved['omitted'] + added), run_id))

    def finish(self, run_id: str, status: str, *, connection=None) -> None:
        """Persist run status using the supplied owner transaction when present."""
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            connection.execute("UPDATE ingestion_runs SET status=%s WHERE id=%s", (status, run_id))

    def discard_uncommitted(self, observation: RawObservation) -> None:
        """Clean a retained file only when its caller transaction did not commit.

        A lost commit acknowledgment may still have committed the observation;
        check durable metadata before deleting its uniquely named payload file.
        """
        with self.db.connect() as connection:
            exists = connection.execute('SELECT 1 FROM source_observations WHERE id=%s', (observation.id,)).fetchone()
        if not exists and observation.payload_path:
            path = Path(observation.payload_path)
            if path.parent.resolve() == self.root:
                path.unlink(missing_ok=True)

    def revoke(self, observation_id: str) -> None:
        observation = self.get(observation_id)
        policy = _policy_json(observation.policy)
        policy["revoked"] = True
        with self.db.connect() as connection:
            from .retrieval.lifecycle import purge

            connection.execute("SELECT id FROM source_observations WHERE id=%s FOR UPDATE", (observation_id,))
            purge(connection, observation_id)
            connection.execute(
                "UPDATE source_observations SET policy=%s,payload_path=NULL WHERE id=%s",
                (Jsonb(policy), observation_id)
            )
        if observation.payload_path:
            Path(observation.payload_path).unlink(missing_ok=True)

    def expire(self, *, limit: int | None = None, workspace_id: str | None = None) -> int:
        """Revoke observations whose retention deadline passed; return how many were expired.

        Without arguments this covers every workspace with no bound, as the CLI does.
        A continuous runtime passes ``limit`` (at most that many, in ID order) and its
        own ``workspace_id``. The lifecycle effect of each expiry is unchanged.
        """
        if limit is not None and (type(limit) is not int or limit < 1):
            raise EvidenceError('invalid_maintenance_limit')
        query = ("SELECT o.id FROM source_observations o WHERE (NOT o.retrieval_purged OR o.payload_path IS NOT NULL) "
                 "AND (o.policy->>'expires_at') IS NOT NULL "
                 "AND (o.policy->>'expires_at')::timestamptz <= now()")
        parameters: list[Any] = []
        if workspace_id is not None:
            query += " AND o.run_id IN (SELECT id FROM ingestion_runs WHERE workspace_id=%s)"
            parameters.append(workspace_id)
        if limit is not None:
            query += " ORDER BY o.id LIMIT %s"
            parameters.append(limit)
        with self.db.connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        for row in rows:
            self.revoke(str(row["id"]))
        return len(rows)

    def reconcile_orphans(self, minimum_age_seconds: int = 60, *, limit: int | None = None) -> int:
        """Remove only old, task-shaped files absent from committed metadata.

        ``limit`` stops after that many removed files; without it there is no bound.
        """
        if limit is not None and (type(limit) is not int or limit < 1):
            raise EvidenceError('invalid_maintenance_limit')
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT payload_path FROM source_observations WHERE payload_path IS NOT NULL"
            ).fetchall()
        referenced = {str(Path(row["payload_path"]).resolve()) for row in rows}
        removed = 0
        if self.root is None:
            return 0
        for pattern in ("*.bin", "*.tmp"):
            for path in self.root.glob(pattern):
                try:
                    uuid.UUID(path.stem)
                except ValueError:
                    continue
                if str(path.resolve()) in referenced or time.time() - path.stat().st_mtime < minimum_age_seconds:
                    continue
                path.unlink(missing_ok=True)
                removed += 1
                if limit is not None and removed >= limit:
                    return removed
        return removed
