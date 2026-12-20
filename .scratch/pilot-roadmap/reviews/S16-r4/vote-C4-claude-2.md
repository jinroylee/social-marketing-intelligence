Vote: REAL
Severity: MAJOR
own_repro: true
Evidence:
- AC11 R3 explicitly offers only checkSaved and the exact resend while uncertain; S16-G4 confirms that recovery boundary.
- discovery.mjs:222 renders the retained conflict independently of uncertainty; schedule-form.mjs:383 and :389 start the two recovery reads without an uncertainty guard.
- I independently authored voter-C4-claude-2/probe.mjs, mounting the real API client, freshness controller and D1 module with repository owner-shaped fixtures.
- Reachable sequence: edit 50→55; another tab saves 60; save receives documented 409; DR1 revalidates; activate/tick loses its response. Deactivate first revalidates another tab's live activation.
- Both recovery controls remain enabled. Each adds one DR1 read; loadCurrent replaces the edit with 60 and clears the conflict while the later command remains uncertain.
- All six instances reproduce: activate/deactivate/tick × loadCurrent/keepMine. This composition is absent from the supplied known/decided list; it differs from prior exact-resend and edited-since-send findings.
- Command: node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/voter-C4-claude-2/probe.mjs
- Exit: 0. Literal own output:
```text
{"command":"activate","recovery":"loadCurrent","enabled":true,"extraGet":1,"extraPost":0,"cap":60,"unknown":"activate","conflict":null}
{"command":"activate","recovery":"keepMine","enabled":true,"extraGet":1,"extraPost":0,"cap":55,"unknown":"activate","conflict":"save"}
{"command":"deactivate","recovery":"loadCurrent","enabled":true,"extraGet":1,"extraPost":0,"cap":60,"unknown":"deactivate","conflict":null}
{"command":"deactivate","recovery":"keepMine","enabled":true,"extraGet":1,"extraPost":0,"cap":55,"unknown":"deactivate","conflict":"save"}
{"command":"tick","recovery":"loadCurrent","enabled":true,"extraGet":1,"extraPost":0,"cap":60,"unknown":"tick","conflict":null}
{"command":"tick","recovery":"keepMine","enabled":true,"extraGet":1,"extraPost":0,"cap":55,"unknown":"tick","conflict":"save"}
```
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
