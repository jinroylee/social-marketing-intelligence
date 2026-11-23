# H3-R1-L4-1 — positional codes in EvidenceError subclasses escape the agreement test

- Class: `registry-drift`
- Severity: BLOCKER (AC13(a) fails).
- Location: `tests/h3_registry_scan.py:75`, `tests/h3_registry_scan.py:156`.
- Expected: H3 contract AC13(a), its slot table, and constraint 35 require the agreement test to reject an unregistered code in the code argument of `EvidenceError` **and its subclasses** in the cost, recent-X and polling owners. H3 §Req 3 requires emitted codes to agree with their registry.
- Actual: the scanner recognizes only the three hardcoded names `EvidenceError`, `XCollectionError`, and `InterpretationFailure`. A locally defined direct or transitive subclass with an unregistered positional code yields no finding. The same unknown literal passed directly to `EvidenceError` is detected. The literal check cannot catch the unknown code because it is absent from the registry.
- All instances found: direct and transitive subclass positional calls in each of `src/smi_costs`, `src/smi_monitoring/recent`, and `src/smi_monitoring/polling`; all use the same incomplete `ERROR_CALLS` gate. Keyword `code=` arguments are separately scanned and are outside this finding.
- Reproduction: the probe copies only the five registry modules and the client API file into temporary directories under the review output, adds the indicated owner file, and calls the real `scan.clause_a` with no exceptions. For example the direct-subclass file is `from smi_ingestion.evidence import EvidenceError\nclass OwnerFailure(EvidenceError):\n    pass\nraise OwnerFailure('cost_new_code')\n`.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l4-probes/registry_slots.py
```

Literal output for this class:

```text
cost EvidenceError control: ["src/smi_costs/probe.py:1: unregistered cost code 'cost_new_code'"]
cost direct subclass: []
cost transitive subclass: []
recent EvidenceError control: ["src/smi_monitoring/recent/probe.py:1: unregistered recent code 'recent_new_code'"]
recent direct subclass: []
recent transitive subclass: []
polling EvidenceError control: ["src/smi_monitoring/polling/probe.py:1: unregistered polling code 'polling_new_code'"]
polling direct subclass: []
polling transitive subclass: []
```

# H3-R1-L4-2 — quoted client error keys bypass all three emission-slot checks

- Class: `registry-drift`
- Severity: BLOCKER (AC13(a) fails).
- Location: `tests/h3_registry_scan.py:479`.
- Expected: H3 contract AC13(a) slot table requires checking the values of keys `code`, `retry_kind`, and `next_action` of an error object in `static/client/api.mjs`. This requirement does not exclude JavaScript string-literal property keys. H3 §Req 3 requires every emitted code to belong to the registry.
- Actual: `client_error_slots` requires the key token's kind to equal `identifier`. Quoting the keys makes an otherwise identical invalid error object invisible to the agreement check. An unknown value is also invisible to AC12's literal scan, which only searches registered spellings.
- All instances found: each of `code`, `retry_kind`, and `next_action`, with both single-quoted and double-quoted keys in `src/smi_review/static/client/api.mjs`.
- Reproduction: the same `registry_slots.py` command above appends an identifier-key control and then single- and double-quoted variants to separate copies of `api.mjs`. The single-quoted variant is `const e = {error: {'code': 'gone_code', 'retry_kind': 'gone-retry', 'next_action': 'gone-action'}};`.

Literal output for this class:

```text
client identifier control: ["src/smi_review/static/client/api.mjs:171: unregistered API code 'gone-action'", "src/smi_review/static/client/api.mjs:171: unregistered API code 'gone-retry'", "src/smi_review/static/client/api.mjs:171: unregistered API code 'gone_code'"]
client single-quoted keys: []
client double-quoted keys: []
```

# H3-R1-L4-3 — marked lists in checked AGENTS documents outside four directory trees are skipped

- Class: `registry-drift`
- Severity: BLOCKER (AC13(e) fails).
- Location: `tests/h3_registry_scan.py:571`.
- Expected: H3 contract Definitions, “Checked documents,” includes every repository `AGENTS.md` (subject to the explicitly excluded roots), and AC13(e) requires a marked documented list to equal its named registry. An extra code must fail with its document and line (R60).
- Actual: the agreement test enumerates `AGENTS.md` only at the root and beneath `src`, `tools`, `tests`, and `docs`. `examples/**/AGENTS.md` is excluded even though `examples/**/README.md` is separately included. A tracked example AGENTS document with both wait codes plus `gone_wait` produces no finding; identical text in `docs/x.md` is rejected.
- All instances found: every `AGENTS.md` beneath an otherwise checked repository directory outside `src/`, `tools/`, `tests/`, and `docs/`; the concrete reproduction is `examples/demo/AGENTS.md`. Root `AGENTS.md` is included. The explicitly excluded contract roots are outside this finding.
- Reproduction: the probe creates a private Git repository under review output, tracks the document, creates its relative `CLAUDE.md -> AGENTS.md` sibling where applicable, copies the registries, and calls `scan.documented(root)` with its default enumeration.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/e6d16e566d624216a08be76a462b692c/dispatches/H3-r1-review/l4-probes/documented_lists.py
```

Literal output for this class:

```text
extra code in docs control: ["docs/x.md:2: 'gone_wait' is not a code of ingestion-wait-codes"]
extra code in example AGENTS: []
```

# H3-R1-L4-4 — marker-looking text inside a multiline code span is treated as a marker

- Class: `registry-drift`
- Severity: BLOCKER (AC13 marker rules fail; the agreement test rejects a permitted document).
- Location: `tests/h3_registry_scan.py:540`.
- Expected: H3 contract AC13 explicitly says “A marker text inside a code span ... is not a marker.” AC2(a) explicitly permits a code span to continue on subsequent lines within one block. R144 requires marker text in a code span to be ignored.
- Actual: the marker parser retains fence state but no inline-span state across lines. It tests every stripped line against the marker regex, including a line inside an open backtick span. Consequently the following complete span produces an unknown-registry error, although it contains no registry marker:

```text
`Example marker:
<!-- registry: no_such_registry -->
`
```

- All instances found: unknown-name openings, known-name openings, and closing marker-looking comments on continuation lines inside an inline code span; all pass through `MARKER.fullmatch` without checking whether the line is inside a span.
- Reproduction: use the `documented_lists.py` command above, which tracks this exact `docs/x.md` in its isolated fixture and calls the actual documented-list scanner.

Literal output for this class:

```text
marker inside multiline code span: ["docs/x.md:2: unknown registry marker 'no_such_registry'"]
known opening inside multiline code span: ['docs/x.md:2: registry marker is not closed']
closing inside multiline code span: ['docs/x.md:2: registry marker closes without an opening marker']
```

## Other completed probes

- Read the authorized spec, contract, constraints, neutral summary, check record, REVIEW and edge-case catalog; inspected the covered registries, emitters/consumers, changed docs and owner instructions against the review range.
- The real-tree `clause_a`, `python_literals`, `client_literals`, `unused_exceptions`, and documented-list scans each returned `[]`.
- Ran `git grep -n -F -e <code> -- src tools docs tests` for each unique string constant from the five registry modules; saved the complete per-literal sites under `l4-probes/registry-literal-sites.txt`.
- `PYTHONDONTWRITEBYTECODE=1 python3 tools/check_docs.py` printed `Documentation links, physical ERD coverage and instruction symlinks passed.` followed by `Documentation freshness passed.`; exit 0.
- `PYTHONDONTWRITEBYTECODE=1 python3 tools/docs_freshness.py` printed `Documentation freshness passed.`; exit 0.
- `git status --short --untracked-files=no` printed nothing. No source write, full-suite rerun, database execution, or provider call was performed.
