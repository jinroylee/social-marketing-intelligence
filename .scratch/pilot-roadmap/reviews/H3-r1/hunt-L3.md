# H3-R1-L3-1 — Test-document context is discarded by Option resolution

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

# H3-R1-L3-2 — An imported subparser removes another parser's valid positional choices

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

# H3-R1-L3-3 — Separate local parsers share first-positional and subparser state by variable spelling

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
