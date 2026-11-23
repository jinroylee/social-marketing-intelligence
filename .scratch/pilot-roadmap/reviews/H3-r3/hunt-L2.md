# H3-R3-L2-1 — Grouped concatenation operands bypass the client slot guard

- Class: hostile-input (C3), behaviour-change (C6).
- Severity: MAJOR.
- Location: `tests/h3_registry_scan.py:612` (the `b - a == 2` operand test; shared by all three client slot keys).
- Expected: AC13(a), constraint 35 and binding H3-R2-C4 require a string concatenation in a slot leaf to fail. Parentheses that only group do not change the leaf. `docs/development.md:348` also expressly says that a concatenation with a string in a leaf builds a code at run time.
- Actual: only a single-token concatenation operand counts as a string. Putting grouping parentheses around the string or substituted template makes the complete slot disappear from `client_error_slots`, and `clause_a` passes. This is new evidence beyond decided H3-R2-C4: grouping inside a concatenation operand, rather than strings inside excluded calls/subscripts. The new closed leaf walk introduces the bypass.
- All instances found: left string operand grouped, right string operand grouped, both operands grouped, and grouped substituted-template operand; each applies to `code`, `retry_kind` and `next_action`, through this one shared implementation.

Reproduction (the probe copies only the real registry files to an isolated output fixture and invokes the real `clause_a`; `syntax=0` is a real `node --check`):

```sh
python3 -B -I /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L2/probe.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L2
```

Literal relevant output (`left-group` = `('gone_') + suffix`, `right-group` = `prefix + ('gone_')`, `both-group` = `('gone_') + (suffix)`, `template-group` = ``(`gone_${x}`) + suffix``):

```text
plain-concat | syntax=0 | slots=[(1, 'code', None)] | findings=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
left-group | syntax=0 | slots=[] | findings=[]
right-group | syntax=0 | slots=[] | findings=[]
both-group | syntax=0 | slots=[] | findings=[]
template-group | syntax=0 | slots=[] | findings=[]
code "('gone_') + suffix" []
retry_kind "('gone_') + suffix" []
next_action "('gone_') + suffix" []
```

# H3-R3-L2-2 — Operators inside other expression forms are mistaken for slot leaves

- Class: hostile-input (C3).
- Severity: MAJOR.
- Location: `tests/h3_registry_scan.py:586` and `:610` (operator splitting without determining the outer expression).
- Expected: binding H3-R2-C4 requires the same closed grammar as Python `leaves`: descend only through grouping parentheses, conditional branches and logical operands. A whole comparison or arrow function is not a string leaf, concatenation leaf or logical expression leaf. Consequently strings inside those expression forms produce no clause-(a) finding. This follows AC13's closed slot-expression rule and constraint 35 (run-time values are outside the slot table).
- Actual: any top-level `||` or `+` token is interpreted as though it were the outer expression operator. A comparison containing a concatenation is reported as a run-time-built code; a string in an arrow function's body is reported as an emitted API code. These are false failures. This is new evidence for the decided H3-R2-C4 outside-boundary class: the previously demonstrated families were call arguments, subscripts and ternary conditions; these are comparison and function-expression bodies, which the replacement walker still descends into.
- All instances found: `code: 'transport-' + label === expected` and `code: () => value || 'transport-label'`; the identical two failures occur for `retry_kind` and `next_action` through the shared helper.

Reproduction: the same command above. Literal relevant output:

```text
compare-left | syntax=0 | slots=[(1, 'code', None)] | findings=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
arrow | syntax=0 | slots=[(1, 'code', 'transport-label')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
call | syntax=0 | slots=[] | findings=[]
logical | syntax=0 | slots=[(1, 'code', 'gone_code')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
ternary | syntax=0 | slots=[(1, 'code', 'gone_code')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
retry_kind "'transport-' + label === expected" ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
retry_kind "() => value || 'transport-label'" ["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
next_action "'transport-' + label === expected" ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
next_action "() => value || 'transport-label'" ["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
```

Other probes completed: `probes-L2/probe.py` tests escaped ASCII keys, full-width and CJK-affixed keys, accented/composed/decomposed keys, empty/whitespace/negation strings, case, a 50,000-zero Unicode escape and 10,000 grouping levels. `probes-L2/hostile.py` invokes the real freshness `run` on empty/wrong-type/duplicate TOML, positive and negative 5,000-digit integers, 10,000-depth arrays, a valid console script, a 5,000-character path, traversal, Unicode spans, empty text and negation prose; it also launches the real CLI with `--he` and `--unknown` (both exit 2). No traceback. No DB or full-suite rerun. Staged record and full-suite log inspected; full-suite log states `3930 passed in 2681.20s (0:44:41)`.
