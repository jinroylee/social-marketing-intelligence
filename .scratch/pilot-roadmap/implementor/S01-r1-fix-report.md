# S01 correction round 1

The goal is to align current operator and roadmap guidance with the repaired S01 verification baseline while preserving historical planning evidence.

Status: complete. Branch `integration/pilot-roadmap`. Comparison baseline `6db209f`.

## Findings addressed

### S01-R1-F1, accepted minor finding

- `docs/user-guide.md` §25.1 now links to relative fixture time and complete failure inventory. It retains the instruction to rerun checks before claiming a current pass.
- `docs/roadmap.md` removes the completed freshness-fixture repair row. Every separate actual-human and provider readiness row is unchanged.
- `implementation-roadmap/source/gap-analysis.md.tmpl` links both references to the current verified baseline. It labels the inherited failed run, old counts, and fixed-date observations as historical planning evidence. All `{{stable-verification-clock}}` references remain.
- `implementation-roadmap/gap-analysis.md` was regenerated through the documented source commands. The rendered page received the repaired links and historical labels.

`python .scratch/pilot-roadmap/implementor/S01-r1-proof.py` exited 0 with this output.

```text
PASS: repeated source regeneration produces identical roadmap files.
PASS: zero obsolete fragment references in docs, the source template, and rendered gap analysis.
PASS: guide links reach actual headings and retain the current-pass rerun requirement.
PASS: only the completed fixture row was removed; every separate human/provider gate is unchanged.
PASS: current-result links, historical run/counts, and stable-verification-clock references are preserved.
```

The issue's Completion section records this correction and its verification evidence. No accepted finding remains unaddressed.

## Files changed

Exact output of `git diff --stat 6db209f..HEAD` at `7a112c918c3ef632506c658a3b1425b3d6743377`.

```text
 .../implementor/S01-r1-plan-verification.log       | 20 ++++++++
 .../pilot-roadmap/implementor/S01-r1-proof.log     |  5 ++
 .scratch/pilot-roadmap/implementor/S01-r1-proof.py | 57 ++++++++++++++++++++++
 .../implementor/S01-r1-shared-check.log            | 16 ++++++
 .../issues/01-stable-verification-clock.md         |  8 +++
 .scratch/pilot-roadmap/orchestration-state.md      | 13 +++--
 docs/roadmap.md                                    |  1 -
 docs/user-guide.md                                 |  2 +-
 implementation-roadmap/gap-analysis.md             |  4 +-
 implementation-roadmap/source/gap-analysis.md.tmpl |  4 +-
 10 files changed, 119 insertions(+), 11 deletions(-)
```

Coordinator-owned orchestration state was included as-is. This report is a separate artifact written after the correction commit.

## Commands run with results

All test processes ran sequentially against the configured real PostgreSQL instance. External providers remained simulated.

| Command | Result |
| --- | --- |
| `python implementation-roadmap/source/build_plan.py` | Exit 0. |
| `python implementation-roadmap/source/write_sequence.py` | Exit 0. Only the intended rendered gap-analysis page changed. |
| `python .scratch/pilot-roadmap/implementor/S01-r1-proof.py` | Exit 0. All five correction checks passed. Both source generators run twice inside this proof, with identical file hashes after repeated regeneration. Output is retained in `S01-r1-proof.log`. |
| `python implementation-roadmap/source/verify_plan.py --frontier` | Exit 0. Passed 45 unique specs, 89 direct dependency edges, coverage of 99 upstream IDs plus 3 r2 IDs, and 1,598 local links/anchors across 53 Markdown files. Complete output is retained in `S01-r1-plan-verification.log`. |
| `rg -n 'current-test-fixture-limitation' docs implementation-roadmap/source/gap-analysis.md.tmpl implementation-roadmap/gap-analysis.md` | Expected exit 1 with no output. No obsolete fragment references remain in the requested scope. |
| `uv run --locked python tools/check.py` | Exit 0. Ruff, documentation consistency and real PostgreSQL preflight passed. Pytest reported `911 passed in 630.86s`. Output is retained in `S01-r1-shared-check.log`. |
| `git diff --exit-code 6db209f -- src tests tools pyproject.toml` | Exit 0. Production code, tests, tools and configuration are unchanged. |
| `git diff --check`; `git diff --cached --check` | Both exit 0. |

## New commit SHAs

`7a112c918c3ef632506c658a3b1425b3d6743377` records the accepted correction, regenerated output, completion entry, and verification evidence. The commit is local on `integration/pilot-roadmap`. No push was performed.

## Remaining concerns

None within the accepted finding. Separate human/provider readiness gates remain unchanged.

## Implementor notes (private)

The r0 documentation update missed these cross-references. This correction follows the generator boundary rather than editing rendered roadmap prose directly. Prove It Works required actual regeneration, heading checks, preservation checks, roadmap verification, and a fresh complete shared check. Build the Lever produced the narrow repeatable proof under the implementor directory. Historical planning claims use past tense and retain their original evidence separately from the linked current result.
