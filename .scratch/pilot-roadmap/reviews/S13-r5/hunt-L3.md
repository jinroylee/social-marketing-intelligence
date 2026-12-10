# S13 round 5 hunt, lens L3 (composition and regression)

Scope: correction range `2ba4b00..7cc96c9` (src, tests, docs) and the round 4 finding classes on `4499aa6..7cc96c9`.
Probes and outputs: `OUT/work/hunt-L3/`.

Result: 1 candidate, MINOR (test only, synthetic input). No product behaviour finding.

## S13-R5-L3-1: the R4-C9 strict walk does not check two whole code leaves, because its exemption list applies to both locales

- Class tag: composition-order (the R4-C9 exemption filter is applied before the token check, in EN and KO). Round 4 class C9: a structural test that passes on wrong-code cases.
- Severity: **MINOR**. Test only. The input is synthetic (a mutated copy of the client). At HEAD no product instance exists.
- Base 4499aa6: not applicable. The test is S13-new (added in `7cc96c9`).
- Location: `tests/client/tasks.test.mjs:633-652` (`CODE_WORDS`, `codeTokens`) and `:654` (test `R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code`).
- Expected: the R4 correction instruction C9+C10, layer 1 (S13-r4-accepted.md) says: in each baseline and leaf render, in EN and KO, no element `ownText` token equals any code of the union. The test must not subtract the expected text. The exemptions are non-binding and "with a reason if a catalog word equals a code by case-sensitive match". Step-back test plan 2 says no element text in the whole document contains a token of the union of the code sets.
- Actual: `codeTokens` drops every token in `CODE_WORDS` (16 words) for every locale. Every reason in the list cites an EN catalog text, so the KO renders have no reason for the exemption. Two leaves have only exempt codes. The new test cannot detect a raw render of these leaves in any locale:
  - `task.failure.phase`: codes `collection`, `ingestion`, `interpretation` and `publication`, all exempt.
  - `task.historical_coverage.market_coverage`: code `unknown`, exempt.
  The other partly exempt leaves (for example the `lineage.stages.*` values `pending`, `partial`, `failed` and `published`, `attempts.run.status` `partial`, `publications.availability` `available`, and `interpretation.status` `pending` and `prepared`) are blind for those codes only.
- Reproduction (a mutated copy, not the tree): `OUT/work/hunt-L3/m/` is a copy of `src/smi_review/static/client` and `tests/client`. In `tasks.mjs`, after `const failure = task.failure, waiting = task.waiting;`, I added one line that also shows the failure phase raw:
  `if (task.failure && typeof task.failure.phase === 'string') head.add(head.text('p', () => \`Phase ${task.failure.phase}\`, {}));`
  Command: `node --test --test-name-pattern="R4-C9|TASK_DISPLAY walk" tests/client/tasks.test.mjs` (run in the copy; output in `OUT/work/hunt-L3/mutation-failure-phase.out`):
  ```
  ✖ every coded leaf of T1 and the inspector renders through the catalog in EN and KO (TASK_DISPLAY walk) (139.595958ms)
  ✔ R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code (927.119167ms)
  AssertionError [ERR_ASSERTION]: task.failure.phase=interpretation (en): raw code shown
  ℹ tests 2  ℹ pass 1  ℹ fail 1
  ```
  The new strict test passes in EN and KO although the screen shows `collection`, `ingestion`, `interpretation` and `publication` raw. This specific mutation is still caught by the older R3 walk, but only for `interpretation` in EN. That test subtracts the expected text and compares with the baseline tokens. In EN the baseline already holds `collection` (`task.phase.collecting` "Source collection started"), so the R3 walk does not catch the `collection` value in EN. The only gap of the combined suite is therefore a raw render that is specific to a value. That is very narrow, so the severity stays MINOR.
- Leaf listing probe: `node OUT/work/hunt-L3/exempt_leaves.mjs` prints each leaf with exempt codes and its count of non-exempt codes. Two lines show `non-exempt count: 0`: `task.historical_coverage.market_coverage` and `task.failure.phase`.
- Suggested scope, if a fix is wanted: apply `CODE_WORDS` only to the locale its reason names (EN), or exempt a word only where the matching catalog text is in the element. This change is test only.

## Probes with no finding

1. **R4-C1 composition (TR4 request time).**
   - `lineage_read` → `reply.Bounded` → `bounded` uses `dataclasses.replace`, so `request_time` is kept. The router then uses `result.request_time or self.clock()`.
   - The withheld and source-free branches send no request time and compare no clocks.
   - Both ports take `checked_at` from the database: `SELECT now()` in `smi_ingestion/support/reader.py:297` and `smi_knowledge/queries/store.py:233`.
   - `OUT/work/hunt-L3/c1-tests.txt`: the two `r4_c1` tests passed (2 passed).
   - Probe `OUT/work/hunt-L3/probe_tr4_clock.py` was run through the wrapper (`probe_tr4_clock.out`). With the router clock offset by 0, -1, -400, +400 and +3600 s, TR4 stays `governed` (frontier `ingestion`). `checked_at` is the database time, and `display_valid_until` is `checked_at` + 30 s. TR2 stays `source_free` with the router time.
   - Before the correction, an offset of +400 s withheld TR4. That change is the requested S10 rule (`docs/local-review.md:740`, `api/AGENTS.md:13`) and is the same for R13, R14 and the graph routes. It is not a finding.
   - Edge noted but not filed: TR4 now uses the earliest of several owner transactions (several ingestion calls plus the knowledge call). An ingestion expiry between the first and the last owner `checked_at` (milliseconds) gives `governed` with a deadline already in the past. The correction instruction prescribes the earliest `checked_at`, and the client freshness expires it at once.
2. **C1 class on the full range.** The S13 `src` diff adds no process-clock comparison: no `datetime.now`, `self.clock()` or `time.time` in `status.py`, `progress.py`, `runnable.py`, `task_reads.py`, `cost_views.py` or `views.py`. The only `now()` is the SQL event time. The R4-C1 ast test lists the 4 `compose_governed` calls, each with `request_time`.
3. **C10 class (writer sets).**
   - Real `ingestion_runs.status` writers in `src`: `runner.py:147` (name `status`: `completed`, `partial`, `waiting`), `promotion/store.py:101` (`completed` or `partial`), `worker.py:353` and `evidence_sets/store.py:106` (SQL `completed`), and the column default.
   - Real `source_observations.status` writers: `runner.py:72` (`quarantined`), `canonical.py:32`, `canonical.py:100` and `canonical.py:145` (`applied` and `skipped`), `evidence_sets/store.py:105`, and the default `pending`.
   - `_writer_sets` covers all of them. I found no real writer that the ast read misses.
4. **Doc drift.**
   - I ran `git grep` for request time, router or process clock, `_assigned_literals`, the walk and S13 future-tense prose in `docs` and `AGENTS.md`.
   - `docs/tasks.md:854`, `docs/local-review.md:650` and `:740`, `docs/architecture.md:57` and `static/client/AGENTS.md:19` agree with the code.
   - `TaskLineage.current` now has a docstring for `{outcome, owners, data}`, and `lineage/AGENTS.md:15` already says the same.
   - The `codeText` fallback ("first map that has an unknown entry") agrees with `:650` for every `[data-task-facts]` leaf.
   - The `local-review.md:653` "one literal" (`NOT_SHOWN`) is still true.
   - No stale number or pending-ticket sentence.
