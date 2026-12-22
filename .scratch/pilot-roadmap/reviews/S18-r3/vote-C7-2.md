REAL — MAJOR — own_repro=true

Pinned HEAD: 560e3546009ce1631f95d864cb803bcaa43f0309; cwd is the assigned managed review tree; branch name is empty (detached HEAD). The probed product/harness files have no diff from 3ee52161.
Contract AC14/P31 requires the `graph.list.seed` heading with seed rows; P71 moves reached entities into the list, without redefining them as matches. P42 expressly distinguishes matches from immediate neighbors. AC10/G36 requires one ordered list, but does not require calling every item a match.
At src/smi_review/static/client/graph.mjs:806–808, the sole “Entity matches” heading covers all visible entities and relationships; entityRow has no match/reached state. This occurs in EN and KO, on every list page containing branch items. The base graph_views.py:161–164 listed only search matches there; :192–194 headed reached details separately.
Reproduction uses the existing tracked graph-screen/model-world helpers and clicks the offered Expand control. This is the ordinary documented user path (AC6/AC10), with existing fixture inputs, not an artificial damaged-state/stress case; no database or provider calls were made.
Command: node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-vparity/probe-C7-2/list-heading.mjs
Literal output (selected lines; full output in probe-C7-2/output.log):
```
en seed membership: ["A","B"]
en branch-only membership: ["m","n"]
en after Expand h3: ["Entity matches"]
en after Expand rows: ["B@seed, Platform: test; Namespace: public; Kind: Account; Native ID: B","n@A, Platform: test; Namespace: public; Kind: Account; Native ID: n","m@A, Platform: test; Namespace: public; Kind: Account; Native ID: m","A@seed, Platform: test; Namespace: public; Kind: Account; Native ID: A, expanded","A@seed, Platform: test; Namespace: public; Kind: Account; Native ID: A, Written by, Observed, n@A, Platform: test; Namespace: public; Kind: Account; Native ID: n","n@A, Platform: test; Namespace: public; Kind: Account; Native ID: n, Written by, Observed, m@A, Platform: test; Namespace: public; Kind: Account; Native ID: m"]
en other headings in rows: 0
ko seed membership: ["A","B"]
ko branch-only membership: ["m","n"]
ko after Expand h3: ["엔티티 일치 항목"]
ko other headings in rows: 0
```
MAJOR: expanding a normal search displays nonmatching reached items as search matches, losing the distinction promised by parity; the result is wrong on a routine reachable input.
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
