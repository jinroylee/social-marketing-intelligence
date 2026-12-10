# S13 R3 verification of R2 MAJOR corrections

Pinned source: `20847f63881dccdb8575552030d4996398c860db`. Correction range: `4f7940209f9f8f9e35a2237abddce9d968c36969..ab2c07eb96bccdc8bc1b3d365b22d4a3a389dcdb`. `git diff --name-only ab2c07e..HEAD -- src tests docs` returned no paths. Verification was performed at the pinned source, without source edits or a full-suite rerun.

| Accepted finding | Verdict | Result |
|---|---|---|
| R2-C7, MAJOR | FIXED | Supplementation projects the real owner state/decision; all other TR2/TR4 projection keys were checked against the corresponding owner emitter. The unwritten schedule operator key is the already recorded limit. |
| R2-C10, MAJOR | FIXED | Both coverage projections use owner-adopted committed publication coverage. Other raw-column projections have no new real owner-view disagreement; the recorded publication-conflict exception is kept separate. |
| R2-C12, MAJOR | PARTIAL | Named scalar locations and inspector stages are translated. Other visible occurrences of the same owner codes still bypass the maps. Real producer/HTTP/client probes reproduce the AC11 failure in both EN and KO. Candidate below keeps original MAJOR. |

## Evidence and execution

Read the staged spec, contract, constraints, decided list, R1/R2 accepted lists, neutral summaries and check records/full-suite log, plus harness `REVIEW.md` and `edge-case-catalog.md`. No Implementor reasoning/report, answers, Validator work, holdout or earlier votes were opened.

Focused commands:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -q -p no:cacheprovider tests/test_task_status.py::test_e53_supplementation_projects_the_owner_state tests/test_task_recovery.py::test_e44_g1_tr2_coverage_shows_the_committed_publication tests/test_task_recovery.py::test_c10_g1_tr2_interpretation_counts_the_committed_claims tests/test_task_parity.py
```

Literal result, managed run `review-20261210122840-17013`:

```text
....................                                                     [100%]
20 passed, 1 warning in 46.67s
```

```sh
node --test tests/client/tasks.test.mjs
node tools/check_client.mjs
```

Literal results:

```text
ℹ tests 20
ℹ pass 20
ℹ fail 0
Client catalogs passed: 657 keys in EN/KO; 459 references checked.
```

Real PostgreSQL producers, public HTTP reads and the bundled client (no SQL tamper):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -q -s -p no:cacheprovider -c /Users/makinarocks/smi-h2/sources/review/86fca6c487b64a17bf3e0570ad398b75/tree/pyproject.toml /Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/verify_r2_probe.py
```

Literal result, run `review-20261210123012-17743`:

```text
5 passed, 1 warning in 17.48s
```

The five probes deliberately assert successful real reads and print observed text; their pass is not a claim that the localization contract passes. The warning is `PytestConfigWarning: Unknown config option: cache_dir`, caused by disabling pytest's cache plugin while the managed runner supplies its external cache location. It did not block execution. DB commands were serialized through the required wrapper; no provider calls, dependency syncing/installing or source writes were performed. DB slot released after this second run.

Artifacts in this directory: `verify-r2-python.log`, `verify-r2-node.log`, `verify-r2-catalog.log`, `verify-r2-probes.log`, rerunnable `verify_r2_probe.py` / `verify-r2-http.mjs`, `verify-r2-{campaign,assistant,schedule,discovery}-keys.json`, and EN/KO screen JSONs for those four producers plus waiting. The HTTP probe uses the repository's existing tiny DOM driver; it is not actual human browser evidence.

Staged checks: `inputs/S13-r2fix-check-record.json` identifies code head `ab2c07e`, `valid: true`, `source_unchanged: true`, exit 1 and Python/Node `not_run` (expected guard stop). The neutral staged summary identifies only the approved 5 PROTECTED_CHANGE, 29 TEST_CHANGE and 21 ASSERTION_CHANGE diagnostics. `inputs/S13-full-suite.log` ends literally `6307 passed in 6172.02s (1:42:52)`. No full-suite claim is inferred from the guard record itself.

## C7 — FIXED

Binding: accepted R2-C7 correction; AC7, AC12, E53; AC4/AC6 and E82 for surrounding projections.

`src/smi_tasks/status.py:39-42,246-257` now projects owner `state` and `decision`, with closed sets of all four/two owner values and null for anything else. The emitter is `src/smi_tasks/supplementation/__init__.py:60-65,143-145,207,226-227`. The remaining fields read actual owner `reason` and owner-added `current_support` (`store.py:587-592`), not invented `status`. No `operation_id`, `http_attempts`, `policy`, `checks` or `basis` is returned.

The two real-worker correction tests passed with literal expected TR2 objects:

```text
completed: {state: completed, decision: retrieve, reason: field_observed, current_support_count: 1, available_count: 1}
stopped:   {state: stopped, decision: retrieve, reason: source_failure, current_support_count: 0, available_count: 0}
```

`tests/test_task_status.py:602-627` asserts HTTP TR2/TR4 200, the complete literal projection, equality with the owner state, and absence of the actual operation ID in both bodies. `tests/test_task_parity.py:232-269` independently enumerates the owner's four states, two decisions and 18 static reasons, and requires the projection/client sets and EN/KO keys to agree. Dynamic reasons were traced as well: live prerequisites (`tiktok_keyword/__init__.py:43-54`), cost prior-operation/refusal reasons (`smi_costs/admission.py:95-118`, `_allowance` in `smi_costs/store.py:134-136`), and primary runner limit reasons all have the shared `TASK_CODE_TEXT` path. No new mismatch was found.

T1 uses the three supplementation maps plus shared reason map at `tasks.mjs:473-481`; the EN/KO literal rendering test is `tests/client/tasks.test.mjs:334-352`. `docs/tasks.md:835`, `docs/local-review.md:406` and the modified review/client AGENTS files describe the installed shape. The contract wire table leaves `supplementation` as an unspecified parity object; the accepted correction supplies the detailed binding shape, so it does not still require the retired `status` key.

### Complete TR2/TR4 key audit for the C7 class

This checks whether a projected key actually exists at its real owner, rather than merely checking that a stub uses it. Deliberate derived keys are named as such.

| Projection instance | Real owner/emitter and result |
|---|---|
| TR2 `task_id`, `origin`, `campaign_id`, `status`, `outcome`, `submitted_at`, `finished_at` | `progress.list_item` over actual task columns, same columns as `store.read` (`status.py:293`, `store.py:597-603`); `state` is the shared state predicate rather than an owner field. |
| TR2 `workspace_id`, `initiator`, `scope_version`, `scope`, `limits`, `attempt_limit`, `proposal_approval` | Actual task columns and `read_proposal(...).approval`; compare `status.py:293-297` with `store.py:597-604`. `reference_count` is intentionally derived from stored `references`. Every top-level/discovery/schedule form at `status.py:132-142` was checked; scope fields absent at an owner remain absent, rather than being read under a different name. |
| TR2 `scope.schedule` / TR4 `authority.schedule` | Real scheduled context from `schedules/__init__.py:216-224`: `occurrence_id`, `configuration_version`, `keyword_key`, `accounting_day` all survive with equal values. `operator_id` is not emitted there and is absent, exactly as the decided list already records. It is not silently substituted for another existing owner field. |
| TR2 `execution.state`, `execution.owner`, `failure`, `waiting` | Owner `execution.state` is used; live-owner fencing is contract-specific. Failure phase/code are closed projections of their actual columns. Waiting derives from the real runtime `waiting_code` and actual progress fields (`status.py:216-226,298-301`; `store.py:600-602`). Known R2-C9 resumability is separate. |
| TR2 `historical_coverage`, `progress`, `interpretation` | Owner `coverage` and `progress`, with the explicit raw-shape guard and closed fields (`status.py:290-292,301,310-311`). Coverage keys match the owner's `COVERAGE_KEYS`; interpretation reads real `status`, `coverage`, `catalogs`, `interpretation_ids` (`status.py:183-198`). C10 below checks adoption. |
| TR2 `attempts`, `attempt_count`, `attempts_truncated` | Real `acquisition_attempts` identifiers, number/run/recovery/times; same owner names in `store.py:606-608`. Counts/truncation are derived, not missing owner keys (`status.py:274-277,302-305`). |
| TR2 `publication_ids`, `publication_count`, `publications_truncated` | Actual task receipt `publication_id` rows, same normal owner source (`status.py:278-281,306-307`; `store.py:566,570`). Known conflict-branch exception discussed under C10. |
| TR2 `completion.event_id`, `completion.regeneration_offered`, `head` | Completion owner actually emits `event_id` and `campaign_discovery.regeneration_href` (`notifications/store.py:90-94`); offer bool is derived from that link. `head` is the actual event max sequence (`status.py:282-283,308-310`). |
| TR2 `discovery_history` | All eight `HISTORY_KEYS` exactly occur in `DiscoveryHistory.read` (`discovery/history.py:162-170`): `decision`, `reason`, `decided_at`, `prior_task_id`, `prior_publication_id`, `publication_id`, `processing_complete`, `outcome`. Both real retrieval and skip projections were recorded; skip gives decision `skip`, reason `unchanged_fresh_published`, outcome `no_usable_update`, non-null prior links, processing false. No renamed/missing owner key. |
| TR2 `daily_allowance` | All six `ALLOWANCE_KEYS` are actual outputs of `ScheduledPostAllowance.read` (`schedules/allowance.py:117-126`): day, timezone, limit, used, remaining, enforcement. `counts` and `occurrence_counts` preserve every actual disposition (`new_posts`, `known_refreshes`, `deduplicated_posts`, `limit_excluded_posts`, `ineligible_posts`). Real schedule output: `limit:1`, `used:1`, `remaining:0`, timezone `Asia/Seoul`, enforcement `atomic_unique_new_posts`, both count objects `{new_posts:1, ... four zeros}`. Bounds/version are intentionally outside this closed projection. |
| TR2 `supplementation` | All five fields checked above. State and decision now read actual owner keys; support counts are explicitly derived from `current_support`. |
| TR4 `task_id`, `authority`, `limits`, `stages`, `include_synthetic`, `costs_href` | `current.py:151-161` reads actual `TaskLineage.read` keys (`lineage/__init__.py:117-123`) and its installed authority (`:70-74`); shared scope projection is `current.py:84-88`. `costs_href` is intentionally derived. All five stage values are emitted by `_stages` (`lineage/__init__.py:130-143`). |
| TR4 `attempts` and nested `run` | Actual trace attempt `attempt_id`, number, recovery, timestamps, `producer`, `resumed_by`, `phases`; `current.py:71-81` maps `run.run_id` correctly rather than expecting an attempt `run_id`. Every `RUN_KEYS` member exists in `IngestedEvidence.run_lineage` (`support/reader.py:101-108,126-129`); `sources` derives real observation `source.adapter/provider/format_version`. |
| TR4 `publications` | Real `publication_id`, `availability`, and `current_support.available_members/unavailable_members` from trace (`lineage/__init__.py:88-101`, `current.py:146-148`). The shape is not inferred from a fake publication stub. |
| TR4 count/truncated/support keys | `attempt_count`, `publication_count`, corresponding truncation flags derive complete trace lists; `support`, `support_count`, `support_restricted`, `support_visible`, `support_truncated` derive real prepared/publication support pairs and owner validity results (`current.py:99-160`). `support.state=usable` and `run_id` are deliberate derived fields. Extra `support_visible` is explicitly known/allowed. |

The four-producer key/screen artifacts and the 12 parity cases verify real campaign, approved assistant, schedule and discovery paths. Missing discovery freshness/capture context remains the already accepted R2-C8 doc issue, not a newly claimed correction failure. Known R2-C1/C2/C4/C5/C6/C11/C14 tamper or identifier limits were not repackaged as C7 findings.

## C10 — FIXED

Binding: accepted R2-C10 correction, S13-G1, AC4, AC12/E53; wrong-shape rule AC4/E71 retained.

The key change is `status.py:290-292`: object coverage is `view['coverage']`; non-object coverage remains the raw wrong-type value for the unreadable projection. Both consumers use that same local value: `historical_coverage` at `:301` and `_interpretation` at `:311`. The owner G1 adoption is `store.py:572-583`, which replaces progress, updates published/unpublished counts and adopts the receipted publication. No owner code changed in this correction.

Focused tests literally require `(published_members, unpublished_members) == (1, 0)` after an interruption before completion, `state == recoverable`, owner equality, then equality with the successor's completed coverage and interpretation (`tests/test_task_recovery.py:210-235`). The second test uses real prepared caption claims and proves `interpretation.published_claims` equals the nonzero number of committed claims (`:237-256`). Both passed. All four normal-origin parity cases also passed; `docs/tasks.md:830` states the new owner-adoption behavior.

### Every TR2 raw-column projection beside the owner view

| Instance in `status.py` | Owner comparison / verdict |
|---|---|
| `progress.list_item(row)`: identity, status, outcome, origin, campaign/times | Owner reads the same columns; T1 state is separately defined by the contract. No owner adoption rewrites these columns on read. |
| `initiator`, `scope_version`, `_scope(row.scope)`, `_limits(row.limits)`, `_count(row.attempt_limit)` | Owner reads the same task fields (`store.py:597-598`). Closed/sanitized projections and raw-shape unreadability are intentional. |
| `execution.owner`, `failure`, `_waiting(row)` | Owner metadata and contract-specific live fencing/closed failure/runtime waiting rules; not G1-derived coverage. Known R2-C9 is not new. |
| Raw stored coverage/type check | Needed only to retain E71 unreadability. Both actual count/interpretation projections now consume the owner coverage for object values. No remaining raw coverage consumer in TR2. |
| Attempt headers/counts | Same attempt rows as owner; reverse time order and cap are intentional, no owner adoption changes their fields. |
| Publication receipt list/counts | Normal G1 adoption points to the same real receipt. `store.read` deliberately clears its list on `publication_request_conflict`, while TR2 still exposes receipt rows; this is already in the decided list. No new real conflict reproduction/contract-row failure is asserted here. E10's 25 receipts rule is preserved. |
| `head` | Actual events, not a duplicate mutable task owner field. |

All remaining values (`proposal_approval`, execution state, progress phase, discovery history, allowance, supplementation, interpretation/coverage) use their owner views or a dedicated owner read. No additional real-input instance of C10 was found. The earlier accepted wrong-type prepared-coverage 503 limit is not being re-reported.

## C12 — PARTIAL; candidate-ready finding

**ID:** S13-R3-VERIFY-R2-C12-1. **Class:** C5.1 registry/consumer drift, C6.1 existing consumers, C8.4 test oracle. **Severity:** MAJOR — PARTIAL of accepted R2-C12 MAJOR. **Input:** REAL, the contract F13 producers and documented simulated-wait path; no hand-installed owner rows or SQL tamper.

**Title:** T1 translates selected scalar fields but still renders the same catalogued codes raw in discovery details, nested waiting facts and the task-lineage inspector.

**Binding requirement:** AC11: “Every text uses `task.*` catalog keys with EN and KO values”; S13-A05 EN/KO completeness; E23/E24 require every task phase and code to render through the task catalog; E53/E82 require the real owner facts rendered by T1 and its lineage inspector. R2-C12's accepted correction requires coded visible task facts to render through catalogs and an unknown code to render the unknown text. Harness REVIEW.md's partial-correction rule keeps the original MAJOR when the same binding sentence still fails on real input.

**Expected:** Visible codes use their catalog text everywhere they occur in T1/task lineage. `collecting`, `completed`, `usable_update`, `no_usable_update`, `campaign`/`assistant`/`schedule` and `provider_pending` already have applicable task map entries. Raw option values, request parameters, identifiers and timestamps remain unchanged.

**Actual:** scalar status/outcome/origin/execution/progress, options, list rows and five inspector stages are fixed, but other visible instances still use `taskValue`, whose string/JSON branches return raw input (`catalogs.mjs:1626-1631`). This also means unknown codes at those bypasses display raw instead of a localized unknown value.

### All render-site instances

| Site at review head | Affected visible value(s) | Evidence / existing catalog |
|---|---|---|
| `tasks.mjs:367-368`, fact `waiting` from `FACT_VALUES` at `:78` | Whole waiting object contains raw `code` even though the separate reason line at `:373` is translated | Real waiting probe, `provider_pending`; `TASK_CODE_TEXT` already exists. |
| `tasks.mjs:367-368`, fact `failure` from `:77` | Same generic object path embeds raw failure code; sibling `:372` is translated | Static same-class occurrence; real failure rendering already covered in existing client test `tasks.test.mjs:224-237`. Not the primary reproduction. |
| `tasks.mjs:429` | Discovery history `outcome` | Real scheduled retrieval emits `usable_update`; real history skip emits `no_usable_update`; `TASK_OUTCOME_TEXT` at `catalogs.mjs:1574-1579`. |
| `workspace.mjs:379` via `labelled` at `:366` | Whole authority object embeds raw origin | Real campaign/assistant/schedule/discovery snapshots; `TASK_ORIGIN_TEXT` at `catalogs.mjs:1582-1586`. |
| `workspace.mjs:392-393` | Every `attempt.phases[]` value | Real snapshots for all four producers; `TASK_PHASE_TEXT` at `catalogs.mjs:1422-1435` covers every phase. |
| `workspace.mjs:396-398` | `run.status` | Every real completed producer shows `completed` raw; existing lifecycle/stage map has its translated completion text. |
| `workspace.mjs:400` | `run.waiting.code` | Real simulated wait shows `provider_pending` raw; same existing `TASK_CODE_TEXT` as the translated standalone reason. |

The broader visible-code inventory was also checked, without silently treating other raw paths as fixed: discovery `decision`/`reason` (`tasks.mjs:425-426`), allowance enforcement and disposition names (`:446,460`), run observation-count names (`workspace.mjs:404`), publication availability (`:427`), nested scope/limits/actor JSON fact keys/closed values (`tasks.mjs:367-368`, `workspace.mjs:379-380`). They still lack appropriate task-specific value/field labels in these render paths. The decided list explicitly records several of these “no map covers” cases; this candidate does not depend on reopening those cases. Source provider/adapter/version and IDs, numbers, timestamps, timezone and human-entered scope strings are metadata/data values, not the lifecycle/reason codes that anchor this finding.

### Literal real-input reproduction output

Run the external focused command above. Relevant unedited text from `verify-r2-probes.log` and the saved screen JSONs:

```text
campaign EN [data-phases]: Recorded phases: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed
campaign KO [data-phases]: 기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed
campaign KO [data-run]: 실행 54d856ef-d247-4c1c-b864-743dc06e16b9: completed. 입력 완료: true. 사용한 요청: 1. 사용한 바이트: 64. 사용한 기록: 1. 문제: 0.
schedule EN [data-discovery="outcome"]: Outcome: usable_update
schedule KO [data-discovery="outcome"]: 결과: usable_update
discovery EN [data-discovery="outcome"]: Outcome: no_usable_update
discovery KO [data-discovery="outcome"]: 결과: no_usable_update
waiting EN [data-fact="waiting"]: Waiting: {"code":"provider_pending","resumable":true,"retry_not_before":null}
waiting KO [data-fact="waiting"]: 대기: {"code":"provider_pending","resumable":true,"retry_not_before":null}
waiting KO [data-waiting-code]: 대기: 제공자가 아직 완료하지 않았습니다.
waiting KO [data-run-waiting]: 실행 대기: provider_pending. 재개 가능: true.
```

The last two lines are in the same real rendered screen: the installed catalog translation is available, but another visible occurrence bypasses it. Authority snapshots similarly contain `"origin":"campaign"`, `"origin":"assistant"` and `"origin":"schedule"` in the Korean paragraph.

### Correction reach: code, docs, contract and tests

- Fixed code locations: filters/options `tasks.mjs:163`, list values `:211`, coded scalar facts `:103-105,367`, stages `workspace.mjs:372-374`; raw option/query semantics preserved (`tasks.mjs:108-114,163,175-182`). New namespace import checks (`catalogs.mjs:1645-1656`) and the real catalog check pass. EN/KO key completeness passes `test_c12_the_value_maps_equal_the_owner_lists`.
- Contract AC11's universal text sentence remains unchanged, so the bypasses fail the contract despite the passing catalog inventory check. E23/E24 and E53 do not grant an exception for recorded phases/wait codes when they appear in another panel.
- `docs/local-review.md:650-651` accurately promises translation for the selected facts/stages, but does not close the remaining visible occurrences. The source/client guidance still requires finite translated task maps.
- Existing tests now enshrine part of the gap: `tests/client/tasks.test.mjs:367` still expects raw recorded phases in the inspector, `:171-183` allows JSON facts verbatim, and `tests/test_task_parity.py:159-160` explicitly expects raw coverage statement codes. The added KO correction tests (`tasks.test.mjs:460-505`) cover selected fields/stages and do not inspect raw nested waiting/discovery outcomes/recorded phases. Catalog existence tests cannot prove that every consumer calls those maps.

**Distinction from decided limits:** the decided list says some recorded phases, run statuses, wait codes, discovery decision and allowance values “show codes that no map covers,” unless a contract row fails on real input with new evidence. This report supplies that evidence for E23/E24/AC11: actual F13 recorded phases and `provider_pending` have existing task maps, while scheduled/skip outcomes also have the new C12 outcome map, and actual EN/KO rendered text still contains the codes. It does not re-report the separately decided C5 request IDs, C8 discovery-prose drift, or other accepted MINOR tamper limits. The defect is the remaining consumer bypass of the same localization contract, not lack of a new feature.

**Correction needed:** apply the finite maps to every code-bearing visible occurrence listed above, including nested fact objects and the lineage inspector, with a localized unknown fallback. Add real-output or stub assertions for those locations in both languages; do not change raw option values/query codes or owner/wire values.

## Source integrity

Final `git status --short` returned no output. No product code, tests or docs were modified. All retained verification artifacts are in this dispatch output directory.
