## H3-C — Does the default value after `??` in a client error object count as an emitted code?
Situation: A test checks that every error code that the browser client puts in an error object is a registered code. In JavaScript a default value can be written `x || 'code'` or `x ?? 'code'` (the second form applies only when `x` is null or undefined). The requirement names the Python words `or` and `and`. The code today treats `||`, `&&` and `??` alike. One reviewer says `??` goes beyond the wording; the Validator says a `??` default is a real emitted value.
Requirement: "In a slot, the checked literals are the slot expression and the string leaves of conditional expressions and of `or`/`and` expressions in it."
Options:
  (a) `??` operands are checked like `||` and `&&` — an unregistered default after `??` is caught; the requirement sentence gets the word `??` added for the client.
  (b) `??` operands are not checked — the wording stays as it is; a wrong default written with `??` passes unseen, a hole in the check.
  (c) other: give the rule.
Proposal: the Validator recommends (a) and says (b) weakens the check and needs a product decision. One round-3 reviewer proposes (b) as the literal reading.
Earlier decision: none.
Checked facts: `docs/development.md:348` already lists `??` with `||` and `&&`; the checker's operator table holds `??` (`tests/h3_registry_scan.py:545`); the real client file has no `??` default in an error object that fails today.
