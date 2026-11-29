# H4 sign-off preparation report

Goal: prepare the exact human approval request for the two protected files that H4 adds, and show that the request is correct without granting it.

Result: the approval request is ready on its own branch and is not installed. Against a synthetic trust context, the guard exits 1 without the approval, 0 with it and 1 after revocation. Product code, tests and docs are unchanged; the product files at the head are identical to the code head `389a9fa`. Nothing is pushed.

Lessons applied:
- **IMPLEM-007:** the real guard command ran with no stubs, once at the head and three times against a synthetic clone.
- **IMPLEM-010:** each guard case ran read-only against the clone, and the real trust store was not opened, created or written.

## Inputs

- **Ticket base:** `829634ddf9f133b77cea809ab2fc6b8ea54e8172`.
- **Integration head at request time:** `6605892f4a5dafd0ebd057025a272e8bc85bccbc`. The commits after the code head `389a9fa2d4a23346611ec6a91d71a5c410ad4720` change only `.scratch`, and `git diff --stat 389a9fa HEAD -- . ':!.scratch'` is empty.
- **Guard at that head:** `uv run --locked python tools/check_test_integrity.py --base 829634ddf9f133b77cea809ab2fc6b8ea54e8172 --head 6605892f4a5dafd0ebd057025a272e8bc85bccbc` printed exactly these lines and exited 1:

```
comparison base=829634ddf9f133b77cea809ab2fc6b8ea54e8172 head=6605892f4a5dafd0ebd057025a272e8bc85bccbc
"tests/edge_cases/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
"tests/edge_cases/CLAUDE.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
```

There are no other diagnostics. The covered set is 2 paths, each with 1 rule: 2 × PROTECTED_CHANGE.

## Approval commit and manifest

- **Branch:** `approval/H4-signoff-2026-11-29`, local only.
- **Approval commit:** `e073fc2eb012b54f7cadabf9a4d740f5d09b44d2`. Its parent is `6605892f4a5dafd0ebd057025a272e8bc85bccbc`, so there is no self-hash cycle.
  - It adds only `tools/check_approvals.json` (`git diff --name-status 6605892 e073fc2`: `A tools/check_approvals.json`).
  - I made it with plumbing in a temporary index file: `read-tree`, `hash-object -w`, `update-index --cacheinfo`, `write-tree`, `commit-tree -p` and `update-ref` with an empty old value. The worktree branch stayed `integration/pilot-roadmap`, and no worktree was added.
- **Manifest:** `tools/check_approvals.json` in that commit.
- **Manifest SHA-256 (lowercase):** `2a96a33fe4e739c10b3c440647e022a0159d5310887d2c663137e0ef3e2729ec`, checked again with `git show e073fc2:tools/check_approvals.json | shasum -a 256`.
- **Builder:** `H4-signoff-prep-evidence/build_manifest.py`, the S10 builder with the H4 cover set. It takes each hash and mode from the Git objects of the base and the head (`ls-tree`, `cat-file blob`), with no wildcards.

| Path | before_sha256 | before_mode | after_sha256 | after_mode | rules |
| --- | --- | --- | --- | --- | --- |
| `tests/edge_cases/AGENTS.md` | null (absent at base) | null | `58e7f28326ced92a721ce37d945d7b71f53d6c8bd3623667342b0bbb3eeb0650` | `100644` | `PROTECTED_CHANGE` |
| `tests/edge_cases/CLAUDE.md` | null (absent at base) | null | `a54ff182c7e8acf56acfd6e4b9c3ff41e2c41a31c9b211b2deb9df75d9a478f9` | `120000` | `PROTECTED_CHANGE` |

- **Independent checks:**
  - The `CLAUDE.md` symlink blob is the 9 bytes `AGENTS.md`, and `printf 'AGENTS.md' | shasum -a 256` gives `a54ff182…a478f9`. Git mode `120000` is the symlink mode.
  - The `AGENTS.md` blob at the head hashes to `58e7f283…eb0650`.
  - The blob IDs at the head equal those at the code head 389a9fa: `48bf877d…` and `47dc3e3d…`.

## Synthetic verification

- **Method:**
  - A fresh `git clone --no-checkout` of the worktree went into the session scratchpad. It contains the head and the approval commit.
  - Its git-common-dir is `<scratchpad>/h4sign/synth/.git`. I checked this before any write.
  - The guard ran each time as `uv run --locked python tools/check_test_integrity.py --repo <clone> --base 829634d… --head 6605892…`.
  - The `h1-trust/` directory existed only in that clone. I deleted the clone afterwards.
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`.
- **Results.** The full output is `H4-signoff-prep-evidence/synthetic-verification.log`.

| Case | Synthetic context | Exit | Diagnostics |
| --- | --- | --- | --- |
| 1 | absent | 1 | PROTECTED_CHANGE for both paths |
| 2 | H4 approval, `revoked: []` | 0 | none |
| 3 | H4 approval, `revoked: ["H4-signoff-2026-11-29"]` | 1 | PROTECTED_CHANGE for both paths |

## Installation by the human (not done by me)

- **Real trust store:** `<git-common-dir>/h1-trust/context.json`.
  - `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.
  - The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`.
- **Approval commit location:** it must be in that repository's object store. The managed worktree shares this git-common-dir, so the local branch `approval/H4-signoff-2026-11-29` is already there.
- **Object to add:** add this object to the `approvals` array. Keep the existing entries and the `revoked` list unchanged.

```json
{"approval_commit": "e073fc2eb012b54f7cadabf9a4d740f5d09b44d2", "manifest_sha256": "2a96a33fe4e739c10b3c440647e022a0159d5310887d2c663137e0ef3e2729ec", "decision_id": "H4-signoff-2026-11-29"}
```

- **Scope:** the approval binds to the base, the two exact paths, their bytes and modes, and the rule PROTECTED_CHANGE. It does not bind to the integration head. A later `.scratch`-only commit, such as this report, leaves it valid. Any byte change to either file needs a new approval.
