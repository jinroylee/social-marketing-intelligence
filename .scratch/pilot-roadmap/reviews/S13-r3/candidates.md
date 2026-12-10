# S13 round 3 candidates

Pinned source HEAD: 20847f63881dccdb8575552030d4996398c860db. Product head: ab2c07eb96bccdc8bc1b3d365b22d4a3a389dcdb. Baseline: 4499aa6f0cb1b8f15847295e998d1f7ce03073a2.

Merge: verifier C12 + L1-1 + L3-1 -> C1; L2-1 -> C2; L4: NO CANDIDATES. Contract plan gaps are not reproduced findings. Retained candidates bring new evidence relative to decided points. Votes are recorded separately.

| Candidate | Primary tag | Proposed severity | Input | PRE-EXISTING |
|---|---|---|---|---|
| C1 | registry-drift | MAJOR | real | no |
| C2 | hostile-input | MINOR | synthetic | yes |

# C1 — Partial R2-C12 localization correction

- Lenses: L1, L3; independent correction-verifier report. Provenance: S13-R3-L1-1, S13-R3-L3-1, S13-R3-VERIFY-R2-C12-1.
- Primary tag: registry-drift; additional tags: behaviour-change, test-gap.
- Proposed severity: MAJOR (PARTIAL of accepted MAJOR).
- PRE-EXISTING: no. git show 4499aa6:src/smi_review/static/client/tasks.mjs fails because the screen did not exist. Baseline workspace.mjs/catalogs.mjs lack the candidate task_lineage/data-phases/data-run-waiting/taskValue/TASK_PHASE_TEXT/TASK_OUTCOME_TEXT render/map symbols. Evidence: baseline-verify-C12.md.
- Decided-list filtering: retained with NEW real-producer evidence against AC11/E23/E24/E53 and existing-map bypasses. No separate finding for already decided MINORs.

## Executed reproduction command (verbatim)

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -q -s -p no:cacheprovider -c /Users/makinarocks/smi-h2/sources/review/86fca6c487b64a17bf3e0570ad398b75/tree/pyproject.toml /Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/verify_r2_probe.py
```

**ID:** C1. **Class:** C5.1 registry/consumer drift, C6.1 existing consumers, C8.4 test oracle. **Severity:** MAJOR — PARTIAL of accepted R2-C12 MAJOR. **Input:** REAL, the contract F13 producers and documented simulated-wait path; no hand-installed owner rows or SQL tamper.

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

---

# C2 — Stored-source JSON owner loaders make TR2/TR4 unavailable

- ID: C2. Lens: L2 (S13-R3-L2-1).
- Primary tag: hostile-input (C3.7); tag PRE-EXISTING.
- Proposed severity: MINOR, synthetic-only tamper.
- PRE-EXISTING: yes, the underlying owner-loader defect. git show 4499aa6:src/smi_ingestion/support/reader.py has the same raw source/field assertion queries and owner handling; diff to ab2c07e is empty for that reader and notifications/store.py. Baseline TaskLineage.read already calls source.run_lineage/publication reads; the public legacy caller is src/smi_review/app.py:293 at baseline. status.py/current.py do not exist there: TR2/TR4 exposure is new, but the loader fault predates this ticket. Evidence: baseline-L2.md.
- Decided-list filtering: retained with NEW column/owner-loader evidence, distinct from known task coverage, supplementation, ingestion_runs.waiting, discovery scope and task/attempt deep-JSON issues. G20 scope remains for independent assessment.

## Hunter evidence (verbatim)

## S13-R3-L2-1 — Source JSON owner loaders still turn the new source-free task status and lineage reads into HTTP 503

- Class: `hostile-input` (C3.7).
- Severity: **MINOR**. **Synthetic tamper input**, not a producer-reachable malformed value. The baseline task/observation/publication is produced through F13 (`campaign_task`, `OfflineTaskWorker.run_one`); only the hostile column contents are installed with SQL. No claim of MAJOR or partial correction of an accepted MAJOR.
- Changed call sites: `src/smi_tasks/status.py:293` (TR2 calls `CompletionInbox.read_task`); `src/smi_tasks/lineage/current.py:97` (TR4 calls the complete historical lineage reader).
- Existing loaders reached by these new reads: `src/smi_tasks/notifications/store.py:68`, `src/smi_tasks/lineage/__init__.py:79` and `:84`, `src/smi_ingestion/support/reader.py:106`, `:113`, and its `IngestedEvidence.read` raw observation/assertion queries. These loaders predate S13; the new TR2/TR4 exposure is the review-range instance.

Expected: binding constraint **S13-G20**, “The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty”. The required C3.7 loader rule also expressly includes existing owner loaders and driver decoding. An unreadable source policy cannot authorize display; task/status metadata and unaffected progress should remain readable. AC6's explicit E71 task/attempt-column cases are narrower; this candidate relies on the unqualified binding G20 and whole-read loader rule, not on claiming that E71 names source columns.

Actual: both TR2 and TR4 return HTTP **503**. TR3 remains 200. TR2 needs only completion identity and offer visibility, but the inbox composition loads the full publication source members. TR4 similarly loads source run/publication members before its safe validity-port composition. The default JSON driver or recursive/source-policy projection fails before the task projection can supply an empty/unreadable value.

All reproduced stored-column instances in this class:

| Column | SQL value | TR2 | TR4 | Real owner exception from TR4 |
|---|---|---:|---:|---|
| `source_observations.policy` | `[]` | 503 | 503 | `TypeError: list indices must be integers or slices, not str` |
| `source_observations.policy` | `5` | 503 | 503 | `TypeError: 'int' object is not subscriptable` |
| `source_observations.policy` | 5000 nines | 503 | 503 | integer decode `ValueError` |
| `source_observations.policy` | depth-5000 array | 503 | 503 | `TypeError: list indices must be integers or slices, not str` |
| `source_observations.coverage` | 5000 nines | 503 | 503 | integer decode `ValueError` |
| `source_observations.coverage` | depth-10000 array | 503 | 503 | `RecursionError` |
| `field_assertions.value` | 5000 nines | 503 | 503 | integer decode `ValueError` |
| `field_assertions.value` | depth-10000 array | 503 | 503 | `RecursionError` |

New evidence relative to the known issues: these are **source policy, source observation coverage and source assertion value** columns, on a completed, normally published F13 task. They do not use the known R2-C1 prepared-publication task-coverage recovery, R2-C2 supplementation support entries, R2-C6 ingestion-run waiting, R2-C11 discovery task scope, or R2-C14 depth-10000 task/attempt JSON instances. The 5000-digit cases fail at default driver decoding; the depth cases shown above fail inside owner handling even when Python 3.14 decodes them.

Reproduction artifact: `probe-L2.py::test_stored_loader_matrix` (under this OUT directory). Each case saves the original column, executes SQL `UPDATE <table> SET <column>=%s::jsonb WHERE id=%s`, reads the actual loopback TR2/TR3/TR4 routes, calls the real TR4 owner to capture the exception, and restores the column in `finally`.

Exact executed command (managed runtime, one database command at a time):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -c "import sys; sys.path.insert(0,'/Users/makinarocks/smi-h2/sources/review/86fca6c487b64a17bf3e0570ad398b75/tree/tests'); import pytest; sys.exit(pytest.main(['-p','no:cacheprovider','-p','conftest','--confcutdir=/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review','--basetemp=/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/tmp-L2','-s','-q','/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/probe-L2.py']))" > /Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/probe-L2.log 2>&1
```

Literal output (managed run `review-20261210123818-21939`; diagnostic tests intentionally print outcomes rather than assert the suspected fix):

```text
BASELINE {'status': 200, '/events': 200, '/lineage?synthetic=true': 200}
policy-list {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} TypeError: list indices must be integers or slices, not str
policy-scalar {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} TypeError: 'int' object is not subscriptable
policy-digits5000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
policy-deep5000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} TypeError: list indices must be integers or slices, not str
coverage-digits5000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
coverage-deep10000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} RecursionError: maximum recursion depth exceeded
assertion-digits5000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
assertion-deep10000 {'status': 503, '/events': 200, '/lineage?synthetic=true': 503} RecursionError: maximum recursion depth exceeded
```


