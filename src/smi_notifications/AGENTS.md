# Inbox attention and email delivery

Own the registration of source-free events, their read state, the email channel with its activation, and the email deliveries of one workspace (S29). Read [the operator guide](../../docs/user-guide.md#25-inbox-and-email-notifications), [the N1 contract](../../docs/local-review.md#inbox-and-email-channel-n1) and [ADR 0030](../../docs/adr/0030-source-free-external-notifications.md) before you change behaviour.

## Interface

- `migrate(db)` creates the seven tables. `smi-ingest migrate` calls it after the event owners.
- `Notifications(db, workspace_id, owners=..., channel=..., operator=..., automations=...)`: `sync(actor, limit=)` and `purge(actor, limit=)` for the runtime automation; `mark_read`, `configure_channel` and `reissue` for a human; the reads `states`, `detail`, `channel_status` and `checked_at`.
- `Delivery(...)` with `run_due(actor, deadline=, now=)`: the one operation that sends. Only the runtime composition builds it, with the credential.
- `ChannelSettings`, `channel_document`, `usable_credential` and `contracts.py`: the pure rules of the document, the identities and the channel state.
- `SmtpTransport` and `SimulatedTransport`: one `send(message, endpoint=, credential=, on_dispatch=)` for one submission. `send` raises no `Exception` and makes no second try.
- `codes.py` is the registry of each closed set. `schema.sql` checks the stored sets. Use the constants.

`owners` is a map from the owner kind to an object with `event_refs(actor, before=, limit=)` and `event_item(event_id, actor)`. The composition gives these ports.

## Invariants

- This package imports no product package except `smi_ingestion` (import contract I12), and its SQL names no table of another owner.
- An event has one row, one read state and one decision about its email. The decision is made one time, in the transaction of the registration, under the command lock.
- An event has at most one `original` delivery for the channel. The database index holds this rule.
- An attempt has a committed `prepared` row before the connection opens, and a committed `dispatched` time before the `DATA` command. An attempt that ends after `dispatched` with no readable answer gives `uncertain`. No code path starts an attempt for a delivery in `accepted`, `failed`, `uncertain` or `cancelled`.
- No transaction and no row lock stays open during a transport call. `run_due` holds only the session lock `notification-send:<workspace>`. Each command and each registration takes `notification-command:<workspace>` first in its transaction. No operation takes the command lock and then the send lock.
- Database time decides each due test, the frontier and each stored time. The monotonic clock decides only the deadline of a turn.
- A released template version keeps its bytes. A test holds the digest of a rendered message for each language. A text change needs a new version in `template.py`; the old version stays, because a waiting delivery pins it.
- Only `notification_preferences.document` holds the two addresses. No table, receipt, log, error or `repr` holds a credential, a server reply text or a rendered message.
- A stored value that cannot be read gives the unreadable marker in a read, and ends its delivery as `failed` in a run. It gives no database error to the caller.

An accepted email is not proof of receipt. Actual delivery validation belongs to S31.

## Local rules

Test the transport only against the loopback stub server and with fake credentials. Do not open a connection to an external host and do not send a real email in a test. Test a lock rule with two processes or two threads and a barrier. Update `docs/user-guide.md`, `docs/development.md`, `docs/local-review.md`, `docs/data-model.md` and the client catalogs in EN and KO with a new code, key or column.

Antipatterns: an automatic send after `uncertain`; a retry loop in a transport; a send in a command, a read or an event transaction; an outcome, a count or a source value from an owner item in an email; a second copy of the channel state rule; a query on `task_completion_events` or on an alert table; a delivery result that changes a read state, a task or an alert; an address in a receipt; a text edit of a released template version.
