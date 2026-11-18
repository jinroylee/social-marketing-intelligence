# H2 round 5 — Claude blind votes (review head be6db2c)

Two fresh voters per candidate (claude-1, claude-2), each given only the candidate text, the inputs and `harness/templates/voter.md`; they did not see each other's votes or the hunt files. Each voter ran its own probe (`own_repro=true` for all 12). Evidence below is condensed from each voter's report; the jsonl block at the end is authoritative.

Tally: C1 REAL/REAL (MINOR); C2 REAL/REAL (MINOR); C3 PRODUCT DECISION/NOT REAL; C4 REAL/REAL (MINOR); C5 NOT REAL/NOT REAL; C6 NOT REAL/NOT REAL.

### C1 — voter claude-1 — REAL, MINOR, own_repro=true
- `credential_token` (`model.py:110-119`) removes only balanced `[...]` spans; the assignment lookbehind `(?<![A-Za-z0-9_\[\]-])` still exempts a name directly preceded by `[` or `]`. `docs/development.md:326` says credential forms outside bracketed spans remain screened; an unmatched `[` or stray `]` is not a literal span.
- Own direct calls at be6db2c: `'password=x' True`; `'x]password=x' False`; `'[password=x' False`; `'x[password=1' False`; `'[[x]password=secret]' False`; `'x]PGPASSWORD=y' False`; `'a]--password=x' False`. Controls: `'a[b]password=1' True`, `'t.py::t[password=1]' False` (balanced span, intended), `'t.py::t[[1] password=2]' True`.
- Other glue characters (`:`, `_`, `.`, `,`, `(`) are screened; only `[` and `]` have the hole.
- CLI `manage_role_worktrees.py run --layout <missing> --role review -- cmd <arg>`: `password=x` -> exit 2; `]password=x` -> exit 1; `[password=x` -> exit 1; `a[b]password=x` -> exit 2.
- Same function backs run argv (`cli.py:40`, `execution.py:59`), `absolute()` (`model.py:127`) and input paths (`model.py:241`).
- MINOR: needs a deliberately unmatched bracket; screen is documented as finite; small fix (drop brackets from the lookbehind or strip stray brackets).

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C1 — voter claude-2 — REAL, MINOR, own_repro=true
- `model.py:114-115`: balanced-span strip only; lookbehind still exempts a name preceded by `[`/`]`. `docs/development.md:326` ("supported credential forms outside those spans remain screened") is contradicted for an unmatched or stray bracket. R101/G14, AC13, AC15, constraint 35 require exit 2 for credential-looking tokens.
- Reachable through run argv, `absolute()` and `Config.load` input paths (same function).
- Decided family H2-R1-C16/R2-C1/R3-C3/R4-C1; none covers unbalanced brackets (no "bracket" entry in the decided list).
- Own probe at be6db2c (`credential_token`): `'password=x' True`; `'x]password=x' False`; `'[password=x' False`; `'t.py::t[[1] password=2]' True`; `'t.py::t[password=1]' False`; `'x[password=1' False`; `'[[x]password=secret]' False`; `'a[b]password=1' True`; `'x]PGPASSWORD=y' False`.
- CLI exit codes not independently re-run by this voter (relies on the hunter for exit 1 vs 2).
- MINOR: rare input; screen is finite and documented as not scanning arbitrary secret content.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

### C2 — voter claude-1 — REAL, MINOR, own_repro=true
- Own probe (`credential_token`, be6db2c): `'t.py::t[[1] password=2]' True`; `'t.py::t[a[0] password=1]' True`; `'t.py::t[x[1],password=2]' True`; `'t.py::t[[1]-user=1,password=2]' True`; `'t.py::t[[1, 2]-password=3]' False`; `'t.py::t[password=1]' False`; `'t.py::t[a[1]password=2]' False`.
- Cause: `model.py:114` single-pass `re.sub(r'\[[^\[\]]*\]','',value)` removes only innermost spans; the leftover `t[ password=2]` is screened as outside any span. Inconsistent across nested forms (`[[1, 2]-password=3]` passes, `[[1] password=2]` is refused).
- Requirement: `docs/development.md:326` ("Ordinary pytest node IDs such as `tests/test_x.py::test[password=1]` remain literal safe arguments. Literal bracketed ID/name spans preserve their contents"). Note: the candidate's citations "R16 / constraint 14" are wrong (R16 is a DB-failure row; constraint 14 concerns live-provider authority); only the docs sentence supports the claim.
- Impact: over-refusal only (exit 2 `invalid_input`); no credential accepted. Alternative resolution: narrow the doc to "innermost bracket spans".
- Did not re-check a37308c; code absent at b662c7a.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C2 — voter claude-2 — REAL, MINOR, own_repro=true
- Own probe (`credential_token`): `'t.py::t[[1] password=2]' True`; `'t.py::t[a[0] password=1]' True`; `'t.py::t[x[1],password=2]' True`; `'t.py::t[a b[1] password=2]' True`; `'x[a[0]] password=1' True` (credential genuinely outside any bracket, correctly refused); `'t.py::t[password=1]' False`; `'t.py::t[[1, 2]-password=3]' False`; `'t.py::t[a[1]password=2]' False`.
- Cause: single-pass innermost-span strip at `model.py:114`; remainder screened as if outside a span. Inconsistent: `t[[1, 2]-password=3]` passes while `t[[1]-user=1,password=2]` and `t[x[1],password=2]` are refused.
- Docs: `docs/development.md:326` "Literal bracketed ID/name spans preserve their contents" and the `test[password=1]` literal-ID sentence; a nested ID is still a literal bracketed span. Contract/spec (AC13, R16, Q10) require secrets not be accepted but do not say when a test ID may be refused.
- Same class as H2-R3-C3 / H2-R4-C1 (MINOR); nested forms are new. Fix: depth-aware strip or doc wording "innermost bracket spans". Over-refusal only; rare input.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

### C3 — voter claude-1 — PRODUCT DECISION, MINOR (if the broad reading is adopted), own_repro=true
- Own repro at be6db2c: `accept_role_worktrees.py --layout /nonexistent/x --base 0123456789abcdef0123456789abcdef01234567 --sha HEAD` -> `{"code": 1, "status": "acceptance_incomplete", "reason": "unavailable"}` exit 1; `manage_role_worktrees.py create --layout /nonexistent/x --role review --sha HEAD` -> `{"origin": "tool", "status": "invalid_input", "code": 2}` exit 2.
- Code: `acceptance.py:93-99` calls `Config.load` before `accept()` -> `revision()` (`model.py:160`, raises `Refused(2,'invalid_input')` for non-40-hex). With a readable layout a malformed SHA exits 2; with an unavailable layout it exits 1, so the exit code depends on layout availability. `cli.py:38-41` does the checks before `Config.load` (the R135 ordering).
- Why not plainly REAL: R135 and constraint 35 name "operation/argument syntax", "missing create/refresh SHA", "empty run command" (manage CLI context); acceptance has no operation or create/refresh SHA; constraint 32 says acceptance "may wrap [errors] in acceptance_incomplete". `docs/development.md:326` sits in the managed-tool paragraph, though the acceptance command is named two sentences earlier.
- Why not NOT REAL: constraint 35's clause "malformed/non-full-hex/option-looking SHA exit 2 ... regardless of layout availability" is not limited to create/refresh; R135's "malformed ... SHA" is unqualified; round-4 test covers only `cli.main`.
- Readings: (a) R135/constraint 35 cover every public entry that takes a SHA, so acceptance must validate `--base`/`--sha` as 40 lowercase hex before `Config.load` and exit 2 (MINOR code or doc drift); (b) R135 is scoped to `manage_role_worktrees`; acceptance's exit 1 `acceptance_incomplete` is intended and only the doc sentence is loosely worded.
- Impact low either way: only exit code/status of an operator-run command; no mutation.

{"candidate":"C3","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

### C3 — voter claude-2 — NOT REAL, MINOR (if R135 is read to cover acceptance), own_repro=true
- Own repro: `uv run --locked python tools/accept_role_worktrees.py --layout /nonexistent/x --base 0123456789abcdef0123456789abcdef01234567 --sha HEAD` -> `{"code": 1, "status": "acceptance_incomplete", "reason": "unavailable"}`, exit 1. The factual claim is accurate: `acceptance.main` (`acceptance.py:93-99`) loads the layout before `accept()` reaches `revision()`.
- Requirement does not cover it: constraint 35 (`H2-constraints.md:42`) lists empty run commands, credential-looking command tokens, missing create/refresh SHA and malformed SHA, i.e. `manage_role_worktrees.py` operation syntax. The acceptance CLI has no operation or command token; `--base`/`--sha` are argparse-required and a missing value already exits 2. R135 (`H2-contract.md:331`) is scoped identically ("missing create/refresh SHA ...") and its criteria list (AC1, AC15, Q9, Q18, R13, R100-101, R132) does not name acceptance.
- Acceptance-specific requirements: R116 ("acceptance driver exits nonzero and remains incomplete"), constraint 32 and R132 (acceptance wraps unavailable/unsupported-path failures as `acceptance_incomplete`, exit 1); existing round-2/3 tests assert `acceptance.main(...)==1` for a bad layout. Exit 1 `acceptance_incomplete` is the documented acceptance failure shape.
- `docs/development.md:326` and `AGENTS.md` ("Operation syntax, required SHA format and command-token checks precede layout access") are about the management tool; `docs/development.md:328` names the acceptance command without an ordering claim. `--base HEAD` is not a syntax violation (`revision()` accepts any revision).
- Residual: doc wording ambiguity, not a behavioural deviation from spec/contract.

{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

### C4 — voter claude-1 — REAL, MINOR, own_repro=true
- Code (`layout.py:115-123`): `Layout.status` does `os.open(active.json)` then `flock(LOCK_SH|LOCK_NB)` on that descriptor; success raises `Refused(1,'active_or_stale')`; no inode-vs-path comparison, no existence re-check. In `execution.run`, `ownership.unlink()` happens inside `with stable_source(...)`; the owner flock is released only at block exit, after the unlink. A status that opened before the unlink can lock the orphaned inode after release and report stale ownership for an exit-0 run. Role-lock admission does not prevent it (`stable_source` downgrades to SH, so status's SH succeeds).
- Additional same-class gap at startup (not separately reported by the hunter): `write_json(ownership,owner)` runs before `stable_source` takes the owner lock, so status in that gap sees an unlocked `active.json`.
- Requirement: constraint 36 / R136 (stable managed runs keep status ordinary; recovery refusal for stale or uncertain ownership); `docs/development.md:372`.
- Own repro: probe `.../scratchpad/vote-C4-1/test_probe.py` runs `execution.run` with the round-1 fake pool/launcher; status starts in a thread from the child's `poll`, `os.open` hook pauses it after opening `review.active.json`. No PostgreSQL. Output:
  ```
  STATUS (1, 'active_or_stale')
  RUN 0
  OWNER_EXISTS False
  FRESH True
  1 passed in 1.14s
  ```
- MINOR: microsecond window, transient (fresh status is ready), no corruption, no false ready.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C4 — voter claude-2 — REAL, MINOR, own_repro=true
- Code: `Layout.status` (`layout.py:115-123`) opens `active.json`, then `flock(LOCK_SH|LOCK_NB)`; success -> `Refused(1,'active_or_stale')`; never re-checks inode identity or existence. `stable_source` (`execution.py:47-52`) holds LOCK_EX on the ownership inode and downgrades admission to SH; `ownership.unlink()` (`execution.py:124`) runs inside the `with` block, and the flock is released only on exit. A status that opened the inode before the unlink and locks it after exit gets an orphaned inode and refuses `active_or_stale` for a clean run. Status takes admission SH successfully throughout, so the race is reachable via public `status`.
- Requirement: R136 (stale or uncertain ownership needs recovery); `AGENTS.md:31` (status "uses that locked ownership marker"). A clean exit-0 completion is neither.
- Own probe `.../scratchpad/vote-C4-2/test_probe.py` (real `execution.run`, synthetic child, status thread started from `poll()` and held after its `os.open` until the run returned; no PostgreSQL). Command: `PYTHONPATH=tests:. uv run --locked pytest -q -s -p no:cacheprovider --rootdir=. <probe>`. Output:
  ```
  RUN 0 owner_exists False
  STATUS (1, 'active_or_stale')
  FRESH True
  ```
- MINOR: microsecond window, transient, misleading recovery refusal only; no data loss. Not a re-raise of H2-R4-C5 (drift during refresh); new composition race.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

### C5 — voter claude-1 — NOT REAL, MINOR (if overruled), own_repro=true
- Own probe `.../scratchpad/vote-C5-1/p.py` (calls `writer_holdout_links` with `blob` stubbed, one tracked symlink `lnk -> a/a/.../x`, Python 3.13.9): `inroot 500 ok 0.77`; `inroot 1000 ok 4.15`; `inroot 2000 ok 25.67`; `ext 1000 ok 2.73`. Quadratic in the number of target components; the `steps` cap counts only symlink hops, so one long link walks all components with O(depth) `is_relative_to` each.
- Cited requirements do not say what the candidate claims: constraint 32 and R10/R132 only say host ENAMETOOLONG on otherwise-valid absolute paths exits 1 `unsupported_path` (constraint 32 forbids guessed portable length limits); AC15 bounds external layout state and terminal-map input (65,536 bytes, depth 16), not tracked symlink targets or runtime. No spec, contract or constraint states a time budget.
- No wrong result: finishes with a correct decision after the delay; no mutation, traceback or secret exposure. REVIEW.md excludes "speculative performance without a measurement against a stated budget"; none is stated.
- Reach: needs a tracked symlink with >= 1,000 components (>= 2 KB) in the pinned revision; Linux PATH_MAX allows ~2,000 components (~25 s); macOS ~2 s at 500.
- If a budget is ruled to exist: small fix (compare precomputed parts or track in-root depth instead of per-component `is_relative_to`); MINOR.

{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

### C5 — voter claude-2 — NOT REAL, MINOR (if counted anyway), own_repro=true
- Own probe `.../scratchpad/vote-C5-2/p.py` (real `writer_holdout_links`, stubbed blob read, one tracked symlink `lnk -> a/a/.../x`, source under `/private/tmp` because macOS `/tmp` is itself a symlink): components -> seconds: 250 -> 0.15, 500 -> 0.81, 1000 -> 4.13, 2000 -> 25.44. Roughly 4-6x per doubling, matching the hunter. `Layout.create` path not re-run.
- Result still correct (stall only; the candidate itself says "stall, not a wrong decision").
- Constraint 32 requires only host ENAMETOOLONG on otherwise-valid absolute paths -> exit 1 `unsupported_path` and forbids guessed portable length limits; nothing bounds runtime. AC15 (`H2-contract.md:41`) covers external layout state and terminal-map input (65,536 bytes, depth 16), not tracked symlink targets. A search of ticket, contract, constraints, decided list and REVIEW.md found no time or complexity requirement.
- REVIEW.md defines MAJOR/MINOR as wrong results or doc drift; a ~25 s stall on a ~2,000-component tracked link target (repo content) fits neither.
- The step cap `max(64, 2*len(tree))` shows loop bounding was intended but does not count plain in-root components: a robustness gap, not a spec deviation.

{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

### C6 — voter claude-1 — NOT REAL, MINOR (if recorded anyway), own_repro=true
- Own standalone probe `re.findall(r'\]\(([^)]+)\)', '](' * n)` (`projection.py:185`): n=5000 0.09 s; 10000 0.36 s; 20000 1.47 s; 40000 5.92 s; matches=0 each. Quadratic growth confirmed (full `Layout.create` path not run by this voter).
- REVIEW.md "Not a finding" lists "speculative performance without a measurement against a stated budget". The spec, contract and constraints state no time or bounded-work requirement for durable-document scanning; AC15 bounds (65,536 bytes, JSON depth 16) and constraint 34 (pathnames) do not cover blob content.
- No wrong result: scan returns the correct (no-links) result and `create` succeeds; no refusal/mutation guarantee violated. MINOR is defined as a wrong result.
- Trigger is a trusted-writer-committed tracked `docs/*.md` of tens of KB of `](` with no `)`; constraint 1/G1 put same-UID and Git-history hostility out of scope.
- H2-R1-C13 rejected the same regex on match correctness; it does not cover cost, but adds nothing for the candidate.

{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

### C6 — voter claude-2 — NOT REAL, MINOR (if overruled), own_repro=true
- Own standalone probe of the `projection.py:185` regex on `'](' * n`: 5000 0.09 s; 10000 0.38 s; 20000 1.54 s; 40000 6.11 s. Quadratic, matches the candidate's standalone figures. The 80 KB `Layout.create` timings were not re-run by this voter.
- REVIEW.md excludes "speculative performance without a measurement against a stated budget"; no budget appears in the spec, contract or constraints. The contract's "bounded" language covers metadata/state validation, not scan duration. AC1/AC14 require refusal without mutation on failure only.
- Output is correct (full scan, right allow/refuse decision); REVIEW.md defines MINOR as a wrong result on a rare reachable input.
- Reachability weak: needs a trusted writer to commit a hostile document, outside the contract's local boundary ("Shared Git-object access ... hostile same-UID administration are outside this local boundary").
- H2-R1-C13 rejected the same regex on match correctness; a cost claim with no stated budget adds nothing.

{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## Votes (jsonl)

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
