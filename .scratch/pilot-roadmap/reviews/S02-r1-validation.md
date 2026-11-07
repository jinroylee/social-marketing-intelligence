# S02 validation — round 1

## Verdict

**ACCEPTED FINDINGS: S02-R1-F1, S02-R1-F2**

Counts: **1 ACCEPT / 1 PARTIALLY ACCEPT / 0 REJECT**. Both are minor, reproducible S02 contract failures. F2's proposed option of disabling abbreviations would itself break demonstrated legacy behavior; use the modified correction below. No additional Validator finding is raised.

Scope: branch `integration/pilot-roadmap`, HEAD `09d61d3`, product diff `7a112c9..09d61d3` excluding `.scratch`. I read the specification, neutral handoff, reviewer report, changed product code/tests/docs and relevant callers. The prohibited orchestration/implementor/answer/issue/dispatch files and secret files were not opened. This report is the only repository file I changed; probes used temporary files outside the repository, and external I/O remained simulated or intercepted.

## Per-finding judgments

### S02-R1-F1 — ACCEPT

- **Requirement:** S02-A01 and its binding handoff refinement require bounded TOML parsing and sanitized named startup errors, including no raw parser exception.
- **Location:** `src/smi_review/configuration/settings.py:138–146`; error boundaries in `src/smi_review/server.py:129–134` and `src/smi_ingestion/cli.py:339–345`.
- **Independent evidence:** I wrote `"version = 1\nx = " + "[" * 30000 + "0" + "]" * 30000 + "\n"` to a temporary TOML file. Its size was **60,018 bytes**, below 65,536. `PilotConfig.load` raised `RecursionError`. Both `python -m smi_review --config PATH` and `python -m smi_ingestion.cli --config PATH readiness` exited **1**, emitted a traceback containing `RecursionError`, and omitted `configuration_unreadable`. The temporary input path was absent from the captured output.
- **Reasoning:** The byte bound does not bound parser recursion. `load` catches OS, Unicode and TOML syntax errors but not this parser failure, and neither CLI catches `RecursionError`. Although startup still stops before composition, the observed diagnostic violates an explicitly enumerated criterion. Catching this specific exception at the existing parse boundary is a small, justified MVP fix; there is no need for a separate parser, custom depth scanner or generic exception catch.
- **Correction:** Accept the reviewer's targeted `RecursionError` handling and regression case, with verification through both shipped entry points.

### S02-R1-F2 — PARTIALLY ACCEPT

- **Requirement:** S02-A05 preserves existing CLI behavior; the binding precedence constraint requires explicit flags to override the file while omitted parser defaults preserve it. Overrides must still validate and update the effective digest.
- **Location:** `src/smi_review/configuration/entrypoints.py:19–20`, used by scalar overrides, live gates, ingestion limits and DSN selection; parsers in `src/smi_review/server.py` and `src/smi_ingestion/cli.py`.
- **Independent evidence:** I invoked the actual CLI parsers and replaced only `compose` with a capture-and-stop function, before any database/provider operation. With all three keyword gates true in the file, the full negative flag yielded `(enabled, operation_authorized, source_use_authorized) = (False, True, True)`, while the accepted abbreviation `--no-enable-live` yielded **`(True, True, True)`**. Without a file, full positive flags yielded `(True, True, True)`, but `--enable-live --authorize-live-op --authorize-source-use` yielded **`(False, False, True)`**. I also executed the tracked pre-S02 CLI from `7a112c9` in memory with its worker replaced: those same abbreviations yielded **`(True, True, True)`**, exit 0.
- **Further evidence within the same finding:** On the actual review-server parser, a file setting port 1234 and actor `file-reviewer` plus `--port 4567 --actor override-reviewer` produced the requested overrides. Accepted abbreviations `--por 4567 --act override-reviewer` silently retained **1234 / `file-reviewer`**. This is shared override detection, not a boolean-only issue. The full and abbreviated negative live flags also produced different effective digests.
- **Reasoning:** The raw-argv exact-name scan disagrees with argparse's accepted option syntax. Silently ignoring an explicit disable or selected actor/port is worth fixing within S02 even though other live guards remain. However, setting `allow_abbrev=False` would reject forms that demonstrably worked before S02, contradicting the same compatibility requirement.
- **Modified correction:** Preserve accepted unambiguous abbreviations and derive explicit presence from parsing, rather than exact spelling in raw argv. The reviewer's parsed-state alternative is suitable. Correct all uses of the shared explicitness check across both entry points; do not add only a special case for `--no-enable-live` or disable abbreviations.

## Implementor instructions

1. **F1:** In `PilotConfig.load` (`src/smi_review/configuration/settings.py`), include `RecursionError` in the existing parser-error exception tuple and retain `ConfigurationError('configuration_unreadable') from None`. Preserve the current 64 KiB read bound and `configuration_too_large` behavior.
2. **F1 verification:** Extend `tests/test_pilot_configuration.py` with the bounded nested TOML above. Assert the loader's named error and exit 1 with the named diagnostic through both shipped entry points. Assert no traceback, raw parser exception, input contents or input path is printed. Existing malformed/oversize/secret tests must continue passing. No provider or database call is needed for this regression.
3. **F2:** Change the parser-to-configuration handoff in `src/smi_review/server.py`, `src/smi_ingestion/cli.py` and `src/smi_review/configuration/entrypoints.py` so it reliably distinguishes omitted options from explicitly parsed values, including `False`, without depending on full option spelling. Preserve existing command-specific actor/default/environment behavior in configuration-free mode, independent live gates, the offline worker's disabled live execution, owner validation and effective digest calculation. Apply this consistently to current scalar, gate, limit and DSN presence checks.
4. **F2 verification:** Drive the real parsers, stopping before I/O where appropriate. Compare full and abbreviated flags for (a) a file-enabled route's explicit negative override, (b) legacy positive live gates, and (c) file-backed review port/actor overrides. Equivalent spellings must yield equal effective settings and digests; explicit changes must differ from the omitted case. An invalid abbreviated override such as `--por -1` must receive the same named validation failure as `--port -1`. Retain tests proving omitted defaults preserve the file and live authorities remain independent.
5. Keep changes within these S02 boundaries. No business schema, live call, automatic setup, expanded simulation or direct edit of generated `implementation-roadmap/` files is required. Run relevant configuration tests and then `uv run --locked python tools/check.py`, one suite at a time.

## Commands run

All commands ran from the repository root; test suites were not run concurrently.

| Command / probe | Independent result |
| --- | --- |
| `orca skills get orchestration`; required `orca orchestration check` and heartbeat commands | Worker guide read; no coordinator redirect at checkpoints |
| `git rev-parse --short HEAD`; `git branch --show-current` | `09d61d3`; `integration/pilot-roadmap` |
| `git diff --stat 7a112c9..09d61d3 -- . ':!.scratch'` and focused per-file diffs | 29 product files, 1,448 insertions, 89 deletions; scratch-only commits excluded |
| Explicit `cat`/`sed`/`nl` reads of the three allowed review/spec inputs and tracked code/tests/docs; `git ls-files '*AGENTS.md' ...`; targeted `git grep` | Confirmed the relevant contracts, implementation, tests and local instructions |
| `git status --short --untracked-files=no` | Only the pre-existing orchestrator tracking-file modification was listed before report creation; its contents were not opened |
| `git diff --check 7a112c9..09d61d3 -- . ':!.scratch'` | Exit 0 |
| `uv run --locked python -` with inline temporary-file, subprocess and `unittest.mock.patch` probes described above | Reproduced F1 through loader and both CLI modules; reproduced F2 through both real parsers and confirmed pre-S02 abbreviation compatibility. No provider operation ran, and no environment-variable values were printed |
| `uv run --locked python tools/check.py` | Exit 0: Ruff, documentation/ERD/instruction-symlink checks and PostgreSQL preflight passed; **946 tests passed in 660.08 seconds** |

The full shared check includes `tests/test_pilot_configuration.py`; no separate concurrent pytest command was started. A passing existing suite does not cover the two failures demonstrated by the additional probes.
