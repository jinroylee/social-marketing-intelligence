# H3-R1-L1-1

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

# H3-R1-L1-2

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

# H3-R1-L1-3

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

# H3-R1-L1-4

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

Additional probe: `PYTHONDONTWRITEBYTECODE=1 python3 tools/docs_freshness.py` on the pinned real tree printed exactly `Documentation freshness passed.`; `git status --short` remained empty. No full suite, database or provider calls were run. The staged check record was read; its approved guard diagnostics are not findings.
