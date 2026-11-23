# H3 round 3 — blind votes

Review head: `a88e1457ca67d2cdf0fdeaf2781202f5da611c7b`.

Eight fresh independent voters completed two votes per candidate. All eight independently reproduced the claimed behavior. The initial three voter attempts failed at a usage limit without writing votes; fresh replacements supplied their votes after the limit cleared. No failed attempt is counted as a vote.

| Candidate | claude-1 | claude-2 | Severity |
|---|---|---|---|
| C1 | REAL | REAL | BLOCKER |
| C2 | REAL | REAL | MAJOR |
| C3 | REAL | REAL | MAJOR |
| C4 | REAL | REAL | BLOCKER |

## C1 / claude-1

Source: `vote-C1-claude-1.md`

Vote: REAL
Severity: BLOCKER
Own reproduction: true
Evidence:
- At a88e1457ca67d2cdf0fdeaf2781202f5da611c7b, tests/h3_registry_scan.py:612-615 requires a concatenation operand to occupy exactly one token; grouping parentheses make string/template operands disappear.
- H3-contract.md AC13(a), slot-expression paragraph (line 118), and constraint 35 require concatenation in a recognized slot to fail. H3-r2-fixed.md C4 (line 80) binds recursive grouping behavior; docs/development.md:348 documents the same runtime-construction rejection.
- Independent fixture copies only the five real codes.py registries, supplies api.mjs, and invokes the real client_error_slots and clause_a; source remains unchanged.
- Reproduce: python3 -B -I /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/voter-C1-claude-1-retry/probe.py
- Literal output (complete output and 72 rows are in voter-C1-claude-1-retry/stdout.log and results.json):
```text
plain: syntax=0; runtime="outside_registry"; slots=[(2, 'code', None)]; findings=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
left-group: syntax=0; runtime="outside_registry"; slots=[]; findings=[]
right-group: syntax=0; runtime="registryoutside_"; slots=[]; findings=[]
both-group: syntax=0; runtime="outside_registry"; slots=[]; findings=[]
template-group: syntax=0; runtime="outside_partregistry"; slots=[]; findings=[]
whole-group-control: syntax=0; runtime="outside_registry"; slots=[(2, 'code', None)]; findings=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: grouped operand cases=16, empty_slots=16, no_findings=16; controls_detected=8/8
retry_kind: grouped operand cases=16, empty_slots=16, no_findings=16; controls_detected=8/8
next_action: grouped operand cases=16, empty_slots=16, no_findings=16; controls_detected=8/8
```
- Each key was tested at the whole value and inside ?:, ||, &&. Node --check and execution both succeed. No ?? interpretation is needed for this finding.
- This violates an explicit acceptance criterion, hence BLOCKER under REVIEW.md; tests/h3_registry_scan.py is absent at baseline fb3552c (git cat-file exits 128), and the faulty operand logic is new in 2cc39e7..HEAD.

## C1 / claude-2

Source: `vote-C1-claude-2.md`

Vote: REAL — BLOCKER; own_repro=true.
Head: a88e1457ca67d2cdf0fdeaf2781202f5da611c7b.
Requirement: AC13(a) and constraint 35 require string concatenations in recognized slots to fail; binding H3-R2-C4 retains grouping parentheses and recursive conditional/logical leaves. docs/development.md:348 states that a concatenation with a string in a leaf builds a code at run time.
Location: tests/h3_registry_scan.py:612–613 requires an operand to contain exactly one token; grouped operands contain parentheses, so no string operand is recognized and the whole concatenation produces no leaf.
Own probe imports the real scanner, copies the five actual registry modules into its isolated fixture, and calls real clause_a(root, []). No source writes.
Reproduce: python3 -B -I /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/voter-C1-claude-2-retry/probe.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree
Literal output excerpts (full output: voter-C1-claude-2-retry/stdout.log):
```text
{"key": "code", "case": "plain", "syntax": 0, "slots": [[2, "code", null]], "findings": ["src/smi_review/static/client/api.mjs:2: API slot builds a code at run time"]}
{"key": "code", "case": "left-group", "syntax": 0, "slots": [], "findings": []}
{"key": "code", "case": "template-group", "syntax": 0, "slots": [], "findings": []}
runtime={"error":{"code":"gone_suffix"}}
checked=33; grouped-bypasses=21
```
The left-group expression is ('gone_') + suffix; template-group is (`gone_${x}`) + suffix. Each is valid JavaScript (node --check exit 0). Actual execution confirms the grouped form emits the constructed value.
All three keys code/retry_kind/next_action bypass for left/right/both grouped operands, a grouped substituted template, and concatenations in ?: branches and || / && operands (21 cases). Plain concatenation and grouping the whole concatenation correctly fail (6 controls); names and call arguments stay excluded (6 controls).
This is a missed AC13(a) acceptance criterion, so BLOCKER under REVIEW.md. The closed call/subscript exclusion is preserved; no product intent decision is needed.

## C2 / claude-1

Source: `vote-C2-claude-1.md`

# C2 — REAL, MAJOR, own_repro=true
Head: a88e1457ca67d2cdf0fdeaf2781202f5da611c7b.
Requirement: H3-r2-fixed.md, C4 binding correction, requires the same closed slot grammar as Python `leaves`: whole string/template/concatenation, conditional branches, logical operands, through grouping. Comparisons and function expressions are outside it.
Sites: tests/h3_registry_scan.py:586-601 splits logical operators without recognizing the enclosing arrow expression; :591-615 recognizes a string concatenation without excluding an enclosing comparison.
Independent reproduction: `python3 -B OUT/voter-C2-claude-1-retry/probe.py` (OUT is this directory).
The probe imports the real scanner, copies the five real code registries into an OUT-only fixture, invokes real `clause_a`, and syntax-checks every case with Node. Literal output:
```text
code/comparison: syntax=0, slots=[(1, 'code', None)], findings=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
code/grouped_comparison: syntax=0, slots=[], findings=[]
code/arrow: syntax=0, slots=[(1, 'code', 'transport-label')], findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
code/grouped_arrow: syntax=0, slots=[], findings=[]
python/'transport-' + label == expected: []
python/lambda: value or 'transport-label': []
real-tree clause_a: []
```
Comparison input: `const e = {error: {code: 'transport-' + label === expected}};`; arrow input: `const e = {error: {code: () => value || 'transport-label'}};`.
All instances independently reproduced for `code`, `retry_kind`, and `next_action`; each has the same false findings and clean grouped controls. Full matrix: voter-C2-claude-1-retry/stdout.log.
Call controls give no finding; actual logical and concatenation leaves still give the required finding. This isolates expression-boundary handling rather than key recognition or registry contents.
MAJOR: the scanner gives a wrong result on reachable valid JavaScript expressly excluded by the binding closed grammar, rejecting changes that should pass. No current real-tree failure is claimed.
No source changes or database/full-suite runs were made.

## C2 / claude-2

Source: `vote-C2-claude-2.md`

Vote: REAL; severity: MAJOR; own_repro: true.
Head: a88e1457ca67d2cdf0fdeaf2781202f5da611c7b.
Requirement: inputs/H3-r2-fixed.md:80 requires the same closed leaf grammar as Python `leaves`; only whole string/build leaves, conditional branches and logical operands through grouping qualify. Comparisons and arrow-function bodies are outside it.
Locations: tests/h3_registry_scan.py:586-601 splits logical operators without recognizing an outer arrow; :591-615 treats a string beside `+` as a concatenation even inside a comparison.
Independent command: `python3 -B OUT/voter-C2-claude-2/probe.py SOURCE` (OUT/SOURCE as dispatched).
Probe imports the real scanner, copies the five real registry files to its own fixture, runs real `clause_a`, and syntax-checks each fixture with `node --check`.
Literal output excerpts (full output: voter-C2-claude-2/stdout.log):
```text
code | comparison | syntax=0 | leaves=[(1, 'code', None)] | findings=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
code | grouped-comparison | syntax=0 | leaves=[] | findings=[]
code | arrow-logical | syntax=0 | leaves=[(1, 'code', 'transport-label')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
code | grouped-arrow-logical | syntax=0 | leaves=[] | findings=[]
python | comparison | leaves=[]
python | lambda-logical | leaves=[]
```
Comparison is `'transport-' + label === expected`; grouping only the concatenation suppresses the finding. Arrow is `() => value || 'transport-label'`; grouping its body also suppresses the finding.
All three keys (`code`, `retry_kind`, `next_action`) reproduce both false findings. Direct logical/concatenation positive controls still produce their required findings; call controls produce none.
These are valid reachable scanner inputs, and equivalent grouping changes the result. The specified Python counterpart excludes both outer expression forms, so this is a code violation rather than unsettled intent.
Severity MAJOR: the agreement check gives a wrong rejection on covered source inputs. The real-tree suite passing does not exercise these expressions.
New in the reviewed work: `git cat-file -e fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` reports the path absent at baseline; `_client_leaves` was added in 2cc39e7..HEAD.
Source left unchanged (`git status --short` empty); no full suite or database work performed.

## C3 / claude-1

Source: `vote-C3-claude-1.md`

Vote: REAL
Severity: MAJOR
own_repro: true
Candidate: C3; voter: claude-1; reviewed head: a88e1457ca67d2cdf0fdeaf2781202f5da611c7b.
Binding evidence: inputs/H3-r2-fixed.md, C4 correction, explicitly says the grammar is closed and lists whole value, ?: branches and || / && operands through grouping. Nullish operands are not listed; therefore these expressions have no string leaf and clause_a should return []. H3-contract.md AC13 likewise lists conditional and or/and expressions.
Actual cause: tests/h3_registry_scan.py:545 includes ('?', '?') in LOGICAL_PAIRS; :586-601 splits those operands. This shared path affects code, retry_kind and next_action. The added helper docstring (:552) and docs/development.md:348 repeat the unauthorized extension; the round-3 summary is descriptive, not a binding amendment.
Independent probe (created without reading hunter code):
`python3 -B -I /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/voter-C3-claude-1/probe.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree`
Literal relevant output (full output: voter-C3-claude-1/stdout.txt):
```text
code: x ?? 'voter_missing' | slots=[(1, 'code', 'voter_missing')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'voter_missing'"]
retry_kind: x ?? 'voter_missing' | slots=[(1, 'retry_kind', 'voter_missing')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'voter_missing'"]
next_action: x ?? 'voter_missing' | slots=[(1, 'next_action', 'voter_missing')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'voter_missing'"]
code: x || 'voter_missing' | slots=[(1, 'code', 'voter_missing')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'voter_missing'"]
code: classify('voter_missing') | slots=[] | findings=[]
```
The probe invokes real clause_a against synthetic files and real copied registries, with no mocks. Grouped ?? also fails for all three keys. This is a reachable false rejection against an explicit boundary, not an unresolved product choice. MAJOR: wrong scanner result on valid input covered by the binding closed grammar; no current-tree failure or data impact is claimed.
Baseline check independently returned exit 128: tests/h3_registry_scan.py did not exist at fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6. The correction-range diff introduces LOGICAL_PAIRS and the ?? documentation.

## C3 / claude-2

Source: `vote-C3-claude-2.md`

C3 — REAL / MAJOR / own_repro=true
Head: a88e1457ca67d2cdf0fdeaf2781202f5da611c7b.
Binding requirement: inputs/H3-r2-fixed.md:80 explicitly defines a closed grammar: whole value, ?: branches, and || / && operands through grouping; nullish coalescing is absent. AC13 and constraint 35 also bound the scan rather than authorizing arbitrary descendant strings.
Violation: tests/h3_registry_scan.py:545 adds ('?', '?') to LOGICAL_PAIRS; :586–601 split and check its operands. The extension is repeated at :552 and docs/development.md:348. The round-3 summary reports the extension but supplies no binding amendment.
Independent probe: python3 -B -I OUT/voter-C3-claude-2/probe.py SOURCE
Probe imports the review-head scanner, copies the five real registry definitions to its own fixture, and invokes real clause_a(root, []). No hunter probe was read.
Literal output (selected; full output in voter-C3-claude-2/output.txt):
code: x ?? 'gone_code' | slots=[(1, 'code', 'gone_code')] | clause_a=["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
retry_kind: x ?? 'gone_code' | slots=[(1, 'retry_kind', 'gone_code')] | clause_a=["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
next_action: x ?? 'gone_code' | slots=[(1, 'next_action', 'gone_code')] | clause_a=["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
code: pick('gone_code') | slots=[] | clause_a=[]
The whole-string, ||, && and ?: controls each yield the required finding; grouped ?? also reproduces. Expected for the ?? cases is slots=[] and clause_a=[] under the binding closed grammar.
This is a reachable false failure of the agreement check for all three client keys, rather than an informational extra diagnostic. MAJOR: wrong result on an ordinary covered expression input; no observed live-data or real-tree failure. The ticket-base scanner did not exist, and the correction-range diff adds the explicit nullish branch.
Check record and full-suite log were read; no full suite rerun or database use. Source git status remains clean.

## C4 / claude-1

Source: `vote-C4-claude-1.md`

Vote: REAL. Severity: BLOCKER. own_repro: true.
Requirement: H3-R2-C4's binding correction requires a substituted template at a leaf to yield None; AC13(a), constraint 35 and docs/development.md:348 require the run-time-built-code failure. The whole nested template remains a leaf; the exclusion of call/subscript contents does not apply.
Location: tests/h3_registry_scan.py:452–468 closes the template at the nested opening backtick; :603–608 now yields templates only for a one-token leaf, silently dropping that malformed token sequence.
Independent probe: `python3 -B OUT/voter-C4-claude-1/probe.py SOURCE` (source is read-only; all fixture files reside in that probe directory).
Literal output excerpt:
```text
control/code: node_exit=0, value='gone_x'
  head_slots=[(2, 'code', None)]
  head_clause_a=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
nested/code: node_exit=0, value='gone_inner_x'
  head_slots=[]
  head_clause_a=[]
  pre_clause_a=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time', "src/smi_review/static/client/api.mjs:2: unregistered API code '}'"]
conditional_nested/code: node_exit=0, value='gone_inner_x'
  head_slots=[]
  head_clause_a=[]
```
The probe constructs `{error: {code: `gone_${`inner_${suffix}`}`}}` and its conditional-branch form, with suffix = "x". It independently runs real clause_a with copied real registry files and Node with each valid JavaScript fixture.
All instances checked: direct and conditional forms for code, retry_kind and next_action each give head_slots=[] and head_clause_a=[]; ordinary substituted-template controls for all three give the required failure. Complete literal output: voter-C4-claude-1/output.txt.
The pre-correction scanner loaded from `2cc39e7` flags both forms. Thus the lexer weakness predates this correction, but the silently successful gate is introduced in this range. BLOCKER follows REVIEW.md's acceptance-criterion-failure definition.

## C4 / claude-2

Source: `vote-C4-claude-2.md`

Vote: REAL; severity: BLOCKER; own_repro: true.
Requirement: AC13(a), constraint 35, and binding H3-R2-C4 explicitly require a substituted template in a slot leaf to yield None; docs/development.md:348 repeats this behavior.
At a88e1457ca67d2cdf0fdeaf2781202f5da611c7b, tests/h3_registry_scan.py:452–468 terminates the outer template at the inner backtick. The new _client_leaves singleton requirement at :603–608 drops the malformed multi-token leaf entirely.
Independent probe uses actual clause_a with copied real registry definitions and a synthetic api.mjs; Node successfully evaluates every example. No source writes or database use.
Command: python3 -B OUT/voter-C4-claude-2/probe.py SOURCE
Literal output:
```text
control: node=0/'gone_x'; old_slots=[(1, 'code', None)]; slots=[(1, 'code', None)]; clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
nested-direct: node=0/'gone_inner_x'; old_slots=[(1, 'code', None), (1, 'code', '}')]; slots=[]; clause_a=[]
nested-conditional: node=0/'gone_inner_x'; old_slots=[(1, 'code', None), (1, 'code', '}')]; slots=[]; clause_a=[]
nested-retry: node=0/'gone_inner_x'; old_slots=[(1, 'retry_kind', None), (1, 'retry_kind', '}')]; slots=[]; clause_a=[]
nested-action: node=0/'gone_inner_x'; old_slots=[(1, 'next_action', None), (1, 'next_action', '}')]; slots=[]; clause_a=[]
excluded-call: node=0/'gone_inner_x'; old_slots=[(1, 'code', None), (1, 'code', '}')]; slots=[]; clause_a=[]
```
The nested-direct value is exactly `gone_${`inner_${suffix}`}`; nested-conditional puts it in the true branch. The excluded-call control correctly stays excluded under the decided boundary.
The old slots above come independently from git show 2cc39e7:tests/h3_registry_scan.py. Thus the silent pass is introduced by this correction, despite the lexer limitation predating it.
All three client slot keys share the defect; direct and conditional leaves are demonstrated. An acceptance criterion fails, meeting REVIEW.md's BLOCKER scale.
OUT is /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review; SOURCE is /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
```
