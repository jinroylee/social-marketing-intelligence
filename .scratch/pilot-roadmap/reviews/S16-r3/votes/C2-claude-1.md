# Vote C2 (voter claude-1)

Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- Code at 4fc773fc: freshness `show` (discovery.mjs:652) calls `adopt(seq, read)`; `adopt` (:124) is true for every newer read with `read.version >= schedule.version`, so an unchanged DR1 body is adopted; `renderSchedule` (:182) always calls `renderForm`, whose `p.fill(...)` -> `replaceChildren` (:94-95) builds every control again. The `formChanged` guard (:153-156, "the typed text and the caret stay") is applied only in `dispatch`, not on this path. discovery.mjs has no focus, selection or composition handling to restore the control.
- Own probe (variant of the hunter's, real mountDiscovery/createFreshness/createApi, KO, default 15 s interval, server document unchanged): scratch-vote-C2-claude-1/probe.mjs
  ```
  clean form, after 1 revalidation: allowance input found = true  same element = false  DR1 reads = 2
  after typing: same element = true  edited query = "선크림 리뷰 ㅊ"  DR1 reads = 2
  after revalidation: DR1 reads = 3  same element = false  old element still in the tree = false  query inputs in the tree = 1  new value = "선크림 리뷰 ㅊ"
  edit on the new element: same element = true
  after a focus revalidation: DR1 reads = 4  same element = false  value = "선크림 리뷰 추"  dirty edited = "선크림 리뷰 추"
  ```
  The hunter's probe (scratch-L2/p3-revalidation-rebuilds-input.mjs) gives its stated output verbatim.
- Effect in a browser: removing the focused element moves focus to the body (HTML focus fix-up), and an open IME composition ends with the node. So every 15 s (default `revalidation_interval_seconds = 15`, api/contracts.py:47) and on each window focus, the field the operator types in loses focus; the next keystrokes reach no field. The reducer value stays, but the operator's continuing input is not kept. The browser part is inferred from standard DOM behaviour, not observed.
- Requirement: spec §Failure and recovery "Stale edits conflict and preserve input"; AC11 (edits stay across timer/focus reads, R1/R8); the module's own stated rule at discovery.mjs:153 (edit keeps typed text and caret); client AGENTS.md S15 precedent (composer text, caret, IME composition stay across reads). The contract does not name focus or caret for D1 explicitly, but a control that is replaced on a routine read during typing defeats "preserve input" on the default path.
- Real, not synthetic: default settings, unchanged server document, ordinary typing (including Korean IME). Not an acceptance-criterion failure and no data loss in stored state, so MAJOR rather than BLOCKER.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
