# S30-g1b decisions (Answerer)

## S30-G32
DECISION: a
RULE: An incomplete review with an uncorrected material error gives `failed` as the owner does, and AC10 says that an incomplete review with no such error stays `pending`.
WHY: A known uncorrected error is a fact about the reviewed items, and `assessment` is out of scope.

## S30-G33
DECISION: a
RULE: A default gap sentence is prefilled in the UI locale when the form is first drawn, an untouched default follows a locale switch until the user edits it, the stored text is the text shown, and the docs say that stored text is original input and is not translated later.
WHY: The user sees the default in their language and saves exactly what they saw.

## S30-G38
DECISION: a
RULE: Drop `checkSaved`; a `resend` with the same request ID returns `duplicate` and is the check.
WHY: No API key changes, and the resend is already safe.

## S30-G39
DECISION: a
RULE: A definite refusal that is not 400 or 409 (403 CSRF, 413, 415, 404, 503 `human_action_required`) gives `refused`, keeps the draft and gives the next `submit` a new request ID, and only a lost response, a network error or 503 `unavailable` gives `uncertain`.
WHY: A `resend` after a definite refusal cannot succeed and would loop, as in S26-G20.

## S30-G41
DECISION: a
RULE: After a receipt the client drops the list pages behind the first page, and "more" loads them again in order from the new first page.
WHY: The same rule as S26-G30, and no row is lost between pages.

## S30-G43
DECISION: a
RULE: Drafts and an uncertain send stay in the mounted screen state per campaign across the plan, note and packet views and Back until a page load, and Back to the campaign view restores them.
WHY: A lost F3 request ID would allow a duplicate plan.

## S30-G44
DECISION: a
RULE: The parity map records each of the three drops as a decision row: the 200 shell for an unknown campaign, a "more shortlists" statement with `shortlist_count` for the 51st and older, and typed text kept in the draft after a refusal.
WHY: Each drop stays visible, and more than 50 shortlists is rare in the pilot.
