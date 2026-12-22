# S18 round 2 — L1 spec intent

Source: `ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781`; product range `6ae04fc7d86b72dc17950848e80fb9cbfa996219..e389df915a6ad9700a0b693a21e5d03e8bdb425c`.

## S18-R2-L1-1 — Ordinary page reads bypass their governed display deadlines

- Class: `spec-intent`, `composition-order`; severity: **MAJOR**.
- Location: `src/smi_review/static/client/graph.mjs:477`, `:488`, `:506`, `:524`; `src/smi_review/static/client/graph-state.mjs:369`, `:399`.
- Expected: S18 AC7 uses the shared freshness utility; AC5 R9 and E63/E116 clear governed values on a withheld envelope. The shared contract (`implementation-roadmap/architecture-target.md:94`) says each response's deadline covers every known dependency expiry and known expiry clears dependent values immediately. `docs/local-review.md` D4 says clients fire at the earlier actual deadline, and expired metadata clears dependent rendered values.
- Actual: only a replay result reaches the freshness controller. Ordinary PR responses go directly from `read.done` to the reducer and DOM. Their `display_valid_until`, checked time and frontier never update or constrain the active lease. An Expand result with a shorter dependency deadline remains visible after that deadline. A subsequent ordinary `content_state: withheld` answer only sets target F4 and retains the expired node and selected inspector label; it never starts F9.
- Real input: a documented Expand/Load more user path. The reproduction uses the committed mounted-screen harness with the real transport, shared freshness utility, inspector and reducer. The short deadline represents a real owner output: `smi_knowledge/graph/pages.py:568` collects expiries only for support actually displayed in that page, and `graph_routes.py:105` passes them to `compose_governed`. A newly reached branch can therefore introduce an earlier support expiry than the seed. This does not require a malformed or unsupported envelope.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L1-page-lease.mjs
```

Literal output:

```text
before branch deadline {"shown":true,"withheld":null,"reads":2}
after branch deadline {"now":"2026-10-01T00:00:08.000Z","shown":true,"withheld":null,"reads":2}
after ordinary withheld {"shown":true,"withheld":null,"labelInInspector":true,"reads":3}
```

- All instances: the common ordinary `applyPage` path covers branch first pages from Expand or Filters, Load more, Retry and Reload, and seed Load more/Retry/Reload after F11. Successful pages all bypass their metadata; withheld pages all use the failure-only branch at line 369. Replay pages take the separate metadata aggregation path and are not this instance. The existing screen withheld tests exercise replay, which does reach freshness.
- Decided-list relationship: new evidence; this is neither the accepted barred-ID failure nor the accepted Back/close inspector-clear failure. No earlier decided claim says an ordinary PR may ignore its own deadline or withheld response.

## S18-R2-L1-2 — Successful recovery loses the root of a still-open detached branch

- Class: `spec-intent`, `composition-order`; severity: **MAJOR**.
- Location: `src/smi_review/static/client/graph-state.mjs:662`, `:497`, `:501`; supporting owner behavior: `src/smi_knowledge/graph/pages.py:629` (`_walk` returns newly reached neighbors rather than the root).
- Expected: AC5 R1 / S18-G10 and E105 keep an open branch's root visible after its ancestor branch collapses. AC5 R9 correctly clears values during withholding; R10 and AC7 then recover the governed view after a successful revalidation. Keeping the branch open must not strand its still-permitted root after the lease recovers.
- Actual: expand A, expand its hop-2 entity m, collapse A, withhold, then successfully revalidate. `withhold` clears m's sole governed value (`rootValue`). Recovery restores a null root value only if some replayed page contains m's entity value. The remaining m branch returns q and the m–q relationship, not m's value. Seed has no m. F9 ends with `replayResult.ok === true`, but m remains absent, its relationship cannot draw, and its still-open branch has an unavailable root. Further replay of the same remaining targets cannot restore m.
- Real input: precisely the documented E105 exploration followed by the documented AC7 withheld/recovery sequence. The committed model world is used; its branch-root omission matches `_walk` in the real owner. No state injection or damaged stored data is needed.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L1-recovery.mjs
```

Literal output:

```text
before {"m":true,"q":true,"branches":1}
withheld withheld
recovered {"withheld":null,"m":false,"q":true,"branches":1,"rootValue":null,"replay":true}
```

- All instances: every open branch whose root is retained solely by its `rootValue`, after the membership that originally supplied that value has gone (ancestor collapse or replacement), goes through the same unconditional root clearing and conditional recovery. The same code handles all F9 reasons (`withheld`, `expired`, `invalid_metadata`, `unavailable`). Roots still present in a replayed seed or sibling page recover and are the near-miss class.
- Decided-list relationship: new event-pair evidence, distinct from accepted C1 (replay entries never finish) and C2 (removed IDs return). Here replay completes successfully and a permitted root fails to return.

## S18-R2-L1-3 — Enter on list action buttons selects the entity and cancels the button action

- Class: `spec-intent`, `test-gap`; severity: **MAJOR**.
- Location: `src/smi_review/static/client/graph.mjs:1007`, `:1020`, `:1033`; affected button producers `:822` and `:828`.
- Expected: AC10/S18-G35 confines graph navigation keys to focus on the canvas or list row; AC10/S18-G34 and AC16 require keyboard/list traversal, pin, collapse, Load more and retry controls. A focused labelled HTML action button must retain its Enter activation.
- Actual: the key handler walks from every focused button to its ancestor row, treating that button as row focus. Enter dispatches `select` and calls `preventDefault`, canceling native button activation. Thus Enter on Expand, Pin, Unpin, Collapse, Load more, Retry and Reload performs none of the advertised action; it selects the row entity instead. This also changes selection unexpectedly when using an action button.
- Real input: Tab to an offered list action button and press Enter. The probe dispatches a cancelable keydown through the real mounted handler and runs native Enter's click only when keydown has not been canceled. The literal `defaultPrevented:true` proves the native activation is suppressed; no browser-specific timing or synthetic state is needed. Actual browser execution was not performed.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L1-row-enter.mjs
```

Literal output:

```text
{"control":"expand","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":false,"pinnedAfter":false,"pageReads":1,"selected":true}
{"control":"pin","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":false,"pinnedAfter":false,"pageReads":1,"selected":true}
{"control":"unpin","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":true,"pinnedAfter":true,"pageReads":1,"selected":true}
{"control":"collapse","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":2,"selected":true}
{"control":"loadMore","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":2,"selected":true}
{"control":"retry","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":3,"selected":true}
{"control":"reload","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":3,"selected":true}
```

- All instances: the seven entity-row action button kinds above share this handler; all seven were independently exercised. Entity Select and relationship Select are intercepted too, but their action happens to match the row selection and is not an additional failure. Inspector and target-panel action buttons have no row ancestor and avoid the defect. Space activation remains possible, which limits the impact but does not make Enter perform the promised action.
- Decided-list relationship: accepted C3 addressed arrows with actual entity-row focus. This new evidence is Enter with focus on a nested action button, across every list action kind, and does not re-report the fixed arrow reproduction.

## Coverage and limits

- Read the S18 objective, criteria, contract rules/control table and edge/parity rows; examined the main reducer, offers, replay/barrier/admission paths, screen DOM/event/transport/freshness integration, layout arithmetic, graph display schema/shared display engine, GC1/GR1 adapters and owner additions. Consulted the staged neutral summaries, accepted/decided points and check record/full-suite result. Did not read private reports, votes or other hunters' files.
- The three standalone probes above ran successfully, with artifacts only in OUT. An initial stdin-based probe failed before exercising product behavior because the committed checker helper calls `pathToFileURL(process.argv[1])` and stdin mode supplies no argv[1]; moving the probe to OUT resolved it.
- No DB command, live provider call, full-suite rerun or real browser run. Database decoding and route behavior were inspected against staged test evidence, not independently re-executed. The exhaustive checker was read rather than rerun. This is not an independent claim that every AC/contract row or all model event pairs pass.
- No source file was modified.
