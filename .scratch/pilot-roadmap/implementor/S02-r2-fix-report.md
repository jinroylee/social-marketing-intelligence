# S02 correction round 2

This correction restores named startup diagnostics, valid filesystem paths, consumer-specific limits and read-only startup without unused payload storage. It addresses only accepted findings S02-R2-F1 through F4 and preserves the round-1 recursion and parsed-option fixes.

Status: all four accepted findings corrected, committed and verified; final independent review pending.
Task: `task_b9521c4590c7`.
Dispatch: `ctx_65625dfe6f79`.
Correction starting HEAD: `2df4e64`.
Product base: `ec98105`.

## Findings addressed

### S02-R2-F1

Separated file reading, byte-size rejection, TOML decoding/parsing and owner validation. Only the narrow decoding/parsing handler catches `ValueError` and `RecursionError`. This normalizes Python integer-conversion guard failures without swallowing the existing `configuration_too_large` or named owner errors. The 65,537-byte read and 65,536-byte maximum remain unchanged. Python's integer guard remains enabled.

`test_integer_conversion_failure_is_sanitized_at_shipped_boundaries` uses a sub-64-KiB 5,000-digit port value through the loader and both shipped CLI subprocesses. It checks exit 1, `configuration_unreadable` with the configuration prerequisite, and absence of traceback, raw error, input echo and input path. Existing malformed, oversize-file and recursion tests remain intact.

Before the correction:

```text
ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
Could not start local review. Check the port and reviewer name.
{"status": "failed", "code": "invalid_input"}
```

All three new boundary cases now pass in the 87-case configuration selection.

### S02-R2-F2

Added a path-specific validator for `local.evidence_dir`, `offline.manifest` and route `fixture`. It preserves string/nonblank/control checks and removes the unrelated 200-character label cap. Identifier/reference bounds remain unchanged. Relative-base resolution and effective canonical paths/digests are preserved.

`test_long_filesystem_paths_reach_shipped_composition` exercises six long-path file/override cases through the real parsers. It checks resolved evidence/manifest/fixture paths and equivalent relative/absolute file-setting digests. `test_deep_cwd_default_evidence_path_reaches_database_operation` runs from a path longer than 320 characters without an evidence flag. It reaches the expected unreachable loopback database boundary instead of a label error. Nine invalid-path cases and the short-identifier test retain the prior validation guarantees.

Before the correction, the six long-path cases stopped with `invalid_text` and the deep-cwd case reported:

```text
E   AssertionError: assert 'invalid_text' == 'database_error'
```

The long-path and deep-cwd cases now pass. The database-bound probe uses only loopback port 1 with a one-second timeout, not a provider.

### S02-R2-F3

Validate supplied numeric limits once. General ingestion starts from `RunLimits()` defaults, while the task route starts from its own `OfflineRoute` defaults and replaces only supplied keys. Existing task-owner validation/hard caps remain authoritative. The CLI passes the complete validated general limits object to ingestion so a configured page bound is retained.

`test_partial_limits_preserve_each_consumers_omitted_defaults` covers omitted/empty limits, requests/pages/bytes-only settings and an explicit record override. A requests-only table now gives task records 10 and ingestion records 100. The hard-cap test still rejects task records 101. The public admission/storage test checks saved task limits, immutable earlier admissions, and the actual ingestion run's page limit through `EvidenceStore.run`.

Before the correction:

```text
E   AssertionError: assert 100 == 10
```

An additional public run check during F3 verification showed that rebuilding limits in the CLI discarded `max_pages`:

```text
E   assert 10 == 2
1 failed, 86 deselected in 0.71s
```

Passing `config.limits` fixes that same consumer handoff. The complete configuration file now passes with both the task record and persisted ingestion page assertions.

### S02-R2-F4

`PilotComposition.db` now exposes the shared database directly. Its bounded cached `evidence` and `runner` properties initialize storage only when an explicit evidence/ingestion operation requests them. Readiness and worker construction obtain the database directly; the worker retains its configured root. The CLI no longer accesses rooted storage for app/database construction, task inspection, migration, readiness or unrelated read operations. Actual ingestion/import/resume/replay/evidence cleanup and workers keep their configured storage requirements. No evidence-owner constructor or persistence implementation changed.

The regression cases cover missing and occupied roots through direct composition/readiness, the real configuration-free server up to `make_server`, and inspection/migration/readiness CLI paths. They assert no new directory and unchanged occupied-file contents. `test_ingestion_and_worker_use_configured_roots_and_preserve_admitted_limits` executes actual fixture ingestion and a task worker against real PostgreSQL on two configured roots, verifies retained files and a usable update, and reopens unchanged earlier scope/limits. Existing exact-profile-secret and offline-gate tests also pass.

Before the correction:

```text
E   AssertionError: assert True is False
E   FileExistsError: [Errno 17] File exists
Could not start local review. Check the port and reviewer name.
```

The storage cases now pass without general lazy-service infrastructure or a domain persistence rewrite. Development/architecture docs and the local module instructions describe the new database/storage access boundary.

## Files changed

The final `git diff --stat 2df4e64..HEAD` is reproduced below.

<!-- FILES_STAT_START -->
```text
 .../pilot-roadmap/implementor/S02-r2-fix-report.md | 126 ++++++++++++
 .../pilot-roadmap/issues/02-pilot-configuration.md |  10 +
 docs/architecture.md                               |   2 +-
 docs/development.md                                |   6 +-
 src/smi_ingestion/cli.py                           |  21 +-
 src/smi_review/configuration/AGENTS.md             |   2 +
 src/smi_review/configuration/composition.py        |  26 ++-
 src/smi_review/configuration/settings.py           |  30 ++-
 tests/test_pilot_configuration.py                  | 212 +++++++++++++++++++++
 9 files changed, 404 insertions(+), 31 deletions(-)
```
<!-- FILES_STAT_END -->

## Commands run and results

All suites ran sequentially. The full suite uses real PostgreSQL and simulated external source/model I/O. No provider secrets or live calls were used. No existing test was weakened, skipped or marked xfail.

| Exact command | Result |
| --- | --- |
| `uv run --locked pytest -q tests/test_pilot_configuration.py -k 'integer_conversion or long_filesystem or deep_cwd or path_validation or partial_limits or unused_storage or without_payload_storage or non_evidence_cli or configured_roots' --tb=line` before implementation | 22 failed, 16 passed, 49 deselected in 1.00s |
| Same selected cases with `--tb=short --maxfail=1` after the four initial corrections | 38 passed, 49 deselected in 1.73s |
| `uv run --locked pytest -q tests/test_pilot_configuration.py -k configured_roots --tb=short --maxfail=1` while verifying full general-limit propagation | Reproduced the dropped page bound, 1 failed / 86 deselected; corrected at the CLI consumer |
| `uv run --locked pytest -q tests/test_pilot_configuration.py --tb=short --maxfail=1` on the final implementation | 87 passed in 9.58s; includes every round-1 and S02 acceptance regression |
| `uv run --locked python tools/check.py --static` | Passed Ruff, documentation links, physical ERD coverage and instruction symlinks |
| `uv run --locked python tools/check.py` | Passed lint, documentation/ERD/instruction checks, real PostgreSQL preflight and **998 tests in 668.45s**, exit 0; one full run |
| `git diff --check` | Passed |

The initial selected-case failure output and successful verification logs remain locally under `.scratch/pilot-roadmap/implementor/S02-r2-regressions-before.log`, `S02-r2-regressions-after.log`, `S02-r2-configuration.log` and `S02-r2-shared-check.log`. This report embeds the key outputs; only product, issue and fix-report paths are staged as instructed.

## New commit SHAs

- `84d300eb4802a97245078db0be7d2287d09ef41e` records the reproducing tests and issue correction scope before implementation.
- `6412bc5f9b7b5dbae0756594074a5efab34a1e12` implements all four accepted corrections and aligns the composition documentation.

The following completion-evidence commit records this report and the resolved issue. No push was performed.

## Remaining concerns

The single complete shared check passed. No accepted finding remains unaddressed; independent final review/validation remains the coordinator's next step. Actual evidence operations still require usable configured storage; composition and unrelated reads no longer do. There are no business schema, provider contract, activation, rate, simulated-model expansion or generated-roadmap changes.

Fix Root Causes shaped the separate parser/path boundaries, per-consumer defaults and removal of eager storage access. Test Behavior, Not Implementation shaped the real CLI/subprocess, persisted-run, admission and filesystem assertions. The changes retain existing domain owners and the round-1 parsed-destination handoff.
