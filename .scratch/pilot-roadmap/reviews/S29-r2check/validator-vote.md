# S29 focused check of the round 2 correction

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/61a3ab90d8be49cba9872c81a0e4f397/tree; `git rev-parse HEAD` = d5fb019d3d7a56031ae03653c9a58edddf576cf3 (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD).

**NO FINDINGS.** BLOCKER 0, MAJOR 0, MINOR 0. S29-R1K-1 and S29-R1K-2 reach the binding behaviour on each instance, within the known limit of S29-D10. C1 of round 1 still holds.

## S29-R1K-1: corrected
- `reread` (`src/smi_review/static/client/inbox.mjs:514-534`) calls `newest()` before it reads the envelope. The three callers give the R1 rule of their read: `newestPage` (each list page and the event page), the channel numbers, and `newestInspector`.
- `probe.mjs` and `probe3.mjs` of round 1: the newer values stay after an older body whose support ended and after an older `withheld` answer, in the inspector. On the event page they stay after the older body whose support ended.
- New `probe4.mjs`, part C: the same result on page 2 of the list, for both older answers. The newest answer still applies there: a `withheld` answer removes the page, and an ended support starts a new read.
- The tests cover the event page and the channel with an older `withheld` answer.
- The newest receipt read still replaces the values (R5).

## S29-R1K-2: corrected
- `probe2.mjs`: after the lease end, the late receipt body shows 0 publication links in both views (it was 1), and the view reads again (3 reads).
- The order "newer answer `withheld`, then the older body": the link does not return (`probe.mjs`, fourth case).
- `probe5.mjs`: an older own read with a 30 s support does not make the lease of a newer receipt body longer. The values leave when the 4 s support of the receipt body ends.
- NR1 and NR2 always go through `compose_governed`, so no source-free answer of these reads can avoid the lease check.

## Tests
- No diff: `inbox-form.mjs`, `freshness.mjs`, `inbox-form-check.mjs`, `inbox-form.test.mjs`, `docs`, `tools`. The test diff has 110 added lines, one of them an import, and 0 removed lines.
- At the head: `inbox-screen` 58 passed, `inbox-form` 12, `freshness` 25, `inbox-display` 8; 0 failed. `check_client.mjs` passed (5,024 keys).
- Managed run of `test_s29_screen.py`, `test_s29_client_display.py` and `test_s29_docs.py`: 31 passed, 1 failed. The failure is E232: the Acorn package is missing from this worktree. I made the same comparison with the Acorn package of the main checkout (`probes/e232.py`): the hits equal the entries.
- Reverted parts, each in a scratch copy, with the number of failed tests of `inbox-screen.test.mjs`:

| Reverted part | Failed |
|---|---|
| both fixes (`b6640b6e`) | 18 |
| R1K-2 only (`0d7bf89f`) | 11 |
| `newest()` check, all callers | 8 |
| `newest()` of the pages (list and event page) | 5 |
| `newest()` of the inspector | 2 |
| `newest()` of the channel | 1 |
| `entry.missing` | 1 |
| first lease check after the read | 1 |
| deadline check before `take` | 3 |
| a `withheld` answer is ignored | 4 |

- 18 of the 22 new tests fail when the fixes are reverted. The other 4 ("the newest receipt read clears the values when it is withheld") are controls: they also pass on the old code, because that behaviour did not change. They fail when `reread` ignores a `withheld` answer. This is not a finding.

## The writer's observation: not a finding
An own read that started before a receipt read can still clear the newer values (`probe4.mjs`, part A).

| Older own answer | Inspector | Event page |
|---|---|---|
| `withheld` | cleared | cleared |
| body whose support ended | cleared | cleared |
| 404 | values stay | cleared |
| body with the withdrawn link | values stay, no link returns | values stay, no link returns |
| 503 | values stay | values stay |

- No value appears that must not appear. In each cleared case the values were back after the next revalidation (15 s).
- AC19: the correction of the lease end only withholds earlier. No sentence of AC19 forbids it.
- AC17: R1 alone could be read against it ("changes nothing"). R8 and end events e2 and e4 make a withhold a separate event with no read number, and S29-D10 decides that R8 permits it.

## Known limit of S29-D10 (not reported again)
An older 404 of a receipt read still clears the event page (`probe4.mjs`, part B), and the next revalidation shows the values again. The ticket text names the 404 for the event page, but S29-D10 binds and puts this case in the backlog. The inspector does not have this limit.

## Not done
No full-suite run, no browser check, no live provider call. Nothing was written in the tree.

Probes and logs: `probes/`. Scratch copies and TAP output: `scratch/`. To run a client probe, copy the `.mjs` files of `probes/` to `tests/client/` of a copy of the tree.
