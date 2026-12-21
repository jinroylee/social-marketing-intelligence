# S18 R1 L1 findings

Reviewed at pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`. Reproduction script: `OUT/probe-L1.mjs`, where OUT is this file's directory. All commands below run from the source tree and use the real production modules with the repository's Node harness. No database command or provider call was run.

## S18-R1-L1-1 — Removing/replacing a target during replay strands F10

- Class: spec-intent, test-gap (C6.13).
- Severity: MAJOR.
- Locations: `src/smi_review/static/client/graph-state.mjs:522` (collapse), `:570` (filters), `:448` (finishReplay), `:587` (subsequent trigger ignored).
- Input: **real**. Collapse and Apply traversal filters remain offered during a focus/timer replay (AC15 explicitly preserves these controls). A slow branch answer is a normal network ordering.
- Expected: AC5 F10/R10 and S18-G15 require the replay to finish after its targets have finished; AC7 requires subsequent focus/timer revalidation through shared freshness. R13/AC15 allow Collapse and Filters while revalidating.
- Actual: both handlers abort an in-flight replay request and delete/replace its target, but leave its `replay.targets[oldKey].done` false. After every remaining request answers there are zero pending reads, yet F10 remains. Future freshness triggers start no read, and Expand/Load more/Retry/Reload remain suppressed. The screen can recover only through an unrelated lifecycle change such as eventual lease expiry; it does not finish this successful read cycle.
- Every confirmed instance: (1) collapse the branch whose replay answer is pending; (2) change filters while an open branch replay is pending, replacing its key. The same filter values also abort and replace that pending target without completing its replay entry.
- Test gap: the R10 oracle in `tests/client/graph-state-check.mjs` checks completion effects only if `before.replay !== null && after.replay === null`; it has no oracle for a replay with no pending/in-flight read and an unfinished orphan entry. Thus the all-green checker does not establish this F10 end rule.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs replay
```

Literal output:

```text
collapse offered= true
{"action":"collapse","inflight":0,"pending":0,"replay":true,"unfinished":1,"result":null}
next trigger read count= 0
filters offered= true
{"action":"filters","inflight":0,"pending":0,"replay":true,"unfinished":1,"result":null}
next trigger read count= 0
screen collapse offered= true branch replay pending= true
{"pending":0,"replay":true,"nextFocusReads":0,"expandAvailable":false}
```

The last two lines exercise `mountGraph`, real API transport, shared freshness, and the offered list-row Collapse button. The earlier lines exercise both reducer handlers independently.

## S18-R1-L1-2 — An outstanding sibling branch page restores policy-removed entities

- Class: spec-intent, test-gap (C6.12/C6.13).
- Severity: MAJOR.
- Locations: `src/smi_review/static/client/graph-state.mjs:542` (per-target response match), `:375`–`:381` (page admission), `:257` (removal has no protection against outstanding sibling values).
- Input: **real**. Open A, start B, hold B's response that was computed before revocation, withdraw shared support, then Load more A. This is the documented overlapping-branch and out-of-order-response user path; the probe uses `serve`'s own withdrawal and cursor `restart_required` behavior, with no invented policy response.
- Expected: spec §Failure and recovery: “Policy response removes forbidden values immediately. Out-of-order, cancelled and expired-cursor results cannot repopulate them.” AC5 R9 requires immediate global removal; E69 requires a later older page containing n to be ignored. G9's separate generation counters must also hold.
- Actual: A's cursor response removes n and m, but the pre-withdrawal B response still matches B's pending token/generation, so it merges n/m and their relationships back into `visible(state)`. Policy increments only A's generation; B has no record that its values have since been forbidden. The canvas, list and inspector all read this restored visible map.
- Every confirmed instance: shared node n and shared branch-root candidate m both return from the older sibling first page. The admission path is shared by normal first/Load more/retry/reload responses; the demonstrated failure requires only a sibling first page, not a fabricated replay or malformed state.
- New evidence relative to the decided stale-page cases: existing E69/E107 tests supersede the *same* target (or explicitly change filters), so token/generation matching rejects its old page. This probe leaves the sibling read current while a real cursor policy response removes its shared entities. None of GF1–GF15 decides that this restoration is allowed.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs withdrawal
```

Literal output:

```text
n after real-world restart= false
n after old B first page= true
m after old B first page= true
```

## S18-R1-L1-3 — Every arrow key is disabled on list rows

- Class: spec-intent (C6.11/C6.13).
- Severity: MAJOR.
- Location: `src/smi_review/static/client/graph.mjs:1004`.
- Input: **real**. Keyboard focus on either of the two initial entity list rows, then ArrowDown toward the other row.
- Expected: AC10 and S18-G35 say keys act with focus on the canvas **or a list row**, and an arrow picks the nearest entity within 45 degrees (tie by lower ID). Equivalent list-only keyboard use is part of the objective and AC16 checklist.
- Actual: the arrow handler unconditionally returns for any list row before computing `arrowTarget`; focus stays on the original row even when a qualifying entity exists. Enter/e/c/p have list behavior, so this is specific to arrow navigation rather than a wholly unsupported row keyboard model.
- Every instance: ArrowUp, ArrowDown, ArrowLeft and ArrowRight all hit this same unconditional row return. Entity rows are affected; relationship rows properly need no entity arrow target under G35.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs keyboard
```

Literal output:

```text
{"start":"663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","actual":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324"}
```

## S18-R1-L1-4 — Unknown graph URL keys can take the inspector away from the graph selection

- Class: spec-intent, behaviour-change (C3.5/C6.1).
- Severity: MINOR (uncommon URL composition).
- Locations: `src/smi_review/static/client/entry.mjs:37` (workspace and graph mounted together), `src/smi_review/static/client/workspace.mjs:696` (registered renderer refused while a workspace URL selection owns the inspector).
- Input: **real** public user URL: `/knowledge/graph?search=<valid>&select=e:<visible ID>&candidate=<UUID>` (and the three sibling key spellings below). No internal state injection is needed.
- Expected: AC2 / S18-G23 require the graph screen to ignore **each other key alone** and keep valid search/select; AC8 requires its selected visible graph entity in the shared inspector. Only search/select/locale are graph screen URL keys. The existing `readSelection` interface must stay unchanged; that does not waive graph URL isolation.
- Actual: the graph reducer retains the correct selected entity, but the separately mounted workspace consumes the otherwise-unknown key, issues an unrelated read, and refuses `inspect('graph_entity', ...)`. The inspector shows another selection kind/error rather than the graph selection. `readGraphUrl` alone is correct, so its unit tests do not cover the mounted result.
- Every confirmed instance: `candidate`, `lineage`, `scope`, `turn`. Each overrides the graph inspector and triggers its owner read. A malformed value of each also occupies the inspector as `invalid` and prevents graph rendering; the valid-key cases below suffice without relying on malformed input.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs url
```

Literal output:

```text
{"key":"candidate","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"candidate","extraRead":"GET /evidence/candidates/11111111-2222-4333-8444-555555555555"}
{"key":"lineage","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"task_lineage","extraRead":"GET /tasks/11111111-2222-4333-8444-555555555555/lineage?synthetic=false"}
{"key":"scope","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"scope_review","extraRead":"GET /proposals/11111111-2222-4333-8444-555555555555/evidence"}
{"key":"turn","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"conversation_turn","extraRead":"GET /conversation-turns/11111111-2222-4333-8444-555555555555"}
```

## Coverage and limitations

Read the spec objective/acceptance, approved AC1–AC18, E01–E138 and P01–P72, binding Q/G/GF decisions, contract gaps, decided list, neutral handoff, check record, applicable root/client/graph/review instructions and harness failure rules. Inspected the full-range file/change inventory, owner save/header and search delegation, GC1/GR1 and page registration, legacy route retirement, new reducer/layout/display/screen code, workspace registration and entry integration, changed existing graph test assertions, the model/checker oracles and representative parity/display/screen/state tests, plus ADR 0025 and relevant documentation changes. Findings focus on missing required behavior and valid input sequences beyond the test oracles.

Executed the four retained Node probes above (including the production screen/transport/freshness path), plus exploratory direct variants of the same cases. The supplied full-suite log ends `7007 passed in 7123.07s (1:58:43)`; the supplied check record is the decided expected guard-only failure and was not re-reported. HEAD was verified as pinned; `git status --short` remained empty. No source writes, database tests, full suite, complete expensive checker rerun, browser automation or human browser run. Therefore server/SQL correctness and visual browser behavior here are inspection/check-record coverage, not new independent execution evidence. No claim of exhaustive event-order or every edge-row execution.
