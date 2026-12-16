# S15 round 4 blind votes

Two fresh independent agents judged C1 without seeing each other's votes. Voter labels follow the ticket's required names.

# C1 — claude-1
Vote: REAL; severity: MAJOR; own_repro: true.
At pinned HEAD `6d02155b11932470c8859212fac2941bf45e633f`, equal-text load/send loses the explicitly loaded draft.
Binding requirement: `inputs/S15-r3-accepted.md`, C1 items 1–2 require the stored draft to stay in each action/response order, no CC5 without later input, and stored text or conflict actions in the box. There is no equal-text exception.
Location: `src/smi_review/static/client/composer.mjs:197` identifies a load by unequal strings; line 201 then flushes the cleared text. Mounted receipt dispatch: `conversations.mjs:205` (also line 196).
Own probe independently assembles the tracked mounted-screen setup and AC4/AC9 owner model, with a new question string and a 16-case accepted/duplicate × equal/different × action-order × response-order matrix. No input follows either action.
Command: `node /Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/vote-C1-claude-1-probe.mjs` (exit 0; matrix logs results).
Literal failing output:
```jsonl
{"duplicate":false,"equal":true,"sendFirst":false,"first":"read","stored":["",2],"box":"","conflict":false,"saves":[[0,"Identical prompt",false],[1,"",false]],"preservesLoad":false}
{"duplicate":false,"equal":true,"sendFirst":true,"first":"read","stored":["",2],"box":"","conflict":false,"saves":[[0,"Identical prompt",false],[1,"",false]],"preservesLoad":false}
{"duplicate":true,"equal":true,"sendFirst":false,"first":"read","stored":["",3],"box":"","conflict":false,"saves":[[0,"Identical prompt",false],[2,"",false]],"preservesLoad":false}
{"duplicate":true,"equal":true,"sendFirst":true,"first":"read","stored":["",3],"box":"","conflict":false,"saves":[[0,"Identical prompt",false],[2,"",false]],"preservesLoad":false}
```
The other 12 rows preserve the loaded draft; all 16 assert one turn, and duplicate cases assert an exact resend body. Full output: `vote-C1-claude-1-probe.log`.
Reachable through normal two-tab draft version conflict, Load stored draft, and Enter; equal text is valid user input. This is not R3-C2: no input during an in-flight successful CC5 occurs.
Severity MAJOR under REVIEW.md's partial-correction rule: the accepted MAJOR R3-C1 binding sentence still fails on real input. Baseline module is absent (git show exits 128); focused correction changes only the unequal-text test, and product paths equal badbc5f5.
Staged check record is valid with guard exit 1 and Node/Python stages not run; no shared/full/database check was rerun.
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

# C1 vote — claude-2

Vote: **REAL**. Severity: **MAJOR**. `own_repro=true`.

Evidence:
- `inputs/S15-r3-accepted.md`, C1 binding items 1–2 require the stored draft to stay in both action/response orders, no CC5 without later input, and loaded text or both conflict actions visible. There is no unequal-text restriction; the string-comparison proposal is explicitly non-binding.
- `composer.mjs:197` uses text inequality as the only load-during-send marker. Equal loaded text becomes `""`, and line 201 flushes it at the newly observed version.
- This is real UI input: tab B stores `Mine`; A types `Mine`, gets a draft conflict, chooses Load and sends. No malformed state or input after the choice is needed. The production screen dispatches the receipt at `conversations.mjs:205`.
- The independent mounted probe uses tracked setup/server helpers and production modules at HEAD `6d02155b11932470c8859212fac2941bf45e633f`; server CC2 preservation and CC5 semantics match `store.py:353–358,458–466`.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/vote-C1-claude-2-probe.mjs` (exit 0; logs matrix outcomes).
- Literal failing output (load first and send first, respectively):
```jsonl
{"storedBefore":"Mine","sendFirst":false,"firstResponse":"read","sent":["Mine"],"storedAfter":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false}
{"storedBefore":"Mine","sendFirst":true,"firstResponse":"read","sent":["Mine"],"storedAfter":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false}
```
- All four distinct-text controls and both equal-text CC2-first controls preserve the stored draft. Full literal matrix: `vote-C1-claude-2-probe.log`.
- MAJOR follows REVIEW.md's partial-correction rule: this remains the same binding preservation failure on real input as accepted MAJOR R3-C1. It is distinct from known R3-C2, which requires input during a save.
- Staged check record is valid, expected guard exit 1; no full checker, database or provider run was needed.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
```

