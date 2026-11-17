# H1 sign-off preparation

Raise the CI job limit to thirty minutes and prepare the exact protected-change approval request for human review and installation. No review findings or other product behavior are changed in this task.

## Commits and immutable request

- Entry commit: `fa6ea167f817c7dec8f012d42beb4be523fb0a83` on integration/pilot-roadmap.
- CI commit and approved candidate snapshot: `c3a9d7156c4dcdf293c057dd062bf603d9a48ac4`. Its message is `chore(H1): raise CI job limit to 30 minutes (product-owner decision)`.
- Approval request commit: `2bd342fe7a9bc2b6914aa2a84938091825d84bcd` on local branch `approval/H1-signoff-2026-11-17`. This branch was created locally and was never pushed.
- Manifest path in that immutable commit: `2bd342fe7a9bc2b6914aa2a84938091825d84bcd:tools/check_approvals.json`.
- Manifest lowercase SHA-256: `94cb1306213f16711b0cfbd9cd5edc221e07b0baf92eb0129f40ea80e2e3b83a`.
- Manifest Git blob object: `1068dbc0c1ab573738b129f56d0b9a88561ab400`.
- The [review copy](H1-signoff-prep-manifest.json) has byte-identical contents and the same SHA-256. The [builder](H1-signoff-prep-build.py) and [structured evidence](H1-signoff-prep-evidence.json) retain the construction and verification details.

The CI commit changes exactly two lines: timeout-minutes from 20 to 30 in .github/workflows/checks.yml, and the matching sentence from twenty to thirty minutes in docs/development.md. No other workflow or documentation text changes.

## Coverage and self-reference

The manifest uses strict schema_version 1, ticket H1, and exact base_sha `4403f6cf6310de88da5a727e5bdeee3afec0cfc2`. It contains exactly 23 paths: the 22 paths receiving PROTECTED_CHANGE and tests/test_repository_checks.py with TEST_CHANGE plus ASSERTION_CHANGE. Whole-file SHA-256 hashes and Git modes come from the base and candidate Git tree/blob objects, including null absent sides and symlink blob bytes. There are no wildcards or inferred scopes.

| Covered path | Exact rules |
| --- | --- |
| `.github/workflows/checks.yml` | PROTECTED_CHANGE |
| `.gitignore` | PROTECTED_CHANGE |
| `tests/test_repository_checks.py` | ASSERTION_CHANGE, TEST_CHANGE |
| `tools/AGENTS.md` | PROTECTED_CHANGE |
| `tools/check.py` | PROTECTED_CHANGE |
| `tools/check_record.py` | PROTECTED_CHANGE |
| `tools/check_test_integrity.py` | PROTECTED_CHANGE |
| `tools/h1/AGENTS.md` | PROTECTED_CHANGE |
| `tools/h1/CLAUDE.md` | PROTECTED_CHANGE |
| `tools/h1/__init__.py` | PROTECTED_CHANGE |
| `tools/h1/ci.py` | PROTECTED_CHANGE |
| `tools/h1/common.py` | PROTECTED_CHANGE |
| `tools/h1/events.py` | PROTECTED_CHANGE |
| `tools/h1/evidence.py` | PROTECTED_CHANGE |
| `tools/h1/git_inputs.py` | PROTECTED_CHANGE |
| `tools/h1/guard.py` | PROTECTED_CHANGE |
| `tools/h1/js_names.mjs` | PROTECTED_CHANGE |
| `tools/h1/parser.mjs` | PROTECTED_CHANGE |
| `tools/h1/python_names.py` | PROTECTED_CHANGE |
| `tools/h1/recording.py` | PROTECTED_CHANGE |
| `tools/h1/syntax.py` | PROTECTED_CHANGE |
| `tools/package-lock.json` | PROTECTED_CHANGE |
| `tools/package.json` | PROTECTED_CHANGE |

The Human approval channel explicitly permits an independent approval branch to avoid a self-hash cycle. This request follows that procedure. The candidate integration tree has no tools/check_approvals.json; the approval branch adds exactly that one path. The manifest therefore describes the candidate bytes without trying to hash itself. Its Git commit is a reference container for the request, not the execution target. Keep the approval commit on its independent branch and run candidate checks from integration/pilot-roadmap.

The synthetic negative control confirms that selecting the approval-branch head itself still refuses tools/check_approvals.json with PROTECTED_CHANGE. The request has no implicit authority over its own addition. Later scratch evidence commits do not change any monitored input from the candidate snapshot.

Inspect the committed request with:

```sh
git show 2bd342fe7a9bc2b6914aa2a84938091825d84bcd:tools/check_approvals.json
```

## Verification without real approval

After the CI commit, the exact command was:

```sh
SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q tests/test_h1_*.py
```

The [focused log](H1-signoff-prep-focused.log) reports **972 passed in 527.10s (8m 47.10s), exit 0**. The two repository-check tests outside that requested glob were not selected in this task. No other agent ran tests and no database tests were run concurrently.

The builder uses a disposable local clone with an independent Git common directory and object files, no shared object alternates, and no checkout of the candidate into the main worktree. Every guard call supplies --repo pointing at that clone, the full base, and an explicit immutable head. The host guard code remains the version in the CI candidate snapshot. No guard verification in this builder reads the real trust context.

| Synthetic case | Guard exit | Actual result |
| --- | --- | --- |
| Candidate without context | 1 | 22 PROTECTED_CHANGE, 4 TEST_CHANGE, 4 ASSERTION_CHANGE. |
| Candidate with the exact manifest/context reference | 0 | No violations. |
| Approval-branch head with that same context | 1 | Only tools/check_approvals.json:1 PROTECTED_CHANGE. |
| Candidate after revoking the synthetic decision ID | 1 | The original 30 diagnostics return exactly. |

The successful invocation and output, copied from the [raw synthetic log](H1-signoff-prep-synthetic.log), are:

```text
command=["/opt/homebrew/opt/python@3.14/bin/python3.14", "/Users/makinarocks/workspace/personal/social-marketing-intelligence/tools/check_test_integrity.py", "--repo", "/var/folders/k1/6clt98bn44v86twdnxh8cx180000gn/T/h1-signoff-prep-kj_t743c/repo", "--base", "4403f6cf6310de88da5a727e5bdeee3afec0cfc2", "--head", "c3a9d7156c4dcdf293c057dd062bf603d9a48ac4"]
comparison base=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 head=c3a9d7156c4dcdf293c057dd062bf603d9a48ac4
command_exit=0
```

The temporary context was created only under the disposable clone. That clone and context were removed at the end. Metadata-only observations show that the real h1-trust directory was absent before and after verification. No real authority bytes were read, created, or changed by the builder. The raw log ends with real_trust_store_metadata_unchanged=True. The independent approval reference, manifest bytes/hash, exact path/rule set, and preserved integration branch were checked after construction.

No production or interim recorded shared check was run in this task. It remains for after human installation. No real approval was granted, no real trust directory was created, and nothing was pushed.

## Human installation values

Absolute Git common directory: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.

Only the human product owner installs approval in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The proposed decision ID is H1-signoff-2026-11-17. After reviewing the immutable request and candidate patch, the exact JSON object to add to the context approvals array is:

```json
{
  "approval_commit": "2bd342fe7a9bc2b6914aa2a84938091825d84bcd",
  "manifest_sha256": "94cb1306213f16711b0cfbd9cd5edc221e07b0baf92eb0129f40ea80e2e3b83a",
  "decision_id": "H1-signoff-2026-11-17"
}
```

Preserve the documented context schema_version 1, existing approval references, and revoked array. This object is a proposed installation value, not a statement that the human has already installed it. Any subsequent change to a covered file requires fresh exact coverage for that file.

The implementation branch remains integration/pilot-roadmap. All request-generation artifacts, the focused/synthetic logs, and this report are committed in a chore(scratch) commit, with the worktree verified clean before worker_done. Human installation and the subsequent recorded full shared check remain outstanding.

Laziness Protocol shaped the two-line CI change and reuse of the existing manifest schema. Prove It Works shaped deriving coverage from actual guard diagnostics and checking the immutable Git blobs. Test Behavior, Not Implementation shaped the synthetic approval, self-protection, and revocation controls.
