# H2 round 2 — hunter L4 (contracts and drift) findings

Review head 688fe75 (product code last changed f196ac0; HEAD 83606af differs only in .scratch). Scope: correction diff
908266c..688fe75 (product files) plus the accepted classes registry-drift and doc-drift over b662c7a..688fe75.

## H2-R2-L4-1 — doc-drift — MINOR — docs/development.md:333 (also tools/role_worktrees/AGENTS.md "database helper owns actual probe receipts")

Class: doc-drift (documented retention of the lock-probe receipt wider than the code retains it). Not on the decided list (R130/C12 covered acceptance
evidence; this is the wording for a plain managed execution).

- Expected (docs/development.md:333): "Each managed execution retains `lock_probe` from its private database helper."
  Contract R130/constraint 30 only require retention in acceptance evidence, so the doc sentence is the stronger claim.
- Actual: `lock_probe` is written to `runs/<run_id>/result.json` only on the three normal return paths
  (tools/role_worktrees/execution.py:73-76 launch failure, :89-95 child/signal). When the run is refused after the child
  started (`database_lease_lost` at execution.py:82 / :86, or a post-run `layout.validate` drift at :88) no `result.json`
  is written; the receipt is only attached to the in-memory `Refused` (execution.py:98-100). The CLI then prints
  `{"origin","status","code"}` (tools/role_worktrees/cli.py:53-56) without it. Only `accept()` copies `error.receipt` into
  its evidence (acceptance.py:71). So a directly invoked managed execution that is refused retains no receipt on disk or output.
- Reproduction (scratch test, outside repo: /private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/b8d833ad-563b-4d54-bdb8-79913fc39aeb/scratchpad/probe/test_probe_receipt.py;
  controlled pool whose handle reports a lost helper after the child starts; real execution.run on a fixture reader):
  ```
  REFUSED database_lease_lost 1 receipt {'sentinel': 'receipt'}
  files ['bytecode', 'stdout.log']
  active lease True
  ```
  (no result.json under outputs/review/<gen>/runs/lost/; the receipt exists only on the exception object.)
- Instances of the class: execution.py:82, :86 (lease lost), :88 (post-run drift refusal); the same wording appears in
  tools/role_worktrees/AGENTS.md ("Retain lock_probe with its attempt...") which does not distinguish acceptance from plain runs.
- Suggested fix direction (informational): either narrow the doc sentence to "each completed managed execution" and
  "acceptance keeps refusal receipts", or write the receipt into a refusal result.json.

## Probes that found nothing (areas checked and found consistent)

- Real-repo projection of 688fe75 for review and validator (project() on the actual tree, inputs = H2 contract): ok (626 / 621 visible paths);
  the same probe at 908266c refuses with `missing_document_target` for `.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` from
  docs/adr/0024-governed-literal-retrieval.md, confirming the ADR fix (R126) and that no other durable doc links to an excluded target.
- Materialised the 688fe75 review projection into a temporary detached worktree (removed afterwards) and ran `tools/check_docs.py`
  there: "Documentation links, physical ERD coverage and instruction symlinks passed."
- tools/role_worktrees/CLAUDE.md is a relative symlink to AGENTS.md; docs/AGENTS.md pair intact.
- schema_version 1 emitted by every lifecycle path (cli.py:40, layout.py:102/104/196/199/204), run results (execution.py:73, :89), receipts (database.py:97), state; docs say 1.
- Path namespaces: `runs/<run_id>` used by execution.py:54, acceptance.py:26/48/61/76; `dispatches/<dispatch_id>` by routing.py:15;
  docs/development.md:331/350-352, AGENTS.md and tests/role_worktrees_docs.py agree; no stale `outputs/<run_id>` consumer left (git grep).
- CLI options (`create|refresh|remove|status|run`, `--layout --role --sha --run-id --`, acceptance `--layout --base --sha`) match docs/development.md:340-345 and AGENTS.md; tools/check.py accepts `--base` and `--events-file` as acceptance passes them.
- Code lists: ROLES / TERMINALS against .scratch/pilot-roadmap/harness/roles.json keys (equal); projection PRIVATE/PUBLIC/LESSONS against spec item 3, REVIEW.md and tools/h1/git_inputs.py holdout roots (equal; `voter.jsonl` is an allow-list entry with no tracked file, harmless);
  receipt_shape keys against receipt_envelope / helper / receipt_matches (equal); ownership status values `database_starting|starting|active|recovery_required` against docs (equal);
  acceptance counts keys `python.passed` / `node.pass` against tools/h1/evidence.py PYTHON/NODE (equal).
- Limits quoted in docs (65,536 bytes, depth 16 counting top container as 1, run/dispatch id `[A-Za-z0-9_-]{1,64}`, label 1-64, 4300-digit ints) against model.py:15-16, 46, 201 and cli/execution/routing regexes (equal).
- credential_token doc claims (case variants, psycopg/psycopg2/asyncpg spellings, `tests/test_x.py::test[password=1]` stays safe) probed: all as documented.
- R127 retirement workflow text against layout.py (state() credential drift exit 1, config_signature drift, admission active/stale refusal): consistent.
- R128 (absent run/remove no side effects) code path execution.py:45 / layout.py:196 consistent with contract row and docs.
