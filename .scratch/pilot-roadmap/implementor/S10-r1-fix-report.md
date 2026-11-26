# S10 round 1 correction report (S10-r1-fix)

Goal: correct all 13 accepted findings of S10 round 1 (S10-R1-C1 to C13). For each one, commit a failing regression (a pin for C2) and then the fix, with the contract, docs and rows in the same change. Nothing else changes.

Round base `170e390`. Ticket base `8761748`. Final code head `88dc523`.

## Lessons applied

- IMPLEM-001. The earlier rounds' regressions (S10-r1 rows, GF1 to GF5) stay in the focused set and in the full suite at the final head. See Checks.
- IMPLEM-002. Two predicates were replaced. For each one, the inputs that the old predicate accepted and rejected are listed below.
  - `source_link` (C13): `netloc` became `hostname`. Newly rejected: a port without a host (`http://:80/p`, `https://:443`). Still rejected: user information, also an empty `@` user (`http://@example.com/p`, new row), `//evil.test/p`, `https:evil`, `http://[::1`, non-strings. Still accepted: loopback, any scheme case, IPv6 `[::1]` with a host.
  - `campaign_page` (C8): the three-key check became `_readable_brief`. Newly rejected: a document without `catalog_id` or with a damaged `criteria`. Valid briefs always have both (`Brief.validate`), so every readable fixture item is unchanged (R69 control).
- IMPLEM-004. `excerpt` was changed from a recursive walk to an iterative walk. `test_excerpt_walk_returns_at_doubled_depth_in_bounded_time` doubles the depth (50,000 to 100,000) and asserts a bounded time and a real cut result. Measured locally: 0.019 s and 0.043 s. `_too_deep` is iterative too.
- IMPLEM-011. C6 closes one total boundary for the class. Every stored JSON value that `reads.py` decodes (document, profile, body, account key) goes through `_decode`, which bounds the depth. `excerpt` cannot raise on any depth. C7 catches `OverflowError` for every owner time, not one field.
- IMPLEM-014. The `docs/local-review.md` sentences that state each corrected behaviour are updated in the same fix commit. No AGENTS.md was edited (guarded). See "Open points".
- IMPLEM-015. C6 and C7 use the catalog C3.7 literal values on the stored-JSONB boundary and the owner-metadata boundary.
- IMPLEM-017. Each new row R111 to R123 maps to a test assertion (table below).
- IMPLEM-019. C3 covers both owner layers (ingestion flags and knowledge nomination) and both comparison modes, because frozen validity delegates. C4 checks both dataset conditions.

## Per finding

| Finding | Test commit | Fix commit | Response |
| --- | --- | --- | --- |
| S10-R1-C1 | `291c933` | `093622d` | fixed |
| S10-R1-C2 | `d6dd144` (pin, passes) | `6c1f64c` (contract and docs only) | fixed |
| S10-R1-C3 | `66e09d1` | `3d916e2` | fixed |
| S10-R1-C4 | `27f9f73` | `04af536` | fixed |
| S10-R1-C5 | `db6835e` | `eafe381` | fixed |
| S10-R1-C6 | `8c06cd5` | `40555ac` | fixed |
| S10-R1-C7 | `e8b5ed9` | `0e89d0b` | fixed |
| S10-R1-C8 | `aa9cbe1` | `3987f5c` | fixed |
| S10-R1-C9 | `b2a581f` | `8f173cc`, `88dc523` | fixed |
| S10-R1-C10 | `234802c` | `f3f8e18` | fixed |
| S10-R1-C11 | none (docs) | `319ec34` | fixed |
| S10-R1-C12 | `cb05bfa` | `b2b1aab` | fixed |
| S10-R1-C13 | `b4183b3` | `89e5b1c` | fixed |

`04d0c7e` holds only lint fixes in two new tests: `UTC` in place of `timezone.utc`, and `psql.SQL` in place of an f-string. It does not change an assertion.

### S10-R1-C1. Stored `published_at` on observed items

- Layer: `IngestedEvidence.read(..., published_at=True)` reads the observed `published_at` field assertion of the nominated derivation. It reads only for a permitted member, inside the caller transaction. `reads.py` has no `field_assertions` SQL. The default `False` leaves every existing caller unchanged.
- Test: `test_real_candidate_observed_items_carry_stored_published_at[frozen|current]`. The current case adds one observed `published_at` assertion with SQL, because the current fixture has none. Controls: a member without the assertion gives null, and `can_display=false` removes the items.
- Failing at `291c933`:
  ```
  tests/test_workspace_inspector.py:955: AssertionError: assert ([{'observation_id': 'bb94d0eb-…', 'assertion_id': 'ca9ef3d9-…', 'field': 'handle', 'state': 'not_returned', ...}] and False)
  FAILED tests/test_workspace_inspector.py::test_real_candidate_observed_items_carry_stored_published_at[frozen]
  FAILED tests/test_workspace_inspector.py::test_real_candidate_observed_items_carry_stored_published_at[current]
  2 failed, 115 deselected in 1.82s
  ```
- Passing at `093622d`: inspector and current suites, 119 passed.

### S10-R1-C2. A revoked or expired member purges the body (pin)

- Test: `test_revoked_or_expired_member_purges_body_permanently[revoked|expired]`. It passes on the code at `093622d` (3 passed with the existing R106 test). The first read gives `partial`, member 1 `source_policy_denied`, `purged`, and a null stored body. After the restore, the body stays `purged` and null. After the restore the member is `available`, so the test asserts `partial` only on the first read, as the decision states.
- Fix: AC7 now reads "One member display-withdrawn (`can_display = false`)" and has the retention-loss sentence. `docs/local-review.md` has the same change. No code changed.

### S10-R1-C3. Blocked members add no expiry

- Layer: `IngestedEvidence.validity` lists an expiry only when `can_display` and `can_retain` are both true. Frozen mode gets the same rule through delegation. `read_candidate_evidence` reads `KnowledgeQueries.validity` first and nominates only members whose interpretations are all supported. The composer does not filter the owner lists.
- Test: `test_blocked_member_expiry_does_not_bound_deadline[retention-denied|interpretation-withdrawn]`. The second case uses the first fixture candidate with two members, because a one-member candidate is withheld when its only member is blocked. Control: `test_expiry_ten_seconds_ahead_bounds_deadline` (R8).
- Failing at `66e09d1`:
  ```
  tests/test_workspace_inspector.py:1018: AssertionError: assert datetime.datetime(2026, 11, 26, 6, 9, 3, 526809, …) == (datetime.datetime(2026, 11, 26, 6, 8, 53, 547535, …) + datetime.timedelta(seconds=30))
  FAILED …test_blocked_member_expiry_does_not_bound_deadline[retention-denied]
  FAILED …test_blocked_member_expiry_does_not_bound_deadline[interpretation-withdrawn]
  2 failed, 1 passed, 118 deselected in 4.67s
  ```
- Passing at `3d916e2`: inspector, current, gf1 to gf3 and evidence-set suites, 246 passed.

### S10-R1-C4. Dataset checks before member checks

- Layer: new `EvidenceSetReader.check_dataset` (public, content-free, caller transaction). `validity` uses it too. `reads.py` calls it for a frozen candidate with zero members. The non-binding current-knowledge synthetic rule is not implemented. It would need a new knowledge-owner port.
- Test: `test_zero_member_candidate_of_synthetic_or_incomplete_dataset_is_withheld[synthetic|manifest-mismatch|no-defect]`.
- Failing at `27f9f73`:
  ```
  tests/test_workspace_inspector.py:1046: AssertionError: assert 'source_free' == 'withheld'
  FAILED …[synthetic]
  FAILED …[manifest-mismatch]
  2 failed, 1 passed, 121 deselected in 4.03s
  ```
- Passing at `04af536`: inspector, current and evidence-set suites, 148 passed.

### S10-R1-C5. The excerpt cuts list entries and judgment reasons

- Layer: `workspace.excerpt` uses a path rule. `reason` is human text only inside `judgments` and `conflicts`. List entries are cut unless the list is `*_ids`, `unknowns`, `product_ids`, `known_accounts` or `truncated_fields`. The docstring and `docs/local-review.md` are updated.
- Test: `test_detail_cuts_human_text_in_lists_and_judgment_reason[cjk-emoji-3000|one-point-one-mb]`. Each case also checks the judgment and its `conflicts` entry, the member reason codes and the `assertion_ids`.
- Failing at `db6835e`:
  ```
  cjk-emoji-3000: tests/test_workspace_inspector.py:1059 AssertionError (platforms entry returned with 3000 code points)
  one-point-one-mb: tests/test_workspace_inspector.py:1057: assert 500 == 200
  2 failed, 124 deselected in 3.21s
  ```
- Passing at `eafe381`: inspector and http suites, 152 passed.

### S10-R1-C6. Over-deep stored values are unreadable

- Layer: `_decode` gives `_UNREADABLE` for a value deeper than `STORED_DEPTH = 32`. The deepest valid stored shape is about 4 levels (the body `judgments[].support_ids`). The bound is checked against the fixtures: every campaign, comparison and inspector suite passes with readable fixture documents. `_readable_body` requires a string `reason` when one is present. `excerpt` became iterative in C5.
- Test: `test_deeply_nested_stored_document_is_unreadable_not_503`, for 3 tampers (document key, `executable_profile`, `judgments[0].reason`) at depths 1,200, 3,000 and the 10,000 control.
- Failing at `8c06cd5`. This head already has the iterative excerpt of C5, so the 503 at depths 1,200 and 3,000 no longer occurs. The document and body tampers are still returned as readable, and this is the failure:
  ```
  tests/test_workspace_inspector.py:1104: AssertionError: assert ('shown' == 'unreadable'
  FAILED …[document-1200]
  FAILED …[document-3000]
  FAILED …[body_reason-1200]
  FAILED …[body_reason-3000]
  4 failed, 6 passed, 126 deselected in 10.69s
  ```
  The profile tamper and depth 10,000 already gave the unreadable shape (the PostgreSQL text decodes to `RecursionError` or to a non-dict profile). They keep that result.
- Passing at `40555ac`: inspector, campaigns and current-comparison suites, 177 passed.

### S10-R1-C7. Unconvertible owner times

- Layer: `owner_metadata_valid` converts every time to UTC and checks `checked_at + 300 s` inside one `OverflowError` guard. `display_max_age_seconds` is at most 300 by validation, so `max(display_max_age, 300 s)` is always 300 s (`MAX_DISPLAY_AGE_SECONDS`). The `envelope` `except` gap is PRE-EXISTING and not touched.
- Test: `test_unconvertible_owner_time_is_withheld`, for 2 owners (campaigns, knowledge) and 3 inputs. The expiry `0001-01-01T00:00:00+05:00` was already withheld at the test head, because an expiry before `checked_at` is invalid. It stays as a control.
- Failing at `e8b5ed9`:
  ```
  tests/test_workspace_gf1.py:160: assert 503 == 200
  tests/test_workspace_gf1.py:71: AssertionError: assert ('governed' == 'withheld'
  FAILED …[campaigns-checked_max_minus_five]
  FAILED …[campaigns-checked_plus_max_age_overflows]
  FAILED …[knowledge-checked_max_minus_five]
  FAILED …[knowledge-checked_plus_max_age_overflows]
  4 failed, 2 passed, 53 deselected in 8.89s
  ```
- Passing at `0e89d0b`: gf1 and client-foundation suites, 111 passed.

### S10-R1-C8. Index brief rule

- Test: `test_index_marks_brief_with_damaged_criteria_unreadable[criteria-string|required-string]`. The unpaged `list_campaigns` is unchanged (R69 test).
- Failing at `aa9cbe1`:
  ```
  tests/test_workspace_inspector.py:1145: AssertionError: assert {'campaign_id...sion': 1, ...} == {'campaign_id...f_unreadable'}
  2 failed, 136 deselected in 2.81s
  ```
- Passing at `3987f5c`: 29 index tests passed.

### S10-R1-C9. Unknown availability

- Fix: `governedState` uses the three known values, and every other value gives `'unavailable'`. I chose the non-binding fail-closed option: in that state the inspector lists the members with their IDs and renders no governed values.
- Test: "unknown availability shows the unavailable state".
- Failing at `b2a581f`:
  ```
  AssertionError [ERR_ASSERTION]: future_code
    actual: 'available',
    expected: 'unavailable',
  ```
- Passing at `8f173cc`: Node 67 of 67.
- Follow-up `88dc523`: the focused managed run at `04d0c7e` failed `tests/test_h3_registries.py::test_no_client_literal_equals_an_api_code_outside_the_registry_module`, because my fix wrote the literal `'unavailable'` in `workspace.mjs` (lines 93 and 284). The registry rule allows that spelling only as `UNAVAILABLE` from `freshness.mjs`. The fix uses that constant. After it, `tests/test_h3_registries.py` passed 372 and Node passed 68 of 68. This was a defect of my correction, found by the shared suite before handoff (IMPLEM-001, IMPLEM-003).

### S10-R1-C10. Path from `/` to the campaign page

- I chose the recommended option. The detail has a link to `/campaigns/{id}` with the new key `campaigns.openPage` (EN and KO). `docs/user-guide.md:295` and the Marketer workflow of `docs/local-review.md` describe the path. Legacy pages are unchanged.
- Test: "detail links to the campaign page that holds the comparison and recommendation actions".
- Failing at `234802c`: `AssertionError [ERR_ASSERTION]: detail has a link to /campaigns/<id>` (pass 14, fail 1).
- Passing at `f3f8e18`: Node 68 of 68, and the catalog check passed (117 keys).
- `git grep -n "Open the campaign from" -- docs` now finds only the rewritten sentence at `docs/user-guide.md:295`.

### S10-R1-C11. Later-consumer docs (docs only, no product test)

- The S10 row is removed from the "Later consumer" table. The port sentence names the S10 inspector as the installed governed consumer and states the installed locale preference, the continuity and the retired legacy home of `GET /`. The S12 to S29 rows stay.
- Verification: `git grep -n "S10 workspace/inspector" -- docs` finds nothing (exit 1).

### S10-R1-C12. `GET /` is not marked English

- Layer: `views.page(..., translated=True)` renders no legacy notice and a `workspace-content` wrapper without `lang`. `ReviewApp.page` forwards the keyword, which the route needs to pass it. `review.css` gives `.workspace-content` the `.legacy-content` layout rules.
- Interpretation: `<html lang="en">` stays. The shell sets `document.documentElement.lang` to the active locale (`i18n.mjs:58`), so the test checks ancestors below `<html>`. If the Validator reads "ancestor" to include `<html>`, the server would need the effective locale at render time. That is outside the `views.page`/`workspace_index` scope.
- Test: `tests/test_workspace_http.py::test_root_index_is_not_marked_english`. Control: `/campaigns/new` keeps `class="legacy-content" lang="en"` and the notice.
- Failing at `cb05bfa`:
  ```
  tests/test_workspace_http.py:244: AssertionError: campaigns.eyebrow
  1 failed, 26 deselected in 2.21s
  ```
- Passing at `b2b1aab`: http, review and client-foundation suites, 105 passed.

### S10-R1-C13. Source link host

- Test: the new rows of `test_source_link_validation` are `http://:80/p`, `https://:443`, `http://user@:80/p` and `http://@example.com/p`. The controls `http://127.0.0.1:8765/campaigns/new` and `HTTPS://EXAMPLE.COM/p` were already rows.
- Failing at `b4183b3`:
  ```
  tests/test_workspace_inspector.py:721: AssertionError: assert 'https://:443' == None
  FAILED …[http://:80/p-None]
  FAILED …[https://:443-None]
  2 failed, 11 passed, 129 deselected in 0.33s
  ```
  `http://user@:80/p` was already refused because of the user name.
- Passing at `89e5b1c`: 14 source-link tests passed. `views.source_link` is unchanged.

## New rows and their proof (IMPLEM-017)

| Row | Test |
| --- | --- |
| R111 | `test_real_candidate_observed_items_carry_stored_published_at` |
| R112 | `test_revoked_or_expired_member_purges_body_permanently` |
| R113 | `test_blocked_member_expiry_does_not_bound_deadline`, control `test_expiry_ten_seconds_ahead_bounds_deadline` |
| R114 | `test_zero_member_candidate_of_synthetic_or_incomplete_dataset_is_withheld` |
| R115 | `test_detail_cuts_human_text_in_lists_and_judgment_reason` |
| R116 | `test_deeply_nested_stored_document_is_unreadable_not_503`, `test_excerpt_walk_returns_at_doubled_depth_in_bounded_time` |
| R117 | `test_unconvertible_owner_time_is_withheld` |
| R118 | `test_index_marks_brief_with_damaged_criteria_unreadable`, `test_unpaged_list_keeps_installed_behaviour_and_paged_marks_unreadable` |
| R119 | Node "unknown availability shows the unavailable state" |
| R120 | Node "detail links to the campaign page …" |
| R121 | `git grep` verification above, and `test_docs_state_the_s10_routes_limits_and_rewrite_the_s04_absence_sentences` still passes |
| R122 | `test_root_index_is_not_marked_english` |
| R123 | `test_source_link_validation` |

## Open points

- AGENTS.md: `src/smi_ingestion/support/AGENTS.md` does not yet name the `published_at` keyword of `read`. `src/smi_ingestion/evidence_sets/AGENTS.md` does not yet name `check_dataset`. No sentence there contradicts the change. Editing them needs the product owner's approval, so I left them. `docs/local-review.md` states both.
- C4 current-knowledge synthetic rule (non-binding) is not implemented.
- C12 `<html lang>` interpretation (above).

## Checks

- Static checks, run directly. The guard stops `tools/check.py --static` before the other tools, as in earlier rounds.
  - ruff on `src`, `tests` and `tools`: all checks passed.
  - mypy on the 7 changed Python product files: no issues.
  - import-linter: 11 contracts kept.
  - `check_docs.py`: links, ERD, symlinks and freshness passed.
  - `node tools/check_client.mjs`: 117 keys, 121 references.
  - `node --test tests/client/*.test.mjs`: 68 passed.
- Guard: `tools/check.py --static --base 8761748` reports the same 9 diagnostics as S10-r1 and S10-gf1, and no other diagnostics. They are 7 PROTECTED_CHANGE (AGENTS.md from earlier rounds), plus `tests/test_review.py:384` TEST_CHANGE and `:394` ASSERTION_CHANGE (the approved line). This dispatch edited no existing test, helper, fixture or AGENTS.md. With its default base HEAD~1 the guard also lists my own new-test lint edits (`04d0c7e`). Those files are new against the ticket base.
- Focused managed run at `04d0c7e` (`implementor-20261126154112-66439`): 1170 passed and 1 failed (`test_h3_registries.py::test_no_client_literal_equals_an_api_code_outside_the_registry_module`). It covered all S10 files, `test_review`, `test_client_foundation`, `test_h3_registries`, `test_h3_docs_freshness`, `test_cli`, `test_campaigns`, `test_current_comparisons`, `test_evidence_sets`, `test_publications` and `test_knowledge_queries`. The failure was fixed in `88dc523`, and then `test_h3_registries.py` passed 372.
- Recorder at `88dc523`, label S10-r1-fix, base `8761748e049098b66ea1279e871ea9cefd6d027e`, managed run `implementor-20261126155421-75623`.
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/88dc5235a2a9-1795676064740675000-3cd3c75da5b14d06908d058e0f893839.json`.
  - Wrapper child code 1 (`CHECK_FAILED`). Record `valid: true`, `exit_code: 1`, stages `{node: not_run, python: not_run}`. The only diagnostics are the 9 above.
- Full serial managed pytest at `88dc523`: managed run `implementor-20261126155439-76237`, `uv run --locked pytest -q --tb=short`. Result: **4783 passed**, 0 failed, 0 errors, in 3542.57 s (59 min 3 s). Wrapper exit 0. The run was not stopped.
- IMPLEM-001: the earlier rounds' accepted reproductions (S10-r1 rows R1 to R106, GF1 to GF5, R107 to R110) are tests in the full suite, and all of them pass at `88dc523`. No earlier result changed.
