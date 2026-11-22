# H3 plan gate

Reviewed the [H3 ticket](../harness/tickets/H3-docs-freshness-registries.md), the [contract](../contracts/H3-contract.md), the [plan notes](../implementor/H3-plan-notes.md), `tools/check_docs.py`, `tools/h1/git_inputs.py` `protected()`, the H2 reader rules, earlier answers and lessons ANSWER-001 to ANSWER-005. `POPOSAL.md` and `docs/functional-requirements.md` set no requirement for this harness ticket. No tests were run and no product file was changed.

## VERDICT: APPROVED WITH CHANGES

The six requirements stay. The sixteen ACs cover them after the changes below. This approval is for intent. It approves no protected bytes; the product owner's exact approval and close sign-off stay required.

## Contract changes

Ten AC or definition changes, one added AC (AC17), two changed rows, ten added rows (R91–R100), nothing removed.

### Definitions (ready to paste)

**Checked documents — replace the list of documents that are not checked with:**

> These are not checked: `implementation-roadmap/`, `POPOSAL.md`, `FR.md`, `.scratch/`, `assets/`. `examples/**/README.md` is checked.

**Repository listing — replace with:**

> **Repository listing**: every path in the Git index (`git ls-files --cached`), whether or not the file is present in the working tree, plus every untracked nonignored path that exists (`git ls-files --others --exclude-standard`), together with every directory prefix of those paths. Spelling is compared byte for byte, without case folding and without Unicode normalization. The result is the same in a full checkout and in a sparse reader projection of the same commit.

**Resolution corpus — append:**

> Markdown files are never part of the resolution corpus.

**Add:**

> **Crossing set**: a set of reason codes or failure codes that one owner module emits and that a consumer outside that owner enumerates (an allowlist, a map or a branch on the code value), or that a checked document lists. A test alone does not make a set crossing. The H3 ticket's words "or a test" are read this way.
>
> **Dropped** means that a consumer produces no output or record for an item that has an unknown code. **Masked** means that a consumer reports an unknown code as a different registered code or as success. A documented generic fallback value is neither.

### AC changes (ready to paste)

**AC3 — insert before class 4 (Path):**

> A span of the shape `Name.member/member…` (the text before the first `/` contains a `.`, and every later part is an ASCII identifier), with an optional `(...)` suffix, is a *Symbol* unless it resolves as a path in the repository listing.

**AC4, Symbol — replace the two keyword sentences with:**

> For a resolved Python function or method, each `k=` keyword at the top level of the span's parentheses is a parameter of that callable. For a class, the parameters are those of its `__init__`, or, for a dataclass, the annotated fields of the class body and of its repository base classes. A keyword is not checked when the callable accepts `**kwargs`, when the parameter set cannot be read by these rules, or when the argument text cannot be parsed. When a checked `k=` is not a parameter, the failure kind is `parameter` and the item is `"<callable>(<k>=)"`.

**AC4, Name — replace with:**

> *Name*: one of these is true: the name is a Python or JS definition, assignment target, attribute assignment, parameter or imported name in the corpus; it is a table or column defined in a `schema.sql`; it equals a whole string literal in the corpus; it is a key in a tracked JSON or TOML file in the corpus; or it is one of `None`, `True`, `False`, `null`, `true`, `false`, `undefined`, `NaN`. No rule resolves a name by substring.

**AC6 — replace** "Each table has exactly the string keys `document`, `kind`, `item` and `reason`." **with:**

> Each table has exactly the string keys `document`, `kind`, `item`, `category` and `reason`. `category` is one of `runtime_path` (a path that exists only at run time or outside the repository), `history` (a removed or renamed item that the document describes as past), `external_name` (a name that belongs to a third-party tool, library or service), `example` (an invented value that the document uses as an illustration) and `planned` (an item that the document describes as not installed). An entry never covers a mention that the document presents as an existing repository item; such a mention is corrected in the document.

An unknown or missing `category` makes the allowlist not valid.

**AC7 — replace the last sentence with:**

> Run time grows at most linearly with document size. The test measures CPU time, takes the minimum of at least three runs for a 1 MiB and for a 2 MiB synthetic document, and requires a ratio of at most 3. It passes while another full suite runs on the same machine.

**AC8 — append:**

> Before any allowlist entry is written, the implementation report records the complete list of real-tree failures under this contract's rules, with the kind and the intended category or correction of each. If more than 80 allowlist entries are needed, the Implementor stops and returns the list as a question; the rules are not loosened and the allowlist is not widened without a decision.

**AC10 — replace the last two sentences with:**

> The contract appendix lists the exact codes of every registry and named subset, with the baseline `file:line` of each code that is not in the plan notes' Appendix A. The appendix is complete before the first review round. A code found later is added by a contract amendment. The golden test (AC14) equals the appendix.

**AC11 — append:**

> The polling statuses are covered although they are status values: a consumer outside the owner (`smi_review/configuration/operator.py`) enumerates them, and no SQL `CHECK` defines them. The implementation report lists each excluded crossing set with its consumers' behavior for an unknown value and each drift item of the plan notes' Appendix B. H3 changes none of them. They are recorded as follow-up issues.

**AC12 — append:**

> This rule covers the files under `src/` and `tools/` that the AC13 consumer table names, and every Python file of each owner module. Test files are outside it and keep their literals. The generator output is deterministic: the same registries give byte-identical content, with no timestamp and no environment-dependent text. The equality test computes the expected content in memory and writes nothing into the source tree.

**AC13 — insert after the first sentence:**

> The contract contains one closed consumer table: for each registry and named subset, each consumer file, how it handles each registered code, and its documented fallback for an unknown code. "Listed consumer" means a row of that table. The table has at least the consumers and fallbacks of rows R53–R55 and R62–R72. A marker that is not closed, that is nested, or that names an unknown registry or subset fails the test, naming the document and line.

**AC15 — replace** "each AC3 class with a resolving and a failing case" **with:**

> each AC3 class with a resolving and a failing case, and each failure kind of the freshness failure line (`path`, `command`, `option`, `module`, `symbol`, `parameter`, `name`, `table`) with at least one failing case

**AC16 — append:**

> `docs/development.md` adds the four AC17 paths to its protected-path list. The changed documents under `docs/` keep the repository's documentation writing rule and their headings.

**Add AC17:**

> 17. **AC17 — Protected paths.** `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml` and the registry generator script under `tools/` are protected paths of the H1 guard. A change to any of them without exact approval gives `PROTECTED_CHANGE`. No other entry of the protected list changes. `src/smi_review/static/client/registry.mjs` is not protected; the AC12 equality test guards it. [H3 ticket header; §Req 1.]

### Changed rows (ready to paste)

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R52 | C3.6 | synthetic document 1 MiB, then 2 MiB; CPU time, minimum of three runs each; repeated while a second full suite runs | ratio ≤ 3 in both conditions | AC7 |
| R90 | real tree | AC8 at the H3 head, in the full writer checkout and inside a managed reader run | exit 0 in both; the report lists every real-tree failure found before allowlisting, every allowlist entry with its category and every corrected mention; at most 80 entries; no entry covers a mention that the document presents as an existing repository item | AC6, AC8 |

### Added rows (ready to paste)

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R91 | C6.1 | sparse projection of a commit where tracked `docs/x.md` names tracked `.scratch/pilot-roadmap/orchestration-state.md`, and that file is absent from the working tree; the same commit in a full checkout | the mention resolves in both; the complete output is equal in both | AC4 |
| R92 | C1 delimiters | span `RecentMonitoring.read_window/read_topic`; span `RecentMonitoring.read_window/gone_member`; span `docs/monitoring.md` | first resolves as a symbol; `Missing symbol … "RecentMonitoring.read_window/gone_member"`; third resolves as a path | AC3, AC4 |
| R93 | C2.6 | spans `null`, `None`, `true`, `Jsonb` (imported in `src/`), `Jsonc` | first four resolve; `Missing name … "Jsonc"` | AC4 |
| R94 | C3.5 | spans `QuantitativeAlerts(recent, threshold=...)`; `QuantitativeAlerts(recent, treshold=...)`; `VolumeThreshold(minimum_ratio=2)`; a call of a function that accepts `**kwargs` with `anything=1`; `QuantitativeAlerts(recent, threshold=` (unbalanced) | first and third resolve; `Missing parameter … "QuantitativeAlerts(treshold=)"`; fourth has no parameter failure; fifth has no parameter failure and no exception | AC4 |
| R95 | C3.5 | allowlist entry without `category`; with `category = "misc"`; with each of the five valid categories | `Invalid docs freshness allowlist: …` for the first two, exit 1; the five valid entries are accepted | AC6 |
| R96 | C4.2 | marked list with no closing marker; a marker inside another marker; `<!-- registry: no_such_registry -->` | the agreement test fails for each, naming document and line | AC13 |
| R97 | C5 generator | the generator run twice on the same registries; the equality test run in a source tree whose files are read-only | byte-identical output with no timestamp; the test passes and writes nothing into the source tree | AC12 |
| R98 | C6.1 | a change to each of `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml` and the generator script, without approval; a change to `src/smi_review/static/client/registry.mjs` | `PROTECTED_CHANGE` for each of the four; none for `registry.mjs`; the other protected-list entries unchanged | AC17 |
| R99 | C7.1 | `tools/check_docs.py` in a detached-HEAD checkout made as the CI workflow makes it, for a push event and for a pull-request event | the same freshness result as the writer checkout of that commit | AC1 |
| R100 | C2.6 | checked document `examples/curated/jp-kbeauty-tiktok-2026-10-05/README.md` with a span `tools/gone.py`; `POPOSAL.md` with the same span | `Missing path in examples/curated/jp-kbeauty-tiktok-2026-10-05/README.md:…: "tools/gone.py"`; no failure for `POPOSAL.md` | AC2 |

## Decisions

1. **Q1 — Option (b).** H3 covers the contract's table: API errors, retry kinds and next actions, ingestion waits, costs, recent and polling. The excluded crossing sets are listed with reasons (AC11) and recorded as follow-up issues. The exact code lists go into the contract appendix before review.
2. **Q2 — Option (a).** Interpretation statuses and campaign coverage reasons stay excluded. H3 does not document a drop or a `KeyError` as a fallback and does not add a new fallback. Each is recorded as a follow-up issue with its unknown-value behavior.
3. **Q3 — Option (a).** A test alone does not make a set crossing. The contract's "Crossing set" definition records this reading of the ticket.
4. **Q4 — Option (a).** The four shared codes live in the recent registry, and polling imports them.
5. **Q5 — Option (a).** One generated, tracked `registry.mjs`. The output is deterministic, the client keeps no build step, and the equality test writes nothing into the source tree.
6. **Q6 — Option (a) with one change.** `examples/**/README.md` is also checked. `implementation-roadmap/`, `POPOSAL.md`, `FR.md`, `.scratch/` and `assets/` are not.
7. **Q7 — Option (a).** The freshness tool, the allowlist, the literal-exception file and the generator become H1-protected paths (AC17). `registry.mjs` does not.
8. **Q8 — Option (a), bounded.** Keywords are checked only where the parameter set can be read by the closed rule in AC4; otherwise they are not checked.
9. **Q9 — Option (a).** HTML comment markers. A malformed marker fails the agreement test (R96).
10. **Q10 — Option (a).** Each Appendix B item is recorded as a follow-up issue. H3 changes only the document lists.

## CONSTRAINTS (neutral)

1. The freshness check runs inside the existing `docs` stage through `tools/check_docs.py` and alone as `tools/docs_freshness.py`. `tools/check.py`, its stage names and order, and `tools/h1/evidence.py` `STAGES` are unchanged. The installed `check_docs(root)` return value and messages are unchanged.
2. Checked documents are every tracked `*.md` under `docs/`, `README.md`, `GLOSSARY.md`, every `AGENTS.md` and `examples/**/README.md`. `implementation-roadmap/`, `POPOSAL.md`, `FR.md`, `.scratch/` and `assets/` are not checked.
3. Examined text is the closed list of AC2, classified in the order of AC3 and resolved by the rules of AC4. No rule resolves by substring. Markdown files are not in the resolution corpus. Text outside the listed forms is not examined.
4. A path resolves against the Git index and the existing untracked nonignored paths, byte for byte. A tracked path that is absent from a sparse working tree resolves. The result for one commit is equal in the full writer checkout and in a managed reader run.
5. Each unresolved item gives one failure line that names the kind, the document, the line and the item. Output is sorted and has no duplicates. No input gives a traceback.
6. An allowlist entry has exactly `document`, `kind`, `item`, `category` and `reason`, with `category` one of `runtime_path`, `history`, `external_name`, `example`, `planned`. It exempts only the failure with the same document, kind and item. An unused entry fails the check. An invalid allowlist gives one line and exit 1. An entry never covers a mention that the document presents as an existing repository item.
7. The real-tree failure list under the contract's rules is recorded before any entry is written. The real tree passes at the H3 head with at most 80 allowlist entries; above that number the Implementor returns a question. Every entry and every corrected mention is listed in the report.
8. The freshness check writes no file, opens no network or database connection and starts no subprocess other than `git ls-files`. Tests write nothing into the source tree.
9. The timing bound is verified with CPU time, the minimum of at least three runs, and a ratio of at most 3, also while another full suite runs.
10. A crossing set is a set that one owner emits and that a consumer outside the owner enumerates or a checked document lists. A test alone does not make a set crossing.
11. The covered registries are exactly those of the AC10 table. Each is one Python module in its owner, with every code defined once as a plain `str` constant and with `frozenset`s built from those constants. The exact code lists are in the contract appendix before the first review round. A code that recent and polling both emit is in the recent registry only.
12. The excluded sets of AC11 keep their installed definitions and behavior. Each excluded crossing set and each Appendix B drift item is listed in the report as a follow-up. H3 corrects none of them.
13. In the owner modules and in the consumer files of the consumer table under `src/` and `tools/`, no string literal equals a registered code outside the registry definition, except entries of `tools/registry_literal_exceptions.toml`. Test files keep their literals.
14. The browser client reads the API registries from one tracked module, `src/smi_review/static/client/registry.mjs`. Its content equals the deterministic output of the documented generator. The client gets no build step.
15. The contract has one closed consumer table: registry or subset, consumer file, handling of each registered code, and documented fallback for an unknown code. The agreement test uses that table and the closed emission-site list of AC13. An unknown code at a listed consumer gives its documented fallback; it is not dropped and not masked.
16. A documented list is the backticked codes between `<!-- registry: <name> -->` and `<!-- /registry -->`. It equals its registry or named subset. A marker that is unclosed, nested or names an unknown registry fails the test.
17. No code value, stored value, `schema.sql`, `/api/v1` route or body, HTML or CLI output changes for any input, including unknown codes. Operator `REASONS` and `STATUSES` equal their baseline sets. Golden tests state every registry and subset as literals.
18. Existing test files are not edited and pass unmodified. No skip, xfail or deselection is added. New test files are added without an edit to a file that exists at the base.
19. `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml` and the registry generator script are added to the H1 protected paths. No other entry of the protected list changes. `registry.mjs` is not protected.
20. Changes to `tools/check_docs.py`, `tools/h1/git_inputs.py`, every `AGENTS.md` and the four new protected paths need the product owner's exact approval under the existing rule. H3 close needs the product owner's sign-off.
21. `docs/development.md`, `tools/AGENTS.md` and the owner `AGENTS.md` files of AC16 describe the check, the allowlist and its categories, the registries, the exception file and the generator. Changed documents under `docs/` keep the repository's documentation writing rule and their headings.
22. Real launches are kept as evidence: `tools/check_docs.py`, `tools/docs_freshness.py` and the generator, each once without a stub, and one run of the shared check from a shell whose `VIRTUAL_ENV` and `PATH` name a foreign virtual environment.

## Rationale

**Scope of the registries (Q1, Q3).** The ticket says that the contract lists the sets it covers and the sets it leaves out, with a reason for each, so staging is inside the ticket's own rule. Covering all crossing sets is about 350 codes, 600 sites and more than 2,000 changed product lines in one harness ticket; H1 and H2 showed how many rounds a large surface costs. Option (b) takes the sets with one emitting owner and real duplicated literals outside the owner (the operator lists, the cost subsets used in four modules, the client), which is where the registry removes copies today. The multi-owner task-failure vocabulary needs an ownership design first, because the ticket requires "the emitting module" to own a registry and five modules emit into that set. Nothing is lost by deferring: a follow-up adds registries without redoing H3. I record plainly that the largest drift-prone set stays outside H3, so the product owner sees it at sign-off. The literal reading of "or a test" would leave no module-private set, which contradicts the ticket's own out-of-scope line; reading (a) is the only one that keeps both sentences true. Lesson ANSWER-005 is applied by writing that reading into the contract's definitions.

**Unknown values (Q2, Q10).** Documenting a `KeyError` as a fallback would satisfy the words of requirement 3 and defeat its purpose. Adding a fallback changes responses, which requirement 4 forbids and the out-of-scope list calls new product behavior. Exclusion with a recorded follow-up is the only choice that breaks neither.

**Sparse readers (repository listing, R91).** `docs/development.md` and ADR 0024 name paths that the H2 reader projection excludes. A listing limited to files present in the working tree would pass in the writer and fail inside every managed reader run, which is the H2-A2 class of defect. The index is the same in both, so it is the reference.

**Allowlist (AC6, AC8, Q7).** The ticket asks for a narrow allowlist. The plan's own estimate is 40 to 60 entries from a loose probe, not from the contract's rules, so lesson ANSWER-003 applies: the real-tree result must exist before entries are accepted, and a number far above the estimate must come back as a decision and not be absorbed. Closed categories (lesson ANSWER-001) let a reviewer test each entry, and the rule "never for a mention presented as existing" stops the allowlist from silencing real drift. Protection follows the H1 precedent that an added suppression needs approval. The extra friction is small, because tickets that change documents usually change an `AGENTS.md` too and already need a protected-path approval. The product owner sees the protected-list change at sign-off and can drop the allowlist from it there.

**Resolver details.** The contract's class order made the documented `Name.member/member` form unreachable, because any span with `/` became a path. Imported names and the eight language literals are added because documents name them constantly and they would otherwise fill the allowlist with entries that carry no information. The keyword check is kept because renamed keyword parameters are a real source of stale instructions (S19 just documented `method_version=`), but it is bounded so that an unreadable signature never produces a false failure.

**Timing test.** A wall-clock ratio at 2.5 is fragile when two reader suites run together; H2 lost an acceptance attempt to a load-sensitive test. CPU time, a minimum over runs and a bound of 3 keep the linearity evidence without that risk.

**Client registry (Q5).** The browser cannot import Python, so a second definition is unavoidable; a generated file with an equality test keeps it to one place. JSON import would change what the server serves. The test must not write the file, because reader source trees are read-only.

**Checked documents (Q6).** The roadmap and the proposal describe planned items on purpose, and a per-file exemption for them would not be narrow. The curated example README is different: it tells a person which commands to run, so stale commands there fail a first run.

**Consumer table.** AC13 referred to "a listed consumer" with no list. A closed table makes clauses (c) and (d) testable and gives the review side one place to check totality.

## ESCALATE: none

No requirement must change in the ticket. Two decisions are for the product owner to see at the H3 sign-off, which the ticket already requires: the staged registry scope (the task-failure and HTML-error vocabularies, interpretation statuses and campaign coverage reasons are follow-ups), and the four new H1-protected paths, which include the allowlist.
