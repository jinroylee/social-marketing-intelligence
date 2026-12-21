# C8 — Missing required coded leaves disappear through record rendering

Baseline check: Baseline catalogs.mjs:4555-4559 already filters missing record keys, but graph-display.mjs, graph required-code schemas and graph display owner are absent. The new required graph semantics and graph rendering path introduce this contract failure; the shared filter is inherited code.

Decided-list check: New composed missing-key evidence beyond GF3 null-basis/direct-leaf behavior; synthetic-only severity capped MINOR.

### Evidence S18-R1-L4-1

- Class: registry-drift (C5.6), hostile-input (C3.5).
- Location: `src/smi_review/static/client/catalogs.mjs:5422`; graph use at `src/smi_review/static/client/graph-display.mjs:380` and `src/smi_review/static/client/graph.mjs:293`.
- Expected: S18 contract AC13 says a PR item with “a missing key renders each such leaf as its unreadable catalog text”; AC12 requires the total display function to render the schema leaves. The graph display contract at `graph-display.mjs:5` explicitly says a required coded field with a missing value gives `graph.code.unreadable`. Thus an assertion missing `state` should show `State: This value cannot be read.` (and its KO equivalent).
- Actual: the record renderer filters absent keys out before invoking the leaf renderer. Its new `required` handling at `catalogs.mjs:5386` consequently never sees this missing value. The inspector silently drops the state rather than reporting that it cannot be read. The assertions still show their other values. The GF3 test calls each undefined leaf directly (`tests/client/graph-display.test.mjs:132`), so it misses this composed path; its control at line 141 even accepts an omitted required basis in a record.
- New evidence relative to decided S18-GF3: this is an omitted key through an enclosing record and the actual inspector, rather than the already decided null-basis case. The null-basis correction does not fix this path.

Reproduction at pinned HEAD:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/l4-missing-code.mjs
```

The probe uses the repository's real screen harness and a page whose first entity has this attribute: `{assertion_id:'a', subject_id:'s', field:'caption', value:'example caption', locator:'$.caption', reason:null}`. It selects that entity and prints the assertions section in each locale. Literal output:

```text
en attributes=Assertions(Assertion ID: a; Subject ID: s; Field: Caption; Value: example caption; Source location: $.caption; Reason: None)
ko attributes=단언(단언 ID: a; 대상 ID: s; 필드: 캡션; 값: example caption; 출처 위치: $.caption; 사유: 없음)
```

Every instance of the class: there is one common failing implementation, the record-field filter at `catalogs.mjs:5422`, used by all graph records. The probe enumerates every required-code leaf subject to this filter. Grouped schema paths (the applicability of an optional producer shape is preserved, e.g. product specificity):

- `page.status`, `header.status`, `header.producer.kind`, `command.status`.
- Both `entity` and `page.nodes[]`: `basis`; `attributes[].state`, `attributes[].kind`, `attributes[].value.kind`; `metrics[].precision`, `metrics[].kind`; `support[].publication_context.publication_producer.kind`; `catalogs[].reference.specificity`.
- Both `relationship` and `page.relationships[]`: `predicate`, `basis`; `interpretation.basis`, `interpretation.state`, `interpretation.review_status`, `interpretation.predicate`; `interpretation.value.interpretation`, `interpretation.value.specificity`, `interpretation.value.stance`; `support.publication_context.publication_producer.kind`.
- `page.traversal.direction`; `page.result_statement.decision`, `page.result_statement.market_coverage`, `page.result_statement.source_coverage.scope`.

Direct leaf reads and exact identity records already handle a missing coded leaf; this reproduction concerns the composite record path. Top-level missing page/header statuses may be refused before display, so the demonstrated screen symptom is the nested assertion state above.
