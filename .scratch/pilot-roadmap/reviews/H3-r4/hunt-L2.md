## SNN-RK-L2-1

- Class: hostile-input (C3), behaviour-change (C6)
- Severity: BLOCKER
- Location: `tests/h3_registry_scan.py:457`–`468` (`_js_template` substitution walk; consumed by `js_tokens`, `client_error_slots` and `js_literals`).
- Expected: H3 AC13(a) requires failure for each recognized unregistered error-object value, and AC12/AC13(b), constraint 38 require finding a quoted registered API code outside `registry.mjs`. The H3-R3-C4 correction says comments and regex literals do not change. Valid comments/regex literals within an interpolation must not introduce actual substitution braces or templates, and must not hide later source. `docs/development.md:334` promises that a template ends at its first backtick outside the substitution.
- Actual: `_js_template` treats braces, quotes and backticks inside comments and regular expressions as JavaScript syntax. An unmatched opening brace in such a comment/regex leaves a phantom brace on the stack. It then interprets the real closing backtick as a nested template opener and absorbs the rest of the file. Consequently **both agreement checks return empty lists** even though three later recognized slots contain unregistered codes and a later plain string repeats `csrf_required`.
- New evidence relative to decided H3-R3-C4: this is not the previously corrected nested-template case. Three cases below regress from `33a3ff2`: ordinary block/line comments and a regex inside an interpolation hide later code at the review head, while the correction base detects all later slots. Backtick-bearing comments and regex are sibling instances of the same missing lexical-context handling.

Reproduction:

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/probes-L2/hostile_probe.py
```

The probe creates only its own OUT fixtures, loads the real scanner, compares its slot results with the correction base, and runs `node --check` on every fixture. Each fixture appends this source after its template prefix:

```js
const e = {error: {code: 'gone_code', retry_kind: 'gone_retry', next_action: 'gone_action'}};
const registered = 'csrf_required';
```

Literal output for all five failing instances:

```text
block-brace: node=0; baseline_slots=[(2, 'code', 'gone_code'), (2, 'retry_kind', 'gone_retry'), (2, 'next_action', 'gone_action')]; head_slots=[]; clause_a=[]; client_literals=[]
block-backtick: node=0; baseline_slots=[]; head_slots=[]; clause_a=[]; client_literals=[]
line-brace: node=0; baseline_slots=[(3, 'code', 'gone_code'), (3, 'retry_kind', 'gone_retry'), (3, 'next_action', 'gone_action')]; head_slots=[]; clause_a=[]; client_literals=[]
regex-brace: node=0; baseline_slots=[(2, 'code', 'gone_code'), (2, 'retry_kind', 'gone_retry'), (2, 'next_action', 'gone_action')]; head_slots=[]; clause_a=[]; client_literals=[]
regex-backtick: node=0; baseline_slots=[]; head_slots=[]; clause_a=[]; client_literals=[]
```

All instances found in the scoped lexical class are:

| Probe | Template prefix |
|---|---|
| block-brace | ``const display = `label_${/* { */ suffix}`;`` |
| block-backtick | ``const display = `label_${/* ` */ suffix}`;`` |
| line-brace | ``const display = `label_${// {`` followed by newline and ``suffix}`;`` |
| regex-brace | ``const display = `label_${/{/.source}`;`` |
| regex-backtick | ``const display = `label_${/`/.source}`;`` |

The shared lexer makes the same failure reachable for every client module examined by `client_literals`; in `api.mjs` it additionally hides each of the three slot kinds, with quoted or unquoted keys. No instance currently occurs in the six tracked client modules; these are valid synthetic future edits the agreement gate is required to detect.

Additional probes run (no further candidates): `template_probe.py` exercises the same contexts in the code slot itself, a normal template control, and mixed CJK/Latin/accented nested templates. `hostile_probe.py` also exercises NFC/NFD accents, full-width forms, case-fold-sensitive characters, empty/whitespace and exclusion/negation strings, whole-code versus fragments in both directions including CJK adjacency, exact key boundaries, escaped registered literals, 10,000 grouping levels, 10,000 nested templates, a one-million-character code string, a 5,000-digit integer and a 5,000-digit Unicode escape. All complete without traceback. Long paths and abbreviated CLI flags do not enter the authorized changed lexer/slot-walk paths.
