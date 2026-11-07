# S01 review handoff — round 2

Prepared by the orchestrator. Neutral facts only: what the specification requires, what changed and what evidence exists. Verify everything yourself.

## Scope under review

- Specification: [`implementation-roadmap/specs/01-stable-verification-clock.md`](../../../implementation-roadmap/specs/01-stable-verification-clock.md)
- Branch `integration/pilot-roadmap`. Cumulative commit range `f73d93f..7a112c9`: `8615415` changes tests, fixtures and docs; `6db209f` is the completion-record commit; `7a112c9` is a documentation-alignment correction to `docs/user-guide.md`, `docs/roadmap.md`, `implementation-roadmap/source/gap-analysis.md.tmpl` and its regenerated `implementation-roadmap/gap-analysis.md`.
- Review the whole cumulative product diff with `git diff f73d93f..7a112c9 -- . ':!.scratch'`. Paths under `.scratch/` are tracking/evidence artifacts and are out of scope, apart from the evidence copies listed below.

## Acceptance criteria

These are the spec's S01-A01..A05, refined at the plan gate. The refinements may only make the criteria stricter.

1. **S01-A01:** keep the full no-`--maxfail` inventory against real PostgreSQL, with the exact command, exit code, counts, every failing test ID, and each failure classified as clock-aging or other. Non-clock failures are filed against their owner, never masked.
2. **S01-A02:** every inventoried clock-aging failure passes by converting fixtures, with assertions and product policies preserved. `src/` is entirely unchanged, so no freshness, retention or window constant changed.
3. **S01-A03:** the converted clock-sensitive subset passes on real PostgreSQL both normally and with the helper base shifted by +90 days (`SMI_TEST_CLOCK_SHIFT_DAYS=90`). Both runs are nonempty and meaningful. Relative capture, retention, seven-day-window and accounting fixtures keep their relationships. Exact commands and counts are recorded.
4. **S01-A04:** stale-capture and unknown-capture cases still report explicit limitations through the public query and assistant journeys. Negative retention, expiry and seven-day-window cases are preserved. Only time inputs are patched, never business outcomes.
5. **S01-A05:** `uv run --locked python tools/check.py` exits 0 against real PostgreSQL, with no new skips, xfails, deselection or removed assertions. `docs/development.md` reflects the actual result, the helper, the shift/selection command and the exact unbounded inventory command, and the old limitation is removed only after the passing run.

## Product-owner constraints in force

Decided before implementation. They are binding refinements.

- The clock helper is test-only. It captures one real aware-UTC session base, applies the configured shift once, and gives each test an independent mutable clock. The suite must not be frozen on a fixed old date.
- Prefer existing public `clock=` injection. Any remaining binding of module-local `datetime` must be an explicit allowlist, with no scan-and-patch and no global standard-library replacement. Bindings are restored after every test, including on exceptions. Datetime construction, parsing, timezones and type checks keep working.
- Keep a narrow default-clock (unbound) contract check. Time-dependent negative tests must not become inert. Intentional clock disagreements stay covered: `SourceDependencies.reconcile` uses the later of the supplied time and the ingestion wall time.
- Explicit calendar, DST and historical-window scenarios keep their controlled instants. All wall-clock-sensitive fixture categories are converted, not only the failing test. The shifted subset must exercise fresh/stale/unknown capture, retention/expiry, rolling seven-day accept/reject, and active/inactive accounting admission with counted external calls, including behavior on both sides of each boundary.
- Expiry sleeps become controlled-clock advancement. Synchronization, liveness, backoff and monotonic waits must not. Database-clock expiry uses SQL-relative intervals, and `EvidenceStore.expire` still runs its real SQL `now()` predicate. The PostgreSQL server clock, schema defaults and retention policy are not touched.
- Subprocess and CLI tests are not controlled-shift evidence.

## Implementation summary (facts)

- New test support package `tests/support/` (`clock.py`, `__init__.py`, `AGENTS.md` plus `CLAUDE.md` symlink): a relative-date helper and mutable clock.
- `tests/conftest.py`: per-test clock fixtures and an explicit allowlist that binds module-local time inputs.
- `pyproject.toml`: pytest markers registered (`clock_sensitive`, `unbound_clock`, `process_clock`).
- New `tests/test_verification_clock.py`: boundary checks.
- Fixture conversions in 17 existing test modules.
- `docs/development.md` updated.
- `docs/user-guide.md`, `docs/roadmap.md` and the roadmap gap-analysis template were brought in line with the new verification baseline. The template output was regenerated with `implementation-roadmap/source/build_plan.py` and `write_sequence.py`.
- `git diff --exit-code f73d93f..7a112c9 -- src` reports no change to `src/`.

Changed files outside `.scratch/`, from `git diff --stat f73d93f..7a112c9 -- . ':!.scratch'`: 28 files, 410 insertions, 81 deletions. They are `docs/development.md`, `docs/user-guide.md`, `docs/roadmap.md`, `implementation-roadmap/source/gap-analysis.md.tmpl`, `implementation-roadmap/gap-analysis.md` (generated from the template), `pyproject.toml`, `tests/conftest.py`, the 4 files under `tests/support/`, `tests/test_verification_clock.py`, and `tests/test_{alert_investigations,assistant,assistant_enrichment,cost_admission,cost_reconciliation,costs,criteria_interpretation,live_discovery,live_recent,monitoring_promotion,pipeline,publications,ranked_recommendations,semantic_alerts,supplementation,task_lineage}.py`.

Blast radius: pytest infrastructure and fixtures, marker registration and development documentation. Production code, schemas, SQL and UI are not changed.

## Verification evidence reported by the Implementor (reproduce what you need)

| Command | Reported result |
| --- | --- |
| `uv run --locked pytest -q --tb=short` on the baseline `f73d93f` (no `--maxfail`) | exit 1: 1 failed, 902 passed. The only failure is `tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns`, classified clock-aging. Log: `S01-evidence/S01-baseline-inventory.log` |
| `uv run --locked pytest --collect-only -q -m 'clock_sensitive and not unbound_clock and not process_clock'` | 332 selected of 911 |
| `SMI_TEST_CLOCK_BASE=2026-11-07T03:08:05.532456+00:00 SMI_TEST_CLOCK_SHIFT_DAYS=0 uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short` | 332 passed, 579 deselected |
| The same command with `SMI_TEST_CLOCK_SHIFT_DAYS=90` | 332 passed, 579 deselected. `S01-evidence/S01-clock-evidence-check.log` shows the same node IDs with exactly a 90-day difference in the effective base |
| `uv run --locked python tools/check.py` at `6db209f` | exit 0: 911 passed in 620.99s. Log: `S01-evidence/S01-shared-check.log` |
| `uv run --locked python tools/check.py` at `7a112c9` | exit 0: 911 passed |
| `python implementation-roadmap/source/verify_plan.py --frontier` at `7a112c9` | passes |
| `git diff --exit-code -- src` | exit 0 |

Evidence copies are in [`S01-evidence/`](S01-evidence/).

## Operational notes for running checks

- Files under `implementation-roadmap/` other than `source/` are generated (see `implementation-roadmap/README.md`). Changes to them must come from `source/` plus regeneration.

- PostgreSQL is running locally (compose default, `127.0.0.1:6543`). Tests use temporary schemas.
- **Run test commands one at a time, never in parallel.** Application advisory-lock keys are database-scoped, so concurrent pytest processes against the same database interfere even across schemas. No other agent is running tests during your review.
- The full suite takes about 10 minutes and the clock subset about 4 minutes per mode. Targeted runs are fine.
- Live external providers stay simulated. Do not make live calls.
