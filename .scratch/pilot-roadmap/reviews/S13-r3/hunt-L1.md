# S13 R3 L1 — spec intent

## S13-R3-L1-1 — T1 still renders owner codes as English text in the Korean screen

- Class: spec-intent / C5 registry-drift / test-gap.
- Severity: **MAJOR — PARTIAL of accepted MAJOR R2-C12**. The same binding AC11 sentence still fails on real producer input. R2-C12's tally severity was MAJOR (Validator MINOR); this report follows the brief's partial-correction severity rule.
- Locations: `src/smi_review/static/client/workspace.mjs:392` (recorded phases), `:397` (run status), `:404` (run count names), `:427` (publication availability); `src/smi_review/static/client/tasks.mjs:425` (discovery decision), `:426` (discovery reason), `:429` (discovery outcome), `:460` (allowance enforcement).
- Expected: contract AC11: **“Every text uses task.* catalog keys with EN and KO values.”** AC11/G27 requires recorded phases in `[data-fact="recorded_phases"]`; AC12/E53 requires T1 to render the facts of the retired task/lineage pages. E23 requires each phase to render with a `task.phase.*` EN/KO key. The correction's new top-level mappings do not exempt the other rendered facts from AC11.
- Actual: these render paths pass owner codes through `taskValue` or `inspector.value`; they translate the sentence label but leave its semantic value in English. The same completed F13 campaign has translated timeline phase labels and raw phase codes in its inspector's recorded-phases fact. A discovery skip and schedule completion likewise show raw outcome codes despite the existing `TASK_OUTCOME_TEXT` map.
- Real input / producer: no SQL tamper and no hand-written response. `test_task_parity.built` uses `campaign_task` → `AcquisitionTasks.submit_campaign` → `OfflineTaskWorker.run_one` for campaign; `history_setup` → `approved_task` → worker twice for discovery history skip; `allowance_setup` → scheduler `tick` → worker for schedule. These are the existing E53 real-producer fixtures, with fixture JSON simulated I/O on real PostgreSQL. The actual review HTTP application serves TR2/TR4 and the actual bundled T1 client renders them in locale KO.
- New evidence: `S13-decided.md` explicitly lists remaining no-map values as class-check limits and permits a finding only with a failing contract row on real documented input. The probe below supplies that evidence for AC11/E53. This is not a re-report of R2 MINOR tamper issues. The existing-map occurrences (recorded phases and discovery outcomes) also show that adding more catalog keys alone cannot fix the class.

### Reproduction

Probe files: `probe-L1-locale.py` and `probe-L1-http.mjs` in this output directory. The latter is the existing `tests/client/tasks-http.mjs` HTTP runner with its DOM import made absolute, temporary module directory under OUT, and `initialLocale: 'ko'`. It changes no product code. The pytest probe prints the actual selected DOM text; its assertions check successful real HTTP/client execution, not the disputed localization rule.

Exact command from the pinned source working directory:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests PATH="$PATH:/opt/miniconda3/bin" uv run --locked --no-sync python -m pytest -p no:cacheprovider -p conftest -o addopts='' -q -s --tb=short --basetemp=/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/l1-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/probe-L1-locale.py
```

Managed run `review-20261210123535-19894`, child exit 0; exclusive DB slot granted by lead and released immediately after completion. Literal relevant output:

```text
PRODUCER campaign status= completed run_status= completed
KO 기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed
KO 실행 fdbb08a5-0ad7-4965-a2d3-23a29b03f2b3: completed. 입력 완료: true. 사용한 요청: 1. 사용한 바이트: 64. 사용한 기록: 1. 문제: 0.
KO applied: 1
KO 사용 가능 상태: available
.PRODUCER discovery status= completed run_status= completed
KO 결정: skip
KO 이유: unchanged_fresh_published
KO 결정 시각: 2026-10-04T13:00:00+00:00
KO 처리 완료: false
KO 결과: no_usable_update
KO 이 회피 결정으로 새 게시가 생성되지 않았습니다.
KO 기록된 단계: collecting, completed
KO 실행 0677c226-32bd-401b-bff5-c3acb9bffea6: completed. 입력 완료: true. 사용한 요청: 0. 사용한 바이트: 0. 사용한 기록: 0. 문제: 0.
.PRODUCER schedule status= completed run_status= completed
KO 결정: retrieve
KO 이유: freshness_policy_unconfigured
KO 결정 시각: 2026-12-10T03:35:38.792599+00:00
KO 처리 완료: true
KO 결과: usable_update
KO 날짜: 2026-10-04
KO 시간대: Asia/Seoul
KO 한도: 1
KO 사용: 1
KO 남음: 0
KO 적용 방식: atomic_unique_new_posts
KO 중복, 부적격 기록, 소스 범위 또는 한도 때문에 더 적은 기록이 반환될 수 있습니다. 이 허용량은 요청, 기록 상한 및 비용과 별개입니다.
KO 기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed
KO 실행 25e52c61-d159-4014-968b-f3fe3610d142: completed. 입력 완료: true. 사용한 요청: 1. 사용한 바이트: 271. 사용한 기록: 1. 문제: 0.
KO applied: 1
KO 사용 가능 상태: available
.
3 passed, 1 warning in 5.88s
```

The warning is pytest's `Unknown config option: cache_dir` because cacheprovider is disabled; it is not the finding.

### Class instances and limits

1. **Existing task catalog maps bypassed, directly reproduced:** all six recorded phases above (`TASK_PHASE_TEXT` already has KO text); discovery outcomes `usable_update` and `no_usable_update` (`TASK_OUTCOME_TEXT` already has KO text). These are the clearest remaining AC11 failure.
2. **Previously named no-map class-check limits, now directly reproduced on real E53 inputs:** run status `completed`, run count name `applied`, discovery decision `skip`/`retrieve`, reasons `unchanged_fresh_published`/`freshness_policy_unconfigured`, and allowance enforcement `atomic_unique_new_posts`. They fail the same all-text AC11 rule; they are not separate candidates.
3. **Additional directly reproduced same class:** publication availability `available` at `workspace.mjs:427`, absent from the correction's maps.
4. Adjacent paths (`workspace.mjs:400` run-waiting code, `tasks.mjs:446` allowance count names, whole-object fact values at `tasks.mjs:367`) were read but not independently exercised in this probe. They are not asserted as additional proven instances. IDs, entered text, times, numbers, source provider identifiers and timezone identifiers are not claimed to require translation here.

## Probe and coverage record

- Read objective, AC1–AC14 and edge table E01–E84, constraints, decided list, authorized R1/R2 accepted instructions and neutral summaries, harness REVIEW and edge-case catalog. No other roles' files or Implementor reports were opened.
- Correction range inspected first: `git diff 4f7940209f9f8f9e35a2237abddce9d968c36969 ab2c07eb96bccdc8bc1b3d365b22d4a3a389dcdb -- src tests tools docs pyproject.toml implementation-roadmap`. Reviewed changed status projection, catalog/client rendering and parity/recovery tests. C7 state/decision projection and C10 owner-coverage change match their correction instructions; no additional candidate established.
- Full range then inspected: `git diff 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 ab2c07eb96bccdc8bc1b3d365b22d4a3a389dcdb --stat -- src tests tools docs pyproject.toml implementation-roadmap`, followed by full product diffs for store, worker, schema, runnable and lineage; read complete progress, status, task_reads, current lineage, T1 client, and focused inspector render.
- AC1/AC2/E06–E09/E15/E22/E31–E33/E59–E63/E68–E70: traced admission, worker transaction/event identity, retention, migration snapshot and one-statement event-read paths; read retention, replay and concurrency test sections. No new DB stress/recovery test was run by L1.
- AC3/AC4/E01–E05/E10/E16/E19–E21/E26–E29/E64–E67/E71–E72/E81–E84: read filter validation/pagination/shared state/status/projections and relevant test sections. Prior accepted MINOR limits were not re-reported.
- AC5/AC6/E11–E18/E41/E47–E48/E73–E78/E83: read reply registrations, capped-list shapes, support deduplication/validity ordering/governed composition and reply-budget tests. No independent worst-size or tamper DB probe was run by L1.
- AC7–AC10/E30/E35–E46: traced the full worker diff and read sanitizing projections; used staged full-suite/check records for prior recovery/no-write evidence. L1's real producer probe covered completed campaign, discovery skip/no-update, and schedule paths only; it is not new coverage of all T1 states.
- AC11/AC12/E23–E25/E47/E49–E53/E61/E66/E79–E80/E82: reviewed complete T1 and inspector paths and existing parity tests; executed three real-producer HTTP KO probes above. This produced the candidate.
- AC13: reviewed shared-reader changes for valid-data preservation and wrong-type tolerance; no separate S12 byte-parity run was performed.
- AC14: inspected changed documentation and instruction entries in the correction diff and staged documentation evidence; no standalone full documentation/static check was rerun.
- Non-DB focused run: `node --test tests/client/tasks.test.mjs` → 20 tests, 20 pass, 0 fail. It includes catalog-map, reset, multi-page polling, revalidation, list filters, EN/KO switching and lineage tests. These passing tests do not cover the raw values shown above.
- Non-DB focused catalog-value print: Node imported `catalogs.mjs` and printed KO values for the six phases, two outcomes and completed stage, confirming that the first group has existing translations.
- Staged evidence inspected: R1fix check record (valid, unchanged source, expected guard exit 1); R2fix check record (same); final staged `S13-full-suite.log` ends `6307 passed in 6172.02s (1:42:52)`. The full suite was not rerun.
- `git status --short` returned no output. Pinned probe HEAD: `20847f63881dccdb8575552030d4996398c860db`. Source remained read-only; own probes and temporary artifacts were placed under OUT. No live provider calls.
