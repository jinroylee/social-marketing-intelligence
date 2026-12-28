# S29 correction round 2 — summary

Code head: `d5fb019d3d7a56031ae03653c9a58edddf576cf3`. Before: `b6640b6e` (`801d207d` with its report). Guard base: `c9907d36`.

| ID | Commits (test, fix) | Files |
|---|---|---|
| S29-R1K-1 | `dbd3b630`, `0d7bf89f` | `src/smi_review/static/client/inbox.mjs`, `tests/client/inbox-screen.test.mjs` |
| S29-R1K-2 | `ef098637`, `d5fb019d` | the same two files |

## What changed

- `reread` has the new parameter `newest`. When a newer read was applied, an answer changes neither the values nor the lease. This applies to the inspector, the event page, each page of the list and the channel panel.
- After the read, `reread` checks the lease, calls `shorten` for a governed body, checks the lease again and then applies the body. With no lease, it starts the read of the view again.
- An entry of a page has the new number `missing`. A receipt read that is older than the newest 404 of the view changes nothing.

## What did not change

`inbox-form.mjs`, the model checker, its constants, `freshness.mjs`, the server, the texts and the documents.

## Tests

22 new tests in `tests/client/inbox-screen.test.mjs`, and one new import line. No existing test line changed. No file of the guard list changed.
