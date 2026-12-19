# S16 round 3 hunt: lens L1 (spec intent)

Tree: HEAD 0b1e4925; product range b1220cd7..4fc773fc. Inputs: OUT/inputs/*, contract, constraints, decided list, known issues, r1 and r2 accepted lists.

## S16-R3-L1-1: a read that started during the save and arrives after the receipt ends the edit protection, so the receipt read replaces an edit that was changed back during the save

- Class: spec-intent (R7 and the class of S16-R2-C3), test-gap (the checker oracle copies the implementation's reading).
- Severity: MAJOR. This is the class of the accepted S16-R2-C3 (MAJOR): an edit that the user changed back during the save is silently replaced, and the form shows clean. The trigger is a race between two responses, so the lead may grade it lower. It is not synthetic: the contract's own checker model produces this order.
- Location: `src/smi_review/static/client/schedule-form.mjs:138-156` (`apply`). Line 139 rejects a read only by its sequence number or by `read.version < next.stored.version`. It does not compare the read version with the receipt version (`base_version`, set at line 334). Line 144 then ends `edited_since_send` at the first applied read after the receipt, also when that read is older than the receipt version. Lines 148-152 then move `base_version` back to that older version.
- Expected:
  - Contract AC11 R7: "The form is clean only when `edited` equals the stored document of the next DR1 read; an edit made during the command stays."
  - Accepted S16-R2-C3 (r2-accepted.md), "Behaviour to reach": "Scope: an edit made after a save was sent, while it is in flight, ...". "A DR1 read never replaces such an edit, whether it is the read after the receipt or a timer, focus or shared read during the command."
  - The R7 receipt rule moves `base_version` to the receipt version. A read of an earlier version must not move it back.
- Actual: stored v1 has cap 50. The user edits the cap to 55 and saves r1. During the flight, a timer read starts. The server serves that read before the commit, so it holds v1. The user changes the cap back to 50. The receipt `accepted` v2 arrives first, and then the timer read (v1, cap 50). `apply` accepts the timer read: its seq 1 ≥ `last_read_seq` 0, and its version 1 is not below the stored version 1. The edit equals the v1 document, so the read counts as clean. It also sets `edited_since_send` to null and sets `base_version` back from 2 to 1. Next comes the receipt read (v2, cap 55). The form now counts as "unchanged since the last read", so it takes 55. The user's 50 is lost, the form is clean, and the screen shows no `newerVersion`. The result is the same for a `duplicate` receipt.
- Reproduction (real input): run `node OUT/scratch-L1/probe-r7-stale-read.mjs`. The probe calls only the exported `initialForm` and `reduceForm`. Literal output:
  ```
  --- accepted
  edit 55                                      {"cap":55,"text":"55","dirty":true,"base":1,"stored":1,"ess":null}
  save r1 (in flight)                          {"cap":55,"text":"55","dirty":true,"base":1,"stored":1,"ess":false}
  timer read started seq 1                     {"cap":55,"text":"55","dirty":true,"base":1,"stored":1,"ess":false}
  edit back to 50 during the flight            {"cap":50,"text":"50","dirty":false,"base":1,"stored":1,"ess":true}
  accepted v2; receipt read seq 2              {"cap":50,"text":"50","dirty":false,"base":2,"stored":1,"ess":true}
  timer read seq 1 arrives (v1, cap 50)        {"cap":50,"text":50,"dirty":false,"base":1,"stored":1,"ess":null}
  receipt read seq 2 arrives (v2, cap 55)      {"cap":55,"text":55,"dirty":false,"base":2,"stored":2,"ess":null}
  --- duplicate
  (same lines; the final state is cap 55, clean, base 2)
  ```
  The expected final state follows the R7 and R2-C3 wording: cap 50, dirty, `base_version` 2. After the stale read, `base_version` must stay 2, not go back to 1.
- Why the input is real:
  - The review server is a `ThreadingHTTPServer` (`src/smi_review/server.py:21`), so DR1 can be served during DC1, before its commit.
  - The screen numbers each freshness read at its start (`discovery.mjs:644-646`) and gives the response to the reducer when it arrives (`discovery.mjs:657`). The receipt read is a separate `api.read` (`discovery.mjs:158`). The two responses can arrive in either order, and the DR1 body (up to 100 occurrences) is much larger than the receipt.
  - The contract checker models exactly this order: "A DR1 read is served (its snapshot is taken) and later delivered or failed, in any order with other reads" (`tests/client/schedule-form-check.mjs:7-8`).
- Test gap: the checker oracle copies the reducer's rule instead of R7. The R7 fact `phase` ends "at the first DR1 read applied while no command is in flight or unknown" (`schedule-form-check.mjs:21-23`, code at line 133). That includes a read older than the receipt version. For this reason the checker accepts this sequence at its default budget (the sequence is about 7 events: editDifferent, save, timerRead served before the apply, editEqual, accepted, loaded of the timer read, loaded of the receipt read). The new tests (`tests/client/schedule-form.test.mjs:421-463`) deliver only the receipt read, or a read during the flight. None delivers a read that started before the receipt after the receipt.
- Instances of the class:
  1. `accepted` receipt, then a pre-receipt read (version < receipt version) that arrives before the receipt read: shown above.
  2. `duplicate` receipt: the same (probe second block).
  3. An exact `resend` after `uncertain` (the edit is made while the result is unknown): the resend keeps `edited_since_send` true. Its receipt is followed by the same stale-read order and gives the same result through the same line 144.
  4. The temporary `base_version` regression (2 → 1) at line 152. It holds between the stale read and the receipt read. A save in that window carries `expected_head` 1 and gets a head conflict, although the receipt showed version 2.
- Not on the decided or known lists. S16-R2-C3 was corrected for the receipt read and for reads during the flight. This interleaving (a read served before the commit and delivered after the receipt) is new evidence on the same class. S16-R2-C4 to C8 are unrelated.

## Probes run with no finding

- `stored.bounded_loads` (S16-R2-C1): I read the token regex, the cut at `DECODE_DEPTH + 1` and the fallbacks for unbalanced or non-UTF-8 text. Brackets inside JSON strings and escaped quotes are skipped. The cut replaces only a value container, never a key. I found no spec deviation.
- `_command` order against AC4: authority, saved request (G1 mode through `configuration_mode`), unreadable state (R1-C2 bytes, R1-C6 allowance through `field_valid`), head, rules, clock. This matches. The timezone membership check runs after the saved request, which is consistent with the definition (it depends on the stored zone).
- `tick` (R1-C4 missing row, R1-C2 bound, bounded authority, `readable_mode`): this matches AC4 and AC14.
- Allowance fallback (R1-C6): `limit` and `remaining` are unreadable outside 1 to 100,000. The day-row path is unchanged (E27).
- Reducer R3 resend (S16-R2-C2): every kind resends the retained body. The R9 gate holds for a save. The `recent` path after a check gives a new `edited_since_send` false.
- Reducer R7 with a read during the flight, a read of the saved version, check reads and conflict or refusal ends: no deviation besides the finding above.
- DR3 projection and the screen staleness (AC9, S16-Q12): the top `next_due` comes only from running instances, and the panel hides `next_due` and labels "last recorded" when not current.
- `scheduled_live_authority`: `route.snapshot` maps `OSError` to `invalid_offline_route`, so DR1 does not turn into 503 for a missing manifest.
