## S11-HG1
DECISION: a
RULE: The run checkpoint stores every omission with its reason, including run limit and run failed, and a failing run writes its checkpoint at the end.
WHY: S11-Q4 puts the reasons in the checkpoint, and a stored reason does not change when the derivation code changes.

## S11-HG2
DECISION: a
RULE: The task read reports a stored capability pin as unreadable when its version is not a known registry version, its route differs from the task's route, or its digest is not 64 lowercase hex digits.
WHY: The read must not show a broken pin as valid, and the stored policy already gets the same kind of value check.

## S11-HG3
DECISION: b
RULE: Leave the older evidence read unchanged in S11, and record as a known issue for a later ticket that a huge number in stored coverage makes the task read raise.
WHY: R34 names only the rank-inputs read, the input is a hand-edited value, and the cause existed before S11.
