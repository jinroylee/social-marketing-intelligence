# Operator scope selection and tolerant spending reads

Status: accepted for the local pilot.

## Context

Before this decision, a cost scope came only from the CLI (`configure-cost-scope --section NAME`) or from trusted Python. The cost pages were server HTML (`cost_views`) over the strict owner reads. A strict read fails as a whole when one stored value has an unexpected type. The S1 screen must show every operation and must let the named operator select a trusted definition from the browser.

## Decision

The browser can select one named definition of the trusted `[cost_scopes]` file and nothing else. SC1 (`POST /api/v1/spending/scopes`) and the CLI call one function, `smi_review.spending_scopes.apply_cost_definition`. Only the configured spending operator (`[review].spending_operator` or `--spending-operator`) can send SC1. The body names the definition and its digest; it holds no rate, ceiling, route binding or measurement.

### Claim table

`UsageAccounting.configure_scope_request` writes one row of `cost_scope_requests` and the scope in one transaction. The row holds the request ID, the definition name and digest, the digest of the request body, the outcome (`configured` or `unchanged`), the operator and the time. The claim of the request ID is checked before the definition: an exact replay gives the saved receipt (`duplicate`) also after the definition changed or left the file, and the same request ID with another body is a conflict that writes nothing. A row is never changed after its outcome.

### No row limit

`cost_scope_requests` has no row limit and no retention removal. One trusted local operator writes it, one row for each deliberate selection, and a row is less than 1 KB. A limit would remove the evidence that the claim gives. The readers check each column, so the table has no CHECK constraint.

### Tolerant fetch rule

SR1–SR4 use tolerant reads of `smi_costs`. A tolerant read never fetches a whole JSON column: SQL extracts each key as text, and Python decodes each value with the decoder of its field. A value that its producer does not write becomes the sentinel `UNREADABLE` in the owner and the marker `{"state": "unreadable", "code": "spending_value_unreadable"}` in the reply. The other values of the record stay readable. The arithmetic of the strict and the tolerant reads is one module, [`ledger.py`](../../src/smi_costs/ledger.py), so the two give the same figures for undamaged rows. An unreadable value propagates: an amount that depends on it is unreadable, never zero.

### TR4 limit

The `task_lineage` inspector reads TR4, which uses the strict cost reads of the task owner. A damaged cost value makes TR4 fail, and the inspector shows its error text. SR4 still renders the cost operations of the task with the marker in place of the damaged value. This decision does not change TR4.

## Alternatives

- A browser form for rates and ceilings: rejected. A rate or a ceiling is a trusted operator decision with its own CLI and its own audit; the browser has no stronger identity than the local actor.
- A strict read for the screen: rejected. One damaged value would hide every operation of the page.
- A whole-row JSON fetch with a tolerant decoder in Python: rejected. The driver decodes the whole JSON column first, so one damaged value can still fail the fetch.
- A row limit with removal of old claims: rejected. The claim must stay to give `duplicate` for an exact replay.

## Consequences

The server module of the legacy cost pages is removed; `/costs`, `/costs/{id}` and `/tasks/{id}/costs` serve the S1 shell. The installed table count is 98. The S1 reasons are a separate set of 11 codes; `COST_CODES` does not change.
