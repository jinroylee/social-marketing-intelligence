# S01 review round 2: independent specification review

Reviewer task `task_cc9649fa64fd`. Branch `integration/pilot-roadmap`, range `f73d93f..7a112c9`, HEAD `7a112c9`. Run on 2026-11-07 against real PostgreSQL (`127.0.0.1:6543`, compose default). The review was read-only: I modified no repository file except this report. Scratch copies, logs and mutation harnesses live in the session scratchpad.

## Verdict

**PASS — No actionable findings**

Counts by severity: 0 BLOCKER, 0 MAJOR, 0 MINOR.

All five acceptance criteria are VERIFIED. I reproduced each result myself rather than relying on the reported evidence. I tried to break the implementation along these lines: the binding allowlist's coverage, latent calendar aging in unconverted tests, inert negative tests, weakened assertions, and stale documentation. None produced a defect.

## Per-criterion verification

### S01-A01: full no-`--maxfail` inventory, classified — VERIFIED

- I extracted `f73d93f` with `git archive` into a scratch directory and ran `pytest -q --tb=short` with no `--maxfail` against real PostgreSQL. The result was exit 1, `1 failed, 902 passed in 637.54s`, which is 903 tests collected.
- The only failing node is `tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns`. The assertion is `journey.context(...)['gap'] is None`, and it got `'stale_published_information'`.
- This is clock aging. `ingest_account` and `publish` default to a fixed `2026-10-01` capture, which is 37 days old on 2026-11-07 against the 30-day freshness threshold. The converted test passes with `captured_at=verification_clock.days_ago(1)`, and `src/` is unchanged.
- There is no non-clock failure, so nothing needs filing against an owner.
- The retained log `S01-evidence/S01-baseline-inventory.log` matches my reproduction exactly: same counts, same single failing node ID, same assertion text.
- Test counts agree. Baseline 903 plus 8 new tests in `tests/test_verification_clock.py` gives the 911 collected at HEAD.

### S01-A02: clock-aging failures pass, `src/` unchanged, assertions preserved — VERIFIED

- `git diff --exit-code f73d93f..7a112c9 -- src` exits 0. `tools/` is also unchanged. Nothing in `src/` or `tools/` imports `support.clock`.
- The diff removes no `assert` or `pytest.raises` line and adds no `skip`, `xfail`, `deselect` or `importorskip`. The conversions that rewrite more than literals preserve the original assertions:
  - `test_expired_evidence_is_not_read_or_replayed` keeps its expired-read assertions. It adds a non-expired control assertion (`evidence.expire() == 0`, entity still readable) and uses SQL-relative intervals via `GREATEST(now(), clock)` and `LEAST(now(), clock)`.
  - `test_expiry_withholds_current_navigation_without_changing_historical_completion` replaces a class patch with `verification_clock.advance(days=2)`. Its downstream assertions are intact.
  - `test_time_expiry_is_enforced_by_independent_kb_reads...` and `test_expired_other_workspace...` replace `time.sleep(1.05)` with clock advancement. Their synchronization and lock-blocking logic is unchanged.
- I checked fixture relationships against the originals:
  - Cost start, measured, reconciled and recovered ordering is preserved. The "early", "predates" and "outside period" negative cases still sit on the same side of their boundaries.
  - The past-scope negative case still lies entirely before the clock.
  - The expiry fixtures keep expiry strictly after the capture or promotion and strictly before the advanced clock.
- With the baseline's failing test converted, the shared check passes (see A05).

### S01-A03: shifted subset, normal and `SMI_TEST_CLOCK_SHIFT_DAYS=90` — VERIFIED

- I ran both modes from one recorded real base, `SMI_TEST_CLOCK_BASE=2026-11-07T04:48:36.009796+00:00`:
  - Shift 0: `332 passed, 579 deselected in 230.51s`, exit 0.
  - Shift 90: `332 passed, 579 deselected in 232.13s`, exit 0.
- The pytest headers show `effective_base` of `2026-11-07T04:48:36.009796+00:00` and `2027-02-05T04:48:36.009796+00:00`, exactly 90 days apart. The node-ID and outcome sets are identical across the two runs: 332 nodes, no skips.
- The subset is meaningful. The new boundary tests cover:
  - fresh (1 day), stale (31 days) and unknown (`None`) capture through the public `KnowledgeQueries` and `KnowledgeAssistant` journeys, including a fresh result turning stale after `advance(days=30)`;
  - accounting admission before, within and after the period, with counted external calls (0, then 1, then still 1);
  - the rolling seven-day window, accepted at the exact boundary and rejected one second later with `len(sent) == 1`;
  - ingestion's later-of clock rule and permanent withholding after clock recovery.
- The converted legacy modules add retention and expiry coverage (pipeline, lineage, promotion, alert investigations and ranked recommendations) and accounting coverage (costs, cost admission, cost reconciliation, criteria interpretation, assistant, semantic alerts, live discovery, live recent and supplementation).
- **Mutation check (extra, run at +90 in a scratch copy of `src/`).** The unmutated control passes 8 of 8. Each mutation below fails the intended assertion, and the scratch `src/` was restored byte-identical to the repository.

| Mutation | Result |
| --- | --- |
| stale reported as fresh | 2 failed |
| unknown capture reported as fresh | 1 failed |
| seven-day window widened to eight days | 1 failed (`DID NOT RAISE live_x_recent_time_limit`) |
| seven-day window removed | 1 failed |
| accounting period end ignored | 1 failed |
| accounting period start ignored | 1 failed |
| ingestion later-of rule replaced by supplied time | 1 failed (`'available' == 'unavailable'`) |
| policy expiry ignored | 4 failed across lineage, pipeline, promotion and alert-investigation expiry tests |

- **Exploratory run of the whole suite at +90 days** (not an acceptance requirement, but it tests the "no test depends on the real calendar date" outcome). Result: `1 failed, 910 passed in 636.38s`. The one failure is `tests/test_cost_admission.py::test_distinct_worker_processes_compete_for_one_scope_before_external_call`. It is marked `process_clock`: spawned worker processes use the real clock and do not inherit pytest bindings. The product-owner constraints explicitly exclude subprocess and CLI tests from shifted evidence. No unmarked test fails when Python time moves 90 days, so no latent aging remains in unconverted modules.

### S01-A04: stale/unknown limitations; negative cases preserved; only time inputs patched — VERIFIED

- `test_public_query_and_assistant_keep_source_capture_freshness[1-fresh|31-stale|None-unknown]` asserts all of the following:
  - the public query's freshness state, and `reason == 'capture_time_unknown'` for unknown;
  - the assistant finding's freshness state;
  - `'stale_source_capture' in answer['limits']` only when stale;
  - exactly one model call.
  
  For unknown capture, production emits `capture_time_unknown`, `source_as_of_unknown` and an `unknown` finding state, not a separate assistant limit. The test asserts what production emits.
- Negative retention, expiry and window cases remain, as shown by the mutation results above.
- `Clock.bind` patches only a module's `datetime` name. `BoundDateTime` subclasses the real `datetime`, overrides only `now`, and uses a metaclass so `isinstance(real_datetime, module.datetime)` still holds. Construction, `fromisoformat`, timezones and arithmetic work, which `test_relative_clock_values_binding_and_restoration` asserts.
- Restoration happens through `monkeypatch`, so it runs after exceptions. `test_relative_clock_values_binding_and_restoration` asserts restoration inside a `monkeypatch.context()`.
- There is no business-outcome stubbing. The explicit disagreement between clocks is preserved and covered: `SourceDependencies.reconcile` uses `max(now, datetime.now(...))`.
- A narrow unbound default-clock check exists: `test_unbound_default_clock_and_public_query_follow_real_utc` is marked `unbound_clock`, so the fixture skips every binding for it.
- **Allowlist completeness.** I grepped all of `src/` for `datetime.now`, `utcnow`, `date.today`, `time.time` and `time.sleep`.
  - Every module that calls `datetime.now` is in the 16-entry explicit allowlist: `costs.admission`, `knowledge.queries.store`, `ingestion.evidence`, `ingestion.dependencies`, `campaigns.store`, `review.views`, `monitoring.context.store`, `recent.store`, `alerts.store`, `semantic.store`, `tasks.worker`, `tasks.schedules`, and the four TikTok and Bright Data adapters.
  - The remaining real-clock consumers are correctly left alone: `time.monotonic` in the polling route and responses transports, `time.time` for filesystem age in `evidence.py`, and the SQL `now()` in `EvidenceStore.expire`.
  - The only other SQL clock use is `checked_at=clock_timestamp()`, a stamp that decides no eligibility.
- Remaining `time.sleep` calls in tests are lock-blocking polls of 0.01 s or a worker-hang simulation, not expiry sleeps.

### S01-A05: shared check, no new skips, `docs/development.md` accurate — VERIFIED

- `uv run --locked python tools/check.py` at HEAD `7a112c9` exited 0 against real PostgreSQL: ruff passed, docs and symlink checks passed, and `911 passed in 643.56s (0:10:43)`. That is 903 baseline tests plus 8 new ones, with no skip, xfail or deselect.
- `tools/check.py --static` passes. `implementation-roadmap/source/verify_plan.py --frontier` exits 0.
- `docs/development.md` now contains the following:
  - The helper and the 90-day shift: `Relative fixture time`, with both subset commands and the `SMI_TEST_CLOCK_BASE` and `SMI_TEST_CLOCK_SHIFT_DAYS` variables.
  - The unbounded inventory command: `Complete failure inventory`, giving `uv run --locked pytest -q --tb=short`.
  - The actual result: `Verified baseline` says 911 tests and 332 selected per mode, which matches my runs.
- The old `Current test-fixture limitation` section is removed. No dangling `#current-test-fixture-limitation` anchor or "known limitation" prose remains in `docs/` or `implementation-roadmap/`. The new anchors referenced from `docs/user-guide.md` and the gap-analysis files all resolve.
- `docs/roadmap.md` drops the completed fixture row without touching the human and provider readiness rows.
- The generated `implementation-roadmap/gap-analysis.md` matches its `.tmpl` source with the spec token substituted.
- `tests/support/` follows the repository rule: `AGENTS.md` plus a relative symlink `CLAUDE.md -> AGENTS.md`, and the instruction-symlink check passes.

## Findings

None.

I checked the following and found no defect, so none is reported:

- **`Clock.within_retention`.** It is exercised only by its own helper test. The spec lists it as a proposed constructor and it is not wrong, so I did not raise it.
- **Session base frozen per test.** Each test's clock starts at the real session base and does not advance in real time. This matches the product-owner constraint of one real session base with an independent mutable clock per test. The converted expiry tests avoid SQL-side predicates, so a long session cannot make Python and database time disagree there.
- **Retained baseline log.** `S01-baseline-inventory.log` has counts and the failing node but no command or exit-code header. I reproduced those independently, and the handoff records them.

## Commands run

| Command | Result |
| --- | --- |
| `git diff --stat f73d93f..7a112c9 -- . ':!.scratch'` and `git diff --exit-code f73d93f..7a112c9 -- src` | 28 files, 410 insertions, 81 deletions; `src/` unchanged (exit 0) |
| `git diff f73d93f..7a112c9 -- tests \| grep` for removed assertions and added skip/xfail/deselect | no matches |
| `grep` over `src/` for `datetime.now`, `utcnow`, `date.today`, `time.time`, `time.sleep`, `clock_timestamp`, `current_timestamp` | all `datetime.now` callers are in the 16-entry allowlist |
| `uv run --locked python tools/check.py --static` | passed (ruff, docs links, ERD coverage, instruction symlinks) |
| `python3 implementation-roadmap/source/verify_plan.py --frontier` | exit 0 |
| `SMI_TEST_CLOCK_BASE=2026-11-07T04:48:36.009796+00:00 SMI_TEST_CLOCK_SHIFT_DAYS=0 uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short` | exit 0, 332 passed, 579 deselected |
| the same command with `SMI_TEST_CLOCK_SHIFT_DAYS=90` | exit 0, 332 passed, 579 deselected; node/outcome sets identical to shift 0; effective base +90 days |
| `SMI_TEST_CLOCK_BASE=… SMI_TEST_CLOCK_SHIFT_DAYS=90 uv run --locked pytest -q --tb=short` (whole suite, exploratory) | exit 1, 1 failed (`process_clock`-marked `test_distinct_worker_processes_compete_for_one_scope_before_external_call`), 910 passed |
| `uv run --locked python tools/check.py` | exit 0, 911 passed in 643.56s |
| Mutation harness: eight `src/` mutations in a scratch copy, run with `PYTHONPATH=<copy>/src` | every mutation fails its intended assertion; unmutated control 8 passed; scratch `src/` restored identical |
| `git archive f73d93f`, then `pytest -q --tb=short` from the extraction, no `--maxfail`, with `PYTHONPATH=<extract>/src` | exit 1, 1 failed (the assistant-enrichment node above), 902 passed |

The first baseline attempt failed at collection because my archive omitted `tools/`. I re-extracted the full tree and reran, and the table row above is that rerun.

### Process disclosure

- I ran every pytest process sequentially, against one database, using temporary schemas. No live external call was made.
- Two reads went beyond the isolation rule:
  - A `git show --stat` printed file names under `.scratch/pilot-roadmap/implementor/`. I did not open any of them.
  - A repo-wide `grep` for stale documentation anchors printed truncated lines from `.scratch/` review, validation and implementor files. My path filter did not match them. I stopped there, opened nothing further, and did not use those lines for any verdict.
- Every conclusion above comes from the spec, the handoff, the code and my own test runs. I re-derived the documentation-anchor check from `docs/` and `implementation-roadmap/` alone.
- My runs may have touched git-ignored caches such as `.pytest_cache` and `.ruff_cache`. I wrote no tracked file. The tracked `.scratch/pilot-roadmap/orchestration-state.md` and the untracked `issues/02-pilot-configuration.md` changed during the review; I did not edit them.
