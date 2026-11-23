# H3 round 1 — Validator vote (blind third voter)

role: validator · generation: fc031583170d42d8b9a5e24634c4033b · dispatch_id: H3-r1-validate

## Activation

```text
$ pwd
/Users/makinarocks/smi-h2/sources/validator/fc031583170d42d8b9a5e24634c4033b/tree
$ git rev-parse HEAD
ddb01d4ba84c4b93e5cb9ddb06e7b0677710e62f        (= pinned SHA)
$ git branch --show-current
                                                (empty: detached HEAD)
```

## Method

- Inputs read: OUT/candidates.md, OUT/inputs/* (spec, contract, constraints, neutral summary, check record, suite log), `.scratch/pilot-roadmap/harness/{REVIEW.md,templates/voter.md}`, and the product code at the review head (`tools/docs_freshness.py`, `tests/h3_registry_scan.py`, `tools/check_docs.py`, test helpers). I did not open any vote, hunt, candidate-C*, probe-directory or isolation-list path. I did not run the hunters' probe scripts.
- Own reproductions: probe scripts that I wrote in my session scratchpad (`/private/tmp/claude-501/-Users-makinarocks-smi-h2-sources-validator-fc031583170d42d8b9a5e24634c4033b-tree/7522ce6f-4893-4b99-8a5e-be6165bbdc44/scratchpad/probes/`: `fx.py`, `c1_8.py`, `c1b.py`, `c5_8.py`, `c9_12.py`). C1–C8: each probe makes a new synthetic Git repository, copies the unmodified `tools/docs_freshness.py` into it, and runs `python3 -I tools/docs_freshness.py` as a subprocess. C9–C12: each probe loads the unmodified `tests/h3_registry_scan.py` and calls `clause_a` / `documented` / `checked_documents` on a synthetic root that holds copies of the five real `codes.py` registries and the real `api.mjs`. I did not need a database. I did not rerun the full suite: the check record (`49ce4fa`, valid, `CHECK_FAILED` only from the 17 expected `PROTECTED_CHANGE` and 2 `TEST_CHANGE` diagnostics) and the run log (3769 passed) agree with the summary.
- Severity rule I applied (REVIEW.md scale). Read literally, every candidate "fails an acceptance criterion", so BLOCKER would not tell the candidates apart. I gave **BLOCKER** only when an AC fails on a contract row, on the real tree, or when the shared check fails. None of the twelve candidates does this: all contract rows still pass, and no real-tree document triggers any of them (checked per candidate below). **MAJOR** = an ordinary input that the contract explicitly covers, close to patterns that already exist in this tree. **MINOR** = a rare or contrived input.
- Root-cause classes: C7 and C8 have one root cause. The contract property "a parser that has no subparsers" is not evaluated per parser object. One class instruction covers both. Each of the other candidates has its own cause.

---

## C1 — Entry parsers skipped by module-name restrictions — REAL, MAJOR (own_repro)

Evidence. `Corpus._parse` (`tools/docs_freshness.py:617-619`) skips a file when `_module_name()` is `None`. That happens outside `src/`/`tools/` and for non-identifier names (`:314-327`). As a result, `parser_facts()` has no facts for the entry, and `command()` checks neither subcommands nor (because `has_add_argument` is false) options against the parser. Probe `c1_8.py`/`c1b.py`. The same parser source (subcommand `build`, `--enabled`) is used each time, plus an unrelated `tools/other.py` that defines `--foreign`. Spans: `python <entry> gone`, `python <entry> --foreign`:

```text
[tools/build.py]        exit=1 | Missing command … "python tools/build.py gone" || Missing option … "--foreign"
[examples/build.py]     exit=0 | Documentation freshness passed.
[tests/support/build.py] exit=0 | Documentation freshness passed.
[tools/build-tool.py]   exit=0 | Documentation freshness passed.
[src/pkg/my-cli.py]     exit=0 | Documentation freshness passed.
[scripts/build.py]      exit=0 | Documentation freshness passed.
[tests/test_cli.py]     exit=0 | Documentation freshness passed.
```

The last two (entries outside the corpus directories) are the same class. Real tree: there are no such entry scripts today (`git ls-files` shows no `examples/*.py` and no hyphenated script under `src|tools|examples|tests`).

Severity: AC4 Command says "The *parser files* of a program are its entry file and every Python file under `src/` or `tools/` that it reaches through `import`", and "A program or subcommand that does not resolve gives the kind `command`". The entry file can be any listed repository script, and for these entries the whole parser check is silently off. The input is reachable in ordinary maintenance (a new script under `examples/` or a hyphenated tool name) but is not in the tree today, so MAJOR, not BLOCKER.

**Correction instruction (C1).**
- Behaviour (binding: AC4 Command, constraint 24): for a `python`/`python3 <path>.py` program, the entry file's argparse facts are read from the listed entry file, whatever its directory or file name, under the corpus read rules (absent, not regular, >8 MiB, not UTF-8 or unparsable → no facts, no line). The imports of the entry still resolve only to Python files under `src/` or `tools/` (`module_files`). `_module_name` stays the key for module bindings and `module_files` only.
- Non-binding: parse parser facts for an entry outside the corpus lazily, for that entry path only. Do not add `examples/` or `tests/` files to `Corpus.classes`/`functions` (the Symbol rule (i) is limited to `src/` and `tools/`). A relative import in a file without a module name keeps being ignored (`visit_ImportFrom` already returns early).
- Failing regression test to commit first: `tests/test_h3_docs_freshness.py::test_c1_entry_parser_is_read_for_any_listed_script`, parametrized over entries `examples/build.py`, `tests/support/build.py`, `tools/build-tool.py`, `scripts/build.py`. Files: the entry has `p = argparse.ArgumentParser(); s = p.add_subparsers(); b = s.add_parser('build'); b.add_argument('--enabled', action='store_true')`, and `tools/other.py` has `--foreign`. Document lines 1, 3, 5: `` `python <entry> gone` ``, `` `python <entry> --foreign` ``, `` `python <entry> build --enabled` ``. Expected: exactly `missing('command', 'python <entry> gone', 1)` and `missing('option', '--foreign', 3)`, exit 1. Control: `tools/build.py` gives the same two lines (already true).
- Scope: `Corpus._parse` / `parser_facts` / `Resolver._program_entries` only. No change to the Name, Module or Symbol rules, to the corpus definition, or to the output format.

## C2 — Here-document delimiter compared after `.strip()` — REAL, MINOR (own_repro)

Evidence. `shell_commands` (`tools/docs_freshness.py:1094`) ends the body when `(body.lstrip('\t') if tabs else body).strip() == delimiter`. Probe `c1_8.py`. Each `sh` fence has `cat <<…`, a variant line, `python tools/gone.py`, then the real terminator:

```text
[<< then " EOF"]          exit=1 | Missing command in docs/x.md:4: "python tools/gone.py"   (body text examined)
[<< then "EOF "]          exit=1 | Missing command in docs/x.md:4: "python tools/gone.py"
[<< then "\tEOF"]         exit=1 | Missing command in docs/x.md:4: "python tools/gone.py"
[<<- then " EOF"]         exit=1 | Missing command in docs/x.md:4: "python tools/gone.py"
[<<' EOF ' then ' EOF ']  exit=0 | Documentation freshness passed.   (real command after the terminator missed)
[control <<EOF exact]     exit=1 | Missing command in docs/x.md:5: "python tools/gone2.py"   (correct)
[control <<- tab]         exit=1 | Missing command in docs/x.md:5: "python tools/gone2.py"   (correct)
```

Severity: AC2(b) says "the lines up to the line that **equals the delimiter word** are not examined", and constraint 23 excludes here-document bodies. Both directions are wrong: false failures, and a missed stale command. The input is synthetic: delimiter lines padded with spaces are rare in real docs, and no real-tree fence has one. So MINOR.

**Correction instruction (C2).**
- Behaviour (binding: AC2(b), constraint 23): a body line ends the here-document only when it equals the delimiter word exactly. For `<<-`, leading tab characters (only tabs) are removed first. For `<<`, nothing is removed. No other whitespace is removed on either side. The delimiter word is the quote-removed value (as today). Lines already have no line terminator after the AC2 line split. Block-quote markers stay removed as today (`_strip_quote_markers`).
- Failing regression test to commit first: `tests/test_h3_docs_freshness.py::test_c2_here_document_ends_only_at_an_exact_delimiter_line`, parametrized. (a) `<<EOF`, then ` EOF`, `EOF `, `\tEOF`, each followed by `python tools/gone.py` and `EOF` → `[]`. (b) `<<-EOF`, then ` EOF`, `python tools/gone.py`, `EOF` → `[]`. (c) `<<' EOF '`, `body`, ` EOF `, `python tools/gone.py` → `[missing('command', 'python tools/gone.py', 5)]`. Keep R109 and the `<<-` tab case passing.
- Scope: the single comparison in `shell_commands`. No change to tokenizing, operators or the Command class.

## C3 — Console-script target need not be a function — REAL, MINOR (own_repro)

Evidence. `Corpus.console_script` (`tools/docs_freshness.py:831`) accepts any module-level binding from `_module_bindings` (`:530`), which includes assignments and plain imports. Probe `c1_8.py`, with `smi-ingest = "pkg.cli:main"` and the span `` `smi-ingest` ``:

```text
[main = 5]              exit=0 | Documentation freshness passed.
[import os as main]     exit=0 | Documentation freshness passed.
[def main()]            exit=0 | Documentation freshness passed.        (control)
[absent]                exit=1 | Missing command in docs/x.md:1: "smi-ingest"   (control)
[from-import function]  exit=0 | Documentation freshness passed.
```

Real targets (`smi_ingestion.cli:main`, `smi_review.server:main`) are both `def main` (`src/smi_ingestion/cli.py:24`, `src/smi_review/server.py:117`), so the real tree is not affected.

Severity: AC4 Command says "`smi-ingest`/`smi-review` are declared in `[project.scripts]` **and their target function is defined**". A constant literal or a module object is not a function. The input is synthetic: someone would have to replace the entry function with a non-function binding of the same name. So MINOR.

**Correction instruction (C3).**
- Behaviour (binding: AC4 Command): the target resolves when the target module has a module-level `def`/`async def` with the target name. This includes defs inside the `if`/`try`/`with` blocks that `_module_bindings` already walks. A binding made only by an assignment of a literal constant (`ast.Constant`, a container display) or by `import X [as name]` is not a defined function and gives `Missing command … "<whole span>"`.
- Non-binding (the contract does not settle it; flag for the Answerer if the Implementor wants to change it): whether a re-export `from M import main` or an alias `main = other_callable` counts as a defined function. I recommend keeping both accepted (the static reading cannot see through them, and rejecting them could fail a valid re-export).
- Failing regression test to commit first: `tests/test_h3_docs_freshness.py::test_c3_console_script_target_must_be_a_defined_function`, parametrized over `src/pkg/cli.py` texts `main = 5\n` and `import os as main\n` → `[missing('command', 'smi-ingest')]`. Control `def main():\n    pass\n` → `[]`. Files: `pyproject.toml` with `[project.scripts] smi-ingest = "pkg.cli:main"` and `src/pkg/__init__.py`.
- Scope: `Corpus.console_script` (and a helper that collects module-level function names, if needed). Do not change `_module_bindings`: the Module rule (AC4 Module) correctly accepts assignments and imports.

## C4 — Any `*schema.sql` counts as `schema.sql` — REAL, MINOR (own_repro)

Evidence. `Corpus.tables` (`tools/docs_freshness.py:689`) and `Corpus.created_tables` (`:708`) use `path.endswith('schema.sql')`. Probe `c1_8.py`. The SQL file holds `CREATE TABLE phantom_table (id TEXT);`. `docs/data-model.md` has the `erDiagram` entity `phantom_table` (line 3) and the spans `` `phantom_table.id` `` and `` `phantom_table.gone_col` `` (line 10):

```text
[src/pkg/schema.sql]         exit=1 | Missing table in docs/data-model.md:10: "phantom_table.gone_col"   (control)
[src/pkg/old_schema.sql]     exit=1 | Missing table in docs/data-model.md:10: "phantom_table.gone_col"   (no line-3 failure)
[src/pkg/legacy-schema.sql]  exit=1 | Missing table in docs/data-model.md:10: "phantom_table.gone_col"   (no line-3 failure)
```

For the two renamed files, the entity and the column rule both resolve against a file that is not a `schema.sql`. The installed ERD check uses the exact name (`tools/check_docs.py:30`, `rglob("schema.sql")`). Real tree: all 20 `*schema.sql` files are named exactly `schema.sql`.

Severity: AC4 ERD entity says "must be a table that is created in a `schema.sql`", and AC4 Symbol (ii) says "a table created in a `schema.sql`". The input (an archived or renamed SQL file) is rare and synthetic here. So MINOR.

**Correction instruction (C4).**
- Behaviour (binding: AC4 ERD entity, AC4 Symbol (ii)): a schema file is a corpus file whose basename is exactly `schema.sql` (`path == 'schema.sql' or path.endswith('/schema.sql')`). Use this one test in both `Corpus.tables` and `Corpus.created_tables`. Other SQL files give no tables or columns. Name tokens from them still resolve under the Name rule (R147 is unaffected because its token is in a real `schema.sql`).
- Failing regression test to commit first: `tests/test_h3_docs_freshness.py::test_c4_only_files_named_schema_sql_define_tables`, parametrized over `src/pkg/old_schema.sql` and `src/pkg/legacy-schema.sql`, using the probe text above. Document lines: 1 fence, 2 `erDiagram`, 3 `phantom_table {`, 8 `` `phantom_table.id` ``, 10 `` `phantom_table.gone_col` ``. Expected (derived from the rules: no table exists, so the spans fall to Symbol (iii), the Name rule per part, and `phantom_table`/`id` are tokens of the SQL file): exactly `missing('table', 'phantom_table', 3, 'docs/data-model.md')` and `missing('symbol', 'phantom_table.gone_col', 10, 'docs/data-model.md')`. Control `src/pkg/schema.sql` → exactly `missing('table', 'phantom_table.gone_col', 10, 'docs/data-model.md')`.
- Scope: the two properties. Do not change the installed `check_docs` ERD check.

## C5 — Deep inheritance chain crashes the check — REAL, MINOR (own_repro)

Evidence. `_members` (`tools/docs_freshness.py:725`) and `_class_parameters` (`:738` dataclass, `:744` ordinary base) recurse once per base, and `run()` does not catch `RecursionError`. Probe `c5_8.py`. `C0` has `present` and `__init__(self, accepted=1)`, then `C1(C0)` … `C<n-1>(C<n-2>)`. The dataclass chain `D0..` has `accepted: int = 1`:

```text
[member depth 200]           exit=0 | Documentation freshness passed.
[init kw depth 200]          exit=0 | Documentation freshness passed.
[dataclass kw depth 200]     exit=0 | Documentation freshness passed.
[member depth 1100]          exit=1 | TRACEBACK: RecursionError: maximum recursion depth exceeded
[init kw depth 1100]         exit=1 | TRACEBACK: RecursionError: maximum recursion depth exceeded
[dataclass kw depth 1100]    exit=1 | TRACEBACK: RecursionError: maximum recursion depth exceeded
```

Severity: AC5 says "No traceback is printed for any input" (constraint 5 has the same rule), and the traceback stops the whole check. But an inheritance chain of 1,000 or more classes is a contrived synthetic input that no real file comes near. So MINOR. (If the leads read the AC5 "any input" clause as making every traceback a BLOCKER, the reproduction still stands.)

**Correction instruction (C5).**
- Behaviour (binding: AC4 Symbol (i) and the keyword rule, AC5): base-class traversal is iterative, with an explicit stack and a visited set by class identity. The results stay the same as today's recursive order. `_members` gives the union over all reachable repository bases. `_class_parameters` gives the `__init__` of the first class that has one, in the same depth-first base order, or the dataclass field union over dataclass bases. Cycles terminate as now. A 1,100-deep chain resolves.
- Non-binding: as defense in depth, `run()` could map any `RecursionError` from resolution to the "cannot be read" outcome of that item rather than a traceback. That outcome is not specified for members, so prefer the iterative fix.
- Failing regression test to commit first: `tests/test_h3_docs_freshness.py::test_c5_deep_inheritance_resolves_without_traceback`. Use a 1,100-class chain as in the probe, with spans `` `C1099.present` `` and `` `C1099(accepted=1)` ``, plus the dataclass chain span `` `D1099(accepted=1)` `` → `[]`. Spans `` `C1099.absent_member` `` and `` `C1099(rejected=1)` `` → `missing('symbol', 'C1099.absent_member', …)` and `missing('parameter', 'C1099(rejected=)', …)`. Run through `Tree.run()`, which must return normally.
- Scope: `Corpus._members`, `Corpus._class_parameters`. No change to member or parameter semantics.

## C6 — Option tokens ignore the expanded test-document corpus — REAL, MAJOR (own_repro)

Evidence. `Corpus.option_tokens` (`tools/docs_freshness.py:597-605`) always uses `self.paths(False)`, and `Resolver.option` (`:1259`) takes no context. The Name rule does honour `include_tests`. Probe `c5_8.py`. `tests/test_flags.py` holds `"--test-only-flag"` and `test_only_name`. `tools/empty.py` has no `add_argument`. Spans are in `tests/AGENTS.md` (lines 1, 3, 5) and `docs/x.md` (lines 1, 3):

```text
exit=1 | Missing name in docs/x.md:1: "test_only_name" || Missing option in docs/x.md:3: "--test-only-flag"
       || Missing option in tests/AGENTS.md:3: "--test-only-flag" || Missing option in tests/AGENTS.md:5: "--test-only-flag"
```

Expected: only the two `docs/x.md` lines. Real tree: no option span in `tests/**/AGENTS.md` today, and no allowlist entry for a `tests/` document.

Severity: the Resolution corpus definition says "For a checked document under `tests/`, the corpus also includes every file under `tests/`", and AC4 Option says an option resolves when "it appears in the text of a corpus file as a whole option token". The input is ordinary: test instructions name test-only flags in the three tracked `tests/**/AGENTS.md`. A false failure here would push a writer to allowlist an existing item, which AC6 forbids. So MAJOR.

**Correction instruction (C6).**
- Behaviour (binding: Resolution corpus, AC4 Option): option tokens are collected per corpus context, the same way as `Corpus.tokens(include_tests)`. `Resolver.option` takes `include_tests`. Both callers pass the document's context: the standalone Option span in `Resolver.span`, and the fallback for a program with no `add_argument` in `Resolver.command`. `all_options` (parser-declared options) is unchanged.
- Failing regression test to commit first: `tests/test_h3_docs_freshness.py::test_c6_option_resolves_in_the_test_document_corpus`, with the probe files above. Expected: exactly `missing('name', 'test_only_name', 1)` and `missing('option', '--test-only-flag', 3)` for `docs/x.md`, nothing for `tests/AGENTS.md`, exit 1.
- Scope: `Corpus.option_tokens`, `Resolver.option` and its two call sites. No change to the allowlist exclusion (`_in_corpus` still excludes `tools/docs_freshness_allowlist.toml`; R149 must keep passing).

## C7 — Program-wide `has_add_parser` discards choices of a parser with no subparsers — REAL, MAJOR (own_repro) — class "parser identity" with C8

Evidence. `Resolver.command` (`tools/docs_freshness.py:1212`): `subcommands = facts.subcommands if facts.has_add_parser else facts.subcommands | facts.choices`. Probe `c5_8.py`. `tools/main.py` has a parser with `add_argument('op', choices=('choice-command',))` and no subparsers. `tools/other.py` has a different parser with `add_parser('parser-command')`. Spans: `choice-command` (line 1, valid), `wrong-command` (line 3, invalid):

```text
[no import]                exit=1 | Missing command … "python tools/main.py wrong-command"                 (correct)
[imports tools.other]      exit=1 | Missing command … "python tools/main.py choice-command" || … "wrong-command"
[both parsers in one file] exit=1 | Missing command … "python tools/main.py choice-command" || … "wrong-command"
```

Real tree: `tools/role_worktrees/cli.py:21` (`operation` choices, R114) is exactly this kind of parser. One new import of a module that defines a subparser CLI would turn R114's valid spans into failures. Today no real program combines the two forms.

Severity: AC4 Command lists among subcommands "the literal `choices` of the first positional `add_argument` of **a parser that has no subparsers**", and constraint 24 says the subcommands are "the union over its entry file and the repository files that it imports". The input is ordinary and is one import away from an existing contract row. So MAJOR.

## C8 — Parser state keyed by receiver spelling across lexical scopes — REAL, MAJOR (own_repro) — same class as C7

Evidence. `_FileVisitor` keys `first_positional` and `receivers_with_subparsers` by `ast.unparse(function.value)` for the whole file (`tools/docs_freshness.py:433`, `:443`, `:457-462`, `:473`). Probe `c5_8.py`:

```text
first() parser has choices; second() parser has subparsers; span choice-command:
  exit=1 | Missing command in docs/x.md:1: "python tools/main.py choice-command"          (expected: pass)
first() parser has positional 'path' without choices; second() parser has choices; spans wrong-command, choice-command:
  exit=0 | Documentation freshness passed.                                                (expected: Missing command … "wrong-command")
```

The second case is a missed stale command. Real tree: no file has two such same-named parsers today. The pattern (a `parser` local in more than one function) is common.

Severity: AC4 Command (same words as C7). Separate parsers are separate "parser[s] that [have] no subparsers". The input is ordinary and produces both false failures and missed failures. So MAJOR.

**Correction instruction (class: parser identity — covers C7 and C8).**
- Root cause: the property "a parser that has no subparsers" (AC4 Command) is not evaluated per parser object. The visitor conflates parsers by variable spelling across scopes (C8), and the resolver replaces the per-parser property with a program-wide flag (C7).
- Behaviour (binding: AC4 Command, constraint 24):
  1. Visitor layer (`_FileVisitor`): identify a parser receiver by its lexical scope plus its spelling. Scope = the nearest enclosing function, or the module. Non-binding: key an attribute receiver such as `self.parser` by the enclosing class. For each identified parser, record its first positional `add_argument` choices and whether `add_subparsers` is called on it. `finish()` contributes to `ParserInfo.choices` the literal choices of each parser that has no subparsers. A first positional of one parser never blocks another parser's first positional.
  2. Resolver layer (`Resolver.command`): the program's subcommands are always `facts.subcommands | facts.choices`. Remove the `facts.has_add_parser` condition. `parser_facts` already unions `choices` over the parser files.
- Non-binding, needs Answerer confirmation before the Implementor relies on it: whether a parser created by `add_parser` (a sub-parser, for example `inspect.add_argument("kind", choices=["account", "content"])` at `src/smi_ingestion/cli.py:48`) counts as "a parser that has no subparsers". Taken literally the contract says yes, which would add `account`/`content` to the `smi-ingest` subcommand union (a loosening). Today's global flag hides this. The conservative implementation counts only parsers that `add_parser` did not create. Whichever reading is chosen, R36, R111, R113, R114 and R115 must keep their results.
- Failing regression tests to commit first (both in `tests/test_h3_docs_freshness.py`):
  - `test_c7_choices_survive_an_imported_subparser_program`, parametrized over (i) `tools/main.py` with `import tools.other` plus the choices parser and `tools/other.py` with `add_parser('parser-command')`, and (ii) both parsers in one file with different variable names. Spans `` `python tools/main.py choice-command` `` (line 1) and `` `python tools/main.py wrong-command` `` (line 3). Expected: exactly `[missing('command', 'python tools/main.py wrong-command', 3)]`.
  - `test_c8_parsers_in_different_functions_are_separate`, with the two `tools/main.py` texts of the probe. Expected: case 1 `[]` for the span `choice-command`. Case 2 `[missing('command', 'python tools/main.py wrong-command', 1)]`, and nothing for `choice-command`.
- Scope: `_FileVisitor` (argparse part), `finish()`, the `subcommands` line in `Resolver.command`. No change to option collection, option arity, placeholders or the imports walk.

## C9 — `EvidenceError` subclasses are not recognized emission slots — REAL, MAJOR (own_repro)

Evidence. `tests/h3_registry_scan.py:75` `ERROR_CALLS = {'EvidenceError', 'XCollectionError', 'InterpretationFailure'}` gates the positional code slot in `code_slots` (`:156`). Probe `c9_12.py`, on a synthetic root with the real registries. The copy with no probe file gives `clause_a == []`:

```text
src/smi_costs direct EvidenceError:   ["src/smi_costs/probe.py:2: unregistered cost code 'cost_new_code'"]
src/smi_costs local subclass:         []
src/smi_costs transitive subclass:    []
src/smi_costs subclass code=:         ["src/smi_costs/probe.py:4: unregistered cost code 'cost_new_code'"]
(identical pattern for src/smi_monitoring/recent with 'recent_new_code' and src/smi_monitoring/polling with 'polling_new_code')
```

The `code=` keyword is caught by the generic keyword slot. Only the positional argument escapes. Real tree: the only subclasses today are `XCollectionError` (`src/smi_monitoring/polling/route.py:29`) and `InterpretationFailure` (`src/smi_knowledge/store.py:24`), both listed, so the real-tree result is right.

Severity: the AC13(a) slot table says "the code argument of `EvidenceError` **and its subclasses**", and constraint 35 says clause (a) uses that table. The polling owner already defines its own subclass, so a new owner subclass that raises a new code is an ordinary input. The AC12 literal scan cannot catch an unregistered code either. So MAJOR.

**Correction instruction (C9).**
- Behaviour (binding: AC13(a) slot table, constraint 35): the positional code slot (index 0) and the `code=` keyword are recognized for `EvidenceError` and for every class that is a direct or transitive subclass of it. Compute the subclasses statically: start from `EvidenceError`, then find a fixed point over `ClassDef` bases (`ast.Name` id or `ast.Attribute` attr) across the Python files under `src/` (at least the five owners and `src/smi_ingestion`). Remove the hardcoded `XCollectionError`/`InterpretationFailure` entries or derive them. The `code=` keyword must stay checked once (no duplicate finding) for every recognized class.
- Non-binding: a subclass whose `__init__` takes the code under another first-parameter name is still read at positional index 0 (true for `XCollectionError(reason, receipt)`).
- Failing regression test to commit first: `tests/test_h3_registries.py::test_c9_evidence_error_subclass_positional_code_fails_clause_a`, parametrized over the three owners (`src/smi_costs`/`cost_new_code`, `src/smi_monitoring/recent`/`recent_new_code`, `src/smi_monitoring/polling`/`polling_new_code`) and the forms "direct local subclass" and "transitive subclass (`class A(EvidenceError)`, `class B(A)`, `raise B('<code>')`)". Use `copy_tree(tmp_path)` and write `<owner>/probe.py`. Expected: `clause_a(root, exceptions=[])` contains exactly one `Finding('<owner>/probe.py', <raise line>, "unregistered <owner> code '<code>'")`. The real-tree test `test_clause_a_passes_on_the_real_tree_and_ignores_excluded_vocabularies` must keep passing.
- Scope: `ERROR_CALLS` / `code_slots` in `tests/h3_registry_scan.py` (a file new in this range; no baseline file is edited). No other slot changes.

## C10 — Quoted keys in `api.mjs` error objects escape clause (a) — REAL, MINOR (own_repro)

Evidence. `client_error_slots` (`tests/h3_registry_scan.py:479`) recognizes a key only when its token kind is `identifier`. Probe `c9_12.py`, with one line appended to a copy of the real `api.mjs`:

```text
unquoted:      [… api.mjs:172: unregistered API code 'gone-action', … 'gone-retry', … 'gone_code']
single-quoted: []
double-quoted: []
```

Real tree: `api.mjs` has no quoted `code`/`retry_kind`/`next_action` keys (`git grep` found none).

Severity: the AC13(a) slot table says "the value of the key `code` [`retry_kind`, `next_action`] of an error object in `static/client/api.mjs`". A quoted key is still that key. The client code style uses unquoted keys, so the input is rare. So MINOR.

**Correction instruction (C10).**
- Behaviour (binding: AC13(a) slot table): in `client_error_slots`, a key is also recognized when it is a `string` token whose value is exactly `code`, `retry_kind` or `next_action`, with the same neighbour test (preceded by `{` or `,`, followed by `:`). Value scanning is unchanged.
- Non-binding: computed keys (`['code']: …`) stay outside the slot table.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_c10_quoted_error_object_keys_are_clause_a_slots`, parametrized over single and double quotes. Use `append(root, 'src/smi_review/static/client/api.mjs', "const e = {error: {'code': 'gone_code', 'retry_kind': 'gone-retry', 'next_action': 'gone-action'}};")`. Expected: three findings at the returned line, one per value, equal to the unquoted control.
- Scope: `client_error_slots` only. `js_literals` (AC12) is unchanged.

## C11 — Registry documented-list scan omits `AGENTS.md` outside five roots — REAL, MINOR (own_repro)

Evidence. `checked_documents` (`tests/h3_registry_scan.py:571`) adds `AGENTS.md` only at the root and under `src`, `tools`, `tests`, `docs`. Probe `c9_12.py`. The same marked `ingestion-wait-codes` list with an extra `gone_wait` is written to `docs/x.md`, `examples/demo/AGENTS.md` and `.github/AGENTS.md`:

```text
checked_documents: ['docs/x.md']
findings: ["docs/x.md:2: 'gone_wait' is not a code of ingestion-wait-codes"]
```

The freshness tool's own `checked_documents` (`tools/docs_freshness.py:178-188`) takes every tracked `AGENTS.md` outside `implementation-roadmap/`, `.scratch/`, `assets/`, so the two definitions of "checked documents" disagree. Real tree: every tracked `AGENTS.md` today is under the five roots.

Severity: the Definitions entry "Checked documents" says "every `AGENTS.md` in the repository", and AC13(e) says the test fails when "a marked documented list does not equal its registry". No such document exists today, and a marked registry list in an examples `AGENTS.md` is unlikely. So MINOR.

**Correction instruction (C11).**
- Behaviour (binding: Definitions "Checked documents", constraint 2, AC13(e)): the documented-list scan reads the same document set as the freshness check. That is every tracked `*.md` under `docs/`, `README.md`, `GLOSSARY.md`, every tracked `AGENTS.md` and `examples/**/README.md`, excluding `implementation-roadmap/`, `POPOSAL.md`, `FR.md`, `.scratch/` and `assets/`.
- Non-binding: derive the set from `git ls-files` (as `tools/docs_freshness.py` `read_listing`/`checked_documents` do) rather than `rglob`, so that `.venv`/`node_modules` copies are never read.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_c11_marked_list_in_any_agents_document_is_checked`. A synthetic Git root with copied registries tracks `examples/demo/AGENTS.md` (and its `CLAUDE.md -> AGENTS.md` symlink) holding the probe list. Expected: `documented(root)[1]` contains `Finding('examples/demo/AGENTS.md', 2, "'gone_wait' is not a code of ingestion-wait-codes")`. A file under `.scratch/` with the same list gives no finding.
- Scope: `checked_documents` in `tests/h3_registry_scan.py`. The marker grammar is unchanged.

## C12 — Marker-looking line inside a multi-line code span is parsed as a marker — REAL, MINOR (own_repro)

Evidence. `documented_lists` (`tests/h3_registry_scan.py:540`) tracks fences but not open inline code spans, and tests each stripped line with `MARKER.fullmatch`. Probe `c9_12.py`. `docs/x.md` is `` `Example marker: ``⏎`<!-- registry: … -->`⏎`` ` ``:

```text
unknown inside span:        ["docs/x.md:2: unknown registry marker 'no_such_registry'"]
known opening inside span:  ['docs/x.md:2: registry marker is not closed']
closing inside span:        ['docs/x.md:2: registry marker closes without an opening marker']
control single-line span:   []
```

Real tree: the test `test_marked_documented_lists_equal_their_registries` passes, so no real document has this shape.

Severity: AC13 says "A marker text inside a code span or with other text on its line is not a marker". AC2(a) defines a span that "continues on the next line" within one block, and the marker line does not end the block. This is a false rejection on a contrived synthetic input. So MINOR.

**Correction instruction (C12).**
- Behaviour (binding: AC13 marker rule, AC2(a), constraint 39, R144): a line whose text lies inside an inline code span that is open across lines (under the AC2(a) block and span rules) is not a marker, and it does not open, close or nest a region. Code spans that fully close on their own line are unaffected.
- Non-binding: reuse the AC2(a) span parser of `tools/docs_freshness.py` (`parse_markdown`, `Span`), loaded from its file location as the tests already do, to find the lines covered by multi-line spans, rather than writing a second span parser.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_c12_marker_text_inside_a_multiline_code_span_is_not_a_marker`, parametrized over line 2 = `<!-- registry: no_such_registry -->`, `<!-- registry: api-error-codes -->`, `<!-- /registry -->`, with line 1 = `` `Example marker: `` and line 3 = `` ` ``. Expected: `documented(root, ['docs/x.md'])[1] == []`. R96 and R144 tests must keep passing.
- Scope: `documented_lists` only.

---

## Votes

| Candidate | Vote | Severity | Own repro |
|---|---|---|---|
| C1 | REAL | MAJOR | yes |
| C2 | REAL | MINOR | yes |
| C3 | REAL | MINOR | yes |
| C4 | REAL | MINOR | yes |
| C5 | REAL | MINOR | yes |
| C6 | REAL | MAJOR | yes |
| C7 | REAL | MAJOR | yes (class with C8) |
| C8 | REAL | MAJOR | yes (class with C7) |
| C9 | REAL | MAJOR | yes |
| C10 | REAL | MINOR | yes |
| C11 | REAL | MINOR | yes |
| C12 | REAL | MINOR | yes |

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
