## H3-R5-L4-1 — Non-subtraction minus characters suppress client concatenation checks

- Class: `registry-drift`; severity: **BLOCKER** (AC13(a) fails).
- Location: `tests/h3_registry_scan.py:771` (classification), `:776`–`:778` (removes earlier concatenation operators / marks the range numeric), and `:842` (drops the range). Documentation: `docs/development.md:348`.
- Expected: AC13(a), constraint 35 and the required behavior of H3-R4-C1 require a string concatenation at a client slot leaf to fail with `API slot builds a code at run time`. The changed documentation at `docs/development.md:348` also promises this and limits subtraction exclusion to a **binary** `-`. H3-R4-C3 excludes actual subtraction, shifts and bitwise operations. A postfix decrement (`x--`) and a signed exponent (`1e-3`) contain no binary subtraction operator; concatenating either to a string still produces a string.
- Actual: `_top_level` sees the first character of postfix `--`, or the exponent's `-`, after a token that `_ends_operand` accepts. It records a binary subtraction. The resulting numeric flag drops the slot, or discards the earlier string operand from a longer chain. `clause_a` consequently passes a code built at run time. Adding parentheses only around `x--` or `1e-3` restores the required finding.
- Input reachability: **synthetic** valid JavaScript in a synthetic `src/smi_review/static/client/api.mjs` with the real registry modules copied. No postfix decrement or negative exponent occurs in the real client files today (`git grep -n -E '[[:alnum:]_](--|e-[0-9]|E-[0-9])' -- src/smi_review/static/client` returned no matches). This is a regression of the guard on inputs its closed concatenation grammar covers.
- New evidence relative to the decided H3-R4-C3 finding: this concerns characters belonging to a postfix operator or number token, rather than changing the decided behavior of an actual binary subtraction. Both inputs gave the required concatenation finding at `b6742de`; both now silently pass.

Reproduction command (read-only source; fixture and script are under this lens's isolated output directory):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/probes-L4/probe.py
```

Literal output for the reproductions and controls:

```text
postfix-code node-check=0 node={"type":"string","value":"gone_2"} slots=[] clause_a=[]
postfix-retry node-check=0 node={"type":"string","value":"gone_2"} slots=[] clause_a=[]
postfix-action node-check=0 node={"type":"string","value":"gone_2"} slots=[] clause_a=[]
postfix-chain node-check=0 node={"type":"string","value":"gone_23"} slots=[] clause_a=[]
postfix-ternary node-check=0 node={"type":"string","value":"gone_2"} slots=[] clause_a=[]
postfix-or node-check=0 node={"type":"string","value":"gone_2"} slots=[] clause_a=[]
postfix-nested node-check=0 node={"type":"string","value":"gone_23"} slots=[] clause_a=[]
exponent-lower node-check=0 node={"type":"string","value":"gone_0.001"} slots=[] clause_a=[]
exponent-upper node-check=0 node={"type":"string","value":"gone_0.001"} slots=[] clause_a=[]
exponent-decimal node-check=0 node={"type":"string","value":"gone_0.0001"} slots=[] clause_a=[]
exponent-chain node-check=0 node={"type":"string","value":"gone_0.00153"} slots=[] clause_a=[]
control-postfix-grouped node-check=0 node={"type":"string","value":"gone_2"} slots=[(2, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
control-exponent-grouped node-check=0 node={"type":"string","value":"gone_0.001"} slots=[(2, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
control-prefix-decrement node-check=0 node={"type":"string","value":"gone_1"} slots=[(2, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
control-subtraction node-check=0 node={"type":"number","value":null} slots=[] clause_a=[]
```

All instances found: one shared classification site affects all three keys (`code`, `retry_kind`, `next_action`), direct leaves, logical and ternary leaves, nested/grouped concatenations, and continued chains. The script exercises postfix `x--`, `1e-3`, `1E-3`, `.1e-3` and `1.5e-3`; grouping the entire concatenation still fails because only grouping the non-subtraction operand avoids misclassification.

Other probes completed: all 171 distinct registered values were searched individually with `git grep` across tracked `src`, `tools`, `docs` and `tests` (284 matching files); real-tree `clause_a`, `python_literals`, `client_literals` and documented-list findings were empty; every tracked `AGENTS.md` had its relative `CLAUDE.md -> AGENTS.md` symlink; generator stdout equaled the checked module; `python3 -B tools/check_docs.py` passed both installed and freshness checks. Staged full-suite log records 4028 passed and the staged check record contains only the expected approval diagnostics. A focused pytest attempt could not start because the default Python interpreter has no `pytest` module; no database test or full-suite rerun was attempted.

### Checks

Exact focused pytest command previously attempted (not rerun):

```sh
python3 -B -m pytest tests/test_h3_registries.py -k h3r4 -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/probes-L4/pytest-temp -q
```

Retained literal launch-error output (exit code 1):

```text
/opt/homebrew/opt/python@3.14/bin/python3.14: No module named pytest
```
