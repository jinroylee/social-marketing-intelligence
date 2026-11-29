# H4 review round 2: votes (2 fresh blind voters per candidate)

Each voter got only OUT/voter-inputs/C<n>.md (no severity), the staged inputs, REVIEW.md and harness/templates/voter.md. Voter work and probe logs are in OUT/work-vote-C<n>-<k>/.

---

## C1 / claude-1 (source: work-vote-C1-1/vote.md)

# Vote on C1 (voter claude-1)

Vote: REAL
Severity: MINOR (test-gap / comment drift; product result is correct)

Evidence (own reproduction at code head 389a9fa, through the managed wrapper; run review-20261129171337-5560):
- Comment tests/edge_cases/hostile.py:30-32 says other valid names "(non-ASCII letters, '.', a space, '~', '+', '@')
  are not generated ...; fixed examples in row E21 cover them". The hostile_paths docstring (80-81) refers to the same.
- The only fixed list for names outside the alphabet is tests/test_edge_cases_hostile.py:185:
  `['café/x', '한국/x', 'a.b/x', '.git/x', 'a b/x', '~/x']`. Contract row E21 fixed list is the same six paths.
- `git grep -n "'+'\|'@'" 389a9fa -- tests/edge_cases/hostile.py` -> only line 32 (the comment) and line 113 (an '@'
  string tamper value for readable_policy, not a path). No parametrize list in test_edge_cases_hostile.py has a path
  with '+' or '@' (lines 175, 180, 185, 190, 341 checked).
- Probe work-vote-C1-1/probe.py output (probe.log):
    'a+b/x' True
    'a@b/x' True
    '+/x' True
    '@/x' True
  So the inputs are reachable valid names; neither the strategy nor any fixed example exercises them.
- Requirement: H4-R0-1 "give each rare character found one fixed-example test with the value the code gives now";
  tests/edge_cases/AGENTS.md "cover rare inputs with fixed examples in the contract row". Round 1 C6 found
  `a+b/x` and `a@b/x` among the rare inputs. The comment's factual claim ("fixed examples ... cover them") is false for
  '+' and '@' regardless of whether the C6 six-path list is read as complete; the alternative reading (six paths are
  the whole binding list) only excuses the missing tests, not the false comment, so I do not treat it as a product
  decision.
- Severity: no product behaviour differs (both return True, as row E21 expects for names outside the alphabet); the
  defect is a test gap plus an inaccurate comment in a test helper -> MINOR.
- Worktree after runs: `git status --porcelain` empty; no .hypothesis/ directory.


---

## C1 / claude-2 (source: work-vote-C1-2/vote.md)

# Vote on C1 (voter claude-2)

**Vote: REAL. Severity: MINOR. own_repro=true**

Evidence (own probe `work-vote-C1-2/probe.py`, run through dbtest_lock.sh --managed review at cecdeaf; code identical to 389a9fa for src/tests/tools/docs; log in `probe.log`):
```
a+b/x True a@b/x True
test_e21_fixed_refused ['../a', 'a/../b', '/a', 'C:a', 'a*', 'a?', '[a]', 'a\x00', './a', 'a/./b', ''] has +/@: False
test_e21_fixed_accepted ['a/b', 'é/x'] has +/@: False        (plus the 601-char computed path)
test_e21_fixed_names_outside_generated_alphabet ['café/x', '한국/x', 'a.b/x', '.git/x', 'a b/x', '~/x'] has +/@: False
test_e21_fixed_aliases_kl11 ['A/B', 'é/x', '..\a'] has +/@: False
hostile.py:30-32: ... Other valid names (non-ASCII letters, '.', a space, '~', | # '+', '@') are not generated, so that
  `valid` stays a simple rule; fixed examples in row E21 cover them.
```
`git grep "a+b\|a@b\|'+'\|'@'" 389a9fa -- tests src` finds no `_path` input with `+` or `@`; NAME_ALPHABET has neither.

Why REAL:
- The comment (and the `hostile_paths` docstring by reference) states that fixed examples cover `+` and `@`. No fixed or generated E21 test has either character. The statement is false at the review head.
- Contract row E21 lists `+` and `@` in the not-generated class and then says "fixed: `True` for each name outside the generated alphabet", but its fixed list has no `+`/`@` path. H4-R0-1: "give each rare character found one fixed-example test"; round 1 C6 found `a+b/x` and `a@b/x`. tests/edge_cases/AGENTS.md: "cover rare inputs with fixed examples in the contract row."
- On the alternative reading (the C6 six-path list is the complete binding list): that reading can make the test set acceptable, but it cannot make the comment true. The comment then must not claim coverage for `+` and `@`. Either fix (add two fixed paths, or narrow the comment/row) closes it, so this is not a product decision.

Why MINOR: product result is correct (`True` for both); this is test-gap plus doc drift in a code comment/contract row about a rare input (no tracked manifest path has `+` or `@`). No acceptance criterion fails and no wrong result is reachable.


---

## C2 / claude-1 (source: work-vote-C2-1/vote.md)

# Vote on H4-R2-C2 (voter claude-1)

Vote: REAL
Severity: MINOR (test-gap; product behaviour is correct; input is real)
own_repro: true

## Evidence
- Requirement: contract row E6 (H4-contract.md:72), as edited in round 1 (H4-R1-C7):
  "Generated questions and `가`: `selection_mode == 'insufficient'` with
  `'insufficient_single_character_cjk' in diagnostics`." At 144bc91 the row stated the
  diagnostic only for the fixed question `가`.
- Code at review head: `tests/test_edge_cases_text.py:207-212`. `single_cjk_insufficient`
  asserts only `mode(character) == 'insufficient'`; `product_mode` (line ~48) returns only
  `selection_mode`. The generated property cannot see diagnostics.
- Own probe `work-vote-C2-1/probe_c2.py` (managed wrapper, `env PYTHONPATH=tests uv run --locked python`).
  It replaces the test module's `derive_scope` with a wrapper that drops all diagnostics, then
  calls the real test functions. Literal output (`work-vote-C2-1/probe_c2.log`):
  ```
  product 가: insufficient ('catalog_context_empty', 'insufficient_single_character_cjk')
  wrong impl 가: insufficient ()
  E6 generated property PASSED with diagnostics dropped
  E6 fixed test FAILED with diagnostics dropped (catches it, but only for 가)
  product exhaustive bad: 0 []
  exit=0
  ```
- So the generated test does not check the value its row states for generated questions; only
  the single fixed `가` test checks the diagnostic.
- Severity reasoning (REVIEW.md scale): no wrong product result. An exhaustive check of
  U+AC00-U+D7A3 and U+4E00-U+9FFF finds 0 bad cases. AC6 still holds as written (a test against
  the product function plus a near-miss control exist), so not BLOCKER. It is a contract-vs-test
  mismatch on a row edited in this range, so MINOR.
- Worktree after runs: `git status --porcelain` empty; no `.hypothesis/` directory.

```jsonl
```

---

## C2 / claude-2 (source: work-vote-C2-2/vote.md)

# Vote C2 (voter claude-2)

Vote: REAL
Severity: MINOR

Evidence:
- Contract row E6 (H4-contract.md:72) at the review head: "Generated questions and `가`: `selection_mode == 'insufficient'`
  with `'insufficient_single_character_cjk' in diagnostics`." At 144bc91 that expectation applied only to fixed `가`;
  the H4-R1-C7 edit extended it to the generated questions.
- tests/test_edge_cases_text.py:207-212: `single_cjk_insufficient` asserts only `mode(character) == 'insufficient'`, and
  `product_mode` (l.48-49) returns only `.selection_mode`. The generated property cannot see diagnostics.
- Own probe (work-vote-C2-2/probe_c2.py, managed wrapper, `env PYTHONPATH=tests:src uv run --locked python`): it
  replaces `derive_scope` in the test module by one that keeps the product's result but sets `diagnostics=()`. Output:
    product 가: insufficient ('catalog_context_empty', 'insufficient_single_character_cjk')
    wrong 가: insufficient ()
    test_e6_single_cjk_character_is_insufficient PASSED under wrong impl
    test_e6_fixed_single_character_and_particle FAILED under wrong impl: AssertionError
    full row-E6 property FAILED under wrong impl -> 가
    full row-E6 property PASSED for product
    exit=0
  So the generated test does not check what its row states; a property with the row-E6 check would catch the defect,
  and the product passes it.
- Why MINOR, not MAJOR/BLOCKER: the product is correct (no wrong result on any input). The fixed `가` test does check
  the diagnostic, so the gap is only an implementation that drops the diagnostic for characters other than `가`.
  AC6 bullet 1 (a test against the product function) and the near-miss control exist; the defect is a test that
  asserts less than its edited row, i.e. test/contract drift.
- Worktree: `git status --porcelain` empty after the run; no `.hypothesis/` directory.


---

## C3 / claude-1 (source: work-vote-C3-1/vote.md)

# Vote: H4-R2-C3 (voter claude-1)

Vote: REAL
Severity: MINOR
own_repro: true

Evidence (own probe `work-vote-C3-1/probe.py`, managed run review-20261129171356-6936, log `work-vote-C3-1/probe.log`):

```
'の' 0x306e HIRAGANA LETTER NO cjk=True browse () ('catalog_context_empty', 'generic_question_without_literal_interests')
'ア' 0x30a2 KATAKANA LETTER A cjk=True insufficient () ('catalog_context_empty', 'insufficient_single_character_cjk')
'㐀' 0x3400 CJK UNIFIED IDEOGRAPH-3400 cjk=True insufficient () (...)
'𠀀' 0x20000 CJK UNIFIED IDEOGRAPH-20000 cjk=True insufficient () (...)
hiragana {'insufficient': 78, 'browse': 8} ['か', 'が', 'で', 'と', 'に', 'の', 'は', 'を']
katakana {'insufficient': 90} []   extA {'insufficient': 6592} []
```

- `tests/edge_cases/text.py:63-65` docstring says "one CJK unified ideograph" but generates only U+4E00-U+9FFF; Ext A/B are also named "CJK UNIFIED IDEOGRAPH" and are not generated. `tests/edge_cases/AGENTS.md:10` (added in this range) requires "State the exact generated class in the docstring" and "Name each input that is not generated, with its known limit or reason, and cover rare inputs with fixed examples in the contract row".
- The product's `cjk()` (`src/smi_ingestion/retrieval/terms.py:18`) and contract row E1 count kana as CJK, so a one-kana question falls inside catalog C1.6 "One-character CJK term". Neither the docstring nor E6 says kana is not generated. Eight one-Hiragana questions (the particles in `FUNCTION_WORDS`, scope.py:18) give `browse`, not the `insufficient` that E6 names. No fixed example or KL records this, which H4-R0-1 asks for ("where that value differs from what the row names, also record it as a known limit").
- H4-R1-C7 does not settle this. It keeps the strategy and forbids new strategies. Fixing the docstring wording and adding a fixed example or KL line for `の` does neither.
- MINOR: the product result looks intended (function words). The gap is a test/doc statement that is inexact for rare reachable input, not a wrong product result. Ext A/B give the same result as generated input, so for them only the wording is wrong.


---

## C3 / claude-2 (source: work-vote-C3-2/vote.md)

# Vote on H4-R2-C3 (voter claude-2)

Vote: REAL
Severity: MINOR (doc drift that misstates the generated class plus a missing fixed example; the product result is intended, so no wrong product result)
own_repro: true

Evidence:
- `tests/edge_cases/text.py:63-65` at 389a9fa: docstring "one Hangul syllable or one CJK unified ideograph"; code generates only U+AC00-U+D7A3 or U+4E00-U+9FFF. Unicode names U+3400 and U+20000 "CJK UNIFIED IDEOGRAPH-..." too, so the docstring is broader than the generated class. `tests/edge_cases/AGENTS.md:10` (added in this range) says "State the exact generated class in the docstring ... Name each input that is not generated, with its known limit or reason, and cover rare inputs with fixed examples in the contract row." Sibling docstrings (C1.4, C1.7) give exact ranges after the H4-R1-C6 fix; C1.6 does not.
- Contract E6 states the ranges, but names no not-generated input; catalog C1.6 says "One-character CJK term", and E1 / `src/smi_ingestion/retrieval/terms.py:26` count Hiragana and Katakana as CJK. Kana and Extension A/B are not named as not generated.
- H4-R0-1: "give each rare character found one fixed-example test with the value the code gives now". E6 has only the fixed `가`; no fixed example pins the 8 single-hiragana questions that behave differently.
- Own probe (`work-vote-C3-2/probe.py`, managed wrapper run review-20261129171412-8049; `derive_scope(question=c, catalog_contexts=(aster,))`):
  'の' 0x306e HIRAGANA LETTER NO browse () ('generic_question_without_literal_interests',)
  'ア' 0x30a2 KATAKANA LETTER A insufficient () ('insufficient_single_character_cjk',)
  '㐀' 0x3400 CJK UNIFIED IDEOGRAPH-3400 insufficient () ('insufficient_single_character_cjk',)
  '𠀀' 0x20000 CJK UNIFIED IDEOGRAPH-20000 insufficient () ('insufficient_single_character_cjk',)
  hiragana {'insufficient': 78, 'browse': 8} browse: ['か', 'が', 'で', 'と', 'に', 'の', 'は', 'を']
  katakana {'insufficient': 90}   extA {'insufficient': 6592}
  browse hiragana in FUNCTION_WORDS: True
- The 8 browse results are the product's intended function-word removal (`src/smi_knowledge/queries/scope.py:18` lists は が を に の と で か), so this is not a product defect and needs no known limit; the gap is the test-library contract (exact class in docstring, not-generated inputs named, rare input pinned).
- Not covered by H4-R1-C7: that decision fixed the generated-vs-fixed split for the particle part and forbade new strategies; this is the character class and a rare input. Fixing it needs no new strategy (docstring wording, E6 "not generated: kana, Extension A/B", a fixed `の` example).
- Input is real: a user can type the one-character question `の`.


```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
