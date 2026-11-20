# Frozen evidence-set contract

The public interface is [`smi_ingestion.evidence_sets`](../src/smi_ingestion/evidence_sets/__init__.py). It changes a portable export of captured source data into support that downstream knowledge and decision modules can address locally.

The [target current-KB workflows](functional-requirements.md) do not remove this fixed-input contract. The implemented bounded retrieval searches the current published knowledge. It pins the exact observations, assertions and method versions that support each result. Its [query contract](knowledge.md#bounded-current-knowledge-queries) defines the support interface of a retrieval result explicitly. Thus the system does not use this snapshot importer as an existing query over the whole KB, and it does not change an imported set when new posts (items of content that an account publishes on a social media platform) arrive. Source-policy checks continue to apply to the results that the system generates and to the results that humans write.

## Exact ingested support

The source-independent [`smi_ingestion.support`](../src/smi_ingestion/support/__init__.py) interface reads fresh ingestions and imported observations by exact IDs:

- `IngestedEvidence.select_run` selects the applied current derivations.
- `read` validates the explicit `SupportReference` membership of observations, derivations, assertions and metrics. It returns the support that the process or display policy filters.

Transactions that the caller owns keep the source and derivation locks through the dependent commits. Denied-support tombstones keep the current permission flags for process, display and retention. These flags contain no content. Consumers use them to purge their own retained explanations, and the consumers do not receive source values. The interface does not register a dataset and does not change frozen membership.

Knowledge publication uses this interface. Frozen pilot consumers continue to use `EvidenceSetReader`. Assertion reads and metric reads both include the stable identity of the subject: platform, namespace, kind and native ID. Thus public consumers can filter support that has only metrics, without access to the canonical tables.

`IngestedEvidence.require_run_support(run_id, references, actor, include_synthetic=False, connection=None)` makes sure that each exact selection of an applied observation, derivation, assertion or metric belongs to that run of the workspace. It reads no source values. It stays valid after a policy withdrawal or after a newer derivation supersedes the old derivation. Thus it supports the recovery of historical publications, but it grants no process, display or publication permission.

If the runs do not match, the operation raises `ingested_support_run_mismatch`. If the assertion or metric membership is not valid, the operation raises `invalid_support_reference`. The bounds and the explicit synthetic visibility are the same as in the exact-support reader. A transaction that the caller owns keeps the source and derivation locks.

Each ingestion run has a trusted `workspace_id`. For existing callers, the default value is `local`. `EvidenceStore.start_run(..., workspace_id=...)` sets this value. Snapshot import supplies its configured workspace. Migration keeps the workspace ownership of imported runs. Run ownership is separate from the identity of source and canonical entities, and it does not authenticate a network caller.

## Import

```python
from pathlib import Path
from smi_ingestion.contracts import SourcePolicy
from smi_ingestion.evidence_sets import ActorContext, SnapshotImporter

actor = ActorContext("local", "marketer", "human")
policy = SourcePolicy("local-development-snapshot", True, True, True)
result = SnapshotImporter(evidence_store).import_snapshot(
    Path("path/to/snapshot-manifest.json"), actor, policy,
)
```

The importer needs a trusted human operator in its configured workspace. It also needs a policy that permits processing. The source-policy configuration describes the local processing context. It is not independent proof of source-use clearance (permission under the source terms to use the data).

The supported format is `tiktok-caption-snapshot-v1`. A caption is the text that the author publishes with a social media post. The manifest of this format declares these fields:

| Field | Meaning |
| --- | --- |
| `dataset_id` | The immutable dataset identifier in the workspace |
| `format_version` | The contract that tells how to interpret the export |
| `snapshot` | The local JSON path, in the manifest directory |
| `sha256` | The digest of the exact export bytes |
| `namespace` | The namespace of the source identifiers. This format requires `web:public` |
| `expected_posts`, `expected_accounts` | The required count of the complete membership and the required count of distinct authors |

The export declares its dataset ID, its synthetic state and type, the original collection runs and the records. Each record supplies these items:

- a post ID and the direct source URL
- the native ID and the handle of the author (a handle is the user name that the platform shows, and it can change)
- the publication time and the capture time, with a time zone
- the original caption
- the metrics (the counts that the platform shows for the post)
- the original lineage of the observation, run, provider and adapter.

The importer keeps optional curation (selections or labels that a person added manually) as `development_annotation`. This data is separate from the source assertions.

This version interprets exports from the direct TikTok web mapper. Each public count name maps to `tiktok.web.<metric>.v1`. The mapping keeps the original native name and the semantics of the count and of its precision. If an exported metric is missing, it becomes `not_returned`. An explicit zero stays zero. If a format, namespace or lineage is not supported, the import fails. It does not use the semantics of a different source.

Validation checks these items:

- the digest and the schema
- that IDs are strings
- that the source URL and the author agree
- the temporal order
- that metrics are nonnegative integers
- that the post and origin membership is unique
- the declared runs and the expected account counts.

The importer rejects duplicate JSON keys, non-finite values and manifest fields that are not declared. The manifest cannot carry arbitrary source text outside the policy checks for each member. Structural validation does not independently verify the meaning of a caption or the truth of the source.

## Transaction and retry behavior

The importer does all input validation before it writes to the database. Then the import does these steps in one transaction:

- It holds a dataset lock for the scope of the transaction.
- It creates the import run and its observations.
- It applies the canonical mappings.
- It binds each member.

Another reader sees no set or the complete set.

The unique `(workspace_id, dataset_id)` key serializes concurrent imports. If the export bytes and the interpretation metadata are identical, the import returns `duplicate`. If the bytes or the manifest interpretation changed, the import returns `dataset_version_conflict`. A move of identical files to a different directory does not change the dataset identity. A new snapshot needs an explicit new dataset identifier.

Imported observations use the adapter `snapshot-json`. The original provider and the acquisition lineage stay visible. The local UUIDs of these observations are different from the origin references. The import time does not become the capture time. The system does not represent the supplied files as retained original HTML.

If retention permits, the evidence store saves each exported record as a JSON payload that it can replay. Each payload has its own hash. Mapper replay keeps the frozen membership and its original derivation pin. If an import fails, it rolls back the database rows and removes the payload files that it created.

A process crash can leave files that no row references. The existing evidence reconciliation operation removes old orphan payloads. The source export and the manifest are files that the operator manages. They are outside this cleanup boundary.

A re-import never restores revoked members and never changes their existing policy. Import is not a mechanism to update policy.

To retry an import, use `import-snapshot`. Imported runs are atomic. They do not use the `resume` operation of the live acquisition runner. Retained individual observations can still use the mapper `replay`.

## Read

`EvidenceSetReader.list_sets(actor)` lists the dataset IDs and digests of the workspace, the imported membership counts and the import times. It returns no source values. It does not include synthetic datasets unless the caller requests them explicitly. These counts describe the original fixed membership. They do not describe the current source availability. A full read for a stated purpose finds the usable support.

```python
from smi_ingestion.evidence_sets import EvidenceSetReader

visible = EvidenceSetReader(database).read(dataset_id, actor, purpose="display")
processable = EvidenceSetReader(database).read(dataset_id, actor, purpose="process")
```

The reader uses a consistent database snapshot. It returns these items:

- The dataset ID and digest, the validated manifest, the synthetic state, the importer version, and the actor and time of the import.
- The ordered bindings from origin observations to local observations, and the pinned derivation IDs.
- For permitted members: the source reference, the provider and adapter, the source and recording times, the mapper and canonical-policy versions, the derivation time, the source policy, the actual coverage, the annotations, the exact assertion and metric IDs, the source locators, the field states and the metric definitions.
- For denied members: a marker that shows that the support is unavailable, and the binding metadata. These members include no caption, source URL, metric values or annotations.
- The total original membership, and the current counts of available and unavailable members. These counts are of selected observations. They do not show the coverage of a population.

`purpose="process"` needs processing permission. `purpose="display"` needs display permission. One permission does not imply the other. Both purposes obey expiry and revocation. Synthetic sets need an explicit `include_synthetic=True`.

The reader reads assertions from the pinned derivation, also when a newer derivation is active. Such a member reports `superseded_review_required`. Later observations and unrelated database rows cannot contaminate the set. This reader does not replace values with the latest values and does not silently resolve conflicts. It gives the pinned assertions to the downstream interpretation method.

The reader checks the configured workspace and the trusted actor context before the lookup. This is a local application contract. It is not a network authentication service. Future application entry points must resolve the actor identity on the server. The administrative CLI for the current view is not a substitute for this interface for applications.

`EvidenceSetReader.statuses(dataset_id, actor)` returns the process, display and retention permissions and the current derivation health, with the observation ID as the key. The result contains no content. Dependent stores use it for cleanup and for support checks at commit time. An optional connection that the caller owns holds the source and derivation share locks through the dependent transaction. The checks of the workspace, of the complete membership and of the synthetic input still apply.

## Failure behavior and limits

Errors are explicit `EvidenceError` codes, for example `snapshot_digest_mismatch`, `snapshot_membership_mismatch`, `snapshot_reference_mismatch`, `dataset_version_conflict`, `workspace_access_denied`, `evidence_set_not_found` and `evidence_set_incomplete`. If a CLI command fails, it returns a sanitized JSON error and a nonzero exit code. Invalid input cannot publish a dataset that is only partially usable.

The current withdrawal behavior hides the output that depends on the source. When a revocation occurs, the behavior also removes the retained payload files. A frozen read does not physically erase canonical assertion values or the original input files that the operator manages. Shared knowledge applies its own [dependency-aware redaction and cleanup](knowledge.md#persistence-and-source-policy). Future saved decision text needs the same contract. See [architecture](architecture.md#policy-and-operational-limits).
