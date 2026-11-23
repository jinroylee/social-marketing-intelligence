# SNN-RK-L4-1 — Member names are mistaken for comparison operators

- Class: registry-drift (C5), behaviour-change (C6). Severity: BLOCKER (AC13 fails).
- Code: `tests/h3_registry_scan.py:666`–`:667`, with the early return at `:682`–`:683`. Repeated contract: `docs/development.md:348`.
- Expected: AC13 and constraint 35 require a string concatenation in a recognized slot to fail. H3-R3-C1 requires a top-level `+` chain with a string operand to yield `(line, None)`. The new H3-R3-C2 exclusion is for comparison operators; `value.in`, `value.instanceof` and `value?.in` are member accesses, not comparisons.
- Actual: the walk sets `compare` for any top-level identifier spelling `in` or `instanceof`, including a member name. It then discards the concatenation without a finding. This is a regression: the same input at `33a3ff2` yields `(1, 'code', None)`.
- New evidence relative to the decided H3-R3-C2: these inputs contain no comparison operator. This reports an error in the correction, not a change to its required comparison exclusion.
- Every instance found: both keyword spellings, with ordinary member access and optional member access, affect the shared walk for `code`, `retry_kind` and `next_action`. The matrix reproduces all three keys for `value.in`, `value.instanceof` and `value?.in`.

Reproduction (fixtures are written only under OUT):

```sh
python3 -B OUT/probes-L4/probe.py SOURCE
```

Literal output excerpt:

```text
control | node=0 | slots=[(1, 'code', None)] | clause_a=['API slot builds a code at run time']
  prior_slots=[(1, 'code', None)]
member-in | node=0 | slots=[] | clause_a=[]
  prior_slots=[(1, 'code', None)]
member-instanceof | node=0 | slots=[] | clause_a=[]
  prior_slots=[(1, 'code', None)]
code optional-member-in | clause_a=[]
retry_kind member-in | clause_a=[]
retry_kind member-instanceof | clause_a=[]
retry_kind optional-member-in | clause_a=[]
next_action member-in | clause_a=[]
next_action member-instanceof | clause_a=[]
next_action optional-member-in | clause_a=[]
```

Sources are `const e = {code: 'gone_' + value.in};` and `const e = {code: value.instanceof + 'gone_'};`; Node accepts both.

# SNN-RK-L4-2 — Delimiters in substitution comments or regexes swallow later registry sites

- Class: registry-drift (C5), doc-drift (C4). Severity: BLOCKER (AC12/AC13 fail).
- Code: `tests/h3_registry_scan.py:457`–`:468` in `_js_template`. Document: `docs/development.md:334` says a template ends at the first backtick outside its substitutions; `:336`–`:337` promises failures for unknown slot codes and duplicate literals. The lexer docstring `tests/h3_registry_scan.py:479` also says comments and regular-expression literals are ignored.
- Expected: AC12/AC13, constraint 38 and H3-R3-C4 require the template to end at its actual closing backtick, without changing comment/regex handling. A following `{code: 'gone_code'}` must fail as an unregistered code; a following `'unavailable'` literal must be reported by the AC12 scan.
- Actual: `_js_template` treats `{`, backticks and quotes inside comments/regexes as structural delimiters. An unmatched opening brace in a harmless comment makes the lexer consume the rest of the file as one `template-expression`. Both later checks silently pass. A comment containing only `{` is a new regression from `33a3ff2`; comment/regex backtick variants are sibling instances of the corrected nested-template class.
- New evidence relative to decided H3-R3-C4: the original finding involved templates and quoted strings nested in a substitution. These reproductions involve lexical regions that are comments or regexes and a later independent slot, demonstrating omission of later emission sites and literals.
- Every instance found: block comments and line comments containing `{` or a backtick; regex literals containing a backtick or `{`, including `[{]`. All seven shapes hide each of `code`, `retry_kind` and `next_action`; all hide a following registered `'unavailable'` literal too. One shared lexer/helper causes both AC12 and clause-(a) failures.

Reproduction: the same `python3 -B OUT/probes-L4/probe.py SOURCE` command. Minimal source:

```js
const label = `id_${/* { */value}`; const e = {code: 'gone_code'};
```

Literal output excerpt:

```text
comment-brace | node=0 | slots=[] | clause_a=[]
  prior_slots=[(1, 'code', 'gone_code')]
  strings=[('template-expression', None, 1)]
template-plain-control | node=0 | slots=[(1, 'code', 'gone_code')] | clause_a=["unregistered API code 'gone_code'"]
  prior_slots=[(1, 'code', 'gone_code')]
  strings=[('template-expression', None, 1), ('string', 'gone_code', 1)]
block-comment-brace code | node=0 | clause_a=[] | AC12=[]
line-comment-brace code | node=0 | clause_a=[] | AC12=[]
regex-openbrace code | node=0 | clause_a=[] | AC12=[]
regex-class-brace code | node=0 | clause_a=[] | AC12=[]
```

The matrix sources append `const duplicate='unavailable';`; `AC12=[]` therefore demonstrates the independent one-spelling guard bypass. The complete 21-row matrix and other variants are recorded in `probes-L4/probe-output.txt`.

# SNN-RK-L4-3 — Python concatenation chains disagree with the corrected client walk

- Class: registry-drift (C5), doc-drift (C4). Severity: BLOCKER (AC13 fails).
- Code: `tests/h3_registry_scan.py:127`–`:130` (`leaves`); corresponding corrected client rule at `:691`–`:697`. Document: `docs/development.md:336` and `:348`.
- Expected: AC13 and constraint 35 require a string concatenation in a recognized slot to fail. The corrected client walk handles a top-level chain with a string operand. The Python sibling must likewise reject `'gone_' + left + right` and `left + 'gone_' + right`, rather than depending on the string being the final operand.
- Actual: Python builds these chains as nested `BinOp` nodes. `leaves` checks only the two immediate operands of the outer node; neither is a string for the first two forms, so it yields nothing. Only `left + right + 'gone_'` is caught. The closed emission-slot check passes for API, ingestion wait, cost, recent and polling owners.
- New evidence relative to H3-R3-C1: this is the explicitly authorized Python sibling of its concatenation class, not the decided grouped-client behavior. No Python counterpart correction was made.
- Every instance found: the shared `leaves` routine affects every Python slot passed to it: API code/retry/default slots, ingestion wait slots, cost/recent/polling code slots and polling status slots. Reproduced representative slots in all five owners. String prefixes at either of the first two positions in a three-operand chain bypass it; a final string operand is the control.

Reproduction: the same probe command, with literal output:

```text
python 'gone_' + left + right | leaves=[]
python left + 'gone_' + right | leaves=[]
python left + right + 'gone_' | leaves=[(1, None)]
api | clause_a=[]
wait | clause_a=[]
cost | clause_a=[]
recent | clause_a=[]
polling | clause_a=[]
```

The concrete representative source expressions are `ApiFault('gone_' + left + right)`, `def wait(code='gone_' + left + right): pass`, and `reason = 'gone_' + left + right` in each of the last three owners.

# Probe inventory

- Read authorized correction diff `git diff 33a3ff2 HEAD -- src tests tools docs implementation-roadmap`, spec/contract/constraints, neutral handoff, accepted correction records, harness and check record.
- `git grep` for `LOGICAL_PAIRS` and the documented template/concatenation rules; inspect the changed scanner and every affected Python/client slot dispatcher.
- `git ls-files -s` for instruction pairs; no instruction pairs or registry value lists changed in this correction diff.
- `probes-L4/probe.py`: imports the scanner with `python3 -B`, copies only registry modules into an OUT fixture, runs Node syntax checks, compares the relevant client scanner behavior at `33a3ff2`, probes each client field and all five Python owners. No database, provider call, full-suite run or source write.

`OUT` = `/Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review`.
`SOURCE` = `/Users/makinarocks/smi-h2/sources/review/9ea36437f0dd4216aaa89410b9b54e1e/tree`.
