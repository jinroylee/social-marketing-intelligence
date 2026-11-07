# Development verification

Run the same check command used by CI:

```bash
uv sync --locked
uv run --locked python tools/check.py
```

The command runs Ruff correctness/syntax lint, validates local product-document links, physical ERD table coverage and relative instruction symlinks, checks PostgreSQL connectivity once, then runs pytest with bounded failure output. Tests use temporary schemas and remove them after execution.

Start the local database with `docker compose up -d --wait postgres`, or configure `SMI_TEST_DATABASE_URL` for another development/test PostgreSQL instance. Failed preflight produces one sanitized actionable message and stops before database-dependent tests.

Use `uv run --locked python tools/check.py --static` for lint and documentation checks without PostgreSQL. Test prerequisites are deliberate; a missing database is a failed check rather than a silently skipped test suite.

The [CI workflow](../.github/workflows/checks.yml) runs on pushes and pull requests, provides PostgreSQL 16 and invokes this same command with locked dependencies. The configured workflow becomes active when the change is pushed to the repository. Branch-protection requirements remain repository hosting configuration.

## Relative fixture time

The [shared test clock](../tests/support/clock.py) captures one aware UTC session base. Each test receives an independent mutable `verification_clock`. Relative captures, retention deadlines, rolling windows, accounting periods, and attestations use that base. Existing explicitly injected calendar and DST clocks keep their original instants.

`tests/conftest.py` binds an explicit allowlist of module-local Python `datetime` inputs. Those bindings also reach threads and reconstructed owners and restore after each test. Use existing public `clock=` injection for an owner under test. Advance `verification_clock` to exercise an eligibility deadline. Monotonic transport limits, synchronization waits, filesystem age, and PostgreSQL server time keep their real clocks.

Run the converted behavioral subset normally and with its base shifted 90 days.

```bash
uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short
SMI_TEST_CLOCK_SHIFT_DAYS=90 uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short
```

The verbose session header records the unshifted base, day offset, and effective base. To compare two runs from exactly the same instant, set `SMI_TEST_CLOCK_BASE` to a real aware UTC instant captured for that verification run and reuse it in both commands. The default always captures the current instant. The day offset applies once.

Run these commands sequentially against one database. Separate test schemas share PostgreSQL session advisory locks keyed by workspace and topic, so parallel suite processes can interfere.

The subset includes fresh, stale, and unknown source captures, expiry and permanent withholding, rolling seven-day acceptance and rejection, and accounting admission before, within, and after its period with counted simulated external calls. Fixed historical cases also provide regression coverage. Their unchanged timestamps alone do not establish shifted eligibility behavior.

`unbound_clock` checks exercise the real default Python clock. `process_clock` checks exercise subprocess or CLI boundaries, which do not inherit pytest bindings. Both remain in the complete shared check and are excluded only from controlled-shift evidence. Database expiry fixtures use SQL-relative intervals and still execute `EvidenceStore.expire` against PostgreSQL's actual `now()` predicate.

## Complete failure inventory

To list every failure before a fixture conversion, run the whole suite without `--maxfail`.

```bash
uv run --locked pytest -q --tb=short
```

Retain every failing node ID and classify it as clock-aging or another defect. The shared check keeps its bounded failure output for routine local and CI verification.

## Verified baseline

On 2026-11-07, `uv run --locked python tools/check.py` passed lint, documentation consistency, real PostgreSQL preflight, and all 911 tests. The normal and +90-day controlled-clock selections each passed all 332 selected tests from the same recorded real UTC base. The full shared check includes the separate default-clock, subprocess, CLI, historical-calendar, and DST cases. No product freshness, retention, or window policy changed.

These results describe that verification run. Rerun the commands against the current code and database before reporting a new baseline.
