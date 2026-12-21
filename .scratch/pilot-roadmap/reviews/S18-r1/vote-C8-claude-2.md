# Vote C8 (voter claude-2)

Vote: REAL
Severity: MINOR (owner code always writes these keys; a missing key only comes from damaged or synthetic data, so the cap applies)

Evidence:
- Requirement: contract AC13 "a PR page whose items carry ... a missing key renders each such leaf as its unreadable catalog text".
  graph-display.mjs:5-6 header: a `required` coded field "null or a missing value gives `graph.code.unreadable` (S18-GF3)".
- Cause: catalogs.mjs `case 'record'` filters `Object.hasOwn(value, key)` before `display(field, ...)`, so the `required`
  branch in `display()` (value === undefined -> WRONG) never runs for an absent key inside a record. graph.mjs inspector
  renders `at(ENTITY, value, 'attributes')`, which goes through this record path.
- Own probe at pinned HEAD 9b654802 (OUT/probe-C8-claude-2/probe.mjs, real graph-display.mjs + catalogs + i18n), literal output:
    entity.fields.attributes.item.fields.state.required = true
    en attributes (state key missing): (Assertion ID: a; Subject ID: s; Field: Caption; Value: example caption; Source location: $.caption; Reason: None)
    ko attributes (state key missing): (단언 ID: a; 대상 ID: s; 필드: 캡션; 값: example caption; 출처 위치: $.caption; 사유: 없음)
    en attributes (state null)       : (Assertion ID: a; Subject ID: s; Field: Caption; State: This value cannot be read.; Value: example caption; Source location: $.caption; Reason: None)
    en relationship without basis    : Relationship ID: r
    en relationship basis direct path: This value cannot be read.
  So null state shows the unreadable text but a missing `state` key drops the leaf silently; the same holds for the
  required relationship `basis` in a record, while the direct path read gives the unreadable text (inconsistent).
- tests/client/graph-display.test.mjs:140-141 asserts the opposite for `relationship` without `basis` (labelled "absent
  optional record field", but `basis` is a required code), so the test suite locks in the gap instead of AC13.
- Not a duplicate of decided GF3 (null value / direct leaf); the missing-key-in-record path is distinct and still wrong.
- No exception occurs, the screen stays usable; only a damaged item loses one leaf's unreadable notice -> MINOR.
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
