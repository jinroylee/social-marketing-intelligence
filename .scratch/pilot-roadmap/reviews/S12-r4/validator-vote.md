# S12 round 4: Validator vote (blind third voter)

Source worktree `/Users/makinarocks/smi-h2/sources/validator/955aadaa187243a5914bbd7de806a7d9/tree`, HEAD `4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6` (product files = `47ed054`). Probes are in `OUT/probes/` and ran through `dbtest_lock.sh --managed validator`. The run logs are under `outputs/validator/955aadaa187243a5914bbd7de806a7d9/runs/`. I did not rerun the full suite: the check record and the run log at `47ed054` exist.

Summary: 4 × REAL, all MINOR. No MAJOR and no BLOCKER. C1–C4 have four separate root causes, so there is one instruction for each.

---

## C1: an admitted long date fills the R14 header, so the item's support values become unreadable

**Vote: REAL. Severity: MINOR.** own_repro = true (probe `test_v_c1.py`, runs `validator-20261208090058-73754` and `validator-20261208090124-74629`).

Evidence (literal output):
```text
e80-3000 R14 default 200 21107 selected 4 item_sizes [2951, 2878, 2921, 2103] largest_header_keys [('result_statement', 5298), ...] markers []
admitted-1039785 R1 200 None
admitted-1039785 R9 200 1042404 date unchanged True markers []
admitted-1039785 R5 200 generated
admitted-1039785 R14 default 200 1048307 selected 1 item_sizes [1272] largest_header_keys [('result_statement', 1042083), ('coverage_assessment', 1014), ('executable_profile', 645)] markers ['.selected[0].support_manifest', '.selected[0].evidence']
admitted-1039785 R14 ?limit=1  (same: markers ['.selected[0].support_manifest', '.selected[0].evidence'])
admitted-1039785 R14 ?limit=23 (same)
R13 ?limit=1 200 1044752 items 1 item_sizes [1037] largest_header_keys [('result_statement', 1041564), ...] markers []
```
Cause: `reply.bounded` (`src/smi_review/decisions/reply.py:97`) fits the header to `budget - len(encoded(unreadable(item_code)))`. So it reserves room only for a marker and not for the first item. A header of up to about 1 MiB stays readable, and `_shrink` (line 105) then replaces the item's values.

Severity: AC5's reply-budget rule says "the largest values become unreadable first", and S12-R2-C2 says "one item and the page header must always fit within 1 MiB". Here a 1,042,083-byte header value stays readable, and the item's 987-byte and 796-byte values become unreadable. The input is reachable through the documented R1, but only with a date of about 1 MB. That makes it a rare reachable input in the long-date display class that S12-R2-C1 already accepted as a known issue. So it is MINOR, not MAJOR. The mechanism is new: the item's values become unreadable, not the header values, so it is not a re-report. R13 did not fail at this size (its items are smaller), but it uses the same fitter.

**CORRECTION INSTRUCTION C1**
- Behaviour to reach (binding: AC5 reply-budget bullet "the largest values become unreadable first, and the identity keys of an item stay", S12-R2-C2 "one item and the page header must always fit", S12-R3-B1). On a page that holds items, header values that are larger than the first item's values become unreadable before any value of the first item does. `bounded` keeps the first item whole when making header values unreadable (largest first, never `page` or `next_cursor`) gives enough room. Method (non-binding): in `reply.bounded`, reserve `len(encoded(items[0]))` instead of the marker size when `items` is not empty, then call `_shrink` on the item only when the header cannot shrink further. This is one change in `bounded`. It covers every paged read that uses it (R10, R11, R13, R14, R17). The header value that becomes unreadable keeps the shape's `code` (`shortlist_unreadable` for R14, `comparison_unreadable` for R13). Which header value is replaced (the whole `result_statement`, or only its `time_window`) is non-binding. A deeper shrink needs a contract-owner sentence.
- Failing regression test to commit first: `tests/test_decisions_governed_bounds.py::test_r14_admitted_long_date_keeps_the_first_item_readable`. Input: `build_f12(stack, tmp_path)`; R1 with `fixture.brief(publication_from='2025-01-01T00:00:00.' + '1' * 1_039_785 + '+00:00')` (200); R5 deterministic. Expected: R14 with no query, `?limit=1` and `?limit=23` each give 200 and at most `MIB`. `data.selected[0]['support_manifest']` and `data.selected[0]['evidence']` are lists, `selected[0]` contains no `shortlist_unreadable` marker, and the largest header value (`result_statement` or its date part) is the unreadable value. Control: the E80 3,000-digit date gives no marker in R14, and R9 still returns the 1,039,785-digit date unchanged (S12-R1-C67).
- Scope limits: `reply.bounded` only, plus the test. Do not add a date bound (the round-2 decision S12-R2-C1 has no bound). Do not change R1/R2 admission, `brief_fits`, the cut rule, the `limit` range, the cursor domain or the unreadable codes. The E81, E82 and E90 rows must still pass unchanged.

---

## C2: the client stops rendering when a list arrives as the unreadable value

**Vote: REAL. Severity: MINOR** (synthetic stored tamper only). own_repro = true. Server: `test_v_c2_c4.py::test_v_c2_server`, run `validator-20261208090230-75806`. Client: `v-c2-client.test.mjs` (Node).

Evidence:
```text
C2 R9 after reason tamper 200 interpretations {'state': 'unreadable', 'code': 'campaign_brief_unreadable'} count 1 document readable True
{"case":"control","errors":[],"original_input":"Original marketer input","recommendSubmit":true,"unreadableNodes":0}
{"case":"marker","errors":["TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"],"original_input":"Original marketer input","recommendSubmit":false,"unreadableNodes":0}
```
The tamper is `UPDATE campaign_criteria_interpretations SET reason=repeat('x',1200000)`. R9 then returns 200 with `interpretations` as the marker. The interpretation screen (`decision-briefs.mjs:362`, `renderList`) iterates that object and throws before `renderActions` (line 486) runs. The recommend action therefore never appears, and no unreadable text is shown. `decision-results.mjs:373` (`item.support_ids ?? []`) has the same unguarded loop. I rely on the hunter's renderer probe for the R14 instance (no own R14 run).

Severity: AC5/S12-R3-B1 say the read "shows that item or object as unreadable in the same shape as other unreadable stored values". AC13 requires the interpretation screen and its recommend action. Today the client neither shows the unreadable text nor keeps the actions. This is reachable only through an SQL tamper, because no command admits a stored reason or support list that large. Synthetic input is MINOR at most.

**CORRECTION INSTRUCTION C2** (class: every client loop over an S12 list that the reply budget can replace with the unreadable value)
- Behaviour to reach (binding: AC5 reply-budget bullet, AC13 screens, AC14 "one key for each unreadable code"). When an S12 read gives `{"state": "unreadable", "code": …}` where a list is expected, the screen shows `codeText(UNREADABLE_TEXT, code)` with `data-unreadable` and renders every other value and action of the read. Required layers: `renderList` and `loadHistory` in `src/smi_review/static/client/decision-briefs.mjs` (R9 `interpretations`, lines 362–363 and 375 for R17 `interpretations`), and the R14 `support_ids` loop in `src/smi_review/static/client/decision-results.mjs:373`. Use `Array.isArray` before iterating. Non-binding audit of the same `?? []` pattern: `decision-briefs.mjs:299` (criteria), `decision-results.mjs:205` (judgment `support_ids`), `:436` (coverage `reasons`).
- Failing regression test to commit first: `tests/client/decisions.test.mjs` → `an unreadable interpretations list shows the unreadable text and keeps the actions`. Input: the `brief({interpretations: {state: 'unreadable', code: 'campaign_brief_unreadable'}})` route with `heads(1, 0)` at `?view=interpretation&campaign=C&brief=B`. Expected: no thrown error, one `[data-unreadable]` node with `UNREADABLE_TEXT`'s text for `campaign_brief_unreadable`, and `[data-submit="recommend"]` present. A second case: an R14 page whose `selected[0].support_ids` is `{state: 'unreadable', code: 'shortlist_unreadable'}` renders the item and the pager with no error.
- Scope limits: client modules and client tests only. No server, reply-budget, catalog-key or `REASON_TEXT` change (`UNREADABLE_TEXT` already maps the codes). Do not add text for `candidate_identity_unreadable` (known issue S12-R3-C11).

---

## C3: an R8 refusal for a blocked interpretation leaves a regeneration request row

**Vote: REAL. Severity: MINOR.** PRE-EXISTING (owner order). own_repro = true (probe `test_v_c3.py`, run `validator-20261208090000-71216`).

Evidence:
```text
R3 200 blocked model_route_unavailable
R5 control 400 criteria_interpretation_not_executable changed []
R8 blocked 400 invalid_request criteria_interpretation_not_executable changed ['campaign_regeneration_requests']
rows [{'request_id': 'a2091662-…', 'outcome': None}]
R15 200 actions [{'request_id': 'a2091662-…', …, 'outcome': None}] 1 ['accept_regeneration']
R8 same id corrected 409 campaign_regeneration_request_conflict
R8 new id 200 {'status': 'generated', …}
```
`Commands.accept` (`commands.py:358`) checks the request owner and the heads, then calls `regenerate`. `regenerate` commits the `campaign_regeneration_requests` INSERT (`src/smi_tasks/campaigns/__init__.py:229-232`) before `recommend_with_disposition` refuses the interpretation. The R5 control with the same interpretation writes nothing. The R8 refusal leaves a row with a null outcome. R15 lists it as an action, and the request ID stays held (a corrected body with the same ID is 409).

Severity: E41 says "Each 400/403/409 command refusal … Table contents byte-identical before and after". This 400 changes one table. The input is real (public R1/R3/R8 with no tamper). It is rare, because R15 and the offer screen list only succeeded interpretations of the current brief (AC8, S12-R3-B3), so a blocked ID needs a hand-made request. The effect is one stray action entry with no data loss. Wrong result on a rare reachable input: MINOR.

**CORRECTION INSTRUCTION C3**
- Behaviour to reach (binding: E41, AC1 "the named succeeded interpretation of the same current brief", AC3 reason `criteria_interpretation_not_executable`). A new R8 request (not a replay) whose `interpretation_id` is not null is refused before the owner records the request. Refuse it when the interpretation is unknown, belongs to another campaign or brief, or is not `succeeded`. The refusal is 400 `invalid_request`, reason `criteria_interpretation_not_executable`, and `snapshot(db)` is unchanged. An unknown ID gives 404 `criteria_interpretation_not_found`; that status is non-binding under E41, but the same check makes it write nothing. Method (binding as a method): in `Commands.accept` (`src/smi_review/decisions/commands.py`), in the `if not replay:` branch after the head checks, read the interpretation with `self.w.campaigns.read_interpretation(interpretation_id, reviewer)` (exists: `CampaignStore.read_interpretation`, `src/smi_campaigns/store.py:160`) through `owner_call`. Apply the same predicate as `store.py:305-306` (`campaign_id`, `brief_id == command['brief_id']`, `status == 'succeeded'`), and raise `invalid('criteria_interpretation_not_executable')`. Do not change the owner's persist-first order (`src/smi_tasks/campaigns/AGENTS.md`: "Persist its exact body/actors and fresh server-owned recommendation identity before assessment").
- Failing regression test to commit first: `tests/test_decisions_regeneration.py::test_e41_r8_refusal_for_a_blocked_interpretation_writes_no_row`. Input: the `offered` fixture, then R3 with no model configuration (receipt `blocked`), then `snapshot(fixture.db)`, then R8 with `payload={'interpretation_id': <blocked id>}` and `heads(1, 1)`. Expected: 400, `error.code == 'invalid_request'`, `error.reason == 'criteria_interpretation_not_executable'`, the snapshot unchanged, `counts(...)['campaign_regeneration_requests'] == 0`, and R15 `actions == []`. Control: the same request ID with `interpretation_id: None` then gives 200 `generated`.
- Scope limits: the R8 adapter only. Make no owner (`CampaignRecommendations.regenerate`) change, no reason or registry change and no replay-path change (a replay of a saved request still reopens its outcome first). Rows that already exist stay. The equivalent check on R4/R5 already writes nothing (control).

---

## C4: a stored JSONB decimal that overflows to infinity makes R9 answer 503

**Vote: REAL. Severity: MINOR** (synthetic stored tamper only). PRE-EXISTING decoder. own_repro = true (probe `test_v_c2_c4.py::test_v_c4`, run `validator-20261208090230-75806`).

Evidence:
```text
C4 document {context,budget} 999..9.1 R9 503 unavailable None
   S10 campaign read 503 unavailable
C4 document {context,budget} -99..9.1 R9 503 unavailable None
C4 executable_profile {criteria,0,importance} 999..9.1 R9 503 unavailable None
C4 document {context,budget} 999..999 R9 200 None None readable      (control: 400-digit integer)
```
`_decode` (`src/smi_campaigns/reads.py:54-62`) accepts the `inf` that `json.loads` gives for `9`×400 + `.1`. `encoded(..., allow_nan=False)` then raises in `reply._shrink`. The S10 campaign read gives 503 on the same value, so the decoder defect existed before S12, and S12's R9 exposes it.

Severity: AC5 (stored values) says a value the loader cannot represent is unreadable, and "the read then returns 200 and puts `{"state": "unreadable", "code": <code>}` in place of the whole stored value". Here R9 answers 503. This is reachable only through an SQL tamper (no command writes a non-finite number), so it is MINOR at most. It differs from S12-R2-C4 (native loaders of R13/R14/R15) and S12-R2-C5 (wrong-type leaves that stay readable).

**CORRECTION INSTRUCTION C4**
- Behaviour to reach (binding: AC5 stored-values bullet, E24/E79 "each read 200, never 503"). A stored JSON value that holds a number that decodes to a non-finite float is unreadable: R9 answers 200 with `campaign_brief_unreadable` in place of the whole `document` or `executable_profile`, and the other `data` keys equal the untampered read. Method (non-binding detail): in `_decode` (`src/smi_campaigns/reads.py`), pass `json.loads(raw, parse_float=…)` with a parser that raises `ValueError` for a non-finite result (and `parse_constant` that raises), so the existing `except` returns `_UNREADABLE`. This is one change in the shared decoder, and it also fixes the S10 overview read.
- Failing regression test to commit first: `tests/test_decisions_history.py::test_r9_overflowing_stored_decimal_is_unreadable`. Input: `build_f12`, R1 W1. Then three separate tampers, each followed by a restore: `campaign_briefs.document` at `{context,budget}` set to `'9'*400 + '.1'`, the same value with a leading `-`, and `campaign_briefs.executable_profile` at `{criteria,0,importance}` set to `'9'*400 + '.1'`. Expected: R9 200, `data.document` (or `data.executable_profile`) == `{"state": "unreadable", "code": "campaign_brief_unreadable"}`, and the other keys equal the untampered read. Control: a 400-digit integer at `{context,budget}` stays 200 and readable.
- Scope limits: `_decode` only. Do not change the native owner loaders of R13/R14/R15 (known issue S12-R2-C4), the wrong-type rule (S12-R2-C5), `encoded`, or the reply budget. Integers that fit stay readable (E79/E23 controls unchanged).

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
