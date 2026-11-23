# H3 round 1 — merged candidates

Review head: `ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f`.
Baseline: `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`.
All four fresh lenses completed; authorized scheduling was three concurrent hunters plus L4 when a slot opened.
No decided-findings list exists. No prior votes or plan-gate material were used.
Thirteen hunter findings merge into twelve candidates: the two here-document reports form C2.
C7 and C8 retain separate identities: C7 drops already-collected choices during union resolution; C8 loses them earlier through lexical-scope conflation.
All proposed severities below are the hunters' proposals; this file contains no votes.

## C1 — Entry parsers are skipped by module-name restrictions

- Lens(es): L1.
- Hunter IDs: H3-R1-L1-1.
- Tag (primary): spec-intent.
- Class tags (all): spec-intent, test-gap.
- Proposed severity: BLOCKER.
- File:line at review head: `tools/docs_freshness.py:618`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py`, exit 128, literal output:
  `fatal: path 'tools/docs_freshness.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L1-1

- Class: spec-intent, test-gap
- Severity: BLOCKER
- Location: `tools/docs_freshness.py:618`
- Expected: Contract AC4 Command defines parser files as the program's entry file and imported repository Python files. The resolution corpus expressly includes `examples/` and Python test-support files. A Python script's entry file need not have an importable dotted module name. Its declared subcommands and options must be checked against that parser, including when another unrelated parser declares the option. H3 requirement 1 requires missing documented commands/options to fail.
- Actual: `_parse()` skips a Python file entirely when `_module_name()` returns `None`. This discards parsers for `examples/build.py`, `tests/support/build.py`, and `tools/build-tool.py`. Each accepts the missing subcommand `gone`, and each accepts `--foreign` declared only by an unrelated `tools/other.py`; both mentions correctly fail with the identical entry source under `tools/build.py`.
- All instances found: the shared skip at lines 617–619 affects entry scripts outside `src/`/`tools/`, including corpus-covered `examples/` and test-support paths, and scripts whose file/directory components fail `IDENT_RE` (e.g. a hyphen). The resulting empty facts flow through `parser_facts()` at lines 786–788 and `command()` at lines 1211–1238. These are one class, not separate findings.
- Reproduction: `l1_probe.py` creates temporary indexed synthetic repositories under the dispatch output, with identical entry parser source defining `--enabled` and subcommand `build`, plus an unrelated parser defining `--foreign`. The two document spans are `python <entry> gone` and `python <entry> --foreign`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l1_probe.py entry-parser
```

Literal output:

```text
tools/build.py
exit: 1
Missing command in docs/x.md:1: "python tools/build.py gone"
Missing option in docs/x.md:2: "--foreign"
examples/build.py
exit: 0
(no failures)
tests/support/build.py
exit: 0
(no failures)
tools/build-tool.py
exit: 0
(no failures)
```

---

## C2 — Here-document delimiter whitespace changes the examined body

- Lens(es): L1, L2.
- Hunter IDs: H3-R1-L1-2, H3-R1-L2-2.
- Tag (primary): hostile-input.
- Class tags (all): spec-intent, test-gap, hostile-input.
- Proposed severity: BLOCKER.
- File:line at review head: `tools/docs_freshness.py:1094`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py`, exit 128, literal output:
  `fatal: path 'tools/docs_freshness.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L1-2

- Class: spec-intent, test-gap
- Severity: BLOCKER
- Location: `tools/docs_freshness.py:1094`
- Expected: Contract AC2(b) excludes a here-document's body through the line that equals the delimiter word. For plain `<<EOF`, ` EOF`, `EOF ` and a tab followed by `EOF` do not equal `EOF`. The `python tools/gone.py` line before the real `EOF` is body text, so it must produce no failure and exit 0. Constraint 23 also excludes here-document bodies from examined text.
- Actual: `.strip()` treats each whitespace variant as a terminator and then examines the remaining body as commands. A valid documented here-document therefore makes the docs check fail on text it must exclude.
- All instances found: the single comparison at line 1094 applies the excessive trimming to both `<<` and `<<-`. Leading spaces and trailing whitespace are incorrectly accepted for both; leading tabs are also incorrectly accepted for plain `<<`. Existing R109 tests cover exact termination and `<<-` tab stripping, but not these distinctions.
- Reproduction: each synthetic document is a `sh` fence containing `cat <<EOF`, the printed whitespace variant, `python tools/gone.py`, and the real exact `EOF`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l1_probe.py heredoc
```

Literal output:

```text
' EOF'
exit: 1
Missing command in docs/x.md:4: "python tools/gone.py"
'EOF '
exit: 1
Missing command in docs/x.md:4: "python tools/gone.py"
'\tEOF'
exit: 1
Missing command in docs/x.md:4: "python tools/gone.py"
```

### Source evidence H3-R1-L2-2

- Class: `hostile-input` (C3.2, shell parsing).
- Severity: BLOCKER.
- Location: `tools/docs_freshness.py:1094`.
- Expected: Contract AC2(b) says the lines up to the line that **equals the delimiter word** are not examined; constraint 23 excludes here-document bodies. With delimiter `EOF`, ` EOF` and `EOF ` are body lines. Conversely, with the quoted delimiter `' EOF '`, the exact line ` EOF ` terminates the body. For `<<-`, stripping leading tabs must not strip spaces.
- Actual: The comparison calls `.strip()` on the body line. It wrongly treats leading/trailing spaces as absent, then examines commands still inside the body and produces false failures. It also cannot match a quoted delimiter containing leading/trailing spaces, so it skips a real command after the terminator and returns success.
- Reproduction: Each case calls real `run()` on an isolated Git fixture. The first, second and fourth documents contain `cat <<EOF` (fourth: `cat <<-EOF`), a nonterminating space-padded `EOF` line, `python tools/gone.py`, then the real `EOF`. All should give `([], 0)`. The third document contains `cat <<' EOF '`, `body`, the exact terminator ` EOF `, then `python tools/gone.py`; it should give `Missing command in docs/x.md:5: "python tools/gone.py"` and exit 1.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/probe-l2.py heredoc
```

Literal output:

```text
heredoc-leading-space (['Missing command in docs/x.md:4: "python tools/gone.py"'], 1)
heredoc-trailing-space (['Missing command in docs/x.md:4: "python tools/gone.py"'], 1)
heredoc-quoted-space-delimiter ([], 0)
heredoc-tab-mode-space (['Missing command in docs/x.md:4: "python tools/gone.py"'], 1)
```

- All instances found: The single delimiter-comparison site at line 1094 serves both `<<` and `<<-` and every examined shell-fence language. Both operator variants, leading and trailing whitespace, and both false-failure and missed-command directions were exercised.

---

## C3 — Console entry targets need not be functions

- Lens(es): L1.
- Hunter IDs: H3-R1-L1-3.
- Tag (primary): spec-intent.
- Class tags (all): spec-intent, test-gap.
- Proposed severity: BLOCKER.
- File:line at review head: `tools/docs_freshness.py:831`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py`, exit 128, literal output:
  `fatal: path 'tools/docs_freshness.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L1-3

- Class: spec-intent, test-gap
- Severity: BLOCKER
- Location: `tools/docs_freshness.py:831`
- Expected: Contract AC4 Command requires `smi-ingest`/`smi-review` to be declared in `[project.scripts]` **and their target function to be defined**. A module-level integer or an imported module is not a defined target function. The document span `smi-ingest` must fail with `Missing command in docs/x.md:1: "smi-ingest"` for those targets.
- Actual: `console_script()` checks only membership in `bindings`, which deliberately includes assignments, classes and imports. With `smi-ingest = "pkg.cli:main"`, both `main = 5` and `import os as main` pass with exit 0. Deleting or replacing the entry function with an unrelated binding leaves stale CLI documentation green.
- All instances found: the shared implementation at lines 817–833 is used for both `smi-ingest` and `smi-review` through `_program_entries()`. The overbroad bindings originate in `_module_bindings()` at line 530.
- Reproduction: the probe indexes `src/pkg/__init__.py`, the printed `src/pkg/cli.py` definition, a project script declaration `smi-ingest = "pkg.cli:main"`, and `docs/x.md` containing the span `smi-ingest`. The actual function is a positive control.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l1_probe.py console-target
```

Literal output:

```text
'main = 5\n'
exit: 0
(no failures)
'import os as main\n'
exit: 0
(no failures)
'def main(): pass\n'
exit: 0
(no failures)
```

---

## C4 — SQL basename suffixes count as schema.sql

- Lens(es): L1.
- Hunter IDs: H3-R1-L1-4.
- Tag (primary): spec-intent.
- Class tags (all): spec-intent, test-gap.
- Proposed severity: BLOCKER.
- File:line at review head: `tools/docs_freshness.py:708; tools/docs_freshness.py:689`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py`, exit 128, literal output:
  `fatal: path 'tools/docs_freshness.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L1-4

- Class: spec-intent, test-gap
- Severity: BLOCKER
- Location: `tools/docs_freshness.py:708`
- Expected: Contract AC4 ERD entity requires a lower-snake entity to be a table **created in a `schema.sql`**. A table definition appearing only in `old_schema.sql` is not such a table. The synthetic `docs/data-model.md` entity must fail as `Missing table in docs/data-model.md:3: "phantom_table"` after the schema is renamed to `old_schema.sql`.
- Actual: schema discovery uses `endswith('schema.sql')`, so an archived or renamed SQL file such as `old_schema.sql` still establishes physical tables and their columns. The stale ERD remains green.
- All instances found: `Corpus.created_tables` line 708 (ERD existence) and `Corpus.tables` line 689 (table/column symbol resolution) both use the same suffix check rather than the exact basename.
- Reproduction: the probe indexes the printed SQL path with `CREATE TABLE phantom_table (id TEXT);` and a Mermaid `erDiagram` containing `phantom_table`. The exact `schema.sql` name is a positive control.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l1_probe.py schema-name
```

Literal output:

```text
src/pkg/schema.sql
exit: 0
(no failures)
src/pkg/old_schema.sql
exit: 0
(no failures)
```

---

## C5 — Deep inheritance crashes freshness resolution

- Lens(es): L2.
- Hunter IDs: H3-R1-L2-1.
- Tag (primary): hostile-input.
- Class tags (all): hostile-input.
- Proposed severity: BLOCKER.
- File:line at review head: `tools/docs_freshness.py:725; tools/docs_freshness.py:738; tools/docs_freshness.py:744`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py`, exit 128, literal output:
  `fatal: path 'tools/docs_freshness.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L2-1

- Class: `hostile-input` (C3.1, deep nesting).
- Severity: BLOCKER.
- Locations: `tools/docs_freshness.py:725`, `tools/docs_freshness.py:738`, `tools/docs_freshness.py:744`.
- Expected: Contract AC4 resolves inherited members and inherited constructor/dataclass parameters; AC5 and constraint 5 require that no input produces a traceback. There is no inheritance-depth exclusion or corpus-size violation here. A 1,100-class chain is valid, flat Python source, well below 8 MiB. `C1099.present` and `C1099(accepted=1)` should resolve and the standalone check should pass.
- Actual: Each inheritance traversal recurses once per base. The normal member path, normal constructor-parameter path and dataclass-parameter path each exhaust Python's recursion limit. `run()` does not catch these errors, so the actual standalone command prints a traceback, emits no freshness result and exits 1.
- Reproduction: The probe creates an isolated Git repository under the dispatch output directory, copies the real tool without modification, creates `C0` with `present` and an `accepted` constructor parameter, then defines `C1(C0)` through `C1099(C1098)`. It launches the real standalone command for each documented span. It repeats the keyword case with a chain of dataclasses whose root declares `accepted: int = 1`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/probe-l2-deep-cli.py
```

Literal output:

```text
member: exit=1, stdout='', traceback=True
RecursionError: maximum recursion depth exceeded
keyword: exit=1, stdout='', traceback=True
RecursionError: maximum recursion depth exceeded
dataclass-keyword: exit=1, stdout='', traceback=True
RecursionError: maximum recursion depth exceeded
```

- All instances found: `_members` recursive call at line 725; dataclass inheritance recursion at line 738; ordinary inherited constructor recursion at line 744. All three were exercised by the command above. No other inherited-class recursion exists in the changed tool.

---

## C6 — Option resolution discards the test-document corpus

- Lens(es): L3.
- Hunter IDs: H3-R1-L3-1.
- Tag (primary): composition-order.
- Class tags (all): composition-order.
- Proposed severity: BLOCKER.
- File:line at review head: `tools/docs_freshness.py:600`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py`, exit 128, literal output:
  `fatal: path 'tools/docs_freshness.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L3-1

- Class: composition-order
- Severity: BLOCKER (AC4 fails)
- Location: `tools/docs_freshness.py:600`; affected callers at `:1225`, `:1259-1260`, `:1288`.
- Expected: The contract's **Resolution corpus** definition includes every file under `tests/` when the checked document is under `tests/`. AC4 **Option** resolves an option when it appears as a whole option token in the text of a corpus file. Thus an option token appearing only in `tests/test_flags.py` resolves in `tests/AGENTS.md`, while remaining unresolved in `docs/x.md`.
- Actual: Name resolution observes `include_tests`, but option-token collection hardcodes `self.paths(False)` and caches one global set. The same test-document context passed to `Resolver.command` is unused for its fallback Option lookup. Valid mentions in test instructions therefore fail the docs stage.
- Reproduction command:

  ```sh
  PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l3-probes/option_context.py
  ```

  The probe creates a synthetic Git repository entirely under the output directory, with the token `test_only_name` and whole option token `--test-only-flag` only in `tests/test_flags.py`. It mentions both in `tests/AGENTS.md` and `docs/x.md`, plus `python tools/empty.py --test-only-flag` in the test instructions. `tools/empty.py` has no `add_argument` calls.

  Literal output:

  ```text
  Missing name in docs/x.md:1: "test_only_name"
  Missing option in docs/x.md:2: "--test-only-flag"
  Missing option in tests/AGENTS.md:2: "--test-only-flag"
  Missing option in tests/AGENTS.md:3: "--test-only-flag"
  exit: 1
  ```

  Expected output is only the first two lines, with exit 1. The absence of a Name failure in `tests/AGENTS.md` confirms that the same document receives the expanded corpus for Names.
- Every instance found: standalone Option spans (including slash-separated or whitespace-separated option lists), and the Option-rule fallback for repository commands with no `add_argument` call, in both inline spans and shell fences. All use the same context-free `Resolver.option` / `Corpus.option_tokens` path. No corresponding baseline behavior exists: `tools/docs_freshness.py` is new in this range.

---

## C7 — Imported subparsers discard another parser's positional choices

- Lens(es): L3.
- Hunter IDs: H3-R1-L3-2.
- Tag (primary): composition-order.
- Class tags (all): composition-order.
- Proposed severity: BLOCKER.
- File:line at review head: `tools/docs_freshness.py:1212`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py`, exit 128, literal output:
  `fatal: path 'tools/docs_freshness.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L3-2

- Class: composition-order
- Severity: BLOCKER (AC4 fails)
- Location: `tools/docs_freshness.py:1212`.
- Expected: AC4 **Command** defines parser files as the entry file and repository files reached through imports. Its subcommands include both literal `add_parser` names and literal choices of the first positional argument of a parser that has no subparsers. Constraint 24 explicitly requires the union over the entry file and imported files. A parser without subparsers retains its choices when another parser with subparsers is imported.
- Actual: `parser_facts` gathers both sets, but `Resolver.command` discards the entire `facts.choices` set whenever any gathered file has any `add_parser` call. Importing another parser turns an unchanged, documented, valid choice into `Missing command`.
- Reproduction command:

  ```sh
  PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l3-probes/parser_union.py
  ```

  The synthetic `tools/main.py` has a parser with first positional choices `("choice-command",)` and no subparsers. The probe then adds only `import tools.other`; that module has a different parser with `add_parser("parser-command")`.

  Literal output:

  ```text
  before import:
  Documentation freshness passed.
  exit: 0
  choices: ['choice-command'] subcommands: []
  after import:
  Missing command in docs/x.md:1: "python tools/main.py choice-command"
  exit: 1
  choices: ['choice-command'] subcommands: ['parser-command']
  ```

  Expected: both runs pass. The printed facts show that the valid choice is collected and then discarded at command resolution.
- Every instance found: the single global condition at `:1212` affects all recognized program forms (`smi-ingest`, `smi-review`, Python scripts/modules and their `uv run` forms), in both inline spans and shell fences, when their parser-file union contains these two legitimate parser forms. It also applies when two differently named parsers are in one file. No corresponding baseline behavior exists: this checker is new.

---

## C8 — Separate local parsers share state by variable spelling

- Lens(es): L3.
- Hunter IDs: H3-R1-L3-3.
- Tag (primary): composition-order.
- Class tags (all): composition-order.
- Proposed severity: BLOCKER.
- File:line at review head: `tools/docs_freshness.py:433`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py`, exit 128, literal output:
  `fatal: path 'tools/docs_freshness.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L3-3

- Class: composition-order
- Severity: BLOCKER (AC4 fails)
- Location: `tools/docs_freshness.py:433`; resulting exclusion at `:473` and first-positional overwrite at `:457-462`.
- Expected: Under AC4 **Command**, literal choices of the first positional argument of each parser with no subparsers contribute to the program's subcommand union. Two local variables named `parser` in different functions refer to separate parsers; a subparser on one does not remove choices from the other.
- Actual: `_FileVisitor` keys `first_positional` and `receivers_with_subparsers` only by `ast.unparse(function.value)`, across the whole file. Distinct function-local `parser` instances are conflated. A different function's `parser.add_subparsers()` causes `finish()` to remove valid choices from the first function. This defect occurs before the final union in finding H3-R1-L3-2: its `facts.choices` is already empty.
- Reproduction command:

  ```sh
  PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l3-probes/parser_scope.py
  ```

  The synthetic script contains `first()` with a local `parser` having choices `("choice-command",)` and no subparsers, and `second()` with a different local `parser` having an `add_parser("parser-command")` subcommand.

  Literal output:

  ```text
  Missing command in docs/x.md:1: "python tools/main.py choice-command"
  exit: 1
  choices: [] subcommands: ['parser-command']
  separate parsers without subparsers:
  Documentation freshness passed.
  exit: 0
  choices: [] subcommands: []
  ```

  Expected for the first scenario: `Documentation freshness passed.`, exit 0, and collected choices containing `choice-command`. In the second scenario, `first()` has a positional without choices and `second()` has a distinct local parser with choices `choice-command`; documentation instead names `wrong-command`. Expected: `Missing command in docs/x.md:1: "python tools/main.py wrong-command"`, exit 1. Actual: the first function reserves the `parser` map key with no choices, so the second parser's choices disappear and the invalid command passes.
- Every instance found: receiver spelling is used for both the first-positional map (`:457-462`) and subparser-receiver set (`:443`, `:473`) without lexical scope. Thus separate functions/methods using the same local parser variable can suppress each other's choices; an earlier function's first positional also prevents a later function's distinct parser from recording its own first positional. All recognized command forms and both inline/fenced consumers share this visitor. No corresponding baseline behavior exists: this checker is new.

---

## C9 — EvidenceError subclasses escape agreement emission checks

- Lens(es): L4.
- Hunter IDs: H3-R1-L4-1.
- Tag (primary): registry-drift.
- Class tags (all): registry-drift.
- Proposed severity: BLOCKER.
- File:line at review head: `tests/h3_registry_scan.py:75; tests/h3_registry_scan.py:156`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py`, exit 128, literal output:
  `fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L4-1

- Class: `registry-drift`
- Severity: BLOCKER (AC13(a) fails).
- Location: `tests/h3_registry_scan.py:75`, `tests/h3_registry_scan.py:156`.
- Expected: H3 contract AC13(a), its slot table, and constraint 35 require the agreement test to reject an unregistered code in the code argument of `EvidenceError` **and its subclasses** in the cost, recent-X and polling owners. H3 §Req 3 requires emitted codes to agree with their registry.
- Actual: the scanner recognizes only the three hardcoded names `EvidenceError`, `XCollectionError`, and `InterpretationFailure`. A locally defined direct or transitive subclass with an unregistered positional code yields no finding. The same unknown literal passed directly to `EvidenceError` is detected. The literal check cannot catch the unknown code because it is absent from the registry.
- All instances found: direct and transitive subclass positional calls in each of `src/smi_costs`, `src/smi_monitoring/recent`, and `src/smi_monitoring/polling`; all use the same incomplete `ERROR_CALLS` gate. Keyword `code=` arguments are separately scanned and are outside this finding.
- Reproduction: the probe copies only the five registry modules and the client API file into temporary directories under the review output, adds the indicated owner file, and calls the real `scan.clause_a` with no exceptions. For example the direct-subclass file is `from smi_ingestion.evidence import EvidenceError\nclass OwnerFailure(EvidenceError):\n    pass\nraise OwnerFailure('cost_new_code')\n`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l4-probes/registry_slots.py
```

Literal output for this class:

```text
cost EvidenceError control: ["src/smi_costs/probe.py:1: unregistered cost code 'cost_new_code'"]
cost direct subclass: []
cost transitive subclass: []
recent EvidenceError control: ["src/smi_monitoring/recent/probe.py:1: unregistered recent code 'recent_new_code'"]
recent direct subclass: []
recent transitive subclass: []
polling EvidenceError control: ["src/smi_monitoring/polling/probe.py:1: unregistered polling code 'polling_new_code'"]
polling direct subclass: []
polling transitive subclass: []
```

---

## C10 — Quoted client error keys escape agreement emission checks

- Lens(es): L4.
- Hunter IDs: H3-R1-L4-2.
- Tag (primary): registry-drift.
- Class tags (all): registry-drift.
- Proposed severity: BLOCKER.
- File:line at review head: `tests/h3_registry_scan.py:479`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py`, exit 128, literal output:
  `fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

Explicit reproduction command referenced by this evidence: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l4-probes/registry_slots.py`.

### Source evidence H3-R1-L4-2

- Class: `registry-drift`
- Severity: BLOCKER (AC13(a) fails).
- Location: `tests/h3_registry_scan.py:479`.
- Expected: H3 contract AC13(a) slot table requires checking the values of keys `code`, `retry_kind`, and `next_action` of an error object in `static/client/api.mjs`. This requirement does not exclude JavaScript string-literal property keys. H3 §Req 3 requires every emitted code to belong to the registry.
- Actual: `client_error_slots` requires the key token's kind to equal `identifier`. Quoting the keys makes an otherwise identical invalid error object invisible to the agreement check. An unknown value is also invisible to AC12's literal scan, which only searches registered spellings.
- All instances found: each of `code`, `retry_kind`, and `next_action`, with both single-quoted and double-quoted keys in `src/smi_review/static/client/api.mjs`.
- Reproduction: the same `registry_slots.py` command above appends an identifier-key control and then single- and double-quoted variants to separate copies of `api.mjs`. The single-quoted variant is `const e = {error: {'code': 'gone_code', 'retry_kind': 'gone-retry', 'next_action': 'gone-action'}};`.

Literal output for this class:

```text
client identifier control: ["src/smi_review/static/client/api.mjs:171: unregistered API code 'gone-action'", "src/smi_review/static/client/api.mjs:171: unregistered API code 'gone-retry'", "src/smi_review/static/client/api.mjs:171: unregistered API code 'gone_code'"]
client single-quoted keys: []
client double-quoted keys: []
```

---

## C11 — Marked lists in checked AGENTS documents are omitted

- Lens(es): L4.
- Hunter IDs: H3-R1-L4-3.
- Tag (primary): registry-drift.
- Class tags (all): registry-drift.
- Proposed severity: BLOCKER.
- File:line at review head: `tests/h3_registry_scan.py:571`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py`, exit 128, literal output:
  `fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

### Source evidence H3-R1-L4-3

- Class: `registry-drift`
- Severity: BLOCKER (AC13(e) fails).
- Location: `tests/h3_registry_scan.py:571`.
- Expected: H3 contract Definitions, “Checked documents,” includes every repository `AGENTS.md` (subject to the explicitly excluded roots), and AC13(e) requires a marked documented list to equal its named registry. An extra code must fail with its document and line (R60).
- Actual: the agreement test enumerates `AGENTS.md` only at the root and beneath `src`, `tools`, `tests`, and `docs`. `examples/**/AGENTS.md` is excluded even though `examples/**/README.md` is separately included. A tracked example AGENTS document with both wait codes plus `gone_wait` produces no finding; identical text in `docs/x.md` is rejected.
- All instances found: every `AGENTS.md` beneath an otherwise checked repository directory outside `src/`, `tools/`, `tests/`, and `docs/`; the concrete reproduction is `examples/demo/AGENTS.md`. Root `AGENTS.md` is included. The explicitly excluded contract roots are outside this finding.
- Reproduction: the probe creates a private Git repository under review output, tracks the document, creates its relative `CLAUDE.md -> AGENTS.md` sibling where applicable, copies the registries, and calls `scan.documented(root)` with its default enumeration.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l4-probes/documented_lists.py
```

Literal output for this class:

```text
extra code in docs control: ["docs/x.md:2: 'gone_wait' is not a code of ingestion-wait-codes"]
extra code in example AGENTS: []
```

---

## C12 — Multiline code spans expose false registry markers

- Lens(es): L4.
- Hunter IDs: H3-R1-L4-4.
- Tag (primary): registry-drift.
- Class tags (all): registry-drift.
- Proposed severity: BLOCKER.
- File:line at review head: `tests/h3_registry_scan.py:540`.
- PRE-EXISTING: no.
- Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py`, exit 128, literal output:
  `fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'`
  The affected checker/scanner did not exist at the baseline; this is newly introduced behavior in the reviewed range.
- Expected, actual, reproductions verbatim, and all instances follow in the source evidence.

Explicit reproduction command referenced by this evidence: `PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l4-probes/documented_lists.py`.

### Source evidence H3-R1-L4-4

- Class: `registry-drift`
- Severity: BLOCKER (AC13 marker rules fail; the agreement test rejects a permitted document).
- Location: `tests/h3_registry_scan.py:540`.
- Expected: H3 contract AC13 explicitly says “A marker text inside a code span ... is not a marker.” AC2(a) explicitly permits a code span to continue on subsequent lines within one block. R144 requires marker text in a code span to be ignored.
- Actual: the marker parser retains fence state but no inline-span state across lines. It tests every stripped line against the marker regex, including a line inside an open backtick span. Consequently the following complete span produces an unknown-registry error, although it contains no registry marker:

```text
`Example marker:
<!-- registry: no_such_registry -->
`
```

- All instances found: unknown-name openings, known-name openings, and closing marker-looking comments on continuation lines inside an inline code span; all pass through `MARKER.fullmatch` without checking whether the line is inside a span.
- Reproduction: use the `documented_lists.py` command above, which tracks this exact `docs/x.md` in its isolated fixture and calls the actual documented-list scanner.

Literal output for this class:

```text
marker inside multiline code span: ["docs/x.md:2: unknown registry marker 'no_such_registry'"]
known opening inside multiline code span: ['docs/x.md:2: registry marker is not closed']
closing inside multiline code span: ['docs/x.md:2: registry marker closes without an opening marker']
```
