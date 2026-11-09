# S07 round 3 validation

## Verdict

**ACCEPTED FINDINGS: S07-R3-F1, V1**

Counts, including the additional Validator finding: **1 ACCEPT / 1 PARTIALLY ACCEPT / 0 REJECT**. The sole Reviewer finding is PARTIALLY ACCEPTED: its defect and MAJOR severity are justified, but its suggested boundary correction needs narrowing to preserve working CJK aliases. V1 is an additional accepted MINOR defect in the same function. Both can be corrected together in one small compiler change.

Reviewed `9677c42..a85c552` and surrounding code, tests, specification and neutral handoff. The focused suite independently passed **204 tests in 125.17 seconds**. Independent probes demonstrated both defects through real PostgreSQL/public query operations. This report does not claim that the defects have been fixed. No unresolved product decision is needed to specify these corrections.

## Per-finding judgments

### S07-R3-F1 — PARTIALLY ACCEPT — MAJOR

**Requirement:** S07-A01 mixed-script catalog targeting and S07-A06 human-brief exclusion masking. The binding constraints require recognized aliases to become typed interests and resolved excluded aliases to be masked before collecting positive interests.

**Location/cause:** `src/smi_knowledge/queries/scope.py:120-135`, especially line 123, called for excluded aliases at line 190 and positive aliases at line 209. ASCII alphanumeric alias edges use Unicode `\w` guards. Kana/Hangul are word characters, so a Latin/digit alias adjoining them fails detection although `terms.runs()` splits at precisely that script boundary.

**Independent evidence:** A catalog with brand ID `aster`, name `Aster`, aliases `アスター` and `123`, produced:

| Human question | Actual typed targets | Actual logical terms |
| --- | --- | --- |
| `Asterの新作` | none | `aster`, `の新作` |
| `Asterが人気` | none | `aster`, `が人気` |
| `Aster는` | none | `aster` |
| `쿠션Aster` | none | `aster`, `쿠션` |
| `123の新作` | none | `123`, `の新作` |
| `쿠션123` | none | `123`, `쿠션` |

For a brief in the exact catalog, an excluded `brand_mention` value `rival` resolves to the brand alias `RivalCo`. With objective `launch` and original input `RivalCoを除くskincare`, compilation nevertheless produces `launch`, **`rivalco`**, `skincare`, `を除く`. The spaced control masks `RivalCo` correctly.

The database probe registered the catalog through `KnowledgeStore.register_catalog(catalog, HUMAN)`, published `アスター 限定` with prepared catalog claims, then published three unrelated newer posts through `RetrievalFixture`. Public `KnowledgeQueries.search(derive_scope(...))` returned the old observation for `Aster 人気` and **zero members** for `Asterが人気`. The failed assertion was the expected-old-observation assertion, after the spaced control passed; it was not a fixture/setup failure.

**Expected/user impact:** Both attached and spaced alias questions should retain the typed `aster` interest, allowing the same selected published Kana-alias claim to qualify. Missing the target silently loses this support. In briefs, the excluded alias incorrectly contributes a positive literal interest and can change retrieval priority. Campaign admission and source permissions are not bypassed.

**Why PARTIAL rather than unqualified ACCEPT:** Applying the literal branch's complete same-script adjacency rule to every alias, or requiring every alias to occupy complete `runs()` entries, would also reject existing multi-character CJK aliases embedded in ordinary CJK prose. Independently, `_spans('アスターの新作', 'アスター')` is `[(0, 4)]`, while the proposed wholesale literal guard (`literal=True`) returns `[]`. Current compilation correctly targets the brand for this CJK-alias control. Preserve that behavior; change boundary checks on non-CJK alphanumeric edges only. The defect itself is fully accepted.

**Modified correction/size:** See the shared instructions below. Small; production logic stays in the single `smi_knowledge.queries.scope` module, with regression tests and its existing contract documentation updated. No schema/index migration or change to campaign assessment is required.

### V1 — ACCEPT — MINOR — non-ASCII Latin alias edges invent fragment interests

**Requirement:** S07-A01 normalization/alias coverage and S07-A06 exclusion derivation. The handoff explicitly requires alias removal never to leave a fragment of another word as a new term, and exclusion masking to preserve independent positive text.

**Location/cause:** The same `_spans()` pattern at `scope.py:123` installs a boundary only when an alias edge is ASCII. An accented Latin edge is non-CJK but receives no guard.

**Independent evidence:** A valid catalog contains brand ID `cafe-brand`, name `Café`, no additional aliases. `derive_scope(question='caféine', catalog_contexts=...)` incorrectly produces typed target `('accented', 'brand', 'cafe-brand')` and logical term **`ine`**. Expected: no typed target and the unchanged logical run `caféine`. A brief with objective `caféine skincare` and excluded `brand_mention` value `cafe-brand` produces **`ine`, `skincare`**, rather than preserving `caféine`, `skincare`.

The second database probe published the unrelated caption `ine`, without catalog claims. The automatically compiled question `caféine` returns zero members with no catalog context, but **one unrelated member** when the `Café` catalog context is present. This proves that the invented fragment can enter actual query results, not just the serialized scope.

**User impact/severity:** A catalog can turn an unrelated longer word into a false brand interest and unrelated positive fragment, or corrupt an independent brief interest during exclusion masking. MINOR is proportionate: it is a narrower accented-alias case, with no authority/admission bypass, and shares the small correction needed for F1. This is a concrete binding-contract failure, not a request for morphology or better semantic matching.

**Correction/size:** Apply the non-CJK edge guard to Unicode letters/numbers, including accented Latin, instead of checking `isascii()`. Preserve the multi-character CJK alias behavior and literal-exclusion branch. Same module and same small change as F1; add the tests described below.

### Spot checks of the Reviewer's clean verdicts

| Acceptance area | Validator judgment and independent basis |
| --- | --- |
| A01 apart from alias-boundary defects | Justified by proportionate checks. The rerun includes Unicode/gram, exact-selected-field, current-successor, ambiguity, generated-limit and catalog-pin tests. Candidate inspection verifies only nominated assertion/metric IDs and passes the automatic matching profile before logical hits. The benchmark code publicly constructs the required fixture and exercises the installed question path; the stored round-3 artifact independently passes consistency checks. Its installed question has `logical_terms == ['oldlatinrare']`. The clean alias-fragment facet needs the V1 qualification above. |
| A02 | Justified. Rerun account-cap/overflow, current-comparison, metric/incomplete eligibility and publication-window tests passed. Inspection of `_accounts()` confirms distinct accounts before up to three bundles/account and the member/account caps; hard publication predicates precede admission. The audited benchmark receipt includes the old account on the 1,000-post fixture with its prolific competitor. Retrieval order remains separate from fitness. |
| A03 | Justified. Rerun ordinary/inherited purge, restoration/remap/rebuild, lifecycle race, historical-membership and materialization-lock tests passed. `purge()` permanently sets `retrieval_purged` and clears all derivations' term arrays; `rebuild()` cannot clear the tombstone. New eligibility explicitly requires process, retain and requested purpose, while process/display-only restrictions do not invoke retention purge. Materialization rechecks those permissions. |
| A04 | Justified within this validation's scope. Budget cases 1/2/3/7/5000, duplicate/rejected work, result remainders and overflow tests passed. `select_page()` subtracts metadata inspections before candidate inspection and persists progress. Scope bounds remain 1..10,000 work and 1..100 members; installed answer bounds are exercised. I audited the existing benchmark JSON against its runner: 10 categories, at least 5 warmups and 20 fresh samples/backend, zero errors, 2,000 inspections/sample, equivalent backend order, stored p95 values within the recorded two-second budget, and plans/environment/index/profile/cold/retry evidence present. I did not rerun the benchmark or independently certify current wall-clock latency. |
| A05 | Justified. The rerun includes exact page retries, foreign/tampered/context cursors, frozen backdated and late-commit publication frontiers, old profiles and legacy retries. The first page captures the sequence frontier under the workspace publication lock; cursor state has owner references and keyset positions rather than source values. Existing query/answer records reopen before new compilation. |
| A06 apart from alias-boundary defects | Justified by installed CLI/blank-form, assistant/comparison, graph-seed/profile, old-profile, exclusion/control and source-free candidate tests, plus caller and documentation inspection. Automatic derivation uses original human input; explicit controls and generated-profile separation are retained. ADR 0024, owner instructions and ERD document the mechanism, pins and operational limits. Its clean fragment/exclusion facet needs V1 as well as F1. |

The full shared check was not rerun: the task permits targeted validation, and the 204-test rerun plus independent reproductions suffice for these localized judgments. The Reviewer's residual observations are not elevated to findings; no additional reproduced specification violation was established there.

## Implementor instructions

One shared fix can address both findings:

1. In `src/smi_knowledge/queries/scope.py::_spans`, enumerate escaped alias matches, then enforce edge adjacency for **non-CJK Unicode alphanumeric alias edges**. Reject an edge when its immediate neighbor is also a non-CJK alphanumeric character; allow a CJK/non-CJK script transition. Apply this on each edge independently, including edges of mixed-script aliases. This permits `Asterの`, `쿠션Aster` and numeric equivalents while rejecting `Aster` inside `asterisk` and `Café` inside `caféine`.
2. Preserve the current multi-character CJK catalog-alias matching, the single-character CJK check and the distinct whole-span literal-exclusion rule. Do not apply the literal guard wholesale to all catalog aliases. Continue using the same detected original spans for positive alias masking and catalog-resolved exclusion masking, before collecting residual interests. Keep overlapping/ambiguous target handling unchanged.
3. Bump `COMPILER_VERSION` for new derivations (the current version is `human-literal-scope-v3`) and update the corresponding compiler contract text in `src/smi_knowledge/queries/AGENTS.md`, `docs/knowledge.md` and ADR 0024 where it describes current compilation. Preserve old saved scopes, digests, manifests and exact retries. This change does not require an index/ranking/profile version bump, migration or rebuild because it changes scope derivation only.
4. Add ordinary regression tests, without expected-failure markers, alongside `tests/test_s07_r1_fixes.py` / `tests/test_s07_r2_fixes.py`. Cover the six attached forms in the F1 table; each must target `aster` and leave no `aster`/`123` residue. Cover attached `RivalCoを除く` exclusion while retaining `skincare`. Keep spaced aliases, `Aster asterisk`, ambiguity, overlapping exclusions, one-character CJK negatives and `アスターの新作` positives passing.
5. Add accented-edge cases: `Café` must not target or fragment `caféine`; catalog-resolved exclusion of `cafe-brand` must leave the independent word `caféine` intact. Include an alias with a non-ASCII initial edge and test both adjacency directions. Prove public retrieval: attached `Asterが人気` returns the same old selected Kana-alias support as `Aster 人気`, and `caféine` cannot retrieve a publication containing only the invented fragment `ine` merely because a `Café` catalog was registered. Recheck old-profile query/answer/cursor retries after the version change.
6. Run the focused suite sequentially, then the repository-required `uv run --locked python tools/check.py` after the actual implementation. Retain genuine failures. The human decides whether to authorize this last-round correction; this validation changes no product files.

**Estimated scope:** small, one production compiler module; tests and existing compiler-contract documents accompany it. The two findings do not require separate architectural work.

## Commands run

- `orca skills get orchestration`; orchestration inbox checks and periodic heartbeats using the dispatched terminal/task/dispatch IDs. No external messages or provider calls.
- `git status --short --untracked-files=no`, `git diff --stat 9677c42..a85c552 -- . ':!.scratch'`, and scoped `git diff 9677c42..a85c552 -- <tracked product paths>`; explicit-path reads / `git grep` across the specification, handoff, review, compiler, index lifecycle/candidate port, selection, publication/query persistence, callers, tests and ADR/docs. Forbidden orchestration/implementor/answer/issue/dispatch/interrupted paths and secret files were not opened.
- Initial isolated probe command was blocked by uv-cache sandbox access; reran with required escalation. Initial probe run: `PYTHONPATH=tests:src uv run --locked pytest -q -s -rx -p conftest --import-mode=importlib -p no:cacheprovider /tmp/s07_r3_validator_probe.py` returned 1 passed / 8 xfailed. Its first database probe had a setup error (missing `actor` in `register_catalog`); I did not count that xfail as evidence. A `--runxfail --tb=short` rerun exposed that error, which was corrected only in `/tmp`.
- Corrected single database probe: `PYTHONPATH=tests:src uv run --locked pytest -q -s --runxfail --tb=short -p conftest --import-mode=importlib -p no:cacheprovider /tmp/s07_r3_validator_probe.py::test_attached_question_expected_old_support` → exit 1 at the expected result assertion, with spaced count 1 / attached count 0.
- **Focused acceptance rerun:** `uv run --locked pytest -q -p no:cacheprovider tests/test_s07_r2_fixes.py tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_graph.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=3 --tb=short` → **exit 0; 204 passed in 125.17 s**.
- Pure `.venv/bin/python` probes confirmed the accented `Café` fragment and compared `_spans(..., literal=False/True)` for `アスターの新作`. A separate read-only JSON audit of `.scratch/pilot-roadmap/reviews/S07-r3-benchmark.json` asserted fixture size, sample/warmup counts, errors/work, backend order equality, recorded budget and installed caller/evidence sections; all assertions passed. This inspected recorded evidence, not a new performance run.
- **Final independent reproduction:** `PYTHONPATH=tests:src uv run --locked pytest -q -s --runxfail --tb=line -p conftest --import-mode=importlib -p no:cacheprovider /tmp/s07_r3_validator_probe.py` → **exit 1; 11 failed / 2 passed in 0.88 s**. The 11 intentional expected-behavior failures are six F1 attached-alias cases, F1 exclusion, F1 real-query recall, V1 fragment, V1 exclusion and V1 real-query false positive. All reached their behavior assertions. Controls for existing spaced/CJK aliases and the proposed wholesale-guard regression passed. Database suites were run one at a time against disposable schemas; no live provider secrets were set.
- Final product-state verification: `git diff --exit-code a85c552..HEAD -- . ':!.scratch'` and `git diff --exit-code HEAD -- . ':!.scratch'` are empty; tracked product files are clean. The only repository artifact written by this Validator is this report. Probe source remains outside the repository under `/tmp`.
