# S13 R3-C1 verification (fresh verifier)

Tree HEAD `70dbdec4eccd12c4c772e544bd5196cb0abc0e96`. Code head `2ba4b0059850616e0e8b584f715f64e0e4fed311`. `git diff --stat 2ba4b00 HEAD -- src tests docs tools` is empty, so the line numbers below are the same at both heads. Correction range: `ab2c07e..2ba4b00`.

Probe scripts and outputs are in `OUT/work/verify/`:
- `probe.mjs` and `probe.out`: a Node probe that imports the tree modules by absolute path. P1 checks the catalog. P2 renders fully populated TR1/TR2/TR3/TR4 stubs in KO and EN. P3 is a strict walk with no baseline subtraction. P4 switches the locale on the inspector.
- `mut/M0..M6/`: mutated copies of `src/smi_review/static/client/*.mjs`, each with a copy of `tests/client/tasks.test.mjs` whose imports point to that copy. The tree was not edited.
- `ea26bae/`: a `git archive` of the pre-fix regression commit, used to run the regression test before the fix.

Run commands:
- Node: `cd <tree> && node --test tests/client/tasks.test.mjs` gives `pass 22, fail 0`, and the diagnostic `TASK_DISPLAY walk: 48 code leaves, 1102 renders in EN and KO`.
- `node tools/check_client.mjs` gives `Client catalogs passed: 827 keys in EN/KO; 453 references checked.` and `exit=0`.
- Python, through the lock wrapper: `dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider tests/test_task_parity.py -k "r3_c1 or e24 or c12 or c7 or e53"` (run `review-20261210165133-41991`) gives `18 passed, 1 deselected`.
- `git status --short` was empty after every run.

Mutation control: in every mutated copy, one Node test fails because of the copy location: `T1 and the inspector use no browser storage and no markup API`. It reads `../../src/...` relative to the test file and gets `ENOENT ... work/verify/src/smi_review/static/client/tasks.mjs`. M0, the unmutated copy, has exactly this one failure. A mutation counts as "caught" only when more tests fail than in M0.

## Verdict table

| # | Site / instance | Verdict | Evidence |
|---|---|---|---|
| 1 | T1 filter options, `tasks.mjs:147-156` | FIXED | `:151` text is `taskDisplay(LIST.fields[name], value).text`, and the `{value}` attribute stays raw. P2 KO options: `["=>전체","queued=>대기열에 있음",…,"failure=>실패",…,"campaign=>캠페인","assistant=>어시스턴트 제안","schedule=>일정"]`. Query values are built from `controls[name].value` (`:166-170`) and do not change. |
| 2 | T1 list row: state, status, outcome, origin, submitted (`tasks.mjs:193-203`) | FIXED | Each value goes through `taskDisplayAt(LIST, …)` with `taskDisplayAttributes`. P2 KO list Latin tokens: `["2026-11-01T00:00:00","ID"]`, so no code is shown. |
| 3 | T1 timeline row: phase, time, code, publication, attempt (`tasks.mjs:292-311`) | FIXED | Each value goes through `taskDisplayAt(EVENT, …)`. P2 KO events: `대기열에 접수됨…대기 중…대기: 제공자가 아직 완료하지 않았습니다.…게시 저장됨…`. P3 strict walk: `renders 551 problems 0`. |
| 4 | T1 acceptance line and history notes (`tasks.mjs:312-331`) | FIXED | The time comes from `taskDisplayAt(EVENT, accepted, ['recorded_at'])` or `at(task,'submitted_at')`. The other texts are literal keys. |
| 5 | T1 `[data-task-state]` (`tasks.mjs:335-336`) | FIXED | The text goes through `at(task,'state')`. The raw state stays only in the attributes. E25 test: `future_state` shows `task.value.unknown`. |
| 6 | T1 facts, all 19 `[data-fact]` (`tasks.mjs:361-364`, `FACT_PATHS` `:63-69`), including the instruction's `waiting` fact | FIXED | P2 KO `waiting=대기: 코드: 대기: 다음 제공자 재시도 시간이 아직 아닙니다.; 재개 가능: 아니요; 재시도 가능 시각: 2026-11-01T00:00:00+00:00`. The `scope`, `initiator`, `limits`, `proposal_approval`, `coverage`, `failure` and `attempts` facts show labelled fields, with no `{`, no field name and no code (see `probe.out`). Null gives `NONE` and the unreadable value gives `WRONG` (`catalogs.mjs:2239-2240`, `:2257-2258`). |
| 7 | T1 `[data-failure-code]` and `[data-waiting-code]` lines (`tasks.mjs:366-371`) | FIXED | Each goes through `at(task, name, 'code')` with `data-value`. |
| 8 | T1 publications (`tasks.mjs:383-398`) | FIXED | Only IDs (links) and the count are shown, through `taskDisplay`/`at`. |
| 9 | T1 interpretation panel (`tasks.mjs:399-421`) | FIXED | Status and counts go through `taskDisplayAt(TASK.fields.interpretation, …)`. P2 KO: `캡션 해석 실패`. |
| 10 | T1 discovery: decision, reason, decided, processing, outcome (`tasks.mjs:422-447`), the instruction's `[data-discovery="outcome"]` | FIXED | P2 KO: `결정: 조회이유: 수집 시점이 너무 오래됨…결과: 사용 가능한 업데이트`. Mutation M6 (outcome shown raw through a closure) is caught by the R3-C1 regression and the walk (3 failures against 1 in M0). |
| 11 | T1 allowance: enforcement and the two count maps (`tasks.mjs:448-479`) | FIXED | P2 KO: `적용 방식: 새 게시물은 한 번만 계산 … 새 게시물: 1 알려진 게시물 갱신: 2 … 중복 게시물: 1 부적격 게시물: 0`. An unknown count name shows `task.value.unknown` (Node test `:333-334`). |
| 12 | T1 supplementation: state, decision, reason, counts (`tasks.mjs:480-498`) | FIXED | P2 KO: `상태: 중지됨결정: 가져오지 않음이유: 대기: 비용 범위가 일시 중지되었습니다.` |
| 13 | Inspector stages (`workspace.mjs:374`) | FIXED | P2 KO: `대기열 접수: 접수됨 / 소스 수집: 기다리는 중 / 수집 처리: 부분 / 게시: 도달하지 않음 / 과거 완료: 사용 가능한 업데이트 없음`. |
| 14 | Inspector `[data-fact="authority"]` (`workspace.mjs:378`), the instruction's authority origin | FIXED | P2 KO: `원래 권한: 출처: 어시스턴트 제안; 시작한 사람: actor-x (사람); … 경로: 오프라인 키워드 파일(합성); … 승인: (… 승인자: actor-x (자동화) …)`. No JSON. |
| 15 | Inspector resource limits and synthetic flag (`workspace.mjs:379-380`) | FIXED | P2 KO: `자원 한도: 최대 요청 수: 1; …` and `합성 개발 근거 포함: 예`. |
| 16 | Inspector attempt, producer, recovery, resumed by (`workspace.mjs:383-390`) | FIXED | P2 KO: `원래 생성자: actor-x (자동화)` and `재개한 사람: actor-x (사람)`. |
| 17 | Inspector `[data-phases]` (`workspace.mjs:391`), the instruction's recorded phases | FIXED | P2 KO: `기록된 단계: 이전 작업 상태의 스냅숏, 가져온 근거 저장됨, 해석 준비됨`. Mutation M1 (raw join) is caught by E47, the R3-C1 regression and the walk (4 failures against 1). |
| 18 | Inspector run line, status (`workspace.mjs:392-398`) | FIXED | P2 KO: `실행 8888…: 일부 완료. 입력 완료: 아니요. …`. |
| 19 | Inspector `[data-run-waiting]` (`workspace.mjs:399-403`), the instruction's run wait code | FIXED | P2 KO: `실행 대기: 대기: 비용 허용량을 모두 사용했습니다.. 재개 가능: 아니요.` |
| 20 | Inspector run counts (`workspace.mjs:405-409`) | FIXED | P2 KO: `적용됨: 1`, `건너뜀: 2`, `대기: 0`. |
| 21 | Inspector run sources and a non-object run (`workspace.mjs:411-417`) | FIXED | Provider, adapter and format version are `data` (listed as data text in step-back §1). A non-object `run` goes through `field('run').text`. |
| 22 | Inspector publications and availability (`workspace.mjs:426-445`) | FIXED | P2 KO: `사용 가능 상태: 합성 증거 제외`. |
| 23 | Inspector support (`workspace.mjs:447-457`) | FIXED | Only observation IDs and counts. `support[].state` is in NOT_SHOWN and is not rendered. |
| 24 | Locale switch on T1 and the inspector | FIXED | P4: `EN texts left after switch to KO [] count 0`. Existing test `locale switch EN/KO/EN` passes. |
| 25 | `taskValue`, `taskText`, `taskCodeText` and `JSON.stringify` removed from the T1 and lineage render paths | FIXED | `git grep -n "taskValue\|taskText\b\|taskCodeText" -- src/ tests/client` gives no output. `git grep JSON.stringify -- src/smi_review/static/client/*.mjs` finds only `api.mjs:130`, `decision-briefs.mjs:96`, `decision-ui.mjs:41` and `workspace.mjs:123`. The last one is the candidate inspector `show`, outside `renderLineage` (row 41). |
| 26 | `TASK_DISPLAY` against the wire keys (`catalogs.mjs:2188-2233`) | FIXED | I read the TR2 projection (`smi_tasks/status.py:295-311`, `progress.list_item`, `_waiting`, `_progress`, `_allowance`, `_supplementation`, `_interpretation`, `_coverage`) and the TR4 projection (`lineage/current.py:71-81,146-160`). Every key is a schema leaf or is in `NOT_SHOWN` (`tests/test_task_parity.py:103-115`). The real-read `_undeclared` assertions pass (E53 tests in the 18 passed). |
| 27 | Code leaves against owner sets (Python constants and writers) | FIXED | All checked by reading the writers. Run status: `runner.py:139-147` writes `completed/partial/waiting`, the column default is `running` (`smi_ingestion/schema.sql:12`), and `promotion/store.py:101` and `worker.py:353` write `completed/partial`. Observation status: default `pending` (`schema.sql:44`), and the writers `skipped`, `applied` and `quarantined` (`canonical.py:100,145`, `runner.py:72`). Discovery reasons: 11 literals (`discovery/history.py:71-113`). Supplementation reasons: the 18 owner literals plus shared codes. Stages: `lineage/__init__.py:132-143`. Each value has an EN and a KO map entry. |
| 28 | Leaves of kind `data` (METHOD: only open sets) | FIXED (see the observation in Class gaps) | Every other `data` leaf is an ID, a time, a digest, free text, `platforms` (brief text, `smi_campaigns/contracts.py:80`), or the time zone. `scope_version`, `route_version`, `coverage_profile` and source provider/adapter/format_version are version identifiers. Step-back §1 lists `scope_version` and provider/adapter/format version as data by name. |
| 29 | Catalog completeness in EN and KO | FIXED | P1: `map entries 314 missing [] rawLooking []`. `literal keys 156 missing []`. `parity en-only [] ko-only []`. Import-time checks: `catalogs.mjs:2316-2346`. |
| 30 | Regression test `tests/client/tasks.test.mjs:523` (`C12 class: …`) committed first | FIXED | At `ea26bae` (archived copy), the test fails with `AssertionError … 대기: {"code":"provider_pending","resumable":true,"retry_not_before":null}`. At HEAD it passes. The test body at `ea26bae` and at HEAD is `IDENTICAL` (diff). |
| 31 | EN real-producer pin `tests/test_task_parity.py:254-257` | FIXED | Committed in `ea26bae` and passes in the managed run. |
| 32 | Node walk test `tests/client/tasks.test.mjs:592-626` | PARTIAL | It catches every raw display of a declared code leaf (M1 and M6 caught; P3 shows 0 problems at HEAD). It does not catch two wrong-code cases: a raw coded wire key that `NOT_SHOWN` hides (M3), and a KO text equal to its code (M4). Details in Class gaps G1 and G2. Cause: `known = tokens(baseline)` (`:602`) subtracts every baseline token, and `tokens(s.document, expected)` (`:617`) removes the expected text before the raw check. Step-back §3 test plan 2 asked for an assertion that "no element text in the whole document contains a token of the union of the code sets". That assertion is not in the test. |
| 33 | Schema-against-owner Python test `tests/test_task_parity.py:377-449` | PARTIAL | Record keys, constants and the discovery-reason `ast` read come from owners. Several expected sets are literals typed in the test, with no read of their writers: run status `:426`, availability `:428`, observation status `:443`, execution and stage (`:331-332`, test_c12). Allowance enforcement is a substring presence check (`:432`). A new owner value would pass the test. Step-back §3 test plan 3 asked for "an ast read of the writer literals for the discovery, allowance and ingestion run sets" (G3). |
| 34 | Static guard `tests/test_task_parity.py:452-468` | FIXED (as specified) | It forbids `taskValue`, `taskText(`, `taskCodeText` and `JSON.stringify` in `tasks.mjs` and `renderLineage`, `show(` in `renderLineage`, and the old functions in `catalogs.mjs`. This matches step-back test plan 4. On M3, a grep with the same patterns gives `taskValue: 0`, `taskText(: 0`, `taskCodeText: 0`, `JSON.stringify: 0`. The guard does not cover a `region.value(...)` bypass, and the step-back does not ask it to. |
| 35 | `test_r3_c1_no_key_is_both_declared_and_not_shown` (`:481-495`) | FIXED | Passes. |
| 36 | Schema leaf demotion (`execution.state` changed to `DATA`, M2) | FIXED (caught) | The `element text contract`, `C12: the T1 facts…KO` and `locale switch` tests fail (4 failures against 1). |
| 37 | Docs `docs/local-review.md:650-666` (T1 element contract and the TASK_DISPLAY paragraph and kind table) | FIXED | Agrees with `catalogs.mjs:2167-2314`: kinds, `data-value`, the none/unreadable/unknown fallbacks, "The `data` kind is only for a leaf with an open value set", and option and query values stay codes. |
| 38 | Docs `src/smi_review/static/client/AGENTS.md:19` (S13 paragraph) and `:17` (the one import of the catalog) | FIXED | Describes `taskDisplay`, `TASK_DISPLAY`, the walk, the schema test and the guard, and lists the new antipattern. The `AGENTS.md`/`CLAUDE.md` symlink is unchanged (expected PROTECTED_CHANGE). |
| 39 | Docs `src/smi_review/AGENTS.md:47` | FIXED | Supplementation now says it renders "through `taskDisplay`". |
| 40 | Contract AC11 "Every text uses `task.*` catalog keys with EN and KO values" (T1 and `task_lineage`) | FIXED | Rows 1-24 and 29. `check_client.mjs` passes. |
| 41 | Contract E23, E24 and E25 | FIXED | Walk and P3. E25 test (`tasks.test.mjs:207-221`): `future_phase` and `future_code` show `task.phase.unknown` and `task.code.unknown`. An unreadable-object phase or code now shows `task.value.unreadable`, which is consistent with S13-G20. |
| 42 | Contract E53 (T1 renders each fact) | FIXED | The E53 parity tests pass in the managed run. They check the coverage statements by catalog text and `data-value`, and that the text has no `{"`. |

Counts: 0 NOT FIXED and 2 PARTIAL (rows 32 and 33). Both are test-strength rows. No product site in the class is NOT FIXED.

## Class gaps

No product instance remains. Every T1 and `task_lineage` inspector text in EN and KO, for every code of every owner set, shows the catalog text. A code outside the maps shows the unknown fallback. The code stays in `data-value`, and option and query values stay raw (rows 1-29). The remaining gaps are in the tests: the tests can pass on wrong code.

### G1: the walk passes when a coded wire key in `NOT_SHOWN` is shown raw (row 32)
- File: `tests/client/tasks.test.mjs:602` and `:617` (baseline-token subtraction), together with `tests/test_task_parity.py:109` (`events[].status` and `events[].outcome` are declared not shown).
- Expected: "every coded leaf goes through its owner map …", and a structural test makes the class "reviewable by one test result" (S13-r3-accepted METHOD; step-back §3 test plan 2: "no element text in the whole document contains a token of the union of the code sets").
- Actual: mutation M3 adds `row.append(rows.value('span', event.status, {'data-event-status': ''}))` to `eventRow` in a copy of `tasks.mjs`. The whole Node suite still passes, and the static-guard patterns find nothing.
- Reproduction (`node --test work/verify/mut/M3/show.mjs`, KO):
  `EVENT ROWS: ["대기열에 접수됨2026-11-01T00:00:05+00:00collecting시도 1","소스 수집 시작2026-11-01T00:00:05+00:00collecting시도 1"]`
  `node --test work/verify/mut/M3/tasks.test.mjs` gives `ℹ pass 21 ℹ fail 1`, where the 1 failure is the M0 control failure.
- Input: synthetic (a mutated copy of the code). The code at HEAD does not render `events[].status`.

### G2: a KO catalog text equal to its raw code passes every check (row 32)
- File: `tests/client/tasks.test.mjs:617` (`tokens(s.document, expected)` removes the expected text before the raw check). `i18n.mjs` `validateCatalogs` and the Python key-set tests check only that a key is present and that its placeholders match.
- Expected: "no raw code shown" in KO (AC11: "Every text uses `task.*` catalog keys with EN and KO values"; METHOD walk "in EN and KO").
- Actual: mutation M4 sets `'task.discoveryReason.capture_stale': 'capture_stale'` in KO. The Node suite passes, and `check_client` has no rule that rejects it.
- Reproduction: `DISCOVERY REASON: "이유: capture_stale"`. `node --test work/verify/mut/M4/tasks.test.mjs` gives `ℹ pass 21 ℹ fail 1`, where the 1 failure is the M0 control failure.
- Input: synthetic. At HEAD, P1 gives `rawLooking []` over 314 map entries.

### G3: some owner sets of the schema test are typed in the test, not read from the owner (row 33)
- File: `tests/test_task_parity.py:426` (run status), `:428` (availability), `:432` (enforcement, a presence check), `:443` (observation status), and `:331-332` (execution and stage, test_c12).
- Expected: step-back §3 test plan 3: "the keys of each code map equal its owner literal set: the Python constants, or an `ast` read of the writer literals for the discovery, allowance and ingestion run sets". IMPLEM-022: "the expected codes come from the owner literals".
- Actual: if a writer adds a value (for example `evidence.finish(run_id, 'failed')`, or a second enforcement literal in `schedules/allowance.py`), the test passes and the map has no entry. The screen then shows "Unknown value" or "알 수 없는 값", not the raw code, so the display stays safe, but a catalog key is missing for a real code.
- Reproduction: by reading only. These expected sets do not read the writer files. At HEAD, the sets equal the writers (row 27).
- Input: synthetic (no such writer exists at HEAD).

### Observations (not counted)
- Leaves of kind `data` with a finite set of writer literals: `scope_version` has the literals `assistant-offline-v1`, `campaign-coverage-discovery-v1`, `campaign-offline-v1` and `schedule-live-v1` (`smi_tasks/store.py:67,315`, `worker.py:338`, `notifications/store.py:87`). `coverage_profile` and the run source provider/adapter/format_version come from registries. These are version identifiers. The accepted step-back §1 lists `scope_version` and provider/adapter/format version as data by name, so the METHOD allows them. They show as their identifier text in KO (P2: `범위 버전: schedule-live-v1`).
- Outside the class (T1 and `task_lineage` only): the candidate evidence inspector `render()` in `workspace.mjs:319-348` still shows the raw `item.state`, `judgment.state`, `criterion.kind` and `criterion.operator`, and `show()` gives `JSON.stringify` (`:123`). This code existed before this round, the correction range did not change it, and it is not a task screen.

Overall verdict: R3-C1 is FIXED in code, docs and contract rows on all instances of the class (T1 and the task_lineage inspector, EN and KO, every owner code, unknown fallback, raw `data-value`, option and query values). The structural tests are PARTIAL: 2 PARTIAL rows (the walk and the schema-against-owner test can pass on a synthetic wrong code), and 0 NOT FIXED rows.
