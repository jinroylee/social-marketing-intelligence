# L3 findings

## S12-R2-L3-1 — admitted publication dates consume the response budget after the C7 correction

- Class: composition-order (C2.10, C3.10).
- Proposed severity: MAJOR.
- Location: `src/smi_review/workspace.py:36`; combined with `src/smi_review/decisions/history.py:69-78` and `src/smi_review/decisions/commands.py:80-101`.
- Expected: AC8 says R9 reopens the exact saved brief and its profile, and the response stays at or below 1,048,576 bytes. S12-R1-C67 and E80 require the saved publication date unchanged. The documented brief/API caller admits aware ISO publication dates; it defines no date-length bound. These obligations must compose with the transport budget.
- Actual: R1 accepts a valid 973,994-byte request containing 50 valid human criteria (100-code-point IDs, 500-code-point labels/values) and `publication_from = '2025-01-01T00:00:00.' + '1' * 750000 + '+00:00'`. R9 then gives HTTP 500 `response_too_large`. The newly uncut date and duplicated brief/profile criteria exceed the response cap. The campaign has been saved but its exact input cannot be reopened.
- Real/documented caller: real. Uses the existing F12 ingestion/publication producers and public R1/R9 routes. Every brief field is within the documented bounds, the timestamp is accepted by the real owner parser, and the request is below the HTTP body cap. No stored-value tamper or owner stub.
- New evidence relative to decided C7: C7's 3,000-digit date is corrected; this tests its composition with the total response budget at a longer **accepted** date and valid criteria. It does not ask to restore date truncation. This R1→R9 failure did not exist at the base because these API routes were absent; the uncut date path was added in the correction range.
- Reproduction: `l3_probe_budgets.py::test_l3_dates_and_exact_brief_response` under this OUT. Command:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/l3_probe_budgets.py
```

Literal output (managed run `review-20261208013226-41848`, `stdout.log`; copied in `l3-budget-run2.log`):

```text
L3 date R1 request_bytes 973994
L3 date R1 200 created None
L3 date R9 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
E       assert 500 == 200
```

- Instances proven: R9 exact read after R1. The same exemption also affects R13/R14 time windows; those instances are not asserted here without a route reproduction.

## S12-R2-L3-2 — additive interpretations exceed the fixed governed-page budget

- Class: composition-order (C2.9, C2.10).
- Proposed severity: MAJOR; PARTIAL of accepted MAJOR C8 for the R14 instance.
- Locations: `src/smi_campaigns/reads.py:712-713`, `src/smi_campaigns/reads.py:1072-1084`, `src/smi_campaigns/reads.py:1214-1217`.
- Expected: AC1 requires explicit selection of a succeeded additive interpretation; E01 preserves the human criteria and adds generated criteria. AC5/S12-R1-C8 and AC6 require every admitted page to fit 1 MiB. The public page bounds must account for the selected executable profile, including the installed interpretation owner's up to 20 generated additions, not only the 50 human criteria used by E69/E78.
- Actual: the real interpretation owner accepts 20 additions with 500-character ASCII IDs and namespaces each ID to 547 characters. Added to a valid 50-human-criterion brief, this gives 70 criteria. R4 and R5 both save normally. R13 `limit=23` gives HTTP 500 `response_too_large`; R14 gives that failure at its **default page size 20** and at 23. `limit=1` succeeds in both reads. Thus the curation dialog's `readAllSelected`, which requests `limit=23`, cannot initialize this saved shortlist either.
- Real/documented caller: real. F12 plus 19 real published accounts; the existing simulated Responses transport returns supported owner-schema output and uses a valid configured `max_output_tokens=10000`. R1/R3/R4/R5/R13/R14 are the public routes. No SQL tamper, hand-inserted comparison, or API owner stub. The generated additions are optional `custom` criteria, so the full candidate pool remains eligible.
- New evidence relative to decided C8: paging fixes its tested 50-human-criterion case. This is the same page-size failure after the documented explicit interpretation selection expands the profile to 70 criteria and longer generated IDs. The selected interpretation is supported behavior installed before this ticket; the new byte-capped API projection fails to compose with it. Baseline has no R13/R14 API routes, so PRE-EXISTING: no.
- Reproduction: `l3_probe_budgets.py::test_l3_interpretation_expands_page_payload` and the command above. Literal output:

```text
L3 model R3 200 succeeded None
L3 model R13 1 200 281069 1 70 None
L3 model R13 20 200 994668 20 70 None
L3 model R13 23 500 374 0 0 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
L3 model R5 200 generated None
L3 model R14 1 200 290381 1 70 None
L3 model R14 20 500 374 0 0 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
L3 model R14 23 500 374 0 0 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
```

- All instances found: R13 maximum page; R14 default and maximum page; the R14 consumer `readAllSelected` at `src/smi_review/static/client/decision-results.mjs:46` always requests the failing maximum.

## S12-R2-L3-3 — revising a brief silently splits valid product IDs

- Class: behaviour-change, explicit-input (C6.1/C2.1).
- Proposed severity: MINOR — known-issue candidate for round 2.
- Location: `src/smi_review/static/client/decision-briefs.mjs:46`, `:62` (shared splitter at `:26`).
- Expected: AC13's revise screen and AC15's field parity preserve the existing saved product selection unless the person edits it. AC8 permits product IDs up to 100 code points, with catalog membership checks; neither the catalog nor the API forbids commas, newlines, or surrounding whitespace in an ID. `briefDraft` and `briefDocument` also promise unchanged text.
- Actual: R9 product IDs are joined into a comma-separated scalar; submitting the unchanged draft splits and trims them. For example, one saved ID `launch,2026` becomes two IDs `launch` and `2026`. If those are absent from the catalog, editing an unrelated field now fails `brief_product_scope_invalid`; if present, the product scope changes without a product edit.
- Real/documented caller: reachable by the documented catalog-registration owner/CLI and R1 API. This probe calls the exact draft/submit helpers that `openBriefForm` uses; the catalog parser accepts these IDs (`src/smi_knowledge/catalog.py:43-44`). Rare identifiers, therefore MINOR. No malformed owner shape is needed.
- Baseline: `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:src/smi_review/views.py` lines 175-178 renders one checkbox with the exact `product['id']`; `brief_from_form` takes the repeated `product_ids` values as a tuple. It preserves these IDs. PRE-EXISTING: no.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/l3_probe_product_ids.mjs
```

Literal output (`l3-product-ids.log`):

```text
{"before":["launch,2026"],"after":["launch","2026"]}
{"before":["launch\n2026"],"after":["launch","2026"]}
{"before":[" launch-2026 "],"after":["launch-2026"]}
```

- All instances of this new regression: comma, newline and trim-sensitive `product_ids` in new and revised brief forms. The same splitter is used for platforms, but the legacy platform form already split and trimmed comma-separated text, so that path is pre-existing rather than part of this finding.

# Other probes and scope

Read correction diff before full diff; checked changed owner helpers and their existing `CampaignStore` callers, R13/R14 paging and curation consumers, R12/R15 projection composition, request/head checks, retirement redirects and links, and docs for S12/future/legacy/old bounds. Read spec, contract AC1–AC17/E01–E80, constraints, decided list, accepted corrections, neutral summaries, REVIEW.md and the edge-case catalog. No full suite or live provider call. The initial external test collection lacked the test import path; fixed only the OUT probe's imports and reran. Source `git status --short` remained empty. All database commands used the managed review wrapper under the lead's exclusive slot; slot released after the focused run.
