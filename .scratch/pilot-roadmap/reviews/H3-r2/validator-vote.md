# H3 round 2 — validator vote (blind third voter)

Review head `0d769533173303fda8db56deea750ebb835573f8` (activation: `pwd` = managed validator tree, `git rev-parse HEAD` = pinned SHA, `git branch --show-current` = empty/detached).
All probes are DB-free. They import the pinned scanner or freshness module from the read-only tree and write fixtures only under `OUT/probes/`. Probe scripts: `OUT/probes/c1.py`, `OUT/probes/c2.py`, `OUT/probes/c3b.py`, `OUT/probes/c34.py` (OUT = this directory). I did not rerun the full suite. The staged record shows 3882 passed.

How I chose severity: BLOCKER = the AC fails on the real tree, on a contract row's own input, or the check fails. MAJOR = an AC or row rule gives a wrong result on a reachable input that the contract text covers but no row exercises. MINOR = the same, but the input is rare or hostile.

Root causes: C1, C2, C3 and C4 have four different root causes. C3 and C4 are in the same JS scanner but in different layers (string decoding versus slot-expression grammar). Each candidate has its own instruction below.

---

## C1 — Marked registry-list contents ignore the AC2 span grammar

**Vote: REAL — MAJOR** (own_repro = true)

Evidence (`python3 -B -I OUT/probes/c1.py <tree> OUT/probes/c1-fixture`, region `ingestion-wait-codes`, real registries copied):
```text
ctl_unknown_1line | AC2 spans: [(2,'provider_pending'),(2,'provider_operation_ambiguous'),(3,'v_gone')] | findings: ["docs/ctl_unknown_1line.md:3: 'v_gone' is not a code of ingestion-wait-codes"]
multiline_unknown | AC2 spans: [... (3, 'v_ gone')] | findings: []
unequal_only      | AC2 spans: [] | findings: []
unequal_extra     | AC2 spans: [(2,..),(2,..)] | findings: ["docs/unequal_extra.md:3: 'v_gone' is not a code of ingestion-wait-codes"]
escaped_extra     | AC2 spans: [(2,..),(2,..)] | findings: ["docs/escaped_extra.md:3: 'v_gone\\\\' is not a code of ingestion-wait-codes"]
real tree findings: []
```
Cause: `tests/h3_registry_scan.py:599-600`. `documented_lists` gets the AC2 spans from `parse_markdown` (`:567`) but uses them only to suppress markers (`:580`). It collects the list contents with its own per-line regex `(`+)(.+?)\1`. That regex has no multiline spans and no equal-length closing rule (it matches the prefix of a longer run), and it ignores escaping. Two errors follow. A multiline unknown code passes silently. A region of only unequal-delimiter "codes" (zero AC2 spans) passes as a complete list. Escaped or unequal backticks cause false failures. One site serves all 11 markers.

Severity: AC13 says "A documented list is the set of code-span texts between `<!-- registry: <name> -->` and `<!-- /registry -->`. Each code span in the region is a code of the named registry or subset" (also constraint 39). In this contract a "code span" is the AC2(a) span: "A span opens and closes with backtick strings of equal length … When a span continues on the next line … the lines are joined with one space". R14 adds that escaped backticks open no span. The input is reachable, because an editor that wraps lines can split a span inside a list. But it is synthetic for this repository: the real tree and rows R57–R60/R96/R144 pass. That makes it MAJOR, not BLOCKER. Not decided: round-1 C12 scope was marker suppression only ("Scope: `documented_lists` only", behaviour about marker lines).

### CORRECTION INSTRUCTION (C1)
- Behaviour (binding: AC13 marker/list paragraph, constraint 16, constraint 39, AC2(a), R14, R60). In `documented_lists` (`tests/h3_registry_scan.py`), a region's entries are exactly the AC2(a) spans that `freshness().parse_markdown(text)` already returns, where opening-marker line < `Span.line` < closing-marker line. Each entry is `(span.line, span.text.strip())` and is reported at `Span.line`. Delete the per-line `re.finditer(r'(`+)(.+?)\1', line)` collection. Marker detection, the C12 rule (`inside_spans`), the nested/unclosed/unknown-marker findings and the messages in `documented` do not change.
- Non-binding: keep the existing `.strip()`. Leave the separate `FENCE` handling of `documented_lists` as it is (it is outside this class). Spans in fenced blocks are already excluded by `parse_markdown`.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r2_c1_marked_list_entries_are_ac2_code_spans`. Parametrize `_document(tmp_path, '<!-- registry: ingestion-wait-codes -->\n' + body + '<!-- /registry -->\n')`:
  - `body = WAITS + '`gone_\nwait`\n'` → `[Finding('docs/x.md', 4, "'gone_ wait' is not a code of ingestion-wait-codes")]`
  - `body = '`\nprovider_pending\n`\n`provider_operation_ambiguous`\n'` → `[]`
  - `body = WAITS + '\\`gone_wait\\`\n'` → `[]`
  - `body = WAITS + '`gone_wait``\n'` → `[]`
  - `body = '`provider_pending``\n\n`provider_operation_ambiguous``\n'` → `[Finding('docs/x.md', 1, "ingestion-wait-codes list misses ['provider_operation_ambiguous', 'provider_pending']")]`
  - control `body = WAITS + '`gone_wait`\n'` → `[Finding('docs/x.md', 4, "'gone_wait' is not a code of ingestion-wait-codes")]`
- Scope: `documented_lists` only. Do not change `tools/docs_freshness.py`, `MARKERS` or the marker grammar. The existing R60, R96, R144 and C11/C12 tests must still pass, and the real tree must still give `documented(ROOT)[1] == []`.

---

## C2 — Wrong-type `project` in `pyproject.toml` crashes console-script resolution

**Vote: REAL — MAJOR** (own_repro = true)

Evidence (`python3 -B -I OUT/probes/c2.py <tree> OUT/probes/c2-trees`: a synthetic Git tree with `docs/x.md` = ``Run `smi-ingest` now.`` and the real `run(root)`):
```text
'project = 1\n' UNCAUGHT AttributeError 'int' object has no attribute 'get'
'project = []\n' UNCAUGHT AttributeError 'list' object has no attribute 'get'
'project = "bad"\n' UNCAUGHT AttributeError 'str' object has no attribute 'get'
'[project]\nscripts = 1\n' (['Missing command in docs/x.md:1: "smi-ingest"'], 1)
'[project.scripts]\n' (['Missing command in docs/x.md:1: "smi-ingest"'], 1)
```
Cause: `tools/docs_freshness.py:939`, `tomllib.loads(text).get('project', {}).get('scripts', {})`. The `except` catches only decode errors. Neither `run()` (`:1596`), `main()` nor `tools/check_docs.py` catches `AttributeError`, so a traceback prints. This is the only TOML site of this shape: the allowlist reader at `:221` checks types. The line was already present at round 1 (`526e1f8:823`) and is in the H3 product diff.

Severity: AC5 says "No traceback is printed for any input", and constraint 5 says "No input gives a traceback". Under AC4 Command, an undeclared script gives `Missing command`. The input is valid TOML that the check reads directly, so it is reachable through a standalone `tools/docs_freshness.py` run while the file is being edited. But it is synthetic: the real `pyproject.toml` is valid, and every row passes. That makes it MAJOR, not BLOCKER.

### CORRECTION INSTRUCTION (C2)
- Behaviour (binding: AC5, constraint 5, AC4 Command "declared in `[project.scripts]`"). In `Corpus.console_script`, the script counts as not declared and the function returns `None` when `project` is not a table or `scripts` is not a table. The span then gives `Missing command in <doc>:<line>: "<whole span>"`, exit 1, and no traceback.
- Non-binding: also catch `MemoryError` as `read_allowlist` does.
- Failing regression test to commit first: `tests/test_h3_docs_freshness.py::test_h3r2_c2_non_table_project_is_an_undeclared_script`. Parametrize over `pyproject.toml` text `'project = 1\n'`, `'project = []\n'`, `'project = "bad"\n'` and control `'[project]\nscripts = 1\n'`. `doc_lines(tmp_path, '`smi-ingest`\n', {'pyproject.toml': text}) == [missing('command', 'smi-ingest')]`, and the call returns normally.
- Scope: `Corpus.console_script` only. The constraint 45 target rule (R150–R153) does not change. `tools/docs_freshness.py` is a protected path (constraints 19/20), so the edit needs the product owner's exact approval.

---

## C3 — Escaped JavaScript strings are not decoded, so escaped keys and literals bypass the client scans

**Vote: REAL — MINOR** (own_repro = true)

Evidence (`python3 -B -I OUT/probes/c3b.py <tree> OUT/probes/c34-fixture`: real registries plus a synthetic `api.mjs`. Backslashes are built with `chr(92)`. The plain-key control in `c34.py` gives the finding):
```text
plain key   "{'code': 'v_gone'}"            | clause_a: ["…/api.mjs:1: unregistered API code 'v_gone'"]
u-escape    "{'\\u0063ode': 'v_gone'}"      | slots: [] | clause_a: []
x-escape    "{'\\x72etry_kind': 'v_gone'}"  | slots: [] | clause_a: []
u-brace     "{'\\u{6e}ext_action': 'v_gone'}" | slots: [] | clause_a: []
u-escape identifier key "{\\u0063ode: 'v_gone'}" | slots: [] | clause_a: []
AC12 escaped literal: []      (js_literals on '\x63onfiguration-required'; the plain control yields it)
node: Object.keys({"\x72etry_kind":2,"\u{6e}ext_action":3}) → "retry_kind","next_action"
```
Cause: `tests/h3_registry_scan.py:441`, `re.sub(r'\\(.)', r'\1', raw)`. This drops the backslash and does not decode escapes. `js_tokens` feeds both `client_error_slots` (clause a) and `js_literals`/`client_literals` (AC12, constraint 38), so both layers miss an escaped key or literal.

Severity: AC13(a) checks "the value of the key `code` … of an error object in `static/client/api.mjs`", and AC12/constraint 38 checks "a quoted string … that equals an API error code". An escaped key or string has that value at run time. The input is reachable but rare and hostile (no real client file uses escapes in these strings), so MINOR.

### CORRECTION INSTRUCTION (C3)
- Behaviour (binding: AC13(a) slot table, AC12 client rule, constraint 38). `js_tokens` yields a string or plain-template token's value decoded as JavaScript decodes it: `\xHH`, `\uHHHH`, `\u{H…}`, `\n \r \t \b \f \v \0`, a backslash before a line terminator gives nothing, and any other `\c` gives `c`. Then `client_error_slots` recognizes `'code'` as key `code`, and `js_literals` reports a decoded literal equal to an API code.
- Non-binding: decode `\uXXXX` / `\u{…}` escapes in identifier tokens too (`{code: …}` is key `code`).
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r2_c3_escaped_client_strings_are_decoded`.
  - (a) `root = copy_tree(tmp_path, 'src/smi_review/api')`. Parametrize over the keys `'\\u0063ode'`, `'\\x72etry_kind'`, `'\\u{6e}ext_action'` (Python source text with a literal backslash). `line = append(root, f'{scan.CLIENT}/api.mjs', "const e = {error: {'<key>': 'gone_code'}};")`. Expected: `scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', line, "unregistered API code 'gone_code'")]`.
  - (b) `list(scan.js_literals("const q = '\\x63onfiguration-required';", scan.codes('api'))) == [(1, 'configuration-required')]`.
- Scope: string-value decoding in `js_tokens` only. Comment, regex-literal and template-substitution handling, the C10 key rule and the slot walk do not change. This intentionally extends the AC12 layer: round-1 C10's "`js_literals` unchanged" limit applied to C10, not to this class. The real tree must still pass `clause_a`, `client_literals` and the registry equality test.

---

## C4 — Client slot walk checks strings that are outside the slot-expression boundary

**Vote: REAL — MINOR** (own_repro = true)

Evidence (`python3 -B -I OUT/probes/c34.py <tree> OUT/probes/c34-fixture`, real `clause_a`):
```text
call arg            "{code: classify('transport-label')}"        | clause_a: ["…/api.mjs:1: unregistered API code 'transport-label'"]
quoted key call arg "{'retry_kind': pick('transport-label')}"    | clause_a: ["…/api.mjs:1: unregistered API code 'transport-label'"]
subscript           "{next_action: table['transport-label']}"    | clause_a: ["…/api.mjs:1: unregistered API code 'transport-label'"]
grouped or (in)     "{code: (x || 'v_gone')}"                    | clause_a: ["…: unregistered API code 'v_gone'"]   (correct)
conditional (in)    "{code: x ? 'v_gone' : y}"                   | clause_a: ["…: unregistered API code 'v_gone'"]   (correct)
```
Cause: `tests/h3_registry_scan.py:516-530`. `client_error_slots` tracks nesting depth only to find the end of the value, and yields every string token at any depth: call arguments, subscripts, array or object elements and ternary conditions. The Python counterpart `leaves` (`:114`) applies the closed grammar correctly. The real `api.mjs` uses names (`ERROR.UNAVAILABLE`) and passes.

Severity: AC13 says "In a slot, the checked literals are the slot expression and the string leaves of conditional expressions and of `or`/`and` expressions in it … Outside the boundary: … values from names, calls and `getattr`" (constraint 35 agrees). The result is a false clause-(a) failure on a reachable but uncommon future client edit, which is visible and not silent. So MINOR.

### CORRECTION INSTRUCTION (C4)
- Behaviour (binding: AC13 slot-expression rule, constraint 35). `client_error_slots` yields a value only for a leaf of the slot value under the same closed grammar that `leaves` applies to Python. A leaf is the whole value, a `?:` branch (not its condition), or an operand of `||` / `&&`, recursively, through parentheses that only group. A template string with a substitution in a leaf position yields `None`. A string inside a call's arguments, a subscript, an array or object literal, or a member access, or used as a ternary condition, is not yielded. Key recognition (C10) and the end-of-value rule do not change.
- Non-binding: treat `??` like `||`. A string `+` concatenation in a leaf position yields `None` (AC13: "a string concatenation in a slot fails"). Today it yields the string part.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r2_c4_only_slot_leaves_of_client_error_objects_are_checked`. Use `root = copy_tree(tmp_path, 'src/smi_review/api')` and `line = append(root, f'{scan.CLIENT}/api.mjs', 'const e = {error: {<entry>}};')`:
  - entries `code: classify('transport-label')`, `'retry_kind': pick('transport-label')`, `next_action: table['transport-label']`, `code: kind === 'transport-label' ? ERROR.UNAVAILABLE : ERROR.UNAVAILABLE` → `scan.clause_a(root, []) == []`
  - entries `code: (x || 'gone_code')` and `code: x ? 'gone_code' : ERROR.UNAVAILABLE` → `[scan.Finding(f'{scan.CLIENT}/api.mjs', line, "unregistered API code 'gone_code'")]`
- Scope: `client_error_slots` only. Do not change `js_tokens` (C3 owns that), `leaves` or the Python slot functions. The C10 test and the real-tree `clause_a` must still pass.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
