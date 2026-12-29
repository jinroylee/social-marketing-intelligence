# D1-r1 summary of the change

- Part A: base `76d255601910399cf3f18b4ffd88f44f37c83fb1`, commits `0b100e21` and `dc8fb3b2`.
- Part B: base `8a4b14f00c54aeea739bf6329ed7bf5bb1754e12`, code head `59c0d3a84d93cb570504b75f85a1b6423eea1411`.
- Compare part A with `git diff 76d25560 c636a671`. Compare part B with `git diff 8a4b14f0 59c0d3a8`.

## Product code

- `src/smi_ingestion/cli.py` (part A): the command `migrate` also calls `app.reviews.migrate()`.
- `src/smi_review/configuration/entrypoints.py` (part A): for `submit-campaign-task` with an explicit manifest, `effective_config` turns the keyword route off when the resolved route is enabled and simulated.
- `src/smi_review/static/client/catalogs.mjs` (part B): the labels of the day bounds are `Day start` and `Day end`, KO `하루 시작` and `하루 끝`. The new key `discovery.activation.stoppedCount` has an EN text and a KO text.
- `src/smi_review/static/client/discovery.mjs` (part B): in the activation panel, stopped instances with an equal schedule switch value share one line. The line shows their newest "last recorded" time and their count. Other instances, and a stopped instance with a switch value or a time that cannot be read, have their own line. The health panel has no change.

## Documents

- `docs/evaluation.md` (parts A and B): `smi-ingest migrate` installs the two review tables. After it, a separate call of `migrate()` is not necessary.
- `docs/user-guide.md` (part B): sections 2.2, 4.4, 12.2, 14 and 24.
- `docs/tasks.md` (part B): `submit-campaign-task` with a configuration file.
- `docs/local-review.md` (part B): the shared switch line.

## Tests

- Part A: `tests/d1_support.py` (helper), `tests/test_d1_setup.py` (16 tests), `tests/test_d1_campaign_command.py` (21 tests).
- Part B: `tests/client/d1-schedules.test.mjs` (12 tests), `tests/test_d1_docs.py` (9 tests), `tests/test_d1_walkthrough.py` (4 tests).
- No installed test, helper, fixture, SQL or `AGENTS.md` file changed.
