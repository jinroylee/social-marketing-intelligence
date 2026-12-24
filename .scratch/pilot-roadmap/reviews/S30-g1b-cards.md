# S30 gap cards B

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
