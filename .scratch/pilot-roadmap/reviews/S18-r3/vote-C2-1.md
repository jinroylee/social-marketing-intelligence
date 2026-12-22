REAL — MINOR — own_repro=true
Pinned head verified: 560e3546009ce1631f95d864cb803bcaa43f0309.
AC5 R12 explicitly requires entities, then relationships, to apply in page order up to their bounds.
`src/smi_review/static/client/graph-state.mjs:328` and `:335` instead iterate membership ID lists.
Own probe uses public reducer events via Session: open/header/revalidate, expand, then loadMore; no state injection.
With 1,999 held entities and 1,999 relationships, a final page reverses item order relative to sorted membership IDs.
All relationship endpoints were already held before the final page; this does not depend on known issue S18-R2-C6.
Command: `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C2-1/probe.mjs`
Literal output:
```text
before entities=1999 relationships=1999
{"nodePageOrder":[90002,90001],"keptNodes":[90001],"relationshipPageOrder":[900004,900003],"keptRelationships":[900003]}
{"entities":2000,"relationships":2000,"bound":true,"entityLimit":2000,"relationshipLimit":2000}
```
R12 requires keeping 90002 and 900004; the reducer keeps the later page items instead.
The shared admission function also runs on replay commits (`replaceWithReplay`, line 442).
The population/page boundaries are synthetic, so MINOR under REVIEW.md; no public-owner construction was established.
The module is absent at the baseline (`git cat-file -e <base>:src/smi_review/static/client/graph-state.mjs` failed), so not pre-existing.
```jsonl
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```
