# H2 round 5 — accepted findings (binding)

Tally (tools/tally.py, reviews/H2-r5/tally.txt): C1 ACCEPT MINOR; C2 ACCEPT MINOR; C4 ACCEPT MINOR. Rejected: C5, C6. Sent to the Answerer: C3 (PRODUCT DECISION); their decisions are appended below before the correction runs.

For each accepted finding: commit a failing regression test first, then the fix. Correction instructions are binding. Product decisions (answers/H2-plan-gate.md, answers/H2-r0-decisions.md, answers/H2-r1-decisions.md, answers/H2-r2-decisions.md, answers/H2-r3-decisions.md, answers/H2-r4-decisions.md, answers/H2-r5-decisions.md once written) are binding.

---

# C1 — MINOR

## Finding (merged candidate)

## C1 — credential screen lets `password=` through after an unbalanced bracket

- Lenses: L1-1, L3-2, L4-2 (merged duplicates). Class: hostile-input / doc-drift. Proposed severity: MINOR.
- Location: `tools/role_worktrees/model.py:114-115` (`credential_token`: `re.sub(r'\[[^\[\]]*\]','',value)` strips only balanced spans; lookbehind `(?<![A-Za-z0-9_\[\]-])` still exempts a name preceded by `[` or `]`). Consumers: `cli.py` run tokens, `execution.run`, `model.absolute()`, `Config.load` input paths.
- Expected: `docs/development.md:326` (added in the round-4 correction) and `tools/role_worktrees/AGENTS.md`: "Literal bracketed ID/name spans preserve their contents across scripts; supported credential forms outside those spans remain screened." Contract R101/G14, AC13/AC15, constraint 35: a credential-looking token exits 2 with the fixed diagnostic.
- Actual: `password=`, `--password=` and `PGPASSWORD=` glued to an unmatched `[`, a stray `]`, or a `]` left after the balanced-span strip are not screened; CLI `run` then fails later with exit 1 instead of exit 2.
- Reproduction (re-run by the review lead at be6db2c):
  ```
  $ uv run --locked python - <<'EOF'
  import sys;sys.path.insert(0,'.')
  from tools.role_worktrees.model import credential_token as c
  for t in ['password=x','x]password=x','[password=x','t.py::t[[1] password=2]','t.py::t[password=1]']:print(repr(t),c(t))
  EOF
  'password=x' True
  'x]password=x' False
  '[password=x' False
  't.py::t[[1] password=2]' True
  't.py::t[password=1]' False
  ```
  Hunter reproductions (literal, from the hunt files): `'x[password=1' False`, `'x]password=1' False`, `'[[x]password=secret]' False`, `'tests/t.py::t[a]]password=1' False`, `'x]PGPASSWORD=y' False`, `'a]--password=x' False`; controls `'a[b]password=1' True`, `'x[a]--password=1' True`. CLI: `manage_role_worktrees.py run --layout <missing> --role review -- cmd 'password=x'` -> exit 2 `invalid_input`; with `']password=x'` and `'[password=x'` -> exit 1 `unavailable` (L1); with a created review role, `x]password=secret` and `x[password=secret` -> exit 1 `database_unavailable`, `a[b]password=secret` -> exit 2 (L3). Path screen: `absolute('<dir>/nosuch/]password=1')` accepted, `absolute('<dir>/nosuch/password=1')` refused exit 2 (L1).
- PRE-EXISTING: no (code absent at b662c7a). Present at a37308c: yes (bracket characters were already in the lookbehind class; the doc sentence promising screening outside spans is new at be6db2c).
- Decided relation: same class as H2-R1-C16, H2-R2-C1, H2-R3-C3, H2-R4-C1. New evidence: the unbalanced-bracket residue is not covered by the round-4 correction or `tests/test_role_worktrees_round4.py`, and the round-4 doc sentence asserts it is screened.
- All instances: unmatched `[` before the name; stray `]` before the name; `]` left after balanced-span removal; nested `[[...]]` (inner span removed, outer brackets remain). One function, so the same set applies to run argv (cli, execution), `absolute()` (layout root, state/path inputs) and `inputs.required`/`optional` paths.

## Correction instruction

Commit `test_unbalanced_brackets_do_not_hide_password_assignments` first. Parameterize unmatched `[`, stray `]`, residue after a closed span, nested residue and ASCII/CJK/NFC/NFD attachment, with password/PGPASSWORD and zero/one/two hyphens. Expect detector true and cli.run/execution.run/absolute/required+optional input consumers to reject with fixed exit 2, no value echo, layout access, child or mutation. Controls: balanced simple and nested literal pytest/name spans remain safe; `--no-password`, ordinary filenames and existing URI/driver spellings retain their decisions. Correct the common boundary/span recognition only; retain the finite credential policy, URI handling and no content scanning. Coordinate with C2 so fixing one does not recreate the other.

---

# C2 — MINOR

## Finding (merged candidate)

## C2 — nested-bracket pytest IDs followed by a separator and `password=` are still refused (single-pass span strip)

- Lens: L2-3. Class: text-unicode. Proposed severity: MINOR (over-refusal only; no credential accepted).
- Location: `tools/role_worktrees/model.py:114` (single `re.sub` removes only innermost spans).
- Expected: `docs/development.md` (round-4 text): "Literal bracketed ID/name spans preserve their contents across scripts"; R16 / constraint 14: ordinary pytest node IDs such as `tests/test_x.py::test[password=1]` stay literal safe arguments.
- Actual: after the innermost span is removed the remainder is screened as if outside a span, so some IDs with a nested bracket are refused with exit 2 `invalid_input`.
- Reproduction (L2, `credential_token`):
  ```
  't.py::t[[1] password=2]'            True    (refused)
  't.py::t[a[0] password=1]'           True    (refused)
  't.py::t[x[1],password=2]'           True    (refused)
  't.py::t[[1]-user=1,password=2]'     True    (refused)
  't.py::t[日[1]password=2]'           True    (refused)
  't.py::t[[1, 2]-password=3]'         False
  't.py::t[a[1]password=2]'            False
  't.py::t[password=1]'                False
  ```
  The review lead re-ran `'t.py::t[[1] password=2]'` -> True and `'t.py::t[password=1]'` -> False at be6db2c.
- PRE-EXISTING: no (code absent at b662c7a). Present at a37308c: yes (same results; not a round-4 regression).
- Decided relation: residual of H2-R3-C3 / H2-R4-C1. New evidence: nested-bracket forms; the hunter notes the doc sentence may only need to say "innermost bracket spans".
- All instances: `credential_token` is the only screen (`cli.main` run tokens, `execution.run`, `absolute()`, `Config.load`).

## Correction instruction

Commit `test_nested_literal_node_ids_preserve_password_text` first. Inputs include all four reproduced nested IDs, multiple nesting depths, commas/spaces/hyphens/CJK and NFC/NFD names. Expect detector false, exact argv retention and no credential-driven exit 2 at CLI/direct execution/path/input consumers. Prove at least one ID is actually collected by pytest. Adjacent assignments outside the complete span and C1 unmatched/residual cases must still reject; preserve existing URI and option controls. Keep the correction in common span recognition and corresponding tests/docs; do not narrow the documented promise to innermost brackets merely to fit the implementation.

---

# C4 — MINOR

## Finding (merged candidate)

## C4 — `Layout.status` reports `active_or_stale` for a run that completed cleanly (open-then-lock race on `active.json`)

- Lens: L3-1. Class: composition-order / behaviour-change. Proposed severity: MINOR.
- Location: `tools/role_worktrees/layout.py:115-123` (new `Layout.status`: `os.open(active.json)` then `flock(LOCK_SH|LOCK_NB)` on that descriptor, success -> `Refused(1,'active_or_stale')`), with `tools/role_worktrees/execution.py:106-125` (`ownership.unlink()` then `stable_source` release on completion).
- Expected: contract R136 / constraint 36 and `docs/development.md:372`, `AGENTS.md:31`: status uses the locked ownership marker, "never PID or age alone"; `active_or_stale` is for stale or uncertain ownership; a stable managed run keeps status ordinary.
- Actual: if the run completes between status's `open` and `flock`, status locks the already-unlinked inode, succeeds, and refuses `active_or_stale` for a run that ended with exit 0 (the descriptor's inode is never compared with the path; existence is not re-checked after locking). Window is microseconds; the probe forces it with a hook after `os.open`.
- Reproduction (L3 `test_probe_race.py`, run in a thread; `os.open` wrapped so the run completes right after status opens `review.active.json`):
  ```
  STATUS_REFUSED 1 active_or_stale
  RUN_RESULT_CODE 0 owner_exists False
  FRESH_STATUS True
  ```
  The L1 hunter's separate real 3-second managed run (status/refresh/remove/second run polled mid-run) showed no mid-run fault; it did not target the completion boundary. `test_C5_status_during_stable_managed_run` polls once mid-run only.
- PRE-EXISTING: no (code absent at b662c7a).
- Decided relation: H2-R4-C5 (R136) is decided; this concerns the correction's own ownership check racing run completion. New evidence: forced-interleaving probe above.
- All instances: the open-then-lock pattern exists only at `layout.py:116-123`; `leases/<role>.lock` is never unlinked.

## Correction instruction

Commit `test_status_accepts_clean_run_completion_after_owner_open` first, using deterministic events (no timing sleeps) to finish execution.run after status opens its marker and before status tries its ownership lock. Expect clean child code 0, absent marker, normal validated ready status and unchanged source/state/permissions. Cover review and validator, disappearance before open, completion before lock, normal locked live owner and genuinely stale/unlocked/replaced marker controls. Reconcile opened-inode identity with the current marker while retaining shared admission; do not blindly accept an unlocked marker. Keep status read-only, nonblocking and independent across roles; preserve lifecycle busy and actual stale recovery refusals. Do not reclaim ownership or use PID/age heuristics.

---

# Product-decision items (Answerer, answers/H2-r5-decisions.md; binding)

These were not accepted by vote; the Answerer decided their intent and each requires the correction or evidence stated in its decision. Treat each as an accepted MINOR finding: regression test first, then the change. Where the Validator's conditional correction instruction differs from the decision, the decision governs.

---

# C3 — MINOR (product decision)

## Finding (merged candidate)

## C3 — acceptance entry point validates `--base`/`--sha` syntax after layout access (R135 applied to one CLI only)

- Lens: L4-1. Class: registry-drift / doc-drift. Proposed severity: MINOR.
- Location: `tools/role_worktrees/acceptance.py:93-99` (`main` calls `Config.load(Path(args.layout))` before `accept()` reaches `revision()` at `acceptance.py:53`, `model.py:160`). Fixed ordering at `tools/role_worktrees/cli.py:38-41`.
- Expected: constraint 35 (layout-independent argument syntax and required values validated before layout/filesystem/repository access; malformed, non-full-hex or option-looking SHA exit 2 regardless of layout availability); contract R135; `docs/development.md:326` and `tools/role_worktrees/AGENTS.md`: "Operation syntax, required SHA format and command-token checks precede layout access", in a document that also names `tools/accept_role_worktrees.py --layout ... --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA`.
- Actual: with an unavailable layout, `accept_role_worktrees.py` exits 1 `acceptance_incomplete`/`unavailable` for a malformed SHA; `manage_role_worktrees.py create --sha HEAD` exits 2.
- Reproduction (re-run by the review lead for the first line; the rest from L4):
  ```
  $ uv run --locked python tools/accept_role_worktrees.py --layout /nonexistent/x --base 0123456789abcdef0123456789abcdef01234567 --sha HEAD
  {"code": 1, "status": "acceptance_incomplete", "reason": "unavailable"}   exit=1
  $ ... --sha 0123456789abcdef0123456789abcdef0123456      (39 hex)   -> same, exit=1
  $ ... --sha 0123456789abcdef0123456789abcdef01234567Z    (41)       -> same, exit=1
  $ ... --base HEAD --sha 0123456789abcdef0123456789abcdef01234567   -> same, exit=1
  $ uv run --locked python tools/manage_role_worktrees.py create --layout /nonexistent/x --role review --sha HEAD
  {"origin": "tool", "status": "invalid_input", "code": 2}   exit=2
  ```
  `--sha --bad` exits 2 (argparse). `tests/test_role_worktrees_round4.py::test_invalid_operation_arguments_precede_layout_load` drives only `cli.main`.
- PRE-EXISTING: no (code absent at b662c7a).
- Decided relation: extends H2-R4-C3 (Answerer r4, R135) to the second CLI. New evidence: acceptance entry unchanged by the round-4 fix.
- All instances: `--base` and `--sha` in `acceptance.main`. Caveat: R135's text names "create/refresh SHA"; if R135 is limited to `manage_role_worktrees`, the doc sentence is still broader than the code.

## Product decision

Round-4 constraint 35 applies to `tools/accept_role_worktrees.py` as well as `tools/manage_role_worktrees.py`. The acceptance CLI must check presence and syntax of both `--base` and `--sha` before layout/filesystem/repository access: each must satisfy the existing full lowercase 40-hex format. Missing or malformed values exit 2 with a fixed diagnostic regardless of missing/unreadable/host-unsupported layout; do not echo supplied values.

Acceptance may retain its existing JSON envelope (`status: acceptance_incomplete`, `reason: invalid_input`, `code: 2`) for post-parser syntax refusals; parser-level missing-value errors may retain the sanitized parser diagnostic. With valid argument syntax, resource-dependent checks keep their current outcomes: unavailable layout/commit exits 1, and a resolved non-commit object exits 2. No check launch, database connection, acceptance evidence artifact or layout mutation occurs for these argument errors.

This makes R135's examples explicit for the second entry point; it does not narrow or reverse the round-4 obligation. It requires no general argument-validation framework or new revision grammar.

### Contract row (ready to paste)

| R137 | C3 | Invoke acceptance CLI with missing or malformed --base or --sha (HEAD, abbreviated/non-hex/option-looking values), paired with missing, unreadable or ENAMETOOLONG layout; separately supply two valid lowercase 40-hex values. | Missing/malformed revision arguments exit 2 with a fixed sanitized diagnostic before layout/filesystem/repository access, with no value echo, database/check launch, evidence creation or mutation. Acceptance may retain acceptance_incomplete/invalid_input/code=2 for post-parser refusals. Valid syntax proceeds to existing resource checks: operational unavailability exits 1 and resolved non-commit object exits 2. | AC15, R13, R24, R132, R135 |

### CONSTRAINT (neutral)

Apply layout-independent revision argument validation before layout access in both H2 CLI entry points, including acceptance's `--base` and `--sha`; retain the existing syntax and resource-dependent outcomes.

### Rationale

The round-4 rule described the input boundary, not a special privilege of the lifecycle CLI. Acceptance is another shipped consumer of the same full-revision contract and already participates in the shared exit-code rules. A malformed revision can be identified without setup, so neither a missing layout nor an unsupported layout path should change its classification. Preserving the acceptance envelope avoids unrelated interface churn.

## Validator's conditional correction instruction (subordinate to the decision)

Commit `test_acceptance_revision_syntax_precedes_layout_load` first, parameterizing both base/sha with malformed, 39/41 hex, uppercase/nonhex and option-looking values against missing/unreadable/ENAMETOOLONG layout. Expect exit 2 with fixed invalid-input classification, no rejected-value echo and zero Config/filesystem/Git/connection access. Keep missing required parser arguments sanitized. Valid syntactic values must reach existing resource checks; preserve unavailable commit/incorrect object distinctions. Apply the pure syntax ordering to both public CLIs without repository lookups during syntax validation; do not run/provision real acceptance or change approval rules.
