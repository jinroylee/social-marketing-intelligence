# H4 round 2, lens L1 (spec intent): findings

Review head 389a9fa (worktree HEAD cecdeaf). Correction range 144bc91..389a9fa first, then the full range 829634d..389a9fa.
Probe scripts and logs are in `work-L1/`. A copy of the tree made with `git archive 389a9fa` is in `work-L1/copy/`; it is outside the worktree.
After all runs, `git status --porcelain` in the worktree was empty. No `.hypothesis/` directory appeared in the worktree or in the copy.

## H4-R2-L1-1: the E6 generated property does not check the diagnostic that the corrected row E6 requires

- Class: test-gap (C1.6, a contract row edited in round 1). Severity: MINOR.
- Location: `tests/test_edge_cases_text.py:207-212` (`single_cjk_insufficient` gets only `selection_mode` from `product_mode`, lines 48-49).
- Expected: contract row E6 was edited in round 1 (H4-R1-C7). It now says: "Generated questions and `가`: `selection_mode == 'insufficient'` with `'insufficient_single_character_cjk' in diagnostics`." AC6 says each strategy has a test that checks its row.
- Actual: the generated property checks only `mode(character) == 'insufficient'`. Only the fixed `가` test (`test_e6_fixed_single_character_and_particle`) checks the diagnostic. If an implementation keeps `insufficient` but loses the diagnostic, the generated test still passes. The near-miss control (`no_cjk_guard_mode`) gives only a mode, so it cannot show this case either.
- Reproduction (`work-L1/probe4.py`, through the managed wrapper, `uv run --locked python`). The wrong implementation is `derive_scope` with `diagnostics=()`:
  ```
  wrong impl: insufficient ()
  E6 generated property PASSED for an implementation without the row-E6 diagnostic
  exit=0
  ```
- The product itself is correct. I checked all 11,172 Hangul syllables and all 20,992 code points of U+4E00-U+9FFF (`work-L1/probe1.py`): `E6 exhaustive: bad_mode 0 bad_diag 0 []`. So this is only a test gap.
- Input: REAL (a one-character Hangul or CJK question). Present at base 829634d: no. The file is new in H4. The gap is new in the correction range: before round 1, row E6 did not state the diagnostic for generated questions.
- Instances: only E6. The other rows edited in round 1 (E7, E9, E21) check each value that they name.

## H4-R2-L1-2: the C1.6 strategy is narrower than its catalog class, its docstring does not say so, and a rare input that behaves differently has no fixed example

- Class: spec-intent / test-gap, the same class as the accepted H4-R1-C6. Severity: MINOR.
- New evidence: H4-R1-C6 covered only `EMOJI` (C1.7) and `NAME_ALPHABET` (C3.4). H4-R1-C7 kept the C1.6 strategy as it is, but that decision was about the particle part (generated part or fixed part), not about the character class. This instance is a different row with a different rare input.
- Location: `tests/edge_cases/text.py:63-65` (`single_cjk_and_particle`). Contract row E6.
- Expected:
  - H4-R0-1: "Keep each strategy to the character class that its catalog row names and state that limit in the row; give each rare character found one fixed-example test with the value the code gives now."
  - The new rule in `tests/edge_cases/AGENTS.md:10` (correction range): "State the exact generated class in the docstring, also when it is narrower than the catalog class. ... Name each input that is not generated ... and cover rare inputs with fixed examples."
  - Catalog C1.6 is "One-character CJK term". Row E1 of the same contract counts Hiragana and Katakana as CJK.
- Actual:
  - The strategy generates only U+AC00-U+D7A3 and U+4E00-U+9FFF.
  - Its docstring says "one Hangul syllable or one CJK unified ideograph". Extension A and Extension B are also CJK unified ideographs, but they are not generated. Kana is not generated, and the docstring and row E6 do not name kana as not generated.
  - Eight single Hiragana questions give `browse` and the generic diagnostic, not `insufficient`. No fixed example covers this.
- Reproduction (`work-L1/probe2.py`, `work-L1/probe3.py`, through the managed wrapper):
  ```
  'の' 0x306e HIRAGANA LETTER NO browse () ('catalog_context_empty', 'generic_question_without_literal_interests')
  'ア' 0x30a2 KATAKANA LETTER A insufficient () ('catalog_context_empty', 'insufficient_single_character_cjk')
  '㐀' 0x3400 CJK UNIFIED IDEOGRAPH-3400 insufficient () (...)
  hiragana {'insufficient': 78, 'browse': 8}
  hiragana browse: ['か', 'が', 'で', 'と', 'に', 'の', 'は', 'を']
  ```
- The product result is probably intended, because these are particles that the product treats as function words. The defect is the class statement that is not exact, and the missing fixed example. It is not a wrong product result.
- Input: REAL (a user can type the question `の`). Present at base: no (new in H4).
- Instances: only C1.6. I did not find a similar gap in C1.1 (its class is stated exactly in E1), C1.3, C1.4 or C1.5.

## H4-R2-L1-3: the C3.4 comment says that row E21 covers `+` and `@` with fixed examples, but no fixed example has them

- Class: test-gap / doc drift in a code comment (correction range). Severity: MINOR (low confidence, see below).
- Location: `tests/edge_cases/hostile.py:30-32`. Contract row E21. `tests/test_edge_cases_hostile.py:185-187`.
- Expected: the comment says: "Other valid names (non-ASCII letters, '.', a space, '~', '+', '@') are not generated ...; fixed examples in row E21 cover them." H4-R0-1 says each rare character found gets one fixed example. The round 1 Validator found `a+b/x` and `a@b/x` (both `True`).
- Actual: `test_e21_fixed_names_outside_generated_alphabet` has `café/x`, `한국/x`, `a.b/x`, `.git/x`, `a b/x` and `~/x`. It does not have `+` or `@`. Row E21 names `+` and `@` as not generated, but it gives no fixed example for them.
- Reproduction (`work-L1/probe1.py`): `plus/at True True`. There is no test parameter with `+` or `@` (see the parametrize list at `tests/test_edge_cases_hostile.py:185`).
- Low confidence: the binding C6 instruction listed only the six paths. So a voter can read the six-path list as complete and read the comment as a summary only.
- Input: REAL but rare (an approval-file path that `_path` checks). No tracked path has `+` or `@`. Present at base: no.
- Instances: only this comment. The C1.7 comment in `tests/edge_cases/text.py:18-20` is correct: 🌸, ❤️, 🇰🇷, 👍🏽 and 👨‍👩‍👧 cover each kind that it names.

## Probes with no finding

- (a) Corrected docs, reproduction step: I followed it end to end in `work-L1/copy`. I used a probe property `tests/test_zz_probe.py` that runs through `run_property(composition.explicit_with_derivable(), ...)`.
  - The examples of a node-ID run and of a `tests -k` full-collection run differ at positions 42 (`'ActorContext'` / `'-n'`) and 82 (`'Criterion'` / `'.lock'`).
  - Repeat runs of the same mode gave the same examples.
  - A full-collection failure on `'-n'` printed `@reproduce_failure('6.170.15', b'AIItbg==')`.
  - The node-ID run without the blob passed. With the blob on `property_test` it failed with `AssertionError: -n` after 1 call.
  - Conclusion: the docs statements are accurate.
- The documented command `uv run --locked pytest <node_id>` works for H4 nodes (2 passed). These tests import `tools.*`, and the command still works.
- (b) The new fixed examples (E7 emoji, E21 names) assert the values that the code gives, and each one is in the row that it names. Extra emoji (🦄, 🙏🏽, 🫠, ☺️, ©, ®️) give `browse ()`. This is consistent with the E7 claim.
- (c) E29 at base and at head: `git grep -n -i "hypothesis\|property-based\|property based\|generated input\|metamorphic" <rev> -- docs '*AGENTS.md'`.
  - Base: no hit.
  - Head: hits only at `docs/development.md` lines 179-220 (the section is 179-221) and `tests/edge_cases/AGENTS.md` lines 3, 5 and 13. This agrees with the one-time claim.
  - `e29_violations` reads only the section heading and the file. Thus a later mention cannot fail it, and it still reports a missing section or a missing file.
  - No other H4 test scans the repository for mentions.
- (d) AC7, E7, E9 (the fixed values include U+2028, verified as bytes `e2 80 a8`) and E21 agree with the tests. The exception is E6 (L1-1).
- (e) The 186 non-database H4 tests passed through the wrapper. There was no `.hypothesis/` directory in the worktree or the copy, and `git status` was empty. The full-suite log has 4991 passed.

## Note (not a finding)

- AC3 and E36 require that a `tools/check_record.py` run collects and passes the H4 tests. The H4-r1-fix record has `stages.python: not_run`, and all its python counts are `null`. The reason is that the guard stops on the two expected PROTECTED_CHANGE diagnostics. So this part of AC3 and E36 is not shown yet. It can be shown only after the owner's sign-off. Until then, the separate full serial run (`H4-full-suite.log`) is the evidence.
