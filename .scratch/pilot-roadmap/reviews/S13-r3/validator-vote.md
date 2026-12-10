# S13 round 3 — Validator vote (blind third voter)

role: validator · generation: 0329a533175c4304b77f8d211e91f5ae · dispatch_id: S13-r3-validate
Activation: pwd `/Users/makinarocks/smi-h2/sources/validator/0329a533175c4304b77f8d211e91f5ae/tree`; HEAD `20847f63881dccdb8575552030d4996398c860db` (= pinned SHA); `git branch --show-current` empty (detached HEAD). Product files = ab2c07e.
Own probes are outside the tree (scratchpad), run only through `dbtest_lock.sh --managed validator`: C1 run `validator-20261210124841-30570`, C2 run `validator-20261210124954-33240` (logs under `outputs/validator/0329a533175c4304b77f8d211e91f5ae/runs/<run_id>/stdout.log`). Full suite not rerun (record and log exist).

---

## C1 — Partial R2-C12 correction: coded values still rendered raw in T1 and the task-lineage inspector

**Vote: REAL. Severity: MAJOR (PARTIAL of accepted MAJOR R2-C12). own_repro: true. Input: REAL.**

Severity reason: AC11 "Every text uses `task.*` catalog keys with EN and KO values" and E23 "Each phase of the phase list … rendered by T1 with a `task.phase.*` key in EN and KO" / E24 "each event code … T1 renders it" fail on output of the real F13 producers (campaign, assistant, discovery, schedule and the documented `SimulatedWait` path), not on synthetic input. R2-C12 ("raw English codes for … the detail facts") was accepted as MAJOR, and the remaining `[data-fact]` sites fail the same sentence. Under the REVIEW.md partial-correction rule the finding stays MAJOR.

Evidence (my probe: `built()` from `tests/test_task_parity.py` and the real bundled client over loopback; a copy of `tests/client/tasks-http.mjs` that passes `initialLocale` from `?locale=`; the inspector opened by `[data-open-lineage]`):
```text
C1PROBE campaign ko [data-fact=status]: 상태: 완료                      <- fixed by R2-C12
C1PROBE campaign ko [data-fact=recorded_phases]: 기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed
C1PROBE discovery ko [data-fact=outcome]: 결과: 사용 가능한 업데이트 없음   <- fixed
C1PROBE discovery ko [data-discovery=outcome]: 결과: no_usable_update     <- same code, raw
C1PROBE schedule ko [data-discovery=outcome]: 결과: usable_update
C1PROBE waiting TR2.waiting {"code": "provider_pending", "resumable": true, "retry_not_before": null}
C1PROBE waiting ko [data-fact=waiting]: 대기: {"code":"provider_pending","resumable":true,"retry_not_before":null}
C1PROBE waiting ko [data-waiting-code]: 대기: 제공자가 아직 완료하지 않았습니다.   <- same code, translated
C1PROBE waiting ko [data-fact=recorded_phases]: 기록된 단계: collecting, waiting
C1PROBE waiting ko [data-run-waiting]: 실행 대기: provider_pending. 재개 가능: true.
C1PROBE waiting ko [data-fact=authority]: 원래 권한: {"origin":"campaign","initiator":{"actor_id":"task-marketer",...
C1PROBE campaign ko [data-run]: 실행 b9…: completed. 입력 완료: true. …
5 passed
```
Code: `tasks.mjs:366-368` uses `FACT_CODES` only for status/outcome/origin/execution/progress; `waiting` goes through `taskValue` → `JSON.stringify` (`catalogs.mjs:1626-1631`). `tasks.mjs:429` discovery outcome, `workspace.mjs:392-393` phases, `:400` run waiting code and `:379` authority use `taskValue`. Maps exist for all of them: `TASK_PHASE_TEXT` (`catalogs.mjs:1422`), `TASK_CODE_TEXT` (`:1452`), `TASK_OUTCOME_TEXT`, `TASK_ORIGIN_TEXT`. The decided-list wording "show codes that no map covers" is therefore wrong for phases, wait codes and outcomes: maps cover them. TR4 also closes `phases` to the phase list or `unknown` (`lineage/current.py:79`, AC6), so E23 applies directly. Not covered by any decided point: the decided list allows this class only "unless a hunter shows a contract row that fails with a real input", and this is that evidence.
Out of the binding core: `run.status` is the ingestion-owned free `ingestion_runs.status` TEXT (`smi_ingestion/schema.sql:12`). No task map or contract row owns that value set, so it stays a decided known limit (non-binding below). The same applies to discovery `decision`/`reason`, allowance `enforcement`, count names and nested scope/limits keys.

**CORRECTION INSTRUCTION C1** (covers C1 only; one root cause: T1 and inspector consumers that call `taskValue` for coded values instead of `taskText`/`taskCodeText`)
- Behaviour to reach (AC11, E23, E24, R2-C12 accepted instruction):
  - Inspector `[data-phases]` (`workspace.mjs:392-393`): each entry renders `taskText(TASK_PHASE_TEXT, entry)`. The `unknown` entry and any value outside the map show `task.phase.unknown`.
  - Inspector `[data-run-waiting]` (`workspace.mjs:400`): `run.waiting.code` renders `taskText(TASK_CODE_TEXT, code)`, with unknown → `task.code.unknown`.
  - T1 `[data-fact="waiting"]` (`tasks.mjs:367`, `FACT_VALUES.waiting`): show no raw code. A readable waiting object shows its code through `TASK_CODE_TEXT`, and `resumable`/`retry_not_before` as values. Null and unreadable values keep the `task.fact.none` and `task.value.unreadable` texts.
  - T1 `[data-discovery="outcome"]` (`tasks.mjs:429`): `taskCodeText(value.outcome, TASK_OUTCOME_TEXT)`.
  - Inspector `[data-fact="authority"]` (`workspace.mjs:379`): `authority.origin` renders through `TASK_ORIGIN_TEXT`. Non-binding: the shape of the rest of the authority text.
  - Each coded element keeps the raw code in a `data-value` attribute (as R2-C12). Wire values, option values and query values do not change.
  - Non-binding: `run.status`, discovery `decision`/`reason`, allowance `enforcement`, run/allowance count names, and nested scope/limits keys may stay as they are (decided known limits; no task-owned value set).
- Failing regression test to commit first: `tests/client/tasks.test.mjs` test `C12 class: the waiting fact, discovery outcome, recorded phases, run wait and authority origin render through the catalog in KO`.
  - Input: locale `ko`. Stub TR2: `waiting {code:'provider_pending', resumable:true, retry_not_before:null}` and `discovery_history {decision:'skip', outcome:'no_usable_update', …}`. Stub TR4 attempt: `phases ['collecting','waiting','unknown']`, `run.waiting {code:'provider_pending', resumable:true}`, `authority.origin 'campaign'`.
  - Expected: `[data-fact="waiting"]` contains `ko['task.code.provider_pending']`. `[data-discovery="outcome"]` contains `ko['task.outcome.no_usable_update']`. `[data-phases]` equals the label plus `ko['task.phase.collecting']`, `ko['task.phase.waiting']` and `ko['task.phase.unknown']`. `[data-run-waiting]` contains `ko['task.code.provider_pending']`. `[data-fact="authority"]` contains `ko['task.origin.campaign']`. None of these texts contains `provider_pending`, `no_usable_update`, `collecting` or `"origin":"campaign"`.
  - Optional real-producer pin (EN, existing harness): in `tests/test_task_parity.py`, the lineage parity test asserts that `report['text']` does not contain the raw `Recorded phases: collecting,` and contains `en['task.phase.collecting']`.
- Scope limits:
  - Change only `src/smi_review/static/client/tasks.mjs`, `workspace.mjs` (imports from `catalogs.mjs`; add no catalog key unless a check needs one) and S13-new tests.
  - Update the S13-new expectation `tests/client/tasks.test.mjs:367` ('Recorded phases: collecting, resumed') to the catalog text.
  - Update docs `docs/local-review.md:650-651` (T1 element contract) and `src/smi_review/static/client/AGENTS.md` if it lists the translated facts.
  - No change to TR2/TR4 Python projections, owner reads, option values or `data-value` codes.

---

## C2 — Ingestion-owned JSON columns turn TR2 and TR4 into HTTP 503

**Vote: REAL. Severity: MINOR. own_repro: true. Input: SYNTHETIC (SQL tamper). PRE-EXISTING loader fault, new TR2/TR4 exposure.**

Severity reason: S13-G20 "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty" fails for TR2/TR4. But no producer in the tree writes a non-object `source_observations.policy`, a 5,000-digit `coverage` or a 5,000-digit `field_assertions.value`; only SQL tamper does. The input is synthetic, so the finding is MINOR at most. This is consistent with the accepted R2-C1/C6/C11 MINOR known issues (non-task columns making TR2/TR4 503).

Evidence (my probe: completed F13 campaign task through `campaign_task` + `run`; tamper of every row of the column for the task's run; reads over loopback):
```text
C2PROBE BASELINE rows=0 {'': 200, '/events': 200, '/lineage?synthetic=true': 200}
C2PROBE policy-list rows=1 {'': 503, '/events': 200, '/lineage?synthetic=true': 503}
C2PROBE policy-scalar rows=1 {'': 503, '/events': 200, '/lineage?synthetic=true': 503}
C2PROBE coverage-digits5000 rows=1 {'': 503, '/events': 200, '/lineage?synthetic=true': 503}
C2PROBE assertion-digits5000 rows=1 {'': 503, '/events': 200, '/lineage?synthetic=true': 503}
5 passed
```
Paths: TR2 `status.py:293` → `CompletionInbox.read_task` → `notifications/store.py:68` `KnowledgePublications.read`. TR4 → `TaskLineage.read` → `IngestedEvidence.run_lineage` (`lineage/__init__.py:79`, `support/reader.py:113` `policy_from_json(row['policy'])`). I did not reproduce the depth-5,000/10,000 cases; I rely on the hunter for those. Contract nuance: AC6's explicit decode clause names only the task row and attempt columns, so the binding text is G20 alone.

**CORRECTION INSTRUCTION C2** (non-blocking in round 3: MINOR goes to known issues; given if the owner later schedules it)
- Behaviour to reach (S13-G20, AC13):
  - TR2 and TR4 answer HTTP 200 for a completed F13 task when an ingestion-owned JSON column it reaches (`source_observations.policy`, `source_observations.coverage`, `field_assertions.value`) has a wrong type or does not decode.
  - TR2: the completion-derived key `completion` (`{event_id, regeneration_offered}`, `status.py:308-309`) reads as the unreadable value, or `regeneration_offered` false with the event ID kept (non-binding choice). All task-owned fields are unchanged.
  - TR4: the affected attempt `run` reads as the unreadable value (`{state:'unreadable', code:'task_value_unreadable'}`, `progress.TASK_VALUE_UNREADABLE`). A support item whose policy is unreadable counts in `support_restricted` and is never shown (an unreadable policy authorizes nothing). `stages`, `authority`, `attempts` and the other keys stay.
  - For valid data every result is unchanged, and `CompletionInbox.read_task` and `TaskLineage.read` keep their AC13 results.
  - Non-binding: catch at the S13 composition boundary (`smi_tasks/status.py` `status()`, `smi_tasks/lineage/current.py` `current()`) instead of changing ingestion owner loaders, so that AC13 holds by construction.
- Failing regression test to commit first: `tests/test_task_reads_http.py::test_g20_ingestion_json_tamper_keeps_tr2_and_tr4_readable`, parametrized over `source_observations.policy` `[]` and `5`, `source_observations.coverage` with 5,000 nines, and `field_assertions.value` with 5,000 nines (join via `derivations.observation_id`). Input: a completed `campaign_task` + `run`, then `UPDATE … SET <col>=%s::jsonb` on the task run's rows. Expected: TR2, TR3 and TR4 status 200. TR4 `support` [] with `support_restricted` equal to `support_count` for the policy cases. TR2 `state` equals its untampered value.
- Scope limits: S13 read composition (`status.py`, `lineage/current.py`), S13-new tests and `docs/tasks.md`. Do not change `smi_ingestion` loaders, `KnowledgePublications`, `CompletionInbox` or `AcquisitionTasks.read` (AC13). Do not widen to depth-only decode cases already recorded as R2-C14.

---

Votes by kind: REAL 2 (MAJOR 1, MINOR 1); NOT REAL 0; PRODUCT DECISION 0.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
