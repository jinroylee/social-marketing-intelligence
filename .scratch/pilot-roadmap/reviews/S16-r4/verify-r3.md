# S16 round 4 — independent verification of round 3 corrections

Source HEAD verified: `e136adcb47dc3afbbabfe52225034bebf21822d4`; product range ends at `2e0c487b13eeca1bd3e6eccd774b096fc528952c`. Source and tests were not edited. The binding input is `inputs/S16-r3-accepted.md`, read with the neutral summaries, staged contract/constraints/decisions/known issues and earlier accepted instructions. The staged full-suite log was **not opened**. No full suite or live provider call was run. The two focused database tests used the managed wrapper with the lead's exclusive DB slot, subsequently released.

| Accepted finding | Original severity | Behavioral verdict | Remaining reproduced product failure |
|---|---|---|---|
| C1 — edit fact boundaries and base after a receipt; reducer and checker | MAJOR, partial correction of S16-R2-C3 | **FIXED** | None found |
| C6 — recorded route-authority keys absent from the D1 schema | MAJOR | **FIXED** | None found |

These verdicts concern the binding behavior. C1 has explicit implementation-scope deviations, listed separately below. They are not presented as a reproduced user-visible defect or a new severity finding.

## C1: FIXED

Expected: an edit/row change after a save's send survives in-flight, uncertain and receipt/read intervals; a new command does not end that fact. A pre-receipt or stale read cannot end it or lower the base below the receipt. The qualifying applied post-receipt read ends the fact only without an open/uncertain command. An unequal read preserves `edited`, `texts` and `fields_touched`. Explicit recovery retains AC11 R4/R5 behavior.

Actual implementation:

| Obligation | Evidence at the review HEAD |
|---|---|
| A new command or exact resend preserves an existing fact | `src/smi_review/static/client/schedule-form.mjs:129` (`send`, null-only initialization), `:184` (retained command resend), `:242` (`markEdited`) |
| Every field and row change marks an open fact | `schedule-form.mjs:219` (`edit` handles timezone, local time, both integers and three keyword parts), `:319` / `:326` (add/remove) |
| A stale read does not apply, including one below the receipt floor | `schedule-form.mjs:142` (`apply` guards sequence, stored version and receipt version) |
| A read started before the receipt cannot end the fact | `schedule-form.mjs:148` requires `seq >= receipt.seq` and no in-flight/uncertain command |
| Unequal reads keep all three edit representations | `schedule-form.mjs:145`–`:160`: canonical equality and the fact determine `clean`; only the clean branch replaces document/text/touched fields |
| Both receipt outcomes record read sequence and highest outstanding receipt version | `schedule-form.mjs:344`–`:353` |
| Conflict/refusal of a later command preserves an earlier outstanding receipt fact | `schedule-form.mjs:356`–`:367`; a conflict/refusal before any receipt ends its own fact |
| Recovery below a receipt floor behaves as failed read; no lowered base/save | `schedule-form.mjs:264`–`:278` |
| Exact resend, checkSaved, keepMine, loadCurrent, reload keep their existing roles | `schedule-form.mjs:175`, `:245`, `:376`–`:402`; exercised below |
| Leave and revalidation use the same reducer/read sequencing | `src/smi_review/static/client/discovery.mjs:642`, `:658`, `:687` |

Independent artifact `verify-r3-matrix.mjs` tests the actual reducer, rather than copying its algorithm. It checks `edited`, `texts` and `fields_touched` separately across **306 field/event scenarios**: timezone, daily_at, lookback_days, daily_allowance, keyword key/query/subject_ids, adding a row and removing a row; accepted and duplicate outcomes; each of save/activate/deactivate/tick starting before the receipt read; later conflict/refusal; readFailed; withhold/navigation/locale; checkSaved; exact resend; keepMine/loadCurrent/reload; another revalidation; and an earlier-started read served either before or after the save commit. Row documents use complete, owner-valid added keywords.

Realism qualification: the 34 version-1 timezone-revert matrix scenarios are reducer-contract/synthetic inputs, because a configured accounting timezone cannot actually be changed by DC1 and its UI select is disabled. The other field rows use ordinary admitted document shapes. A further **8 real initial-save timezone scenarios** start from the actual version-0 defaults: choose Asia/Seoul, send, accepted/duplicate v1, edit the still-enabled timezone select back to UTC before the receipt read. They pass for all four intervening command events. This distinguishes broad reducer field coverage from a claim that a version-1 timezone-changing save can succeed.

Reproduction command (source cwd):

```text
node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/verify-r3-matrix.mjs
```

Literal final output (`verify-r3-matrix.log`):

```text
PASS 306 independent field/event scenarios; edited/texts/fields_touched checked separately
PASS 8 real initial-save timezone receipt scenarios; the 34 version-1 timezone rows are explicitly reducer-contract/synthetic
```

The committed focused regressions and three committed mutations were also independently executed:

```text
node --test --test-name-pattern='S16-R3-C1|an edit after the receipt|does not end the edit fact|failed post-receipt|started before the receipt' tests/client/schedule-form.test.mjs
```

Literal relevant output:

```text
send resets the fact: R7: a DR1 read replaced an edit made after the send
a stale read ends the fact or lowers the base: R6: an older DR1 result replaced a newer one
a recovery read ignores the receipt version: R6: an older DR1 result replaced a newer one
ℹ tests 15
ℹ pass 15
ℹ fail 0
```

Leave integration was tested separately:

```text
node --test --test-name-pattern='E89|beforeunload|unsaved' tests/client/discovery.test.mjs
```

Literal output (`verify-r3-leave.log`):

```text
✔ E78, E107: beforeunload prevents leaving only while the form differs from the stored document
✔ E89: pageshow, navigation, popstate and withhold keep the edits, the unknown command and the conflict; no command is sent
ℹ tests 2
ℹ pass 2
ℹ fail 0
```

### Checker oracle verification

The phase is modeled from command/edit/receipt/read events independently of `state.edited_since_send` (`tests/client/schedule-form-check.mjs:103`, `:144`, `:191`, `:228`). It keeps a phase across another command and exact resend, keeps the receipt read sequence/version, and ends only at the specified read/command boundaries. It checks the receipt floor on **every loaded event**, not merely the clean branch (`:147`). It also checks stale recovery failure (`:134`). Rejected older recovery reads remain covered by the twin-read oracle (`:120`); no old recovery exemption was reintroduced.

The two committed floor-related mutants can fail a generic R6 oracle first. Therefore I did **not** treat their passing tests as proof that each new oracle was evaluated correctly. Independent `verify-r3-oracles.mjs` changes one behavior at a time and requires the exact intended oracle string. It keeps the stored read unchanged in the floor mutant, and preserves the receipt floor in the stale-fact mutant.

Command:

```text
node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/verify-r3-oracles.mjs
```

Literal output (`verify-r3-oracles.log`):

```json
{"name":"receipt floor only","states":325,"violations":{"R6, R7: a DR1 read set the base below the receipt version":1},"paths":{"R6, R7: a DR1 read set the base below the receipt version":["save","apply","accepted","serve","loaded"]}}
{"name":"stale read ends fact only","states":5268,"violations":{"R7: a DR1 read replaced an edit made after the send":1},"paths":{"R7: a DR1 read replaced an edit made after the send":["editDifferent","save","editEqual","timerRead","serve","apply","accepted","loaded","serve","loaded"]}}
{"name":"recovery failure oracle only","states":1311,"violations":{"R5, R6: a recovery below the receipt version did not count as a failed read":1},"paths":{"R5, R6: a recovery below the receipt version did not count as a failed read":["save","bSaveEqual","apply","conflict","tick","keepMine","serve","bActivate","apply","accepted","loaded"]}}
```

```text
PASS each new oracle independently detects its targeted mutation
```

These are deliberate synthetic mutant implementations, not defects at HEAD. Their event counts are respectively 3, 7 and 8: `apply` and `serve` are internal uncounted transitions.

I additionally copied the pre-fix reducer from `4fc773fc` into OUT and ran the committed checker over a strict subset of its default budget (depth 7, the two edits, two saves, one tick and two timer reads, other optional events disabled). This independently demonstrates that both prior defect classes are visible to the corrected checker; all these paths are included in its default search space. `verify-r3-before-check.mjs` reports:

```text
states: 25382
R6: an older DR1 result replaced a newer one: 1464
  save > timerRead > serve > apply > accepted > loaded
R7: a DR1 read replaced an edit made after the send: 57
  editDifferent > save > editEqual > apply > accepted > save > serve > loaded
PASS pre-fix reducer exposes both correction classes within a subset of the default budget
```

The R7 path uses 6 counted events. The isolated stale-fact mutant above needs 7. The pre-fix R6 guard failure is already visible in 4 counted events. This is a subset proof, not a second claimed full-default pre-fix run.

The HEAD default-budget baseline command is:

```text
node --test --test-name-pattern='E79: the checker finds no broken' tests/client/schedule-form.test.mjs
```

Result: RUNNING when this report draft was written; final result to be appended before handoff. Output artifact: `verify-r3-checker-default.log`.

Invocation qualification: `tools/check.py:209` runs `[node, '--test', *tests]` without an explicit heap or concurrency option. This focused invocation uses the same `--test` mode plus the name filter and one file; its worker is Node v25.2.1, matching the documented local baseline (`docs/development.md:555`). It was launched directly, whereas recorded full checks remove inherited NODE_OPTIONS/NODE_PATH (`tools/h1/recording.py:20`; `docs/development.md:719`). I did not inspect environment values and cannot claim identical inherited runtime configuration. At elapsed 18:42 the worker was CPU-active (100.2%, CPU time 19:03.40, RSS 3,604,480 KiB). This observation is runtime accounting, not a performance finding.

### What the checker does and does not exhaust

The default depth remains **8**. It starts only at configured v1/offline with the representative D0 document and three actions (`schedule-form-check.mjs:94`). The event counts are bounded by `BUDGET` (`:39`): two edits (daily_allowance to stored/equal or 7/different), two saves, one activation/deactivation/tick/recovery/check/resend/reload, two timer reads, one loss of each kind, one B save/B activation/B deactivation, one read failure and **one row operation total**. Deliveries/owner actions are generated from the modeled network; apply/serve do not count toward depth. The alphabet-presence assertion says each event appeared somewhere, not that every pair/continuation occurred in one trace.

Explicit limits/exemptions:

- Timezone, daily_at, lookback_days and the three keyword-part edit values are **not checker events**. The model uses daily_allowance as representative. This is not a proof of a quotient for every field; the committed field regressions and independent field matrix supply separate coverage.
- `row: 1` permits add or remove, not an add-then-remove trace, multiple row operations or filling a new row's key/query/subjects. The independent matrix covers completed row add/remove reverts. The stub owner does not validate the blank keyword that add produces, so a modeled accepted save of that blank row is synthetic. No claim of real-owner validation coverage is made from it.
- More than eight counted events and larger per-event counts are outside the bounded proof. Many combined failed-read, resend, recovery and receipt continuations exceed depth 8; the direct reducer matrix/regressions exercise representative longer paths without calling them exhaustive.
- Version 0, initially live/unreadable state, no-role actions, arbitrary document sizes/invalid values and actual owner authority failures are outside this start state/stub model. C1's real version-0 timezone path was checked separately.
- Withhold, navigation and locale are probes in every reached state without branching/consuming budget (`:359`). They are checked as preservation transitions, not arbitrary interleaved histories. `beforeunload` is a screen listener, not a reducer event, and is covered by E78/E107.
- `loadCurrent` is intentionally exempt from edit-preservation comparisons (`:144`, `:157`): R5 explicitly asks to replace the form after this deliberate choice. It still must use the newest applied read and cannot bypass the receipt floor. `keepMine` and `reload` have no blanket edit-preservation exemption. A stale recovery below the floor is treated as failure before the loadCurrent exemption can apply.
- The R1 base-change check exempts the decided E90 keep-mine release (`:159`–`:167`). It checks that the release moves the base to the newest stored version. This is retained decided behavior, not a new C1 exception.
- State deduplication discards `result`, `notice`, `texts`, `fields_touched`, `locale` and irrelevant old request identities; it ranks sequence numbers and retains **both** reducer/model receipt sequence numbers (`:313`–`:334`). The omitted values are not inputs to later command/receipt decisions. The new R7 oracle checks document equality, not preservation of texts/touched by itself; their independent matrix checks are therefore material additional evidence. Queue entries are independent byte copies (`:346`), rather than retained zlib output-buffer views.

### C1 scope deviations (separate from behavioral verdict)

The accepted instruction said to keep the event alphabet/default budget and limit reducer edits to send/apply/accepted/duplicate. The actual correction adds addKeyword/removeKeyword to `ALPHABET` and `row: 1` to BUDGET (`schedule-form-check.mjs:39`–`:43`, `:265`), edits `resolveRead` for stale recovery (`schedule-form.mjs:264`), and edits conflict/refused (`:360`, `:367`). It also updates `docs/local-review.md` and the protected client `AGENTS.md`. The additions broaden row checking and preserve prior-receipt behavior in the tested paths, but they are literal deviations from the stated edit boundary; the lead should retain them in scope/sign-off accounting. I have no independently reproduced remaining product error from them and do not promote scope alone to a MAJOR/PARTIAL product finding.

## C6: FIXED

Expected: every key emitted by `OfflineRoute.discovery_authority()` is represented by labelled fields in both DR1 current authority and DR2, including all optional supplementation/discovery/selection policies; finite code values use maps and unknown fallback; new labels exist in EN/KO.

Actual owner writer: `src/smi_tasks/contracts.py:32`–`:51` adds discovery_context, optional discovery_policy and supplementation_policy, optional capability and selection_policy, then route/version/hash/path/limits. Dataclass fields come from `src/smi_tasks/discovery/policy.py:9` and `src/smi_tasks/supplementation/policy.py:31`. All are present in the shared `ROUTE_AUTHORITY` schema (`src/smi_review/static/client/catalogs.mjs:6051`–`:6057`), used by DR2 (`:6059`) and DR1 current (`:6071`). New field labels are in `DISCOVERY_FIELD_TEXT` (`:5899`–`:5906`) and both catalogs; finite supplementation field/route maps are at `:5638`–`:5643` and registered at `:6007`.

The committed regression (`tests/test_discovery_display.py:385`) creates a real live OfflineRoute with **all** optional policies, runs DC1/DC2 through ReviewApp on PostgreSQL, reads DR1/DR2, compares the owner/recorded/schema key trees and asserts literal EN/KO text for every new policy field. The focused managed command also executed the map-owner completeness test:

```text
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/uv-cache uv run --locked pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/verify-r3-pytest tests/test_discovery_display.py::test_s16_r3_c6_every_key_of_a_recorded_live_route_authority_shows_as_a_labelled_field tests/test_discovery_display.py::test_e41_each_discovery_code_map_holds_exactly_its_owner_set
```

Literal sanitized final output (`verify-r3-display.log`):

```text
========================= 2 passed, 1 warning in 1.66s =========================
```

Independent `verify-r3-display.mjs` walks the actual recorded bodies saved by that run. It separately checks every produced key, each label, each non-null value's readable display, every finite code map's entries and the unknown fallback, at both schema roots in EN/KO. It does not infer completeness from a manually repeated key subset.

```text
node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/verify-r3-display.mjs
```

Literal output (`verify-r3-display-node.log`):

```text
DR1.current/en: PASS all producer keys, field labels, leaves, finite codes and unknown fallback
DR1.current/ko: PASS all producer keys, field labels, leaves, finite codes and unknown fallback
DR2/en: PASS all producer keys, field labels, leaves, finite codes and unknown fallback
DR2/ko: PASS all producer keys, field labels, leaves, finite codes and unknown fallback
PASS 140 key visits, 116 leaf visits, 36 code-leaf visits (2 roots x EN/KO); real recorded owner output with all optional policies
```

Each root has 35 owner key nodes / 29 leaves. Present keys include route, route_version, manifest_hash, manifest_path, all four limits, all three discovery_context fields, all three capability fields, all seven selection_policy fields, all six supplementation_policy fields and both discovery_policy fields. The new closed field value `nickname` and supported route `brightdata-tiktok-profile` show catalog text; unsupported route codes show the unknown catalog fallback. Version/processing-revision values remain open owner strings (`validate` accepts arbitrary bounded nonblank revision/version strings), so their DATA schema kind is appropriate.

No missing owner-written authority field or unmapped new finite code was found. This is real owner/read output with simulated external I/O, not a live provider call. The independent deliberately unknown code used for the fallback branch is synthetic and is not reported as a defect.

## Shared-check evidence and limitations

The staged `S16-r3fix-check-record.json` is `valid: true`, sha `2e0c487b...`, exit 1 at the guard; Python and Node stages are `not_run` in that record. The neutral summary supplies the separate 6,822-pass managed full run with its two known flaky failures/one error, both affected tests passing alone, and 365 Node passes. I did not inspect the forbidden full-suite log or claim that the guard record itself proves those suite totals. No known/decided issue was re-reported.

No NOT FIXED/PARTIAL finding is offered, and there is no new candidate for merge from this verification.
