# S16 round 2 merged candidates

Review HEAD: `a98f08d3d0256daf459d4b1b8ad897703528531b`. Baseline: `b1220cd785d158629ebc7ef236ce2ce43a1cfae5`. OUT in commands means `/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review`.

Eight distinct candidates; no duplicate root causes were merged. Proposed severity is the originating agent's proposal, not a lead vote. The lead performed baseline and decided-list screening only. All accepted C1-C7 are verified FIXED in verify-r1.md; the C numbers below name this round's candidates. No votes are recorded in this file.

Baseline checks are in baseline-checks.md. All eight introduced defects are PRE-EXISTING: no. C7 notes one older user-guide instance separately; the introduced candidate concerns two new statements. No decided finding is repeated without the stated new evidence.

## C1 — Supported-Python damage test has a decoder-dependent failing oracle

- Lens/source: verify.
- Tag: `test-oracle`.
- Proposed severity: **BLOCKER**.
- Input: **real**.
- PRE-EXISTING: **no** (lead git-show check; see baseline-checks.md).
- Decided-list screening: New supported-interpreter failure evidence; not on the decided list. The committed test itself is an ordinary supported check path.

Proposed severity: **BLOCKER** (the normal supported test/check path fails); tag test-oracle / C8.2–4, C7 environment. This is not a partial accepted C2 and has no inherited C2 severity. Real input: an existing committed test and its explicit catalog/contract tamper case, runnable by the ordinary documented pytest path; not a newly invented synthetic-only input.

Location: `tests/test_discovery_damage.py:67` hard-codes each depth-10,000 field as `expected='whole'` on the assertion that the decoder necessarily refuses it. At lines 102–103 it requires both owner reads to replace the whole document. Python requirement is `>=3.12` (`pyproject.toml:5`); the prepared review interpreter is **3.14.9**. Its JSON decoder accepts depth 10,000, so owner document_view returns only the damaged field unreadable and preserves its siblings, matching AC14. The test's implementation-dependent oracle, not the runtime refusal/read behavior, fails in all five document-field instances. Contract E24/E98 and AC14 require damaged fields unreadable; they do not require CPython to fail decoding at depth 10,000.

Reproduction: the managed focused command above. Literal failure excerpt:

```text
>       assert failures == []
E       assert [('timezone',...daily_allow")] == []
E         
E         Left contains 5 more items, first extra item: ('timezone', '[[[[[[[[[[[[[[[[[[[[[[[[', 'whole', 'AssertionError', "assert {'timezone': ...nce': 50, ...} == {'state': 'un...e_unreadable'}\n  \n  Left contains 5 more items:\n  {'daily_allow")
E         Use -v to get more diff

tests/test_discovery_damage.py:113: AssertionError
=========================== short test summary info ============================
FAILED tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable
1 failed, 17 passed, 1 warning in 18.78s
```

Independent no-database owner probe used the prepared interpreter directly with `-B`; for each DOCUMENT_KEYS member it inserted 10,000 nested arrays into that field in raw JSON, then called document_view(marked_loads(raw)):

```sh
/Users/makinarocks/smi-h2/environments/review/d61a7a7daef64a1d9e0e619f2f67a450/bin/python -B OUT/verify-depth-oracle.py
```

```text
Python 3.14.9
timezone whole_unreadable=False field_unreadable=True other_fields_preserved=True
daily_at whole_unreadable=False field_unreadable=True other_fields_preserved=True
lookback_days whole_unreadable=False field_unreadable=True other_fields_preserved=True
daily_allowance whole_unreadable=False field_unreadable=True other_fields_preserved=True
keywords whole_unreadable=False field_unreadable=True other_fields_preserved=True
```

Baseline check:

```text
$ git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:tests/test_discovery_damage.py
fatal: path 'tests/test_discovery_damage.py' exists on disk, but not in 'b1220cd785d158629ebc7ef236ce2ce43a1cfae5'
[exit 128]
```

PRE-EXISTING: **no**. The test is introduced in the reviewed product range. New evidence relative to the staged green run: the actual managed review environment reproduces the supported Python 3.14 decoder difference. No source/test change was made by this reviewer.

Concrete managed reproduction (the referenced focused command):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -p no:cacheprovider tests/test_discovery_damage.py tests/test_discovery_docs.py
```


## C2 — Explicit resend is inert after editing an uncertain save

- Lens/source: verify.
- Tag: `behaviour-change`.
- Proposed severity: **BLOCKER**.
- Input: **real**.
- PRE-EXISTING: **no** (lead git-show check; see baseline-checks.md).
- Decided-list screening: Distinct positive resend availability requirement; the accepted older-read correction remains fixed. E108 blocks a different save, while this trace invokes the retained resend.

Proposed severity: **BLOCKER** (AC11 R3 fails on a real user path); tags C6.12/C8.4. Distinct from accepted C1: the rejected-read recovery class is fixed. No earlier finding severity is inherited.

Binding requirement: AC11 R3 says, **“The screen then offers only `discovery.command.checkSaved` and the resend of the same command (same `request_id` and body).”** S16-G4 says it **“permits a resend with the same request ID.”** A changed new save is correctly blocked while uncertain; an explicit resend is the action promising to repeat the retained command. R7/E75 also explicitly permits editing during an in-flight command.

Expected: with configure_schedule still allowed, explicit resend emits the original cap-50 DC1 with the same request identity/body; the current cap-55 edits stay. Actual: `schedule-form.mjs:165` requires the current form document to equal the uncertain save payload. `schedule-form.mjs:305–306` routes through that gate, so after an edit it emits nothing and retains uncertainty. The screen at `discovery.mjs:220` still offers the resend control. Form fields remain editable (`const disabled` at line 266 depends only on operator role).

Real user path: operator saves settings; the response is lost/unknown; operator edits the allowance (or edits while the save was in flight); operator presses the offered **resend** control. No unusual database damage or provider behavior is required: ordinary failed command transport yields uncertain.

Reproduce from source with `node OUT/verify-explicit-resend.mjs`. Literal output:

```text
{"event":"save","effects":[{"kind":"command","command":"save","requestId":"r1","body":{"request_id":"r1","expected_head":1,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":50,"keywords":[]}}}],"uncertain":null,"editedCap":50}
{"event":"uncertain","effects":[],"uncertain":"r1","editedCap":50}
{"event":"edit","effects":[],"uncertain":"r1","editedCap":55}
{"event":"resend","effects":[],"uncertain":"r1","editedCap":55}
```

All instances: uncertain **save** plus any change to canonical formDocument (allowance/lookback/timezone/time/keyword text, add/remove keyword, invalid integer) through either edit-during-flight then uncertain or uncertain then edit. Uncertain DC2/DC3 do not use the document-equality condition. Loss of configure_schedule is separately allowed to block a resend by R9 and is not this reproduction.

Checker adequacy: `schedule-form-check.mjs:158–165` checks that an emitted command during uncertainty is exact; it has no assertion that an explicit resend actually emits the retained command. Its current default 1,573,463-state run and all mutations pass despite this trace. The R3 mutation tests only the opposite violation (starting a different command), and the ordered-pair probe above checks command safety, not positive availability. Seeing `resend` in the alphabet is consequently insufficient evidence for the whole R3 sentence. The existing state space does include edit/uncertain/resend; this gap is the missing positive assertion, not a depth limitation.

Baseline check: `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:src/smi_review/static/client/schedule-form.mjs` prints:

```text
fatal: path 'src/smi_review/static/client/schedule-form.mjs' exists on disk, but not in 'b1220cd785d158629ebc7ef236ce2ce43a1cfae5'
```

PRE-EXISTING: **no**. No decided item specifically authorizes making the explicit resend inert after editing. E108 blocks a different save while uncertain; this trace requests the retained save itself through the explicit resend action.


## C3 — A reverted in-flight edit is overwritten by the saved-state read

- Lens/source: L1.
- Tag: `spec-intent`.
- Proposed severity: **BLOCKER**.
- Input: **real**.
- PRE-EXISTING: **no** (lead git-show check; see baseline-checks.md).
- Decided-list screening: New R7 edit-preservation evidence with an applied newest read; not the decided rejected-read C1 defect.

- Class: `spec-intent`, `test-gap` (explicit input dropped; catalog C6/C8).
- Severity: **BLOCKER** — AC11 R7 fails on an ordinary operator input.
- Location: `src/smi_review/static/client/schedule-form.mjs:133` (replacement at line 138); checker gap at `tests/client/schedule-form-check.mjs:145`.
- Expected: contract AC11 R7 says “The form is clean only when `edited` equals the stored document of the next DR1 read; an edit made during the command stays.” E75 requires the later edit to remain dirty after DR1. Starting at cap 50, saving 55, then changing the field back to 50 while that command is pending must leave 50 in the form after the saved version reads as 55.
- Actual: `apply()` treats equality with the **previous** stored document as clean. It replaces the post-submission edit with 55 and clears the touched fields. The real screen allows the edit during the command. The read can arrive after an `accepted` or `duplicate` receipt, or through shared revalidation before the receipt.
- Real input: every value is a valid document value; the screen's enabled inputs and save button produce the sequence. No stored-value tampering is involved.
- Decided-list relationship: this is new evidence, not the decided C1 recovery-read finding. Here DR1 is the newest legitimate read and passes the older-read guard. The remaining defect is R7 input preservation, not a value leaking from a rejected recovery read.

Reproduction command (source remains read only):

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l1-probes/revert-during-save.mjs
```

Literal output:

```jsonl
{"field":"daily_allowance","response":"accepted","beforeRead":50,"afterRead":55,"stored":55,"dirty":false}
{"field":"daily_allowance","response":"duplicate","beforeRead":50,"afterRead":55,"stored":55,"dirty":false}
{"field":"lookback_days","response":"accepted","beforeRead":7,"afterRead":8,"stored":8,"dirty":false}
{"field":"lookback_days","response":"duplicate","beforeRead":7,"afterRead":8,"stored":8,"dirty":false}
{"field":"daily_at","response":"accepted","beforeRead":"09:00","afterRead":"10:00","stored":"10:00","dirty":false}
{"field":"daily_at","response":"duplicate","beforeRead":"09:00","afterRead":"10:00","stored":"10:00","dirty":false}
{"field":"keywords[0].key","response":"accepted","beforeRead":"a","afterRead":"b","dirty":false}
{"field":"keywords[0].query","response":"accepted","beforeRead":"aster","afterRead":"changed","dirty":false}
{"field":"keywords[0].subject_ids","response":"accepted","beforeRead":["brand:a"],"afterRead":["brand:b"],"dirty":false}
{"case":"timer before receipt","edited":55,"inFlight":"save","dirty":false}
{"case":"focused committed checker","states":21,"violations":{},"seen":["accepted","editDifferent","editEqual","loaded","localeChanged","navigated","save","withheld"]}
```

Real client confirmation uses `mountDiscovery`, the real shared `createFreshness`, the repository DOM fixture and a delayed command response:

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l1-probes/screen-probes.mjs
```

Relevant literal output:

```jsonl
{"case":"in-flight real form","kind":"save","fieldEnabled":true}
{"case":"reverted while saving","value":"50"}
{"case":"after receipt and DR1","value":"55","edited":55,"stored":55}
```

All instances found: the common `apply()` replacement affects numeric settings, `daily_at`, keyword key/query/subject values and whole keyword-list changes whenever the resulting edited document equals the pre-command document. Both receipt statuses share this path; a newer timer/focus DR1 can also trigger it while the command remains in flight. The committed checker verifies R7 only during the receipt event (lines 145–147), when no value is replaced, and has no post-command-edit oracle for the following `loaded` event. Its focused six-event budget includes both edits, save, accepted and loaded, yet reports no violation. Existing E75 tests use a third value (50 → 9 → 10), so they miss reversion to 50.


## C4 — An unrelated keyword edit hides the stored multiline-subject warning

- Lens/source: L1.
- Tag: `spec-intent`.
- Proposed severity: **MINOR**.
- Input: **real**.
- PRE-EXISTING: **no** (lead git-show check; see baseline-checks.md).
- Decided-list screening: Not on the decided list; E97 expressly admits and requires this warning.

- Class: `spec-intent` (catalog C1/C6).
- Severity: **MINOR** — a required warning disappears on a rare admitted subject value.
- Location: `src/smi_review/static/client/discovery.mjs:307`; coarse touch tracking at `src/smi_review/static/client/schedule-form.mjs:216` and the add/remove keyword handlers.
- Expected: contract AC11 Field round trip and E97 require a stored subject containing U+000A to show `discovery.form.subjectLineBreak`; that subject changes only when its own field is edited. Changing only its query must preserve the subject and its explanatory warning.
- Actual: every keyword edit records the single touched name `keywords`. The renderer suppresses **all rows'** subject-line-break warnings as soon as that name is present. Adding another row hides the existing warning immediately; changing only the query hides it on the next successful shared revalidation, although the original subject still contains its embedded newline.
- Real input: `subject_ids: ["a\nb"]` is admitted by the documented owner `configure` and DC1 rules, and E97 explicitly requires this case. The probe changes only the query or adds a separate row through the real screen.
- Decided-list relationship: no decided finding covers this warning/touch-tracking defect.

Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l1-probes/screen-probes.mjs
```

Relevant literal output:

```jsonl
{"case":"initial stored newline","note":true}
{"case":"add another row","note":false,"originalSubject":["a\nb"]}
{"case":"edit only query then shared revalidation","note":false,"originalSubject":["a\nb"],"query":"changed query"}
```

All instances found: editing any row's key, query or subject field, adding a keyword, and removing a keyword set the global `keywords` touch value. On the next form rebuild, the condition at line 307 suppresses warnings for every remaining row, including untouched subject fields of other rows. A scalar-settings edit alone does not trigger this condition.


## C5 — The unreadable current marker from DR1 crashes form rendering

- Lens/source: L2.
- Tag: `hostile-input`.
- Proposed severity: **MINOR**.
- Input: **synthetic**.
- PRE-EXISTING: **no** (lead git-show check; see baseline-checks.md).
- Decided-list screening: New response-budget parent-marker consumer evidence, distinct from corrected malformed-authority and oversized-document guards. Synthetic-only cap applies.

- Class: `hostile-input` (C3.6/C3.7; stored JSON and response-size interaction).
- Severity: **MINOR**. The reproduction requires a SQL-tampered oversized authority. This is **synthetic input**: ordinary `discovery_authority()` producers write a bounded route snapshot rather than the 1,100,000-character added member used here. The actual DR1 response and downstream client execution are real.
- Location: `src/smi_review/static/client/schedule-form.mjs:61`; consumers at `:71`, `:77`, `:210` / `:212`, and `src/smi_review/static/client/discovery.mjs:282` / `:286`.
- Expected: contract AC10 requires a total screen display for unreadable values, and a settings form plus the other D1 panels. AC14 requires tolerant stored-value reads. The shared reply boundary (`src/smi_review/decisions/reply.py`, `_fit`) explicitly replaces an oversized value with the unreadable marker. A marker produced by that boundary must remain renderable by the D1 consumer.
- Actual: SQL adds an oversized member to a nonempty-route authority. DR1 returns HTTP 200 with `data.current = {"state":"unreadable","code":"schedule_value_unreadable"}`. `storedOf` treats every non-null current as a record and takes its nonexistent `.document`; the form's stored document and edited document become `undefined`. The real `mountDiscovery` renderer then throws from `fieldText`. Later field-error and edit operations also throw.
- New evidence relative to the decided list: this is not the already-corrected malformed-authority projection C3 or oversized-document command guard C2. It uses an intact live-mode authority and the **response budget's parent marker**, then exercises the actual client. Neither decided correction covers this consumer case.

Reproduction files are in `l2-probes/` beside this report. The DB setup/tamper/read probe is `test_l2.py::test_oversized_authority_client_body`; it first saves a normal document through `save_settings`, executes:

```sql
UPDATE keyword_schedule_configurations
SET route_authority=jsonb_build_object('route','x','payload',repeat('a',1100000));
```

and calls real `GET /api/v1/schedules` through `ReviewApp.api`. It saves that exact envelope to `l2-probes/oversized-authority-dr1.json` for the Node consumers.

Exact managed invocation (run `review-20261220003736-76658`):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --confcutdir=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes --basetemp=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/tmp /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/test_l2.py -k 'not first_state'
```

Literal relevant output:

```text
unicode: 16 literal round trips and 4 blanks passed
SQL damage: 5 fields DR1/DR2 200, tick 409, no changes
.oversized authority: 200 current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
.
2 passed, 1 deselected, 3 warnings in 2.59s
```

Run the actual screen with the saved DR1 envelope:

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/screen-marker.mjs
```

Literal output:

```text
mountDiscovery error count: 1
TypeError: Cannot read properties of undefined (reading 'timezone')
    at fieldText (file:///Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/src/smi_review/static/client/schedule-form.mjs:71:66)
    at renderForm (file:///Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/src/smi_review/static/client/discovery.mjs:282:21)
    at dispatch (file:///Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/src/smi_review/static/client/discovery.mjs:150:43)
form edited: undefined
timezone form input count: 1
```

All instances demonstrated: initial form adoption, a clean form's ordinary revalidation, and save-conflict `loadCurrent` recovery all consume `storedOf` and produce the same undefined document. The shared downstream failures are text rendering, integer-error rendering and editing. `current-marker.mjs` runs each through the real reducer exports:

```sh
node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l2-probes/current-marker.mjs
```

```text
public DR1 current: {"state":"unreadable","code":"schedule_value_unreadable"}
form edited: undefined
fieldText: TypeError: Cannot read properties of undefined (reading 'timezone')
fieldErrors: TypeError: Cannot read properties of undefined (reading 'lookback_days')
edit: TypeError: Cannot set properties of undefined (setting 'daily_at')
clean revalidation: TypeError: Cannot read properties of undefined (reading 'timezone')
loadCurrent recovery: TypeError: Cannot read properties of undefined (reading 'timezone')
```


## C6 — Retained Python configure changes its first validation refusal

- Lens/source: L3.
- Tag: `behaviour-change`.
- Proposed severity: **MINOR**.
- Input: **real**.
- PRE-EXISTING: **no** (lead git-show check; see baseline-checks.md).
- Decided-list screening: DC1 error ordering remains decided; this new baseline comparison concerns the separate retained Python configure API, which AC1/E43 says does not change.

- Class: `behaviour-change` (validation ordering); severity: **MINOR**.
- Location: `src/smi_tasks/schedules/__init__.py:212`, reached by `configure` at line 228.
- Expected: contract AC1 says “The owner `configure` does not change”; E43 requires existing `configure` callers' behavior and rows to stay as at the base. With otherwise valid top-level fields, an unknown timezone and an invalid keyword, the baseline public Python `configure` raises `invalid_keyword_schedule_timezone`. The new fixed keyword-before-timezone order is specified for **DC1**, rather than for this retained Python interface.
- Actual: `_validate` now calls `field_valid('keywords', ...)` before checking the timezone, so the same `configure` call raises `invalid_keyword_schedule`. This is a refusal-result regression; neither version writes anything.
- Input: **real**, through the public Python `configure(document, actor, expected_version=...)` documented in `docs/tasks.md:323`. The probe executes the actual baseline and head `configure` and `_validate` functions, with the actor/authority boundary stubbed; refusal occurs before any database access.
- Relationship to decisions: not C1–C7 and not a repeated decided point. S16-G2's DC1 error order is accepted and is not challenged here.
- Baseline: **not pre-existing**. `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:src/smi_tasks/schedules/__init__.py` checks the timezone before iterating the keyword entries. The head moves keyword validation into its preceding `all(field_valid(...))`.
- All instances: the one shared `_validate` ordering at line 212 affects `configure(..., live=False)` and `configure(..., live=True)`. It applies to an unknown timezone combined with any per-keyword failure: item shape, key, query, subject IDs, duplicate key or duplicate normalized query. The top-level keyword type/count and numeric/time failures already precede timezone at the base and are unaffected. DC1 has its own intended parser order; the read predicates consume only validity and are not additional refusal-result instances.
- Reproduction:

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l3-probes/composition.py
```

Literal relevant output (`l3-probes/composition.log`):

```text
configure invalid timezone + invalid key: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure invalid timezone + invalid query: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure invalid timezone + invalid subject_ids: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
```


## C7 — DR3 newest-20 prose misstates running-first instance selection

- Lens/source: L3.
- Tag: `doc-drift`.
- Proposed severity: **MINOR**.
- Input: **real**.
- PRE-EXISTING: **no** (lead git-show check; see baseline-checks.md).
- Decided-list screening: Retained as NEW EVIDENCE ON R1-C7: old-running/new-stopped and 21-running counterexamples to the introduced selection prose. Original instance_count ownership correction is fixed.

- Class: `doc-drift` (stale limit/order prose); severity: **MINOR**.
- Locations: `docs/local-review.md:402`; `src/smi_runtime/AGENTS.md:15`.
- Expected: contract AC2 says DR3 uses the existing `RuntimeStore.health(now)` projection and preserves that owner's keys/behavior. E14 expressly preserves running-first selection. Documents should describe that rule: every running instance first, then the newest other instances to fill the 20-instance target; more than 20 running instances all remain selected (subject to the separately registered response byte budget).
- Actual: both new statements say DR3 shows “the newest 20 instances.” The owner does not select strictly by newest time and does not impose a hard cap of 20: `src/smi_runtime/store.py:148` uses `(running + others)[:max(INSTANCE_LIMIT, len(running))]`. The API delegates to this projection at `src/smi_review/schedule_reads.py:283`.
- Input: **real**, obtainable through repeated/parallel `LocalRuntime.start` calls. `src/smi_runtime/runtime.py:144` holds a lock per generated instance ID, not a global 20-instance limit. A single older running instance plus 20 later stopped instances already contradicts “newest”; 21 concurrently running instances contradict the hard number. The probe executes the actual owner `health` method with stored-row I/O stubbed, without a database connection.
- Relationship to decisions: this is **new evidence beyond C7**. C7's correction correctly moved `instance_count()` to its own read; this finding concerns the separate, retained “newest 20 instances” claim in the corrected sentence. The count ownership finding is not repeated. No change to the established owner selection rule is requested.
- Baseline: the selection rule already existed and is intentionally preserved. The two inaccurate DR3 statements are newly introduced in this range: baseline `docs/local-review.md` has no DR3 row, and baseline `src/smi_runtime/AGENTS.md` has no S16 sentence.
- All instances: the two introduced “newest 20 instances” claims above. `docs/user-guide.md:131` also contains the older “up to 20” wording, although it correctly names running-first ordering; that cap wording is **pre-existing**, not a separate introduced candidate. `git grep -n -E 'newest 20 instances|20 instances|running instances|instance.*limit' -- docs implementation-roadmap src/smi_runtime tests/test_runtime_health.py tests/test_discovery_docs.py` found no other equivalent introduced selection claims.
- Reproduction: the same no-database command above, with literal output:

```text
DR3 owner projection with 21 running instances: instances=21 running=21
DR3 owner projection with 20 newer stopped + 1 older running: instances=20 first=old-running last=new-stopped-18
```


## C8 — DC3 retry documentation promises no work when a retry can create work

- Lens/source: L4.
- Tag: `doc-drift`.
- Proposed severity: **MINOR**.
- Input: **real**.
- PRE-EXISTING: **no** (lead git-show check; see baseline-checks.md).
- Decided-list screening: Retained as NEW EVIDENCE ON R1-C5: identical same-day request before/after due creates work. The exact wording follows a prior correction instruction; both facts are retained for independent intent judgment. Original duplicate-status correction is fixed.

- Class: `doc-drift` (C4.8).
- Severity: **MINOR**.
- Location: `docs/local-review.md:422`; corresponding code: `src/smi_tasks/schedules/__init__.py:493`, `src/smi_tasks/schedules/__init__.py:495`, `src/smi_tasks/schedules/__init__.py:524`, `src/smi_review/schedule_reads.py:302`.
- Input: **real**. An operator sends the documented DC3 request before the configured daily time, then resends the identical body and request ID after that time on the same accounting day. The probe uses public DC1/DC3 routes and owner-built schedule/task fixtures, simulated offline input, real PostgreSQL and an injected clock. No tampered or synthetic-only state is required.

**Expected.** The installed documentation should describe the day-and-keyword uniqueness rule accurately. Contract AC4 says DC3 uses the owner's created IDs and no-occurrence reason; the definitions and E110 distinguish `before_daily_at` from a later tick that creates work. A request ID is required but is not stored. Therefore a same-day retry after a prior `before_daily_at` result can create the newly due occurrence. Only a previously recorded keyword/day occurrence prevents its creation.

**Actual.** `docs/local-review.md:422` says: “A retry is idempotent by day and keyword: it returns `acknowledged` with no new occurrence (`already_created_today` on the same day).” The identical request instead creates one occurrence when the clock reaches the due time. The owner checks whether each occurrence already exists, rather than whether that request was acknowledged before. This is documentation drift; the observed execution follows AC4/E110.

**Decided-list relationship / new evidence.** C5 originally concerned a promised `duplicate` receipt for DC3. Its specific correction is implemented: the table lists only `acknowledged`, the replay sentence names DC1/DC2, and the request ID is described as required and not stored. However, the C5 correction instructions also explicitly requested the new “no new occurrence (`already_created_today` on the same day)” sentence. This finding supplies a new counterexample to that requested wording, not a repeat of the original duplicate-status finding. The conflict is between that correction sentence and the existing AC4/E110 tick behavior. No change to tick semantics is proposed by this finding.

**Reproduction.** Probe: `l4-probes/test_tick_retry.py::test_same_day_retry_after_due`. Executed command:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/src:/Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree/tests uv run --locked python -B -m pytest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l4-probes/tmp /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l4-probes/test_tick_retry.py
```

Literal observation output, managed run `review-20261220004416-80710`:

```text
{"at": "2026-10-04T08:59:00+00:00", "created_count": 0, "no_occurrence_reason": "before_daily_at", "same_request_id": true, "status": "acknowledged"}
{"at": "2026-10-04T09:00:00+00:00", "created_count": 1, "no_occurrence_reason": null, "same_request_id": true, "status": "acknowledged"}
{"at": "2026-10-04T09:01:00+00:00", "created_count": 0, "no_occurrence_reason": "already_created_today", "same_request_id": true, "status": "acknowledged"}
1 passed, 1 warning in 1.21s
```

**All product instances found.** The universal no-new-occurrence retry claim occurs only at `docs/local-review.md:422` (`git grep -n -F 'A retry is idempotent by day and keyword' -- docs implementation-roadmap 'src/**/AGENTS.md'`). The same line's parenthetical also fails when the schedule has zero keywords or the retry is still before the due time, because `__init__.py:524` chooses `no_keywords` or `before_daily_at`; the reproduction above directly observes the latter. The C5 correction instruction repeats the claim in the authorized neutral input, but is not another product-file instance.

