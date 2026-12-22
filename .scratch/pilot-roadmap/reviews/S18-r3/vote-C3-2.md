REAL — MINOR — own_repro=true

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; branch output empty (detached).

AC5 R14 requires Reload to replace whole target membership and let users load later pages manually. E108 explicitly requires “Load more offered when page 1 has a cursor”; R7 permits it below client bounds.
At `src/smi_review/static/client/graph-state.mjs:414`, ordinary replacement preserves `item.bound` using `item.bound || admitted.cut`; `pageBound` then blocks Load more and keeps the cap notice.
My independent probe uses only reducer events and test envelope constructors: 24 seed roots, 20 branches of two 50-neighbor pages, one collapse, failed replay, and offered Reload. The new first page holds all 50 entities and 50 relationships, with only 1,874 entities held globally, yet retains the old flag.
Command: `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C3-2/probe.mjs`
Literal output:
```text
cap held=2000 victim_bound=true
after_collapse held=1900 reload=true
after_reload held=1874 pages=1 cursor=page-2 bound=true loadMore=false notice=true
same_page_via_replay bound=false loadMore=true
```
The last line is a control: replaying the identical uncut page recomputes the flag and restores Load more.
Severity is MINOR because this reproduction constructs synthetic PR envelopes rather than demonstrating production database reachability. The shared ordinary replacement assignment affects seed/branch Reload and null-cursor Retry; the reducer file is absent at the range baseline.

```jsonl
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
