## S10-G9
DECISION: (a)
RULE: A withheld envelope carries one closed, source-free reason field with the value restricted or unavailable.
WHY: The user must be told whether access is denied or the data is not there; a status code cannot carry that reliably.

## S10-G10
DECISION: (a)
RULE: Add a loading state with its own text; the invalidated, navigation and closed states show no governed values and use the unavailable text; an error with a valid lease keeps its values.
WHY: "Loading" and "unavailable" mean different things to a user, and a short error must not blank a screen that is still valid.

## S10-G11
DECISION: (a)
RULE: A withheld selection keeps only its kind and candidate id, with no account key and no origin.
WHY: The account key can be an author's name, and a withheld view must not show it.

## S10-G12
DECISION: (a)
RULE: The human basis shows the exact brief criteria, and a generated criteria profile appears under the derived basis.
WHY: Model output is never labelled as human.

## S10-G13
DECISION: (a)
RULE: Results are byte-bounded: each text value is cut at a fixed excerpt length with a truncated flag, and lists keep their count limits.
WHY: A long objective or caption must never make a record impossible to open.

## S10-G14
DECISION: (a)
RULE: The campaign detail uses a new source-free owner read that performs no governed read and no write.
WHY: Opening a detail page must be safe to repeat and must not fail or purge because of governed content it does not show.

## S10-G15
DECISION: (a)
RULE: A stored item that cannot be read is returned as unreadable with its code and no fields, and the rest of the result stays.
WHY: One bad record must not block the list, and a silent omission would hide the fault from the user.

## S10-G16
DECISION: (a)
RULE: When a policy field that drives retention cannot be read, display is denied and nothing is purged.
WHY: A purge cannot be undone, so a damaged field must not trigger one; denying display still protects the source.

## S10-G17
DECISION: (a)
RULE: The limit accepts only plain decimal digits with no sign, leading zero, underscore or space, and any other spelling is refused as a bad request.
WHY: One spelling keeps the public API predictable, and strict input can be relaxed later.
