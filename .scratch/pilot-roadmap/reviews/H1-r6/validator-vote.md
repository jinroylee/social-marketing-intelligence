# H1 round 6 — independent Validator vote

Review head: `06156b1`; correction range: `7c72e7b..06156b1`; cumulative baseline: `4403f6c`. Current HEAD was `1089f7bfb13c069889d15d018c25f454c25606c9`; `git diff --exit-code 06156b1 HEAD -- . ':!.scratch'` returned 0. The inspected product sources therefore match the requested review head.

Read the spec, approved contract, constraints, neutral handoff, merged candidates, voter brief, REVIEW.md, decided list and the empty Validator lesson file. No other votes, hunt files or isolated-role paths were opened. All reproductions below are mine, using temporary synthetic repositories or controlled local children; no database tests, provider calls or real trust-store writes occurred. Only this report was added to the repository.

| Candidate | Vote | Severity | Own reproduction |
| --- | --- | --- | --- |
| C1 | REAL | MAJOR | yes |
| C2 | REAL | MINOR | yes |
| C3 | REAL | MINOR | yes |
| C4 | REAL | MINOR | yes |
| C5 | NOT REAL | MINOR, proposed severity only | yes |
| C6 | PRODUCT DECISION | MINOR if required | yes |

The check record exists and agrees with the evidence: its log SHA-256 matches, its `check_py_sha256` matches the reviewed checker, and its log contains exactly 22 PROTECTED_CHANGE, four TEST_CHANGE and four ASSERTION_CHANGE diagnostics. Exit 1 is the documented pending-sign-off guard refusal, not a test-stage result. I did not rerun the full suite. Focused verification, `env -u PYTEST_ADDOPTS PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_h1_round6.py`, returned **139 passed in 92.27s**. Those passing tests do not cover the independently reproduced misses below.

## Reproduction convention

The guard probes used the following isolated-repository procedure, with `run` inputs shown under each candidate. This invokes the actual reviewed inspector; it does not copy its name resolver or infer its answer from existing tests.

```python
from pathlib import Path
import subprocess, tempfile
from tools.h1.guard import inspect
def git(p, *args):
    return subprocess.run(['git', '-C', str(p), *args], check=True,
                          capture_output=True).stdout.decode().strip()
def run(label, before, after, path='tests/a.mjs', new=False):
    with tempfile.TemporaryDirectory(prefix='h1-validator-') as d:
        p = Path(d)
        git(p, 'init', '-q')
        git(p, 'config', 'user.email', 'validator@example.invalid')
        git(p, 'config', 'user.name', 'Validator probe')
        f = p / path
        f.parent.mkdir(parents=True)
        (p/'README.md').write_text('base\n') if new else f.write_text(before)
        git(p, 'add', '-A')
        git(p, 'commit', '-qm', 'base')
        base = git(p, 'rev-parse', 'HEAD')
        f.write_text(after)
        r = inspect(p, base)
        print(label, 'exit='+str(r.exit_code), [(v.rule, v.line) for v in r.violations])
```

## C1 — REAL, MAJOR

**Evidence (own_repro=true).** `tools/h1/js_names.mjs:85,97` and its member resolver preserve an extra `default` component for the process API; `tools/h1/parser.mjs:121` consequently misses the listed termination target. Closed-scope clauses 1 and 5 require static imported aliases, literal members and destructured aliases of the already-enumerated process exits. These ESM imports are direct spellings of that existing API, with no new reflective or process mechanism.

Using `base = "import test from 'node:test';\ntest('baseline',()=>{throw new Error('must fail');});\n"`, append each indicated statement to that committed file. Literal results from my probes:

```text
C1 control exit=1 [('TEST_CHANGE', 3)]
C1 named exit=0 []
C1 namespace exit=0 []
C1 namespace-destructure exit=0 []
C1 reallyExit exit=0 []
C1 destructured-exit exit=0 []
C1 literal-exit exit=0 []
C1 template-exit exit=0 []
C1 process-bare-module exit=0 []
C1 suite-callback exit=0 []
```

Control: `import p from 'node:process';p.exit(0);`. Named: `import {default as p} from 'node:process';p.exit(0);`. Namespace: `import * as p from 'node:process';p.default.exit(0);`. The other probes used `const {default:P}=p;P.exit(0)`, `p.reallyExit(0)`, `const {exit}=p;exit(0)`, `p['exit'](0)`, the zero-substitution template member, module name `'process'`, and an added describe callback respectively. Each inherited the corresponding ESM default binding.

Independent `node --test` execution of the failing baseline returned exit 1 with `ℹ pass 0` / `ℹ fail 1`; appending the named-default exit returned exit 0 with `ℹ pass 1` / `ℹ fail 0`, reporting the file rather than running its failing test body. A runtime identity probe returned `{"namedDefaultIsProcess":true,"namespaceDefaultIsProcess":true,"cjsDefault":"undefined"}`. Thus the ESM bypass is reachable; the candidate's CommonJS `{default:p}=require('node:process')` example is **not** a functioning native process alias and is not evidence supporting this vote.

**CORRECTION INSTRUCTION, if accepted.** Reach canonical process identity through valid ESM named-default and namespace-default forms, including supported static aliases, literal members and destructured exit/reallyExit bindings. Commit `test_process_es_default_aliases_refuse_collection_termination` first: parameterize those ESM forms for `node:process` and `process`, existing and new files, and module/added-suite collection sites; expect exit 1 and TEST_CHANGE at each added termination site. Preserve a canonical-import refusal and an ordinary function-body termination control that remains outside the listed collection sites. Limit the fix to the existing process API and resolution forms; do not invent a CommonJS default export, infer unknown exports/member chains, or add signal/helper-effect analysis.

## C2 — REAL, MINOR

**Evidence (own_repro=true).** `docs/development.md:235,237,242` presents the closed Node definition/suppression vocabulary without `suite` or the now-supported explicit default-export spellings. AC12/N7 require an accurate structural detection policy; N4/R110 and G1–G2 now put the named `suite` export in that boundary. This is the omitted alias in an explicitly enumerated boundary, rather than a request for verbatim prose or every conceivable example. The owner summaries in `tools/AGENTS.md` and `tools/h1/AGENTS.md:7` supply no missing export mapping.

I read the closed-scope documentation section and independently ran the actual guard on newly added files. Literal results:

```text
C2 exact policy list: | Node suppression | test/it/describe/context skip/todo/only calls/options and context skip/todo/runOnly, including literal computed members and destructured subtest callbacks |
C2 suite export named in closed policy: False
C2 default export named in closed policy: False
C2 import {suite as S} from 'node:test';S.skip('g',()=>{}); exit=1 [('SUPPRESSION_ADDED', 1)]
C2 import test from 'node:test';test.suite('s',{skip:true},()=>{}); exit=1 [('SUPPRESSION_ADDED', 1)]
C2 import {default as T} from 'node:test';T.skip('g',()=>{}); exit=1 [('SUPPRESSION_ADDED', 1)]
```

The first two booleans were obtained by extracting `### Closed additive detection scope` through `### Human approval channel`, then checking `suite` and explicit default-export wording in that section. The guard inputs are the complete source strings printed above, with `new=True` in the common probe.

**CORRECTION INSTRUCTION, if accepted.** Document `suite` as the finite describe-equivalent export, the supported explicit default-export identities, and their existing import/member/destructuring/alias bounds in the development policy and relevant owner summary. Commit `test_closed_node_policy_documents_suite_and_default_identity` first: its input is the scoped development policy plus owner documentation; expect those semantic mappings and the continuing hook/mock exclusion to be stated. Test the required concepts or bounded documentation facts, not whole-paragraph equality. Limit the change to documenting implemented/approved recognition; retain G4's unknown-export and arbitrary-chain exclusions and do not change recognition behavior to match the stale list.

## C3 — REAL, MINOR

**Evidence (own_repro=true).** `tools/h1/js_names.mjs:96–97` reads only `s.imported?.name`; Acorn represents a string-named export as a Literal with `.value`. At `:84`, missing member information becomes plain `test`. N3/N4 and closed-scope clauses 1–2 include direct named imports of the finite recognized exports; N4 also explicitly excludes hooks from test-definition overload classification. These accepted parser inputs require no dynamic resolution. Node independently returned `{"stringImportDescribeMatches":true,"hookKind":"function"}` for `import {'describe' as D,describe,'before' as B} from 'node:test'`.

For each kind, a new file contained `import {KIND, SPECIFIER as D} from 'node:test';\nKIND('d',()=>{});\nD('d',()=>{});\n`, with SPECIFIER either KIND or its string-literal spelling. Hook probes used `import {SPECIFIER as B} from 'node:test';\nB(()=>{},{skip:true});\n`. Literal output:

```text
C3 duplicate describe quoted=False exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C3 duplicate describe quoted=True exit=0 []
C3 duplicate suite quoted=False exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C3 duplicate suite quoted=True exit=0 []
C3 duplicate context quoted=False exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C3 duplicate context quoted=True exit=0 []
C3 nondefinition before quoted=False exit=0 []
C3 nondefinition before quoted=True exit=1 [('SUPPRESSION_ADDED', 2)]
C3 nondefinition after quoted=False exit=0 []
C3 nondefinition after quoted=True exit=1 [('SUPPRESSION_ADDED', 2)]
C3 nondefinition mock quoted=False exit=0 []
C3 nondefinition mock quoted=True exit=1 [('SUPPRESSION_ADDED', 2)]
C3 additive quoted=False exit=0 []
C3 additive quoted=True exit=1 [('TEST_CHANGE', 2)]
```

The additive control committed `import test, {SPECIFIER as D} from 'node:test';\nD('g',()=>{\nconst x=1;\n});\n`, then inserted `test('new',()=>{});` after the constant. Both missed duplicate detection and refusal of an ordinary suite addition follow from the same wrong identity. Even an interpretation excluding new string-import evasion coverage would not justify assigning a known hook the test-overload policy.

**CORRECTION INSTRUCTION, if accepted.** Preserve the actual imported export token for supported Identifier and string-Literal ImportSpecifier nodes, then apply only the existing finite export mapping. Commit `test_string_named_node_imports_preserve_export_identity` first: mixed identifier/string imports of describe/suite/context with duplicate static titles must exit 1 with TEST_CHANGE on lines 2 and 3; an ordinary independent nested test inside the corresponding existing suite must exit 0; string-named before/after hook controls must match identifier imports and emit no definition-options suppression. Include default/test/it controls without changing their existing categories. Limit this to parser-supported static specifiers and existing API tables; no export discovery, source execution, Unicode normalization or broad namespace classifier.

## C4 — REAL, MINOR

**Evidence (own_repro=true).** `tools/h1/events.py:24,32` and `tools/h1/recording.py:222,229` replacement-decode each read independently on text-only stdout. AC11/N6 preserve the sanitized stream and allow replacement for invalid text; this child emits a valid complete UTF-8 character, whose only unusual feature is a pipe-read boundary. Storage/hash integrity is intact, so this vote is limited to observable text display.

I redirected stdout to `io.StringIO()` and ran a real child with `os.write(1,b'ok \xed');time.sleep(.5);os.write(1,b'\x95\x9c\n')`. I exercised Runner directly and the recorder with an isolated committed synthetic `tools/check.py`, an injected Python launch, all seven framed stages, and valid Node/Python summaries. Literal output:

```text
C4 Runner: 0 'ok ���\n' offset=7
C4 frames: ['{"offset": 0, "kind": "start", "stage": "guard"}', '{"offset": 7, "kind": "end", "stage": "guard", "exit_code": 0}', '{"offset": 7, "kind": "finish", "exit_code": 0}']
C4 recorder: 0 RECORDED valid=True 'ok ���\n# tests 1\n# pass 1\n# fail 0\n# cancelled 0\n1 passed in 0.01s\n'
C4 log: b'ok \xed\x95\x9c\n# tests 1\n# pass 1\n# fail 0\n# cancelled 0\n1 passed in 0.01s\n' hash_exact=True stages={'node': 'completed', 'python': 'completed'}
```

The recorder reproduction is valid synthetic evidence, not a RECORD_INVALID run with missing stage frames. It demonstrates display corruption even when record validity, exact stored bytes, hash and stage counts all succeed. The normal binary stdout path is unaffected.

**CORRECTION INSTRUCTION, if accepted.** Decode a text-only output stream across read boundaries so valid UTF-8 displays unchanged, while genuinely malformed or incomplete final bytes retain replacement behavior. Commit `test_text_stdout_preserves_split_utf8_in_runner_and_recorder` first: use a controlled child/pipe split after the first byte of `한`, text-only stdout, and valid recorder frames/summaries; expect `ok 한\n`, recorder status RECORDED/valid true, exact raw log bytes/hash, and Runner byte offset 7. Include malformed bytes and an incomplete final sequence, plus the existing short-output-before-child-exit control. Limit the change to display decoding in both paths; preserve read1 streaming, immediate raw-log persistence, frame byte offsets and binary-output behavior, and finish pending text at stream end.

## C5 — NOT REAL, MINOR proposed

**Evidence (own_repro=true).** The spelling asymmetry is real at `tools/h1/parser.mjs:93`, but the candidate has not shown a mutation of a recognized test API. A module's imported `suite` binding is not `globalThis.suite`. G1 adds the known **node:test export**, G2/N4/R110 require describe-equivalent behavior through the stated recognized import/alias forms, and G4 prohibits inferring arbitrary namespace membership. No cited requirement registers an otherwise absent `globalThis.suite` as that export. The existing globalThis.describe refusal does not itself create such an interface obligation.

Starting from `import {suite} from 'node:test';\nsuite('s',()=>{});\n`, append the statement printed in each probe label. Literal output:

```text
C5 globalThis.describe=()=>{}; exit=1 [('TEST_CHANGE', 3)]
C5 globalThis.suite=()=>{}; exit=0 []
C5 suite.skip=()=>{}; exit=1 [('TEST_CHANGE', 3)]
C5 Object.assign(suite,{skip:()=>{}}); exit=1 [('TEST_CHANGE', 3)]
```

The independent Node namespace probe returned `{"testEqualsIt":true,"describeEqualsSuite":true,"contextExport":"undefined","globalSuite":"undefined","globalDescribe":"undefined"}`. Thus the required imported suite mutation controls are already refused, while the reported write creates an unrelated global property. This is not a demonstrated covered integrity bypass. Severity above retains the candidate's proposed classification; this NOT REAL vote accepts no defect.

**CORRECTION INSTRUCTION, only if accepted after an explicit scope decision.** If the owner deliberately registers bare `globalThis.suite` as a conservative protected spelling, make that narrow write receive the same policy as globalThis.describe. Commit `test_global_suite_write_matches_global_describe_policy` first: input is the baseline above plus `globalThis.suite=()=>{};`; expect exit 1/TEST_CHANGE at line 3, matching the describe control, while unrelated `globalThis.suiteCount` remains clean and existing imported-suite mutation tests stay refused. Limit any approved change to that explicit global spelling and existing listed mutation operations; do not infer that every global property is an imported API. No correction is required by this vote under the present closed scope.

## C6 — PRODUCT DECISION, MINOR if required

**Evidence (own_repro=true).** `tools/h1/parser.mjs:50` includes the resolved definition API in the static-title key; `tools/h1/js_names.mjs:16–17,98–108` explicitly merges suite/describe, retaining test/it/context identities. I committed an import of the two names and `FIRST('a',()=>{});`, then appended `SECOND('a',()=>{});`. Literal output:

```text
C6 test + test exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C6 test + it exit=0 []
C6 it + test exit=0 []
C6 describe + describe exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C6 describe + suite exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C6 describe + context exit=0 []
C6 context + describe exit=0 []
```

Node confirms test===it and describe===suite; this environment has no actual node:test context export. The context arm therefore demonstrates the guard's contract-defined vocabulary, not a verified native runtime alias.

Two readings need the owner rather than a correctness guess. **A:** AC2/N3's “duplicate static test definitions/names” makes recognized synonymous APIs share a duplicate-title namespace, so at least test/it must collide. **B:** existing definition-API identity is part of the duplicate key; G1 explicitly adds only suite-to-describe canonicalization and preserves existing resolution, so no extra cross-API normalization is required. R110 decisively settles suite/describe but does not specify test/it or describe/context collision keys. The observed asymmetry alone does not decide which policy was intended. This is a product-scope question; it is not permission to expand the closed alias set.

**CORRECTION INSTRUCTION, if the owner accepts reading A.** First record exactly which API pairs share a static-title identity; do not infer the answer for all recognized definitions. Then commit `test_duplicate_titles_share_owner_approved_alias_identity` before changing code: parameterize the expressly accepted pairs in both orders with one committed title and one added identical title; expect exit 1 and TEST_CHANGE on both definition lines. Include distinct-title and distinct-enclosing-region controls that remain clean, and retain suite/describe's existing duplicate refusal. Limit the change to the approved duplicate-key equivalence classes and existing supported spelling/lexical rules; do not merge test and suite categories wholesale, discover extra exports, or change suppression/overload/region behavior. Under reading B, retain current behavior and make the scope documentation explicit instead.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```
