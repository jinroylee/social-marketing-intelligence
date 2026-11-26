# S10 review round 1 — Validator vote (blind third voter)

role: validator · generation: 1e274b7cd8584b8cb14273443280b3f1 · dispatch_id: S10-r1-validate

## Activation

```
$ pwd
/Users/makinarocks/smi-h2/sources/validator/1e274b7cd8584b8cb14273443280b3f1/tree
$ git rev-parse HEAD
27e777fbfd28afc79a7e3dcab61d8fe0025bb2d5        (= pinned SHA)
$ git branch --show-current
(empty: detached HEAD)
```

## Method

- My own probes are outside the tree, in the session scratchpad: `probes/test_vprobe.py` (database) and `probes/nodb.py` (functions). The full paths are in the result file.
- Database run, through the managed wrapper: `dbtest_lock.sh --managed validator -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q -s --basetemp=<scratch>/bt <scratch>/probes/test_vprobe.py`. The run was `validator-20261126145026-34708` and gave `7 passed`.
- Function probes: `dbtest_lock.sh --managed validator -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B <scratch>/probes/nodb.py`, and one `node --input-type=module` one-liner.
- I did not rerun the full suite. The check records and `S10-full-suite.log` ("4749 passed") exist, and no probe contradicts them.
- I did not open any vote, hunt, candidate-C*, plan-gate or probe file next to `candidates.md`, or any path on the isolation list.

Tally: REAL 11 (MAJOR 1, MINOR 10), NOT REAL 0, PRODUCT DECISION 2 (C2, C4).

---

## C1 — `published_at` is null for every observed item of every real candidate

**Vote: REAL · MAJOR · own_repro=true**

Evidence (`test_c1_published_at`, the standard frozen fixture `comparison(campaigns)`):
```
VPROBE C1 stored published_at of member: [{"field": "published_at", "state": "observed", "value": "2025-09-12T04:07:52+00:00"}]
VPROBE C1 support-row fields: ["author_account", "caption"]
VPROBE C1 observed items: [["author_account", null, "2026-10-05T04:15:22.231871+00:00"], ["caption", null, "2026-10-05T04:15:22.231871+00:00"]]
VPROBE C1 published_at of all candidates: [[null, null], ... 17 candidates, every value null ...]
```

- Cause, from the code:
  - `src/smi_campaigns/reads.py:369` takes `published` only from `value['assertions']`.
  - `IngestedEvidence.read` (`src/smi_ingestion/support/reader.py`, the `f.id=ANY(%s::uuid[])` query) returns only the support-row assertion IDs.
  - `src/smi_campaigns/comparison.py:98-108` writes support rows only for `author_account`, the interpretation assertions and (in current mode) the first assertion. It never writes one for `published_at`.
- Severity: contract AC4 `observed` requires each item to carry "the dates `published_at`, `captured_at`, …", and "Separate dates … A null date stays null; it is never replaced". Here a stored, observed date is reported as null. The spec says the inspector renders "independent dates".
- The input is REAL: every candidate that `build_comparison` makes.
- This is a wrong result on a reachable input that the contract covers, so it is MAJOR. No S10 acceptance item (A01–A05) checks the dates, so it is not a BLOCKER.

**Correction instruction (if accepted)**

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

---

## C2 — A revoked or expired member purges the body (`purged`), not `withheld_member_unavailable`

**Vote: PRODUCT DECISION · (MAJOR if reading B is chosen) · own_repro=true**

Evidence (`test_c2_revoked_expired`, `big_candidate` with 2 observations; change the policy of observation 1, read, restore, read again):
```
VPROBE C2 display: ["governed","partial","withheld_member_unavailable",[["unavailable","source_policy_denied"],["available",null]],"stored_body_null",false,"after_restore","available","shown"]
VPROBE C2 revoked: ["governed","partial","purged",[...same...],"stored_body_null",true,"after_restore","available","purged"]
VPROBE C2 expired: ["governed","partial","purged",[...same...],"stored_body_null",true,"after_restore","available","purged"]
```

The behaviour reproduces. The contract states both readings:

- **Reading A (the code is correct).** AC5 names "a policy field that drives retention (`can_retain`, `revoked`, `expires_at`)".
  - `policy_permits(policy, 'retain', at)` (`src/smi_ingestion/evidence.py:97`) is false when the policy is revoked or expired.
  - The ingestion owner itself purges the source observation on the same rule (`reader.py` `lost`).
  - The installed legacy `read_comparison` purges on revocation (`tests/test_current_comparisons.py:76-79`).
  - `src/smi_campaigns/AGENTS.md` says "retention withdrawal purges copied bodies".
  - AC4 `body_state` precedence puts `purged` first, and AC7 says "Retention loss … purges".
  - Under this reading, AC7's parenthetical "(`can_display = false`, `revoked`, or expired)" and the `docs/local-review.md:531` sentence "A withdrawn member withholds the whole body" are wrong for revoked and expired members.
- **Reading B (the code is wrong).** AC7 "One member withdrawn (`can_display = false`, `revoked`, or expired) … `body_state: "withheld_member_unavailable"`" is literal. Only `can_retain = false` is a "retention loss" (R48 uses only `can_retain=false`).
  - The cost of the code under this reading is irreversible data loss of the copied body on a routine expiry.
- S10-G5 and S10-M3 do not settle which reading applies.

**Correction instruction (for the reading the owner chooses)**

- If A:
  - Change no code.
  - Amend AC7 so that it reads "One member display-withdrawn (`can_display = false`)", and add the sentence "a revoked or expired member is a retention loss (`body_state: "purged"`)".
  - Amend `docs/local-review.md:531` in the same way.
  - Failing test first: `tests/test_workspace_inspector.py::test_revoked_or_expired_member_purges_body_permanently`. Input: `big_candidate(..., 2)`. In case 1 set `revoked=true` on observation 1. In case 2 set `expires_at = db_now - 1 s`. Then read, restore the policy and read again. Expected: `availability: "partial"`, member 1 `source_policy_denied`, `body_state: "purged"`, a null stored body, and `purged` again after the restore. This test pins the behaviour that the docs then state.
- If B:
  - The purge map in `src/smi_campaigns/reads.py:284-285` must purge only for a readable policy whose stored `can_retain` flag is false.
  - That requires the ingestion validity member state to expose the stored `can_retain` flag apart from `policy_permits` (a new key, non-binding name).
  - The ingestion owner's own observation purge on revoke or expiry (`reader.py` `lost`) is installed behaviour. Do not change it without a separate decision.
  - Failing test first: the same name with `…_withholds_body_without_purge`, the same input. Expected: `body_state: "withheld_member_unavailable"`, a stored body that is not null, and `shown` after the restore.
- Scope (both readings): R48 (`can_retain=false` purges) and R71 (an unreadable field purges nothing) must stay as they are.

---

## C3 — The expiry of a blocked member bounds the view deadline

**Vote: REAL · MINOR · own_repro=true**

Evidence (`test_c3_blocked_member_expiry`: observation 1 has `can_retain=false` and `expires_at = now + 10 s`; observation 2 has no expiry):
```
VPROBE C3 retention-lost member: ["governed", [["unavailable","source_policy_denied"],["available",null]], "deadline-checked s", 9.983978]
```

- Cause, from the code: `src/smi_ingestion/support/reader.py:235-237` adds an expiry when `can_display` alone is true. `reads.py:_member_state` blocks members on `can_display and can_retain`, and blocks unsupported interpretations after that. `reads.py` nominates `display_ids=order[:MEMBER_LIMIT]` before it computes the member states.
- Severity: AC5 Expiries requires "the policy `expires_at` values of the members whose policy permits display at `checked_at` (`available` or `review_required`)". S10-G5 says "the view deadline comes only from permitted members". R55 says "M1 expiry not counted". Here the deadline is 10 s, not 30 s.
- The input is REAL but rare. The effect is in the safe direction (a shorter lease, no leak), so it is MINOR.

**Correction instruction**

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

---

## C4 — A zero-member candidate skips the synthetic-dataset and manifest checks

**Vote: PRODUCT DECISION · (MINOR if reading B is chosen) · own_repro=true**

Evidence (`test_c4_zero_member_synthetic_and_manifest`: a `marketer_known` candidate with no support, in the fixture comparison):
```
VPROBE C4 synthetic dataset zero-member: ["source_free", {"kind":"comparison_candidate",...,"account_key":{"kind":"account","platform":"tiktok","namespace":"web:public","native_id":"absent"},"origin":"marketer_known"}]
VPROBE C4 synthetic dataset supported: ["withheld", {"kind":"comparison_candidate","candidate_id":"cc5d2a45-..."}]
VPROBE C4 manifest mismatch zero-member: ["source_free", [...all governed keys...]]
VPROBE C4 manifest mismatch supported: ["withheld", ["reason","selection"]]
```

- Cause, from the code: `reads.py:262`. The `if order:` guard skips both validity calls, and those calls hold the synthetic check and the manifest check.
- The behaviour reproduces, and two binding rules apply to the same input:
  - **Reading A (the code is correct).** S10-G1 says "A candidate with no support members returns a successful source-free response with the view state 'empty'". S10-G8 speaks of "a selection that contains a synthetic member", and this selection contains none. No source value is returned (the account reference and criteria are human input).
  - **Reading B (the code is wrong).** S10-G27 ("A frozen dataset whose count differs from its manifest gives a withheld envelope") and R94 ("Frozen-dataset candidate of a synthetic dataset … withheld") are dataset-level gates. An "empty, all unknown" view made from an incomplete or synthetic dataset presents a derived absence as real evidence. The pre-S10 reader refuses the whole synthetic comparison.
- The constraints do not order G1 against G27 and R94, and the decided list says a disagreement with a constraint is a QUESTION, not a defect. That is why I vote PRODUCT DECISION.

**Correction instruction (for reading B)**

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

---

## C5 — The excerpt bound skips strings in lists and values under exempt keys; a 1.1 MB `platforms` entry gives 500

**Vote: REAL · MINOR · own_repro=true**

Evidence (`test_c5_platform_not_cut`: SQL sets the brief `document.platforms`):
```
VPROBE C5 detail platforms lengths: [200, [3000], null]
VPROBE C5 detail 1.1 MB platform: [500, {"code": "response_too_large", ...}]
VPROBE C5 control 1.1 MB objective: [200, ["objective"]]
```

- Cause, from the code: `src/smi_review/workspace.py:42-43` returns strings directly inside a list unchanged. `:49-50` never cuts a value under a key in `_EXEMPT` (including `reason`, `platform` and `namespace`) or a key that ends in `_id`.
- `platforms` is free human text: `smi_review.app.brief_from_form`, with `Brief.validate` requiring only non-empty text.
- Severity: the contract Excerpt bound says "every source and human text value (JSON string that is not an ID, code, enum value or date) … is cut". S10-M1 says the same, and R67(b) requires 200 for large human values.
- The known limit S10-M1 covers only a response that is "still over 1 MiB after the cut". Here the cut never applies.
- The input is REAL through the legacy brief form but rare. The judgment `reason` case is SYNTHETIC. So it is MINOR.

**Correction instruction**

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

---

## C6 — A stored document nested about 1,000 to 10,000 levels gives 503, not `unreadable`

**Vote: REAL · MINOR · own_repro=true**

Evidence (`test_c6_deep_nesting`: SQL sets `document.context` on the fixture brief):
```
VPROBE C6 detail context depth 900: [200, null, null]
VPROBE C6 detail context depth 1200: [503, {"code": "unavailable", ..., "retry_kind": "same-read", ...}, null]
VPROBE C6 detail context depth 3000: [503, {"code": "unavailable", ..., "retry_kind": "same-read", ...}, null]
VPROBE C6 detail context depth 10000: [200, null, "campaign_brief_unreadable"]
```

- Cause, from the code: `json.loads` in `reads.py:_decode` succeeds below its own limit. `_readable_brief` checks only the named keys. `workspace.excerpt` then recurses without a bound and raises `RecursionError`, and `src/smi_review/api/router.py:129` (`except Exception`) gives 503 `same-read`. A retry never succeeds.
- Severity: S10-G15 says "A stored item that cannot be read is returned as unreadable with its code … and the rest of the result stays". R21 says "nothing raises". The `reads.py:5-6` docstring promises the same.
- The input is SYNTHETIC (an SQL tamper), so it is MINOR at most.

**Correction instruction**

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

---

## C7 — An aware owner time that cannot be converted to UTC raises `OverflowError`, not withheld

**Vote: REAL · MINOR · own_repro=true**

Evidence (`nodb.py`, calling `compose_governed({}, {'campaigns': owner}, metadata={})`):
```
VPROBE C7 normal -> governed
VPROBE C7 expiry max -14 -> RAISED OverflowError date value out of range
VPROBE C7 checked min +14 -> RAISED OverflowError date value out of range
VPROBE C7 checked max utc -> RAISED OverflowError date value out of range
```

- Path, from the code: `ReviewWorkspace.evidence` (`workspace.py:167`) does not catch this. `OverflowError` is not a `ValueError`, so the router's `except Exception` (`router.py:129`) gives 503, not the withheld envelope.
- Severity: AC5 Invalid metadata says "A missing or non-UTC-convertible `checked_at` … gives `content_state: "withheld"` with `data.reason: "unavailable"`". S10-GATE-P1 says the page is withheld "when any owner's value is broken".
- The input is SYNTHETIC (a patched owner port only), so it is MINOR.

**Correction instruction**

- Behaviour (binding): `src/smi_review/api/contracts.py:owner_metadata_valid` returns False for an owner whose `checked_at`, or any expiry, cannot be converted to UTC. It also returns False when `checked_at + max(display_max_age, 300 s)` overflows. `compose_governed` then gives the withheld read, and the route gives 200 withheld `{selection:{kind,candidate_id}, reason:"unavailable"}`.
- Failing test first:
  - Name: `tests/test_workspace_gf1.py::test_unconvertible_owner_time_is_withheld`, parametrized.
  - Input: the three inputs above, as a patched `KnowledgeQueries.validity` or as campaigns-owner metadata, through `inspect(app, candidate_id)`.
  - Expected: 200 with `content_state: "withheld"` and data `{selection:{kind:"comparison_candidate",candidate_id}, reason:"unavailable"}`.
- Scope: `owner_metadata_valid` only. The `except (ValueError, TypeError)` gap in `envelope` is PRE-EXISTING at the base. Its fix is non-binding and out of scope.

---

## C8 — The index returns a readable item for a brief whose `criteria` is damaged

**Vote: REAL · MINOR · own_repro=true**

Evidence (`test_c8_index_criteria_tamper`: SQL sets `document.criteria` to `"x"`, the R69 second case):
```
VPROBE C8 index item keys: ["brand_id","brief_version","campaign_id","created_at","objective","owner_id","shortlist_version","target_market"]
VPROBE C8 detail brief: {"id": "58a16fb1-...", "version": 1, "unreadable": "campaign_brief_unreadable"}
```

- Cause, from the code: `reads.py:108` checks only `objective`, `brand_id` and `target_market`, but the detail uses `_readable_brief`.
- Severity: R69 says "second case sets `document.criteria` to `"x"` → index 200: B item = `{campaign_id, unreadable: "campaign_brief_unreadable"}`". AC1 says "A campaign whose current brief document cannot be read has exactly the keys `campaign_id` and `unreadable`".
- The input is SYNTHETIC (an SQL tamper), so it is MINOR.

**Correction instruction**

- Behaviour (binding, AC1 and R69): `src/smi_campaigns/reads.py:campaign_page` marks an item unreadable exactly when `_readable_brief(document)` is false. That is the same document rule that the detail uses. The profile is not part of the index rule.
- Failing test first:
  - Name: `tests/test_workspace_inspector.py::test_index_marks_brief_with_damaged_criteria_unreadable`.
  - Input: the R69 second case (`criteria` set to `"x"`). Add one case with one criterion's `required` set to `"yes"`.
  - Expected: the index item is exactly `{campaign_id, unreadable:"campaign_brief_unreadable"}`, and the other items are unchanged.
- Scope: the paged call only. The unpaged `list_campaigns` keeps its installed behaviour (AC2).

---

## C9 — Client `governedState` shows `available` for an unknown, null or `unavailable` availability

**Vote: REAL · MINOR · own_repro=true**

Evidence:
```
$ node --input-type=module -e "import {governedState} from './src/smi_review/static/client/workspace.mjs'; ..."
VPROBE C9 "available" -> available
VPROBE C9 "partial" -> partial
VPROBE C9 "review_required" -> review_required
VPROBE C9 "unavailable" -> available
VPROBE C9 "future_code" -> available
VPROBE C9 null -> available
VPROBE C9 undefined -> available
```

- Cause, from the code: `workspace.mjs:89-92`.
- Severity: AC9 says "An unknown code shows `inspector.state.unavailable` text", and `docs/local-review.md` says "an unknown code shows the unavailable text". Here the code fails open to the state with no recovery text.
- The input is SYNTHETIC (the server emits only the known values), so it is MINOR.

**Correction instruction**

- Behaviour (binding): `governedState` returns `'empty'` when `total_members === 0`. It returns the value itself for `'available'`, `'partial'` and `'review_required'`, and `'unavailable'` for any other value, including null, missing and `'unavailable'`.
- The view then shows the `inspector.state.unavailable` text, and the members stay listed with their IDs.
- Non-binding: in that case, also do not render the governed values (fail closed).
- Failing test first:
  - Name: `tests/client/workspace.test.mjs`, test "unknown availability shows the unavailable state".
  - Input: `governedState({total_members: 2, availability: X})` for X in `'future_code'`, `'unavailable'`, `null` and missing; also a mounted inspector with a hand-made governed envelope.
  - Expected: `'unavailable'`, the DOM shows the EN text of `inspector.state.unavailable`, and the member IDs are still listed.
- Scope: `governedState` only.

---

## C10 — No path from the new index to the legacy campaign page; `docs/user-guide.md:295` still describes it

**Vote: REAL · MINOR · own_repro=true**

Evidence:
```
$ grep -n 'href' src/smi_review/static/client/workspace.mjs
200: ... {href: `/campaigns/${id}/edit`}
201: ... {href: `/campaigns/${id}/planning`}
287: ... {href: item.source_reference, ...}
(index link at :164 is `/?campaign=${item.campaign_id}`; candidate link at :223 is `/?campaign=..&candidate=..`)
$ sed -n '295p' docs/user-guide.md
... Open the campaign from `/` and inspect the frozen comparison. Then try **Compare current knowledge** and **Recommend and save automatically**. ...
```

- Both actions are only on the legacy `/campaigns/{id}` page (`docs/local-review.md:54`, `:68`), which no S10 screen links to.
- Severity: root `CLAUDE.md` requires `docs/` to stay aligned with the implementation, and the decided scale counts "doc drift that misstates behaviour" as MINOR.
- AC13 requires only "a link to its detail", which the new detail meets. So no AC fails.
- The input is REAL (the documented user journey).

**Correction instruction**

- Behaviour (binding): the docs describe a path that exists. `docs/user-guide.md:295` and `docs/local-review.md:100-104` (Marketer workflow) must say how a marketer gets from `/` to the campaign page that holds **Compare current knowledge** and **Recommend and save automatically**.
- Non-binding, and recommended: give the detail a link to `/campaigns/{id}`, with a new catalog key in `campaigns.*` (EN and KO). S10-Q2 keeps that page, and AC13 does not forbid the link.
  - If chosen, add a failing test first in `tests/client/workspace.test.mjs`. Input: the mounted detail of one campaign. Expected: an `a` element with `href="/campaigns/<id>"`.
  - That link is a product choice, so the docs must then describe it.
- If the change is docs only, there is no product test. Verify it with `git grep -n "Open the campaign from" -- docs`.
- Scope: do not change the legacy pages (AC13 Unchanged).

---

## C11 — `docs/local-review.md` still lists S10 as a later consumer with open obligations

**Vote: REAL · MINOR · own_repro=true**

Evidence:
```
$ sed -n '646,648p' docs/local-review.md
| Later consumer | Inherited integration obligation |
| --- | --- |
| S10 workspace/inspector | Use D1–D4. Add public metadata ports before governed responses. Keep the locale across navigation, ... Retire replaced legacy routes after parity |
docs/local-review.md:634  "... Its read, show and withhold callbacks connect future governed consumers. ..."
```

- The paragraph just above (`:644`) now says "S10 adds the public owner validity ports".
- Severity: this is doc drift that misstates behaviour, so it is MINOR. The input is REAL (a tracked doc).

**Correction instruction**

- Behaviour (binding): no sentence in `docs/local-review.md` gives S10 obligations as future work.
  - Remove the S10 row from the "Later consumer" table, or restate it as installed (validity ports, locale preference and continuity, `GET /` legacy home retired).
  - Change `:634` so that it names the S10 inspector as the installed governed consumer.
- Test: none (docs). Verify with `git grep -n "S10 workspace/inspector" -- docs`, which must not find the obligation row.
- Scope: these two places only. The S12/S15 rows stay.

---

## C12 — `GET /` shows the "workflow is currently in English" notice and wraps the translated index in `lang="en"`

**Vote: REAL · MINOR · own_repro=true**

Evidence (`nodb.py`, rendering `views.page('Campaign workspace', views.workspace_index(), 'local-marketer')`):
```
VPROBE C12 notice present: True
VPROBE C12 wrapper excerpt: <div class="legacy-content" lang="en"><div class="heading"><div><p class="eyebrow" data-i18n="campaigns.eyebrow">...<h1 data-i18n="campaigns.title">...</h1></div><a class="button" href="/campaigns/new" data-i18n="campaigns.create">Create a brief</a></div><section data-workspace-index ...></section><section data-workspace-detail ...></section></div>
```

- `workspace.mjs:123` sets `lang` only on the mounts. The catalog-marked heading, eyebrow and create link stay inside `lang="en"`, so they are marked English in KO.
- Severity:
  - `docs/local-review.md:568` says "Legacy bodies stay explicitly `lang="en"`", and `:570` says "The notice states that existing feature bodies stay in English". The S10 index is not a legacy body.
  - The spec user outcome is "in EN or KO".
  - This is user-visible copy and a language attribute that misstate the screen, so it is MINOR.
- The input is REAL (`GET /` with `ko`).

**Correction instruction**

- Behaviour (binding): on `GET /`, no catalog-marked S10 text (`campaigns.eyebrow`, `campaigns.title`, `campaigns.create`) and no workspace mount has an ancestor with `lang="en"`.
- Legacy pages keep the `legacy-content lang="en"` wrapper and their AC13 body markers unchanged.
- Non-binding, recommended: do not render `shell.legacyNote` on `GET /`, because it states that the shown workflow is in English.
- Layer: `src/smi_review/views.py` (`page` and its use by `workspace_index`, for example an optional argument for a translated body). Non-binding: the exact mechanism.
- Failing test first:
  - Name: `tests/test_workspace_http.py::test_root_index_is_not_marked_english` (or in `tests/test_review.py`).
  - Input: `GET /` through the loopback app.
  - Expected: the element with `data-i18n="campaigns.title"` and the `data-workspace-index` mount have no `lang="en"` ancestor; `GET /campaigns/new` still contains `class="legacy-content" lang="en"`.
- Scope: `views.page` and `workspace_index` only.

---

## C13 — A source link with a port and no host (`http://:80/p`) is returned as a link

**Vote: REAL · MINOR · own_repro=true**

Evidence (`nodb.py`):
```
VPROBE C13 'http://:80/p' -> http://:80/p
VPROBE C13 'https://:443' -> https://:443
VPROBE C13 'https://example.com/p' -> https://example.com/p
VPROBE C13 'https://@example.com/p' -> None
```

- Cause, from the code: `src/smi_review/workspace.py:66` tests `bool(parsed.netloc)`, not the host.
- Severity: AC4 Source links requires "a non-empty host and no user name or password". `docs/local-review.md:534` says "Source links are HTTP(S) with a host and no user information". S10-G18 also says "with a host".
- The input is REAL but rare: `SourceReference.original` has no URL check, and no file in the tree holds such a value. So it is MINOR.
- The legacy `views.source_link:303-307` has the same gap. That instance is PRE-EXISTING and out of scope (AC13 Unchanged).

**Correction instruction**

- Behaviour (binding, AC4 Source links): `smi_review.workspace.source_link` returns the reference only when the scheme is `http` or `https` (any letter case), `urlsplit(reference).hostname` is non-empty, and there is no user name or password (an empty `@` user name stays refused). Otherwise it returns `None`.
- Loopback hosts stay accepted (the S10-G18 known limit).
- Failing test first: add these cases to `tests/test_workspace_inspector.py::test_source_link_validation`:
  - `('http://:80/p', None)`, `('https://:443', None)` and `('http://user@:80/p', None)`;
  - controls that stay unchanged: `('http://127.0.0.1:8765/campaigns/new', <same>)` and `('HTTPS://EXAMPLE.COM/p', <same>)`.
- Scope: the new `source_link` only. Do not change `views.source_link`, because it is legacy, unchanged by AC13 and PRE-EXISTING.

---

## Root causes

- Each candidate has its own root cause. No two need one shared instruction.
- C5 and C6 both touch `workspace.excerpt`, but for different reasons (the exemption rule and the recursion), so their instructions are separate. If both are accepted, one implementer should do both, because both edit `excerpt`.
- C2 and C3 both involve the ingestion `validity` permission flags. They are independent unless C2 reading B is chosen. Then the new stored `can_retain` flag must not change the C3 rule ("expiry only for available or review_required members").

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"PRODUCT DECISION","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
