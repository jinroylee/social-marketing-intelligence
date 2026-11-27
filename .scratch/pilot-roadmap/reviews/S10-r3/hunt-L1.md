# S10 round 3 hunt, lens L1 (spec intent)

Range: `git diff 88dc5235a2a9 a7c72cdafca2 -- src tests tools docs pyproject.toml implementation-roadmap`.
Result: 2 candidates. Both are MINOR. The product behaviour of AC4 `observed` / Separate dates, R124-R127 and S10-R2-Q1 is correct on every real-path probe I ran (see "Probes with no finding").

---

## S10-R3-L1-1: two "publication date of a subject" rules that disagree, and AGENTS.md calls the new one "the one rule"

- Class tag: spec-intent (series rule of S10-R2-C1), docs
- Severity: MINOR (synthetic input for the divergence; no installed mapper stores a non-text date)
- Location: `src/smi_ingestion/support/dates.py:9-22` (new rule), `src/smi_review/quality/sources.py:16-24` (existing rule, unchanged), `src/smi_ingestion/support/AGENTS.md:25` (claim)
- Expected: the accepted S10-R2-C1 text (OUT/inputs/S10-r2-accepted.md, SERIES RULE) says the fix must "bind the date to the item's own subject with one shared rule (the repository already has one: `smi_review.quality.sources.published_at(member, subject_id)` ...)". `src/smi_ingestion/support/AGENTS.md:25` says `subject_published_at` "is the one rule for the source publication date of a subject".
- Actual: the change adds a second rule and leaves the first one in use. `smi_review.quality.sources.published_at` still feeds `source_published_at` in `answer_findings` and `query_sources` (`src/smi_review/quality/sources.py:45,70,73`). The two rules give different results for one input: the quality rule returns a non-text value unchanged, and the new rule gives `None` (S10-R2-Q1). Also, the quality rule reads only the member's selected assertions, and the inspector path reads every `published_at` assertion of the subject in the derivation (`reader.py:333-338`). So the date of one post can differ between the inspector and the quality/answer sources. The AGENTS.md sentence is not true for the repository.
- Reproduction (synthetic, pure function; `OUT/scratch-L1/probe/rules_probe.py`, run through the managed wrapper at source 10fd76a):
  ```
  number quality.sources.published_at= 12345 subject_published_at= None
  list quality.sources.published_at= ['2025-01-01'] subject_published_at= None
  text quality.sources.published_at= '2025-01-01T00:00:00+00:00' subject_published_at= '2025-01-01T00:00:00+00:00'
  ```
- Input: synthetic. Every installed mapper that writes `published_at` (`tiktok_web.py:442`, `bright_data.py:557` via `_published_at`, `tiktok_keyword/__init__.py:178,241`, `evidence_sets/snapshot.py:171`) stores text, so the non-text divergence needs tampered rows. The "selected assertions only" difference was not probed.
- PRE-EXISTING: no. The quality rule exists at 8761748; the second rule and the "one rule" claim are new in this range.
- Instances: one (the pair of rules). Possible fix: let `smi_review.quality.sources.published_at` call `smi_ingestion.support.subject_published_at` (the dependency goes from review to ingestion, as it does now), or change the AGENTS.md sentence to name both rules and their difference.

---

## S10-R3-L1-2: the R124/R125 test never has an account item, so "account items null" is not tested and a sibling-borrowing rule passes

- Class tag: test-gap (scope f: a test that can pass on wrong code)
- Severity: MINOR (the product code is correct; this is test coverage only)
- Location: `tests/test_workspace_inspector.py:1211` (`assert by_entity.get('multi-account', {'null'}) == {'null'}`) in `test_multi_post_observation_items_carry_their_own_post_published_at`
- Expected: contract R124 and R125 say "account items null". AC4 `observed` says the date is null when the item's subject has no such assertion, "also when a sibling subject of the same observation has one".
- Actual: the candidate's support rows for this observation cite only the two posts' `author_account` assertions (probe P4 below). The response has no account item, so the `.get(..., {'null'})` default makes the account assertion always pass. In case `second_not_returned`, post-b still has a `published_at` assertion (state `not_returned`). So no test has a subject with no `published_at` assertion next to a dated sibling. A wrong rule passes all 10 S10 date tests. That rule borrows the first observed sibling date when the subject has no `published_at` assertion at all.
- Reproduction:
  1. Support rows of the test candidate (`OUT/scratch-L1/probe/test_probe_l1.py::test_p4_support_rows`):
     `P4 support [('post-b', False, 'author_account'), ('post-a', False, 'author_account')]`
  2. Mutant plugin `OUT/scratch-L1/probe/l1_mutant.py` replaces `smi_ingestion.support.reader.subject_published_at` with the borrowing rule. Command: `... -- uv run --locked sh -c "PYTHONPATH=<probe dir> python -m pytest -p no:cacheprovider -p l1_mutant -q tests/test_workspace_inspector.py -k 'multi_post or published_at'"` gives `10 passed, 140 deselected`.
  3. The same observation with one added support row for the account `handle` assertion (`OUT/scratch-L1/probe/test_probe_account.py`, SQL insert, synthetic):
     - real code: `[('multi-account', 'handle', None), ('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'author_account', None)]` (correct)
     - mutant: `[('multi-account', 'handle', '2025-01-01T00:00:00+00:00'), ...]` (wrong, and no S10 test fails)
- Input: the demonstration of an account item uses a synthetic support row. A real account item in a multi-post observation could come from an interpretation support row on an account-subject assertion, or from the current-mode fallback `member['assertion_ids'][0]` (`src/smi_campaigns/comparison.py:102-105`). I did not build one through the public path.
- PRE-EXISTING: no (the test is new in this range).
- Instances: one. Possible fix: in the test, add a support row (or a real interpretation) whose assertion is on `multi-account`, and assert that its item is present with `published_at` null.

---

## Probes with no finding (real path, `multi_post_observation` + inspector HTTP read, current mode)

- Stored post-b `published_at` set to SQL NULL, JSON `null` and `true`: post-b null, post-a `2025-01-01T00:00:00+00:00`, 200 governed. JSON string `"garbage"` is returned as text, as S10-R2-Q1 requires.
- A second post-a `published_at` assertion (other locator): same value gives the value; a different observed value gives null (the non-binding R2-C1 rule); a `not_returned` second assertion does not change the observed date.
- Frozen mode: frozen datasets come only from `evidence_sets/snapshot.py` (one post for each observation), so the sibling case cannot occur there through a real path. The frozen R111 test passes under the same code path.
- Without the keyword: the non-keyword path of `IngestedEvidence.read` is the same as at 8761748, and no other caller passes `published_at`. The client reads only the item-level `published_at` (`static/client/workspace.mjs:61`), so removing the member-level key does not break the client.
- Purpose and authority: the date query runs only inside the `available` branch for the requested purpose, in the caller's connection.
- `published_at` ends in `_at`, so the excerpt bound never cuts it (`workspace.py:39-42`). This is the same behaviour as before the change, and it is covered by the S10-M1 known limit.
