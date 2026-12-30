# Send source-free emails with one delivery record for each event

Status: proposed. The product owner did not accept it yet.

## Context

A marketer wants to know that a task finished or that a monitoring alert exists without an open browser. An email leaves the control of the system: the system cannot withdraw it when a source policy changes. The SMTP protocol also has a gap. When the connection ends after the message content and before the server reply, the sender does not know whether the server accepted the message. A repeated send can then give two messages, and a missing repeat can give none.

## Decision

The new owner `smi_notifications` registers the events of the task owner and of the four alert owners, keeps one read state for each event, and plans the emails.

- **Source-free message.** The email holds a fixed text for the outcome, the recorded time and one link to the inbox event. It holds no source text, count, account, topic, query or purpose. The application checks the current policy when the reader opens the link.
- **One record before the send.** The database permits one original delivery for each event and channel. An attempt has a committed `prepared` row before the connection and a committed `dispatched` time before the message content.
- **No automatic repeat after an unknown result.** An attempt that ends after `dispatched` with no readable answer gives the state `uncertain`. The system does not send it again. A person can plan a new delivery, and its message says that an earlier message can exist.
- **Finite attempts.** A failure before the content gets a limited number of attempts with a longer wait each time. Each bound is an operator value.
- **Explicit activation with a frontier.** A person activates the channel configuration. An event at or before the activation time gets no email, so the first activation does not send the old history.
- **Pinned versions.** A delivery pins its channel version, its template version and the digest of its message, so each attempt sends equal bytes.
- **Ports in place of tables.** The event owners give `event_refs` and `event_item`. The notification owner reads no table of another owner, and the event transactions do not change.
- **Standard library transport.** The adapter uses the SMTP library of Python, checks the certificate and the host name and sends no credential over an unprotected connection.

## Consequences

The design gives at most one planned email for each event. It does not give exactly-once delivery: an email can be lost, and a person can cause a second message. An accepted email is not proof of receipt. Actual delivery validation is outstanding (see the [roadmap](../roadmap.md)). A disabled or changed channel stops the emails, and the inbox continues. The event time comes from the clock of its owner and the frontier is database time, so a clock difference can move an event across the frontier. An email that left stays in the mailbox after a source withdrawal; it holds no source value. Cost accounting for email is not installed, and a cost scope on the email route blocks the channel.

## Alternatives

- Send the email in the transaction of the event: a slow mail server then holds a lock of the task, and a rollback cannot take the message back.
- Repeat after an unknown result with the same `Message-ID`: a mail server or a mail reader can still show two messages, and the user gets no information about it.
- Put the finding in the email: a later withdrawal cannot remove it.
- Use a hosted email service or a queue product: it adds a dependency and an account that no owner approved for the local pilot.
