# C4 — REAL, MAJOR

own_repro: true
Binding: S16-contract.md AC11 R3 offers only checkSaved and exact resend while uncertain; S16-G4 agrees.
At discovery.mjs:222-230, save-conflict actions render independently of uncertain; schedule-form.mjs:383-393 also permits both events.
Independent mounted-client probe uses createApi, freshness, translator, documented DR1-shaped fixtures, normal DOM events and network loss after a simulated commit. No reducer state was injected.
Reachable sequence: edit cap 55; another tab saves cap 60; save conflicts; DR1 revalidates; activate/tick loses response. For deactivate, another tab activates before DR1 revalidation.
Both buttons remain enabled. loadCurrent discards cap 55 for 60 without resolving the uncertain command; keepMine reads and preserves uncertainty. No extra command is sent.
All six command/recovery combinations reproduce. This is real user/network input, not damaged stored state; no decided/known finding covers this composition.
Command: `node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/voter-C4-claude-1/probe.mjs` (exit 0).
Literal own output:
```text
{"kind":"activate","recovery":"loadCurrent","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":60,"uncertain":"activate","sends":2}
{"kind":"activate","recovery":"keepMine","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":55,"uncertain":"activate","sends":2}
{"kind":"deactivate","recovery":"loadCurrent","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":60,"uncertain":"deactivate","sends":2}
{"kind":"deactivate","recovery":"keepMine","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":55,"uncertain":"deactivate","sends":2}
{"kind":"tick","recovery":"loadCurrent","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":60,"uncertain":"tick","sends":2}
{"kind":"tick","recovery":"keepMine","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":55,"uncertain":"tick","sends":2}
```
No DB/full-suite run; source remained unchanged (`git status --short` empty).
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
