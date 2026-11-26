## S10-G18
DECISION: (a)
RULE: Keep the installed link check: a source link is shown only when it is http or https with a host and no userinfo, the scheme is accepted in any letter case, and a loopback host is treated like any other host.
WHY: It keeps today's behaviour for the user, and a loopback rule that is easy to get around would give false safety.

## S10-G20
DECISION: (a)
RULE: An invalid locale in the command is refused as a bad request with the stored row unchanged, an invalid URL value is refused as today, an invalid stored value falls back to English, and a valid URL value applies to that page only.
WHY: A wrong input from the user gets a clear refusal, and a damaged stored value must never lock the user out of the screen.

## S10-G21
DECISION: (a)
RULE: The page switches language at once, shows an "unsaved" notice when the save fails, and keeps drafts and ids; the same request id with a different value is a conflict and with the same value is a duplicate.
WHY: The user asked to read another language now; a failed save must not block that or lose their work.

## S10-G22
DECISION: (a)
RULE: The new index does not show the "Loaded evidence" dataset panel, and the docs state that it was dropped on purpose.
WHY: The new screens need only the counts for the guidance; the list can be added later if marketers miss it.

## S10-G23
DECISION: (a)
RULE: The detail read lists the candidates of each comparison source-free, and the client opens the inspector from that list.
WHY: The marketer must reach a candidate from the new screens without a detour through an old page.

## S10-G24
DECISION: (a)
RULE: The selected campaign and candidate ids live in the URL query, a bad or unknown id shows the not-found text, and Back follows the query.
WHY: Reload, a shared link and Back must bring the marketer to the same place, also after a restart.

## S10-G25
DECISION: (a)
RULE: A well-formed cursor past the end returns an empty list with a null next cursor, and the client shows "no more", not the empty-campaign text.
WHY: The end of a list is not an error, and it must not look like "you have no campaigns".

## S10-G26
DECISION: (a)
RULE: The router takes its "now" from the same database transaction as the owner read.
WHY: One clock removes the false withhold; a tolerance only hides the difference.

## S10-G27
DECISION: (a)
RULE: A frozen dataset whose count differs from its manifest gives a withheld envelope with the unavailable reason.
WHY: The user gets the same plain "unavailable" as for other missing evidence, not a server error.
