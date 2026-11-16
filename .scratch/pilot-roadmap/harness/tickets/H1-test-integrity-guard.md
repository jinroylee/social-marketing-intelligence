# H1 — Test-integrity guard and check record

Harness ticket (harness v2 section 5). Does not count toward the 45 specs or the 10-ticket checkpoint.
Changes protected files (tools/check.py): close requires the product owner's sign-off (section 6).

## Objective
Make the shared check refuse diffs that weaken tests or change the gate without approval, and make the
recorded full run a trustworthy, script-written record that agents cite instead of rerunning the suite.

## Requirements
1. A test-integrity guard, run by `uv run --locked python tools/check.py` (and runnable alone), that compares the
   working tree (or a given commit range) against a base and FAILS when the diff, in test files:
   a. removes an assertion or weakens one (for example `assert x == 1` → `assert x`, removed `pytest.raises`,
      narrowed parametrization, deleted test functions);
   b. adds `skip`, `skipif`, `xfail`, `pragma: no cover`, `type: ignore`, or a broad `except` (`except:`, `except Exception`, `except BaseException`);
   c. changes `conftest.py`, `tools/check.py`, CI configuration, or agent configuration (`AGENTS.md`, `CLAUDE.md`,
      `.claude/`, `.codex/`, agent settings) without an approval.
   Approval mechanism: an explicit, reviewable approval recorded in the repository (for example a tracked approvals
   file naming the path and commit/ticket) that an agent cannot grant silently; document how the product owner grants it.
   The failure message names the file, line and rule, and says how to remediate.
2. The base for the guard: default the ticket baseline / merge-base given on the command line or from the environment
   variable the guard documents; with no base, compare against `HEAD~1`.
3. The check record: a repository tool (replacing the interim `.scratch/pilot-roadmap/tools/check_record.py`) that runs the
   full shared check once for a clean committed SHA and writes JSON with: SHA, exit code, test counts (Python
   passed/failed/errors/skipped/xfailed; Node pass/fail), duration, log path (and a log hash). It refuses to record a dirty tree.
4. The recorded full run does not use `--maxfail=1`: every failure appears in the log and the counts.
5. Tests for the guard covering each rule in 1a–1c, an allowed (approved) change, and a clean diff; tests for the record.
6. Docs: `docs/development.md` (and the relevant AGENTS.md) describe the guard, the approval mechanism and the record.

## Out of scope
Per-role worktrees (H2); docs-freshness and registries (H3); new lint rules (H5).
