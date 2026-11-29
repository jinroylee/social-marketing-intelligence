## S11-G9
DECISION: a
RULE: An offline schedule tick takes the current offline configuration and each task pins the policy and capability it got; only live schedules record and compare them for activation.
WHY: Offline schedules have no activation step and cost nothing, and each task still pins its versions.

## S11-G10
DECISION: a
RULE: A live schedule activated before S11 keeps running in source order with no policy until the operator activates it again, and that new activation pins the current policy.
WHY: Old work continues as S11-Q3 says, and no new selection runs without an activation.

## S11-G13
DECISION: a, with legacy history read as version 1
RULE: History compares the selection policy and capability pin as well, a difference gives a new retrieval, and a history entry recorded before S11 counts as no policy and registry version 1.
WHY: A changed selection must not reuse old results, and old live schedules keep their skips without an extra paid retrieval.

## S11-G14
DECISION: a
RULE: Check the capability only before a task's first dispatch, and let a task with a dispatched request or a started run finish under its pinned capability.
WHY: The requirement names "before dispatch", and a paid request in flight must not be given up.
