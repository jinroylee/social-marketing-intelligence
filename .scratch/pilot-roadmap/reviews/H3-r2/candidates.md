# H3 round-2 candidates

Review HEAD: `0d769533173303fda8db56deea750ebb835573f8`. Correction range: `526e1f8..HEAD`. Ticket baseline: `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`.

Duplicates are merged by defect class. The decided behavior in constraints 45/46 and R150–R153 is not challenged. No votes appear in this file.

---

# C1 — Marked registry-list collection disagrees with the AC2 span grammar

- Lenses: L1, L2, L3, L4
- Tag(s): spec-intent; test-gap; text-unicode; hostile-input; composition-order; behaviour-change; registry-drift
- Proposed severity: BLOCKER
- File:line: `tests/h3_registry_scan.py:567,580,598-600`
- PRE-EXISTING: no

Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` exited 128: the path exists at HEAD but not at that baseline. The relevant checker is new in H3.

Expected behavior, actual behavior, all observed instances, scope connection, and reproductions (commands and outputs retained verbatim) follow.

# SNN-R2-L1-1 — Marked-list code-span extraction still disagrees with AC2

- Location at pinned HEAD: `tests/h3_registry_scan.py:598-600` (`documented_lists`).
- Expected: H3 requirement 3; contract AC13(e), AC13's definition of the documented list, constraint 39 and R60/R144 require each code-span text inside a marked region to belong to its registry. AC2(a) defines multiline spans, equal-length delimiters and escaped openings. A complete wait-code list plus a multiline span containing `future_code` must fail at `docs/x.md:4`. Text with no closing delimiter of equal length, or with an escaped opening backtick, is not a span and must not create an extra listed code.
- Actual: the correction reuses `parse_markdown` only to suppress markers on covered lines. Contents of a live marked region still use a separate per-line regex. It drops the entire multiline `future_code` span, returning no agreement finding, and recognizes two non-span forms as codes, rejecting otherwise complete lists.
- New evidence relative to decided H3-R1-C12: that finding exercised marker-looking text inside a multiline span. These probes exercise the **contents** of a marked list, including a multiline code span and mismatched/escaped delimiters; they show an uncorrected sibling use of the same span semantics. The new tests test marker suppression only.
- All instances found: this one extractor supplies every registry/subset in `MARKERS` and all checked document locations. Reproduced forms are multiline omission, unequal delimiter false positive and escaped-opening false positive. No additional extractor implementing this class was found in the correction diff.

Reproduction (script retained beside this report; it imports the pinned scanner, copies only the five tracked registry definitions into an output-directory fixture and calls the real agreement check):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/l1-repro.py
```

Literal relevant output:

```text
single-line control parsed spans: [(2, 'provider_pending'), (3, 'provider_operation_ambiguous'), (4, 'future_code')]
single-line control agreement findings: ["docs/x.md:4: 'future_code' is not a code of ingestion-wait-codes"]
multiline parsed spans: [(2, 'provider_pending'), (3, 'provider_operation_ambiguous'), (4, 'future_code')]
multiline agreement findings: []
unequal delimiters parsed spans: [(2, 'provider_pending'), (3, 'provider_operation_ambiguous')]
unequal delimiters agreement findings: ["docs/x.md:4: '`future_code' is not a code of ingestion-wait-codes"]
escaped opener parsed spans: [(2, 'provider_pending'), (3, 'provider_operation_ambiguous')]
escaped opener agreement findings: ["docs/x.md:4: 'future_code' is not a code of ingestion-wait-codes"]
```

# H3-R2-L2-3 — Documented code-list collection still uses a conflicting span grammar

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

# H3-R2-L3-1 — Multiline registry entries disappear after the C12 marker correction

- Location: `tests/h3_registry_scan.py:567`, `:580`, `:599-600`.
- Expected: AC13 requires the documented list to be the set of **code-span texts** in the marked region, and every span must be a code of its named registry. AC2(a) permits code spans across lines and joins their content with spaces. The C12 correction must ignore a marker-looking line inside such a span; it must still check that span's text as a list entry when it lies inside an existing registry region.
- Actual: `parse_markdown` supplies the complete multiline span at line 567, but only its covered lines are used. Value extraction at lines 599–600 still searches one line at a time. Consequently a complete wait-code list plus an invalid multiline span passes. In the correction-specific case, a multiline span containing a marker used to fail at round 1 and now passes silently: the marker diagnostic was correctly removed, but the full invalid code-span value was never checked.
- New evidence relative to decided H3-R1-C12: the span is **inside an existing complete registry region**. The round-1 finding and new correction tests place the illustrative span outside a region, so they do not establish that its value is validated. This does not challenge constraints 45/46 or R150–R153.
- Baseline: `tests/h3_registry_scan.py` does not exist at `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`; this scanner is new in H3. The marker-text variant changes from a failure at `526e1f8` to no findings at HEAD.
- All observed instances of this class: (1) a plain multiline unregistered span such as `` `gone_\nwait` ``; (2) a multiline span containing a marker-looking line inside a valid registry region. Both go through the same extraction site. The single-line control is rejected correctly.

Reproduction (DB-free; writes fixtures only under this dispatch directory):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/l3-repro.py
```

Literal output:

```text
single-line control
  parsed: [(2, 'provider_pending', 2), (3, 'provider_operation_ambiguous', 3), (4, 'gone_wait', 4)]
  round-1: ["docs/probe.md:4: 'gone_wait' is not a code of ingestion-wait-codes"]
  head: ["docs/probe.md:4: 'gone_wait' is not a code of ingestion-wait-codes"]
multiline value
  parsed: [(2, 'provider_pending', 2), (3, 'provider_operation_ambiguous', 3), (4, 'gone_ wait', 5)]
  round-1: []
  head: []
multiline marker text
  parsed: [(2, 'provider_pending', 2), (3, 'provider_operation_ambiguous', 3), (4, 'Example marker: <!-- registry: no_such_registry --> ', 6)]
  round-1: ['docs/probe.md:5: registry marker is nested']
  head: []
```

The latter two HEAD results must instead contain an unknown-code finding at `docs/probe.md:4` for the parsed multiline text.

Other probes completed: static before/after `_module_bindings` comparison over 276 available tracked Python files (zero differences); before/after parser-fact comparison for 15 available tracked entry files with `__main__` (zero differences in start commands, options, short-option arity or `has_add_argument`); real-tree `docs_freshness.run(root)` returned `([], 0)`. Read the staged full-suite result (`3882 passed`) without rerunning the suite. No database or provider calls.

# H3-R2-L4-1 — Marked registry lists still use a second, incompatible code-span parser

- Location: `tests/h3_registry_scan.py:599` (also `:600`); the correction adds AC2 parsing at `:567–568`, but only uses it to exclude marker lines at `:580`.
- Review head: `0d769533173303fda8db56deea750ebb835573f8`.
- Expected: H3 contract AC13(e), its marker/list paragraph, R60 and constraint 16 require every code span of a marked list to belong to its registry and the listed set to equal the registry. AC2(a) defines equal-length backtick delimiters, escaped opening backticks, and multiline spans. `docs/development.md:352` likewise states that each code span in the region is a code of the named set. A multiline unknown code must fail; a valid multiline registered code must count. Text without an actual code span must not become a listed code.
- Actual: `documented_lists` still extracts list contents with the per-line regex `re.finditer(r'(`+)(.+?)\1', line)`. It ignores multiline spans, recognizes escaped backticks, and can match a prefix of a longer closing delimiter. Consequently an otherwise complete registry list with a multiline unknown code passes; a complete list with one valid code written as a multiline span fails; escaped/unmatched backticks cause false failures.
- Correction-class scope / new evidence: this follows H3-R1-C12's code-span parsing class in the same corrected function. C12's marker-only reproduction is fixed. This finding supplies new evidence about **code-span contents inside an active marked region**, which still use the old parser despite the new AC2 parser call. It does not challenge either decided constraint 45 or 46.

## Reproduction

Run from the review source root. The command reads tracked source and registries, writes synthetic fixtures only under the authorized output directory, makes no provider/database calls, and disables bytecode.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import importlib.util, shutil, sys
from pathlib import Path
root = Path.cwd()
spec = importlib.util.spec_from_file_location('h3_l4', root / 'tests/h3_registry_scan.py')
s = importlib.util.module_from_spec(spec)
sys.modules['h3_l4'] = s
spec.loader.exec_module(s)
fixture = Path('/Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/l4-probes/repo')
(fixture / 'docs').mkdir(parents=True, exist_ok=True)
for directory in s.OWNERS.values():
    target = fixture / directory / 'codes.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / directory / 'codes.py', target)
cases = {
    'multiline_unknown': '`provider_pending` `provider_operation_ambiguous`\n`\ngone_wait\n`\n',
    'multiline_valid': '`\nprovider_pending\n`\n`provider_operation_ambiguous`\n',
    'escaped_unknown': '`provider_pending` `provider_operation_ambiguous`\n\\`gone_wait\\`\n',
    'unequal_delimiters': '`provider_pending` `provider_operation_ambiguous`\n`gone_wait``\n',
    'control_unknown': '`provider_pending` `provider_operation_ambiguous`\n`gone_wait`\n',
    'control_valid': '`provider_pending` `provider_operation_ambiguous`\n',
}
for label, body in cases.items():
    relative = 'docs/' + label + '.md'
    text = '<!-- registry: ingestion-wait-codes -->\n' + body + '<!-- /registry -->\n'
    (fixture / relative).write_text(text)
    spans, _ = s.freshness().parse_markdown(text)
    print(label)
    print('  AC2 spans:', [(v.line, v.text, v.end_line) for v in spans])
    print('  agreement:', [str(v) for v in s.documented(fixture, [relative])[1]])
missed = []
for marker, (owner, attribute) in s.MARKERS.items():
    codes = sorted(s.registry(owner, fixture)[attribute])
    text = '<!-- registry: ' + marker + ' -->\n' + ' '.join('`'+v+'`' for v in codes) + '\n`\ngone_wait\n`\n<!-- /registry -->\n'
    relative = 'docs/all-markers.md'
    (fixture / relative).write_text(text)
    if s.documented(fixture, [relative])[1] == []:
        missed.append(marker)
print('markers silently accepting unknown multiline code:', missed)
PY
```

Literal output:

```text
multiline_unknown
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2), (3, 'gone_wait', 5)]
  agreement: []
multiline_valid
  AC2 spans: [(2, 'provider_pending', 4), (5, 'provider_operation_ambiguous', 5)]
  agreement: ["docs/multiline_valid.md:1: ingestion-wait-codes list misses ['provider_pending']"]
escaped_unknown
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2)]
  agreement: ["docs/escaped_unknown.md:3: 'gone_wait\\\\' is not a code of ingestion-wait-codes"]
unequal_delimiters
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2)]
  agreement: ["docs/unequal_delimiters.md:3: 'gone_wait' is not a code of ingestion-wait-codes"]
control_unknown
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2), (3, 'gone_wait', 3)]
  agreement: ["docs/control_unknown.md:3: 'gone_wait' is not a code of ingestion-wait-codes"]
control_valid
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2)]
  agreement: []
markers silently accepting unknown multiline code: ['api-error-codes', 'api-retry-kinds', 'api-next-actions', 'ingestion-wait-codes', 'cost-codes', 'cost-refusal-reasons', 'cost-paused-reasons', 'cost-meter-failure-reasons', 'recent-x-codes', 'polling-codes', 'polling-statuses']
```

## All observed instances

One common extraction site, `tests/h3_registry_scan.py:599–600`, affects all 11 marker names listed in the final probe line. The four proven disagreement forms are multiline unknown codes silently accepted; multiline valid codes omitted; escaped backticks read as spans; and unequal delimiter runs read as spans. The production marked lists currently pass (`documented(real_root)[1] == []`); the defect is the mandated check's failure to detect permitted future drift and its rejection of permitted formatting.

## Other focused checks

Read the correction diff, contract/constraints, both neutral summaries, accepted correction classes, check record and staged full-suite log. Inspected the changed docs and configuration owner instructions against the relevant code; the configuration registry subset counts and constants agree. Used `git grep` for the wait-code spellings against the emitting registry and documented list. Inspected the documented-list common extraction and AC2 parser directly, ran clean/unknown single-line controls, and ran the multiline unknown-code probe across every supported marker. No full suite or database test was rerun.

---

# C2 — Wrong-type project metadata crashes console-script resolution

- Lenses: L2
- Tag(s): hostile-input
- Proposed severity: BLOCKER
- File:line: `tools/docs_freshness.py:939`
- PRE-EXISTING: no

Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py` exited 128: the path exists at HEAD but not at that baseline. The relevant checker is new in H3.

Expected behavior, actual behavior, all observed instances, scope connection, and reproductions (commands and outputs retained verbatim) follow.

# H3-R2-L2-1 — Wrong-type `project` crashes console-script resolution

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

---

# C3 — Escaped quoted JavaScript keys bypass emission scanning

- Lenses: L2
- Tag(s): text-unicode; hostile-input
- Proposed severity: MAJOR
- File:line: `tests/h3_registry_scan.py:441,511`
- PRE-EXISTING: no

Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` exited 128: the path exists at HEAD but not at that baseline. The relevant checker is new in H3.

Expected behavior, actual behavior, all observed instances, scope connection, and reproductions (commands and outputs retained verbatim) follow.

# H3-R2-L2-2 — Escaped quoted JavaScript keys bypass the corrected emission scan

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

---

# C4 — Client emission scan inspects arguments of excluded call-valued slots

- Lenses: L1
- Tag(s): spec-intent; behaviour-change; registry-drift
- Proposed severity: MAJOR
- File:line: `tests/h3_registry_scan.py:516-530,329-331`
- PRE-EXISTING: no

Baseline check: `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` exited 128: the path exists at HEAD but not at that baseline. The relevant checker is new in H3.

Expected behavior, actual behavior, all observed instances, scope connection, and reproductions (commands and outputs retained verbatim) follow.

# SNN-R2-L1-2 — Client slots inspect strings inside calls that the contract excludes

- Location at pinned HEAD: `tests/h3_registry_scan.py:516-530` (`client_error_slots`), consumed by `clause_a` at lines 329–331.
- Expected: AC13's closed slot-expression rule and constraint 35 check the slot's own string expression and string leaves of conditional / `or` / `and` expressions. AC13 expressly puts values from calls outside the boundary. For example, `{'code': classify('transport-label')}` has a call-valued code slot; its argument is not an emitted code. `classify` can return a registry constant. The agreement test must not label the argument an unregistered API code.
- Actual: the JavaScript scanner increments nesting depth for the call but still yields every string encountered while nested. `clause_a` consequently fails on the helper argument `'transport-label'`. The correction extends this overreach to the newly covered quoted keys.
- New evidence relative to decided H3-R1-C10: quoted-key detection itself is correct. The new evidence is a call-valued quoted key, which its new literal-only tests do not cover. The unquoted sibling has the same defect.
- All instances found: the shared value walk applies to `code`, `retry_kind`, and `next_action`, with unquoted identifiers, single-quoted keys and double-quoted keys. The retained probe exercises all three keys under each spelling; the one resulting finding per spelling is de-duplicated by `clause_a` because all keys share the same source line and argument text.

Reproduction: the same `python3 -B .../l1-repro.py` command above calls the complete `clause_a` check for each key spelling. Literal relevant output:

```text
call-valued keys '' agreement findings: ["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
call-valued keys "'" agreement findings: ["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
call-valued keys '"' agreement findings: ["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
```
