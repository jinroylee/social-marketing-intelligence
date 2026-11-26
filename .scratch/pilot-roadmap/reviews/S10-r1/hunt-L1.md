# S10 round 1 — hunt L1 (spec intent)

Review head: code head `a44155c19661` (worktree at coord head `27e777f`). Base `8761748e`.
Probe scripts and literal outputs: `/Users/makinarocks/smi-h2/outputs/review/5a70a63bba814086b21a1546aeecdede/dispatches/S10-r1-review/work-L1/`
(`test_probe_l1.py` -> `probe-out.txt`, `test_probe2_l1.py` -> `probe2-out.txt`). Both probe files passed as pytest runs through the managed wrapper; they only print.

## Findings

### S10-R1-L1-1 — the publication date of every real member is returned as null and shown as "Unknown"

- Class tag: spec-intent (with test-gap). Severity: MAJOR.
- Input: REAL. The curated fixture dataset (`jp-kbeauty`, the documented `import-snapshot` path, as used by `tests/test_campaigns.py::comparison`) and comparisons made by the real `CampaignStore.prepare_comparison` and `prepare_current_comparison`.
- File:line: `src/smi_campaigns/reads.py:369` (the `published` value), with `:349-352` (only the member's support assertion IDs are read) and `:375` (`'published_at': published`). Client: `src/smi_review/static/client/workspace.mjs:263-268` (a null date shows `inspector.date.unknown`).
- Expected: S10 spec, "Scope and non-goals" and "UI reads": the inspector renders "independent dates". Contract AC4, `observed`: each item has "the dates `published_at`, `captured_at`, `source_as_of`, `ingested_at` and `derived_at`"; "Separate dates. Each date is a separate key. A null date stays null". A publication date that the source returned (stored field assertion `published_at`, state `observed`) must be the item's `published_at`. The legacy comparison page (`read_comparison`) shows this date for the same observation.
- Actual: `published_at` is taken only from the assertions that `IngestedEvidence.read` returns for the member's `assertion_ids` (the `source_assertion_id` values of its support rows). The real comparison builder (`src/smi_campaigns/comparison.py:98-108`) writes support rows only for the `author_account` assertion and for the assertions of matched interpretations (the caption). The `published_at` assertion is never a support row. Thus `published_at` is null in every observed item of every candidate that the product can make, and the client shows "Published: Unknown" for a date that is stored and observed.
- Reproduction (probe `test_p5_published_at_of_real_frozen_candidate`, file `probe2-out.txt`):

  ```
  cd <tree> && PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -c pyproject.toml --rootdir . -q <work-L1>/test_probe2_l1.py
  3 passed
  ```

  Literal output:

  ```
  === p5 stored published_at assertion of the member
  [{"field": "published_at", "state": "observed", "value": "2025-09-12T04:07:52+00:00"}]
  === p5 legacy read_comparison evidence[0].published_at
  "2025-09-12T04:07:52+00:00"
  === p5 inspector observed dates
  [{"observation_id": "1b07b5f5-...", "field": "author_account", "published_at": null, "captured_at": "2026-10-05T04:15:22.231871+00:00", "source_as_of": null}, {"observation_id": "1b07b5f5-...", "field": "caption", "published_at": null, "captured_at": "2026-10-05T04:15:22.231871+00:00", "source_as_of": null}]
  === p5 published_at of every observed item of all 17 candidates
  [[null, null], [null, null], [null, null], [null, null], [null, null], [null, null], [null, null], [null, null, null, null], [null, null], [null, null, null, null], [null, null], [null, null], [null, null], [null, null], [null, null], [null, null], [null, null]]
  ```

- All instances:
  - Frozen-dataset mode: all 17 candidates of the standard fixture comparison (output above).
  - Current-knowledge mode: the same result. Probe `test_p1_current_candidate_with_interpretation` (`probe-out.txt`, "p1 body"): both observed items (`author_account`, `caption`) have `"published_at": null`; the observation comes from the same dataset, whose posts have an observed `published_at`.
  - Test gap (same class): no Python test asserts a non-null `published_at` from a real comparison. `tests/test_workspace_inspector.py:355` asserts only that the key exists. The client tests (`tests/client/workspace.test.mjs:28`, `:142`) use hand-made envelopes. The contract's standard fixture (member M2 with a `published_at` support row) is not a shape that `build_comparison` produces.

### S10-R1-L1-2 — the index does not mark a campaign whose brief `criteria` cannot be read (R69, second case)

- Class tag: spec-intent / test-gap (C3.7). Severity: MINOR.
- Input: SYNTHETIC (SQL tamper of `campaign_briefs.document`; it is the exact input of contract row R69, second case).
- File:line: `src/smi_campaigns/reads.py:108` (the index checks only `objective`, `brand_id`, `target_market`), against `:55-59` and `:147` (the detail uses `_readable_brief`).
- Expected: contract R69: "SQL deletes `objective` …; second case sets `document.criteria` to `"x"`" -> "index 200: B item = `{campaign_id, unreadable: "campaign_brief_unreadable"}` …; detail of B 200 with that brief as `{id, version, unreadable}`". AC1: "A campaign whose current brief document cannot be read has exactly the keys `campaign_id` and `unreadable`". `docs/local-review.md` ("Index and detail reads") states the same.
- Actual: with `criteria` = `"x"` the index returns the full readable item, and the detail of the same campaign returns the brief as unreadable. The two reads disagree about the same stored document.
- Reproduction (probe `test_p2_index_criteria_tampered`, `probe-out.txt`; same wrapper command with `test_probe_l1.py`, `4 passed`):

  ```
  === p2 index
  {"campaigns": [{"campaign_id": "afca3f02-b37c-4e8e-b5d1-0028c95b50c3", "created_at": "2026-11-26T05:30:37.624756+00:00", "owner_id": "test-marketer", "brief_version": 1, "shortlist_version": 0, "objective": "Investigate candidate accounts for Hero Cushion sales in Japan", "brand_id": "aprilskin", "target_market": "JP"}], "next_cursor": null, "inputs": {"dataset_count": 1, "catalog_count": 1}}
  === p2 detail briefs
  [{"id": "6ea8716b-aab2-4539-b371-2cd133b6d1dd", "version": 1, "unreadable": "campaign_brief_unreadable"}]
  ```

- All instances: every brief damage outside the three index keys has this result in the index (`criteria`, a criterion field, `catalog_id`). Tests: `tests/test_workspace_inspector.py:210` covers only the first R69 case on the index; `:307` covers only the second case on the detail; `tests/test_workspace_gf2.py:46` checks the index only after it damages `objective`.

### S10-R1-L1-3 — an `availability` code outside the list shows the `available` view state with no text

- Class tag: spec-intent (C5.2, a code that one side does not know). Severity: MINOR.
- Input: SYNTHETIC (the server at this head emits only the four values; a governed envelope with another value comes only from a later server or a hand-made envelope, as in R30).
- File:line: `src/smi_review/static/client/workspace.mjs:89-92` (`governedState`).
- Expected: AC9: the view states `partial`, `review_required` or `available` come "from its `availability`"; an unknown code "shows `inspector.state.unavailable` text". `docs/local-review.md` ("Inspector read", last paragraph): "Every view state, body state, member reason and code has one entry in the finite maps …, and an unknown code shows the unavailable text."
- Actual: each value other than `partial` and `review_required`, also `unavailable`, a new code, or a missing key, gives the view state `available`, which has no recovery text. The view fails open.
- Reproduction:

  ```
  cd <tree> && node --input-type=module -e "
  import {governedState} from './src/smi_review/static/client/workspace.mjs';
  console.log(governedState({total_members: 2, availability: 'unavailable'}), governedState({total_members: 2, availability: 'future_code'}), governedState({total_members: 2}));"
  available available available
  ```

- All instances: only `governedState`. The member availability, member reason, body state and code maps use `codeText` with the unavailable fallback (checked by reading `workspace.mjs:71`, `:250-251`, `:275-277`).

## Potential risks (no defect reproduction, or the requirement is not exact)

- PR-1 (QUESTION on AC4 / S10-G12 / R66): for a comparison that ran on a real generated profile, `derived.criteria_profile.criteria` is the full executable profile: the three human criteria and the two `model_generated` criteria (probe `test_p6_generated_profile_frozen`, `probe2-out.txt`, "p6 criteria_profile": ids `product-fit`, `script-fit`, `audience-fit`, `generated:…:no-pr`, `generated:…:topic`). The client lists all five labels below the heading "Generated criteria profile" (`workspace.mjs:296-299`). R66 says "with the generated criteria"; the only test (`tests/test_workspace_inspector.py:867`) inserts a hand-made profile with one generated criterion, not the output of `interpret_criteria`. If "generated criteria" means only the model-made ones, human criteria are shown as generated.
- PR-2: `read_candidate_evidence` calls `store.read_interpretation` (`src/smi_campaigns/reads.py:330`) after the owner transaction has ended (a second connection), while its docstring and AC5 say that all owner reads join one transaction. No wrong result was produced.
- PR-3: `_owner_fault` (`src/smi_review/workspace.py:111-116`) maps each owner code that ends in `not_found` to 404. An inconsistent stored selection (`knowledge_query_member_not_found`, `evidence_set_member_not_found`, `knowledge_interpretation_not_found`, `evidence_set_not_found`) would show the "evidence was not found" text for a candidate that exists. I found no real path that makes such a selection (the real current-knowledge candidate with an interpretation reads correctly, probe p1).
- PR-4: excerpt bound. Strings directly in lists and the values of the exempt keys (`reason`, `method`, `predicate`, `basis`, `*_id`) are never cut (`src/smi_review/workspace.py:29-57`). At this head the real values in those places are codes, IDs or fixed sentences (checked for the brief document, the candidate body and the observed items), so no over-long human or source text was produced.
- PR-5: a candidate with zero support rows of a synthetic comparison returns the source-free `empty` response without `synthetic=true`, because no validity read runs. It holds only human brief text and the marketer-known account key; AC7 names only "a synthetic member". Not probed.

## Checked and found correct (no finding)

- Real current-knowledge candidate with an interpretation support row: 200 governed, frontier and members correct, `conflicts` holds the `not_satisfied_on_evidence` judgment (probe p1).
- All 17 real frozen candidates: 200 governed, `body_state` `shown`, interpretation count equal to the legacy `read_comparison` evidence count (probe p4).
- Real `EvidenceStore.revoke` of one member of a two-member candidate: `partial`, member `source_policy_denied`, `body_state` `purged`, no caption text of the revoked member in the response, observed items only of the other member (probe p7).
- Comparison on a real generated profile: 200 governed; `human.criteria` are the three brief criteria (probe p6).
- R27 sentences: `git grep` of the seven phrases over `docs src` gives no hit.
- The S10 docs changes (`docs/local-review.md`, `architecture.md`, `campaigns.md`, `client-review-checklist.md`) were read against the code; no other difference found than the ones above.
- Router and parsers (`limit`, `cursor`, blank values kept, POST query refused, `request_id` checked by `request_identity`, `expected_head` type and range, locale type) read against AC1, AC10 and AC11; no difference found.
- Catalog texts of the eight view states and five body notices are distinct in EN and KO (read `catalogs.mjs`).

## Probes run

1. Read: lens file, REVIEW.md, spec, contract (14 ACs, R1-R110), constraints, decided list, both summaries.
2. `git diff --stat 8761748e a44155c19661 -- src tests tools docs pyproject.toml implementation-roadmap`; full read of `src/smi_review/workspace.py`, `src/smi_campaigns/reads.py`, `src/smi_review/preferences/`, `static/client/workspace.mjs`; diffs of `contracts.py`, `router.py`, `app.py`, `views.py`, `http.py`, `store.py`, `evidence.py`, `evidence_sets/reader.py`, `support/reader.py`, `queries/store.py`, `shell.mjs`, `freshness.mjs`, `entry.mjs`, and the docs.
3. Managed database run 1 (`review-20261126143029-91233`, 4 passed): `work-L1/test_probe_l1.py` — p1 current-knowledge candidate with interpretation; p2 index and detail with `criteria` = `"x"`; p3 real generated profile (current and frozen); p4 every real frozen candidate against the legacy read.
4. Managed database run 2 (`review-20261126143148-93981`, 3 passed): `work-L1/test_probe2_l1.py` — p5 stored `published_at` against the inspector dates for all candidates; p6 real generated profile on a frozen comparison; p7 real revoke of one member.
5. `node --input-type=module -e` on `governedState` (output in S10-R1-L1-3).
6. `git grep -n -E "<the seven R27 phrases>" -- docs src` (no output).
7. `grep` of the test files for `published_at`, `criteria_profile`, the R69 cases and the index query cases.
