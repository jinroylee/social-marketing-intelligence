# S14 gap decisions (Answerer)

## S14-G4
DECISION: a
RULE: Store the "include synthetic" choice on the journey at the first save; reopen, approve and submit read it from the saved journey, take no new flag, and agent tools refuse a journey saved with "yes".
WHY: One durable choice per journey survives restarts, and agents stay away from synthetic data as decided earlier.

## S14-G6
DECISION: a
RULE: Refuse any tool name longer than 128 characters with the error `tool_not_found`, do not call an owner, and put no tool name in that error result.
WHY: A bounded, cheap refusal; the caller already knows the name it sent.

## S14-G7
DECISION: a
RULE: `knowledge.search` returns the status `read` with the saved result identity for every call, and a repeat of the same request ID returns the same saved result.
WHY: It is honest about what the owner knows and needs no owner change.

## S14-G8
DECISION: a
RULE: An exact retry of the same `campaign.recommend` request returns the saved shortlist without a second revision and tries the missing coverage admission once; if that try fails, the receipt shows the disposition `not_recorded`.
WHY: The requirement says insufficient coverage queues discovery automatically, so a retry must try to complete it.
