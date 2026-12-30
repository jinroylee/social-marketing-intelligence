# Acquisition and canonical evidence

Own source observations, bounded acquisition checkpoints, source policy, canonical identity/mapping and their schema. Collectors implement `Collector`; deterministic mappers implement `Mapper`; `IngestionRunner` coordinates them through `EvidenceStore` and `CanonicalWriter`. Downstream owners read exact support through `smi_ingestion.support` and retain their own task/publication decisions.

Commit each observation and its collection frontier together, then commit canonical mapping. `resume(..., on_commit=...)` notifies only after durable evidence/canonical commits; observer exceptions propagate. `inspect` reads committed counts without collection or state advancement. Recover retained pending observations and reuse committed derivations; unavailable replay stays an explicit failure rather than an implicit refetch.

For task-owned runs, `resume(..., transaction=...)` joins the supplied owner connection for every mutation, including reconciliation, usage/checkpoints, issues/quarantine, canonical application and run completion. Check ownership before collector dispatch; keep collection/normalization outside transaction scopes and notify after commit. Caller-owned connection support in source/canonical operations preserves task fencing; opening a separate mutation connection after an ownership check permits stale effects. Clean uncommitted payload files only after confirming their observation did not commit.

For no-observation results, commit checkpoint, completion/waiting metadata and actual request use together through `EvidenceStore.advance`. A pending wait promises safe resume of that saved operation; an ambiguous wait stays blocked until route-specific reconciliation. Keep opaque operation handles in ingestion, exposing only sanitized wait reasons/resumability to tasks. Apply persisted bounds before every collector call.

Keep admission authority, publication availability, notifications and monetary decisions with their owners. Verify public ingestion/task operations with real PostgreSQL and simulated external I/O; align schema, physical ERD and source/task contracts when progress semantics change.

For scheduled canonical admission, `resume(..., admission=...)` passes the public `CanonicalAdmission` callback into `CanonicalWriter.apply`. After policy/mapping validation, lock all normalized identities in deterministic order and supply known identities before creating any canonical entities/derivations. Commit the callback’s decisions, canonical effects and applied/skipped source status on the same supplied connection. Ingestion owns no schedule SQL or allowance policy. Failed application rolls back consumption; skipped observations stay explicit and cannot enter run support.

`resume(..., policy_version=...)` passes an explicit trusted canonical processing revision into `CanonicalWriter.apply` for both retained pending observations and newly collected pages. Default `canonical-v1` preserves existing mappings. This is distinct from the registered mapper software version; task callers pin the revision in immutable scope. Preserve the supplied admission callback and fenced connection for either path.

No-observation batches can report `response_bytes`; `advance` commits their actual byte consumption with the saved checkpoint/request count under the run's existing cumulative budget. Default zero preserves older collectors. Source wait handles remain opaque; live keyword retry clocks and terminal status interpretation belong to its adapter.


For already acquired selected local captures, `EvidenceStore.save(..., retain_payload=False)` and `IngestionRunner.map_observation(..., connection=...)` commit ordinary source/mapping effects without a collector or new request. Zero request attempts mean an existing capture transfer; other adapters report their actual file/network requests. An unconfigured payload root supports transient imports only. `IngestedEvidence.select_run(..., connection=...)` keeps support selection in the same caller transaction.

`SourceDependencies` owns inherited source lifecycle metadata and canonical-copy purging. Parents bind immutable owner/origin/native identity under their own policy lock, then push policy/withdrawal/shortened deadlines in their mutation transaction. Read reconciliation requires an explicit workspace, parent owner or nominated observation scope; never lock or purge another workspace while serving a normal reader. Retention loss/expiry permanently clears field/metric values and denies the source policy. Parent recovery/re-import cannot reverse the tombstone. Keep ingestion free of monitoring schema knowledge and callbacks.


The retrieval submodule owns retained bounded literal term arrays/core GIN on canonical rows. Canonical apply/remap and duplicate recovery index on the supplied transaction; migrate backfills eligible rows. Retention loss/revoke/expiry permanently tombstones the observation and clears every derivation index, including payloadless/inherited sources. Process/display denial alone does not tombstone. Never repopulate an index after policy restoration; new eligible captures are separate evidence.

`codes.py` is the wait-code registry: `PROVIDER_PENDING`, `PROVIDER_OPERATION_AMBIGUOUS`, `WAIT_CODES` and `WaitCode`, the only `Literal` type of the set. Adapters, `EvidenceStore` and the support reader use these constants. The other `EvidenceError` codes of this owner are an open vocabulary outside the registry.

`EvidenceStore.expire(limit=None, workspace_id=None)` and `reconcile_orphans(minimum_age_seconds=60, limit=None)` take optional keyword-only bounds for the continuous runtime. Without them they keep their all-workspace, unbounded CLI behaviour; with them they change at most `limit` items (expiry in observation ID order, workspace by its ingestion run). The lifecycle effect of each item is unchanged.

`stored_json.tolerant_loads` is the single tolerant decoder for stored JSON on owner read paths: oversized numbers stay text and too-deep values become a marker, so a tampered row never raises at the driver. `EvidenceStore.run` uses it for run rows. `IngestedEvidence.run_selection` returns only the source-free checkpoint selection, collected count, run status and issue codes; `IngestedEvidence.rank_inputs` returns recorded rank inputs under current display policy, `legacy_unrecorded` or `unavailable`.

`IngestedEvidence.known_pairs(references, actor, include_synthetic=..., connection=...)` returns the exact observation and derivation pairs that the workspace has. It is a source-free existence read: it purges nothing and gives no permission. Callers use it before `validity`, which refuses a list with an unknown pair.

`IngestedEvidence.require_exact(references, actor, connection=...)` raises `invalid_support_reference` when an assertion or metric ID of a `SupportReference` does not belong to its named derivation in the workspace. It is also a source-free existence check that purges nothing and gives no permission. Use it with `validity` when a saved reference decides a count.

For a task with an acquisition plan, a failed payload save commits the known frontier of the run (`selection_omissions`) before the failure goes on, so each ranked candidate keeps its reason.
