# H5 sign-off preparation report

## Context

- **Ticket:** `H5-signoff-prep`. The review loop ended after round 2 with known issues (`reviews/H5-known-issues.md`), and none is fixed here. Product code is unchanged.
- **Comparison:** base `4a8935e760c37ac2005bd8591c96e0d0d074f918`, head `b2ee15fa36118522d5c3d3b5f7302808c740a9ef` (integration/pilot-roadmap).
  - The code head is `a22ed9e8db384429b816a57be612ac9196314618`.
  - `git diff --name-only a22ed9e HEAD -- . ':!.scratch'` is empty, so the product files are identical.
- **Procedure:** docs/development.md, "Human approval channel". Example followed: `approval/S09-signoff-2026-11-25`.
- **Lessons applied:**
  - IMPLEM-007: the real guard command ran, against a synthetic clone.
  - IMPLEM-010: the worktree, its branch and the real trust store did not change; the commit was made with plumbing and a temporary index.
- **Not done:** I did not open, create or write the real `<git-common-dir>/h1-trust/`. I ran no `check_record.py` and no database test. I approved nothing.

## Guard at the head (`H5-signoff-prep-evidence/guard-head.log`)

Exit 1 with 19 diagnostics on 12 paths:
- **7 PROTECTED_CHANGE:**
  - `.github/workflows/checks.yml`
  - `pyproject.toml`
  - `src/smi_runtime/AGENTS.md`
  - `tools/AGENTS.md`
  - `tools/check.py`
  - `tools/h1/AGENTS.md`
  - `tools/h1/evidence.py`
- **12 test lines on 5 existing test files:** listed in the test-edit table below.

No CLAUDE.md symlink is reported, so the manifest has no symlink entry.

## Approval commit

- **Branch:** `approval/H5-signoff-2026-11-25` (local only, not pushed).
- **Commit:** `84a4da28a43b8ffa87dd0a10cd493b322d6dccba`, `approval(H5): request exact protected-path and test-line sign-off`.
- **Parent:** `b2ee15fa36118522d5c3d3b5f7302808c740a9ef`. The commit adds one file only, `tools/check_approvals.json`. There is no self-hash cycle: the integration branch does not contain this commit.
- **How it was made:**
  1. `git read-tree` of the head into a temporary index file.
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo`.
  4. `git write-tree`.
  5. `git commit-tree -p <head>`.
  6. `git update-ref` (new ref only).

  The worktree branch stayed `integration/pilot-roadmap`.

## Manifest

- **Path:** `tools/check_approvals.json` in commit `84a4da28a43b8ffa87dd0a10cd493b322d6dccba`.
- **SHA-256 of the blob bytes (lowercase):** `03b063a8485b760de4af2fde910fbda6f92056b9a97d1c0ed6d05fcceb92c534`.
- **Schema:** `schema_version: 1`, with one approval: `ticket: "H5"`, `base_sha: "4a8935e760c37ac2005bd8591c96e0d0d074f918"` and 12 path entries. There are no wildcards.
- **Rules:** each entry lists exactly the rules the guard reports for that path. The script is `H5-signoff-prep-evidence/build_manifest.py`, which parses the guard log.
- **Hashes and modes:** from the Git objects of the base and the head (`git ls-tree`, `git cat-file blob`).
- **Test-line edits:** the manifest schema has no line field. A `TEST_CHANGE` or `ASSERTION_CHANGE` entry binds the whole file's bytes. So the approval covers only those exact after-bytes, which differ from the base only at the approved lines below.

### Covered paths

| Path | Rules | Before mode | After mode | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|---|
| `.github/workflows/checks.yml` | PROTECTED_CHANGE | 100644 | 100644 | `1e0387725078b4d7204a5ff22bc9e179a4a0898fa27255629c03be3a2e46d5e1` | `348f2390179e437320bd9014f8b5dcdd637dbf44da6fa321f770f360376c53a1` |
| `pyproject.toml` | PROTECTED_CHANGE | 100644 | 100644 | `172c771577f138f4471a55e57331b742e7cc804c91bdcaae146ae57400cea82d` | `5961fb555b7e384d72d7f12631d2dda0ccabee18caec6cd2102171dccae09df1` |
| `src/smi_runtime/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `77dd5a668673f3708b05580ccad0f4b16b41624c36b8f5807211acd57683fb48` | `08b8e64475c7fbaebf70de811aa6e5c662cb2dd1b45e2f42304c2d4521360e35` |
| `tests/h1_support.py` | TEST_CHANGE | 100644 | 100644 | `02b325a1f4efe4f143410c92d6d2d452758169fe28d297e434a39b24483a0b88` | `2426e50417871602032af21e85c4f49e4e346e8db0d395156def992458f3eafa` |
| `tests/test_h1_integration.py` | ASSERTION_CHANGE, TEST_CHANGE | 100644 | 100644 | `16e6ff3d03eab1f0bb70e02524952693310b13e15b315b471a45eca509180966` | `4cf85d5a039749ac220cf0e6927d65d67118e448a097715a8acc3ed6ebff7fde` |
| `tests/test_h1_round6.py` | TEST_CHANGE | 100644 | 100644 | `3f38144da674b2a70445f7a0e028fa4b54a98bca901e15191001fad15203081a` | `9fd742435b13c76ab38c06a01bc745173c21d8f06990c42e3e07a480ffdd4d20` |
| `tests/test_h3_docs_freshness.py` | ASSERTION_CHANGE, TEST_CHANGE | 100644 | 100644 | `b1a1c27c121b4d0b6c128eb6fc695aa9020f0f707fc91f55b0add264c1fda546` | `e2bff546f1cdf6c3f4a376ae65865459624d73b302b4fa3f070b01a9cae4bfb9` |
| `tests/test_h3_registries.py` | ASSERTION_CHANGE, TEST_CHANGE | 100644 | 100644 | `8f87dd0afaa7b5366b3c633b1842fc351414a97c44bc7c8ebac9ad43e2e074e4` | `6aa099a20b4769e4ec1a992928cd9897a25f0227465aa66f2e7347337caae257` |
| `tools/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `17429034b606f7312654d81623eb9382555851a1428877437e674b27effd2dd4` | `2eaede7c5d6e5124ec5a28e4e04ab56f139e8750a7c72a95ee8b13312c5b3504` |
| `tools/check.py` | PROTECTED_CHANGE | 100644 | 100644 | `ddf045b6ab319df8ce5c4a8172ff7644a69fee530f02afee02e6292f5e283234` | `5a1796c57f25fcae84f3748fb4eaf1bfcf7c8fe7ef2ecd8e419a2706586c2bab` |
| `tools/h1/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `0fe3c088204257c6658035624bb72387ed56a547769c4e29151c5b4749acf894` | `70e72d14ebad6ddb01ddceb993b14819d1f31dfe8293019c4251fb1e7a5de0db` |
| `tools/h1/evidence.py` | PROTECTED_CHANGE | 100644 | 100644 | `b4f09001137df6f782df5b7892a82b45f36e3b38d7b179c400e2a7d18f2fa948` | `6c6df7f974b2212d5bfc9cd77393f57896eec9b36e322facd7fd50ed49379ece` |

Rules by count: 7 paths PROTECTED_CHANGE; 2 paths TEST_CHANGE only; 3 paths ASSERTION_CHANGE and TEST_CHANGE.

### Test edits (existing tests; approved lines)

| File | Guard lines | Edit | Reason and decision |
|---|---|---|---|
| `tests/h1_support.py` | 87 (TEST_CHANGE; the edit is line 94) | `child_script` emits the 10-stage tuple | AC11; H5-B6 |
| `tests/test_h1_integration.py` | 9 (TEST_CHANGE), 19 and 22 (ASSERTION_CHANGE); also line 23 | the static and full stage lists become the AC11 lists; the pytest command is selected by the stage name `python` | AC11; H5-Q7, H5-G-Q1 |
| `tests/test_h1_round6.py` | 237 (TEST_CHANGE; the edit is line 247) | the fake check's stage loop emits the 10-stage tuple | AC11; H5-B6 |
| `tests/test_h3_docs_freshness.py` | 1160 (TEST_CHANGE), 1164 and 1174 (ASSERTION_CHANGE) | `STAGES` becomes the 10-stage tuple; `seen` gains the `types` and `imports` entries | AC11; H5-G-Q1 |
| `tests/test_h3_docs_freshness.py` | 1468 (TEST_CHANGE), 1478 (ASSERTION_CHANGE) | the C5 doubling test counts `_base_infos` visits instead of CPU time (lines 1468–1478) | AC3; H5-Q8 |
| `tests/test_h3_registries.py` | 1036 (TEST_CHANGE), 1046 (ASSERTION_CHANGE) | the template-depth test counts the reader's worker-thread steps minus a depth-0 read, checks the reply and requires a positive count (lines 1036–1051) | AC3; H5-Q8; R1-C3 |

The guard reports a changed test at its definition line, and an assertion at its line.

## Synthetic verification (`H5-signoff-prep-evidence/synthetic-verification.log`)

- **Repository:** a fresh `git clone --no-checkout` of the worktree into the session scratchpad, with the approval branch fetched and the head checked out detached.
  - Its git-common-dir is `<scratchpad>/h5sign/synth/.git`. The command checked that this path is inside the scratchpad before writing.
  - The `h1-trust/` written there existed in that clone only, and the clone was deleted.
- **Command:** `uv run --locked python tools/check_test_integrity.py --repo <synth> --base 4a8935e760c37ac2005bd8591c96e0d0d074f918 --head b2ee15fa36118522d5c3d3b5f7302808c740a9ef`.

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | the 19 |
| 2 | the H5 entry, `revoked: []` | 0 | none |
| 3 | the H5 entry, `revoked: ["H5-signoff-2026-11-25"]` | 1 | the same 19 |

## What the human installs

- **Real trust store:** `<git-common-dir>/h1-trust/context.json`, where `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. I did not open it.
- **Approval commit:** the managed worktree shares this git-common-dir, so the local branch `approval/H5-signoff-2026-11-25` is already in its object store.
- **The entry:** add this object to `approvals`. Keep the existing H1, H2, S19, H3 and S09 entries and the `revoked` list as they are:

```json
{"approval_commit": "84a4da28a43b8ffa87dd0a10cd493b322d6dccba", "manifest_sha256": "03b063a8485b760de4af2fde910fbda6f92056b9a97d1c0ed6d05fcceb92c534", "decision_id": "H5-signoff-2026-11-25"}
```

- **To revoke:** add `"H5-signoff-2026-11-25"` to `revoked`.
- **Before granting, review:**
  - the manifest: `git show 84a4da28a43b8ffa87dd0a10cd493b322d6dccba:tools/check_approvals.json`;
  - the patch it binds: `git diff 4a8935e760c37ac2005bd8591c96e0d0d074f918 b2ee15fa36118522d5c3d3b5f7302808c740a9ef -- <the 12 paths>`.

## Next head

This report is committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `b2ee15f`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`, so the 12 covered files and the approval stay identical at the new head. `check_record.py` runs after the human installs the approval. Known limit: the `test_h1_round6` ready-file race can fail that recorder run once; the recorder rerun rule applies.
