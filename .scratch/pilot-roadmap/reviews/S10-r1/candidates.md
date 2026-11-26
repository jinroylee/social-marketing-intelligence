# S10 review round 1 — candidates

Review head: worktree `27e777fbfd28afc79a7e3dcab61d8fe0025bb2d5` (scoped paths equal to code head `a44155c19661`). Base `8761748e049098b66ea1279e871ea9cefd6d027e`.
Lane: full (L1, L2, L3, L4). Hunt files: `hunt-L1.md` .. `hunt-L4.md` in this directory. No earlier accepted list.
This file holds no votes. Severities are the hunters' proposals. Reproductions are copied verbatim from the hunt files.

Merge record: 16 hunter findings -> 13 candidates. Merged: L2-1 + L3-7 -> C5; L1-3 + L4-3 -> C9; L3-4 + L4-1 -> C10.
Dropped as decided: none (C5 and C13 touch decided points and state their new evidence).
Tag summary: 13 candidates; proposed MAJOR 2 (C1, C2), MINOR 11; PRE-EXISTING 1 (C13, the rule; new instance in new code); synthetic-only 4 (C6, C7, C8, C9).

## C1 — Inspector `published_at` is null for every observed item of every real candidate

- Hunter finding(s): S10-R1-L1-1
- Lens(es): L1
- Tag: NEW
- Proposed severity: MAJOR
- File:line: src/smi_campaigns/reads.py:369 (also :349-352, :375); client src/smi_review/static/client/workspace.mjs:263-268
- Expected: AC4 `observed`: each item carries the stored dates; an observed `published_at` assertion is the item's `published_at`.
- Actual: `published_at` is read only from support-row assertions; the real comparison builder never writes a support row for it, so it is always null and the client shows "Unknown".
- Input: REAL
- PRE-EXISTING: no
- Baseline check (review lead): src/smi_campaigns/reads.py, src/smi_review/workspace.py and workspace.mjs do not exist at 8761748 (`git cat-file -e` fails), so the inspector read is new. The legacy `read_comparison` at the base shows the date.

Hunter text, verbatim (reproductions and all instances):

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

## C2 — A revoked or expired member purges the stored candidate body (`body_state: purged`) instead of `withheld_member_unavailable`

- Hunter finding(s): S10-R1-L3-1
- Lens(es): L3
- Tag: NEW
- Proposed severity: MAJOR
- File:line: src/smi_campaigns/reads.py:284-285; src/smi_ingestion/support/reader.py:232; src/smi_ingestion/evidence.py:97
- Expected: AC7: one member withdrawn (`can_display=false`, `revoked`, or expired) gives `body_state: "withheld_member_unavailable"`; purge is stated only for retention loss. S10-G5.
- Actual: For `revoked` and for an expired `expires_at` the first inspector read sets the stored body to NULL and returns `purged`; the loss stays after the policy is restored.
- Input: REAL
- PRE-EXISTING: no
- Baseline check (review lead): The inspector read (reads.py) is new, so the S10 instance is not at the base. Note: the legacy purge rule itself is at the base (`git show 8761748:src/smi_campaigns/store.py` lines 566 and 638-639 purge when `can_retain` is false), and `policy_permits` (new in this range in evidence.py) makes `can_retain` false for a revoked or expired policy.

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L3-1 — A revoked or expired member purges the candidate body; AC7 requires `withheld_member_unavailable`

- Class tag: composition-order (C2; retention purge applied before the display-withdrawal rule) / behaviour-change
- Severity: MAJOR
- Input: REAL (a policy `expires_at` that passes is routine; `revoked` is set by the documented `EvidenceStore.revoke`)
- File:line: `src/smi_campaigns/reads.py:284-285` (purge map built from the validity flag `can_retain`), `src/smi_ingestion/support/reader.py:232` (`can_retain` = `policy_permits(policy, 'retain', checked_at)`), `src/smi_ingestion/evidence.py:97` (`policy_permits` is false for every purpose when the policy is revoked or expired).
- Expected: contract AC7 "One member withdrawn (`can_display = false`, `revoked`, or expired), other members permitted: `content_state: "governed"`, `availability: "partial"`. Absent: ... the candidate's `judgments` and `unknowns` (`body_state: "withheld_member_unavailable"`)". The purge is stated separately, only for "Retention loss of a member". Constraint S10-G5: an expired member "counts as withdrawn with the source-policy-denied reason". `docs/local-review.md` (Inspector read): "A withdrawn member withholds the whole body".
- Actual: for `revoked` and for an expired `expires_at`, the first inspector read sets the stored body to NULL and returns `body_state: "purged"`. The loss is permanent: after the policy is restored, the member is `available` again and the body stays `purged`. Only the `can_display=false` case gives `withheld_member_unavailable`.
- Reproduction: `work-L3/test_probe2_l3.py::test_q6_revoked_or_expired_member_body_state` (frozen candidate of 2 observations from `big_candidate`; change the policy of observation 1; read; restore the policy; read). Literal output, as `(case, (content_state, availability, body_state, members, stored body is NULL), (after restore, availability, body_state, observed items))`:

  ```
  PROBE Q6: ('display withdrawn', ('governed', 'partial', 'withheld_member_unavailable', [('unavailable', 'source_policy_denied'), ('available', None)], False), ('after restore', 'available', 'shown', 2))
  PROBE Q6: ('revoked', ('governed', 'partial', 'purged', [('unavailable', 'source_policy_denied'), ('available', None)], True), ('after restore', 'available', 'purged', 2))
  PROBE Q6: ('expired', ('governed', 'partial', 'purged', [('unavailable', 'source_policy_denied'), ('available', None)], True), ('after restore', 'available', 'purged', 2))
  ```

- Instances of the class:
  1. `revoked: true` on one member (reproduced).
  2. `expires_at` at or before `checked_at` on one member (reproduced). This is the R55 and R59 input; those rows do not state a `body_state`.
  3. The same map feeds the purge for members after the first 100 (`reads.py:284` uses every member of `validity['members']`), so an expired or revoked observation 101 also purges (not run; same code path as R7 case 2).
- Notes for the vote:
  - The legacy `read_comparison` also purges on revocation (`tests/test_current_comparisons.py:76-79`), because `policy_allows(..., 'retain')` has the same formula. Thus the code follows the installed retention rule and AC5 names `revoked` and `expires_at` as fields that drive retention. But AC7 and the docs state the other result for these two inputs. Either the code or AC7 and `docs/local-review.md` must change; the docs do not say that a revoked or expired member destroys the body.
  - No S10 test asserts `body_state` for a revoked or expired single member: `tests/test_workspace_inspector.py:408` (expired) asserts the reason, availability and deadline only; `:392` revokes every member (withheld). The tests pass with either behaviour.

## C3 — The expiry of a blocked (unavailable) member bounds the view deadline

- Hunter finding(s): S10-R1-L3-2
- Lens(es): L3
- Tag: NEW
- Proposed severity: MINOR
- File:line: src/smi_ingestion/support/reader.py:235-237; src/smi_campaigns/reads.py:267, :272
- Expected: S10-G5 and AC5 Expiries: the deadline comes only from members that are `available` or `review_required`; R55.
- Actual: A member reported `unavailable` (retention lost, or interpretation superseded) still contributes its `expires_at` to the deadline.
- Input: REAL (rare)
- PRE-EXISTING: no
- Baseline check (review lead): The `validity` port with `expiries` does not exist at the base (`git show 8761748:src/smi_ingestion/support/reader.py | grep "expir|def validity"` gives no line).

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L3-2 — The expiry of a blocked member bounds the view deadline

- Class tag: composition-order (C2.2; the expiry list is built before the member rule is complete)
- Severity: MINOR
- Input: REAL but rare (a member that is blocked for a reason other than display denial, with `expires_at` nearer than `display_max_age_seconds`)
- File:line: `src/smi_ingestion/support/reader.py:235-237` (an expiry is added when `can_display` alone is true), `src/smi_campaigns/reads.py:267` and `:272` (`display_ids=order[:MEMBER_LIMIT]`, all returned members, before `_member_state` and `_values` decide which are blocked).
- Expected: constraint S10-G5 "the view deadline comes only from permitted members"; contract AC5 "Expiries. The ingestion expiries are the policy `expires_at` values of the members whose policy permits display at `checked_at` (`available` or `review_required`)"; R55 "`display_valid_until` = `checked_at + 30 s` (M1 expiry not counted)".
- Actual: a member that the read reports as `unavailable` still contributes its `expires_at`. The deadline becomes that expiry (about 10 s) and not `checked_at + 30 s`.
- Reproduction 1 (retention lost, display still permitted): `work-L3/test_probe_l3.py::test_p1_retention_lost_member_expiry_enters_deadline` — 2 observations; observation 1 gets `can_retain=false` and `expires_at = now + 10 s`; observation 2 has no expiry.

  ```
  PROBE P1 status/content: (200, 'governed')
  PROBE P1 members: [('unavailable', 'source_policy_denied'), ('available', None)]
  PROBE P1 deadline-checked seconds: 9.981779
  PROBE P1 blocked member expiry - checked: 9.981779
  ```

- Reproduction 2 (interpretation no longer supported, S10-G7): `work-L3/test_probe2_l3.py::test_q1_knowledge_blocked_member_expiry` — the fixture candidate with one interpretation member plus one metrics-only member; the interpretation gets `support_state='withdrawn'` and its observation gets `expires_at = now + 10 s`.

  ```
  PROBE Q1 status/content: (200, 'governed')
  PROBE Q1 members: [('unavailable', 'superseded_review_required'), ('available', None)]
  PROBE Q1 deadline-checked seconds: 9.9872
  ```

- Instances of the class: (1) `can_retain=false` with `can_display=true`; (2) member blocked by `superseded_review_required` from the knowledge owner; (3) a member that `_values` changes to `unavailable` at read time (`reads.py:355-356`, `:362-363`) after the expiry list exists (not reproduced; same list).
- Effect: the lease is shorter than the contract states (the conservative direction). `docs/local-review.md` ("The ingestion expiries are those of the returned members whose policy permits display") matches the code, so the docs and the contract parenthesis disagree for these members. The existing test (`tests/test_workspace_inspector.py:408`) covers only an expired member.

## C4 — A zero-member candidate skips the synthetic-dataset check and the manifest-count check

- Hunter finding(s): S10-R1-L3-3
- Lens(es): L3
- Tag: NEW
- Proposed severity: MINOR
- File:line: src/smi_campaigns/reads.py:262, :339-340
- Expected: R94 (synthetic dataset, `synthetic` absent -> withheld `restricted`), R95 (manifest mismatch -> withheld `unavailable`), S10-G11.
- Actual: 200 `source_free` with `selection.account_key`, `selection.origin`, the human basis and stored judgments.
- Input: REAL
- PRE-EXISTING: no
- Baseline check (review lead): reads.py is new. At the base the only read of such a candidate (`read_comparison`) raises `synthetic_evidence_excluded` (hunter probe output).

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L3-3 — A candidate with no support member skips the synthetic check and the manifest check

- Class tag: composition-order (the zero-member default bypasses a selection-level filter)
- Severity: MINOR
- Input: REAL (a marketer-known account with no post in a synthetic dataset; the candidate row has the shape that `build_comparison` saves, inserted by SQL as in `tests/test_workspace_inspector.py:594`)
- File:line: `src/smi_campaigns/reads.py:262` (`if order:` guards both owner validity calls, which hold the dataset `synthetic` check and the manifest count check), `:339-340` (returns `empty`).
- Expected: R94 "Frozen-dataset candidate of a synthetic dataset, `synthetic` absent → withheld `reason` `restricted`, `exclusion` `synthetic_evidence_excluded`"; R95 "Frozen dataset whose member count differs from its manifest → withheld, `data` = `{selection: {kind, candidate_id}, reason: "unavailable"}`"; S10-G11 (a withheld selection has no account key and no origin). Before S10, the only read of such a candidate (`read_comparison`) raises `synthetic_evidence_excluded`.
- Actual: `200`, `content_state: "source_free"`, with `selection.account_key`, `selection.origin`, the human basis and the stored judgments. A candidate of the same dataset that has support is withheld.
- Reproduction: `work-L3/test_probe_l3.py::test_p2_zero_member_candidate_of_synthetic_or_incomplete_dataset`.

  ```
  PROBE P2 synthetic dataset, zero-member candidate: (200, 'source_free', ['availability', 'body_state', 'conflicts', 'derived', 'human', 'members', 'observed', 'returned_members', 'selection', 'total_members', 'truncated'])
  PROBE P2 synthetic dataset, zero-member selection: {'kind': 'comparison_candidate', 'candidate_id': 'a5025a3f-...', 'comparison_id': '028eb3d7-...', 'campaign_id': '0db5d696-...', 'account_key': {'kind': 'account', 'platform': 'tiktok', 'namespace': 'web:public', 'native_id': 'absent'}, 'origin': 'marketer_known'}
  PROBE P2 synthetic dataset, supported candidate: (200, 'withheld', {'selection': {'kind': 'comparison_candidate', 'candidate_id': 'f13238f6-...'}, 'reason': 'restricted', 'exclusion': 'synthetic_evidence_excluded'})
  PROBE P2 legacy read_comparison on synthetic dataset: EvidenceError('synthetic_evidence_excluded')
  PROBE P2 manifest mismatch, zero-member candidate: (200, 'source_free', [... same keys ...])
  PROBE P2 manifest mismatch, supported candidate: (200, 'withheld', {'selection': {'kind': 'comparison_candidate', 'candidate_id': 'f13238f6-...'}, 'reason': 'unavailable'})
  ```

  (IDs shortened here; the full values are in the run log.)
- Instances of the class: (1) synthetic frozen dataset; (2) frozen dataset with a manifest mismatch (S10-G27); (3) a synthetic current-knowledge result with a zero-member candidate (same guard; not run).
- Note for the vote: S10-G1 (zero members → source-free) and S10-G8 ("a selection that contains a synthetic member") can be read to allow this result. R94 and R95 as written, and the pre-S10 reader, do not. The returned values are human input only (account reference, criteria); no source value leaks.

## C5 — The excerpt bound is not applied to strings inside lists or under exempt key names; 3 x 400 KB in `platforms` gives 500

- Hunter finding(s): S10-R1-L2-1, S10-R1-L3-7
- Lens(es): L2, L3
- Tag: NEW
- Proposed severity: MINOR
- File:line: src/smi_review/workspace.py:29-32, :42-43, :49-50; src/smi_campaigns/reads.py:326-327; docs/local-review.md:521
- Expected: S10-M1 and contract Definitions "Excerpt bound": every source and human text value is cut (500 index / 2,000 detail and inspector) with a `truncated_fields` entry; R67(b), R102.
- Actual: Strings directly in lists and values of exempt keys (`reason`, `platform`, `namespace`, `*_id`, ...) are returned whole with no `truncated_fields`; three brief revisions with a 400 KB platform name give 500 `response_too_large`.
- Input: REAL for brief `platforms[]` and `known_accounts[]` fields (legacy brief form); SYNTHETIC for judgment `reason` and `unknowns[]`
- PRE-EXISTING: no
- Baseline check (review lead): workspace.py is new. Decided list: known limit S10-M1 covers a response still over 1 MiB after the value cuts; NEW EVIDENCE: here the cut is not applied to the value at all (control with the same size in `objective` gives 200).

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L2-1 — Human text in lists and under exempt key names is never cut; the same size that is cut in `objective` gives 500 in `platforms`

- Class tag: hostile-input (C3.6, very large input)
- Severity: MINOR (rare reachable input; the input class is covered by the contract, rows R67(b) and R102)
- Input: REAL. The legacy brief form (`POST /campaigns`, parser `smi_review.app.brief_from_form`, `src/smi_review/app.py:72` and `:63-69`) takes `platforms` and `known_accounts` as free text with no length rule other than the 1 MiB form bound. `Brief.validate` (`src/smi_campaigns/contracts.py:80-90`) requires only non-empty text.
- File:line: `src/smi_review/workspace.py:42-43` (a string directly inside a list is returned unchanged), `:49-50` with `:29-32` (keys in `_EXEMPT` and keys that end in `_id` are never cut, whatever the value is).
- Expected:
  - S10-M1: "Cut every source and human text value at 500 characters in the index and at 2,000 characters in the detail and inspector reads, give each object with a cut value a truncated-fields list".
  - Contract, Definitions, Excerpt bound: "every source and human text value ... that an S10 read returns is cut".
  - Contract R67(b): a detail with 3 brief revisions that hold 400 KB human values returns 200 with each value cut to 2,000 characters.
  - `docs/local-review.md:521`: "Each source or human text value is cut ... at 2,000 characters in the detail and the inspector".
- Actual: the detail read returns `document.platforms[]`, `document.known_accounts[].namespace`, `.native_id` and `.platform` in full, with no `truncated_fields` entry. Three brief revisions with one 400 KB platform name each give 500 `response_too_large`, so the campaign detail cannot be opened in the new workspace. The control with the same size in `objective` gives 200.
- Reproduction: `work-L2/test_probe_l2.py::test_t1_human_text_outside_the_cut` (real form parser, `CampaignStore.start` / `revise_brief`, real PostgreSQL, `GET /api/v1/campaigns/{id}` through `ReviewApp.api.handle`).
  Command (from the source tree):
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q -s <work-L2>/test_probe_l2.py`
  Literal output (`work-L2/probe_db1.stdout.log`):
  ```
  PROBE T1 detail 3000-char platform: status=200 kind=read state=source_free error=None
  PROBE T1 document lengths: {"objective": 2000, "platforms": ["tiktok", 2400], "known_accounts": [{"kind": "account", "platform": "tiktok", "namespace": 3000, "native_id": 3000}], "truncated_fields": ["objective"]}
  PROBE T1 detail 3 revisions x 400KB platform: status=500 kind=error state=source_free error={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure'}
  PROBE T1 control: 3 revisions x 400KB objective (R67b): status=200 kind=read state=source_free error=None
  ```
  (The platform value is 2,400 code points of mixed Hangul and emoji; the objective in the same document is cut to 2,000.)
- Relation to the decided list: the known limit S10-M1 covers a response that is "still over 1 MiB after the value cuts". Here the cut is not applied to the value. That is the new evidence.
- All instances of the class found:
  1. `briefs[].document.platforms[]` — string in a list (REAL, reproduced above).
  2. `briefs[].document.known_accounts[].namespace` and `.platform` — exempt key names (REAL, reproduced above).
  3. `briefs[].document.known_accounts[].native_id` — `_id` suffix (REAL, reproduced above). This value is an identity by name, but the form accepts any token.
  4. `derived.judgments[].reason` in the inspector — exempt key name `reason` (SYNTHETIC: installed producers write a fixed short text). Output: `PROBE T3 reason length 5000 truncated_fields None`.
  5. `criteria[].kind` and `criteria[].id` — exempt names (function level only; `kind` is limited by `Criterion.validate` on real input). Output in `work-L2/probe_nodb.stdout.log`: `'criteria': [{'id': 3000, 'label': 2000, 'kind': 3000, 'value': 2000, ...}]`.
  6. `docs/local-review.md:521` does not state that strings inside lists are not cut (the `excerpt` docstring at `workspace.py:39-40` does).

### S10-R1-L3-7 — The excerpt bound skips the judgment `reason` text and every string inside a list

- Class tag: composition-order (an exemption list by key name is applied before the kind of value is known)
- Severity: MINOR
- Input: SYNTHETIC for `reason` (the installed comparison writes fixed reason strings; only a tampered stored body has a long one). List entries (`unknowns`, `platforms`, `product_ids`) are reachable only through a brief or body written outside the browser form.
- File:line: `src/smi_review/workspace.py:29` (`_EXEMPT` holds `reason`, meant for the member reason code), `:43` (strings directly in a list are returned uncut), `src/smi_campaigns/reads.py:326-327` (the judgment projection returns the stored `reason` text).
- Expected: contract Definitions, Excerpt bound: "every source and human text value (JSON string that is not an ID, code, enum value or date) that an S10 read returns is cut to ... its first 2,000 characters in the detail and inspector reads"; S10-M1.
- Actual: with 3,000-character values, `label` and `objective` are cut, but the judgment `reason`, the `unknowns` entries and the `platforms` and `product_ids` entries are returned whole, with no `truncated_fields` entry.
- Reproduction: `work-L3/test_probe_l3.py::test_p6_excerpt_exempt_keys_and_list_strings` (calls `smi_review.workspace.excerpt(data, 2000)`).

  ```
  PROBE P6 judgment lengths: {'criterion_id': 1, 'label': 2000, 'reason': 3000, 'state': 7, 'truncated_fields': ['label']}
  PROBE P6 unknowns[0] length: 3000
  PROBE P6 document lengths: {'objective': 2000, 'platforms': [3000], 'product_ids': [3000], 'brand_id': 3000, 'catalog_id': 3000, 'criteria': [{... 'label': 2000 chars, 'value': 2000 chars, 'truncated_fields': ['label', 'value']}], ...}
  ```

  (`brand_id`, `catalog_id` and the criterion `id` are identities and are correctly not cut.)
- Instances: (1) judgment `reason` in `derived.judgments` and `conflicts`; (2) `derived.unknowns[]`; (3) `document.platforms[]` and `document.product_ids[]` in the detail read.

## C6 — A stored document nested about 1,000 to 10,000 levels gives 503 instead of an `unreadable` item

- Hunter finding(s): S10-R1-L2-2
- Lens(es): L2
- Tag: NEW
- Proposed severity: MINOR
- File:line: src/smi_review/workspace.py:35-57 (reached from :151, :164); src/smi_campaigns/reads.py:41-49, :55-59, :147, :327; src/smi_review/api/router.py:129
- Expected: S10-G15, AC3, R21: an unreadable stored item is returned as `unreadable` with its code; nothing raises.
- Actual: `excerpt` raises `RecursionError`; the router returns 503 `unavailable` with retry kind `same-read`; a retry never succeeds.
- Input: SYNTHETIC
- PRE-EXISTING: no
- Baseline check (review lead): workspace.py and reads.py are new.

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L2-2 — A stored document nested between about 1,000 and 10,000 levels gives 503 instead of an `unreadable` item

- Class tag: hostile-input (C3.7, deep nesting in stored values)
- Severity: MINOR (synthetic input)
- Input: SYNTHETIC. The value is written with SQL; no documented caller writes it. The contract covers this class with SQL-tampered rows (R20, R21, R69, R70).
- File:line: `src/smi_review/workspace.py:35-57` (`excerpt` recurses in Python with no depth bound), reached from `:151` (detail) and `:164` (inspector). The readers accept the value first: `src/smi_campaigns/reads.py:41-49` (`_decode` rejects only what `json.loads` rejects), `:55-59` (`_readable_brief` checks only the named keys), `:147` (the profile check is only "is a dict") and `:327` (`reason` is copied with no type check).
- Expected: S10-G15: "A stored item that cannot be read is returned as unreadable with its code and no fields, and the rest of the result stays." Contract AC3: a brief whose stored document or profile cannot be read has exactly `id`, `version` and `unreadable: "campaign_brief_unreadable"`. Contract R21: a damaged body gives 200 with `body_state` `unreadable`; "nothing raises". `reads.py:5-6` states that deep nesting becomes a documented `unreadable` item.
- Actual: at 900 levels the read is 200. At 1,200 and 3,000 levels `json.loads` succeeds, then `excerpt` raises `RecursionError`, and the router's `except Exception` (`src/smi_review/api/router.py:129`) returns 503 `unavailable` with retry kind `same-read`. The whole detail (or inspector) read is lost, and a retry never succeeds. At 10,000 levels the item is `unreadable` as designed. The existing tests use only 5,000 and 10,000 levels on fields that are type-checked and not returned (policy, `account_key`), so they do not reach this path.
- Reproduction: `work-L2/test_probe_l2.py::test_t2_deep_nesting_in_stored_brief` and `::test_t3_deep_nesting_in_stored_body` (same command as finding 1). Literal output:
  ```
  PROBE T2 detail, document.context nested 900: status=200 kind=read state=source_free error=None
  PROBE T2 detail, document.context nested 1200: status=503 kind=error state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
  PROBE T2 detail, document.context nested 3000: status=503 kind=error state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
  PROBE T2 index (document.context nested 3000): status=200 kind=read state=source_free error=None
  PROBE T2 inspector (document.context nested 3000): status=200 kind=read state=governed error=None
  PROBE T2 detail, executable_profile nested 1200: status=503 kind=error state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
  PROBE T2 control: executable_profile nested 10000: status=200 kind=read state=source_free error=None
  PROBE T2 control brief: {'id': 'f31b37c2-8d23-409e-9512-cdc4e5aba2c5', 'version': 1, 'unreadable': 'campaign_brief_unreadable'}
  PROBE T3 baseline body_state shown
  PROBE T3 inspector, judgments[0].reason nested 1200: status=503 kind=error state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
  ```
  Function-level proof of the cause (`work-L2/probe_nodb.py`, output in `work-L2/probe_nodb.stdout.log`):
  ```
  depth 1200 decoded True readable_brief True
    excerpt -> RAISED RecursionError maximum recursion depth exceeded
  depth 10000 decoded False readable_brief False
  ```
- All instances of the class found:
  1. `campaign_briefs.document`, any key that `_readable_brief` does not check (`context`, `known_accounts`, `product_ids`, `platforms`, an extra key) → detail 503 (reproduced with `context`).
  2. `campaign_briefs.executable_profile` (any dict) → detail 503 (reproduced).
  3. `comparison_candidates.body.judgments[].reason` → inspector 503 (reproduced).
  4. The index and the inspector `human` basis are not affected by case 1 (they return only checked keys).

## C7 — An aware owner time that cannot be converted to UTC raises `OverflowError` instead of withholding

- Hunter finding(s): S10-R1-L2-3
- Lens(es): L2
- Tag: NEW
- Proposed severity: MINOR
- File:line: src/smi_review/api/contracts.py:97-98, :100 (`compose_governed`); `owner_metadata_valid` :74-83
- Expected: AC5 Invalid metadata: a non-UTC-convertible `checked_at` gives `content_state: "withheld"`, `reason: "unavailable"`; S10-GATE-P1.
- Actual: `OverflowError` leaves `compose_governed`; the router returns 503 `unavailable`.
- Input: SYNTHETIC
- PRE-EXISTING: no (one side instance in `envelope` is PRE-EXISTING)
- Baseline check (review lead): `compose_governed` and `owner_metadata_valid` are not in `git show 8761748:src/smi_review/api/contracts.py` (grep gives no line). The `except (ValueError, TypeError)` branch of `envelope` is at the base (base line 144) and is PRE-EXISTING.

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L2-3 — An owner time that is timezone-aware but cannot be converted to UTC raises instead of withholding

- Class tag: hostile-input (C3.3, out-of-range values)
- Severity: MINOR (synthetic input)
- Input: SYNTHETIC. Only a patched owner port returns such a value. The real owners return the database `now()` and expiries that `readable_policy` already converted to UTC. The contract tests this class with patched owner ports (R107).
- File:line: `src/smi_review/api/contracts.py:97-98` and `:100` in `compose_governed` (`utc(...)` and `checked + timedelta(seconds=300)` run outside any guard); `owner_metadata_valid` (`:74-83`) accepts every aware `datetime`.
- Expected: contract AC5, Invalid metadata: "A missing or non-UTC-convertible `checked_at`, an empty frontier or a deadline at or before `checked_at` gives `content_state: "withheld"` with `data.reason: "unavailable"`". S10-GATE-P1: the page is withheld "when any owner's value is broken".
- Actual: `OverflowError` leaves `compose_governed`. `ReviewWorkspace.evidence` (`src/smi_review/workspace.py:167`) does not catch it, so the router returns 503 `unavailable` and not the withheld envelope.
- Reproduction: `work-L2/probe_nodb.py`, section "compose_governed extreme owner values". Command (from the source tree): `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python <work-L2>/probe_nodb.py`. Literal output:
  ```
  compose expiry max -> 'governed'
  compose expiry max +(-14) -> RAISED OverflowError date value out of range
  compose checked min +14 -> RAISED OverflowError date value out of range
  compose checked max utc -> RAISED OverflowError date value out of range
  compose owner none -> 'withheld'
  ```
  The inputs are `datetime.max` with offset −14:00 as an expiry, `datetime.min` with offset +14:00 as `checked_at`, and `datetime.max` UTC as `checked_at` with no expiry (the default deadline `checked + 300 s` overflows).
- All instances of the class found: the three calls above (`:97`, `:98`, `:100`). `envelope` (`contracts.py`, the `except (ValueError, TypeError)` branch) has the same gap for `OverflowError`, but it is PRE-EXISTING at the base and is not reached first on this path.

## C8 — The index returns a readable item for a brief whose `criteria` is damaged; the detail marks the same brief unreadable

- Hunter finding(s): S10-R1-L1-2
- Lens(es): L1
- Tag: NEW
- Proposed severity: MINOR
- File:line: src/smi_campaigns/reads.py:108 (against :55-59, :147)
- Expected: R69 second case and AC1: index item = `{campaign_id, unreadable: "campaign_brief_unreadable"}`.
- Actual: The index checks only `objective`, `brand_id`, `target_market` and returns the full item.
- Input: SYNTHETIC (the exact SQL tamper of R69, second case)
- PRE-EXISTING: no
- Baseline check (review lead): reads.py is new.

Hunter text, verbatim (reproductions and all instances):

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

## C9 — Client `governedState` shows `available` for an unknown, null or `unavailable` availability code

- Hunter finding(s): S10-R1-L1-3, S10-R1-L4-3
- Lens(es): L1, L4
- Tag: NEW
- Proposed severity: MINOR
- File:line: src/smi_review/static/client/workspace.mjs:89-92
- Expected: AC9 and docs/local-review.md: an unknown code shows the `inspector.state.unavailable` text.
- Actual: Every value other than `partial` and `review_required` maps to the view state `available`.
- Input: SYNTHETIC
- PRE-EXISTING: no
- Baseline check (review lead): workspace.mjs is new.

Hunter text, verbatim (reproductions and all instances):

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

### S10-R1-L4-3 — registry-drift (C5.2, unknown status shown as the good state) — MINOR

- **Where:** `src/smi_review/static/client/workspace.mjs:89-92` (`governedState`).
- **Expected:** AC9: an unknown code shows the `inspector.state.unavailable` text. R30 requires this for an unknown member reason and an unknown body state. `docs/local-review.md` says: "an unknown code shows the unavailable text".
- **Actual:** A governed envelope whose `availability` is not `partial` or `review_required` maps to the view state `available`, which has no recovery text. This includes an unknown value, null and `unavailable`. The other four maps fall back to the unavailable text through `codeText`; this value does not.
- **Reproduction (SYNTHETIC: the server emits only the four known values):** `node work-L4/probe3.mjs`:
  ```
  "available" -> available
  "partial" -> partial
  "review_required" -> review_required
  "unavailable" -> available
  "future_availability" -> available
  null -> available
  undefined -> available
  withheld future reason -> unavailable
  ```
- **Instances:** only `governedState`. `withheldState` fails closed for an unknown withheld reason.

## C10 — The new index gives no path to the legacy campaign page; docs/user-guide.md:295 still describes that path

- Hunter finding(s): S10-R1-L3-4, S10-R1-L4-1
- Lens(es): L3, L4
- Tag: NEW
- Proposed severity: MINOR
- File:line: docs/user-guide.md:295; src/smi_review/static/client/workspace.mjs:164, :200-201, :223; src/smi_review/views.py:123-128; docs/local-review.md:100-104
- Expected: docs/user-guide.md:295 ("Open the campaign from `/` and inspect the frozen comparison. Then try Compare current knowledge ..."); docs stay aligned with the implementation; S10-Q2.
- Actual: A campaign opened from `/` opens the source-free detail, which has no comparison view, neither action and no link to `/campaigns/{id}`, `/comparisons/{id}` or `/shortlists/{id}`.
- Input: REAL
- PRE-EXISTING: no
- Baseline check (review lead): The sentence is unchanged from the base (`git show 8761748:docs/user-guide.md` line 295) and was true there: base views.py:129 has `<a class="campaign-card" href="/campaigns/{id}">`. The change made it false, so the defect is not at the base.

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L3-4 — The new index removes the entry to the campaign workflow page, and the user guide still describes that path

- Class tag: behaviour-change / doc-drift (stale prose, not caught by docs-freshness)
- Severity: MINOR
- Input: REAL (the documented journey of `docs/user-guide.md`)
- File:line: `docs/user-guide.md:295`; `src/smi_review/static/client/workspace.mjs:164` (index link), `:200-201` (the only legacy links of the detail), `src/smi_review/views.py:123-128` (static index).
- Expected: `docs/user-guide.md:295` "Open the campaign from `/` and inspect the frozen comparison. Then try **Compare current knowledge** and **Recommend and save automatically**." Constraint S10-Q2: the old campaign, comparison and shortlist pages stay unchanged. Before S10 each campaign card of `GET /` linked to `/campaigns/{id}` (base `views.home`, `href="/campaigns/{campaign_id}"`).
- Actual: the index links only to `/?campaign=ID` (the new source-free detail). The detail links only to `/campaigns/{id}/edit` and `/campaigns/{id}/planning`. No S10 screen links to `/campaigns/{id}`, `/comparisons/{id}` or `/shortlists/{id}`. The actions that the guide names (compare, recommend, prepare a comparison, shortlist save) are on the legacy campaign page, which the marketer now reaches from `/` only through the back link of the planning page (`src/smi_review/planning_views.py:18`) or by a typed URL.
- Reproduction:

  ```
  $ grep -n -o "href: \`[^\`]*\`\|\`/?campaign[^\`]*\`" src/smi_review/static/client/workspace.mjs
  164:`/?campaign=${item.campaign_id}`
  200:href: `/campaigns/${id}/edit`
  201:href: `/campaigns/${id}/planning`
  223:`/?campaign=${id}&candidate=${candidate.candidate_id}`
  $ git show 8761748e049098b66ea1279e871ea9cefd6d027e:src/smi_review/views.py | grep -c 'class="campaign-card" href="/campaigns/'
  1
  $ git grep -n "Open the campaign from" -- docs
  docs/user-guide.md:295: ... Open the campaign from `/` and inspect the frozen comparison. Then try **Compare current knowledge** and **Recommend and save automatically**. ...
  ```

- Instances: `docs/user-guide.md:295` (stale path). `docs/local-review.md:100-104` ("Marketer workflow" steps 2 to 5: "The campaign page lists the comparisons and every saved shortlist revision") describes the legacy page with no statement of how to reach it from the new index.
- Note: contract AC13 asks only for "a link to its detail", which the new detail satisfies. The finding is the lost navigation path and the stale guide sentence, not a failed AC.

### S10-R1-L4-1 — doc-drift — MINOR

- **Where:** `docs/user-guide.md:295` against `src/smi_review/static/client/workspace.mjs:164,200-201,223`.
- **Expected:** The doc line says: "Open the campaign from `/` and inspect the frozen comparison. Then try **Compare current knowledge** and **Recommend and save automatically**." Root `CLAUDE.md` requires `docs/` to stay aligned with the current implementation. Before S10, the home card linked to `/campaigns/{id}` (base `src/smi_review/views.py:129`), the page that holds both actions.
- **Actual:** A campaign opened from `/` now opens the source-free client detail (`/?campaign=ID`). That screen has no comparison view, neither action, and no link to `/campaigns/{id}`, `/comparisons/{id}` or `/shortlists/{id}`. A saved shortlist appears only as a count. The two actions exist only in `src/smi_review/views.py` (legacy pages). The legacy campaign page is reachable from `/` only through the planning page (`src/smi_review/planning_views.py:18`) or a typed URL.
- **Reproduction (REAL: any saved campaign with a comparison and a shortlist):** `node work-L4/probe2.mjs` (real `mountWorkspace`, the test element tree, index with one campaign and its detail with one comparison and one shortlist):
  ```
  hrefs: [
    '/?campaign=11111111-1111-4111-8111-111111111111',
    '/campaigns/11111111-1111-4111-8111-111111111111/edit',
    '/campaigns/11111111-1111-4111-8111-111111111111/planning',
    '/?campaign=11111111-1111-4111-8111-111111111111&candidate=33333333-3333-4333-8333-333333333333'
  ]
  detail text: Objective textCreated by local-marketer · 2026-11-01T00:00:00+00:00Brief 1 · 1 saved shortlist revisionsRevise briefMeasurement plans and decision notesBrief historyBrief 1Objective textLComparisonsComparison prepared 2026-11-01T00:00:00+00:00Frozen datasetInspect candidate 1Saved shortlist revisions: 1
  mentions shortlist id: false links to legacy campaign page: false
  ```
  `git grep -c "Compare current knowledge\|Recommend and save automatically" -- src` gives only `src/smi_review/views.py:4`.
- **Instances:** `docs/user-guide.md:295` is the only doc line found that sends the reader from `/` to the legacy campaign actions. `docs/local-review.md:104` (step 5, "The campaign page lists the comparisons and every saved shortlist revision") is still true for `/campaigns/{id}`, but the docs no longer say how to reach that page from `/`.

## C11 — docs/local-review.md still lists S10 as a later consumer with open obligations

- Hunter finding(s): S10-R1-L3-5
- Lens(es): L3
- Tag: NEW
- Proposed severity: MINOR
- File:line: docs/local-review.md:646-648, :634
- Expected: No sentence names the shipped ticket as future or pending work (lens L3; docs aligned with the implementation).
- Actual: The table row "S10 workspace/inspector | Use D1-D4. Add public metadata ports before governed responses. ..." and "connect future governed consumers" remain.
- Input: REAL
- PRE-EXISTING: no
- Baseline check (review lead): Both texts are at the base (base lines 602 and 588) and were true there (S10 not yet shipped). The change made them stale, so the defect is not at the base.

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L3-5 — `docs/local-review.md` still lists S10 as a later consumer with open obligations

- Class tag: doc-drift (stale prose; replay S03-R2-F1 class)
- Severity: MINOR
- Input: REAL (tracked doc)
- File:line: `docs/local-review.md:646-648`, `docs/local-review.md:634`.
- Expected: lens L3 and v2.1 section 4.1: no sentence names the ticket as future or pending work when the change ships it. The paragraph two lines above (`:644`) was rewritten by this change to "S10 adds the public owner validity ports ...".
- Actual: the table under it is unchanged from the base:

  ```
  $ sed -n '646,648p' docs/local-review.md
  | Later consumer | Inherited integration obligation |
  | --- | --- |
  | S10 workspace/inspector | Use D1–D4. Add public metadata ports before governed responses. Keep the locale across navigation, and keep the draft and selection continuity. Retire replaced legacy routes after parity |
  $ git show 8761748e049098b66ea1279e871ea9cefd6d027e:docs/local-review.md | grep -n "S10 workspace/inspector"
  602:| S10 workspace/inspector | Use D1–D4. Add public metadata ports before governed responses. ...
  ```

  The row states the ports, the locale continuity and the legacy retirement as work that S10 still has to do.
- Instances: (1) the table row `:648`; (2) `:634` "Its read, show and withhold callbacks connect future governed consumers" (the S10 inspector is now an installed consumer; unchanged from base line 588).

## C12 — `GET /` shows the "workflow is currently in English" notice and wraps the translated index in `lang="en"`

- Hunter finding(s): S10-R1-L3-6
- Lens(es): L3
- Tag: NEW
- Proposed severity: MINOR
- File:line: src/smi_review/views.py:91, :123-128; src/smi_review/static/client/catalogs.mjs:25, :143; workspace.mjs:123
- Expected: docs/local-review.md D1 and src/smi_review/AGENTS.md: the notice and `lang="en"` mark untranslated legacy bodies; the S10 screens are in EN or KO.
- Actual: On `GET /` the translated heading, eyebrow and create link are inside `<div class="legacy-content" lang="en">` under the legacy notice.
- Input: REAL
- PRE-EXISTING: no
- Baseline check (review lead): The page template with the notice and wrapper is at the base (base views.py:91), where `/` was the untranslated legacy `home`. The translated `workspace_index` inside it is new, so the defect is not at the base.

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L3-6 — `GET /` tells the marketer that the workflow is in English, and marks the translated index as `lang="en"`

- Class tag: doc-drift (user-visible copy made stale by the change)
- Severity: MINOR
- Input: REAL (`GET /` with the locale `ko`)
- File:line: `src/smi_review/views.py:91` (page template: the legacy notice and the `<div class="legacy-content" lang="en">` wrapper are unconditional), `src/smi_review/views.py:123-128` (`workspace_index` puts catalog-marked text and both mounts in that wrapper), `src/smi_review/static/client/catalogs.mjs:25` and `:143`.
- Expected: `docs/local-review.md` D1: "Legacy bodies stay explicitly `lang="en"`" and "The notice states that existing feature bodies stay in English"; `src/smi_review/AGENTS.md`: "untranslated feature bodies remain identified as English". S10 user outcome: the campaign and inspector screens are "in EN or KO". The notice and the English marking are for untranslated legacy bodies only.
- Actual: on `GET /` the body is the translated S10 index, but the page still shows `shell.legacyNote` ("This workflow is currently in English." / "이 워크플로는 현재 영어로 제공됩니다.") and the translated heading, eyebrow and create link are inside the `lang="en"` wrapper.
- Reproduction (no database; `PYTHONPATH=src <review env>/bin/python`, renders `views.page('Campaign workspace', views.workspace_index(), 'local-marketer')`):

  ```
  legacy-notice on GET /: <p class="legacy-notice" data-i18n="shell.legacyNote">This workflow is currently in English. Your original inputs and source text stay unchanged.</p>
  i18n keys inside <div class="legacy-content" lang="en">: ['campaigns.eyebrow', 'campaigns.title', 'campaigns.create']
  workspace mounts inside lang="en" wrapper: ['data-workspace-index', 'data-workspace-detail']
  $ grep -n "'shell.legacyNote'\|'campaigns.title'" src/smi_review/static/client/catalogs.mjs
  25:    'shell.legacyNote': 'This workflow is currently in English. Your original inputs and source text stay unchanged.',
  55:    'campaigns.title': 'Evidence into a considered shortlist.',
  143:    'shell.legacyNote': '이 워크플로는 현재 영어로 제공됩니다. 입력한 원문과 출처의 텍스트는 그대로 유지됩니다.',
  173:    'campaigns.title': '근거를 검토된 후보 목록으로.',
  ```

  `applyLocale` (`src/smi_review/static/client/i18n.mjs`) sets the text of every `[data-i18n]` node, so in KO the Korean heading `근거를 검토된 후보 목록으로.` is a child of an element marked `lang="en"`, under a notice that says the workflow is in English. `workspace.mjs:123` sets `lang` only on the two mounts, not on the static heading block.
- Instances: (1) the notice on `/`; (2) the `lang="en"` wrapper around `campaigns.eyebrow`, `campaigns.title`, `campaigns.create`.

## C13 — A source link with a port and no host (`http://:80/p`) is returned and rendered as a link

- Hunter finding(s): S10-R1-L4-2
- Lens(es): L4 (also L2 potential risk 1)
- Tag: PRE-EXISTING
- Proposed severity: MINOR
- File:line: src/smi_review/workspace.py:66; docs/local-review.md:534; legacy src/smi_review/views.py:306
- Expected: AC4 Source links: "a non-empty host and no user name or password"; docs/local-review.md:534.
- Actual: `source_link` tests `parsed.netloc`, not the host; `http://:80/p` and `https://:443` pass.
- Input: REAL but rare (no file in the tree holds such a reference)
- PRE-EXISTING: yes for the rule (new instance in new code)
- Baseline check (review lead): The installed link check at the base has the same `netloc` test (`git show 8761748:src/smi_review/views.py` line 314), so the rule gap is PRE-EXISTING; workspace.py:66 is a new instance of it. Constraint S10-G18 says "Keep the installed link check ... with a host". Decided list: S10-G18 known limit covers loopback hosts only; an empty host is a different input.

Hunter text, verbatim (reproductions and all instances):

### S10-R1-L4-2 — doc-drift (contract C3.9, source links) — MINOR

- **Where:** `src/smi_review/workspace.py:66` against `docs/local-review.md:534` and contract AC4 "Source links".
- **Expected:** AC4: the reference is kept only "with a non-empty host and no user name or password". The doc says: "Source links are HTTP(S) with a host and no user information".
- **Actual:** `source_link` tests `bool(parsed.netloc)`, not the host. A reference with a port and no host is returned, and the client renders it as an `href` (`workspace.mjs:286-287`).
- **Reproduction:** `dbtest_lock.sh --managed review -- uv run --locked python -B work-L4/probe1.py` (run `review-20261126143137-93154`):
  ```
  'http://:80/p' -> new 'http://:80/p' | legacy link
  'https://:443' -> new 'https://:443' | legacy link
  'https://@example.com/p' -> new None | legacy link
  ```
- **Input:** REAL but rare. `SourceReference.original` (`src/smi_ingestion/contracts.py:13`) has no URL check, so an imported snapshot can store this value. No file in the tree holds one.
- **Instances:** `workspace.py:66` (new). The legacy check `src/smi_review/views.py:306` has the same host gap and is PRE-EXISTING. The two checks also disagree on an empty user name (`https://@example.com/p`): the new one refuses it, the legacy one links it.
- **Note:** S10-G18 says to keep the installed link check, and the installed check has this gap. The defect is that the contract and the doc state a host rule that neither check applies.

---

## Not candidates: potential risks and questions (no reproduction of a wrong result; listed for the coordinator)

- L1 PR-1 (QUESTION, AC4 / S10-G12 / R66): the "Generated criteria profile" lists human and generated criteria together.
- L1 PR-2, L2 PR-3: `read_interpretation` runs after the owner transaction; a non-object `executable_profile` could raise there.
- L1 PR-3, L3 PR-2, L4 PR-2: every owner code that ends in `not_found` becomes 404 (three lenses, none built the state).
- L1 PR-5: zero-support candidate of a synthetic comparison (reproduced by L3 as C4).
- L2 PR-2: frozen-dataset manifest without `expected_posts` gives 503 (synthetic; S10-G27 names only a count that differs; `list_sets` instance is at the base).
- L3 PR-1: owner bounds (1,000 / 10,000 IDs) against the member cap.
- L3 PR-3 (QUESTION): the client keeps a stale `expected_head` after a 409 until reload.
- L3 PR-4: the bootstrap now reads the database on every page (not measured).
- L3 PR-5: conditional asserts in tests/test_workspace_inspector.py:515-549 pass on either behaviour.
- L3 PR-6: index paging replaces the list; the cursor is not in the URL.
- L4 PR-1: contract names `inspector.body.truncated` (AC6, R6) and `inspector.body.<body_state>` (AC9); the code follows AC9.
- L4 PR-3: docs/architecture.md:57 names owners the facade does not call directly (AC14 wording).
- L4 PR-4: docs/user-guide.md:69 and docs/data-model.md:5-20 omit the new table owner.
- L4 QUESTION: is the missing link from the new detail to `/campaigns/{id}` intended until S12? (see C10)
