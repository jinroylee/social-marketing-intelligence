# H4 round 1 — hunter L3 (composition and regression)

Review head bff051d (code head 144bc91), base 829634d. Scope: `git diff 829634d 144bc91 -- src tests tools docs pyproject.toml uv.lock .github`.
All probes ran through `dbtest_lock.sh --managed review` (the review source is the read-only tree). Probe files are in
`OUT/scratch-L3/`. The tree was never edited.

Findings: 3 (1 MAJOR, 2 MINOR).

---

## S04-RK-L3-1 — the documented single-example reproduction step fails for every H4 property test

- Class tag: doc-drift (the docs state behaviour that the code does not have). Severity: MAJOR. Input: REAL. The path is the
  documented developer path of Requirement 5 / AC7, applied to any failing H4 property test.
  Note: REVIEW.md lists "doc drift that misstates behaviour" as MINOR. I put MAJOR because this is the reproduction text that
  spec Requirement 5 asks for and that AC7 tells the review to check, and it gives an error on 50 of 50 generated tests.
  If the tally uses the doc-drift rule, the floor is MINOR.
- Location: `docs/development.md:220`. Related: `tests/edge_cases/__init__.py:40-52` (`run_property` puts `@given` on an
  inner `property_test`), and `tests/edge_cases/AGENTS.md:3` (it points to this section for "reproduction").
- Expected: spec Requirement 5 says the docs tell "how to reproduce a failing example". The docs say: "It also shows a
  `@reproduce_failure` blob. To run only that example, add the blob as a decorator on the test function for a short time."
- Actual: every generated test in the H4 files calls `run_property`. The counts are 18 in composition, 16 in hostile, 16 in
  text and 0 direct `@given`. The `@given` function is `property_test` inside the library, not the pytest test function.
  The failure report names `property_test(example=...)`. When a developer adds the printed blob to the test function, as the
  docs say, the Hypothesis pytest plugin refuses it with `InvalidArgument`, and the example does not run. The developer
  could only put the decorator on `property_test`, but that means editing the shared library, and every `run_property`
  test in the run would then replay that one blob.
- Reproduction (row E17 with a regressed `index_terms` that reads only the first 512 values. It uses the real E17
  strategy and check from `tests/test_edge_cases_composition.py`):
  1. `OUT/scratch-L3/repro/test_probe_real_row.py`, `uv run --locked pytest -c pyproject.toml --rootdir . -p no:cacheprovider -q <file>`:
     ```
     E       AssertionError: (513, True)
     E       Failing test case: property_test(
     E       You can reproduce this test case by temporarily adding @reproduce_failure('6.170.15', b'AEEAQgIAAYFhAA==') as a decorator on your test function
     FAILED ::test_e17_target_behind_value_cap_regressed - AssertionError: (513, T...
     ```
     A second run gave the same `(513, True)` and the same blob. The first half of the docs paragraph is correct: the run
     is derandomized and repeats.
  2. `OUT/scratch-L3/repro/test_probe_real_row_blob.py` is the same test with `@reproduce_failure('6.170.15', b'AEEAQgIAAYFhAA==')`
     on the test function, as the docs say:
     ```
     E       hypothesis.errors.InvalidArgument: Using `@reproduce_example` on a test without `@given` is completely pointless.
     1 failed, 1 warning in 0.64s
     ```
  3. Control, `OUT/scratch-L3/repro/test_probe_repro_decorated.py`: the same blob mechanism on a direct `@given` test runs
     exactly one example (`PROBE direct calls=1 examples=[50]`). With the blob on a `run_property` test, it raises the same
     `InvalidArgument`.
- All instances: `docs/development.md:220` is the one sentence. It applies to all 50 `run_property` calls in
  `tests/test_edge_cases_text.py`, `tests/test_edge_cases_composition.py` and `tests/test_edge_cases_hostile.py`.
  `tests/edge_cases/AGENTS.md:3` delegates to that section.

## S04-RK-L3-2 — the E10 filter-then-cap property cannot detect the cap applied before the overlong-run and single-CJK filters

- Class tag: composition-order. Severity: MINOR. Input: SYNTHETIC. It needs a wrong implementation. The product gives the
  correct result, see the control below.
- Location: `tests/edge_cases/composition.py:9` (`FILLER_RUNS`) and `:29-33` (`capped_filtered_terms`), used by
  `tests/test_edge_cases_composition.py:65-78` (`filter_then_cap`, `test_e10_word_filter_precedes_term_cap`).
- Expected:
  - Catalog C2.2: "state which applies first". H4-R0-3: "check the filter-then-cap rule in both orders with ... the word filter".
  - Contract E10 builds the question from the 70 `w` words plus `about`, `and`, `any`, `the`, `not`, the 257-letter run and
    `가`. The strategy docstring names these runs as the filtered runs ("function words, one run longer than 256 letters and
    one single-character CJK run").
  - So the property should fail when the 64-term cap applies before any one of these filters.
- Actual: the cap takes the first 64 runs in sorted order. `'y'*257` and `'가'` always sort after every `w…` word, so they
  never compete for a cap slot. Only the five function words change the cap-then-filter result (59 = 64 − 5). A product
  that drops function words, then caps, then drops overlong and one-character CJK runs passes the E10 property. On a question
  with an overlong run that sorts before `w`, the same product gives 63 terms, not 64.
- Reproduction: `OUT/scratch-L3/mutant/test_e10_mutant.py`. It imports the real `filter_then_cap` check and uses the real
  `composition.capped_filtered_terms()` strategy:
  ```
  .PROBE mutant terms=63 expected=64
  2 passed, 1 warning in 1.30s
  ```
  `test_mutant_passes_e10_property` passed: the E10 property accepts the wrong order. `test_mutant_is_wrong_on_a_leading_overlong_run`
  passed: the mutant is wrong (63 terms).
  Product control, `OUT/scratch-L3/probe_e10_order.py`. The product keeps 64 terms for each filler kind:
  ```
  function words 64 True
  overlong y*257 (sorts after w) 64 True
  overlong a*257 (sorts before w) 64 True
  single CJK 64 True
  ```
  The product is correct today. The gap is only in the check: the H4 check does not show the order of these two filters.
- All instances: E10 only (`FILLER_RUNS` entries `'y' * 257` and `'가'`). E11 (date window) and E17 (value cap) do detect a
  cap-before-filter implementation.

## S04-RK-L3-3 — the E29 docs test turns a one-time review condition into a permanent ban, and its scope is wider than the contract

- Class tag: behaviour-change (new constraint on later changes that the spec did not ask for). Severity: MINOR. Input:
  SYNTHETIC. No file in the tree triggers it today.
- Location: `tests/test_edge_cases_library.py:124-138`. The pathspec at `:128` is `'docs', '*AGENTS.md'`.
- Expected: contract E29 is a check at base and at the H4 head:
  `git grep -n -i "hypothesis\|…" -- docs AGENTS.md` (docs plus the root `AGENTS.md`). The rule is: "No hit at base. At head,
  only the new section and `tests/edge_cases/AGENTS.md`".
- Actual: the check is a permanent test in the shared python stage. Its pathspec `*AGENTS.md` matches every `AGENTS.md` in
  the repository (45 files, including all `src/**` owners), not only the root one. A later ticket can follow the H4 docs
  ("Name a strategy in a contract row") and the repository rule that an `AGENTS.md` explains its dependencies. If that ticket
  writes the word "Hypothesis" or "metamorphic" in an owner `AGENTS.md`, or anywhere in `docs/` outside this one section,
  the full check fails.
- Reproduction: `OUT/scratch-L3/e29repo` is a scratch git repository with copies of `docs/development.md`,
  `tests/edge_cases/AGENTS.md` and `src/smi_knowledge/queries/AGENTS.md`. The last one has one added line:
  "Tests of this owner use the shared Hypothesis strategies in `tests/edge_cases/` …".
  `OUT/scratch-L3/probe_e29.py` runs the real test function with `ROOT` set to that repository:
  ```
  PROBE e29 AssertionError: ('src/smi_knowledge/queries/AGENTS.md', 40)
  ```
- All instances: this one test.

---

## Probes run with no finding

- E30, existing callers: the base-equivalent record `cfebee1beeef…` has 4,791 passed. Its src/tests/tools/pyproject/uv.lock
  tree is identical to 829634d (`git diff --stat` is empty). The staged head log has 4,976 passed, which is 4,791 + 185, with
  0 failed and 0 errors. Serial time is 2,939 s at base and 3,077 s at head. There is no budget to measure against.
- The Hypothesis plugin and coverage: `OUT/scratch-L3/probe_coverage.py` ran `--cov` with two failing near-miss properties
  before `test_e21_fixed_accepted`. The coverage of `tools/h1/git_inputs.py` was the same, `executed=38 missing=134`, with
  or without them. Hypothesis does not stop tracing for later tests.
- Coverage config: `[tool.coverage.run] source = ["src", "tools"]`, so the new library adds no changed lines to diff-cover.
- Plugin autoload: the recorder removes `PYTEST_DISABLE_PLUGIN_AUTOLOAD`, so the plugin loads in the recorded run.
  `tools/check.py` and `pyproject.toml [tool.pytest]` are unchanged.
- The documented command `uv run --locked pytest <node_id>` (not `python -m pytest`) works for hostile node IDs that import
  `tools.h1`: 2 passed. The command repeats the same failing example.
- All 5 H4 files, with `--durations=8`: 185 passed in 30.53 s. The slowest test is `test_e10_near_miss_cap_then_filter` at
  3.14 s. There is no `.hypothesis/` in the tree, in `tests/` or in the scratch directories, and `git status --porcelain` is
  empty.
- Profile scope (potential risk, not a finding): a direct `@given` test that does not import `edge_cases` gets the `smi-check`
  profile only when an `edge_cases` importer is collected in the same session.
  - Run alone: `derandomize=False deadline=0:00:00.200000 database=InMemoryExampleDatabase({})`. The database is in memory
    only because the tree is read-only. A writable checkout would get the default `.hypothesis/` directory.
  - Run with `tests/test_edge_cases_library.py`: `derandomize=True deadline=None database=None`.
  - No such test exists in the tree, and the docs say only that importing `edge_cases` loads the profile.
- Dependency: one `==6.170.15` pin in `[dependency-groups].dev`. The `uv.lock` diff only adds `hypothesis`,
  `sortedcontainers` and the dev entries. No other package changed. `uv run --locked` works.
- Symlink pair: `tests/edge_cases/CLAUDE.md` is git mode 120000 → `AGENTS.md`, the same as the other pairs.
- Stale prose: `git grep` for `H4`, `property-based`, `generated input` and `strategy library` outside `.scratch` found no
  sentence that names H4 as future work. No number or default in docs/docstrings changed, because there is no src change.
  `docs/development.md:322` (offline.limits defaults) is unchanged and agrees with KL10.
- E11: assumes the rank order is capture recency. This is confirmed indirectly by `nonmatching_members == 2` and by the
  exact order assertion `[p2, p3]`. A cap-before-window implementation would fail.
- PostgreSQL tamper test (H4-Q5/R0-4): each value has one exact expected decode result, except `depth_10000`. That value
  records `RecursionError` or `returned`.
- Guard flags: `tools/check_test_integrity.py` declares `--base`, `--head`, `--repo` and the hidden `--approval-ref`. All
  four are in `GUARD_FLAGS`.
