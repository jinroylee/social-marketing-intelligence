# Sign-off preparation of the group S28, M2, L1 and D1

State: ready for the human decision. Nothing is installed in the trust store.

- Combined head: `a9ad499d0a6e854f4f325945f052a110b062a375` on `integration/pilot-roadmap`. Group base: `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b`, an ancestor of the head.
- `src`, `tests`, `tools`, `docs`, `pyproject.toml`, `uv.lock`, `.env.example`, `Makefile` and `compose.yaml` equal `fe7c533c`.
- The commit of this report comes after the combined head and adds only scratch files.
- Nothing is pushed.

## Read this first

1. **No base check is lost without a replacement.** One base check is reversed on purpose (N1 below), and one base rule about time has new values (N2). The new L1 tests hold both.
2. **The exemption `caption` (S28 T12) removes no base check.** But the rule "no code word on the screen" does not see this new code word (N3).
3. **`.env.example` and `tests/fixtures/s28/plans.json` are not in the manifest,** because the guard has no rule for them. See "Files without a guard line".
4. **This preparation is not a test result.** I did no full pytest run and no recorder run. The group record is the next step.

## Approval request

- Approval commit: `4b3a2b72aa4c934ea4d1d769d1d1d68b859bc58c` on the local branch `approval/S28-M2-L1-D1-signoff`. Its parent is the combined head. It adds only `tools/check_approvals.json`.
- Manifest path: `tools/check_approvals.json` in the approval commit. Copy: `GROUP1-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `452207539bb721fe47530eb9e22aca13cbb62f514af180f31e97189401284b11`
- Schema: `schema_version` 1, one entry with the ticket `S28-M2-L1-D1`, the full base SHA and 32 exact paths. It has no wildcard.
- The paths and rules come from the guard output. The hashes and modes come from the Git objects of the base and of the combined head. All modes are `100644`.
- Total: 58 diagnostics: 12 PROTECTED_CHANGE (P), 36 TEST_CHANGE (T), 9 ASSERTION_CHANGE (A) and 1 PARAMETER_CHANGE (R). 46 of them are for 20 existing test files.

| Path | Guard | Approved in |
| --- | --- | --- |
| `src/smi_campaigns/interpretation/AGENTS.md` | P 1 | M2, pack section 4 |
| `src/smi_campaigns/responses/AGENTS.md` | P 1 | M2, pack section 4 |
| `src/smi_costs/AGENTS.md` | P 1 | S28, pack section 5.1 |
| `src/smi_ingestion/adapters/AGENTS.md` | P 1 | S28, pack section 5.1 |
| `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md` | P 1 | L1, pack section 4 |
| `src/smi_review/AGENTS.md` | P 1 | S28, pack section 5.1 |
| `src/smi_review/configuration/AGENTS.md` | P 1 | M2, pack section 4 |
| `src/smi_review/static/client/AGENTS.md` | P 1 | S28, pack section 5.1 |
| `src/smi_tasks/AGENTS.md` | P 1 | S28, pack section 5.1 |
| `src/smi_tasks/plans/AGENTS.md` | P 1 | S28, pack section 5.1 |
| `src/smi_tasks/supplementation/AGENTS.md` | P 1 | S28, pack section 5.1 |
| `tests/client/research.test.mjs` | T 1 | S28 T8 |
| `tests/client/task-plan-values.mjs` | T 3 | S28 T5 |
| `tests/client/task-plan.test.mjs` | A 1, T 2 | S28 T6 |
| `tests/client/tasks.test.mjs` | T 1 | S28 T12 |
| `tests/s22_support.py` | T 1 | S28 T10 |
| `tests/test_alert_investigations.py` | T 1 | S28 T11 |
| `tests/test_discovery_display.py` | T 1 | S28 T7 |
| `tests/test_live_discovery.py` | A 1, R 1, T 6 | L1 |
| `tests/test_live_schedules.py` | T 2 | L1 |
| `tests/test_s22_docs.py` | T 1 | S28 T13, M2 T1 |
| `tests/test_s27_avoidance.py` | T 1 | L1 |
| `tests/test_s27_checkpoints.py` | T 2 | L1 |
| `tests/test_s27_docs.py` | A 1, T 1 | S28 T2 |
| `tests/test_s27_plans.py` | T 1 | L1 |
| `tests/test_s27_reads.py` | A 1, T 3 | S28 T3, L1 |
| `tests/test_s27_signoff_checks.py` | A 1, T 1 | S28 T9 |
| `tests/test_source_capabilities.py` | A 3, T 5 | S28 T1 |
| `tests/test_source_capability_receipts.py` | T 1 | L1 |
| `tests/test_source_namespaces.py` | T 1 | L1 |
| `tests/test_task_parity.py` | A 1, T 1 | S28 T4 |
| `tools/docs_freshness_allowlist.toml` | P 1 | M2, pack section 4 (M2-C6) |

D1 has no line here. `git blame` gives D1 no line of an existing test file.

## Files without a guard line

| File | Why the guard gives no line | In the manifest |
| --- | --- | --- |
| `.env.example` (M2) | The guard monitors the protected paths, `tests/` and `pyproject.toml` (`monitored` in `tools/h1/git_inputs.py`). The list in `docs/development.md` does not name this file | no |
| `tests/fixtures/s28/plans.json` (S28, then L1) | The file does not exist at the group base. The guard reports a file of `tests/` that is not code only if it exists at the base (`tools/h1/guard.py`). The L1 ticket had a line for it, because its base had the file | no |

`docs/development.md` is clear here: a manifest entry needs its exact rules, and an approval binds to the listed rules. No rule applies to these two files, thus an entry would approve nothing. No question is open. The human can still read the two files: the M2 pack and the L1 pack describe their changes. I did not open `.env.example`. Its Git blob is `cdb2a0f6` at the base and `2369886a` at the head.

## Trust entry for the human

Git common directory: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`

Add this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "4b3a2b72aa4c934ea4d1d769d1d1d68b859bc58c", "manifest_sha256": "452207539bb721fe47530eb9e22aca13cbb62f514af180f31e97189401284b11", "decision_id": "S28-M2-L1-D1-signoff"}
```

## Synthetic verification

The guard ran against a temporary clone with its own Git common directory. The clone is removed. Full output: `GROUP1-signoff-prep-evidence/synthetic-verification.log`.

| Case | Exit | Diagnostics |
| --- | ---: | ---: |
| 1. No approval | 1 | 58 (12 P, 36 T, 9 A, 1 R) |
| 2. With the approval | 0 | 0 |
| 3. Decision ID revoked | 1 | the same 58, byte for byte |

I did not open, create or write the real trust store. My first guard run, for the start check, ran in the worktree. The guard itself reads the real context in such a run. The three cases above do not use it.

## Changed lines of the existing tests

20 files, 43 lines removed, 181 lines added. No existing test file is deleted or renamed. `GROUP1-signoff-prep-evidence/changed-lines.txt` has each changed line with its number and its ticket.

| File in `tests/` | Lines at the base | Ticket | Change | Base check lost or weaker? |
| --- | --- | --- | --- | --- |
| `client/research.test.mjs` | added 281 | S28 T8 | two leaves in an exact list | no |
| `client/task-plan-values.mjs` | 34, 35; added 5, 12, 13, 44-51 | S28 T5 | test data: new members, two fields, one route, four value sets | no |
| `client/task-plan.test.mjs` | added 68-74, 136 | S28 T6 | four places and the order of the new members | no |
| `client/tasks.test.mjs` | added 662 | S28 T12 | `caption` is an exempt word | no, see N3 |
| `s22_support.py` | 218 | S28 T10 | the network guard also blocks `fetch_detail` | no, stronger |
| `test_alert_investigations.py` | 59 | S28 T11 | the same | no, stronger |
| `test_discovery_display.py` | 232-235 | S28 T7 | exact sets: 1 field to 3, 1 route to 2 | no |
| `test_live_discovery.py` | 78 | L1 | `post()`: `account_id` added, the display name is different | no |
| | 175 | L1 | the refused row has another `account_id`, not another `profile_username` | **reversed, see N1** |
| | 321 | L1 | mapper `v1` to `v2` | no, exact |
| | 135, 137, 462, 505 | L1 | wait 10 s to 30 s | new value, see N2 |
| `test_live_schedules.py` | 166, 227 | L1 | wait 10 s to 30 s | new value, see N2 |
| `test_s22_docs.py` | 271, 310, 312 | S28 T13, M2 T1 | `docs/development.md` equals its base after six exact texts are put back. Each text must occur one time | no |
| `test_s27_avoidance.py` | 31 | L1 | `broad()`: the handle is in `account_id` | no |
| `test_s27_checkpoints.py` | 126, 158 | L1 | wait 20 s to 30 s | new value, see N2 |
| `test_s27_docs.py` | 203 | S28 T2 | 11 routes to 12. The base digests stay | no |
| `test_s27_plans.py` | 285 | L1 | the handle is in `account_id` | no |
| `test_s27_reads.py` | 28, 29, 676 | S28 T3 | two step keys, two fields, one route, four value sets | no |
| | 598 | L1 | wait 20 s to 30 s | new value, see N2 |
| `test_s27_signoff_checks.py` | 112, 113 | S28 T9 | two keys in an exact set | no |
| `test_source_capabilities.py` | 19, 93, 96, 106, 206; added 63-69, 92, 93 | S28 T1 | one route with exact values, 11 routes to 12, one new name of a test | no |
| `test_source_capability_receipts.py` | 157 | L1 | `account_id` added to the row | no |
| `test_source_namespaces.py` | 34, 49 | L1 | `account_id` added; `v1` to `v2` | no |
| `test_task_parity.py` | 375, 376, 406, 407 | S28 T4 | two step keys, the field and route sets, four value checks | no |

### Notes on the base checks

| ID | Base check | Now | Replacement |
| --- | --- | --- | --- |
| N1 | `test_live_discovery.py:175`: a row whose `profile_username` is not the handle of the URL is refused | Reversed. L1 AC1 says that `profile_username` is a display name. Such a row is published | The same line checks `account_id`. `tests/test_l1_mapper.py` has E6 (another `account_id` is refused) and E3 (each `profile_username` is accepted) |
| N2 | A pending snapshot permits the next request 10 s after the reply, with no `Retry-After` | The delay is 30 s (L1 AC5). The edited tests wait 30 s, so they do not find a shorter delay | `tests/test_l1_requests.py`: E29 (exact times) and E30 (29 s: no request, 30 s: one request; for a download 9 s and 10 s) |
| N3 | `client/tasks.test.mjs`: no code word shows on the screen | `caption` was not in the checked words at the base (197 words). It is a new code of S28 and also an ordinary word, so the check skips it | No base check is lost. For the new code, the S28 pack names test E203, which checks two cases only |

No change needs a new replacement test. The packs say "No assertion is removed or weaker". N1 makes this more exact: the refusal of another display name is gone by decision.

## Test IDs of the existing files

| | Base | Head | Gone | New |
| --- | ---: | ---: | --- | --- |
| Python, 294 files, collected | 11547 | 11549 | none | 2 |
| Node, 47 files, executed | 1005 | 1005 | none | none |

- **Renamed:** `test_source_capabilities.py::test_ac1_entries_are_the_eleven_installed_routes_in_order` is now `…_the_twelve_installed_routes_in_order` (S28 T1).
- **New:** `test_ac1_entry_has_exact_keys_and_contract_values[brightdata-tiktok-detail]` and `test_entry_digest_is_canonical_json_of_material_keys[brightdata-tiktok-detail]`, both in `test_source_capabilities.py`.
- **Not real changes:** two IDs of `test_s29_notifications.py::test_e203_a_damaged_sweep_position_starts_the_sweep_again` contain a random UUID. They are different in each collection. The file did not change.
- **Skips and deselections:** no changed line of an existing test, `conftest.py` or `pyproject.toml` adds one. The Node runs had 0 skipped, 0 to do and 0 failed tests on the two sides. Python was only collected, so a skip that a test decides during its run is not measured here. The group record shows it.
- **The 48th Node file:** I did not finish `client/schedule-form.test.mjs`. It is a long checker (its longest tests have a limit of one hour). I stopped my two runs of it. The test, its checker and `schedule-form.mjs` have the same bytes at the base and at the head and import only Node modules. Thus the names are the same. This says nothing about its result.

## Lessons used

IMPLEM-007 (the documented procedure ran with its forced failure), IMPLEM-008 (the guard ran on the real tree at the base) and IMPLEM-022 (each edited line has its positive check).
