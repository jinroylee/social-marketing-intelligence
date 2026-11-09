# S07 correction round 3 report

Goal: recognize Latin/digit aliases at CJK transitions without matching or fragmenting longer non-CJK words. Scoped to narrowed S07-R3-F1 and V1 under the human-authorized extra round. Task `task_479dfafe3c65`, dispatch `ctx_02220b158b4c`, branch `integration/pilot-roadmap`. Entry HEAD `2ca59ea` contained scratch-only changes since product base `cb28253`; coordinator-owned orchestration-state.md was modified and left unstaged.

## Findings and proof

| Item | Shared correction | Ordinary regression evidence |
| --- | --- | --- |
| S07-R3-F1, narrowed | `_spans` enumerates escaped matches and checks each non-CJK Unicode alphanumeric edge against an adjacent non-CJK alphanumeric character. Script transitions are allowed. Positive extraction and resolved exclusions reuse these spans. | Six attached Latin/digit forms retain typed aster and no Latin/digit residue. Attached RivalCoを除く masks the resolved exclusion while retaining skincare. Public Asterが人気 selects exactly the same old selected Kana-alias support as Aster 人気 despite three newer unrelated posts. |
| V1 | The same guard covers non-ASCII Latin edges and both edges of mixed-script aliases. It prevents partial-word targets and invented residual fragments. | Café/caféine and Élan/préélan negatives, the reverse accented-edge controls, mixed-script edge cases, and the catalog-resolved Café exclusion preserve complete independent words. Public caféine cannot retrieve an ine-only publication merely because the Café catalog exists. |
| Preserved controls | Whole-span literal exclusions, multi-character CJK aliases, one-character CJK safeguards, ambiguity and overlapping masks retain their existing rules. Compiler version alone becomes v4 for new derivations. | New spaced/Aster asterisk/ambiguity/別物/한/アスターの新作 controls plus existing r1/r2 overlap, generated-limit, automatic-profile and governance cases. V3 query/answer/cursor scopes and exact retries remain pinned after catalogs/publications change; a new request records v4 with the same matching profile. |

All 18 cases are in `tests/test_s07_r3_fixes.py`, without expected-failure markers. The baseline had 14 behavior failures plus the explicit new-version expectation failure; three controls already passed. Old retry assertions in the version test passed before its final new-v4 assertion failed. No fixture/setup error was counted as a reproduction.

## Commands and exact results

Database processes ran sequentially with real PostgreSQL and local/simulated external boundaries. No browser/provider execution, push, index migration or rebuild.

- Entry `git status --short --untracked-files=no`, `git branch --show-current`, `git log -4 --oneline` and `git diff --exit-code cb28253..HEAD -- . ':!.scratch'` confirmed the integration branch and unchanged product state. Only coordinator-owned orchestration state was modified.
- `uv run --locked pytest -q tests/test_s07_r3_fixes.py --tb=short` before implementation: **15 failed, 3 passed in 1.96s**, exit 1. [Before log](S07-r3-before.log). Both public retrieval proofs reached the expected membership assertions.
- The same command after the shared guard/version correction: **18 passed in 2.06s**, exit 0. [After log](S07-r3-after.log).
- `uv run --locked ruff check src tests tools`, `uv run --locked python tools/check_docs.py`, `git diff --check`: exit 0. Existing compiler markers now expect v4; historical v3 snapshots remain v3. The final shared log also records static/documentation/Node checks.
- `uv run --locked pytest -q tests/test_s07_r3_fixes.py tests/test_s07_r2_fixes.py tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_graph.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1 --tb=short`: **222 passed in 133.18s**, exit 0 at `f018289`. [Focused log](S07-r3-focused.log), [own command/revision/exit record](S07-r3-focused.json).
- `uv run --locked python tools/check.py`: exit **0** at `af7fadf886c1544758d719e11443ecefea1ddb78`. **1248 passed in 1027.85s, 49 Node tests passed**, with lint, documentation/ERD/symlink and catalog checks. [Full log](S07-r3-shared-check.log), [own command/revision/exit record](S07-r3-shared-check.json). This was the sole full shared run. Product code and tests stayed frozen throughout it.

No benchmark rerun. The change occurs once during pure scope derivation, adds no per-candidate work and changes no index/ranking/profile semantics. The dispatch explicitly waived a benchmark for this correction; the recorded reference run remains historical evidence.

## Files changed

`git diff --stat cb28253..HEAD -- . ':!.scratch'` at implementation commit `f018289`.

```text
 docs/adr/0024-governed-literal-retrieval.md |   4 +-
 docs/knowledge.md                           |   4 +-
 src/smi_knowledge/queries/AGENTS.md         |   6 +-
 src/smi_knowledge/queries/scope.py          |  10 +--
 tests/test_pilot_retrieval.py               |   2 +-
 tests/test_s07_r1_fixes.py                  |   2 +-
 tests/test_s07_r2_fixes.py                  |   2 +-
 tests/test_s07_r3_fixes.py                  | 121 ++++++++++++++++++++++++++++
 8 files changed, 138 insertions(+), 13 deletions(-)
```

## Commits and remaining concerns

- `d4070d5` records ordinary failing regressions and the correction claim/plan.
- `f018289` records the verified guard, new compiler v4, current contract text and compiler marker expectations.
- `af7fadf` preserves before/after/focused logs and the report draft before the full run.
- The commit containing the final report records the full exit and issue Completion; it changes no product files.

No requested finding remains unresolved after the required checks passed. Multi-character CJK aliases retain their intentionally permissive in-run behavior; one-character aliases retain their safeguard. OR relevance, bounded recall, current source permissions and semantic/human-usefulness limitations remain unchanged. No index, ranking, matching-profile or function-word version changed. The coordinator owns the subsequent review disposition.

## Implementor notes

Fix Root Causes changes shared span detection before either positive masking or exclusion masking. Test Behavior, Not Implementation proves exact selected support and negative retrieval, alongside pure compiler output and original retry identity. Prove It Works requires own failing/passing runs and final command exit evidence. No subagents, architecture alternatives or extra performance work were used because the dispatch prescribes one small shared fix and explicitly limits the shared quota. No remote PR or push.
