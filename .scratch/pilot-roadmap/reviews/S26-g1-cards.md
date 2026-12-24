# S26 gap cards

**G4.** A saved claim that cannot be read (damaged digest, outcome or time): what does an exact replay give?
Options: (a) 409 `cost_scope_request_conflict` and keep the row; (b) `duplicate` with the readable keys and the unreadable marker in the others; (c) 503.
Recommendation: (a). A claim that cannot prove its body cannot prove an equal replay, and no write happens. The operator sees the named reason and can repair the row.

**G11.** Should a value that no producer writes but the type reader accepts (blank text, a currency `usd`, an entry currency different from its scope, a time outside the period) read as the marker?
Options: (a) the reader checks each single-field rule of its producer (`text()`, currency pattern) and one cross-field rule: an entry currency equals its scope currency; (b) type only, as AC6 lists.
Recommendation: (a). The Definitions line says a value that its producer does not write is the marker, and a cross-currency entry would break "no pooled total" (S26-A04).

**G13.** How is a decimal string shown when Python reads it but it is not the spelling that `amount()` writes (`"1_000"`, `" 5 "`, full-width digits, `"0.50"`)?
Options: (a) the marker; (b) show `amount(Decimal(value))`; (c) show the stored text.
Recommendation: (a). Only `amount()` writes this field, so another spelling is damage. One rule also keeps the sums and the shown value equal.

**G15.** A damaged cost value makes TR4 (strict `task_operations`) fail while SR4 shows the marker. What should the S1 task view do?
Options: (a) keep TR4 strict (S13 behavior): SR4 shows the marker and the inspector shows its error text; add one row that proves SR4 still renders; (b) change `TaskLineage.read` to use the tolerant `task_operation_views`.
Recommendation: (a). S26 does not own TR4, AC6 says the strict path keeps its result, and a change of S13 output is outside the spec. State the limit in the contract.

**G16.** What is the display kind of `entries[].reason`, which holds an adapter code, a registered cost code, or operator free text?
Options: (a) kind `text`: show the stored text, and show the catalog text when the value is a registered code; (b) kind `code`: a free text becomes the marker.
Recommendation: (a). `record_uncertainty` writes free identifiers such as `counter_unavailable`, and these are producer-valid, so they must show.

**G19.** Which `retry_kind` and HTTP status does each S1 reason have?
Options: (a) 400 and 404 as in the contract; 409 `cost_definition_changed` and `cost_scope_request_conflict` with `new-human-request`; 409 `cost_scope_conflict` with `operator-reconciliation`; 503 `spending_operator_required` with `configuration-required`; (b) all 409 with `new-human-request`.
Recommendation: (a). A stored scope that differs from the file needs an operator, not a retry; this follows the M1 mapping (`monitoring_reads.m1_fault`).

**G20.** Which reducer event does a router-level SC1 error give (403 CSRF, 403 Origin, 413, 415, 400 with reason null)?
Options: (a) `refused` for each of these (nothing was written; keep F2; the next `submit` has a new `request_id`; for a stale CSRF token the screen asks for a reload); `uncertain` only for 5xx, a network failure and a timeout; (b) `uncertain` for all.
Recommendation: (a). The server refused before any owner call, so no claim exists. Treating 403 as `uncertain` would make `resend` loop on a stale token.

**G30.** When the first SR2 page changes (a new operation) and later pages are loaded, what does the client do?
Options: (a) a changed `next_cursor` of the first page drops the later pages and reloads them in order; (b) merge pages by `operation_id` and keep each page cursor.
Recommendation: (a). It keeps one rule: the list is the chain from the first page, so no row is lost between pages.

**G32.** What are the sources of `result_statement.observed_population`, `evidence` and `uncertainty.unknown_cost`, and of `freshness.checked_at`?
Options: (a) allowance view: scope-wide counts, `unknown_cost` true when the scope has an unresolved uncertainty or commitment, `checked_at` the owner read time added to the view as a key; SR3: the same scope-wide counts from `allowance`, plus the operation counts under their own keys; (b) SR3: operation counts only.
Recommendation: (a). Add `checked_at` to the allowance keys so that "from the other fields of the same body" holds, and name each count's scope in the key.

**G33.** What is `decision` when `blocked_reason` is null but `available_amount` is `0`, or the accounting period is not open?
Options: (a) `admission_open` only when `available_amount` is above 0 (or no ceiling reading is needed for a zero rate) and the period is open now; else `allowance_exhausted` or `period_inactive` as new values; (b) keep `admission_open` and show the figures beside it.
Recommendation: (a). S26-A01 shows `available_amount` `0` after the race; a screen that says "open" there is false. Add the two values to the code maps. The period check needs the owner clock (G32 `checked_at`).

**G35.** A definition that `differs` from its stored scope: what does the row show?
Options: (a) the trusted-file fields and the stored allowance side by side, each labelled "trusted file" or "stored", and the stored currency and period beside the allowance; (b) only the stored values.
Recommendation: (a). The operator needs both to see the difference; the labels keep currencies from being read as one.

**G38.** After an applied read with a changed digest while a lost response is pending (F4 and F5), what is offered?
Options: (a) F4 wins: `resend`, `discardUncertain`; the changed digest shows as text; (b) all of both rows.
Recommendation: (a). R3 allows only `resend` while F4 is set, and `resend` sends the old body unchanged (E89).

**G45.** Should `cost_scope_requests` have a row limit?
Options: (a) no limit (one local operator; one row of under 1 KB per request); (b) a limit and a new reason.
Recommendation: (a). A limit adds a code and a text for a route that needs a trusted operator; state the choice and its reason in the contract and in the ADR.
