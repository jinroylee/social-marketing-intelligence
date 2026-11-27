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
