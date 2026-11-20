# S19 round 3 — lens L3 (composition and regression) findings

Head e1935e9. Scope: `git diff bf8894b HEAD` (store.py loader, docs line 233, tests/test_s19_r2_fixes.py) plus the round-1/2 classes over `b1f744d..HEAD`.

## S19-R3-L3-1 — MINOR — behaviour-change (doc drift) — `docs/monitoring.md:237` "A complete empty detection window can be a scoped zero ..." is stated for the v1 meaning of "complete", unscoped, in the same paragraph as the round-1-scoped `no_change` sentence

Class: docs sentence that states a v1-only rule without naming the version, next to live-page text (round-1 C2 class; lens item b).

- Where: `docs/monitoring.md:237`, §Configured quantitative volume assessments. The next sentences of the same paragraph were scoped in round 1 (`A valid comparison below the threshold saves no_change. Under distinct-post-volume-live-page-v1, ...`). This sentence was not.
- Expected: after round 1, a reader of the live-page text gets the right rule per version (constraint 15; R27). A live window never has `collection_status: complete` (it is always `partial`; AC4 requires `partial`). Under v1 an empty live detection window is `not_assessable`/`collection_incomplete`. Under `distinct-post-volume-live-page-v1` an empty live detection window that is a `complete_sample` (contract row R23) can be a scoped zero and gives `no_change`.
- Actual: the sentence says only a "complete empty detection window" can be a scoped zero. "Complete" is the v1 collection condition. A reader applying it to the live-page version concludes that an empty live (partial) window cannot be a scoped zero. The code says it can.
- Reproduction (probe in scratchpad, real PostgreSQL via the managed wrapper; baseline live window with 3 posts, detection live window with `data: []`, not saturated):

```
PROBE detection complete_sample partial 0
PROBE distinct-post-volume-live-page-v1 no_change [] {'baseline_posts': 3, 'detection_posts': 0, 'increase_posts': -3, 'ratio': 0.0, 'detection_count_bound': 'exact'}
PROBE distinct-post-volume-v1 not_assessable ['collection_incomplete'] None
```

  Probe file: `/private/tmp/claude-501/-Users-makinarocks-smi-h2-sources-review-efd374ce5f42412594a7e934e728bc5e-tree/947f234f-4231-49a4-899d-a59650ffeeab/scratchpad/probe/test_probe_l3b.py` (not in the repo).
- All instances of the class in the two sections: only this one is new. Not raised, because round 1 decided them as scoped by surrounding text: lines 195, 200, 269, 288 (the "synthetic uncertainty" bullet, "supplied synthetic sample", "If a window is larger, empty, incomplete ...", `no_signal`). Line 232 ("The sample is truncated.") is round-2 decided. The bullets at 230, 231 and 233 are scoped or both-version rules.
- Suggested fix direction (non-binding): name the version or use the sample class, for example "Under `distinct-post-volume-v1`, a complete empty detection window ...; under the live-page version a `complete_sample` empty window is a scoped zero and gives `no_change`."

## Checked and found correct (no finding)

(a) Loader correction, `src/smi_monitoring/recent/store.py:28-42, 352-358`, probed on real PostgreSQL (`test_probe_l3.py`, 10 passed):
- Oversized integers (5000 digits, `-` plus 4301 digits) in `coverage.scanned_records`, `coverage.withdrawn_records`, `acquisition.returned_records`, `acquisition.retrieved_at`, `acquisition.pagination_remaining` and `acquisition.max_records`: `read_window` returns (no exception). The class is `incomplete` for every receipt field. For `max_records` the class stays `complete_sample`, and the value comes back as a digit string. `-` plus 4300 digits stays `int`.
- Exactness: a window whose coverage and acquisition hold 4300-digit positive and negative integers, `0`, `-0`, a 4300-digit integer inside an array, `2.0`, `1e20`, a 30-digit integer, `1.5` and nested objects reads with identical keys, values and Python types (recursive type-and-value comparison) to the same row read with the default connection decoder (`PROBE exact coverage True acquisition True`).
- No leak: after `read_window_in_transaction` the caller connection's `jsonb` and `json` loaders are the same objects as before (`PROBE loader same True True JsonbLoader`). A new cursor from that connection gets the default `JsonbLoader`. The test file also asserts the default decode still raises for a 5000-digit integer on the caller connection.
- Cursor use: the row is fetched (`fetchone`, a dict via the inherited `dict_row`) before `cursor.close()`. A query error (invalid UUID) raises `InvalidTextRepresentation` unchanged. On that path the cursor is not closed explicitly. It is a client-side cursor with no server resource, and the connection owner closes the connection. I count this as no observable leak.
- The shared `smi_ingestion.db.Database` and `psycopg` global adapters are untouched (`git grep set_json_loads` shows the one use).

Notes, not raised (outside L3 or decided):
- The tolerant decode applies to the whole `SELECT w.*, ... r.document AS configuration` row, so any oversized integer in these columns comes back as a digit string in `window['coverage']`, `['acquisition']` and `['configuration']`. Previously the read raised. This is tamper-only (the write path cannot store such integers) and it matches the round-2 instruction ("the JSON decode boundary of the window read"). A later consumer sees a `str` where a number was stored, for example the semantic model input document includes `coverage` and `acquisition`. `docs/monitoring.md:157` says the stored acquisition stays unchanged, which holds for every integer of 4300 digits or fewer.
- The same window read still goes through other decodes that raise `ValueError` for oversized stored integers: `recent_x_observations` JSONB rows read inside `read_window_in_transaction` (including each observation's `acquisition`), and the policy document read in `_policy` and `_reconcile`. The observation case is the known constraint-30 class. The policy case is the same class in the recent owner. Both are tamper-only and I did not probe them separately.

(c) Roadmap sentence: `plan_source.json`, `plan.json` and `specs/19-monitoring-depth-and-timing.md` each contain exactly the R92 sentence once. `git grep "registered only when W02"` finds no match under `implementation-roadmap/`. The other roadmap W02 sentences ("enabled only under an accepted W02", S23 "registered only under an accepted W02") are unchanged and not part of the R92 sentence.

(d) Tests, `tests/test_s19_r2_fixes.py`: the oversized cases (5000, negative 5000, 4301, 100001 digits) and the in-limit controls (4300 digits as `int` with exact value, 20, 0, -1, 21) check type and value. A loader that turned any in-limit integer into a string or float, or that leaked to the caller connection, would fail them. The assessment case proves `not_assessable`/`collection_incomplete` without an exception. Weak spots, not findings: only `elapsed_seconds` is exercised, so the other window fields above are proven only by my probe. Nothing in the file checks that an in-limit integer inside `coverage` or `acquisition` stays unchanged (my probe does). The final `pytest.raises(ValueError)` depends on the interpreter's default 4300-digit limit.

(e) Regressions: the correction changes only the one query's decoder and one docs sentence. Full suite at `f36f192` per the log: 3337 passed. The check record is exit 1 with only the expected `PROTECTED_CHANGE` lines. `git diff --name-status b1f744d HEAD -- tests` shows only added files (constraints 14 and 31). No `smi_review`, configuration or CLI change selects a live-page version (constraint 1; `docs/monitoring.md` non-enablement text intact). Line 233 now says an unknown capture time does not by itself make a live window not assessable because the sample class decides. It makes no capture-time, earliest-time or freshness claim for `metrics_retrieved_at` (constraint 26).

## Probes run

- `tests/test_s19_r2_fixes.py` not rerun (the full-suite log covers it).
- `test_probe_l3.py` (scratchpad): oversized integer in 8 window fields (6 distinct paths plus the 4300 and 4301-digit negative boundary), recursive type-and-value exactness against the default decoder, connection adapter identity after the read, error path. 10 passed.
- `test_probe_l3b.py` (scratchpad): empty live detection window, live-page and v1 volume `detect`. 1 passed.
- `git diff bf8894b HEAD` and `b1f744d HEAD` reads; `git grep` for the roadmap sentence, `set_json_loads` and the consumers of `read_window_in_transaction`.
