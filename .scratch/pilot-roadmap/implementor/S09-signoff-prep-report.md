# S09 sign-off preparation report

## Context

- Ticket: `S09-signoff-prep`. The S09 review loop ended with known issues (`reviews/S09-known-issues.md`). They are not fixed, and product code is unchanged.
- Comparison: base `1c48eadbc34189cbf865c9ba261a7db10a37949e`, head `1af7ed16ffb4cfa5e6990d3069ebdb3ad6e04dd9` (`integration/pilot-roadmap`).
  - The code head is `7dae98c0d2cccfa2a21d99a88fda6b430d6b7df0`.
  - `git diff --name-only 7dae98c 1af7ed1` lists only paths under `.scratch/pilot-roadmap/`, so the product files are identical.
- Procedure: docs/development.md, "Human approval channel". Example followed: `approval/H3-signoff-2026-11-24` (`e827bc5`).
- Lessons applied:
  - IMPLEM-007: the real guard command ran three times with no stubs, against a synthetic clone.
  - IMPLEM-010: the worktree, its branch and the real trust store did not change. The approval commit was made with plumbing and a temporary index file.
- What I did not do:
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`.
  - I ran no `check_record.py` and no database test.
  - I approved nothing.

## Guard at the current head

`uv run --locked python tools/check_test_integrity.py --base 1c48ead… --head 1af7ed1…` gave exit 1 with exactly 8 `PROTECTED_CHANGE` diagnostics and no `TEST_CHANGE` or other line:

- `src/smi_ingestion/AGENTS.md`
- `src/smi_monitoring/alerts/AGENTS.md`
- `src/smi_monitoring/polling/AGENTS.md`
- `src/smi_review/configuration/AGENTS.md`
- `src/smi_runtime/AGENTS.md`
- `src/smi_runtime/CLAUDE.md`
- `src/smi_tasks/AGENTS.md`
- `src/smi_tasks/schedules/AGENTS.md`

## Approval commit

- Branch: `approval/S09-signoff-2026-11-25` (local only, not pushed).
- Commit: `f9529a265729eb0a6ea611fe0aedd683c777341b`, `approval(S09): request exact protected-path sign-off`.
- Parent: `1af7ed16ffb4cfa5e6990d3069ebdb3ad6e04dd9`.
  - The commit adds one file only: `tools/check_approvals.json` (91 lines). The file is absent at the parent.
  - There is no self-hash cycle, because the integration branch does not contain this commit.
- How it was made:
  1. `git read-tree 1af7ed1` into a temporary index file.
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p 1af7ed1`.
  6. `git update-ref` (new ref only).

  The worktree branch stayed `integration/pilot-roadmap`.

## Manifest

- Path: `tools/check_approvals.json` in commit `f9529a265729eb0a6ea611fe0aedd683c777341b`.
- SHA-256 of the blob bytes (lowercase): `c6102458c25019b95af0fa9fdfc5e1ed2f6f6bcb8978938d3a1514ca89d0948f`.
- Schema: `schema_version: 1`, with one approval: `ticket: "S09"`, `base_sha: "1c48eadbc34189cbf865c9ba261a7db10a37949e"` and 8 path entries. There are no wildcards, and each entry has the one rule `PROTECTED_CHANGE`.
- Source of hashes and modes: the Git objects of the base and of `1af7ed1` (`git ls-tree`, `git cat-file blob`), read by the script `S09-signoff-prep-evidence/build_manifest.py`. An absent side has a null hash and a null mode.
- Coverage is exactly the 8 guard diagnostics above.
- The CLAUDE.md symlink:
  - It is covered by its Git mode `120000` and the SHA-256 of its blob bytes.
  - The blob holds the link target `AGENTS.md` (9 bytes, no newline), and `sha256("AGENTS.md")` is `a54ff182…a478f9`.
  - The guard hashes the same bytes for a working-tree link (`os.readlink`, `tools/h1/git_inputs.py`).
- `src/smi_runtime/AGENTS.md` and `src/smi_runtime/CLAUDE.md` are new in S09, so their before side is null.

## Covered paths

| Path | Rule | Before mode | After mode | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|---|
| `src/smi_ingestion/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `9f2b93117d4da23368ec31887fb3b39beac12280da8dc19a355e973fe9fc6da0` | `5aa3250a02121ddac9abdd7356a1bcdfc2cb00974837232dbd7f90dd602b984c` |
| `src/smi_monitoring/alerts/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `43f2ac3a5b01aae63fa6c807f0b5b64c37c13d6371008de49a2c5593818a12cc` | `9564916cae8a8671156707cd0b1ee5477a5f68a2364974de51059a90d51c55ea` |
| `src/smi_monitoring/polling/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `4b335bca421d66eec177529515be0df5aaf668749dae0643c54a312c4c0d608b` | `b08a7d01204a6d21bde7208d2c69aebdaad44b4dcd17223e42f2d5f6f824e3b2` |
| `src/smi_review/configuration/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `8e4fe365df177f89d960750eb24cd0d8c0752a023b8f03799238d016582ff0f4` | `13c19c7dcf051b80260edcd9ff51e69accf35ba253cd6fb6cc6e020fd0460308` |
| `src/smi_runtime/AGENTS.md` | PROTECTED_CHANGE | null (absent) | 100644 | null (absent) | `77dd5a668673f3708b05580ccad0f4b16b41624c36b8f5807211acd57683fb48` |
| `src/smi_runtime/CLAUDE.md` | PROTECTED_CHANGE | null (absent) | 120000 | null (absent) | `a54ff182c7e8acf56acfd6e4b9c3ff41e2c41a31c9b211b2deb9df75d9a478f9` |
| `src/smi_tasks/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `2dfdc69f378b51609480cd8b6e1b11a37541ed416b7ff5afdbf2066bdcfaff1a` | `4be63655c906ec94d893b05ba9e8da1afeacc6a6eb75c1a8f7e20ac3b667a69f` |
| `src/smi_tasks/schedules/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `e013898bd8e1523c87d0432830690c0608e26624288687d540c6badf42c71bf8` | `a90a88b28e391b3b956a9fa17b2c6d9b02943dda6da6f11a22be18b64d8be92e` |

## Synthetic verification

- Repository:
  - A fresh `git clone --no-checkout` of the worktree into the session scratchpad.
  - The approval branch was fetched into it, and `1af7ed1` was checked out detached.
  - Its own git-common-dir is `<scratchpad>/s09/synth/.git`, not the real one. The `h1-trust/` directory written there existed in that clone only, and the clone was deleted afterwards.
- Command, run from the worktree root three times: `uv run --locked python tools/check_test_integrity.py --repo <synth> --base 1c48eadbc34189cbf865c9ba261a7db10a37949e --head 1af7ed16ffb4cfa5e6990d3069ebdb3ad6e04dd9`.
- Results (full output: `S09-signoff-prep-evidence/synthetic-verification.log`):

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | the 8 `PROTECTED_CHANGE` |
| 2 | the S09 entry, `revoked: []` | 0 | none |
| 3 | the S09 entry, `revoked: ["S09-signoff-2026-11-25"]` | 1 | the same 8 |

Case 2 output:

```text
{"schema_version": 1, "approvals": [{"approval_commit": "f9529a265729eb0a6ea611fe0aedd683c777341b", "manifest_sha256": "c6102458c25019b95af0fa9fdfc5e1ed2f6f6bcb8978938d3a1514ca89d0948f", "decision_id": "S09-signoff-2026-11-25"}], "revoked": []}
comparison base=1c48eadbc34189cbf865c9ba261a7db10a37949e head=1af7ed16ffb4cfa5e6990d3069ebdb3ad6e04dd9
exit=0
```

## What the human installs

- Real trust store: `<git-common-dir>/h1-trust/context.json`.
  - `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.
  - The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`.
  - I did not open it.
- The approval commit must be in that repository's object store. The managed worktree shares this git-common-dir, so the local branch `approval/S09-signoff-2026-11-25` is already there.
- Add this object to `approvals`. Keep the existing H1, H2, S19 and H3 entries and the `revoked` list as they are:

```json
{"approval_commit": "f9529a265729eb0a6ea611fe0aedd683c777341b", "manifest_sha256": "c6102458c25019b95af0fa9fdfc5e1ed2f6f6bcb8978938d3a1514ca89d0948f", "decision_id": "S09-signoff-2026-11-25"}
```

- To revoke: add `"S09-signoff-2026-11-25"` to `revoked`.
- Before granting, review the manifest and the patch it binds:
  - Manifest: `git show f9529a265729eb0a6ea611fe0aedd683c777341b:tools/check_approvals.json`.
  - Patch: `git diff 1c48eadbc34189cbf865c9ba261a7db10a37949e 1af7ed16ffb4cfa5e6990d3069ebdb3ad6e04dd9 -- <the 8 paths>`.

## Next head

This report is committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `1af7ed1`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`, so the 8 protected files and the approval stay identical at the new head. `check_record.py` runs after the human installs the approval.
