# S29 contract

Lane: full (ticket size L, migration, credential and provider path, public API change).

Status: plan. The rules below hold the recommended option of each open question S29-Q0 to S29-Q21 of `implementor/S29-plan-notes.md`. No question has a decision at this time.

base: set by the coordinator at implement time. S19 to S24, S26, S27 and S30 are installed at that base. "Installed" below means the state at that base.

Source spec: `implementation-roadmap/specs/29-inbox-email.md`, cited as "S29 §<section>" (§Outcome is "User outcome", §Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S29-A01 to S29-A07). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT". Result rule: `POPOSAL.md:89-99`. Requirements: FR-A07, FR-B09, FR-C05, PROP-15, PROP-27, UD-05.

## Objective

A marketer receives a source-free completion or alert notification, opens governed evidence and distinguishes read attention from email transport state. S29 implements inbox composition with read and unread, the single configured recipient and sender, durable email attempts, bounded retries and visible final or uncertain failure. S29 adds the task and alert link selection kind of the shared inspector. (S29 §Outcome, §Scope)

## Definitions used by this contract

- **Notification owner**: new top-level package `src/smi_notifications/` with `__init__.py`, `codes.py`, `contracts.py`, `store.py` (class `Notifications`), `delivery.py` (class `Delivery`), `template.py`, `transport.py`, `schema.sql`, `AGENTS.md` and the sibling symlink `CLAUDE.md`.
- **Event owners** and their **owner kinds** (closed set of five): `task_completion` (`CompletionInbox`), `volume` (`QuantitativeAlerts`), `controversy` (`SemanticAlerts`), `engagement` (the S23 owner), `semantic_shift` (the S24 owner).
- **Owner event ID**: the completion event ID, or the `notification_id` of an alert. **Event key**: `(workspace_id, owner_kind, owner_event_id)`.
- **Event reference** (source-free): `{event_id, created_at, outcome, subject_id}`. `outcome` is the task outcome (`usable_update`, `partial_update`, `no_usable_update`, `failure`) or `alert_created`. `subject_id` is the task ID or the alert ID.
- **Channels**: `inbox` and `email`. The identity of the `inbox` channel is the attention row of the event. The identity of the `email` channel is the delivery row.
- **Channel document**: the fields of `[notifications.email]` with the mode of `routes.email`. **Configuration digest**: the SHA-256 of its canonical JSON. It holds no credential value.
- **Preference version**: one row that a human action writes, with a copy of the channel document. The newest version is the **current** version.
- **Frontier**: a database time on a preference version. An event with `created_at` at or before the frontier gets no email.
- **Delivery key**: the SHA-256 of the canonical JSON of `[workspace_id, owner_kind, owner_event_id, "email", recipient]`. The recipient has its domain in lower case.
- **Reissue key**: the SHA-256 of the canonical JSON of `["reissue", original delivery key, number]`. `number` starts at 1.
- **Delivery states**: `waiting`, `sending`, `accepted`, `failed`, `uncertain`, `cancelled`. The last four are terminal.
- **Attempt states**: `prepared` (no message content left the process), `dispatched` (content can have left the process), `finished`.
- **Email dispositions** of an event: `planned`, `before_frontier`, `channel_inactive`, `event_time_unreadable`.
- **Attempt codes**: `connection_failed`, `tls_failed`, `authentication_refused`, `protocol_unsupported`, `server_deferred`, `sender_refused`, `recipient_refused`, `message_refused`, `interrupted_before_dispatch`, `acceptance_unknown`, `interrupted_after_dispatch`, `accepted`.
- **Delivery reasons**: the attempt codes and `attempt_limit_reached`, `recipient_disabled`, `recipient_replaced`.
- **Channel states**: `not_configured`, `not_activated`, `disabled`, `configuration_changed`, `blocked`, `active`. **Channel block reasons**: `channel_route_disabled`, `channel_operation_unauthorized`, `channel_credential_missing`, `channel_cost_accounting_uninstalled`.
- **N1**: the inbox screen at `/inbox` and `/inbox/{id}`. **NR1** to **NR3**: its reads. **NC1** to **NC3**: its commands.
- **Unreadable marker**: the installed `{state: "unreadable", code}` with the code `inbox_value_unreadable`.
- **Fakes**: `setup_task`, `submit`, `HUMAN`, `WORKER` (`tests/test_tasks.py`), `request` and `running` (`tests/test_review.py`), the alert set-ups of `tests/test_quantitative_alerts.py`, `tests/test_semantic_alerts.py` and of the S23 and S24 test files, `Spy` and `Harness` (`tests/runtime_support.py`). New in `tests/s29_support.py`: `ScriptedTransport` (gives one scripted result for each call, records each message, calls or omits the dispatch callback as the script says) and `StubSmtpServer` (a loopback TCP server with a scripted reply for each SMTP command; it binds to `127.0.0.1` only). No test sends a real email, resolves an external host or calls a live provider. Each test address uses the domain `example.invalid`.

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

- Each event owner gets two methods. `event_refs(actor, *, before=None, limit)` gives `{refs, next_before}`: at most `limit` references (1 to 100), newest `created_at` first, then ID descending, for the workspace of the owner. `next_before` is null on the last page. `event_item(event_id, actor)` gives the item of AC13 for one ID, or null for an unknown ID and for an ID of another workspace.
- `event_refs` reads identity, time and outcome only. It reads no support, source, assessment comparison or message value.
- `infinity` sorts first and `-infinity` last. `created_at` of such a row is the unreadable marker. Each returned `next_before` is accepted by the same method.
- An alert owner whose tables are not installed gives `refs` `[]` and `next_before` null. The method creates no table.
- `CompletionInbox.list`, `read`, `read_task` and `reconcile`, and `notifications(actor)` of each alert owner, keep their results.
- `smi_notifications` imports no module of `smi_tasks`, `smi_monitoring`, `smi_campaigns`, `smi_knowledge`, `smi_assistant`, `smi_costs`, `smi_runtime` or `smi_review`. It names no table of another owner in SQL. The composition gives the ports to it.

### AC3 — Reconcile events (S29 §Owners, S29-A01)

- `Notifications.sync(actor, *, limit)` does two steps for each owner kind: (1) the newest page (`before=None`); (2) one page of the sweep from the stored `sweep_before`. When the sweep page is the last page, `sweep_before` becomes null and `sweep_completed_at` is set. The next call starts a new sweep.
- For each reference with no event row, one transaction inserts the event, its attention row (`unread`) and, for the disposition `planned`, its delivery. A reference with an event row changes nothing.
- The disposition is decided one time, in that transaction, under a lock on the current preference version: `event_time_unreadable` when the time is not finite; else `channel_inactive` when no version exists or the current version is `disabled`; else `before_frontier` when `created_at` is at or before the frontier of the current version; else `planned`.
- The result is `{registered, planned, owners}`. `owners` gives for each kind `{registered, sweep_completed, reason}`. A failure of one owner port sets `reason` of that kind to the owner code or `owner_unavailable`, and the other kinds continue.
- An event that its owner commits later than a newer event is registered by the sweep.
- An owner event ID that two owner kinds use gives `notification_event_conflict` for the second kind. The first event does not change.
- `sync` writes no row of an event owner.

### AC4 — Configuration (S29 §Scope, §Invariants, S29-A05)

- New optional table `[notifications]` with the one key `email`. `[notifications.email]` needs each of these keys, and there is no default:

  | Key | Rule |
  | --- | --- |
  | `sender`, `recipient` | one ASCII address `local@domain`, at most 254 characters, local part at most 64; no display name, list, space, quote or control character |
  | `link_base` | `http://` with a loopback host (`127.0.0.1`, `localhost`, `[::1]`) and a port, or `https://` with a host; no user information, path, query or fragment; at most 200 characters |
  | `language` | `en` or `ko` |
  | `host` | one ASCII host name or IP address, at most 253 characters, no scheme |
  | `port` | 1 to 65535 |
  | `security` | `starttls` or `implicit_tls` |
  | `username` | printable ASCII, 1 to 254 characters |
  | `timeout_seconds` | 1 to 300 |
  | `max_attempts` | 1 to 10 |
  | `retry_base_seconds` | 1 to 86400 |
  | `retry_max_seconds` | `retry_base_seconds` to 604800 |
  | `max_reissues` | 0 to 10 |
  | `batch_size` | 1 to 100 |
  | `retention_days` | 1 to 3650 |

- An absent, unknown or invalid key gives `ConfigurationError` before any database access. The code is `invalid_notification_configuration`, or the installed `invalid_bound` for an integer. The prerequisite is the key path. No error text holds the value.
- The document joins the configuration digest only when the table is present. A file without the table keeps its digest.
- `[review].notification_operator` is a boolean with the default `false`. The flag `--notification-operator` / `--no-notification-operator` of the review entry point overrides it. The key joins the digest only when it is true.
- The credential is the value of `routes.email.credential_env`. `routes.email.source_use_authorized` has no effect on email.

### AC5 — Activate and disable the channel (S29 §Data, §Invariants, S29-A04, S29-A05)

- `Notifications.configure_channel(actor, *, action, configuration_digest, expected_version, request_id)` accepts `action` `activate` or `disable`. Only a human actor with the notification operator setting can call it. A write inserts version `expected_version + 1`.
- `activate` stores a copy of the channel document of the running configuration. `configuration_digest` equals the digest of that document. The client sends no address, host or bound.
- The frontier of a new `active` version is the frontier of the previous version when that version is `active`; else it is the database time of the transaction. A `disable` version keeps the document and the frontier of the previous version.
- `disable` sets each `waiting` delivery to `cancelled` with `recipient_disabled` in the same transaction. A delivery in `sending` stays with its attempt. If that attempt ends with a retry result, the delivery becomes `cancelled` with `recipient_disabled`.
- `activate` with another recipient sets each `waiting` delivery of the previous recipient to `cancelled` with `recipient_replaced`. A `sending` delivery follows the rule of `disable` with that reason.
- An activation plans no delivery for a registered event.
- `activate` with a document that equals the current active version gives the status `unchanged` and writes no version.
- The channel state is one function of the configuration and the current version. The first matching line applies: no `[notifications.email]` gives `not_configured`; no version gives `not_activated`; a `disabled` version gives `disabled`; a digest that differs from the version gives `configuration_changed`; a block reason gives `blocked`; else `active`.
- `run_due` starts an attempt only in the state `active`. A wait in another state uses no attempt.

### AC6 — Delivery identity and pinned versions (S29 §Owners, S29-A01, S29-A04, S29-A06)

- One event has at most one `original` delivery for the channel, for each number of `sync` calls, retries, restarts, template changes, configuration changes and activations.
- A delivery pins its preference version, template version and body digest at its insert. The sender, recipient, link base, language and bounds of each attempt come from the pinned version. The host, port, security, username and credential come from the current active version and the environment.
- `Message-ID` is `<K@D>`: `K` is the 64 hex characters of the delivery key or reissue key, and `D` is the domain of the pinned sender in lower case. Each retry of one delivery sends an equal message, byte for byte.
- `Date` is the `created_at` of the delivery. A rendered message whose digest differs from `body_digest` is not sent: the delivery becomes `failed` with `message_refused` and no transport call.

### AC7 — Email content and link (S29 §Owners, §Invariants)

- Template `source-free-outcome-v1` gives one plain-text UTF-8 part. The headers are `From`, `To`, `Subject`, `Date`, `Message-ID`, `MIME-Version`, `Content-Type`, `Content-Transfer-Encoding`, `Auto-Submitted: auto-generated` and, for a reissue, `References` with the `Message-ID` of the original.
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
  | after content | 2xx | `accepted` | accepted |
  | after content | 4xx, or 5xx | `server_deferred`, or `message_refused` | retry, or final |
  | after the `DATA` command | timeout, lost connection or a reply that is not SMTP | `acceptance_unknown` | uncertain |

- A failure of `QUIT` after a 2xx reply keeps `accepted`.
- One submission ends at most `timeout_seconds` plus 1 second after its start, also when the server sends one byte at a time.
- The receipt is `{point, reply_code, simulated}`. `reply_code` is an integer of 200 to 599 or null. No receipt, log, error or health value holds the server text, an address, the user name or the credential.
- `SimulatedTransport` (mode `simulated`) calls `on_dispatch`, opens no connection and gives `accepted` with `simulated` true.
- No code of the package retries inside `send`.

### AC9 — Finite delivery processing (S29 §Owners, §Failure, S29-A02)

- `Delivery.run_due(actor, *, deadline, now)` holds one workspace advisory session lock. When another process holds the lock, it returns with 0 attempts and the reason `delivery_busy`.
- With the lock held, it first resolves each delivery in `sending`: an attempt in `prepared` ends with `interrupted_before_dispatch` (class retry), and an attempt in `dispatched` ends with `interrupted_after_dispatch` (class uncertain).
- Then it takes `waiting` deliveries with `next_attempt_at` at or before the database time, oldest `next_attempt_at` first, then ID. It starts at most `batch_size` attempts and starts none when less than `timeout_seconds` remain before `deadline`.
- One attempt is: (1) a committed `prepared` row and the state `sending`; (2) the transport call, whose `on_dispatch` commits `dispatched` only when the attempt is still `prepared` and the session lock is still held; (3) a committed result.
- Class accepted gives `accepted`. Class final gives `failed` with the code. Class uncertain gives `uncertain`. Class retry gives `waiting` with `next_attempt_at` = result time + min(`retry_base_seconds` × 2^(attempt number − 1), `retry_max_seconds`), or `failed` with `attempt_limit_reached` when the attempt number equals `max_attempts`.
- No path starts an attempt for a terminal delivery. A result for an attempt that another process resolved changes nothing.
- `authentication_refused` and `protocol_unsupported` end the current call; no other delivery is tried in it.
- No database transaction or row lock stays open during the transport call.
- The result is `{attempted, accepted, retried, failed, uncertain, waiting, next_due, reason}`.
- `run_due` changes no event, attention, task, alert or publication row, and creates no task.

### AC10 — Uncertain result and reissue (S29 §Scope, §Owners, §Failure, S29-A02, S29-A04, S29-A06)

- An `uncertain` delivery stays `uncertain`. No timer, restart, sync or activation changes it.
- `Notifications.reissue(delivery_id, actor, *, request_id)` needs a human actor with the notification operator setting and a channel state `active`. It accepts a delivery in `uncertain` or `failed` that is the newest delivery of its original (the original and its reissues).
- A reissue inserts one `waiting` delivery with `kind` `reissue`, `original_id`, the next `number`, a reissue key, a new `Message-ID`, `requested_by` and the current active preference version. The earlier delivery does not change.
- The number of reissues of one original is at most `max_reissues` of the current active version. A reissue has its own attempts and its own `max_attempts`.
- Two concurrent reissues of one delivery with different request IDs give one new delivery and one refusal `delivery_not_reissuable`.

### AC11 — Attention (S29 §Scope, §Owners, S29-A05)

- `Notifications.mark_read(event_id, actor, *, state, request_id)` sets `read` or `unread` for the owner event ID. A human actor of the workspace can call it. No operator setting is needed.
- When the event has no row, the method first registers it through the `event_refs` value of the owner with the rules of AC3, in the same transaction.
- Attention changes no delivery, outcome, availability or owner row. A delivery result changes no attention row. A read of the inbox changes no attention row.

### AC12 — Runtime component and retention (S29 §UI, §Data)

- The runtime gets the component `notifications` after the monitoring detection components and before `maintenance`. One turn calls, in this order, `sync`, `run_due` and `purge`. The three call sites have a declared rule in `CALL_RULES`: `COUNTS`.
- The configured runtime automation can call `sync`, `run_due` and `purge`. It cannot configure the channel, reissue or change attention.
- `turn.next_due` is the `next_due` of `run_due`. A channel state other than `active` gives the component state `waiting` with the state or block reason, and `sync` and `purge` continue. An owner failure in `sync` counts as a failed item.
- `Notifications.purge(actor, *, limit)` deletes at most `limit` attempt rows of terminal deliveries that finished more than `retention_days` before the database time, and request rows of that age. It keeps each event, attention, delivery and preference row, so an old event never gets a second email. Without a preference version it deletes nothing.
- Each new stored reason is a member of `STORED_REASONS` and has an EN and a KO text in the runtime health maps.
- A failure of this component does not change another component. A stop of the process leaves a state that AC9 resolves.

### AC13 — Reads (S29 §UI, AT, result rule)

- NR1 `GET /api/v1/inbox` accepts the one query key `cursor`. It merges the `event_refs` pages of the five owners: newest `created_at` first, then owner event ID descending, 25 items for each page. It gives `{items, next_cursor, owners}`. `owners` gives for each kind `{state}` with `available` or `unavailable`. A failure of one owner keeps the items of the others.
- NR2 `GET /api/v1/inbox/{event_id}` gives `{item, deliveries, result_statement}`. An unknown or malformed ID gives 404 `inbox_event_not_found`. The address accepts each completion event ID and each alert `notification_id`, registered or not.
- An item has separate members, and one projection makes the item of NR1 and NR2:
  - `event_id`, `owner_kind`, `created_at`, `outcome`, `subject_id`, `href` (the installed task or alert address);
  - `history`: for a task `{requested_inputs, collected_observations, ingested_observations, quarantined_observations, published_members, remaining_inputs, failure}`; for an alert null;
  - `availability`: for a task `{available_members, unavailable_members, publications}` with `publications` `{publication_id, href, available_members, unavailable_members}`; for an alert `{current_support, facts}`;
  - `campaign`: null or `{campaign_id, shortlist_id, offer_open, reason}`;
  - `attention`: `{state, changed_at}`; an event with no row is `unread` with null;
  - `email`: `{disposition, state, reason, delivery_id, attempt_count, next_attempt_at, finished_at, simulated}` of the newest delivery; an event with no row has the disposition `not_registered` and null in the other keys.
- `facts` holds the values that the installed owner message states, as keys, and is null when the current support is unavailable or a value cannot be read: volume `{sample, baseline_posts, detection_posts, count_bound}`; controversy `{sample}`; engagement `{sample, age_basis, baseline_median, detection_median}`; semantic shift `{sample, direction, baseline_share, detection_share, baseline_negative, baseline_valid, detection_negative, detection_valid}`. `sample` is `synthetic` or `supplied`.
- `deliveries` lists the original and the reissues, oldest first, each with its attempts `{number, state, code, reply_code, simulated, prepared_at, dispatched_at, finished_at}`, `attempts_purged`, `message_id`, `kind`, `number`, `template_version`, `preference_version`, `requested_by` and `can_reissue`.
- `result_statement` has the ten installed keys. `decision` is the outcome. `limits` holds `{market_coverage_unknown: true, email_accepted_is_not_received: true, evidence_in_email: false}`.
- NR3 `GET /api/v1/notifications/channel` gives `{state, reason, mode, sender, recipient, link_base, language, configuration_digest, version, frontier_at, recorded_by, recorded_at, notification_operator, counts, attention_needed, attention_needed_truncated}`. `counts` holds the registered `unread`, `waiting`, `failed` and `uncertain` numbers. `attention_needed` lists at most 25 newest deliveries of their original in `uncertain` or `failed`, `uncertain` first, each `{delivery_id, event_id, state, reason, finished_at, can_reissue}`.
- Only NR3 gives the sender and recipient. No read gives the host, port, user name or the name or value of the credential.
- NR1 and NR2 are governed reads: `compose_governed` with the request time and the owner metadata of the item reads. NR3 is source-free.
- Each read answers 200 with the unreadable marker for a damaged stored value. Each read fits the reply budget: `publications` has at most 20 members in NR1 and 100 in NR2, `deliveries` at most 11, `attempts` at most 10, each with a count and a truncated flag. No read writes a row.
- On a database without the notification tables, NR1 and NR2 answer 200 with `not_registered`, and NR3 answers 200 with `state` `not_activated` and `reason` `notification_storage_uninstalled`.

### AC14 — Commands (S29 §UI, AT)

- Each command body is `{request_id, payload}`. NC1 `POST /api/v1/inbox/{event_id}/attention`, payload `{state}`. NC2 `POST /api/v1/notifications/channel`, payload `{action, configuration_digest, expected_version}`. NC3 `POST /api/v1/notifications/deliveries/{delivery_id}/reissue`, payload `{}`.
- Check order after the shared server and router checks: (1) authority; (2) payload form; (3) existence of the target; (4) saved request; (5) current state; (6) write. The claim row, the check of the current state and the write are in one transaction under one workspace advisory lock.
- An equal repeated request gives the saved receipt with the status `duplicate`, also after the state changed. Another body with the same request ID gives 409 `notification_request_conflict` and writes nothing.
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
  | `channel_not_active` | 409 | NC2 `disable`, NC3 |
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

- `GET /inbox` and `GET /inbox/{id}` serve one client shell. The server makes no owner read for them. A malformed ID gives the shell with the escaped ID, and the screen shows the not-found text. The navigation destination `inbox` does not change.
- New client modules `inbox.mjs` (DOM and effects), `inbox-form.mjs` (the pure functions `reduceInbox` and `offers`) and `inbox-display.mjs` (the display schema, the code maps and one total render function). `http.py` serves them. `entry.mjs` mounts the screen on `[data-inbox]`.
- Each item shows five separate parts with their own labels: outcome, history, current availability, attention and email status. An uncertain email never shows the word for a failure of the task.
- The channel panel is before the list. It shows the channel state, the mode, the sender, the recipient, the frontier, the counts and the deliveries of `attention_needed` with one control "Send again" for each `can_reissue`. For the mode `simulated` it shows that no real email is sent.
- S29 adds the inspector kind `outcome_link`. The list opens it for one item with the `event_id`. The inspector reads NR2 and shows the item, its deliveries, its result statement and the links to the task or alert, the publications, the campaign and the offer. `/inbox/{id}` shows the same content with the same render function.
- A completion with `offer_open` shows the one link `/?view=offer&offer=<event_id>`. The screen has no control that regenerates.
- Each visible text comes from EN and KO catalog keys `inbox.*`. Each code of this contract and each outcome, reason and failure code that an item can hold has a text. A registered failure code outside the map shows its stored text as an escaped code with the "unknown code" label. `tools/check_client.mjs` passes.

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

- `floor` holds the lowest NR1/NR2 and NR3 read numbers that can hold the result of the command.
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
  | C5 | F2 set, operator, `not_activated`, `disabled` or `configuration_changed` | `activate` | the state |
  | C6 | F2 set, operator, version `active` | `disable` | the state |
  | C7 | F2 set, operator, `active`, `can_reissue` | `reissue` for that delivery | the delivery state |
  | C8 | F2 set, not operator | none of `activate`, `disable`, `reissue` | the operator setting is required |
  | C9 | F2 set, `not_configured` | none of `activate`, `disable`, `reissue` | the configuration is required |

  Rows C4 to C9 can apply together. In `configuration_changed` both `activate` and `disable` are offered. F5 or F6 also offers `dismissNotice`.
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
- The default profile has depth 7 and at most 2,000,000 states. The checker returns `{states, transitions, depth, exhausted, seconds, rules, controls}`. `controls` is the table of the controls that each reached control row offered. The test asserts `states`, `depth`, `exhausted` true and each row C1 to C9. `seconds` of the default profile and of the deep profile (depth 10) is recorded in the implementation report and is not asserted.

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
- The base renders are recorded in `tests/fixtures/s29/` with `make_legacy.py` and `MANIFEST.sha256`, before the first edit of the code.
- Rows P1 to P34 of the parity table hold for the real render of the N1 modules over recorded reads of the same database rows.
- Each installed link to `/inbox` and `/inbox/<completion event ID>` opens the same event.

### AC21 — Documentation (S29 §Data)

- New `src/smi_notifications/AGENTS.md` with the sibling `CLAUDE.md` symlink. New ADR `0029-source-free-external-notifications.md` with the status "proposed".
- Changed: `docs/architecture.md`, `docs/data-model.md` (seven tables, the ERD, the count), `docs/development.md` (each key of AC4, the component list, the operator flag), `docs/functional-requirements.md`, `docs/local-review.md`, `docs/monitoring.md`, `docs/tasks.md`, `docs/user-guide.md` (activation, states, uncertain result, reissue, disable), `docs/source-integrations.md`, `docs/costs.md`, `docs/client-review-checklist.md`.
- Changed `AGENTS.md`: `src/smi_tasks/notifications`, `src/smi_monitoring` and its alert modules, `src/smi_review`, `src/smi_review/configuration`, `src/smi_review/static/client`, `src/smi_runtime`.
- No active document says that email transport is not installed, or that the inbox shows 100 items. Each document says that an accepted email is not proof of receipt and that actual delivery validation belongs to S31.
- The checklist section has at most six cases and says that it is not a build gate.

### AC22 — Installed behaviour that stays (S29 §Invariants)

- A delivery result, a missing channel or a failure of the notification owner changes no task outcome, task state, alert, assessment, publication or schedule.
- `list-inbox`, `inspect-completion` and `reconcile-completions` keep their arguments, output and exit codes.
- The worker completion transaction and the alert transactions do not change.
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
| E13 | C6.12 | Withdraw all support of an alert; `event_refs` | equal references before and after | AC2 |
| E14 | C5.5 | `ast` scan of `src/smi_notifications` for imports and for table names of other owners in SQL | none; near-miss control: a copy with `FROM acquisition_tasks` fails the scan | AC2 |
| E15 | C6.1 | Results of `list`, `read`, `read_task`, `reconcile` and `notifications` for one fixed database, before and after S29 | equal | AC2, AC22 |
| E16 | C6.10 | S29-A01: one completed task and one alert of each of the four methods, channel active; `sync` five times, with a restart between | five events, five attention rows, five deliveries; the IDs do not change | AC3, AC6 |
| E17 | C6.10 | Two `sync` calls at the same time (barrier before the insert) | one event and one delivery for each reference | AC3 |
| E18 | new | Event B (newer) commits and is registered; then event A with an older `created_at` commits; 150 newer events exist; `sync` with limit 50 until `sweep_completed` | A is registered; its disposition uses its own time | AC3 |
| E19 | C2.8 | 260 events, limit 100 | the sweep ends in the third call; `sweep_before` null; each event registered | AC3 |
| E20 | C6.4 | The controversy port raises `OperationalError` | `reason` `owner_unavailable` for `controversy`; the other four kinds register | AC3 |
| E21 | C6.4 | Process stop after the event insert and before the commit | no event, no attention, no delivery; the next `sync` registers all three | AC3 |
| E22 | C3.7 | Reference with `created_at` `infinity`, channel active | `event_time_unreadable`, no delivery; the inbox shows the item | AC3 |
| E23 | new | The same UUID as a completion event ID and as a volume `notification_id` | second kind: `notification_event_conflict`; the first event is unchanged | AC3 |
| E24 | C6.10 | `sync` and `activate` at the same time, both orders (barrier) | the disposition agrees with the version that the transaction read; never two deliveries | AC3, AC5 |
| E25 | C6.2 | `sync` on five owners | no row of a task, alert or completion table changes | AC3, AC22 |
| E26 | C6.5 | `reconcile` of `CompletionInbox` inserts a completion with a finish time before the frontier | `before_frontier`; no delivery | AC3, AC5 |
| E27 | C2.5 | `[notifications.email]` without each of its 15 keys in turn | `invalid_notification_configuration`, prerequisite `notifications.email.<key>` | AC4 |
| E28 | C3.5 | An unknown key `bcc`; a table `[notifications.slack]`; the email value as a string | refused with the key path | AC4 |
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
| E47 | C6.6 | Each channel state and block reason, and two causes at the same time (`disabled` and changed digest; route disabled and no credential) | the first line of AC5 in the order; the block reasons in the order of the definition list | AC5 |
| E48 | C6.10 | Two `activate` commands with `expected_version` 1 at the same time | one version 2; one 409 `channel_version_changed` | AC5, AC14 |
| E49 | new | `activate` with the document of the current active version | `unchanged`; no new version | AC5 |
| E50 | C6.6 | S29-A04: delivery pinned to version 1 and template v1 after one 4xx; then a new template `v2` in the registry and version 2 with another language, link base and sender domain; retry | the second message equals the first byte for byte; one delivery; `Message-ID` equal | AC6 |
| E51 | C6.6 | E50 with a new `host` in version 2 | the retry uses the new host | AC6 |
| E52 | new | S29-A06: fixed workspace, kind, ID and recipient | the literal expected `Message-ID` computed by an independent SHA-256 in the test | AC6 |
| E53 | new | Recipients `User@Example.invalid` and `User@example.invalid`; `user@example.invalid` | the first two give one key; the third gives another key | AC6 |
| E54 | C3.7 | SQL: `body_digest` changed; pinned `document` `{}`, `7`; `template_version` `gone-v0` | `failed` with `message_refused`; 0 transport calls; the reads give 200 | AC6, AC13 |
| E55 | C5.1 | Each row of the text table of AC7 in `en` and `ko` | the literal subject and first line; the parsed message has the listed headers and no other | AC7 |
| E56 | new | S29-A03: a volume alert with the topic `cushion` and counts 1 and 4; a task with a purpose and a failure code | the message holds none of these values | AC7 |
| E57 | new | The rendered `ko` message parsed with the standard library | one `text/plain` UTF-8 part; no line above 998 bytes; no bare CR or LF | AC7 |
| E58 | new | The link of each of the five owner kinds, opened in the review application | the shell; NR2 gives the same event | AC7, AC13 |
| E59 | new | S29-A06: a reissue | `References` equals the `Message-ID` of the original; the line about an earlier message is present | AC7, AC10 |
| E60 | C8.1 | `SmtpTransport` against `StubSmtpServer`: 250 after content | `accepted`; the server received one message with the expected bytes and one recipient | AC8 |
| E61 | C8.1 | One stub case for each row of the result table of AC8 | the code and class of the row | AC8 |
| E62 | new | The server closes after content; answers `banana`; never answers | `acceptance_unknown` in each case | AC8 |
| E63 | new | The server sends `250` and closes before `QUIT` | `accepted` | AC8 |
| E64 | new | The server sends one byte of the greeting each second; `timeout_seconds` 2 | `connection_failed` in at most 3 s | AC8 |
| E65 | new | The same after content | `acceptance_unknown` in at most 3 s | AC8 |
| E66 | new | `starttls` and a server that does not list STARTTLS | `protocol_unsupported`; the server received no AUTH command | AC8 |
| E67 | new | The TLS context of the product adapter | certificate required, host name checked; a stub with an untrusted certificate gives `tls_failed` | AC8 |
| E68 | new | `on_dispatch` raises | the server received no `DATA`; the connection is closed | AC8, AC9 |
| E69 | C3.12 | A reply of 1 MiB, a reply with NUL bytes, a reply with the credential text | the code of the row; the receipt holds the number only | AC8 |
| E70 | C5.4 | The reply codes 199, 600, `2xx`, 99999 | `reply_code` null; the class of a reply that is not SMTP | AC8 |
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
| E88 | C6.9 | NC3 for a delivery in `waiting`, `sending`, `accepted`, `cancelled`, and for one with a newer reissue | 409 `delivery_not_reissuable`; no row | AC10 |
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
| E99 | C5.1 | `COMPONENTS` and the tick order | `notifications` directly before `maintenance`; each call site has a rule | AC12 |
| E100 | C6.1 | A runtime file without `notifications` in `components` | the owner is not constructed; the other components are unchanged; the inbox shows all items | AC12, AC13 |
| E101 | C6.4 | `sync` with one failed owner; `run_due` raises `OperationalError`; `purge` raises `EvidenceError` | one failed item; the installed backoff; the installed block of the component; the other components continue | AC12 |
| E102 | C6.6 | Each channel state other than `active` in one turn | component `waiting` with the reason; events registered | AC12 |
| E103 | C5.4 | Each reason that the component can store, written and read through the runtime store | equal value; EN and KO text in both runtime maps | AC12 |
| E104 | C2.8 | `retention_days` 30; terminal deliveries that finished 29 days, 30 days and 1 s, and 60 days ago; one `waiting` delivery | the attempts of the second and third are deleted; the delivery rows stay; the `waiting` one is unchanged | AC12 |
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
| E116 | C6.2 | A database without the notification tables | NR1 and NR2 200 with `not_registered`; NR3 200 with `notification_storage_uninstalled`; no table created | AC13 |
| E117 | new | NR1, NR2, NR3, each receipt, each error, the health read and the captured log | the addresses occur in NR3 only; host, user name, credential name and value occur nowhere | AC13, AC14 |
| E118 | C6.7 | The state `active`, `disabled` and `not_configured` of NR3 | the same keys in each body | AC13 |
| E119 | C2.8 | 30 deliveries in `failed` and 3 in `uncertain`, one of them with an accepted reissue | `attention_needed` has 25 rows, the two open `uncertain` first; `attention_needed_truncated` true; the counts are complete | AC13 |
| E120 | C6.5 | NR2 after the attempts were purged | `attempts` `[]`, `attempts_purged` true; the state stays | AC13 |
| E121 | C5.5 | `can_reissue` of NR2, of NR3 and the result of NC3 for each delivery state, channel state and reissue count | the three agree | AC13, AC10 |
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
| E136 | C5.1 | Each code set of `codes.py` and each outcome, reason and disposition against the EN and KO maps | equal sets; no raw code shown for a code leaf | AC16 |
| E137 | C5.2 | An unknown code, null, the marker and a wrong type in each leaf | the named fallback text; no exception; no `undefined` | AC16 |
| E138 | new | Items with each pair of outcome (4 task outcomes, 1 alert) and email state (6 states, 4 dispositions, `not_registered`) | five labelled parts; the outcome text does not depend on the email state | AC16 |
| E139 | new | A value `<img src=x onerror=1>` in each text leaf | text nodes only | AC16 |
| E140 | new | Open the inspector from a task item and from an item of each alert kind | kind `outcome_link`; the links of AC16; the same content as `/inbox/{id}` | AC16 |
| E141 | new | Mode `simulated` and mode `provider` with an `accepted` delivery | the simulated text; the text that accepted is not received | AC16 |
| E142 | C6.13 | The model checker, default profile | `exhausted` true; each rule R1 to R10 exercised; rows C1 to C9 reached | AC18 |
| E143 | C6.13 | The 25 mutations | each fails the checker | AC18 |
| E144 | C6.13 | Each row of the focus table of AC17 with a real DOM model of the client tests | the focus of the row | AC17 |
| E145 | C6.13 | `uncertain` for NC1, NC2 and NC3; then `resend` | the same bytes; one server write; F4 ends | AC17 |
| E146 | C6.13 | A list read that started before NC1 and returns after its result | it changes nothing; the new state stays | AC17 |
| E147 | C6.13 | Language change in each control row C1 to C9 | the facts and offers are equal; the texts change | AC17 |
| E148 | C6.13 | NC2 `activate` gives 409 `channel_configuration_changed` | F5 with the reason; one NR3 read; the next `activate` has the new digest and a new ID | AC17 |
| E149 | C6.12 | Each cell of the read table of AC19 | the result of the cell | AC19 |
| E150 | C6.12 | S29-A07: open list, page and inspector; revoke the support; advance one revalidation | the publication link, facts and offer link are gone in the three views; the outcome and email status stay; no page load | AC19 |
| E151 | C6.12 | Two open pages; a new event arrives; the first page revalidates | page 1 and page 2 load again in order; no item two times | AC19 |
| E152 | C6.12 | The runtime accepts a delivery while the panel is open | the next NR3 revalidation shows it | AC19 |
| E153 | C6.11 | The parity table over the recorded base renders | each row P1 to P34 holds | AC20 |
| E154 | C6.11 | `git grep` for `inbox_views` in `src` and `tests` | none in `src`; `make_legacy.py` only in `tests` | AC20 |
| E155 | C6.11 | `POST`, `PUT`, `DELETE`, `HEAD` on `/inbox` and `/inbox/{id}`; `GET` and `POST` on `/inbox/{id}/regenerate` | the answers of the base for an unknown route; no row | AC20 |
| E156 | C6.11 | The inbox links of the task screen, the conversation screen, the monitoring screens, the investigation screen and the page footer or header | each opens the shell of the same address | AC20 |
| E157 | C8.1 | `make_legacy.py` against the base commit | the digests of `MANIFEST.sha256` | AC20 |
| E158 | C4.6 | The installed-table count and the ERD | the count at the base plus 7; each new table and foreign key is in the ERD | AC21 |
| E159 | C4.4 | `git grep` in `docs`, `README.md` and `AGENTS.md` for "no email", "not installed", "uninstalled", "Latest 100", "latest 100" near email or inbox | no hit that says that email or the full inbox is absent; the 100 bound stays for `list` and `notifications(actor)` only | AC21 |
| E160 | C4.2 | Each key of AC4 with its range, the components list and the reason lists in the docs | equal to the code | AC21 |
| E161 | C4.5 | The documented activation, disable and reissue steps with mode `simulated`, run one time in a clean workspace | the stated outcome of each step | AC21 |
| E162 | C4.8 | Each docs sentence of S29 with "never", "every", "always" or "one email" | each is limited to what AC6, AC9 and AC10 state; "exactly once" occurs only as a denied claim | AC21 |
| E163 | C6.1 | `list-inbox`, `inspect-completion`, `reconcile-completions` before and after | equal output and exit codes | AC22 |
| E164 | C6.4 | Drop the notification tables; run a task and each detection | the outcomes, events and alerts are equal to a run with the tables | AC22 |
| E165 | C8.1 | A new recording of `inbox-values.mjs` from PostgreSQL rows of the real producers | equal keys, list shapes and value types; the values are not compared | AC16, AC18 |
| E166 | C8.3 | Each list of the recorded bodies that a test walks | the exact length is asserted and is above 0 | AC16 |
| E167 | new | The composed pilot with mode `simulated`: activate, run one task, one `run_once`, open the link of the captured message | event, attention `unread`, delivery `accepted` with `simulated`; NR2 shows them | AC6, AC12 |
| E168 | C5.5 | `lint-imports` with the new contract | passes; a copy with `import smi_tasks` in `smi_notifications` fails | AC2 |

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
- **Runtime**: `src/smi_runtime/codes.py` (`COMPONENTS`, `STORED_REASONS`), `runtime.py` (component, `CALL_RULES`).
- **Configuration**: `settings.py` (`[notifications.email]`, `review.notification_operator`), `readiness.py`, `composition.py`, `entrypoints.py`.
- **CLI**: `smi-ingest migrate` calls the new migration. `smi-review` gets one flag pair. No other change.
- **/api/v1**: new NR1 `GET /inbox`, NR2 `GET /inbox/{event_id}`, NR3 `GET /notifications/channel`, NC1 `POST /inbox/{event_id}/attention`, NC2 `POST /notifications/channel`, NC3 `POST /notifications/deliveries/{delivery_id}/reissue`. New module `src/smi_review/inbox_reads.py`. No installed route changes.
- **Pages**: `/inbox` and `/inbox/{id}` become shells. `src/smi_review/inbox_views.py` is removed.
- **Client**: `inbox.mjs`, `inbox-form.mjs`, `inbox-display.mjs`, `entry.mjs`, `catalogs.mjs`, `http.py` asset list, `views.py` shell functions.
- **Tables**: seven new tables of AC1.
- **Code lists**: `smi_notifications.codes`, the N1 reasons, the runtime reasons, the prerequisite codes, their catalog maps.
- **Packaging**: `pyproject.toml` wheel packages, import-contract root packages, the source list of contract I7 and one new import contract.
- **Docs**: the list of AC21.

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
- tools/check.py, CI, agent configuration, protected files: `pyproject.toml` (packages and import contracts) and the `AGENTS.md` and `CLAUDE.md` pairs of AC21 need approval. No change to `tools/`, `conftest.py` or CI.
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
| T10 | the inbox tests that S23 (rows E94, E145, E151) and S24 (rows E88, E114, E155) add | the page labels and messages | moves; `notifications(actor)` assertions stay |
| T11 | `tests/test_source_capabilities_api.py:222,229` | the literal readiness with the email row uninstalled | the email row has `installed` true and `[]`; each other byte stays |
| T12 | `tests/test_runtime_health.py:197` | the component tuple | adds `notifications` before `maintenance` |
| T13 | `tests/test_runtime_docs.py:89,91,140` | the component lists; "Email transport stays uninstalled." is present | the new lists; the sentence is absent |
| T14 | `tests/test_runtime_tick.py:500-525,585-600` | `CALL_SITES` and the stub owners | adds the three sites and one stub owner |
| T15 | `tests/test_s26_client_display.py:193-199` | digests and counts of `STORED_REASONS` and of the two runtime maps | the new digests and counts |
| T16 | `tests/test_decisions_commands.py:380-425` | the union of the route sets | adds `S29_ROUTES` with six routes |
| T17 | `tests/test_graph_screen.py:468-476` | the static file set | adds the three modules |
| T18 | `tests/test_s20_client_display.py:30-104` | the prerequisite and component maps | removes `email_transport_uninstalled`; adds the new codes |
| T19 | `tests/test_conversation_docs.py:41`, `tests/test_graph_pages.py:1268,1836`, `tests/test_s20_docs.py:138`, `tests/test_s21_docs.py:96`, `tests/test_s22_docs.py:103` | the installed-table count | the count at the base plus 7 (114 after S27) |

These tests stay without a change: `tests/test_runtime_config.py:118-119` (`delivery` and `inbox` are still not component names), `tests/test_pilot_configuration.py:116-125,461-466` (the email credential codes stay), `tests/test_decisions_docs.py:48,172,249` (the retired regeneration address stays in the documents), `tests/test_conversation_http.py:152`, `tests/test_decisions_retirement.py:52`, and the client tests that assert links to `/inbox` (`monitoring-parity`, `investigation-parity`, `research`, `tasks`).

No assertion becomes weaker. T11 and T13 change because the state that they record ends.
