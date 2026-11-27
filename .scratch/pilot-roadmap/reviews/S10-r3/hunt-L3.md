# S10 round 3 — lens L3 (composition and regression) hunt

Range: `git diff 88dc5235a2a9 a7c72cdafca2 -- src tests tools docs pyproject.toml implementation-roadmap` (head a7c72cd, tree 10fd76a).
Probe file: `OUT/scratch-L3/test_probe_l3.py`. It was run through the managed wrapper:
`dbtest_lock.sh --managed review -- uv run --locked env PYTHONDONTWRITEBYTECODE=1 pytest -q -s -p no:cacheprovider -c pyproject.toml --rootdir=. OUT/scratch-L3/test_probe_l3.py`
Result: `4 passed` (the probes print what they find and do not assert). The literal output is quoted in each finding.

Both findings are MINOR. Neither one needs a correction under harness v2.1 4.2.

---

## S10-R3-L3-1 — MINOR — composition-order (one stored row read twice, and only one read is guarded)

- **file:line**: `src/smi_ingestion/support/reader.py:295-299` (the selected-entries query decodes `f.value` through the driver) and `src/smi_ingestion/support/reader.py:332-339` (the new `published_at` query is guarded by `jsonb_typeof`). The caller is `src/smi_campaigns/reads.py:374-376`. The route maps the error at `src/smi_review/workspace.py:194-196`.
- **Expected**: R126 says: "post-b stored `published_at` value set with SQL to `12345`, a list, an object, and a 5,000-digit integer → 200; post-b items null; post-a items `2025-01-01…`; nothing raises at the driver decode". S10-R2-Q1 says that a non-text stored date is shown as null. The contract fixture names this shape: M2 is "one support row with a `published_at` assertion" (contract Fixture, line 22). S10-G15 says that a stored item that cannot be read is returned as unreadable and the rest of the result stays.
- **Actual**: The `jsonb_typeof` guard covers only the second read of the date row, which fills the `published_at` key. A candidate's support row can cite the `published_at` assertion itself (fixture M2, or the current-mode fallback `member['assertion_ids'][0]` at `src/smi_campaigns/comparison.py:102-105`). In that case the same stored value is also decoded without a guard as the item's `value` in the selected-entries query. A 5,000-digit integer then fails the driver decode, and the whole inspector read returns 503 `unavailable`. The same happens for any selected assertion, for example `author_account`. The 4,300-digit control gives 200, with `published_at` null as R126 requires.
- **Reproduction** (`test_p2_selected_published_at_huge`, `test_p3_unselected_huge_caption_vs_selected`; R124 fixture `multi_post_observation`. The support row of post-b is changed with SQL to cite post-b's `published_at` assertion, then that value is changed with SQL):
  ```
  P2 control 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'published_at', '2026-06-06T00:00:00+00:00')]
  P2 int5000 503 {"api_version": 1, "kind": "error", ... "error": {"code": "unavailable", "phase":
  P2 int4300 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'published_at', None)]
  P3 unselected caption 5000 200
  P3 selected author 5000 503 {"api_version": 1, "kind": "error", ... "error": {"code": "unavailable", "phase":
  ```
- **Instances**: Every selected `field_assertions.value` that is read through `reader.py:295-299`. This includes the selected `published_at` assertion that R126 names. The unselected `published_at` (R126 as tested) and unselected values (P3, first line) do not fail.
- **Input**: Synthetic. A 5,000-digit integer can be stored only with SQL. `json.loads` in the fixture importers refuses more than 4,300 digits. A support row that cites a `published_at` assertion is a real shape (contract fixture M2, current-mode fallback). In this probe, though, it was made with SQL.
- **PRE-EXISTING**: The unguarded `f.value` decode is in `IngestedEvidence.read` at 8761748 (`reader.py:209`), so `yes` for the reader. The inspector route and R126 are new in S10, so `no` for this inspector result.
- **Relation to the decided list**: This is close to S10-R2-C4 (driver-decoding loaders give 503). New evidence: C4 lists only `evidence_sets.manifest` and `executable_profile`. This instance is `field_assertions.value` of a selected entry. It contradicts the R126 sentence "nothing raises at the driver decode" for the `published_at` row that R126 names, because the R2 guard covers only one of the two reads of that row.

---

## S10-R3-L3-2 — MINOR — test-gap (two contract expectations are not exercised)

- **file:line**: `tests/test_workspace_inspector.py:1214` and `tests/test_workspace_inspector.py:958`.
- **Expected**: R124 and R125 say "account items null". R111, as rewritten in R2, says "each `observed` item of that member has `published_at` equal to the stored value of its own subject".
- **Actual**:
  - (a) In the R124 fixture, the support rows cite only the `author_account` assertions of post-a and post-b, so no account item is returned. The assertion `by_entity.get('multi-account', {'null'}) == {'null'}` passes because the account key is absent, so "account items null" is never exercised. Code that gives a subject with no date (the account) a sibling's date would pass R124, R125 and R126.
  - (b) The R111 test (`test_real_candidate_observed_items_carry_stored_published_at`) compares each item with `stored_published_at(db, observation_id)`. That helper returns the first observed `published_at` of the whole derivation by `f.id`, which is the superseded observation-level rule of round 1, and not the item's own subject. The R1 member-level code passes this test.
- **Reproduction** (`test_p1_items`):
  ```
  P1 support [('post-b', None), ('post-a', None)]
  P1 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00')]
  ```
  No `multi-account` entity is in the returned items. For (b), compare the helper at `tests/test_workspace_inspector.py:927-930` (`... ORDER BY f.id` over the whole derivation, with no `entity_id` filter) with the R111 text.
- **Input**: Real (test fixtures in the tree).
- **PRE-EXISTING**: No. The tests were added in S10.
- **Note**: The code result for these inputs is correct (probes P1 and P4). Only the test does not show it.

---

## Probes that found no defect

- **P1** (R124): Each post carries its own date, and post-a is not borrowed for post-b (output above).
- **P4**: Two observed text dates on post-a. With equal values the date is kept. With `"2025-01-01T00:00:00Z"` beside `"…+00:00"` the date is null, as `subject_published_at` and AC4 require ("values differ"):
  `P4 same 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ...]`
  `P4 zulu 200 [('post-a', 'author_account', None), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00')]`
- **Callers of `IngestedEvidence.read`** (`smi_knowledge/publications/store.py` ×6, `smi_knowledge/queries/store.py`, `smi_campaigns/reads.py`): Only `reads.py:376` passes `published_at=True`. The diff changes only the `if published_at:` branch and removes the member-level key. No consumer at the head reads a member-level `published_at` (`git grep published_at -- src`). The full suite passed (`S10-full-suite.log`: 4791 passed).
- **`smi_ingestion.support` export**: `__all__` adds `subject_published_at`. No existing importer changes.
- **Docs**: `git grep` of "first by assertion", "member-level" and "S10-R2-C1" in src, docs, tools, implementation-roadmap and tests found no prose about the old member-level date. `docs/local-review.md:527`, `reader.py:250-255` and `support/AGENTS.md:25` match the code.
- **Excerpt and long text dates**: Dates (`*_at`) are never cut. The contract Definitions and `docs/local-review.md:521` decide this, so it is not reported.
- **Non-text dates from the real `fixture-json` importer** (for example a number): These are null by S10-R2-Q1, so they are not reported.
