# H4 plan notes (implementor)

Goal: give later tickets one shared Hypothesis strategy library for catalog classes C1, C2 and C3, plus metamorphic helpers, so that contract rows can use generated input. No product change. The smallest change that meets this is:

- one new locked development dependency;
- one test-only package `tests/edge_cases/` with a profile, strategies, two metamorphic helpers and a row registry;
- the test files that exercise them on existing pure product functions;
- one docs section.

Contract: `.scratch/pilot-roadmap/contracts/H4-contract.md`. It has 9 ACs and 39 edge rows (limit 40), plus one not-applicable line for C5.

## Lessons applied

- **IMPLEM-015.** Each C3 boundary (strict JSON bytes, TOML file, stored policy text, argv, repository paths, PostgreSQL jsonb) gets its own row with the catalog's literal values (E16–E23). This replaces one representative input.
- **IMPLEM-017.** Each row names its test target and AC. Each AC names an observable check.
- **IMPLEM-018.** The spec forbids a parser or scanner. The registry lists catalog IDs as literals (KL3). There is no catalog reader.
- **IMPLEM-020.** `index_terms` has an internal cap (`MAX_VALUES = 1024`). E15 puts the wanted item behind the cap.
- **IMPLEM-003, IMPLEM-007, IMPLEM-009.**
  - The H4 tests must pass through `tools/check.py` and the recorder (E31, E32, E34), not only through direct pytest.
  - E17 launches the real guard CLI.
  - E36 runs the tests in a copy of the tree.
- **IMPLEM-014.** The docs section and `tests/edge_cases/AGENTS.md` go in the same commit set as the code.
- **IMPLEM-002.** Not applicable: no predicate is replaced.

## Measurements behind the expected values

I ran every expected value in the contract against base `829634d` with `uv run --locked python` and pure calls, with no database and no product change. The probe scripts are in the session scratchpad and are not committed.

- **E22 PostgreSQL values.** The `json.loads` part was measured in Python: ValueError for ±5,000 digits, RecursionError at depth 10,000, and success at depth 5,000, ±4,300 digits, `10**400` and `1e400`. psycopg's default jsonb loader uses `json.loads`. The real PostgreSQL round trip is not yet run; it runs at implementation through the managed wrapper.
- **Pre-existing findings at base.** They are not changed. They are in the contract as known limits:
  - **KL1 (C1.8).** Question text `not Aster`, `-Aster`, `without Aster` and `exclude Aster` gives `derived_targets == (('one','brand','aster'),)`. The catalog row says that negation must not become a positive interest. Only human brief `exclude` criteria are resolved (E8 checks that path).
  - **KL2 (C3.3).** `tools/h1/common.strict_json` counts the minus sign in `len(value) > 4300`. Thus `-1` followed by 4,299 zeros (4,300 digits) is `Invalid`, but `json.loads` would accept it. This is fail-closed, not a crash.
  - **Not in the contract.** `derive_scope(question='İstanbul')` gives `logical_terms == ('i', 'stanbul')`. Casefold maps `İ` to `i` + U+0307, and U+0307 (category Mn) splits the run, which makes a one-letter logical term `i`. E5 records the casefold value only. I list it here as a candidate C1.5 finding for the Retrospector, not as an H4 row, because no H4 test asserts it.
- **Not a finding.** A catalog document without `products` gives `KeyError` in `derive_scope`. But `Catalog` validation (`src/smi_knowledge/catalog.py:29`) requires all three groups, so a public input cannot reach it.
- **Design note for C2.3.** The metamorphic relation must be stated in the normalized domain. `contains('café', 'café')` is `True` and `contains('café', 'cafe')` is `False`. A raw-string prefix is therefore not a weaker constraint. E11(b) extends `normalize(a)`, not `a`.

## Design

### Data shape

- A strategy returns plain Python values (`str`, `bytes`, `dict`, `int`) or small tuples of `(input, expected)`, where `expected` comes from an independent rule (C8.2).
- A helper is a plain function that raises `AssertionError` with the extra or missing items.
- `CATALOG_ROWS: dict[str, Callable | NotApplicable]` is the one registry that a contract row cites.

### Modules

| Module | Content |
| --- | --- |
| `profile.py` | `register_profile('smi-check', ...)` and `load_profile` at import |
| `text.py` | C1 strategies |
| `composition.py` | C2 strategies |
| `hostile.py` | C3 strategies |
| `metamorphic.py` | `assert_never_adds`, `assert_cap_after_filter` |

`__init__.py` imports `profile` first and exports `CATALOG_ROWS`.

### Near-miss controls

The property under test is a plain function that takes the implementation as a parameter. The test calls the `@given` property with the product function, and calls it again with a wrong implementation inside `pytest.raises(AssertionError)`. Hypothesis raises the falsifying `AssertionError` itself. With `derandomize=True`, it finds the same example on each run. The wrong implementations are:

- `str.lower` in place of casefold;
- NFC in place of NFKC;
- a space split in place of `runs`;
- cap before filter;
- an exclusion that adds its value;
- a path check without the `..` test;
- `json.loads` in place of `strict_json`.

### Targets

The targets are pure, public functions wherever possible: `derive_scope`/`QueryScope`, `terms`, `readable_policy`, `PilotConfig.from_document`/`load`, `strict_json`, `_path` and the guard CLI. This keeps the Hypothesis cost free of database fixtures and avoids the `function_scoped_fixture` health check. Only E22's PostgreSQL part uses the database, and it is parametrized over the finite tamper list.

### Why `tools.h1` targets are acceptable

New test files may import them, as `tests/test_h1_*.py` do. Reading is not a protected change. `_path` is private but has no public wrapper. I use it as the C3.4 and C3.9 target because it is the repository's canonical path predicate.

### Profile

| Setting | Value | Reason |
| --- | --- | --- |
| `max_examples` | 100 | Hypothesis default |
| `deadline` | `None` | A per-example deadline depends on timing, so it is not repeatable on a loaded serial run |
| `derandomize` | `True` | The recorded run is repeatable |
| `database` | `None` | No `.hypothesis/examples` writes, which would make the recorder see untracked files |
| `print_blob` | `True` | A failure can be reproduced |

The profile is registered in the library, not in `conftest.py` (protected) and not in `[tool.pytest]` (protected).

### Rejected options

- **A `conftest.py` or `[tool.pytest]` profile.** Both are protected, and the spec says to change no protected file unless needed.
- **A catalog reader that derives the row IDs.** The spec forbids a parser.
- **Database-backed targets for C2.2, C2.3 and C2.8** (for example `KnowledgeQueries.search`). The pure targets show the same rows. The database targets cost database fixtures inside Hypothesis.
- **`xfail` tests for KL1 and KL2.** A new xfail is a suppression that the guard reports. It would also assert a defect.

### Expected cost

25 to 30 property tests at 100 examples each on pure functions. My guess is under 30 s added to the serial suite. I will measure it at implementation.

## Questions for the product owner

1. **Q1. Deadline value.**
   - (a) `deadline=None` (recommended): repeatable, and the time bound comes from `max_examples` and pure targets.
   - (b) `deadline=1000` ms: per-example timing failures can occur on a loaded serial run (Hypothesis reports `Flaky` or `DeadlineExceeded`).
   - (c) The Hypothesis default of 200 ms.
2. **Q2. Example count.**
   - (a) 100 (recommended, the Hypothesis default).
   - (b) 50: faster, less coverage.
   - (c) 200: slower.
   - I will report the measured added time in each case.
3. **Q3. Where the profile is loaded.**
   - (a) The library registers and loads `smi-check` at import (recommended). Collection imports every test module before any test runs, so all H4 tests see the profile in any order. Non-H4 tests do not use Hypothesis.
   - (b) Each test applies `@settings(settings.get_profile('smi-check'))` explicitly. There is no global state, but a missing decorator falls back to the defaults.
   - (c) `tests/conftest.py`: protected, needs sign-off.
4. **Q4. Storage directory.** With `database=None`, I expect Hypothesis to write nothing in the repository. This is a guess, because I could not verify it offline for the version that will be locked. If a run still creates `.hypothesis/`, the recorder refuses the next run with DIRTY_TREE.
   - (a) Approve now, as a contingency, one line `.hypothesis/` in `.gitignore`. It is protected, so it is a PROTECTED_CHANGE with exact sign-off at the close (recommended).
   - (b) Set Hypothesis's storage directory to a temporary directory from the library. It works without a protected change, but it puts process environment state into a test module.
   - (c) Neither: stop with QUESTION if the directory appears.
5. **Q5. Instructions file for the new package.** The repository rule asks for an `AGENTS.md` for a module with a distinct role. The new files `tests/edge_cases/AGENTS.md` and `CLAUDE.md` are protected names.
   - (a) Add them, with sign-off at the close (recommended).
   - (b) Put the guidance only in docs/development.md and add no `AGENTS.md`. This avoids sign-off but breaks the repository rule.
   - (c) Extend `tests/support/AGENTS.md`. It is protected too, and its scope is "test-only time inputs only".
6. **Q6. Product defects that the strategies find.** KL1 and KL2 are found already, and implementation can find more.
   - (a) Record each one as a known limit in the H4 report and in `harness/backlog.md`, keep the property on the documented domain, assert no defect and do not fix it in H4 (recommended; the spec excludes new product behaviour).
   - (b) Fix small defects in H4. This contradicts the spec's out-of-scope list.
   - (c) Add `xfail(strict=True)` tests. They are guard-reported suppressions.
7. **Q7. The PostgreSQL part of E22 (C3.7).** The catalog row asks for SQL on real PostgreSQL.
   - (a) Keep one parametrized database test that stores each tamper value and shows the jsonb decode result and the `::text` read (recommended). It proves that the strategy's values reach the driver-decode failure, and it costs about 12 fast queries.
   - (b) Pure `readable_policy` only, with the PostgreSQL part as a known limit.
8. **Q8. Hypothesis version.**
   - (a) Pin exactly (`hypothesis==X.Y.Z`) the newest release that is at least two weeks old at implementation and that the CI pip-audit command passes on (recommended; same style as the other exact dev pins).
   - (b) A range such as `hypothesis>=6,<7`, as for pytest. `uv.lock` still pins the exact version.

## Plan after the gate

1. A failing-first test commit for the registry, the profile and the docs-value rows.
2. The dependency and the library, with each strategy and its product and near-miss tests (C1, then C2, then C3).
3. Docs and `AGENTS.md`.
4. Static checks.
5. A focused managed run.
6. Two consecutive runs of the H4 files for AC3, then `git status --porcelain`.
7. The recorder.
8. One full serial managed run.
9. The report.

## Round 0 merge (H4-r0-merge)

Inputs:
- the Reviewer's gap table `reviews/H4-contract-gaps.md` (G1–G16, 6 untestable ACs, 14 questions);
- the DECISION and RULE lines of the gate-a, gate-b, r0a and r0b answer cards;
- the constraints `reviews/H4-constraints.md` (copied into this tree).

The coordinator chose layout (a) for the row count. Each rare input is a labelled "fixed:" input in its catalog row, the two H4-R0-3 rows are added, and E33 and E35 are merged. Result: 9 ACs, 40 rows, 11 known limits.

I measured the values with pure calls at `0b6e5c9` (no database, no product change). The exceptions are E11 and the PostgreSQL part of E24. Their values follow from the input design and the code order. I run them through the managed wrapper at implementation; if a value differs, I stop with QUESTION.

Lessons applied this round:
- IMPLEM-015: every listed rare input became a fixed example at its own boundary.
- IMPLEM-017: each new value has a named test target.
- IMPLEM-020: E11 tests the member cap `ranked[:scope.limit]` with more matches than the cap.

### Decisions applied

| Decision | Applied as |
| --- | --- |
| H4-L | Header line; AC8 "0 changed lines under `src/`" |
| H4-Q1 | AC2: `max_examples=100`, `deadline=None` |
| H4-Q2 | AC2: `database=None` and storage directory set to a temporary directory by the library; AC3: no `.gitignore` change, stop with QUESTION if `.hypothesis/` appears. Old risk flag about `.gitignore` removed |
| H4-Q3 | AC9: `tests/edge_cases/AGENTS.md` and its `CLAUDE.md` symlink; checked part is the exact PROTECTED_CHANGE set |
| H4-Q4 | Known limits KL5–KL11 with backlog lines below; generated tests keep to the documented domain ("class:" and "excluded:" in each row); no fix and no expected-failure marker (Out of scope) |
| H4-Q5 | E24: one parametrized PostgreSQL test of the tamper values |
| H4-Q6 | AC1: exact pin, newest release at least two weeks old that passes the audit |
| H4-R0-1 | Classes stated in E1, E3, E4, E7, E9, E12, E17. Fixed rows: G2→E1 (KL5), G3→E4 (no KL), G4→E7 (KL6), G5→E9 (KL7), G6→E7 (no KL), G7→E6 (exact diagnostics, no KL), G11→E17 (no KL) |
| H4-R0-2 | G8→E12 (KL8, combining and jamo suffixes excluded), G9→E12 (KL9, multi-word aliases excluded), G10→E14 (KL10, `offline.manifest` excluded), question 14→E21 (KL11, alias forms excluded), G14→E21 (`_path('')` checked as falsy only) |
| H4-R0-3 | C2.6 row E15 (`composition.seed_controls`; AC4 now has only C3.8 not applicable). E19: prefixes of all four declared long flags. C2.2 in both orders: word filter E10 (64 against 59 terms) and date window E11 |
| H4-R0-4 | E24: only depth 10,000 may raise or return, and the test records which; every other value has one exact result. AC1: the audit runs once at the version choice and is outside the recorded check |
| G1 | E2: reverse direction with `{'id': 'asterisk-co', 'name': 'Asterisk Co', 'aliases': ['asterisk']}` gives `()`; the fixed `aster` entry with aliases `['asterisk']` gives `T` |
| G16 | AC2 and E27: `report_multiple_bugs=False` (sixth profile value, allowed by H4-Q1); AC6 states that the near-miss raises one `AssertionError` |

### Untestable ACs reworded

- AC6/E39. Metamorphic rows compare two outputs of the function under test. E39 forbids only expected values that reuse the implementation's own query or helper for the same input.
- AC7. The review checks the ASD-STE100 wording and the reproduction text. No test runs a failing node.
- AC8. "No parser and no scanner" means no code that tokenizes or walks source text or source files. The review checks this.
- AC9. The checked part is the exact PROTECTED_CHANGE set.
- AC1. The audit is a one-time step at the version choice, recorded in the report.

### Known-limit classification

The rule is: a known limit is recorded where the measured value differs from what the catalog row names.

- **G3, no KL.** U+FF00 and U+FEE0 are not full-width forms. The class is limited to U+0021–U+007E, and `normalize('　') == ' '` matches the row.
- **G6, no KL.** U+200B, U+180E, U+2060 and U+FEFF are format characters, not whitespace. The documented rule removes only whitespace-only controls (src/smi_knowledge/queries/AGENTS.md), and the measured value follows it.
- **G7, no KL.** The diagnostic `insufficient_single_character_cjk` beside `literal` is the documented one-character CJK disclosure. E6 now pins the exact diagnostics.
- **G11, no KL.** `None` is not a text value (`strings()` skips it). A 300-letter run is disclosed by `limited`. In both cases the wanted item is reached, as C2.8 requires.

### Selection order found (H4-R0-3)

`src/smi_knowledge/queries/selection.py` `select_page` applies these steps in order:
1. the `scan_bound` window, `inspected = pending[:available]`;
2. `_matches`, which calls `_hard_matches` with `within_publication_window`;
3. the sort by `_rank`;
4. the member cap, `ranked[:scope.limit]`.

src/smi_knowledge/queries/AGENTS.md states the same order: "apply it before account/member admission", and "rank only the inspected window". The documented pair is therefore the date-window filter, then the member cap. No QUESTION was needed.

### Backlog lines (one per known limit; for the coordinator to copy to harness/backlog.md)

- H4-KL1: `derive_scope` makes question negation (`not Aster`, `-Aster`, `without Aster`, `exclude Aster`) a positive target. Only brief exclusions are resolved (catalog C1.8).
- H4-KL2: `tools/h1/common.strict_json` counts the minus sign in its 4,300-character integer bound, so a negative 4,300-digit integer is refused (catalog C3.3).
- H4-KL3: `edge_cases.CATALOG_ROWS` lists catalog row IDs as literals. A new catalog row is not detected automatically.
- H4-KL4: H4 shows offline operation with `uv run --locked --offline` only. There is no socket-level network block in tests.
- H4-KL5: `derive_scope` lets a CJK compatibility character with a Latin NFKC form (`㎓`, `㉐`) join an attached Latin alias, so `Aster㎓` gives no target (catalog C1.1).
- H4-KL6: emoji with a compatibility decomposition (`🈁`, `™`, `ℹ️`, `Ⓜ️`, `1️⃣`, `🈚`, `🉐`) give logical terms or `insufficient`, not `browse` (catalog C1.7).
- H4-KL7: `derive_scope` drops explicit control text that consists only of Python-whitespace control characters (`\x1c`–`\x1f`, `\x85`, U+2028) and derives the question instead (catalog C2.1).
- H4-KL8: `terms.contains` normalizes the whole literal, so a combining-mark or conjoining-jamo suffix can widen the match. A longer literal matches more values (catalog C2.3).
- H4-KL9: a brief exclusion that masks one word of a multi-word alias hides the alias, and the other word becomes a new logical term (catalog C2.3).
- H4-KL10: with `offline.manifest`, absent offline limits get two defaults: `PilotConfig.limits.max_records` 100 against `offline_route.limits.max_records` 10 (catalog C2.5).
- H4-KL11: `tools/h1/git_inputs._path` accepts case, Unicode-form and backslash aliases (`A/B`, NFD `é/x`, `..\\a`), which can alias or traverse on case-insensitive or Windows volumes (catalog C3.4).
