# S24 plan-gate decisions, part A (Answerer)

## S24-Q1
DECISION: A
RULE: The coding vocabulary has five codes for the attitude to the topic: `negative`, `positive`, `neutral`, `ambiguous` and `unresolved`.
WHY: M1 must show ambiguous and unresolved cases, and the declared series needs a negative code.

## S24-Q2
DECISION: A
RULE: The share uses resolved posts only as its denominator, with a configured maximum of unresolved posts, and the screen shows both counts.
WHY: A change of clarity must not look like a change of attitude.

## S24-Q3
DECISION: A
RULE: A shift in either direction that reaches one configured minimum in percentage points gives an alert, and the alert states the direction.
WHY: The requirement says "sentiment shift", and a recovery must not stay hidden.

## S24-Q4
DECISION: A
RULE: One model call codes the posts of both windows without telling the model which post belongs to which window.
WHY: One claim, one charge and one validation, and both windows get the same treatment.

## S24-Q5
DECISION: A
RULE: Each judgment gives the offsets and the exact quote, the validator compares them and refuses a mismatch, and the quote is not stored.
WHY: Only this can reject an inaccurate span (S24-A02); more refusals after a charge are an accepted cost.

## S24-Q6
DECISION: A
RULE: The model gives a language from a closed set for each capture, and a difference of the language mix of the two windows above a configured maximum makes the pair not assessable, with the label shown as provisional.
WHY: B infers language from script, which the monitoring guidance refuses, and C changes S19 data.

## S24-Q7
DECISION: A
RULE: The validator is a separate deterministic function with its own version that always runs, and an exception in it gives a refused output.
WHY: No real setup runs without it, and human evaluation stays the only check of meaning.

## S24-Q8
DECISION: A
RULE: A saturated detection window is not assessable, as a saturated baseline is.
WHY: A share of the newest page is no bound of the window share; this agrees with S23-Q5.
