# H3 sign-off preparation report

## Context

- Ticket: `H3-signoff-prep` (product-owner decision 2026-11-24). H3 closes with known issues H3-R6-C1 and H3-R6-C2 (`reviews/H3-known-issues.md`). They are not fixed. Product code is unchanged.
- Comparison: base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`, head `2a87ad2c07625eff194a05c1cb0fc7646e766325` (integration/pilot-roadmap).
- Procedure: docs/development.md, "Human approval channel". Example followed: `approval/S19-signoff-2026-11-20` (`dd384b1`).
- Lessons applied:
  - IMPLEM-007: the real guard command ran, with no stubs, against a synthetic repository.
  - IMPLEM-010: nothing in the worktree, its branch or the real trust store changed. The approval commit was made with plumbing and a temporary index file.
- I did not open, create or write the real `<git-common-dir>/h1-trust/`. I ran no `check_record.py` and no database test. I approved nothing.

## Approval commit

- Branch: `approval/H3-signoff-2026-11-24` (local only, not pushed).
- Commit: `e827bc537e3e4ba02334238cacc75f26ef84232b`, `approval(H3): request exact protected-path and helper-line sign-off`.
- Parent: `2a87ad2c07625eff194a05c1cb0fc7646e766325`. The commit adds one file only: `tools/check_approvals.json` (201 lines). There is no self-hash cycle: the integration branch does not contain this commit.
- How it was made: `git read-tree 2a87ad2` into a temporary index, `git hash-object -w`, `git update-index --cacheinfo`, `git write-tree`, `git commit-tree -p 2a87ad2`, `git update-ref` (new ref only). The worktree branch stayed `integration/pilot-roadmap`.

## Manifest

- Path: `tools/check_approvals.json` in commit `e827bc537e3e4ba02334238cacc75f26ef84232b`.
- SHA-256 of the blob bytes (lowercase): `302c3e028c53cab580020f6c9f256138669547ecb3099ede051c1c1a8e52f2be`.
- Schema: `schema_version: 1`, one approval with `ticket: "H3"`, `base_sha: "fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6"` and 19 path entries. No wildcards. Each entry has one rule.
- Hashes and modes come from the Git objects of the base and of `2a87ad2` (`git ls-tree`, `git cat-file blob`); the script is `H3-signoff-prep-evidence/build_manifest.py`. An absent side has a null hash and a null mode.
- Coverage is exactly the 19 guard diagnostics at `2a87ad2` against the base: 17 `PROTECTED_CHANGE` and the 2 `TEST_CHANGE` helper lines (`tests/client/http-integration.mjs:10`, `tests/client/task-coverage.mjs:10`). The manifest schema has no line field: a `TEST_CHANGE` entry binds the whole file bytes, so the approval covers only those exact after-bytes, which differ from the base at that one helper line.
- The guard reports no CLAUDE.md symlink, so the manifest has no symlink entry. Every mode is `100644`.

## Covered paths

| Path | Rule | Before mode | After mode | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|---|
| `src/smi_campaigns/interpretation/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `d3614f1b5c5f3eb1f7321e455a0eae553f7940ff6a085066322ac0bdc90d9d60` | `bfaac2c707490a1aa1d254001c30d9eef7e75fb98bf522a41faa353aad7f569b` |
| `src/smi_costs/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `8257a4d4852d57548fb85016c0d76ae4a61548b95bad65be7677443b1dd8e11c` | `d8e9aaab85e1b714c780ac481da64a96ed9e88fbba21cc9e5e3d043efec449c2` |
| `src/smi_ingestion/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `a3d0eb52a528a120c0923f99aa87cd27ff641e3273acd13e0b1d19b1c00b6334` | `9f2b93117d4da23368ec31887fb3b39beac12280da8dc19a355e973fe9fc6da0` |
| `src/smi_knowledge/queries/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `6f5658dcba7e03a2e1c323f0d769eec5e7d06c72b003ed2e3aff52e76310771e` | `38a0af86199047a4165971d24b5000c5863e6077f31656c1496c21c2fd9bdbfc` |
| `src/smi_monitoring/polling/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `202125c6c71cc2d723144c3295c62e32cee4f80907438047235d54ef5132cd2f` | `4b335bca421d66eec177529515be0df5aaf668749dae0643c54a312c4c0d608b` |
| `src/smi_monitoring/recent/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `ee8d10e142aabd3de1c9ed640503fd93e101f45221262917036112d9cd29597c` | `7cd1be64ade923dc5f101216e5cbca10d964b10fc85cdd1d7c2608926e576d5a` |
| `src/smi_monitoring/semantic/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `6bbd543c571b3c07068840210eee3eb8c52ef034b43fea1aca68f5767f03421b` | `0cd73493d4b9c33b3f840e8926421dca3efc2282d3f81bec44b14d8e804ae7ae` |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `ab89b08092e7ae1df88eddbd948b220818da8c30051031c430af59a641b7b5e3` | `d9c7755bc248ae403509c5ba71b39f05a32a03d2c51271bc49095c2e1bf286a6` |
| `src/smi_review/configuration/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `a7bf17820d8617af0fe39ac00bdcdf27c3b3f2dfc6cad0dea8ba421833fa26f5` | `8e4fe365df177f89d960750eb24cd0d8c0752a023b8f03799238d016582ff0f4` |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `35582c72e58bbf7eda83b7f83f70a8c3251dcfc50ddd2a5285c3a6995d693a3f` | `514921f471514cc7dc52bbc0316a245cc7b221dc778683d6cb1781fbc54a8be4` |
| `tests/client/http-integration.mjs` | TEST_CHANGE | 100644 | 100644 | `21c10ac1276cdebafc08a1b3feaec3b31e11af57c8bb092e4e745e61ad336d0b` | `ed7458f835481306e65165068118bb8885c0ced29a47c3ddda7aab4b387eb666` |
| `tests/client/task-coverage.mjs` | TEST_CHANGE | 100644 | 100644 | `5888016d5899db3330d5c6fcd812913332b1155b7f518ebd31a7d086011fcb24` | `c6b3f3f08c63d26a572090c406a28ffb2f34602661d93fcf865b51ed29e5506d` |
| `tools/AGENTS.md` | PROTECTED_CHANGE | 100644 | 100644 | `71e47f38d2dee784a01526ffe23e6e01bc0b79b9d9677fa710d8a763bc6b49c4` | `17429034b606f7312654d81623eb9382555851a1428877437e674b27effd2dd4` |
| `tools/check_docs.py` | PROTECTED_CHANGE | 100644 | 100644 | `0330565f454bcdae2362ae9e359457c8a928c269f4cc88bc96cfc9dee14058a5` | `f69d21891ef97c5fcbdd4bb07da20c5bb42a9e7af99c4f3ccba5c348165a2609` |
| `tools/docs_freshness.py` | PROTECTED_CHANGE | null (absent) | 100644 | null (absent) | `25d0b9f532218ae8cb303e7ac618441e0aa3d65d1cbbae1c9f85ea6f42a8fd94` |
| `tools/docs_freshness_allowlist.toml` | PROTECTED_CHANGE | null (absent) | 100644 | null (absent) | `ba796dfab1fd2d6885728cf0ca336631ad3b35746a25715c2bf88ef3495e3947` |
| `tools/generate_client_registry.py` | PROTECTED_CHANGE | null (absent) | 100644 | null (absent) | `033f4c80e718d5fe4a2aad4d30c98c3c7fcf1718ca47d4149c6bff5d1cd528b4` |
| `tools/h1/git_inputs.py` | PROTECTED_CHANGE | 100644 | 100644 | `fbdbd3693e6a8a5581e91ad678772b7dd8f9d254cc790a9b5d247cb73bef2a0d` | `5dcc3c1d9dce2d34944470d20186ff5ac7be83e768878fb9b0355b976a51edba` |
| `tools/registry_literal_exceptions.toml` | PROTECTED_CHANGE | null (absent) | 100644 | null (absent) | `a51c6e1442619ab16885e7b1ff75c728f2e04468d2b42b53ccc7c48fa1f52b95` |

Four protected files are new in H3 (`tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/generate_client_registry.py`, `tools/registry_literal_exceptions.toml`): their before side is null.

## Synthetic verification

- Repository: a fresh `git clone --no-checkout` of the worktree into the session scratchpad, with the approval branch fetched and `2a87ad2` checked out detached. Its own git-common-dir is `<scratchpad>/synth/.git`, not the real one. The `h1-trust/` directory written there is in that clone only.
- Command (from the worktree root, three times): `uv run --locked python tools/check_test_integrity.py --repo <synth> --base fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 --head 2a87ad2c07625eff194a05c1cb0fc7646e766325`.
- Results (full output: `H3-signoff-prep-evidence/synthetic-verification.log`):

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | the 19 (17 `PROTECTED_CHANGE`, 2 `TEST_CHANGE`) |
| 2 | the H3 entry, `revoked: []` | 0 | none |
| 3 | the H3 entry, `revoked: ["H3-signoff-2026-11-24"]` | 1 | the same 19 |

Case 2 output:

```text
comparison base=fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 head=2a87ad2c07625eff194a05c1cb0fc7646e766325
exit=0
```

## What the human installs

- Real trust store: `<git-common-dir>/h1-trust/context.json`, where `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. I did not open it.
- The approval commit must be in that repository's object store. The managed worktree shares this git-common-dir, so the local branch `approval/H3-signoff-2026-11-24` is already there.
- Add this object to `approvals`. Keep the existing H1, H2 and S19 entries and the `revoked` list as they are:

```json
{"approval_commit": "e827bc537e3e4ba02334238cacc75f26ef84232b", "manifest_sha256": "302c3e028c53cab580020f6c9f256138669547ecb3099ede051c1c1a8e52f2be", "decision_id": "H3-signoff-2026-11-24"}
```

- To revoke: add `"H3-signoff-2026-11-24"` to `revoked`.
- Before granting, review the manifest (`git show e827bc537e3e4ba02334238cacc75f26ef84232b:tools/check_approvals.json`) and the patch it binds (`git diff fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 2a87ad2c07625eff194a05c1cb0fc7646e766325 -- <the 19 paths>`).

## Next head

This report is committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `2a87ad2`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`, so the 19 product files and the approval stay identical at the new head. `check_record.py` runs after the human installs the approval.
