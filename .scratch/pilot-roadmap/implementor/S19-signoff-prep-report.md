# S19 sign-off preparation

This task prepares the exact immutable approval request for the three protected S19 module instruction files. It follows the product owner's decision of 2026-11-20 to close S19 with the known issues in `reviews/S19-known-issues.md`. It fixes no review finding and changes no product bytes. No human approval is installed by this preparation.

## Immutable request

| Item | Value |
|---|---|
| Candidate integration snapshot | `e744275b10b15f8e88256db9c4b8b4dbd9feeda4` |
| Exact comparison base | `b1f744d27dc1ad14905acaeede913fd83a0e022c` |
| Approval commit | `dd384b1a80f024a563dd90926081c09087a59ba6` (parent `e744275`) |
| Independent local branch | `approval/S19-signoff-2026-11-20` (not pushed) |
| Manifest path | `tools/check_approvals.json` in the approval commit |
| Lowercase manifest SHA-256 | `21342a28d4cdca981ab51dad069c8735f1be4e3138baeaf51302e823c3db89a0` |
| Manifest Git blob | `0c912bfc77e8a53a5338393452e42f7c340097ed` |
| Review copy | `.scratch/pilot-roadmap/implementor/S19-signoff-prep-manifest.json` (byte-identical to the committed blob) |

The candidate is the report commit after the final code head `f36f1923520f60842af14b837571980e9a76bc1e`. `git diff --name-only f36f192 e744275` lists only two files:

- `.scratch/pilot-roadmap/implementor/S19-r3-report.md`
- `.scratch/pilot-roadmap/reviews/S19-r3-summary.md`

The product files are therefore identical.

The manifest uses strict schema_version 1 with one approval entry: ticket `S19` and the full base above. It covers exactly the three paths and rules that the guard reports at the candidate against that base. The hashes and modes come from the Git tree and blob objects of the base and the candidate. No wildcards are used.

| Path | Before SHA-256 | After SHA-256 | Before mode | After mode | Rules |
| --- | --- | --- | --- | --- | --- |
| src/smi_monitoring/alerts/AGENTS.md | 081d43da443197fdd3b8e2467d82564332b26ff7f05e727a794b73705d57f605 | 43f2ac3a5b01aae63fa6c807f0b5b64c37c13d6371008de49a2c5593818a12cc | 100644 | 100644 | PROTECTED_CHANGE |
| src/smi_monitoring/recent/AGENTS.md | 57ee3b9ab4105b7db1f5d5cf6eaccd43bfa03b6d07f9541222f68f13069d708b | ee8d10e142aabd3de1c9ed640503fd93e101f45221262917036112d9cd29597c | 100644 | 100644 | PROTECTED_CHANGE |
| src/smi_monitoring/semantic/AGENTS.md | 71bca212d4227556e316f6d1c5b22a0e74b3fc1ec4c9ce2d4b69243b0f60f38f | 6bbd543c571b3c07068840210eee3eb8c52ef034b43fea1aca68f5767f03421b | 100644 | 100644 | PROTECTED_CHANGE |

The three `CLAUDE.md` files are unchanged symlinks between the base and the candidate: `git diff --name-only b1f744d e744275` lists no CLAUDE.md. The guard does not report them, so they are not in the manifest.

The approval commit differs from the candidate only by `tools/check_approvals.json`, and that path stays absent on the integration branch. This is the documented independent-branch procedure, with no self-hash cycle. The approval commit is a request container, not the execution target.

I created the branch with temporary-index, `commit-tree` and `update-ref` plumbing against the shared repository. I did not switch the worktree branch and created no extra worktree. Nothing is pushed.

To inspect the request:

```bash
git show dd384b1a80f024a563dd90926081c09087a59ba6:tools/check_approvals.json
git diff e744275b10b15f8e88256db9c4b8b4dbd9feeda4 dd384b1a80f024a563dd90926081c09087a59ba6
```

## Synthetic verification only

The builder `.scratch/pilot-roadmap/implementor/S19-signoff-prep-build.py` is adapted from the H2 builder. It ran as `uv run --locked python .scratch/pilot-roadmap/implementor/S19-signoff-prep-build.py` from the worktree root, with no database.

- **Disposable clone.** It makes a no-checkout clone with independent Git objects and no object alternates.
- **Guard calls.** Every guard invocation uses that clone's `--repo`, the full base and an explicit head.
- **Synthetic context.** The clone's synthetic context keeps the H1 and H2 sign-off references, which I took from their approval branches.
- **S19 decision.** The S19 reference is added and then revoked.
- **Real trust store.** The real `<git-common-dir>/h1-trust/` was not opened, enumerated, created or written.

| Synthetic case | Exit | Result |
| --- | --- | --- |
| Without S19 approval (H1 and H2 references kept) | 1 | Exactly PROTECTED_CHANGE on the three module instruction paths. |
| With the exact S19 manifest reference | 0 | No violations. |
| Approval-branch head as execution target | 1 | Only `tools/check_approvals.json` PROTECTED_CHANGE. |
| S19 decision revoked (H1 and H2 kept) | 1 | Exactly the original three protected diagnostics. |

Synthetic prior references used:

| decision_id | approval_commit | manifest_sha256 |
|---|---|---|
| H1-signoff-2026-11-17 | `2bd342fe7a9bc2b6914aa2a84938091825d84bcd` | `94cb1306…3b83a` |
| H2-signoff-2026-11-18 | `1a904edae9525caf15d2fc1494eced57fab1b0f7` | `fbea833b…be44a` |

The complete commands and output are in `.scratch/pilot-roadmap/implementor/S19-signoff-prep-synthetic.log`. The structured cases, identifiers and path data are in `.scratch/pilot-roadmap/implementor/S19-signoff-prep-evidence.json`. The synthetic common directory was `/private/var/folders/k1/6clt98bn44v86twdnxh8cx180000gn/T/s19-signoff-prep-1730rw2m/repo/.git`. The clone and its context were removed at the end.

Actual guard output from the synthetic run:

```text
[without-S19-approval-H1-H2-retained]
comparison base=b1f744d27dc1ad14905acaeede913fd83a0e022c head=e744275b10b15f8e88256db9c4b8b4dbd9feeda4
"src/smi_monitoring/alerts/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
"src/smi_monitoring/recent/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
"src/smi_monitoring/semantic/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
command_exit=1

[with-S19-approval]
comparison base=b1f744d27dc1ad14905acaeede913fd83a0e022c head=e744275b10b15f8e88256db9c4b8b4dbd9feeda4
command_exit=0

[approval-branch-is-not-execution-target]
comparison base=b1f744d27dc1ad14905acaeede913fd83a0e022c head=dd384b1a80f024a563dd90926081c09087a59ba6
"tools/check_approvals.json":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
command_exit=1

[S19-revoked-H1-H2-preserved]
comparison base=b1f744d27dc1ad14905acaeede913fd83a0e022c head=e744275b10b15f8e88256db9c4b8b4dbd9feeda4
"src/smi_monitoring/alerts/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
"src/smi_monitoring/recent/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
"src/smi_monitoring/semantic/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
command_exit=1
```

This task ran no database test, `check_record.py`, live provider call or real trust-store access. The S19 known issues are neither fixed nor suppressed. Human installation and the recorded full check that follows it remain separate steps. W02 stays open.

## Human installation reference

Absolute Git common directory: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.

Only the human installs the reviewed reference in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. Add this exact JSON object to `approvals`. Keep the existing H1 and H2 entries, `schema_version: 1` and the `revoked` array:

```json
{
  "approval_commit": "dd384b1a80f024a563dd90926081c09087a59ba6",
  "manifest_sha256": "21342a28d4cdca981ab51dad069c8735f1be4e3138baeaf51302e823c3db89a0",
  "decision_id": "S19-signoff-2026-11-20"
}
```

To revoke it later, the human adds `"S19-signoff-2026-11-20"` to `revoked`. After installation, the coordinator runs the product recorder (`check_record.py --base b1f744d27dc1ad14905acaeede913fd83a0e022c`) from the writer checkout.
