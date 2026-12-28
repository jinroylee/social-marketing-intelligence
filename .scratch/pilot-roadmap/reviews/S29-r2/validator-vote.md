# S29 focused check of the round 1 corrections

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/6266a1b5b3d342d88eef91069a329aaa/tree; `git rev-parse HEAD` = b6640b6efb437e55b7013f9e34ca0902ea38b85a (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD).

Counts: BLOCKER 0, MAJOR 0, MINOR 2. C2 and C3 reach the binding behaviour. C1 reaches it for bodies and for 404 answers. Two paths of the shared function `reread` remain.

## Findings

### S29-R1K-1: MINOR. An older inspector answer that is ignored can still clear the newer values

- Class: rest of C1. Input: real, but rare.
- Location: `src/smi_review/static/client/inbox.mjs:519` and `:521` (`reread`). `applyInspector` ignores the older body, but `reread` then gives its envelope to `open.handle.shorten`. When the deadline of that envelope has passed, or when the older answer is `withheld`, `freshness.mjs` clears the view, and the inspector loses the values of the newer read.
- Expected: the accepted C1 text, "an inspector read answer changes nothing when a read with a higher number was already applied". Also the interface text of `shorten`: it takes the metadata of a page "that the caller applied".
- How the input occurs: `display_valid_until` comes from `policy.expires_at` of the published support (`src/smi_ingestion/support/reader.py:369`). The receipt read starts before that time and its answer arrives after it. A focus or timer read with a higher number was applied before.
- Reproduction (`probes/probe3.mjs`, recorded envelopes, real API client, freshness controller and screen):
```text
inspector (support ends while pending) values shown after the newer body true after the older answer false
inspector (support stays) values shown after the newer body true after the older answer true
event page (support ends while pending) values shown after the newer body true after the older answer false
event page (support stays) values shown after the newer body true after the older answer true
```
- An older `withheld` answer gives the same result (`probes/probe.mjs`, third case).
- Effect: the outcome, the history and the email state leave the inspector, with the text "The values are removed because they are not current." The next revalidation (at most 15 s) shows them again. No withdrawn value returns.
- Why MINOR: the input is rare, the screen removes values and shows none that it must not show, and it corrects itself. The code had this behaviour before the correction. The event page has it too, where R8 of AC17 permits a withhold.
- Partial-correction rule of REVIEW.md: I did not apply it. The AC19 sentence about the removal of links after a withdrawal holds on this path. The coordinator can decide differently, because the accepted text says "changes nothing".
- Correction: in `reread`, do not give the envelope of an answer to `shorten` when `take` did not apply that answer.

### S29-R1K-2: MINOR. A receipt read that arrives after the lease end shows governed values again

- Class: freshness (AC19, column "Lease end": "withholds it"). It is next to C1 and not a regression of the correction. Input: real, but rare.
- Location: `src/smi_review/static/client/inbox.mjs:515-521` (`reread`). The lease is checked only before the read. After it, `take` applies the body, and `shorten` does nothing when the view has no lease and no pending read, also when the deadline of the body has passed.
- Reproduction (`probes/probe2.mjs`): the support ends 3 s after the open, and the receipt read is pending for 1.5 s across that time.
```text
list support ends 3 s after the open; links before 1 after the lease end 0 after the receipt read (pending 1.5 s) 1 10 s later 1 reads 2
event support ends 3 s after the open; links before 1 after the lease end 0 after the receipt read (pending 1.5 s) 1 10 s later 1 reads 2
```
  The first word is the view: `list` is the inspector beside the list, `event` is the page `/inbox/{id}`.
- The same cause gives a second order: a newer answer is `withheld`, then the older receipt body arrives and its publication link returns (`probes/probe.mjs`, fourth case). `applied` does not record a withheld answer.
- Effect: a publication link whose support ended is on the screen again until the next revalidation (at most 15 s). It is a link and not a source text.
- This corrects my round 1 note. That note said that values return after a lease end only when a read is pending for longer than 10 s. A support that ends during a short read is sufficient. The accepted list marks that note as optional, and the summary of the correction does not say that it was done.
- Correction: in `reread`, after the read, apply a governed body only while the view has a lease and the deadline of the body has not passed; else start the read of the view again, as line 515 does.

## Checks with no finding

### C1
- Writers of the inspector values: `setInspector` is the only one. Its callers are `applyInspector` (`show`, the 404 of the freshness read, the success and the 404 of the receipt read) and `lost` without a number (lease end, withheld answer, invalidation). A search for `.data =`, `entry.state =`, `Object.assign` and `lose(` found no other writer for the inspector.
- A body and a 404 below `applied` or below `floor` change nothing, in both orders. The newest receipt read replaces the values (R5). The `markRead` then `markUnread` case is correct.
- `inbox-form.mjs`, its checker, its mutants and `freshness.mjs` have no diff. `inbox-form.test.mjs`: 12 passed.
- `inbox-screen.test.mjs`: 36 passed. With `inbox.mjs` of eb0ccc42 in a scratch copy: exactly the 4 new tests fail and 32 pass.

### C2
- `probes/test_predicates.py` (managed run `validator-20261228183821-46374`, 1 passed): no hostile form was accepted and no valid form was refused. The forms were case, white space, a line end, unicode digits, a boolean or a float as a number, texts of 1,100,000 characters, other UUID and ISO 8601 spellings, a changed marker, and missing and added keys. The valid forms had the first and last times, a sender of 254 characters, the largest version and number 10.
- All four layers check each leaf, `status` included. `_duplicate`, the rebuild, the request digest, `schema.sql` and `codes.py` did not change.
- The three existing E208 inputs, E95 and the new tests pass at the review head. With `store.py` and `contracts.py` of eb0ccc42 in a scratch copy, the 3 cases of `test_e208_a_damaged_leaf_of_a_receipt` fail and the other 9 selected tests pass. Those 9 include the controls for a valid saved receipt, which must also pass on the old code.

### C3
- The two sentences (`docs/monitoring.md:439` and `:564`) say what N1 does, and the two labels are the same as before.
- I searched the tracked Markdown files without `.scratch` for the pattern and for the same meaning in other words (before, follows, precedes, grouped, order, for each method). No active document states the retired order.
- With the old `docs/monitoring.md` in a scratch copy, `test_no_active_document_states_an_inbox_order_by_method` fails and names the two sentences. The E233 test did not change.

### Tests
- The diff of `tests` removes or changes no existing line. It only adds lines, in three S29 files.
- `tests/test_s29_commands.py` and `tests/test_s29_docs.py` at the review head: 56 passed, 1 failed. The failure is `test_e232_each_registered_literal_of_the_new_client_modules_has_one_used_entry`: "the locked Acorn 8.15.0 package is missing" from `tools/node_modules` of this worktree. It is a missing prerequisite of this worktree and not a finding. Thus I did not verify E232 here. The correction adds only the text `'shown'` to code lines of `inbox.mjs`, and that text was there before.
- `node tools/check_client.mjs` passed (5,024 keys). `freshness.test.mjs`: 25 passed.
- I did not run the full suite and made no live provider call.

To run a client probe, copy the `.mjs` files of `probes/` to `tests/client/` of a copy of the tree.
