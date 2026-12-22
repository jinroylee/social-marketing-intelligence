## C6 — governed values stay after a withhold

Source: a focused parity check of the whole S18 change (not a hunter). Proposed severity: MAJOR. PRE-EXISTING: no (the graph screen is new in S18).

- Code: `src/smi_review/static/client/graph.mjs:363-364`. The `text` helper adds `[node, fn]` to `labels` for each element. The comment at line 362 says that only static labels are there, but `renderHeader`, `renderStatus`, `renderTargets`, `renderList`, `entityRow` and `relationshipRow` use the same helper at each render. Nothing removes an entry. Line 1061 runs every entry on a locale change.
- Effect: each list row and branch title that was ever drawn stays reachable, with a closure over its governed value, after F9, a policy removal, a collapse and the close of the search.
- Requirement: R9 (`withhold` after F11 "clears every governed value at once"). S18-R2-C2 permits one exception only, the branch root value. The other client screens drop their labels when a region clears (`tasks.mjs:119`, `research.mjs:109`, `conversations.mjs:111`, `discovery.mjs:97`, `workspace.mjs:165`).
- Reproduction (Node, real modules, harness `tests/client/graph-screen.mjs`): expand A, keep a reference to the name element of the row of n (a non-root entity), send a `withheld` replay, set the text of that detached element to `''`, switch the locale to `ko`:
  ```
  F9 reason: withheld | label visible: false | old node connected: false
  still F9: withheld | text written into the detached node by the locale switch: "n@A, 플랫폼: test; 네임스페이스: public; 종류: 계정; 원본 ID: n"
  1,000 pan steps, 5-row graph: heap after gc +42.2 MiB
  locale switch after it: 131 ms
  ```
- Limit of the finding: the value is not visible on the page. It is in page memory. The heap figure is from the DOM shim, not from a browser.
