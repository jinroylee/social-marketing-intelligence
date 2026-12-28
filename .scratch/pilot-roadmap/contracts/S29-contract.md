# S29 contract

Lane: full (ticket size L, migration, credential and provider path, public API change).

Status: merged at the plan gate. The rules below hold each line of `reviews/S29-constraints.md` (S29-Q0 to S29-Q21, S29-G-Q1 to S29-G-Q10, S29-D1) and each gap G1 to G52 of `reviews/S29-contract-gaps.md`. No question is open.

base: set by the coordinator at implement time. S19 to S24, S26, S27 and S30 are installed at that base. "Installed" below means the state at that base. Requirement for the implement ticket: S23, S24 and S27 are installed at the base, `/inbox` of the base lists the engagement and the semantic shift notifications, and `make_legacy.py` runs at that base commit before the first edit of the code (AC20).

Source spec: `implementation-roadmap/specs/29-inbox-email.md`, cited as "S29 §<section>" (§Outcome is "User outcome", §Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S29-A01 to S29-A07). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT". Result rule: `POPOSAL.md:89-99`. Requirements: FR-A07, FR-B09, FR-C05, PROP-15, PROP-27, UD-05.

## Objective

A marketer receives a source-free completion or alert notification, opens governed evidence and distinguishes read attention from email transport state. S29 implements inbox composition with read and unread, the single configured recipient and sender, durable email attempts, bounded retries and visible final or uncertain failure. S29 adds the task and alert link selection kind of the shared inspector. (S29 §Outcome, §Scope)

## Definitions used by this contract

- **Notification owner**: new top-level package `src/smi_notifications/` with `__init__.py`, `codes.py`, `contracts.py`, `store.py` (class `Notifications`), `delivery.py` (class `Delivery`), `template.py`, `transport.py`, `schema.sql`, `AGENTS.md` and the sibling symlink `CLAUDE.md`.
- **Event owners** and their **owner kinds** (closed set of five): `task_completion` (`CompletionInbox`), `volume` (`QuantitativeAlerts`), `controversy` (`SemanticAlerts`), `engagement` (the S23 owner), `semantic_shift` (the S24 owner).
- **Owner event ID**: the completion event ID, or the `notification_id` of an alert. **Event key**: `(workspace_id, owner_kind, owner_event_id)`.
- **Event reference** (source-free): `{event_id, created_at, outcome, subject_id, position}`. `outcome` is the task outcome (`usable_update`, `partial_update`, `no_usable_update`, `failure`) or `alert_created`. `subject_id` is the task ID or the alert ID.
- **Position**: the text `<time>|<event_id>`. `<time>` is the whole number of microseconds of `created_at` after 1970-01-01T00:00:00Z as `0` or `-?[1-9][0-9]{0,18}`, or `infinity`, or `-infinity`. `<event_id>` is a canonical lowercase UUID. No other text is a position.
- **Canonical JSON**: object keys in ascending order, the separators `,` and `:` without spaces, each non-ASCII character as a `\u` escape, ASCII bytes. Each UUID in it is lowercase with hyphens.
- **Channels**: `inbox` and `email`. The identity of the `inbox` channel is the attention row of the event. The identity of the `email` channel is the delivery row.
- **Channel document**: the fields of `[notifications.email]` with the mode of `routes.email`. **Configuration digest**: the SHA-256 of its canonical JSON. It holds no credential value.
- **Preference version**: one row that a human action writes, with a copy of the channel document. The newest version is the **current** version.
- **Frontier**: a database time on a preference version. An event with `created_at` at or before the frontier gets no email.
- **Delivery key**: the SHA-256 of the canonical JSON of `[workspace_id, owner_kind, owner_event_id, "email", recipient]`. The recipient has its domain in lower case; the local part does not change.
- **Reissue key**: the SHA-256 of the canonical JSON of `["reissue", original delivery key, number]`. `number` starts at 1.
- **Delivery states**: `waiting`, `sending`, `accepted`, `failed`, `uncertain`, `cancelled`. The last four are terminal.
- **Attempt states**: `prepared` (no message content left the process), `dispatched` (content can have left the process), `finished`. `dispatched_at` stays set in `finished`. An attempt "was `dispatched`" when its `dispatched_at` is not null.
- **Email dispositions** of an event: `planned`, `before_frontier`, `channel_inactive`, `event_time_unreadable`.
- **Attempt codes**: `connection_failed`, `tls_failed`, `authentication_refused`, `protocol_unsupported`, `server_deferred`, `sender_refused`, `recipient_refused`, `message_refused`, `interrupted_before_dispatch`, `acceptance_unknown`, `interrupted_after_dispatch`, `accepted`.
- **Delivery reasons**: the attempt codes and `attempt_limit_reached`, `recipient_disabled`, `recipient_replaced`.
- **Channel states**: `not_configured`, `not_activated`, `disabled`, `configuration_changed`, `blocked`, `active`. **Channel block reasons**: `channel_route_disabled`, `channel_operation_unauthorized`, `channel_credential_missing`, `channel_cost_accounting_uninstalled`.
- **Locks** of one workspace: the **send lock** `notification-send:<workspace>` (session, try) and the **command lock** `notification-command:<workspace>` (transaction). Their keys differ from each other, from the keys of another workspace, from `instance_lock_name` and from `maintenance_lock_name`.
- **Sync reasons**: `owner_unavailable`, `notification_event_conflict`, `notification_reference_invalid`.
- **N1**: the inbox screen at `/inbox` and `/inbox/{id}`. **NR1** to **NR3**: its reads. **NC1** to **NC3**: its commands.
- **Unreadable marker**: the installed `{state: "unreadable", code}` with the code `inbox_value_unreadable`.
- **Fakes**: `setup_task`, `submit`, `HUMAN`, `WORKER` (`tests/test_tasks.py`), `request` and `running` (`tests/test_review.py`), the alert set-ups of `tests/test_quantitative_alerts.py`, `tests/test_semantic_alerts.py` and of the S23 and S24 test files, `Spy` and `Harness` (`tests/runtime_support.py`). New in `tests/s29_support.py`: `ScriptedTransport` (gives one scripted result for each call, records each message, calls or omits the dispatch callback as the script says) and `StubSmtpServer` (a loopback TCP server with a scripted reply for each SMTP command; it binds to `127.0.0.1` only). The TLS cases use a certificate for `localhost` and `127.0.0.1` that the test makes at run time; no private key is in the repository. No test sends a real email, resolves an external host or calls a live provider. Each test address uses the domain `example.invalid`.

## Acceptance criteria

### AC1 — Storage (S29 §Owners, §Data)

- `smi_notifications.migrate(db)` creates seven tables additively. `smi-ingest migrate` calls it after the event owners. A second call changes nothing. It sends nothing and writes no event, preference or delivery row.
  - `notification_preferences`: PK `(workspace_id, version)`, `state` (`active`, `disabled`), `document` JSONB, `configuration_digest`, `frontier_at`, `recorded_by`, `recorded_at`.
  - `notification_sources`: PK `(workspace_id, owner_kind)`, `sweep_before` (nullable text), `sweep_started_at`, `sweep_completed_at` (nullable), `reason` (nullable).
  - `notification_events`: `id` UUID PK, the event key columns with UNIQUE, `event_created_at` (nullable), `outcome`, `subject_id`, `email_disposition`, `registered_at`. UNIQUE `(workspace_id, owner_event_id)`.
  - `notification_attention`: `event_id` PK and FK, `state` (`unread`, `read`), `changed_by` (nullable), `changed_at`.
  - `notification_deliveries`: `id` UUID PK, `event_id` FK, `channel` (`email`), `delivery_key` UNIQUE, `message_id` UNIQUE, `kind` (`original`, `reissue`), `original_id` (nullable FK), `number` (0 for an original), `preference_version`, `template_version`, `body_digest`, `state`, `reason` (nullable), `attempt_count`, `next_attempt_at` (nullable), `requested_by` (nullable), `created_at`, `finished_at` (nullable). UNIQUE `(original_id, number)`. A partial UNIQUE index permits one `original` for each `(event_id, channel)`.
  - `notification_attempts`: PK `(delivery_id, number)`, `state`, `code` (nullable), `receipt` JSONB (nullable), `prepared_at`, `dispatched_at` (nullable), `finished_at` (nullable).
  - `notification_requests`: PK `(workspace_id, request_id)`, `command`, `request_digest`, `receipt` JSONB, `actor_id`, `recorded_at`.
- CHECK constraints hold each closed set of this contract.
- The sender and recipient addresses are stored in `notification_preferences.document` only. No table of this owner holds a credential, a source text, a query text, a task purpose, a server reply text or a rendered message.
- The migration makes no change to an installed table.

### AC2 — Event ports of the owners (S29 §Owners)

- Each event owner gets two methods. `event_refs(actor, *, before=None, limit)` gives `{refs, next_before}`: at most `limit` references (1 to 100), newest `created_at` first, then ID descending, for the workspace of the owner. `before` and `next_before` are positions. `next_before` is null on the last page. A `before` that is not a position, or that names no event of the workspace of the owner with that time, gives `invalid_event_page`. `event_item(event_id, actor)` gives the item of AC13 for one ID, or null for an unknown ID and for an ID of another workspace.
- `event_refs` reads identity, time and outcome only. It reads no support, source, assessment comparison or message value. The test records each SQL statement of `event_refs` on its connection. Each statement names only the event table of the owner and the table that holds its workspace and outcome: `task_completion_events` and `acquisition_tasks`; or the alert table and the assessment table of that alert owner. It selects the identity, time, outcome and workspace columns by name, with no `*`, and it names no JSON column.
- `infinity` sorts first and `-infinity` last. `created_at` of such a row is the unreadable marker. Each returned `next_before` and each `position` is accepted by the same method.
- An alert owner whose tables are not installed gives `refs` `[]` and `next_before` null. The method creates no table.
- `CompletionInbox.list`, `read`, `read_task` and `reconcile`, and `notifications(actor)` of each alert owner, keep their results.
- `smi_notifications` imports no module of `smi_tasks`, `smi_monitoring`, `smi_campaigns`, `smi_knowledge`, `smi_assistant`, `smi_costs`, `smi_runtime` or `smi_review`. It names no table of another owner in SQL. The composition gives the ports to it.

### AC3 — Reconcile events (S29 §Owners, S29-A01)

- `Notifications.sync(actor, *, limit)` does two steps for each owner kind: (1) the newest page (`before=None`); (2) one page of the sweep from the stored `sweep_before`. When the sweep page is the last page, `sweep_before` becomes null and `sweep_completed_at` is set. The next call starts a new sweep.
- For each reference with no event row, one transaction inserts the event, its attention row (`unread`) and, for the disposition `planned`, its delivery. A reference with an event row changes nothing.
- The disposition is decided one time, in that transaction, under a lock on the current preference version: `event_time_unreadable` when the time is not finite; else `channel_inactive` when no version exists or the current version is `disabled`; else `before_frontier` when `created_at` is at or before the frontier of the current version; else `planned`.
- The result is `{registered, planned, owners}`. `owners` gives for each kind `{registered, failed, sweep_completed, reason}`. Each `Exception` that an owner port raises, also an `EvidenceError` with any code, a `ValueError` or a `KeyError`, sets `reason` of that kind to `owner_unavailable`, and the other kinds continue.
- Each reference has its own transaction. A reference with an outcome outside the closed set, an `event_id` or `subject_id` that is not a UUID or is null, or a time that is not a time or the marker is not registered: `failed` of the kind goes up by one, `reason` is `notification_reference_invalid`, and the other references of the page and the sweep continue.
- When more than one reason applies to a kind, `reason` is the first of `owner_unavailable`, `notification_event_conflict`, `notification_reference_invalid`.
- A stored `sweep_before` that is not a position, or that the owner refuses with `invalid_event_page`, restarts the sweep of that kind from the newest page. The owner never gets a value that is not a position. A `sweep_started_at` that cannot be read has no effect on the sweep.
- The first `next_attempt_at` of a delivery is the database time of its insert.
- The compare of `created_at` with the frontier uses the `created_at` of the owner and the database time of the activation. The product makes no correction for a clock difference.
- When `sync` and NC1 register one event at the same time, one event, one attention row and one delivery exist, and the state of the command stays.
- An event that its owner commits later than a newer event is registered by the sweep.
- An owner event ID that two owner kinds use gives `notification_event_conflict` for the second kind, and `failed` of that kind goes up by one. The first event does not change. NR2 for that ID gives the registered event, or, with no registered event, the first kind in the order of the definition list.
- `sync` writes no row of an event owner.

### AC4 — Configuration (S29 §Scope, §Invariants, S29-A05)

- New optional table `[notifications]` with the one key `email`. `[notifications.email]` needs each of these keys, and there is no default:

  | Key | Rule |
  | --- | --- |
  | `sender`, `recipient` | one ASCII address `local@domain`, at most 254 characters. Local part: 1 to 64 characters, atoms of letters, digits and ``!#$%&'*+/=?^_`{\|}~-`` with one dot between two atoms. Domain: at least two labels with one dot between two labels, no dot at the end; a label has 1 to 63 letters, digits or hyphens, with no hyphen at its start or end |
  | `link_base` | the text is already in its normal form: `http://127.0.0.1:<port>`, `http://localhost:<port>` or `http://[::1]:<port>`; or `https://<host>` with or without `:<port>`. The scheme and host are in lower case. `<port>` is 1 to 65535 without a leading zero. `<host>` of `https` is a host name of the rule of `host`, an IPv4 address or an IPv6 address in brackets in its short form. No slash at the end, user information, path, query, fragment, percent sign, backslash, space or control character; at most 200 characters |
  | `language` | `en` or `ko` |
  | `host` | one ASCII host name (labels as in the domain rule, one label is permitted, no dot at the end), an IPv4 address or an IPv6 address without brackets; at most 253 characters, no scheme |
  | `port` | 1 to 65535 |
  | `security` | `starttls` or `implicit_tls` |
  | `username` | 1 to 254 characters of U+0020 to U+007E, no space at the start or end |
  | `timeout_seconds` | 1 to 300 |
  | `max_attempts` | 1 to 10 |
  | `retry_base_seconds` | 1 to 86400 |
  | `retry_max_seconds` | `retry_base_seconds` to 604800 |
  | `max_reissues` | 0 to 10 |
  | `batch_size` | 1 to 100 |
  | `retention_days` | 1 to 3650 |

- An error gives `ConfigurationError` before any database access. The first failure in the key order of the table above is given. No error text holds a value or an unknown key.

  | Input | Code | Prerequisite |
  | --- | --- | --- |
  | an absent key; a text or a choice that breaks its rule | `invalid_notification_configuration` | `notifications.email.<key>` |
  | an integer outside its range, a boolean or a float for an integer | `invalid_bound` | `notifications.email.<key>` |
  | an unknown key | `unknown_key` | `notifications` or `notifications.email` |
  | `notifications` or `notifications.email` that is not a table | `invalid_table` | `notifications` or `notifications.email` |

- A `[notifications]` table with no key equals an absent table. A `[notifications.email]` table with no key is refused at `notifications.email.sender`.
- A `fixture` on `routes.email` stays accepted and has no effect. `[notifications.email]` without `[routes.email]` is accepted; the channel is then `blocked` with `channel_route_disabled`.
- The document joins the configuration digest only when the table is present. A file without the table keeps its digest.
- `[review].notification_operator` is a boolean with the default `false`. The flag `--notification-operator` / `--no-notification-operator` of the review entry point overrides it. The key joins the digest only when it is true.
- `repr`, `str` and a traceback of the configuration, the channel settings, the endpoint, the transport and `Delivery` hold no sender, recipient, host, user name or credential. `Delivery` and the transports cannot be pickled.
- The credential is the value of `routes.email.credential_env`. The installed startup check stays: a declared variable that is absent or empty gives `missing_secret`, and one above 4,096 characters or with a character outside U+0021 to U+007E gives `invalid_secret`; the application does not start. `Delivery` that gets no credential, or one that breaks this rule, has the block reason `channel_credential_missing` in the mode `provider` and opens no connection. The mode `simulated` needs no credential. `routes.email.source_use_authorized` has no effect on email.

### AC5 — Activate and disable the channel (S29 §Data, §Invariants, S29-A04, S29-A05)

- `Notifications.configure_channel(actor, *, action, configuration_digest, expected_version, request_id)` accepts `action` `activate` or `disable`. Only a human actor with the notification operator setting can call it. A write inserts version `expected_version + 1`.
- `activate` stores a copy of the channel document of the running configuration. `configuration_digest` equals the digest of that document. The client sends no address, host or bound.
- `activate` is refused while a block reason applies, with that block reason and no write. The frontier thus marks the first moment at which a send can start.
- `activate` checks in this order: `channel_not_configured` (no `[notifications.email]`), `channel_version_changed`, `channel_configuration_changed`, the block reasons in the order of the definition list, then `unchanged`.
- `disable` checks in this order: `channel_not_configured` (no version), `channel_version_changed`, `channel_not_active` (the current version is `disabled`). It is accepted for each `active` version, also in the channel states `not_configured`, `configuration_changed` and `blocked`. It checks the form of `configuration_digest` and does not compare it.
- The frontier of a new `active` version is the frontier of the previous version when that version is `active`; else it is the database time of the transaction. A `disable` version keeps the document and the frontier of the previous version.
- `disable` sets each `waiting` delivery to `cancelled` with `recipient_disabled` in the same transaction. A delivery in `sending` stays with its attempt. If that attempt ends with a retry result, the delivery becomes `cancelled` with `recipient_disabled`.
- `activate` with another recipient sets each `waiting` delivery of the previous recipient to `cancelled` with `recipient_replaced`. A `sending` delivery follows the rule of `disable` with that reason.
- An activation plans no delivery for a registered event.
- `activate` with a document that equals the current active version gives the status `unchanged` and writes no version.
- The channel state is one function of the configuration and the current version. The first matching line applies: no `[notifications.email]` gives `not_configured`; no version gives `not_activated`; a `disabled` version gives `disabled`; a digest that differs from the version gives `configuration_changed`; a block reason gives `blocked`; else `active`. The block reasons do not depend on the version. The first block reason that applies is also given as `reason` in the states `not_activated`, `disabled` and `configuration_changed`.
- `run_due` starts an attempt only in the state `active`. A wait in another state uses no attempt. `run_due` resolves each `sending` delivery (AC9) in each channel state.

### AC6 — Delivery identity and pinned versions (S29 §Owners, S29-A01, S29-A04, S29-A06)

- One event has at most one `original` delivery for the channel, for each number of `sync` calls, retries, restarts, template changes, configuration changes and activations.
- A delivery pins its preference version, template version and body digest at its insert. The sender, recipient, link base, language and bounds of each attempt come from the pinned version. The host, port, security, username and credential come from the current active version and the environment.
- `Message-ID` is `<K@D>`: `K` is the 64 hex characters of the delivery key or reissue key, and `D` is the domain of the pinned sender in lower case. Each retry of one delivery sends an equal message, byte for byte.
- `Date` is the `created_at` of the delivery. A rendered message whose digest differs from `body_digest` is not sent: the delivery becomes `failed` with `message_refused` and no transport call.
- Before the render, `run_due` checks the pinned document with the rules of AC4 and the pinned `template_version` against the registry. A document or a version that is not valid gives `failed` with `message_refused`, no attempt row and no transport call.
- A released template version keeps its bytes. A test holds the literal SHA-256 of one rendered message of `source-free-outcome-v1` for each language. `src/smi_notifications/AGENTS.md` states the rule. A delivery whose template version is not installed is `failed` with `message_refused`.

### AC7 — Email content and link (S29 §Owners, §Invariants)

- Template `source-free-outcome-v1` gives one plain-text UTF-8 part. The headers are `From`, `To`, `Subject`, `Date`, `Message-ID`, `MIME-Version`, `Content-Type`, `Content-Transfer-Encoding`, `Auto-Submitted: auto-generated` and, for a reissue, `References` with the `Message-ID` of the original.
- Wire form: each byte is ASCII and each line ends with CR LF. `Content-Type` is `text/plain; charset="utf-8"` and `Content-Transfer-Encoding` is `base64` in both languages. The `ko` subject is an RFC 2047 encoded word in UTF-8. `Date` has the RFC 5322 form with `+0000`. The envelope holds the pinned sender and the pinned recipient only.
- The subject and the first body line are one text of this table, in the pinned language:

  | Owner kind, outcome | `en` | `ko` |
  | --- | --- | --- |
  | `task_completion`, `usable_update` | Task completed: usable update | 작업 완료: 사용 가능한 업데이트 |
  | `task_completion`, `partial_update` | Task completed: partial update | 작업 완료: 부분 업데이트 |
  | `task_completion`, `no_usable_update` | Task completed: no usable update | 작업 완료: 사용 가능한 업데이트 없음 |
  | `task_completion`, `failure` | Task failed | 작업 실패 |
  | `volume`, `alert_created` | Monitoring alert saved: volume method | 모니터링 알림 저장됨: 게시량 방법 |
  | `controversy`, `alert_created` | Monitoring alert saved: controversy method | 모니터링 알림 저장됨: 논란 방법 |
  | `engagement`, `alert_created` | Monitoring alert saved: engagement method | 모니터링 알림 저장됨: 참여 방법 |
  | `semantic_shift`, `alert_created` | Monitoring alert saved: semantic shift method | 모니터링 알림 저장됨: 의미 변화 방법 |

- The other body lines are fixed texts of the template: the recorded UTC time, the link `<link_base>/inbox/<owner event ID>`, a line that the link works only where the review application is reachable, a line that the message holds no source evidence, and for a reissue a line that an earlier message about this event can exist.
- The message holds no count, account, topic, query, purpose, campaign name, failure code, score or generated claim. It holds no HTML part, image, attachment or other link.
- The link gives no authority. The application checks the current policy when the address opens.

### AC8 — SMTP transport (S29 §Scope, §Failure, S29-A02)

- `SmtpTransport.send(message, *, endpoint, credential, on_dispatch)` makes one submission for one recipient through the standard library. It verifies the server certificate and the host name. With `starttls`, a server without STARTTLS gives `protocol_unsupported` before any credential leaves the process.
- Test seam for TLS: `SmtpTransport(*, ssl_context=None)`. With null it uses `ssl.create_default_context()`. A context without `CERT_REQUIRED` or without the host name check is refused with `ValueError`. The composition gives no context.
- Test seam for the name lookup: the module `smi_notifications.transport` calls `socket.getaddrinfo` through the imported module `socket`. The lookup is in the time limit of the submission.
- `on_dispatch` is called one time, after the server accepts the sender and the recipient and before the `DATA` command. When it raises, the adapter closes the connection and sends no `DATA`.
- Results:

  | Point | Observation | Code | Class |
  | --- | --- | --- | --- |
  | before `DATA` | refused connection, name failure, timeout, lost connection | `connection_failed` | retry |
  | before `DATA` | certificate, host name or handshake failure | `tls_failed` | retry |
  | before `DATA` | no STARTTLS or no usable AUTH method | `protocol_unsupported` | final |
  | authentication | 4xx, or 5xx | `server_deferred`, or `authentication_refused` | retry |
  | `MAIL FROM` | 4xx, or 5xx | `server_deferred`, or `sender_refused` | retry, or final |
  | `RCPT TO` | 4xx, or 5xx | `server_deferred`, or `recipient_refused` | retry, or final |
  | `DATA` before content | 4xx, or 5xx | `server_deferred`, or `message_refused` | retry, or final |
  | greeting, `EHLO` | 4xx, or 5xx | `server_deferred`, or `protocol_unsupported` | retry, or final |
  | `STARTTLS` | 4xx | `server_deferred` | retry |
  | each point before the first content byte | another SMTP reply that is not the expected one | `connection_failed` | retry |
  | each point before the `DATA` verb leaves, also after `on_dispatch` | a socket failure, a timeout, a reply that is not SMTP or another exception | `connection_failed` | retry |
  | after content | 2xx | `accepted` | accepted |
  | after content | 4xx, or 5xx | `server_deferred`, or `message_refused` | retry, or final |
  | after the `DATA` command | timeout, lost connection, a reply that is not SMTP or another exception | `acceptance_unknown` | uncertain |
  | after content | 3xx | `acceptance_unknown` | uncertain |

- The expected replies are: greeting 220; `EHLO` 250; `STARTTLS` 220; authentication 235, with 334 only as the challenge of the mechanism; `MAIL FROM` 250; `RCPT TO` 250 or 251; `DATA` 354. An SMTP reply has a code of 200 to 599 of three digits, and each line of a reply of several lines has the same code. Each other reply is not SMTP. The named rows of the table apply before the general rows.
- `send` raises no `Exception`. `UnicodeError`, `ValueError`, `RecursionError`, `MemoryError`, `smtplib.SMTPException` and `ssl.SSLError` outside the handshake have the code and class of their point.
- A failure of `QUIT` after a 2xx reply keeps `accepted`.
- One submission ends at most `timeout_seconds` plus 1 second after its start, also when the server sends one byte at a time and when the name lookup does not return.
- The receipt is `{point, reply_code, simulated}`. `reply_code` is an integer of 200 to 599 or null. No receipt, log, error or health value holds the server text, an address, the user name or the credential.
- `SimulatedTransport` (mode `simulated`) calls `on_dispatch`, opens no connection and gives `accepted` with `simulated` true.
- No code of the package retries inside `send`.

### AC9 — Finite delivery processing (S29 §Owners, §Failure, S29-A02)

- `Delivery.run_due(actor, *, deadline, now)` holds the send lock. No other operation of this contract takes the send lock, so NC1 to NC3, `sync`, `purge` and NR1 to NR3 finish while a transport call is open. When another process holds the lock, it returns with 0 attempts and the reason `delivery_busy`.
- With the lock held, it first resolves each delivery in `sending`: an attempt in `prepared` ends with `interrupted_before_dispatch` (class retry), and an attempt in `dispatched` ends with `interrupted_after_dispatch` (class uncertain). This step runs in each channel state. When the current version is `disabled`, or pins another recipient, a delivery with a retry result becomes `cancelled` as in AC5.
- Then it takes `waiting` deliveries with `next_attempt_at` at or before the database time, oldest `next_attempt_at` first, then ID. It starts at most `batch_size` attempts and starts none when less than `timeout_seconds` plus 1 second remain before `deadline`. `deadline` is a value of the monotonic clock and `now` is the function that reads that clock; they have no other use. Each due test and each stored time uses database time. A `waiting` delivery with a null `next_attempt_at` or `-infinity` is due; `infinity` is never due. Null sorts first, then `-infinity`.
- One attempt is: (1) a committed `prepared` row and the state `sending`; (2) the transport call, whose `on_dispatch` commits `dispatched` only when the attempt is still `prepared` and the session lock is still held; (3) a committed result.
- Class accepted gives `accepted`. Class final gives `failed` with the code. Class uncertain gives `uncertain`. Class retry gives `waiting` with `next_attempt_at` = result time + min(`retry_base_seconds` × 2^(attempt number − 1), `retry_max_seconds`), or `failed` with `attempt_limit_reached` when the attempt number equals `max_attempts`.
- No path starts an attempt for a terminal delivery. A result for an attempt that another process resolved changes nothing.
- A transport that raises an `Exception` gives `connection_failed` (class retry) for an attempt in `prepared` and `acceptance_unknown` (class uncertain) for an attempt in `dispatched`. No attempt stays open after the call.
- `authentication_refused` and `protocol_unsupported` end the current call; no other delivery is tried in it. The number of refused logins for `n` due deliveries is at most `n` × `max_attempts`, one for each turn.
- No database transaction or row lock stays open during the transport call.
- The result is `{attempted, accepted, retried, failed, uncertain, waiting, next_due, reason}`.
- `run_due` changes no event, attention, task, alert or publication row, and creates no task.
- `reason` of the result is null or the first of: `delivery_busy`; the channel state or block reason; `authentication_refused` or `protocol_unsupported` of this call.

### AC10 — Uncertain result and reissue (S29 §Scope, §Owners, §Failure, S29-A02, S29-A04, S29-A06)

- An `uncertain` delivery stays `uncertain`. No timer, restart, sync or activation changes it.
- `Notifications.reissue(delivery_id, actor, *, request_id)` needs a human actor with the notification operator setting and a channel state `active`. It accepts a delivery that is the newest delivery of its original (the original and its reissues) and is `uncertain`, `failed`, or `cancelled` when no attempt of it was `dispatched`.
- "No attempt was `dispatched`" is true when the number of stored attempt rows equals `attempt_count` and each `dispatched_at` is null. A `cancelled` delivery with purged attempts is not accepted.
- One function gives `can_reissue`, and NR2, NR3 and NC3 use it. It is true when each of these is true: the notification operator setting is true; the channel state is `active`; the delivery is accepted by the rule above; the number of reissues of the original is below `max_reissues` of the current active version.
- A reissue inserts one `waiting` delivery with `kind` `reissue`, `original_id`, the next `number`, a reissue key, a new `Message-ID`, `requested_by` and the current active preference version. The earlier delivery does not change.
- The number of reissues of one original is at most `max_reissues` of the current active version. A reissue has its own attempts and its own `max_attempts`.
- Two concurrent reissues of one delivery with different request IDs give one new delivery and one refusal `delivery_not_reissuable`.

### AC11 — Attention (S29 §Scope, §Owners, S29-A05)

- `Notifications.mark_read(event_id, actor, *, state, request_id)` sets `read` or `unread` for the owner event ID. A human actor of the workspace can call it. No operator setting is needed.
- When the event has no row, the method first registers it through the `event_refs` value of the owner with the rules of AC3, in the same transaction. An event of an owner that fails gives 503 `unavailable` and no write.
- Attention changes no delivery, outcome, availability or owner row. A delivery result changes no attention row. A read of the inbox changes no attention row.

### AC12 — Runtime component and retention (S29 §UI, §Data)

- The runtime gets the component `notifications` after the monitoring detection components and before `maintenance`. One turn calls, in this order, `sync`, `run_due` and `purge`. The call sites in `CALL_RULES` are `notifications.sync` (`ITEM`), `notifications.run_due` (`COUNTS`) and `notifications.purge` (`ITEM`).
- Only `run_due` can set the installed block or the installed backoff of the component. An exception of `sync` or `purge` counts one failed item, and the next calls of the turn run.
- `sync` and `purge` get `batch_size` of the running configuration as `limit`. Without `[notifications.email]`, `sync` gets 25 and `purge` deletes nothing.
- `delivery_busy` gives the component state `busy`. `authentication_refused` and `protocol_unsupported` are the reason of a turn with an attempt.
- The configured runtime automation can call `sync`, `run_due` and `purge`. It cannot configure the channel, reissue or change attention.
- `turn.next_due` is the `next_due` of `run_due`. A channel state other than `active` gives the component state `waiting` with the state or block reason, and `sync` and `purge` continue. Each kind of the `sync` result with a `reason` counts one failed item with that reason.
- `Notifications.purge(actor, *, limit)` deletes at most `limit` rows of each of two sets, older than `retention_days` of the running configuration in database time: (1) the attempt rows of terminal deliveries by `finished_at` of the delivery, except the newest delivery of an original that is `uncertain` or `failed`; (2) the request rows of NC3 by `finished_at` of the delivery that their receipt names. A request row of NC1 or NC2, and one of NC3 with a receipt that cannot be read, stays. It keeps each event, attention, delivery and preference row, so an old event never gets a second email. Without a preference version it deletes nothing.
- The new members of `STORED_REASONS` are these 15: `not_configured`, `not_activated`, `disabled`, `configuration_changed`, `channel_route_disabled`, `channel_operation_unauthorized`, `channel_credential_missing`, `channel_cost_accounting_uninstalled`, `delivery_busy`, `authentication_refused`, `protocol_unsupported`, `owner_unavailable`, `notification_event_conflict`, `notification_reference_invalid`, `notification_storage_uninstalled`. Each has an EN and a KO text in `discovery.runtimeReason.*` and in `monitoring.storedReason.*`.
- On a database without the notification tables, `sync`, `run_due` and `purge` raise `EvidenceError` with `notification_storage_uninstalled` and create no table.
- Runtime health of an older instance: when an instance has no `notifications` row in `runtime_component_states` and its stored `components` list does not hold `notifications`, that component reads `enabled` false, state `disabled`, null reason and null times. Each other missing row reads as at the base.
- A failure of this component does not change another component. A stop of the process leaves a state that AC9 resolves.

### AC13 — Reads (S29 §UI, AT, result rule)

- NR1 `GET /api/v1/inbox` accepts the one query key `cursor`. It merges the `event_refs` pages of the five owners: newest `created_at` first (`infinity` first, `-infinity` last), then owner event ID descending, then the order of the definition list; 25 items for each page. It gives `{items, next_cursor, owners}`. `owners` gives for each kind `{state}` with `available` or `unavailable`. A failure of one owner keeps the items of the others.
- The cursor is the unpadded base64url text of the canonical JSON of a list of five texts, one for each owner kind in the order of the definition list. Each text is `start`, `end` or a position. A page moves the text of a kind to the `position` of its last item on the page, or to `end` when the kind has no more item. An owner that failed on the page keeps its text, so its items are on a later page. `next_cursor` is null when each text is `end`, and when each text is `start`.
- A cursor gives 400 `invalid_request` when it has more than 1,024 characters, is not in this one form, has five `start` or five `end`, or holds a position that its owner refuses with `invalid_event_page`.
- NR2 `GET /api/v1/inbox/{event_id}` gives `{item, deliveries, result_statement}`. The path IDs of NR2, NC1 and NC3 accept each form that `uuid.UUID` accepts, and each answer holds the canonical lowercase form. An unknown or malformed ID gives 404 `inbox_event_not_found`. The address accepts each completion event ID and each alert `notification_id`, registered or not.
- An item has separate members, and one projection makes the item of NR1 and NR2:
  - `event_id`, `owner_kind`, `created_at`, `outcome`, `subject_id`, `href` (the installed task or alert address);
  - `history`: for a task `{requested_inputs, collected_observations, ingested_observations, quarantined_observations, published_members, remaining_inputs, failure}`; for an alert null;
  - `availability`: for a task `{available_members, unavailable_members, publications}` with `publications` `{publication_id, href, available_members, unavailable_members}`; for an alert `{current_support, facts}`;
  - `campaign`: null or `{campaign_id, shortlist_id, offer_open, reason}`;
  - `attention`: `{state, changed_at}`; an event with no row is `unread` with null;
  - `email`: `{disposition, state, reason, delivery_id, attempt_count, next_attempt_at, finished_at, simulated}` of the newest delivery; an event with no row has the disposition `not_registered` and null in the other keys.
- `facts` holds the values that the installed owner message states, as keys, and is null when the current support is unavailable or a value cannot be read: volume `{sample, baseline_posts, detection_posts, count_bound}`; controversy `{sample}`; engagement `{sample, age_basis, baseline_median, detection_median}`; semantic shift `{sample, direction, baseline_share, detection_share, baseline_negative, baseline_valid, detection_negative, detection_valid}`. `sample` is `synthetic` or `supplied`.
- `deliveries` lists the original and the reissues in the order of `number`, each with its attempts `{number, state, code, reply_code, simulated, prepared_at, dispatched_at, finished_at}`, `attempts_purged`, `message_id`, `kind`, `number`, `template_version`, `preference_version`, `requested_by` and `can_reissue`.
- `result_statement` has the ten installed keys. `decision` is the outcome. `limits` holds `{market_coverage_unknown: true, email_accepted_is_not_received: true, evidence_in_email: false}`.
- NR3 `GET /api/v1/notifications/channel` gives `{state, reason, mode, sender, recipient, link_base, language, configuration_digest, version, frontier_at, recorded_by, recorded_at, notification_operator, sender_configured, counts, attention_needed, attention_needed_truncated}`. `counts` holds the numbers `unread` (registered events only), `waiting`, `sending`, `failed` and `uncertain` (newest delivery of each original). `configuration_digest` is the digest of the running channel document, or null without the table. `sender_configured` is true when `[runtime].components` of the configuration file of the review process holds `notifications`; else false. `attention_needed` lists at most 25 newest deliveries of their original in `uncertain` or `failed`, `uncertain` first, then newest `finished_at`, then delivery ID descending, each `{delivery_id, event_id, state, reason, finished_at, can_reissue}`.
- Each of NR1, NR2 and NR3 reads the notification tables in one read-only snapshot. `counts`, `attention_needed`, `email.state` of the item and the `state` of the last member of `deliveries` agree in one body.
- Only NR3 gives the sender and recipient. A domain alone is not an address: `message_id` holds the domain of the sender. No other output holds a full address or `<local part>@`. No read gives the host, port, user name or the name or value of the credential.
- NR1 and NR2 are governed reads: `compose_governed` with the request time and the owner metadata of the item reads. NR3 is source-free.
- Each read answers 200 with the unreadable marker for a damaged stored value, also a time outside the range of the process in the session time zone. No damaged stored value gives 503. Each read fits the reply budget: `publications` has at most 20 members in NR1 and 100 in NR2, `deliveries` at most 11, `attempts` at most 10, each with a count and a truncated flag. No read writes a row.
- On a database without the notification tables, NR1 and NR2 answer 200 with `not_registered`, and NR3 answers 200 with `state` `not_activated` (`not_configured` without `[notifications.email]`), `reason` `notification_storage_uninstalled` and the count 0 in each key.

### AC14 — Commands (S29 §UI, AT)

- Each command body is `{request_id, payload}`. NC1 `POST /api/v1/inbox/{event_id}/attention`, payload `{state}`. NC2 `POST /api/v1/notifications/channel`, payload `{action, configuration_digest, expected_version}`. NC3 `POST /api/v1/notifications/deliveries/{delivery_id}/reissue`, payload `{}`.
- Check order after the shared server and router checks: (1) authority; (2) payload form; (3) existence of the target; (4) saved request; (5) current state; (6) write. The claim row, the check of the current state and the write are in one transaction under the command lock.
- The request digest is the SHA-256 of the canonical JSON of `[command, target ID, payload]`. The target ID of NC2 is null.
- `expected_version` is an integer of 0 to 2,147,483,646; a boolean, a float and a text are refused. `configuration_digest` is 64 characters of `0-9a-f`. A value outside these forms gives 400 `invalid_notification_payload` before any SQL.
- An equal repeated request gives the saved receipt with the status `duplicate`, also after the state changed. Another body, target or command with the same request ID gives 409 `notification_request_conflict` and writes nothing.
- When the saved receipt of an equal repeated request cannot be read, the answer is `duplicate` with a receipt from the current rows: NC1 the attention row of the event; NC2 the current version; NC3 the newest delivery of the original of the target. A key that the current rows cannot give is the unreadable marker. No row changes.
- Refusals:

  | Reason | HTTP | Command |
  | --- | --- | --- |
  | `notification_operator_required` | 503 | NC2, NC3 |
  | `invalid_notification_payload` | 400 | all |
  | `inbox_event_not_found` | 404 | NC1 |
  | `delivery_not_found` | 404 | NC3 |
  | `notification_request_conflict` | 409 | all |
  | `channel_version_changed` | 409 | NC2 |
  | `channel_configuration_changed` | 409 | NC2 |
  | `channel_not_configured` | 409 | NC2 |
  | `channel_not_active` | 409 | NC2 `disable` (the current version is `disabled`), NC3 (the channel state is not `active`) |
  | `channel_route_disabled`, `channel_operation_unauthorized`, `channel_credential_missing`, `channel_cost_accounting_uninstalled` | 409 | NC2 `activate` |
  | `delivery_not_reissuable` | 409 | NC3 |
  | `reissue_limit_reached` | 409 | NC3 |

- Receipts: NC1 `{status, event_id, attention}`; NC2 `{status, version, state, frontier_at}`; NC3 `{status, delivery_id, original_id, number, message_id}`. `status` is `recorded`, `unchanged` or `duplicate`. No receipt holds an address.
- No command opens a connection to the mail server. NC3 returns before the send; the runtime sends.
- On a database without the notification tables, each command gives 503 `unavailable` and writes no row.

### AC15 — Readiness and authority (S29 §Invariants)

- `readiness` gives `installed` true for `email`. The prerequisite `email_transport_uninstalled` is gone. The prerequisites of an enabled email route are, when they apply: `email_configuration_required`, the installed secret codes, `credential_reference_required` and `operation_authorization_required` (mode `provider`), and `email_cost_accounting_uninstalled` when `scope_id` is set. `source_use_authorization_required` does not occur for `email`. `live_acceptance` is `unverified` for the mode `provider`.
- `email_configuration_required` applies when the route is enabled and `[notifications.email]` is absent.
- The bootstrap `capabilities` holds `notification_operator` when it is true. `ReviewApp` gets the channel document and one boolean for the credential, and never the credential value.
- S29 starts no operation of the cost owner. A `scope_id` on `routes.email` blocks the channel with `channel_cost_accounting_uninstalled`.

### AC16 — Screen N1 and the inspector kind (S29 §UI)

- `GET /inbox` and `GET /inbox/{id}` serve one client shell. The server makes no owner read for them. An ID in a form that `uuid.UUID` accepts gives the shell with the canonical lowercase ID. A malformed ID gives the shell with the escaped ID. For an unknown or malformed ID the status is 200 and the screen shows the not-found text. The query of both addresses has no effect. `GET /inbox/` stays 404. The `<title>` texts stay "Completion inbox" for `/inbox` and "Task completion" for `/inbox/{id}`. The navigation destination `inbox` does not change.
- New client modules `inbox.mjs` (DOM and effects), `inbox-form.mjs` (the pure functions `reduceInbox` and `offers`) and `inbox-display.mjs` (the display schema, the code maps and one total render function). `http.py` serves them. `entry.mjs` mounts the screen on `[data-inbox]`.
- Each item shows five separate parts with their own labels: outcome, history, current availability, attention and email status. The texts of the six delivery states are:

  | State | `en` | `ko` |
  | --- | --- | --- |
  | `waiting` | Email waiting to be sent | 이메일 전송 대기 중 |
  | `sending` | Email is being sent | 이메일 전송 중 |
  | `accepted` | Email accepted by the mail server | 메일 서버가 이메일을 접수함 |
  | `failed` | Email not sent | 이메일을 보내지 못함 |
  | `uncertain` | Email result not known | 이메일 전송 결과를 알 수 없음 |
  | `cancelled` | Email cancelled | 이메일 취소됨 |

- The email part of an item in `uncertain` (label, state text and reason text) holds none of these letter groups, in any letter case: `fail`, `error`, `실패`, `오류`.
- The disposition `before_frontier` shows "Before the activation" (`활성화 이전`), key `inbox.disposition.before_frontier`. The label of the count `unread` is "Unread (registered events only)" (`읽지 않음(등록된 이벤트만)`), key `inbox.channel.unread`. With `sender_configured` false the panel shows "This configuration runs no email sender. No email leaves." (`이 설정은 이메일 발신 프로세스를 실행하지 않습니다. 이메일이 전송되지 않습니다.`), key `inbox.channel.senderMissing`; with true it shows "The runtime configuration has the email sender." (`런타임 설정에 이메일 발신 구성 요소가 있습니다.`), key `inbox.channel.senderConfigured`.
- An owner kind with the state `unavailable` shows its named text above the list.
- The channel panel is before the list. It shows the channel state, the mode, the sender, the recipient, the frontier, the counts and the deliveries of `attention_needed` with one control "Send again" for each `can_reissue`. The deliveries part of `/inbox/{id}` has the same control for each `can_reissue` of `deliveries`; the inspector shows the link to `/inbox/{id}` in its place. For the mode `simulated` it shows that no real email is sent.
- S29 adds the inspector kind `outcome_link`. The list opens it for one item with the `event_id`. The inspector reads NR2 and shows the item, its deliveries, its result statement and the links to the task or alert, the publications, the campaign and the offer. `/inbox/{id}` shows the same content with the same render function, with the control "Send again" as the one difference.
- A completion with `offer_open` shows the one link `/?view=offer&offer=<event_id>`. The screen has no control that regenerates.
- Each visible text comes from EN and KO catalog keys `inbox.*`. Each value of these sets has one EN and one KO text: each closed set of this contract; the 15 refusal reasons; the receipt statuses; the attempt states and delivery kinds; `not_registered` and `notification_storage_uninstalled`; the task failure phases and `TASK_FAILURE_CODES`; the campaign reasons `published_support_unavailable` and `no_new_usable_evidence`; the values of `current_support`, `count_bound`, `age_basis`, `direction` and `sample`; the ten keys and the three `limits` keys of `result_statement`; the owner states `available` and `unavailable`. An unknown value shows the "unknown code" text. A registered failure code outside the map shows its stored text as an escaped code with the "unknown code" label. `tools/check_client.mjs` passes.

### AC17 — Client state model (S29 §UI, AT, catalog C6.13)

- State facts of `inbox-form.mjs`, in screen memory only:

  | Fact | Start event | End events |
  | --- | --- | --- |
  | F1 `items` (pages of NR1 or one NR2) | an applied `itemsLoaded` | (e1) the next applied `itemsLoaded`; (e2) `itemsWithheld` |
  | F2 `channel` (NR3) | an applied `channelLoaded` | (e3) the next applied `channelLoaded`; (e4) `channelWithheld` |
  | F3 `in_flight` `{command, target, request_id, body}` | `submit`; `resend` | (e5) `accepted`, (e6) `duplicate`, (e7) `refused`, (e8) `conflict`, (e9) `uncertain`, each for that `request_id` |
  | F4 `uncertain` `{command, target, request_id, body}` | `uncertain` | (e10) a result of the `resend` other than `uncertain`; (e11) `discardUncertain` |
  | F5 `notice` `{command, target, reason}` | `refused`; `conflict` | (e12) the next `submit`; (e13) `dismissNotice` |
  | F6 `receipt` `{command, target, status, floor}` | `accepted`; `duplicate` | (e14) the next `submit`; (e15) `dismissNotice` |
  | F7 `last_items_read`, F8 `last_channel_read` | the first applied read of its kind | never |

- F7: `last_items_read` holds one read number for each page index of the list; a read compares with the entry of its page.
- `floor` holds the lowest NR1/NR2 and NR3 read numbers that can hold the result of the command. The `floor` of the last receipt stays after F6 ends and a later receipt replaces it.
- Rules:
  - R1 A read with a number below F7 or F8 of its kind, or below the `floor` of its kind, changes nothing.
  - R2 While F3 or F4 is set, no command starts, except `resend` from F4.
  - R3 `resend` sends the retained `request_id` and body unchanged. No resend is automatic.
  - R4 `refused` and `conflict` set F5 with the reason. The next `submit` has a new `request_id`.
  - R5 Each `accepted`, `duplicate` and `conflict` starts exactly one read of NR3 and one read of the open NR1 pages or NR2. `refused` and `uncertain` start no read.
  - R6 `localeChanged`, `readFailed`, `focus` and `timer` change no fact F3 to F6.
  - R7 A result for a `request_id` that is not in F3 changes nothing.
  - R8 `itemsWithheld` and `channelWithheld` end only the fact of their read. F3 and F4 stay.
  - R9 A command body takes its heads from the newest applied read: NC2 takes `configuration_digest` and `version` from F2.
  - R10 Each reachable state offers at least one control or shows its named text of the control table.
- HTTP result to event: 2xx gives `accepted` (`recorded`, `unchanged`) or `duplicate`; 409 gives `conflict`; 400, 403, 404, 413, 415 and a 503 with a reason give `refused`; another 5xx, a network failure and a timeout give `uncertain`.
- Controls (`offers(state)`; the first matching row applies to the commands; list links and "Load more" stay in each row with F1):

  | Row | State | Offered | Text |
  | --- | --- | --- | --- |
  | C1 | F3 set | none | the command is in progress |
  | C2 | F4 set | `resend`, `discardUncertain` | the result is not known |
  | C3 | no F1 and no F2 | none | loading or read failure |
  | C4 | F1 set | for each item `markRead` or `markUnread`, the opposite of its state | none |
  | C5 | F2 set, operator, `not_activated`, `disabled` or `configuration_changed`, `reason` null | `activate` | the state |
  | C6 | F2 set, operator, version `active` | `disable` | the state |
  | C7 | F2 set, operator, `active`, `can_reissue` | `reissue` for that delivery of `attention_needed` or of `deliveries` in F1 | the delivery state |
  | C8 | F2 set, not operator | none of `activate`, `disable`, `reissue` | the operator setting is required |
  | C9 | F2 set, `not_configured` | none of `activate`, `disable`, `reissue` | the configuration is required |
  | C10 | F2 set, operator, `not_activated`, `disabled`, `configuration_changed` or `blocked`, `reason` not null | not `activate` | the state and the text of `reason` |

  Rows C4 to C10 can apply together; C9 applies before C6. In `configuration_changed` with a null `reason` both `activate` and `disable` are offered. F5 or F6 also offers `dismissNotice`.
- Focus: after a rebuild the focus stays on the same control of the same item or delivery. When that control is gone, the focus goes to the first match: the opposite attention control of the item, the notice, the channel heading, the screen heading.

  | Focus place | Event | Focus after |
  | --- | --- | --- |
  | `markRead` of an item | `accepted` | `markUnread` of that item |
  | `markUnread` of an item | `accepted` | `markRead` of that item |
  | `reissue` | `accepted` | the notice |
  | `activate` | `accepted` | `disable` |
  | `disable` | `accepted` | `activate` |
  | `resend` | a result | the notice |
  | `discardUncertain` | the action | the channel heading |
  | `dismissNotice` | the action | the screen heading |
  | "Load more" | the page loads | the first new item |
  | an item that opens the inspector | the inspector closes | that item |
  | each place | a revalidation with the same control | that control |

### AC18 — Model checker (S29 §UI, catalog C6.13)

- `tests/client/inbox-form-check.mjs` explores each order of events up to the profile depth against a model world with two items, one uncertain delivery, two configuration digests, a second tab, a runtime that finishes a delivery, a lost response, a late result, an older read after a newer read and a language change.
- The event alphabet is fixed: `itemsLoaded(newer)`, `itemsLoaded(older)`, `itemsWithheld`, `channelLoaded(newer)`, `channelLoaded(older)`, `channelWithheld`, `readFailed`, `markRead(a)`, `markUnread(a)`, `markRead(b)`, `activate`, `disable`, `reissue`, `resend`, `discardUncertain`, `dismissNotice`, `accepted`, `duplicate`, `refused`, `conflict`, `uncertain`, `lateResult`, `otherTabChanges`, `runtimeFinishes`, `localeChanged`.
- The model computes each expected fact from the events and the rule text of AC17, not from the reducer state. Each rule R1 to R10 has a positive oracle. An exemption cites a rule ID of AC17.
- `tests/client/inbox-form.test.mjs` runs the default profile and 25 mutations: one for each rule R1 to R10 and one for each end event e1 to e15. Each mutation fails the checker.
- The default profile has depth 7 and at most 2,000,000 states. The checker returns `{states, transitions, depth, exhausted, seconds, rules, controls}`. `controls` is the table of the controls that each reached control row offered. The test asserts `depth` 7, `exhausted` true, `states` above 1,000 and at most 2,000,000, `states` and `transitions` equal to two constants of the test file, and each row C1 to C10. The constants are the counts of the first run over the final reducer; the implementation report states them. A change of the reducer or of the model sets them again from a run with `exhausted` true. `seconds` of the default profile and of the deep profile (depth 10) is recorded in the implementation report and is not asserted.

### AC19 — Freshness (S29 §UI, S29-A03, S29-A07)

- Each read goes through the installed freshness utility with one key for each open read: `inbox:` and the JSON text of the cursor; `inbox-item:<event_id>`; `inbox-channel`.
- When a revalidation of the first page gives another `next_cursor`, the client drops the later pages and loads them again in order, up to the count of pages that were open.
- Read kinds and results:

  | Read | Changed body | 404 | 5xx or network failure | Lease end |
  | --- | --- | --- | --- | --- |
  | NR1 | replaces F1 | not applicable | keeps F1 until the lease ends; then withholds | withholds F1 |
  | NR2 (page or inspector) | replaces F1 or the inspector | clears it and shows not found | keeps it until the lease ends; then withholds | withholds it |
  | NR3 | replaces F2 | not applicable | keeps F2 until the lease ends; then withholds | withholds F2 |

- After a withdrawal, the next successful revalidation removes each publication link, alert fact and offer link that needed the support. The outcome, the history, the attention and the email status stay.

### AC20 — Retire the English pages (S29 §UI, S29-A07)

- `src/smi_review/inbox_views.py` and its two server branches in `app.py` are removed. The addresses `/inbox` and `/inbox/{id}` stay. No form or `POST` route of the inbox exists at the base, and S29 adds none outside `/api/v1`. `/inbox/{id}/regenerate` stays 404.
- The base renders are recorded in `tests/fixtures/s29/` with `make_legacy.py` and `MANIFEST.sha256`, before the first edit of the code. The base commit has S23, S24 and S27 installed. `make_legacy.py` and the manifest name that commit. P10, P11, P17 and P18 come from the installed engagement and semantic shift owners.
- Rows P1 to P34 of the parity table hold for the real render of the N1 modules over recorded reads of the same database rows.
- Each installed link to `/inbox` and `/inbox/<completion event ID>` opens the same event. A link with an uppercase UUID, with braces or without hyphens opens it also.

### AC21 — Documentation (S29 §Data)

- New `src/smi_notifications/AGENTS.md` with the sibling `CLAUDE.md` symlink. New ADR `0029-source-free-external-notifications.md` with the status "proposed"; when 0029 is not free at the merge, the next free number. The ADR list of `docs/README.md` names it.
- `GLOSSARY.md` gets one entry each for attention, delivery, uncertain result, send again and activation frontier.
- Changed: `docs/architecture.md`, `docs/data-model.md` (seven tables, the ERD, the count), `docs/development.md` (each key of AC4, the component list, the operator flag), `docs/functional-requirements.md`, `docs/local-review.md`, `docs/monitoring.md`, `docs/tasks.md`, `docs/user-guide.md` (activation, states, uncertain result, reissue, disable), `docs/source-integrations.md`, `docs/costs.md`, `docs/client-review-checklist.md`, `docs/roadmap.md`, `docs/knowledge.md`. The S29 planning row of `docs/local-review.md` says "installed".
- Changed `AGENTS.md`: `src/smi_tasks/notifications`, `src/smi_monitoring` and its alert modules, `src/smi_review`, `src/smi_review/configuration`, `src/smi_review/static/client`, `src/smi_runtime`.
- `docs/development.md` and `docs/user-guide.md` show `timeout_seconds`, `max_attempts`, `retry_base_seconds`, `retry_max_seconds`, `batch_size`, `max_reissues` and `retention_days` as "operator value".
- `docs/user-guide.md` states in one sentence each: the event time comes from the clock of its owner and the frontier is database time, so a clock difference can move an event across the frontier; a refused login is tried one time for each turn for each due delivery up to `max_attempts`, and the operator can disable the channel; without the component `notifications` no email leaves.
- These seven files hold the two sentences "An accepted email is not proof of receipt." and "Actual delivery validation belongs to S31.": `docs/user-guide.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/source-integrations.md`, `docs/client-review-checklist.md`, `src/smi_notifications/AGENTS.md` and the new ADR.
- The active documents are the Markdown files that `git ls-files` gives in `docs/` without `docs/adr/`, `README.md`, `GLOSSARY.md` and each `AGENTS.md`. None of them holds one of these texts, in any letter case and with each run of white space read as one space:

  | Text | File at the base |
  | --- | --- |
  | `Email transport stays uninstalled` | `docs/architecture.md` |
  | `External transports are future work` | `docs/architecture.md` |
  | `email_transport_uninstalled` | `docs/development.md` |
  | `S02 sends no email` | `docs/development.md` |
  | `External transports stay later work` | `docs/local-review.md` |
  | `latest 100 task completions` | `docs/local-review.md` |
  | `up to 100 notifications for each method` | `docs/local-review.md` |
  | `Notifications are local and require no external transport` | `docs/monitoring.md` |
  | `future email routes` | `docs/source-integrations.md` |
  | `Read and unread flags, external transports` | `docs/tasks.md` |
  | `No email, Slack or push transport is installed` | `docs/tasks.md` |
  | `There is no email or Slack delivery transport` | `docs/user-guide.md` |
  | `Email transmission is still not installed` | `docs/user-guide.md` |
  | ``Render `/inbox` and completion detail through `CompletionInbox` `` | `src/smi_review/AGENTS.md` |
  | ``Compose the alert owner's latest-100 source-free notifications beside `CompletionInbox` `` or its S23 form `` `/inbox` composes the latest 100 `` | `src/smi_review/AGENTS.md` |
  | `Email sending and business setup commands belong to later tickets` | `src/smi_review/configuration/AGENTS.md` |

- The bound of 100 stays in the documents only for `CompletionInbox.list` and `notifications(actor)`. The `/inbox` rows of `docs/local-review.md` and the lines of `docs/user-guide.md` and `docs/tasks.md` that describe the `/inbox` pages describe N1.
- The checklist section has at most six cases and says that it is not a build gate.

### AC22 — Installed behaviour that stays (S29 §Invariants)

- A delivery result, a missing channel or a failure of the notification owner changes no task outcome, task state, alert, assessment, publication or schedule.
- `list-inbox`, `inspect-completion` and `reconcile-completions` keep their arguments, output and exit codes.
- The worker completion transaction and the alert transactions do not change. The check compares the source text of these functions at the base commit and at the head, and each pair is equal: `OfflineTaskWorker._finish` and `_refuse_before_dispatch`; `CompletionInbox.reconcile`, `list`, `read`, `read_task` and `_view`; `QuantitativeAlerts.detect_with_disposition` and `notifications`; `SemanticAlerts._detect` and `notifications`; `EngagementAlerts.assess_with_disposition` and `notifications`; the S24 function that inserts its alert row, and `notifications` of that owner. The check runs for the implementation report and is not a test of the suite. A shared helper that `event_item` needs is a new function.
- A configuration without the new keys keeps its digest, its runtime components and its readiness for each route other than `email`.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| E1 | C6.1 | `migrate` on a database with the S27 tables; then again | seven new tables; second call: no change of schema or rows | AC1 |
| E2 | C6.2 | `migrate` on a database with three completed tasks and one alert | 0 rows in each notification table; 0 transport calls | AC1 |
| E3 | C3.5 | SQL insert of state `sent`, channel `slack`, attention `seen` | each refused by a CHECK | AC1 |
| E4 | C6.10 | SQL insert of a second `original` for one event | refused by the partial UNIQUE index | AC1, AC6 |
| E5 | new | Task with purpose `secret-purpose`, handle `secret-handle`; full send with `ScriptedTransport` whose reply text is `queued as secret-queue` | each notification table as text holds none of the three values and no credential value; the addresses are in `notification_preferences` only | AC1, AC8 |
| E6 | C2.8 | 250 completions; `event_refs(limit=100)` and its `next_before` two times | 100, 100, 50 references; each ID one time; last `next_before` null | AC2 |
| E7 | C2.8 | `event_refs` with limit 0, 101, `True` | `invalid_event_page` before any SQL | AC2 |
| E8 | C3.7 | SQL: `created_at` `infinity` and `-infinity` on two events of each owner | first and last in the order; `created_at` is the marker; no exception | AC2 |
| E9 | C2.11 | The `next_before` of a page that ends on the `infinity` row | accepted; the next page follows | AC2 |
| E10 | C6.1 | `event_refs` and `event_item` of each alert owner without its tables | `refs` `[]`, item null; no table created | AC2 |
| E11 | new | Event of workspace `other` | absent from `refs`; `event_item` null | AC2 |
| E12 | C2.8 | 101 volume alerts | `notifications(actor)` keeps the newest 100; `event_refs` reaches 101 | AC2 |
| E13 | C6.12 | Withdraw all support of an alert; `event_refs` of each owner, with each SQL statement recorded | equal references before and after; each statement keeps the table and column rule of AC2; near-miss control: the recorded statements of `notifications` fail the rule | AC2 |
| E14 | C5.5 | `ast` scan of `src/smi_notifications` for imports and for table names of other owners in SQL | none; near-miss control: a copy with `FROM acquisition_tasks` fails the scan | AC2 |
| E15 | C6.1 | Results of `list`, `read`, `read_task`, `reconcile` and `notifications` for one fixed database, before and after S29 | equal | AC2, AC22 |
| E16 | C6.10 | S29-A01: one completed task and one alert of each of the four methods, channel active; `sync` five times, with a restart between | five events, five attention rows, five deliveries; the IDs do not change | AC3, AC6 |
| E17 | C6.10 | Two `sync` calls at the same time (barrier before the insert) | one event and one delivery for each reference | AC3 |
| E18 | new | Event B (newer) commits and is registered; then event A with an older `created_at` commits; 150 newer events exist; `sync` with limit 50 until `sweep_completed` | A is registered; its disposition uses its own time | AC3 |
| E19 | C2.8 | 260 events, limit 100 | the sweep ends in the third call; `sweep_before` null; each event registered; each `next_attempt_at` is the database time of its insert | AC3 |
| E20 | C6.4 | The controversy port raises `OperationalError` | `reason` `owner_unavailable` for `controversy`; the other four kinds register | AC3 |
| E21 | C6.4 | Process stop after the event insert and before the commit | no event, no attention, no delivery; the next `sync` registers all three | AC3 |
| E22 | C3.7 | Reference with `created_at` `infinity`, channel active | `event_time_unreadable`, no delivery; the inbox shows the item | AC3 |
| E23 | new | The same UUID as a completion event ID and as a volume `notification_id` | second kind: `notification_event_conflict`; the first event is unchanged | AC3 |
| E24 | C6.10 | `sync` and `activate` at the same time, both orders (barrier) | the disposition agrees with the version that the transaction read; never two deliveries | AC3, AC5 |
| E25 | C6.2 | `sync` on five owners | no row of a task, alert or completion table changes | AC3, AC22 |
| E26 | C6.5 | `reconcile` of `CompletionInbox` inserts a completion with a finish time before the frontier | `before_frontier`; no delivery | AC3, AC5 |
| E27 | C2.5 | `[notifications.email]` without each of its 15 keys in turn | `invalid_notification_configuration`, prerequisite `notifications.email.<key>` | AC4 |
| E28 | C3.5 | An unknown key `bcc`; a table `[notifications.slack]`; the email value as a string | `unknown_key` at `notifications.email`; `unknown_key` at `notifications`; `invalid_table` at `notifications.email`; no error text holds `bcc` or `slack` | AC4 |
| E29 | C3.5 | `sender`: `a@b@example.invalid`; `A <a@example.invalid>`; `a@example.invalid,b@example.invalid`; `a@example.invalid\r\nBcc: x@example.invalid`; `é@example.invalid`; empty; 255 characters; local part of 65 | each refused; the error text does not hold the value | AC4 |
| E30 | C3.5 | S29-A05 `link_base`: `http://192.0.2.1:8000`; `http://127.0.0.1`; `https://u:p@review.example.invalid`; `https://review.example.invalid/x`; `https://review.example.invalid?x=1`; `https://review.example.invalid#x`; `javascript:alert(1)`; `//review.example.invalid` | each refused | AC4 |
| E31 | C3.9 | `http://127.0.0.1:8000`; `http://localhost:8000`; `http://[::1]:8000`; `https://review.example.invalid`; `https://review.example.invalid:8443` | each accepted | AC4 |
| E32 | C2.7 | Each integer key at its minimum minus 1, minimum, maximum, maximum plus 1; `true`; `1.0`; an integer of 5000 digits | the two inner values accepted; the others `invalid_bound` or `configuration_unreadable`; no other exception | AC4 |
| E33 | C2.7 | `retry_max_seconds` 59 with `retry_base_seconds` 60; then 60 | refused; accepted | AC4 |
| E34 | C6.5 | The digest of the installed example file and of a file with `notification_operator = false` | equal to the base digests | AC4, AC22 |
| E35 | C4.1 | `--notification-operator` with the file value `false`; `--no-notification-operator` with `true`; no flag | true; false; the file value | AC4 |
| E36 | C3.5 | `notification_operator = "yes"` | `invalid_boolean`, `review.notification_operator` | AC4 |
| E37 | C6.9 | S29-A05: NC2 `activate` with the current digest and `expected_version` 0 | version 1, `active`, frontier = transaction time; receipt `recorded` | AC5, AC14 |
| E38 | C6.5 | Ten events before the activation, registered before or after it; one event after it | ten without a delivery; one delivery | AC5 |
| E39 | new | An event with `created_at` equal to the frontier; one microsecond later | `before_frontier`; `planned` | AC5 |
| E40 | C6.8 | The process clock is 1 s behind and 10 ms ahead of the database at the activation | the frontier is the database time in both cases | AC5 |
| E41 | C2.9 | Active version 1; an event is created and not registered; `activate` version 2 with another `timeout_seconds`; `sync` | frontier of version 2 = frontier of version 1; the event gets one delivery with version 2 | AC5 |
| E42 | C2.9 | Active; `disable`; an event; `sync`; `activate`; `sync` | the event has `channel_inactive` and never a delivery | AC5 |
| E43 | C6.6 | S29-A04 recipient disablement: three deliveries (`waiting`, `accepted`, `uncertain`); `disable` | `cancelled` with `recipient_disabled`; the other two unchanged; 0 later attempts | AC5 |
| E44 | C6.10 | `disable` while an attempt is `dispatched`; the transport then gives 2xx, 4xx, and a lost connection | `accepted`; `cancelled` with `recipient_disabled`; `uncertain` | AC5, AC9 |
| E45 | C2.9 | `activate` with another recipient; one `waiting` and one `accepted` delivery of the first recipient; then `sync` | `cancelled` with `recipient_replaced`; `accepted` unchanged; no delivery to the new recipient for these two events | AC5, AC6 |
| E46 | C6.6 | Change `host` in the file, restart, no activation; one due delivery | channel `configuration_changed`; 0 attempts; the attempt count is unchanged; new events still register with version 1 | AC5 |
| E47 | C6.6 | Each channel state and block reason, and two causes at the same time (`disabled` and changed digest; route disabled and no credential; `not_activated` and route disabled) | the first line of AC5 in the order; the block reasons in the order of the definition list; the third gives `not_activated` with `reason` `channel_route_disabled` | AC5 |
| E48 | C6.10 | Two `activate` commands with `expected_version` 1 at the same time | one version 2; one 409 `channel_version_changed` | AC5, AC14 |
| E49 | new | `activate` with the document of the current active version | `unchanged`; no new version | AC5 |
| E50 | C6.6 | S29-A04: delivery pinned to version 1 and template v1 after one 4xx; then a new template `v2` in the registry and version 2 with another language, link base and sender domain; retry | the second message equals the first byte for byte; one delivery; `Message-ID` equal | AC6 |
| E51 | C6.6 | E50 with a new `host` in version 2 | the retry uses the new host | AC6 |
| E52 | new | S29-A06: fixed workspace, kind, ID and recipient | the literal expected `Message-ID` computed by an independent SHA-256 in the test | AC6 |
| E53 | new | Recipients `User@Example.invalid` and `User@example.invalid`; `user@example.invalid` | the first two give one key; the third gives another key | AC6 |
| E54 | C3.7 | SQL: `body_digest` changed; pinned `document` `{}`, `7`; `template_version` `gone-v0` | `failed` with `message_refused`; 0 attempt rows; 0 transport calls; the reads give 200 | AC6, AC13 |
| E55 | C5.1 | Each row of the text table of AC7 in `en` and `ko` | the literal subject and first line; the parsed message has the listed headers and no other | AC7 |
| E56 | new | S29-A03: a volume alert with the topic `cushion` and counts 1 and 4; a task with a purpose and a failure code | the message holds none of these values | AC7 |
| E57 | new | The rendered `ko` message parsed with the standard library | one `text/plain` UTF-8 part; no line above 998 bytes; no bare CR or LF | AC7 |
| E58 | new | The link of each of the five owner kinds, opened in the review application | the shell; NR2 gives the same event | AC7, AC13 |
| E59 | new | S29-A06: a reissue | `References` equals the `Message-ID` of the original; the line about an earlier message is present | AC7, AC10 |
| E60 | C8.1 | `SmtpTransport` against `StubSmtpServer`: 250 after content | `accepted`; the server received one message with the expected bytes and one recipient | AC8 |
| E61 | C8.1 | One stub case for each row of the result table of AC8, through the injected `ssl.SSLContext` for `starttls` and `implicit_tls` | the code and class of the row | AC8 |
| E62 | new | The server closes after content; answers `banana`; never answers | `acceptance_unknown` in each case | AC8 |
| E63 | new | The server sends `250` and closes before `QUIT` | `accepted` | AC8 |
| E64 | new | The server sends one byte of the greeting each second; `timeout_seconds` 2 | `connection_failed` in at most 3 s | AC8 |
| E65 | new | The same after content | `acceptance_unknown` in at most 3 s | AC8 |
| E66 | new | `starttls` and a server that does not list STARTTLS | `protocol_unsupported`; the server received no AUTH command | AC8 |
| E67 | new | The TLS context of the product adapter; a stub with a certificate that the default context does not trust; a trusted certificate for another host name; an injected context with `CERT_NONE` or without the host name check | certificate required, host name checked; `tls_failed`; `tls_failed`; `ValueError`; the composition gives no context | AC8 |
| E68 | new | `on_dispatch` raises | the server received no `DATA`; the connection is closed | AC8, AC9 |
| E69 | C3.12 | A reply of 1 MiB, a reply with NUL bytes, a reply with the credential text | the code of the row; the receipt holds the number only | AC8 |
| E70 | C5.4 | The reply codes 199, 600, `2xx`, 99999, before the `DATA` verb and after content | `reply_code` null; `connection_failed` before; `acceptance_unknown` after | AC8 |
| E71 | new | Mode `simulated`; sockets blocked by the test | `accepted`, `simulated` true, 0 connections | AC8 |
| E72 | new | S29-A02: `connection_failed`, restart, `server_deferred`, restart, `accepted` | three attempts, one delivery `accepted`, one `Message-ID` | AC9 |
| E73 | C2.7 | `retry_base_seconds` 60, `retry_max_seconds` 200, `max_attempts` 5; five retry results | waits of 60, 120, 200 and 200 s after each result; then `failed` with `attempt_limit_reached` | AC9 |
| E74 | C2.7 | `max_attempts` 1 and one retry result | `failed` with `attempt_limit_reached` after 1 attempt | AC9 |
| E75 | C6.4 | The process ends in `prepared` (real child process) | the next call: `interrupted_before_dispatch`, then a new attempt after the wait | AC9 |
| E76 | C6.4 | The process ends after `dispatched` (real child process); the stub server received the message | `uncertain` with `interrupted_after_dispatch`; 0 later sends in ten calls | AC9, AC10 |
| E77 | C6.4 | The result commit fails after 2xx (connection lost) | the next call gives `uncertain`; no second send | AC9 |
| E78 | C6.10 | Two `run_due` calls at the same time | one sends; the other gives `delivery_busy` and 0 attempts | AC9 |
| E79 | C6.10 | The lock session is lost in `prepared`; a second process resolves the attempt; then the first process calls `on_dispatch` | `on_dispatch` raises; the first process sends no `DATA` | AC9 |
| E80 | C6.10 | The lock session is lost after `dispatched`; a second process sets `uncertain`; then the first gets 2xx | the delivery stays `uncertain` | AC9 |
| E81 | C2.2 | 30 due deliveries, `batch_size` 10 | 10 attempts, oldest due first; `waiting` 20 | AC9 |
| E82 | C2.8 | `deadline` in 5 s, `timeout_seconds` 10, one due delivery | 0 attempts; the delivery is `waiting`; `next_due` is its time | AC9 |
| E83 | C6.8 | The process clock is 1 s behind and 1 h ahead of the database; `next_attempt_at` in 30 s of database time | no attempt in both cases | AC9 |
| E84 | new | Three due deliveries and `authentication_refused` for the first | one attempt in this call; the other two keep their count | AC9 |
| E85 | new | A transport that reads `pg_locks` and the session state during `send` | no open transaction and no row lock of the runner | AC9 |
| E86 | C6.2 | Attempts with each result class | task, alert, publication, event and attention rows are unchanged; no new task | AC9, AC22 |
| E87 | C6.9 | S29-A04: NC3 for an `uncertain` delivery | one new `waiting` delivery, number 1, another `Message-ID`, `requested_by`; the original stays `uncertain` | AC10, AC14 |
| E88 | C6.9 | NC3 for a delivery in `waiting`, `sending`, `accepted`; for a `cancelled` one with an attempt that was `dispatched`; for one with a newer reissue | 409 `delivery_not_reissuable`; no row | AC10 |
| E89 | C2.7 | `max_reissues` 2 and three reissues, each after a `failed` | numbers 1 and 2; the third gives 409 `reissue_limit_reached`; with 0 the first is refused | AC10 |
| E90 | C6.10 | Two NC3 with different request IDs at the same time | one delivery; one 409 `delivery_not_reissuable` | AC10 |
| E91 | C6.6 | An `uncertain` delivery; 50 turns, a restart, `activate` of a new version | unchanged; 0 attempts | AC10 |
| E92 | C2.9 | Reissue after the recipient changed in version 2 | the reissue pins version 2; its key and `Message-ID` are new; the original does not change | AC10 |
| E93 | C6.6 | NC3 in each channel state other than `active` | 409 `channel_not_active` | AC10, AC14 |
| E94 | C6.9 | NC1 `read`, `unread`, `read` with three request IDs | the last state is `read`; three receipts | AC11 |
| E95 | C6.9 | NC1 `read` (r1), `unread` (r2), then r1 again | `duplicate` with the receipt of r1; the state stays `unread` | AC11, AC14 |
| E96 | C6.1 | NC1 for an event that `sync` did not register; channel active, event after the frontier | event, attention `read` and one delivery; a later `sync` adds nothing | AC11 |
| E97 | C6.12 | S29-A05: `failed` and `uncertain` results on a `read` item; `read` on a `failed` item | attention stays `read`; the delivery stays `failed` | AC11 |
| E98 | C6.2 | NR1, NR2, NR3 and both shells ten times | 0 rows written; attention unchanged | AC11, AC13 |
| E99 | C5.1 | `COMPONENTS`, the tick order and `CALL_RULES` | `notifications` directly before `maintenance`; `sync` `ITEM`, `run_due` `COUNTS`, `purge` `ITEM` | AC12 |
| E100 | C6.1 | A runtime file without `notifications` in `components` | the owner is not constructed; the other components are unchanged; the inbox shows all items | AC12, AC13 |
| E101 | C6.4 | `sync` with one failed owner; `run_due` raises `OperationalError`; `run_due` raises `EvidenceError`; `purge` raises `EvidenceError` | one failed item; the installed backoff; the installed block of the component until the next start; one failed item and the next turn sends; the other components continue in each case | AC12 |
| E102 | C6.6 | Each channel state other than `active` in one turn | component `waiting` with the reason; events registered | AC12 |
| E103 | C5.4 | Each reason that the component can store, written and read through the runtime store | equal value; EN and KO text in both runtime maps | AC12 |
| E104 | C2.8 | `retention_days` 30; `accepted` deliveries that finished 29 days, 30 days and 1 s, and 60 days ago; one `waiting` delivery | the attempts of the second and third are deleted; the delivery rows stay; the `waiting` one is unchanged | AC12 |
| E105 | C6.5 | E104, then a full sweep | no new event and no new delivery | AC12, AC6 |
| E106 | new | The automation calls `configure_channel`, `reissue`, `mark_read`; an unknown automation calls `run_due` | the installed actor refusal each time; no row | AC12, AC5 |
| E107 | C6.7 | NR1 item and NR2 item of the same event | equal in each member | AC13 |
| E108 | C2.8 | 60 events of five kinds with interleaved times and equal times | pages of 25, 25, 10 in the total order; each event one time | AC13 |
| E109 | C2.11 | Each `next_cursor`, a page that ends on an `infinity` row included; a cursor of another form; an unknown query key | the next page; 400 `invalid_request` for the last two | AC13 |
| E110 | C6.12 | S29-A03: withdraw all support of a task with a sent email | NR2: outcome, history and email equal to the values before; each publication `href` null; `available_members` 0; `offer_open` false | AC13, AC19 |
| E111 | C6.12 | Withdraw the support of an alert of each kind | `facts` null, `current_support` `unavailable`; the item and its email status stay | AC13 |
| E112 | C5.4 | Each branch of the message function of each alert owner | `facts` has the keys and the values of that message; a message without values gives null facts | AC13 |
| E113 | C3.7 | SQL damage of each stored field that the three reads load: numbers of 5000 digits, `10**400`, a list, `7`, null, `infinity`, an unknown code | 200 with the marker or null in the key; the other items are intact | AC13 |
| E114 | C2.10 | A task with 300 publications; NR1 with 25 such tasks; NR2 | each body at most 1,048,576 bytes; the caps, the count and the truncated flag | AC13 |
| E115 | C6.4 | The volume owner raises for one item; the owner fails completely | the item shows the marker; the kind is `unavailable` and the others stay | AC13 |
| E116 | C6.2 | A database without the notification tables, with and without `[notifications.email]` | NR1 and NR2 200 with `not_registered`; NR3 200 with `not_activated` and `not_configured`, `notification_storage_uninstalled` and the counts 0; no table created | AC13 |
| E117 | new | NR1, NR2, NR3, each receipt, each error, the health read and the captured log | the full addresses and `<local part>@` occur in NR3 only; host, user name, credential name and value occur nowhere | AC13, AC14 |
| E118 | C6.7 | The state `active`, `disabled` and `not_configured` of NR3 | the same keys in each body | AC13 |
| E119 | C2.8 | 30 deliveries in `failed` and 3 in `uncertain`, one of them with an accepted reissue; two with an equal `finished_at` | `attention_needed` has 25 rows, the two open `uncertain` first, the equal times by ID descending; `attention_needed_truncated` true; the counts are complete | AC13 |
| E120 | C6.5 | NR2 after the attempts were purged | `attempts` `[]`, `attempts_purged` true; the state stays | AC13 |
| E121 | C5.5 | `can_reissue` of NR2, of NR3 and the result of NC3 for each delivery state, channel state and reissue count | the three agree with the formula of AC10 | AC13, AC10 |
| E122 | C6.9 | Each command: equal repeat; other body with the same ID; the same ID in two commands | `duplicate`; 409; 409; no write | AC14 |
| E123 | C6.9 | A repeat of NC2 after the operator setting was removed | 503 `notification_operator_required` | AC14 |
| E124 | C3.5 | Each command with a payload that is a list, has a wrong type, a missing key, or the extra keys `recipient`, `sender`, `host`, `force` | 400 `invalid_notification_payload`; no row | AC14 |
| E125 | C3.12 | `state` and `action` with U+0000, a lone surrogate, `READ` | 400; no row | AC14 |
| E126 | new | Each command with another Origin, without the token, and `GET` on NC3 | 403, 403, 405; no row | AC14 |
| E127 | C6.10 | Two equal requests at the same time | one write; one `duplicate` | AC14 |
| E128 | new | Each command with sockets blocked by the test | each works; 0 connections | AC14 |
| E129 | C6.4 | Each command on a database without the tables | 503 `unavailable`, retry `unknown-external-response`; no table created | AC14 |
| E130 | C2.5 | Readiness: email disabled; enabled without the table; `provider` without credential reference, without value, without authorization; with `scope_id`; complete | the codes of AC15; complete gives `[]`; `installed` true in each row | AC15 |
| E131 | C5.1 | `git grep` for `email_transport_uninstalled` in `src`, `docs` and the catalogs | none | AC15, AC21 |
| E132 | new | The attributes of `ReviewApp` and of its owners with a credential in the environment | no value equals the credential | AC15 |
| E133 | C5.5 | The block reasons of `run_due`, NR3 and readiness for one configuration with each missing part | the same cause in the three | AC15, AC5 |
| E134 | C6.11 | `/inbox`, `/inbox/<uuid>`, `/inbox/not-a-uuid`, `/inbox/%3Cscript%3E` | 200 shell; the ID is escaped; 0 owner reads | AC16 |
| E135 | C5.6 | The display schema against the recorded bodies of NR1 to NR3 and of each receipt | each leaf is declared; each declared leaf occurs | AC16 |
| E136 | C5.1 | Each value set that AC16 names, read from its producer, against the EN and KO maps | equal sets; no raw code shown for a code leaf | AC16 |
| E137 | C5.2 | An unknown code, null, the marker and a wrong type in each leaf | the named fallback text; no exception; no `undefined` | AC16 |
| E138 | new | Items with each pair of outcome (4 task outcomes, 1 alert) and email state (6 states, 4 dispositions, `not_registered`) | five labelled parts; the outcome text does not depend on the email state | AC16 |
| E139 | new | A value `<img src=x onerror=1>` in each text leaf | text nodes only | AC16 |
| E140 | new | Open the inspector from a task item and from an item of each alert kind | kind `outcome_link`; the links of AC16; the same content as `/inbox/{id}` except the control "Send again" | AC16 |
| E141 | new | Mode `simulated` and mode `provider` with an `accepted` delivery | the simulated text; the text that accepted is not received | AC16 |
| E142 | C6.13 | The model checker, default profile | `exhausted` true; `states` and `transitions` equal the two constants, `states` above 1,000 and at most 2,000,000; each rule R1 to R10 exercised; rows C1 to C10 reached | AC18 |
| E143 | C6.13 | The 25 mutations | each fails the checker | AC18 |
| E144 | C6.13 | Each row of the focus table of AC17 with a real DOM model of the client tests | the focus of the row | AC17 |
| E145 | C6.13 | `uncertain` for NC1, NC2 and NC3; then `resend` | the same bytes; one server write; F4 ends | AC17 |
| E146 | C6.13 | A list read that started before NC1 and returns after its result | it changes nothing; the new state stays | AC17 |
| E147 | C6.13 | Language change in each control row C1 to C10 | the facts and offers are equal; the texts change | AC17 |
| E148 | C6.13 | NC2 `activate` gives 409 `channel_configuration_changed` | F5 with the reason; one NR3 read; the next `activate` has the new digest and a new ID | AC17 |
| E149 | C6.12 | Each cell of the read table of AC19 | the result of the cell | AC19 |
| E150 | C6.12 | S29-A07: open list, page and inspector; revoke the support; advance one revalidation | the publication link, facts and offer link are gone in the three views; the outcome and email status stay; no page load | AC19 |
| E151 | C6.12 | Two open pages; a new event arrives; the first page revalidates | page 1 and page 2 load again in order; no item two times | AC19 |
| E152 | C6.12 | The runtime accepts a delivery while the panel is open | the next NR3 revalidation shows it | AC19 |
| E153 | C6.11 | The parity table over the recorded base renders | each row P1 to P34 holds | AC20 |
| E154 | C6.11 | `git grep` for `inbox_views` in `src` and `tests` | none in `src`; `make_legacy.py` only in `tests` | AC20 |
| E155 | C6.11 | `POST`, `PUT`, `DELETE`, `HEAD` on `/inbox` and `/inbox/{id}`; `GET` and `POST` on `/inbox/{id}/regenerate` | the answers of the base for an unknown route; no row | AC20 |
| E156 | C6.11 | The inbox links of the task screen, the conversation screen, the monitoring screens, the investigation screen and the page footer or header | each opens the shell of the same address | AC20 |
| E157 | C8.1 | `make_legacy.py` against the base commit, which has S23, S24 and S27 | the digests of `MANIFEST.sha256`; the renders hold one entry of each of the five kinds | AC20 |
| E158 | C4.6 | The installed-table count and the ERD | the count at the base plus 7; each new table and foreign key is in the ERD | AC21 |
| E159 | C4.4 | The text table of AC21 over the active documents of AC21 | 0 hits for each text; each text has a hit at the base; near-miss control: a copy with one text fails | AC21 |
| E160 | C4.2 | Each key of AC4 with its range, the components list and the reason lists in the docs | equal to the code | AC21 |
| E161 | C4.5 | The documented activation, disable and reissue steps with mode `simulated`, run one time in a clean workspace | the stated outcome of each step | AC21 |
| E162 | C4.8 | Each docs sentence of S29 with "never", "every", "always" or "one email" | each is limited to what AC6, AC9 and AC10 state; "exactly once" occurs only as a denied claim | AC21 |
| E163 | C6.1 | `list-inbox`, `inspect-completion`, `reconcile-completions` before and after | equal output and exit codes | AC22 |
| E164 | C6.4 | Drop the notification tables; run a task and each detection | the outcomes, events and alerts are equal to a run with the tables | AC22 |
| E165 | C8.1 | A new recording of `inbox-values.mjs` from PostgreSQL rows of the real producers | equal keys, list shapes and value types; the values are not compared | AC16, AC18 |
| E166 | C8.3 | Each list of the recorded bodies that a test walks | the exact length is asserted and is above 0 | AC16 |
| E167 | new | The composed pilot with mode `simulated`: activate, run one task, one `run_once`, open the link of the captured message | event, attention `unread`, delivery `accepted` with `simulated`; NR2 shows them | AC6, AC12 |
| E168 | C5.5 | `lint-imports` with the new contract | passes; a copy with `import smi_tasks` in `smi_notifications` fails | AC2 |
| E169 | C6.8 | (G1) The alert owner clock is 1 s behind, then 1 h behind, the database; an alert is saved 0.5 s of database time after the activation | `before_frontier`; no delivery | AC3, AC5 |
| E170 | C6.8 | (G1) The owner clock is 1 s ahead, then 1 h ahead; an alert is saved 0.5 s of database time before the activation and registered after it | `planned`; one delivery | AC3, AC5 |
| E171 | C6.8, C8.2 | (G2) E16, E38, E39, E41, E42, E167 with `SMI_TEST_CLOCK_SHIFT_DAYS` 0 and 90. Each event time is set from database time by SQL, or the test has the marker `clock_sensitive` | equal results; `conftest.py` is unchanged | AC5 |
| E172 | new | (G3) No version; each block reason in turn: `activate` with the current digest; two events; remove the cause; `activate` | 409 with that block reason, no version; then version 1 with the frontier of the second command; no delivery for the two events | AC5, AC14 |
| E173 | new | (G3) `active` version 1; the file gets another `timeout_seconds` and `enabled = false`; `activate`; and `activate` with the equal document while the route is disabled | 409 `channel_route_disabled` in both cases; version 1 stays | AC5, AC14 |
| E174 | C6.4 | (G4) The server closes the socket after the `dispatched` commit and before the `DATA` verb leaves | `connection_failed`, class retry; the attempt is `finished` with `dispatched_at` set; the delivery is `waiting`; the server received no `DATA` | AC8, AC9 |
| E175 | C5.1 | (G5) Greeting 421; 554; 354 | `server_deferred`, retry; `protocol_unsupported`, final; `connection_failed`, retry | AC8 |
| E176 | C5.1 | (G5) `EHLO` 421; 502; 354 | `server_deferred`; `protocol_unsupported`; `connection_failed` | AC8 |
| E177 | C5.1 | (G5) `STARTTLS` 454; 500; 354 | `server_deferred`; `connection_failed`; `connection_failed`; the server received no AUTH command | AC8 |
| E178 | C5.1 | (G5) Authentication: 334 again after the last response; 250; 454; 503 | `connection_failed`; `connection_failed`; `server_deferred`; `authentication_refused` | AC8 |
| E179 | C5.1 | (G5) `MAIL FROM` 354; `RCPT TO` 251; 252; 354 | `connection_failed`; the submission continues; `connection_failed`; `connection_failed` | AC8 |
| E180 | C5.1 | (G5) The reply 250 to the `DATA` command; 451; 554; no reply | `connection_failed`; `server_deferred`; `message_refused`; `acceptance_unknown`; no content byte left in each case | AC8 |
| E181 | C3.12 | (G5) A reply of two lines with the codes 250 and 550, and a reply 150: at `MAIL FROM`; after content | `connection_failed` with `reply_code` null; `acceptance_unknown` with `reply_code` null | AC8 |
| E182 | C6.4 | (G6) The adapter gets `UnicodeEncodeError`, `smtplib.SMTPException`, `ssl.SSLError`, `ValueError`, `RecursionError`, `MemoryError`: before `on_dispatch`; between it and the `DATA` verb; after the `DATA` verb | `connection_failed`; `connection_failed`; `acceptance_unknown`; `send` raises nothing | AC8 |
| E183 | C6.4 | (G6) A transport that raises each class of the row above in `prepared` and in `dispatched` | `connection_failed` with a wait; `uncertain` with `acceptance_unknown`; no open attempt; `run_due` raises nothing | AC9 |
| E184 | C2.7 | (G7) `socket.getaddrinfo` of `smi_notifications.transport` patched to block 30 s; `timeout_seconds` 2 | `connection_failed` in at most 3 s | AC8 |
| E185 | C3.5, C3.12 | (G8) The declared credential variable is absent, empty, spaces only, has CR LF, NUL or `é`, or has 5,000 characters; `compose` | `missing_secret` for the first two, `invalid_secret` for the others; the error holds the variable name and no value | AC4 |
| E186 | C3.5, C3.12 | (G8) `Delivery` with the credential null, empty, with CR LF; mode `provider`; then mode `simulated` with null | `blocked` with `channel_credential_missing`, 0 connections, 0 attempts; `simulated` sends | AC4, AC5 |
| E187 | C3.12 | (G9) `repr` and `str` of `PilotConfig`, the channel settings, the endpoint, each transport and `Delivery`; `pickle` of `Delivery` and the transports; the traceback text of an error in the transport | no sender, recipient, host, user name or credential; `pickle` raises `TypeError` | AC4, AC8 |
| E188 | C3.5 | (G10) `link_base`: `https://review.example.invalid/`; `https://review.example.invalid@evil.example.invalid`; `HTTPS://Review.Example.Invalid`; `https://review.example.invalid:0`, `:65536`, `:08443`; `http://127.0.0.1:0`; `http://127.0.0.2:8000`; `http://0.0.0.0:8000`; `http://LOCALHOST:8000`; `http://localhost.:8000`; one with a space, a backslash, `%2f`, U+0000 | each refused with `invalid_notification_configuration` at `notifications.email.link_base` | AC4 |
| E189 | C3.9 | (G10) `https://[2001:db8::1]`; `https://192.0.2.1:8443`; each accepted value of E31 | accepted; the link is `<link_base>/inbox/<id>` with one slash after the host part | AC4, AC7 |
| E190 | C3.5 | (G11) `a@example.invalid.`; `a@[127.0.0.1]`; `a@localhost`; `a..b@x.invalid`; `.a@x.invalid`; `"a b"@x.invalid`; `a@-x.invalid`; a label of 64 characters; `a@é.invalid`; `username` with a space at the start and with DEL | each refused at its key | AC4 |
| E191 | C3.5 | (G11) `A@EXAMPLE.INVALID`; `a+b@x.invalid`; a label of 63 characters; `username` with one space inside | accepted; the delivery key of the first equals the key of `A@example.invalid`; its Message-ID domain is `example.invalid` | AC4, AC6 |
| E192 | C3.5, C2.5 | (G12) `[notifications]` with no key; `notifications = 5`; `[notifications.email]` with no key; `routes.email.fixture` set with mode `simulated`; `[notifications.email]` with no `[routes.email]` | `not_configured`; `invalid_table` at `notifications`; `invalid_notification_configuration` at `notifications.email.sender`; accepted with no effect; `blocked` with `channel_route_disabled` | AC4, AC5 |
| E193 | C5.5 | (G13) Each cell of: 6 delivery states; newest or not; 6 channel states; reissues used 0, at the limit minus 1, at the limit; operator true and false | `can_reissue` of NR2 and NR3 equals the formula of AC10 that the test computes; NC3 writes only in the true cells | AC10, AC13 |
| E194 | C2.8 | (G14) `notifications` in `[runtime].components` and no `[notifications.email]`; 60 events; old terminal deliveries exist | each `sync` reads pages of 25 and registers the events; `purge` deletes 0 rows; the component is `waiting` with `not_configured` | AC12 |
| E195 | C6.8 | (G15) The process clock 1 h ahead of the database; `timeout_seconds` 1; `deadline` 1 s, 1.9 s and 2 s after `now()` | the due test does not change; 0 attempts; 0 attempts; 1 attempt | AC9 |
| E196 | C2.8 | (G16) The runtime stops 3 days; 200 events are after the frontier; restart with `batch_size` 10 | at most 10 attempts in each turn; the order is `next_attempt_at`, then delivery ID; each event gets one delivery | AC3, AC9 |
| E197 | C5.4 | (G17) Each of the 15 new reasons of AC12 is produced, stored and read | a member of `STORED_REASONS`; an EN and a KO text in both maps; `delivery_busy` gives the state `busy` | AC12 |
| E198 | C6.4 | (G18) `purge` raises `EvidenceError`, then `sync` raises `EvidenceError`; one due delivery in each turn | one failed item in each turn; both deliveries are sent; the component has no block | AC12 |
| E199 | C6.5 | (G19) An instance with a stored `components` list without `notifications` and no such row; an instance whose list holds it and whose row is deleted; an instance without the `volume` row | `disabled`, `enabled` false, null reason; `unrecognized` with `runtime_reason_unrecognized`; `unrecognized` as at the base | AC12 |
| E200 | C6.10 | (G20) A scripted transport blocks; then NC1, NC2 `disable`, NC3 for another delivery, `sync`, `purge`, NR1, NR2, NR3; and the keys of the four locks for two workspaces | each finishes before the transport returns; the keys are different | AC9, AC14 |
| E201 | C6.10 | (G21) NC1 `read` for an unregistered event and `sync` at the same time (barrier), both orders | one event, one attention row in `read`, one delivery | AC3, AC11 |
| E202 | C3.7 | (G22) One page with a reference of outcome `done`, null outcome, `event_id` `abc`, null `subject_id`, time `yesterday`, and three good references | the three register; `failed` 5; `reason` `notification_reference_invalid`; the sweep continues | AC3 |
| E203 | C3.7 | (G23) SQL: `sweep_before` `abc`, 5,000 digits, `infinity`, JSON text, a position of no event; `sweep_started_at` in the year 9999 and `infinity` | the kind starts its sweep again; no exception; the owner gets no value that is not a position; the other kinds continue | AC3 |
| E204 | C5.4 | (G24) A port raises `EvidenceError` with the code `not_registered_anywhere`; `ValueError`; `KeyError` | `reason` `owner_unavailable` in each case; the other four kinds register | AC3 |
| E205 | C3.7 | (G25) SQL on each time column of the seven tables: `0001-01-01T00:00:00+05:00` with the session zone Asia/Seoul; `9999-12-31T23:59:59-05:00` with America/New_York; `infinity`; `-infinity` | NR1, NR2, NR3 give 200 with the marker in that key; the other keys are intact | AC13 |
| E206 | C3.7 | (G25) `waiting` deliveries with `next_attempt_at` null, `-infinity`, `infinity` | due; due; never due; null before `-infinity`; `next_due` is null or a readable time | AC9 |
| E207 | C5.5, C3.7 | (G26) SQL: pinned `sender` with CR LF and `Bcc:`; `recipient` `a@b@c`; `link_base` `javascript:x`; `language` `fr`; `timeout_seconds` of 5,000 digits; `max_attempts` 0 | `failed` with `message_refused`; 0 attempt rows; 0 transport calls | AC6, AC9 |
| E208 | C3.7 | (G27) Exact repeat of NC1, NC2 and NC3 with the saved `receipt` `7`, a list, an object with an integer of 5,000 digits | 200 `duplicate` with the receipt from the current rows; a key without a value is the marker; no write; never 503 | AC14 |
| E209 | C6.9 | (G28) NC1 `r1` for event A, then `r1` for event B; NC3 `r2` for delivery A, then `r2` for delivery B | 409 `notification_request_conflict`; no write | AC14 |
| E210 | C6.7 | (G29) A delivery is accepted between two statements of NR2, and of NR3 (barrier) | `counts`, `attention_needed`, `item.email.state` and the last `deliveries` state agree in each body | AC13 |
| E211 | C2.8 | (G30) The process ends in `prepared`; the runtime stays stopped; NR3 and N1 | `counts.sending` 1; the panel shows the number with the text of `sending` | AC13, AC16 |
| E212 | C6.6 | (G31) The process ends in `prepared`, and in `dispatched`; then `disable`, a changed file, or a removed `[notifications.email]`; then `run_due` | `prepared`: `cancelled` with `recipient_disabled`, `waiting`, `waiting`; `dispatched`: `uncertain` in each case; 0 new attempts | AC5, AC9 |
| E213 | C6.6 | (G32) A `waiting` delivery with v1 after an upgrade that adds v2; the literal digest of a v1 message in `en` and `ko`; a registry without v1 | the same bytes; the two literals; `failed` with `message_refused`, and NC3 is accepted | AC6 |
| E214 | C5.1, C3.12 | (G33) The `ko` message at `StubSmtpServer` | each byte is ASCII; each line ends with CR LF; the subject is an encoded word; `base64`; `Date` with `+0000`; one `MAIL FROM` and one `RCPT TO` with the pinned addresses | AC7 |
| E215 | C6.12 | (G34) S29-A03: withdraw all support of a task while its delivery is `waiting`; then `run_due` | one email with the same bytes as without the withdrawal; the task outcome is unchanged | AC6, AC7 |
| E216 | C5.1, C5.6 | (G35) Each value of the producer sets of AC16, and the value `new_code` in each such leaf | the EN and the KO text of the value; the "unknown code" text with the escaped value | AC16 |
| E217 | C6.11 | (G36) `/inbox/<UPPERCASE UUID>`, `/inbox/{<uuid>}`, `/inbox/<32 hex>`, an unknown ID, `/inbox/`, `/inbox?x=1`, and the `<title>` of both pages; NR2 with each ID form | 200 shell with the canonical ID for the first three; 200 shell and the not-found text; 404; 200; the two base titles; NR2 200 with the canonical `event_id`, 404 for the unknown ID | AC16, AC13 |
| E218 | C6.11, C6.1 | (G37) The `href` of one item of each of the five kinds, opened in the application | 200 with the shell of that task or alert; the server gives the ID to the mount | AC13, AC20 |
| E219 | C6.4, C2.11 | (G38) 60 events of five kinds; the volume owner fails on page 1 and works on page 2; then all five owners fail on page 1 | page 1 has no volume item and `owners.volume.state` `unavailable`; the cursor keeps `start` for volume; page 2 holds its items; each event one time; with five failures `items` `[]` and `next_cursor` null | AC13 |
| E220 | C2.11, C3.3 | (G39) A cursor with four texts; with a position of no event; with a position of another workspace; of 100,000 bytes; with five `start`; with five `end`; with a space in its JSON; with padding | 400 `invalid_request` in each case; never 503 | AC13 |
| E221 | C3.11 | (G40) `expected_version` 2**63, 2,147,483,647, -1, `true`, `1.0`, `"1"`, 5,000 digits; `configuration_digest` of 63 characters, in upper case, with `g` | 400 `invalid_notification_payload`; 0 SQL statements of the owner | AC14 |
| E222 | C6.4 | (G41) 30 due deliveries, `authentication_refused` each time, `max_attempts` 5 | one login for each turn; at most 150 logins; then each delivery is `failed` with `attempt_limit_reached`; `disable` stops the logins | AC9, AC21 |
| E223 | new | (G42) `retention_days` 30; request rows of NC1 and NC2 of 60 days; request rows of NC3 whose delivery finished 60 days ago, 10 days ago, and is `waiting` | only the NC3 row of the 60-day delivery is deleted | AC12 |
| E224 | C2.8 | (G47) Finished 40 days ago, `retention_days` 30: the newest `uncertain`; the newest `failed`; an `uncertain` with an `accepted` reissue; the `accepted` reissue | the attempts of the first two stay; the attempts of the last two are deleted | AC12 |
| E225 | new | (G43) 3 registered and 40 not registered events; an event at the frontier time | `counts.unread` 3 with the label "Unread (registered events only)"; the event shows "Before the activation"; both KO texts of AC16 | AC16 |
| E226 | new | (G44) NR2 with `message_id` `<K@example.invalid>`; search each output for the full sender, the full recipient and each `<local part>@` | the domain is present in `message_id`; the three searches have hits in NR3 only | AC13 |
| E227 | C5.4 | (G45) NC2 `disable` with an `active` version in `active`, `blocked`, `configuration_changed`, `not_configured`; with a `disabled` version; with no version | accepted in the first four; 409 `channel_not_active`; 409 `channel_not_configured` | AC5, AC14 |
| E228 | C6.6 | (G46) A `waiting` delivery with 0 attempts; `disable`; another `link_base`; `activate`; NC3. And `activate` with another recipient; NC3 | one new delivery with number 1, the new link, the new version; the `cancelled` one is unchanged; the same with the new recipient; the `max_reissues` bound applies | AC10 |
| E229 | C6.6 | (G46) A `cancelled` delivery with one attempt that was `dispatched` and got 4xx; a `cancelled` one with `attempt_count` 1 and purged attempts; a `cancelled` one with one attempt that ended in `prepared` | 409 `delivery_not_reissuable`; 409 `delivery_not_reissuable`; accepted | AC10 |
| E230 | C2.9 | (G48) State `active`; no `[runtime]`; `[runtime]` without the component; `[runtime]` with it | `sender_configured` false, false, true; the panel shows the two texts of AC16 in EN and KO | AC13, AC16 |
| E231 | C6.1, C5.3 | (G49) The checks of the entries T20 to T28 after the change | each passes with exactly the S29 addition; `Contracts: 12 kept, 0 broken.` | AC2, AC12 |
| E232 | C5.3 | (G50) The registry literal scan over `inbox-form.mjs`, `inbox.mjs`, `inbox-display.mjs` | each hit has one used entry in `tools/registry_literal_exceptions.toml`; each new entry names a new S29 file | AC16 |
| E233 | C4.4 | (G51) The lines of `docs/local-review.md`, `docs/tasks.md`, `docs/user-guide.md`, `docs/architecture.md`, `docs/development.md` and `src/smi_review/AGENTS.md` with `/inbox` or "Inbox" | each describes N1 or an owner method; the seven files of AC21 hold the two sentences | AC21 |
| E234 | C4.1, C4.6 | (G52) `GLOSSARY.md`, `docs/README.md`, the S29 planning row, the ADR number, the seven "operator value" keys | five entries; the ADR is in the list; "installed"; one file with that number; each key has the phrase | AC21 |
| E235 | C6.1 | The functions named in AC22 at the base commit and at the head | equal source text; the report states the command and its result | AC22 |
| E236 | C5.1 | The email part of an item in `uncertain` with each reason, in EN and KO | no `fail`, `error`, `실패` or `오류`; the six state texts equal the table of AC16 | AC16 |
| E237 | new | The same UUID in two owner kinds: NR2 before and after `sync` | the first kind in the definition order; then the registered event | AC13, AC3 |
| E238 | C6.4 | One runtime turn on a database without the notification tables | `sync` and `purge` count one failed item each; `run_due` sets the block `notification_storage_uninstalled`; no table; the other components continue | AC12 |

### Parity rows for the retired pages

Each row compares the recorded base render with the N1 render in EN over the same database rows. KO shows the KO text of the same key.

| Row | Base page | Base label, link, control or state | N1 |
| --- | --- | --- | --- |
| P1 | list | heading "Completion inbox" | the heading of N1 |
| P2 | list | "Latest 100 task completions. Publication availability is checked when reopened." | the availability sentence stays; "Load more" replaces the bound of 100 |
| P3 | list | one entry for each completion, newest first | one item for each event of the five kinds, newest first |
| P4 | list | link "Completion <time>" to `/inbox/<id>` | link to the same address with the time |
| P5 | list | empty state "No completed tasks yet." | the empty state of the list |
| P6 | list | heading "Monitoring alerts" | the owner kind label on each alert item |
| P7 | list | "Latest 100 durable local notifications per monitoring method; current source support is checked when reopened." | the availability sentence of the list |
| P8 | list | link "X volume alert <time>" to `/monitoring/alerts/<id>` | the same label key, time and address |
| P9 | list | link "Semantic X alert <time>" to `/monitoring/semantic-alerts/<id>` | the same |
| P10 | list | link "X engagement alert <time>" (S23) | the same |
| P11 | list | link "Semantic shift X alert <time>" (S24) | the same |
| P12 | list | volume message, V1 and synthetic: the two counts, "distinct X posts" | the counts and the sample kind from `facts` |
| P13 | list | volume message, lower bound: "at least", "more provider results were not collected" | the lower-bound text |
| P14 | list | volume message, live sample: "X recent-search sample" | the supplied-sample text |
| P15 | list | volume message without support: "Current support unavailable; no current quantitative claim." | the same meaning from `current_support` |
| P16 | list | controversy messages (provisional signal; no verified claim; support unavailable) | the same three facts |
| P17 | list | engagement messages (four sentences of S23) | the medians, the age basis and the sample kind |
| P18 | list | semantic shift messages (four sentences of S24) | the direction, shares, counts, "not verified public opinion" and the two unavailable states |
| P19 | list | "Market coverage is unknown." on tasks and alerts | the same sentence |
| P20 | detail | heading "Task completion" | the heading with the owner kind |
| P21 | detail | back link "Completion inbox" to `/inbox` | the same address |
| P22 | both | message label: usable, partial, no usable update, task failed | the outcome text |
| P23 | both | "Published members", "currently available" or "No new publication." | the history and availability parts |
| P24 | both | "Remaining inputs: <n>" or "unknown" | the history part |
| P25 | both | "Failure: <phase> / <code>." | the phase and code texts |
| P26 | both | "Support unavailable: <n> member(s)." | the availability part |
| P27 | both | link "Task <id>" to `/tasks/<id>` | the same address |
| P28 | both | "Outcome: <code> · Completed: <time>" | the outcome text and the time |
| P29 | both | "Requested inputs", "Collected", "Ingested", "Quarantined" with a number or "unknown" | the four labels and values |
| P30 | both | "Coverage is limited to requested inputs." | the same sentence |
| P31 | both | link "Publication <id>" to `/knowledge/publications/<id>?include_synthetic=yes`; or "current support unavailable." | the same address; the same text |
| P32 | both | links "Campaign" and "Original saved shortlist" | the same two addresses |
| P33 | both | "New published support is available. Saved recommendations stay unchanged." and link "Offer to regenerate" | the same sentence and address |
| P34 | both | "Regeneration offer unavailable: <reason>. This completion offers no new currently usable evidence." | the reason text and the same sentence |

Controls and recovery steps: the base pages have no form and no button. A base read failure shows the server error page; N1 shows the read-failure text with the next revalidation. An unknown ID shows `completion_event_not_found` with 404 at the base; N1 shows the not-found text and the link to `/inbox`.

### Catalog classes that do not apply

- C1 not applicable: S29 has no text matching of source or query.
- C7 not applicable: S29 adds no command-line program; E75 and E76 start real processes.

## Interfaces touched

- **New package**: `src/smi_notifications/` (`Notifications.sync`, `configure_channel`, `mark_read`, `reissue`, `purge` and its read methods; `Delivery.run_due`; `SmtpTransport`, `SimulatedTransport`; `migrate`).
- **Event owners**: `CompletionInbox`, `QuantitativeAlerts`, `SemanticAlerts`, the S23 owner and the S24 owner get `event_refs` and `event_item`.
- **Runtime**: `src/smi_runtime/codes.py` (`COMPONENTS`, `STORED_REASONS`), `runtime.py` (component, `CALL_RULES`), `store.py` (the missing `notifications` row of an older instance).
- **Configuration**: `settings.py` (`[notifications.email]`, `review.notification_operator`), `readiness.py`, `composition.py`, `entrypoints.py`.
- **CLI**: `smi-ingest migrate` calls the new migration. `smi-review` gets one flag pair. No other change.
- **/api/v1**: new NR1 `GET /inbox`, NR2 `GET /inbox/{event_id}`, NR3 `GET /notifications/channel`, NC1 `POST /inbox/{event_id}/attention`, NC2 `POST /notifications/channel`, NC3 `POST /notifications/deliveries/{delivery_id}/reissue`. New module `src/smi_review/inbox_reads.py`. No installed route changes.
- **Pages**: `/inbox` and `/inbox/{id}` become shells. `src/smi_review/inbox_views.py` is removed.
- **Client**: `inbox.mjs`, `inbox-form.mjs`, `inbox-display.mjs`, `entry.mjs`, `catalogs.mjs`, `http.py` asset list, `views.py` shell functions.
- **Tables**: seven new tables of AC1.
- **Code lists**: `smi_notifications.codes`, the N1 reasons, the runtime reasons, the prerequisite codes, their catalog maps.
- **Packaging**: `pyproject.toml` wheel packages, import-contract root packages, the source list of contract I7 and the new import contract I12: `smi_notifications` imports no product package except `smi_ingestion`.
- **Docs**: the list of AC21, `GLOSSARY.md` and `docs/README.md`.

## Out of scope

- More than one recipient, preferences for each recipient, digests of several events and quiet hours (S40).
- Slack, push, webhook and an HTTP email API.
- Actual credentials, an actual send and proof of receipt (S31, S34).
- Bounce and delivery-status processing, tracking pixels and read receipts.
- Regeneration of a shortlist (S12) and each change of a task, alert or assessment rule.
- Metered cost of a send.
- Public hosting of the review application.
- Browser automation. The human checklist runs at S25 or S35.

## Risk flags

- Migration/DDL: yes. Seven new tables, additive. No change of an installed table and no data backfill.
- Auth/secrets/credentials/live provider: yes. One credential for an SMTP submission, one new operator setting, one new network path. Tests use fakes and a loopback stub only.
- Public /api/v1 change: yes. Six new routes. No installed route changes.
- tools/check.py, CI, agent configuration, protected files: `pyproject.toml` (packages and import contracts) and the `AGENTS.md` and `CLAUDE.md` pairs of AC21 need approval. `tools/registry_literal_exceptions.toml` gets entries of new S29 files only (S29-D1). No other change to `tools/`; no change to `tools/check.py`, `conftest.py` or CI.
- Checks outside T1 to T19 that S29 reaches: the import-contract count (T20), the discovery display sets (T21, T22), the acceptance component map (T23), the installed-table count (T19, T24, T28), the registry exception file (T25), the bootstrap capabilities (T26), the component lists of the documents (T27).
- The implement ticket needs a base with S23, S24 and S27 (AC20). Line numbers and counts of the table below are measured again at that base.
- Shared files with S22, S23, S24 and S27: `settings.py`, `composition.py`, `app.py`, `inbox_views.py`, `runtime.py`, `codes.py` of the runtime, `catalogs.mjs`, `entry.mjs`, `http.py`, `docs/data-model.md`, the `AGENTS.md` files and the count tests. S29 needs S23, S24 and S27 installed first.
- Expected product diff size: about 2,600 to 3,400 lines without tests.

### Existing tests that change

Found with `git grep` at `f4dc6fc1` (coord); not run for this plan. Line numbers move when S23, S24 and S27 land. "Moves" means that the same assertion reads NR1 or NR2, or the N1 render, in place of the page text.

| Entry | Test | Base | Exact change |
| --- | --- | --- | --- |
| T1 | `tests/test_completion_inbox.py:51-90` | page texts of `/inbox` and `/inbox/<id>` before and after a withdrawal | moves; each absent text stays asserted on the bodies and on the shell |
| T2 | `tests/test_campaign_regeneration.py:110,264` | the offer link in the page; the withdrawn publication is absent | moves |
| T3 | `tests/test_assistant_enrichment.py:104,234` | page texts of the completion | moves |
| T4 | `tests/test_decisions_retirement.py:100-125` | campaign, shortlist and offer links of the detail page | moves; the 404 of `/regenerate` stays |
| T5 | `tests/test_quantitative_alerts.py:167,174,180` | "1 → 4 distinct X posts", its absence, "unavailable" | moves to `facts` and `current_support` |
| T6 | `tests/test_semantic_alerts.py:324,331` | "Semantic X alert", "Provisional automated", "unavailable" | moves |
| T7 | `tests/test_s19_live_volume.py:504` | the live lower-bound sentence | moves to `facts` and the N1 text |
| T8 | `tests/test_s20_retirement.py:88,170,189` | two volume messages; damaged values on `/inbox` | moves; the damage rows stay |
| T9 | `tests/test_s22_retirement.py:141` | the alert links in the inbox | moves to the `href` values |
| T10 | the inbox tests that S23 (`tests/test_s23_app_routes.py:290,309,345` at coord; rows E94, E145, E151) and S24 (rows E88, E114, E155) add | the page labels and messages | moves; `notifications(actor)` assertions stay |
| T11 | `tests/test_source_capabilities_api.py:222,229` | the literal readiness with the email row uninstalled | the email row has `installed` true and `[]`; each other byte stays |
| T12 | `tests/test_runtime_health.py:197` | the component tuple | adds `notifications` before `maintenance` |
| T13 | `tests/test_runtime_docs.py:89,91,140` | the component lists; "Email transport stays uninstalled." is present | the new lists; the sentence is absent |
| T14 | `tests/test_runtime_tick.py:500-525,585-600` | `CALL_SITES` and the stub owners | adds the three sites and one stub owner |
| T15 | `tests/test_s26_client_display.py:193-199` | digests and counts of `STORED_REASONS` and of the two runtime maps | the new digests and counts |
| T16 | `tests/test_decisions_commands.py:380-425` | the union of the route sets | adds `S29_ROUTES` with six routes |
| T17 | `tests/test_graph_screen.py:468-476` | the static file set | adds the three modules |
| T18 | `tests/test_s20_client_display.py:30-104` | the prerequisite and component maps | removes `email_transport_uninstalled`; adds the new codes |
| T19 | `tests/test_conversation_docs.py:41`, `tests/test_graph_pages.py:1268,1836`, `tests/test_s20_docs.py:138`, `tests/test_s21_docs.py:96`, `tests/test_s22_docs.py:103` | the installed-table count | the count at the base plus 7 (114 when S23, S24 and S27 add 3 each to 98) |
| T20 | `tests/test_h5_static_tools.py:492-497` | the contract names `I1` to `I11` and "Contracts: 11 kept, 0 broken." | adds `I12` and the count 12 |
| T21 | `tests/test_discovery_display.py:219-227` | the component, runtime reason and prerequisite sets come from the code | the catalogs and, where the test names a literal, the S29 values; `email_transport_uninstalled` ends |
| T22 | `tests/client/discovery-display.test.mjs:34-36`, `tests/client/discovery-values.mjs:69-70` | the health leaves and the health fixture for each component | adds the two leaves and the one fixture row of `notifications` |
| T23 | `tests/test_runtime_acceptance.py:75-76` | the exact map of component states | adds `notifications` with `disabled` |
| T24 | `tests/test_s26_docs.py:34-38` | the table count of `docs/data-model.md` against each `*.sql` | computed from the files; an edit only where it pins a number |
| T25 | `tools/registry_literal_exceptions.toml` | one entry for each literal with the spelling of a registered code | adds the entries of the new S29 files |
| T26 | `tests/test_client_foundation.py:69,96` | the bootstrap `capabilities` | the installed case stays `['monitoring_operator']`; a case with the flag true gives `['monitoring_operator', 'notification_operator']` in ascending order |
| T27 | `tests/test_s23_engagement_docs.py:15-16,110,114,119-121` (coord) | the component list `NAMES`, the count 101, the two phrases of `docs/data-model.md` | adds `notifications` before `maintenance`; the count of T19 |
| T28 | `tests/test_s27_docs.py:77` | "all 101 installed tables" | the count of T19 |
| T31 | `tests/test_task_reads_http.py:485-489` (S29-D7) | the count 10 and the files of the `compose_governed` calls | the count 11; adds `smi_review/inbox_reads.py`; the `request_time` assertion stays |
| T32 | `tests/client/discovery.test.mjs:299` (S29-D7) | the 7 runtime components with a recorded time | the count 8 (adds `notifications`) |

T29 and T30 are in S29-D6. T31 and T32 are in S29-D7. T20 to T26 are in S29-D1. T27 and T28, and each table-count or component-list test that S24 adds, are not in S29-Q0 or S29-D1: they need the same approval of the product owner before their edit. The implement ticket names them.

These tests stay without a change: `tests/test_runtime_config.py:118-119` (`delivery` and `inbox` are still not component names), `tests/test_pilot_configuration.py:116-125,461-466` (the email credential codes stay), `tests/test_decisions_docs.py:48,172,249` (the retired regeneration address stays in the documents), `tests/test_conversation_http.py:152`, `tests/test_decisions_retirement.py:52`, and the client tests that assert links to `/inbox` (`monitoring-parity`, `investigation-parity`, `research`, `tasks`).

These checks also stay without a change, and S29 keeps each of them passing:

| Check | What S29 keeps |
| --- | --- |
| `tests/test_runtime_health.py:211-217` | a deleted `volume` row reads `unrecognized` (AC12, E199) |
| `tests/test_runtime_config.py:13,48,80-91,122,171` | the component lists, the order rule and the `maintenance` rule |
| `tests/test_s23_engagement_configuration.py:240-242`, `tests/test_s23_engagement_runtime.py:134` | the component lists that the test files name |
| `tools/check_docs.py`; `tests/test_graph_pages.py:1842-1850` | one ERD block and one dictionary row for each new table; the section heading counts; the relative `CLAUDE.md` symlink |
| `tests/test_h3_docs_freshness.py`, `tools/docs_freshness.py` | each `notification_*` name in a document exists in the schema |
| `tests/test_h3_registries.py`, `tests/h3_registry_scan.py` | one spelling for each registered code |
| `tests/test_discovery_docs.py:32-38,127`, `tests/test_decisions_docs.py:190-194` | the phrases of the `AGENTS.md` files |
| `tests/test_s26_scope_command.py:519-524` | the parser of `--spending-operator` |
| `tests/test_task_callers.py:241,522-534` | the shape of `CompletionInbox.list` and `read_task` |
| `tests/test_decisions_parity.py:309-345`, `tests/decisions_support.py:294` | `regeneration_href` as an owner value |
| `tests/test_s19_live_semantic.py`, `tests/test_s23_engagement_storage.py` | the results of `notifications(actor)` |
| `tests/fixtures/s20`, `s22`, `s26`, `s30` | the header link `/inbox` |
| `tests/client/monitoring.test.mjs:743`, `tests/client/monitoring-display.test.mjs:125`, `tests/client/monitoring-engagement.test.mjs:473` (coord), `tests/test_s20_client_display.py:73` | the health panel of M1 shows no `notifications` row |

No assertion becomes weaker. T11 and T13 change because the state that they record ends.
