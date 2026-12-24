# S30 gap cards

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

**G32.** Incomplete review (2 of 3) with an uncorrected material error: `pending` or `failed`?
Options: (a) follow the owner (`failed`); change AC10 to say that an incomplete review without such an error stays `pending`; (b) change `records.assessment` to `pending` for an incomplete review.
Recommendation: (a). The contract puts `assessment` out of scope, and a known uncorrected error is a fact about the items that were reviewed.

**G33.** Default gap sentences in the plan form: which language is stored?
Options: (a) the sentence of the UI locale when the form is first drawn; an untouched default follows a locale switch until the user edits; the stored text is whatever was shown; (b) always store the English text, show the catalog text as a placeholder only.
Recommendation: (a). It keeps the base behaviour (a prefilled value) and R8; the docs say the stored text is the original input and not translated later.

**G38.** `checkSaved` has no field to match a saved revision.
Options: (a) drop `checkSaved`; `resend` with the same request ID returns `duplicate` and is already the check; (b) add `request_id` (the P1 part only) to the LR2, LR3 and LR4 items.
Recommendation: (a). It changes no API key and removes one event from the checker alphabet.

**G39.** Which reducer event does a definite refusal that is not 400 or 409 give (403 CSRF, 413, 415, 404, 503 `human_action_required`)?
Options: (a) `refused` (no write is possible; keep the draft; the next `submit` makes a new request ID); `uncertain` only for a lost response, a network error and 503 `unavailable`; (b) `uncertain` for every 5xx.
Recommendation: (a). A `resend` after a definite refusal cannot succeed and would loop (the same class as S26 G19).

**G41.** After a receipt, what happens to list pages loaded behind the first page?
Options: (a) drop the later pages and let "more" reload them in order from the new first page; (b) merge by item ID and keep each page cursor.
Recommendation: (a). One rule, no lost row between pages (the S26 rule).

**G43.** Do drafts and an uncertain send live across in-app navigation (plan, note, packet views) and Back?
Options: (a) keep them in the mounted screen state per campaign until page load; Back to the campaign view restores them; (b) discard them on leaving the view, and block leaving while F2 or F3 holds.
Recommendation: (a). Plan, note and packet are one shell, and a lost F3 request ID would allow a duplicate plan.

**G44.** The parity map drops three base facts without a decision: unknown campaign 404 becomes 200 (AC1 states it), "all shortlists" in the note select becomes the 50 newest (LR1 cap), refused-form values are typed text and not parsed lists.
Options: (a) record each as a decision row in the parity map (the 200 shell, a "more shortlists" statement with `shortlist_count` for the 51st and older, typed text kept in the draft); (b) add a control that loads older shortlists.
Recommendation: (a). A campaign with more than 50 shortlists is rare in the pilot; the statement keeps the drop visible.
