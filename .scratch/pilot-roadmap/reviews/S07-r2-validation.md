# S07 round 2 validation

## Verdict

ACCEPTED FINDINGS: S07-R2-F2, S07-R2-F3, D1, D2

Counts: **3 ACCEPT / 1 PARTIALLY ACCEPT / 1 REJECT**. This is an independent judgment of the five supplied items, not a fresh full acceptance audit. Product files were not changed. Targeted PostgreSQL probes passed (4 tests), and the existing focused suite passed (66 tests); the full shared check and benchmark were not rerun.

## Per-finding judgments

### S07-R2-F1 — REJECT

The reported matches are reproducible, but the proposed narrowing is not established by the written requirements. At `9677c42`, `queries/store.py::_matches` already searched every selected observed assertion value recursively through `_contains_text`, plus native IDs and published claim values. Current `docs/knowledge.md:145` still explicitly describes individual observed assertion values. `terms.py::strings`, `lifecycle.py::rebuild` and `candidates.py::inspect` preserve that value domain for selected observed fields. A selected `author_account` dictionary, date or URL is an actual observed value; dictionary **keys**, missing placeholders and unselected fields are not being invented as text.

The handoff explicitly requires OR interests, equal literal weight for observed captions/handles/native IDs, and no semantic entailment. It does not say that those examples are an exclusive field allowlist, that URL/date values must be removed, or that an absent brand must override another qualifying literal hit. In the probe, `Zzzbrand` returned zero, while adding `tiktok`, `video`, `2026`, `10` or `https` returned the post containing that selected literal value. The baseline recursive matcher also matched every corresponding explicit literal. Republishing **only the caption** made `Which TikTok video mentions Zzzbrand in 2026?` return zero. This verifies selection-boundary enforcement rather than a leak from unselected data.

Thus the probe shows broad literal relevance and a usefulness limitation, not the claimed informative-nonmatch correctness failure under the specified OR rule. Do not introduce the suggested field allowlist, drop identity components, bump the index version or rebuild the index for this finding.

**Product decision if narrower relevance is desired:** retain the current selected-value domain; narrow automatic derived matching while preserving explicit text compatibility; or narrow both explicit and derived matching through a deliberate contract change. The written constraints do not select either narrowing. Adding platform names/years to stop words also cannot silently establish the desired semantics, particularly for genuine catalog aliases, handles and IDs.

### S07-R2-F2 — ACCEPT

The stale wording is present in `smi_review/query_views.py:41`, `answer_views.py:21`, `graph_views.py:126`, `smi_monitoring/context/store.py:53` and `docs/monitoring.md:122`. Current `QueryScope.scan_bound` defaults to 5,000 combined metadata/candidate inspections, not 100 recent publications. `AlertInvestigations.investigate` supplies `limit=20` without overriding that inspection budget. The query selection code counts both components and ranks inside an inspected committed-frontier window. The UI requirement explicitly requires accurate coverage text.

The fix is copy/documentation alignment. It does not require new form controls, automatic paging or a new monitoring retrieval method.

### S07-R2-F3 — ACCEPT

`queries/scope.py:145-148` performs unrestricted `prose.replace(excluded, ' ')` before alias matching. Independent calls produced:

| Human prose | Exclusion | Actual logical terms |
| --- | --- | --- |
| `skincare for women` | `men` | `skincare, wo` |
| `Find skincare creators` | `skin` | `care` |
| `smart skincare partnership for art lovers` | `art` | `lovers, nership, p, skincare, sm` |

These are invented fragments, contrary to the explicit no-fragment rule. Whole-run/span masking must preserve `women`, `skincare`, `smart` and `partnership` while removing a standalone excluded occurrence. This is the substring-masking part of draft F1; it is counted only here.

### D1 — ACCEPT

The reference catalog and pure compiler reproduce the failure without any provider: with `brand_id=tirtir`, prose `TIRTIR cushion creators, but not Hero Cushion`, and excluded `product_mention=aprilskin-hero-cushion`, the scope positively targets that excluded product and retains logical terms `but, not`. The catalog ID and its prose alias differ, so raw criterion-value removal cannot suppress the alias. `target_hit` precedes logical hits in `selection.py::_rank`; this can misprioritize accounts even though account-mode nonmatches remain eligible.

Exclusions must be resolved against the brief's pinned catalog and masked before positive alias extraction, including overlapping aliases wholly inside the excluded span. Negation/connective scaffolding in this example must not become positive interests. A finite versioned function-word update is sufficient; a general negated-clause parser or semantic expansion is not required. Substring corruption is covered by F3, not counted again.

### D2 — PARTIALLY ACCEPT

The automatic **seed** compiler result is discarded at `graph/store.py:295-297` when it finds no typed alias. The referenced query then records literal `text`, no logical terms, no compiler version and no catalog contexts. With an alias it instead records the compiled target/term OR scope and pins. Independent graph probes showed:

| Graph text | Pinned seed scope | Source members | Matching entities |
| --- | --- | --- | --- |
| `skincare` | explicit text; no compiler/context pins | 2 | 2 |
| `Aster skincare` | typed `aster` OR logical `skincare`; compiler/context pinned | 2 | 1 |
| `skincare routine` | explicit full phrase; no compiler/context pins | 0 | 0 |

This fallback defeats consistent shared scope derivation/pinning for graph seeds required by handoff A06 and `graph/AGENTS.md`. However, the draft overstates a change in the meaning of the **returned entity filter**: `KnowledgeGraph.read` still applies the entire literal `GraphScope.text` to projected identity/label/attributes/aliases. In the alias probe, `skincare only` was retained source support, not an extra matching entity. Broad seed support is not by itself a false visible entity match.

**Modified correction:** consistently retain `derive_scope`'s result for nonempty graph text when selecting support, with its pins, while preserving the existing final literal entity filter and hard graph controls. Empty direct graph browsing remains bounded. Do not redesign `GraphScope.text` into a natural-language question or replace final node filtering with OR terms. Such a graph UX change is a separate product decision: keep literal entity filtering, or introduce a distinct human-question input with an explicit new contract. S07 does not authorize silently choosing the latter.

## Implementor instructions

### 1. Fix brief exclusion handling together (F3 and D1)

Change `src/smi_knowledge/queries/scope.py::derive_scope`; reuse small pure span/boundary logic where appropriate rather than adding another retrieval stack.

1. Collect excluded literal values and excluded typed references from the **original human brief**, not a generated executable profile. Resolve `brand[_mention]`, `product[_mention]` and `topic[_mention]` references in the brief's exact pinned catalog, using IDs, names and aliases as applicable. Do not confuse equal IDs belonging to different kinds/catalogs or expand related brands/products automatically. Current public criteria support `include`/`exclude`; no new operator API is needed.
2. Find literal exclusion occurrences with complete normalized token/run boundaries (and existing CJK alias/run safeguards). Match multi-run values as spans without deleting substrings from larger runs. Never perform unrestricted `str.replace` on source prose.
3. For a resolved excluded target, mask the actual matched spans of its ID/name/aliases **before** collecting positive alias targets and residual logical terms. Mask the complete excluded alias span, so a shorter topic alias inside that span cannot leak back into positive interests. Independently occurring positive text outside those spans must survive. Excluded targets must not be reintroduced through the remaining prose or direct-reference accumulation. Preserve unrelated explicit brand/product interests, generated-output limits and ambiguity handling for nonexcluded targets.
4. Extend the small pinned function-word rule to cover the demonstrated negation/connective words (`but`, `not`, `exclude`, and directly related supported forms as appropriate). Registered aliases must still be recognized before residual function-word removal. Do not discard arbitrary clauses or build general semantic negation handling.
5. Bump the scope compiler version, and the function-word version if that set changes. Keep the ingestion/index value domain and index version unchanged. Preserve old pinned scopes and reopen exact raw-request retries before consulting current catalogs or recompiling; legacy context must remain unrecorded where it was unrecorded.
6. Update `docs/knowledge.md`, ADR 0024 and query-owner guidance to state the durable exclusion/span rule and compiler behavior. Change no campaign assessment/admission rules: lower-priority nonmatching accounts remain eligible in account mode.

Required regression evidence:

- The F3 examples retain `('skincare','women')`, `('skincare',)` and `('lovers','partnership','skincare','smart')`, respectively; none contains an invented fragment. Add an exact standalone exclusion positive control and punctuation/multi-run coverage.
- Use `examples/catalogs/beauty-v1.json` for the D1 brief above. Neither the excluded product nor `but`/`not` is positive. The direct `tirtir` target and the independent positive `cushion` outside `Hero Cushion` remain. Also test an opaque excluded ID/name/alias and an overlapping shorter alias confined to the excluded span.
- Retain CJK safeguards, alias ambiguity/limits, registered aliases coinciding with function words, and generated-profile exclusion. Preserve explicit controls and literal terms.
- Exercise the public current-comparison path with the same saved human exclusion: pinned scope/coverage must contain the corrected interests. Include competing support such that the formerly excluded target cannot win the target-hit rank bonus solely from this exclusion. Do **not** assert that account mode excludes every account mentioning that product; campaign assessment remains separate.
- After the compiler/catalog changes, equal retries reopen the old scope/order/query reference; a new request uses the new compiler. Existing exact-retry regressions must continue to pass.

### 2. Preserve the compiled graph seed scope (D2)

In `src/smi_knowledge/graph/store.py::KnowledgeGraph.search`, remove the alias-dependent replacement of the compiled seed with a new literal `QueryScope`. For nonempty text, pass the complete `derive_scope` result into `queries.search` whether or not a target was found. Keep platform/capture/member controls, transaction composition, request-lock/reopen ordering and `read`'s final literal entity filter. Empty direct browsing may retain its existing bounded explicit browse scope.

Document the two stages in `graph/AGENTS.md` and `docs/knowledge.md`: shared derived support seeds with pinned context, followed by literal entity filtering. Update sibling instruction symlinks only if needed; maintain one source of truth.

Required regression evidence:

- Inspect the referenced query for graph text with no catalog, a registered catalog but no matching alias, and a matching alias. Each nonempty automatic seed scope retains compiler/function-word/normalization/index/ranking pins, diagnostics and the exact catalog contexts (including an explicit empty context).
- A multiword no-alias seed must retain the full compiler result rather than reverting to a phrase. A genuinely informative nonmatch remains empty; insufficient one-character CJK does not browse. Direct empty browsing stays bounded.
- With published `Aster skincare`, `skincare only` and an unsupported `Aster only` alias occurrence, verify seed membership separately from projected entities. The shared derived terms may select `skincare only` as support; the final literal `Aster skincare` entity filter must not display it as a matching entity. Catalog configuration alone is not a source association.
- Verify equal graph request retries reopen the original query and scope after catalog changes, and existing graph literal-name/handle and hard-control tests still pass. Do not add a new graph question field or alter traversal semantics.

### 3. Correct bound copy (F2)

Update the three review view files, monitoring investigation docstring and `docs/monitoring.md` named above. Describe the 5,000 default **combined metadata and candidate inspection** budget, window-local ranking and actual result/continuation coverage. Preserve each caller's own member cap: question and alert context at most 20; direct search/graph up to their configured maximum of 100. Preserve the answer's separate 100-fact projection limit. Do not call 5,000 a publication count or advertise automatic UI/monitoring pagination that is not installed. Use existing rendered-page checks for the corrected copy; no new screen is required.

### 4. Verification and scope discipline

Run the new targeted regressions and existing retrieval/graph/query/current-comparison/assistant checks sequentially, then the required `uv run --locked python tools/check.py` once in the foreground. Preserve any genuine failures. No index rebuild or reference benchmark rerun is required merely for these compiler, graph wiring and copy changes; revisit performance only if implementation introduces material per-candidate work or changes index/ranking semantics. Do not implement F1's proposed value-domain narrowing without a separate product decision.

## Commands run

All database test processes ran one at a time. No live provider calls, real provider secrets, secret-file reads, or isolated orchestration/implementor/answers/issues/dispatch contents were used.

| Command / inspection | Result |
| --- | --- |
| Read spec, neutral handoff, reviewer report; `sed -n '/^## Findings/,/^## /p' .scratch/pilot-roadmap/reviews/interrupted/S07-r2-review-draft-1.md` | Required inputs reviewed; draft used only as the two additional hypotheses. |
| `git diff --stat 9677c42..b30b540 -- . ':!.scratch'`; targeted cumulative diffs and surrounding code/tests/docs for the findings; `git diff 9677c42..b30b540 -- . ':!.scratch' > /tmp/s07_r2_validation_product.diff` | Product range inspected; complete diff captured outside the repository. |
| `git show 9677c42:src/smi_knowledge/queries/store.py`; baseline knowledge/graph docs and code; tracked-path `git grep` for matching, criteria and stale bound wording | Verified pre-S07 recursive observed-value domain, explicit literal graph projection, criterion contract and all five stale-copy locations. |
| `PYTHONPATH=tests:src uv run --locked pytest -q -s -p conftest --import-mode=importlib -p no:cacheprovider /tmp/s07_r2_validation_probe.py` | Initial sandbox attempt could not read the uv cache; escalated execution succeeded in running probes. First execution: 3 passed, 1 probe-only setup error (`Catalog.load` requires `Path`, not `str`); corrected the temporary probe. Final execution: **4 passed in 1.31 s**. Public ingestion/publication/query and graph operations used temporary PostgreSQL schemas; baseline `_contains_text` was loaded from the named commit and executed independently. |
| `uv run --locked pytest -q tests/test_retrieval_terms.py tests/test_s07_r1_fixes.py tests/test_graph.py tests/test_knowledge_queries.py -p no:cacheprovider` | **66 passed in 44.48 s**. |
| `git status --short --untracked-files=no`; `git diff --exit-code -- . ':!.scratch'`; `git diff --cached --exit-code -- . ':!.scratch'` | Clean tracked product state, no staged/unstaged product changes. Final check repeated after report creation. |
| Orca skill guide, required checkpoint checks and heartbeat | Coordinator channel available; sandbox-blocked send was rerun with escalation, without restarting Orca. |

The temporary probe is `/tmp/s07_r2_validation_probe.py`; all its relevant observations are recorded above, so this report does not depend on that temporary file surviving. The only repository file authored by this validation is this report.
