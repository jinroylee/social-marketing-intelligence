# H3 round 1 — fresh blind votes

Each candidate was assessed by two independently started fresh agents with no inherited context.
Voter labels follow the required claude-1/claude-2 naming convention.
Agents saw their own candidate card and authorized common inputs; they were prohibited from reading other candidates, hunter reports/debates, peer artifacts and earlier votes.
Votes are reproduced below without lead adjudication. Candidate proposals remain in candidates.md; no votes were added there.

## C1 — claude-1

Source: vote-C1-claude-1.md

Candidate: C1
Voter: claude-1
Vote: REAL
Severity: BLOCKER
Own reproduction: true

Evidence:
- Contract AC4 Command requires parser facts from the entry file; it imposes no importable-module-name restriction on that file. Resolution corpus expressly includes examples and Python test-support files. Constraint 24 repeats entry-file coverage.
- At pinned HEAD ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f, tools/docs_freshness.py:617–619 discards the file before AST parsing when _module_name returns None. Lines 315–330 reject examples/, tests/, and nonidentifier path components. parser_facts therefore returns empty facts, suppressing subcommand validation and permitting unrelated option tokens.
- Independently created four indexed repositories with identical argparse entries defining --enabled and build, and an unrelated tools/other.py defining --foreign. Invoked the actual head's run(root); no source writes, database, providers, or full suite.
- Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C1-claude-1/probe.py
- Literal output:
```text
tools/build.py: checker exit=1
Missing command in docs/commands.md:1: "python tools/build.py gone"
Missing option in docs/commands.md:3: "--foreign"
entry argparse exit=2; invalid choice detected=True
examples/build.py: checker exit=0
(no failures)
entry argparse exit=2; invalid choice detected=True
tests/support/build.py: checker exit=0
(no failures)
entry argparse exit=2; invalid choice detected=True
tools/build-tool.py: checker exit=0
(no failures)
entry argparse exit=2; invalid choice detected=True
```
- Thus all three claimed skipped-entry classes reproduce. BLOCKER follows REVIEW.md because AC4 fails; the entry files are valid, parseable, corpus-covered, and present in Git. Baseline git show exits 128: the checker did not exist there.


---

## C1 — claude-2

Source: vote-C1-claude-2.md

Candidate: C1
Voter: claude-2
Vote: REAL
Severity: BLOCKER
Own reproduction: true
Evidence:
- Verified source HEAD ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f.
- AC4 Command defines parser files as the entry file plus reachable Python imports under src/tools; it does not restrict the entry to an importable module name.
- The resolution corpus explicitly includes examples and non-test_ Python test-support files. Constraint 24 requires static parser options/subcommands from the entry file.
- tools/docs_freshness.py:618 skips every path with no _module_name; that helper rejects examples/, tests/ and hyphenated Python stems. Missing parser facts disable subcommand validation and allow unrelated option tokens to satisfy the fallback.
- Independent probe creates four indexed synthetic repositories with identical entry parsers declaring --enabled and build; only unrelated tools/other.py declares --foreign.
- Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C1-claude-2/probe.py
- Literal output:
```text
tools/build.py: exit=1
Missing command in docs/x.md:1: "python tools/build.py gone"
Missing option in docs/x.md:2: "--foreign"
examples/build.py: exit=0
(no failures)
tests/support/build.py: exit=0
(no failures)
tools/build-tool.py: exit=0
(no failures)
```
- AC4 fails on reachable documented Python entry paths, meeting REVIEW.md's BLOCKER definition.

---

## C2 — claude-1

Source: vote-C2-claude-1.md

Candidate: C2
Voter: claude-1
Vote: REAL
Severity: BLOCKER
Own reproduction: true
Evidence:
- Pinned review HEAD verified: ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f.
- Contract AC2(b) excludes heredoc lines through the line that equals the delimiter word; constraint 23 excludes heredoc bodies.
- tools/docs_freshness.py:1094 applies .strip() after the optional tab stripping, changing delimiter equality for both << and <<-.
- Independently loaded the real tool and called run() on seven isolated Git fixtures under voter-C2-claude-1/. No source writes or DB access.
- Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C2-claude-1/probe.py
Literal output:
plain-leading-space (['Missing command in docs/x.md:4: "python tools/absent.py"'], 1)
plain-trailing-space (['Missing command in docs/x.md:4: "python tools/absent.py"'], 1)
plain-leading-tab (['Missing command in docs/x.md:4: "python tools/absent.py"'], 1)
dash-leading-space (['Missing command in docs/x.md:4: "python tools/absent.py"'], 1)
quoted-spaces ([], 0)
control-exact ([], 0)
control-dash-tab (['Missing command in docs/x.md:4: "python tools/absent.py"'], 1)
- The first four fixtures require ([], 0): the command is inside the body before the actual EOF terminator. Quoted-spaces requires a missing-command failure at line 5: the exact quoted delimiter ends the body, but .strip() prevents the match. Controls behave as expected.
- Both erroneous acceptance of whitespace-padded terminators and rejection of a whitespace-bearing quoted delimiter are reproduced. One comparison site causes the class across shell fence languages. The file is new relative to baseline.
- REVIEW.md defines acceptance-criterion failure as BLOCKER; AC2(b) fails on reachable shell-fence inputs.

---

## C2 — claude-2

Source: vote-C2-claude-2.md

Candidate: C2
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (13 lines):
1. Independently imported tools/docs_freshness.py at pinned HEAD ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f; called run() on six isolated tracked Git fixtures outside source.
2. AC2(b) excludes here-document lines through the line that equals the delimiter word; constraint 23 explicitly excludes here-document bodies.
3. tools/docs_freshness.py:1094 applies .strip() after optional tab removal, which changes delimiter equality and defeats quoted whitespace delimiters.
4. Probe: PYTHONDONTWRITEBYTECODE=1 python3 voter-C2-claude-2/probe.py (relative to OUT).
5. Literal output:
plain-leading-space: expected=([], 0); actual=(['Missing command in docs/example.md:4: "python tools/absent.py"'], 1); matches=False
plain-trailing-space: expected=([], 0); actual=(['Missing command in docs/example.md:4: "python tools/absent.py"'], 1); matches=False
plain-leading-tab: expected=([], 0); actual=(['Missing command in docs/example.md:4: "python tools/absent.py"'], 1); matches=False
dash-leading-space: expected=([], 0); actual=(['Missing command in docs/example.md:4: "python tools/absent.py"'], 1); matches=False
quoted-space-delimiter: expected=(['Missing command in docs/example.md:5: "python tools/absent.py"'], 1); actual=([], 0); matches=False
dash-tab-control: expected=(['Missing command in docs/example.md:5: "python tools/absent.py"'], 1); actual=(['Missing command in docs/example.md:5: "python tools/absent.py"'], 1); matches=True
6. This proves both false failures from excluded body text and a missed missing command after a genuine quoted terminator; the shared comparison affects both here-document operators.
7. BLOCKER follows REVIEW.md's scale: AC2 fails and valid documented body text makes the check fail. No database, full suite, or live provider was used.


---

## C3 — claude-1

Source: vote-C3-claude-1.md

Candidate: C3
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Contract AC4 Command requires smi-ingest/smi-review to be declared and “their target function is defined.” Constraint 3 makes AC4 resolution binding.
- At pinned HEAD ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f, tools/docs_freshness.py:831 accepts any module binding as the target; _module_bindings includes assignments and imports (:537–551).
- Independently created a Git-indexed fixture with docs/cli.md mentioning both commands, both project.scripts targeting pkg.cli:main, and src/pkg/cli.py varied below. No source-tree writes or database commands.
- Probe: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C3-claude-1/probe.py
- Literal output (also voter-C3-claude-1/repro.log):
```text
missing: exit=1; lines=['Missing command in docs/cli.md:1: "smi-ingest"', 'Missing command in docs/cli.md:2: "smi-review"']
integer: exit=0; lines=[]
module import: exit=0; lines=[]
function: exit=0; lines=[]
```
- The integer fixture is main = 5; the module-import fixture is import os as main. Neither defines a function. Both wrongly suppress required command failures through the actual run(root) entry point.
- Missing-target and real-function controls establish reachability and exclude unchecked-document or broken-fixture explanations. The same implementation affects both specified console commands.
- BLOCKER follows REVIEW.md: this directly fails acceptance criterion AC4. The checker is newly added in the reviewed range.


---

## C3 — claude-2

Source: vote-C3-claude-2.md

Candidate: C3
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
1. Contract AC4 Command requires `smi-ingest`/`smi-review` to be declared in `[project.scripts]` and their target function to be defined; constraint 3 makes AC4 binding.
2. At pinned head ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f, `tools/docs_freshness.py:831` tests target membership in module bindings, which include assignments and imports (`:530–557`).
3. Independent probe creates four Git-indexed repositories outside source, each declaring both scripts as `pkg.cli:main`, with checked `docs/x.md` containing those two command spans.
4. Probe command: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C3-claude-2/probe.py`
5. Literal output:
```text
integer: exit=0, lines=[]
imported_module: exit=0, lines=[]
function: exit=0, lines=[]
missing: exit=1, lines=['Missing command in docs/x.md:1: "smi-ingest"', 'Missing command in docs/x.md:2: "smi-review"']
```
6. Integer body is `main = 5`; imported-module body is `import os as main`; neither defines a target function. Both incorrectly pass. The real function passes and absent target fails, demonstrating that the fixture exercises command resolution.
7. This affects both recognized console entry names through the shared resolver. The checker is newly added in the reviewed range. BLOCKER follows REVIEW.md's explicit acceptance-criterion-failure rule (AC4 fails).


---

## C4 — claude-1

Source: vote-C4-claude-1.md

Candidate: C4
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- H3-contract.md AC4 (ERD entity) requires lower-snake entities to be tables created in a `schema.sql`; `old_schema.sql` has a different basename.
- Constraint 3 requires AC4 resolution and prohibits substring resolution. No constraint broadens the schema filename.
- `tools/docs_freshness.py:689` and `:708` accept any path ending in `schema.sql`, including `old_schema.sql`.
- Independent Git fixtures contain only a tracked ERD and one tracked SQL file; no allowlist, DB, provider or source-tree writes.
- Reproduction: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C4-claude-1/probe.py`
- Literal output:
```text
file=src/pkg/schema.sql; exit=0; created=['phantom_table']; tables={'phantom_table': {'id'}}
(no failures)
file=src/pkg/old_schema.sql; exit=0; created=['phantom_table']; tables={'phantom_table': {'id'}}
(no failures)
file=src/pkg/archived.sql; exit=1; created=[]; tables={}
Missing table in docs/data-model.md:3: "phantom_table"
```
- Expected for `old_schema.sql`: exit 1 and the same missing-table line as `archived.sql`. Actual: exit 0.
- Both table registries include the renamed file; the stale ERD therefore remains green. This is reachable through `run(root)`.
- BLOCKER follows REVIEW.md's explicit rule that an acceptance criterion failure is BLOCKER (AC4 fails).


---

## C4 — claude-2

Source: vote-C4-claude-2.md

Candidate: C4
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Contract AC4, ERD entity: a lower-snake entity “must be a table that is created in a `schema.sql`.”
- Contract AC4 Symbol(ii) similarly restricts table/column resolution to tables created in a `schema.sql`.
- `tools/docs_freshness.py:689,708` select any path ending in `schema.sql`, including the distinct basename `old_schema.sql`.
- Independent probe imports the pinned head's tool and calls `run(root)` on three indexed Git fixtures outside source; their only SQL file has the printed basename.
- Probe: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C4-claude-2/probe.py`.
- Literal output:
```text
schema.sql: exit=0, created_tables=['phantom_table'], tables={'phantom_table': {'id'}}
(no failures)
old_schema.sql: exit=0, created_tables=['phantom_table'], tables={'phantom_table': {'id'}}
(no failures)
migration.sql: exit=1, created_tables=[], tables={}
Missing table in docs/data-model.md:3: "phantom_table"
```
- Expected for `old_schema.sql`: the same missing-table failure and exit 1 as `migration.sql`; there is no exact-basename `schema.sql` in that fixture.
- Both affected properties register the archived file's table; the reachable stale ERD passes. This violates AC4 and meets REVIEW.md's BLOCKER criterion.


---

## C5 — claude-1

Source: vote-C5-claude-1.md

# C5 — claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (19 lines):
1. AC5 and binding constraint 5 explicitly require no traceback for any input; REVIEW.md classifies an acceptance-criterion failure as BLOCKER.
2. AC4 includes repository-base members and dataclass fields; the resolution corpus has an 8 MiB file limit and no inheritance-depth exclusion.
3. Independently generated flat, valid Python class chains in isolated Git repositories and copied the review-head checker without changes.
4. Each fixture documents only the final class's inherited member or constructor keyword; ordinary source is 29,752 bytes and dataclass source is 41,820 bytes at depth 1,100.
5. Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C5-claude-1/repro.py
6. Literal output:
```text
member depth=25 source_bytes=679 exit=0 stdout='Documentation freshness passed.\n' traceback=False
constructor depth=25 source_bytes=679 exit=0 stdout='Documentation freshness passed.\n' traceback=False
dataclass depth=25 source_bytes=922 exit=0 stdout='Documentation freshness passed.\n' traceback=False
member depth=1100 source_bytes=29752 exit=1 stdout='' traceback=True
RecursionError: maximum recursion depth exceeded
constructor depth=1100 source_bytes=29752 exit=1 stdout='' traceback=True
RecursionError: maximum recursion depth exceeded
dataclass depth=1100 source_bytes=41820 exit=1 stdout='' traceback=True
RecursionError: maximum recursion depth exceeded
```
7. Recursive inheritance edges are tools/docs_freshness.py:725 (_members), :738 (dataclass parameters), and :744 (ordinary inherited parameters); run() does not catch their RecursionError.
8. All three reported paths independently reproduce. The shallow controls pass. This new tool is absent at baseline; no DB, full suite, provider, or source-tree write was used.


---

## C5 — claude-2

Source: vote-C5-claude-2.md

Candidate: C5
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (20 lines):
1. Review HEAD is ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f; source remained unchanged.
2. AC4 requires repository-base members, inherited constructor parameters and dataclass fields to resolve.
3. AC5 says “No traceback is printed for any input”; constraint 5 repeats that guarantee.
4. The contract has no inheritance-depth exclusion; the largest generated Python file is 53,016 bytes, below 8 MiB.
5. I independently generated flat, AST-parseable chains of 5 and 1,150 classes, with the member/parameter at the root.
6. Each fixture is an isolated Git repository; its tracked README names the leaf member or constructor keyword.
7. Each launches an unmodified copy of tools/docs_freshness.py through its actual standalone CLI.
8. Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C5-claude-2/reproduce.py
9. Literal output: interpreter: 3.14.0 recursion_limit: 1000
10. member depth=5 bytes=207 exit=0 stdout='Documentation freshness passed.\n' traceback=False
11. constructor depth=5 bytes=207 exit=0 stdout='Documentation freshness passed.\n' traceback=False
12. dataclass depth=5 bytes=249 exit=0 stdout='Documentation freshness passed.\n' traceback=False
13. member depth=1150 bytes=40379 exit=1 stdout='' traceback=True
14. RecursionError: maximum recursion depth exceeded
15. constructor depth=1150 bytes=40379 exit=1 stdout='' traceback=True
16. RecursionError: maximum recursion depth exceeded
17. dataclass depth=1150 bytes=53016 exit=1 stdout='' traceback=True
18. RecursionError: maximum recursion depth exceeded
19. All claimed paths reproduce: recursive calls at tools/docs_freshness.py:725, :744 and :738 respectively; run() lets each exception escape.
20. BLOCKER follows REVIEW.md: an acceptance criterion fails; these valid references crash the required checker. Probe and full stderr/stdout are under voter-C5-claude-2/.


---

## C6 — claude-1

Source: vote-C6-claude-1.md

Candidate: C6
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Review HEAD confirmed as ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f; the checker is new relative to the baseline.
- Contract “Resolution corpus”: for a checked document under tests/, the corpus also includes every file under tests/.
- AC4 Option accepts a whole option token in a corpus file. AC4 Command delegates to Option when its repository program has no add_argument call.
- Independent fixture contains the token only in tests/test_context.py, an empty tools/runner.py, and tracked tests/AGENTS.md mentions.
- Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C6-claude-1/reproduce.py
- Literal output:
```text
TEST DOCUMENT ONLY: expected no failures, exit 0
Missing option in tests/AGENTS.md:2: "--context-only-probe"
Missing option in tests/AGENTS.md:3: "--context-only-probe"
Missing option in tests/AGENTS.md:5: "--context-only-probe"
exit: 1
WITH NONTEST DOCUMENT: expected only docs/x.md failures
Missing name in docs/x.md:1: "test_context_name"
Missing option in docs/x.md:2: "--context-only-probe"
Missing option in tests/AGENTS.md:2: "--context-only-probe"
Missing option in tests/AGENTS.md:3: "--context-only-probe"
Missing option in tests/AGENTS.md:5: "--context-only-probe"
exit: 1
```
- tools/docs_freshness.py:600 hardcodes paths(False) in option_tokens; :1259-1260 takes no document context; :1225 and :1288 use that context-free lookup.
- Reproduced standalone Option, inline Command fallback and shell-fence Command fallback. Name resolution correctly expands the corpus; non-test documents correctly reject the test-only tokens.
- BLOCKER follows REVIEW.md: AC4 fails and an otherwise valid test instruction makes the check fail. No database or full suite was run; source was not modified.


---

## C6 — claude-2

Source: vote-C6-claude-2.md

Candidate: C6
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (18 lines):
1. Head verified: ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f; docs_freshness.py is new since the baseline.
2. Contract Definitions / Resolution corpus includes every non-Markdown tests/ file for a checked document under tests/.
3. AC4 Option accepts a whole option token in a corpus file; AC4 Command uses this rule when no add_argument exists.
4. Constraints 3 and 24 preserve these resolution rules; none exempts options from the expanded corpus.
5. tools/docs_freshness.py:600 unconditionally scans self.paths(False); :1259-1260 has no document-context argument.
6. Both standalone spans (:1288) and command fallback (:1225) therefore discard include_tests.
7. Independent fixture contains test_feature_marker and --voter-test-feature only in tests/test_feature.py; tools/runner.py is pass.
8. Probe: PYTHONDONTWRITEBYTECODE=1 python3 voter-C6-claude-2/probe.py (relative to OUT).
9. Literal output:
   Missing name in docs/feature.md:1: "test_feature_marker"
   Missing option in docs/feature.md:2: "--voter-test-feature"
   Missing option in tests/AGENTS.md:2: "--voter-test-feature"
   Missing option in tests/AGENTS.md:3: "--voter-test-feature"
   Missing option in tests/AGENTS.md:5: "--voter-test-feature"
   exit: 1
   expected failures: 2
   actual failures: 5
   unexpected failures: 3

The first two failures are required. The last three incorrectly reject a standalone option, an inline repository command and a shell-fenced repository command in tests/AGENTS.md. The Name there resolves, confirming document context is available. Whitespace/slash option lists share the same standalone call. AC4 fails on reachable valid documentation, satisfying REVIEW.md's BLOCKER definition. Fixture, probe and literal output are under voter-C6-claude-2/; no DB or full suite was run.


---

## C7 — claude-1

Source: vote-C7-claude-1.md

Candidate: C7
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (19 lines):
1. HEAD independently verified: ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f.
2. Contract AC4 includes literal choices of the first positional argument of each parser without subparsers.
3. Constraint 24 requires options/subcommands to be the union across the entry file and imported repository files.
4. Source tools/docs_freshness.py:1212 instead removes all choices whenever aggregated has_add_parser is true.
5. parser_facts at :776–804 unions choices and subcommands independently, then command discards those collected choices.
6. Independent fixture: main.py defines positional choices=['inspect']; auxiliary.py defines a different parser's subcommand 'export'.
7. Only main.py's import of auxiliary.py changes between runs; documentation and the main parser stay identical.
8. Probe: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C7-claude-1/reproduce.py
9. Literal output:
```text
entry alone:

exit=0
choices=['inspect']; add_parser_names=[]
entry imports auxiliary parser:
Missing command in docs/example.md:1: "python tools/main.py inspect"
exit=1
choices=['inspect']; add_parser_names=['export']
```
10. Expected both runs to pass; actual second run fails a valid command. This directly violates AC4, warranting BLOCKER under REVIEW.md.
11. No database, full-suite run, provider call, or source mutation was used. The single global condition affects every Python/script entry resolved through this command path.


---

## C7 — claude-2

Source: vote-C7-claude-2.md

Candidate: C7
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (20 lines):
1. Review HEAD independently verified: ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f.
2. Contract AC4 includes literal choices of the first positional argument of each parser without subparsers.
3. Binding constraint 24 explicitly requires the union over entry and imported repository files.
4. tools/docs_freshness.py:471-474 already excludes choices belonging to parsers with subparsers.
5. parser_facts():790-797 retains both qualified choices and imported subcommands.
6. Resolver.command():1212 nevertheless drops all choices whenever any file contributes add_parser.
7. Independent probe: PYTHONDONTWRITEBYTECODE=1 python3 voter-C7-claude-2/reproduce.py (from OUT).
8. The fixture's tools.main defines positional choice publish; tools.secondary defines a separate archive subparser.
9. Adding only import tools.secondary preserves the actual CLI's successful execution but breaks freshness.
10. Literal probe output follows:
    before import:
    CLI exit=0, stdout='publish'
    freshness exit=0
    Documentation freshness passed.
    choices=['publish'], subcommands=[]
    after import:
    CLI exit=0, stdout='publish'
    freshness exit=1
    Missing command in docs/cli.md:1: "python3 -m tools.main publish"
    choices=['publish'], subcommands=['archive']

This violates AC4 on a reachable repository fixture, so BLOCKER follows the REVIEW.md severity definition. The same global suppression governs every program form using Resolver.command. The checker is a new file relative to the supplied baseline. Source was read-only; no database or full-suite command was run. Probe and literal output are in voter-C7-claude-2/.


---

## C8 — claude-1

Source: vote-C8-claude-1.md

Candidate: C8
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (16 lines):
- Contract AC4 Command includes literal choices of the first positional argument of each parser having no subparsers; constraint 24 requires the program's union of statically read subcommands.
- At pinned HEAD ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f, independent synthetic Git fixtures have two functions, each creating its own ArgumentParser.
- first() adds a positional filename without choices; second() adds command with choices=("valid-command",). Neither parser has subparsers.
- docs/example.md names `python tools/main.py wrong-command`; expected exit 1 because wrong-command is outside the program's subcommand union.
- Command: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C8-claude-1/repro.py`
- Literal output:
```text
same-name:
Documentation freshness passed.
exit: 0
distinct-name:
Missing command in docs/example.md:1: "python tools/main.py wrong-command"
exit: 1
```
- The second fixture changes only second()'s local variable spelling from parser to second_parser. This restores correct rejection and isolates lexical-scope conflation without relying on subparser/choices combination behavior.
- tools/docs_freshness.py:433 keys receiver by ast.unparse alone; :457-462 records only the first positional per spelling across the file. :443 and :472-474 similarly key subparser exclusion by spelling. Functions, async functions and methods all share this visitor state. AC4 fails, meeting REVIEW.md's BLOCKER definition.


---

## C8 — claude-2

Source: vote-C8-claude-2.md

Candidate: C8
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Contract AC4 Command includes literal choices of the first positional of each parser without subparsers; constraint 24 requires the union of parser facts.
- At pinned HEAD ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f, tools/docs_freshness.py:433 uses receiver spelling and :457-462 records only the first positional for that spelling across the whole file.
- :443/:473 similarly suppress choices by receiver spelling when a different scope adds subparsers.
- Independent probe: voter-C8-claude-2/probe.py; stdout: voter-C8-claude-2/probe.stdout.
- Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C8-claude-2/probe.py
- Two functions independently construct local parsers named parser. The first takes a filename without choices; the second has first positional choices=("serve",) and is the script entry parser.
- Docs name absent-command. Both parsers have no subparsers, isolating this defect from the final has_add_parser union logic.
- Literal output:
```text
same-local-name:
choices: []

exit: 0
rename-first-local:
choices: ['serve']
Missing command in docs/x.md:1: "python tools/main.py absent-command"
exit: 1
reverse-function-order:
choices: ['serve']
Missing command in docs/x.md:1: "python tools/main.py absent-command"
exit: 1
```
- Expected exit 1 for all three semantically equivalent programs. Renaming an unrelated local or reordering functions restores detection; this independently reproduces the claimed state conflation and AC4 failure.


---

## C9 — claude-1

Source: vote-C9-claude-1.md

Candidate: C9
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
1. Review HEAD is ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f.
2. AC13(a)'s cost/recent/polling slot row explicitly includes “the code argument of EvidenceError and its subclasses”; constraint 35 preserves that slot table.
3. tests/h3_registry_scan.py:75 hardcodes only EvidenceError, XCollectionError and InterpretationFailure; :156 gates positional code scanning on membership in that fixed set.
4. Independent fixture uses each real registry and a valid owner file importing EvidenceError, defining an ordinary inherited class (and a second inherited class for the transitive case), then raising it with an unknown literal code.
5. Probe: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C9-claude-1/probe.py
6. Literal output:
```text
cost/base: clause_a=["src/smi_costs/probe.py:2: unregistered cost code 'cost_new_code'"]; literal_check=[]
cost/direct: clause_a=[]; literal_check=[]
cost/transitive: clause_a=[]; literal_check=[]
recent/base: clause_a=["src/smi_monitoring/recent/probe.py:2: unregistered recent code 'recent_new_code'"]; literal_check=[]
recent/direct: clause_a=[]; literal_check=[]
recent/transitive: clause_a=[]; literal_check=[]
polling/base: clause_a=["src/smi_monitoring/polling/probe.py:2: unregistered polling code 'polling_new_code'"]; literal_check=[]
polling/direct: clause_a=[]; literal_check=[]
polling/transitive: clause_a=[]; literal_check=[]
```
7. This reproduces all three affected owners and both direct/transitive inheritance; the registered-literal checker also cannot catch the unknown spelling.
8. BLOCKER follows REVIEW.md's explicit scale because acceptance criterion AC13(a) fails. Source was read-only; no DB or full-suite run was needed.


---

## C9 — claude-2

Source: vote-C9-claude-2.md

Candidate: C9
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (16 lines):
1. HEAD verified as ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f.
2. H3-contract AC13(a)'s slot table explicitly includes “the code argument of EvidenceError and its subclasses” in cost, recent and polling owners; constraint 35 binds the checker to that table.
3. tests/h3_registry_scan.py:75 hardcodes three ERROR_CALLS; :156 checks membership without discovering locally declared subclasses.
4. Independent probe copies only the five registry modules and client api.mjs to its own fixture, then invokes the actual head's clause_a and python_literals with no exceptions.
5. Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C9-claude-2/probe.py
6. Literal output:
   cost base control: clause_a=["src/smi_costs/subclass_probe.py:2: unregistered cost code 'cost_c9_unregistered'"]; AC12=[]
   cost direct: clause_a=[]; AC12=[]
   cost transitive: clause_a=[]; AC12=[]
   recent base control: clause_a=["src/smi_monitoring/recent/subclass_probe.py:2: unregistered recent code 'recent_c9_unregistered'"]; AC12=[]
   recent direct: clause_a=[]; AC12=[]
   recent transitive: clause_a=[]; AC12=[]
   polling base control: clause_a=["src/smi_monitoring/polling/subclass_probe.py:2: unregistered polling code 'polling_c9_unregistered'"]; AC12=[]
   polling direct: clause_a=[]; AC12=[]
   polling transitive: clause_a=[]; AC12=[]
7. These are covered literal positional constructor arguments; the helper/runtime exclusions do not apply. AC13(a) fails, which REVIEW.md:27 classifies BLOCKER.


---

## C10 — claude-1

Source: vote-C10-claude-1.md

Candidate: C10
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
1. Review HEAD confirmed as ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f.
2. AC13(a)'s API slot rows require checking values of keys `code`, `retry_kind`, `next_action` in client error objects; quoted property names are not excluded. Constraint 35 retains this slot boundary.
3. `tests/h3_registry_scan.py:479` accepts only identifier tokens, rejecting quoted string keys before examining their values.
4. Independent probe copies registry definitions and actual api.mjs into voter scratch, then replaces the three values in the existing catch-path error envelope with unknown values. It compares identifier, single-quoted, and double-quoted keys.
5. Command: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C10-claude-1/probe.py`
6. Literal output:
```text
identifier clause_a: ["src/smi_review/static/client/api.mjs:161: unregistered API code 'gone_code'", "src/smi_review/static/client/api.mjs:162: unregistered API code 'gone-action'", "src/smi_review/static/client/api.mjs:162: unregistered API code 'gone-retry'"]
identifier client_literals: []
identifier emitted: {"code":"gone_code","phase":"read","retry_kind":"gone-retry","next_action":"gone-action"}
single clause_a: []
single client_literals: []
single emitted: {"code":"gone_code","phase":"read","retry_kind":"gone-retry","next_action":"gone-action"}
double clause_a: []
double client_literals: []
double emitted: {"code":"gone_code","phase":"read","retry_kind":"gone-retry","next_action":"gone-action"}
```
7. The runtime emission comes from importing each copied module in Node and invoking `createApi(...).read(...)` with a throwing fake fetch, proving the modified slot is reachable without network or DB access.
8. Both quote forms hide all three unknown emitted values from clause (a), while AC12 scans also pass. This directly fails AC13(a), which is BLOCKER under REVIEW.md's acceptance-criterion severity rule.


---

## C10 — claude-2

Source: vote-C10-claude-2.md

Candidate: C10
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
1. Contract AC13(a) requires a file/line failure for an unregistered code in a recognized slot; its table includes the values of `code`, `retry_kind`, and `next_action` in client/api.mjs error objects, without restricting property-key quoting.
2. `tests/h3_registry_scan.py:479` skips keys whose lexer kind is not `identifier`; quoted JavaScript property keys have kind `string`.
3. My independent fixture probe replaces the actual synthesized error envelope at api.mjs:161 with unknown values for all three keys; it compares identifier, single-quoted, and double-quoted spellings. It copies only registries and api.mjs outside source.
4. Command: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C10-claude-2/probe.py`
5. Literal output:
```text
identifier JS syntax exit: 0
identifier AC13(a): ["src/smi_review/static/client/api.mjs:161: unregistered API code 'blind-unknown-action'", "src/smi_review/static/client/api.mjs:161: unregistered API code 'blind-unknown-retry'", "src/smi_review/static/client/api.mjs:161: unregistered API code 'blind_unknown_code'"]
identifier AC12: []
single-quoted JS syntax exit: 0
single-quoted AC13(a): []
single-quoted AC12: []
double-quoted JS syntax exit: 0
double-quoted AC13(a): []
double-quoted AC12: []
```
6. This is the reachable catch branch used for failed requests/parses, and property-key quoting leaves the emitted object's keys unchanged. Both quote forms bypass the required check for all three recognized keys. BLOCKER follows REVIEW.md's acceptance-criterion-failure scale.


---

## C11 — claude-1

Source: vote-C11-claude-1.md

Candidate: C11
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Contract Definitions includes every repository AGENTS.md among checked documents, excluding the named roots; examples/demo/AGENTS.md is included.
- AC13(e) requires an unequal marked list to fail with its document and line; R60 specifically covers an extra code. Constraints 2, 16 and 39 corroborate this requirement.
- At pinned HEAD ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f, tests/h3_registry_scan.py:571-573 limits AGENTS enumeration to the root plus src/, tools/, tests/ and docs/.
- tests/test_h3_registries.py:326 uses scan.documented() with that default enumeration. This omission affects AGENTS.md below every otherwise checked directory outside those four roots, including examples/.
- Independent probe creates a Git-tracked fixture with copied real ingestion registry and a valid relative CLAUDE.md symlink, without source writes or database access.
- Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C11-claude-1/probe.py
- Literal output:
```text
tracked example: examples/demo/AGENTS.md
default documents: ['docs/control.md']
default findings: ["docs/control.md:2: 'gone_wait' is not a code of ingestion-wait-codes"]
explicit AGENTS findings: ["examples/demo/AGENTS.md:2: 'gone_wait' is not a code of ingestion-wait-codes"]
example-only invalid list, default findings: []
```
- The same invalid marked list is detected when explicitly supplied and silently omitted by default. This directly violates AC13(e); REVIEW.md assigns BLOCKER to an acceptance-criterion failure.


---

## C11 — claude-2

Source: vote-C11-claude-2.md

Candidate: C11
Voter: claude-2
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (13 lines):
- Contract Definitions includes every repository AGENTS.md except explicitly excluded roots; examples/ is not excluded.
- AC13(e), constraint 16, and R60 require marked lists to equal their named registry and reject an extra code with document and line.
- At pinned HEAD ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f, tests/h3_registry_scan.py:571-572 enumerates AGENTS.md only at root and beneath src/, tools/, tests/, docs/.
- tests/test_h3_registries.py:326 uses scan.documented() with this default enumeration.
- Independent fixture tracks identical lists in docs/control.md and examples/demo/AGENTS.md, with both wait codes plus gone_wait; relative CLAUDE.md sibling exists.
- Command: PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C11-claude-2/probe.py
- Exit: 0. Literal output:
```text
tracked=["docs/control.md", "examples/demo/AGENTS.md", "examples/demo/CLAUDE.md", "src/smi_ingestion/codes.py"]
default_documents=["docs/control.md"]
default_findings=["docs/control.md:4: 'gone_wait' is not a code of ingestion-wait-codes"]
explicit_example_findings=["examples/demo/AGENTS.md:4: 'gone_wait' is not a code of ingestion-wait-codes"]
```
The omission is reachable for any tracked AGENTS.md outside those four directory trees and outside the contract's excluded roots. Explicit scanning rejects the example, isolating enumeration as the cause. AC13(e) fails, which is BLOCKER under REVIEW.md.


---

## C12 — claude-1

Source: vote-C12-claude-1.md

Candidate: C12
Voter: claude-1
Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
1. Review HEAD is `ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f`; `tests/h3_registry_scan.py` is newly added since the specified baseline.
2. H3-contract.md:120 (AC13) explicitly excludes marker text inside a code span. AC2(a):29 permits a complete span across lines within one block.
3. The witness is one complete single-backtick span, with no intervening block boundary: opening backtick plus `Example marker:`, newline, marker-looking comment, newline, closing backtick.
4. `tests/h3_registry_scan.py:540-541` matches each stripped line independently; only fence state is retained, so the middle line is misclassified as a marker.
5. The real agreement caller `tests/test_h3_registries.py:326-327` calls `scan.documented()` and requires no findings. My independent fixture uses that same `documented(root)` discovery path, without monkeypatching the scanner.
6. Probe command: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C12-claude-1/probe.py`.
7. Literal output (exit 1; full traceback in `voter-C12-claude-1/probe-output.txt`):
```text
multiline_unknown: ["docs/x.md:2: unknown registry marker 'no_such_registry'"]
multiline_known: ['docs/x.md:2: registry marker is not closed']
multiline_closing: ['docs/x.md:2: registry marker closes without an opening marker']
single_line_control: []
fenced_control: []
real_marker_control: ["docs/x.md:1: unknown registry marker 'no_such_registry'"]
AssertionError: AC13 requires marker text inside a complete code span to be ignored
```
8. All three claimed forms reproduce; controls distinguish inline/fenced examples from an actual unknown marker. The acceptance criterion fails, meeting REVIEW.md's BLOCKER definition.
9. Fixtures and logs are entirely under the assigned voter directory; no DB, full suite, source writes, or provider calls were used.


---

## C12 — claude-2

Source: vote-C12-claude-2.md

# C12 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (14 lines):
1. Contract AC13 says: “A marker text inside a code span ... is not a marker.”
2. AC2(a) permits equal-backtick spans to continue across nonblank lines within one block; constraints 28 adopts AC2 span rules.
3. Each fixture uses a complete single-backtick span, with the comment on its continuation line; no block-ending line intervenes.
4. `tests/h3_registry_scan.py:541` applies `MARKER.fullmatch` to every unfenced stripped line without maintaining code-span state.
5. The actual `documented()` agreement scanner is called with an isolated `docs/x.md`; source is unchanged and no database is used.
6. Command: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/voter-C12-claude-2/probe.py`
7. Literal output:
   valid control: []
   unknown inside span: ["docs/x.md:2: unknown registry marker 'no_such_registry'"]
   known opening inside span: ['docs/x.md:2: registry marker is not closed']
   closing inside span: ['docs/x.md:2: registry marker closes without an opening marker']
   valid region plus closing inside span: ['docs/x.md:7: registry marker closes without an opening marker']
8. Expected: each case has no findings; the last includes a complete valid documented list plus a prose example.
9. All candidate variants reproduce: unknown opening, known opening and closing comments inside multiline spans. AC13 fails, meeting REVIEW.md's BLOCKER criterion.


```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
```
