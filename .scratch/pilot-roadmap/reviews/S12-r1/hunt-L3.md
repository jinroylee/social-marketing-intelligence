# L3 findings — S12 round 1

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/36da23197f6547e5a8117f57074f7032/tree`; HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`; `git branch --show-current` returned an empty line (detached). Source stayed clean (`git status --short`: no output).

## S12-R1-L3-1 — R14 repeats the full criterion labels per selection and cannot reopen a valid saved recommendation

- Class: `composition-order` (C2.10 response-size composition).
- Severity: **BLOCKER** (AC5/AC13 cannot deliver the saved shortlist on valid inputs).
- Location: `src/smi_campaigns/reads.py:1065`; composition at `src/smi_review/decisions/governed.py:176`.
- Expected: AC8 admits 50 criteria with labels of 500 code points; AC5 provides the saved shortlist through R14, and AC13 opens that automatically saved result. The review request explicitly includes the 1,048,576-byte response budget at the worst valid input. E13 is intended to prove that a worst shortlist remains a successful bounded read. R14 should return HTTP 200 for an admitted brief and normally produced saved shortlist.
- Actual: R14 copies all 50 full judgments, including each 500-code-point label, into **every** selected item's `rationale`. The per-value 500-code-point cut does not bound their product. A normal 16-candidate result with these admitted labels is saved by R5, but opening R14 gives HTTP **500** `response_too_large`. The user lands on an unavailable shortlist immediately after a successful save. Existing E13 tests have only three criteria, so they do not exercise the product of the admitted criteria bound and selection bound.
- Input: **real**, produced by `build_f12(..., large=12)` (normal ingestion, interpretation and publication owners), R1 with 50 distinct optional `brand_mention` criteria, each with a label of 500 emoji, and R5 deterministic. No stored-value tampering, hand-inserted campaign/publication rows, provider call or synthetic support was used.
- Reproduction: `l3/test_l3_probe.py::test_real_r14_full_criteria_composition` (test source retained). The single managed command below ran this and the second finding's control:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l3/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync pytest -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l3/tmp-composition -s -q /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l3/test_l3_probe.py
```

Literal output:

```text
R5 status 200 receipt {'status': 'generated', 'shortlist_id': 'bdeecda5-74ca-4fd1-a258-ea47a8959cb1', 'version': 1, 'disposition': {'status': 'not_needed', 'reason': None, 'task_id': None}}
R14 status 500 bytes 374
R14 error {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
E       assert 500 == 200
```

- Full literal log: `/Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/runs/review-20261207194142-42533/stdout.log`.
- All instances found: the unpaged R14 selected-item `rationale` projection at the cited line is shared by generated deterministic, model-ranked and human-curated revisions; the real failing reproduction uses generated deterministic. R13 already projects judgment IDs and pages candidates, so it does not repeat these labels per candidate.
- Baseline: new R14 route and projection; absent at `5460afe`. The legacy HTML read had no JSON response budget. **PRE-EXISTING: no.** Not on the decided list.

## S12-R1-L3-2 — R4 drops expected_head from replay identity

- Class: `behaviour-change` (C6.1 explicit command input lost in composition).
- Severity: **BLOCKER** (AC2 changed-body replay rule fails).
- Location: `src/smi_review/decisions/commands.py:250` and `:254`; owner digest at `src/smi_campaigns/store.py:362`.
- Expected: AC2 states that the same `request_id` with a changed body returns 409 `conflict` and the command's request-conflict reason. AC1 makes `expected_head` part of the R4 body. Therefore an R4 replay that changes only `expected_head` must give `comparison_request_conflict`, while an exact retry must remain `duplicate`.
- Actual: the executor skips all head handling once a comparison request exists, then calls `prepare_current_comparison` without the expected head. That owner's digest covers brief, interpretation, method, synthetic visibility and max age, but no head. Changing head 1 to 2 silently returns 200 `duplicate` for the old comparison. The API has accepted two different command bodies as the same command.
- Input: **real**, two normal public R4 submissions after R1, with an exact-replay control. No tampering or stubs.
- Reproduction: `l3/test_l3_probe.py::test_r4_changed_expected_head_conflicts`, executed by the managed command above.

Literal output:

```text
R4 first 200 {'status': 'prepared', 'comparison_id': 'aae30f84-2351-4e98-9a25-bc809c13ea2f'}
R4 exact replay 200 {'status': 'duplicate', 'comparison_id': 'aae30f84-2351-4e98-9a25-bc809c13ea2f'}
R4 changed-head replay 200 {'status': 'duplicate', 'comparison_id': 'aae30f84-2351-4e98-9a25-bc809c13ea2f'} None
E       assert 200 == 409
2 failed, 1 warning in 4.61s
```

- Full literal log: the same managed run log cited above.
- All instances found: R4's `expected_head`. R2, R3, R5, R6 and R8 pass their heads into the owner request body/digest; R1 and R7 require null heads.
- Baseline: the new `/api/v1` R4 command is absent at `5460afe`; the old owner comparison method has no expected-head argument, so the adapter introduced the mismatch. **PRE-EXISTING: no.** Not on the decided list.

## Other probes and scope notes

- Read the spec, AC1–AC17, E01–E76, constraints, decided points, both neutral handoffs/check records, staged full-suite log, REVIEW.md and edge-case catalog.
- Read the full changed owner helper and command/history/governed/client flows; compared shared `CampaignStore` helpers and retired form callers with `git show 5460afe:<path>`; searched tracked source links for retired routes and docs/planning prose and bounds.
- Client-only exploratory round-trip: `briefDocument(briefDraft(document))` turns `product_ids: ["product,limited"]` into `["product","limited"]`. No finding submitted: this rare catalog identifier case was not driven through a registered catalog and real edit route in this review.
- First managed attempt (`review-20261207194030-41043`) stopped at collection because the managed runner removed `PYTHONPATH`. No database work happened in that attempt. External probe imports were fixed with explicit source paths before the successful run. This is setup-only evidence, not a product finding.
- Database slot requested and explicitly granted before each database command, one command at a time; release reported after each command. No full suite or live provider call run; no source file written.
