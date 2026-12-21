# Vote C8 (voter claude-1)

Vote: REAL
Severity: MINOR (it reproduces only on a damaged/synthetic PR page; the owner always writes these keys)

Evidence:
- Requirement: contract AC13 says the screen renders "a missing key ... as its unreadable catalog text". The graph-display.mjs header (line 5) says a
  `required` coded field with "null or a missing value gives `graph.code.unreadable`" (S18-GF3).
- Cause: catalogs.mjs `case 'record'` filters out absent keys with `.filter(([key]) => Object.hasOwn(value, key))` before it calls `display`,
  so the `kind.required` branch (`value === undefined -> WRONG`) never runs for a missing key inside a record. The inspector reads
  `at(ENTITY, value, 'attributes')` (graph.mjs:148/293 -> graphDisplayAt), which renders the attribute list through this record path.
- Own probe (probe-C8-claude-1/probe.mjs, real graph-display.mjs and i18n.mjs at 9b654802). Attribute with no `state` key, then `state: null`:
  en entity-missing-state: (Assertion ID: a; Subject ID: s; Field: Caption; Value: example caption; Source location: $.caption; Reason: None)
  en entity-state-null: (Assertion ID: a; Subject ID: s; Field: Caption; State: This value cannot be read.; Value: example caption; ...)
  en rel-missing-basis: Relationship ID: r; Predicate: Unknown value
  en rel-basis-at-path: This value cannot be read.
  ko entity-missing-state: (단언 ID: a; 대상 ID: s; 필드: 캡션; 값: example caption; 출처 위치: $.caption; 사유: 없음)
  ko entity-state-null: (... 상태: 이 값을 읽을 수 없습니다.; ...)
- So null gives the unreadable text, and a direct path read of a missing key also does. But a missing required key inside a record
  is dropped without any text. This is the composed path that AC13 names ("a missing key"). It is not the decided null-basis case of GF3.
  The GF3 test control (tests/client/graph-display.test.mjs:141) asserts that a record with no `basis` does NOT show the unreadable text.
  `basis` is a required code, so the test fixes the divergent behaviour in place.
- Reachability: the real owner always writes these keys, so only a damaged or tampered page shows the problem. No exception and no raw code
  appear; the leaf is silently left out. This follows the REVIEW rule that a finding on synthetic input only is MINOR at most.
- Baseline: the record filter is inherited, but the required semantics and the graph schema are new in S18, so the failure is new.
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
