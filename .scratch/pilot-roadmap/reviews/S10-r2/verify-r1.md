# S10 round 2: verification of the round 1 corrections (code head 88dc5235a2a9, pinned coord head e081f29)

Verifier: independent, fresh context. Method: read the correction range (`git diff a44155c19661 88dc5235a2a9 -- src tests docs`), ran the round 1 regression tests, and ran own probes through the managed wrapper (real PostgreSQL, real `/api/v1` routes through `ReviewApp.api.handle`).

Runs (all through `dbtest_lock.sh --managed review`, one at a time):

| Run | Command | Result | Log |
| --- | --- | --- | --- |
| 1 | `uv run --locked pytest tests/test_workspace_inspector.py tests/test_workspace_gf1.py tests/test_workspace_http.py -k "published_at or purges_body or blocked_member or zero_member or cuts_human or deeply_nested or excerpt_walk or damaged_criteria or source_link_validation or unconvertible or not_marked_english" -q` | `46 passed, 182 deselected` | `work-verify/run1.log` |
| 2 | `uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -s -q OUT/work-verify/test_probe_r2.py` | `2 failed, 51 passed`; the 2 failures are my own setup (PostgreSQL refuses to store a 1,200/3,000-deep `account_key`: `index row requires 9896 bytes`), not product results | `work-verify/run2-stdout.log` |
| 3 | same form, `OUT/work-verify/test_probe_r2b.py` | `8 passed` | `work-verify/run3-stdout.log` |
| 4 | `node --test tests/client/workspace.test.mjs` (and `i18n.test.mjs`) | `pass 15, fail 0` (and `pass 6, fail 0`) | terminal |

Probe output lines below are literal (`PROBE ...` lines of the run logs). "Fails on the uncorrected code" is judged from the diff plus the commit order (each `test(S10): failing regression for ...` commit precedes its `fix(S10)` commit); I did not check out the old code.

General notes:

- The contract in the tree at HEAD equals `inputs/S10-contract.md`. `.scratch/pilot-roadmap/reviews/S10-constraints.md` at the pinned head e081f29 equals `inputs/S10-constraints.md` (ends with S10-R1-C2 and S10-R1-C4). At the code head 88dc5235a2a9 alone that file has no `S10-R1-C*` line (`git show 88dc5235a2a9:.scratch/pilot-roadmap/reviews/S10-constraints.md | grep -c S10-R1-C` gives `0`); the entries arrive through the coord merge. The fix summary sentence "copied from the control checkout" is therefore true only for the pinned head. No effect on a verdict.

---

## S10-R1-C1 — `published_at` of observed items: FIXED

- Code: `src/smi_ingestion/support/reader.py:245,330-333` (`IngestedEvidence.read(..., published_at=True)` reads the first observed `published_at` assertion of the nominated derivation, only inside the permitted branch, in the caller connection); `src/smi_campaigns/reads.py:374-376,398` (`_values` passes `published_at=True` and uses `value['published_at']`). `reads.py` holds no `field_assertions` SQL. Default `published_at=False` leaves the result of other callers unchanged.
- Test: `tests/test_workspace_inspector.py::test_real_candidate_observed_items_carry_stored_published_at[frozen|current]` passed (run 1). Real path (route, real DB). Fails on the old code: the old `_values` looked for the date among the support assertions only (`author_account`, `caption`), so it gave null.
- Probe (run 2):
  - `PROBE C1 stored published_at rows: [('observed', '2025-09-12T04:07:52+00:00')]`
  - `PROBE C1 support fields: ['author_account', 'caption']`
  - `PROBE C1 observed published_at: [('author_account', '2025-09-12T04:07:52+00:00', '2026-10-05T04:15:22.231871+00:00', '2026-11-27T00:29:52.383154+00:00'), ('caption', '2025-09-12T04:07:52+00:00', ...)]` (differs from `captured_at` and `ingested_at`)
  - `PROBE C1 not_returned state: [None]` (assertion state changed to `not_returned` gives null)
- Blocked member control (`can_display=false` gives no item) is in the test. Docs: `docs/local-review.md` Inspector read states the date source.
- Observation (not a verdict change): the value is returned as stored under a `*_at` key, which the excerpt never cuts. `PROBE C1 3000-char published_at: (200, [3000], [()])` — a tampered non-date string of 3,000 characters is returned uncut with no `truncated_fields`. Synthetic input (SQL tamper). The contract classes dates as never cut, and S10-M1 covers the size limit.

## S10-R1-C2 — revoked or expired member purges the body (decided; contract and docs change): FIXED

- No code change for C2 in the range (commit 6c1f64c touches docs and contract only).
- Contract AC7 (`S10-contract.md:112`): "One member display-withdrawn (`can_display = false`) ... A revoked or expired member is a retention loss (`body_state: "purged"`); ... a later restored policy does not bring the body back. [S10-R1-C2]"; row R112 added.
- Docs: `docs/local-review.md:531` states the same rule.
- Constraint S10-R1-C2 is present at the pinned head (see general note).
- Pin test: `test_revoked_or_expired_member_purges_body_permanently[revoked|expired]` passed (run 1); real path.
- Probe: `PROBE C3 revoked+10s: {... 'availability': 'partial', 'body_state': 'purged', 'members': [('unavailable', 'source_policy_denied'), ('available', None)] ...}` and `PROBE C3 display-false+10s: {... 'body_state': 'withheld_member_unavailable' ...}`.

## S10-R1-C3 — expiry of a blocked member bounds the deadline: FIXED

- Code: `src/smi_ingestion/support/reader.py:235` (expiry needs `can_display` and `can_retain`); `src/smi_ingestion/evidence_sets/reader.py` `validity` still delegates; `src/smi_campaigns/reads.py:277-285` (knowledge validity first; `display_ids` excludes members with an unsupported interpretation). The owner lists are passed on unfiltered (`_owner`). Knowledge and campaigns owners return empty expiry lists (`src/smi_knowledge/queries/store.py:241`, `reads.py:191`).
- Test: `test_blocked_member_expiry_does_not_bound_deadline[retention-denied|interpretation-withdrawn]` passed (run 1); real path; fails on the old code (old condition was `can_display` only; old `display_ids` was `order[:100]`).
- Probes (run 2), deadline in seconds after `checked_at`:
  - `PROBE C3 revoked+10s: ... 'members': [('unavailable', 'source_policy_denied'), ('available', None)], 'deadline_s': 30.0`
  - `PROBE C3 unreadable: ... [('unavailable', 'source_policy_unreadable'), ('available', None)], 'deadline_s': 30.0`
  - `PROBE C3 display-false+10s: ... 'deadline_s': 30.0`
  - `PROBE C3 superseded-derivation+10s: ... [('review_required', 'superseded_review_required'), ('available', None)], 'deadline_s': 9.972332` (review_required still counts, as the binding rule says)
  - `PROBE C3 available+10s: ... 'deadline_s': 9.981359` (R8 control)
  - `PROBE C3 current-knowledge available +10s: ... 'deadline_s': 9.981714` (current-knowledge mode uses the same owner method)
- Docs: `docs/local-review.md` (composition paragraph) says "(available or review_required) ... A member that is `unavailable` for any reason adds no expiry".

## S10-R1-C4 — zero-member candidate and the dataset checks (decided): FIXED

- Code: `src/smi_ingestion/evidence_sets/reader.py` new public `check_dataset` (content-free, caller connection); `validity` calls it; `src/smi_campaigns/reads.py:288-291` calls it for `frozen and not order`. `reads.py` holds no `evidence_sets` SQL.
- Test: `test_zero_member_candidate_of_synthetic_or_incomplete_dataset_is_withheld[synthetic|manifest-mismatch|no-defect]` passed (run 1); real path; exact body equality (so no `account_key`/`origin`); fails on the old code (old code skipped every check when `order` was empty).
- Probes (run 2), zero-member and, for comparison, a candidate with members of the same dataset:
  - `PROBE C4 zero-member synthetic: (... 'content_state': 'withheld' ..., {'selection': {'kind': 'comparison_candidate', 'candidate_id': '2b6c...'}, 'reason': 'restricted', 'exclusion': 'synthetic_evidence_excluded'})`; with members: the same body.
  - `PROBE C4 zero-member mismatch: (..., {'selection': {...}, 'reason': 'unavailable'})`; with members: the same body.
  - `PROBE C4 zero-member both-defects: ... 'reason': 'restricted', 'exclusion': 'synthetic_evidence_excluded'`; with members: the same.
  - `PROBE C4 zero-member synthetic+flag: ({'status': 200, 'content_state': 'source_free', ... 'members': []} ...)` (`?synthetic=true` passes the check, as for members).
- Contract: AC4 envelope "Order" bullet and R51/R114; docs: `docs/local-review.md` envelope paragraph. Constraint S10-R1-C4 present at the pinned head.

## S10-R1-C5 — excerpt bound in lists and judgment `reason`: FIXED

- Code: `src/smi_review/workspace.py:28-98` (`_EXEMPT` without `reason`, `_CODE_LISTS`, `_JUDGMENT_LISTS`, `_text_key`, iterative path-dependent `excerpt`); docstring updated; `docs/local-review.md` index/detail paragraph updated.
- Test: `test_detail_cuts_human_text_in_lists_and_judgment_reason[cjk-emoji-3000|one-point-one-mb]` passed (run 1); real path (SQL tamper, real routes); fails on the old code (list strings uncut; 1.1 MB gave 500; `reason` was exempt).
- Probes (run 2):
  - Pure, lengths after `excerpt(..., 2000)` of 3,000-character inputs: `PROBE excerpt-shape: {"conflicts": [{"reason": 2000, "truncated_fields": [6]}], "derived": {"judgments": [{"label": 2000, ..., "reason": 2000, "support_ids": [3000], ...}], "unknowns": [3000]}, "document": {"criteria": [{"id": 3000, "kind": 3000, "label": 2000, "terms": [2000], ..., "value": 2000}], "known_accounts": [3000], "languages": [2000], "platforms": [2000, 2], "product_ids": [3000], ...}, "members": [{"assertion_ids": [3000], "observation_id": 3000, "reason": 3000}], "observed": [{"locator": 2000, "published_at": 3000, "source_reference": 2000, ..., "value": [2000, [2000]]}], "reason": 3000}` — human text in lists and judgment/conflict reasons cut; member reason, IDs, `*_ids`, `unknowns`, criterion `id`/`kind` uncut. Matches (1)-(3).
  - Real: `PROBE C5 1.1MB entry in document.platforms: (200, None, 200)`; `PROBE C5 1.1MB list entry in executable_profile: (200, ['extra_terms'])`.
  - `PROBE C5 1.1MB entry in document.product_ids: (500, 'response_too_large', 200)` and the same for `known_accounts`: these lists stay uncut by the non-binding note of the finding and fall under known limit S10-M1. Not a defect of this correction.
- Observation (no real caller): `excerpt` of a top-level list does not cut the list's own strings (`PROBE excerpt-top-level-list: [3000, {'a': 2000, 'truncated_fields': [1]}]`); every route passes an object.

## S10-R1-C6 — deeply nested stored value gives 503: PARTIAL

Fixed (all instances the finding lists):

- Code: `src/smi_campaigns/reads.py:30,43-62` (`STORED_DEPTH = 32`, `_too_deep`, `_decode`), `:81` (`reason` must be a string), `src/smi_review/workspace.py` iterative `excerpt`.
- Test: `test_deeply_nested_stored_document_is_unreadable_not_503` (3 tampers x depths 1,200 / 3,000 / 10,000) and `test_excerpt_walk_returns_at_doubled_depth_in_bounded_time` passed (run 1); real path; depths 1,200 and 3,000 fail on the old code.
- Probes: boundary `PROBE C6 document extra brackets 31: (200, False, 200, False, 200, None)` (document depth 32, readable), `... brackets 32: (200, True, 200, True, 200, 'campaign_brief_unreadable')`, `... 1200: (200, True, 200, True, 200, 'campaign_brief_unreadable')`; `PROBE C6 account_key depth 40: (200, 'governed', {... 'unreadable': 'candidate_identity_unreadable'})`; a comparison that pins a criteria interpretation (second read path, `CampaignStore.read_interpretation`): `PROBE document depth 3000, comparison pins an interpretation: (200, 'governed', None, 'shown', 'campaign_brief_unreadable', None)`, `PROBE interpretation executable_profile depth 3000: (200, 'governed', None, 'shown', None, None)`.

Still failing (one sibling instance of the same class, not in the finding's list):

- Instance: a too-deep stored **observed value** (`field_assertions.value`, ingestion owner) of a support assertion of the candidate, read by the same inspector route.
- Expected (class rule of the finding, S10-G15): 200, the item unreadable or withheld, the rest unchanged. Actual: 503 `unavailable` for the whole read.
- Literal output (run 3): `PROBE field_assertions.value depth 1200: (503, 'source_free', 'unavailable', None, None, 'RecursionError at smi_ingestion/support/reader.py:31 <- smi_ingestion/support/reader.py:31 <- smi_ingestion/support/reader.py:31')`. Controls (run 2): `PROBE C6 observed value depth 20: {'status': 200, ...}`, `depth 40: {'status': 200, 'content_state': 'governed', ...}`.
- Reproduction (verbatim, `work-verify/test_probe_r2b.py::test_p_observed_value_deep`):
  ```python
  app, store, created, view = workspace            # fixture of tests/test_workspace_inspector.py
  candidate_id, _ = candidate_with_support(store, view)
  assertion = sql(store.db, 'SELECT source_assertion_id FROM comparison_support WHERE candidate_id=%s AND source_assertion_id IS NOT NULL ORDER BY id', (candidate_id,))[0]['source_assertion_id']
  sql(store.db, 'UPDATE field_assertions SET value=%s::jsonb WHERE id=%s', ('[' * 1200 + ']' * 1200, assertion))
  app.api.handle('GET', f'/api/v1/evidence/candidates/{candidate_id}')   # -> 503
  ```
  Command: `dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -s -q OUT/work-verify/test_probe_r2b.py`.
- Cause: the recursive `_json_value` in `src/smi_ingestion/support/reader.py:28-31` raises `RecursionError` inside `IngestedEvidence.read`, which `reads._values` calls (`src/smi_campaigns/reads.py:374`). `_json_value` predates the ticket base (blame 09f3d18d9), and the finding's scope sentence is "reads and excerpt only", so the correction did what its instruction asked; the exposure through the S10 inspector route remains.
- Input: synthetic (SQL tamper only, the same kind of input as the three listed tampers). I found no documented caller or user path that stores a field value nested 1,200 levels.

## S10-R1-C7 — owner time that cannot convert to UTC: FIXED

- Code: `src/smi_review/api/contracts.py:75-96` (`owner_metadata_valid` converts every time and `checked_at + 300 s` inside `try/except OverflowError`), `MAX_DISPLAY_AGE_SECONDS = 300` shared with `PresentationSettings` and `compose_governed`.
- Test: `tests/test_workspace_gf1.py::test_unconvertible_owner_time_is_withheld` (2 owners x 3 inputs) passed (run 1). It patches the owner result (as the finding instructs) and goes through the real route; fails on the old code (`OverflowError`).
- Probes (run 2):
  - Pure: `checked max -5: False`, `checked min +5: False`, `expiry max -5: False`, `expiry min +5: False`, `checked +300 overflow utc: False`, `expiries tuple with bad: False`; controls `ok: True`, `expiry max utc: True`, `checked +300 just fits: True`, `checked +300 overflow +5: True` (23:58+05:00 is 18:58 UTC, so no overflow; correct).
  - Third owner (ingestion, not in the test): `PROBE C7 ingestion owner unconvertible expiry: ({'status': 200, 'content_state': 'withheld', ...}, {'selection': {'kind': 'comparison_candidate', 'candidate_id': '3be3...'}, 'reason': 'unavailable'})`.
  - Real stored path (policy `expires_at` set with SQL): `9999-12-31T23:59:59-05:00` and `0001-01-01T00:00:00+05:00` give `200 governed`, member `('unavailable', 'source_policy_unreadable')`, deadline 30 s — the ingestion owner already classes such a policy unreadable (`readable_policy`, `src/smi_ingestion/evidence.py:80-88`), so no unconvertible time reaches the composer from stored data.
- Docs and contract AC5 Composition state the rule.

## S10-R1-C8 — index readable for a brief with damaged `criteria`: FIXED

- Code: `src/smi_campaigns/reads.py:123` (`if not _readable_brief(document)`), the detail uses the same function (`:162`, `:208`).
- Test: `test_index_marks_brief_with_damaged_criteria_unreadable[criteria-string|required-string]` passed (run 1); real path; exact item equality; fails on the old code.
- Probes (run 2), `(index status, index item keys, detail status, detail brief keys)`: `{catalog_id}=5`, `{criteria,0,value}=7`, `document - 'criteria'`, `{criteria,0}="x"`, `[]`, `null` each give `(200, ['campaign_id', 'unreadable'], 200, ['id', 'unreadable', 'version'])`. Profile only: `PROBE C8 profile damaged only: (200, ['brand_id', 'brief_version', 'campaign_id', 'created_at', 'objective', 'owner_id', 'shortlist_version', 'target_market'], 200, ['id', 'unreadable', 'version'])` (profile is not part of the index rule, as bound).
- Unpaged `list_campaigns` is not in the diff.

## S10-R1-C9 — client `governedState` for unknown availability: FIXED

- Code: `src/smi_review/static/client/workspace.mjs:89-94` (`GOVERNED_STATES`, else `UNAVAILABLE`), `:284` (no governed value rendered in that state; member list stays).
- Test: `tests/client/workspace.test.mjs` "unknown availability shows the unavailable state" — `✔` (run 4). It calls the real `governedState` for `future_code`, `unavailable`, `null`, missing, the three known values and zero members, and mounts the real inspector with a governed envelope: view state `unavailable`, EN text of `inspector.state.unavailable`, both member IDs listed, no observed/derived text. Fails on the old code (`'available'`).

## S10-R1-C10 — path from the index to the legacy campaign page: FIXED

- Code: `workspace.mjs:202` (`a` with `href="/campaigns/${id}"`, label `campaigns.openPage`), `catalogs.mjs` EN and KO keys. The target page holds both actions (`src/smi_review/views.py:260,274` in `campaign_page`). No legacy page changed in the range.
- Test: "detail links to the campaign page that holds the comparison and recommendation actions" — `✔` (run 4); mounted detail; fails on the old code (no such link). `i18n.test.mjs` catalog validation passes (6/6).
- Docs: `docs/user-guide.md:295` and `docs/local-review.md:93` describe `/` -> index -> detail -> **Open the campaign page ...** -> `/campaigns/{id}`.

## S10-R1-C11 — docs listed S10 as a later consumer: FIXED

- `git grep -n "S10 workspace/inspector" -- docs` gives no output. The S10 row is gone from the "Later consumer" table (`docs/local-review.md:646-`); the S12 and S15 rows stay.
- `docs/local-review.md:644`: "The S10 evidence inspector (`GET /api/v1/evidence/candidates/{candidate_id}`) is the installed governed consumer of these ports. S10 also installed the locale preference ... and retired the legacy home page of `GET /`."
- Other `S10` sentences in `docs/` (`git grep -n "S10" -- docs`) describe installed behaviour; none states an S10 obligation as future work.

## S10-R1-C12 — `GET /` marked English: FIXED

- Code: `src/smi_review/views.py:70-93` (`translated=True` gives `<div class="workspace-content">` without `lang="en"` and no `shell.legacyNote`), `src/smi_review/app.py:478` (`GET /` only), `review.css` rule for `.workspace-content`. Legacy pages keep `legacy-content lang="en"` and the notice.
- Test: `tests/test_workspace_http.py::test_root_index_is_not_marked_english` passed (run 1): real loopback HTTP; checks `campaigns.eyebrow`, `campaigns.title`, `campaigns.create`, `data-workspace-index`, `data-workspace-detail` for a `lang="en"` ancestor below `<html>`, no `shell.legacyNote`, and the `/campaigns/new` control. Fails on the old code. The test skips `<html lang="en">`; that is sound because the shell sets it to the active locale (`src/smi_review/static/client/i18n.mjs:58`).

## S10-R1-C13 — source link with a port and no host: FIXED

- Code: `src/smi_review/workspace.py:105` (`bool(parsed.hostname)`); `views.source_link` unchanged.
- Test: `test_source_link_validation` rows `http://:80/p`, `https://:443`, `http://user@:80/p`, `http://@example.com/p` passed (run 1); the first three fail on the old code (`netloc` was non-empty).
- Probes (run 2): `'http://:80/p': None`, `'https://:443': None`, `'http://user@:80/p': None`, `'http://@example.com/p': None`, `'http://:@example.com/p': None`, `'http:///p': None`, `'HTTP://:80': None`, `'http://': None`, `'http://?x': None`; controls `'http://[::1]:80/p'`, `'HTTPS://EXAMPLE.COM/p'`, `'http://127.0.0.1:8765/campaigns/new'`, `'https://example.com'` return the reference unchanged.
- Contract AC4 Source links and docs state the host-name rule.

---

FIXED 12 / NOT FIXED 0 / PARTIAL 1
