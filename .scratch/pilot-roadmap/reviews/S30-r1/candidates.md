# S30 round 1 candidates

Nine merged candidates from four fresh lenses. No votes are stored in this file. Reproductions preserve the hunters’ commands and literal outputs. Stored-damage-only and mutant-only inputs are capped at MINOR. Baseline source artifacts contain the required git show checks.

## C1 — Below-receipt-floor LR1 answers still replace visible campaign data

- Lenses: L1
- Class tag: spec-intent / composition-order
- Proposed severity: MAJOR
- PRE-EXISTING: no
- Baseline check: `git show e55f11b819a1cb3c94ef3bdf931d0ca009f772c8:src/smi_review/static/client/learning.mjs` exits 128: the file does not exist at the ticket base. The P1 screen is new.
- Scope/decided check: S30-only. No decided item permits this behavior; no prior decided finding is being reopened.

- Class: spec-intent / composition-order (C6.12, C6.13).
- Locations: `src/smi_review/static/client/learning.mjs:635` and `:559`.
- Expected: contract AC16 R5 and E102 require an LR1 read numbered below the pending receipt floor to change no fact except its own end. AC19 also requires older responses to leave the newer state intact.
- Actual: `reduceLearning(...loaded...)` refuses the below-floor answer, but the screen separately assigns that answer to `main.data` using only `shownSeq`. A request sent before a receipt can therefore replace the visible brief, shortlist rows, counts and plan defaults while the receipt's LR1 request remains in flight. This splits the visible context from the reducer context. The same bypass exists in both the freshness `onShow` and the direct receipt-read `answer` path.
- Reproduction input is real: ordinary P1 plan/note saves and focus revalidation, with delayed HTTP answers. The probe uses the committed real-response recording and the real client/API/freshness modules; the changed shortlist revision is a value producible by another saved shortlist. No malformed response shape is required.
- Probe: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-L1-client.mjs`
- Literal output:

```text
LR1 calls after receipt: 3
Revision 77 before older read: false
Revision 77 after older read: true
two receipts LR1 calls: 3
Revision 77 from first receipt below second receipt floor: true
```

The first sequence sends LR1 #2 on focus, receives a plan receipt that starts LR1 #3, then answers #2 before #3. The second receives a plan receipt starting #2 and a note receipt starting #3, then answers #2 before #3. Both visibly apply the answer that R5 rejects. The existing E152 screen test covers only an old answer after a newer answer has already applied; `node --test tests/client/learning.test.mjs` still passes all 22 tests.

## C2 — Pending pre-receipt history reads swallow the receipt first-page refresh

- Lenses: L3
- Class tag: composition-order
- Proposed severity: BLOCKER
- PRE-EXISTING: no
- Baseline check: `git show e55f11b819a1cb3c94ef3bdf931d0ca009f772c8:src/smi_review/static/client/learning.mjs` exits 128: the file does not exist at the ticket base. The P1 screen is new.
- Scope/decided check: S30-only. No decided item permits this behavior; no prior decided finding is being reopened.

- Class: composition-order
- Location: `src/smi_review/static/client/learning.mjs:587` (common LR2/LR3/LR4 receipt effect; callers at `learning-form.mjs:336`–`:365`).
- Expected: contract AC16 R4 says that a plan/note receipt starts exactly one LR1 read and one first-page LR2/LR3 read, and an export receipt starts exactly one LR1 and one LR4 read with `campaign`. AC19 permits these receipt reads outside freshness keys. E124 and E195 require the corresponding new URL requests after a receipt. This must still hold when a timer/focus revalidation started before the command receipt is pending.
- Actual: the receipt effect drops later pages but calls the first page's existing freshness handle `refresh('explicit')`. `freshness.mjs:77`–`:78` returns the already pending request instead of starting or queuing another read. Thus a pre-command history snapshot supplies the post-receipt history, zero new first-page requests start, and the just-saved plan, note or packet stays absent after the screen settles. The draft has already ended on a successful save, so the saved text also disappears from the form while its history remains stale. A later focus/timer can recover it; the promised receipt refresh itself never happens.
- Real or synthetic: real reachable timing. A documented P1 save/export can finish while a focus/timer history request is in flight. The reproduction runs the real screen, API client, freshness controller and reducer, using the committed PostgreSQL response recording as the server fixture. It changes only valid values (head/receipt version 3, the appended record ID and text, and the count) to model the documented next save. It is not a damaged-row-only or invalid-shape input.
- Reproduction artifact: `l3-refresh-probe.mjs` in this output directory. It opens the campaign from the recording, fires focus, delays the second first-page history response, submits one command, and then releases the old response. A fresh response containing the saved item is available to the server fixture if a third GET is made. The unchanged third-GET count shows that it never is.

Command:

```text
node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/l3-refresh-probe.mjs
```

Literal output:

```text
{"form":"plan","history_reads_before_receipt":2,"history_reads_after_receipt":2,"commands":1}
{"form":"plan","history_reads_after_old_answer":2,"saved_item_visible":false}
{"form":"note","history_reads_before_receipt":2,"history_reads_after_receipt":2,"commands":1}
{"form":"note","history_reads_after_old_answer":2,"saved_item_visible":false}
{"form":"export","history_reads_before_receipt":2,"history_reads_after_receipt":2,"commands":1}
{"form":"export","history_reads_after_old_answer":2,"saved_item_visible":false}
```

- Every instance: plan receipt → LR2; note receipt → LR3; each `export:<shortlist_id>` receipt → campaign-filtered LR4. All use the common effect at line 587. The common receipt handler also reaches it for `duplicate` receipts. LR1 is sent directly at line 581 and is unaffected by this particular coalescing defect.
- Base comparison: `learning.mjs` and the P1 receipt effect do not exist at ticket base `e55f11b819a1cb3c94ef3bdf931d0ca009f772c8`; this is S30 behavior, not a pre-existing defect.
- Decided-list check: no decided point permits skipping the receipt read when an older read is pending. S30-G41 concerns dropping later list pages and does not permit the first-page request to be omitted. This does not re-report the known E179 lock defect.

## C3 — Finite out-of-range stored times bypass tolerant reads and LC3 replay

- Lenses: L1, L2
- Class tag: hostile-input / spec-intent
- Proposed severity: MINOR
- PRE-EXISTING: yes
- Baseline check: `git show` of both owner store files succeeded. At base planning/store.py:114-115 fetched raw times and :136/:140 called isoformat; quality/store.py:130/:156/:162/:168/:194/:216 fetched or formatted raw packet/record times. The same damaged stored timestamps fail owner reads at base. New LR2–LR5 paths and new tolerant-fetch promises extend the existing failure. See base-src_smi_campaigns_planning_store.py.txt and base-src_smi_review_quality_store.py.txt.
- Scope/decided check: S30-only. No decided item permits this behavior; no prior decided finding is being reopened.

### Shared reproduction prefix (verbatim from L2 report)

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider
```

Append the named probe path in this output directory, as described below. These are observation probes: a passing runner does not mean contract behavior passed.

- Class: `hostile-input` (C3.7).
- Locations: `src/smi_campaigns/planning/store.py:279`, `:309`; `src/smi_review/quality/store.py:29`, `:31`.
- Expected: AC11 says a damaged note time or packet/record value has the unreadable marker at its leaf, HTTP 200, never 503. QO4 applies the tolerant fetch to every packet and record fetch, including replay and CLI read. C3.7 explicitly lists year 10000, 1 BC and out-of-range UTC conversions. Exact LC3 replay must give `duplicate` under AC11/AC12.
- Actual: `isfinite()` permits finite timestamps that psycopg cannot decode. The driver raises before `_instant` can mark the leaf. LR2, LR3, LR4 and LR5 return 503 `unavailable`; LC3 exact replay also returns 503; the quality owner/CLI read raises `DataError`.
- Reproduction: run the prefix above with `/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/l2_probe.py`, then `l2_confirm.py`. The former stores three PostgreSQL values independently in each of the four affected columns and reads each real route. Literal output:

```text
TIME measurement_plan_revisions recorded_at 10000-01-01 00:00:00+00 => 503 unavailable
TIME measurement_plan_revisions recorded_at 0001-01-01 00:00:00+00 BC => 503 unavailable
TIME measurement_plan_revisions recorded_at 9999-12-31 23:59:59-05 => 503 unavailable
TIME decision_note_revisions recorded_at 10000-01-01 00:00:00+00 => 503 unavailable
TIME decision_note_revisions recorded_at 0001-01-01 00:00:00+00 BC => 503 unavailable
TIME decision_note_revisions recorded_at 9999-12-31 23:59:59-05 => 503 unavailable
TIME operational_review_packets exported_at 10000-01-01 00:00:00+00 => 503 unavailable
TIME operational_review_packets exported_at 0001-01-01 00:00:00+00 BC => 503 unavailable
TIME operational_review_packets exported_at 9999-12-31 23:59:59-05 => 503 unavailable
TIME operational_review_packets exported_at 10000-01-01 00:00:00+00 => 503 unavailable
TIME operational_review_packets exported_at 0001-01-01 00:00:00+00 BC => 503 unavailable
TIME operational_review_packets exported_at 9999-12-31 23:59:59-05 => 503 unavailable
TIME operational_review_records recorded_at 10000-01-01 00:00:00+00 => 503 unavailable
TIME operational_review_records recorded_at 0001-01-01 00:00:00+00 BC => 503 unavailable
TIME operational_review_records recorded_at 9999-12-31 23:59:59-05 => 503 unavailable
PACKET replay out-of-range time => 503
OWNER read out-of-range time => DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
```

The repeated packet lines are LR4 followed by LR5. All instances of the class in the S30 fetches: plan `recorded_at`, note `recorded_at`, packet `exported_at` and record `recorded_at`. `_PACKET` is shared by `export`, `export_with_disposition`/LC3 replay, `record`, `read` and `preview`; `_RECORDS` is shared by `_read` and thus by owner read/export/record/preview. The real probes cover all four columns and all LR2–LR5 routes, plus LC3 replay and the quality owner read.

- Class: hostile-input / spec-intent (C3.7).
- Locations and all S30 instances: `src/smi_campaigns/planning/store.py:279` (plan time), `:309` (note time); `src/smi_review/quality/store.py:30` (packet time used by reads and saved-request replay), `:32` (record time), and `:391` (LR4 packet time).
- Expected: AC11 requires HTTP 200 and a marker at the damaged time leaf, never 503; LC3 exact replay over damaged packet columns must remain 200 `duplicate`. The authorized edge-case catalog C3.7 explicitly includes year 10000 and 1 BC as stored-time damage cases.
- Actual: `CASE WHEN isfinite(time) THEN time END` excludes infinities but still passes year 10000 to psycopg's datetime decoder. Every checked P1 read returns 503 `unavailable`, reason null. The saved LC3 request fetch also decodes `exported_at`, so an exact replay is refused with 503 instead of returning its duplicate receipt.
- Input classification: synthetic SQL damage only. Each plan, note, packet and record is first written by the real documented owners; the probe then changes only the relevant stored time to `10000-01-01 00:00:00+00`.
- Probe commands (source cwd):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/test_L1_owner_probe.py::test_finite_timestamps
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/test_L1_owner_probe.py::test_record_damage
```

- Literal behavioral output from the two serial managed runs (the first was run together with the passing deep-catalog control):

```text
measurement_plan_revisions plans status 503 reason None
decision_note_revisions notes status 503 reason None
operational_review_packets packets status 503 reason None
operational_review_packets 1ca43fd5-6f8a-4dd3-9276-5a1961829c82 status 503 reason None
record time status 503 reason None
LC3 exact replay time status 503 reason None
```

Run logs: `/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/runs/review-20261225194501-24309/stdout.log` and `/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/runs/review-20261225194540-25293/stdout.log`.

## C4 — Incomplete stored review validation permits crashes, malformed leaves and wrong counts

- Lenses: L1, L2
- Class tag: hostile-input / spec-intent
- Proposed severity: MINOR
- PRE-EXISTING: yes
- Baseline check: `git show` of quality/store.py succeeded. Base :158-159 passed raw body to assessment, :165 returned raw body, :167-168 returned raw attribution, :173-175 derived counts without the new validators. Missing or damaged review data therefore already failed or escaped the owner read; LR5 and its tolerant-marker contract are new. See base-src_smi_review_quality_store.py.txt.
- Scope/decided check: S30-only. No decided item permits this behavior; no prior decided finding is being reopened.

### Shared reproduction prefix (verbatim from L2 report)

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider
```

Append the named probe path in this output directory, as described below. These are observation probes: a passing runner does not mean contract behavior passed.

- Class: `hostile-input` (C3.5, C3.7).
- Locations: `src/smi_review/quality/store.py:64`, `:255`, `:260`; `src/smi_review/learning_reads.py:359`, `:380`.
- Expected: AC11/QO4 require a damaged record body or attribution to be represented by unreadable markers and HTTP 200. AC10 says a missing review must not give `recorded` for an item it does not cover. AC9/E86 require denominators/counts to become unreadable when the stored reviewed-ID list is damaged.
- Actual: `_body` checks only some keys with `.get()`, then returns the original object to `assessment`, which indexes keys it did not validate. Missing `marketer_usefulness`, or a missing `correction` on a material-error item, gives LR5 503. Other malformed leaves are returned unchanged. A body with two entries naming the same member gives `translation_assisted: recorded` and `countable: 2` even though it covers only one of two selected members. Attribution dictionaries are accepted without field checks; `_record` counts `[null]` as one reviewed item although the owner correctly marks `denominators.submitted` unreadable.
- Reproduction: run the shared prefix with `l2_confirm.py` and `l2_matrix.py`. Both reset body/attribution from a real producer's originals before each case. Literal relevant output (the item UUID in the body lines is the real producer's generated ID):

```text
BODY missing marketer_usefulness => status 503 items null
BODY missing correction on material error => status 503 items null
ATTRIBUTION reviewer => status 200 leaf [] submitted 2
ATTRIBUTION reviewed_at => status 200 leaf 100 submitted 2
ATTRIBUTION method_version => status 200 leaf {} submitted 2
ATTRIBUTION translators => status 200 leaf 7 submitted 2
ATTRIBUTION reviewed_item_ids => status 200 leaf 1 submitted {"state": "unreadable", "code": "learning_value_unreadable"}
DUPLICATE membership body => 200 quality recorded countable 2
```

The same probe independently puts a number in `items[].translation`, a number in `items[].translator`, an object in `items[].error`, a list in `items[].ambiguity`, and null in `items[].item_id`; every LR5 returns 200 with the original wrong-type value instead of a marker. The `l2_confirm.py` output includes those complete items. For example, its literal translation case is:

```text
BODY translation number => status 200 items {"item_id": "7a67d161-45a8-4895-823b-eccaec0840a8", "translation": 999, "translator": {"kind": "automation", "actor_id": "synthetic-translator", "model_version": "synthetic-model-v1", "method_version": "synthetic-translation-v1"}, "error": null, "ambiguity": "Synthetic ambiguity."}
```

All found instances: the two missing-key crash cases; unvalidated body fields `item_id`, `translation`, `translator`, `ambiguity`, `error`; duplicate reviewed membership; attribution `reviewer`, `reviewed_at`, `method_version`, `translators`; and the inconsistent `reviewed_item_count` derived from malformed `reviewed_item_ids`. These flow through the one shared `_read` used by owner `read`, `export`, `record` and `preview`, then LR5's `packet_data`/`_record`. This is one incomplete stored-record validation class, not a request-parser finding.

- Class: hostile-input / spec-intent (C3.5, C3.7).
- Location: `src/smi_review/quality/store.py:68`–`:72`.
- Expected: contract AC11/QO4 and E86/E90 require a damaged review body to become marker leaves, with LR5 HTTP 200 and the CLI read returning successfully.
- Actual: `_body` reads `body.get('marketer_usefulness')`, treats the missing field as the valid null value and returns the body as readable. `_read` then calls `records.assessment`, which indexes `body['marketer_usefulness']` and raises `KeyError`. LR5 returns 503 `unavailable`, reason null instead of its packet and unreadable review marker.
- Input classification: synthetic SQL damage only. The real owner exports the packet and records a valid review, then the probe executes `UPDATE operational_review_records SET body=body-'marketer_usefulness'`.
- Reproduction: the `test_record_damage` managed command above. Literal output:

```text
missing body marketer_usefulness status 503 reason None
```

- All instances found: the single `_body` validation path is shared by `_read`, so `preview`/LR5 and the owner `read`, `record` and `export` projections all encounter the same malformed body. The executable probe demonstrates LR5; no source file was modified.

## C5 — The checker never dispatches the planning_reference_mismatch e3 reason

- Lenses: L1
- Class tag: test-gap
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: `git show e55f11b819a1cb3c94ef3bdf931d0ca009f772c8:tests/client/learning-form-check.mjs` exits 128; the model checker is new.
- Scope/decided check: S30-only. No decided item permits this behavior; no prior decided finding is being reopened.

- Class: test-gap (C6.13).
- Locations: `tests/client/learning-form-check.mjs:86` and `:421`; the one-shot mapping table at `:470` does not dispatch its answers through the reducer.
- Expected: the authorized C6.13 rule requires the checker alphabet to hold each reason of every interface event, with a named mutation for each; AC17 requires its oracle/world to exercise the AC16 rules and each fact end. AC16 e3 explicitly names three reasons, including `planning_reference_mismatch`.
- Actual: note-owner transitions produce only a version conflict or `decision_note_support_unavailable`; injected refusals are only `invalid_learning_payload` and `shortlist_not_found`. The `LEARNING_ROWS` table includes `planning_reference_mismatch`, but checks only `learningEvent`'s mapping and never applies that reason to an in-flight note. Removing exactly that one reason from `NOTE_CLEARING_REASONS` leaves all 452,246 checked states and 2,085,944 transitions green even though the mutated reducer retains copied note text after the named e3 refusal.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-L1-checker.mjs` loads an in-memory mutant; it writes no source. Literal output:

```text
{"states":452246,"transitions":2085944,"depth":8,"exhausted":true,"violations":{}}
mutant note text after e3 reason: Copied source prose
```

- Classification: the changed reducer is synthetic test input. The refused event and text-clearing rule are explicitly real contract inputs. This finding is limited to the promised checker coverage, not a claim that the current unmutated reducer mishandles that reason: the current direct E101 unit/screen tests do cover it.
- All instances found of this particular e3 reason gap: `planning_reference_mismatch` on note `conflict`/`refused` answers. The other two e3 reasons are reachable in the checker world.

## C6 — Text and ID display leaves accept finite numbers as readable text

- Lenses: L2
- Class tag: hostile-input / registry-drift
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: `git show e55f11b819a1cb3c94ef3bdf931d0ca009f772c8:src/smi_review/static/client/learning-display.mjs` exits 128; this display schema is new.
- Scope/decided check: S30-only. No decided item permits this behavior; no prior decided finding is being reopened.

- Class: `hostile-input` (C3.5; C5.6 display totality).
- Locations: `src/smi_review/static/client/learning-display.mjs:42`, `:44`, `:64`.
- Expected: AC15/E129 say a wrong JSON type at each schema leaf has the unreadable catalog text. The schema declares ID leaves and text leaves separately from count/version leaves. E139 also restricts numbers outside user-supplied text to defined count/version/time places.
- Actual: ID, TEXT and FACT all wrap shared `DATA`, which accepts any finite number. All 64 text/ID leaves render numeric `999` verbatim in both EN and KO. This also composes with the real LR5 path in finding 2: a stored translation changed to number 999 reaches the client as number 999 and displays as text `999`.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/l2_display.mjs
```

Literal output starts with `en wrong-type numeric leaves rendered as 999: 64` and, after the list, `ko wrong-type numeric leaves rendered as 999: 64`. The complete instance list is the same in each locale:

```text
campaign.campaign_id
campaign.brief.brief_id
campaign.brief.objective
campaign.brief.product_ids[]
campaign.shortlists[].shortlist_id
campaign.shortlists[].brief_id
campaign.shortlists[].method_version
plan.plan_id
plan.brief_id
plan.shortlist_id
plan.outcomes
plan.document.objective
plan.document.outcome_definition
plan.document.intended_source
plan.document.source_owner
plan.document.listing
plan.document.currency
plan.document.period
plan.document.baseline
plan.document.matching_approach
plan.document.attribution_assumptions
plan.document.product_ids[]
plan.document.gaps[]
plan.recorded_by
note.note_id
note.shortlist_id
note.text
note.support_ids[]
note.recorded_by
packetSummary.packet_id
packetSummary.result_id
packetSummary.campaign_id
packetSummary.exported_by
packet.packet_id
packet.rubric
packet.result_id
packet.exported_by
packet.membership[]
packet.records[].record_id
packet.records[].reviewer
packet.records[].method_version
packet.records[].translators[].actor_id
packet.records[].translators[].model_version
packet.records[].translators[].method_version
packet.review_items[].item_id
packet.review_items[].translation
packet.review_items[].translator.actor_id
packet.review_items[].translator.model_version
packet.review_items[].translator.method_version
packet.review_items[].ambiguity
packet.review_items[].error
packet.review_items[].correction
packet.sources[].observation_id
packet.sources[].texts[].support_id
packet.sources[].texts[].original_text
packet.truncated_fields[]
receipt.plan_id
receipt.note_id
receipt.packet_id
campaignRow.campaign_id
campaignRow.owner_id
campaignRow.objective
campaignRow.brand_id
campaignRow.target_market
```

## C7 — PO2 fails to translate three unreadable-catalog validation codes

- Lenses: L2
- Class tag: hostile-input
- Proposed severity: MINOR
- PRE-EXISTING: yes
- Baseline check: `git show` of planning/store.py succeeded. Base :73 called knowledge.catalog directly without a stored-state error mapping, so these same catalog errors already escaped the owner save_plan call. The explicit PO2 translation boundary and LC1 API are new. See base-src_smi_campaigns_planning_store.py.txt.
- Scope/decided check: S30-only. No decided item permits this behavior; no prior decided finding is being reopened.

### Shared reproduction prefix (verbatim from L2 report)

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider
```

Append the named probe path in this output directory, as described below. These are observation probes: a passing runner does not mean contract behavior passed.

- Class: `hostile-input` (C3.7).
- Location: `src/smi_campaigns/planning/store.py:154`.
- Expected: AC6/AC11/PO2 require a stored catalog document the owner cannot read to produce 409 `learning_state_unreadable` and no plan row. The interface section explicitly says “a catalog document that does not have the read shape” raises `planning_state_unreadable`; another unrelated `EvidenceError` passes unchanged.
- Actual: the handler translates only `knowledge_catalog_not_found` and codes starting `invalid_catalog`. `Catalog.from_document` has three additional validation error codes for unreadable documents: `unsupported_catalog_version`, `duplicate_catalog_reference` and `catalog_brand_not_found`. Those escape and become 503 `unavailable`, reason null.
- Reproduction: run the shared prefix with `l2_matrix.py`. It reads the producer-created catalog as text, independently changes only its version to `v2`, duplicates its first brand entry, or changes one product's brand to a missing brand, then sends a valid real LC1 at head 0. Literal output:

```text
CATALOG deep10000 => 409 learning_state_unreadable
CATALOG missing_object => 409 learning_state_unreadable
CATALOG unsupported_version => 503 None
CATALOG duplicate_brand => 503 None
CATALOG unknown_product_brand => 503 None
```

The first two are controls. All instances of this error-code class in the catalog validator are the three codes above; duplicate reference applies to each of the `brands`, `products` and `topics` groups. The wrong boundary is shared by direct `CampaignPlanning.save_plan` and LC1; LC1 was exercised.

## C8 — Preview documentation overstates the 2,000-code-point text cut

- Lenses: L4
- Class tag: doc-drift
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: The ADR does not exist at the ticket base (git show exit 128). The P1 preview section and 2,000-code-point claim are absent from base docs/user-guide.md. See the recorded git show artifacts.
- Scope/decided check: S30-only. No decided item permits the inaccurate scope of this cut.

- Class: `doc-drift` (C4.2, C4.8).
- File/line and all instances: `docs/adr/0027-p1-packet-preview-without-browser-review-records.md:29`; `docs/user-guide.md:1301`.
- Expected: AC23 requires the installed behavior in the docs. AC9 and `docs/evaluation.md:166` specify the cut for exactly `original_text`, `translation`, `error` and `correction`. The ADR says “A text above 2,000 code points is cut”, and the guide repeats the unrestricted claim.
- Actual: `src/smi_review/learning_reads.py:382` forwards `review_items[].ambiguity` unchanged, while only the four named fields use `_cut` (`:379-385`, `:392`). A 2,001-character ambiguity remains 2,001 characters and is absent from `truncated_fields`. Record method and translator text fields also pass through unchanged (`:365-366`, `:382`). `quality.records.validate` accepts these lengths (`src/smi_review/quality/records.py:20`, `:49`, `:54-56`). The documentation should name the four fields, as evaluation.md already does.
- Input: **real** — the documented CLI/Python record path admits this review text; the probe calls the real validator and P1 projection in memory, with no database access.
- Reproduction (run from the source cwd; script is an OUT artifact):

```sh
UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/l4-uv-cache PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src uv run --no-project --with 'psycopg[binary]>=3.2,<4' python /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/l4-packet-probe.py
```

Literal output:

```text
valid_record=True
translation_length=2000
ambiguity_length=2001
truncated_fields=['review_items[0].translation']
```

## C9 — The documented conflict recovery omits discarding and recreating the draft

- Lenses: L4
- Class tag: doc-drift
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: The sentence “Read the current history, then save again” and the P1 learning section are absent from base docs/user-guide.md; this instruction is new. See base-docs_user-guide.md.txt.
- Scope/decided check: S30-only. S30-decided.md accepts a stale draft continuing to conflict until discard. New evidence is the contradictory installed guide instruction, not a request to change the accepted reducer behavior.

- Class: `doc-drift` (C4.5, C4.8).
- File/line: `docs/user-guide.md:1095` (step 7).
- Expected: AC23 requires the guide to describe the implementation. AC16 F7 requires the draft's base head to remain fixed while the draft exists. After a version conflict, the guide tells the user: “Read the current history, then save again.” That sequence needs to lead to a recoverable save; the guide must explain the necessary discard/recreate step if that is the accepted model.
- Actual: reading the current context/history, navigating to the index, and returning through Back all retain the draft's original head. `src/smi_review/static/client/learning-form.mjs:387` updates `base_head` only when `draft === null`; the next command still sends `f.base_head` (`:301`, `:306`). Both plan and note resubmits therefore send the same stale head, even with a new request ID, and meet the same owner version check. Discarding the draft and starting again is necessary. Reopening the page with a full page load instead loses the draft, which the guide also does not explain.
- All instances of the actionable guide instruction: `docs/user-guide.md:1095`, covering both plan and note version conflicts. The EN/KO catalog messages (`catalogs.mjs:161-162`, `:4289-4290`) also say to reopen history, but their wording is explicitly prescribed by P57/P58; this finding requests alignment of the guide with the accepted F7 behavior, not a reducer change or a separate finding on the prescribed messages.
- Decided-list overlap/new evidence: `S30-decided.md` already acknowledges that a drafted form with a stale head keeps conflicting until discard. This does **not** re-report that behavior. The new evidence is the contradictory installed recovery instruction at `docs/user-guide.md:1095`, reproduced through the real mounted screen for both form kinds, including current reads and navigation/Back.
- Input: **real** — ordinary two-tab version conflict and documented in-app navigation. The probe uses committed real-response shapes, the real screen, reducer, API client and freshness controller; server responses and DOM are the existing test harness stubs.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/l4-probe.mjs
```

Literal output:

```text
{"form":"plan","read_heads":[0,1,1],"submitted_heads":[0,0],"distinct_request_ids":2,"kept_draft":"Retained draft"}
{"form":"note","read_heads":[0,1,1],"submitted_heads":[0,0],"distinct_request_ids":2,"kept_draft":"Retained draft"}
```
