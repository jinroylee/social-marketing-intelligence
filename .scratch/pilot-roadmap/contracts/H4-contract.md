# H4 contract: Hypothesis strategy library and metamorphic helpers

Lane: harness. Test-only library; lenses L1 and L3, no holdout, at most 2 rounds.

Spec: `harness/tickets/H4-hypothesis-strategies.md` (control checkout). Catalog: `harness/edge-case-catalog.md` (control checkout). Base: `829634ddf9f133b77cea809ab2fc6b8ea54e8172`.

## Objective

Give every later ticket a shared library of Hypothesis strategies for the input classes of the edge-case catalog, and helpers for metamorphic tests, so that contract rows in these classes can be tested with generated input as well as with fixed examples.

## Acceptance criteria

- **AC1** (Requirement 1). `hypothesis` is an exact `==` pin in `[dependency-groups].dev` of `pyproject.toml` and is in `uv.lock`. `uv sync --locked` and `uv run --locked --offline python -m pytest <H4 test files>` succeed. The CI pip-audit command of docs/development.md reports no vulnerability for the new lock.
- **AC2** (Requirement 1). The library registers one Hypothesis profile, `smi-check`, with `max_examples=100`, `deadline=None`, `derandomize=True`, `database=None` and `print_blob=True`. Importing the library loads it. In a test that uses the library, `hypothesis.settings.default` has these five values.
- **AC3** (Requirement 1). The `python` stage of `uv run --locked python tools/check.py` and a `tools/check_record.py` run collect and pass the H4 tests. Two consecutive runs of the H4 test files give the same outcome for each test. After a run, `git status --porcelain` is empty and no `.hypothesis/` directory exists in the repository root.
- **AC4** (Requirement 2). `edge_cases.CATALOG_ROWS` maps exactly the IDs C1.1–C1.8, C2.1–C2.8 and C3.1–C3.9 (25 keys) to a strategy or helper of the library, or to `NotApplicable(reason)` with a reason of at most 12 words. The not-applicable IDs are exactly C2.6 and C3.8. A test asserts the key set, and it asserts that each non-NotApplicable value is a callable defined in `edge_cases`.
- **AC5** (Requirement 3). `edge_cases.metamorphic` provides `assert_never_adds` (C2.3: the result for the input with an added constraint is a subset of the result without it) and `assert_cap_after_filter` (C2.2: the result equals the first `cap` items, in the given order, of the items that the filter keeps). Each one raises `AssertionError`, and the message names the extra or missing items.
- **AC6** (Requirement 4). Each strategy and helper that `CATALOG_ROWS` names has at least one test against the product function named in its row below. It also has at least one near-miss control: the same property, applied under the `smi-check` profile to a named wrong implementation in the test file, raises `AssertionError`.
- **AC7** (Requirement 5). `docs/development.md` has a section "Hypothesis strategy library" in ASD-STE100. It states:
  - The library location `tests/edge_cases/`.
  - How a contract row names a strategy: `edge_cases.<module>.<name>` in the Input column, beside the catalog row ID.
  - The five profile values of AC2.
  - How to reproduce a failing example: `uv run --locked python -m pytest <node id>` gives the same example again, and the failure output prints a `@reproduce_failure` blob.
  - `uv run --locked python tools/check_docs.py` passes.
- **AC8** (Out of scope). `git diff --stat 829634d -- src/` is empty. No existing test, helper or fixture changes: the guard reports no TEST_CHANGE, ASSERTION_CHANGE, PARAMETER_CHANGE or EXCEPTION_GUARD_CHANGE at the H4 head. The library contains no parser and no scanner.
- **AC9** (repository rule). `tests/edge_cases/AGENTS.md` exists, and `tests/edge_cases/CLAUDE.md` is a relative symlink to it. The guard reports these two paths as PROTECTED_CHANGE. The close needs exact product-owner sign-off.

## Edge-case table

Strategy names are relative to `tests/edge_cases/`. The fixed catalog `aster` is `{'catalog_id': 'one', 'digest': 'd1', 'document': {'brands': [{'id': 'aster', 'name': 'Aster', 'aliases': ['Aster']}], 'products': [], 'topics': []}}`. `T` is `(('one', 'brand', 'aster'),)`.

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| E1 | C1.1 | `text.cjk_attached_latin`. `derive_scope(question=q, catalog_contexts=(aster,))` for `q` in `Aster는 좋아`, `Asterの新作`, `新作Aster`, and for generated CJK runs attached before or after `Aster` | `derived_targets == T` | AC6 |
| E2 | C1.2 | `text.embedded_latin_term`. Question `asterisk sale` with alias `Aster`; question `aster` with alias `asterisk`; generated Latin words that contain the alias as prefix, infix or suffix | `derived_targets == ()` | AC6 |
| E3 | C1.3 | `text.composed_decomposed`. `normalize('Café')`, `normalize('Café')`; `contains('café', 'cafe')`; question `caféine` with alias `café`; generated NFC/NFD pairs of one text | `'café'` and `'café'`; `False`; `derived_targets == ()`; both pair members give the same `normalize` value | AC6 |
| E4 | C1.4 | `text.width_forms`. `normalize('ＡＳＴＥＲ')`, `normalize('ｽｷﾝｹｱ')`; question `ＡＳＴＥＲ` with `aster`; generated ASCII text and its full-width form (code point + 0xFEE0) | `'aster'`, `'スキンケア'`; `derived_targets == T`; equal `normalize` values | AC6 |
| E5 | C1.5 | `text.casefold_specials`. `normalize` of `ß`, `ẞ`, `ς`, `ﬁ`, `İ`; `contains('straße', 'STRASSE')`; `contains('İstanbul', 'istanbul')` | `'ss'`, `'ss'`, `'σ'`, `'fi'`, `'i̇'`; `True`; `False` | AC6 |
| E6 | C1.6 | `text.single_cjk_and_particle`. Question `가`; question `Aster는 좋아` with `aster` | `selection_mode == 'insufficient'`, `'insufficient_single_character_cjk' in diagnostics`; `derived_targets == T`, `logical_terms == ('좋아',)` | AC6 |
| E7 | C1.7 | `text.empty_like_text`. Question in `''`, `'   '`, `'　'`, `'!!!'`, `'😀😀'`; `QueryScope(text='!!!')`; `QueryScope(text='   ')` | For each question: `derived_targets == ()`, `logical_terms == ()`, `selection_mode == 'browse'`, `'generic_question_without_literal_interests' in diagnostics`; `selection_mode == 'literal'`; `selection_mode == 'browse'` | AC6 |
| E8 | C1.8 | `text.negated_term`. Brief `{'catalog_id': 'one', 'brand_id': None, 'product_ids': [], 'objective': 'Aster skincare', 'original_input': 'Aster skincare', 'criteria': [{'operator': 'exclude', 'kind': 'brand', 'value': v}]}` with `aster`, for `v` in `Aster`, `ASTER`, `Ａｓｔｅｒ`; the same brief with `criteria: []`. Question forms `not Aster`, `-Aster`, `without Aster`, `exclude Aster` | With exclusion: `derived_targets == ()`, `logical_terms == ('skincare',)`. Without: `derived_targets == T`. Question forms: unchanged, known limit KL1, no assertion | AC6 |
| E9 | C2.1 | `composition.explicit_with_derivable`. `derive_scope(question='Aster skincare', catalog_contexts=(aster,), controls=QueryScope(text=t))` for generated non-blank `t` of 1–500 characters without NUL | Result `== QueryScope(text=t)`. Control `t='   '`: `text == ''`, `derived_targets == T` | AC6 |
| E10 | C2.2 | `composition.capped_filtered_terms` with `metamorphic.assert_cap_after_filter`. Question of 70 generated distinct lowercase ASCII words of 10–12 letters, plus `the`, `not`, one 257-letter word and `가` | `logical_terms == tuple(sorted(words)[:64])`; diagnostics include `derived_logical_terms_limited`, `derived_overlong_runs_omitted`, `insufficient_single_character_cjk`; `selection_mode == 'literal'` | AC5, AC6 |
| E11 | C2.3 | `metamorphic.assert_never_adds`. (a) `derive_scope(human_brief=b)` against `b` plus one generated `exclude` criterion. (b) `contains(v, a)` against `contains(v, normalize(a) + s)` for generated `v`, `a`, `s`. Literal: `contains('café', 'café')`, `contains('café', 'cafe')` | (a) targets and logical terms with the constraint ⊆ without it. (b) the extended literal matches a subset of the values. Literal: `True`, `False` | AC5, AC6 |
| E12 | C2.4 | `composition.around_bound`. `QueryScope(limit=n)` for `n` in `-1, 0, 1, 100, 101, 2**63, True`; `QueryScope(text='x'*500)`, `QueryScope(text='x'*501)` | `1`, `100` and `'x'*500` are accepted; each other value raises `EvidenceError` with code `invalid_knowledge_query_scope` | AC6 |
| E13 | C2.5 | `composition.partial_sections`. `PilotConfig.from_document({'version': 1, 'offline': {'limits': S}})` for each non-empty subset `S` of `max_requests`, `max_pages`, `max_records`, `max_bytes`, with generated values 1 to 2**63-1 | `limits.k == S[k]` for each `k` in `S`. Each absent field equals its `RunLimits()` default: 10, 10, 100, 1048576. Value 0 raises `ConfigurationError` `invalid_bound` / `offline.limits.<k>` | AC6 |
| E14 | C2.7 | `composition.around_bound`. `derive_scope(question='Aster skincare', controls=QueryScope(limit=k))` for `k` in 1–100; `QueryScope(limit=101)` | `.limit == k`; `invalid_knowledge_query_scope` raised before `derive_scope` is called | AC6 |
| E15 | C2.8 | `composition.cap_overflow`. `index_terms(['x']*1023 + ['target'])`, `index_terms(['x']*1024 + ['target'])`; generated `n` from 1 to 2048 filler values, then `'target'` | `'w:target' in terms` and `limited is False`; `'w:target' not in terms` and `limited is True`; for `n < 1024`: reached and not limited; for `n ≥ 1024`: `limited is True` | AC6 |
| E16 | C3.1 | `hostile.deep_json`. `strict_json(b'['*64 + b']'*64)`, `strict_json(b'['*65 + b']'*65)`; `readable_policy` of a valid policy with one field nested to depth 5,000 and 10,000 | Nested list value; `Invalid` with rule `INPUT_INVALID`; `None` for both depths, no exception | AC6 |
| E17 | C3.2 | `hostile.abbreviations`. `sys.executable tools/check_test_integrity.py` with `--bas HEAD --head HEAD`, `--base HEAD --he HEAD` and each generated proper prefix of 3 or more characters of `--base` and `--head`; control `--base HEAD --head HEAD` | Exit 2 and output line `"<arguments>":1: INPUT_INVALID: Use complete documented flags and valid commits.`; control exit 0 | AC6 |
| E18 | C3.3 | `hostile.huge_integers`. `strict_json` of `b'1' + b'0'*4299` (4,300 digits), `b'1' + b'0'*4300`, `b'-1' + b'0'*4299`, `b'1e400'`, `b'NaN'`; `readable_policy` with `can_process` set to ±5,000-digit integers, `10**400`, `-10**400`, `1e400` | `10**4299`; `Invalid`; `Invalid` (unchanged, known limit KL2); `Invalid`; `Invalid`; `None` for each, no exception | AC6 |
| E19 | C3.4 | `hostile.hostile_paths`. `tools.h1.git_inputs._path(p)` for `../a`, `a/../b`, `/a`, `C:a`, `a*`, `a?`, `[a]`, `a\x00`, `./a`, `a/./b`, `''`; and for `a/b`, `A/B`, `é/x`, a 601-character path of two valid parts | `False` for each of the first group; `True` for each of the second group. Symlink resolution: not applicable to this lexical predicate | AC6 |
| E20 | C3.5 | `hostile.malformed_documents`. `strict_json(b'')`, `strict_json(b'{"a":1,"a":2}')`, `strict_json(b'\xef\xbb\xbf{}')`; `PilotConfig.load` of files with the bytes `b''`, `b'version = 1\nversion = 1\n'`, `b'version = "1"\n'`, `b'version = 1\n[review]\nport = "x"\n'` | `Invalid` ×3; `ConfigurationError` codes `unsupported_version`, `configuration_unreadable`, `unsupported_version`, `invalid_bound` (prerequisite `review.port`) | AC6 |
| E21 | C3.6 | `hostile.oversized_input`. `strict_json` of `FILE_LIMIT` (8,388,608) bytes (spaces, then `{}`) and of `FILE_LIMIT + 1` bytes; `PilotConfig.load` of `version = 1` plus a comment padded to 65,536 and to 65,537 bytes | `{}`; `Invalid`; loads; `ConfigurationError` `configuration_too_large` | AC6 |
| E22 | C3.7 | `hostile.stored_json_tamper`. Base: `_policy_json(SourcePolicy('c', True, True, True))` text. Each field `context_id`, `can_process`, `can_retain`, `can_display`, `revoked`, `expires_at` set to each value: integers of 5,000 digits (both signs), of 4,300 digits (both signs), `10**400`, `-10**400`, `1e400`, nesting depth 10,000 and 5,000, `"9999-12-31T23:59:59-05:00"`, `"0001-01-01T00:00:00+05:00"`, `true`, `"x"`. Real PostgreSQL: `SELECT (%s::jsonb)::text` and `SELECT %s::jsonb` for each value | `readable_policy` returns `None`, with no exception, except for these, which return a `SourcePolicy`: `context_id` with a string value, and a flag field or `revoked` with `true`. PostgreSQL: the `::text` read returns for each value. The jsonb decode raises `ValueError` for ±5,000 digits and `RecursionError` for depth 10,000, and returns for ±4,300 digits, `10**400`, `1e400` and depth 5,000 | AC6 |
| E23 | C3.9 | `hostile.near_miss_paths`. `_path` of `a/b` and of its near misses `a/b/`, `a//b`, `./a/b`, `a/b/.`, `a/b*` | `True`; `False` for each near miss | AC6 |
| E24 | C4.1 | docs/development.md section "Hypothesis strategy library" | Has the four items of AC7; `tools/check_docs.py` passes | AC7 |
| E25 | C4.2 | Profile values in that section: `max_examples=100`, `deadline=None`, `derandomize=True`, `database=None`, `print_blob=True` | Each literal is in the section, and each equals `settings.get_profile('smi-check')` | AC2, AC7 |
| E26 | C4.3 | Touched docs sections | No second version or mode added; unchanged | AC7 |
| E27 | C4.4 | `git grep -n -i "hypothesis\|property-based\|property based\|generated input\|metamorphic" -- docs AGENTS.md` at base | No hit at base. At head, only the new section and `tests/edge_cases/AGENTS.md` | AC7 |
| E28 | C6.1 | Existing pytest callers: the full serial suite at H4 head with the Hypothesis pytest plugin loaded | Every existing test has the same outcome as at base. Collected count = base count + the number of new H4 tests | AC8 |
| E29 | C6.2 | Read and startup paths: import of `edge_cases`; a full H4 test run | No file or directory is created in the repository; `git status --porcelain` is empty | AC3 |
| E30 | C6.3 | Refusals | H4 adds no command or refusal path; unchanged | AC8 |
| E31 | C7.1 | `uv run --locked python tools/check.py` from the managed worktree, with a foreign virtual environment's `bin` first on PATH and `VIRTUAL_ENV` set to it | The python stage collects and passes the H4 tests | AC3 |
| E32 | C7.2 | The H4 tests under the variables `tools/check.py` exports to its children (`SMI_CHECK_BASE`, the coverage and cache variables) and under `PYTEST_ADDOPTS` removed by the recorder | Same outcome as a direct `uv run --locked python -m pytest` of the H4 files | AC3 |
| E33 | C7.3 | E17 launches `sys.executable` (the locked project interpreter), not a fixture name | Exit codes as in E17 | AC6 |
| E34 | C7.4 | The pytest header lines of the Hypothesis plugin, before the framed python stage summary | The recorder record is `valid: true`, and its python counts include the H4 tests | AC3 |
| E35 | C7.5 | One non-stub launch: E17 | Real `tools/check_test_integrity.py` process, no stub | AC6 |
| E36 | C7.6 | A copy of the tree after `uv sync --locked` | The H4 tests need no untracked file; a run in the copy passes | AC3 |
| E37 | C8.1 | Hand-made fixtures and their real producers: policy text (`smi_ingestion.evidence._policy_json`), TOML files (the TOML version 1 format of docs/development.md), JSON bytes (`tools/check_approvals.json` format) | Each fixture in the H4 tests is built by or in the format of the named producer | AC6 |
| E38 | C8.2 | Expected values of E1–E23 | Each is a literal of this table or an independent rule that the strategy states (for example, full-width = ASCII + 0xFEE0). No expected value calls the function under test | AC6 |
| E39 | C8.3 | Each property over generated items and each near-miss control | A property asserts a non-empty item set. A near-miss control asserts that `AssertionError` is raised. The Hypothesis `filter_too_much` and `too_slow` health checks stay enabled | AC6 |

C5 not applicable: H4 adds no reason, failure or status codes or allowlists.

## Interfaces touched

- New package `tests/edge_cases/` (test-only; on the pytest `pythonpath`), with:
  - modules `profile`, `text`, `composition`, `hostile` and `metamorphic`;
  - `CATALOG_ROWS` and `NotApplicable` in `__init__`;
  - `AGENTS.md` and the `CLAUDE.md` symlink.
- New test files `tests/test_edge_cases_*.py`.
- `pyproject.toml` `[dependency-groups].dev` (not a protected subtree) and `uv.lock`.
- `docs/development.md`: new section "Hypothesis strategy library".
- Product functions exercised and not changed:
  - `smi_knowledge.queries.derive_scope` and `QueryScope`;
  - `smi_ingestion.retrieval.terms.normalize`, `contains` and `index_terms`;
  - `smi_ingestion.evidence.readable_policy`;
  - `smi_review.configuration.settings.PilotConfig.load` and `from_document`;
  - `tools.h1.common.strict_json`, `tools.h1.git_inputs._path` and `tools/check_test_integrity.py`.
- No CLI, `/api/v1`, table, migration or code list changes.

## Out of scope

- Mutation testing (H6).
- New product behaviour, including fixes for KL1 and KL2.
- Any custom scanner or parser, including a reader of the catalog file.
- Changes to the catalog classes.
- Changes to `tools/check.py`, CI, `conftest.py`, `pyproject.toml` `[tool.pytest]` or `[tool.ruff]`.

## Known limits

- KL1: question text `not Aster`, `-Aster`, `without Aster` and `exclude Aster` derives the positive target `T` (measured at base). Only human brief exclusions are resolved.
- KL2: `strict_json` counts the minus sign in its 4,300-character integer bound, so a negative integer of 4,300 digits is `Invalid` (measured at base).
- KL3: `CATALOG_ROWS` lists the catalog row IDs as literals. A catalog row added later is not detected automatically.
- KL4: "without network access" is shown by `uv run --locked --offline` and by the absence of network calls in Hypothesis. There is no socket-level block.

## Risk flags

- Migration or DDL: none.
- Auth, secrets, credentials or live provider: none.
- Public `/api/v1` change: none.
- `tools/check.py`, CI or agent config: no change. Protected files: new `tests/edge_cases/AGENTS.md` and `CLAUDE.md` (PROTECTED_CHANGE; owner sign-off). `.gitignore` only if Q4 is approved.
- New locked development dependency: `hypothesis` (and its locked transitive dependencies).
- Expected product diff: 0 lines in `src/`. Test and library diff: about 500–800 lines.
