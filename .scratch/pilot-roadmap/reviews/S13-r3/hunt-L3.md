# S13 R3 — L3 composition and regression

Reviewed pinned source HEAD `20847f63881dccdb8575552030d4996398c860db`. Reviewed correction range `4f79402..ab2c07e` first, then `4499aa6..ab2c07e`; source remained read-only.

## S13-R3-L3-1 — T1 still interpolates untranslated lifecycle codes in the inspector and parity panels

- **Class:** behaviour-change / registry-drift.
- **Severity:** **MAJOR — PARTIAL of accepted MAJOR R2-C12**, on the same AC11 sentence: “Every text uses `task.*` catalog keys with EN and KO values.” R2-C12's tally severity is MAJOR; its Validator severity was MINOR. The partial-correction severity rule in REVIEW.md applies because the remaining inputs below are produced by documented public owners.
- **Primary location:** `src/smi_review/static/client/workspace.mjs:392-393`.
- **Expected:** AC11 requires translated T1 text, including its G27 recorded-phase facts in the shared inspector. E23 requires the installed phase list to render with `task.phase.*` keys in EN and KO. The `task.phase.collecting` KO text is literally `소스 수집 시작`. AC12/E53 preserves the recorded-phase, run and discovery/allowance facts in the replacement screen; replacement facts still have AC11's language requirement.
- **Actual:** only the outer label is translated. `taskValue` passes the closed string codes unchanged into the label. A normal completed campaign displays `기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed`. These are the very same phase values that already have translated `TASK_PHASE_TEXT` entries. The inspector stage correction does not reach the attempt phases. Other real parity-panel code values below have the same remaining behavior.
- **Real input and producers:** no hand-written owner rows or SQL tampering. `tests/test_task_parity.py::built('campaign', ...)` calls `campaign_task`, `AcquisitionTasks.submit_campaign` and `OfflineTaskWorker.run_one` over real PostgreSQL and the documented `fixture-json` route. `built('discovery', ...)` uses approved discovery tasks plus `DiscoveryHistory` to produce a real history skip. `built('schedule', ...)` uses `ScheduledDiscovery.tick` and the worker. The probe uses the actual TR2/TR4 HTTP routes, actual bundled `mountTasks`/`mountWorkspace`, and KO `createI18n`; its DOM is the repository's existing parity-test DOM harness.
- **New evidence / known-limit distinction:** S13-decided lists unlocalized inspector facts as a class-check limit, allowed as a finding only with a contract failure on real input. This probe supplies that missing evidence: three public-producer fixtures, their successful real HTTP responses, and the literal KO screen text. This is not a repeat of an accepted R2 MINOR and is not a synthetic-only code-map observation.

### Instances reproduced

| Location | Real rendered code values |
|---|---|
| `src/smi_review/static/client/workspace.mjs:392-393` | Attempt phases `collecting`, `evidence_committed`, `canonical_committed`, `publication_prepared`, `interpretation_prepared`, `completed`, on campaign and schedule tasks; `collecting, completed` on the skipped discovery task. |
| `src/smi_review/static/client/workspace.mjs:396-398` | Run status `completed`, on all three task kinds. |
| `src/smi_review/static/client/workspace.mjs:403-404` | Observation count label `applied: 1`, on campaign and schedule tasks. This literal label does not pass through a catalog at all. |
| `src/smi_review/static/client/workspace.mjs:427` | Publication availability `사용 가능 상태: available`, on campaign and schedule tasks. |
| `src/smi_review/static/client/tasks.mjs:425-426,429` | Discovery decision/reason/outcome `skip`, `unchanged_fresh_published`, `no_usable_update`; schedule discovery `retrieve`, `freshness_policy_unconfigured`, `usable_update`. The already corrected outcome map is not used in this second outcome renderer. |
| `src/smi_review/static/client/tasks.mjs:460` | Schedule allowance `적용 방식: atomic_unique_new_posts`. |

The same renderer audit also finds the direct waiting-code sink at `workspace.mjs:399-400` and allowance count-name sink at `tasks.mjs:441-446`; these were read but were not separate runtime cases in this probe. The independently reproduced phase instance alone establishes the candidate. IDs, timestamps, actor identities, provider names and human-entered free text are not claimed to need translation.

### Exact reproduction

Probe files retained in `probes-L3/test_real_composition.py` and `probes-L3/client-real.mjs` beside this report. Run from the pinned source directory, with the review DB slot granted:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 TMPDIR=/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/probes-L3 PYTHONPATH=src:tests uv run --locked --no-sync python -m pytest -p no:cacheprovider -q -s --basetemp=/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/probes-L3/pytest-temp /Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/probes-L3/test_real_composition.py
```

Literal child output (full wrapper log: `probes-L3/run.log`; managed run `review-20261210124227-24076`):

```text
PRODUCER campaign HTTP 200 200
{"observed":{"[data-phases]":["기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed"],"[data-run]":["실행 6c018dc7-092e-4374-85a8-c394d44f1774: completed. 입력 완료: true. 사용한 요청: 1. 사용한 바이트: 64. 사용한 기록: 1. 문제: 0."],"[data-run-count]":["applied: 1"],"[data-availability]":["사용 가능 상태: available"],"[data-discovery]":[],"[data-allowance=\"enforcement\"]":[]},"phase_catalog_control":"소스 수집 시작","status_catalog_control":"완료"}
.PRODUCER discovery HTTP 200 200
{"observed":{"[data-phases]":["기록된 단계: collecting, completed"],"[data-run]":["실행 518f3739-a60a-4fb9-ad5e-ab9bf6b53d9e: completed. 입력 완료: true. 사용한 요청: 0. 사용한 바이트: 0. 사용한 기록: 0. 문제: 0."],"[data-run-count]":[],"[data-availability]":[],"[data-discovery]":["결정: skip","이유: unchanged_fresh_published","결정 시각: 2026-10-04T13:00:00+00:00","처리 완료: false","결과: no_usable_update","이 회피 결정으로 새 게시가 생성되지 않았습니다."],"[data-allowance=\"enforcement\"]":[]},"phase_catalog_control":"소스 수집 시작","status_catalog_control":"완료"}
.PRODUCER schedule HTTP 200 200
{"observed":{"[data-phases]":["기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed"],"[data-run]":["실행 883ddafe-51e3-464c-aab8-86a30b8bd0db: completed. 입력 완료: true. 사용한 요청: 1. 사용한 바이트: 271. 사용한 기록: 1. 문제: 0."],"[data-run-count]":["applied: 1"],"[data-availability]":["사용 가능 상태: available"],"[data-discovery]":["결정: retrieve","이유: freshness_policy_unconfigured","결정 시각: 2026-12-10T03:42:34.497395+00:00","처리 완료: true","결과: usable_update"],"[data-allowance=\"enforcement\"]":["적용 방식: atomic_unique_new_posts"]},"phase_catalog_control":"소스 수집 시작","status_catalog_control":"완료"}
.
3 passed, 1 warning in 5.65s
```

The probe assertions confirm the defect's observed output; this is not a claim that an intended-behavior assertion passed. The warning is pytest's `Unknown config option: cache_dir` with the intentionally disabled cache provider.

## Other coverage and limits

- Read the admission/worker event changes, retention/read SQL, list filtering before LIMIT and cursor semantics, legacy `read` changes against `git show 4499aa6`, TR1–TR4 registration/reply shapes, current-support deduplication/visibility filtering, T1 event-page/reset composition, retirement routes, and old task/lineage views and parity consumers.
- Read all supplied neutral summaries, constraints, decisions, accepted corrections, contract/spec and harness/catalog. Read the staged round-2 correction check record and full-suite result (`6307 passed`). Did not rerun the full suite or the expected guard.
- Searched tracked docs/roadmap for `S13`, progress/event/timeline references and reviewed the changed numeric bounds. Did not re-report the explicitly retained generated roadmap statements or the known R2 stale-prose issue.
- Did not find a new reproducible filter/cap-order or existing-owner-caller regression. No claim of exhaustive concurrency/tamper coverage. No live-provider calls, browser/human evidence or tool installs.
- One database command, through the required managed-review wrapper; three cases passed. DB slot released to the lead immediately after the command completed. Only artifacts under this dispatch OUT were written.
