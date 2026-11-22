# H3 round-0 intent decisions

Inputs read: the [H3 ticket](../harness/tickets/H3-docs-freshness-registries.md), the merged [contract](../contracts/H3-contract.md) (17 ACs, R1–R100, consumer table, appendix placeholder), the [plan gate](H3-plan-gate.md), the [constraints](../reviews/H3-constraints.md) (1–22), the [gap items](../reviews/H3-contract-gaps.md) (G1–G45), the [plan notes](../implementor/H3-plan-notes.md) and lessons ANSWER-001 to ANSWER-005. I read the baseline code and documents that the gaps name. I ran no test and changed no product file.

All 45 gaps, the 22 questions of intent and the 9 not-testable items are decided below. No H3 requirement changes. Constraints 1–22 stay binding, with one explicit revision: **constraint 7, the allowlist number changes from 80 to 100** (see T8). New rows are R101–R147. New constraints are 23–42.

Lesson ANSWER-003 was applied with a read-only probe of the real tree (92 checked documents, about 3,200 inline spans, 44 shell fences). The numbers below that come from the probe are estimates. They are not acceptance values.

## 1. Conflicts inside the contract

| ID | Statements in conflict | Governs |
|---|---|---|
| C1 | AC3.7 (an identifier is a Name) and AC3.8 (7 or more hexadecimal digits only is not examined), for a hash that starts with a letter (G1). | AC3.8. The hexadecimal test comes before every class. |
| C2 | The AC3 insert (`Name.member` is a Symbol unless it resolves as a path) and R31 (`layout.json` gives `Missing path`) (G2). | R31. The insert applies only to a span that contains `/`. A bare `name.ext` span with a listed extension is a Path by class 4. |
| C3 | AC4 Name (a definition, a whole string literal or a key) and AC8 with AC6 (each real-tree failure is corrected or allowlisted, and an entry never covers an existing item). Real existing values fail the AC4 Name rule: an SQL literal inside a Python string (`comparison_order`, `src/smi_campaigns/store.py:444`), a keyword name (`discovery_seeds`), an attribute use (`read1`), a JSON value (`aprilskin`). They can be neither corrected nor allowlisted. | AC8 and AC6. AC4 Name is replaced by the token rule (section 5). |
| C4 | The resolution-corpus definition (no `tests/` for a document outside `tests/`) and AC6, for the documented test fixture, variable and markers of `docs/development.md` (G5). | AC6. The corpus gains the test support files. |
| C5 | AC13(a) (a recognized emission site in an owner module uses only registry codes) and AC10 with AC11. `src/smi_ingestion` raises about 80 `EvidenceError` codes of an excluded set at recognized sites, and its registry holds two wait codes. The owner modules also iterate tuples of field names (`src/smi_costs/contracts.py:72`, `src/smi_costs/reconciliation.py:33`, `src/smi_monitoring/recent/store.py:123`). As written, clause (a) fails on the real tree. | AC10 and AC11. Clause (a) uses the per-registry slot table of section 5. |
| C6 | AC12 ("every Python file of each owner module"), the Module definition (the nearest `AGENTS.md`) and Interfaces touched (the adapters emit the wait codes) (G44). | AC12 and Interfaces touched. An owner module includes its nested directories. |
| C7 | AC10 ("defines each code once as a module-level constant") with AC12, and the `Literal[...]` annotation at `src/smi_ingestion/contracts.py:66` (G39). | AC10 and AC12. One `Literal` alias in the registry module is part of the registry definition. |
| C8 | R53 ("no exception") and the baseline for a stored `waiting` that is not an object or whose `code` is a list or an object (G43). | R53 applies to its listed inputs only. The other shapes keep the baseline and are a follow-up (plan gate Q10, plan notes Appendix B item 7). |
| C9 | AC4 Command ("the parser of that program, or of the named subcommand") and the documented forms that put an option on either side of the subcommand (G15). | The union reading: an option resolves when any parser of the program defines it. |

## 2. Items that the merged contract already settles

- Not-testable item "AC13 consumer table is missing": the table is in the merged contract. What is left: three rows name a consumer by role. Their exact file paths go into the appendix before the first review round (already required).
- Not-testable item "`tools/h1/git_inputs.py` is not in Interfaces touched": it is there now.
- Not-testable item "AC10 says at least 48/40 codes": the merged AC10 points to the appendix. What is left: the appendix is a placeholder (see T1).
- G43: plan gate Q10 and plan notes Appendix B item 7 settle it as a follow-up. What is left: the wording of R53 (C8).
- G44, second half (`response_too_large` in the Bright Data adapter): plan notes Appendix B item 6. What is left: the owner scope (C6) and the statement that this literal needs no exception entry.

## 3. Questions of intent

| Q | Gaps | DECISION |
|---|---|---|
| 1 | G1 | Hexadecimal-only comes first. A span of 7 or more hexadecimal digits only is not examined, also when it starts with a letter. In scope. |
| 2 | G2 | `layout.json` gives `Missing path`. The AC3 insert applies only to a span that contains `/`. A bare `name.ext` span with a listed extension is a Path by class 4. In scope. |
| 3 | G3, G4 | New resolution rules, no allowlist entries for existing items. A dotted span resolves by its first part: a class (members, strict), a table (column, strict), or otherwise every part by the Name rule. A module-qualified name resolves through module-level bindings, and an import counts. The docs are not rewritten for these forms. In scope. |
| 4 | G5 | The corpus gains the test support files: tracked Python files under `tests/` whose file name does not start with `test_`. Test modules stay out. No new allowlist category. In scope. |
| 5 | G6–G9 | A closed shell subset, more than the three rules and less than a shell. Only Command-class simple commands are examined. `NAME=value` prefixes, redirections, inline comments, here-document bodies and console output lines are not examined. A line that cannot be split into words is not examined. In scope. |
| 6 | G10, G11 | Yes. A placeholder subcommand (`COMMAND`, `<cmd>`, `{cmd}`, `...`) is not checked. Usage brackets are removed from words. A span that starts with `--` can hold several options. In scope. |
| 7 | G12, G13 | Static reading. The check imports and runs no repository module. The closed forms are: a literal option string, `BooleanOptionalAction`, `'--' + <loop variable>` over a literal tuple, and `--help`. A parser in an imported repository file belongs to the program. Literal `choices` of the first positional argument count as subcommands. In scope. |
| 8 | G14, G15, G17 | Words after `--` are not checked. An option is accepted on either side of the subcommand; placement is out of scope. No uv arity table: after `uv run`, the program is the first later word that starts a Command form. |
| 9 | G16 | No exemption. A `python -m` module outside the repository gives `Missing command` and is an `external_name` entry. R38 stays. The real tree has no such mention. |
| 10 | G19, G20 | A placeholder can be a part of a segment. `**` matches zero or more segments. `{…}` is a placeholder, not an alternation. The repository root resolves. A trailing `/` needs a directory. A path whose first segment is a placeholder is not examined. |
| 11 | G21–G25 | A listed subset, not the full CommonMark block grammar (section 5, AC2). |
| 12 | G26 | The narrowing is intended. An `AGENTS.md` statement is checked through its code spans and link targets. The contract records this reading of the ticket sentence. Out of scope: prose without a code span. |
| 13 | G28–G31 | A corpus file that cannot be read is skipped without a line. A tracked document that is absent or is not a regular file is not read. The root is the parent of the tool directory and must hold a `.git` entry; the `git ls-files` child ignores inherited `GIT_*` location variables. Output that the stream cannot encode is backslash-escaped. |
| 14 | G33 | A reason needs at least one letter or digit, so U+200B alone is not valid. An allowlist path that exists and is not a readable regular file is not valid (it is not "missing"). |
| 15 | G35 | `operator.py` imports the individual constants. AC10 gets no operator subset. |
| 16 | G36, G37, G40 | Extended: `status` keys in polling, keyword arguments with the listed names, string leaves of conditional and `or`/`and` expressions, and the two `ApiFault` slots. Out of the boundary: positional arguments of helper functions and run-time values. |
| 17 | G38 | Enumerated. Each `invalid_cost_<field>` code of a baseline call site is a registry constant, and the emitter selects it from a registry mapping. |
| 18 | G39 | Default values are rewritten to registry constants. A `Literal` alias lives only in the registry module. No exception entries for either. |
| 19 | G41 | Yes. Unquoted object keys, quoted strings and template strings without substitutions count. The next-action values count. |
| 20 | G42, G43 | G42 is not a conflict: at the baseline `errorText({code: 'constructor'})` already returns the `error.unavailable` text, because the translator checks `Object.hasOwn`. A row pins it. G43 is a follow-up; H3 makes no exception to "no behaviour change". |
| 21 | G44 | Yes. An owner module includes every directory below it. |
| 22 | G45 | A marker counts only when it is the only content of its line outside a fenced block. Inside a marked region every code span is a list item; a span that is not a code of the set fails; a repeated code is allowed. |

## 4. Acceptance criteria that are not testable as written

| T | AC | Intended verification or wording change |
|---|---|---|
| T1 | AC10 | The appendix is the test oracle. Before the first review round it gives, for each registry and named subset: the module path, the name of the constant set and the exact codes. The golden test equals the appendix. The marker names are fixed in AC13. Until the appendix is complete, AC10 is verified against the lower bound (the AC10 table and plan notes Appendix A) and the first review round does not start. Wording: AC10 append in section 5. |
| T2 | AC13 | Settled by the merged table. Clauses (c) and (d) are tested for each table row that has an exact file path. A row without a path at the first review round is a contract defect, not a passed case. |
| T3 | AC12, R79 | The generator is `tools/generate_client_registry.py`. The command is `uv run --locked python tools/generate_client_registry.py`. It takes no argument, prints the module content to stdout and writes no file. `registry.mjs` equals that output byte for byte. R145. |
| T4 | AC17, R98 | The fourth protected path is `tools/generate_client_registry.py`. R98 uses it. |
| T5 | AC6 category rule | Two parts. Mechanical: the category value (R95), and an entry whose item resolves is unused and fails (R23). By review: the report lists each entry with its category and the document sentence, and the reviewer checks each entry against the category definition (R90). No test is required for the sentence "presents as an existing repository item". `runtime_path` is clarified in section 5. |
| T6 | AC1, AC5 | Decided (G32): both checks always run; installed lines first; each passed line prints only when its own check passes; exit 1 when either fails. R132. |
| T7 | Item encoding | The item is `json.dumps(text, ensure_ascii=False)`, and then each character for which `str.isprintable()` is false is written as `\uXXXX` (lowercase hexadecimal; two UTF-16 units for a character above U+FFFF). This covers C0, DEL, C1, U+2028, U+2029 and the bidirectional controls. R131. |
| T8 | AC8 | The rules of section 5 make AC8 satisfiable. Probe estimate after these rules: about 35 name failures, about 30 path failures, a few others; about 10 of them are document corrections. That is about 60–75 entries with an error of about 15. **Constraint 7 is revised: the number is 100, not 80.** Above 100 the Implementor returns the list as a question. All other parts of AC8 stay. |
| T9 | AC9 with AC4 | No JavaScript parser is needed. A name resolves by a whole-token match in the corpus text (AC4 Name). Parsers are read from Python source with the standard library. The check starts no process other than `git ls-files`. |

## 5. Contract text (ready to paste)

### Definitions

**Resolution corpus — replace with:**

> **Resolution corpus**: the files of the repository listing under `src/`, `tools/` and `examples/`, `.github/workflows/`, `pyproject.toml` and `compose.yaml`, plus the Python files under `tests/` whose file name does not start with `test_` (test support files). For a checked document under `tests/`, the corpus also includes every file under `tests/`. Markdown files are never part of the resolution corpus. A corpus file that is absent from the working tree, is not a regular file, is larger than 8 MiB or is not valid UTF-8 is skipped: it gives no tokens and no definitions. A Python file that does not parse gives tokens and no definitions. A skipped or unparsable corpus file gives no output line.

**Add:**

> **Token**: a maximal run of Unicode letters, digits and `_` in a text. A name equals a token only when it equals the whole run.
>
> **Owner module** (AC10–AC13): the directory in the AC10 table with every directory below it. A nested `AGENTS.md` does not split an owner module.
>
> **AGENTS.md statements**: the H3 ticket's words "an AGENTS.md dependency or interface statement names a missing module or file" are read as: a code span or a link target in an `AGENTS.md` names it. A name that is written without a code span is not examined.

**Freshness failure line — replace the last two sentences with:**

> `<item>` is the JSON string encoding of the examined text (`json.dumps(..., ensure_ascii=False)`), in which each character that is not printable (`str.isprintable()` is false) is written as `\uXXXX`. For a fenced command, the examined text is the words of the simple command as written, joined with one space. `<document>` is the path relative to the repository; a path that has a character that is not printable is written in the same JSON string encoding. `<line>` is the 1-based line of the opening delimiter or of the first line of the command. Lines end at `\n`, `\r\n` or `\r` only.

### AC1 — append

> Both checks always run. The installed failure lines come first, in their installed order. The freshness lines follow. The installed passed line prints only when the installed checks pass. `Documentation freshness passed.` prints only when the freshness check passes. The exit code is 1 when either check fails. `tools/check_docs.py` works when it is run as a script from any working directory and when it is loaded from its file location without `tools/` on `sys.path`.

### AC2 — replace with

> 2. **AC2 — Examined text.** One leading U+FEFF of a checked document is removed. In checked documents, the freshness check examines these items:
>    (a) Inline code spans outside fenced blocks. A span opens and closes with backtick strings of equal length. A span stays inside one block. A block ends at a blank line, a fence line, an ATX heading line, a line that starts a list item and a line that starts with `|`. A backtick string with no equal closing string in its block is literal text. When a span continues on the next line, the leading whitespace and block-quote markers (`>`) of that line are removed and the lines are joined with one space.
>    (b) Fenced blocks. A fence line is a line that, after leading whitespace and block-quote markers, starts with three or more backticks or tildes. The closing fence has the same character, is at least as long and has no other text. A fence that is not closed runs to the end of the document. The first word of the info string is compared in ASCII lower case. Indentation does not disable a fence line. Indented code blocks are not recognized; their code spans are examined as inline spans. In a fence whose first info word is `bash`, `sh`, `shell`, `zsh` or `console`, the content lines are read as shell text: block-quote markers are removed; a trailing `\` joins the next line (a trailing `\` on the last line is dropped); `#` comment lines are skipped; a leading `$ ` is removed; in a `console` fence only lines that start with `$ ` are read. Each line is split into words by POSIX shell quoting. A line that cannot be split is not examined. An unquoted word that starts with `#` ends the line. The words are split into simple commands at unquoted `|`, `||`, `&&`, `;` and `&`. In each simple command, redirections and their target words are removed, and then leading `NAME=value` words are removed. After a here-document operator (`<<` or `<<-`), the lines up to the line that equals the delimiter word are not examined. A simple command is examined only when it is in the Command class (AC3.1). Other fenced blocks are not examined.
>    (c) Entity names in `erDiagram` fences of `docs/data-model.md`.
>    (d) Link targets in each `AGENTS.md` under `src/`, `tools/` and `tests/`: the text in `](…)` as the installed link check reads it, with surrounding `<` `>` removed, a title after whitespace removed, a `#fragment` and a trailing `:<digits>` removed and percent-encoding decoded. A target that has a URL scheme is not examined. Reference definitions (`[x]: target`) and targets that contain `)` are not examined.
>    Text inside HTML comments is examined. Text outside code spans is not examined. [H3 §Req 1.]

### AC3 — replace with

> 3. **AC3 — Classification.** A span that is empty, is whitespace only or consists of 7 or more hexadecimal digits only is not examined. Leading `NAME=value` words are removed from a span that has more words after them. Each other span is put in the first class that matches:
>    1. *Command*: the first word is `smi-ingest` or `smi-review`; or the span starts with `python`/`python3` followed by a path ending in `.py` or by `-m <module>`; or with `node` followed by a path ending in `.mjs`; or the span starts with `uv run` and a later word starts one of the previous forms. The words between `uv run` and that word are not checked. A span that starts with `uv run` and has no such word is not examined.
>    2. *Option*: the span starts with `--`. The span is split at whitespace and at `/`. Each part that starts with `--` and has more characters is one option (the text before any `=`). The other parts are values and are not checked.
>    3. *Route*: the span starts with `/`, or with an HTTP method and a space. It is not examined.
>
>       A span of the shape `Name.member/member…` (the text before the first `/` contains a `.`, and every later part is an ASCII identifier), with an optional `(...)` suffix, is a *Symbol* unless it resolves as a path in the repository listing. This rule applies only to a span that contains `/`. A span without `/` that ends with one of the class 4 extensions is a *Path*.
>    4. *Path*: no whitespace, no `://`, does not start with `~`, and contains `/` or ends with one of `.py .mjs .js .json .toml .sql .md .yml .yaml .txt .html .css .cfg .lock .sh`. A trailing `:<digits>` or `#fragment` is removed first. A path whose first segment is a placeholder (`<…>` or `{…}`) is not examined.
>    5. *Module*: a dotted name whose first part is a top-level package under `src/` or is `tools`, with an optional `(...)` suffix.
>    6. *Symbol*: `Name.member` with optional `/member` alternatives and an optional `(...)` suffix, or `name(...)`.
>    7. *Name*: an ASCII identifier `[A-Za-z_][A-Za-z0-9_]*`, optionally followed by `()`. Also `key=value` or `key: value`, where the value is an ASCII identifier, optionally quoted. Both the key and the value are names.
>    8. Anything else is not examined. This includes spans that contain a non-ASCII character outside the path class.
>    [H3 §Req 1.]

### AC4 — replace the Command, Option, Module, Symbol and Name items; append to Path

> - *Command*: the program exists. A repository script path is in the repository listing. A `-m` module resolves as a module. `smi-ingest`/`smi-review` are declared in `[project.scripts]` and their target function is defined. Parsers are read statically from source; the check imports and runs no repository module. The *parser files* of a program are its entry file and every Python file under `src/` or `tools/` that it reaches through `import` statements, at any place in a file and at any depth. The *options* of a program are: each string literal that starts with `--` in an `add_argument` call in its parser files; `--no-<name>` for each `--<name>` whose call uses `BooleanOptionalAction`; `--<s>` for each string `s` of a literal tuple or list that a `for` statement iterates, when the call builds the option from `'--'` and the loop variable; and `--help`. The *subcommands* of a program are: the literal first argument of each `add_parser` call in its parser files; each string of a literal tuple or list that a `for` statement iterates, when `add_parser` takes the loop variable; and the literal `choices` of the first positional `add_argument` of a parser that has no subparsers. The words after the program are read in this way. Usage brackets `[` and `]` at the start or end of a word are removed. Words after a word that is exactly `--` are not checked. Each `--long` word, up to any `=`, is an option of the program with the exact spelling; abbreviations do not resolve. The place of an option, before or after the subcommand, is not checked. An option takes one value, unless the word has `=` or every call that defines the option has the action `store_true`, `store_false`, `store_const`, `append_const`, `count`, `help`, `version` or `BooleanOptionalAction`. For a program that has subcommands, the first word that is not an option and not an option value is a subcommand. When that word is a placeholder (`[A-Z][A-Z0-9_]*`, `<…>`, `{…}` or `...`), or when there is no such word, the subcommand is not checked. For a repository program that has no `add_argument` call in its parser files, each `--long` word resolves by the Option rule. Options before the program (for example uv's `--locked`), option values and short options are not checked. A program or subcommand that does not resolve gives the kind `command` with the whole command text. An option that does not resolve gives the kind `option` with the option text.
> - *Option*: `--name` is an option of a repository program by the rules above, or it appears in the text of a corpus file as a whole option token (the characters before and after it are not letters, digits, `_` or `-`).
> - *Path* (append): A placeholder (`<…>` or `{…}`) can be a whole segment or a part of one; it matches one or more characters other than `/`. `{a,b}` is a placeholder, not an alternation. `**` matches zero or more segments. The repository root and every listed directory resolve. A path with a trailing `/` resolves only as a directory. A span that starts with `.` and has no `/` resolves when a listed file name equals it or ends with it.
> - *Module*: a `.py` file or a package directory with `__init__.py` exists for the dotted name. Otherwise the name minus its last part is a module, and the last part is bound at the module level of that module by a definition, an assignment or an import. With a `(...)` suffix, the keywords are checked by the Symbol keyword rule against the repository definitions that have the name of the last part.
> - *Symbol*: resolution depends on the first part, `Name`.
>   (i) `Name` is a Python class defined in `src/` or `tools/`: each member is defined in the class body, in the body of a repository base class, or as a `self.<member>` assignment in the class. When several classes have the name, one of them has every member.
>   (ii) `Name` is a table created in a `schema.sql` and the second part is lower snake case: the second part is a column of that table (`CREATE TABLE` or `ALTER TABLE … ADD COLUMN`). Later parts are not checked. A failure has the kind `table`.
>   (iii) Otherwise: every part, split at `.` and `/`, resolves under the Name rule.
>   `name(...)` resolves when `name` resolves under the Name rule. Other Symbol failures have the kind `symbol`.
>   For a resolved Python function, method or class, each `k=` keyword at the top level of the span's parentheses is a parameter of that callable. For a class, the parameters are those of its `__init__`, or, for a dataclass, the annotated fields of the class body and of its repository base classes. When several repository definitions have the name, a keyword resolves when one of them has the parameter. A keyword is not checked when a definition with the name accepts `**kwargs`, when the parameter set cannot be read by these rules, when the argument text cannot be parsed, or when no repository function, method or class has the name. When a checked `k=` is not a parameter, the failure kind is `parameter` and the item is `"<callable>(<k>=)"`.
> - *Name*: the name equals a whole token in the text of a corpus file, or it is one of `None`, `True`, `False`, `null`, `true`, `false`, `undefined`, `NaN`. Comments and docstrings are part of the text. No rule resolves a name by substring.

### AC5 — append

> Lines are sorted by document (byte order of the path), line (as a number), kind and item. One line is printed for each different document, line, kind and item. Output that the stream cannot encode is written with backslash escapes; it gives no traceback.

### AC6 — changes

Replace the `runtime_path` words with:

> `runtime_path` (a path that is not in the repository listing by design: it exists only at run time, outside the repository or in another revision, or a policy reserves it)

Append:

> An entry exempts every line of its document that has that kind and item. A `reason` has at least one letter or digit. An allowlist path that exists and is not a readable regular file makes the allowlist not valid.

### AC8 — replace "more than 80" with "more than 100"

### AC9 — append

> The repository root is the parent directory of the tool's directory. It must contain a `.git` entry; otherwise the check gives `Docs freshness needs a Git work tree.` and exits 1. The `git ls-files` child runs in the root without the inherited variables `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_COMMON_DIR`, `GIT_OBJECT_DIRECTORY` and `GIT_NAMESPACE`. The result does not depend on the caller's working directory. A tracked checked document that is absent from the working tree or is not a regular file is not read and gives no line. The check imports and runs no repository module other than its own tool files.

### AC10 — append

> For each registry and named subset the appendix gives the module path, the name of the constant set and the exact codes. The first review round does not start before the appendix is complete. Where an annotation needs a `Literal` type, the registry module defines one `Literal` alias for the set; its arguments equal the set, and no other file has such a `Literal`. The cost registry holds one constant for each `invalid_cost_<field>` code that a baseline call of the cost `text(value, field)` helper can emit, and a mapping from the field to that constant; the helper takes the code from the mapping and builds no code text. The appendix lists each field with its baseline `file:line`. A field that is not in the mapping raises `KeyError`; no public interface reaches it.

### AC12 — append

> A default parameter value that is a registered code is a registry constant. `operator.py` builds `REASONS` and `STATUSES` from individually named registry constants; no registry or subset is added for the operator. In the client files (`src/smi_review/static/client/*.mjs` except `registry.mjs`), a quoted string, a template string without substitutions and an unquoted object key that equals an API error code, a retry kind or a next-action value is a literal under this rule. A literal in `src/smi_ingestion` that equals a code of another owner's registry (for example `response_too_large`) is outside this rule. The generator is `tools/generate_client_registry.py`; `uv run --locked python tools/generate_client_registry.py` takes no argument, prints the module content to stdout and writes no file.

### AC13 — replace the sentences from "These are the recognized emission sites" to "outside this recognition boundary." with

> Clause (a) uses this slot table. A slot is checked only against its own registry.
>
> | Registry or subset | Files | Recognized slots |
> |---|---|---|
> | API error codes | `src/smi_review/api` | the `code` argument (positional or keyword) and its default, of `ApiFault` and of the router `reject`; the value of the key `code` of an error object in `static/client/api.mjs` |
> | API retry kinds | `src/smi_review/api` | the `retry_kind` argument (positional or keyword) and its default, of `ApiFault`; the value of the key `retry_kind` of an error object in `static/client/api.mjs` |
> | API next actions | `src/smi_review/api` | the values of the registry mapping; the value of the key `next_action` of an error object in `static/client/api.mjs` |
> | Ingestion wait codes | `src/smi_ingestion` | a `waiting=` keyword argument; the `code` argument and default of a function named `wait` |
> | Cost codes, Recent X codes, Polling codes | the owner module | the code argument of `EvidenceError` and its subclasses; the code argument of `require(condition, code)`; a dict entry or a keyword argument named `reason`, `code`, `failure_code` or `blocked_reason`; an assignment to a name or attribute that ends in `reason`; a string of a literal tuple that a `for` statement binds to a target name that ends in `reason` or `code`; the field argument of the cost `text(value, field)` helper (checked against the registry mapping) |
> | Polling statuses | `src/smi_monitoring/polling` | a dict entry or a keyword argument named `status` |
>
> In a slot, the checked literals are the slot expression and the string leaves of conditional expressions and of `or`/`and` expressions in it. A slot in the polling owner also accepts a code of the recent registry. An f-string or a string concatenation in a slot fails clause (a). An entry of `tools/registry_literal_exceptions.toml` also exempts its literal in its file from clause (a). Outside the boundary: positional arguments of other helper functions, values from names, calls and `getattr`, and tuples that a `for` statement binds to other target names.

Replace the last sentence of AC13 (documented list) with:

> A marker is an HTML comment that is the only content of its line and is outside a fenced block. A marker text inside a code span or with other text on its line is not a marker. A documented list is the set of code-span texts between `<!-- registry: <name> -->` and `<!-- /registry -->`. Each code span in the region is a code of the named registry or subset; a repeated code is allowed. `<name>` is one of `api-error-codes`, `api-retry-kinds`, `api-next-actions`, `ingestion-wait-codes`, `cost-codes`, `cost-refusal-reasons`, `cost-paused-reasons`, `cost-meter-failure-reasons`, `recent-x-codes`, `polling-codes`, `polling-statuses`.

In the consumer table, the row "Ingestion wait codes | `src/smi_ingestion/support/reader.py`" gets this fallback text:

> `waiting.code = 'unclassified_wait'`, `resumable: false`, for a stored object whose `code` is absent or is a JSON scalar. A stored value that is not an object, or whose `code` is a list or an object, keeps its baseline behavior and is a follow-up issue.

### AC16 — append

> `docs/development.md` also states: a name is checked only inside a code span; the shell text that is examined; that parsers are read statically and which `add_argument` forms are read; that a name resolves by a whole token and that comments count; the emission slots of AC13 and what is outside them; and the generator command.

### Changed rows

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R90 | real tree | AC8 at the H3 head, in the full writer checkout and inside a managed reader run | exit 0 in both; the report lists every real-tree failure found before allowlisting, every allowlist entry with its category and every corrected mention; at most 100 entries; no entry covers a mention that the document presents as an existing repository item | AC6, AC8 |
| R98 | C6.1 | a change to each of `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml` and `tools/generate_client_registry.py`, without approval; a change to `src/smi_review/static/client/registry.mjs` | `PROTECTED_CHANGE` for each of the four; none for `registry.mjs`; the other protected-list entries unchanged | AC17 |

### Added rows

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R101 | C1.7 | spans `b6c71381127b1bc2f4bc779d07902daa863c8c5d3e447e9bcd19d5575391874d`, `deadbeef`, `4bb5cd3`; span `abcdefg` (absent from the corpus) | first three not examined; `Missing name … "abcdefg"` | AC3 |
| R102 | C4.2 | spans `layout.json` and `selections.json` (no listed file has the name); span `check_docs.py`; span `KnowledgeAssistant.ask` | `Missing path … "layout.json"`; `Missing path … "selections.json"`; third resolves as a path (basename); fourth resolves as a symbol | AC3, AC4 |
| R103 | C4.2 | spans `ingestion_runs.checkpoint`; `ingestion_runs.gone_column`; `source_observations.coverage.discovery`; `ingestion_runs.NAME` (corpus has no token `NAME`) | first and third resolve; `Missing table … "ingestion_runs.gone_column"`; `Missing symbol … "ingestion_runs.NAME"` | AC4 |
| R104 | C4.2 | corpus with tokens `alpha` and `beta` in different files and no token `gamma_absent`; spans `alpha.beta`, `alpha.beta(1, WINDOW_END)`, `alpha.gamma_absent`, `GoneClass.method`; span `RecentMonitoring.gone_member` where `gone_member` is a token in another file | first two resolve; `Missing symbol` for the third, the fourth and the fifth | AC4 |
| R105 | C4.2 | spans `smi_costs.UsageAccounting` (imported in the package `__init__`); `smi_assistant.KnowledgeAssistant(db, workspace_id="local")`; `smi_assistant.KnowledgeAssistant(db, no_such_parameter=1)`; `smi_assistant.GoneName` | first two resolve; `Missing parameter … "smi_assistant.KnowledgeAssistant(no_such_parameter=)"`; `Missing module … "smi_assistant.GoneName"` | AC3, AC4 |
| R106 | C4.2 | in `docs/development.md`: spans `verification_clock`, `SMI_TEST_CLOCK_BASE`, `unbound_clock`; in `docs/x.md`: a name that is a token only in `tests/test_only.py`; the same name in `tests/client/AGENTS.md` | first three resolve; `Missing name` in `docs/x.md`; resolves in `tests/client/AGENTS.md` | AC4 |
| R107 | C3.2 | `bash` fence lines: `SAMPLE_INGESTION_RUN_ID='REPLACE_WITH_IMPORT_run_id'`; `PYTEST_ADDOPTS="--junitxml=x" uv run --locked python tools/gone.py`; `mkdir -p .scratch/evaluation` | first and third not examined; `Missing command … "uv run --locked python tools/gone.py"` | AC2, AC3 |
| R108 | C3.2 | `bash` fence lines: `uv run --locked python tools/check.py --static \| grep --color x`; `true && python tools/gone.py`; `smi-ingest migrate # --no-such`; `uv run --locked python tools/check.py --static > out.txt 2>&1` | first, third and fourth: no failure; `Missing command … "python tools/gone.py"` | AC2 |
| R109 | C3.2 | `bash` fence: `uv run --locked python - <<'PY'`, body line `python tools/gone.py`, line `PY`, then `python tools/gone2.py`; `console` fence: `$ smi-ingest publish-knowlege` and an output line `smi-ingest publish-knowlege` | only `Missing command … "python tools/gone2.py"` for the first fence; one `Missing command … "smi-ingest publish-knowlege"` at the `$ ` line for the second | AC2 |
| R110 | C3.5 | `bash` fence lines: `smi-ingest ingest "unterminated --max-requests 5`; last line of a fence `python tools/gone.py \` | first not examined; `Missing command … "python tools/gone.py"`; no traceback | AC2, AC5 |
| R111 | C3.2 | spans `smi-ingest --config PATH COMMAND`; `smi-ingest --config PATH <command>`; `smi-ingest --config PATH publish-knowlege`; `smi-ingest --config pilot.toml migrate`; `smi-ingest --evidence-dir` | first, second, fourth and fifth resolve; `Missing command … "smi-ingest --config PATH publish-knowlege"` | AC4 |
| R112 | C3.2 | spans `uv run --locked python tools/check.py [--base REV] [--static]`; `uv run --locked python tools/check.py [--stat]`; `--maxfail=0 --continue-on-collection-errors`; `--maxfail=0 --no-such-flag`; `--paused/--no-paused`; `--paused/--no-pausd` | first, third and fifth resolve; `Missing option … "--stat"`; `Missing option … "--no-such-flag"`; `Missing option … "--no-pausd"` | AC3, AC4 |
| R113 | C3.2 | spans `smi-ingest set-cost-ceiling --scope-id S --amount 1 --currency USD --period-start T --period-end T --paused`; `smi-review --no-schedule-operator`; `smi-ingest --help`; `smi-review --no-port`; `smi-ingest set-cost-ceiling --period-begin T` | first three resolve; `Missing option … "--no-port"`; `Missing option … "--period-begin"` | AC4 |
| R114 | C3.2 | spans `uv run --locked python tools/manage_role_worktrees.py create --layout L --role review --sha X`; the same with `creat`; `uv run --locked python tools/accept_role_worktrees.py --layout L --base B --sha X`; the same with `--shaa X` | first and third resolve; `Missing command` with the whole text of the second; `Missing option … "--shaa"` | AC4 |
| R115 | C3.2 | spans `uv run --locked python tools/manage_role_worktrees.py run --layout L --role review --run-id R -- uv run --locked pytest --no-such`; `smi-ingest --actor a migrate`; `smi-ingest migrate --dsn x` | all resolve (words after `--` are not checked; option placement is not checked) | AC4 |
| R116 | C3.2 | spans `python -m pytest --tb=short`; `python -m tools.h1.ci` | `Missing command … "python -m pytest --tb=short"`, and no failure with an allowlist entry of category `external_name`; second resolves | AC4, AC6 |
| R117 | C3.2 | spans `uv run --env-file .env smi-ingest ingest MANIFEST --max-requests 10`; the same with `--max-request 10`; `uv run --python 3.12 python tools/gone.py`; `uv run --locked pytest -q`; `uv sync --locked` | first resolves; `Missing option … "--max-request"`; `Missing command … "uv run --python 3.12 python tools/gone.py"`; last two not examined | AC3, AC4 |
| R118 | C3.5 | two repository classes define `read`, one with the parameter `include_synthetic`; spans `read(key, include_synthetic=True)`; `read(key, no_such_parameter=1)`; a third definition of `read` accepts `**kwargs` | first resolves; `Missing parameter … "read(no_such_parameter=)"`; with the third definition: no parameter failure | AC4 |
| R119 | C2.6 | listed `leases/review.active.json`: span `leases/<role>.active.json`; the same span with no such file; spans `src/**/schema.sql`, `tools/**/gone.rs`, `src/{smi_costs,gone}/schema.sql`, `<layout>/sources/review/x.json` | first resolves; `Missing path … "leases/<role>.active.json"`; third and fifth resolve; `Missing path … "tools/**/gone.rs"`; last not examined | AC3, AC4 |
| R120 | C3.4 | spans `./`, `docs/..`, `tools/`, `tools/check.py/`, `.mjs`; span `.sh` in a tree where no listed file name ends in `.sh` | first three and `.mjs` resolve; `Missing path … "tools/check.py/"`; `Missing path … ".sh"` | AC4 |
| R121 | C1 delimiters | line 1 ``stray ` tick``, line 2 blank, line 3 `` `tools/gone.py` `` and `` `x_absent_name` `` | `Missing path in docs/x.md:3: "tools/gone.py"` and `Missing name in docs/x.md:3: "x_absent_name"`; nothing from line 1 | AC2 |
| R122 | C1 delimiters | a `bash` fence inside a list item (indented); inside a `> ` quote; with the info string `Bash title="x"`, each with the line `python tools/gone.py`; an unclosed ```` ```python ```` fence with `` `tools/gone.py` `` up to the end of the document; a line indented 4 spaces with `` `tools/gone.py` `` | `Missing command … "python tools/gone.py"` for each of the first three; nothing for the unclosed fence; `Missing path … "tools/gone.py"` for the indented line | AC2 |
| R123 | C1 delimiters | inside a `> ` quote: a span that opens on line 3 with `` `uv run --locked python `` and closes on line 4 `> tools/gone.py` `` | `Missing command in docs/x.md:3: "uv run --locked python tools/gone.py"` | AC2, AC5 |
| R124 | C1 | a document whose line 1 has U+2028, `\x0c` and `\x85` before `` `tools/gone.py` ``; a document with `\r\n` line ends and a span on its third line; a document that starts with U+FEFF and then a `bash` fence with `python tools/gone.py` on line 2 | line 1 in the first; line 3 in the second; `Missing command in docs/x.md:2: …` in the third | AC2, AC5 |
| R125 | C3.4 | in a nested `AGENTS.md`: `[x](../gone.md "title")`; `[x](<../gone.md>)`; `[x](../gone.md#part)`; `[x]: ../gone.md`; `[x](https://example.com/a.md)` | `Missing path … "../gone.md"` once per line for the first three; nothing for the last two | AC2, AC4 |
| R126 | C4.2 | in `src/smi_costs/AGENTS.md`: the prose `Depends on smi_gone for admission.`; the text `` Depends on `smi_gone`. `` | nothing for the first; `Missing name … "smi_gone"` for the second | AC2 |
| R127 | C1.2 | `old_helper` is in the corpus only as `# def old_helper():` in `src/x.py`; only as `// function old_helper() {}` in a `.mjs` file; only in a Markdown file; nowhere | resolves in the first two cases; `Missing name … "old_helper"` in the last two | AC4 |
| R128 | C3.5 | corpus `src/x.py` with a syntax error and the token `broken_name`; corpus `src/y.py` with byte `0xff` and a name that is nowhere else; a 9 MiB JSON file under `examples/` | `broken_name` resolves; `Missing name` for the name of `src/y.py`; the JSON file is skipped; no extra line; no traceback | AC4, AC5 |
| R129 | C3.4 | tracked `docs/x.md` absent from the working tree; tracked symlink `docs/y.md -> /dev/zero`; a directory named `docs/z.md` that holds a tracked file | none is read; no line for them; no traceback; the exit code comes from the other documents | AC9 |
| R130 | C7.3 | the tree copied without a `.git` entry into a subdirectory of another Git repository; a run with `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE` exported for another repository; a run from another working directory | `Docs freshness needs a Git work tree.`, exit 1, for the first; output equal to a clean run for the other two | AC9 |
| R131 | C7.4 | `PYTHONIOENCODING=ascii` with the item `"docs/café.md"`; a tracked document `docs/a⏎b.md` (a newline in the name) with one failure; an item that holds U+2028, U+009F and U+202E | one line with a backslash escape for `é`, exit 1, no traceback; one line whose document is `"docs/a\nb.md"`; the item holds ` `, `\u009f` and `‮` | AC5 |
| R132 | C6.1 | a broken link and a missing path; installed checks pass and one freshness failure; one installed failure and freshness passes; failures on lines 9 and 10 of one document; installed checks pass and an invalid allowlist | `Broken link in …` then `Missing path …`, no passed line, exit 1; the installed passed line then the failure line, exit 1; the installed failure line then `Documentation freshness passed.`, exit 1; line 9 before line 10; the installed passed line then `Invalid docs freshness allowlist: …`, exit 1 | AC1, AC5 |
| R133 | C3.5 | one entry and its item fails on lines 3 and 9 of the document; the allowlist path is a directory; the allowlist file has mode 000; `reason = "​"`; `reason = " "`; `reason = "---"`; `reason = "x"` | both lines exempt and the entry is used; `Invalid docs freshness allowlist: …`, exit 1, for the next five; the last is valid | AC6 |
| R134 | C7.2 | `tools/check_docs.py` loaded with `importlib.util.spec_from_file_location` while `tools/` is not on `sys.path`; `python tools/check_docs.py` and `python tools/docs_freshness.py` started from another working directory | the module loads and `check_docs(root)` gives the installed result; `main()` also runs freshness; the output equals a run from the root | AC1 |
| R135 | C5.1 | `src/smi_review/configuration/operator.py` at the H3 head | no string literal equals a registered code; `REASONS` equals the 69 baseline strings and `STATUSES` the 10 baseline strings; each member is a named registry constant | AC12, AC14 |
| R136 | C5 unregistered | synthetic copy of `src/smi_monitoring/polling` with `return {'status': 'paused'}`; with `finish(status='paused')` | the agreement test fails for each, with file and line | AC13 |
| R137 | C5 unregistered | synthetic copy of `src/smi_costs` with `reason = ('cost_new_code' if c else COST_SCOPE_PAUSED)`; with `refuse(reason='cost_new_code')`; with `for gate, reason in (('enabled', 'cost_new_code'),)`; with `for field in ('scope_id', 'provider')`; synthetic polling copy with `self._finish(i, UNCERTAIN, 'live_x_new_code')` | fails for the first three, with file and line; the fourth and the fifth are outside clause (a) and do not fail it | AC13 |
| R138 | C5.1 | each baseline call of the cost `text(value, field)` helper with an empty value; a synthetic call `text(x, 'workspace')` in a copy of `src/smi_costs`; a synthetic `raise EvidenceError(f'invalid_cost_{name}')`; a direct call of `text('', 'workspace')` | `EvidenceError` with `invalid_cost_<field>`, byte-identical to the baseline, and the code is a registry constant; the agreement test fails for the two synthetic sites; `KeyError` for the direct call | AC10, AC13, AC14 |
| R139 | C5.1 | `inspect.signature` of `ApiFault.__init__` and of the router `reject`; the annotation of `CollectedBatch.waiting`; a `Literal['provider_pending']` in another file of `src/smi_ingestion` | defaults `'invalid_request'`, `400`, `'new-human-request'` and `'invalid_request'`, unchanged; the annotation uses the registry alias and `typing.get_args` of the alias equals the registry set; the agreement test fails for the other `Literal` | AC10, AC12, AC14 |
| R140 | C5.2 | synthetic copy of `src/smi_review/api` with `ApiFault('unavailable', 503, 'same_read')`; with `ApiFault(UNAVAILABLE, 503, retry_kind='same_read')`; with `ApiFault('no_such_code')` | the agreement test fails for each, with file and line | AC13 |
| R141 | C5 literal | synthetic client file with the object key `invalid_request:` (unquoted); with `['retry-read'].includes(a)`; with the template string `` `csrf_required` ``; `registry.mjs`; `freshness.mjs` with `'unavailable'` and an exception entry | the agreement test fails for the first three; the last two pass | AC12 |
| R142 | C5.2 | client `errorText({code: 'constructor'})`; `retryText({retry_kind: 'constructor'})`; an envelope with `retry_kind: 'constructor'` | the text of `error.unavailable` for the first two; the synthesized `unavailable` envelope for the third; unchanged from the baseline | AC13, AC14 |
| R143 | C5 literal | the literal `'provider_pending'` in `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`; the literal `'response_too_large'` in `src/smi_ingestion/adapters/bright_data.py` | the agreement test fails for the first; the second passes with no exception entry | AC12 |
| R144 | C4.2 | the text `<!-- registry: api-error-codes -->` inside a code span on a prose line, and inside a fence; a marked region that also has the span `refused`; a marked region in which one code appears twice | the first two are not markers and give no failure; the agreement test fails for `refused`, naming the document and line; the repeated code passes | AC13 |
| R145 | C5 generator | `uv run --locked python tools/generate_client_registry.py`; the same with one argument | the module content on stdout, exit 0, no file written, and `registry.mjs` equals the stdout bytes; a usage error with exit 2 | AC12 |
| R146 | real tree | clause (a) of the agreement test at the baseline before any site is edited, and at the H3 head | the report records the baseline result for each slot; at the H3 head the test passes; the `EvidenceError` codes of `src/smi_ingestion` outside the wait slots and the field-name tuples (`src/smi_costs/contracts.py:72`, `src/smi_costs/reconciliation.py:33`, `src/smi_monitoring/recent/store.py:123`) do not fail it | AC13 |
| R147 | C4.2 | spans `UNIQUE(task_id)`; `gone_function_xyz(1)` (no such token) | first resolves (token in a `schema.sql`); `Missing symbol … "gone_function_xyz(1)"` | AC4 |

## 6. Gap decisions

"Rows" are the rows of section 5. "Con." is the constraint of section 7.

| Gap | DECISION | Scope | Rows | Con. |
|---|---|---|---|---|
| G1 | A span of 7 or more hexadecimal digits only is not examined, before every class. | in | R101 | 27 |
| G2 | The AC3 insert applies only to a span that contains `/`. A bare `name.ext` span with a listed extension is a Path and gives `Missing path`. | in | R102 | 27 |
| G3 | A dotted span resolves by its first part: class (strict members); table with a lower-snake second part (column, kind `table`); otherwise every part by the Name rule (kind `symbol`). | in | R103, R104 | 26 |
| G4 | A module-qualified name can have a `(...)` suffix. The last part resolves when the module binds it at module level; an import counts. Keywords follow the Symbol keyword rule. | in | R105 | 26 |
| G5 | Test support files are in the corpus for every document. Test modules are not. | in | R106 | 25 |
| G6 | An assignment-only line in a shell fence is not examined. | in | R107 | 23 |
| G7 | Leading `NAME=value` words are removed; the command is then examined. | in | R107 | 23 |
| G8 | Simple commands are split at `\|`, `\|\|`, `&&`, `;`, `&`. Each Command-class one is examined. Redirections, inline comments, here-document bodies and console output lines are not examined. | in | R108, R109 | 23 |
| G9 | A line that cannot be split into shell words is not examined. A trailing `\` on the last line is dropped. No traceback. | in | R110 | 23 |
| G10 | A placeholder in the subcommand place is not checked. | in | R111 | 24 |
| G11 | Usage brackets are removed. A span that starts with `--` is split at whitespace and `/`; each `--` part is one option. | in | R112 | 24 |
| G12 | Parsers are read statically, with four closed option forms. | in | R113 | 24 |
| G13 | A parser in an imported repository file belongs to the program. Literal `choices` of the first positional argument are subcommands. | in | R114 | 24 |
| G14 | Words after `--` are not checked. | in | R115 | 24 |
| G15 | Option placement is not checked. An option of any parser of the program resolves. | out of scope (placement) | R115 | 24 |
| G16 | A `-m` module outside the repository gives `Missing command`. The mention is an `external_name` entry. R38 stays. | in, no new rule | R116 | — |
| G17 | After `uv run`, the program is the first later word that starts a Command form. No arity table. | in | R117 | 24 |
| G18 | A keyword resolves when one repository definition with that name has the parameter. Not checked when one accepts `**kwargs`. | in | R118 | 26 |
| G19 | Partial-segment placeholders match. `**` matches zero or more segments. `{…}` is a placeholder. A first-segment placeholder makes the path not examined. | in | R119 | 27 |
| G20 | The root and listed directories resolve. A trailing `/` needs a directory. A `.suffix` span resolves by file-name suffix. | in | R120 | 27 |
| G21 | A span stays inside one block; the block ends are a closed list. | in | R121 | 28 |
| G22 | Closed fence rules: leading whitespace and quote markers ignored, first info word in lower case, unclosed fence to the end. Indented code blocks are not recognized. | in | R122 | 28 |
| G23 | On a continued span line, leading whitespace and quote markers are removed. The line is that of the opening delimiter. | in | R123 | 28 |
| G24 | Lines end at `\n`, `\r\n`, `\r` only. One leading U+FEFF is removed. | in | R124 | 28 |
| G25 | Inline targets as the installed link check reads them, plus title and angle-bracket removal. Reference definitions and targets with `)` are out of scope. | in part | R125 | 28 |
| G26 | Prose without a code span is not examined. The contract records this reading of the ticket. | out of scope | R126 | 41 |
| G27 | A name that is a token only in a comment resolves. This is a stated limit of the Name rule. | in | R127 | 25 |
| G28 | A corpus file that is absent, not regular, over 8 MiB or not UTF-8 is skipped. A Python file that does not parse gives tokens only. No line. | in | R128 | 25 |
| G29 | A tracked checked document that is absent or not a regular file is not read. No line. | in | R129 | 30 |
| G30 | The root is the parent of the tool directory and needs a `.git` entry. The `git ls-files` child ignores inherited `GIT_*` location variables. The caller's directory does not matter. | in | R130 | 30 |
| G31 | Unencodable output is backslash-escaped. A document path with a character that is not printable is JSON-encoded. | in | R131 | 29 |
| G32 | Both checks run. Installed lines first. Each passed line prints for its own check only. The line sorts as a number. | in | R132 | 29 |
| G33 | An entry exempts all lines of its item in its document. A reason needs a letter or digit. A directory or unreadable allowlist is not valid. | in | R133 | 31 |
| G34 | `check_docs.py` loads and runs in every installed launch mode. | in | R134 | 29 |
| G35 | `operator.py` names the registry constants one by one. No operator subset in AC10. | in | R135 | 34 |
| G36 | `status` dict entries and keyword arguments in the polling owner are slots of the polling statuses. | in | R136 | 35 |
| G37 | Conditional and `or`/`and` string leaves and keyword arguments are checked. Positional arguments of helper functions are outside the boundary. | in part | R137 | 35 |
| G38 | The `invalid_cost_<field>` codes are registry constants, selected from a registry mapping. An f-string in a slot fails. | in | R138 | 36 |
| G39 | Defaults use registry constants. A `Literal` alias exists only in the registry module. | in | R139 | 37 |
| G40 | The `code` and `retry_kind` arguments of `ApiFault` are slots. | in | R140 | 35 |
| G41 | Unquoted keys, quoted strings and plain template strings count in the client files. Next-action values count. | in | R141 | 38 |
| G42 | The baseline already gives the documented fallback. No change. A row pins it. | in (pin only) | R142 | — |
| G43 | Baseline kept. Follow-up issue. No row asserts the exception. "Unknown code" at the reader means an absent or JSON-scalar `code` in a stored object. | out of scope | — | 40 |
| G44 | An owner module includes its nested directories. A literal of another owner's registry needs no exception entry. | in | R143 | 33 |
| G45 | A marker is alone on its line and outside fences. Every code span in a region is a list item. A repeated code is allowed. | in | R144 | 39 |

## 7. CONSTRAINTS (neutral; continue the list after 22)

23. In a shell fence, only simple commands of the Command class are examined. `NAME=value` prefixes, redirections, text after an unquoted `#`, here-document bodies and `console` lines without `$ ` are not examined. A line that cannot be split into shell words is not examined.
24. Parsers are read statically. The freshness check imports and runs no repository module other than its own tool files. The options and subcommands of a program are the union over its entry file and the repository files that it imports. The option forms and the placeholder forms are the closed lists of AC4. Option placement, short options, option values and words after `--` are not checked.
25. A name resolves when it equals a whole token of the text of a corpus file, or is one of the eight fixed words. The corpus includes the Python files under `tests/` whose name does not start with `test_`. A corpus file that cannot be read is skipped and gives no line.
26. A dotted span resolves by its first part: a repository class (members), a table with a lower-snake second part (column, kind `table`), or otherwise every part by the Name rule. A keyword is checked only against repository definitions that have the callable's name, and resolves when one of them has the parameter.
27. A span of 7 or more hexadecimal digits only is not examined. A bare `name.ext` span with a listed extension is a Path. A path whose first segment is a placeholder is not examined. A placeholder matches inside a segment, `**` matches zero or more segments, and a trailing `/` needs a directory.
28. Spans, fences, line ends and `AGENTS.md` link targets are read by the closed rules of AC2. Lines end at `\n`, `\r\n` or `\r`. One leading U+FEFF is removed.
29. `tools/check_docs.py` runs both checks in every installed launch mode. The installed lines come first. Each passed line prints only when its own check passes. The exit code is 1 when either check fails. Lines sort by document, line as a number, kind and item. A character that is not printable is `\uXXXX`-escaped in an item and in a document path. Unencodable output is backslash-escaped.
30. The repository root is the parent of the tool directory and holds a `.git` entry. `git ls-files` runs in the root without inherited `GIT_*` location variables. A tracked checked document that is absent or is not a regular file is not read.
31. An allowlist entry exempts every line of its document with its kind and item. A reason has at least one letter or digit. An allowlist path that exists and is not a readable regular file is not valid.
32. The allowlist number of constraint 7 is 100.
33. For AC10 to AC13 an owner module is the AC10 directory with every directory below it. A literal that equals a code of another owner's registry is outside AC12 for that file.
34. `operator.py` builds `REASONS` and `STATUSES` from individually named registry constants. AC10 has no operator subset.
35. Clause (a) of AC13 uses the per-registry slot table. Positional arguments of helper functions and run-time values are outside it. An f-string or a concatenation in a slot fails. An exception-file entry exempts its literal in its file from clause (a) and from AC12. The baseline result of clause (a) is recorded before a site is edited.
36. Each `invalid_cost_<field>` code of a baseline call site is a registry constant. The cost `text` helper takes it from a registry mapping. Each baseline call gives the baseline code.
37. A default parameter value that is a registered code is a registry constant. A `Literal` alias of a covered set exists only in its registry module and equals the set.
38. In the client files except `registry.mjs`, a quoted string, a template string without substitutions and an unquoted object key that equals an API error code, a retry kind or a next-action value is a literal under AC12.
39. A marker is an HTML comment that is alone on its line outside a fenced block. The documented list is the set of code-span texts in the region. Each is a code of the named registry or subset.
40. A stored `waiting` value that is not an object, or whose `code` is a list or an object, keeps its baseline behavior at `IngestedEvidence.run_lineage`. It is recorded as a follow-up issue. No row asserts it.
41. An `AGENTS.md` statement is checked through its code spans and link targets. `docs/development.md` states that a name is checked only inside a code span.
42. The generator is `tools/generate_client_registry.py`. It takes no argument, prints the module content to stdout and writes no file. The appendix gives the module path and the set names of every registry and subset before the first review round. The marker names are the closed list of AC13.

## 8. Rationale

**Name rule (C3, G3, G5, G27, T8, T9).** The probe found real, current values that the definition-based Name rule cannot resolve: SQL literals inside Python strings, keyword names, attribute uses and JSON values. AC6 forbids an allowlist entry for an existing item, and such a mention has no correction. The check would then be unsatisfiable on the real tree, which is the defect class of lesson ANSWER-003. A whole-token match has one edge to test, needs no JavaScript parser (T9) and keeps "no substring" (R3 and R5 still fail). Its cost is stated plainly: a name that survives only in a comment or in data resolves (R127). Paths, commands, options, class members and table columns stay strict, and these are the classes where stale documentation breaks a first run. Excluding comments would need one comment grammar for each file type and gives little.

**Dotted spans (G3, G4, G18).** About 50 distinct dotted spans in the checked documents are table columns, configuration keys, JSON field paths, variable calls and standard-library names. A column rule keeps the strict check where the schema is the single definition. The "every part is a token" rule still fails a removed class or method, because the token is gone. A keyword check against "any definition with that name" cannot give a false failure when several classes define `read` or `migrate`.

**Test names (C4, G5).** The fixture, the environment variable and the markers of `docs/development.md` are real items that must fail when they are renamed. Support files (`conftest.py`, `tests/support/`) hold them, and the markers are tokens of `pyproject.toml`. Test modules stay out, so a code that survives only in a test assertion still fails, which the plan wanted.

**Shell text (G6–G9, G17).** The real fences use environment prefixes, one here-document and assignment lines; they use no pipes. A small closed subset covers these and gives defined results for the forms that a writer adds next. Examining only Command-class commands removes the false `Missing name` of an assignment line. Skipping to the first program word after `uv run` avoids an arity table that goes stale with uv.

**Parsers (G10–G15, C9).** Importing the entry points would run repository code and make the result depend on the installed environment; a reader projection and CI must give the same result from the bytes of the commit. The baseline has only literal options, three `BooleanOptionalAction` forms and one `'--' + field` loop, so static reading is complete today. The union over parser files accepts an option in the wrong place; that is a missed failure, never a false one, and argparse itself reports placement at run time. A per-subcommand model would be a second argparse.

**External `-m` modules (G16).** The real tree has no such mention. A rule that exempts non-repository modules would also exempt a removed top-level package, which R38 must catch. The `external_name` category already exists for this case.

**Markdown subset (G21–G25).** A lone backtick must not swallow later spans, and fences in lists and quotes must be seen. The closed list gives one answer for each form in the gap list without a CommonMark implementation. Link targets follow the installed link check so that one document has one link grammar.

**AGENTS.md prose (G26).** The repository writes module and file names in code spans and links. A prose parser would guess. ANSWER-005 applies: the contract now records how the ticket sentence is read, and the development guide tells writers to use a code span.

**Refusals and context (G28–G31).** Each new refusal was checked against the real tree: every reader projection keeps the checked documents and has a `.git` entry, and no tracked corpus file is larger than 8 MiB. Skipping an unreadable corpus file cannot refuse the repository. Syntax errors are reported by the lint and test stages.

**Allowlist number (T8).** The plan gate set 80 from the plan's loose estimate of 40–60. The probe under the amended rules gives about 60–75, with an error of about 15. A stop at 80 would trip on measurement noise and cost a round without a different answer. 100 still stops a rule set that produces far more noise than measured. The categories, the list before allowlisting and the review of each entry are unchanged.

**Operator reasons (G35).** The operator's 69 reasons are the operator's choice of what to show. A subset in the cost or polling registry would put a consumer's policy into the owner and would change when the owner adds a code, against R27. Naming the constants keeps the selection in the consumer with no literal.

**Emission slots (C5, G36, G37, G40).** Clause (a) as written failed on the real tree in two ways: the ingestion owner raises an excluded vocabulary at the same call forms, and the owners iterate tuples of field names. A slot table for each registry is the closed list that lesson ANSWER-001 asks for. The cheap extensions close real shapes of the owners (`status` dicts, conditional reasons, keyword arguments, the two `ApiFault` slots). Positional helper arguments need a table for each helper; the consumers' documented fallbacks bound the harm of a missed one, and AC12 still forces every registered spelling through the registry.

**Cost text codes (G38).** The ticket says that emitters take their codes from the registry and that every emitted code is in it. An f-string that builds the code keeps a second definition of the family. The baseline has one such site and a fixed set of fields, so enumeration is small. The `KeyError` for an unmapped field is on an internal helper that no public interface reaches; every baseline call keeps its code byte for byte.

**Defaults and `Literal` (C7, G39).** A default that is a constant has the same run-time value. A `Literal` type cannot take a constant, and H5 will add type checking, so the type stays; one alias in the registry module keeps the spelling in one file, and a test compares it with the set.

**Client literals (G41).** An unquoted key is the same spelling as a quoted one, and a typing error in it maps nothing without an error. The next-action values are a covered registry.

**Unknown values (G42, G43, C8).** G42 was checked in the code: `ERROR_KEYS['constructor']` is a function, and the translator returns the fallback text for a key that is not an own property, so the documented fallback already holds. G43 raises at the baseline only for values that the save path refuses and that direct SQL alone can store. A change there is a behavior change, which requirement 4 and constraint 17 forbid; the plan gate already made it a follow-up.

**Owner scope (C6, G44).** The adapters emit the wait codes, and the ticket says that the emitting module owns the registry. Reading the owner as the directory tree keeps one registry in `src/smi_ingestion` and puts the adapters under "one spelling".

**Markers (G45).** `docs/development.md` must describe the marker syntax (AC16), so a marker inside a code span cannot count. Set equality with strict membership keeps a region to its codes and lets a table repeat one.

## 9. ESCALATE: none

No item shows that an H3 requirement cannot hold. G42 was the candidate (requirement 3 against requirement 4); the baseline already satisfies both.

For the product owner at the H3 sign-off, in addition to the two plan-gate notes:

1. A name in a code span resolves by a whole-token match in the source text, comments included. This is weaker than the plan's definition-based rule and is what makes the real tree pass.
2. The allowlist stop is 100 entries, not 80.
3. The stored-`waiting` shapes of G43 stay as a follow-up issue.
4. Positional arguments of helper functions are outside the unregistered-code detection.

## 10. Counts

- Questions of intent: 22 decided (0 open).
- Not-testable ACs: 9 resolved. The merged contract already settles T2 and parts of T1 and T4. The other items get new wording or a stated verification.
- Gaps: 45 decided. 38 in scope with a rule and rows. 2 in scope in part (G25, G37). 1 in scope by the existing rules, with a row only (G16). 1 already true at the baseline, with a pin row (G42). 3 out of scope (G15, G26, G43); R115 and R126 pin the first two.
- Contract conflicts named: 9 (C1–C9).
- Rows: 47 added (R101–R147), 2 changed (R90, R98), 0 removed.
- Contract text: 5 definitions changed or added, AC2 to AC4 replaced, appends to AC1, AC5, AC6, AC8, AC9, AC10, AC12, AC13 and AC16, one consumer-table cell.
- Constraints: 20 new (23–42); 1 revised (7, by 32).
- Escalations: 0. Spec requirement changes: 0.
