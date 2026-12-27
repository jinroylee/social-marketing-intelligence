# S29 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S29: "Deliver durable task and alert notifications through inbox and email". A new owner `smi_notifications` (recipient preferences, attention, channel delivery: inbox and email) with durable events, retries and an uncertain-state policy; task and alert owners keep the outcome events. S29 retires the two English pages `/inbox` and `/inbox/{id}` (the addresses stay). Already decided: the existing-test, pyproject.toml and AGENTS.md edits that the contract lists are allowed by the coordinator (S29-Q0). Answer each question with the letter and one line of reason; say if you want another option.

## S29-Q1 — Storage.**
- (a) Seven tables: preferences, sources (sweep position), events, attention, deliveries, attempts, requests.
- (b) Five tables: attention becomes columns of the event, and the request IDs go in the rows that they write.
- (c) As (a), without `notification_sources`; the sweep position is in the runtime state.
- Recommendation: (a). The spec names events, attention, preferences, deliveries and attempts. The request table gives one replay rule for the three commands, as in S26.

## S29-Q2 — How the notification owner finds events.** An owner can commit an older event after a newer one, so a simple forward cursor can miss it.
- (a) One owner method, newest first with a position. Each turn reads the newest page and one page of a sweep over the full history. The unique event key makes repeats harmless.
- (b) A forward cursor with an overlap time. The owner must give the overlap, and a longer transaction still loses an event.
- (c) Each owner writes an outbox row in its transaction. This changes five owner transactions.
- Recommendation: (a). It needs no new number and finds each committed event.

## S29-Q3 — What the inbox lists.**
- (a) A merge of the five owner pages, with attention and email status added. It is complete without the runtime.
- (b) The registered events only. The inbox is then empty until the runtime runs one time.
- (c) A `GET` that registers events first. A read then writes rows.
- Recommendation: (a). Consequence: the `unread` count covers registered events only, and the text says so.

## S29-Q4 — Old events and the activation frontier.**
- (a) Each event is registered with a read state. An event at or before the frontier never gets an email. The frontier is the database time of the activation. A second activation of an active channel keeps the first frontier. After a disable, the next activation starts a new frontier.
- (b) As (a), but events during a disabled period get an email after the next activation.
- (c) The human types a start time.
- Recommendation: (a). A person who disables email does not expect a set of old messages later. An event that occurs in the same moment as the activation shows "before the activation" in the inbox.

## S29-Q5 — Transport and connection security.**
- (a) SMTP submission with the Python standard library, one mailbox, with `starttls` or `implicit_tls`. No plain-text choice.
- (b) As (a), with a plain-text choice for a loopback relay.
- (c) An HTTP email API behind the same identity model.
- Recommendation: (a). The spec selects SMTP by default. Tell us if the operator has an HTTP API only.

## S29-Q6 — The mode `simulated` of the email route.**
- (a) Install a simulated transport. It opens no connection, records `accepted` with `simulated` true, and the screen says that no real email is sent.
- (b) Refuse the mode `simulated` for email.
- Recommendation: (a). The other routes have this mode, and the S25 journey needs the complete flow without a mailbox.

## S29-Q7 — Retry numbers.** The spec wants bounded retries and gives no number.
- (a) The keys `timeout_seconds`, `max_attempts`, `retry_base_seconds`, `retry_max_seconds`, `batch_size` and `max_reissues` are required. There is no default. The wait doubles after each attempt, up to the maximum.
- (b) The product sets defaults. The owner must then give the numbers.
- (c) A fixed wait.
- Recommendation: (a). The documents show the keys with the words "operator value", not with a suggested number. The accepted ranges in the contract are input limits. Correct them if they are too wide.

## S29-Q8 — When a result is uncertain.**
- (a) Each lost reply, timeout, unreadable reply or crash after the `DATA` command starts is uncertain. The product never retries it.
- (b) Uncertain starts only after the content left completely. A crash during the content is then a retry.
- Recommendation: (a). The process cannot prove how much content the server received after a crash. The cost is a rare uncertain result for a message that did not arrive; the human can send again with one action.

## S29-Q9 — A refused login.** A wrong password gives the same refusal for each delivery.
- (a) Count it as a retry with the normal wait, and stop the current turn. The deliveries fail after `max_attempts`.
- (b) Block the channel until a new activation or restart, and use no attempt.
- (c) Make it final at once.
- Recommendation: (a). It is finite and visible, and one turn tries one login only. With (b) the block needs one more stored state. With (c) a short server fault ends each delivery.
