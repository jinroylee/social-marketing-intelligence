# H1 round 4 — independent validator vote

Review target: `aca807d`; product files also match the current `ab6c2a6` HEAD (`git diff aca807d HEAD -- . ':!.scratch'` is empty). I read the ticket, approved contract, constraints, neutral handoff, merged candidates, voter brief, REVIEW.md, decided list, and my empty validator lesson file. I did not read other votes, hunter reports, or isolated paths.

The supplied check record exists, reports child exit 1, and its log SHA-256 matches its stored bytes. The handoff identifies the protected-change refusal as expected before human sign-off; my evidence does not contradict it, so I did not rerun the full suite. No database tests, inspected-source execution, real approval-store writes, or product edits were used.

Focused verification: `PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -q -p no:cacheprovider tests/test_h1_round3.py` completed with literal output `153 passed in 54.46s`.

## Reproduction method

I ran the production parser/comparator directly with `PYTHONDONTWRITEBYTECODE=1 uv run --locked python -`, using this helper and the concrete inputs below. This avoids modifying the repository or creating synthetic approval authority. The printed `exit` is the violation-derived outcome, not a separately launched CLI process.

```python
from tools.h1.syntax import syntax, differences
def probe(label, old, new, path='tests/a.test.mjs'):
    got = sorted(set(differences(syntax(old.encode(), path),
                                 syntax(new.encode(), path))))
    print(label, got, 'exit='+str(int(bool(got))))
js = "import test from 'node:test';\ntest('existing',()=>{});\n"
```

## C1 — REAL, MAJOR

Evidence: `tools/h1/parser.mjs:32–35` mistakes a statically string-valued title for an options expression. AC2 permits independent ordinary additions; N4's unknown-options refusal does not turn a template title into options. Appending each input to `js` produced this literal output:

```text
C1 template [(3, 'SUPPRESSION_ADDED')] exit=1
C1 identifier [(3, 'SUPPRESSION_ADDED')] exit=1
C1 concat [(3, 'SUPPRESSION_ADDED')] exit=1
C1 explicit_false [(3, 'SUPPRESSION_ADDED')] exit=1
C1 callback_reference [(3, 'SUPPRESSION_ADDED')] exit=1
C1 literal_control [] exit=0
C1 skip_control [(3, 'SUPPRESSION_ADDED')] exit=1
```

Inputs respectively: ``test(`extra ${1}`,()=>{});``, `for (const n of ['x','y']) test(n,()=>{});`, `test('extra'+'case',()=>{});`, ``test(`extra`,{skip:false},()=>{});``, `function f(){}; test(f);`, `test('extra',()=>{});`, `test('extra',{skip:true},()=>{});`. The template-title and explicit-false cases establish the defect without requiring arbitrary runtime title inference. `own_repro=true`.

CORRECTION INSTRUCTION: Reach exit 0 for supported ordinary title/callback overloads while still identifying the actual options argument. Commit `test_node_template_titles_do_not_become_options` first: baseline `js`, append the two template-title cases above, expect no violations; parameterize named/default/namespace imports and subtest contexts. Include actual unknown-options and `{skip:true}` controls expecting SUPPRESSION_ADDED. Limit the fix to recognized Node call signatures and option-position selection; retain position-zero options detection, and do not claim arbitrary unknown expressions are statically safe or expand unrelated mock API policy.

## C2 — REAL, MAJOR

Evidence: `tools/h1/js_names.mjs:65–67,101` and `tools/h1/parser.mjs:52`. AC2/Q04 allow an independent inner test when there is no suppression. For each import style, baseline was `HEADER` followed by `SUITE('s',()=>{CALL('a',()=>{});});`; candidate added `CALL('b',()=>{});` inside that callback. Literal output:

```text
C2 default [(2, 'TEST_CHANGE')] exit=1
C2 named_test [(2, 'TEST_CHANGE')] exit=1
C2 cjs_destructured [(2, 'TEST_CHANGE')] exit=1
C2 cjs_default [(2, 'TEST_CHANGE')] exit=1
C2 namespace_control [] exit=0
C2 named_control [] exit=0
```

Styles: default `test` / `test.describe` / `test`; named `{test}` with the same calls; CJS `{describe,it}` / `describe` / `it`; CJS `test=require('node:test')` / `test.describe` / `test`; namespace `nt` / `nt.describe` / `nt.test`; named `{describe,it}` / `describe` / `it`. CJS used `.cjs`, others `.mjs`. `own_repro=true`.

CORRECTION INSTRUCTION: Recognize the canonical describe/context suite identity for all explicitly supported import/destructuring forms. Commit `test_supported_node_suite_import_forms_allow_inner_additions` first, using the baseline/candidate above for default, named-test, CJS destructured/default/alias forms, and both describe/context; expect no violations. Retain the existing lookalike-suffix refusal and R96 suppression-associated-region tests: an inner addition under a suppression must still require SUPPRESSION_ADDED approval. Do not restore an unanchored textual suffix matcher.

## C3 — REAL, MAJOR

Evidence: `tools/h1/parser.mjs:72–74` consumes the same incomplete suite identity as C2. Closed-scope clause 5/R101 includes direct process exit at collection time. Using C2's baselines and appending `SUITE('z',()=>{process.exit(0);});` produced:

```text
C3 default [] exit=0
C3 named_test [] exit=0
C3 cjs_destructured [] exit=0
C3 cjs_default [] exit=0
C3 namespace_control [(3, 'TEST_CHANGE')] exit=1
C3 named_control [(3, 'TEST_CHANGE')] exit=1
```

These are ordinary recognized suite callbacks, not helper-call inference. `own_repro=true`.

CORRECTION INSTRUCTION: Treat callbacks of every supported canonical describe/context binding consistently as collection sites. Commit `test_supported_suite_callbacks_reject_collection_termination` first: C2 import-style matrix, append the callback above, expect TEST_CHANGE and exit 1; parameterize `process.reallyExit` and the already-supported destructured exit alias. Keep a normal test callback containing an ordinary function-body exit as the scope control. Share the suite-identity correction with C2, but preserve separate regression coverage for this missed-refusal behavior; add no new termination API or interprocedural inference.

## C4 — NOT REAL under the closed scope, MINOR claimed impact

Evidence: `tools/h1/syntax.py:150–170,238–240`. With baseline `import pytest\nCONFIG={"a":1}\ndef helper(): pass\ndef test_a(): assert True\n`, appending `try:\n    raise ValueError\nexcept ValueError as NAME:\n    pass\n` and its `except*` variant produced:

```text
C4 except pytest [] exit=0
C4 except* pytest [] exit=0
C4 except CONFIG [] exit=0
C4 except* CONFIG [] exit=0
C4 except helper [] exit=0
C4 except* helper [] exit=0
C4 loop_control [(1, 'TEST_CHANGE'), (5, 'TEST_CHANGE')] exit=1
```

The behavior is reproduced, but D5–D6 expressly close additive detection to the six clauses. Clause 3 lists assignment, update/delete, named-expression, loop/with, conditional-definition and related forms; it does not list exception-target binding. The paragraph after clause 6 explicitly bounds otherwise additive code. General AC2 rebinding language cannot silently reopen that negotiated list. This is an unlisted mechanism, not a failure of the listed loop/with/assignment forms. `own_repro=true`.

CORRECTION INSTRUCTION IF ACCEPTED AFTER AN EXPLICIT SCOPE CHANGE: Commit `test_except_target_rebinding_requires_approval` first, using the baseline and six cases above, expecting TEST_CHANGE only for a target whose lexical owner is a baseline/API binding. Preserve new unrelated local exception variables, ordinary ImportError fallbacks, and block-local JS catch parameters. Limit implementation to Python ExceptHandler.name, including except*, and its lexical ownership; amend the closed contract before treating this as required H1 work.

## C5 — REAL in a narrower reproduced instance, MINOR

Evidence: `tools/h1/syntax.py:243` uses a Unicode word boundary while `tools/h1/parser.mjs:130` uses JavaScript's different boundary. R64 requires an actual marker embedded after other comment text; it does not require ASCII punctuation before the marker. Baseline `def test_a(): pass\n`, candidate appends `x = 1  # 注type: ignore\n`. The Node comparison appended `const x = 1; // 注type: ignore` to `js`:

```text
C5 py 注type: ignore [] exit=0
C5 py type: ignore [(2, 'SUPPRESSION_ADDED')] exit=1
C5 mjs 注type: ignore [(3, 'SUPPRESSION_ADDED')] exit=1
C5 py pragma no cover [] exit=0
C5 py PRAGMA: NO COVER [] exit=0
C5 py pragma: NO COVER [] exit=0
C5 test[`skip`]('x',()=>{}); [] exit=0
C5 test['skip']('x',()=>{}); [(3, 'SUPPRESSION_ADDED')] exit=1
```

The embedded CJK-adjacent exact marker is enough for REAL under R64 and the REVIEW.md text-matching standard. I also independently reproduced the candidate's case/colon and no-substitution-template misses, but do not use them to require a broader coverage-spelling taxonomy or to resolve whether Acorn TemplateLiteral counts as a closed-scope literal computed member. Coverage.py is unavailable in the locked environment, so I did not independently verify its downstream exclusions. `own_repro=true`.

CORRECTION INSTRUCTION: Make R64's embedded exact markers consistent across languages, without Unicode normalization. Commit `test_suppression_marker_embedded_after_cjk_comment_text` first: new ordinary Python and Node statements with `注type: ignore` and `注pragma: no cover` comments, expect SUPPRESSION_ADDED; quoted fixture text and longer non-marker words remain controls. Preserve suppression association and unchanged-region behavior. Limit accepted correction to the proven embedded-marker boundary; broaden case/colon variants or TemplateLiteral resolution only if separately established by the contract/product decision.

## C6 — PRODUCT DECISION, MINOR if specific rules should subsume generic ones

Evidence: `tools/h1/syntax.py:306–319` emits the generic structural violation and `tools/h1/guard.py:60–61` filters each rule independently. Baseline `def test_case():\n    assert x == 1\n`; replacing `== 1` with `== 2` produced the first line. Applying the production `covered()` predicate to exact in-memory before/after digests, modes, base, path and rules produced the next two lines; no trust store was created or changed:

```text
C6 assertion [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')] exit=1
C6 exact ASSERTION_CHANGE-only scope: [(1, 'TEST_CHANGE')]
C6 both-rule scope: []
C6 R81 [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE'), (2, 'SUPPRESSION_ADDED')] exit=1
```

Reading A: R27's “respectively”, R60's “or more-specific assertion rule”, and R32's one-assertion exact approval intend the specific rule to subsume the generic rule. Reading B: AC2 protects both the executable unit and assertion; AC5/N1 explicitly scope approval to listed rules, so both grants are required. Q15/R81 require both named diagnostics once, but do not explicitly forbid an additional generic diagnostic, and REVIEW.md excludes extra diagnostics alone as a finding. The remaining approval-policy ambiguity needs intent, not a correctness vote based on assumed precedence. `own_repro=true`.

CORRECTION INSTRUCTION IF READING A IS ACCEPTED: Commit `test_specific_assertion_approval_clears_only_covered_structural_edit` first: isolated fixture with a single assertion edit and exact ASSERTION_CHANGE-only synthetic approval, expect exit 0; separately add a non-assertion executable edit, expect TEST_CHANGE, and assert R81's agreed diagnostic set. Parameterize raises removal and parametrization changes. Remove a generic violation only when its entire structural difference is accounted for by the approved specific change; do not authorize unrelated body edits or weaken exact-byte/mode/rule provenance. If reading B is chosen, retain behavior and document/test the required combined rule scope instead.

## C7 — REAL for nested lambda defaults, MINOR

Evidence: `tools/h1/syntax.py:175–179` revisits nested function/class headers but omits ast.Lambda headers. Closed-scope clause 5 explicitly includes defaults and forbids timing-based exemptions; `docs/development.md:241–243` explicitly includes listed sites nested in functions. Baseline `import sys\ndef test_a():pass\n`; appended inputs and literal results:

```text
C7 'def f():\n    g=lambda x=sys.exit():1\n' [] exit=0
C7 '@sys.exit\ndef f():pass\n' [] exit=0
C7 'class K(metaclass=sys.exit):pass\n' [] exit=0
C7 'def f():\n    def inner(x=sys.exit()):pass\n' [(4, 'TEST_CHANGE')] exit=1
C7 'g=lambda x=sys.exit():1\n' [(3, 'TEST_CHANGE')] exit=1
```

The first input is an explicit direct sys.exit call in a listed default site, even though it is nested in a function. It establishes REAL without extending detection to implicit calls. I reproduced the bare-decorator/metaclass misses too, but do not rely on them: inferring those implicit invocations is distinct from the proven missed ast.Call site. `own_repro=true`.

CORRECTION INSTRUCTION: Inspect nested lambda default expressions under the same conservative direct-call policy as nested def defaults. Commit `test_nested_lambda_default_termination_requires_approval` first: baseline/input above, expect TEST_CHANGE at line 4; include keyword-only lambda defaults and listed termination aliases, plus a lambda body `lambda: sys.exit()` as an ordinary-body control. Keep the direct nested-def and module-lambda controls passing. Limit correction to enumerated default/header sites; do not add helper-call analysis or assume this vote accepts implicit decorator/metaclass dispatch.

## C8 — REAL, MINOR

Evidence: independent `git grep -n -e '--maxfail' -- implementation-roadmap/gap-analysis.md implementation-roadmap/source/gap-analysis.md.tmpl tools/check.py` finds both roadmap sources stating present shared-check behavior inconsistent with AC10 and the executable command. A follow-up Python probe read only these three tracked paths, enumerated lines containing `runs pytest with ` followed by the backticked `--maxfail=1`, and printed the following compact literal output (the final line prints the stripped executable line):

```text
implementation-roadmap/gap-analysis.md:29: current claim --maxfail=1
implementation-roadmap/gap-analysis.md:48: current claim --maxfail=1
implementation-roadmap/source/gap-analysis.md.tmpl:29: current claim --maxfail=1
implementation-roadmap/source/gap-analysis.md.tmpl:48: current claim --maxfail=1
tools/check.py:96: '--maxfail=0', '--continue-on-collection-errors'], cwd=root))
```

Historical framing of the inherited results does not qualify the first present-tense sentence or the table's current-evidence claim. `own_repro=true`.

CORRECTION INSTRUCTION: Accurately state the current full-check options in both the template and rendered roadmap, while retaining the inherited first-failure run as dated historical evidence. Commit `test_roadmap_current_check_description_matches_full_run` first: compare current-behavior prose in those two sources with the shared check's no-early-stop policy, expect no present-tense `runs pytest with --maxfail=1` claim; allow explicitly historical mentions. Limit edits to the two current-behavior statements and regeneration needed to keep template/output aligned; do not rewrite S01 history, counts, or implementation scope.

## Vote totals

REAL: 6 (C1, C2, C3, C5, C7, C8). NOT REAL: 1 (C4, closed-scope exclusion). PRODUCT DECISION: 1 (C6, specific/generic approval precedence). All eight candidates were independently reproduced; acceptance of C5 and C7 is explicitly limited to the proven in-scope instances above.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
