# S16-R2-L4-1 — The corrected DC3 replay sentence promises no work on a retry that can create work

- Class: `doc-drift` (C4.8).
- Severity: **MINOR**.
- Location: `docs/local-review.md:422`; corresponding code: `src/smi_tasks/schedules/__init__.py:493`, `src/smi_tasks/schedules/__init__.py:495`, `src/smi_tasks/schedules/__init__.py:524`, `src/smi_review/schedule_reads.py:302`.
- Input: **real**. An operator sends the documented DC3 request before the configured daily time, then resends the identical body and request ID after that time on the same accounting day. The probe uses public DC1/DC3 routes and owner-built schedule/task fixtures, simulated offline input, real PostgreSQL and an injected clock. No tampered or synthetic-only state is required.

**Expected.** The installed documentation should describe the day-and-keyword uniqueness rule accurately. Contract AC4 says DC3 uses the owner's created IDs and no-occurrence reason; the definitions and E110 distinguish `before_daily_at` from a later tick that creates work. A request ID is required but is not stored. Therefore a same-day retry after a prior `before_daily_at` result can create the newly due occurrence. Only a previously recorded keyword/day occurrence prevents its creation.

**Actual.** `docs/local-review.md:422` says: “A retry is idempotent by day and keyword: it returns `acknowledged` with no new occurrence (`already_created_today` on the same day).” The identical request instead creates one occurrence when the clock reaches the due time. The owner checks whether each occurrence already exists, rather than whether that request was acknowledged before. This is documentation drift; the observed execution follows AC4/E110.

**Decided-list relationship / new evidence.** C5 originally concerned a promised `duplicate` receipt for DC3. Its specific correction is implemented: the table lists only `acknowledged`, the replay sentence names DC1/DC2, and the request ID is described as required and not stored. However, the C5 correction instructions also explicitly requested the new “no new occurrence (`already_created_today` on the same day)” sentence. This finding supplies a new counterexample to that requested wording, not a repeat of the original duplicate-status finding. The conflict is between that correction sentence and the existing AC4/E110 tick behavior. No change to tick semantics is proposed by this finding.

**Reproduction.** Probe: `l4-probes/test_tick_retry.py::test_same_day_retry_after_due`. Executed command:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/src:/Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/tests uv run --locked python -B -m pytest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l4-probes/tmp /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l4-probes/test_tick_retry.py
```

Literal observation output, managed run `review-20261220004416-80710`:

```text
{"at": "2026-10-04T08:59:00+00:00", "created_count": 0, "no_occurrence_reason": "before_daily_at", "same_request_id": true, "status": "acknowledged"}
{"at": "2026-10-04T09:00:00+00:00", "created_count": 1, "no_occurrence_reason": null, "same_request_id": true, "status": "acknowledged"}
{"at": "2026-10-04T09:01:00+00:00", "created_count": 0, "no_occurrence_reason": "already_created_today", "same_request_id": true, "status": "acknowledged"}
1 passed, 1 warning in 1.21s
```

**All product instances found.** The universal no-new-occurrence retry claim occurs only at `docs/local-review.md:422` (`git grep -n -F 'A retry is idempotent by day and keyword' -- docs implementation-roadmap 'src/**/AGENTS.md'`). The same line's parenthetical also fails when the schedule has zero keywords or the retry is still before the due time, because `__init__.py:524` chooses `no_keywords` or `before_daily_at`; the reproduction above directly observes the latter. The C5 correction instruction repeats the claim in the authorized neutral input, but is not another product-file instance.

**Other probes and run record.**

- `node --test tests/client/discovery-display.test.mjs`: 8 passed, 0 failed. Covered every declared coded leaf, EN/KO texts and unknown/unreadable fallbacks.
- Managed run `review-20261220004436-81129`: `tests/test_discovery_display.py::test_e40_occurrence_refusal_codes_are_read_from_every_writer`, `::test_e41_each_discovery_code_map_holds_exactly_its_owner_set`, and `tests/test_discovery_docs.py`: `8 passed, 1 warning in 1.97s`. These passing phrase checks do not test the same-day before/after-due assertion above.
- Initial managed probe attempt `review-20261220004353-80282`: collection failed with `ModuleNotFoundError: No module named 'conftest'`; no test ran. The successful invocation supplies the explicit source/tests `PYTHONPATH`. The warning in successful runs is `PytestConfigWarning: Unknown config option: cache_dir` with the cache plugin disabled. All three stdout logs are retained under `l4-probes/`.
- `git grep` for each of 44 literals from D1 reasons (22), receipt statuses (5), live-authority states (4), actions, no-occurrence reasons, modes, unreadable values, cadence/catch-up and enforcement: references retained in `l4-probes/literal-references.txt`. No emitter/consumer registry mismatch found.
- Read the changed public routes, schedule predicates, allowance fallback and runtime registries; checked schedule/DC3/replay/count/health statements in docs, ADRs and owner instructions. Verified all five changed AGENTS files retain sibling `CLAUDE.md` symlinks whose relative target is `AGENTS.md`.
- `git diff --exit-code`: exit 0. Source remained unchanged. No full suite, shared check or live provider call was run. DB reservation released after the focused runs.
