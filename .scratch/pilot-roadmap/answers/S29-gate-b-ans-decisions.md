# S29 plan-gate decisions, part B (Answerer)

## S29-Q10
DECISION: a
RULE: Send again is allowed for an `uncertain` or `failed` newest delivery with one action, at most `max_reissues` times for each event, and it pins the current active settings.
WHY: One attributable action, and a failed message needs it after the operator corrects the settings.
## S29-Q11
DECISION: a
RULE: The Message-ID uses the domain of the configured sender.
WHY: It needs no new value, and the product owns no domain.
## S29-Q12
DECISION: a
RULE: The email uses one fixed template in one language (`en` or `ko`) from a required key, names the outcome or alert method, the time and the link, has no count and no failure code, and is also sent when support was withdrawn before the send.
WHY: It holds no source value; a person who knows Korean approves the KO wording in S25 or S35.
## S29-Q13
DECISION: a
RULE: `link_base` is `http` on a loopback host with a port or `https` on a host, and the link is `<link_base>/inbox/<event ID>`.
WHY: Governed pages never travel without encryption outside the machine.
## S29-Q14
DECISION: a
RULE: A delivery keeps its pinned content and takes the mail server and credential from the current settings, sending stops with a visible state while the file differs from the activated version, and a new recipient cancels the waiting messages of the old one.
WHY: Each address and server in use was activated by a person.
## S29-Q15
DECISION: a
RULE: A new `[review].notification_operator` setting with a flag, off by default, controls activate, disable and send again through the screen and Python, each local user can mark an item as read, and there is no new command-line command.
WHY: Each operator setting keeps one purpose, as in S26.
## S29-Q16
DECISION: a
RULE: Each event has one read state in the workspace, and only an explicit control changes it.
WHY: There is one recipient, and a read never writes data.
## S29-Q17
DECISION: a
RULE: After `retention_days` (required, no default) the owner deletes the attempt details and the request records of finished deliveries and keeps the event, attention and delivery identity.
WHY: The retention is finite, and the kept identity stops a second email.
## S29-Q18
DECISION: a
RULE: One runtime component `notifications` runs before `maintenance` for sync, send and clean-up.
WHY: The refused names `delivery` and `inbox` and the S27 maintenance stages stay unchanged.
## S29-Q19
DECISION: a
RULE: A mailbox send has no cost operation, and a `scope_id` on `routes.email` blocks the channel with a visible reason.
WHY: The pilot mailbox has no per-message charge; a charging provider needs (b) before S31.
