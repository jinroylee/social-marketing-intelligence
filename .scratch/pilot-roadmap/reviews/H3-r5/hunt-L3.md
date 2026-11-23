## H3-R5-L3-1 — Non-binary minus signs suppress concatenation findings

- Class: `behaviour-change` / `composition-order`. Severity: **BLOCKER** (AC13(a) fails).
- Location: `tests/h3_registry_scan.py:771` (`_top_level`; the resulting `numeric` suppression is at lines 776–779 and 841).
- Expected: AC13's slot-expression paragraph and constraint 35 require a string concatenation in a slot to fail clause (a). H3-R4-C3 excludes **binary subtraction**, preserving concatenations and grouping behavior. A postfix decrement and a numeric literal's exponent sign are not binary subtraction. `code: 'gone_' + x--` and `code: 'gone_' + 1e-2` must yield one `API slot builds a code at run time` finding, as they did at `b6742de`.
- Actual: the lexer produces separate punctuation tokens for `--` and the `-` in `1e-2`; `_top_level` treats their first/minus token as a binary subtraction merely because the previous token can end an operand. That clears the earlier `+`, sets `numeric`, and drops the entire slot. Parentheses around the postfix operand restore the finding. This also propagates through conditional and logical leaves and the nested concatenation walk that reuses `_top_level`.
- Input status: synthetic, valid JavaScript; these shapes are absent from the six real client files at HEAD. The real client tokens/slots equal `b6742de`. This is a regression in the correction, not a request to change the decided numeric-operator exclusions.
- New evidence relative to decided H3-R4-C3: postfix decrement and signed scientific literals were not in its evidence/test rows. Its `x-- + 'gone_'` control still passes because the later `+` hides the misclassification; moving the string before the postfix expression exposes it.
- Reproduction command (all fixtures written under this lens's OUT directory):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/probes-L3/composition.py
```

Literal output excerpt:

```text
minus code: 'gone_' + x-- node-check=0
base slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time'] literals=[]
head slots=[] clause_a=[] literals=[]
minus code: 'gone_' + x-- + y node-check=0
base slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time'] literals=[]
head slots=[] clause_a=[] literals=[]
minus code: 'gone_' + 1e-2 node-check=0
base slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time'] literals=[]
head slots=[] clause_a=[] literals=[]
minus-extra "'gone_' + (x--)" base=[(1, 'code', None)] head=[(1, 'code', None)]
minus-extra "'gone_' + --x" base=[(1, 'code', None)] head=[(1, 'code', None)]
minus-extra "'gone_' + 1E-2" base=[(1, 'code', None)] head=[]
minus-extra "'gone_' + 1.5e-2" base=[(1, 'code', None)] head=[]
minus-extra "'gone_' + obj.return--" base=[(1, 'code', None)] head=[]
minus-extra "x || ('gone_' + x--)" base=[(1, 'code', None)] head=[]
minus-extra "x ? 'gone_' + x-- : ERROR.UNAVAILABLE" base=[(1, 'code', None)] head=[]
```

- Every instance found: all three client keys (`code`, `retry_kind`, `next_action`) with each of `'gone_' + x--`, `'gone_' + x-- + y`, and `'gone_' + 1e-2`; `code` also with exponent forms `1E-2`, `1.5e-2`, member postfix `obj.return--`, logical and conditional wrappers above. Full literal output is `probes-L3/composition.stdout`. One shared `_top_level` site causes them all.

## H3-R5-L3-2 — A member named `return` makes template division hide later code

- Class: `behaviour-change`. Severity: **BLOCKER** (AC12 and AC13(a)/(b) fail).
- Location: `tests/h3_registry_scan.py:521`, consumed by regex handling at lines 512–516.
- Expected: AC12/constraint 38 require a client literal equal to a registered code to fail; AC13 requires a later unregistered client slot to fail. H3-R4-C2 requires comments and actual regex literals inside a substitution to be skipped without corrupting later token boundaries; `docs/development.md:334` says the template ends at its first backtick outside its substitutions. A property name `obj.return` is an ordinary operand, and its following `/ 2` is division. The template in the reproduction must end on line 1, leaving the line-2 slot and line-3 literal visible.
- Actual: every identifier spelled `return`, including the member in `obj.return`/`obj?.return`, sets `previous = 'return'`. The following division slash is misclassified as regex; `_js_regex_end` consumes the substitution's `}` and the template's closing backtick to the line end. The remaining file is swallowed into the template token. Both independent checks silently return no finding. At `b6742de` both findings exist.
- Input status: synthetic, valid JavaScript; no `return` member exists in the real client files. This is new evidence in the corrected template/member-name classes: the earlier accepted inputs used actual regex literals or `in`/`instanceof` member names, not division following a `return` member. It does not challenge the decision to skip regex bodies or use the shared prefix set; the wrongly classified token is a property name.
- Reproduction command: the same `python3 -B .../probes-L3/composition.py` command above. Its fixture is:

```js
const obj={return:4}, s=1; const v = `a_${obj.return / 2}`;
const e = {code: 'gone_code'};
const d = 'csrf_required';
```

Literal output:

```text
template obj.return / 2 node-check=0
base slots=[(2, 'code', 'gone_code')] clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] clause_a=[] literals=[]
template obj?.return / 2 node-check=0
base slots=[(2, 'code', 'gone_code')] clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] clause_a=[] literals=[]
template obj.return /*c*/ / 2 node-check=0
base slots=[(2, 'code', 'gone_code')] clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] clause_a=[] literals=[]
template obj.return / 2 + s node-check=0
base slots=[(2, 'code', 'gone_code')] clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] clause_a=[] literals=[]
```

- Every instance found in the changed template path: dot access, optional member access, a comment between the member and division, and division followed by addition (above). The same lexical heuristic exists in the top-level `js_tokens` identifier/regex branches (`:597`, `:622–626`), where `const v = obj.return / 2;` can likewise hide later tokens on its line; that sibling behavior predates round 5, while the substitution regression is newly introduced. Both `clause_a` and `client_literals` consume the affected tokens; `unused_exceptions` also consumes `js_literals`.

Verification: the pure probe completed successfully; all Node syntax checks shown returned 0. Node also evaluated `'gone_' + x--` and `'gone_' + 1e-2` with `typeof` equal to `string`, and the template fixture evaluated to `a_2`. Real-tree `clause_a()`, `client_literals()`, and `documented()[1]` were empty; tokens and slots of all six real client modules equal `b6742de`. No source/cache writes, database access, live provider calls, or full-suite rerun. Staged check record and 4028-passed full-suite log were read.
