# S02 correction round 1

This correction makes explicit CLI overrides reliable for operators using accepted abbreviations and keeps deeply nested configuration errors sanitized. The changes address only the Validator's accepted F1 and modified F2 corrections.

Status: both accepted findings corrected, committed and verified; independent review pending.
Task: `task_38b1dc852709`.
Dispatch: `ctx_9795118a24cf`.
Correction starting HEAD: `2fc2f41`.
Product base: `09d61d3`.

## Findings addressed

### S02-R1-F1

Added only `RecursionError` to the existing `PilotConfig.load` parser-error tuple. The loader still reads at most 65,537 bytes, rejects files above 65,536 bytes with `configuration_too_large`, and emits `ConfigurationError('configuration_unreadable') from None` for the accepted parser failure. No scanner, alternative parser or generic exception handler was added.

`test_parser_recursion_is_sanitized_at_loader_and_shipped_entrypoints` writes the exact 60,018-byte nested input from the Validator. Its three cases exercise the loader and the actual `python -m smi_review` and `python -m smi_ingestion.cli ... readiness` subprocesses. Both commands must exit 1 with the named diagnostic. The tests reject tracebacks, `RecursionError`, input contents and the input path in output. The regression needs no provider or database operation.

Before the correction, all three cases failed. Representative proof output was:

```text
E   RecursionError: maximum recursion depth exceeded
```

After the correction, all three cases pass within the 14-case regression selection and 49-case configuration file.

### S02-R1-F2

Both shipped parsers now use `PilotArgumentParser`, which records canonical destinations when scalar or boolean options are parsed. Individual markers survive argparse's global/subcommand namespace merge; the completed namespace exposes an immutable set of explicit destinations. The configuration handoff uses this parsed set for scalar, gate, limit and DSN decisions. The raw-argv spelling scan and its old helper parameter were removed from every caller.

Accepted unambiguous abbreviations remain enabled. Explicit false values stay distinguishable from omitted defaults, and standard argument values, command-specific actor defaults and environment defaults remain intact. Configuration validation and digest calculation are unchanged. This fixes the parser/configuration disagreement at its source rather than adding spelling aliases or weakening authority checks.

The real-parser regressions stop at the public composition boundary before I/O. They compare full and abbreviated forms for:

- Each of the three independent negative live gates with a file enabling all gates.
- Legacy positive live gates without a file.
- File-backed review port and actor overrides, including matching invalid `--port -1` / `--por -1` diagnostics.
- Both review operator booleans.
- Ingestion DSN, schema, evidence directory and request/record/byte limits across global and subcommand options.
- Configuration-free builder, marketer and assistant actor defaults with environment-provided connection/schema/evidence settings.

Equivalent spellings must produce the same effective values and digest. Explicit changes must differ from omission. The existing hand-built namespace test now drives the real review parser while retaining its default-preservation, explicit actor/gate, digest and invalid-bound assertions.

Before the correction, eight abbreviation cases failed in addition to F1. Representative proof output was:

```text
E   AssertionError: assert (1234, 'file-reviewer') == (4567, 'override-reviewer')
E   AssertionError: assert False is True
E   AssertionError: assert (None == 'postgresql://test:test-only@127.0.0.1:6544/override')
11 failed, 3 passed, 35 deselected in 0.57s
```

The URL in that proof is a fictional test input; the capture stops before any connection. After the correction, the same selected cases report:

```text
14 passed, 35 deselected in 0.91s
```

The first correction attempt recorded boolean actions but missed argparse's default scalar action. The real-parser scalar test caught that omission. The final implementation selects both action types through the public `add_argument` hook; all regression assertions remain in place.

## Files changed

The following is the final `git diff --stat 2fc2f41..HEAD`. The scratch-only starting commit is excluded by that range.

<!-- FILES_STAT_START -->
```text
 .../pilot-roadmap/implementor/S02-r1-fix-report.md | 106 ++++++++++++++
 .../pilot-roadmap/issues/02-pilot-configuration.md |  13 ++
 docs/development.md                                |   4 +-
 src/smi_ingestion/cli.py                           |   6 +-
 src/smi_review/configuration/AGENTS.md             |   2 +
 src/smi_review/configuration/entrypoints.py        |  54 +++++--
 src/smi_review/configuration/settings.py           |   2 +-
 src/smi_review/server.py                           |   6 +-
 tests/test_pilot_configuration.py                  | 163 +++++++++++++++++++--
 9 files changed, 323 insertions(+), 33 deletions(-)
```
<!-- FILES_STAT_END -->

## Commands run and results

Every pytest process ran sequentially. PostgreSQL-backed tests used the real local development service; external source/model boundaries remained simulated.

| Exact command | Result |
| --- | --- |
| `uv run --locked pytest -q tests/test_pilot_configuration.py -k 'parser_recursion or parsed_flag or command_defaults' --tb=line` before implementation | 11 failed, 3 passed, 35 deselected in 0.57s, reproducing both accepted findings |
| `uv run --locked pytest -q tests/test_pilot_configuration.py -k 'parser_recursion or parsed_flag or command_defaults' --tb=short --maxfail=1` after correction | 14 passed, 35 deselected in 0.91s |
| `uv run --locked pytest -q tests/test_pilot_configuration.py --tb=short --maxfail=1` | 49 passed in 8.99s, including existing malformed/oversize/secret cases, shipped HTTP journeys, offline/live authority and exact credential boundaries |
| `uv run --locked python tools/check.py --static` | Passed Ruff, documentation links, physical ERD coverage and instruction symlinks |
| `uv run --locked python tools/check.py` | Passed Ruff, documentation/ERD/instruction checks, PostgreSQL preflight and **960 tests in 664.16s**, exit 0 |
| `git diff --check` | Passed |

Raw local outputs are retained under `.scratch/pilot-roadmap/implementor/S02-r1-regressions-before.log`, `S02-r1-regressions-after.log`, `S02-r1-configuration.log` and `S02-r1-shared-check.log`. They are local report evidence; commits stage only product changes, the issue and this fix report as instructed.

## New commit SHAs

- `222baa3ed61bcbf1814ab55d09e70c0d8a9866ff` adds the reproducing regression tests and records the correction scope in the issue before implementation.
- `380e50e1ed8f1e8d83c2ddd5d3fe2a26615f0114` implements F1/F2 and updates the parser contract documentation.

The following completion-evidence commit records this report and the issue completion. No push was performed.

## Remaining concerns

No accepted finding remains unaddressed. Independent review and validation remain the coordinator's next step. This correction adds no business schema, automatic setup, live call, expanded simulation or generated roadmap edit.

Fix Root Causes shaped the shared parsed-destination handoff instead of an abbreviation special case. Test Behavior, Not Implementation shaped the shipped subprocess and real-parser checks. The report preserves failing-then-passing evidence rather than treating static checks as proof of behavior.
