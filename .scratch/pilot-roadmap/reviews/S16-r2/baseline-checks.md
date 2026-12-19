# Lead baseline checks

Baseline: `b1220cd785d158629ebc7ef236ce2ce43a1cfae5`.

Verification observation: damage-test oracle.

```text
$ git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:tests/test_discovery_damage.py
fatal: path 'tests/test_discovery_damage.py' exists on disk, but not in 'b1220cd785d158629ebc7ef236ce2ce43a1cfae5'
[exit 128]
```

PRE-EXISTING: no; the test path was introduced in the reviewed range.

Verification observation: explicit uncertain-save resend after an edit.

```text
$ git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:src/smi_review/static/client/schedule-form.mjs
fatal: path 'src/smi_review/static/client/schedule-form.mjs' exists on disk, but not in 'b1220cd785d158629ebc7ef236ce2ce43a1cfae5'
[exit 128]
```

PRE-EXISTING: no; the new reducer and resend UI do not exist at the baseline.

L1 edit-preservation and multiline-warning observations; L2 unreadable-current observation.

```text
$ git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:src/smi_review/static/client/discovery.mjs
fatal: path 'src/smi_review/static/client/discovery.mjs' exists on disk, but not in 'b1220cd785d158629ebc7ef236ce2ce43a1cfae5'
[exit 128]
$ git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:tests/client/schedule-form-check.mjs
fatal: path 'tests/client/schedule-form-check.mjs' exists on disk, but not in 'b1220cd785d158629ebc7ef236ce2ce43a1cfae5'
[exit 128]
```

Together with the reducer baseline check above, these establish PRE-EXISTING: no for the three observations. Their form, renderer and checker paths are introduced in the range.

Lead additionally ran:

```sh
git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:src/smi_tasks/schedules/__init__.py | sed -n '60,145p'
git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:src/smi_runtime/AGENTS.md
git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:docs/local-review.md | sed -n '380,430p'
```

All exited 0. The first baseline output checks `ZoneInfo(document['timezone'])` and raises `invalid_keyword_schedule_timezone` before its keyword loop, which can raise `invalid_keyword_schedule`. C6 is therefore an introduced refusal-order change, PRE-EXISTING: no.

The baseline runtime instructions contain no DR3/instance_count/newest-20 sentence. The baseline local-review section is the old offline schedule form and has no DR3 row or DC3 request-ID retry sentence. C7's two introduced prose statements and C8's retry sentence are therefore PRE-EXISTING: no. C7 separately identifies older user-guide cap wording; it does not turn the two newly introduced statements into pre-existing findings.
