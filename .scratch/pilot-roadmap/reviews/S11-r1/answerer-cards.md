## S11-R1-C6 — Which status does a supplied-reference task admitted after S11 get?
Situation: a `fixture-json` (supplied-reference) task never gets a capability pin, because its scope must stay byte-identical to the installed form. The task read then shows `legacy_unrecorded`, also for tasks admitted after S11. Two docs disagree: one says this status is only for tasks admitted before S11, the other says any task without a pin.
Requirement: AC8 `legacy_unrecorded` "for a task without a capability pin (admitted before S11)"; S11-G6 "'legacy unrecorded' is only for tasks admitted before S11"; AC9 supplied-reference scope "byte-identical".
Options:
  (a) The status means "no pin recorded": keep the code; the contract and docs say it covers tasks admitted before S11 and supplied-reference tasks. — docs and test only.
  (b) Add a new status (or no selection key) for supplied-reference tasks. — the closed status set changes; API and docs change.
Proposal: coordinator (a): a supplied-reference task has no selection at all, and the existing status already says "nothing recorded"; no new public value.
Earlier decision: S11-G6.
Checked facts: 3 of 3 voters reproduced it; both admission paths for fixture-json.

## S11-R1-C14 — A 4,301-digit selection bucket in a configuration file
Situation: the selection-policy check rejects a 4,301-digit `recency_bucket_days` with `invalid_selection_policy` when the document is given directly. From a TOML file, the TOML reader fails first (Python's integer digit limit), so startup fails with the installed `configuration_unreadable`. Both refuse the file at startup; only the error code differs.
Requirement: R24 "`recency_bucket_days` of 4,301 digits ... → `invalid_selection_policy`"; AC6 "A document with another configuration error keeps that installed error".
Options:
  (a) Keep as built: R24 applies to the validator; a file the TOML reader cannot read keeps `configuration_unreadable`. — contract wording only.
  (b) The file path also gives `invalid_selection_policy`. — needs a pre-scan or a raised digit limit in the load path, for this one key.
Proposal: coordinator (a): the file is unreadable before any table is checked, which is the installed rule for every key.
Earlier decision: none.
Checked facts: the S11 test asserts `configuration_unreadable` for the file path; `[sources].capability_registry` behaves the same.

## S11-R1-C12 — Register `task_configuration_changed` as a task failure code?
Situation: `task_configuration_changed` was emitted before S11 but is not in the task failure-code registry, so lineage shows `unclassified_failure`. S11 adds one more place that emits it. The registry is pinned by an existing test (`tests/test_runtime_health.py`), so registering it needs a second edit of that test, approved by the owner at sign-off.
Requirement: S11 R45 lists only the new codes; `src/smi_tasks/AGENTS.md` says failure codes go in the registry.
Options:
  (a) In S11: register it; one more string in the approved test line (owner approves at sign-off).
  (b) Out of S11: record a pre-existing known issue for a later ticket.
Proposal: coordinator (b): it existed before S11, reaches users only through a hand-edited scope, and R45 does not list it.
Earlier decision: none.
Checked facts: pre-existing at the ticket base 8ca1200; 3 of 3 voters REAL MINOR.
