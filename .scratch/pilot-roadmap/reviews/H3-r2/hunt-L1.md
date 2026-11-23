# SNN-R2-L1-1 — Marked-list code-span extraction still disagrees with AC2

- Class: `spec-intent`, `test-gap` (C1 delimiters / C5 registry-drift).
- Severity: BLOCKER — AC13(e) does not detect an unregistered documented code.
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

# SNN-R2-L1-2 — Client slots inspect strings inside calls that the contract excludes

- Class: `spec-intent`, `behaviour-change` (C5 registry-drift).
- Severity: MAJOR — a contract-excluded value produces a failing agreement check.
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
