# H3-R1-L2-1 — Deep inheritance crashes the freshness command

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

# H3-R1-L2-2 — Whitespace changes where a here-document ends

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

# Additional probes

`probe-l2.py unicode` exercised whole tokens, prefix/suffix fragments, adjacent CJK/particles, NFC and NFD accents, full-width forms, case differences, empty/whitespace spans and a 1 MiB identifier. `probe-l2.py cli` exercised abbreviated options, `--`, negation/exclusion prose, a 10,000-digit source integer, 10,000-level source parentheses and a 5,000-character path. Their behavior matched the closed contract rules. In particular, adjacent CJK remains part of the maximal token, while an NFD combining mark is outside the specified letter/digit/underscore token. No database, provider, full-suite or source-writing command was run. There were no decided findings to duplicate.
