# S11 sign-off preparation report

## Context

- Ticket: `S11-signoff-prep`. The S11 review loop ended after round 2 with only MINOR known issues (`reviews/S11-known-issues.md` in the control checkout). This task fixes none of them, and product code is unchanged.
- Comparison: base `8ca1200f9ac2098316669ce05de2df552e58cfb8`, head `3516875ed6b2e5ff025749e0fa9f4f0cf8f0a112` (`integration/pilot-roadmap`).
  - The code head is `9aef9686682afda38700a441732192923b3f4005`.
  - `git diff --name-only 9aef968 3516875` lists only paths under `.scratch/pilot-roadmap/`, and `git diff --quiet 9aef968 3516875 -- src tests tools docs` exits 0. The product files are identical.
  - The manifest built against `9aef968` is byte-identical to the manifest built against `3516875`.
- Procedure: docs/development.md, "Human approval channel". The S10 precedent is `approval/S10-signoff-2026-11-27` (`bc6c267`).
- Lessons applied:
  - IMPLEM-007: the real guard command ran with no stubs, once at the head and three times against a synthetic clone.
  - IMPLEM-010: the worktree, its branch and the real trust store did not change. I made the approval commit with plumbing and a temporary index file in the session scratchpad.
- What I did not do:
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`.
  - I ran no `check_record.py` and no database test.
  - I approved nothing.

## Guard at the current head

`uv run --locked python tools/check_test_integrity.py --base 8ca1200f9ac2098316669ce05de2df552e58cfb8 --head 3516875ed6b2e5ff025749e0fa9f4f0cf8f0a112` gave exit 1 with exactly these 9 diagnostics and no other line:

- `src/smi_ingestion/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_ingestion/adapters/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_review/api/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_review/configuration/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_tasks/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_tasks/discovery/AGENTS.md`:1 PROTECTED_CHANGE
- `src/smi_tasks/schedules/AGENTS.md`:1 PROTECTED_CHANGE
- `tests/test_runtime_health.py`:250 TEST_CHANGE

The `tests/test_runtime_health.py` change is the one contract-listed edit of an existing test. It adds `'source_capability_changed'` to the expected `task_codes` set (lines 259 to 260), so the test asserts the new task failure code in `lineage.TASK_FAILURE_CODES`. Line 250 is where the changed test function starts, `test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason`. The guard reports no ASSERTION_CHANGE for this edit.

## Approval commit

- Branch: `approval/S11-signoff-2026-11-30` (local only, not pushed).
- Commit: `e2879af291b5bbe71180049a2623a219e88ddc13`, `approval(S11): request exact protected-path sign-off`.
- Parent: `3516875ed6b2e5ff025749e0fa9f4f0cf8f0a112`.
  - The commit adds one file only: `tools/check_approvals.json` (101 lines). The file is absent at the parent.
  - There is no self-hash cycle, because the integration branch does not contain this commit.
- How it was made:
  1. `git read-tree 3516875` into a temporary index file (`GIT_INDEX_FILE` in the scratchpad).
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p 3516875`.
  6. `git update-ref refs/heads/approval/S11-signoff-2026-11-30 <commit> ""` (create only).

  The worktree branch stayed `integration/pilot-roadmap`. I used no `git worktree add`.

## Manifest

- Path: `tools/check_approvals.json` in commit `e2879af291b5bbe71180049a2623a219e88ddc13`.
- SHA-256 of the blob bytes (lowercase): `fd945d8b96fb3830202d4476fb823e80c2e232f9d419b7efe77bc327f60557cd`. I checked it again with `git cat-file blob e2879af:tools/check_approvals.json | shasum -a 256`.
- Schema: `schema_version: 1`, with one approval: `ticket: "S11"`, `base_sha: "8ca1200f9ac2098316669ce05de2df552e58cfb8"` and 9 path entries, with no wildcards.
  - Each of the 8 AGENTS.md entries has the one rule `PROTECTED_CHANGE`.
  - `tests/test_runtime_health.py` has the one rule `TEST_CHANGE`.
  - The 9 rules are the 9 guard diagnostics, and nothing else.
- Source of hashes and modes: the Git objects of the base and of `3516875` (`git ls-tree`, `git cat-file blob`). The script `S11-signoff-prep-evidence/build_manifest.py` reads them: `python3 build_manifest.py . 8ca1200… 3516875… <out>`.
- All paths exist on both sides as regular files (`100644`), so no side is null. There are no symlinks, renames or deletions.

## Covered paths

| Path | Rules | Before mode | After mode | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|---|
| `src/smi_ingestion/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `5aa3250a02121ddac9abdd7356a1bcdfc2cb00974837232dbd7f90dd602b984c` | `15dd8ea0b9b86a853c8658c4eddc1695aff93115fabef9828e8ea13ce1f10f80` |
| `src/smi_ingestion/adapters/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `20f0569e0b5d94d3c9bf17895988dd41839b08efa7d47142234971ac47a01c7b` | `bd06dbf6e0b0a2675a0d2038d6437cc1afb1df3c94c4439068c7277f6c7f1bd1` |
| `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `c40229781ce4b1f86f4fd24b7c980e31b25b01884b54ab7e564c720165ce8497` | `0144cf7b7cbd192831d9005210570dee4d0b041d8faf4c4a67bca14c02cb6695` |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `93dad18aeb837c478a13e941f5867791100507c5066043ca65bed3585bfc7781` | `c76a464733a51c6710556566fb1077c4dcfbe7deb67e0b98841e4b41d5f650ea` |
| `src/smi_review/configuration/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `13c19c7dcf051b80260edcd9ff51e69accf35ba253cd6fb6cc6e020fd0460308` | `f3582ddd7bff59fc88b1485933e3e59cdcfab1ece19eb03f50689e37b8643d9a` |
| `src/smi_tasks/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `4be63655c906ec94d893b05ba9e8da1afeacc6a6eb75c1a8f7e20ac3b667a69f` | `f5973f05636fdeb0c27a50e50ab9dc252bc8dc0c87814094ad7eaf9a36e0c17f` |
| `src/smi_tasks/discovery/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `6077351f583f2b8ad03e3df0b0a1cf6a822c9e1e00357c31cbb5f9e676a56641` | `3a348bdffa8630bcd06c10349c77a944a6c0d7f3df0ae006d0ff092a90cc5bcc` |
| `src/smi_tasks/schedules/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `a90a88b28e391b3b956a9fa17b2c6d9b02943dda6da6f11a22be18b64d8be92e` | `20d6759a35dd0a604140529aa9f7adc0fe89feab943360016dc97d728e86719e` |
| `tests/test_runtime_health.py` | TEST_CHANGE | 100644 | 100644 | `1b3e134cea32ca83c1bcf1518a028848d230ccda71cabc1716ae0eab9d6392bf` | `ba74ceebc2e85bf6b71b3e947760950c2ea2294d9dcd33c9d1a122b9801610de` |

## Synthetic verification

- Repository:
  - A fresh `git clone --no-checkout` of the worktree into the session scratchpad.
  - The approval branch and the base were fetched into it, and `3516875` was checked out detached.
  - Its own git-common-dir is `<scratchpad>/s11/synth/.git`, not the real one. I checked this before writing. The `h1-trust/` directory existed in that clone only, and I deleted the clone afterwards.
- Command, run from the worktree root three times: `uv run --locked python tools/check_test_integrity.py --repo <synth> --base 8ca1200f9ac2098316669ce05de2df552e58cfb8 --head 3516875ed6b2e5ff025749e0fa9f4f0cf8f0a112`.
- Results (full output: `S11-signoff-prep-evidence/synthetic-verification.log`):

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | the 9 above |
| 2 | the S11 entry, `revoked: []` | 0 | none |
| 3 | the S11 entry, `revoked: ["S11-signoff-2026-11-30"]` | 1 | the same 9 |

Case 2 output:

```text
{"schema_version": 1, "approvals": [{"approval_commit": "e2879af291b5bbe71180049a2623a219e88ddc13", "manifest_sha256": "fd945d8b96fb3830202d4476fb823e80c2e232f9d419b7efe77bc327f60557cd", "decision_id": "S11-signoff-2026-11-30"}], "revoked": []}
comparison base=8ca1200f9ac2098316669ce05de2df552e58cfb8 head=3516875ed6b2e5ff025749e0fa9f4f0cf8f0a112
exit=0
```

## What the human installs

- Real trust store: `<git-common-dir>/h1-trust/context.json`.
  - `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.
  - The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`.
  - I did not open it.
- The approval commit must be in that repository's object store. The managed worktree shares this git-common-dir, so the local branch `approval/S11-signoff-2026-11-30` is already there.
- Add this object to `approvals`. Keep the existing entries and the `revoked` list as they are:

```json
{"approval_commit": "e2879af291b5bbe71180049a2623a219e88ddc13", "manifest_sha256": "fd945d8b96fb3830202d4476fb823e80c2e232f9d419b7efe77bc327f60557cd", "decision_id": "S11-signoff-2026-11-30"}
```

- To revoke: add `"S11-signoff-2026-11-30"` to `revoked`.
- Before granting, review the manifest and the patch it binds:
  - Manifest: `git show e2879af291b5bbe71180049a2623a219e88ddc13:tools/check_approvals.json`.
  - Patch: `git diff 8ca1200f9ac2098316669ce05de2df552e58cfb8 3516875ed6b2e5ff025749e0fa9f4f0cf8f0a112 -- <the 9 paths>`.

## Next head

This report and its evidence directory are committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `3516875`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`, so the 9 covered files stay identical at the new head and the approval still applies there. `check_record.py` runs after the human installs the approval.
