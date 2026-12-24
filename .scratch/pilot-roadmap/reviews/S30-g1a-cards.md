# S30 gap cards A

**G4.** An optional plan text field arrives as `""`, `"   "` or `"\u3000"`.
Options: (a) 400 `invalid_learning_payload`, and only `null` means unknown (the form sends null for a blank area); (b) the P1 parser turns blank text into null as the base form did.
Recommendation: (a). It keeps the API closed and equal to the stated bound (E50); the form already owns the blank-to-null step (P20).

**G6.** One request ID names one P1 command: where is a holder looked up, and on which scope?
Options: (a) a new planning-owner and quality-owner read `request_holder(request_id)` per workspace, run inside the campaign lock (LC1, LC2) or the workspace advisory lock (LC3); another command or another campaign gives 409 `learning_request_conflict`; (b) no cross-table check: the prefixes (`p1:plan:`, `p1:note:`, `p1:packet:`) already separate the commands, and the same ID on LC1 for another campaign is a new request; drop E40.
Recommendation: (a) is the stated rule (AC12, E40) but needs the new read and the lock. If the owner read is out of scope, take (b) and change AC12 and E40; a check in the adapter outside the lock is not a rule (C6.10).

**G16.** `export_packet` and `add_note` are offered from source-free data, but the owner can refuse them (frozen-dataset shortlist, empty selection, packet limit, withdrawn support).
Options: (a) keep LR1 source-free and coarse; the control stays and the 409 reason text explains; (b) narrow `export_packet` to a generated shortlist with a non-empty selection and a current-KB method (source-free fields), and keep `add_note` coarse.
Recommendation: (b). It removes two refusals that a source-free field can predict; support withdrawal stays a visible 409.

**G23.** When support is lost, should the read be a withheld read (no data) or governed data with null leaves?
Options: (a) governed data with null leaves for lost permission (E27, E28, E82), and a withheld read only for broken metadata or an expired lease; the client then shows a withheld notice and no attribution; (b) always keep a source-free attribution part outside the governed part (a second read).
Recommendation: (a). It matches E27 and AC10 for the normal case, needs no new read, and the docs state that a broken lease shows no attribution.

**G24.** A note on a shortlist with zero support rows: what is the LR3 owner entry?
Options: (a) a zero-row shortlist counts as available, with a synthetic owner entry (checked time from the transaction, empty expiries); (b) the page is withheld.
Recommendation: (a). The base page showed the text, and the shortlist has no source to withdraw.

**G27.** Should the export control be offered again for a shortlist that has a packet?
Options: (a) always offer it; a second click or tab makes a second packet; (b) offer it with the list of existing packets of that shortlist beside it and a confirm text.
Recommendation: (b). Packets count against 5,000, and the owner allows the duplicate by design.

**G28.** Does LR4 list a packet that was exported with `--include-synthetic`?
Options: (a) hide it, with `packet_count` and the cursor ignoring it; (b) list it with a marker and a link that gives 404 `synthetic_evidence_excluded`.
Recommendation: (a). LR5 already refuses it; a listed link that fails shows a dead end.
