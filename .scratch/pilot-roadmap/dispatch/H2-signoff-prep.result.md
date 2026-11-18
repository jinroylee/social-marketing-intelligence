DONE

Prepared the exact two-path H2 manifest on the independent local approval branch without switching the control checkout or changing product code. The synthetic guard exits were 1 without H2 approval, 0 with it and 1 after revocation; the approval-branch self-protection control also exited 1 for the manifest addition. Only the human may append the installation reference to the existing context, preserving the H1 entry, and the later recorder remains pending.

Outcome: succeeded for sign-off preparation; no human approval granted.
Candidate SHA: d8c1083d968a627edba362494613468e9c52773c.
Base SHA: b662c7a346cda5e62b6013fac5a0904d6905162c.
Approval commit SHA: 1a904edae9525caf15d2fc1494eced57fab1b0f7.
Approval branch: approval/H2-signoff-2026-11-18.
Manifest path: tools/check_approvals.json in the approval commit, absent from the integration tree.
Manifest lowercase SHA-256: fbea833b1cc408952291bffa0f94f21c6c6fefa57219020ab0ac44880cdbe44a.
Report: .scratch/pilot-roadmap/implementor/H2-signoff-prep-report.md.
Git common directory: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.git.

Exact human installation object to append to approvals, leaving the existing H1 entry intact:

```json
{
  "approval_commit": "1a904edae9525caf15d2fc1494eced57fab1b0f7",
  "manifest_sha256": "fbea833b1cc408952291bffa0f94f21c6c6fefa57219020ab0ac44880cdbe44a",
  "decision_id": "H2-signoff-2026-11-18"
}
```

Covered paths/rules: tools/role_worktrees/AGENTS.md and tools/role_worktrees/CLAUDE.md, PROTECTED_CHANGE only. Before/after hashes/modes, including the mode-120000 link-target blob hash, are in the report and byte-identical review manifest.

Synthetic cases: without H2 1; with H2 0; approval-branch head 1 on tools/check_approvals.json; H2 revoked with H1 retained 1. The temporary clone has its own object store/common directory and was removed. The real h1-trust directory was never opened, enumerated, created or written. No database tests, real managed worktrees, databases, holdout, recorder or push occurred.

Files modified on the approval branch only:
- tools/check_approvals.json.

Scratch files committed on integration:
- .scratch/pilot-roadmap/implementor/H2-signoff-prep-build.py.
- .scratch/pilot-roadmap/implementor/H2-signoff-prep-manifest.json.
- .scratch/pilot-roadmap/implementor/H2-signoff-prep-evidence.json.
- .scratch/pilot-roadmap/implementor/H2-signoff-prep-synthetic.log.
- .scratch/pilot-roadmap/implementor/H2-signoff-prep-report.md.
- .scratch/pilot-roadmap/dispatch/H2-signoff-prep.result.md.

Known issues in reviews/H2-known-issues.md are unchanged. Product bytes and the original integration branch remain intact; final commits contain scratch evidence only.
