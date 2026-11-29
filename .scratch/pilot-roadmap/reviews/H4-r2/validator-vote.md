# H4 round 2 (last round): Validator vote

role: validator · generation: 2abcd31b7bde4417bffb9edba50d690c · dispatch_id: H4-r2-validate

## Activation
```
pwd                       /Users/makinarocks/smi-h2/sources/validator/2abcd31b7bde4417bffb9edba50d690c/tree
git rev-parse HEAD        cecdeafc2e7e3a861c76311a7e3079a1fe6f8a7c   (= pinned SHA)
git branch --show-current (empty: detached HEAD)
```
Product files equal 389a9fa (`git diff --stat 389a9fa HEAD -- src tests tools docs` is empty). `git status --porcelain` is empty after my probes, and there is no `.hypothesis/` directory.

## Own reproduction
I wrote the probe `<scratchpad>/probe/vprobe.py`, outside the tree. I ran it once through the managed wrapper:
`dbtest_lock.sh --managed validator -- uv run --locked python -I vprobe.py`, run `validator-20261129171720-14569`. The literal output:
```
C1 'a+b/x' True
C1 'a@b/x' True
C1 '+/x' True
C1 '@/x' True
C2 wrong impl sample ('insufficient', ())
C2 generated E6 property PASSED for impl with diagnostics=()
C2 exhaustive bad 0 []
C3 'の' 0x306e HIRAGANA LETTER NO browse () ('catalog_context_empty', 'generic_question_without_literal_interests')
C3 'ア' 0x30a2 KATAKANA LETTER A insufficient () ('catalog_context_empty', 'insufficient_single_character_cjk')
C3 '㐀' 0x3400 CJK UNIFIED IDEOGRAPH-3400 insufficient () ('catalog_context_empty', 'insufficient_single_character_cjk')
C3 '𠀀' 0x20000 CJK UNIFIED IDEOGRAPH-20000 insufficient () ('catalog_context_empty', 'insufficient_single_character_cjk')
C3 'か' 0x304b HIRAGANA LETTER KA browse () ('catalog_context_empty', 'generic_question_without_literal_interests')
C3 'は' 0x306f HIRAGANA LETTER HA browse () ('catalog_context_empty', 'generic_question_without_literal_interests')
C3 hiragana {'insufficient': 78, 'browse': 8} ['か', 'が', 'で', 'と', 'に', 'の', 'は', 'を']
C3 katakana {'insufficient': 90} []
C3 extA {'insufficient': 6592} []
C3 extB {'insufficient': 42720} []
```
- In C2, the wrong implementation passed to the unchanged `single_cjk_insufficient` property through `edge_cases.run_property` is `derive_scope(question=q)` with its diagnostics set to `()`.
- The "exhaustive" line checks every code point of U+AC00–U+D7A3 and U+4E00–U+9FFF for mode `insufficient` and the diagnostic `insufficient_single_character_cjk`.
- The cause of the 8 `browse` results: `src/smi_knowledge/queries/scope.py:18`. `FUNCTION_WORDS` contains `は が を に の と で … か`, so these questions are function words and give `browse`. This is documented product behaviour, not a crash.

---

## C1: the `NAME_ALPHABET` comment says that row E21 has fixed examples for `+` and `@`, but there are none
**Vote: REAL, MINOR** (own_repro=true)
- Evidence:
  - `tests/edge_cases/hostile.py:30-32` says: "Other valid names (… '~', '+', '@') are not generated …; fixed examples in row E21 cover them."
  - The only fixed list for these names is `tests/test_edge_cases_hostile.py:185`: `['café/x', '한국/x', 'a.b/x', '.git/x', 'a b/x', '~/x']`. It has no `+` or `@` path.
  - Row E21 also names `+` and `@` as not generated, but has no fixed example for them.
  - The product value is correct: `_path('a+b/x')` and `_path('a@b/x')` are `True`.
- The six-path list of round 1 does not settle the question:
  - H4-R0-1 is binding. It says "give each rare character found one fixed-example test with the value the code gives now".
  - The round 1 C6 finding found `a+b/x` and `a@b/x` (H4-r1-accepted.md).
  - The comment, added in the correction range, states coverage that does not exist.
- Severity: the comment and row E21 misstate the coverage, and the H4-R0-1 words "one fixed-example test" are not met for two found characters. This is doc drift and a test gap. The product result is correct. The input is real but rare: a manifest path with `+` or `@`, and no tracked path has one now. So MINOR. No AC fails, because AC6 requires tests only for inputs that a row lists as "fixed:".

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding, H4-R0-1 and the `tests/edge_cases/AGENTS.md` rule "cover rare inputs with fixed examples in the contract row"):
  - `test_e21_fixed_names_outside_generated_alphabet` also covers `a+b/x` and `a@b/x`, each with `_path(p) is True`.
  - The coordinator adds the two paths to the E21 "fixed: `_path` of …" list.
  - After this change, the comment at hostile.py:30-32 and the `hostile_paths` docstring are true as written, so they need no change.
- Non-binding: you can instead remove `'+', '@'` from the comment and the row, but that does not meet H4-R0-1 for characters already found. Do not choose it.
- Failing test first: none can fail at head, because the product value is already `True` (the same as round 1 C6). Commit the two new parameters, `test_e21_fixed_names_outside_generated_alphabet[a+b/x]` and `[a@b/x]` (input `_path(p)`, expected `True`). They pin the current value and pass at head.
- Scope: `tests/test_edge_cases_hostile.py` only, plus the coordinator's E21 row edit. 0 changed lines under `src/`. No edit of protected files. No product fix (H4-Q4).

---

## C2: the generated E6 property checks only the mode, not the diagnostic that row E6 names for generated questions
**Vote: REAL, MINOR** (own_repro=true)
- Evidence:
  - Row E6 (contract line 72) says: "Generated questions and `가`: `selection_mode == 'insufficient'` with `'insufficient_single_character_cjk' in diagnostics`."
  - `single_cjk_insufficient` (`tests/test_edge_cases_text.py:207-208`) asserts only `mode(character) == 'insufficient'`. Its implementation `product_mode` (line 48) returns only `selection_mode`.
  - My probe: the generated property passes for an implementation that gives `('insufficient', ())`.
  - The product is correct for the whole generated class (`exhaustive bad 0`).
- Limit of the gap: the fixed test `test_e6_fixed_single_character_and_particle` checks the diagnostic for `가`. So a regression that drops the diagnostic for every character still fails the suite. Only a regression that drops it for some characters other than `가` passes.
- Severity: the generated test does not check the stated expected value "`'insufficient_single_character_cjk' in diagnostics`" of row E6. The product result is correct and the gap is narrow, so this is a test gap: MINOR. The input is real: a one-character Hangul or CJK question.

**CORRECTION INSTRUCTION (C2)**
- Behaviour (binding, row E6 expected column and AC6):
  - The E6 property gets a scope-returning implementation. It asserts `scope.selection_mode == 'insufficient'` and `SINGLE_CJK in scope.diagnostics`. `SINGLE_CJK` is defined at `tests/test_edge_cases_text.py:15`.
  - `test_e6_single_cjk_character_is_insufficient` passes `product_scope` (line 57) in place of `product_mode`.
  - The near-miss control `test_e6_near_miss_without_guard` keeps its meaning. It gets a scope-like wrong implementation: no one-character guard, mode `'literal' if runs(question) else 'browse'`, `diagnostics=()`. For example, a `SimpleNamespace`, which is already imported.
  - Keep `product_mode` if other tests use it. Line 48 is its only definition, and E6 is its only user, so you can remove it.
- Failing test first: change `test_e6_single_cjk_character_is_insufficient` to call `run_property(text.single_cjk_and_particle(), single_cjk_insufficient, product_scope)`. At head this fails with `AssertionError`, because a `QueryScope` is not equal to `'insufficient'`. Then change the property.
- Also add `test_e6_near_miss_without_diagnostic`:
  - Input: `run_property(text.single_cjk_and_particle(), single_cjk_insufficient, <wrong implementation>)`. The wrong implementation is `SimpleNamespace(selection_mode=derive_scope(question=q).selection_mode, diagnostics=())`.
  - Expected: `pytest.raises(AssertionError)`.
- Scope: `tests/test_edge_cases_text.py` only. No strategy change (H4-R1-C7). No contract change: the row already states the value. 0 changed lines under `src/`. No edit of protected files. No product fix.

---

## C3: the C1.6 docstring does not state the exact generated class, and single-kana and Extension A/B questions have no fixed example
**Vote: REAL, MINOR** (own_repro=true)
- New evidence beyond H4-R1-C7:
  - H4-R1-C7 decided only the generated-versus-fixed split, and "add no new strategies". That decision still stands.
  - This candidate is about the class statement and the rare inputs that are not generated. I agree that this evidence is new.
- Evidence:
  - The docstring at `tests/edge_cases/text.py:64` says "one CJK unified ideograph". The strategy generates only U+4E00–U+9FFF. Extension A (`㐀`) and Extension B (`𠀀`) are also CJK unified ideographs, and they are not generated.
  - The rule at `tests/edge_cases/AGENTS.md:10` is new in the correction range. It says: "State the exact generated class in the docstring … Name each input that is not generated".
  - Row E6 states the exact class, but does not name kana or Extensions A/B as not generated. Rows E7 and E21 name such inputs.
  - Row E1 of the same contract counts Hiragana U+3041–U+3096 and Katakana U+30A1–U+30FA as CJK (`tests/edge_cases/text.py:9`, `CJK_RANGES`).
  - For one-character questions: 8 of 86 Hiragana give `browse` with `generic_question_without_literal_interests`, not the `insufficient` that row E6 names. These are the function words of `scope.py:18`. Katakana, Extension A and Extension B all give `insufficient`.
- Severity: the docstring misstates the generated class. H4-R0-1 "give each rare character found one fixed-example test … and where that value differs from what the row names, also record it as a known limit" is not met for the 8 function-word kana. This is doc drift and a test gap. The product result is documented function-word behaviour, not shown to be wrong. The input is real: a user can type `の`. So MINOR.
- Whether `の` should be `browse` is product intent. H4 records it and does not change it (H4-Q4). That question does not change this vote.

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding, H4-R0-1, H4-R1-C7 and the `tests/edge_cases/AGENTS.md` rule):
  - Do not change the strategy. In the docstring of `single_cjk_and_particle`, state the exact class: "one Hangul syllable U+AC00–U+D7A3 or one CJK unified ideograph of U+4E00–U+9FFF". Also name the inputs that are not generated: Hiragana, Katakana and CJK Extension A/B ideographs, with "fixed examples in row E6".
  - The coordinator adds the same not-generated names and fixed examples to row E6. The coordinator also records a known limit with a backlog line, for example: "KL13: a one-character question that is a Japanese function word (`か が で と に の は を`) gives `browse`, not `insufficient`." H4-R0-1 requires this record because the value differs from what row E6 names.
- Failing test first: none can fail at head, because the fixed tests pin current values (the same as round 1 C6). Commit `test_e6_fixed_single_characters_outside_generated_class`, parametrized, input `derive_scope(question=c)`:
  - for `c` in `ア`, `あ`, `㐀`, `𠀀`: `selection_mode == 'insufficient'` and `SINGLE_CJK in diagnostics`;
  - for `c` in `か`, `が`, `で`, `と`, `に`, `の`, `は`, `を` (KL13): `selection_mode == 'browse'`, `logical_terms == ()` and `GENERIC in diagnostics`. `GENERIC` is defined at `tests/test_edge_cases_text.py:14`.
  - Note: I did not check `あ` by name. It is one of the 78 Hiragana outside my `browse` list, so it gives `insufficient`. Check it at head before you assert it.
- Non-binding: `CJK_RANGES` or a new strategy for kana. Do not add these, because H4-R1-C7 says "add no new strategies".
- Scope: `tests/edge_cases/text.py` (docstring only) and `tests/test_edge_cases_text.py`, plus the coordinator's E6 row and known-limit edits. 0 changed lines under `src/`. No edit of protected files other than the two new `tests/edge_cases` files. No product fix (H4-Q4).

## Root causes
- C1 and C3 have one class of cause: an input class that is not generated, with no fixed example or known-limit record for the rare inputs found, against H4-R0-1 and the AGENTS.md rule. Their corrections are in different files and rows, so I give one instruction for each. They can go in one commit.
- C2 has a different cause: the property does not check the row's value.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
