# H4 review round 2 (last round): candidates

Review head: worktree cecdeafc2e7e3a861c76311a7e3079a1fe6f8a7c; code head 389a9fa2d4a23346611ec6a91d71a5c410ad4720; round 1 head 144bc91; base 829634d.
Sources: verify-r1.md (FIXED=4 NOT FIXED=0 PARTIAL=1), hunt-L1.md (3 findings), hunt-L3.md (1 finding).
Merge: verify C6 PARTIAL + H4-R2-L1-3 + H4-R2-L3-1 -> C1. H4-R2-L1-1 -> C2. H4-R2-L1-2 -> C3.
Dropped: none. Round 1 items that verify-r1 marks FIXED (C1, C2, C7, C8) are not re-reported. C3 overlaps the decided H4-R1-C7 and is kept for its new evidence (kana results and the Extension A/B docstring claim; C7 settled only the generated-vs-fixed split), see below.
Not findings: the 2 expected PROTECTED_CHANGE diagnostics; the L1 note that the staged record has the python stage `not_run` (guard stop, expected per H4-decided.md); the L3 note that `tools/check.py --parallel` was not tested (no reproduction, `-n` not allowed).
Baseline check: `git cat-file -e 829634d:<path>` -> tests/edge_cases/hostile.py, tests/edge_cases/text.py, tests/test_edge_cases_text.py, tests/test_edge_cases_hostile.py are all absent at base. PRE-EXISTING count: 0.

| ID | lens(es) | tag | proposed severity | input | PRE-EXISTING |
|---|---|---|---|---|---|
| C1 | verify-r1 (C6), L1, L3 | test-gap / doc-drift | MINOR | REAL (rare) | no |
| C2 | L1 | test-gap | MINOR | REAL | no |
| C3 | L1 | spec-intent / test-gap | MINOR | REAL | no |


---

Proposed severity: MINOR. Lens(es) and tag: see table.

# Candidate H4-R2-C1: the C3.4 comment and docstring say that row E21 covers `+` and `@` names with fixed examples, but no fixed example has them

- Sources: verify-r1 (round 1 item H4-R1-C6 marked PARTIAL), hunters L1 (H4-R2-L1-3) and L3 (H4-R2-L3-1).
- Class: test-gap / doc drift in a code comment. New in the correction range 144bc91..389a9fa (the round 1 C6 correction added the claim).
- Location: `tests/edge_cases/hostile.py:30-32` (comment above `NAME_ALPHABET`); related `tests/edge_cases/hostile.py:80-81` (`hostile_paths` docstring: "Other valid names are not generated (fixed examples in row E21)"); `tests/test_edge_cases_hostile.py:185-187` (`test_e21_fixed_names_outside_generated_alphabet`); contract row E21 (`OUT/inputs/H4-contract.md:87`).
- Expected:
  - The comment at hostile.py:30-32 says: "Other valid names (non-ASCII letters, '.', a space, '~', '+', '@') are not generated, so that `valid` stays a simple rule; fixed examples in row E21 cover them."
  - H4-R0-1 (OUT/inputs/H4-constraints.md): "give each rare character found one fixed-example test with the value the code gives now". The new rule at `tests/edge_cases/AGENTS.md:10`: "Name each input that is not generated ... and cover rare inputs with fixed examples in the contract row."
  - Round 1 C6 (OUT/inputs/H4-r1-accepted.md) found `a+b/x` and `a@b/x` (both `True`) among the rare inputs; its binding fixed list named only `café/x`, `한국/x`, `a.b/x`, `.git/x`, `a b/x`, `~/x`.
- Actual:
  - The parametrize list at tests/test_edge_cases_hostile.py:185 is `['café/x', '한국/x', 'a.b/x', '.git/x', 'a b/x', '~/x']`. No generated or fixed H4 test uses `+` or `@` in a path.
  - Row E21 names `+` and `@` as not generated, but its fixed list has no `+` or `@` path.
  - The product result is correct: `_path('a+b/x')` and `_path('a@b/x')` both return `True`.
- Reproduction (hunter probe, through the managed wrapper): `tools.h1.git_inputs._path('a+b/x'), _path('a@b/x')` -> `plus/at True True`; `git grep -n "'+'\|'@'\|a+b\|a@b" -- tests/test_edge_cases_hostile.py` shows no such path parameter.
- Input: REAL but rare (a path in an approval manifest that `_path` checks; no tracked path has `+` or `@` now).
- PRE-EXISTING: no (`tests/edge_cases/` is absent at 829634d; the claim is absent at 144bc91).
- Instances: hostile.py:30-32 comment; hostile.py:80-81 docstring (by reference); row E21.
- Note for judgment: the binding C6 instruction listed only six paths; one reading treats that six-path list as complete and the comment as a summary.

---

Proposed severity: MINOR. Lens(es) and tag: see table.

# Candidate H4-R2-C2: the E6 generated property does not check the diagnostic that the corrected row E6 requires for generated questions

- Source: hunter L1 (H4-R2-L1-1); the verifier noted the same as an observation.
- Class: test-gap on a contract row edited in round 1 (H4-R1-C7 edit of row E6).
- Location: `tests/test_edge_cases_text.py:207-212` (`single_cjk_insufficient(mode, character)` asserts `mode(character) == 'insufficient'`; `test_e6_single_cjk_character_is_insufficient` runs it through `run_property(text.single_cjk_and_particle(), single_cjk_insufficient, product_mode)`); `product_mode` at lines ~48-49 returns only `selection_mode`.
- Expected: contract row E6 (OUT/inputs/H4-contract.md:72) now says: "Generated questions and `가`: `selection_mode == 'insufficient'` with `'insufficient_single_character_cjk' in diagnostics`." AC6: each strategy has a test that checks its row. At round 1 head 144bc91 the row stated the diagnostic only for the fixed question `가` (`git show 144bc91:.scratch/pilot-roadmap/contracts/H4-contract.md`, row E6).
- Actual: the generated property checks only the mode. Only the fixed `가` test checks the diagnostic. An implementation that keeps `insufficient` but drops the diagnostic passes the generated test; the near-miss control (`no_cjk_guard_mode`) gives only a mode.
- Reproduction (hunter `OUT/work-L1/probe4.py`, through the managed wrapper, `uv run --locked python`; wrong implementation = `derive_scope` result with `diagnostics=()`):
  ```
  wrong impl: insufficient ()
  E6 generated property PASSED for an implementation without the row-E6 diagnostic
  exit=0
  ```
- The product is correct: exhaustive check of all 11,172 Hangul syllables and 20,992 code points U+4E00–U+9FFF: `E6 exhaustive: bad_mode 0 bad_diag 0 []`.
- Input: REAL (a one-character Hangul or CJK question); the defect is a test that does not check what its row states.
- PRE-EXISTING: no (file absent at 829634d; row wording new in 144bc91..389a9fa).
- Instances: E6 only (hunter checked E7, E9, E21: each checks the values it names).

---

Proposed severity: MINOR. Lens(es) and tag: see table.

# Candidate H4-R2-C3: the C1.6 strategy docstring does not state the exact generated class, and single kana questions that behave differently have no fixed example

- Source: hunter L1 (H4-R2-L1-2).
- Class: spec-intent / test-gap (same class as round 1 H4-R1-C6, different row).
- Decided-list overlap: H4-R1-C7 (OUT/inputs/H4-constraints.md line H4-R1-C7; OUT/inputs/H4-decided.md) decided: "Keep the C2.1 and C1.6 strategies as they are, and make contract rows E9 and E6 state which part of the catalog row is generated and which part is fixed examples; add no new strategies." The hunter's stated new evidence: C7 was about the particle part (generated vs fixed); this candidate is about the character class and a rare input (kana) whose product result differs and that no fixed example covers.
- Location: `tests/edge_cases/text.py:63-65` (`single_cjk_and_particle`, docstring "C1.6: one Hangul syllable or one CJK unified ideograph, as a complete question."; generates `st.integers(0xAC00, 0xD7A3)` or `st.integers(0x4E00, 0x9FFF)`); contract row E6 (OUT/inputs/H4-contract.md:72), which states "class: Hangul syllables U+AC00–U+D7A3 and CJK U+4E00–U+9FFF".
- Expected:
  - Catalog C1.6 (`.scratch/pilot-roadmap/harness/edge-case-catalog.md:20`): "One-character CJK term and a Korean particle after the term."
  - H4-R0-1: "Keep each strategy to the character class that its catalog row names and state that limit in the row; give each rare character found one fixed-example test with the value the code gives now, and where that value differs from what the row names, also record it as a known limit with a backlog line."
  - `tests/edge_cases/AGENTS.md:10` (new in the correction range): "State the exact generated class in the docstring, also when it is narrower than the catalog class. ... Name each input that is not generated, with its known limit or reason, and cover rare inputs with fixed examples in the contract row."
  - The hunter notes that row E1 of the same contract counts Hiragana and Katakana as CJK.
- Actual:
  - The docstring says "one CJK unified ideograph", but CJK Extension A (U+3400–) and Extension B are also unified ideographs and are not generated; kana is not generated. Neither the docstring nor row E6 names kana or Extensions A/B as not generated.
  - Eight one-character Hiragana questions give `browse` with the generic diagnostic, not `insufficient`; no fixed example or known limit covers them.
- Reproduction (hunter `OUT/work-L1/probe2.py`, `OUT/work-L1/probe3.py`, through the managed wrapper; columns: char, code point, name, selection_mode, logical_terms, diagnostics):
  ```
  'の' 0x306e HIRAGANA LETTER NO browse () ('catalog_context_empty', 'generic_question_without_literal_interests')
  'ア' 0x30a2 KATAKANA LETTER A insufficient () ('catalog_context_empty', 'insufficient_single_character_cjk')
  '㐀' 0x3400 CJK UNIFIED IDEOGRAPH-3400 insufficient () (...)
  hiragana {'insufficient': 78, 'browse': 8}
  hiragana browse: ['か', 'が', 'で', 'と', 'に', 'の', 'は', 'を']
  ```
- The hunter says the product result is probably intended (these are particles treated as function words); the claimed defect is the inexact class statement and the missing fixed example / known-limit record, not a wrong product result.
- Input: REAL (a user can type the question `の`).
- PRE-EXISTING: no (`tests/edge_cases/text.py` absent at 829634d).
- Instances: C1.6 only (hunter found no similar gap in C1.1, C1.3, C1.4, C1.5).
