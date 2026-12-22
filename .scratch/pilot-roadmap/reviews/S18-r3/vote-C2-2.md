Vote: REAL — MINOR. own_repro=true.
Head: 560e3546009ce1631f95d864cb803bcaa43f0309 (detached branch).
AC5 R12 requires “entities in page order” and then “relationships in page order”.
At graph-state.mjs:328 and :335, admission instead iterates membership ID lists.
The owner separately sorts memberships (pages.py:515–522), while _walk preserves traversal item order (pages.py:629–634).
My synthetic probe uses ordinary open/header/revalidate/expand/loadMore/response events, with 1,999 IDs held in each set and both relationship endpoints held.
Command: node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C2-2/probe.mjs
Literal output:
```text
before entities=1999 relationships=1999
{"pageEntities":[90002,90001],"expectedEntity":90002,"actualEntities":[90001]}
{"pageRelationships":[80002,80001],"expectedRelationship":80002,"actualRelationships":[80001]}
after entities=2000 relationships=2000 bound=true
```
This independently reproduces the claimed ordering defect in both loops; the populations were not produced through an owner/public route, so severity is MINOR.
Both ordinary application (:413) and replay replacement (:442) call this shared admission function.
This is distinct from known S18-R2-C6: all probed relationships have two held endpoints.
Baseline graph-state.mjs is absent (git cat-file -e at 6ae04fc7 fails), so PRE-EXISTING=no.
```jsonl
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
