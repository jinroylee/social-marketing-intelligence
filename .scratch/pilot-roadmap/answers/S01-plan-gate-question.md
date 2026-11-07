# S01 plan gate — Implementor question (msg msg_8245b0124972)

# S01 plan gate

The goal is a complete, attributable baseline whose eligibility assertions do not age with the calendar. Branch `integration/pilot-roadmap` was created from `f73d93f`. The claimed issue is `.scratch/pilot-roadmap/issues/01-stable-verification-clock.md`. No application code or test fixture has changed.

## Complete inventory

After `docker compose up -d --wait postgres` and a successful real PostgreSQL preflight, `uv run --locked pytest -q --tb=short` completed without `--maxfail`. It exited 1 with `1 failed, 902 passed in 608.13s`. The only failure is `tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns`, at line 261. A fixed `2026-10-01` capture now produces `stale_published_information` where the fresh-input scenario expects no gap. This is clock-aging. There are no observed non-clock failures to file or to prevent S01-A05.

## Acceptance criteria for approval

1. S01-A01. Retain the full real-PostgreSQL inventory, exact command and exit code, all failing test IDs, and clock-aging versus other classifications. File any non-clock failures against their owner and do not mask them.
2. S01-A02. Make every inventoried clock-aging failure pass through fixture conversion, preserving assertions and product policies. Keep `src/` entirely unchanged, which also proves no freshness, retention, or window constants changed.
3. S01-A03. Run the converted clock-sensitive public-operation subset on real PostgreSQL with `SMI_TEST_CLOCK_SHIFT_DAYS=90`. Relative capture, retention, seven-day-window, and accounting fixtures must retain their relationships and pass. Record exact commands and counts.
4. S01-A04. Keep explicit stale and unknown capture limitations through public query and assistant journeys. Preserve negative retention, expiry, and seven-day-window cases. Patch time inputs only, never business outcomes.
5. S01-A05. Make `uv run --locked python tools/check.py` pass against real PostgreSQL, then replace the documented baseline limitation with the helper, shift command, unbounded inventory command, and actual result in `docs/development.md`.

## Questions and architecture choices

1. Do you approve a per-test shared UTC clock, with a session base captured once and shifted by `SMI_TEST_CLOCK_SHIFT_DAYS`, plus an autouse fixture that binds an explicit list of the existing module-local Python `datetime` consumers to it? This avoids adding a production clock API and keeps source captures, policy checks, query freshness, accounting admission, and default reopened owners aligned. The narrower alternative is opt-in freezing at each changed test, which changes fewer default clocks but requires every cross-owner journey to bind all clocks correctly. I recommend the shared test-only binding. Existing explicit production clock injection remains in use and can override the shared default.
2. Do you approve keeping explicitly dated schedule, DST, and historical-window scenarios on their existing controlled instants, while shifting the relative fixtures in the marked `clock_sensitive` subset by 90 days? Their asserted calendar dates are part of their contracts, and changing them mechanically would change the scenario. The shifted subset will include meaningful relative freshness, retention, rolling-window, accounting, and public-journey checks, rather than merely rerunning unchanged fixed timestamps.
3. Do you approve replacing wall-clock expiry sleeps with advancement of the controlled Python clock for independent source/KB lifecycle reads, and using relative SQL intervals for the fixture that exercises PostgreSQL's own `now()` expiry? PostgreSQL itself will remain on its real clock. This preserves the distinct Python and database boundaries without time-travelling the server or changing expiry policy.

## Approach

Add `tests/support/clock.py` with an aware UTC base, `days_ago` and retention-relative constructors, a small callable mutable clock, and a scoped `datetime` binding helper. Expose fresh per-test clocks from `tests/conftest.py`, with an explicit list of current Python time consumers. Convert wall-clock-dependent freshness, retention, seven-day-window, accounting-period, and final-attestation fixtures to the shared time inputs. Give the enrichment publication helper an optional capture time so the fresh scenario uses one day ago while the stale scenario retains its strict threshold. Add public query checks for fresh, stale, and unknown capture times. Preserve all existing public-operation assertions and deterministic historical-calendar tests. Verify converted groups, run the marked subset with the base shifted 90 days, run the complete shared check, update development documentation, and commit the ticket with the coordinator-owned orchestration state included as-is.

Please return the Answerer's decisions and explicit plan approval before implementation begins.
