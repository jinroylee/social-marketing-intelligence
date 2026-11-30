## S11-R1-C6
DECISION: b, with a new status `not_applicable`
RULE: The task read gives every supplied-reference (fixture-json) task the selection status `not_applicable`, whenever it was admitted; `legacy_unrecorded` stays only for tasks admitted before S11; the contract, API docs and tests name the new value.
WHY: A new task must not be labelled as old data (S11-G6). S11 introduces this status set and nothing reads it yet, so adding a value is cheapest now.

## S11-R1-C14
DECISION: a
RULE: Keep R24 for the validator path only; a TOML file that the TOML reader cannot read keeps the installed `configuration_unreadable`, and the contract wording says so.
WHY: Both paths refuse the file at startup, and an unreadable file follows the installed rule for every key.

## S11-R1-C12
DECISION: b
RULE: Leave the failure-code registry unchanged in S11, and record as a pre-existing known issue for a later ticket that `task_configuration_changed` shows as `unclassified_failure` in lineage.
WHY: The gap existed before S11, R45 lists only new codes, and users reach it only through a hand-edited scope.
