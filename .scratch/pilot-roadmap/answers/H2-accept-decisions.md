# H2 acceptance — intent decision

Counts: one item decided, in scope; one added contract row (R138) and one neutral constraint (38); zero out of scope; zero escalations. This is an intent decision, not a diagnosis of the attempt-2 failure, a correctness vote, or an approval of protected/existing-test bytes.

## A4 — DECISION: in scope, as one narrowly scoped existing-test correction

Intended behaviour: the verdict of a default-suite test in one role's run must not depend on another role's suite running at the same time on the same local PostgreSQL. `tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit` (both parameters) must hold that property. Correct it in H2; do not waive the failure, and do not count a rerun of the uncorrected test as the answer.

Scope of the correction:

- Test-only, in `tests/test_operational_reviews.py`, limited to this test's lock/activity observation and waiting. Its verdict is determined only by sessions of the database it runs against.
- The behaviour under test is unchanged: the source-policy mutation must be observed blocked until the review commit, and the test must still fail when it is not.
- Not covered: application SQL, fixtures, `tests/conftest.py`, `tools/check.py`, any skip/xfail/deselection, any retry or rerun-until-green mechanism, and every other existing test.

Acceptance is unchanged. Attempt 2 stays retained as failed evidence. R70 still requires a later scheduled paired run in which both full suites exit 0 with zero failures; no single failure is recorded as a known issue in place of that run.

Approval prerequisite (existing rule, not a new one): this is an edit to an existing test, so AC20 and the contract's "Unapproved scope changes" risk flag require fresh exact human approval covering `tests/test_operational_reviews.py` before green full evidence. This decision is the "specific scoped correction/approval update" that G5 calls for; it does not install that approval. If the human declines, the edit is not made and the R70 disposition returns to the product owner.

Earlier decisions: none revised. This applies plan-gate clause G5, R87 and R117 (retain the failure evidence, then decide a specific scoped correction). The contract statements that existing tests stay unchanged are narrowed only by this one named exception.

### Contract row (ready to paste)

| R138 | C6 | Review and validator, bound to separate role databases on one local PostgreSQL, run `tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit` (both parameters) inside overlapping full suites, including while the other role's database has a session waiting on the same advisory key; separately run it alone on the unconfigured single database; separately the source-policy mutation is not held by the paused review commit. | Each run's verdict derives only from sessions of its own database: it passes in both roles' overlapping runs and when run alone, and still fails with the existing "escaped the review commit" assertion when the mutation is not blocked. The edit is confined to that test's observation/waiting in that file, under fresh exact human approval of the path. No application SQL, fixture, conftest, checker, skip/xfail/deselection, retry mechanism or other existing-test change. Attempt-2 evidence is retained as failed; R70 is met only by a later paired run with zero failures. | AC10–11, AC17, AC20, G5, R70, R87, R117 |

### Contract amendment (ready to paste; append to the "Unapproved scope changes" risk flag)

> Exception decided at H2 acceptance (A4, R138): `tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit` may be corrected, test-only and without assertion weakening, so that its verdict is independent of another role's concurrent suite. The edit requires fresh exact human approval of that path. No other existing test is covered.

### CONSTRAINT (neutral)

Correct the named test so that its verdict depends only on sessions of its own database and is unaffected by another role's concurrently running suite; keep the blocked-until-commit assertion and its failure when the mutation is not blocked; change nothing outside that test's observation and waiting.

### Rationale

H2 exists so that roles run database suites concurrently, and requirement 5 asks for two concurrent shared-check runs passing "without advisory-lock interference". A default-suite test that can fail only because a second role's suite is running is the composition problem this ticket is meant to remove, in the same way round 1 treated ADR 0024's pre-existing private link (C5/R126): a pre-existing artefact that blocks the real workflow H2 delivers is corrected narrowly rather than deferred.

The plan gate anticipated this class. G5 and R87 name "actual cross-database lock-observation failure" as a blocker to be evidenced and then scoped, and the plan-gate rationale notes that cluster-wide lock observations can undermine concurrency even when advisory-lock acquisition is database-local. Two facts visible without running anything put this test in that class regardless of what caused the single observed failure:

- The test identifies its paused writer by a fixed advisory key (937438) through `pg_locks`, and checks blocking through `pg_stat_activity`, with no restriction to its own database or sessions (`tests/test_operational_reviews.py:384` and `:396`). Both views are cluster-wide.
- In attempt 2 both readers started the same suite within a millisecond of each other (`started_at` in the two `attempt-2-*-result.json` files), so the same test runs at close to the same moment in both databases.

The items file describes the failure as load-sensitive through the shared 5-second deadline. That may be the cause; cross-database observation of the other role's waiter is an equally available explanation, and the attempt-2 evidence does not separate them. The decision does not depend on which it was: either way the verdict depended on the other role's concurrent suite, and the intent is that it must not. Diagnosis of the mechanism belongs to the implementor.

Rerun-and-record was rejected because concurrent reader suites are the normal operating mode after H2. One failure in four executions of this test under that mode means routine spurious reds, each costing a ~35-minute paired rerun or a misdirected correction round, and R70 would be satisfied by chance rather than by the property H2 promises.

The scope stays at one test because G5 withholds pre-authorisation of existing-test edits and asks for retained failure evidence first; only this test has it.

## Observation for the coordinator (not a decision, no item was submitted)

The same construction — a fixed advisory key observed through `pg_locks` with no own-database restriction — appears in `tests/test_alert_investigations.py`, `tests/test_quantitative_alerts.py` and `tests/test_semantic_alerts.py`; `tests/test_current_comparisons.py` and `tests/test_recommendations.py` have a related cluster-wide waiter query. None failed in attempt 2 and none is authorised by this decision. If the implementor's diagnosis confirms the cross-database mechanism, routing these as one listed item before the next paired attempt would let a single human approval cover the exact path list. `src/smi_tasks/execution.py` filters its `pg_locks` query by backend pid and is not in this class; production advisory-lock SQL stays unchanged (R33).

## CONSTRAINTS (neutral; addition ready to paste)

38. Correct `tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit` (both parameters) so its verdict is determined only by sessions of its own database and is unaffected by another role's concurrently running suite on the same PostgreSQL. Test-only edit in that file, limited to this test's lock/activity observation and waiting. Keep the assertion that the source-policy mutation is blocked until the review commit, and keep the test failing when it is not. No application SQL, fixture, conftest, checker, skip/xfail/deselection, retry/rerun mechanism or other existing-test change. Fresh exact human approval of that path precedes green evidence (AC20). Attempt-2 evidence is retained as failed; R70 requires a later paired run with zero failures.

## ESCALATE: none

No spec requirement changes. The human approval of the existing-test path is an existing AC20 prerequisite, not a spec change. No tests were run, no application, test or tool file was edited, no lifecycle or database operation was performed, and no credential file was read.

---

# A5

Counts: one item decided, in scope (five test files); one added contract row (R139), one replacement contract amendment sentence and one neutral constraint (39); zero out of scope; zero escalations. Intent only: not a correctness vote and not an approval of existing-test bytes.

## A5 — DECISION: in scope now, all five files, as one listed test-only correction

Intended behaviour: the A4 rule applies to these tests too. The verdict of each must be determined only by sessions of the database it runs against, and must not change because another role's suite is running on the same local PostgreSQL. Correct all five before the next paired acceptance attempt, under one further exact human approval.

Exact list (nothing else is covered):

| File | Site | Observation to confine |
| --- | --- | --- |
| `tests/test_quantitative_alerts.py` | 296 / 308 | waiter on advisory key 937430; blocked-session check |
| `tests/test_semantic_alerts.py` | 521 / 533 | waiter on advisory key 937431; blocked-session check |
| `tests/test_alert_investigations.py` | 329 / 342 | waiter on advisory key 937432; blocked-session check |
| `tests/test_current_comparisons.py` | 235 / 244 | waiter on advisory key 140014; count of ungranted locks |
| `tests/test_recommendations.py` | 176 / 186 | waiter on advisory key 150015; count of ungranted locks |

Scope of the correction, per file:

- Test-only, limited to the lock/activity observation and waiting at the listed sites. Each wait may have its own bound.
- Every existing assertion, threshold and failure message stays: the paused writer must be seen at its pause, the racing writes must be seen waiting (including the `>= 3` waits and the advisory wait in the two count-based tests), the `not ….done()` checks remain, and each test still fails when its blocking condition is not met.
- Not covered: application SQL, fixtures, `tests/conftest.py`, `tools/check.py`, skip/xfail/deselection, retry or rerun mechanisms, the sites already anchored to the test's own backend pid (`tests/test_alert_investigations.py:387`, `tests/test_semantic_alerts.py:214`, and the pid-anchored checks in `tests/test_assistant.py`, `tests/test_monitoring_promotion.py`, `tests/test_ranked_recommendations.py`), and any other existing test.

Approval prerequisite (existing AC20 rule): fresh exact human approval covering the five paths precedes green full evidence. This decision does not install it. A file the human does not approve stays unedited, and its disposition returns to the product owner.

Acceptance is unchanged: R70 still needs a later scheduled paired run with zero failures, and no failure in these tests may be recorded as a known issue in place of that run.

Earlier decisions: no intent is revised. A4 limited coverage to one test and said the siblings should return as a listed item once the mechanism was diagnosed; this is that item. The clauses "no other existing test is covered" in R138, constraint 38 and the A4 amendment sentence now read as "no existing test outside R138 and R139". G5's rule against pre-authorising existing-test edits stands for everything outside those two rows.

### Contract row (ready to paste)

| R139 | C6 | Review and validator, bound to separate role databases on one local PostgreSQL, run inside overlapping full suites the lock-coordination tests at `tests/test_quantitative_alerts.py:296/308`, `tests/test_semantic_alerts.py:521/533`, `tests/test_alert_investigations.py:329/342`, `tests/test_current_comparisons.py:235/244` and `tests/test_recommendations.py:176/186`, including while the other role's database has a holder and waiter on the same advisory key or other ungranted locks; separately run each alone on the unconfigured single database; separately the racing write is not held by the paused commit. | Each test's verdict derives only from sessions of its own database: it passes in both roles' overlapping runs and when run alone, and still fails with its existing assertion when the racing write is not blocked. Foreign-database waiters or ungranted locks neither satisfy nor defeat a wait. Edits are confined to the observation/waiting at the listed sites in those five files, under fresh exact human approval of the five paths. All existing assertions, thresholds and messages are retained. No application SQL, fixture, conftest, checker, skip/xfail/deselection, retry mechanism, pid-anchored site or other existing-test change. R70 is met only by a later paired run with zero failures. | AC10–11, AC17, AC20, G5, R70, R87, R117, R138 |

### Contract amendment (ready to paste; replaces the A4 exception sentence in the "Unapproved scope changes" risk flag)

> Exception decided at H2 acceptance (A4/R138, A5/R139): the lock-coordination tests in `tests/test_operational_reviews.py` (`test_record_holds_full_input_policy_through_its_commit`), `tests/test_quantitative_alerts.py`, `tests/test_semantic_alerts.py`, `tests/test_alert_investigations.py`, `tests/test_current_comparisons.py` and `tests/test_recommendations.py` may be corrected at the sites named in R138 and R139, test-only and without assertion weakening, so that each verdict is independent of another role's concurrent suite. Each edit requires fresh exact human approval of its path. No other existing test is covered.

### CONSTRAINT (neutral)

Confine the lock/activity observations at the five listed sites to sessions of the test's own database; keep every assertion, threshold and failure condition; change nothing else in those files or elsewhere.

### Rationale

The rule decided for A4 is a property of the default suite under H2's operating mode, not of one test. The Implementor's diagnosis has since confirmed the mechanism A4 left open: a holder and waiter on the same advisory key in a different database of the same server reproduces the attempt-2 failure exactly. Three of the five tests are that same construction with a different fixed key (937430, 937431, 937432), so the confirmed mechanism applies to them without further inference.

The condition is systematic, not rare. Both readers start the same suite in the same order at the same instant, so each of these tests runs at close to the same moment in both databases on every paired run. Leaving them means the next ~35-minute paired attempt can fail on a known cause, followed by another routing round and another human approval. One approval over an exact path list costs the product owner less attention than up to five sequential ones.

The two count-based tests are included because "route it again if it fails" does not cover them. Their waits end when any session anywhere on the server is waiting on the key, or when three ungranted locks exist anywhere on the server. Another role's suite can therefore end a wait before the test's own writes are blocked. The usual result is not a failure but a pass that never made its observation, which no later acceptance run would surface. That is the same dependence on the other role's suite, in the direction that hides itself.

G5 withheld blanket permission for existing-test edits ahead of evidence and asked for a specific scoped request. This item is that request: a genuine full check exposed cross-database lock observation, the mechanism is reproduced, and the paths and sites are enumerated. The list is closed. A read-only check of the remaining `pg_locks` / `pg_blocking_pids` / `pg_stat_activity` uses under `tests/` found only sites anchored to a backend pid the test itself owns, which cannot match a foreign session; they are left unchanged.

The constraint keeps the tests' strength intact. Only where the test looks is narrowed; what it requires to see is not.

## CONSTRAINTS (neutral; addition ready to paste)

39. Correct the lock-coordination tests at `tests/test_quantitative_alerts.py:296/308`, `tests/test_semantic_alerts.py:521/533`, `tests/test_alert_investigations.py:329/342`, `tests/test_current_comparisons.py:235/244` and `tests/test_recommendations.py:176/186` so each verdict is determined only by sessions of its own database and is unaffected by another role's concurrently running suite on the same PostgreSQL. Test-only edits limited to the lock/activity observation and waiting at those sites; each wait may have its own bound. Keep every existing assertion, threshold and failure message, and keep each test failing when the racing write is not blocked. No application SQL, fixture, conftest, checker, skip/xfail/deselection, retry/rerun mechanism, pid-anchored site or other existing-test change. Fresh exact human approval of the five paths precedes green evidence (AC20); an unapproved file stays unedited. R70 requires a later paired run with zero failures. Constraint 38's exclusion of other existing tests now excludes tests outside R138 and R139.

## ESCALATE: none

No spec requirement changes. Human approval of the five existing-test paths is an existing AC20 prerequisite. No tests were run, no application, test or tool file was edited, no lifecycle or database operation was performed, and no credential file was read. The Implementor's report was not read; the diagnosis is taken from the items file.

---

# C1-C3 (H2-accept-r1)

Counts: three items decided. One in scope (C2). Two out of scope with a documented limit and a known-issue entry (C1, C3). Two added contract rows (R140, R141), three neutral constraints (40–42), zero escalations. Intent only: these are not correctness or severity votes and they approve no protected or existing-test bytes.

Cost position, applied to all three: C2 alone justifies a new correction, a new full check record and a new paired acceptance run. C1 and C3 do not justify one. Their only product-tree change is two sentences in `docs/development.md`, which go in the C2 correction because that correction happens anyway. If the product owner overrules C2, C1 and C3 need no product-tree change before closure: the known-issue entries are sufficient and the two sentences wait for the next change to that docs section.

## C2 — DECISION: in scope; a managed child's command search path selects the role's environment

Intended behaviour: for every managed `run` child, in all three roles, a command resolves to the role's own environment and imports application modules from the role's source tree, whatever form the command has: a bare `python`, `python3` or `pytest`, an explicit path into the role's environment, or `uv run --locked ...`. PATH is part of the caller's virtual-environment selection. The managed child's PATH has the role's environment `bin` directory first, and has no entry for the `bin` directory of the caller's inherited VIRTUAL_ENV. Other inherited entries keep their order.

Bounds of the correction:

- The rule holds whether or not the caller has VIRTUAL_ENV set. VIRTUAL_ENV itself stays absent from the child (A6 unchanged).
- `uv run --locked ...` children keep their A6 behaviour: no output before the runner's first frame, and evidence frames match the log. H1 evidence validation is unchanged.
- No refusal of bare commands, no warning-only result, no rewrite of the caller's argv, no argv or path echo.
- Finite boundary: only the role's own `bin` and the inherited VIRTUAL_ENV's `bin` are handled. No search for other virtual environments on PATH, no removal of CONDA_PREFIX or system directories, and no new rule for an absent or empty inherited PATH.
- Dependency preparation keeps its explicit-interpreter import probe and its current outcomes.
- Regression is test-first: a managed run started with a foreign VIRTUAL_ENV whose `bin` is the first PATH entry runs a bare `python` child that reports its prefix and one application module path. It reports the caller's environment on the current head and the role's after the fix.
- The coordinator repeats the end-to-end check through the activated `dbtest_lock.sh --managed` wrapper for each role. The wrapper stays coordinator-owned and needs no change for this decision.

Approval: this decision needs no protected-path or existing-test edit. `tools/role_worktrees/AGENTS.md` does not name the environment variables today. If the Implementor finds that the module instructions must change to stay accurate, AC20 applies to that path.

Earlier decisions: none revised. This applies AC18 and R67 as written ("import a known application module through its run command … no writer-tree import") and plan-gate clause G5 ("dependent imports must resolve to the reader's source"). It is not the "broader environment confinement" that G6 excludes: it concerns the one variable that carries the caller's own environment selection into the child.

### Contract row (ready to paste)

| R140 | C6 | The tool is started with `uv run` from the control checkout, so the caller has VIRTUAL_ENV set and that environment's `bin` first on PATH. For each of implementor, review and validator, a managed run executes in turn: bare `python -c` that reports `sys.prefix` and the file path of one application module; bare `pytest` on one test that reports the same two values; the explicit role-environment interpreter; and `uv run --locked python -c` with the same report. Separately the caller has no VIRTUAL_ENV. Separately run the A6 `uv run --locked python tools/check.py`-shaped child. | In every form the prefix is that role's environment and the module path is inside that role's source tree; no control-checkout or other-role import. The child's PATH starts with the role's environment `bin` and has no entry for the inherited VIRTUAL_ENV's `bin`; other entries keep their order; VIRTUAL_ENV is absent. The uv-shaped child still writes nothing before the runner's first frame and its evidence frames match the log, with H1 validation unchanged. No refusal, warning, argv rewrite or value echo. Run through the activated coordinator wrapper, the same commands give the same result. | AC18, G5, R67, R70 |

### CONSTRAINT (neutral)

A managed run child resolves bare interpreter and tool names to the role's own environment and imports application modules from the role's source tree: the role's environment `bin` is the first PATH entry and the inherited VIRTUAL_ENV's `bin` is absent. Keep A6's uv-shaped behaviour and H1 validation; add no refusal, warning or argv rewrite.

### Rationale

This is the A6 mechanism through a second variable. `uv run` activates the control checkout's environment by setting VIRTUAL_ENV and by putting that environment's `bin` first on PATH. A6 removed the first half and left the second. The condition is therefore not an unusual operator shell: the documented invocation and the activated wrapper both create it on every managed run.

The exposure is high and silent. The reproduction is R67's own input (`run -- python -c "import smi_ingestion"`) and it returns the control checkout's path, with exit 0 and no warning. A reviewer or validator who runs a bare `pytest` or `python` through the managed wrapper executes the role's pinned tests against the control checkout's source, which is normally at a different commit. The verdict can be wrong in either direction, and nothing in the output shows it. Every later ticket's review depends on these runs, so one wrong verdict costs more than the correction round.

A documented rule ("always name the role's interpreter") was rejected. H2's objective is isolation by layout instead of by instruction, and a bare interpreter name is the form that agents use by default. The rerun is also not a formality: the change alters the environment of every managed child, including the two acceptance children, so the paired run must show that evidence stays valid.

## C1 — DECISION: out of scope beyond the six names; a clean operator shell is a documented prerequisite

Intended behaviour: A6's "equivalent uv/venv selection variables" means the variables that name a specific environment, interpreter, project or working directory for the caller. That set is the six that managed execution removes now (VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT), plus PATH as decided in C2. The set is finite and closed for H2. Other inherited uv or tooling variables (uv behaviour switches such as UV_FROZEN, UV_NO_PROJECT, UV_PYTHON_PREFERENCE, UV_NO_DEV, UV_CONFIG_FILE, and RUST_LOG) are operator configuration. The tool does not remove them, does not detect them and does not refuse on them. The operator starts managed tools from a shell that sets none of them.

What stays required:

- The documented invocation from a shell without such variables yields valid evidence (met by attempt 5).
- Failure stays closed. Output before the runner's first frame makes run evidence RECORD_INVALID and acceptance incomplete; it never yields complete evidence. Preparation still refuses `dependency_setup` when the application module does not import from the role's source. Neither check is loosened.
- `docs/development.md` states the limit. The sentence that "the managed setup leaves nothing for uv to report" is accurate only for a shell without further uv or tool variables, and must say so. This docs sentence goes in the C2 correction.
- The coordinator records the item in `reviews/H2-known-issues.md`.

Additional variable names are not a defect under this boundary. A later ticket may widen the set; that needs its own decision.

Earlier decisions: none revised. A6's wording was a correction instruction, and this is the first intent decision on its scope. It follows plan-gate clause G6 ("broader environment confinement … outside this ticket") and the finite-set pattern of round-0 Q3 and Q10 and round-2 C7.

### Contract row

No behaviour row. The documentation row R141 below covers the stated limit.

### CONSTRAINT (neutral)

The caller-selection set that managed execution removes is VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT and the PATH entry in constraint 40. Other inherited uv or tooling variables are an operator prerequisite stated in the docs; their effect on a managed child is not an H2 defect. Evidence validation and the preparation import check are unchanged.

### Rationale

Exposure today is zero: the operator shell sets none of these variables, and agents inherit that shell. Unlike VIRTUAL_ENV and PATH, the documented invocation does not create them; a person must export them on purpose.

The failures are also visible. Every reproduced case either prints before the runner (evidence invalid, acceptance incomplete), fails the child, or is refused at preparation. The one case that could reach the wrong source without failing was UV_NO_PROJECT falling back to PATH discovery, and the C2 correction closes that path: the first interpreter on PATH is then the role's.

"Every uv variable that changes selection or output" has no finite list. uv adds variables in each release, and the same argument reaches RUST_LOG, Python and npm variables. A requirement of that shape cannot be verified and would return as a new candidate for each new name. The alternative of removing every `UV_*` is not safe either: it would also drop settings an operator can need for setup, such as an interpreter install directory or a package index. Both directions are the broader confinement that the plan gate put outside this ticket.

## C3 — DECISION: out of scope; provisioned acceptance supports an ASCII layout root

Intended behaviour: the provisioned acceptance driver, and with it the overlap witness, is supported for a layout whose path is ASCII. With a non-ASCII layout root the witness can fail to match and acceptance stays incomplete with a nonzero exit; it never reports complete. The witness code is not changed. `docs/development.md` states the limit, and the coordinator records the item in `reviews/H2-known-issues.md`.

Lifecycle is not narrowed. R14 stays: create, refresh, status, run and remove work with destinations that contain spaces, CJK and accented characters. Only the acceptance driver has the ASCII limit.

Earlier decisions: none revised. This is consistent with round-0 N2 (overlap that is not observed leaves evidence incomplete; nothing is fabricated).

### Contract row (ready to paste; covers the C1 and C3 limits)

| R141 | C4.1 | Managed execution's caller-selection removal and the provisioned acceptance driver are installed. | `docs/development.md` accurately states: managed execution removes the named caller selection variables and the caller's virtual-environment PATH entry and puts the role's environment first; other inherited uv or tooling variables are not removed, and the operator starts managed tools from a shell that sets none; output before the runner's first frame makes run evidence invalid and acceptance incomplete; provisioned acceptance needs an ASCII layout path, and with a non-ASCII path it stays incomplete and nonzero; lifecycle commands keep their support for non-ASCII paths. Equivalent accurate prose is allowed; English sentence equality is not required. | AC18, AC19, R14, R70, R140 |

### CONSTRAINT (neutral)

Provisioned acceptance is supported for an ASCII layout path. A witness that does not match under a non-ASCII layout path leaves acceptance incomplete and nonzero and is a documented limit, not an H2 defect. Do not change the witness for it. R14's lifecycle support for non-ASCII paths is unchanged.

### Rationale

The witness serves one scheduled evidence run, on a layout whose path is ASCII, and that run is complete. The limit fails closed: the result is missing evidence, never false evidence. A correction would make platform-specific changes (process-listing locale and escape handling, name normalisation) to the same code that must witness the next paired run, for a path class that this deployment does not use. That adds risk to the required evidence and returns no benefit here.

## CONSTRAINTS (neutral; additions ready to paste)

40. In every managed run child, for all three roles, a bare `python`, `python3` or `pytest`, an explicit role-environment interpreter and a `uv run --locked` command each execute from the role's own environment and import application modules from the role's source tree. The child's PATH has the role's environment `bin` directory first and no entry for the `bin` directory of the inherited VIRTUAL_ENV; other inherited entries keep their order; VIRTUAL_ENV stays absent. The rule holds with or without an inherited VIRTUAL_ENV. Keep the uv-shaped child free of output before the runner's first frame and keep H1 evidence validation unchanged. No refusal of bare commands, warning-only result, argv rewrite or value echo. No search for other virtual environments on PATH, no removal of CONDA_PREFIX or system directories, and no new rule for an absent or empty inherited PATH. Dependency preparation keeps its explicit-interpreter import probe. Regression is test-first and fails on the pre-correction head.
41. The caller-selection set that managed execution removes is VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT and the PATH entry in constraint 40. Other inherited uv or tooling variables (for example UV_FROZEN, UV_NO_PROJECT, UV_PYTHON_PREFERENCE, UV_NO_DEV, UV_CONFIG_FILE, RUST_LOG) are not removed, detected or refused. `docs/development.md` states that the operator starts managed tools from a shell that sets none of them and that output before the runner's first frame makes run evidence invalid. Their effect on a managed child is a recorded known issue, not an H2 defect. Evidence validation and the preparation import check are unchanged.
42. Provisioned acceptance is supported for an ASCII layout path. With a non-ASCII layout path the overlap witness can fail to match; acceptance then stays incomplete and nonzero and never reports complete. `docs/development.md` states this limit. The witness is unchanged for it. Lifecycle support for non-ASCII paths (R14) is unchanged.

## ESCALATE: none

No spec requirement changes. C2 applies AC18 and R67 as written; C1 and C3 set documented limits inside the plan gate's boundary. No tests were run, no application, test, tool or documentation file was edited, no lifecycle or database operation was performed, and no credential file was read. The hunt and vote files in `reviews/H2-accept-r1/` were not opened.

---

# C1,C3 (H2-accept-r2)

Counts: two items decided. For both, the intended behaviour is the current behaviour: no code or test change, a documented limit and a known-issue entry. One added contract row (R142, documentation), two neutral constraints (43, 44), two exact wording replacements in constraint 40, zero escalations. Intent only: these are not correctness or severity votes. C2 and C4 of this round are not decided here.

Cost position: neither item justifies a correction, a new full check record and a new paired acceptance run. Both decisions state the intended rule, not a deferral. They do not change if another correction is made before closure: do not add a comparison change or an environment check to that correction.

## C1 — DECISION: the lexical comparison after path normalization is the intended rule

Intended behaviour: managed execution removes a PATH entry when its text, after lexical path normalization, equals `<inherited VIRTUAL_ENV>/bin`. Lexical normalization means the `os.path.normpath` class: a trailing slash, a doubled inner slash, and `.` and `..` components. The tool does not resolve symlinks, does not fold letter case, does not apply Unicode normalization and does not resolve a relative entry to decide. An entry that names the same directory by another spelling is an ordinary entry: it stays, in its inherited order, after the role's environment `bin`.

What stays required (already met at the review head):

- The role's environment `bin` is the first entry in every case, so a bare `python`, `python3` or `pytest` runs from the role's environment.
- Under the documented invocation the entry is removed, because `uv run` writes VIRTUAL_ENV and the PATH entry from the same string.

Limit to record: when the operator's PATH names the caller's environment by a spelling that differs from VIRTUAL_ENV, a bare command whose name is absent from the role's environment can resolve to the caller's environment. The coordinator records this in `reviews/H2-known-issues.md`. `docs/development.md` states the rule in one sentence (row R142).

Earlier decisions: none revised. Round-1 C2 set the finite boundary ("only the role's own `bin` and the inherited VIRTUAL_ENV's `bin` are handled; no search for other virtual environments on PATH"). This decision states how the second of those two entries is identified. Constraint 40's wording is made exact below; its decided meaning is unchanged.

### Constraint 40 — exact wording change (C1)

Replace the words

> no entry for the `bin` directory of the inherited VIRTUAL_ENV

with

> no entry whose text, after lexical path normalization, equals `<inherited VIRTUAL_ENV>/bin`

Row R140 uses the same phrase for the documented invocation, where the two readings give the same result. R140 needs no change.

### CONSTRAINT (neutral)

The inherited VIRTUAL_ENV `bin` entry is identified by text equality after lexical path normalization (trailing slash, doubled inner slash, `.` and `..` components). No symlink resolution, case folding, Unicode normalization or relative-path resolution is applied. An entry that names the same directory by another spelling stays after the role's environment `bin` and is a recorded limit, not an H2 defect.

### Rationale

No failing case exists for the documented invocation: four lenses looked and found none, because uv writes both values from one string. The remaining exposure needs two unusual conditions together. The operator must set a PATH spelling that differs from VIRTUAL_ENV, and the command name must be absent from the role's environment. The role's `bin` is first in every case, and the role's and the caller's environments come from the same lock, so the names agents use resolve to the role.

A filesystem comparison is not a simple improvement. Symlink resolution adds filesystem access to environment construction. Case folding is correct on one volume and wrong on another. Unicode form depends on the filesystem. A relative entry is resolved by the child against the child's working directory, which is the role's tree, so for the child it does not name the caller's environment at all. Each of these is a host-dependent rule that needs its own tests and can return as a new candidate. That is the open-ended matching that the round-1 boundary excluded, and it follows the same pattern as round-0 Q2 (one named comparison, no general confusable detection).

## C3 — DECISION: the entry is removed whatever directory it names; a VIRTUAL_ENV that names a system prefix is an operator prerequisite

Intended behaviour: the sentence "no entry for the inherited VIRTUAL_ENV's `bin`" governs. The tool removes that entry without checking what the directory contains. The tool does not test whether the inherited VIRTUAL_ENV is a virtual environment, does not keep the entry for a system prefix and does not refuse. The sentence "no removal of CONDA_PREFIX or system directories" was a bound on what the correction may remove in addition to that one entry. It means that no other entry is removed. It does not make an exception inside the VIRTUAL_ENV rule. The same holds when CONDA_PREFIX and VIRTUAL_ENV name the same directory: the VIRTUAL_ENV rule applies and the entry is removed.

Operator prerequisite: an inherited VIRTUAL_ENV, if set, names a virtual environment. A VIRTUAL_ENV that names a system prefix (for example `/usr`, `/` or `/opt/homebrew`) removes that prefix's `bin` entry from the child's PATH, and a command found only there does not start. The result is a visible failure (`launch_failure` or a failed child). It is not a wrong-source run and it never produces complete evidence.

The coordinator records this in `reviews/H2-known-issues.md`. `docs/development.md` states the prerequisite in one sentence (row R142). No code change, and no change to the current behaviour.

Earlier decisions: none revised in intent. The two sentences of constraint 40 were mine and their literal text disagrees for this input. The replacement below removes the disagreement.

### Constraint 40 — exact wording change (C3)

Replace the words

> no removal of CONDA_PREFIX or system directories

with

> no removal of any other entry, including a CONDA_PREFIX `bin` entry and system directories

No other word of constraint 40 changes. The role-`bin`-first rule, the absent-or-empty-PATH rule and the A6 conditions stay as written.

### CONSTRAINT (neutral)

The PATH entry that equals `<inherited VIRTUAL_ENV>/bin` is removed whatever directory it names; no other entry is removed. The tool does not test whether the inherited VIRTUAL_ENV is a virtual environment and does not refuse on it. A VIRTUAL_ENV that names a system prefix is an operator prerequisite violation and a recorded limit, not an H2 defect.

### Rationale

The documented invocation cannot produce this input: `uv run` replaces a foreign VIRTUAL_ENV with the control checkout's environment. The input needs an operator who exports VIRTUAL_ENV as a system prefix and then starts the tool without `uv run`. That value is already wrong for every tool that reads it.

The failure is closed and visible. The run does not start, or the child fails. There is no path from this input to a run against the wrong source or to complete acceptance evidence.

Keeping "an entry that is not an environment" needs a definition of an environment, a filesystem check during environment construction and new cases (a conda environment named by VIRTUAL_ENV, an environment without its marker file). The opposite failure is worse: a check that wrongly keeps the caller's real environment entry restores the silent wrong-source case that H2-A8 removed. The current rule cannot fail in that direction.

### Contract row (ready to paste; covers the C1 and C3 limits)

| R142 | C4.1 | Managed execution's PATH rule for the inherited VIRTUAL_ENV is installed. | `docs/development.md` accurately states: the tool removes the PATH entry that equals `<inherited VIRTUAL_ENV>/bin` by spelling after path normalization, whatever directory that is, and removes no other entry; an entry that names the same directory by another spelling (a symlinked parent, another letter case, another Unicode form, a relative entry) stays after the role's environment `bin`; an inherited VIRTUAL_ENV must name a virtual environment, and if it names a system prefix, that prefix's `bin` entry is removed and commands found only there do not start. Equivalent accurate prose is allowed; English sentence equality is not required. | AC18, AC19, R140, R141 |

Timing of the docs sentences: they are documentation only. If the coordinator's process requires a new check record for a `docs/development.md` edit and does not want one now, the known-issue entries are sufficient for closure and the sentences go in with the next change to that docs section. R142 then becomes binding with that change.

## CONSTRAINTS (neutral; additions ready to paste)

43. The inherited VIRTUAL_ENV `bin` entry on PATH is identified by text equality after lexical path normalization (trailing slash, doubled inner slash, `.` and `..` components). No symlink resolution, case folding, Unicode normalization or relative-path resolution is applied. An entry that names the same directory by another spelling stays, in its inherited order, after the role's environment `bin`. This is a recorded limit stated in `docs/development.md`, not an H2 defect. In constraint 40, "no entry for the `bin` directory of the inherited VIRTUAL_ENV" reads "no entry whose text, after lexical path normalization, equals `<inherited VIRTUAL_ENV>/bin`".
44. The PATH entry that equals `<inherited VIRTUAL_ENV>/bin` is removed whatever directory it names, including when CONDA_PREFIX names the same directory; no other entry is removed. The tool does not test whether the inherited VIRTUAL_ENV is a virtual environment and does not refuse or warn on it. An inherited VIRTUAL_ENV names a virtual environment; one that names a system prefix removes that prefix's `bin` entry, and the resulting start failure is a recorded limit stated in `docs/development.md`, not an H2 defect. In constraint 40, "no removal of CONDA_PREFIX or system directories" reads "no removal of any other entry, including a CONDA_PREFIX `bin` entry and system directories".

## ESCALATE: none

No spec requirement changes. No tests were run, no application, test, tool or documentation file was edited, no lifecycle or database operation was performed, and no credential file was read. The hunt and vote files in `reviews/H2-accept-r2/` were not opened. The code was read at review head 503f88b only to confirm that the decided rules match the current behaviour.
