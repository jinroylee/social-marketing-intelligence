# S17 sign-off preparation report

## Context

- Ticket: `S17-signoff-prep`. The S17 review loop ended after round 3 with only MINOR known issues (`reviews/S17-known-issues.md`). This task fixes none of them, and product code is unchanged.
- Start: the tree was clean, and `git merge --ff-only coord/pilot-roadmap` moved `6bd0363` to `56f5332`.
- Comparison: base `d952b3da4ddb3351559a86db174db381552596ea`, head `56f53324a16cd49d822db1c93574d172f7e9e188` (`integration/pilot-roadmap`).
  - The code head is `a3f86235f83c34549c51eb720d196a3cf3e915e4`.
  - `git diff --name-only a3f8623 56f5332` lists only paths under `.scratch/pilot-roadmap/`, and `git diff --quiet a3f8623 56f5332 -- src tests tools docs` exits 0. The product files are identical.
  - The manifest built against `a3f8623` is byte-identical to the manifest built against `56f5332`.
- Procedure: docs/development.md, "Human approval channel". The precedent is `approval/S11-signoff-2026-11-30` (`e2879af`) and `S11-signoff-prep-report.md`.
- Lessons applied:
  - IMPLEM-007: the real guard command ran with no stubs, once at the head and three times against a synthetic clone.
  - IMPLEM-010: the worktree, its branch and the real trust store did not change. I made the approval commit with plumbing and a temporary index file in the session scratchpad.
  - IMPLEM-022: the manifest hashes are checked a second time with an independent command (`git show <rev>:<path> | shasum -a 256`), and they agree.
- What I did not do:
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`.
  - I ran no `check_record.py` and no database test.
  - I approved nothing.

## Guard at the current head

`uv run --locked python tools/check_test_integrity.py --base d952b3da4ddb3351559a86db174db381552596ea --head 56f53324a16cd49d822db1c93574d172f7e9e188` gave exit 1 with exactly these 2 diagnostics and no other line:

- `src/smi_knowledge/graph/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_review/api/AGENTS.md`:1 PROTECTED_CHANGE

There is no TEST_CHANGE or ASSERTION_CHANGE. No test that exists at the base changed.

## Approval commit

- Branch: `approval/S17-signoff-2026-12-07` (local only, not pushed).
- Commit: `e08b8403109ae8e8e484e3ad0692429f90fb1329`, `approval(S17): request exact protected-path sign-off`.
- Parent: `56f53324a16cd49d822db1c93574d172f7e9e188`.
  - The commit adds one file only: `tools/check_approvals.json` (31 lines). The file is absent at the parent (`git diff --name-status` gives `A tools/check_approvals.json` only).
  - There is no self-hash cycle, because the integration branch does not contain this commit.
- How it was made:
  1. `git read-tree 56f5332` into a temporary index file (`GIT_INDEX_FILE` in the scratchpad).
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p 56f5332`.
  6. `git update-ref refs/heads/approval/S17-signoff-2026-12-07 <commit> ""` (create only; the branch did not exist before).

  The worktree branch stayed `integration/pilot-roadmap`. I used no `git worktree add`.

## Manifest

- Path: `tools/check_approvals.json` in commit `e08b8403109ae8e8e484e3ad0692429f90fb1329`.
- SHA-256 of the blob bytes (lowercase): `6d63443dfe1a7c49e1598d2b7e97bf9edf0710e40c873da1fab28d648b6b652e`. I checked it again with `git cat-file blob e08b840:tools/check_approvals.json | shasum -a 256`, and the blob is byte-identical to the built file.
- Schema: `schema_version: 1`, with one approval: `ticket: "S17"`, `base_sha: "d952b3da4ddb3351559a86db174db381552596ea"` and 2 path entries, with no wildcards.
  - Each entry has the one rule `PROTECTED_CHANGE`.
  - The 2 rules are the 2 guard diagnostics, and nothing else.
- Source of hashes and modes: the Git objects of the base and of `56f5332` (`git ls-tree`, `git cat-file blob`). The script `S17-signoff-prep-evidence/build_manifest.py` reads them: `python3 build_manifest.py . d952b3d… 56f5332… <out>`.
- Both paths exist on both sides as regular files (`100644`), so no side is null. There are no symlinks, renames or deletions.

## Covered paths

| Path | Rules | Before mode | After mode | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|---|
| `src/smi_knowledge/graph/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `4f0c9716c7d7dca828acd158d41e34f33717b6b6b8ca173115ec0e6a82035572` | `768b20c50f5a175faf933c7eebfcc7e4603f12f43e4904fd856d0e0e799c475e` |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `c76a464733a51c6710556566fb1077c4dcfbe7deb67e0b98841e4b41d5f650ea` | `20f87f1fc9ceee58b70db5de5bca95d34d5ba44f386b82a19d505a6b7abfa6c9` |

## Synthetic verification

- Repository:
  - A fresh `git clone --no-checkout` of the worktree into the session scratchpad.
  - The approval branch and the base were fetched into it, and `56f5332` was checked out detached.
  - Its own git-common-dir is `<scratchpad>/s17/synth/.git`, not the real one. The script refuses to continue unless the clone's git-common-dir is different from the real one and is inside the scratch directory. The `h1-trust/` directory existed in that clone only, and the script deleted the clone afterwards.
- Script: `S17-signoff-prep-evidence/synthetic_verify.sh <worktree> <scratch-dir>`. It runs, from the worktree root, three times: `uv run --locked python tools/check_test_integrity.py --repo <synth> --base d952b3da4ddb3351559a86db174db381552596ea --head 56f53324a16cd49d822db1c93574d172f7e9e188`.
- Results (full output: `S17-signoff-prep-evidence/synthetic-verification.log`):

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | the 2 above |
| 2 | the S17 entry, `revoked: []` | 0 | none |
| 3 | the S17 entry, `revoked: ["S17-signoff-2026-12-07"]` | 1 | the same 2 |

Case 2 output:

```text
{"schema_version": 1, "approvals": [{"approval_commit": "e08b8403109ae8e8e484e3ad0692429f90fb1329", "manifest_sha256": "6d63443dfe1a7c49e1598d2b7e97bf9edf0710e40c873da1fab28d648b6b652e", "decision_id": "S17-signoff-2026-12-07"}], "revoked": []}
comparison base=d952b3da4ddb3351559a86db174db381552596ea head=56f53324a16cd49d822db1c93574d172f7e9e188
exit=0
```

## What the human installs

- Real trust store: `<git-common-dir>/h1-trust/context.json`.
  - `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.
  - The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`.
  - I did not open it.
- The approval commit must be in that repository's object store. The managed worktree shares this git-common-dir, so the local branch `approval/S17-signoff-2026-12-07` is already there.
- Add this object to `approvals`. Keep the existing entries and the `revoked` list as they are:

```json
{"approval_commit": "e08b8403109ae8e8e484e3ad0692429f90fb1329", "manifest_sha256": "6d63443dfe1a7c49e1598d2b7e97bf9edf0710e40c873da1fab28d648b6b652e", "decision_id": "S17-signoff-2026-12-07"}
```

- To revoke: add `"S17-signoff-2026-12-07"` to `revoked`.
- Before granting, review the manifest and the patch it binds:
  - Manifest: `git show e08b8403109ae8e8e484e3ad0692429f90fb1329:tools/check_approvals.json`.
  - Patch: `git diff d952b3da4ddb3351559a86db174db381552596ea 56f53324a16cd49d822db1c93574d172f7e9e188 -- src/smi_knowledge/graph/AGENTS.md src/smi_review/api/AGENTS.md`.

## Next head

This report and its evidence directory are committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `56f5332`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`, so the 2 covered files stay identical at the new head and the approval still applies there. `check_record.py` runs after the human installs the approval.
