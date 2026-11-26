# S10 round 1: accepted findings (13 of 13 candidates: 11 REAL x3, 2 decided by the Answerer)

Severity: all three votes agree for every REAL candidate (C1 MAJOR; C3, C5-C13 MINOR). Round 1 corrects ALL accepted findings. Source of the instructions: the Validator's correction instructions, checked by the coordinator; items marked "non-binding" are suggestions the Implementor may replace. Product decisions for C2 and C4 come from the Answerer (answers/S10-r1-ans-decisions.md) and are binding. Reproductions: reviews/S10-r1/candidates.md (the Implementor does not read that folder; the facts below are enough).

Class note (series rule input): C6 and C7 are hostile-input robustness of reads (unconvertible or too-deep stored values); C5 is the value-cut bound; C2 and C3 are member-state composition; C10, C11 are docs drift; C12 is the shell language marking; C8 brief readability; C9 client state; C13 link validation; C1 a missing date source.

## S10-R1-C1 — `published_at` is null for every observed item of every real candidate (ticket MAJOR)
- Behaviour (binding, AC4 `observed` and "Separate dates"):
  - For each returned member with `availability: "available"`, every `observed` item has `published_at` equal to the stored value of that observation's `published_at` field assertion in the member's derivation, when that assertion has `state: "observed"`. Otherwise `published_at` is null.
  - This applies in frozen-dataset and current-knowledge modes.
  - The date must not come from another date or from the import time.
  - Blocked members still give no item and no date (AC7).
- Layers:
  - The ingestion owner must supply the date through a public read inside the caller transaction, under the display policy check. `reads.py` must not query `field_assertions` (that is foreign-owner SQL).
  - `src/smi_campaigns/reads.py:_values` uses that value.
  - Non-binding: an optional keyword of `IngestedEvidence.read` that adds the observation's observed `published_at`, or a separate content read in `smi_ingestion.support`. Existing callers of `IngestedEvidence.read` must keep their output unchanged.
- Failing test to commit first:
  - Name: `tests/test_workspace_inspector.py::test_real_candidate_observed_items_carry_stored_published_at`.
  - Input: the `workspace` fixture and `candidate_with_support(store, view)`. Add a second case with a current-knowledge comparison made by `prepare_current_comparison`, from the same fixture as `tests/test_workspace_current.py`.
  - Expected:
    - Each `observed` item of the first member has `published_at == "2025-09-12T04:07:52+00:00"`, which equals the stored assertion value.
    - Control: an observation without a `published_at` assertion gives null.
    - Control: after `can_display=false` on that member, it has no item.
- Scope: `_values` and the one ingestion read only. Do not add support rows to stored comparisons, and do not change `build_comparison` or historical membership. `docs/local-review.md` (Inspector read) must state the date source in the same change.

## S10-R1-C2 — A revoked or expired member purges the body (ticket MINOR (decided; contract and docs change, code stays))
DECISION (binding, S10-R1-C2): A revoked or expired member is retention loss: the candidate's saved summary is purged and a later restored policy does not bring it back; a member with only display denied hides the summary, which returns after the restore; in both cases the member counts as withdrawn and availability is partial.
  - Change no code.
- Amend AC7 so that it reads "One member display-withdrawn (`can_display = false`)", and add the sentence "a revoked or expired member is a retention loss (`body_state: "purged"`)".
- Amend `docs/local-review.md:531` in the same way.
- Pin test first (it passes on the current code; commit it as "test(S10): pin S10-R1-C2"): `tests/test_workspace_inspector.py::test_revoked_or_expired_member_purges_body_permanently`. Input: `big_candidate(..., 2)`. In case 1 set `revoked=true` on observation 1. In case 2 set `expires_at = db_now - 1 s`. Then read, restore the policy and read again. Expected: `availability: "partial"`, member 1 `source_policy_denied`, `body_state: "purged"`, a null stored body, and `purged` again after the restore. This test pins the behaviour that the docs then state.

## S10-R1-C3 — The expiry of a blocked member bounds the view deadline (ticket MINOR)
- Behaviour (binding, AC5 Expiries and S10-G5): the ingestion expiries include only members that the read reports as `available` or `review_required`. A member that is `unavailable` for any reason adds no expiry. This covers `source_policy_denied` from a retention loss with display still permitted, and `superseded_review_required` from the knowledge owner.
- Each owner's expiry list is still used as that owner returned it (S10-GATE-P1). Do not filter the list in the composer.
- Layers:
  - In `src/smi_ingestion/support/reader.py` `IngestedEvidence.validity`, an expiry needs `can_display` and `can_retain`. `EvidenceSetReader.validity` delegates to this method (`evidence_sets/reader.py:74`), so frozen mode gets the same fix.
  - In `src/smi_campaigns/reads.py:read_candidate_evidence`, compute `KnowledgeQueries.validity` before the ingestion validity call. `display_ids` then holds only returned members whose interpretations are all `supported`.
  - Update the `docs/local-review.md:542` sentence "The ingestion expiries are those of the returned members whose policy permits display" so that it says "(available or review_required)".
- Non-binding: instance 3 (a member that `_values` demotes at read time) needs no change.
- Failing tests first:
  - `tests/test_workspace_inspector.py::test_blocked_member_expiry_does_not_bound_deadline`, parametrized.
  - (a) `big_candidate(..., 2)` with observation 1 at `can_retain=false` and `expires_at = db_now + 10 s`.
  - (b) The fixture interpretation candidate with that interpretation at `support_state='withdrawn'` and its observation at `expires_at = db_now + 10 s`.
  - Expected in both: the member is `unavailable` and `display_valid_until == checked_at + 30 s`.
  - Control: R8 still holds (an available member that expires in 10 s gives `checked_at + 10 s`).
- Scope: the frontier and the member states stay unchanged (AC5 Port contents).

## S10-R1-C4 — A zero-member candidate skips the synthetic-dataset and manifest checks (ticket MINOR)
DECISION (binding, S10-R1-C4): The dataset checks run for every candidate before the member checks: a zero-post candidate of a synthetic dataset or of a dataset whose count differs from its manifest is withheld with the same outcome as a candidate with posts; the source-free response applies only when the dataset passes both checks.
- Behaviour:
  - For a frozen-dataset candidate with zero members, when the dataset is synthetic and `synthetic` is not `true`, give withheld `{selection:{kind,candidate_id}, reason:"restricted", exclusion:"synthetic_evidence_excluded"}`.
  - When the dataset manifest count differs, give withheld `{selection:{kind,candidate_id}, reason:"unavailable"}`.
  - In neither case may `selection` hold `account_key` or `origin` (S10-G11).
  - Non-binding: the same synthetic rule for a current-knowledge result.
- Layer: a content-free dataset-level check from `EvidenceSetReader` (public, inside the caller transaction) that `reads.py` calls when `order` is empty. `reads.py` must not read `evidence_sets` with SQL.
- Failing test first:
  - Name: `tests/test_workspace_inspector.py::test_zero_member_candidate_of_synthetic_or_incomplete_dataset_is_withheld`.
  - Input: the zero-member candidate shape of `test_marketer_known_candidate_without_support_is_source_free_empty`, then `UPDATE evidence_sets SET synthetic=TRUE`. Case 2 sets the manifest `expected_posts` to 1000.
  - Expected: the two withheld bodies above.
  - Control: G1 (no dataset defect) still gives `source_free` and `empty`.
- Scope: AC4 envelope kinds and S10-G1 must be amended to state the order.

## S10-R1-C5 — The excerpt bound skips strings in lists and values under exempt keys; a 1.1 MB `platforms` entry gives 500 (ticket MINOR)
- Behaviour (binding):
  - (1) Each string entry of a brief document list that holds human text (`document.platforms[]`) is cut at the read's bound. The object that holds the list gets `truncated_fields` with the list's key.
  - (2) The judgment `reason` text in `derived.judgments` and in `conflicts` is cut at 2,000, with its `truncated_fields`.
  - (3) IDs, codes and enum values are never cut: member `reason` codes, `*_id`, `*_ids` lists, `unknowns[]` codes, `truncated_fields`, account-key identity fields and criterion `kind`/`id`.
- Non-binding: `product_ids[]` and `known_accounts[]` identity values stay uncut, because they are IDs by meaning.
- Layer: `src/smi_review/workspace.py:excerpt`. The exemption must depend on the path, so that a judgment's `reason` is not treated like a member's `reason`.
- Update `docs/local-review.md:521` and the `excerpt` docstring in the same change.
- Failing test first:
  - Name: `tests/test_workspace_inspector.py::test_detail_cuts_human_text_in_lists_and_judgment_reason`.
  - Input: SQL sets `document.platforms` to `["가😀"*1500]` on the fixture campaign brief. A second case uses a 1,100,000-character platform entry. An inspector case sets one stored judgment `reason` to 3,000 characters.
  - Expected: the platform entry has 2,000 code points and `document.truncated_fields` contains `"platforms"`; the 1.1 MB case gives 200 (like the `objective` control); the judgment `reason` has 2,000 characters with `truncated_fields: ["reason"]`; member `reason` codes and the `assertion_ids` entries stay unchanged.
- Scope: the excerpt only. Do not change owner validation of brief input (`Brief.validate` is installed behaviour).

## S10-R1-C6 — A stored document nested about 1,000 to 10,000 levels gives 503, not `unreadable` (ticket MINOR)
- Behaviour (binding, S10-G15 and AC3/AC4): a stored value whose nesting is too deep for the read to process gives 200 with the item unreadable and the rest unchanged. This covers:
  - `campaign_briefs.document` (any key) and `executable_profile`, which give `{id, version, unreadable:"campaign_brief_unreadable"}` in the detail and `human` unreadable in the inspector;
  - `comparison_candidates.body` (including `judgments[].reason`), which gives `body_state:"unreadable"`.
- Layers:
  - In `src/smi_campaigns/reads.py`, `_decode` (or the readable checks) must classify a decoded value deeper than a fixed bound as `_UNREADABLE`. `_readable_body` must also require a judgment `reason`, when present, to be a string.
  - `workspace.excerpt` must not raise on its input (non-binding: an iterative walk or a depth guard).
  - Non-binding: the bound can be the API depth 32 if no valid stored document is deeper. Check this against the fixture documents.
- Failing test first:
  - Name: `tests/test_workspace_inspector.py::test_deeply_nested_stored_document_is_unreadable_not_503`, parametrized at depths 1,200 and 3,000.
  - Input: the three tampers above, made with SQL.
  - Expected: status 200 with the unreadable shape for each tamper; the index and the other briefs are unchanged.
  - Control: depth 10,000 keeps its current result.
- Scope: reads and excerpt only. Do not change the router's generic fallback.

## S10-R1-C7 — An aware owner time that cannot be converted to UTC raises `OverflowError`, not withheld (ticket MINOR)
- Behaviour (binding): `src/smi_review/api/contracts.py:owner_metadata_valid` returns False for an owner whose `checked_at`, or any expiry, cannot be converted to UTC. It also returns False when `checked_at + max(display_max_age, 300 s)` overflows. `compose_governed` then gives the withheld read, and the route gives 200 withheld `{selection:{kind,candidate_id}, reason:"unavailable"}`.
- Failing test first:
  - Name: `tests/test_workspace_gf1.py::test_unconvertible_owner_time_is_withheld`, parametrized.
  - Input: the three inputs above, as a patched `KnowledgeQueries.validity` or as campaigns-owner metadata, through `inspect(app, candidate_id)`.
  - Expected: 200 with `content_state: "withheld"` and data `{selection:{kind:"comparison_candidate",candidate_id}, reason:"unavailable"}`.
- Scope: `owner_metadata_valid` only. The `except (ValueError, TypeError)` gap in `envelope` is PRE-EXISTING at the base. Its fix is non-binding and out of scope.

## S10-R1-C8 — The index returns a readable item for a brief whose `criteria` is damaged (ticket MINOR)
- Behaviour (binding, AC1 and R69): `src/smi_campaigns/reads.py:campaign_page` marks an item unreadable exactly when `_readable_brief(document)` is false. That is the same document rule that the detail uses. The profile is not part of the index rule.
- Failing test first:
  - Name: `tests/test_workspace_inspector.py::test_index_marks_brief_with_damaged_criteria_unreadable`.
  - Input: the R69 second case (`criteria` set to `"x"`). Add one case with one criterion's `required` set to `"yes"`.
  - Expected: the index item is exactly `{campaign_id, unreadable:"campaign_brief_unreadable"}`, and the other items are unchanged.
- Scope: the paged call only. The unpaged `list_campaigns` keeps its installed behaviour (AC2).

## S10-R1-C9 — Client `governedState` shows `available` for an unknown, null or `unavailable` availability (ticket MINOR)
- Behaviour (binding): `governedState` returns `'empty'` when `total_members === 0`. It returns the value itself for `'available'`, `'partial'` and `'review_required'`, and `'unavailable'` for any other value, including null, missing and `'unavailable'`.
- The view then shows the `inspector.state.unavailable` text, and the members stay listed with their IDs.
- Non-binding: in that case, also do not render the governed values (fail closed).
- Failing test first:
  - Name: `tests/client/workspace.test.mjs`, test "unknown availability shows the unavailable state".
  - Input: `governedState({total_members: 2, availability: X})` for X in `'future_code'`, `'unavailable'`, `null` and missing; also a mounted inspector with a hand-made governed envelope.
  - Expected: `'unavailable'`, the DOM shows the EN text of `inspector.state.unavailable`, and the member IDs are still listed.
- Scope: `governedState` only.

## S10-R1-C10 — No path from the new index to the legacy campaign page; `docs/user-guide.md:295` still describes it (ticket MINOR)
- Behaviour (binding): the docs describe a path that exists. `docs/user-guide.md:295` and `docs/local-review.md:100-104` (Marketer workflow) must say how a marketer gets from `/` to the campaign page that holds **Compare current knowledge** and **Recommend and save automatically**.
- Non-binding, and recommended: give the detail a link to `/campaigns/{id}`, with a new catalog key in `campaigns.*` (EN and KO). S10-Q2 keeps that page, and AC13 does not forbid the link.
  - If chosen, add a failing test first in `tests/client/workspace.test.mjs`. Input: the mounted detail of one campaign. Expected: an `a` element with `href="/campaigns/<id>"`.
  - That link is a product choice, so the docs must then describe it.
- If the change is docs only, there is no product test. Verify it with `git grep -n "Open the campaign from" -- docs`.
- Scope: do not change the legacy pages (AC13 Unchanged).

## S10-R1-C11 — `docs/local-review.md` still lists S10 as a later consumer with open obligations (ticket MINOR)
- Behaviour (binding): no sentence in `docs/local-review.md` gives S10 obligations as future work.
  - Remove the S10 row from the "Later consumer" table, or restate it as installed (validity ports, locale preference and continuity, `GET /` legacy home retired).
  - Change `:634` so that it names the S10 inspector as the installed governed consumer.
- Test: none (docs). Verify with `git grep -n "S10 workspace/inspector" -- docs`, which must not find the obligation row.
- Scope: these two places only. The S12/S15 rows stay.

## S10-R1-C12 — `GET /` shows the "workflow is currently in English" notice and wraps the translated index in `lang="en"` (ticket MINOR)
- Behaviour (binding): on `GET /`, no catalog-marked S10 text (`campaigns.eyebrow`, `campaigns.title`, `campaigns.create`) and no workspace mount has an ancestor with `lang="en"`.
- Legacy pages keep the `legacy-content lang="en"` wrapper and their AC13 body markers unchanged.
- Non-binding, recommended: do not render `shell.legacyNote` on `GET /`, because it states that the shown workflow is in English.
- Layer: `src/smi_review/views.py` (`page` and its use by `workspace_index`, for example an optional argument for a translated body). Non-binding: the exact mechanism.
- Failing test first:
  - Name: `tests/test_workspace_http.py::test_root_index_is_not_marked_english` (or in `tests/test_review.py`).
  - Input: `GET /` through the loopback app.
  - Expected: the element with `data-i18n="campaigns.title"` and the `data-workspace-index` mount have no `lang="en"` ancestor; `GET /campaigns/new` still contains `class="legacy-content" lang="en"`.
- Scope: `views.page` and `workspace_index` only.

## S10-R1-C13 — A source link with a port and no host (`http://:80/p`) is returned as a link (ticket MINOR)
- Behaviour (binding, AC4 Source links): `smi_review.workspace.source_link` returns the reference only when the scheme is `http` or `https` (any letter case), `urlsplit(reference).hostname` is non-empty, and there is no user name or password (an empty `@` user name stays refused). Otherwise it returns `None`.
- Loopback hosts stay accepted (the S10-G18 known limit).
- Failing test first: add these cases to `tests/test_workspace_inspector.py::test_source_link_validation`:
  - `('http://:80/p', None)`, `('https://:443', None)` and `('http://user@:80/p', None)`;
  - controls that stay unchanged: `('http://127.0.0.1:8765/campaigns/new', <same>)` and `('HTTPS://EXAMPLE.COM/p', <same>)`.
- Scope: the new `source_link` only. Do not change `views.source_link`, because it is legacy, unchanged by AC13 and PRE-EXISTING.
