# H3 contract

Status: plan draft, not yet approved. The product owner's answers to the questions in `.scratch/pilot-roadmap/implementor/H3-plan-notes.md` (Q1–Q10) can change the covered-set table, AC10–AC15 and rows R65–R84. Source spec: `.scratch/pilot-roadmap/harness/tickets/H3-docs-freshness-registries.md`. Below it is cited as "H3 §<section>", and "§Req n" means requirement n. Baseline: `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`.

## Objective

Make the shared check fail when the documentation names something that no longer exists, and make each set of reason codes and failure codes one registry that every emitter, consumer and document agrees with. (H3 §Objective.)

## Definitions used by this contract

- **Checked documents**: every tracked `*.md` file under `docs/`, plus `README.md`, `GLOSSARY.md` and every `AGENTS.md` in the repository. `CLAUDE.md` symlinks are not read separately. These are not checked: `implementation-roadmap/`, `POPOSAL.md`, `FR.md`, `.scratch/`, `examples/**/README.md`, `assets/`.
- **Repository listing**: the output of `git ls-files --cached --others --exclude-standard`, limited to paths that exist in the working tree, together with every directory prefix of those paths. Spelling is compared byte for byte, without case folding and without Unicode normalization.
- **Resolution corpus**: the tracked files under `src/`, `tools/` and `examples/`, `.github/workflows/`, `pyproject.toml` and `compose.yaml`. For a checked document under `tests/`, the corpus also includes `tests/`.
- **Module**: a directory that contains its own `AGENTS.md`. A file belongs to the nearest such directory above it.
- **Freshness failure line**: `Missing <kind> in <document>:<line>: <item>`. `<kind>` is one of `path`, `command`, `option`, `module`, `symbol`, `parameter`, `name`, `table`. `<document>` is the path relative to the repository. `<line>` is the 1-based line of the opening delimiter. `<item>` is the JSON string encoding of the examined text (`json.dumps(..., ensure_ascii=False)`, with C0/C1 controls escaped).
- **Covered registry**: one of the sets in the table under AC10.

## Acceptance criteria

1. **AC1 — Entry points.** `uv run --locked python tools/check_docs.py` runs the installed link, physical-ERD and instruction-symlink checks and then the freshness check. Failure lines print to stdout. The command exits 1 when any check fails and 0 otherwise. On success it prints the installed line `Documentation links, physical ERD coverage and instruction symlinks passed.` and then `Documentation freshness passed.`. The freshness check is also runnable alone as `uv run --locked python tools/docs_freshness.py`, with the same freshness lines and exit codes. `tools/check.py` runs it through its existing `docs` stage. The stage names in `tools/check.py` and `tools/h1/evidence.py` `STAGES` do not change. [H3 §Req 1.]

2. **AC2 — Examined text.** In checked documents, the freshness check examines these items: (a) inline code spans, using CommonMark backtick-string delimiters, outside fenced code blocks (``` and ~~~); a span that continues across a line ending is joined with one space; (b) each command line inside a fenced block whose info string is `bash`, `sh`, `shell`, `zsh` or `console` (a leading `$ ` is removed, a trailing `\` joins the next line, and `#` comment lines are skipped); (c) entity names in `erDiagram` fences of `docs/data-model.md`; (d) markdown link targets in each `AGENTS.md` under `src/`, `tools/` and `tests/`. Text inside HTML comments is examined. Other fenced blocks are not examined. Text outside code spans is not examined. [H3 §Req 1.]

3. **AC3 — Classification.** Each examined span is put in the first class that matches:
   1. *Command*: the first word is `smi-ingest` or `smi-review`, or the span starts with `python`/`python3` followed by a path ending in `.py` or by `-m <module>`, or with `node` followed by a path ending in `.mjs`, or with `uv run` and uv options followed by one of the previous forms.
   2. *Option*: `--name`, `--name=value` or `--name VALUE`, where nothing comes before the option.
   3. *Route*: the span starts with `/`, or with an HTTP method and a space. It is not examined.
   4. *Path*: no whitespace, no `://`, does not start with `~`, and contains `/` or ends with one of `.py .mjs .js .json .toml .sql .md .yml .yaml .txt .html .css .cfg .lock .sh`. A trailing `:<digits>` or `#fragment` is removed first.
   5. *Module*: a dotted name whose first part is a top-level package under `src/` or is `tools`.
   6. *Symbol*: `Name.member` with optional `/member` alternatives and an optional `(...)` suffix, or `name(...)`.
   7. *Name*: an ASCII identifier `[A-Za-z_][A-Za-z0-9_]*`, optionally followed by `()`. Also `key=value` or `key: value`, where the value is an ASCII identifier, optionally quoted. Both the key and the value are names.
   8. Anything else is not examined. This includes spans that are empty, whitespace only, contain a non-ASCII character outside the path class, or consist of 7 or more hexadecimal digits only.
   [H3 §Req 1.]

4. **AC4 — Resolution.**
   - *Command*: the program exists. A repository script path is in the repository listing. A `-m` module resolves as a module. `smi-ingest`/`smi-review` are declared in `[project.scripts]` and their target function is defined. For a program that has subcommands, the first positional word after the program and its options is a subcommand that the parser defines. Each `--long` token after the program, up to any `=`, is an option string that the parser of that program, or of the named subcommand, defines, with the exact spelling. Abbreviations do not resolve. Options placed before the program (for example uv's `--locked`) and option values are not checked against the program.
   - *Option*: `--name` is defined by the parser of a repository program, or appears as a whole string literal (or as the prefix of one before `=`) in the resolution corpus.
   - *Path*: the path resolves in the repository listing when it is taken relative to the repository root or to the document's directory. `.` and `..` are normalized lexically. A path that leaves the root does not resolve. A placeholder segment (`<…>` or `{…}`) matches any one segment. `*` matches as a glob and needs at least one match. A bare file name without `/` resolves when a listed path has that exact basename.
   - *Module*: a `.py` file or a package directory with `__init__.py` exists for the dotted name. Otherwise the name minus its last part is a module, and the last part is defined at the module level.
   - *Symbol*: `Name` is a Python class or function defined in `src/` or `tools/`, or a name exported by a module under `src/smi_review/static/client/`. Each member is defined in the class body, in the body of a repository base class, or as a `self.<member>` assignment in the class. `name(...)` resolves when `name` is defined as a function, method or class. For a resolved Python callable, each `k=` keyword shown in the span is a parameter of that callable, unless the callable accepts `**kwargs`. When `k=` is not a parameter, the failure kind is `parameter` and the item is `"<callable>(<k>=)"`.
   - *Name*: one of these is true: the name is a Python or JS definition, assignment target, attribute assignment or parameter in the corpus; it is a table or column defined in a `schema.sql`; it equals a whole string literal in the corpus; or it is a key in a tracked JSON or TOML file in the corpus.
   - *ERD entity*: an entity name that is lower snake case must be a table that is created in a `schema.sql`. Other entity names are not checked.
   - *AGENTS.md link target*: it resolves like a path, relative to that `AGENTS.md`.
   [H3 §Req 1.]

5. **AC5 — Failure output.** Each unresolved item gives one freshness failure line. Lines have no duplicates and are sorted by document, line, kind and item. The installed messages (`Broken link in …`, `Missing physical ERD table: …`, `Expected relative CLAUDE.md -> AGENTS.md beside …`, `Missing document: …`, `Missing docs/data-model.md`) and the `check_docs(root)` return value for the installed checks do not change. No traceback is printed for any input. [H3 §Req 1; §Req 4.]

6. **AC6 — Allowlist.** `tools/docs_freshness_allowlist.toml` is tracked. Its only top-level key is `allow`, an array of tables. Each table has exactly the string keys `document`, `kind`, `item` and `reason`. `kind` is one of the AC5 kinds. `item` is the exact examined text. `reason` is 1–500 characters and not whitespace only. An entry exempts only the failure with the same document, kind and item. When an entry matches no failure, the check prints `Unused docs freshness allowlist entry: <document> <kind> <item-json>` and exits 1. A missing allowlist file gives no exemptions and no extra message. An allowlist that is not valid gives exactly one line `Invalid docs freshness allowlist: <detail>`, exit 1, and no freshness failure lines. The allowlist is not valid when: it is larger than 1 MiB, is not UTF-8 or has a BOM, is not valid TOML (this includes duplicate keys, nesting that the parser rejects, and integers that the parser cannot convert), has an unknown key, a missing key, a wrong type or an unknown kind, or has two entries with the same document, kind and item. [H3 §Req 1.]

7. **AC7 — Bounds.** A checked document larger than 8 MiB gives `Document too large for freshness check: <document>`. A document that is not valid UTF-8 gives `Unreadable document for freshness check: <document>`. Both exit 1. Run time grows at most linearly with document size: doubling a synthetic document from 1 MiB to 2 MiB takes no more than 2.5 times as long. [H3 §Req 1.]

8. **AC8 — Clean real tree.** At the H3 head, `uv run --locked python tools/check_docs.py` exits 0 on the real repository. Each baseline mention that does not resolve is either corrected in the document (the text changes and the named thing does not) or added to the allowlist with a reason. The implementation report lists every allowlist entry and every corrected mention. [H3 §Req 1; §Req 5.]

9. **AC9 — Read-only.** The freshness check opens no network or database connection, starts no subprocess other than `git ls-files`, and writes no file. After a run, success or refusal, tracked and nonignored untracked files are byte-identical. If the work tree is not a Git work tree, it gives `Docs freshness needs a Git work tree.` and exits 1. [H3 §Req 1.]

10. **AC10 — Covered sets.** Each covered set has one registry: one tracked Python module in the owner module. The registry defines each code once as a module-level constant of type exactly `str`, plus a `frozenset` of all the set's codes and the named subsets listed here. Each named subset is a `frozenset` built from the registry constants. [H3 §Req 2.]

    | Registry | Owner module | Codes | Named subsets |
    |---|---|---|---|
    | API error codes | `src/smi_review/api` | `invalid_request`, `not_found`, `csrf_required`, `unavailable`, `conflict`, `configuration_required`, `response_too_large` | — |
    | API retry kinds | `src/smi_review/api` | `same-read`, `exact-local-resume`, `new-human-request`, `operator-reconciliation`, `configuration-required`, `unknown-external-response` | — |
    | API next actions | `src/smi_review/api` | mapping `same-read→retry-read`, `exact-local-resume→resume-local`, `new-human-request→new-request`, `operator-reconciliation→reconcile`, `configuration-required→configure`, `unknown-external-response→inspect` | — |
    | Ingestion wait codes | `src/smi_ingestion` | `provider_pending`, `provider_operation_ambiguous` | — |
    | Cost codes | `src/smi_costs` | every code that `src/smi_costs` emits at the baseline (at least the 48 codes listed in the plan notes, Appendix A) | refusal reasons `{cost_control_missing, cost_scope_paused, cost_coverage_unavailable, cost_allowance_exhausted, cost_accounting_period_inactive}`; paused reasons `{cost_operation_already_executed, cost_operation_in_flight_or_uncertain}`; meter-failure reasons `{synthetic_service_bound_violated, provider_service_bound_or_meter_violated}` |
    | Recent X codes | `src/smi_monitoring/recent` | every code that `src/smi_monitoring/recent` emits at the baseline (at least the 40 codes in Appendix A) | — |
    | Polling codes | `src/smi_monitoring/polling` | every code that `src/smi_monitoring/polling` emits at the baseline and that is not in the recent registry (at least Appendix A plus `live_x_disabled`, `live_x_operation_authorization_required`, `live_x_source_use_authorization_required`, `live_x_credentials_required`, `live_x_response_unavailable`) | statuses `{activated, duplicate, deactivated, not_due, busy, waiting, collected, uncertain, discarded, ownership_lost}` |

    A code that both recent and polling emit (`invalid_recent_x_request`, `invalid_recent_x_version`, `monitoring_topic_version_conflict`, `recent_x_collection_not_permitted`) is in the recent registry only. The golden test (AC14) lists each registry's exact contents. The implementation report gives the baseline `file:line` of every code that is not in Appendix A.

11. **AC11 — Excluded sets.** These sets keep their installed definitions, and H3 adds no registry for them. The reason for each is recorded:
    - Task failure codes (`acquisition_tasks.failure_code` and the lineage allowlist `_FAILURE_CODES`): the worker stores any `EvidenceError` code from about 5 owners (about 210 codes); the lineage consumer has the documented fallback `unclassified_failure`.
    - The HTML error map `src/smi_review/views.py` `ERRORS`: it reads the open `EvidenceError` vocabulary of all owners and has the documented generic fallback.
    - Interpretation statuses (`coverage.interpretation.status`): two emitting owners; at the baseline the lineage consumer drops an unknown status and `task_views.interpretation_panel` raises `KeyError`.
    - Campaign coverage reasons (`insufficient_*`): at the baseline `views.py` raises `KeyError` for an unknown reason.
    - `ConfigurationError` codes, readiness `missing_prerequisites`, `smi-ingest` generic codes, schedule and campaign-discovery refusal reasons, task progress waiting reasons and cost `dispatch_guard` reasons: consumers pass the code through unchanged, and no second list of codes exists.
    - Status and outcome columns with SQL `CHECK` constraints: these are status values, not reason or failure codes, and the `CHECK` is their single definition.
    - Module-private sets (lineage stage labels, adapter coverage outcomes, promotion item states, alert and semantic outcomes and limitations, client freshness withhold reasons, quality labels, ingestion member reasons).
    [H3 §Req 2; §Out of scope.]

12. **AC12 — One spelling.** In each covered registry's owner module, and in each Python file that emits or consumes that set, no string literal equals a code of the set except in the registry definition. Exceptions are only the entries in the tracked file `tools/registry_literal_exceptions.toml` (keys `file`, `literal`, `reason`; same validation rules as AC6), used for the same spelling with a different meaning. Python consumers import the registry. The browser client reads the API registries from one tracked module `src/smi_review/static/client/registry.mjs`. Its content equals the output of the documented generator command, and no other client file has a literal for those codes outside the exception file. Emitters raise, return or store registry constants. [H3 §Req 2.]

13. **AC13 — Agreement test.** A test fails, naming the file and line, in each of these cases: (a) a recognized emission site in an owner module uses a code that is not in its registry; (b) an AC12 literal is found; (c) a listed consumer lacks a handler for a registered code and has no documented fallback; (d) an unknown code at a listed consumer does not give that consumer's documented fallback; (e) a marked documented list does not equal its registry or named subset. These are the recognized emission sites: calls of `EvidenceError` and its subclasses, `ConfigurationError` and `ApiFault`; `require(condition, code)` helpers; dict entries whose key is `reason`, `code`, `failure_code`, `blocked_reason` or `waiting`; assignments to names or attributes that end in `reason`; string elements of tuples iterated in a `for` statement in the owner module. Codes built at run time (f-strings, concatenation, values from `getattr`) are outside this recognition boundary. A documented list is the backticked codes between `<!-- registry: <name> -->` and `<!-- /registry -->` in a checked document. [H3 §Req 3.]

14. **AC14 — No behaviour change.** A new golden test states each registry's codes and named subsets as literals, equal to the baseline values. Operator `REASONS` equals the baseline set of 69 strings, and operator `STATUSES` equals the baseline set of 10 strings. Every existing test passes without modification through the shared check. No `schema.sql`, stored value, `/api/v1` route, response body, HTML or CLI output changes for any input, including unknown codes. No skip, xfail or deselection is added. [H3 §Req 4.]

15. **AC15 — Tests.** New test files cover: each AC3 class with a resolving and a failing case; each AC6 allowlist rule; AC7; a clean synthetic tree; the real tree (AC8); and AC12–AC14 for each covered registry. The new tests run through `uv run --locked python tools/check.py`. Existing test files are not edited. [H3 §Req 5.]

16. **AC16 — Documentation.** `docs/development.md` describes the freshness check in step 3 of the check list and in a new section. That section covers the examined text, the classes, the resolution rules, the failure line, the allowlist, the bounds and the standalone command. It also describes the registries, the literal-exception file, the client registry generator and where each registry lives. `tools/AGENTS.md` names `docs_freshness.py` and the allowlist. Each owner `AGENTS.md` (`src/smi_costs`, `src/smi_monitoring/recent`, `src/smi_monitoring/polling`, `src/smi_ingestion`, `src/smi_review/api`, `src/smi_review/static/client`, `src/smi_review/configuration`) states its registry module and the subsets it consumes. Marked documented lists exist for: API error codes and retry kinds (`docs/local-review.md`), ingestion wait codes (`docs/tasks.md`) and cost refusal reasons (`docs/costs.md`, which adds `cost_coverage_unavailable`). [H3 §Req 6.]

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R1 | C1.1 | `docs/x.md` line 1: `` `tools/check.py`는 계속 `` | no failure | AC2, AC4 |
| R2 | C1.1 | line 1: `` `tools/gone.py`の新作 `` and `` 新作`tools/gone.py` `` | `Missing path in docs/x.md:1: "tools/gone.py"` (one line after dedupe) | AC4, AC5 |
| R3 | C1.2 | span `check_doc` (corpus has only `check_docs`); span `check_docs_extra` | `Missing name … "check_doc"`; `Missing name … "check_docs_extra"` | AC4 |
| R4 | C1.3 | tracked `docs/café.md` (NFC); span with NFD spelling `docs/café.md` | `Missing path … "docs/café.md"` (NFD text) | AC4 |
| R5 | C1.3 | span `cafe_mode` where the corpus has only `café_mode` | `Missing name … "cafe_mode"` | AC4 |
| R6 | C1.4 | `｀tools/gone.py｀` (full-width backticks) | no span; no failure | AC2 |
| R7 | C1.4 | span `tools／check.py` (full-width slash) | `Missing path … "tools／check.py"` | AC3, AC4 |
| R8 | C1.5 | span `TOOLS/check.py` on a case-insensitive volume where `tools/check.py` exists | `Missing path … "TOOLS/check.py"` | AC4 |
| R9 | C1.5 | span `İnspect`; span `straße` | not examined; no failure | AC3 |
| R10 | C1.6 | span `新`; span `新は` | not examined; no failure | AC3 |
| R11 | C1.7 | ``` `` `` ```, `` ` ` ``, `` `...` ``, `` `🙂` `` | not examined; no failure | AC3 |
| R12 | C1.8 | `` `old_helper` was removed `` (`old_helper` absent) | `Missing name … "old_helper"`; with an allowlist entry (document, `name`, `old_helper`, reason): no failure | AC4, AC6 |
| R13 | C1 delimiters | ``` `` tools/gone.py `` ``` | `Missing path … "tools/gone.py"` | AC2 |
| R14 | C1 delimiters | `\`tools/gone.py\`` | no span; no failure | AC2 |
| R15 | C1 delimiters | span opening on line 3: `` `uv run --locked python`⏎`tools/gone.py` `` | `Missing command in docs/x.md:3: "uv run --locked python tools/gone.py"` | AC2, AC5 |
| R16 | C1 delimiters | `<!-- \`tools/gone.py\` -->` | `Missing path … "tools/gone.py"` | AC2 |
| R17 | C1 delimiters | fenced ```` ```python ```` block containing `` `tools/gone.py` `` | not examined; no failure | AC2 |
| R18 | C1 delimiters | fenced ```` ```bash ```` line `$ uv run --locked python tools/gone.py \`⏎`  --static` | `Missing command … "uv run --locked python tools/gone.py --static"` | AC2, AC4 |
| R19 | C2.1 | allowlist entry (`docs/a.md`, `name`, `pgvector`); `pgvector` in `docs/a.md` and `docs/b.md` | only `Missing name in docs/b.md:…: "pgvector"` | AC6 |
| R20 | C2.1 | allowlist entry (`docs/a.md`, `path`, `pgvector`); `pgvector` is a name failure | the name failure stays, plus `Unused docs freshness allowlist entry: docs/a.md path "pgvector"`; exit 1 | AC6 |
| R21 | C2.3 | property: tree T, then T plus one more mention | failures(T) ⊆ failures(T + mention) | AC5 |
| R22 | C2.3 | property: allowlist A, then A plus one entry that matches failure F | failures(A + entry) = failures(A) − {F} | AC6 |
| R23 | C2.3 | allowlist entry whose item now resolves | `Unused docs freshness allowlist entry: …`; exit 1 | AC6 |
| R24 | C2.4 | 5,000-character path span `a/a/…/a.py` | `Missing path …` with the full item; no exception | AC4, AC5 |
| R25 | C2.4 | document of 8 MiB + 1 byte | `Document too large for freshness check: docs/x.md`; exit 1 | AC7 |
| R26 | C2.5 | allowlist file absent; tree has one failure | that failure line only; exit 1 | AC6 |
| R27 | C2.5 | registry subset composition: a new code added to the cost registry only | operator `REASONS` unchanged (69 strings); `safe_reason` of that code = `operator_command_failed` | AC10, AC14 |
| R28 | C2.6 | path span `src/<package>/schema.sql` | resolves (placeholder); no failure | AC4 |
| R29 | C2.6 | path span `outputs/<role>/state.json` | `Missing path … "outputs/<role>/state.json"` unless allowlisted | AC4, AC6 |
| R30 | C2.6 | glob `src/smi_review/static/client/*.mjs`; glob `tools/*.rs` | first resolves; `Missing path … "tools/*.rs"` | AC4 |
| R31 | C2.6 | bare file name `schema.sql`; `layout.json` | first resolves (basename); `Missing path … "layout.json"` | AC4 |
| R32 | C3.1 | allowlist with inline tables nested 10,000 deep | `Invalid docs freshness allowlist: …`; exit 1; no traceback | AC6 |
| R33 | C3.2 | span `smi-review --offline` (parser defines `--offline-manifest`) | `Missing option in …: "--offline"` | AC4 |
| R34 | C3.2 | span `uv run --locked python tools/check.py --stat` | `Missing option … "--stat"` | AC4 |
| R35 | C3.2 | span `uv run --locked python tools/check.py --static`; `smi-ingest --config PATH migrate` | resolve; no failure (uv's `--locked` is not checked against `check.py`) | AC4 |
| R36 | C3.2 | span `smi-ingest publish-knowlege`; `smi-ingest publish-knowledge` | `Missing command … "smi-ingest publish-knowlege"`; second resolves | AC4 |
| R37 | C3.2 | bare option `--maxfail=0`; `--no-such-flag` | first resolves (literal in `tools/check.py`); `Missing option … "--no-such-flag"` | AC4 |
| R38 | C3.2 | span `python -m smi_missing`; `docker compose up -d --wait postgres` | `Missing command … "python -m smi_missing"`; docker span not examined | AC3, AC4 |
| R39 | C3.3 | allowlist `reason = 1` followed by 5,000 digits | `Invalid docs freshness allowlist: …`; exit 1; no traceback | AC6 |
| R40 | C3.4 | in `docs/x.md`: `../../../../etc/passwd` | `Missing path …` (leaves root) | AC4 |
| R41 | C3.4 | tracked directory symlink `docs/alias -> ../tools`; span `docs/alias/../tools/check.py` | `Missing path …` (lexical result `docs/tools/check.py`) | AC4 |
| R42 | C3.4 | untracked symlink `docs/link -> ../src`; span `docs/link/smi_costs` | `Missing path …` | AC4 |
| R43 | C3.4 | tracked symlink `src/smi_costs/CLAUDE.md` named as a span | resolves | AC4 |
| R44 | C3.4 | in `src/smi_monitoring/alerts/AGENTS.md`: `` `../semantic/` ``; `` `../gone/` `` | first resolves; `Missing path in src/smi_monitoring/alerts/AGENTS.md:…: "../gone/"` | AC4 |
| R45 | C3.4 | nested AGENTS.md link `[x](../../docs/gone.md)` | `Missing path in <that AGENTS.md>:…: "../../docs/gone.md"` | AC2, AC4 |
| R46 | C3.5 | empty allowlist file | valid; zero entries | AC6 |
| R47 | C3.5 | entry without `reason`; `reason = ""`; `reason = "   "`; `reason = 5`; extra key `line = 3`; `kind = "thing"` | `Invalid docs freshness allowlist: …` for each; exit 1 | AC6 |
| R48 | C3.5 | duplicate key in one table; two identical entries | `Invalid docs freshness allowlist: …` | AC6 |
| R49 | C3.5 | allowlist with a UTF-8 BOM; with byte `0xff` | `Invalid docs freshness allowlist: …` | AC6 |
| R50 | C3.5 | checked document with byte `0xff` | `Unreadable document for freshness check: docs/x.md`; exit 1 | AC7 |
| R51 | C3.6 | allowlist of 1 MiB + 1 byte | `Invalid docs freshness allowlist: …` | AC6 |
| R52 | C3.6 | synthetic document 1 MiB, then 2 MiB | time ratio ≤ 2.5 | AC7 |
| R53 | C3.7 | stored `ingestion_runs.waiting` JSONB `{"code": "future_wait"}`, then `{"code": 5}`, `{"code": true}`, `{"code": null}` (SQL on real PostgreSQL) | `IngestedEvidence.run_lineage` gives `waiting.code: 'unclassified_wait'` for each, `resumable: false`; unchanged from baseline; no exception | AC13, AC14 |
| R54 | C3.7 | stored `cost_admissions.reason` = `'future_code'`, then a 5,000-character string (SQL) | the cost views and task progress show the stored text escaped, unchanged from baseline | AC14 |
| R55 | C3.7 | stored polling occurrence `reason` = `'future_code'` (SQL) | `recent_views` renders it escaped, unchanged; the operator command reports `operator_command_failed` | AC13, AC14 |
| R56 | C4.1 | `docs/development.md` step 3 | names link, ERD, symlink and freshness checks, and the standalone command | AC16 |
| R57 | C4.2 | `docs/costs.md` refusal list | marked list = refusal reasons subset (5 codes, adds `cost_coverage_unavailable`) | AC13, AC16 |
| R58 | C4.2 | `docs/local-review.md` | marked lists = 7 API error codes and 6 retry kinds | AC13, AC16 |
| R59 | C4.2 | `docs/tasks.md` wait codes | marked list = `provider_pending`, `provider_operation_ambiguous` | AC13, AC16 |
| R60 | C4.2 | synthetic marked list with one extra code; with one code missing | agreement test fails, naming document and line | AC13 |
| R61 | C4.3 | not applicable: H3 adds no second version or mode | — | — |
| R62 | C5.1 | each of the 7 API error codes through `ApiFault(code)` and client `errorText` | `.code` = the same code; client text = its `ERROR_KEYS` translation; unchanged | AC13, AC14 |
| R63 | C5.2 | `ApiFault('future_code')`; client `errorText({code: 'future_code'})` | `.code == 'unavailable'`; text of `error.unavailable` | AC13 |
| R64 | C5.1 | each retry kind through `ApiFault(retry_kind=…)`, client `RETRY_KINDS` and `retryText` | unchanged; registry = client registry module | AC12, AC13 |
| R65 | C5.2 | `ApiFault(retry_kind='future')`; client envelope with `retry_kind: 'future'` or `next_action: 'future'` | `'unknown-external-response'`; client returns its synthesized `unavailable` envelope (baseline) | AC13 |
| R66 | C5.1 | each wait code from the TikTok keyword and Bright Data adapters through `EvidenceStore` save and task progress | stored and shown unchanged | AC13 |
| R67 | C5.2 | `EvidenceStore` save with `waiting='future_wait'` | `EvidenceError('invalid_collection_wait')`; no write | AC13 |
| R68 | C5.1 | each meter-failure reason at `smi_assistant`, `smi_campaigns` (2 sites), `smi_monitoring/semantic` and `smi_costs` | sites import the registry; outputs unchanged | AC12, AC14 |
| R69 | C5.1 | each cost refusal reason through admission, task progress, polling occurrence, `campaigns.responses` and supplementation | values unchanged | AC13, AC14 |
| R70 | C5.2 | `safe_reason('future_code')`, `safe_reason(5)`, `safe_reason(None)`, `safe_reason('invalid_recent_x_source_time')` | `operator_command_failed` for each (baseline) | AC13, AC14 |
| R71 | C5.2 | operator status `'future'` | `failed` (baseline) | AC13, AC14 |
| R72 | C5.1 | codes emitted by both recent and polling (4 codes) | defined once in the recent registry; polling imports it | AC10, AC12 |
| R73 | C5 literal | synthetic copy of `src/smi_costs` with `raise EvidenceError('cost_scope_paused')` (literal) | agreement test fails at that file and line | AC12, AC13 |
| R74 | C5 literal | same with the literal in a `require(...)` call, in a `{'reason': …}` dict, in an assignment to `reason`, and in a `for … in ((…, 'cost_scope_paused'),)` tuple | fails once per mechanism | AC12, AC13 |
| R75 | C5 literal | literal `'csrf_required'` in `src/smi_review/static/client/api.mjs` outside the registry module | agreement test fails | AC12 |
| R76 | C5 unregistered | synthetic `raise EvidenceError('cost_new_code')` in `src/smi_costs` | agreement test fails: unregistered code | AC13 |
| R77 | C5 exceptions | entry in `tools/registry_literal_exceptions.toml` for literal `'unavailable'` in a file where it has another meaning | that literal passes; an entry that matches nothing fails the test | AC12 |
| R78 | C5 types | every registry member | `type(code) is str`; `json.dumps(code) == '"' + code + '"'` | AC10, AC14 |
| R79 | C5 generator | edit one code in `registry.mjs` by hand | agreement test fails (differs from generator output) | AC12 |
| R80 | C6.1 | existing `tests/test_repository_checks.py` | passes unmodified | AC5, AC14 |
| R81 | C6.1 | full existing suite, existing `/api/v1`, HTML and CLI tests | pass unmodified; no `schema.sql` diff | AC14 |
| R82 | C6.2 | run `tools/check_docs.py` on a clean tree | tracked and nonignored untracked files byte-identical; no DB or network connection | AC9 |
| R83 | C6.3 | run with an invalid allowlist (R47) | exit 1; tree byte-identical | AC6, AC9 |
| R84 | C6.1 | `tools/check.py` stages | unchanged names and order; a freshness failure fails the `docs` stage with exit 1, and later stages do not run | AC1 |
| R85 | C7.1 | `uv run --locked python tools/check.py --static` from the control checkout with `VIRTUAL_ENV` set to a foreign virtual environment and its `bin` first on `PATH` | same `docs` stage result as a clean environment | AC1 |
| R86 | C7.2 | new tests run with `SMI_CHECK_BASE`, `PYTEST_ADDOPTS` and `PYTHONPYCACHEPREFIX` exported by the tools | pass | AC15 |
| R87 | C7.3 | `git` found as the real executable on `PATH` | freshness runs; with `git` missing: `Docs freshness needs a Git work tree.`; exit 1 | AC9 |
| R88 | C7.4 | success run | nothing written to stderr | AC1 |
| R89 | C7.5 | one non-stub run each of `uv run --locked python tools/check_docs.py`, `uv run --locked python tools/docs_freshness.py` and the client registry generator | outputs kept as evidence | AC1, AC12 |
| R90 | real tree | AC8 at the H3 head | exit 0; the report lists every allowlist entry and every corrected mention | AC8 |

C3 rows for argv: `tools/docs_freshness.py` takes no arguments. Any argument gives the argparse usage error with exit 2 and `allow_abbrev=False` (R34 covers documented flags).

## Interfaces touched

- New: `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml`, the registry generator command (under `tools/`), `src/smi_review/static/client/registry.mjs`, and one registry module in each owner in the AC10 table.
- Changed: `tools/check_docs.py` (`main` also runs freshness; `check_docs(root)` is unchanged). The emitters and consumers of the covered sets in `src/smi_costs`, `src/smi_monitoring/recent`, `src/smi_monitoring/polling`, `src/smi_ingestion` (contracts, evidence, support reader, TikTok keyword and Bright Data adapters), `src/smi_review/api`, `src/smi_review/configuration/operator.py`, `src/smi_review/static/client` (`api.mjs`, `i18n.mjs`), `src/smi_assistant/store.py`, `src/smi_campaigns/store.py`, `src/smi_monitoring/semantic/store.py`. Docs: `docs/development.md`, `docs/local-review.md`, `docs/costs.md`, `docs/tasks.md`, and other checked documents only where AC8 corrects a mention. `tools/AGENTS.md` and the AC16 owner `AGENTS.md` files.
- Unchanged: `/api/v1` routes and bodies, every `schema.sql`, stored values, CLI output, code values, `tools/check.py` stage list, `tools/h1/evidence.py` `STAGES`.

## Out of scope

The Hypothesis strategy library (H4). Wider lint rules, type checking and coverage (H5). Mutation testing (H6). New product behaviour. A change to any code value. The AC11 excluded sets. A correction of the code drift recorded in the plan notes (Appendix B). Routes and HTTP paths in documentation. Documentation outside the checked documents. Non-ASCII identifiers.

## Risk flags

- Migration/DDL: none.
- Auth/secrets/credentials/live provider: none. No live provider call. The freshness check does not read `.env` files, because ignored files are not in the repository listing.
- Public `/api/v1` change: none. The client reads the same codes from a new module.
- `tools/check.py`/CI/agent config/protected files: `tools/check_docs.py` is protected (H1 rule R71). The `AGENTS.md` changes are protected. If Q7 is accepted, `tools/h1/git_inputs.py` (protected) and `docs/development.md` protected-path list change. `tools/check.py` and CI do not change. All need the product owner's exact approval under the H1 channel.
- Expected product diff: about 500–700 lines of tools (freshness check and generator), 300–500 lines in `src/` (registries and site edits, about 200 literal sites), 800–1,200 lines of new tests, 150–300 lines of docs and allowlist.
