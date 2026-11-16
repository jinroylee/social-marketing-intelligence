# H1 round 5 — independent validator vote

Review head: `7c72e7b`; regression reference: `aca807d`; ticket baseline: `4403f6c`. Current HEAD was `b3306f4e5492be670ed753c37438b1898eb9201e`; its product diff from the review head is empty. I read only the permitted inputs and product sources, independently reproduced C1–C4, and did not consult other votes or hunter files. No product files or real approval trust stores were changed.

Result: **4 REAL candidates: 1 MAJOR, 3 MINOR; 0 NOT REAL; 0 whole-candidate PRODUCT DECISION.** C1 is accepted here for its default-import spellings; its separate `suite` extension needs a product decision as explained below.

The supplied `58abf7e77ee9.json` record returns 1 at the expected protected-change gate. Its log hash and review-head `tools/check.py` hash match, and its recorded SHA has no product diff to the review head. Its log contains the documented 22 PROTECTED_CHANGE and eight existing repository-check diagnostics. There is no conflicting evidence requiring a full-suite rerun. Focused verification was `.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_h1_round4.py -k 'test_node_template_titles_do_not_become_options or test_C1_mock_apis_are_not_test_definition_overloads'`: **68 passed, 180 deselected in 14.19s**. No database tests were needed.

## Reproduction setup

The C1/C2 evidence below uses this shared preamble under `.venv/bin/python -B -`; append the listed calls. Every invocation creates and removes an isolated synthetic Git fixture, grants no approvals, and invokes the real guard/parser. `Repo` is the tracked helper in `tests/h1_support.py`.

```python
from pathlib import Path
import sys, tempfile
sys.path.insert(0, str(Path.cwd() / 'tests'))
from h1_support import Repo
from tools.h1.guard import inspect
def probe(label, source, *, before=None, new_file=True):
    with tempfile.TemporaryDirectory(prefix='h1-validator-') as folder:
        files = {'tests/a.mjs': before} if before is not None else None
        repo = Repo(Path(folder) / 'repo', files)
        repo.write('tests/new.mjs' if new_file else 'tests/a.mjs', source)
        result = inspect(repo.path, repo.base)
        print(label, result.exit_code,
              [(v.path, v.line, v.rule) for v in result.violations])
```

## C1 — REAL, MAJOR; own_repro=true

**Location:** `tools/h1/js_names.mjs:89–102`, consumed by `tools/h1/parser.mjs:123–135`. **Expected:** AC2/N3 require duplicate static names to be refused; AC3/N4 and R108–R109 require recognized default/namespace test APIs to retain suppression checks. `import {default as T}` and `nt.default` denote the already-supported default test API, rather than a new detection mechanism. **Actual:** the exact definition classifier rejects the resolved `default` identity before suppression and test-name registration.

Independent probe calls and literal output:

```python
probe('C1 named-default', "import {default as T} from 'node:test';\nT('a',{skip:true},()=>{});\n")
probe('C1 namespace-default', "import * as nt from 'node:test';\nnt.default.skip('a',()=>{});\n")
probe('C1 default-duplicates', "import {default as T} from 'node:test';\nT('d',()=>{});\nT('d',()=>{});\n")
probe('C1 control', "import test from 'node:test';\ntest('a',{skip:true},()=>{});\n")
```
```text
C1 named-default 0 []
C1 namespace-default 0 []
C1 default-duplicates 0 []
C1 control 1 [('tests/new.mjs', 2, 'SUPPRESSION_ADDED')]
```

I also ran the old parser/helper loaded from Git objects into a temporary directory: the named-default and namespace-default suppression cases each produced `suppression_lines=[1] registered_test_lines=[1]` at `aca807d`, versus empty lists at the review head. Additional independent fixture probes reproduced the missing suppression/duplicate checks for named `suite`, `test.suite`, `nt.suite` and CommonJS destructured `suite`; named `describe` controls still refused them.

**Scope qualification / PRODUCT DECISION on the `suite` subclaim:** the closed scope explicitly enumerates `test/it/describe/context`, not the exported name `suite`. Reading A treats `suite` as another spelling of the existing describe API and preserves the old refusal; reading B treats the four-name list as the complete export vocabulary and permits dropping it. The observed regression alone does not settle that intent, particularly because narrowing the former catch-all to exclude mock APIs was required. The default-spelling reproductions independently establish the REAL vote; this vote does not authorize adding `suite` to the finite API set.

**CORRECTION INSTRUCTION:** restore one canonical recognized identity for the default test API across default-import, named-default-import, namespace `.default`, supported destructuring and simple aliases, so all existing suppression, duplicate-name, callback-context and suite consumers see it. Commit `test_named_and_namespace_default_test_identity_preserves_integrity` first: parameterize `import {default as T}` and `import * as nt`/`nt.default`; inputs add `.skip`, true/unknown options, or two literal-title `d` tests to a clean fixture; expect exit 1 with SUPPRESSION_ADDED for suppressions and TEST_CHANGE at both duplicate lines. Include nested `.describe`/`.it` cases and ordinary distinct-title/`{skip:false}` controls, which must remain clean. Limit changes to recognized identity normalization, its consumers and regression coverage; retain R108/R109 overload limits, lexical alias bounds, independent checks and mock controls. Do not restore the former arbitrary-node:test-member predicate, expand the API vocabulary to `suite` without a product decision, or change approval semantics.

## C2 — REAL, MINOR; own_repro=true

**Location:** `tools/h1/parser.mjs:125`, with `region()` at lines 45–47. **Expected:** AC2/N3 require duplicate static test names, including in new files, to be refused. An identical zero-substitution template has a static name without evaluating an expression. **Actual:** known-title classification permits the call, but test registration still only accepts string Literal nodes. This is rare input with a real explicit contract mismatch; the claim does not require Node to replace the earlier test at runtime.

Independent probe calls and literal output:

```python
h = "import test from 'node:test';\n"; b = h + "test('k',()=>{});\n"
probe('C2 template-pair', b+'test(`d`,()=>{});\ntest(`d`,()=>{});\n', before=b, new_file=False)
probe('C2 mixed-title', b+'test(`k`,()=>{});\n', before=b, new_file=False)
probe('C2 new-file', h+'test(`d`,()=>{});\ntest(`d`,()=>{});\n', before=b)
probe('C2 literal-control', b+"test('d',()=>{});\ntest('d',()=>{});\n", before=b, new_file=False)
```
```text
C2 template-pair 0 []
C2 mixed-title 0 []
C2 new-file 0 []
C2 literal-control 1 [('tests/a.mjs', 3, 'TEST_CHANGE'), ('tests/a.mjs', 4, 'TEST_CHANGE')]
```

The old parser produced two suppression entries for the template pair; the current parser produces neither suppression entries nor registered tests. Distinct template titles and interpolated-title controls remain clean in my probes.

**CORRECTION INSTRUCTION:** register zero-substitution template titles in the same scoped static-name domain as string titles, using their exact cooked string values while leaving structural comparison unchanged. Commit `test_static_template_test_titles_reject_duplicates` first: baseline `test('k',fn)`; append two `test(\`d\`,fn)` calls, append `test(\`k\`,fn)`, and add a new file with two identical template titles; expect exit 1 TEST_CHANGE for each duplicate occurrence, including the baseline occurrence for the mixed-title case. Add distinct-template and nested-region controls and cover the existing recognized test/subtest API forms. Keep scope to static literal names: no evaluation of substitutions, concatenations, title identifiers or generated loops; no Unicode normalization, broad AST rewriting, new API family or changes to unknown-options refusal.

## C3 — REAL, MINOR; own_repro=true

**Location:** `docs/development.md:190` and the command block at lines 192–200; implementation `.github/workflows/checks.yml:42`. **Expected:** AC12/R23–R25 and repository documentation guidance require operational descriptions to match the shipped prerequisites. **Actual:** the client-verification section denies npm dependencies while CI installs the newly required locked Acorn dependency.

Independent commands and literal excerpts:

```text
$ git grep -n -e 'npm ci' -e 'without package-manager caching or npm dependencies' 7c72e7b -- docs/development.md .github/workflows/checks.yml
7c72e7b:.github/workflows/checks.yml:42:      - run: npm ci --prefix tools --ignore-scripts
7c72e7b:docs/development.md:7:npm ci --prefix tools --ignore-scripts
```

The same command returns line 190 saying “without package-manager caching or npm dependencies”, and accurate installation guidance at lines 17 and 212. `git grep -n '"acorn"' 7c72e7b -- tools/package.json tools/package-lock.json` returns the exact pinned dependency `"acorn":"8.15.0"` in the manifest. Independent baseline probes found the sentence at baseline line 185 and no `npm` occurrence in the baseline workflow, so this mismatch arose within H1.

**CORRECTION INSTRUCTION:** state that CI disables package-manager caching and installs the locked tools-only npm parser dependency; add `npm ci --prefix tools --ignore-scripts` before the shared checks in this section's command sequence. Commit `test_client_verification_section_describes_parser_installation` first: input is the client-verification section plus tracked tools dependency/workflow declarations; expect the documented sequence to include the parser installation and the prose to acknowledge that dependency, without requiring exact sentence wording. Limit this to the H1 prerequisite drift and focused documentation coverage; retain the accurate no-build/CDN/font claim, existing Node version and timeout descriptions, and do not change CI/runtime behavior or unrelated pre-existing roadmap prose.

## C4 — REAL, MINOR; own_repro=true

**Location:** `tools/h1/events.py:33` and `tools/h1/recording.py:222–223`. **Expected:** AC11/N6 require streamed raw evidence, and baseline shared-check stages inherited live stdio. **Actual:** both buffered pipe reads wait for 65,536 bytes or EOF; the recorder's file is also buffered. The completed stream is intact, but small progress messages are unavailable during execution. This is an observable logging regression, not a speculative performance/budget finding.

Independent controlled-process probe: for each mode, a real child executes `os.write(1,b'progress\n')`, creates a ready sentinel outside the synthetic source tree, then waits for a release sentinel. The runner mode invokes `Runner().run('probe',[sys.executable,'-B','-c',child],cwd=ROOT)` in a separate process. The recorder mode invokes `record(synthetic_repo,base=repo.base,launch=launch)` where the injected launch starts that real controlled Python child, not the shared suite. After readiness, the parent uses `select.select([wrapper.stdout],[],[],.5)` and inspects the recorder log before releasing the child; this checks availability while the child is alive, independently of pytest's own buffering.

Literal output:

```text
C4 runner child_flushed=True stdout_before_exit=False log_bytes_before_exit=None
C4 runner after_exit=b'progress\n' wrapper_exit=0 stderr=b''
C4 recorder child_flushed=True stdout_before_exit=False log_bytes_before_exit=0
C4 recorder after_exit=b'progress\n' wrapper_exit=0 stderr=b''
C4 recorder final_log=b'progress\n'
```

The recorder probe's wrapper exit 0 is the probe program's exit, not a valid check-record verdict: the synthetic child supplies no stage frames. It exercises the actual recorder read/write loop. I did not claim or manufacture a successful full record. I independently verified baseline `tools/check.py` uses inherited stdio via `subprocess.run(...,check=False)`.

**CORRECTION INSTRUCTION:** forward available pipe bytes during execution at both reader layers and flush the recorder log as those bytes arrive; preserve byte identity, bounded memory, framing offsets and existing failure/count semantics. Commit `test_runner_forwards_flushed_output_before_child_exit` and `test_recorder_persists_flushed_output_before_child_exit` first: use a controlled child emitting a short non-newline binary payload, signaling readiness externally and waiting for explicit release; while it remains alive, expect that exact payload readable from the wrapper stdout and, for recording, from its log. Use bounded waits only to fail a deadlock and always release/clean up children; after completion, verify exact stored bytes/hash and frame offsets. Limit fixes to pipe reading/flush behavior and focused tests. Do not add inferred counts, synthetic success, a product output cap, arbitrary timeout changes, buffering environment overrides, or unrelated stderr-routing changes.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
