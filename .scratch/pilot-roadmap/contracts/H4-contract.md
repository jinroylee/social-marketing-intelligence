# H4 contract: Hypothesis strategy library and metamorphic helpers

Lane: harness. Test-only library; lenses L1 and L3, no holdout, at most 2 rounds.

Spec: `harness/tickets/H4-hypothesis-strategies.md` (control checkout). Catalog: `harness/edge-case-catalog.md` (control checkout). Base: `829634ddf9f133b77cea809ab2fc6b8ea54e8172`. Constraints: `reviews/H4-constraints.md` (H4-L, H4-Q1–Q6, H4-R0-1–R0-4).

## Objective

Give every later ticket a shared library of Hypothesis strategies for the input classes of the edge-case catalog, and helpers for metamorphic tests, so that contract rows in these classes can be tested with generated input as well as with fixed examples.

## Acceptance criteria

- **AC1** (Requirement 1; H4-Q6, H4-R0-4).
  - `hypothesis` is one exact `==` pin in `[dependency-groups].dev` of `pyproject.toml` and is in `uv.lock`.
  - The pinned version is the newest release that is at least two weeks old on the day of the choice and that the pip-audit command of docs/development.md passes on.
  - That audit runs once, on the day of the choice. The H4 report records its date, command and output. The audit is not part of `tools/check.py` or of the recorded check.
  - `uv sync --locked` and `uv run --locked --offline python -m pytest <H4 test files>` succeed.
- **AC2** (Requirement 1; H4-Q1, H4-Q2).
  - The library registers one Hypothesis profile, `smi-check`, with `max_examples=100`, `deadline=None`, `derandomize=True`, `database=None`, `print_blob=True` and `report_multiple_bugs=False`.
  - Importing the library loads the profile. In a test that uses the library, `hypothesis.settings.default` has these six values.
  - The library sets the Hypothesis storage directory to a temporary directory outside the repository. `.gitignore` is unchanged.
- **AC3** (Requirement 1; H4-Q2).
  - The `python` stage of `uv run --locked python tools/check.py`, and a `tools/check_record.py` run, collect and pass the H4 tests.
  - Two consecutive runs of the H4 test files give the same outcome for each test.
  - After a run, `git status --porcelain` is empty and no `.hypothesis/` directory exists in the repository. If one appears, the implementation stops with QUESTION.
- **AC4** (Requirement 2).
  - `edge_cases.CATALOG_ROWS` maps exactly the IDs C1.1–C1.8, C2.1–C2.8 and C3.1–C3.9 (25 keys). Each ID maps to a strategy or helper of the library, or to `NotApplicable(reason)` with a reason of at most 12 words.
  - The only not-applicable ID is C3.8.
  - A test asserts the key set. It also asserts that each value other than `NotApplicable` is a callable defined in `edge_cases`.
- **AC5** (Requirement 3; H4-R0-3). `edge_cases.metamorphic` provides:
  - `assert_never_adds` (C2.3). The result for the input with an added constraint is a subset of the result without it.
  - `assert_cap_after_filter` (C2.2). The result equals the first `cap` items, in the given order, of the items that the filter keeps. It also returns the cap-then-filter result for the same items, so a row can state both orders.
  - Each assertion failure raises `AssertionError`, and the message names the extra or missing items.
- **AC6** (Requirement 4; H4-R0-1, G16).
  - Each strategy and helper that `CATALOG_ROWS` names has at least one test against the product function named in its row below.
  - It also has at least one near-miss control. The same property, applied under the `smi-check` profile to a named wrong implementation in the test file, raises `AssertionError`. With `report_multiple_bugs=False`, Hypothesis raises one `AssertionError`, not an `ExceptionGroup`.
  - Each "fixed:" input in a row has its own fixed-example test that asserts the stated value.
  - Generated tests exclude the inputs that a row names as excluded.
- **AC7** (Requirement 5).
  - `docs/development.md` has a section "Hypothesis strategy library". It states:
    - the library location `tests/edge_cases/`;
    - how a contract row names a strategy: `edge_cases.<module>.<name>` in the Input column, beside the catalog row ID;
    - the six profile values of AC2 and the storage rule;
    - how to reproduce a failing example: the same command with the same collected test files repeats its examples. A node-ID run (`uv run --locked pytest <node id>`) can generate different examples from the full check. A failure prints a `@reproduce_failure` blob. For a test that uses `edge_cases.run_property`, the blob goes for a short time on the inner `@given` function `property_test`, not on the pytest test function.
  - `uv run --locked python tools/check_docs.py` passes.
  - The review checks the ASD-STE100 wording and the reproduction text. No test runs a failing node.
- **AC8** (out of scope; H4-L).
  - `git diff --stat 829634d -- src/` is empty: 0 changed lines under `src/`.
  - No existing test, helper or fixture changes. The guard reports no TEST_CHANGE, ASSERTION_CHANGE, PARAMETER_CHANGE or EXCEPTION_GUARD_CHANGE at the H4 head against `829634d`.
  - The library and the H4 tests contain no code that tokenizes or walks source text or source files. The review checks this.
- **AC9** (repository rule; H4-Q3).
  - `tests/edge_cases/AGENTS.md` exists, and `tests/edge_cases/CLAUDE.md` is a relative symlink to it.
  - Checked part: at the H4 head against `829634d`, the guard's PROTECTED_CHANGE set is exactly `tests/edge_cases/AGENTS.md` and `tests/edge_cases/CLAUDE.md`.

## Edge-case table

Strategy names are relative to `tests/edge_cases/`. Shared values used in the rows:

- The fixed catalog `aster` is `{'catalog_id': 'one', 'digest': 'd1', 'document': {'brands': [{'id': 'aster', 'name': 'Aster', 'aliases': ['Aster']}], 'products': [], 'topics': []}}`.
- `T` is `(('one', 'brand', 'aster'),)`.
- "fixed:" marks a fixed-example input with the value that the code gives at `829634d`.
- "class:" states the domain of the generated values.
- "excluded:" names generated inputs that are left out, and the KL they belong to.

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| E1 | C1.1 | `text.cjk_attached_latin`. `derive_scope(question=q, catalog_contexts=(aster,))` for `q` in `Aster는 좋아`, `Asterの新作`, `新作Aster`, and generated runs attached before or after `Aster`. class: Hangul U+AC00–U+D7A3, Hiragana U+3041–U+3096, Katakana U+30A1–U+30FA and CJK U+4E00–U+9FFF. fixed: `Aster㎓`, `Aster㉐` | `derived_targets == T`. fixed: `derived_targets == ()`, with `logical_terms == ('asterghz',)` and `('asterpte',)` (KL5) | AC6 |
| E2 | C1.2 | `text.embedded_latin_term`. Question `asterisk sale` with `aster`; generated words of ASCII lowercase letters that contain `aster` with at least one extra letter before or after it. Reverse direction: question `aster` with the entry `{'id': 'asterisk-co', 'name': 'Asterisk Co', 'aliases': ['asterisk']}`. fixed: question `aster` with `aster`'s aliases set to `['asterisk']` | `derived_targets == ()`; reverse: `()`. fixed: `T` (id and name are aliases) | AC6 |
| E3 | C1.3 | `text.composed_decomposed`. `normalize('Café')`, `normalize('Café')`; `contains('café', 'cafe')`; question `caféine` with alias `café`; generated pairs `(unicodedata.normalize('NFC', t), unicodedata.normalize('NFD', t))`. class: Latin letters U+0041–U+007A and U+00C0–U+00FF | `'café'` and `'café'`; `False`; `derived_targets == ()`; both pair members give the same `normalize` value | AC6 |
| E4 | C1.4 | `text.width_forms`. `normalize('ＡＳＴＥＲ')`, `normalize('ｽｷﾝｹｱ')`; question `ＡＳＴＥＲ` with `aster`; generated ASCII text and its full-width form (code point + 0xFEE0). class: U+0021–U+007E. fixed: `normalize('　')`, `normalize('＀')`, `normalize('ﻠ')` | `'aster'`, `'スキンケア'`; `derived_targets == T`; equal `normalize` values. fixed: `' '`, `'＀'`, `'ل'` | AC6 |
| E5 | C1.5 | `text.casefold_specials`. `normalize` of `ß`, `ẞ`, `ς`, `ﬁ`, `İ`; `contains('straße', 'STRASSE')`; `contains('İstanbul', 'istanbul')` | `'ss'`, `'ss'`, `'σ'`, `'fi'`, `'i̇'`; `True`; `False` | AC6 |
| E6 | C1.6 | `text.single_cjk_and_particle`. Generated part (the one-character CJK term of the catalog row): a question of one character. class: Hangul syllables U+AC00–U+D7A3 and CJK U+4E00–U+9FFF. Fixed part (the Korean particle after the term): question `Aster는 좋아` with `aster`. fixed: question `가` | Generated questions and `가`: `selection_mode == 'insufficient'` with `'insufficient_single_character_cjk' in diagnostics`. `Aster는 좋아`: `derived_targets == T`, `logical_terms == ('좋아',)`, `diagnostics == ('insufficient_single_character_cjk',)`, `selection_mode == 'literal'` | AC6 |
| E7 | C1.7 | `text.empty_like_text`. Question `''`, generated questions, `QueryScope(text='!!!')`, `QueryScope(text='   ')`. class: strings of characters with `str.isspace()` (for example `'   '`, `'　'`), strings of `string.punctuation` characters (for example `'!!!'`), and strings of 1–4 emoji of the Emoticons block U+1F600–U+1F64F, which have no compatibility decomposition (for example `'😀😀'`). Other emoji, variation sequences, flags, skin-tone modifiers and ZWJ sequences are not generated. fixed: questions `🌸`, `❤️`, `🇰🇷`, `👍🏽`, `👨‍👩‍👧`; questions `🈁`, `™`, `ℹ️`, `Ⓜ️`, `1️⃣`, `🈚`, `🉐`; `QueryScope(text=c)` and `derive_scope(question=c)` for `c` in U+200B, U+180E, U+2060, U+FEFF | Each question: `derived_targets == ()`, `logical_terms == ()`, `selection_mode == 'browse'`, `'generic_question_without_literal_interests' in diagnostics`. `QueryScope(text='!!!')`: `'literal'`; `QueryScope(text='   ')`: `'browse'`. fixed: `🌸`, `❤️`, `🇰🇷`, `👍🏽`, `👨‍👩‍👧` give `selection_mode == 'browse'` and `logical_terms == ()`. fixed (KL6): `literal` with `('ココ',)`, `('tm',)`, `('i',)`, `('m',)`, `('1',)`; `🈚` and `🉐` give `insufficient` with `insufficient_single_character_cjk`. fixed: `QueryScope(text=c).selection_mode == 'literal'`; `derive_scope(question=c).selection_mode == 'browse'` | AC6 |
| E8 | C1.8 | `text.negated_term`. Brief `{'catalog_id': 'one', 'brand_id': None, 'product_ids': [], 'objective': 'Aster skincare', 'original_input': 'Aster skincare', 'criteria': [{'operator': 'exclude', 'kind': 'brand', 'value': v}]}` with `aster`, for `v` in `Aster`, `ASTER`, `Ａｓｔｅｒ`; the same brief with `criteria: []`. Question forms `not Aster`, `-Aster`, `without Aster`, `exclude Aster` | With exclusion: `derived_targets == ()`, `logical_terms == ('skincare',)`. Without: `derived_targets == T`. Question forms: unchanged, known limit KL1, no assertion | AC6 |
| E9 | C2.1 | `composition.explicit_with_derivable`. `derive_scope(question='Aster skincare', catalog_contexts=(aster,), controls=QueryScope(text=t))`. Generated part (the explicit filter of the catalog row): the text `t`. class: `t` of 1–500 characters, no NUL, `t.strip() != ''`. Fixed part (the derived scope): the question `Aster skincare` with `aster`, which derives `T` without the control. Control `t='   '`. fixed: `t` in `'\x1c'`, `'\x1f'`, `'\x85'`, `'\u2028'` | Result `== QueryScope(text=t)`. Control: `text == ''`, `derived_targets == T`. fixed: `text == ''`, `derived_targets == T` (KL7) | AC6 |
| E10 | C2.2 | `composition.capped_filtered_terms` with `metamorphic.assert_cap_after_filter`. Word filter: a question of 70 generated distinct lowercase ASCII words of 10–12 letters that start with `w`, plus `about`, `and`, `any`, `the`, `not`, one 257-letter word `y…y` and `가`. Fixed instance: the words `w000abcdefgh`…`w069abcdefgh` | `logical_terms == tuple(sorted(words)[:64])` (filter then cap; 64 terms). The cap-then-filter result for the same runs has 59 terms. Diagnostics include `derived_logical_terms_limited`, `derived_overlong_runs_omitted` and `insufficient_single_character_cjk`; `selection_mode == 'literal'` | AC5, AC6 |
| E11 | C2.2 | fixed: `metamorphic.assert_cap_after_filter`. Date window, on real PostgreSQL: five observed posts with an observed `published_at`. p0 and p1 are published `2026-01-15T00:00:00+00:00` and have the two newest captures. p2, p3 and p4 are published `2026-06-15T00:00:00+00:00` and have older captures. `KnowledgeQueries.search(QueryScope(publication_from='2026-06-01T00:00:00+00:00', publication_to='2026-06-30T00:00:00+00:00', limit=2), …)` | Order in `selection.py`: the `scan_bound` window, then `_matches` with `_hard_matches` (`within_publication_window`), then the rank, then `ranked[:scope.limit]`. Result: 2 members, each from p2–p4; `coverage['nonmatching_members'] == 2`, `coverage['matched_members'] == 2`, `coverage['result_limit_reached'] is True`. The cap-then-filter result over the rank order p0–p4 has 0 members | AC5, AC6 |
| E12 | C2.3 | `metamorphic.assert_never_adds`. (a) `derive_scope(human_brief=b)` against `b` plus one generated `exclude` criterion. class: catalogs with one-word aliases of ASCII letters. (b) `contains(v, a)` against `contains(v, normalize(a) + s)`. class: `s` of ASCII letters and digits. excluded: multi-word aliases (KL9); `s` that starts with a combining mark (category M) or a conjoining jamo U+1160–U+11FF (KL8). fixed: `contains('café', 'cafe')`, `contains('café', 'café')`, `contains('가', 'ᄀ')`, `contains('가', '가')`. fixed: catalog entry `{'id': 'as', 'name': 'AS Brand', 'aliases': ['aster skin']}`, brief with objective and original input `aster skin`, without and with the criterion `{'operator': 'exclude', 'kind': 'topic', 'value': 'skin'}` | (a) and (b): the result with the constraint ⊆ the result without it. fixed (KL8): `False`, `True`, `False`, `True`. fixed (KL9): without the criterion, `derived_targets == (('one', 'brand', 'as'),)` and `logical_terms == ()`; with it, `derived_targets == ()` and `logical_terms == ('aster',)`; `selection_mode == 'accounts'` in both | AC5, AC6 |
| E13 | C2.4 | `composition.around_bound`. `QueryScope(limit=n)` for `n` in `-1, 0, 1, 100, 101, 2**63, True`; `QueryScope(text='x'*500)`, `QueryScope(text='x'*501)` | `1`, `100` and `'x'*500` are accepted. Each other value raises `EvidenceError` with code `invalid_knowledge_query_scope` | AC6 |
| E14 | C2.5 | `composition.partial_sections`. `PilotConfig.from_document({'version': 1, 'offline': {'limits': S}})` for each non-empty subset `S` of `max_requests`, `max_pages`, `max_records`, `max_bytes`, with generated values from 1 to 2**63-1. excluded: `offline.manifest` (KL10). fixed: `from_document({'version': 1, 'offline': {'manifest': 'm.json', 'limits': {'max_requests': 5}}})` | `limits.k == S[k]` for each `k` in `S`. Each absent field equals its `RunLimits()` default: 10, 10, 100, 1048576. Value 0 raises `ConfigurationError` `invalid_bound` with prerequisite `offline.limits.<k>`. fixed (KL10): `limits == RunLimits(5, 10, 100, 1048576)`, `offline_route.limits == RunLimits(5, 10, 10, 1048576)` | AC6 |
| E15 | C2.6 | `composition.seed_controls`. `derive_scope(question='Aster skincare', catalog_contexts=(aster,), controls=c)`. `c` sets exactly one seed: `text` (class as E9), `logical_terms=('zzz',)`, `derived_targets=(('x', 'brand', 'y'),)` or `continuation=str(uuid.UUID(int=1))`. Control `c = QueryScope()` | Each seed: result `== c` (literal meaning, nothing derived). Control: `derived_targets == T`, `compiler_version == 'human-literal-scope-v4'` | AC6 |
| E16 | C2.7 | `composition.around_bound`. `derive_scope(question='Aster skincare', controls=QueryScope(limit=k))` for `k` in 1–100; `QueryScope(limit=101)` | `.limit == k`; `invalid_knowledge_query_scope` raised before `derive_scope` is called | AC6 |
| E17 | C2.8 | `composition.cap_overflow`. `index_terms(['x']*1023 + ['target'])`, `index_terms(['x']*1024 + ['target'])`; generated `n` from 1 to 2048 filler values, then `'target'`. class: fillers of 1–16 ASCII lowercase letters other than `target`. fixed: `index_terms([None]*1024 + ['target'])`, `index_terms(['y'*300, 'target'])` | `'w:target' in terms` and `limited is False`; `'w:target' not in terms` and `limited is True`. For `n < 1024`: reached and not limited. For `n ≥ 1024`: not reached and `limited is True`. fixed: `'w:target' in terms` and `limited is False`; `(['w:target'], True)` | AC6 |
| E18 | C3.1 | `hostile.deep_json`. `strict_json(b'['*64 + b']'*64)`, `strict_json(b'['*65 + b']'*65)`; `readable_policy` of a valid policy with one field nested to depth 5,000 and to depth 10,000 | Nested list value; `Invalid` with rule `INPUT_INVALID`; `None` for both depths, with no exception | AC6 |
| E19 | C3.2 | `hostile.abbreviations`. `sys.executable tools/check_test_integrity.py` with each proper prefix of 3 or more characters of each declared long flag (`--base`, `--head`, `--repo`, hidden `--approval-ref`), the other arguments being `--base HEAD --head HEAD` (for example `--rep .`, `--approval x`, `--approval-r x`). Control `--base HEAD --head HEAD` | Exit 2 and the output line `"<arguments>":1: INPUT_INVALID: Use complete documented flags and valid commits.`; control exit 0 | AC6 |
| E20 | C3.3 | `hostile.huge_integers`. `strict_json` of `b'1' + b'0'*4299` (4,300 digits), `b'1' + b'0'*4300`, `b'-1' + b'0'*4299`, `b'1e400'`, `b'NaN'`; `readable_policy` with `can_process` set to ±5,000-digit integers, `10**400`, `-10**400`, `1e400` | `10**4299`; `Invalid`; `Invalid` (KL2); `Invalid`; `Invalid`. `readable_policy`: `None` for each, with no exception | AC6 |
| E21 | C3.4 | `hostile.hostile_paths`. `tools.h1.git_inputs._path(p)` for `../a`, `a/../b`, `/a`, `C:a`, `a*`, `a?`, `[a]`, `a\x00`, `./a`, `a/./b`, `''`; and for `a/b`, `é/x` (NFC), a 601-character path of two valid parts. class: generated valid names use `a`–`z`, `0`–`9`, `-` and `_` only; other valid names (non-ASCII letters, `.`, a space, `~`, `+`, `@`) are not generated. excluded from generated paths: case, Unicode-form and backslash aliases (KL11). fixed: `_path` of `café/x`, `한국/x`, `a.b/x`, `.git/x`, `a b/x`, `~/x`. fixed: `_path('A/B')`, `_path('é/x')`, `_path('..\\a')` | Refused (falsy) for each of the first group; `_path('')` is checked as falsy only. `True` for each of the second group. fixed: `True` for each name outside the generated alphabet. fixed (KL11): `True`, `True`, `True`. Symlink resolution: not applicable to this lexical predicate | AC6 |
| E22 | C3.5 | `hostile.malformed_documents`. `strict_json(b'')`, `strict_json(b'{"a":1,"a":2}')`, `strict_json(b'\xef\xbb\xbf{}')`; `PilotConfig.load` of files with the bytes `b''`, `b'version = 1\nversion = 1\n'`, `b'version = "1"\n'`, `b'version = 1\n[review]\nport = "x"\n'` | `Invalid` ×3. `ConfigurationError` codes `unsupported_version`, `configuration_unreadable`, `unsupported_version` and `invalid_bound` (prerequisite `review.port`) | AC6 |
| E23 | C3.6 | `hostile.oversized_input`. `strict_json` of `FILE_LIMIT` (8,388,608) bytes (spaces, then `{}`) and of `FILE_LIMIT + 1` bytes; `PilotConfig.load` of `version = 1` plus a comment, padded to 65,536 and to 65,537 bytes | `{}`; `Invalid`; loads; `ConfigurationError` `configuration_too_large` | AC6 |
| E24 | C3.7 | `hostile.stored_json_tamper`. Base: `_policy_json(SourcePolicy('c', True, True, True))` as JSON text. Each field `context_id`, `can_process`, `can_retain`, `can_display`, `revoked`, `expires_at` is set to each tamper value: integers of 5,000 digits (both signs), integers of 4,300 digits (both signs), `10**400`, `-10**400`, `1e400`, nesting depth 10,000 and 5,000, `"9999-12-31T23:59:59-05:00"`, `"0001-01-01T00:00:00+05:00"`, `true`, `"x"`. Real PostgreSQL, one parametrized test (H4-Q5): `SELECT (%s::jsonb)::text` and `SELECT %s::jsonb` for each tamper value | `readable_policy` returns `None`, with no exception, except in two cases, which return a `SourcePolicy`: `context_id` with a string value, and `can_process`, `can_retain`, `can_display` or `revoked` with `true`. PostgreSQL: the `::text` read returns a string for each value. The jsonb decode raises `ValueError` for ±5,000 digits. It returns the decoded value for ±4,300 digits, `10**400`, `-10**400`, `1e400` (as `10**400`), depth 5,000, both instants, `true` and `"x"`. Depth 10,000 either raises `RecursionError` or returns; the test records which (H4-R0-4) | AC6 |
| E25 | C3.9 | `hostile.near_miss_paths`. `_path` of `a/b` and of its near misses `a/b/`, `a//b`, `./a/b`, `a/b/.`, `a/b*` | `True`; refused (falsy) for each near miss | AC6 |
| E26 | C4.1 | docs/development.md section "Hypothesis strategy library" | Has the items of AC7; `tools/check_docs.py` passes | AC7 |
| E27 | C4.2 | Profile values in that section: `max_examples=100`, `deadline=None`, `derandomize=True`, `database=None`, `print_blob=True`, `report_multiple_bugs=False` | Each literal is in the section and equals `settings.get_profile('smi-check')` | AC2, AC7 |
| E28 | C4.3 | Touched docs sections | No second version or mode is added; unchanged | AC7 |
| E29 | C4.4 | One-time check of the H4 range, run once and recorded in the H4 report: `git grep -n -i "hypothesis\|property-based\|property based\|generated input\|metamorphic" <rev> -- docs '*AGENTS.md'` at `829634d` and at the H4 code head. Lasting test (`e29_violations`): `docs/development.md` has the section "Hypothesis strategy library", and `tests/edge_cases/AGENTS.md` exists. A later mention of the library in another AGENTS.md or docs page is not a violation | One-time: no hit at base; at the H4 code head, hits only in the new section and in `tests/edge_cases/AGENTS.md`. Lasting: no missing item at head. A temporary repository with an added owner `AGENTS.md` line and an added docs line gives no violation. A repository without the section and the file gives both items | AC7 |
| E30 | C6.1 | Existing pytest callers: the full serial suite at the H4 head, with the Hypothesis pytest plugin loaded | Each existing test has the same outcome as at base. Collected count = base count + the number of new H4 tests | AC8 |
| E31 | C6.2 | Read and startup paths: import of `edge_cases`; a full H4 test run | No file or directory is created in the repository; `git status --porcelain` is empty | AC3 |
| E32 | C6.3 | Refusals | H4 adds no command or refusal path; unchanged | AC8 |
| E33 | C7.1 | `uv run --locked python tools/check.py` from the managed worktree, with a foreign virtual environment's `bin` first on PATH and `VIRTUAL_ENV` set to it | The python stage collects and passes the H4 tests | AC3 |
| E34 | C7.2 | The H4 tests under the variables that `tools/check.py` exports to its children (`SMI_CHECK_BASE`, the coverage and cache variables), and with the variables that the recorder removes absent | Same outcome as a direct `uv run --locked python -m pytest` of the H4 files | AC3 |
| E35 | C7.3, C7.5 | E19 launches `sys.executable` (the locked project interpreter) on the real `tools/check_test_integrity.py`, with no stub | Exit codes and output as in E19 | AC6 |
| E36 | C7.4 | The pytest header lines of the Hypothesis plugin, before the framed python stage summary | The recorder record is `valid: true`, and its python counts include the H4 tests | AC3 |
| E37 | C7.6 | A copy of the tree after `uv sync --locked` | The H4 tests need no untracked file; a run in the copy passes | AC3 |
| E38 | C8.1 | Hand-made fixtures and their real producers. Policy text: `smi_ingestion.evidence._policy_json`. TOML files: the TOML version 1 format of docs/development.md. JSON bytes: the `tools/check_approvals.json` format. Posts of E11: `tests/support/retrieval.py` `RetrievalFixture` through the public ingestion owners, plus an observed `published_at` field written through `CanonicalWriter` | Each fixture in the H4 tests is built by, or in the format of, the named producer | AC6 |
| E39 | C8.2 | Expected values of E1–E25 | Each is a literal of this table, or an independent rule that the strategy states (for example, full-width = ASCII + 0xFEE0). Metamorphic rows (E3, E4, E10–E12) compare two outputs of the function under test for related inputs. No expected value reuses the implementation's own query or helper for the same input | AC6 |
| E40 | C8.3 | Each property over generated items, and each near-miss control | A property asserts a non-empty item set. A near-miss control asserts that `AssertionError` is raised. The Hypothesis `filter_too_much` and `too_slow` health checks stay enabled | AC6 |

C5 not applicable: H4 adds no reason, failure or status codes or allowlists.

## Interfaces touched

- New package `tests/edge_cases/` (test-only; on the pytest `pythonpath`):
  - modules `profile`, `text`, `composition`, `hostile` and `metamorphic`;
  - `CATALOG_ROWS` and `NotApplicable` in `__init__`;
  - `AGENTS.md` and its `CLAUDE.md` symlink.
- New test files `tests/test_edge_cases_*.py`. One of them has the PostgreSQL tests of E11 and E24.
- `pyproject.toml` `[dependency-groups].dev` and `uv.lock`.
- `docs/development.md`: new section "Hypothesis strategy library".
- Product functions exercised, unchanged:
  - `smi_knowledge.queries.derive_scope`, `QueryScope` and `KnowledgeQueries.search`;
  - `smi_ingestion.retrieval.terms.normalize`, `contains` and `index_terms`;
  - `smi_ingestion.evidence.readable_policy`;
  - `smi_review.configuration.settings.PilotConfig.load` and `from_document`;
  - `tools.h1.common.strict_json`, `tools.h1.git_inputs._path` and `tools/check_test_integrity.py`.
- No CLI, `/api/v1`, table, migration or code-list changes.

## Out of scope

- Mutation testing (H6).
- New product behaviour, including fixes for KL1, KL2 and KL5–KL11.
- Expected-failure markers.
- Any custom scanner or parser, including a reader of the catalog file.
- Changes to the catalog classes.
- Changes to `tools/check.py`, CI, `conftest.py`, `.gitignore`, and `pyproject.toml` `[tool.pytest]` or `[tool.ruff]`.

## Known limits

- KL1: question text `not Aster`, `-Aster`, `without Aster` and `exclude Aster` derives the positive target `T`. Only human brief exclusions are resolved.
- KL2: `strict_json` counts the minus sign in its 4,300-character integer bound, so a negative integer of 4,300 digits is `Invalid`.
- KL3: `CATALOG_ROWS` lists the catalog row IDs as literals. A catalog row added later is not detected automatically.
- KL4: "without network access" is shown by `uv run --locked --offline` and by the absence of network calls in Hypothesis. There is no socket-level block.
- KL5: a CJK compatibility character whose NFKC form has Latin letters (U+3393 `㎓` → `ghz`, U+3250 `㉐` → `pte`) joins an attached Latin alias into one word. `Aster㎓` gives no target.
- KL6: emoji with a compatibility decomposition give logical terms (`🈁` → `ココ`, `™` → `tm`, `ℹ️` → `i`, `Ⓜ️` → `m`, `1️⃣` → `1`) or `insufficient` (`🈚`, `🉐`), not `browse`.
- KL7: explicit control text that consists only of characters that Python counts as whitespace (`\x1c`–`\x1f`, `\x85`, U+2028) is dropped, and the question is derived.
- KL8: `contains` normalizes the whole literal. A suffix that starts with a combining mark or a conjoining jamo joins the last character, so the extended literal can match more values (`contains('café', 'café')` is `True`, `contains('café', 'cafe')` is `False`).
- KL9: a brief exclusion that masks one word of a multi-word alias hides that alias, and the other word becomes a new logical term.
- KL10: with `offline.manifest`, an absent limit takes two different defaults. `PilotConfig.limits.max_records` is 100, and `offline_route.limits.max_records` is 10.
- KL11: `_path` accepts case aliases (`A/B`), Unicode-form aliases (NFD `é/x`) and a backslash form (`..\\a`). These are distinct names lexically, but can be aliases or traversal on a case-insensitive or Windows volume.

## Risk flags

- Migration or DDL: none.
- Auth, secrets, credentials or live provider: none.
- Public `/api/v1` change: none.
- `tools/check.py`, CI, agent config: no change.
- Protected files: new `tests/edge_cases/AGENTS.md` and `CLAUDE.md` (PROTECTED_CHANGE; owner sign-off at close).
- New locked development dependency: `hypothesis` and its locked transitive dependencies.
- Expected product diff: 0 lines in `src/`. Test and library diff: about 600–900 lines.
