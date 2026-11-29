# S11 plan notes (implementor reasoning; not for the review side)

Contract: `.scratch/pilot-roadmap/contracts/S11-contract.md` (13 ACs, 55 rows). Spec: `implementation-roadmap/specs/11-source-capabilities.md`.

## What I read

- The S11 spec, and the S02, S16, S27 and S28 paragraphs that consume S11.
- These traceability rows, with their requirement text in `docs/functional-requirements.md` and `POPOSAL.md`: FR-A06, FR-P02, FR-P03, FR-P04, FR-P06, OFR-E03, PROP-23, PROP-24 and PROP-34.
- `implementation-roadmap/architecture-target.md` §Shared contract.
- `docs/source-integrations.md`, `docs/tasks.md:193,549` and `docs/implementation-spec.md:42`.
- These AGENTS.md files: `smi_ingestion`, `adapters`, `tiktok_keyword`, `smi_tasks` (with `discovery` and `supplementation`), `smi_review`, `smi_review/configuration` and `smi_review/api`.
- This code:
  - `adapters/registry.py`, `keyword_fixture.py`, `json_fixture.py`, `tiktok_keyword/__init__.py`, `bright_data.py`, `tiktok_oembed.py` and `tiktok_web.py`;
  - `smi_tasks/contracts.py` (`OfflineRoute`), `store.py`, `worker.py`, `discovery/` and `supplementation/policy.py`;
  - `smi_review/configuration/readiness.py` and `settings.py`;
  - `smi_review/api/router.py`, `contracts.py` and `codes.py`, and `workspace.py`;
  - `smi_monitoring/polling/route.py` and `promotion/`;
  - the import-linter contracts in `pyproject.toml`.
- The control-checkout catalog C1–C8 and lessons IMPLEM-001 to IMPLEM-020.

I found no SPEC CONFLICT. The spec, the contract and testability can all hold. The open points are the three decisions the spec itself says to chart (registry schema/versioning, selection semantics and unknown disposition, materiality), plus scope and storage choices.

## Key findings

1. **No registry today.** Capability facts are spread over six places:
   - `OfflineRoute.capability()` (3 methods, 1 unavailable reason);
   - `readiness.SOURCE_CONTRACTS` (3 provider routes; the profile row reuses service `tiktok-keyword`, which is a cost-scope fact, not a capability fact);
   - `SupplementationPolicy` (route, field, version);
   - each adapter's module constants;
   - `smi_monitoring.polling.route` (X bounds);
   - `docs/source-integrations.md`.

   AC1 makes the registry the one source. C5.5 rows R38 and R39 make every other copy agree with it, or derive from it.
2. **Owner split.**
   - The spec makes `smi_ingestion.adapters` the owner of capabilities. Readiness, however, comes from the S02 configuration (`smi_review.configuration`). Import-linter I7 forbids ingestion from importing review.
   - X lives in `smi_monitoring`. I9 forbids direct imports from ingestion to monitoring.
   - So: the registry holds literal entries, including X. Composition injects a facets mapping into `SourceCapabilities`. Agreement tests guard the literal copies.
3. **Today's candidate order is the source order.** The offline fixture records `priority='source_response_order'`. The live keyword route asks for exactly one record (`num_of_posts: 1`). A selection policy therefore has a real sample only on the offline route (up to 100 records). On the live route it ranks a sample of one. The policy must not raise `num_of_posts`: the spec says "cannot expand acquisition". Row R10.
4. **Unassessable records consume the record cap today.** The installed loop appends unassessable records to `selected` in source order, and they become quarantined observations. Under `after_known` they move behind every known candidate. Under `exclude` they are dropped with a recorded reason. Without a policy nothing changes (R8).
5. **There is no trend baseline anywhere.** Monitoring uses `trend_status: not_assessable`, and FR-P03 says "unsupported trend evidence". The only honest installed trend rule is `none`, which marks every candidate `unknown_no_supported_baseline` (R9). This satisfies "Selection results expose rank inputs and unknown trend evidence rather than a trending claim without a baseline."
6. **Engagement comparability.** Metric meanings differ by route (`synthetic.views.v1` against `brightdata.tiktok.play_count.v1`). A sample always comes from one route, so the rule compares only the route's primary metric. A candidate without it is unknown, never 0.
7. **Storage without DDL.**
   - Scope already lives in `acquisition_tasks.scope` (jsonb). Run state lives in `ingestion_runs.checkpoint` (jsonb). Observation coverage is jsonb.
   - Omitted records produce no observation, so their reasons go in the run checkpoint. The checkpoint holds positions and codes only, which is source-free.
   - Rank inputs of admitted records are source facts, so they stay on the governed observation.
   - With this layout no table changes, and no `legacy_unrecorded` column migration is needed. Legacy rows are recognized by an absent key.
8. **Digest stability.**
   - New keys enter the scope only for new discovery tasks: always `capability`, and `selection_policy` only when one is configured. This follows the `EnrichmentProposal.document()` precedent.
   - Stored digests of old rows are never rewritten.
   - No test pins a hex digest. Some tests may compare a whole discovery scope dict, and those would need TEST_CHANGE approval (Q9).
9. **Dispatch behaviour today.** An `EvidenceError` before collection becomes a terminal failure, and `LiveDiscoveryUnavailable` becomes a resumable wait.
   - A changed capability needs new approval, so it is terminal: `source_capability_changed` (AC10).
   - Removed access or permission already has waiting reasons, and I keep them.
   - Neither path selects another route, because the worker builds exactly one collector from `scope.route`.

## Capped reads on the S11 paths (IMPLEM-020)

- Offline corpus: at most 100 records and 1 MiB (`keyword_fixture.py`). Rows R5 and R11.
- Live keyword: one record per request, 8192-byte body, response at most `min(65_536, max_bytes)`. Row R10.
- Runner: `max_records`, `max_pages`, `max_requests` and `max_bytes`, each from 1 to 100 (bytes up to 10 MiB). Rows R2 and R12.
- `support/reader.py:140` `select_run` reads at most 101 rows (`LIMIT 101`). The task selection read reuses the run checkpoint, not this list. Row R12 covers 57 omissions behind a cap of 3.
- oEmbed: 10 references and 2 attempts each. Web: 10 references and 10 attempts. Bright Data profile: 3 profiles and 10 posts. These are registry `limits` values compared in AC2.
- X recent: 1 request, 10 records, 65,536 bytes and a 7-day window. These are registry `limits` checked against `BOUNDS` in R39.
- The two new `/api/v1` reads return at most 11 routes, so they need no paging.

## Design options considered

- **Readiness shape.**
  - Five independent facets (chosen, Q1).
  - One combined state enum.

  The spec and S16 say the states "stay separate". One enum cannot show "permission recorded but access unknown".
- **Where the selection basis lives.**
  - Run checkpoint plus observation coverage (chosen, Q4).
  - A new task table `discovery_selections`.
  - Task attempt coverage only.

  A new table is DDL and a migration. Attempt coverage is built from observations, so it loses the omissions when nothing is admitted.
- **Ordering rule.**
  - Day-bucketed recency, then engagement (chosen, Q2).
  - Pure lexicographic recency, then engagement.
  - Engagement first.

  With exact timestamps, pure lexicographic order never consults engagement. Engagement first lets an old viral post push out recent ones, which goes against "recency" being listed first in FR-P03.
- **Legacy materiality.**
  - Compare unpinned rows with the `source-capabilities-v1` baseline digest (chosen, Q3).
  - Block all unpinned live schedules until re-activation.
  - Never check unpinned rows.

## Questions for the product owner

1. **S11-Q1: readiness facets and the meaning of "activated".**
   - Options:
     - (a) Five independent facets: `installed`, `configuration`, `permission`, `access`, `activation`. `activation` means that the trusted runtime gate of the route (`live_discovery_enabled`, profile supplementation authorization, enabled provider-mode `x_recent`) is on in this process.
     - (b) The same five facets, but `activation` counts recorded activations in the owners (live schedules and polling topics). This needs owner reads from the readiness path.
     - (c) One combined state.
   - Recommendation: (a). It needs no owner SQL, and the schedule and topic pages already show per-schedule activation.
2. **S11-Q2: selection semantics and unknown disposition.**
   - Options:
     - (a) Recency in configured day buckets (descending), then the route's primary engagement metric (descending), then source position. Trend is always `unknown_no_supported_baseline`. The operator chooses the unknown disposition, `after_known` or `exclude`. Every key is required, with no default (OFR-E03).
     - (b) Pure recency, then engagement.
     - (c) Engagement first.
     - (d) Only `after_known` (no `exclude`).
   - Recommendation: (a). The policy is off unless `[offline.selection]` is configured.
3. **S11-Q3: which capability changes are material, and the legacy rule.**
   - Options:
     - (a) Material: any change to the entry digest fields (operations, platform, namespace, fields, unavailable fields, metrics, time semantics, limits, policy basis, task integration, supplement) or to the registry version. Labels are not material. Unpinned legacy tasks and schedule authorities compare with the `source-capabilities-v1` baseline digest, so they keep running while the installed capability is unchanged.
     - (b) As (a), but every unpinned live schedule needs re-activation after S11.
     - (c) Only operations and fields are material.
   - Recommendation: (a).
4. **S11-Q4: storage of the selection basis.**
   - Options:
     - (a) The run checkpoint holds positions and omission codes, observation coverage holds rank inputs, and the task read composes them. No DDL.
     - (b) A new `discovery_selections` table (DDL, migration, ERD).
   - Recommendation: (a).
5. **S11-Q5: registry versioning and operator ownership.** The spec says "Registry configuration is operator-owned and versioned".
   - Options:
     - (a) The software declares the entries under `source-capabilities-v1`. The operator owns which routes are configured and enabled, and the selection policy, in the pilot TOML. A new entry value needs a new registry version in a code change.
     - (b) Also let the operator pin `[sources].capability_registry = "source-capabilities-v1"`, so that startup fails when the installed version differs.
   - Recommendation: (b). It makes a software upgrade that changes the registry visible at startup. It is one key in the S02 digest.
6. **S11-Q6: route set.**
   - Options:
     - (a) All 11 IDs that write or describe source observations, including `fixture-html`, `snapshot-json` (`snapshot_import`) and `monitoring-x` (`capture_promotion`).
     - (b) Only the 8 acquisition routes.
   - Recommendation: (a). The spec says "other existing adapters truthfully", and S16 can filter.
7. **S11-Q7: route names.**
   - Options:
     - (a) `GET /api/v1/sources` and `GET /api/v1/sources/{route_id}`.
     - (b) `/api/v1/source-capabilities...`.
     - (c) `/api/v1/readiness`.
   - Recommendation: (a). Option (c) collides in meaning with the legacy `/readiness`, which stays unchanged.
8. **S11-Q8: the live keyword sample of one.**
   - Options:
     - (a) Apply the policy to the live route too, with a sample of one per request. Its rank inputs are recorded and its order is trivial. The docs state this.
     - (b) Apply the policy only to the offline route.
   - Recommendation: (a). It keeps one task contract and records rank inputs for live results.
9. **S11-Q9: protected and test changes.**
   - AC13 updates four AGENTS.md files (PROTECTED_CHANGE) because the spec requires "adapter instructions".
   - If an existing test asserts an exact discovery scope dict, adding `scope.capability` is TEST_CHANGE/ASSERTION_CHANGE.
   - Options:
     - (a) Approve these exact paths at sign-off through the approval channel.
     - (b) Keep `capability` out of the scope and store the pin in a separate key outside the digest.
   - Recommendation: (a). Option (b) breaks "persist pinned capability/selection versions in task scope".

## Lessons applied

- IMPLEM-015: hostile route IDs use literals for each subset (traversal, case alias, U+2010, full width, length).
- IMPLEM-016: the second ordering mode gets doc row R33.
- IMPLEM-017: every row maps to one AC.
- IMPLEM-020: the capped-read list above, and rows R11 and R12.
- IMPLEM-010: argument and config validation comes before any owner construction (AC6, R6, R7).
- IMPLEM-008: the C4.4 grep row R34 runs on the real tree.

## Round 0 merge (S11-r0-merge)

Inputs (control checkout, read-only):
- `reviews/S11-contract-gaps.md`: gaps G1–G28, 16 questions of intent and 8 untestable ACs.
- The DECISION/RULE lines of `answers/S11-ans-gate-a-decisions.md`, `S11-ans-gate-b-decisions.md`, `S11-r0a-ans-decisions.md`, `S11-r0b-ans-decisions.md` and `S11-r0c-ans-decisions.md`.
- `reviews/S11-constraints.md`, copied into the tree.

The result is 13 ACs (numbering kept) and 89 rows.

### Plan-gate decisions

- S11-Q1 (a): five facets, and activation is the trusted server switch (AC4).
- S11-Q2 (d): no `exclude`. Unknown-input candidates come after all known candidates (AC6, AC7, R25). R2 and R62 now give `[2, 1, 8, 3, 4, 7]`.
- S11-Q3 (a): the material-change definition, with the baseline digest for legacy rows (Definitions, AC10, R50).
- S11-Q4 (a): checkpoint, coverage and read projection with no DDL (AC8). The read reports rows without the keys as `legacy_unrecorded`, and G6 refines this.
- S11-Q5 (b): required `[sources].capability_registry` with two new configuration codes (AC6, R26–R28).
  - The check runs only when the rest of the document is valid. Existing error rows therefore keep their codes, and only documents that are expected to load need the key. This is the existing-test edit list.
- S11-Q6 (a): 11 routes and the new key `acquires_task_records` (AC1).
  - The decision states the fact as a binary: acquires records for tasks, or only writes source observations.
  - `x-recent-search` writes monitoring captures, not source observations. I state it as `acquires_task_records: false` with `task_integration: monitoring`. I did not add a third value. The boolean says only whether the route acquires task records, which is the fact the decision asks for.
- S11-Q7 (b): paths `/api/v1/source-capabilities[/{route_id}]` (AC5, R23).
- S11-Q8 (a): live policy and live doc sentence (AC7, AC13).
- S11-Q9 (a): the pin in scope, plus the protected-change and existing-test lists in the risk flags.

### Round-0 decisions

- G1: unknown inputs in source order (AC7, R15).
- G6: `not_started` (AC8, R72, combination R73).
- G9: an offline tick takes the current configuration (AC9, R77).
- G10: a legacy live schedule stays in source order until re-activated, and is compared without the pin keys plus the baseline digest (AC9, R78, R80).
- G13: history includes the policy and pin, with the legacy default (AC9, R73–R75).
- G14: the check runs before the first dispatch only. "First dispatch" means the attempt has an ingestion run (Definitions, AC10, R81, R83).
- G15: the capability check comes before the live gates (AC10, R82; combination with G14 in R81).
- G16: the digest check comes first (AC10, R35, combination R84). The old R27 expectation is gone.
- G17: `not_collected_run_failed` (AC7, R85, R86).
- G18: a live out-of-scope record gets no rank and an omission (AC7, R87).
- G21: present inputs are recorded (AC8, R89).
- G23/G24: the read uses the same reader as `/readiness` on each call, with no manifest read (AC3, AC4, R57, R58).
  - AC3 now takes a callable and allows exactly the database access of that reader.
  - Fixture routes show `configured` plus `manifest_check: at_task_admission`.
- G25: router 404 (AC5, R22).
- G26: `unsupported_task_route` is kept, and the new refusal applies only to windowed fixture-json proposals (AC11, R36, R37).
- G27: `recency_bucket_days` 1–366 (Definitions, AC6, AC7, R5, R14, R24).

### Gaps settled by the spec or a constraint

- G2 → R25.
- G3 → R23.
- G4 → R26, R27.
- G5 → `IngestedEvidence.rank_inputs` reports `legacy_unrecorded` (AC8, R54). The governed read is named so that the gap's "observation read" has a testable target.
- G7 → R53.
- G8 → R76.
- G11 → AC9 rebuild rule, R78, R79 (combination with G10 in R78).
- G12 → AC9 three admission paths, R55.
- G19 → R88.
- G20 → R30.
- G22 → AC2 `captured_at` rule, R61.
- G28 → R50.

### The 8 untestable ACs

- AC1: a full table of exact values for all 11 routes. I took the values from the adapter code at HEAD:
  - field names from the `FieldCandidate` calls, excluding the `metric:` markers;
  - metric keys from the `MetricCandidate` calls;
  - namespaces from the `ExternalKey` calls;
  - `captured_at` and `measured_at` from the draft constructors;
  - limits from the module constants (for example, `bright_data._MAX_PAID_REQUESTS = 2 * 3` and `_MAX_HTTP_REQUESTS = 4 * 6`);
  - policies from the fixed `SourcePolicy` values.
- AC2: a table of the limit keys compared per route, and the three-case `captured_at` rule (G22).
- AC4 with AC3/R44: per G23/G24. The old R44 prohibition is narrowed to R57: no manifest, no network, no write, and the same database statements as one `/readiness`.
- AC8: the policy digest uses the same canonical JSON as the entry digest, with the separators written out. R63 has a literal value.
- AC11 bullet 1: per G26.
- AC11 bullet 4: the three named reads (`external_identities`, `KnowledgeQueries.account_support`, `KnowledgeGraph.read`).
- AC12 bullet 2: a mechanical AST check that three named modules import no `smi_ingestion.adapters` module. The check passes at HEAD.
- AC12 bullet 3: D against D′. Only `configuration_digest` changes, and `readiness()` adds no key or row.

### Facts checked for this merge

- Every `AGENTS.md`/`CLAUDE.md` path is protected (`tools/h1/git_inputs.py:146`), so the protected list has 8 paths.
- `[sources]` is a new required key, so every test document that is expected to load needs it. The edit list is in the contract risk flags.
- No existing test asserts a literal discovery scope dict. The scope equality asserts compare two reads of one task, so they are unaffected.
- I recomputed the bucket literals for R14 and R89 with an independent script.

### Unsettled gaps

None. Every gap has a decided or spec-settled output and at least one row.
