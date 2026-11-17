# H2 round 1 — Claude blind votes

Review head 908266c (product 058ea0e), baseline b662c7a. 21 candidates (`candidates.md`), 2 fresh voters each (claude-1, claude-2), 42 votes. Voters saw only the candidate text, the inputs and `harness/templates/voter.md`; they did not see each other's votes, the hunters' files or other candidates. Each vote below is the voter's own written vote file (verbatim, from the scratchpad `votes/` directory).

Review-lead note: the vote files for C9/claude-2 and C11/claude-1 did not end in a jsonl line; their jsonl lines in the final block are copied from the voters' hand-back reports (vote, severity and own_repro as reported).

## Tally

| Cand | claude-1 | claude-2 |
|---|---|---|
| C1 | REAL / BLOCKER | REAL / BLOCKER |
| C2 | REAL / BLOCKER | REAL / BLOCKER |
| C3 | REAL / BLOCKER | REAL / BLOCKER |
| C4 | REAL / BLOCKER | REAL / BLOCKER |
| C5 | REAL / MAJOR | REAL / MAJOR |
| C6 | REAL / MAJOR | REAL / MAJOR |
| C7 | PRODUCT DECISION / MINOR | PRODUCT DECISION / MINOR |
| C8 | PRODUCT DECISION / MINOR | NOT REAL / MINOR |
| C9 | NOT REAL / MINOR | PRODUCT DECISION / MINOR |
| C10 | REAL / MINOR | REAL / MINOR |
| C11 | REAL / MINOR | REAL / MINOR |
| C12 | PRODUCT DECISION / MINOR | NOT REAL / MINOR |
| C13 | NOT REAL / MINOR | NOT REAL / MINOR |
| C14 | REAL / MINOR | REAL / MAJOR |
| C15 | NOT REAL / MINOR | NOT REAL / MINOR |
| C16 | REAL / MINOR | REAL / MINOR |
| C17 | REAL / MINOR | REAL / MINOR |
| C18 | REAL / MINOR | REAL / MINOR |
| C19 | REAL / MINOR | REAL / MINOR |
| C20 | REAL / MINOR | REAL / MINOR |
| C21 | REAL / MINOR | REAL / MINOR (no own repro) |

## Votes

### C1 — claude-1

# C1 vote (claude-1): REAL, severity BLOCKER (agree with proposed)

Evidence (own_repro=true; read-only probe in place at the review checkout, `projection.project(SimpleNamespace(repo=...), 'implementor', <full sha>)`):
- Real repo: `908266c Refused ('excluded_revision',)` and `b662c7a Refused ('excluded_revision',)`. `git ls-files | grep -i '\.env'` gives only `.env.example`. Neither revision tracks a holdout root: the only 'holdout' paths are harness/playbook/holdout-author.jsonl and harness/templates/holdout-author.md, which are outside the two historical roots.
- Temp repo, one commit with only a.txt: `clean ok`. Same repo plus a tracked `.env.example`: `env.example Refused ('excluded_revision',)`.
- Cause: projection.py:76 runs `excluded(p,'implementor') or any(secret_path(c) ...)` over the whole tree. `excluded()` applies `secret_path` to every component (projection.py:30-31) before the role branch, so `.env.example` matches `name.startswith('.env')` (tools/h1/git_inputs.py:111-113). `Layout._prepare` (layout.py:130) calls `project()` for every role including implementor, so `create` is refused. `validate` (layout.py:67) also calls `project(...,'implementor',HEAD)`, so status/refresh/run of an existing writer are refused the same way. I did not probe those call paths separately but did read the code. Remove was not read.
- Requirement text: constraints Q3 "Writer secret handling stays unchanged except no tool import/copy of secret files"; Q17 and R111 refuse a writer only for tracked entries under the historical holdout roots, "Holdout-free current tip remains supported"; R35/R112 "Matching free tip succeeds"; AC2. The secret-name set is a reader rule (AC5, Q3). docs/development.md:314 documents only the holdout refusal for writers. Git materializing a tracked file in a worktree is not a tool import/copy.
- Consequence: the actual integration tip cannot get a managed writer (AC2/R35/R112 fail on the real repo). Any tracked secret-named file in a writer commit makes it unusable afterwards. The class is any component matching `.env*`, `credentials.json`, `auth.json`, `id_rsa`, `id_ed25519` at any depth.
- Not a product decision: the contract text settles it. The `or any(secret_path...)` clause in the implementor branch is redundant with `excluded()`'s secret check, so the writer refusal is not a separate deliberate rule that the docs record.
- Severity: BLOCKER fits (an acceptance criterion fails on the real repository).

### C1 — claude-2

VOTE: REAL (C1, voter claude-2)
Severity: BLOCKER (agree with proposed)

Evidence (own probes, git archive 908266c of tools/ extracted in scratch; probe calls projection.project(SimpleNamespace(repo=...), 'implementor', sha); no repo writes):
- Real repo: `git ls-tree -r --name-only 908266c | grep -i '\.env'` -> `.env.example`.
- Real repo output: `908266c Refused ('excluded_revision',) 1` and `b662c7a Refused ('excluded_revision',) 1` (baseline fails too, so any managed writer at the real tip is refused).
- Temp repo control: commit without secret-named file -> `<sha> ok 1`; same repo after committing tracked `.env.example` -> `Refused ('excluded_revision',) 1`.
- Code: projection.py excluded() applies secret_path() to every path component before the role branch (line ~30); project() implementor branch (line ~74) raises Refused(1,'excluded_revision') for any excluded path. layout.py:67 (validate) and :130 (_prepare) call project(...,'implementor',...), so create/status/refresh/run/remove all hit it.
- Requirement: contract round-0 Q3 "Writer secret handling stays unchanged except no tool import/copy of secret files"; Q17/R111 writer refused only for tracked entries under the two historical holdout roots, "Holdout-free current tip remains supported"; R35/R112 matching free tip create succeeds. Spec Req 3 (secret-name absence) is scoped to review and validator worktrees. docs/development.md only documents the holdout refusal for writers. Real tree has 0 historical holdout entries, so the refusal comes solely from `.env.example`.
- Severity: AC2 / R35 fail on the actual repository (writer cannot be created at the free tip); a writer that later commits a secret-named file becomes unstatusable/unremovable. BLOCKER per REVIEW.md ("an acceptance criterion fails"). Not a product decision: Q3 and Q17 settle it.

### C2 — claude-1

# Vote C2 (claude-1): REAL, severity BLOCKER, own_repro=true

Evidence:
- Code: tools/role_worktrees/projection.py (908266c), "Resolve included symlinks": `target=normpath(parent/raw); if target not in visible or excluded(target, role): raise Refused(2,'unsafe_link')`. `visible` is built from blob paths (`tree` keys), so a link whose target is a tracked directory can never be in `visible`.
- Tracked at b662c7a (git ls-tree): `120000 .claude/skills/frontend-design -> ../../.agents/skills/frontend-design`; the target is a directory with LICENSE.txt and SKILL.md (tracked, public, not excluded).
- Requirement: contract R79 refuses links to "the writer, an excluded private path, or a writable dependency directory" (exit 2); contract profile says tracked public files are retained "subject to ... safe links"; N6 says symlink targets match the commit. A relative link to a tracked public directory inside the same pinned tree is none of the refused kinds, and the materialized tree (git checkout-index, read-only) exposes nothing private.
- Own probe (git archive 908266c tools, run read-only; call project(config, role, sha) with SimpleNamespace(repo, inputs)):
  1. Temp repo with `.agents/skills/x/SKILL.md` and symlink `.claude/skills/x -> ../../.agents/skills/x`:
     `tmp-dirlink review Refused ('unsafe_link',) 2` / `tmp-dirlink validator Refused ('unsafe_link',) 2`
  2. Real repo at 908266c (read-only). As shipped it first stops on an unrelated doc-link refusal (docs/adr/0024 -> excluded implementor/ file, exit 1 missing_document_target, a separate candidate). With only that check neutralised in my scratch copy:
     `real-head review Refused ('unsafe_link',) 2` / `real-head validator Refused ('unsafe_link',) 2`
  So the real repository cannot publish review/validator trees even after the other defect is fixed; AC5/AC6/AC18 cannot be met at the real head.
- (Control with a file symlink not completed: probe error in my fixture, not relevant to the claim; the code path reading `visible` explains why file targets pass.)
- Severity: BLOCKER is right (an acceptance criterion fails on the real repo; no input choice avoids it). Test gap confirmed in the claim (fixtures only /outside and self-cycle). Secondary non-UTF-8 symlink blob remark not tested by me.
### C2 — claude-2

VOTE C2 (claude-2): REAL, severity BLOCKER, own_repro=true

Evidence:
- Code (908266c tools/role_worktrees/projection.py, "Resolve included symlinks"): target = normpath(parent/raw); `if target not in visible or excluded(...)` -> Refused(2,'unsafe_link'). `visible` is built from tree blob paths only, so a link whose target is a tracked directory never matches.
- Real tree: `git ls-tree -r 908266c` shows 120000 `.claude/skills/frontend-design` (blob content `../../.agents/skills/frontend-design`), target dir tracked (LICENSE.txt, SKILL.md). Link is also tracked at baseline b662c7a. Not excluded under any fixed exclusion.
- Contract R79/AC4/AC5/AC18 refuse links to the writer, an excluded private path, or a writable dependency dir. An in-tree public directory in the same pinned tree is none of these; N6 expects symlink targets to match the commit and docs-prerequisites say tracked public files are kept "subject to ... safe links".
- Own probe (/private/tmp/.../v-C2-2/probe.py): temp git repo, tools/ from `git archive 908266c`, config stub, tree = `.agents/skills/x/SKILL.md` + symlink `.claude/skills/x -> ../../.agents/skills/x`:
    implementor ok 3
    review Refused 2 unsafe_link
  Control, same repo with the dir link replaced by a file link `.claude/skills/y -> ../../README.md`:
    file link review ok 3
  So only the directory-target link triggers the refusal; the writer path is unaffected.
- Reachability: the real repo carries exactly this link, so review and validator create/refresh exit 2 at the real head; AC5/AC6 (and the real two-reader acceptance run) cannot pass. Tests only cover /outside and self-cycle links (R79/R80), so this is untested.
- Severity: BLOCKER is justified (no reader tree can be published for this repository); not a security hole, a functional refusal of a safe input. Fix is to resolve directory targets (any tracked path with the target as prefix, not excluded) rather than require a blob. The side note (non-UTF-8 symlink blob -> raw UnicodeDecodeError at the .decode('utf-8')) I did not probe; it is separate and minor.

### C3 — claude-1

VOTE C3 (voter claude-1): REAL, severity BLOCKER, own_repro=true

Evidence
- tests/test_role_worktrees.py (test_legacy_and_handoff_contracts, 18 rows) and tests/test_role_worktrees_entry.py both read/copy
  .scratch/pilot-roadmap/implementor/H2-integration-handoff.md (tracked at 908266c, blob a5d9e7b; added in 0367fea, scratch commit).
- Spec req 3 / contract AC5-6 / R52 / contract line 136: review and validator trees must not contain .scratch/pilot-roadmap/implementor/.
  AC11/R70: full tools/check.py in each reader must exit 0 with zero failed/error counts. AC19: new tests are collected by the unchanged shared check.
- Own probe: `git archive 908266c` into scratch, `rm -rf .scratch/pilot-roadmap/implementor` (mimics reader tree), then
  `uv run --locked python -m pytest -q -p no:cacheprovider tests/test_role_worktrees.py -k legacy_and_handoff`
  -> `18 failed, 167 deselected in 7.97s` (all FileNotFoundError on .../implementor/H2-integration-handoff.md)
  `... tests/test_role_worktrees_entry.py`
  -> `FAILED test_R26_R71_R116_shared_and_recorded_h2_collection ... 1 failed in 0.38s` (FileNotFoundError, same path via repo.write(ROOT/name).read_bytes()).
- Reachable: the exclusion is by design, so in any reader the shared check's Python stage is non-zero; the two required reader runs (AC11/R70) cannot pass
  with H2's own tests as shipped. They pass only in the writer/control checkout. Also a test depending on an excluded private path is a test-design flaw
  against R52/R81 intent.
- Severity: BLOCKER agrees with REVIEW.md scale (acceptance criterion AC11 fails / check fails). Count 19 total (18 + 1) matches candidate.
- Did not rerun the full suite.

### C3 — claude-2

# Vote C3 (claude-2)
Vote: REAL. Severity: BLOCKER (agree with proposed).
Evidence:
- Own repro at 908266c: `git archive 908266c` extracted into scratch, then `rm -rf .scratch/pilot-roadmap/implementor` (the profile's fixed exclusion, contract "Visibility profile" / AC5 / R52 / spec req 3). The excluded file is tracked (`.scratch/pilot-roadmap/implementor/H2-integration-handoff.md`), so the reader tree will lack it.
- `uv run --locked python -m pytest -q -p no:cacheprovider tests/test_role_worktrees.py -k legacy_and_handoff` -> `18 failed, 167 deselected in 8.13s`, each `FileNotFoundError: [Errno 2] No such file or directory: '.../x/.scratch/pilot-roadmap/implementor/H2-integration-handoff.md'`.
- `pytest tests/test_role_worktrees_entry.py` -> `1 failed in 0.39s` (same FileNotFoundError; it does `(ROOT/name).read_bytes()` on that path at line 14-15).
- Code: tests/test_role_worktrees.py:311 reads the path unconditionally with `.read_text()` (no skip/exists guard); tests are required to be present and collected by the unchanged shared check in readers (G2 "Keep all source/tests/tools ... present"), so the Python stage fails in review/validator trees: AC11 (full check exit 0 in each reader) and AC19 cannot pass. Tests are non-DB, so no dbtest_lock needed.
- Reachability: the failure occurs whenever the exclusion works as specified; it passes only in the writer/control checkout. Count 18+1=19 matches the candidate.
- Not a pending-item exemption: this is a test defect, not coordinator activation/DB/approval.
### C4 — claude-1

VOTE: REAL
SEVERITY: BLOCKER (agree with proposed)

Evidence (own repro, review head 908266c, npm 11.6.2, node v25.2.1, macOS):
- tools/role_worktrees/runtime.py Runtime.prepare runs
  npm ci --prefix <gen> --ignore-scripts --userconfig=os.devnull --globalconfig=os.devnull; any CalledProcessError -> Refused(1,'dependency_setup').
- Extracted tools/package.json + package-lock.json from 908266c into my scratch dir and ran the exact flags:
    $ npm ci --prefix gen --ignore-scripts --userconfig=/dev/null --globalconfig=/dev/null
    Exit prior to config file resolving
    cause
    double-loading config "/dev/null" as "global", previously loaded as "user"
    exit=1
- Controls: same command with only --userconfig=/dev/null -> "added 1 package ... exit=0"; plain `npm ci --prefix gen --ignore-scripts --dry-run` -> exit=0. No npm_config_* env vars set. So the two-flag combination alone is the cause.
- Reachability: layout.py:22 defaults `runtime or Runtime()`; Runtime is the only production prepare implementation. `git grep "Runtime\|npm"` in tests/test_role_worktrees.py finds nothing, i.e. tests only use a stub Prepared, so real prepare is never exercised. The npm call is the only one in the diff; every create/reader refresh through the real Runtime hits it after uv sync, so no role (writer included) can be created.
- Spec link: AC18 / R67 require locked Node deps prepared before freezing each reader; AC1-3 require create to succeed. Both fail with the default runtime.
- Caveat: the failure is npm-version-dependent (11.6.2 here; the repo requires Node >=22 only), but it reproduces on the environment in use and any recent npm; fix is trivial (single config flag or an empty temp file), which does not lower severity of the defect as shipped.
### C4 — claude-2

VOTE: REAL (BLOCKER)

Evidence (own repro, head 908266c, npm 11.6.2, node v25.2.1):
- runtime.py:45-47 (git show 908266c:tools/role_worktrees/runtime.py) runs `npm ci --prefix <gen> --ignore-scripts --userconfig=/dev/null --globalconfig=/dev/null` (os.devnull for both).
- I extracted tools/package.json + package-lock.json from `git archive 908266c` into my scratch dir and ran that exact command:
    Exit prior to config file resolving
    cause
    double-loading config "/dev/null" as "global", previously loaded as "user"
  (non-zero exit; PIPESTATUS capture printed blank because of head, but npm aborted before installing)
- Same install without the two flags: "added 1 package, and audited 2 packages ... found 0 vulnerabilities".
- Runtime.prepare catches CalledProcessError and raises Refused(1,'dependency_setup'), so every prepare fails.
- Reachability: layout.py:22 uses `runtime or Runtime()` as production default; git grep over tests finds Runtime only in the layout default, tests use stub Prepared (no test exercises the real npm call).
- Requirement: AC18 (locked Node deps prepared before freezing each reader) cannot be satisfied; the create path used by AC1-3 depends on prepare.
Severity: BLOCKER agrees with proposed (the product cannot create any role worktree in an npm >= 11 environment; fix is trivial, e.g. distinct empty config files, but the defect disables the core feature). Caveat: behaviour is npm-version dependent (older npm may tolerate it), but the env used by the repo here fails.

### C5 — claude-1

# C5 vote (claude-1)

VOTE: REAL. Severity MAJOR (agree with proposed; BLOCKER is arguable, see below).

Evidence (own repro, git archive 908266c extracted to scratch v-C5-1/src, run with `uv run --locked python -I`):
- probe.py calls projection.project(cfg, role, '908266c') on the real repo tree with empty required/optional inputs:
    review REFUSED 1 missing_document_target None
    validator REFUSED 1 missing_document_target None
- Link scan over docs/*.md, README.md, GLOSSARY.md, AGENTS.md finds exactly one fixed-excluded target:
    EXCL docs/adr/0024-governed-literal-retrieval.md ../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json .scratch/pilot-roadmap/implementor/S07-r2-benchmark.json
  (projection.py:107-109 raises on `excluded(normalized, role)`; ADR line 75 holds the link; present at b662c7a too, so pre-existing.)
- cli.py:49-52 prints path only if Refused.path is set; this raise sets none (the monitored_exclusion raise does pass path=path). Operator sees only {"status":"missing_document_target","code":1}.
- Same blob (46187a0...) is already tracked publicly at .scratch/pilot-roadmap/reviews/S07-evidence/S07-r2-benchmark.json, so a docs-only retarget of the ADR link resolves it.

Why REAL rather than PRODUCT DECISION: the code matches contract R89 / "Docs prerequisites" (fixed-excluded target refuses, exit 1), and the contract plus H2-constraints 15/16/23 say fixed exclusions win and no bypass. Those rules are explicit, so intent is settled. The defect is that the delivered repository state plus tool cannot do what spec Requirements 1-3 and AC1/AC3/AC6 require on this repository: no reader worktree can be created or refreshed at any head containing that ADR link. Readers must keep "durable docs needed by the shared check" (AC6), so the fix is to retarget/remove the ADR link (docs change in H2 scope), not to relax the rule. The implementor's own handoff/real-repo demonstration (constraint 11) should have hit this.
Secondary claim (refusal names no path): real but minor; R87 says "report the concrete blocker", Q1 says "report that path/class", and the sibling refusal does carry path.

Severity note: MAJOR fits "wrong result on reachable input the contract covers". BLOCKER ("an acceptance criterion fails") is defensible since every reader AC cannot be met on the real repo, but the real acceptance run is declared pending and the fix is a one-line doc retarget, so MAJOR is reasonable.

Aside (not part of C5): the same probe shows role implementor REFUSED 1 excluded_revision at the real head, because tracked `.env.example` matches secret_path in projection.py:~70. Probably a separate candidate (writer creation also cannot run at the real head); not judged here.

### C5 — claude-2

VOTE C5 (claude-2): REAL, severity MAJOR (own_repro=true)

Evidence (review head 908266c, own probe in a git-archive extraction; read-only on the repo):
- docs/adr/0024-governed-literal-retrieval.md:75 (tracked at 908266c, and at b662c7a) links ../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json. The target is tracked, but `excluded()` treats `.scratch/pilot-roadmap/implementor` as fixed-private for review/validator (projection.py PRIVATE).
- Probe: projection.project(cfg, role, '908266c') with the real snapshot (extracted tree, `uv run --locked python`):
    review REFUSED 1 missing_document_target None
    validator REFUSED 1 missing_document_target None
  Link scan of all docs/*.md + README/GLOSSARY/AGENTS: exactly one excluded link:
    EXCL docs/adr/0024-governed-literal-retrieval.md ../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json .scratch/pilot-roadmap/implementor/S07-r2-benchmark.json
- The refusal carries no path. projection.py:108/113/115 raise Refused(1,'missing_document_target') with no path=, whereas projection.py:90 passes path=path for monitored_exclusion. cli.py prints `path` only if set, so the operator gets {"origin":"tool","status":"missing_document_target","code":1} with no document or link named.
- Contract: Docs prerequisites (line 128) / R89 say missing or fixed-excluded targets exit 1, so the refusal itself matches the contract. But R87 ("report the concrete blocker") and round-0 Q1 ("report that path/class") require the concrete conflict to be named. That is not done for this class, and it is the exact class that fires on the real repo.
- Consequence: reader create/refresh (AC3/AC5/AC6/AC11) cannot succeed for this repository at this head, and the operator cannot tell why. Resolution (retarget or drop the ADR link, or a contract change) is outside H2's range, but the missing-path defect is in H2 code and is a clear contract deviation.
- Severity: MAJOR. The refusal itself is contract-consistent, so BLOCKER (AC failure) is too strong. The missing path is a deterministic contract deviation on the reachable real-repo input. Pre-existing link: yes (verified at b662c7a). The H2 range introduced the check.
- Instances: one link in the repo; three raise sites (108,113,115) all omit path.

### C6 — claude-1

VOTE: REAL
Severity: MAJOR (AC8 "no managed tree contains either historical holdout path" is also violated, so BLOCKER is defensible; I would not go lower than MAJOR)

Evidence (own repro, review head 908266c extracted via git archive into the scratch folder, run with uv run --locked):
- Code read: tools/role_worktrees/layout.py refresh(), implementor branch runs writer_clean, `git merge-base --is-ancestor`, `git merge --ff-only sha`, `old['sha']=sha; write_json(...)`, and only then `self.status(role)` -> `validate` -> `project(...)` which raises excluded_revision. `revision()` does not check the holdout roots; the first projection check after the merge is in status. Reader/validator path (_prepare) projects first, so it is unaffected, as claimed.
- Spec: H2-contract Q17 "Refuse creation/refresh of a managed writer at any revision containing entries under either historical holdout root, exit 1 before checkout"; R111 "Exit 1 before materialization"; AC8 "No managed tree contains either historical holdout path".
- Probe (fixture from tests/test_role_worktrees.py; writer created at A, then B = A + tracked .scratch/pilot-roadmap/harness/holdout/x; layout.refresh('implementor', B)), literal output:
    REFRESH REFUSED 1 ('excluded_revision',)
    writer HEAD is b: True is a: False
    holdout file in writer: True
    record sha is a: False is b: True
    status REFUSED 1 ('excluded_revision',)
    remove REFUSED 1 ('excluded_revision',)
- So the refusal is reported (exit 1) but only after the checkout moved to the holdout-bearing commit, the holdout file is materialized in the Implementor tree, the state record holds the refused SHA, and status/remove (and run/refresh) all refuse afterward (validate re-projects HEAD), so the tool cannot retire the role.
- Test gap confirmed: test_projection_inputs[R111] only checks create, not refresh.
- Not a duplicate of R82: those rows are about ancestor/divergent targets; this one is the Q17/R111 "before checkout" ordering.
- Reachability: needs a fast-forward descendant that tracks holdout content; synthetic but legitimate input the contract names explicitly. Same class applies to any project-level refusal in the writer refresh (secret-named path, casefold/NFC collision, non-blob entry) since project() is evaluated post-merge.

### C6 — claude-2

# Vote C6 / claude-2

VOTE: REAL. Severity: MAJOR (agree with proposed). own_repro=true.

Evidence
- Code at 908266c `tools/role_worktrees/layout.py` refresh(): for implementor it runs writer_clean, `merge-base --is-ancestor`, `git merge --ff-only sha`, sets old['sha']=sha, write_json(record). The only `project()` call (via self.status -> validate) comes after the merge and record write. `_prepare` (reader and create) calls project() first, so the ordering gap is writer-refresh only.
- Requirement: contract Q17 "Refuse creation/refresh of a managed writer at any revision containing entries under either historical holdout root, exit 1 before checkout"; R111 "Exit 1 before materialization". The claim matches the text.
- Own probe (git-archive of 908266c in my scratch, repo test fixture, writer created at A, descendant B committed that adds a tracked path, then layout.refresh('implementor', B)):
  HOLDOUT (B adds .scratch/pilot-roadmap/harness/holdout/x):
    REFUSED 1 ('excluded_revision')
    HEAD moved to b: True   record sha==a: False
    .scratch/pilot-roadmap/harness/holdout/x exists in writer: True
    STATUS REFUSED 1 ('excluded_revision')
    REMOVE REFUSED 1 ('excluded_revision')
  SECRET (B adds nested/.env, same path): identical output (HEAD moved, file on disk, status/remove refused).
- Consequences: exit code is right (1) but the writer tree/branch is already advanced to the excluded revision, the holdout/secret file is materialized in the Implementor tree, the record holds the refused SHA, and validate() then refuses every later status/run/refresh/remove, so the tool cannot retire the role (manual git reset needed). This breaks the "before checkout" wording and the no-holdout-in-managed-tree invariant (AC8).
- Same class covers the other project-level refusals for the writer (secret path shown; NFC/casefold collision -> invalid_input and non-blob entry follow the same ordering by inspection; not separately run).
- Severity: reachable on a plain descendant commit, explicit contract text violated, and the result is a wedged writer with holdout content on disk. MAJOR fits "wrong result on a reachable input the spec covers"; not BLOCKER since no content is read or copied by the tool and the refusal code is returned.

### C7 — claude-1

# C7 vote (claude-1)
VOTE: PRODUCT DECISION  (if forced: MINOR, not the proposed MAJOR)

Own repro (own_repro=true): probe /private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/371f25b2-8de0-4940-8052-f614f62b2f46/scratchpad/v-C7-1/test_c7_probe.py, reusing tests/test_role_worktrees.py fixture at 908266c (synthetic repo, no DB). Literal output:
  inputs status REFUSED 1 ('drift',) / inputs refresh REFUSED 1 ('drift',) / inputs remove REFUSED 1 ('drift',) / inputs create REFUSED 1 ('drift',)
  label status REFUSED 1 ('drift',) / label remove REFUSED 1 ('drift',)
  env status REFUSED 1 ('drift',) / env remove REFUSED 1 ('drift',)
  validator status after review input change OK dict      (other role unaffected)
  revert (layout.json restored) status OK dict / remove OK dict

So the behaviour is reachable as claimed (layout.py:56-58 config_signature, :62-63 validate, :52-53 state, :173/:198).

Why not simply REAL:
- Spec says status/run/refresh "validate ... profile ... against the ready record and refuse drift" (contract ~l.144, Q5, R96/G09). The ready record's profile embeds the selected inputs/binding (config signature), so a changed layout is arguably profile drift as specified. Refresh refusing drift "rather than silently repairing it" is explicit; nothing says refresh may adopt a new input profile.
- Q5 gives the recovery: "Coordinator restores the declared state or explicitly retires/recreates a managed generation". My probe shows restoring layout.json makes status and remove succeed, so a tool-supported path exists (revert, remove, edit, create). Not a deadlock.
- G2/Q15 deliver per-round candidates/handoffs as "exact external input files" into declared external slots, so per-round delivery does not obviously require editing the required/optional/label/env lists.
- Not a silent drop of user input: it is a loud exit 1 refusal.

Why not NOT REAL:
- Two readings the spec does not settle: (a) any layout change is profile drift and the coordinator must revert/retire; (b) only source/index/permission/dependency drift should block, or at least remove (R96 lists status/run/refresh, not remove) and label-only changes (non-secret label, Q10) should not. Q5 says the coordinator "retires" a drifted generation, which reading (b) supports for remove; AC14/R63 do not mention drift for remove. Label-rename blocking remove is the weakest part of the current behaviour.
- Whether refresh should be allowed to change the selected-input profile (exact new required list at new SHA) is a workflow-intent decision, not stated.

Severity: if the owner chooses (b), the defect is an operator-ergonomics/ownership gap with a documented workaround, i.e. MINOR. MAJOR ("wrong result on reachable input the spec covers") overstates it, since no AC fails and recovery exists.

### C7 — claude-2

# C7 vote (claude-2): PRODUCT DECISION
Severity if it were real: MINOR (proposed MAJOR is too high; a documented, working recovery exists)

Evidence
- Own repro at 908266c (git archive extraction; fixture from tests/test_role_worktrees.py; review ready, then layout.json edited; probe in scratchpad v-C7-2/src/tests/test_probe_c7.py):
  input (+required handoff)  status/refresh/remove -> REFUSED 1 drift (x3)
  label rename               status/refresh/remove -> REFUSED 1 drift (x3)
  credential_env change      status/refresh/remove -> REFUSED 1 drift (x3)
  After reverting layout.json: remove -> {'role':'review','present':False}; re-edit layout + create -> present True.
  So the behaviour is reproduced as claimed, and a retire/recreate path exists (revert, remove, edit, create).
- Cited text. Round-0 Q5: "Drift yields exit 1 and not-ready status; refresh refuses drift rather than silently repairing it.
  Coordinator restores the declared state or explicitly retires/recreates a managed generation after preserving needed evidence."
  Contract line 144 / R96: status/run/refresh validate actual source/index/profile against the ready record and refuse drift.
  The code stores profile.config (config_signature) in the ready record and compares it, which is a literal reading of this.
  Nothing in spec/contract says a layout.json edit must be adopted by refresh, or that inputs may change in place.
- Two readings (intent not settled):
  A) layout.json is part of the ready record; editing it is drift; the coordinator reverts or retires/recreates (verified to work).
     Per-round inputs then cost a remove+create, and AC6/Q15 external slots (fixed external path, content not hashed) cover a
     changing phase input without editing layout. Code and docs match; no defect.
  B) layout.json is the operator's declared intent; refresh (AC3 "reapplies the role profile") should adopt a changed input list,
     and remove should always be able to retire. Then validate-before-remove/refresh on config mismatch is a defect.
- Strongest part of the claim: Q5/R96 list status/run/refresh as drift-refusing, not remove, and no tool path retires a tree that
  has drifted for non-config reasons (refuse remove drift). That is a separate, narrower question and is not what C7 reproduces.
- docs/development.md:312 and AGENTS.md only say "refuse source/index/profile/permission drift"; they do not say config edits are or are not drift.

### C8 — claude-1

# C8 vote (claude-1)
Vote: PRODUCT DECISION (behaviour reproduced; cited requirements do not settle it). Severity if real: MINOR (proposed MINOR is right).

Evidence
- Own repro (own_repro=true), git archive 908266c, fixture from tests/test_role_worktrees.py, absent review role, layout root holds only layout.json:
  PROBE run    REFUSED 1 'absent'  before ('0o755',['layout.json']) after ('0o555',['environments','layout.json','leases','outputs','sources','state'])
  PROBE remove OK {'role':'review','present':False}  same before/after (mutated, root 0o555)
  PROBE status OK {'present':False}  before == after (unchanged)
  PROBE create (unavailable sha) REFUSED 1  before == after (unchanged; fails before admission)
- Mechanism confirmed in layout.py: admission() calls initialize() when leases/ is missing (mkdir of state/leases/sources/outputs/environments, per-role dirs, chmod 0555 on sources and root); execution.run calls admission before the `absent` check; remove does too.
- Cited text: R34 (contract L189) is limited to "import / --help / status while no layout exists" -> status and help are clean, as the candidate itself says. AC14 / R64 / AC1 protect unmanaged paths, worktrees, DBs, reports, holdout; the initialized skeleton is empty tool-owned dirs inside the layout root (which must already hold layout.json). Contract L132 "validate full bounded metadata before filesystem mutation" is satisfied (Config.load runs first). No requirement text says run/remove/refused-create must leave the layout root's directory tree/mode untouched.
- Side effect is idempotent and is the same state any successful create produces (0555 root is the designed sealed state); any refused create after admission (e.g. branch_mismatch) also initializes. No managed resource, worktree, DB or lease is created.
Readings: (A) any refusal must be zero filesystem mutation, so run/remove on an absent role should check state before admission/initialize -> REAL, MINOR, small fix (read-only state() first, return absent / refuse without initialize). (B) R34 deliberately scopes the zero-mutation rule to read-only commands; lazy skeleton init on first lock-taking command is acceptable -> NOT REAL.
Spec does not pick; low stakes, so I would not block on it.
### C8 — claude-2

# C8 vote, voter claude-2

Vote: NOT REAL (behaviour reproduced; the cited requirements do not forbid it). Severity if it were real: MINOR (agrees with the proposal).

Evidence
- Own repro at review head (product code unchanged between 908266c and HEAD), probe in scratchpad/v-C8-2/test_c8.py, using the tests' own `fixture` (layout root holding only layout.json):
  - Layout.run on absent role: `before ('0o755', ['layout.json'])` / `run refused 1 ('absent',)` / `after ('0o555', ['environments','layout.json','leases','outputs','sources','state'])` / ordinary write in root -> PermissionError.
  - Layout.remove('review') on absent role: returns `{'role': 'review', 'present': False}`; same before/after as above.
  - cli `remove --layout ... --role review`: rc 0; same after-state.
  So the mechanical claim is accurate: `admission()` calls `initialize()` when `leases/` is missing, before `run`'s `absent` refusal (execution.py:48-50) and before `remove`'s `not state` return.
- The requirement claim is not supported by the text:
  - R34 (contract line 189) covers only "import the tool or request --help/status while no layout exists". The candidate itself confirms `status` is correct. R34 says nothing about run/remove.
  - AC1 says "Existing unmanaged paths and worktrees are unchanged on refusal". Initialisation creates only the tool-owned scaffolding (state/leases/sources/outputs/environments) inside the operator-supplied layout root. It touches no unmanaged path, no worktree, no DB, no holdout, no report.
  - R64/AC14 govern removing an unmanaged path, dirty writer, control checkout or another role's root: "path bytes, Git registration and external resources unchanged". None of those is affected. Scaffolding is the tool's own state, not an "external resource".
  - The remove-absent case is idempotent success (R63 "repeat exits 0"), not a refusal, so "refusals leave resources unchanged" does not apply to it.
  - The constraints' "validate full bounded metadata before filesystem mutation" is satisfied: Config.load validated layout.json before admission.
- Impact: the end state is identical to what a later `create` produces (initialize() is idempotent, same 0555 seal). The only observable difference is that a layout root that has never had a successful create is sealed early. No data, secret or worktree effect, and no contract row or AC would fail.
- At most this is a hygiene or least-surprise observation (could move the `absent` check before `initialize`). It is not a deviation from spec, contract or constraints, so it should not be a finding.

### C9 — claude-1

VOTE: NOT REAL (behaviour reproduced, but it does not deviate from the cited requirement). Severity if real: MINOR (agree with proposed).

Evidence:
- Own probe at 908266c (git archive extraction, fixture from tests/test_role_worktrees.py, controlled pool): create review role, handoff(status,'dispatch-1'), write request.txt at route['request'], then execution.run(..., 'dispatch-1'):
  request dir .../layout/outputs/review/92ebf7479fa74865930d9645a351f5a0/dispatch-1
  REFUSED ('run_id_used',) 1
  execution.run(..., 'run-1') in the same generation -> succeeded (distinct id ok .../outputs/review/<generation>/run-1)
  So the claimed behaviour is real and reachable (routing.py:15 and execution.py:53-54 share outputs/<generation>/<id>).
- Why not a defect: contract Q14 (H2-contract.md:102) says "namespace them by role generation and unique dispatch/run ID", and constraint 21 says keep outputs generation/dispatch-specific and retain old evidence. One output namespace keyed by a unique id, with exists() -> run_id_used so retained evidence is never overwritten, is the stated design. The collision only occurs when a caller reuses a dispatch id as a run id, which Q14 says must be unique. The refusal is the safe, evidence-preserving outcome (exit 1, nothing overwritten, no state change).
- R108/G21 (contract:267) requires only that a new generation/dispatch gets a unique completion path and old files cannot settle a new task; that holds (handoff/matches tests pass). The `result.md` (handoff) vs `result.json` (run) naming is not specified by any requirement as needing a relation.
- No requirement says the two id spaces must be independent. The residual point is a documentation gap (AGENTS.md/handoff do not say "dispatch_id and run_id share one namespace; use distinct ids"), which is at most MINOR/doc-only and the candidate itself caveats that.

### C9 — claude-2

# C9 vote (claude-2)

VOTE: PRODUCT DECISION (if the owner says dispatch ids and run ids must be independently choosable: REAL, MINOR; otherwise NOT REAL)
Severity if real: MINOR (agree with proposed)

Evidence
- Mechanism confirmed at 908266c: routing.py:15 uses `outputs/<role>/<gen>/<dispatch_id>/` for request.txt/result.md; execution.py:53-54 uses `outputs/<role>/<gen>/<run_id>` and refuses with run_id_used if it exists. Same namespace.
- Own probe ($SCRATCH/v-C9-2/test_c9.py, uses the repo's test fixture, controlled pool, no DB). Literal output:
  request at .../outputs/review/32d5a3ec.../dispatch-1/request.txt
  REFUSED 1 ('run_id_used',)
  other id ok; output .../outputs/review/32d5a3ec.../other-1  same parent True
  result.json exists True advertised result .../dispatch-2/result.md False   (run first, then handoff for same id: no conflict, dirs just share)
- So the collision is real but only when the caller explicitly passes the same id to `run --run-id` after the coordinator has created the handoff dir. cli.py:46 defaults to uuid4().hex when --run-id is omitted, so the default path never collides.
- Requirement text does not settle intent: contract Q14 says outputs are namespaced "by role generation and unique dispatch/run ID". That can be read as one shared id space where reuse is refused (current behaviour, run_id_used is the uniqueness guard; Q14/R108 only demand unique generation/dispatch completion paths and that old files not settle new tasks, which hold), or as two independent id spaces (then the shared directory is a composition defect). No AC/R row requires dispatch and run ids to be independent or to be equal; tools/role_worktrees/AGENTS.md and the handoff say nothing either way.
- No data loss, no secret exposure, no AC failure; the refusal is fail-closed and nothing is overwritten. Coordinator can pick distinct ids. At most a doc gap or a minor design point.

### C10 — claude-1

# Vote C10 (claude-1): REAL, MINOR, own_repro=true

Claim: docs/development.md (H2 section, lines 284-318) and tools/role_worktrees/AGENTS.md omit interfaces and policies the contract requires.

Evidence (own probes at 908266c; `git show 908266c:docs/development.md` lines 284-320 and AGENTS.md):
- Counts of terms in the H2 section: review_lead 0, outputs/ 0, sources/ 0, stdout.log 0, result.json 0, --run-id 0; "environments" and "leases" each hit once only as generic prose ("Python environments", "database leases"), and "run --" hits only as "run --locked"; no layout directory names; no `run -- COMMAND` usage, concurren 0, recover 0, stale 0. AGENTS.md: concurren/terminal/review_lead/--run-id 0 hits.
- Spec Req 1 says the tool "documents which Orca tab uses which path". AC16 says "status/docs identify each managed source path and external output path". AC19 says docs describe "terminal paths, external outputs, credentials and the permitted concurrency boundary". The docs have no role-to-terminal-to-path mapping (line 310 says only "five-terminal herdr roles.json remains read-only"). The mapping exists only in code (layout.py:109, `'review_lead' if role=='review'`).
- R17 and R73 require the installed commands, including the role database run wrapper, to be named. Line 312 lists create/status/refresh/remove. `run` appears only as "status/run/refresh refuse drift". Its syntax `run -- COMMAND` and `--run-id` (cli.py:24) are undocumented.
- R75 requires docs to state serialization within a database pool, concurrency across separate role bindings, and the shared review-pool lease. Line 312 says only "Admission and database leases fail fast". Lines 38 and 202 keep the unqualified "sequentially" rule, which is correct for a single database. The H2 section never says separate role databases may run concurrently or that the review pool shares one lease.
- Q7, R65 and R98 call for "documented coordinator recovery" of a stale lease or orphan. AGENTS.md has one sentence (verify process groups stopped before removing a stale lease). It names no lease file (leases/<role>.active.json) and no drift procedure. Docs say only "no age/PID-only reclamation". This item is the weakest of the five: a sentence exists, but the procedure is thin.

What the docs do cover: the layout.json schema, credential_env references, refusal exits, the lifecycle commands (R73), reader permissions (R74), credentials (R76) and the acceptance command (R77). The claim is an omission, not a misstatement, so items 2-4 are solid and item 5 is partial.

Severity: MINOR agrees with the proposal. REVIEW.md scale puts doc drift at MINOR. AC19 content requirements are unmet, so a strict reading could raise it, but nothing in the docs is wrong and no code behaviour is affected.

### C10 — claude-2

VOTE: REAL (own_repro=true)  Severity: MINOR (see note)

Evidence (git blobs at 908266c, extracted to scratchpad/v-C10-2/):
- Contract AC19: "docs/development.md describes setup, refresh/remove, terminal paths, external outputs, credentials and the permitted concurrency boundary". R17: docs and module instructions "name the installed commands" incl. "role database run wrapper". R75: docs "accurately state serialization within a database pool and concurrency across verified separate role bindings, including the shared review-pool lease". AC16: status/docs identify each managed source path and external output path. Q7/R65/R98: "documented coordinator recovery" for stale lease/orphan.
- Probe: extracted docs/development.md lines 284-322 (H2 section) and counted terms (case-insens.): "--run-id"=0, "concurren"=0, "review_lead"=0, "sources/"=0, "outputs/"=0, "stdout.log"=0, "result.json"=0, "pool"=0, "recover"=0, "stale"=0, "Orca"=0, "terminal"=1 (only "five-terminal herdr roles.json"). The only "run --" hits are `uv run --locked`; no `run -- COMMAND` documented.
- Line 312 lists only "create, status, refresh, remove"; cli.py:23-27 defines `run` and `--run-id` (git show 908266c:tools/role_worktrees/cli.py). `run` appears only incidentally ("Reader status/run/refresh refuse ... drift", "Managed commands propagate ... exits").
- layout.py:109 status emits lease path and terminal ('review_lead' for role review), but no doc states the role->terminal->source->output mapping or the external layout directories.
- Lines 38 and 202 ("Run ... sequentially against one database", "Run PostgreSQL suites sequentially") remain unqualified, and the H2 section never states that separate verified role DBs may run concurrently or that review hunters/voters share one lease. Not wrong for an unconfigured DB, but R75/AC19 require the boundary to be stated.
- tools/role_worktrees/AGENTS.md: only recovery text is "Coordinator recovery must verify all recorded process groups have stopped before removing a stale lease"; names no lease file/procedure. Acceptable-ish for R98 prose, but weak; items 1-4 stand alone.
- The H2 section is accurate where it speaks (no misstatement found); the defect is omission of contract-required content.

Note on severity: REVIEW.md scale says MINOR = "doc drift that misstates behaviour" and BLOCKER = "an acceptance criterion fails". Strictly, AC19/R17/R75 content requirements are unmet (omission, not misstatement), docs-only fix. I accept MINOR as proposed; a stricter reading could argue MAJOR/AC19-fail, but the coordinator/real acceptance items are separately pending.

### C11 — claude-1

# Vote C11 (claude-1)

Vote: REAL
Severity: MINOR (agree with proposed). Docs content itself is accurate; this is only a test-gap.

Evidence:
- tests/test_role_worktrees.py:309-324 at 908266c: test_legacy_and_handoff_contracts is parametrized over R17-R19, R73-R77, R117 (plus others). Its only docs assertion is `'H2' in (ROOT/'docs/development.md').read_text()` (line 314). The other asserts read the implementor handoff for words coordinator/rollback/validator-vote.md/unchanged/layout.json. Rows R18/R26/R33/R117 also check 'SMI_TEST_DATABASE_URL' in tests/conftest.py and 'timeout-minutes: 30' in checks.yml (not docs). R27 checks PROTECTED_CHANGE.
- git grep over tests/test_role_worktrees*.py: the only reference to docs/development.md is that line 314, plus a file copy in test_role_worktrees_entry.py (no content assert).
- Own probe: extracted docs/development.md at 908266c, replaced the whole "## H2 managed role worktrees" section (line 284 on) with the single word "H2". Result: len 47420 -> 41628; 'H2' in stripped: True (test assertion still passes). Strings 'refresh', '65,536', 'idle', 'review pool', 'H2_REVIEW_DB' all absent from stripped text. So the R18 bounds, R73 command names, R74 idle-only refresh, R75 shared review lease and R76 env-reference names are not asserted by any test.
- Contract rows R73-R77 require docs to "accurately state" these; R18 requires 65,536/16, schema=1 repeated in docs. The current docs section (lines 284-318) does contain them, so there is no live drift: the gap only lets future drift pass.
- REVIEW.md lists "tests that pass because they assert the implementation's own reading instead of the spec" as a finding class, so it qualifies, but with low impact (MINOR).

### C11 — claude-2

# C11 vote (claude-2)
Vote: REAL
Severity: MINOR (agree with proposed)

Evidence
- tests/test_role_worktrees.py:308-324 at 908266c: test_legacy_and_handoff_contracts is parametrized over R17,R18,R19,R26..R33,R73-R77,R86,R117, and its only docs-related assertion for every row is `'H2' in (ROOT/'docs/development.md').read_text()` (line 314) plus keyword presence (coordinator, rollback, validator-vote.md, unchanged, layout.json) in the implementor handoff, not in docs. R18/R26/R33/R117 add only 'SMI_TEST_DATABASE_URL' in tests/conftest.py and 'timeout-minutes: 30' in the workflow (these check the unchanged-CI half of R18, not the docs content).
- Grep of tests at 908266c: no other test reads docs/development.md for H2 content (test_role_worktrees_entry.py only copies the file into a controlled repo; test_h1_* docs checks target H1 text).
- Contract rows R73-R77 (H2-contract.md lines 229-233) require docs to accurately state create/refresh/inspect/remove, idle-only refresh, per-database leases incl. shared review-pool lease, env-var-name credential references, DIRTY_TREE/paired-run workflow; R18 requires roles/schema=1/65,536 bytes/16 depth. The tests assert none of these.
- Own probe (python, git show 908266c:docs/development.md): replaced the whole "## H2 managed role worktrees" section with the single word "H2". Result: `H2 in stripped: True` (so the line-314 assertion passes). The section as shipped does contain create/refresh/65,536/schema_version/H2_REVIEW_DB, but none are asserted. Note "idle" does not appear literally in the section (prose may say it differently), further showing nothing pins R74 wording.
- Mitigation / why only MINOR: contract says equivalent accurate prose is allowed and sentence equality is not required, so exact string tests are not mandated; the docs content is present and accurate on read. The gap is test strength (docs could regress silently), not a behavioural defect. Did not run the test (not DB-touching, but reproduction is logical: assertion is trivially true).

### C12 — claude-1

# C12 vote (claude-1)

Vote: PRODUCT DECISION. Severity if real: MINOR (matches the proposed one).

Evidence (own probes at 908266c via git show / git grep only, no code run):
- The factual claim is true. `git show 908266c:tools/role_worktrees/acceptance.py | grep -n -i "acquisition|distinct|lock|probe"` matches only line 61 (the `--locked` uv flag). The evidence dict (lines ~72-87) holds schema_version, candidate_sha, base_sha, run_id, overlap_witness, runs (counts, stages, log/frames hashes) and complete. No lock-probe outcome is stored.
- But the probe is not skipped. `execution.run` -> `database.lease` -> `helper()` calls `database.distinct()` over all three real connections before it prints `{"ready":true}` and before any child launches. That does the three-key positive acquisition plus the fourth-connection negative control on review.
- A failed probe cannot yield complete=true. `run` raises Refused, so `results[role]` has no events.jsonl, `load_frames` raises OSError, and `complete=False`. A complete=true record therefore implies both roles passed the probe. This is the L4 "enforced implicitly" point, and I agree with it.
- Spec text is silent on recording it. AC19 and Q21 say acceptance "supplies real lock separation"; R116 says it "must prove actual locks and both full overlapping suites"; G4 says "verify ... through actual connections". The G5/R70 lists of retained artifacts (logs, framing/counts, child IDs, times, identities) do not name lock acquisition booleans. R69 is a verification row for the probe, and `tests/test_role_worktrees.py:286-287` covers `distinct()` with fixtures. "Retained as evidence" in the candidate is the hunter's gloss, not contract text.
- docs/development.md says the driver "supplies H2's separate real lock/paired-full-check evidence", which is ambiguous about an explicit artifact.

Two readings:
(a) Lock separation must appear as an explicit, auditable field in the retained evidence ([true,true,true] / false). Then C12 is a real MINOR gap in what a later reader can verify from the JSON.
(b) The per-run lease probe is a mandatory precondition and complete=true proves it. Then there is no defect and the driver already "proves actual locks".
Nothing in the spec or constraints picks between them. The gap only affects auditability; behaviour is safe and fails closed.

### C12 — claude-2

VOTE: NOT REAL (if the panel treats it as real, MINOR is the right severity)

Evidence:
- Own probe at 908266c: `git grep -n -c "acquisition\|distinct\|lock" -- tools/role_worktrees/acceptance.py` gives 1 match, which is only `uv run --locked`. So the evidence JSON does not record a lock-probe outcome. That part of the candidate is accurate.
- The cited requirements do not say the probe outcome must be written into the acceptance evidence.
  - AC10 requires actual connections with separate lock namespaces: the same key acquirable in all three databases, and a second connection to one database refused. It says nothing about retention.
  - AC19 says only that "acceptance supplies real lock separation". R116 says "it must prove actual locks and both full overlapping suites".
  - R69 expects acquisitions=[true,true,true], a fourth review acquisition=false, and locks released.
  - "Retained" appears only in R70, and it covers full logs, events and identities of the two suites. The candidate's "retained as evidence" for the probe is not in the contract.
- The probe is performed for real on the acceptance path. Every managed `run` goes through `database.lease` and `database.helper`, which calls `distinct()`. Its sequence is: hold one key on all three connections (require true), try a fourth review-DB connection (require false), then unlock. Failure raises Refused('database_not_separate') or 'database_probe_invalid' and the helper returns 1.
  - `lease()` then raises Refused(1,'database_unavailable') before any child starts.
  - `accept()` turns that Refused into a result with code 1, which sets complete=False.
  - The shared-check suites that acceptance records therefore cannot complete unless the real probe passed. `distinct()` also has a controlled unit test (tests/test_role_worktrees.py:286-287).
- The gap is an audit-trail gap, not a behaviour difference. The acceptance record shows complete=true only on that implicit path. A reader who wants the [true,true,true]/false outcome in the evidence file has to infer it. I would call that a weak spec-intent nit, not a deviation from AC10, AC19 or R116.

Severity if real: MINOR.
Own repro: true (the grep and code-path reading above; I ran no database probe).

### C13 — claude-1

# C13 vote (claude-1)

VOTE: NOT REAL (if it were real, MINOR at most; proposed MAJOR is wrong)

Evidence
- Own probe (git archive 908266c, temp repos, projection.project(review)): every listed case reproduces literally. Refused(1,missing_document_target) for `[x](b.md "Title")`, `[x](b_(1).md)`, fenced `[x](nonexistent.md)`, inline-code `[text](path)`, `[x](/docs/b.md)`, `[x](b.md?plain=1)`, `[x](b.md\n)`, `[x](B.md)`, NFD cafe link to NFC path; invalid UTF-8 doc -> raw UnicodeDecodeError. Controls (plain, <my file.md>, ../, ., http:) -> OK.
- But the claim's "Expected" is wrong. Contract (Docs prerequisites, AC6/R89) says to "include the pinned tracked targets of local durable-document links ... missing or fixed-excluded targets refuse ... not a docs-check bypass", and "docs stage unchanged". The repo's definition of a local durable-doc link is tools/check_docs.py:18-24, which uses the identical regex `\]\(([^)]+)\)`, the same `<>`/`#`/`:\d+`/unquote handling, and `read_text()`. projection.py deliberately mirrors it.
- My own run of check_docs() at 908266c on the same docs: it reports "Broken link" for all 7 syntactic cases (b.md "Title", b_(1, nonexistent.md in fence, `path` in inline code, /docs/b.md, b.md?plain=1, b.md\n). So a tree with such a doc already fails the unchanged docs stage; the reader refusal adds no new false refusal on any tree that could pass the shared check. Invalid UTF-8 likewise makes check_docs read_text() raise.
- Case/NFC: the contract says Git spelling/bytes stay exact and NFC+casefold is for exclusion comparison only (collisions refuse, exit 2). Exact-byte target resolution against tracked paths is "pinned tracked targets". `B.md` or NFD links only resolve on case-insensitive/normalizing filesystems, and fail docs-check on Linux CI. No requirement says resolution must fold.
- Invalid UTF-8: the refusal is still exit 1 (unavailable) with no traceback leak under CLI; no spec row requires a classed kind for this, and it is the same failure as the docs check.
- Residual: optional hardening (catch UnicodeDecodeError -> classed Refused) is a nicety, not a spec deviation.

### C13 — claude-2

# C13 vote (claude-2)

Vote: NOT REAL (if anything, the invalid-UTF-8 traceback is a MINOR robustness nit, not the claimed MAJOR)

Evidence:
- Own probe (scratch v-C13-2/probe.py, temp git repos, projection.project at 908266c): reproduced the candidate's observations literally. docs/a.md with `[x](b.md "Title")`, `[x](b_(1).md)`, fenced `[x](nonexistent.md)`, inline `[text](path)`, `[x](/docs/b.md)`, `[x](b.md?plain=1)`, `[x](b.md\n)`, `[x](B.md)`, NFD cafe link to NFC path -> Refused('missing_document_target'); bad UTF-8 -> raw UnicodeDecodeError; plain, <my file.md>, directory -> OK.
- But the claimed expectation is wrong. projection.py:101-103 deliberately reuses the repo's own shared-check link grammar: tools/check_docs.py:18 uses the identical `re.findall(r"\]\(([^)]+)\)", ...)`, `.strip("<>").split("#")`, `unquote`, `:\d+$` strip. Own probe p2.py running check_docs on the same docs/a.md variants: title, parens (`b_(1`), fence, inline, abs, query and newline each yield "Broken link in docs/a.md: ..." exactly as the projection does. So a durable doc containing any of these already fails the shared check (tools/check.py docs stage) in the writer tree; no tree that passes the check can be refused by the projection for these reasons. Contract Docs prerequisites: "pinned tracked targets of local durable-document links ... missing ... refuse publication with exit 1, not a docs-check bypass" - matching the docs-check's notion of a link is the stated intent, and R89/G02 says docs stage unchanged. No spec/contract text requires a more precise Markdown parser than the shared check.
- Case/NFD rows: Git paths are exact bytes (contract N6: published bytes/spelling unchanged); a link `B.md` to `b.md` is broken in Git/Linux CI and only passes check_docs on case-insensitive APFS. Refusing is defensible, not a defect; the "NFC+casefold" use in the module is for exclusion comparison only ("comparison only" per contract Fixed exclusions).
- Invalid UTF-8 doc: check_docs.read_text() would also crash on it; the doc is already invalid for the shared check. Unreachable with a check-passing tree; at most a MINOR uncaught-exception-to-exit-1 style nit.
- Reachability in a real tree: all trigger docs fail the shared check first, so no false refusal of a legitimate tree.

### C14 — claude-1

# Vote: C14 (claude-1)

VOTE: REAL
Severity: MINOR (proposed MAJOR; MAJOR is defensible for the holdout cases, see below)
own_repro: true

Evidence
- Reproduced at 908266c (git archive of tools/ in my scratch, probe /private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/371f25b2-8de0-4940-8052-f614f62b2f46/scratchpad/v-C14-1/probe.py). Temp git repo + layout.json, `Config.load(root)`. FS is APFS, case-insensitive (`Path(str(repo).upper()).exists()` is True).
- Literal output:
  holdout=exact repo -> Refused 2
  holdout=repo upper-case alias -> ACCEPTED
  holdout=exact root -> Refused 2
  holdout=root upper alias -> ACCEPTED
  holdout=inside exact repo -> Refused 2
  holdout=inside repo, alias -> ACCEPTED
  root exact inside repo -> Refused 2
  root alias inside repo -> ACCEPTED
  external exact inside repo -> Refused 2
  external alias inside repo -> ACCEPTED
- Cause: model.py `overlap()` (a == b / is_relative_to) and `root.is_relative_to(w)`, `external.is_relative_to(w)` compare path strings; `absolute()` only lstat-checks symlinks and never canonicalises case, so the same directory spelled differently passes.
- Requirement: contract Q13 "Reject ... overlapping/symlinked placements with exit 2"; R107/G20 "Roots overlap source/control/output/holdout ... Invalid placement exits 2"; R14 "two spellings resolve to the same actual directory ... alias refuses"; AC8 holdout outside every registered worktree. The exact spelling is refused, the alias is not, so the stated rule is not met on a reachable platform (macOS default, the project owner's own).
- Contract Q2 allows NFC+casefold only for component exclusion, not for containment; it does not authorise the gap.
- Severity reasoning: input is operator-authored layout.json, and needs a case-differing spelling, so it is a rare reachable input (MINOR on the REVIEW.md scale). It defeats the holdout-outside-checkout guard (AC8), which is why MAJOR is arguable. I did not separately probe NFC/NFD, nor the R14 lifecycle destination path; the claim as written (four config-load sites) is confirmed.

### C14 — claude-2

# C14 vote (claude-2)
Vote: REAL. Severity: MAJOR (borderline MINOR: needs a case-variant spelling in operator-authored layout.json; fails closed on case-sensitive FS).

Evidence (own probe, git archive 908266c extracted, `Config.load` on a temp repo+layout; macOS APFS, `Path(str(repo).upper()).exists()` -> True):
exact holdout=repo            Refused 2
exact holdout=repo/sub        Refused 2
alias holdout=REPO            LOADED OK   (expected Refused 2)
alias holdout=REPO/sub        LOADED OK
exact holdout=root            Refused 2
alias holdout=ROOT, ROOT/sub  LOADED OK
exact external input in repo  Refused 2 ; alias (REPO/x)     LOADED OK
exact external in holdout     Refused 2 ; alias (H/x)        LOADED OK
exact layout root inside repo Refused 2 ; alias REPO/lay     LOADED OK
Cause: model.py `overlap`/`is_relative_to` compare Path strings lexically, no realpath/case/NFC normalization; absolute() only lstat-rejects symlinks, which does not catch case aliases.
Requirement: AC8 (holdout outside every registered worktree incl. control), Q13 (reject overlapping placements exit 2), AC14 (overlapping roots), R14 (two spellings of the same directory -> alias refuses). Contract's NFC+casefold rule (Q2) is only for excluded path components, so it does not license this gap, and nothing says case aliases are accepted.
Caveats: hunter's four sites reproduce as claimed (I did not separately probe :154 vs :163 line numbers or NFC/NFD). Input is operator-authored, not attacker input; impact limited to a misconfigured holdout/roots passing validation on case-insensitive filesystems. Existing test R10/R15/R107 only uses exact spellings.

### C15 — claude-1

VOTE: NOT REAL  (if it were real I would rate it MINOR, not MAJOR)
Candidate C15, voter claude-1, own_repro=true

Evidence
- R101/G14 (contract line 260) covers "credential-looking token passed as metadata/extra argv". The CLI argv surface is --layout, --role, --sha, --run-id and the command after `--`. I probed each at 908266c with my own script:
  - status --layout password=x -> exit 2, fixed {"origin":"tool","status":"invalid_input","code":2}
  - create --sha postgresql://u:p@h/d -> exit 2, same fixed message
  - run --run-id password=x -- true -> exit 2, same fixed message
  - tests/test_role_worktrees.py::test_R100_R101_no_launch_or_credential_echo already covers token-as-extra-argv.
- The candidate's surface is not argv. It is `inputs.*.required/optional` in the operator-authored layout.json. The tool's AGENTS.md calls layout.json "operator-supplied", and model.py's docstring calls these "Bounded non-secret layout inputs". The operator wrote the string there, and the tool does not read or accept a secret from any caller.
- The entries are repo-relative path names. `password=hunter2` is a legal filename, and no spec or contract line says path-list entries must be screened for credential-looking text. Q10 "Invalid metadata is exit 2 even if it resembles a DSN" applies to metadata names (credential_env, label). Those are regex-limited, as the candidate itself notes, so they are covered.
- My probe: Config.load accepts optional=['password=hunter2'] and the value is echoed through status. A `postgresql://u:p@h/d` entry is refused (exit 2) anyway, because the `//` fails the Path round-trip check. So there is no DSN-shaped leak.
- The "required -> exit 1 instead of 2" part is wrong. A missing required input exits 1 by contract (Q1: "Missing required targets/inputs ... refuse with exit 1"). That is the correct code for an absent path, not a deviation.
- No AC13 breach. The tool does not write secret values, accept them as arguments, or open credential files. Echoing a string the operator placed in its own config file is not secret exposure.

The most this shows is a defence-in-depth inconsistency with absolute(), which tests path-shaped fields for credential-looking text. That is low-impact and not a spec-required behaviour.

### C15 — claude-2

VOTE: NOT REAL (severity if it were real: MINOR, not MAJOR)

Evidence
- Own repro at 908266c (git archive extraction, fixture from tests/test_role_worktrees.py, layout.json edited):
  optional=['password=hunter2'] -> create ok; `status` rc 0 and prints "inputs": {"optional": ["password=hunter2"], ...}; state/review.json does not contain the token (False).
  required=['password=hunter2'] -> create Refused(1,'missing_input'); CLI status then prints {"present": false} (no echo).
  So the hunter's mechanics are accurate: the string is accepted and echoed by status. It is NOT persisted to state (only echoed from config).
- But the cited requirement does not cover this. R101/G14 (contract row 260) is "credential-looking token passed as metadata/extra argv" and the tests exercise --layout and run argv; both exit 2 and echo nothing (test_R100_R101_*, test_cli_and_paths R101). The contract CLI-secrecy bullet says "Invalid metadata is exit 2 even if it resembles a DSN": that governs metadata that is invalid under its own rules (bad label/name/shape), which must not be echoed. 'password=hunter2' is a perfectly valid relative tracked-path name under the inputs rules (non-empty, relative, no '..', no control chars). No requirement says a valid relative path must be screened by a credential heuristic.
- layout.json is operator-authored, external, non-secret config ("Bounded non-secret layout inputs"); secret values come only from caller env (AC13). Echoing the operator's own non-secret path text to the operator is not secret exposure, and rejecting such names would reject legitimate tracked filenames.
- absolute() applies the DSN/password test to absolute-path fields only; extending it to relative path lists is a design preference, not a spec requirement. The required-case "exit 1 instead of 2" is just the normal missing_input outcome for a nonexistent required path.
- roles.json strings echoed via status['terminal'] are existing-format handle/where/agent fields the contract (Q12) says to preserve unchanged; likewise not a requirement breach.
- If a reviewer insists the intent is "no credential-shaped text anywhere in output", that is at most a MINOR hardening request on operator-owned config.

### C16 — claude-1

# C16 vote (claude-1)

VOTE: REAL
SEVERITY: MINOR (agree with proposed)
own_repro: true

Evidence
- Requirement: AC13 "accepts secret values as command arguments" is forbidden; R101/G14 "Credential-looking token passed as ... extra argv -> exit 2, no launch". Neither text enumerates the token set, so the screen is a heuristic; the claim is that the heuristic has gaps in the very domain the tool handles (libpq/PostgreSQL).
- Code at review head: execution.py run() rejects argv only on `'postgresql://' in a`, `'postgres://' in a` (case-sensitive substrings) or `re.search(r'\bpassword\s*=',a,re.I)`. model.absolute() uses the same predicate.
- Own probe (scratch v-C16-1/p.py): called execution.run(stub_layout,'review',['echo',ARG],'r1') with a stub layout whose admission() raises Refused(1,'absent'). Output differs by whether validation passed. Validation passing shows as the stub's config=None AttributeError (i.e. execution got past the screen to config.root):
  'PGPASSWORD=x'                          -> passed screen (AttributeError on config.root)
  'DB_PASSWORD=x'                         -> passed screen
  'my_password=x'                         -> passed screen
  'PostgreSQL://u:pw@localhost/db'        -> passed screen
  'postgresql+psycopg://u:pw@localhost/db'-> passed screen
  'password=x' / 'PASSWORD = x' / '--password=x' / 'host=h user=u password=x' -> Refused(2,'invalid_input')
  'tests/test_x.py::test[password=1]'     -> Refused(2,'invalid_input')  (false match, reproduced)
- Cause: `\b` does not fire between `_`/letter and `p` (underscore and letters are word chars), so PGPASSWORD / *_password=... slip through; scheme test is case-sensitive and does not cover driver-suffixed schemes.
- Reachable: yes, via `manage_role_worktrees run -- <argv>`; the screen is the only guard.

Severity rationale
- Limited impact: argv is the caller's own command; the tool does not echo or persist argv (result.json/ownership carry no argv), so no leak through tool output/state; PGPASSWORD is the libpq env name and Q10 limits accepted DSN forms. Defence-in-depth gap plus a narrow false-positive (pytest ids containing `password=`), no data loss or isolation break -> MINOR. Not a product decision: a conventional credential-name pattern (`\w*password\s*=`, case-insensitive `postgres(ql)?(\+\w+)?://`) is the obvious reading of "credential-looking token".

### C16 — claude-2

VOTE: REAL (narrow, hardening-grade)
SEVERITY: MINOR (agree with proposed)
own_repro: true (predicate-level; I did not drive run() end to end)

Evidence:
- Code at 908266c: execution.py:43 rejects an argv token only if it contains 'postgresql://' or 'postgres://' (case-sensitive substring) or matches re.search(r'\bpassword\s*=', a, re.I). model.py:83 (absolute()) uses the identical test.
- Contract R101/G14: "Credential-looking token passed as metadata/extra argv -> Exit 2 fixed sanitized diagnostic; ... no launch." The contract does not enumerate shapes, so "credential-looking" is judged by reasonableness.
- My probe (v-C16-2/p.py, same predicate verbatim):
  'password=x' REJECTED; 'postgresql://u@h' REJECTED
  'PGPASSWORD=x' passes; 'DB_PASSWORD=x' passes; 'my_password=x' passes  (no \b between letter/underscore and "password")
  'PostgreSQL://u:pw@h/db' passes (scheme match is case-sensitive; RFC 3986 schemes are case-insensitive)
  'postgresql+psycopg://u:pw@h/db' passes (driver-qualified DSN, common in this Python stack)
  'tests/test_x.py::test[password=1]' REJECTED (false positive: a legitimate pytest node id exits 2)
- The tests only cover 'postgresql://SYNTHETIC' and 'password=SYNTHETIC' (tests/test_role_worktrees.py:366), so the gap is untested.
- Reachability: any extra argv token reaches this screen, so the misses are reachable. Impact is bounded: an accepted token is passed to the child argv and is not written to state or output (the run record carries no argv echo), so this is a screening-completeness gap rather than a state/log leak.
- Caveat: a denylist heuristic can never be exhaustive. PGPASSWORD=, case-variant and +driver URIs are the clearly credential-looking misses; the pytest-id false positive is cosmetic and arguably an acceptable cost of a conservative screen.

### C17 — claude-1

VOTE: REAL (severity MINOR; proposed MAJOR is too high)
Evidence:
- tools/role_worktrees/cli.py at 908266c: `run(layout,args.role,command,args.run_id or uuid.uuid4().hex)`. `--run-id` defaults to None, so an explicit '' (falsy) is indistinguishable from absent and is replaced by a uuid.
- execution.run (execution.py:41) validates run_id with `[A-Za-z0-9_-]{1,64}` and refuses with exit 2, so '' would be refused if passed. cli.py bypasses that. `--sha ''` and `--layout ''` are refused exit 2 (absolute() rejects empty; sha is checked with `is not None`), so `--run-id ''` is inconsistent with them.
- Own repro (git archive 908266c, cli.run stubbed with a recorder, Layout/Config stubbed; probe in v-C17-1/p.py):
  '' rc 0 ['fc21fc74a10d4a58a42c7d69446e0c43']
  'ok-id' rc 0 ['ok-id']
- REVIEW.md line 10 lists "explicit user input silently dropped or overridden by default" as a finding class, so it counts.
- Severity: the REVIEW.md scale puts MAJOR at a wrong result on a reachable input the spec covers, and MINOR at a rare reachable input. Neither the contract (Q14) nor the ticket states that an empty --run-id must be refused. The substituted id is still a unique valid run id and is reported in the result JSON, so Q14 identity agreement holds. The input is rare and no data is lost. That is MINOR. The fix is `args.run_id if args.run_id is not None else uuid...`.
### C17 — claude-2

VOTE: REAL (severity MINOR; proposed MAJOR is too high)

Evidence:
- Code at 908266c tools/role_worktrees/cli.py:46: `run(layout,args.role,command,args.run_id or uuid.uuid4().hex)`. Parser default is None, so only absent means "generate"; but `or` also swallows an explicit empty string.
- Own probe (v-C17-2/p.py; cli.run/Layout/Config.load stubbed, real argv parsing and absolute() layout check, layout = realpath temp dir):
  '' rc 0 run_id passed: ['7a20c66f103f46009ad9eb9cefd50105']
  'ok-id' rc 0 ['ok-id']
  (execution.run itself would refuse '' with exit 2 via regex [A-Za-z0-9_-]{1,64}, but it never sees '' because cli replaces it.)
- Inconsistent with sibling flags: --sha '' / --layout '' are refused exit 2 (absolute() rejects empty; sha is validated downstream), so an explicit empty value is invalid input elsewhere but silently overridden here.
- REVIEW.md line 10 ("Explicit user input silently dropped or overridden by derived or default behaviour") applies literally. Spec/contract do not define --run-id empty behaviour; Q14 (dispatch/wait agree on exact path/identity) is only indirectly relevant.
- Reachable: a caller passing `--run-id "$ID"` with ID unset gets a random id; its own wait path built from the empty/intended id would not match the real output dir (the id is in the JSON result, which limits damage).
- Severity: no data loss, uniqueness and output isolation preserved, id is reported in the result, fix is a one-line `is None` check. MINOR.

### C18 — claude-1

VOTE: REAL
Severity: MINOR (agree with proposed)
own_repro: true

Evidence:
- Probe: $S/v-C18-1/probe.py (temp git repo, valid roles.json, layout.json written with json.dumps so a lone surrogate is the escape "\ud800"). Control "ok" loads and CLI status exits 0. Control with a control char (\x01) in holdout exits 2 invalid_input, so the exit-2 path works for other bad strings.
- Literal output at 908266c (CLI = tools/manage_role_worktrees.py status --role review):
  holdout    | lib: UnicodeEncodeError code=None | cli: 1 '' '{"origin":"tool","status":"unavailable","code":1}'
  repo       | lib: UnicodeEncodeError code=None | cli: 1 '' '{"origin":"tool","status":"unavailable","code":1}'
  roles_file | lib: UnicodeEncodeError code=None | cli: 1 '' '{"origin":"tool","status":"unavailable","code":1}'
  external   | lib: UnicodeEncodeError code=None | cli: 1 '' '{"origin":"tool","status":"unavailable","code":1}'
  ctrl-holdout | lib: Refused code=2 | cli: 2 '' '{"origin":"tool","status":"invalid_input","code":2}'
- Cause: model.py absolute() calls Path.lstat() inside try catching only OSError/RuntimeError; a surrogate str raises UnicodeEncodeError (a ValueError), which Config.load does not map. The CLI's catch-all (cli.py:54) turns it into the operational exit 1. Library callers of Config.load get the raw UnicodeEncodeError.
- Requirement: contract Q11 (invalid encoding / wrong shapes exit 2, no traceback), AC15, R24 (invalid input emits 2, operational 1). A lone surrogate in a metadata string is invalid encoding of external state; it should be exit 2.
- Why only MINOR: reachable only via a hand-authored layout.json containing a \ud800 escape; fails closed, no traceback, no mutation, no secret echo; only the exit class (1 vs 2) and the library exception differ. All four instances listed in the candidate reproduce (credential_env/label/inputs relative paths use regex/ord checks and are not affected as far as tested via the same path; not probed).

### C18 — claude-2

VOTE: REAL (severity MINOR, agrees with proposed), own_repro=true

Evidence:
- Own probe ($B/v-C18-2/probe.py, temp repo + layout.json, CLI `tools/manage_role_worktrees.py status --layout L --role review`). Layout.json string fields set to a path containing JSON "\ud800" (lone surrogate):
  ctl (valid layout)  -> exit 0 {"present": false, "role": "review"}
  holdout             -> exit 1 {"origin":"tool","status":"unavailable","code":1}
  repo                -> exit 1 {"origin":"tool","status":"unavailable","code":1}
  roles_file          -> exit 1 {"origin":"tool","status":"unavailable","code":1}
  inputs.review.external -> exit 1 {"origin":"tool","status":"unavailable","code":1}
  holdout with NUL byte (control) -> exit 2 invalid_input (same field class, correctly refused)
- Library: `absolute('/tmp/h\ud800')` raises raw UnicodeEncodeError (model.py:82-96 only catches OSError/RuntimeError around lstat; Path.lstat encodes via fsencode).
- Mechanism: UnicodeEncodeError is a ValueError subclass, so cli.py:54 generic handler maps it to exit 1 "unavailable" (no traceback, no mutation, no secret echo).
- Note: lone surrogates in U+DC80..U+DCFF are surrogateescape-encodable and are NOT affected (those gave exit 2 via other checks); only e.g. U+D800 style ones trigger it. Real argv with undecodable bytes uses surrogateescape, so the CLI --layout path isn't the reach; layout.json escapes are.
- Spec: Contract Q11 ("reject ... invalid encoding ... with exit 2 and no traceback"), R24 (invalid input emits 2, operational 1), AC15 (wrong-shape/invalid input exit 2). A syntactically valid JSON string that cannot be a filesystem path is invalid input, not operational unavailability; the sibling NUL case already gets 2. Reachable via hostile layout.json content.
- Impact limited: wrong exit class/status code only; fails closed, no traceback, no side effects, so MINOR. Fix is adding UnicodeError to the except at model.py:94 (exit 2).

### C19 — claude-1

# Vote C19 (claude-1)
Vote: REAL. Severity: MINOR (agree with proposed).

Evidence (own repro at review head, run in place, read-only):
- `mkfifo $S/layout/layout.json; timeout 8 uv run --locked python -B tools/manage_role_worktrees.py status --layout $S/layout --role review </dev/null` -> rc=124 (no output).
- Same with `create` -> rc=124.
- Control: empty regular `layout.json` -> `{"origin": "tool", "status": "invalid_input", "code": 2}` rc=2, so the hang is specific to the FIFO.
- Cause confirmed in code: model.py read_json does `os.open(path, O_RDONLY|O_NOFOLLOW)`, which blocks on a FIFO with no writer, before the `S_ISREG` check. cli.py `exists()` is true for a FIFO, so status does not take the "present: False" shortcut.
- Contract: Q12 requires a regular non-symlink file, and AC15 says bad input exits 2. A FIFO is not a regular file, so the intended result is exit 2, not an indefinite block. The S_ISREG check is clearly meant to cover this but runs after the blocking open (O_NONBLOCK would fix it).
- Reachability: needs a hostile or accidental FIFO in a layout dir the operator controls, so it is a local DoS of the tool only. No mutation, no secrets. Hence MINOR.
- I did not separately probe state/<role>.json or roles.json, but they go through the same helper.

### C19 — claude-2

VOTE: REAL (claude-2, C19). Severity: MINOR (agree with proposed). own_repro=true

Evidence:
- Code at 908266c, tools/role_worktrees/model.py read_json(): `os.open(path, os.O_RDONLY | os.O_NOFOLLOW)` is called before the `S_ISREG(os.fstat(...))` check. Opening a FIFO O_RDONLY without O_NONBLOCK blocks until a writer appears, so the regular-file check is never reached. cli.py runs `(location/'layout.json').exists()` first (true for a FIFO), then Config.load -> read_json.
- Spec: Q12 requires roles.json to be a regular non-symlink file; R11 and AC15 require invalid input to exit 2 with no hang. A hang with no exit is a deviation.
- Own repro (repo checkout, read-only, plus a `git archive 908266c` extraction):
  mkfifo $S/lay/layout.json
  timeout 8 uv run --locked python -B tools/manage_role_worktrees.py status --layout $S/lay --role review  -> rc=124 (no output; killed by timeout)
  Same rc=124 from the archive copy with PYTHONPATH set.
  Direct call of read_json() on a FIFO named roles.json -> rc=124.
- All instances confirmed: one helper reads layout.json, state/<role>.json and roles.json.
- Reachability is narrow: someone must plant a FIFO inside the operator-owned layout directory. No data loss or secret exposure; the command can be killed. That fits MINOR (rare reachable input).
- Fix is simple: open with O_NONBLOCK (or lstat/S_ISREG before open), then fstat check.

### C20 — claude-1

# C20 vote (claude-1)
Vote: REAL. Severity: MINOR (agree with proposed).

Evidence
- Contract line 61: "Fixed exclusions ..., interrupted reviews, earlier votes and other role lessons override selection." R83: "earlier votes ... forbidden siblings absent"; "forbidden selection exits 2".
- projection.py:38 excludes only basenames {claude-votes.md, validator-vote.md, votes.md} under reviews/. REVIEW.md:40 lists "earlier review/validation/vote files" as skip paths.
- Tracked earlier votes at 908266c include .scratch/pilot-roadmap/reviews/H1-r4/votes/C1-claude-1.md ... C8-claude-2.md (16 files, a directory of votes with other names).
- Own probe (uv run -I, calling projection.excluded at the review head, in place, read-only):
  review    reviews/H1-r4/votes/C1-claude-1.md  False
  validator reviews/H1-r4/votes/C1-claude-2.md  False
  review    reviews/H2-r0/vote-validator.md     False
  review    reviews/H1-r4/claude-votes.md       True
  review    reviews/H1-r1/validator-vote.md     True
  => real tracked earlier-vote files escape the "override selection" exclusion; only three literal basenames are caught.
- Consequence: if a layout author lists such a file in required/optional, project() does not raise excluded_selection (exit 2) and the file is delivered to a blind reader. Without explicit selection default-deny still hides it, so reachability needs a coordinator layout error; hence MINOR, not higher. The point of the override layer is exactly to catch that error.
- Fix direction: exclude anything under reviews/**/votes/ and vote-pattern names (vote*/ *-vote*.md / *votes*), or deny by directory.
### C20 — claude-2

# C20 vote (claude-2)
Vote: REAL. Severity: MINOR (agree with proposed). own_repro=true.

Evidence:
- projection.py:38 at 908266c excludes under reviews/ only basenames {claude-votes.md, validator-vote.md, votes.md}. Contract profile (H2-contract.md:61, :140) says "earlier votes ... override selection" and R83 requires "forbidden siblings absent".
- Own probe (excluded(path, role), run in place with uv run --locked python -I; probe at scratchpad/v-C20-2/p.py):
  review    reviews/H1-r4/votes/C1-claude-1.md  False
  review    reviews/H2-r0/vote-validator.md     False
  review    reviews/H1-r4/hunter-votes.md       False
  review    reviews/H1-r4/claude-votes.md / validator-vote.md / votes.md  True
  (validator role: identical)
- 28 vote-named tracked paths exist under reviews/ at HEAD, including the real reviews/H1-r4/votes/C*-claude-*.md directory layout, so the hard-coded 3-name set does not cover the repo's own earlier-vote naming; only the legacy names are fixed-excluded.
- Reachability limited: reviews/ is default-deny, so a vote file shows only if the layout author lists it in inputs required/optional (selection then passes excluded() instead of exit 2) or it is pulled in as a durable-doc link target. Tests (test_role_worktrees.py R83) only cover reviews/old/claude-votes.md.
- Hence a precedence-guard gap behind an explicit coordinator selection, not default exposure: MINOR.

### C21 — claude-1

VOTE: REAL (narrowed), severity MINOR (proposed MINOR is right)

Evidence:
- Contract "Interfaces touched" (H2-contract.md:289): "Lifecycle status uses schema version 1 and source SHA/path, role, read-only flag, output path and a non-secret database label." Literal text requires the status output to carry schema version 1.
- Code at 908266c, tools/role_worktrees/layout.py status(): returns {'role','present','ready','database','sha','read_only','paths','generation','label','credential_env','profile','inputs','lease','terminal'}. No 'schema_version'. cli.py prints this dict as-is (json.dumps(result)), so create/refresh/status JSON have none.
- Own repro (git archive 908266c, absent form): `manage_role_worktrees.py --layout <empty> --role review status` printed `{"present": false, "role": "review"}`, rc=0. No schema_version. (Present form checked by reading code; building a full layout was not needed because the dict literal is unconditional.)
- Contrast: state file (layout.py:148), run result.json/returned result (execution.py:86), routing.handoff (routing.py:16) all emit schema_version:1. So only the lifecycle CLI status/create/refresh output omits it.
- Reading ambiguity: R78 ("Lifecycle emits external state schema_version=1") is satisfied by the state file, so only the contract Interfaces sentence supports the claim. It does so literally.
- The "run child/signal results lack status" half is weak/NOT REAL: run results carry origin:'child'|'signal', code, signal; Q9 and R100 require that the status "distinguishes origin without argv echo", which origin does. Only the launch_failure stdout return has status. Q9's "explicit signal status" is plausibly met by origin:'signal' plus signal:N. Also note the launch_failure stdout dict lacks schema_version while its result.json has it (minor inconsistency).
- Impact: consumers cannot version-detect status output; no wrong behavior today. Low risk, easy fix. MINOR.

### C21 — claude-2

# C21 vote (claude-2)

VOTE: REAL (narrowed to the lifecycle part; the run-result part is NOT REAL)
SEVERITY: MINOR (agree with proposed)

Evidence:
- Contract "Interfaces touched" (H2-contract.md:289): "Lifecycle status uses schema version 1 and source SHA/path, role, read-only flag, output path and a non-secret database label." The other items in that list are all emitted output fields, so the schema version reads as one of them. R78 (line 234) separately covers the external state file, which does carry it.
- layout.py status() at 908266c returns {role, present, ready, database, sha, read_only, paths, generation, label, credential_env, profile, inputs, lease, terminal}. There is no schema_version.
- The absent form in cli.py is {'role':..., 'present': False}, also without it.
- create()/refresh() return status(), so they share the gap.
- The state file (layout.py:148), routing.handoff (routing.py:16), the run result.json (execution.py:86) and the ownership records all emit schema_version 1. Only the lifecycle stdout JSON omits it, so the contract's "version 1" is not visible to a status consumer.
- Run-result part is NOT real:
  - execution.py:86-89 child/signal results carry schema_version:1, origin ('child' or 'signal'), code (128+N for signals) and a 'signal' number. Q9 asks for "explicit signal status that distinguishes tool refusal from child failure", and origin:'signal' with a signal field does that.
  - Tool refusals use origin:'tool' with status; launch failure carries status:'launch_failure'.
  - A literal 'status' key on child/signal results is not required by Q9, so that sub-claim is wrong.
- Tests (tests/test_role_worktrees.py:303,356,369) assert origin/code, not status keys. Nothing in the spec or docs pins a status key.
- Impact is a cosmetic or consumer-versioning gap. No safety or secret exposure and nothing breaks, hence MINOR. The word "uses" is slightly ambiguous (emit vs consume), which is why I did not vote BLOCKER or MAJOR.
- Reproduction: own_repro=false for execution. I verified by reading the 908266c source (git show) rather than running a lifecycle probe, since the omission is a static property of the returned dict literals.

## Machine-readable votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C15","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C15","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C16","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C16","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C17","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C17","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C18","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C18","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C19","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C19","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C20","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C20","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C21","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C21","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":false}
```
