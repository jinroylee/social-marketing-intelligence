# S26-g1 decisions (Answerer)
## S26-G4
DECISION: a
RULE: An exact replay of a saved claim that cannot be read gives 409 `cost_scope_request_conflict`, writes nothing and keeps the row.
WHY: A claim that cannot prove its body cannot prove an equal replay, and a 503 is not allowed for stored damage.
## S26-G11
DECISION: a
RULE: The reader checks each single-field rule of the producer (`text()`, the currency pattern) and the cross-field rule that an entry currency equals its scope currency, and a value that fails shows the marker.
WHY: A value that no producer writes is damage, and a cross-currency entry must never be pooled.
## S26-G13
DECISION: a
RULE: A decimal string that is not the exact spelling that `amount()` writes shows the marker.
WHY: Only `amount()` writes the field, and one rule keeps the sums and the shown values equal.
## S26-G15
DECISION: a
RULE: TR4 stays strict, SR4 shows the marker and the inspector shows its error text, one row proves that SR4 still renders, and the contract states this limit.
WHY: S26 does not own TR4, and S13 output must not change.
## S26-G16
DECISION: a
RULE: `entries[].reason` has kind `text`: it shows the catalog text when the value is a registered code and the stored text otherwise.
WHY: Adapter identifiers and operator notes are producer-valid and must show, not become the marker.
## S26-G19
DECISION: a
RULE: S1 reasons use 400 and 404 as in the contract, 409 with `new-human-request` for `cost_definition_changed` and `cost_scope_request_conflict`, 409 with `operator-reconciliation` for `cost_scope_conflict`, and 503 with `configuration-required` for `spending_operator_required`.
WHY: A stored scope that differs from the file needs an operator, not a retry, as in the M1 mapping.
## S26-G20
DECISION: a
RULE: A router-level SC1 error (403 CSRF, 403 Origin, 413, 415, 400 with reason null) gives `refused`, keeps F2, gives the next `submit` a new `request_id` and asks for a reload for a stale CSRF token, and only a 5xx, a network failure or a timeout gives `uncertain`.
WHY: Nothing was written, and `resend` must not loop on a stale token.
## S26-G30
DECISION: a
RULE: When the `next_cursor` of the first SR2 page changes, the client drops the later pages and loads them again in order.
WHY: One rule (the list is the chain from the first page) and no row is lost between pages.
## S26-G32
DECISION: a
RULE: The allowance view gives the scope-wide counts, `unknown_cost` true when the scope has an unresolved uncertainty or commitment, and `checked_at` as a new key with the owner read time, and SR3 gives the same scope-wide counts plus the operation counts under keys that name their scope.
WHY: Each shown fact then comes from the same body, and no count is read with the wrong scope.
## S26-G33
DECISION: a
RULE: `decision` is `admission_open` only when `available_amount` is above 0 (or a zero rate needs no ceiling reading) and the period is open now, else the new values `allowance_exhausted` or `period_inactive`, each with EN and KO text in the code maps.
WHY: A screen that says "open" when nothing can be admitted is false.
## S26-G35
DECISION: a
RULE: A definition that differs from its stored scope shows the trusted-file fields and the stored allowance side by side, each labelled "trusted file" or "stored", with the stored currency and period beside the allowance.
WHY: The operator must see both sides to fix the difference, and the labels prevent pooled currencies.
## S26-G38
DECISION: a
RULE: While F4 and F5 are both set, only `resend` and `discardUncertain` are offered, and the changed digest shows as text.
WHY: R3 allows only `resend` while F4 is set, and `resend` sends the old body unchanged.
## S26-G45
DECISION: a
RULE: `cost_scope_requests` has no row limit, and the contract states this choice and its reason.
WHY: One trusted local operator writes small rows, and a limit would add a code and a text with no user value.
