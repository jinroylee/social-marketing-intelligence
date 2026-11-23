# H3-R5-L2-1 — Client subtraction detection confuses postfix updates and operand endings

- Class: `hostile-input`.
- Proposed severity: **MAJOR**.
- Locations: `tests/h3_registry_scan.py:771` (`_top_level`), `tests/h3_registry_scan.py:701`–`:708` (`_ends_operand`); the recursive concatenation consumer is `:805`–`:809`.
- Input status: **synthetic**, valid ES modules, using the actual tracked registry definitions and the actual `clause_a` scanner at HEAD. A tracked-file search found no corresponding expression in the real client files; real-tree `clause_a` and `client_literals` both return zero findings.

Expected: AC13(a), constraint 35, and binding H3-R3-C1 / H3-R4-C1 require a string concatenation at each client slot leaf, including a grouped nested concatenation, to fail once as `API slot builds a code at run time`. Binding H3-R4-C3 requires an outer binary subtraction to yield no leaf; subtraction follows JavaScript left associativity. The same behavior is documented in `docs/development.md:348`. A postfix `--` is an update operator rather than binary subtraction, and an operand ending in postfix `++`, a valid numeric literal such as `1.`, or a regex literal can precede a binary subtraction.

Actual: the new operator scan checks each punct `-` in isolation. It mistakes the first character of postfix `x--` for binary subtraction, discards the earlier `+`, and silently accepts the string expression `'gone_' + x--`. The grouped equivalent is correctly rejected. Conversely, it does not recognize the binary subtraction after `x++`, `1.`, or `/x/`, and incorrectly rejects a numeric outer expression as a built string. Numeric literals are split into character tokens, regex tokens are omitted by the lexer, and `_ends_operand` sees only the immediately preceding retained token. The mismatch is in the correction itself; these are new update/numeric/regex operand probes, not a request to change the decided logical-leaf rules or the numeric-operator exclusion.

Reproduction (writes only this lens's isolated OUT directory; Python bytecode disabled; Node validates each fixture and executes it to confirm `typeof`; the script invokes real `clause_a` with copied real registry modules):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/probes-L2/operator_probe.py /Users/makinarocks/smi-h2/sources/review/6dda7b8d90b549c4bcc5800755aba047/tree | sed -n '1,12p'
```

Literal output:

```text
code: 'gone_' + x-- | node_check=0 typeof=string | expected=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time'] actual=[]
code: 'gone_' + (x--) | node_check=0 typeof=string | expected=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time'] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: ('gone_' + x--) + y | node_check=0 typeof=string | expected=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time'] actual=[]
code: 'gone_' + x++ - y | node_check=0 typeof=number | expected=[] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: ('gone_' + x++) - y | node_check=0 typeof=number | expected=[] actual=[]
code: 'gone_' + 1. - y | node_check=0 typeof=number | expected=[] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: 'gone_' + (1.) - y | node_check=0 typeof=number | expected=[] actual=[]
code: 'gone_' + /x/ - y | node_check=0 typeof=number | expected=[] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: 'gone_' + (/x/) - y | node_check=0 typeof=number | expected=[] actual=[]
code: 'gone_' + x - y | node_check=0 typeof=number | expected=[] actual=[]
code: 'gone_' + --x | node_check=0 typeof=string | expected=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time'] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: x-- + 'gone_' | node_check=0 typeof=string | expected=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time'] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
```

All instances found: each of the five mismatching expressions above (`'gone_' + x--`, `('gone_' + x--) + y`, `'gone_' + x++ - y`, `'gone_' + 1. - y`, `'gone_' + /x/ - y`) has the same result at **all three keys** `code`, `retry_kind`, and `next_action`. The probe runs 36 rows covering those instances and grouping/update/subtraction controls; the complete literal output is `probes-L2/operator-output.txt`. The nested concatenation miss reaches `_concatenation_line` as well as the whole-slot walk, because both call `_top_level`. No additional source location implements this operator test. The existing new regression row `code: x-- + 'gone_'` passes even when `x--` is misread as subtraction: a later `+` still exposes the string, so that row does not establish correct decrement recognition.

## Additional probes run

`python3 -B OUT/probes-L2/coverage_probe.py <source>` (actual absolute paths are embedded in the saved script and outputs):

- Whole-token fragment rejection in both directions; CJK/Latin attachment; NFC/NFD paths; full-width forms; case variants; Turkish dotted I; sharp S; empty, whitespace, punctuation and emoji; exclusion and negation text. Results matched the contract's closed grammar.
- Abbreviated vs complete flags; a 5,004-character path; traversal outside root; a 5,000-digit integer in a documented call; 10,000 levels of documented-call parentheses. No traceback.
- Python `+` chains, grouped client concatenation chains and nested substituted templates at depths 3,000 and 12,000. All expected leaves/tokens returned without recursion failure.
- Template comments ending in LF/U+2028/U+2029 and Unicode identifier terminal marks were explored but are **not candidates**, given the explicit correction rule to retain the existing LF comment scanner and the contract's non-ASCII-identifier exclusion.
- Real-tree `clause_a` and `client_literals`: zero findings. Source tracked status stayed clean.

Probe artifacts: `probes-L2/operator_probe.py`, `probes-L2/operator-output.txt`, `probes-L2/coverage_probe.py`, `probes-L2/coverage-output.txt`. No database, network/provider, full-suite or source-writing check was run. The staged full-suite log reports 4,028 passed; the staged check record has only the previously decided protected/helper diagnostics.
