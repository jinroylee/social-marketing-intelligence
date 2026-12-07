# S12 round 3 — hunt L4 (contracts and drift)

Scope: correction range 6cc9225..42079b9 first, then the full S12 range 5460afe..42079b9 (src, tests, tools, docs).
Inputs read: S12-spec, S12-contract (AC1-AC17, E rows), S12-constraints, S12-decided, S12-r1/r2-accepted, S12-r2fix-summary.

## S12-R3-L4-1 — registry-drift / doc-drift: a frozen-dataset comparison can hold more than 100 candidates, so R13 hands out a `next_cursor` that R13 itself refuses
- Class: registry-drift (position domain 0-99 vs the candidate count of the kept frozen-dataset path) and doc-drift ("a comparison has at most 100 candidates").
- Severity: MAJOR. Input: REAL (R1 at its documented bound of 100 known accounts; the kept frozen route; the in-tree curated dataset `examples/curated/jp-kbeauty-tiktok-2026-10-05`).
- Not on the decided list (S12-decided.md lists nothing on frozen comparisons above 100 candidates or on the R13 cursor domain). Not pre-existing: R13, `read_comparison_page`, `MAX_POSITION` and the 0-99 cursor parser are new in S12 (`git show 5460afe:src/smi_campaigns/reads.py` has no `read_comparison_page`/`_open_comparison`; the 100 cap at `comparison.py:62` is pre-existing and was always current-knowledge only).
- Expected:
  - Contract AC6 (`S12-contract.md:121`): "Each response is one candidate page of one comparison (100 candidates at most) ... Each page, at each `limit` and `cursor`, is HTTP 200 ..., and the union of the pages holds each item exactly once, in order." AC6 candidates bullet (`:123`): "`cursor` is the decimal `position` of the last candidate of the previous page (an integer from 0 to 99)".
  - S12-Q1 (constraints): the frozen-dataset form stays and "open[s] its result in the new comparison screen". `docs/user-guide.md:455`: "Both choices [Frozen snapshot and Current KB] open the comparison screen ... It reads R13 in pages of at most 20 candidates."
  - `docs/local-review.md:134` and `docs/campaigns.md:365`: "A comparison has at most 100 candidates."
- Actual:
  - `src/smi_campaigns/comparison.py:39-40,62`: the frozen path seeds one `marketer_known` candidate for every known account (up to 100 by AC8) and then adds every dataset author; the 100 cap applies only `if current_knowledge`. A frozen comparison therefore has up to 100 + (dataset authors) candidates, with positions above 99 (`store.py:337` `enumerate(candidates)`).
  - `src/smi_campaigns/reads.py:714` `MAX_POSITION = 99`; `src/smi_review/decisions/governed.py:40` `_POSITION = r'0|[1-9][0-9]?'` refuses any cursor above 99 with 400 `invalid_request`, reason null.
  - `reads.py:1085` (`next_after = page[-1]['position']`) and the new `governed.py:_fitted` cursor (`str(items[held - 1]['position'])`) both return positions of 100 or more as `next_cursor`. The client (`decision-results.mjs:234,239`) sends that value back as `cursor`, so the remaining candidates are unreachable.
  - Same class, correction-range instance: `governed.py` `_fitted` sizes the header with `'next_cursor': '99'` and the comment "A cursor is 0 to 99: the JSON '"99"' has the 4 bytes of 'null'". A frozen comparison gives `"100"`..`"115"` (5 bytes), so the budget assumption of S12-R2-C2 does not hold for this input (1 byte; no practical overflow shown).
- Reproduction (REAL; DB through the wrapper): `OUT/probes/L4/test_l4_frozen_positions.py`. R1 (public API) with the example brief `examples/campaigns/hero-cushion-brief.json` and 100 known accounts; the kept frozen route's owner calls (`app.knowledge.prepare(DATASET, ..., app.worker)` + `app.campaigns.prepare_comparison(..., app.worker)`, exactly as `app.py:565-567`) on the in-tree curated dataset; then R13 through `Api.get`, following `next_cursor`.
  Command: `dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -p conftest --rootdir . -c pyproject.toml OUT/probes/L4/test_l4_frozen_positions.py` (run review-20261208050120-7757). Literal output:
  ```
  R13 first page 200 23 22
  coverage.candidate_count 116
  limit=20: candidates read=116; stop=end
  limit=10: candidates read=110; stop=[('109', 400, {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None})]
  limit=1: candidates read=101; stop=[('100', 400, {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None})]
  1 passed
  ```
  The comparison has 116 candidates (the contract and both docs say at most 100). At `limit=10` R13 returns `next_cursor` "109" and refuses it; at `limit=1` it returns "100" and refuses it. With the browser default (no `limit`, 20) this in-tree input still pages to the end because the cursors are 19, 39, 59, 79, 99; any frozen comparison with 121 or more candidates (for example 100 known accounts and 21 other authors, or an imported operator dataset with 121 authors; `SnapshotImporter` sets no member cap, `evidence_sets/store.py:60-61`) also breaks the browser comparison screen at the page after cursor 99, and an S12-R2-C2 early stop moves the cursors off those multiples.
- Every instance of the class found: `reads.py:714` (`MAX_POSITION`), `governed.py:40` (`_POSITION`), `governed.py:127` `_fitted` header comment and `'99'` assumption, `reads.py:1085` and `governed.py` R13 `_fitted` cursor lambda (emit > 99), `docs/local-review.md:134`, `docs/campaigns.md:365`, contract AC6 (`:121`, `:123`) and E30 ("100 candidates" as a doc limit). R14 is not affected on the S12 path (R5/R6 shortlists sit on current-knowledge comparisons, at most 100).

## S12-R3-L4-2 — registry-drift: R13/R14 emit the unreadable code `candidate_identity_unreadable`, which has no client text or EN/KO key, and the client prints the unreadable object as an account key
- Class: registry-drift (emitter vs consumer of the unreadable-code list).
- Severity: MINOR. Input: SYNTHETIC (needs a stored `comparison_candidates.account_key` that the loader cannot read, i.e. a SQL tamper).
- Not on the decided list (R2-C4 is about the native JSON owner loaders that give 503; R1-C5/C6 cover `source_dates`, R12 and R15). Not pre-existing: the `account_key` decode in the R13/R14 owner read is new in S12 (`git log -S"decode_stored(row['account_key']" 5460afe..42079b9` -> 5318cca "feat(s12): governed comparison page R13 and shortlist view R14").
- Expected: contract AC5 stored-value rule (all S12 reads: `{"state": "unreadable", "code": <code>}` in place of the value) and AC14 (the `decisions.*` namespace has a key for each unreadable code; the client maps codes through one finite map); `docs/local-review.md:84` (the same rule). AC13: the screens render such a value as the unreadable text.
- Actual: `src/smi_campaigns/reads.py:899` puts `{state: 'unreadable', code: 'candidate_identity_unreadable'}` in the candidate `account_key` that R13 items (`_candidate_item`) and R14 selected items return. `UNREADABLE_TEXT` (`static/client/decision-text.mjs:64`) has only the six E24 codes, `catalogs.mjs` has no `decisions.unreadable.candidate_identity_unreadable`, and `decision-results.mjs:195` (comparison) and `:355` (shortlist) render any truthy `account_key` as `${key.platform} · ${key.namespace} · ${key.native_id}`, i.e. the text `undefined · undefined · undefined`, not an unreadable text. (The contract's E24 list omits this column, so the contract text and the code disagree in the same way.)
- Reproduction (static, SYNTHETIC trigger): `sh OUT/probes/L4/unreadable_codes.sh` from the source tree. Output:
  ```
  == emitters (reads.py) ==
  src/smi_campaigns/reads.py:40:CANDIDATE_IDENTITY_UNREADABLE = 'candidate_identity_unreadable'
  src/smi_campaigns/reads.py:334:        selection['unreadable'] = CANDIDATE_IDENTITY_UNREADABLE
  src/smi_campaigns/reads.py:899:        account, _ = decode_stored(row['account_key'], _readable_account, CANDIDATE_IDENTITY_UNREADABLE)
  == client map keys ==
    shortlist_unreadable
    comparison_unreadable
    candidate_body_unreadable
    campaign_brief_unreadable
    ranking_assessment_unreadable
    campaign_regeneration_unreadable
  == catalog keys ==
  0
  == account_key rendering ==
  195:      if (key) entry.add(entry.value('span', `${key.platform} · ${key.namespace} · ${key.native_id}`, {'data-field': 'account_key'}));
  355:      if (key) entry.add(entry.value('span', `${key.platform} · ${key.namespace} · ${key.native_id}`, {'data-field': 'account_key'}));
  ```
- Instances: R13 candidate `account_key` (`decision-results.mjs:195`), R14 selected `account_key` (`:355`). (`reads.py:334` is the pre-existing S10 inspector path, not S12.)

## Checked with no finding
- Correction range: `contracts.read_data_budget` frame vs `envelope` keys (read kind, UUID correlation ID from `RequestContext`, 32-char UTC instants, `content_state`), `encoded` == `json_response` serialization, R14 rank-index cursor (`start + held - 1`) vs `read_shortlist_view` slicing, client `next_cursor` following (`readAllSelected`, both pagers), docs/AGENTS.md text of the page rule vs `_fitted` (agree).
- Reason codes: `faults.REASONS` == `docs/local-review.md` closed list == contract AC3 lists (probe `OUT/probes/L4/reasons_drift.py`: no difference); owner codes outside the lists map to 503/400/404 as AC3 states.
- Routes R1-R17 in `commands.py`/`history.py`/`governed.py` == `docs/local-review.md:65-81`; receipts table == AC4.
- No schema change in the S12 range (no data-model/ERD update needed).
