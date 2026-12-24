# S22 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S22: "Investigate alerts with existing KB context and promote selected evidence". A marketer starts from an alert and window selected in the monitoring screen M1, investigates it with the existing knowledge base context, and promotes selected evidence into the knowledge base in the new screen M2. The old window page (promotion form) and the two alert pages (investigation form), kept by S20 until S22, are replaced by M2 once parity tests pass.

Decided rules (do not reopen): all five old English pages retire after parity tests pass and their five addresses stay and open the matching view of M2; every shown value comes from a governed read; every producer value shows in EN and KO; a damaged stored value shows unreadable, never a 503; commands carry a request ID and are idempotent; W02 accepted.
Each card below is a gap that the contract examiner found. Decide: pick an option (or one short rule). The proposal is the recommended option unless you see a requirement that it misses.

## S22-G3 — An IC2 whose every item fails (`not_in_window`, `source_unavailable`): does it save a row with outcome `unavailable`, or refuse?
Options: (a) keep the installed behavior, record the row, count it toward the 5,000 limit, replay gives `duplicate`; (b) refuse with a new reason and write nothing.
Recommendation: (a). AC17 keeps `promote` unchanged and the stored original result is what IR4 and a replay need; the window view already hides the control when `allowed_actions` is empty.

## S22-G4 — IC2 on a window where process and retain are permitted but display is denied: publish or refuse?
Options: (a) follow IR3 and refuse (items `source_unavailable`); (b) keep the installed purpose `process` and publish.
Recommendation: (b), with the contract stating it. The copy needs process and retain; display is checked at each reader. Add the IR3 note so `allowed_actions` and the owner are not read as one rule.

## S22-G6 — One damaged capture that is not selected makes IC2 (and IC1) refuse with `monitoring_state_unreadable`. Should a good selection still work?
Options: (a) refuse, the owner reads the whole window (installed); (b) change the owners to read only the selected IDs.
Recommendation: (a). AC17 forbids owner changes for other callers; state the refusal in AC6 and AC2 and add rows. IR1 and MR5 stay 200 with markers.

## S22-G8 — IR2 finds lost support in one dependency and a damaged value in another: `withheld` or `unreadable`?
Options: (a) `withheld`, and the owner stores the flag, because lost support is certain; (b) `unreadable`, no flag.
Recommendation: (a). A permanent denial must not depend on a second fault, and E32 already ranks the stored flag above damage.

## S22-G13 — When the alert of IR1 has lost support or its lease ended, what leaves the answer?
Options: (a) IR1 stays 200 with `alert.current_support` not `available`, `alert.query` null, rows and count kept, `allowed_actions` `[]`; (b) the whole envelope is withheld and the view shows rows from a source-free read.
Recommendation: (a), as E70 reads. Then `alert.query` (a frozen source-adjacent text) must leave when the owner's state denies display, and AC9 should say which fields use the `recent_x` lease.

## S22-G14 — A topic wording that the KB query reads as insufficient (function words only, emoji only) gives `member_count` 0 and the gap `existing_kb_context_missing`. Is that gap code right for "the wording cannot be searched"?
Options: (a) keep the one code; the result `unknowns` and `coverage` carry the owner's insufficient diagnostic with EN and KO text; (b) add a second gap code.
Recommendation: (a). It adds no code and the spec names only the empty-KB gap. Add rows for `🙂`, `show posts` and `not aster`, and change the C1.8 note to say the owner reads the wording.

## S22-G15 — After leave and return with an uncertain command (R6), what does the view show for the pending body?
Options: (a) show the pending body (the IDs count and list, or the synthetic flag) beside `resend`; (b) show only `resend` and `discardUncertain`.
Recommendation: (a). R12 allows IDs and flags in state, and a resend that sends data the user cannot see conflicts with the explicit selection rule of the spec.
