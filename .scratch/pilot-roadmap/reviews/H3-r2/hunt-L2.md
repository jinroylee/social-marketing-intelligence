# H3-R2-L2-1 — Wrong-type `project` crashes console-script resolution

- Class: hostile-input. Severity: BLOCKER.
- Location: `tools/docs_freshness.py:939` (within the corrected `Corpus.console_script`).
- Expected: H3 contract AC5 and constraint 5 require no traceback for any input. Under AC4 Command, a `smi-ingest` declaration that does not exist does not resolve and gives `Missing command in docs/x.md:1: "smi-ingest"`, exit 1.
- Actual: valid TOML with `project` bound to an integer, list or string raises uncaught `AttributeError` at the chained `.get`; `run()` does not return. The scalar `scripts` control is handled correctly.
- Scope: sibling hostile configuration input of the C3 correction to console-script target resolution. This is new evidence beyond the decided target-definition inputs; it does not challenge constraint 45.
- Reproduction command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/l2-probes/probe.py`. The script creates tracked synthetic Git trees outside source, writes `docs/x.md` containing the span `smi-ingest`, and invokes the real `run(root)`. Its first section prints:

```text
TOML shape probes:
'project = 1\n' AttributeError: 'int' object has no attribute 'get'
'project = []\n' AttributeError: 'list' object has no attribute 'get'
'project = "bad"\n' AttributeError: 'str' object has no attribute 'get'
'[project]\nscripts = 1\n' (['Missing command in docs/x.md:1: "smi-ingest"'], 1)
```

- All instances found: the same read is shared by both `smi-ingest` and `smi-review`, whether examined inline or in a shell fence; the three nonmapping `project` types above fail at this one site.

# H3-R2-L2-2 — Escaped quoted JavaScript keys bypass the corrected emission scan

- Class: text-unicode, hostile-input. Severity: MAJOR.
- Location: `tests/h3_registry_scan.py:511`; decoding origin at `:441`.
- Expected: H3 contract AC13(a)'s API slot table checks the values of error-object keys `code`, `retry_kind` and `next_action` in `static/client/api.mjs`. C10's binding correction includes quoted keys with exactly those string values. A JavaScript string key written using a Unicode or hexadecimal escape has that same value and must be checked.
- Actual: `js_tokens` removes the backslash rather than decoding escapes, so the corrected key comparison sees `u0063ode` instead of `code`. Each escaped-key unregistered emission passes `clause_a` with no finding.
- New evidence relative to decided C10: ordinary quoted keys are now caught; semantically identical escaped quoted keys are still missed. This tests the correction's input handling, without requesting a different slot table.
- Reproduction: the same `probe.py` command above copies only the five real registry files into a synthetic root, writes each shown statement into that root's `src/smi_review/static/client/api.mjs`, and invokes the real slot scanner and `clause_a`. Literal output:

```text
JavaScript escaped object-key probes:
export const probe = {'code': 'gone_code'}; slots= [(1, 'code', 'gone_code')] clause_a= ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
export const probe = {'\u0063ode': 'gone_code'}; slots= [] clause_a= []
export const probe = {'\x63ode': 'gone_code'}; slots= [] clause_a= []
export const probe = {'retry_kind': 'gone_code'}; slots= [(1, 'retry_kind', 'gone_code')] clause_a= ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
export const probe = {'\u0072etry_kind': 'gone_code'}; slots= [] clause_a= []
export const probe = {'\x72etry_kind': 'gone_code'}; slots= [] clause_a= []
export const probe = {'next_action': 'gone_code'}; slots= [(1, 'next_action', 'gone_code')] clause_a= ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
export const probe = {'\u006eext_action': 'gone_code'}; slots= [] clause_a= []
export const probe = {'\x6eext_action': 'gone_code'}; slots= [] clause_a= []
```

The runtime meaning of the Unicode-escaped keys was independently checked with:

```sh
node --input-type=module -e 'console.log(JSON.stringify(Object.keys({"\u0063ode": "gone_code", "\u0072etry_kind": "gone_code", "\u006eext_action": "gone_code"})))'
```

Literal output:

```text
["code","retry_kind","next_action"]
```

- All instances found: all three key names, with both `\uXXXX` and `\xXX` escapes, in the `api.mjs` clause-(a) scan. They share the same string-decoding and slot-selection sites.

# H3-R2-L2-3 — Documented code-list collection still uses a conflicting span grammar

- Class: text-unicode, hostile-input. Severity: MAJOR.
- Location: `tests/h3_registry_scan.py:599` in corrected `documented_lists`.
- Expected: AC13(e), constraint 39 and R60 require the documented list to equal the registry's code-span texts. AC2(a) requires equal-length backtick delimiters and permits spans across lines inside one block. The C12 correction adopts AC2(a) for marker containment; the contents of the resulting regions must follow that same definition.
- Actual: the region collector still uses an independent per-line regex. A region whose two purported codes each have a one-backtick opening and a two-backtick closing contains no AC2 spans, but passes agreement as the complete ingestion wait-code list. Conversely, the same two valid code spans split across lines are rejected as an empty list.
- New evidence relative to decided C12: the correction now ignores marker-looking lines inside multiline spans. These probes instead exercise span collection within a real marked region: unequal delimiter lengths yield false success, and valid multiline code spans yield false failure.
- Reproduction: the same `probe.py` command invokes the real `parse_markdown` and `documented` on each synthetic `docs/x.md`. Between `<!-- registry: ingestion-wait-codes -->` and `<!-- /registry -->`, the unequal-delimiter case has the literal lines below (a blank line separates their blocks):

```text
`provider_pending``

`provider_operation_ambiguous``
```

The valid multiline case has:

```text
`
provider_pending
`

`
provider_operation_ambiguous
`
```

Literal output from the run (set iteration order is incidental):

```text
Documented-list delimiter probes:
control AC2 spans= ['provider_pending', 'provider_operation_ambiguous'] documented= ([('docs/x.md', 'ingestion-wait-codes', 1, frozenset({'provider_operation_ambiguous', 'provider_pending'}))], [])
unequal-delimiters AC2 spans= [] documented= ([('docs/x.md', 'ingestion-wait-codes', 1, frozenset({'provider_operation_ambiguous', 'provider_pending'}))], [])
multiline-valid AC2 spans= ['provider_pending', 'provider_operation_ambiguous'] documented= ([('docs/x.md', 'ingestion-wait-codes', 1, frozenset())], ["docs/x.md:1: ingestion-wait-codes list misses ['provider_operation_ambiguous', 'provider_pending']"])
```

- All instances found: unequal opening/closing lengths and valid multiline spans in the one shared documented-list collector; it is used for all eleven supported registry/subset markers and all checked documents.

Additional DB-free probes in `l2-probes/probe.py`: CJK-attached Latin tokens versus whole-token resolution; Latin fragments; NFC/NFD accent distinctions; case folding; ignored non-ASCII/emoji/whitespace spans; 5,000-digit Python integer and 10,000-level nested Python corpus; 1,100-class inheritance; an entry named `scripts/build-tool.py` with the abbreviated flag `--en`. The last three corpus/entry controls return normally and the abbreviation is rejected. No source-tree files were written; no database, provider, or full-suite run was used.
