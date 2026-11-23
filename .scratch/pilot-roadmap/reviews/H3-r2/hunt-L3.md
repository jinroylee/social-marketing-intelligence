# H3-R2-L3-1 — Multiline registry entries disappear after the C12 marker correction

- Class: `composition-order` (also `behaviour-change`).
- Severity: BLOCKER — the AC13(e) agreement check passes an invalid documented list.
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
