# S29 plan-gate decisions, part A (Answerer)

## S29-Q1
DECISION: a
RULE: `smi_notifications` stores seven tables: preferences, sources (sweep position), events, attention, deliveries, attempts and requests.
WHY: The spec names each of these, and the request table gives one replay rule for the three commands, as in S26.

## S29-Q2
DECISION: a
RULE: One owner method reads newest first with a position, each turn reads the newest page and one page of a sweep over the full history, and the unique event key makes a repeat harmless.
WHY: It finds each committed event with no new number to invent.

## S29-Q3
DECISION: a
RULE: The inbox lists a merge of the five owner pages with attention and email status added, and the `unread` count covers registered events only and its text says so.
WHY: The inbox is complete without the runtime, and a read writes no rows.

## S29-Q4
DECISION: a
RULE: Each event is registered with a read state, an event at or before the activation frontier (the database time of the activation) never gets an email, a second activation of an active channel keeps the first frontier, a new activation after a disable starts a new frontier, and an event at the activation moment shows "before the activation".
WHY: A person who disables email does not expect a batch of old messages later.

## S29-Q5
DECISION: a
RULE: Email uses SMTP submission with the Python standard library to one mailbox with `starttls` or `implicit_tls`, and there is no plain-text choice.
WHY: The spec selects SMTP, and no plain-text choice means no credential leak by mistake.

## S29-Q6
DECISION: a
RULE: The `simulated` email mode opens no connection, records `accepted` with `simulated` true, and the screen says that no real email is sent.
WHY: The other routes have this mode, and the S25 journey needs the full flow without a mailbox.

## S29-Q7
DECISION: a
RULE: `timeout_seconds`, `max_attempts`, `retry_base_seconds`, `retry_max_seconds`, `batch_size` and `max_reissues` are required with no default, the wait doubles after each attempt up to the maximum, and the docs show them as "operator value".
WHY: The product must not invent numbers that the operator owns.

## S29-Q8
DECISION: a
RULE: A lost reply, a timeout, an unreadable reply or a crash after the `DATA` command starts gives an uncertain result that the product never retries, and the human can send again with one action.
WHY: The process cannot prove how much content the server received, so a retry could send the message twice.

## S29-Q9
DECISION: a
RULE: A refused login counts as one attempt with the normal wait, stops the current turn, shows its refusal reason, and a delivery fails after `max_attempts`.
WHY: Finite and visible, with no extra stored state, and a short server fault does not end each delivery.
