# S16 round 2 — independent verification of accepted C1–C7

## Activation

```text
$ pwd
/Users/makinarocks/smi-h2/sources/review/d61a7a7daef64a1d9e0e619f2f67a450/tree
$ git rev-parse HEAD
a98f08d3d0256daf459d4b1b8ad897703528531b
$ git branch --show-current
[empty: detached HEAD]
```

Source was read only. All reviewer files are external. No provider calls, full suite, shared check, environment values, secrets, private implementation/answer/holdout files or other child reports were accessed. Plan gate: `plan-gate.md`; no new blocking intent question.

## Accepted findings

| Finding | Original severity | Verification | Evidence |
|---|---|---|---|
| C1 recovery reads bypass older-read guard | BLOCKER | FIXED | `schedule-form.mjs:219–267`: recovery uses `next.stored` and `next.allowed` after `apply`; rejected reads never supply form or command data. `loadCurrent` takes the newest document/base; `keepMine` sends at its version only if its actions allow configuration. All four recovery purposes, both delivery orders, and both live/all-action lists have committed regression rows. See checker and pair probes below. |
| C2 oversized current document executable by commands | BLOCKER | FIXED | `schedules/__init__.py:143–151`: `_validate` precedes byte encoding; an owner-valid document over 262,144 bytes is unreadable. `_command:316–319` applies it before writes for DC1 and both DC2 directions; `tick:479–483` applies it before `configure_day`, `last_tick_at` or occurrence writes for both DC3 and runtime. Exact saved-request replay remains earlier as AC4 requires. Regression at `test_discovery_damage.py:301` passes with owner maximum 929,856, exact 262,145 and 262,144 byte controls. Contract E12/AC14 and `docs/local-review.md:404` state all directions and trusted `configure` recovery. |
| C3 malformed route authority exposed raw | MINOR | FIXED | `authority_view:154–159` returns unreadable for every non-null mode other than live. `_version:416–419` is shared by owner `read`, owner `read_configuration`, DR1 and DR2. `configuration_mode` performs bounded/damage checks; duplicate receipt mode still uses its separate predicate and G1 behavior. Regression at damage test line 329 covers `{}`, empty route, absent route and numeric route through all four reads. Existing scalar/list and deep/damaged controls also pass. |
| C4 tick with missing current version row | MINOR | FIXED | Shared `tick:470–471` refuses before any document access or write; DC3 calls that owner with `readable_mode=True`, runtime calls the same method through `LocalRuntime._schedule` at runtime.py:309. Regression at damage test line 345 checks heads 2 and 123, HTTP DC3, both owner tick modes and unchanged tables. |
| C5 DC3 duplicate receipt documentation | MINOR | FIXED | `docs/local-review.md:420` lists only acknowledged; line 422 limits exact saved-request replay to DC1/DC2 and states DC3 request ID required/not stored and day/keyword retry. `ScheduleReads.tick:301–306` always builds acknowledged and consumes no request identity. Dedicated docs regression passes. Whole-document grep saved in `verify-doc-statements.log` found no other D1 statement promising a stored DC3 duplicate receipt. The generic earlier replay paragraph is in the S12 decision-command section. |
| C6 allowance fallback cap above 100,000 | MINOR | FIXED | `stored.allowance_valid:36–41` is the single inclusive 1..100,000 integer predicate; document `field_valid:115–116` and fallback `allowance.py:137` call it. Remaining is unreadable when limit is unreadable (line 147). Commands consequently refuse through document_readable; no circular import. Regression at damage test line 361 checks 0, 100001, 10**400 and endpoints 1/100000 through DR1, owner allowance view and all command directions. The day-row rule E27, admit and configure_day remain separate as explicitly required. |
| C7 instance_count attributed to health | MINOR | FIXED | `src/smi_runtime/AGENTS.md:15` states unchanged health keys and separate `RuntimeStore.instance_count()`. Store lines 127–165 and adapter lines 279–286 agree: health supplies its existing projection, separate count read supplies DR3 count/truncated. Dedicated docs regression passes. Other docs describe the combined DR3 response, not a new health-owner key. |

No accepted finding is NOT FIXED or PARTIAL. The independent test-oracle failure and distinct explicit-resend behavior below remain unresolved; they do not invalidate the observed accepted corrections.

## C1 class coverage and checker adequacy

The read guard applies to normal reads, load current, keep mine, reload and check saved. Recovery uses the newest applied state even when its own response is rejected by sequence or by owner version. Failed reads keep recovery choices, and `release` retains E90 behavior. Reviewed reducer dispatch and client callers for edit/save/resend, lost results/check saved, conflicts/load-current/keep-mine/reload, concurrent newer/older revalidation, locale/withhold/navigation, leaving, and DC2/DC3 receipts/refusals. Client `adopt` also guards sequence/version; every recovery read still dispatches into the reducer. `beforeunload` calls preventDefault only when isDirty.

The checker at `tests/client/schedule-form-check.mjs:103–120` no longer exempts recovery reads: every rejected read must preserve stored/allowed/last_read_seq and match a twin with different rejected document/version/actions. At line 173 its R9 check uses `newest.allowed`, which is before.allowed for rejected reads. Recovery checks separately assert newest load-current document/base, newest keep-mine command head, and the blocked conflict/notice. R1–R9 mutation tests remain active.

The finite depth/per-event budget is explicit; serving a read and applying an owner command do not consume event depth. No unbounded claim is made. The normal-state quotient removes only display fields and names/order aliases; substantive stored/edited/base/allowed/waiting/network/owner/keep state remains. Every reached state gets withhold/navigation/locale probes. Committed default and dedicated E90/C1 budgets all pass: default **1,573,463 states**, E90 **81,695 states**, restricted C1 **1,210 states**. Dirty edits are separately represented in the default budget and explicit recovery rows; the restricted C1 budget itself sets both edit counts to zero and is not alone evidence for dirty-form behavior. The separate positive R3 resend-availability obligation is not checked, as the additional issue below explains; this is not an older-recovery-read exemption.

Independent ordered-pair probe:

```text
$ node OUT/verify-form-pairs.mjs
{"seedStates":26,"eventVariants":31,"orderedPairs":24986,"rejectedReadTransitions":1240,"violations":0}
```

The probe covers every ordered pair of the declared event variants across representative clean, dirty, command-in-flight, uncertain, conflict and pending recovery states. It checks older-read payload independence, stored/allowed/sequence preservation, no second command, exact resend and save authorization. It supplements, rather than replaces, bounded full-sequence exploration.

Independent checker near-miss mutation (keepMine gates on the rejected read's actions) is caught within depth 8:

```text
$ node OUT/verify-checker-r9.mjs
{"mutation":"keepMine gates on rejected read actions","states":1087,"violations":{"R1: a value of a rejected older DR1 read reached the form":1},"paths":{"R1: a value of a rejected older DR1 read reached the form":["save","bSaveEqual","apply","conflict","keepMine","timerRead","serve","serve","loaded","loaded"]}}
```

The relevant older recovery predicate therefore is reached within the specified bounded space; it cannot pass merely because no older recovery is visited.

## Executed checks

`OUT` in commands means `/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review`.

1. `node --test tests/client/schedule-form.test.mjs > OUT/verify-form-tests.log 2>&1`: **51 passed, 0 failed, 0 skipped**, exit 0, duration 485689.521791 ms. Includes the default model checker, dedicated C1/E90 budgets, all R1–R9/dirty mutations and both recovery mutations. Literal final output:

```text
schedule-form-check E90: 81695 states
load current takes the rejected read: R1: a value of a rejected older DR1 read reached the form
keep mine saves at the rejected read: R1: a value of a rejected older DR1 read reached the form
schedule-form-check S16-R1-C1: 1210 states
schedule-form-check: 1573463 states
ℹ tests 51
ℹ suites 0
ℹ pass 51
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 485689.521791
```
2. `node --test tests/client/discovery.test.mjs > OUT/verify-discovery-tests.log 2>&1`: **26 passed, 0 failed, 0 skipped**, including actual client leave/freshness and activation/tick recovery callers.
3. Managed database command, run alone:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -p no:cacheprovider tests/test_discovery_damage.py tests/test_discovery_docs.py
```

Run ID `review-20261220002536-71316`, child 71530; role review, pinned source SHA, child exit 1. Original log: `../../runs/review-20261220002536-71316/stdout.log` relative to OUT. Copy retained as `verify-damage-docs-tests.log`. **17 passed, 1 failed** in 18.78 s; all named C2/C3/C4/C6 and C5/C7 regressions pass. Disabling pytest's cache plugin caused one harmless unknown cache_dir option warning; source was unchanged.
4. Independent pair and mutation probes above passed. Documentation statement search saved as `verify-doc-statements.log`.

Staged check record S16-r1fix is valid, source_unchanged true, exit 1 at expected guard; Python/Node were not run by that record. The separately staged full-suite log ends `6820 passed in 6947.44s (1:55:47)`. No full suite was repeated. Human browser execution/live providers, control-venv E65, unbounded model exploration and unrelated owner suites were not rerun.

## Additional verification issue: supported-interpreter damage-test oracle fails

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

## Additional form/checker issue: explicit resend silently stops after editing an uncertain save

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

Final source verification: `git status --short` produced no output; HEAD remains a98f08d3d0256daf459d4b1b8ad897703528531b. `git diff --stat c67f52ec53f8ba3a8ca37a60072b6fbb9469a3cd HEAD -- src tests tools docs pyproject.toml implementation-roadmap` also produced no output, so the pinned source has the reviewed product bytes. No additional tests were run after the required default checker completed.
