# L4 findings — S12 round 1

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/36da23197f6547e5a8117f57074f7032/tree`; HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`; branch output empty (detached). Reviewed range `5460afeec3b5c26901d48767cdc8d208e706d04f..0c9c0293faade962730978716bf93f2db6452457` at the pinned head. No source writes; final `git status --short` output empty.

## S12-R1-L4-1 — registry-drift — MAJOR

**Location:** `src/smi_review/decisions/faults.py:52-53`.

**Expected:** Contract AC3 says the campaign reason is one value of its closed lists or null, and an owner reason outside those lists becomes 503 `unavailable`, reason null. `src/smi_review/AGENTS.md:27` also requires `reason` to belong to `REASONS` or be null. The server/client closed sets contain 71 identical values; neither contains `knowledge_catalog_not_found`.

**Actual:** `campaign_fault` forwards every code ending in `not_found`, even when absent from `NOT_FOUND_REASONS`/`REASONS`. A user supplies an unknown catalog ID in an otherwise valid brief through R1; the real knowledge owner emits `knowledge_catalog_not_found`, and the public HTTP route returns 404 with that unregistered reason. The client has only its generic unavailable fallback for this value. This is the existing producer → new adapter → closed client-map mismatch, not a fabricated future code.

**Real input:** A valid brief document with `catalog_id: "catalog-does-not-exist"`, accepted by the documented R1 parser. No database tamper or mocked owner exception.

**Reproduction:** External probe `l4/test_missing_catalog.py::test_missing_catalog_closed_reason`, via the real F12 producers and loopback HTTP server. Command (run with a lead-granted exclusive DB slot):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l4/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -m pytest -s -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l4/pytest-tmp2 /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l4/test_missing_catalog.py
```

Literal output in `l4/real-payloads.log` (managed run `review-20261207194112-41909`):

```text
{"error": {"code": "not_found", "next_action": "retry-read", "phase": "command", "reason": "knowledge_catalog_not_found", "retry_kind": "same-read"}, "path": "/campaigns", "reason_in_REASONS": false, "status": 404}
E           AssertionError: AC3 unlisted owner reason must map to unavailable/null
1 failed, 1 passed, 1 warning in 4.35s
```

The same R1 result was independently obtained in the first probe, managed run `review-20261207193947-40287` (`l4/missing-catalog.log`). The second probe's R2 attempt used an incorrect non-null target and returned 400; it is not evidence for an R2 reproduction.

**Instances found:** The concrete missing-catalog producer is `src/smi_knowledge/store.py:103` (`KnowledgeStore.catalog`). `CampaignStore._brief_document` calls it at `src/smi_campaigns/store.py:63`; `start` and `revise_brief` both use that helper (`:82`, `:103`). R1 is reproduced; R2 has the same producer/mapper path by inspection. `catalog_context` also emits the same owner code (`src/smi_knowledge/store.py:117`), but a missing catalog on that saved-comparison path would need additional state manipulation and is not claimed as a separate real-input reproduction. The shared defect is the suffix branch at faults.py:52; all future/unlisted `*_not_found` values bypass the closed-list fallback there.

**Baseline:** Not pre-existing as an API registry defect: `src/smi_review/decisions/faults.py` and the S12 routes/reason contract do not exist at `5460afe`. The pre-existing knowledge owner emits the code; the new finite adapter fails to account for it. Not on the decided list.

## S12-R1-L4-2 — doc-drift — MINOR

**Location:** `docs/local-review.md:378`; code `src/smi_review/decisions/history.py:119-122`, `src/smi_review/static/client/decision-results.mjs:455-471,485-486`.

**Expected:** The changed local-review sentence says: “This screen shows the current human brief and executable criteria”. Contract AC17/E29 requires the human docs to state the installed behavior. AC15/E50 additionally names regenerate-page offer/form parity, although this finding is conservatively classified as doc drift.

**Actual:** The offer screen shows heads and a link to open the brief elsewhere. R15 includes only brief ID/heads and interpretation IDs/times; `openOffer` fetches only R15 and never displays the brief objective or any executable criteria. Opening the offer is therefore not the inspection described by this sentence.

**Real input:** Normal documented F12-tiktok flow: R1 → deterministic R5 → simulated discovery worker completion → R15 offer. Every campaign/publication/completion is made by a real owner operation; no stored value was tampered. The Node render uses the exact captured successful public HTTP payload (`l4/real-payloads.json`), not a hand-invented response. The DOM helper is the repository's element-contract implementation; this proves the rendered content contract, not browser layout.

**Reproduction:** The second managed command above runs `test_real_offer_and_interpretation_payloads`, which passes and captures real R15/R9 payloads. Then run:

```sh
node /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l4/render-real-offer.mjs
```

Literal output (`l4/render-real-offer.log`):

```text
real R15 campaign keys=brief_id,brief_version,campaign_id,interpretations,shortlist_version
API reads=/regeneration-offers/{event_id}
saved brief objective=Orbelle skincare
offer renders objective=false
saved criterion label=Brand mention
offer renders criterion label=false
offer criterion elements=0
offer links=/tasks/{task_id},/?view=shortlist&campaign={campaign_id}&shortlist={shortlist_id},/?view=interpretation&campaign={campaign_id}&brief={brief_id}
```

**Instances found:** The changed installed-behavior claim is `docs/local-review.md:378`. The broader paragraph at `:382` also promises accounting links, while this offer renderer has none, but this finding relies only on the directly reproduced missing brief/criteria claim. The similar user-guide instruction to inspect the current brief/profile can be fulfilled by following the open-brief link and is not claimed as another defect.

**Baseline:** Not pre-existing. At `5460afe`, `src/smi_review/inbox_views.py:57` calls `brief_summary(current)` and `:62` renders each generated `profile_summary`; the old offer had the content the documentation described. S12 removes that renderer and keeps the claim in its updated new-screen paragraph. Not on the decided list.

## Other completed probes

- Read the authorized spec, ACs/edge rows E01–E76, constraints, decided points, neutral summaries/check records, harness REVIEW.md and edge-case catalog; used the staged full-suite record rather than rerunning the suite.
- Compared all 71 server `REASONS` with the actual imported `REASON_TEXT` keys: identical. Found the concrete outside-registry emitter above by tracked `git grep` of `not_found` literals.
- Compared persisted campaign interpretation/ranking/shortlist status values against `STATUS_TEXT`: no missing status.
- `node tools/check_client.mjs`: `Client catalogs passed: 389 keys in EN/KO; 328 references checked.`
- Verified all five changed AGENTS.md have sibling relative CLAUDE.md symlinks to `AGENTS.md`.
- Reviewed changed docs and AGENTS.md against API parser, route, history, governed and client modules; confirmed no schema/data-model/ERD diff in the S12 range.
- No full suite, live provider, unwrapped DB command, prohibited review material or secret file was used.
