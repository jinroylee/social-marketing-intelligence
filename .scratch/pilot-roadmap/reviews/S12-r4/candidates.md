# S12 round 4 merged candidates

Source HEAD: `4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6`. Product correction head: `47ed05442ffe50e27d8986e4f37c1ebf2d7bb6f7`. Baseline: `5460afeec3b5c26901d48767cdc8d208e706d04f`.

Four candidates retained: one proposed MAJOR, three proposed MINOR; two PRE-EXISTING. No BLOCKER proposed. These are candidates pending independent assessment. No votes appear in this file.

L3 and L4 reported NO CANDIDATES. L1/L2 reports and verify-r3.md retain complete executed/skipped probe records. Missing offer-count display was not retained because the binding B3 sentence specifies API output; the L3 date probes demonstrated bounded transport and did not contradict L2's separate projection-loss evidence. No exact duplicate findings required merging; distinct failure modes remain separate.


---

## C1

Lens(es): L2. Tag: composition-order / hostile-input. Proposed severity: MAJOR. PRE-EXISTING: no.

Baseline / decided check: The lead checked `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:src/smi_review/decisions/reply.py`: fatal path absent. The shared fitter introducing the ordinary-field replacement is new in this ticket. The decided long-date display issue is retained as context; the new evidence here is replacement of small ordinary support fields instead of header values.

# S12-R4-L2-1 — admitted header consumes the room for ordinary evidence

- Class: hostile-input, composition-order. Proposed severity: MAJOR.
- Location: `src/smi_review/decisions/reply.py:97`, `:105`; admission estimate `src/smi_review/decisions/reply.py:181`.
- Expected: S12-R2-C2 requires that, with the largest valid input, one item and the page header always fit in 1 MiB. AC5/AC6 and the round-3 correction require readable ordinary admitted values; the reply module's reader rule says only an old or hand-edited stored value that no command admits can need replacement. AC5 requires the selected item's support manifest and evidence. A brief accepted through R1 must not cause normal F12 evidence to be labeled unreadable.
- Actual: R1 accepts a valid `publication_from` with 1,039,785 fractional digits (1,039,811 code points total). R9 returns it normally (HTTP 200, 1,042,404 bytes, no unreadable markers). R5 saves a supported deterministic shortlist. At R14 default, `limit=1`, and `limit=23`, its first ordinary F12 selected item's `support_manifest` (987 bytes) and `evidence` (796 bytes) become `{"state":"unreadable","code":"shortlist_unreadable"}`. The normal item is 2,951 bytes; the header reserves only marker-sized room and the fitter discards these small, valid fields to accommodate the admitted date. The underlying evidence and support state remain available.
- Real input / producer: the brief is submitted through documented R1, followed by R5 and R14. F12 support is produced by EvidenceStore/CanonicalWriter, KnowledgeStore and KnowledgePublications using the documented fixture. There is no SQL tamper in this reproduction.
- Decided-list distinction / new evidence: S12-R2-C1 already permits a known display problem for very long dates, and the round-3 summary says its **header values** show unreadable. This reproduction instead proves that an R1-admitted date stays readable while the new budget replaces small, otherwise ordinary **selected evidence and support-manifest values**. It is evidence against the correction's one-ordinary-item guarantee, not a request to normalize or cut the date.
- All reproduced instances: R14 `data.selected[0].support_manifest` and `data.selected[0].evidence`, at default limit 20 and explicit limits 1 and 23. R13 and later cursors were not claimed as failing.

Reproduction command (run from the source worktree):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -B -m pytest -p conftest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-boundary-control-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-boundary-control.py::test_l2_boundary_control
```

Literal relevant output (`runs/review-20261208084314-48597/stdout.log`):

```text
pre-budget ordinary support_manifest_bytes 987 evidence_bytes 796 item_bytes 2951 data_bytes 17589
public-read ordinary default 200 18113 selected 4 manifest list evidence list manifest_marker None evidence_marker None
public-read ordinary ?limit=1 200 10207 selected 1 manifest list evidence list manifest_marker None evidence_marker None
public-read ordinary ?limit=23 200 18113 selected 4 manifest list evidence list manifest_marker None evidence_marker None
pre-budget admitted-boundary support_manifest_bytes 987 evidence_bytes 796 item_bytes 2951 data_bytes 1057368
public-read admitted-boundary default 200 1048307 selected 1 manifest dict evidence dict manifest_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'} evidence_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'}
public-read admitted-boundary ?limit=1 200 1048307 selected 1 manifest dict evidence dict manifest_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'} evidence_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'}
public-read admitted-boundary ?limit=23 200 1048307 selected 1 manifest dict evidence dict manifest_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'} evidence_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'}
1 passed, 1 warning in 3.00s
```

The earlier boundary search (`l2-stored-probe.py`, run `review-20261208084102-47107`) printed:

```text
admitted-date 1039785 R5 200 None
admitted-date-read R9 200 1042404 markers 0
admitted-date-read R14 200 1048307 markers 2
```


---

## C2

Lens(es): VERIFY. Tag: behaviour-change / registry-drift. Proposed severity: MINOR. PRE-EXISTING: no.

Baseline / decided check: The lead checked both client files and reply.py with `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:<path>`: all three paths are absent at baseline. The candidate concerns new list-marker shapes and consuming loops, distinct from the decided missing text for candidate_identity_unreadable.

**MINOR**, class **C6 behaviour-change / C5 registry-drift**, new consumer regression of S12-R3-B1. **Synthetic-only input** (the oversized outcome reason requires SQL; the command/provider reason path does not produce it). **PRE-EXISTING: no**: `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:src/smi_review/static/client/decision-briefs.mjs` reports that the file does not exist at the ticket base. It is not a partial MAJOR C2: the ordinary brief admission correction is fixed.

Locations: `src/smi_review/static/client/decision-briefs.mjs:362` and `src/smi_review/static/client/decision-results.mjs:373`; producer `src/smi_review/decisions/reply.py:85,95,105`.

Expected: the AC13 interpretation/shortlist screens can consume successful S12 reads after B1 converts a stored value to the standard unreadable object. The unavailable value is shown as unreadable and other usable screen data/actions remain functional (AC5/B1 standard stored-value shape; AC13 screens). Actual: R9 can now replace the interpretations array with an unreadable object. `renderList` unconditionally iterates that object, raising TypeError before `renderActions` runs. An analogous unguarded loop exists over selected-item support_ids in R14. Existing marker handling for document/profile/coverage does not cover these cases.

Reproduction artifacts: `verify_extra.py`, `verify-r9-reply.json`, `verify-client.mjs`, `verify-client.log`. The Python probe creates real F12 rows through R1/R3, then makes this explicit stored tamper:

```sql
UPDATE campaign_criteria_interpretations
SET reason=repeat('x',1200000)
WHERE id=%s;
```

It reads the real R9 route and persists the exact successful response. Literal output from managed run `review-20261208083458-42176`:

```text
R9 oversized stored outcome: 200 2650 {'state': 'unreadable', 'code': 'campaign_brief_unreadable'}
.All 8 command admission wrappers reject NUL/high-surrogate/low-surrogate before parser
....
5 passed, 1 warning in 1.36s
```

Reproduction command verbatim (the extra structural/doc node IDs are harmless accompanying assertions):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/verify-extra-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/verify_extra.py tests/test_decisions_reply_budget.py::test_every_s12_route_has_a_reply_shape_or_an_admission_check tests/test_decisions_docs.py::test_regeneration_href_is_documented_as_an_open_offer_flag
```

Then:

```sh
node /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/verify-client.mjs
```

Literal client output:

```jsonl
{"case":"R9 unreadable interpretations list","marker":{"state":"unreadable","code":"campaign_brief_unreadable"},"errors":["TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"],"unreadableNodes":0,"actionNodes":0}
{"case":"R14 unreadable support IDs","error":"TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"}
{"case":"R15 count consumption","renderedInterpretations":20,"mentionsTotal":false,"errors":["TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"]}
```

The R9 case consumes the actual persisted route response. The R14 case is a direct renderer probe of the same permitted marker shape; no second SQL/HTTP R14 reproduction is claimed. These are the two unguarded list iterations reachable with shapes newly emitted by the budget; other consumers commonly use Array.isArray and silently omit marker values rather than crash. The R15 count observation is not part of V1. The error array retained in that last line is the first case's collected rejection, not an offer-render error.


---

## C3

Lens(es): L1. Tag: spec-intent / behaviour-change. Proposed severity: MINOR. PRE-EXISTING: yes.

Baseline / decided check: The lead read `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:src/smi_tasks/campaigns/__init__.py`: regenerate already inserts campaign_regeneration_requests in a committed transaction before calling recommend, which resolves interpretation executability. This is PRE-EXISTING. Not listed as decided; retained with that tag.

# S12-R4-L1-1 — Refused regeneration input leaves a claimed request and an action-history row

- Class: `spec-intent` / C6.3.
- Severity: **MINOR**. **PRE-EXISTING: yes** (the owner already committed this request claim before assessment at ticket base). No data loss or duplicate successor was observed.
- Location: `src/smi_review/decisions/commands.py:380`; owner commit at `src/smi_tasks/campaigns/__init__.py:229`–`232`.
- Expected: S12 contract E41 says each HTTP 400/403/409 command refusal leaves table contents byte-identical. AC1 says an explicit interpretation must be succeeded and belong to the same current brief; a blocked interpretation is refused.
- Actual: R3 with no model configuration produces a real `blocked` interpretation. Passing that ID to R8 returns HTTP 400 `invalid_request`, reason `criteria_interpretation_not_executable`, but inserts one `campaign_regeneration_requests` row with no outcome. The rejected action consequently appears in the offer history and the request ID remains claimed. The adapter checks stale heads before the owner writes, but does not check the selected interpretation before the owner's durable request claim.
- Input realism: **real**, produced entirely through the public R1/R3/R5/R8 routes, `completed_offer`, and the documented simulated offline coverage worker. No SQL tamper or owner stub is involved.
- Decided-list relation: not listed as a decided point; the staged no-write tests exercise parser, CSRF and stale-head refusals but not an R8 owner refusal on a real blocked interpretation.
- Instances: R8 is the affected adapter path; its deterministic/ranked owner dispatch shares the request insertion before interpretation resolution. The directly executed instance is deterministic R8 with a blocked interpretation. An unknown interpretation also left the same row on HTTP 404 in the first probe, but E41 explicitly names 400/403/409 and the candidate rests on the 400 reproduction.
- Baseline evidence: `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:src/smi_tasks/campaigns/__init__.py` shows the same `INSERT INTO campaign_regeneration_requests` transaction before `self.recommend(...)`, so the owner defect predates S12. S12 exposes it in its new API without enforcing E41 for that owner refusal.

Reproduction (current probe file; fails only the no-write assertion):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/L1-tmp-followup /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l1_probe.py::test_l1_refused_accept_with_blocked_interpretation
```

Literal output (run `review-20261208084022-46399`, source pinned `4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6`):

```text
blocked interpretation accept: 400 {'code': 'invalid_request', 'phase': 'command', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': 'criteria_interpretation_not_executable'}
changed tables: ['campaign_regeneration_requests']
FAILED ../../../../outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l1_probe.py::test_l1_refused_accept_with_blocked_interpretation
1 failed, 1 warning in 2.61s
```


---

## C4

Lens(es): L2. Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: yes.

Baseline / decided check: The lead read baseline smi_campaigns/reads.py and smi_review/api/contracts.py using git show: _decode uses json.loads without finite-number validation; read_campaign_overview emits the whole document/profile; json_response uses allow_nan=False. The same decode-to-serialization defect exists in the baseline, although the new R9 route exposes it. Tag PRE-EXISTING. R9 text-decoder/context-budget evidence differs from the decided R13/R14/R15 native-loader and wrong-type-readable-leaf issues.

# S12-R4-L2-2 — finite PostgreSQL decimals overflow to infinity before the new reply measure

- Class: hostile-input. Severity: MINOR (synthetic stored tamper only).
- Location: `src/smi_campaigns/reads.py:59` / `:62` and new `src/smi_review/decisions/reply.py:75`.
- Expected: AC8's text-safe stored-value decoder and E24/E79 unreadable-value rule return HTTP 200 with an unreadable stored value when the loader cannot represent it; the common S12 read must remain usable. The hostile-input catalog explicitly treats stored values as untrusted and requires numeric conversion overflow to produce unreadable values rather than read failures.
- Actual: a valid JSONB numeric decimal consisting of 400 nines followed by `.1` (and its negative) becomes Python float infinity in `json.loads`. `_decode` accepts that value. The shallow shape predicate also accepts it within an otherwise valid document/profile, and the new byte measure's `encoded(..., allow_nan=False)` raises. R9 returns 503 `unavailable` rather than an unreadable document/profile.
- Synthetic input: injected by SQL into an R1-produced row. No documented writer produces an out-of-type context budget/importance numeric value; severity is capped at MINOR.
- Decided-list distinction / new evidence: S12-R2-C4 concerns pre-existing native JSON owner loaders reached by R13/R14/R15; this is R9's text decoder and its new reply-budget serialization. S12-R2-C5 concerns wrong-type criterion leaves remaining readable; the context-budget instance is outside a criterion, and both demonstrated instances make the whole read fail with HTTP 503 rather than merely displaying a wrong-type leaf. Positive and negative oversized fractional decimals are the new evidence. Ordinary whole-column 400-digit integers / 1e400 / 5,000-digit integers were separately exercised and returned 200.
- All reproduced instances: `campaign_briefs.document` at `{context,budget}` and `campaign_briefs.executable_profile` at `{criteria,0,importance}`, positive and negative decimal, read through R9. Other routes/leaves are not claimed as independently reproduced.

Reproduction command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -B -m pytest -p conftest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-followup-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-followup-probe.py::test_l2_followup
```

Literal relevant output (`runs/review-20261208084203-47852/stdout.log`):

```text
nested-stored document positive-decimal 503 355 unavailable markers []
nested-stored document negative-decimal 503 355 unavailable markers []
nested-stored document long-key 200 1882 None markers ['data.document:campaign_brief_unreadable']
nested-stored executable_profile positive-decimal 503 355 unavailable markers []
nested-stored executable_profile negative-decimal 503 355 unavailable markers []
nested-stored executable_profile long-key 200 1468 None markers ['data.executable_profile:campaign_brief_unreadable']
1 passed, 1 warning in 2.12s
```
