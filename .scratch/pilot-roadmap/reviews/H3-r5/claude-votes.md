# H3 round 5 — fresh independent blind votes

C1: 2 REAL/BLOCKER votes. C2: 1 NOT REAL vote and 1 REAL/BLOCKER vote. All four voters independently reproduced the reported behavior. The C2 disagreement concerns whether the binding regex-position heuristic requires that behavior; it remains unresolved for the coordinator. The MINOR value on its NOT REAL record is a schema placeholder, not an actionable severity.

## C1 — claude-1

Vote: REAL
Severity: BLOCKER — AC13(a)'s required rejection of string concatenation fails on valid covered client slot inputs.
Independent reproduction: yes (`own_repro=true`), at HEAD `2bd05ba92a594cd5f9eb536752632d7032391865`.

Evidence:
- Binding AC13 slot paragraph and constraint 35 require string concatenation to fail clause (a). H3-R4-C1 includes nested/grouped concatenations; H3-R3-C1 includes conditional/logical leaves. H3-R4-C3 excludes actual outer binary subtraction, not exponent signs or postfix decrement. These requirements settle both directions.
- At `tests/h3_registry_scan.py:771`, `_ends_operand` classifies the preceding retained token without identifying exponent/update tokens; at `:773`, each `+` is treated as an additive separator. Numeric literals lex as individual characters and regex literals disappear. The shared path affects all three slot keys.
- Ran `python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/voter-probes/C1-claude-1/probe.py`; exit 0. It copies the real registry files and real `api.mjs` into an isolated synthetic root, appends each slot, calls `clause_a`, and independently checks syntax and expression type with Node.
- Literal output (representative rows; complete output is in `voter-probes/C1-claude-1/output.txt`):
```text
real_tree_clause_a=[]
synthetic slot line=171
code: 'gone_' + 1e-3 | check=0 typeof=string expected_build=True actual=[]
code: 'gone_' + x-- | check=0 typeof=string expected_build=True actual=[]
code: 'gone_' + x++ - y | check=0 typeof=number expected_build=False actual=['API slot builds a code at run time']
code: 'gone_' + 1. - y | check=0 typeof=number expected_build=False actual=['API slot builds a code at run time']
code: 'gone_' + /x/ - y | check=0 typeof=number expected_build=False actual=['API slot builds a code at run time']
composed: x || ('gone_' + x--) | check=0 expected_build=True actual_slots=[]
composed: x ? 'gone_' + x-- : ERROR.UNAVAILABLE | check=0 expected_build=True actual_slots=[]
composed: ('gone_' + x--) + y | check=0 expected_build=True actual_slots=[]
```
- All five mismatches also reproduce independently for `retry_kind` and `next_action`. These are valid synthetic inputs to the checked real-file path, not claimed current occurrences; the real-tree clause (a) remains clean. The supplied passing full-suite record does not exercise these operator boundaries.

## C1 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Independent evidence (synthetic valid input; no current real-file occurrence established):
- At required HEAD `2bd05ba92a594cd5f9eb536752632d7032391865`, I copied real registry definitions and `api.mjs` beneath my isolated probe directory and appended each expression at each of the three recognized slot keys. No source files were changed.
- AC13(a), constraint 35 and binding H3-R4-C1 require concatenation leaves to fail. Binding H3-R4-C3 excludes binary subtraction, not exponent signs or postfix decrement, and requires numeric outer subtraction to yield no finding. `docs/development.md:348` states these same rules.
- `_top_level` at `tests/h3_registry_scan.py:771` applies `_ends_operand` to character-level punctuation/partial numeric tokens and cannot distinguish these valid JS forms. The retained token before a minus also omits a regex operand entirely. All three slot keys share this classification.
- Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/voter-probes/C1-claude-2/probe.py`
- Literal output (expected and actual are finding counts; actual order is code/retry_kind/next_action):
```text
HEAD=2bd05ba92a594cd5f9eb536752632d7032391865
real-tree clause_a=[]
'gone_' + 1e-3 | syntax=0 typeof=string | expected=1 | actual(code,retry_kind,next_action)=[0, 0, 0]
'gone_' + 1.e-3 | syntax=0 typeof=string | expected=1 | actual(code,retry_kind,next_action)=[0, 0, 0]
'gone_' + x-- | syntax=0 typeof=string | expected=1 | actual(code,retry_kind,next_action)=[0, 0, 0]
('gone_' + x--) + y | syntax=0 typeof=string | expected=1 | actual(code,retry_kind,next_action)=[0, 0, 0]
'gone_' + x++ - y | syntax=0 typeof=number | expected=0 | actual(code,retry_kind,next_action)=[1, 1, 1]
'gone_' + 1. - y | syntax=0 typeof=number | expected=0 | actual(code,retry_kind,next_action)=[1, 1, 1]
'gone_' + /x/ - y | syntax=0 typeof=number | expected=0 | actual(code,retry_kind,next_action)=[1, 1, 1]
'gone_' + (1e-3) | syntax=0 typeof=string | expected=1 | actual(code,retry_kind,next_action)=[1, 1, 1]
'gone_' + (x--) | syntax=0 typeof=string | expected=1 | actual(code,retry_kind,next_action)=[1, 1, 1]
('gone_' + x++) - y | syntax=0 typeof=number | expected=0 | actual(code,retry_kind,next_action)=[0, 0, 0]
c || ('gone_' + x--) | syntax=0 typeof=boolean | expected=1 | actual(code,retry_kind,next_action)=[0, 0, 0]
c ? 'gone_' + x-- : ERROR.UNAVAILABLE | syntax=0 typeof=string | expected=1 | actual(code,retry_kind,next_action)=[0, 0, 0]
```
- This is BLOCKER on REVIEW.md's explicit acceptance-criterion scale: AC13(a)'s required rejection is bypassed on covered, syntactically valid slot expressions. The supplied passing full-suite result does not cover these forms; `clause_a` remains clean on the untouched real tree.

## C2 — claude-1

Vote: NOT REAL
Severity: MINOR (schema placeholder for a rejected finding; no actionable severity).
own_repro: true

Evidence:
1. Independently reproduced at `2bd05ba92a594cd5f9eb536752632d7032391865`; probe: `python3 -B OUT/voter-probes/C2-claude-1/probe.py` (OUT is this file's directory). Full literal output is in `voter-probes/C2-claude-1/stdout.txt`.
2. This is valid synthetic JavaScript with copied real registries, not a current real-file occurrence. Literal output:
```text
expr='obj.return / 2' node-check=0
base slots=[(2, 'code', 'gone_code')] a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] a=[] literals=[]
current tracked .return matches: ''; grep-exit=1
```
3. Optional access, an intervening comment and a trailing `+ s` independently gave the same result; the `obj.value / 2` control retained both findings at head.
4. The observed swallowing is real, but the binding H3-R4-C2 correction expressly requires skipping substitution regex units “with the same rules that `js_tokens` uses outside templates” and defines regex position by that scanner's prefix set. At `b6742de`, `js_tokens` already classified every identifier `return` as previous=`return`, and its regex-prefix set included `return`; head retains this behavior at `tests/h3_registry_scan.py:597,625` and copies it inside substitutions at `:512,521`.
5. The correction also requires “Everything else in the substitution scan is unchanged” and explicitly prohibits changing the top-level regex branch. No binding instruction adds a member-name exception to this regex-position heuristic. H3-R4-C4's ordinary-member rule is specifically for `in`/`instanceof` in `_client_leaves`, with an explicit prohibition on changing `js_tokens`.
6. Thus C2 demonstrates a limitation of the specified heuristic, not a departure from the binding correction. Reclassifying `.return` before division would refine that decided rule. The broader AC12/AC13 and template-end statements do not establish that this exact mandated classifier was implemented incorrectly.

## C2 — claude-2

Vote: REAL
Severity: BLOCKER
Independent reproduction: yes; valid synthetic client input, not a current real-file occurrence.
Review head: 2bd05ba92a594cd5f9eb536752632d7032391865.
Evidence: tests/h3_registry_scan.py:521 classifies the property name `return` as a return keyword; :512–516 consequently skips division as a regex and swallows the template terminator.
AC12/constraint 38 and AC13(a)/(b) require the later registry literal and unregistered error slot to fail. The H3-R4-C2 correction defines regex position using the previous significant character: after `obj.return` that character is `n`, not a regex-prefix character. Its instruction to skip regex units does not authorize treating this division as a regex. The documented first-backtick-outside-substitutions boundary is also violated.
Probe: `python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/voter-probes/C2-claude-2/probe.py`
Fixture prefix: `const obj={return:4, other:4}, s=1; const v = ` + a template `a_${obj.return / 2}` + `;`, followed by `const e = {code: 'gone_code'};` and `const d = 'csrf_required';` on separate lines.
Literal output (control and failing case):
```text
obj.other / 2: node-check=0
slots=[(2, 'code', 'gone_code')]
clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"]
literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
obj.return / 2: node-check=0
slots=[]
clause_a=[]
literals=[]
```
The independent probe also reproduces optional access, intervening comment, addition after division, and the top-level same-line sibling. A tracked-file search found no `.return` occurrence in the real client modules. All fixture copies and output are isolated beneath the assigned probe directory; no database/full-suite run was needed.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
```
