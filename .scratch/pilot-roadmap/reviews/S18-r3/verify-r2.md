# S18 round 2 correction verification

Activation, recorded before product inspection:

```text
pwd: /Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree
HEAD: 560e3546009ce1631f95d864cb803bcaa43f0309
branch: (empty; detached HEAD)
```

Pinned identity matches. Product range reviewed: `6ae04fc7d86b72dc17950848e80fb9cbfa996219..3ee521618615a9aaaf3e88ac28792608ba3a2a61` for the requested paths. `git diff --stat 3ee521618615a9aaaf3e88ac28792608ba3a2a61 560e3546009ce1631f95d864cb803bcaa43f0309 -- src tests tools docs pyproject.toml implementation-roadmap` prints nothing: integrated product state equals the correction head. Worktree unchanged (`git status --short` empty). No DB command, provider call, full suite rerun, forbidden report/directory, or source write.

Plan gate: `plan-gate.md`. Binding references: staged S18-r2-accepted.md C1–C4, S18-constraints.md S18-R2-C2, current authorized tracked `.scratch/pilot-roadmap/contracts/S18-contract.md` AC5/AC7/AC15 (same relevant correction text as staged contract). These are verification judgments, not votes.

| Accepted finding | Original severity | Verification |
|---|---|---|
| C1 ordinary page display deadlines | MAJOR | FIXED |
| C2 hidden detached branch roots after F9 | MAJOR | FIXED |
| C3 native activation of row buttons | MAJOR | FIXED |
| C4 one-neighbor/empty branch notices | MAJOR | FIXED |

No NOT FIXED/PARTIAL item; no correction candidate generated.

## C1 — FIXED

The entire ordinary-page class passes through `graph-state.mjs:373` applyPage. `lease` at :368 emits exactly once for non-replay requests, including first/more/retry/reload/filter pages, policy pages (:400) and withheld pages (:380). Replay pages return their metadata through the replay envelope, without lease effects. Errors, unreadable pages, losses, mismatched generations/tokens and late removal-only pages emit no lease. The first seed read and first-load recovery are replay reads; ordinary seed more/retry/reload use the same applyPage path as branches.

`graph.mjs:460` hands the effect envelope to the view for the current search. `freshness.mjs:129` shorten validates metadata, clears withheld/invalid/expired outcomes, and takes minima of existing wall/monotonic deadlines. It starts no read. The pending-generation cap at :139 survives into the pending replay's lease calculation (:107); a later deadline cannot extend an existing lease. The next replay can establish its own lease. The source shape rejected earlier by api.mjs is a lost read rather than an applied page, consistent with the shared transport rule.

Committed tests at `graph-state.test.mjs:1409`, `freshness.test.mjs:129`, `graph.test.mjs:1372` and following cover effects and exclusions, first/more deadlines, later-deadline control, withheld EN/KO and filter pages arriving while replay is held. The C1 mutation is rejected with R10. Independent `verify-probes.mjs` additionally mounts seed more/retry/reload, branch first/more/retry/reload, filters, both policy statuses and metadata with a future checked time: each expires at 5 seconds (or immediately with invalid_metadata), empties nodes/edges/rows and starts no deadline read.

Contract AC5 effects/AC7/AC15 now name lease and its exact exclusions/concurrent cap. `static/client/AGENTS.md:9,:31` and `docs/local-review.md:1036` describe the new API and graph use. No graph-local polling timer was added.

## C2 — FIXED

`graph-state.mjs:659` withhold retains each target's rootValue while clearing page values. `visible` (:119) returns no governed values during F9, regardless of cause. `finishReplay` (:497) ends F9 only with no failed page; roots regain visibility using the retained in-memory root values. Root values participate after page values in precedence. `removeIds` (:263) nulls every matching rootValue across all branches, both for current policy pages and late restart removals. Existing barriers still fence ordinary and buffered older replies. Removed detached roots cannot be reconstructed from geometry or their branch pages, which do not contain their root.

Committed reducer tests at `graph-state.test.mjs:1344,:1363` exercise all four F9 reasons, hidden entities/relationships, good recovery, permanent root removal, and failure keeping F9. The mounted 45-second lost-network recovery at `graph.test.mjs:1330` checks m/q/the edge and the m@A branch heading. Both new root mutations fail with their named R10/R9 rules.

Independent probes check all four reasons × eight detached-root outcomes: ok, empty, root_unavailable, restart_required listing the root, error, lost, withheld, stored_state_unreadable. Good ok/empty outcomes restore m; failure outcomes keep F9; either root-removing policy nulls the value and a later good replay still cannot resurrect it. Additional A/B-open cases check every root, not only m. These are real-shape client paths; deliberate response/status substitutions are probes of documented API classes, not evidence of a new production finding.

Contract R1/R9 and AC15 include the Answerer retention mechanism. ADR 0025, Client state, and `static/client/AGENTS.md:31` distinguish hidden memory from rendered values and describe root removal. No root value is written outside screen memory.

## C3 — FIXED

`graph.mjs:1019` leaves Enter and Space from a button inside a list row to native activation. It returns before selection or preventDefault. Every current row button is a plain button with text (entityRow/relationshipRow at :819,:834; branch control buttons use the shared constructor), so the event target guard covers their real DOM structure. Entity buttons: select, expand, pin, unpin, collapse, loadMore, retry, reload. Relationship row button: select. No unguarded second row activation handler exists.

Committed tests at `graph.test.mjs:1237` exercise Enter and Space on every seven non-selection entity controls in offered states, assert defaultPrevented=false, effect, and no row selection. Controls at :1258 check entity row, relationship row and canvas Enter, plus entity and relationship select buttons. All pass. The shim clicks only if keydown is not prevented; this proves the handler contract, not native browser activation itself.

Other keys audited: arrows use row entity/nearest target, with relationship rows ignored; e/p/c retain their explicitly undecided existing button behavior. Ctrl/Meta/Alt, form fields, outside-canvas/row targets and F9 exit early. Existing arrow regression passes. Space on a row has no shortcut; Enter on the row/node still selects. `docs/client-review-checklist.md:90` and `static/client/AGENTS.md:31` describe the corrected behavior. No reducer change was needed; C3 does not require a new reducer mutation.

## C4 — FIXED

`graph.mjs:750` counts non-root entity members plus relationship members across applied pages. The empty predicate (:756) needs no cursor and no client cut. The first-page/no-items-more predicate (:757) needs one applied page, no non-root items and a cursor. Neither mistakes a one-neighbor root-free membership for an empty branch. Counting is also correct when a fixture includes a root. The seed condition is unchanged.

All branch-facing status text paths were audited, including title, loading, failed with retry/reload recovery, restart, root-unavailable, unreadable/unknown page, ok/empty page status, more/bounds, empty and noItemsMore. EN keys at `catalogs.mjs:2014` and :2109 and KO equivalents at :4403 and :4498 have matching meanings. Failed and unreadable paths retain items and show failure; policy paths select policy notices and suppress empty notices; F9 suppresses the targets panel; loading is independent of the already applied item count. On a later empty page, the page status refers to that page, while branch emptiness considers all held pages.

Committed tests `graph.test.mjs:1290` onward prove one neighbor/no cursor, one neighbor/cursor, truly empty controls in both locales. E88, the serve membership and the requested fixtures now exclude the root; branchPages is an internal world description but serve removes the root from both nodes and outgoing membership (`graph-state-check.mjs:94`). Independent probes add EN/KO × one-neighbor/empty × ten continuation outcomes (ok, empty, both policy statuses, stored-unreadable, error, lost, withheld, unreadable membership, empty page with cursor). The 40 mounted cases pass, including suppression of first-page noItemsMore after page two and preservation of prior nonempty branch membership.

P37/E88 remain the binding notice rows; their stated expectations are met. The module instructions explicitly document non-root counting and real route fixture shape. No catalog text or server change was needed.

## Committed checker judgment

PASS for the stated finite reducer model and default budget, with the limits below. Each rule has a positive predicate; R13 deliberately lives in checkState/offerRule rather than the empty ORACLES.R13 entry.

| Rule | Positive check | Mutation exercised |
|---|---|---|
| R1 | independent visible membership/value precedence and shared references | omit open root membership |
| R2 | selection changes only by allowed events; no-search popstate clears | language clears selection |
| R3 | exact geometry keys, pin preservation, pinned drag/cancel rule | relayout moves pins |
| R4 | layout/camera changes no evidence facts and emits no reads | resetCamera increments generation |
| R5 | target generation increments and cursor/generation of more/retry | filters omit generation increment |
| R6 | required aborts, stale state/additions and late removal exception | omit required replay abort |
| R7 | reads only from permitted events or replay continuation | response auto-loads next page |
| R8 | failure preserves membership and sets F4 | failure clears pages |
| R9 | immediate policy removal, hidden values, barriers and F9/F11 | omit removal; extra root/barrier mutations |
| R10 | target reads, pending replay liveness, held set/frontier, F4/F9 completion, root recovery, lease effects | keep F9; extra C1/C2 mutations |
| R11 | language keeps all state and emits no effect | language changes layout |
| R12 | held counts and no spurious cut in small world | falsely set bound |
| R13 | independent offerRule against every candidate and unoffered/missing-target no-ops | permit a pending target's control |
| R14 | successful Reload replaces with one first page | Reload appends |
| R15 | filters keep seed, clear branch pages and keep roots | filters retain old branch pages |

`graph-state-mutations.mjs` has exactly R1–R15 entries; its test verifies each source anchor occurs exactly once, runs a separately imported mutated reducer, and requires the named broken rule. The independent explicit mutation test passed all fifteen (one Node subtest, 2.46 seconds). The C1 lease-effect and C2 hidden/removed mutations also passed in the focused run (39.0 seconds together). Thus a nominal positive-oracle registry alone is not being accepted as proof.

Exemptions/bounds are explicit in code and match decided rules: R6 allows only late restart removals; R7 allows replay continuation; R5 permits first-load seed recovery to start replay; R10 retains new ordinary filter targets and exempts F3/barred roots from its recovery demand; R3 allows deliberate pin drag/reset changes. Superseded no-cursor reads are checked for answer/loss once then removed from the model (R6/GF11); cursor reads keep late policy paths. These do not exempt the C1/C2 defects from checks.

Default profile: depth 10, max 2,000,000 states. Deep: depth 14, max 20,000,000; deep was not run. Budgets cap expansions at three, more at two, and most user/world groups at one. Only selected groups double in deep. Subsumption compares usage componentwise; canonical state renumbers tokens and uses relative generations, omitting camera/layout/coordinates while transition checks cover pin/layout isolation. It preserves root values, membership, replay state and policy barriers. Result is **not frontier exhaustion** and is not an unbounded proof.

Standalone default result: 464,931 states; 2,729,059 transitions; depth 10; exhausted=false; 195.1 seconds; peak heap sample 1,327,960,240 bytes; no violation. This meets 300 seconds and the state bound. The selected test-name pattern also matched AC15 (C1 is a substring of AC15), so its default run overlapped the standalone run; it passed in 198.4 seconds. The extra direct mutation run overlapped briefly. No further default run was made. These timings include concurrent checker work.

Omitted layers: model initializes after a fixed successful GR1 and covers only the finite A/B/m world, one filter, one withdrawal of n/m, one F9 reason, limited select/geometry targets and lost responses. It does not simulate clocks, shorten timer/cap behavior, metadata variation, transport parsing, GC1/GR1 races, real DB policy/cursor producers, arbitrary damaged fields, reaching 24/8/2000 bounds, list paging, DOM buttons/native focus, pointer geometry/rendering, catalogs or browser security. R10 checks frontier count but does not independently derive every metadata minimum; R12 cannot prove the cut order in this small world. R13 does check ignored listPage/newSearch offers, but steps do not explore these accepted transitions. dragCancel has no reachable open drag in this model because generated drag ends immediately. Separate committed unit/mounted/boundary tests and the review probes supply relevant C1–C4 evidence; no claim of model coverage for these omitted layers is made. The S25 real-browser limitation and synthetic relationship-cap known issue remain decided, not new findings.

## Exact commands and results

All run from activation cwd. Artifacts below are under the dispatch directory; `TMPDIR` was set there so mutation copies stayed outside the worktree.

```sh
TMPDIR=/Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/tmp node --test --test-name-pattern 'C1|C2|C3|C4|shorten' tests/client/graph.test.mjs tests/client/graph-state.test.mjs tests/client/freshness.test.mjs
# verify-node.log: tests 47; pass 47; fail 0; duration_ms 240774.336875
node tests/client/graph-state-check.mjs
# verify-checker.log: 464931 states; 2729059 transitions; depth 10; exhausted false; seconds 195.1; violations {}
TMPDIR=/Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/tmp node --test --test-name-pattern '^AC15 one mutation for each rule' tests/client/graph-state.test.mjs
# verify-mutations.log: tests 1; pass 1; fail 0; duration_ms 2460.7955
node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/verify-probes.mjs
```

Literal independent probe output (`verify-probes.log`):

```text
C1: 11 mounted ordinary-read deadline paths PASS
C2: 4 reasons × 8 detached-root outcomes, plus all open A/B roots PASS
C4: EN/KO × one/empty × 10 continuation status/notice paths PASS
Independent probe cases PASS: 87
```

The staged full-suite log records 7,026 pytest passes. The staged recorder is valid but exit 1 and node/python stages not_run (approval guard stop); it is not fresh test evidence at the pinned head. This verification uses its own focused Node receipts and does not claim a new full-suite result.

Non-candidate note for the lead: current tracked contract E62 (:274), like the staged copy, still says the pending read is aborted, while binding GF11/R6 and committed E62 test say superseded ordinary reads are not aborted. This is a stale decided-rule expected cell outside the C1–C4 correction and outside the product range (.scratch excluded), not a behavior question or a correction failure. It was not included as a product candidate here.
