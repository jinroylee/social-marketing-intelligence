# H2 sign-off preparation

Prepare the exact immutable request for the two protected H2 module instruction files. This task fixes no review finding and changes no product bytes; the known issues remain in reviews/H2-known-issues.md. No human approval is installed by this preparation.

## Immutable request

- Candidate integration snapshot: d8c1083d968a627edba362494613468e9c52773c.
- Exact comparison base: b662c7a346cda5e62b6013fac5a0904d6905162c.
- Approval commit: 1a904edae9525caf15d2fc1494eced57fab1b0f7.
- Independent local branch: approval/H2-signoff-2026-11-18.
- Manifest path: tools/check_approvals.json in that approval commit.
- Lowercase manifest SHA-256: fbea833b1cc408952291bffa0f94f21c6c6fefa57219020ab0ac44880cdbe44a.
- Manifest Git blob: da0ce6b01fa4975b8f0a65278eb6450f5882b60a.
- Review copy: .scratch/pilot-roadmap/implementor/H2-signoff-prep-manifest.json, byte-identical to the committed Git blob.

The manifest uses strict schema_version 1 with one approval entry, ticket H2 and the full base above. It covers exactly the two paths/rules reported by the guard at the candidate against that base. Hashes and modes come from Git tree/blob objects, with null absent sides and no wildcards.

| Path | Before SHA-256 | After SHA-256 | Before mode | After mode | Rules |
| --- | --- | --- | --- | --- | --- |
| tools/role_worktrees/AGENTS.md | null | 7636b265ac5764f649bf5febfcad6df39e41bb0574a842900016caf8834ecaee | null | 100644 | PROTECTED_CHANGE |
| tools/role_worktrees/CLAUDE.md | null | a54ff182c7e8acf56acfd6e4b9c3ff41e2c41a31c9b211b2deb9df75d9a478f9 | null | 120000 | PROTECTED_CHANGE |

CLAUDE.md is a Git symlink with mode 120000. Its hash covers its committed link-target blob bytes, not the contents of AGENTS.md. No symlink is dereferenced to construct manifest hashes.

The documented independent-branch procedure avoids self-reference. The approval commit differs from the candidate only by tools/check_approvals.json; that path remains absent on the integration branch. It is a request container, not the execution target. The synthetic self-protection control shows that selecting the approval-branch head still reports PROTECTED_CHANGE on the manifest itself. No implicit self-approval is claimed.

Inspect the immutable request with `git show 1a904edae9525caf15d2fc1494eced57fab1b0f7:tools/check_approvals.json`. The branch was created by temporary-index/commit-tree/update-ref plumbing, without switching the control checkout or creating any managed worktree. Nothing is pushed.

## Synthetic verification only

The builder .scratch/pilot-roadmap/implementor/H2-signoff-prep-build.py makes a disposable no-checkout clone with independent Git objects and no object alternates. Every guard invocation explicitly uses that clone's --repo, the full base and the immutable candidate head; none can resolve the real trust directory. The synthetic context retains the documented H1 reference while H2 is added/revoked. The real context is never opened, enumerated, created or written, including for before/after inspection.

| Synthetic case | Exit | Result |
| --- | --- | --- |
| Without H2 approval, documented H1 reference retained | 1 | Exactly PROTECTED_CHANGE on the two module instruction paths. |
| With the exact H2 manifest reference | 0 | No violations. |
| Approval-branch head as execution target | 1 | Only tools/check_approvals.json PROTECTED_CHANGE. |
| H2 decision revoked, H1 reference retained | 1 | Exactly the original two protected diagnostics. |

The complete commands and output are retained in .scratch/pilot-roadmap/implementor/H2-signoff-prep-synthetic.log. Structured case results, immutable identifiers and path data are in .scratch/pilot-roadmap/implementor/H2-signoff-prep-evidence.json. The synthetic common directory was /private/var/folders/k1/6clt98bn44v86twdnxh8cx180000gn/T/h2-signoff-prep-a9fbqzy4/repo/.git; its clone and context were removed at the end.

Actual guard output from the synthetic run follows.

```text
[without-H2-approval]
comparison base=b662c7a346cda5e62b6013fac5a0904d6905162c head=d8c1083d968a627edba362494613468e9c52773c
"tools/role_worktrees/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
"tools/role_worktrees/CLAUDE.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
command_exit=1

[with-H2-approval]
comparison base=b662c7a346cda5e62b6013fac5a0904d6905162c head=d8c1083d968a627edba362494613468e9c52773c
command_exit=0

[approval-branch-is-not-execution-target]
comparison base=b662c7a346cda5e62b6013fac5a0904d6905162c head=1a904edae9525caf15d2fc1494eced57fab1b0f7
"tools/check_approvals.json":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
command_exit=1

[H2-revoked-H1-preserved]
comparison base=b662c7a346cda5e62b6013fac5a0904d6905162c head=d8c1083d968a627edba362494613468e9c52773c
"tools/role_worktrees/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
"tools/role_worktrees/CLAUDE.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
command_exit=1

```

No database tests, real managed role worktrees, databases, holdout, provisioned acceptance or check_record.py run occurs in this task. Approval construction never switches the control branch or changes its product bytes/main index. Later report/evidence commits add scratch artifacts only. Existing known issues are neither fixed nor suppressed. Human installation and the subsequent recorded full check remain separate.

## Human installation reference

Absolute Git common directory: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.git.

Only the human installs the reviewed reference in /Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json. Add this exact JSON object to approvals, preserving the existing H1 entry, schema_version 1 and revoked array:

```json
{
  "approval_commit": "1a904edae9525caf15d2fc1494eced57fab1b0f7",
  "manifest_sha256": "fbea833b1cc408952291bffa0f94f21c6c6fefa57219020ab0ac44880cdbe44a",
  "decision_id": "H2-signoff-2026-11-18"
}
```

This is a proposed installation reference, not a grant. Any later change to either covered file requires new exact coverage. Neither an Answerer verdict, the known-issue closure decision nor this request grants protected approval. The integration checkout stays on its original branch and the final report/evidence commits contain only scratch artifacts.
