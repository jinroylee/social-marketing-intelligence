# S19 round 1 — blind Claude votes

Review head 357833f91512955861d348f7aefbb26875a8d2d8. Two fresh voters per candidate; they did not see each other's votes or the hunt files. Full per-voter files: `voting/vote-C<n>-claude-<k>.md`; probes under `voting/probes-C<n>-claude-<k>/`.
Environment: `uv` is not on PATH, so no voter could run a database test; reproductions are function-level probes or code/text reading, as stated per vote.

## C1 — `receipt_projection` raises `OverflowError` on huge-int `elapsed_seconds` / out-of-range `retrieved_at`

- claude-1: REAL, MINOR, own_repro=true. Probe `voting/probes-C1-claude-1/p.py` at 357833f: `elapsed_seconds=10**400` (and negative) raises `OverflowError: int too large to convert to float` (`sample.py:40`); `retrieved_at` `9999-12-31T23:59:59-05:00` and `0001-01-01T00:00:00+05:00` raise `OverflowError: date value out of range` (`route.py:29` catches only ValueError/AttributeError/TypeError; `sample.py:37` catches only EvidenceError); `live_page_sample` raises too; float `1e30` returns `None` correctly. `store.py:343` spreads the projection unguarded (read, not DB-run). Contract R16/R22/R79 say "no exception"; `sample.py:3-4` and `recent/AGENTS.md:13` say "never raise". Not pre-existing: baseline read did not parse these fields. MINOR because only legacy or hand-edited rows reach it.
- claude-2: REAL, MINOR, own_repro=true. Probe `voting/probes-C1-claude-2/p.py`: same three raises (huge int from 10**29 up, both date extremes). `acquisition` is a bare JSONB NOT NULL column (`recent/schema.sql:36`, no CHECK). R16 lists only float `1e30`, so the huge int falls outside that row's literal text but inside the never-raise invariant. A window holding such a value cannot be read at all; baseline read them fine.

## C2 — Unscoped v1-only sentences next to the live-page text (docs/monitoring.md, alerts/AGENTS.md)

- claude-1: NOT REAL, MINOR at most, own_repro=true (doc/code reading only). The cited sentences are the v1 baseline text and still hold for v1; AC/R32 requires v1 text unchanged. `docs/monitoring.md` documents each live-page divergence in a subsection just above the generic lists ("replaces only the complete-collection rule"; saturated detection gives `not_assessable` with no comparison; `succeeded`/`not_assessable`/`collection_saturated`, "never records `no_signal` for a saturated window"; the AC5 uncertainty text is quoted). `_evaluate_live_page` (`alerts/store.py:125-131`) returns `no_change` for a non-saturated non-crossing window, so lines 237/288 stay correct there. `alerts/AGENTS.md:15` and `semantic/AGENTS.md:17` state the same replacement. Remaining issue is readability, which REVIEW.md excludes.
- claude-2: REAL, MINOR, own_repro=true (text and code reading). Confirmed the six cited sentences. Lines 231 and 237 come after the live-page bullets in the same alerts section and are unscoped, so they contradict them (strongest instances); 269 and 288 come before the semantic live-page paragraph, which restates the exception at line 297 (weaker); `alerts/AGENTS.md:5` unscoped next to the later paragraph; instance 5 (synthetic wording) weak. Fits REVIEW.md MINOR "doc drift that misstates behaviour"; not an AC13 failure.

## C3 — Roadmap spec and plan still say live-page versions are "registered only when W02 is accepted"

- claude-1: PRODUCT DECISION, MINOR if kept, own_repro=true. `git grep -n "registered only when W02" 357833f -- implementation-roadmap` returns exactly the three cited lines, unchanged from b1f744d. Both live-page versions are in constructor allowlists (`alerts/store.py:16,167`, `semantic/method.py:12`); nothing in product composition selects them. Reading A: "registered" means enabled/selectable in the product, so the spec sentence (and spec:11 "enabled only under an accepted W02") still holds. Reading B: "registered" means present in the allowlist, so the approved contract deliberately supersedes the spec wording and the stale text is MINOR drift. AC13/constraint 2 do not list the spec or plan among files S19 updates; nothing settles which reading governs.
- claude-2: NOT REAL, MINOR at most, own_repro=true. Same three grep hits; text unchanged from base. Spec line 11 states the controlling rule ("enabled only under an accepted W02") and it is still true. The contract header ("implemented and selectable by trusted owner construction") sets the premise; AC13 limits doc edits to `docs/monitoring.md`, the three AGENTS.md files and decision 002 and "does not approve protected bytes". REVIEW.md's doc-drift class targets product docs, which are accurate. Not a product decision because the contract premise settles it.

## C4 — Contract rows name public paths that the new tests do not exercise (test gap)

- claude-1: NOT REAL, MINOR at most, own_repro=false (grep and code reading). REVIEW.md requires a difference between spec and code shown by a reproduction; the candidate itself says the code reads correct. Instance 1 confirmed (no test POSTs `/monitoring/semantic-assessments`; `git grep` empty) but `app.py:506-508` rejects extra fields. Instance 2: `test_s19_live_volume.py:482` accepts `{303,404,422}` but `:465` asserts the app owner is V1 and `:487` asserts `versions == {V1}`. Instances 3-4 accurate (volume quality packet, `AlertInvestigations`, promotion/context readers have no S19 test) but untested is not wrong. Instance 5 wrong: the two R62 tests together cover all five tables and all outputs.
- claude-2: REAL, MINOR, own_repro=true (own greps at 357833f). Instances 1-4 confirmed (R69 semantic POST untested; `:481-482` accepts a 303 and only the volume version set is checked afterwards; R33 consumers `AlertInvestigations`/volume quality packet untested; R41 covers only `read_window*` key sets). Instance 5 overstated. Contract R69 and constraint 1 ("implement and test") name these paths, so a named verification row without a test is a conformance gap; no wrong result found, hence MINOR. A reviewer could reasonably call it NOT REAL since REVIEW.md defines a finding as a behaviour difference.

## C5 — Acquisition constants duplicated in `sample.py` with no cross-check test

- claude-1: NOT REAL, MINOR at most, own_repro=true. Probe `voting/probes-C5-claude-1/p.py` printed `True True` for `route.ROUTE == sample.LIVE_ROUTE` and `route.MAX_SECONDS == sample.MAX_RETRIEVAL_SECONDS`. The claim "no cross-check" is wrong for route, version and the 20 boundary: `tests/test_s19_live_windows.py::test_r78_builder_elapsed_boundaries_come_from_the_real_route` saves through the real `XRecentRoute` at 0.0 and 20 and asserts the bound and `complete_sample`; other live-window tests build receipts through `tests/live_x_support.py`. No spec, contract or constraint requires a single source.
- claude-2: NOT REAL, own_repro=true (git grep and reading). Values agree today (`sample.py:14-16` vs `polling/route.py:19,23,153`); no requirement for a single source or cross-check; cleanup is "Not a finding" in REVIEW.md; `polling/route.py:17` already imports from `smi_monitoring.recent.route`, so the "dependency direction forbids an import" premise only covers `sample.py` importing polling. Boundary 20 is tested end to end at `test_s19_live_windows.py:166-171`.

## C6 — One changed sentence in `docs/costs.md` exceeds the documentation writing rule

- claude-1: REAL, MINOR, own_repro=true. Sentence split on ". ": counts 17, 12, 35, 9; the changed sentence is 35 words (23 at base b1f744d), with a parenthetical holding two code identifiers and a "; ... is not enabled" clause and several ideas. ASD-STE100 caps descriptive sentences at 25 words (per the user's memory note). Caveat: constraint 15/AC13 name only `docs/monitoring.md` and the decision file; `docs/costs.md` has other long sentences at base; the rule text is stated only in the contract. Stands on constraint 28 (a finding cites the sentence).
- claude-2: NOT REAL, MINOR at most, own_repro=true. Word count confirmed (35, longer than base). Constraint 15 names only `docs/monitoring.md`, the three AGENTS.md files and the decision file; `docs/costs.md` is outside its list and gives no length limit. `git grep -i "STE100|writing rule|ASD"` finds no definition of the rule in the repo; spec, contract and REVIEW.md have no sentence-length limit; long sentences exist elsewhere (`docs/development.md` lines 112, 255). The change to the sentence is required by AC13/R28. The 25-word limit comes from user memory, not the repo.

## Tally

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 | REAL / MINOR | REAL / MINOR |
| C2 | NOT REAL / MINOR | REAL / MINOR |
| C3 | PRODUCT DECISION / MINOR | NOT REAL / MINOR |
| C4 | NOT REAL / MINOR | REAL / MINOR |
| C5 | NOT REAL / MINOR | NOT REAL / MINOR |
| C6 | REAL / MINOR | NOT REAL / MINOR |

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":false}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
