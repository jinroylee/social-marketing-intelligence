# S10 sign-off preparation report

## Context

- Ticket: `S10-signoff-prep`. The S10 review loop ended after round 3 with only MINOR known issues (`reviews/S10-known-issues.md`). This task fixes none of them, and product code is unchanged.
- Comparison: base `8761748e049098b66ea1279e871ea9cefd6d027e`, head `734054b881ddf4f5787bfcc66c1842fbc2479230` (`integration/pilot-roadmap`).
  - The code head is `a7c72cdafca252ce53934c53c8a2c43555fa7cd5`.
  - `git diff --name-only a7c72cd 734054b` lists only paths under `.scratch/pilot-roadmap/`, and `git diff --quiet a7c72cd 734054b -- src tests tools docs` exits 0. The product files are identical.
- Procedure: docs/development.md, "Human approval channel". The S09 precedent is `approval/S09-signoff-2026-11-25` (`f9529a2`). The H5 precedent `approval/H5-signoff-2026-11-25` shows one path entry that lists `ASSERTION_CHANGE` and `TEST_CHANGE` together.
- Lessons applied:
  - IMPLEM-007: the real guard command ran with no stubs, once at the head and three times against a synthetic clone.
  - IMPLEM-010: the worktree, its branch and the real trust store did not change. I made the approval commit with plumbing and a temporary index file in the session scratchpad.
- What I did not do:
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`.
  - I ran no `check_record.py` and no database test.
  - I approved nothing.

## Guard at the current head

`uv run --locked python tools/check_test_integrity.py --base 8761748e049098b66ea1279e871ea9cefd6d027e --head 734054b881ddf4f5787bfcc66c1842fbc2479230` gave exit 1 with exactly these 9 diagnostics and no other line:

- `src/smi_campaigns/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_ingestion/evidence_sets/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_ingestion/support/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_knowledge/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_review/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_review/api/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_review/static/client/AGENTS.md`:1 PROTECTED_CHANGE
- `tests/test_review.py`:384 TEST_CHANGE
- `tests/test_review.py`:394 ASSERTION_CHANGE

The `tests/test_review.py` change is the one owner-approved edit, a single line (394). The base asserts `"Load your evidence first"` and `"No campaigns yet"`. The head asserts `"data-workspace-index"` and `"Create a brief"`. Line 384 is where the changed test function starts, `test_missing_setup_is_sanitized_and_empty_workspace_guides_loading`.

## Approval commit

- Branch: `approval/S10-signoff-2026-11-27` (local only, not pushed).
- Commit: `bc6c267782dec20f7acb862d983fee295df92250`, `approval(S10): request exact protected-path sign-off`.
- Parent: `734054b881ddf4f5787bfcc66c1842fbc2479230`.
  - The commit adds one file only: `tools/check_approvals.json` (92 lines). The file is absent at the parent.
  - There is no self-hash cycle, because the integration branch does not contain this commit.
- How it was made:
  1. `git read-tree 734054b` into a temporary index file (`GIT_INDEX_FILE` in the scratchpad).
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p 734054b`.
  6. `git update-ref refs/heads/approval/S10-signoff-2026-11-27 <commit> ""` (create only).

  The worktree branch stayed `integration/pilot-roadmap`. I used no `git worktree add`.

## Manifest

- Path: `tools/check_approvals.json` in commit `bc6c267782dec20f7acb862d983fee295df92250`.
- SHA-256 of the blob bytes (lowercase): `3e06a8545c2c96443d51b8ad8306c3b899bd77a04bc68912bbb12e45499d6f11`. I checked it again with `git cat-file blob bc6c267:tools/check_approvals.json | shasum -a 256`.
- Schema: `schema_version: 1`, with one approval: `ticket: "S10"`, `base_sha: "8761748e049098b66ea1279e871ea9cefd6d027e"` and 8 path entries, with no wildcards.
  - Each of the 7 AGENTS.md entries has the one rule `PROTECTED_CHANGE`.
  - `tests/test_review.py` has the rules `ASSERTION_CHANGE` and `TEST_CHANGE`.
  - The 9 rules are the 9 guard diagnostics, and nothing else.
- Source of hashes and modes: the Git objects of the base and of `734054b` (`git ls-tree`, `git cat-file blob`). The script `S10-signoff-prep-evidence/build_manifest.py` reads them: `python3 build_manifest.py . 8761748e… 734054b… <out>`.
- All paths exist on both sides as regular files (`100644`), so no side is null. There are no symlinks, renames or deletions.

## Covered paths

| Path | Rules | Before mode | After mode | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|---|
| `src/smi_campaigns/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `043e7b012d0f9aa28d1a91160d29e85dbdc5224e8866b293782cc22bd9aaec5a` | `2e78e8ebad3473c0d396446db807fb03119991f0da10e55b13d8fc1486633e93` |
| `src/smi_ingestion/evidence_sets/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `6364a70c52c7e587b1e22c46101f6c02af92d3796eac016ab3b67d018caf0b61` | `348677014845784dce7ea62d89c0a67a0e8a18f9d4e5488b1bcf041e5b8200d9` |
| `src/smi_ingestion/support/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `0d8c4af10e4b0083e5f178f91bda25f1d984d436c3f4955eb8aa621a1e76c63f` | `9cbeabfc4a328f6503b7204a301c8858f98fe326eae924bd85b0b0f8673e11d6` |
| `src/smi_knowledge/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `6fe264e9d9995b9699332fc5f7372e05f844b43938eb182f10494b417f77b781` | `16b99f399572579e5f10da249d93891f1f7b55ecd9cb0e0aa5df3c45ee394255` |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `c39d3406c5ae6983f77fd76e30bbd1dbe3b29e89d8cb78c3a27a98f24e6a4ad7` | `962279c7b767967ad4b6d412448b6e2587295c6726dc7b6ffcd2d910103b6ee9` |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `d9c7755bc248ae403509c5ba71b39f05a32a03d2c51271bc49095c2e1bf286a6` | `93dad18aeb837c478a13e941f5867791100507c5066043ca65bed3585bfc7781` |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `514921f471514cc7dc52bbc0316a245cc7b221dc778683d6cb1781fbc54a8be4` | `9fa6a087b335a543851e4921f90dc89b40d54487f992039bcd97d76dbda3a38c` |
| `tests/test_review.py` | ASSERTION_CHANGE, TEST_CHANGE | 100644 | 100644 | `be56f0e138d6952db152a3ac4a0ad3c069524f8cd837dfa41542970cec4b9f3c` | `5a0df09cc4e6a5b93d310826b996b813200ee991ced450a0a19ef35d42c63359` |

## Synthetic verification

- Repository:
  - A fresh `git clone --no-checkout` of the worktree into the session scratchpad.
  - The approval branch was fetched into it, and `734054b` was checked out detached.
  - Its own git-common-dir is `<scratchpad>/s10/synth/.git`, not the real one. I checked this before writing. The `h1-trust/` directory existed in that clone only, and I deleted the clone afterwards.
- Command, run from the worktree root three times: `uv run --locked python tools/check_test_integrity.py --repo <synth> --base 8761748e049098b66ea1279e871ea9cefd6d027e --head 734054b881ddf4f5787bfcc66c1842fbc2479230`.
- Results (full output: `S10-signoff-prep-evidence/synthetic-verification.log`):

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | the 9 above |
| 2 | the S10 entry, `revoked: []` | 0 | none |
| 3 | the S10 entry, `revoked: ["S10-signoff-2026-11-27"]` | 1 | the same 9 |

Case 2 output:

```text
{"schema_version": 1, "approvals": [{"approval_commit": "bc6c267782dec20f7acb862d983fee295df92250", "manifest_sha256": "3e06a8545c2c96443d51b8ad8306c3b899bd77a04bc68912bbb12e45499d6f11", "decision_id": "S10-signoff-2026-11-27"}], "revoked": []}
comparison base=8761748e049098b66ea1279e871ea9cefd6d027e head=734054b881ddf4f5787bfcc66c1842fbc2479230
exit=0
```

## What the human installs

- Real trust store: `<git-common-dir>/h1-trust/context.json`.
  - `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.
  - The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`.
  - I did not open it.
- The approval commit must be in that repository's object store. The managed worktree shares this git-common-dir, so the local branch `approval/S10-signoff-2026-11-27` is already there.
- Add this object to `approvals`. Keep the existing entries and the `revoked` list as they are:

```json
{"approval_commit": "bc6c267782dec20f7acb862d983fee295df92250", "manifest_sha256": "3e06a8545c2c96443d51b8ad8306c3b899bd77a04bc68912bbb12e45499d6f11", "decision_id": "S10-signoff-2026-11-27"}
```

- To revoke: add `"S10-signoff-2026-11-27"` to `revoked`.
- Before granting, review the manifest and the patch it binds:
  - Manifest: `git show bc6c267782dec20f7acb862d983fee295df92250:tools/check_approvals.json`.
  - Patch: `git diff 8761748e049098b66ea1279e871ea9cefd6d027e 734054b881ddf4f5787bfcc66c1842fbc2479230 -- <the 8 paths>`.

## Next head

This report and its evidence directory are committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `734054b`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`, so the 8 covered files stay identical at the new head and the approval still applies there. `check_record.py` runs after the human installs the approval.
