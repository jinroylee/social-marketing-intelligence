# H3-R3-L1-1 — Concatenation detection ignores grouping and operator precedence

- Class: `spec-intent`, `test-gap`.
- Severity: MAJOR.
- Location: `tests/h3_registry_scan.py:610`–615 (`_client_leaves`); shared by the `code`, `retry_kind` and `next_action` slots through line 645. The corresponding claim is in `docs/development.md:348`.
- Expected: H3 contract AC13 and the binding H3-R2-C4 correction require the closed expression grammar of Python `leaves`, recursively through grouping parentheses. A string concatenation in a slot fails clause (a). Grouping its string operand changes neither that expression nor its result. Conversely, a comparison is not a string leaf, conditional branch, logical operand or concatenation expression at the slot boundary; a concatenation inside that comparison is outside the grammar.
- Actual: the new `plus` handling splits raw token ranges and accepts only an operand represented by exactly one token. Consequently `('gone_') + suffix`, `prefix + ('_gone')` and a grouped interpolated-template operand all pass unnoticed. In the opposite direction, `'label_' + suffix === label` is falsely classified as a runtime-built code, while `('label_' + suffix) === label` passes. The agreement test can therefore pass on a runtime-built code and fail on an expression outside the approved slot grammar.
- New evidence relative to decided H3-R2-C4: the supplied regressions cover ungrouped `'gone_' + y` and grouping of a complete literal/logical expression. These probes exercise grouped concatenation operands and a comparison containing concatenation. The correction's new helper creates these discrepancies; this does not dispute the accepted boundary rule.
- All instances found: the same helper produces both discrepancies for every client slot key (`code`, `retry_kind`, `next_action`). Left and right grouped string operands and a grouped interpolated-template operand are affected. No current real-tree emission produces a finding; this is a defect in the new agreement gate on covered source inputs.

Reproduction (read-only against source; synthetic registry copies are under OUT):

```sh
python3 -B -I /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L1/slot_probe.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L1
```

Literal relevant output:

```text
control-concat | 'gone_' + suffix | ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
  slots=[(1, 'code', None)]
grouped-left-concat | ('gone_') + suffix | []
  slots=[]
grouped-right-concat | prefix + ('_gone') | []
  slots=[]
grouped-template-concat | (`gone_${x}`) + suffix | []
  slots=[]
comparison-with-concat | 'label_' + suffix === label | ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
  slots=[(1, 'code', None)]
control-comparison | ('label_' + suffix) === label | []
  slots=[]
Python leaves for equivalent grouped concatenation: [(1, None)]
Python leaves for equivalent comparison: []
all-key-instances | code: ('gone_') + suffix | []
all-key-instances | code: prefix + ('_gone') | []
all-key-instances | code: 'label_' + suffix === label | ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
all-key-instances | retry_kind: ('gone_') + suffix | []
all-key-instances | retry_kind: prefix + ('_gone') | []
all-key-instances | retry_kind: 'label_' + suffix === label | ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
all-key-instances | next_action: ('gone_') + suffix | []
all-key-instances | next_action: prefix + ('_gone') | []
all-key-instances | next_action: 'label_' + suffix === label | ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
real-tree clause_a: []
real-tree client_literals: []
real-tree documented: []
```

# H3-R3-L1-2 — The correction widens the closed logical-expression grammar to `??`

- Class: `spec-intent`, `behaviour-change`.
- Severity: MAJOR.
- Location: `tests/h3_registry_scan.py:545`, consumed at lines 586–601; repeated in the new prose at `docs/development.md:348` and the helper docstring at `tests/h3_registry_scan.py:552`.
- Expected: AC13's slot-expression paragraph names conditional and `or`/`and` expressions. The binding H3-R2-C4 instruction explicitly makes this a closed grammar: a leaf is the whole value, a `?:` branch, or an operand of `||` / `&&`, recursively through grouping. A `??` expression is none of those forms, and its interior string is outside that grammar. The expected clause-(a) result for each probe below is `[]`.
- Actual: `LOGICAL_PAIRS` additionally contains `('?', '?')`. It recursively checks nullish-coalescing operands and fails on their interior string, extending the accepted boundary without a contract amendment. The changed documentation repeats this extension instead of describing the approved rule.
- New evidence relative to decided H3-R2-C4: the correction instruction and its required regressions contain no `??` case. This is a newly introduced grammar branch in the correction diff, rather than a challenge to the decided exclusion of call arguments/subscripts/conditions.
- All instances found: the single shared `LOGICAL_PAIRS` definition widens all three client keys (`code`, `retry_kind`, `next_action`); the helper docstring and `docs/development.md` both state the widened rule. No separate implementation of this branch was found.

Reproduction: run the same `slot_probe.py` command above. Literal relevant output:

```text
control-logical | x || 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
  slots=[(1, 'code', 'gone_code')]
null-coalescing | x ?? 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
  slots=[(1, 'code', 'gone_code')]
all-key-instances | code: x ?? 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
all-key-instances | retry_kind: x ?? 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
all-key-instances | next_action: x ?? 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
```
