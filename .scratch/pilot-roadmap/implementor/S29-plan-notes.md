# S29 plan notes

The contract is `contracts/S29-contract.md`: 22 ACs, 238 edge rows, 34 parity rows, 28 entries of existing tests. Each question below has a decision in `reviews/S29-constraints.md`; section 10 lists the merge. Sections 1 to 9 are the plan text from before the merge. Facts marked "read" come from the code at `f4dc6fc1` (coord). No test and no database command ran for this plan.

## 1. Design in short

- Data shape first: one event row for each owner outcome, one attention row for each event, at most one original delivery for each event, one attempt row for each send, and one preference version for each human action on the channel.
- The event, its attention row and its delivery are inserted in one transaction. The decision "does this event get an email" is made one time, in that transaction. A later change of the template, configuration or recipient cannot make a second email.
- The commit of `dispatched` before the `DATA` command is the one safety point. Before it, a retry is safe. After it, only a clear reply of the server gives a certain result. A crash after it is uncertain.
- The inbox list reads the owners, not the notification tables. The inbox thus works without the runtime, as it does now. The notification tables add attention and email status.
- The mail credential is in the runtime process only. The review application gets one boolean.

## 2. What is installed, and what S29 does with it

| Installed (read) | S29 |
| --- | --- |
| `CompletionInbox` with `list` (newest 100), `read`, `read_task`, `reconcile`; table `task_completion_events`; the worker inserts the event in the completion transaction | keeps all; adds `event_refs` and `event_item` |
| `notifications(actor)` of the volume and controversy owners (newest 100, English message with counts), and of the engagement (S23) and semantic shift (S24) owners | keeps all; adds `event_refs` and `event_item` |
| `GET /inbox` and `GET /inbox/{id}` in `app.py`, rendered by `inbox_views.py` in English; no form, no `POST` | **retires both views**. The addresses stay and serve a client shell. Parity rows are thus mandatory: P1 to P34 |
| `/inbox/{id}/regenerate` | already retired by S12; stays 404 |
| Navigation destination `inbox`, catalog key `nav.inbox`, links from the task, conversation, monitoring and investigation screens | keeps |
| Offer read R15 and command R8 of S12 | keeps; N1 shows one link only |
| `routes.email` (mode, enabled, credential reference, authorization); readiness reason `email_transport_uninstalled` | keeps the route; replaces the reason |
| Commands `list-inbox`, `inspect-completion`, `reconcile-completions` | keeps |
| Read state, email transport, delivery tables, recipient configuration | absent; adds |

## 3. Questions

**S29-Q0. Existing tests and protected files.** S29 changes 19 entries of existing tests (T1 to T19), `pyproject.toml` (packages, root packages of the import check, contract I7 and one new import contract), eight or more `AGENTS.md` files, and adds one `AGENTS.md` and `CLAUDE.md` pair.
- (a) Approve the list as written.
- (b) Put the new code in `src/smi_tasks/notifications`. Then `pyproject.toml` does not change.
- Recommendation: (a). The spec names a new owner `smi_notifications`. With (b) the task package would own alert email.

**S29-Q1. Storage.**
- (a) Seven tables: preferences, sources (sweep position), events, attention, deliveries, attempts, requests.
- (b) Five tables: attention becomes columns of the event, and the request IDs go in the rows that they write.
- (c) As (a), without `notification_sources`; the sweep position is in the runtime state.
- Recommendation: (a). The spec names events, attention, preferences, deliveries and attempts. The request table gives one replay rule for the three commands, as in S26.

**S29-Q2. How the notification owner finds events.** An owner can commit an older event after a newer one, so a simple forward cursor can miss it.
- (a) One owner method, newest first with a position. Each turn reads the newest page and one page of a sweep over the full history. The unique event key makes repeats harmless.
- (b) A forward cursor with an overlap time. The owner must give the overlap, and a longer transaction still loses an event.
- (c) Each owner writes an outbox row in its transaction. This changes five owner transactions.
- Recommendation: (a). It needs no new number and finds each committed event.

**S29-Q3. What the inbox lists.**
- (a) A merge of the five owner pages, with attention and email status added. It is complete without the runtime.
- (b) The registered events only. The inbox is then empty until the runtime runs one time.
- (c) A `GET` that registers events first. A read then writes rows.
- Recommendation: (a). Consequence: the `unread` count covers registered events only, and the text says so.

**S29-Q4. Old events and the activation frontier.**
- (a) Each event is registered with a read state. An event at or before the frontier never gets an email. The frontier is the database time of the activation. A second activation of an active channel keeps the first frontier. After a disable, the next activation starts a new frontier.
- (b) As (a), but events during a disabled period get an email after the next activation.
- (c) The human types a start time.
- Recommendation: (a). A person who disables email does not expect a set of old messages later. An event that occurs in the same moment as the activation shows "before the activation" in the inbox.

**S29-Q5. Transport and connection security.**
- (a) SMTP submission with the Python standard library, one mailbox, with `starttls` or `implicit_tls`. No plain-text choice.
- (b) As (a), with a plain-text choice for a loopback relay.
- (c) An HTTP email API behind the same identity model.
- Recommendation: (a). The spec selects SMTP by default. Tell us if the operator has an HTTP API only.

**S29-Q6. The mode `simulated` of the email route.**
- (a) Install a simulated transport. It opens no connection, records `accepted` with `simulated` true, and the screen says that no real email is sent.
- (b) Refuse the mode `simulated` for email.
- Recommendation: (a). The other routes have this mode, and the S25 journey needs the complete flow without a mailbox.

**S29-Q7. Retry numbers.** The spec wants bounded retries and gives no number.
- (a) The keys `timeout_seconds`, `max_attempts`, `retry_base_seconds`, `retry_max_seconds`, `batch_size` and `max_reissues` are required. There is no default. The wait doubles after each attempt, up to the maximum.
- (b) The product sets defaults. The owner must then give the numbers.
- (c) A fixed wait.
- Recommendation: (a). The documents show the keys with the words "operator value", not with a suggested number. The accepted ranges in the contract are input limits. Correct them if they are too wide.

**S29-Q8. When a result is uncertain.**
- (a) Each lost reply, timeout, unreadable reply or crash after the `DATA` command starts is uncertain. The product never retries it.
- (b) Uncertain starts only after the content left completely. A crash during the content is then a retry.
- Recommendation: (a). The process cannot prove how much content the server received after a crash. The cost is a rare uncertain result for a message that did not arrive; the human can send again with one action.

**S29-Q9. A refused login.** A wrong password gives the same refusal for each delivery.
- (a) Count it as a retry with the normal wait, and stop the current turn. The deliveries fail after `max_attempts`.
- (b) Block the channel until a new activation or restart, and use no attempt.
- (c) Make it final at once.
- Recommendation: (a). It is finite and visible, and one turn tries one login only. With (b) the block needs one more stored state. With (c) a short server fault ends each delivery.

**S29-Q10. Send again.**
- (a) Allowed for `uncertain` and `failed`, for the newest delivery only, with one action, at most `max_reissues` for each event. It pins the current active settings.
- (b) Allowed for `uncertain` only.
- (c) As (a), with a second confirmation.
- Recommendation: (a). The spec wants one attributable action. A failed message has the same need after the operator corrects the settings.

**S29-Q11. The domain of the Message-ID.**
- (a) The domain of the configured sender.
- (b) A new key.
- (c) A fixed product domain. The product owns no domain.
- Recommendation: (a). It needs no new value.

**S29-Q12. Text and language of the email.**
- (a) One fixed template with one language (`en` or `ko`) from a required key. It names the outcome or the alert method, the time and the link. It has no count and no failure code. It is sent also when the support was withdrawn before the send, because it holds no source value.
- (b) Both languages in each message.
- (c) As (a), without the method name.
- Recommendation: (a). Check the eight EN and KO texts in AC7. A person who knows the language must approve the KO wording (S25 or S35).

**S29-Q13. The link in the email.**
- (a) `link_base` is `http` on a loopback host with a port, or `https` on a host. The link is `<link_base>/inbox/<event ID>`.
- (b) Loopback only.
- (c) Also `http` on a private network address.
- Recommendation: (a). The spec says that the link can need access to the review machine. (c) would send governed pages without encryption. `https` needs a proxy that the operator installs; S29 adds none.

**S29-Q14. A changed configuration.** A retry must keep the original sender, recipient, language, link and bounds (S29-A04). A changed file must not change the recipient without a human action.
- (a) The delivery keeps its pinned content. The mail server and credential come from the current settings. When the file differs from the activated version, sending stops with a visible state until the operator activates again.
- (b) As (a), but sending continues with the last activated version.
- (c) The new file applies at once.
- Recommendation: (a). It is the only option in which each address and server in use was activated by a person. Consequence: each edit of the table, also of a number, needs one activation. A new recipient cancels the waiting messages of the old one and does not send them again.

**S29-Q15. Who can activate, disable and send again.**
- (a) A new setting `[review].notification_operator` with a flag, off by default, through the screen and Python. Each local user can mark an item as read. No new command-line command.
- (b) The installed `monitoring_operator` setting.
- (c) As (a), and also commands of `smi-ingest`.
- Recommendation: (a). Each operator setting has one purpose now, and S26 has the same form.

**S29-Q16. Read and unread.**
- (a) One state for each event in the workspace, changed only by an explicit control.
- (b) Opening the detail marks the item as read.
- (c) One state for each actor ID.
- Recommendation: (a). There is one configured recipient. With (b) a read address writes data, or the screen must send a hidden command. (c) belongs to S40.

**S29-Q17. Retention.** The spec wants a finite retention.
- (a) After `retention_days` (required, no default), delete the attempt details and the request records of finished deliveries. Keep the event, attention and delivery identity.
- (b) Delete all rows of an old event. Then the sweep finds the event again, and a second email is possible unless another rule stops it.
- (c) Keep all rows.
- Recommendation: (a). The kept rows hold IDs, codes and times only.

**S29-Q18. The runtime component.**
- (a) One component `notifications`, before `maintenance`, for sync, send and clean-up.
- (b) Two components, `inbox` and `delivery`.
- (c) A clean-up stage inside `maintenance`.
- Recommendation: (a). The existing tests use `delivery` and `inbox` as names that must be refused, and they stay unchanged with (a). The S27 change of the maintenance stages is also not touched.

**S29-Q19. Cost of a send.** The spec says that a send belongs to the accounting if it costs money.
- (a) A mailbox send has no cost operation. A `scope_id` on `routes.email` says that it costs money; then the channel is blocked with a visible reason.
- (b) A metered cost scope for each send.
- Recommendation: (a). Tell us if the mailbox provider charges for each message; then (b) is necessary before S31.

**S29-Q20. The inspector kind.**
- (a) One kind `outcome_link` for tasks and alerts, filled by NR2, opened from the list. The address `/inbox/{id}` shows the same content and can be shared.
- (b) Use the installed kinds `task_lineage` and `monitoring_alert`. The second is registered by the monitoring screen only, and the inbox would need its reads.
- (c) As (a), with a URL parameter on the list address.
- Recommendation: (a). It has one read and one render function.

**S29-Q21. Where the addresses are stored and shown.**
- (a) In the preference version only, and on the channel panel only, in full.
- (b) As (a), but the panel shows a shortened form.
- (c) Store a digest only. A retry after a changed file could then not use the pinned recipient.
- Recommendation: (a). The person must see the complete recipient before the activation. No other read, log, receipt or health value holds an address.

## 4. Interfaces of S02 to S27 that S29 uses

| Ticket | Interface |
| --- | --- |
| S02 | `settings.py` (`table`, `text`, `integer`, `boolean`, `reference`, `ConfigurationError`, `routes.email`); `credentials.py`; `readiness.py`; `composition.py` (`compose`, `PilotComposition.runtime`); `entrypoints.py` flags |
| S04 | `freshness.mjs` (`open`, `refresh`, `shorten`, `invalidate`, `close`); `catalogs.mjs`; `tools/check_client.mjs`; `/api/v1` router, `compose_governed`, envelopes |
| S09 | `LocalRuntime`, `COMPONENTS`, `CALL_RULES` (`COUNTS`), `STORED_REASONS`, `TickBounds`, runtime health read |
| S10 | `workspace.mjs` (`registerInspectorKind`, `inspect`); `navigation.json` destination `inbox` |
| S11 | the prerequisite maps `discovery.prerequisite.*` and `monitoring.prerequisite.*` |
| S12 | `reply.read`, `reply.command`, `ReplyShape`, `CappedList`, `unreadable`; offer address `/?view=offer&offer=` ; offer rule of `CompletionInbox` |
| S13 | task address `/tasks/{id}`; the task texts of outcome, phase and failure code |
| S15 | the conversation screen link to `/inbox/{id}` |
| S16 | the component and runtime reason maps |
| S19 to S21 | volume and controversy owners, `current_support`, count bound; the texts `monitoring.*` for methods |
| S22 | alert addresses; the investigation screen link to the inbox |
| S23 | engagement owner, its `notifications` value, component `engagement` |
| S24 | semantic shift owner, its `notifications` value |
| S26 | the pattern of the operator setting, the request table, the form reducer and the model checker |
| S27 | TR2 with `plan` (N1 does not read it); the table count |
| S30 | the method of recorded base renders and one client recording |

## 5. Shared files with S22, S23, S24 and S27

| File | S22 to S27 | S29 |
| --- | --- | --- |
| `settings.py`, `composition.py` | S23 `[monitoring.engagement]`, S24 the shift route | `[notifications.email]`, `review.notification_operator`, the runtime owner |
| `readiness.py` | none found | the email row |
| `app.py` | S23, S24 add addresses and inbox entries | removes the inbox branches, adds the shells and six routes |
| `inbox_views.py` | S23, S24 add labels | **removes the file**. The labels go to the catalogs and P10, P11 |
| `smi_runtime/runtime.py`, `codes.py` | S23 one component, S27 one maintenance site | one component, three sites, new stored reasons |
| `catalogs.mjs`, `entry.mjs`, `http.py` | S22 to S24, S27 add keys and modules | one contiguous block `inbox.*`; three modules |
| `docs/data-model.md` and five count tests | 98 now; 101, 104 and 107 after S23, S24, S27 | plus 7, thus 114 |
| `test_runtime_tick.py`, `test_runtime_health.py`, `test_s26_client_display.py` | S23, S24, S27 change the lists and digests | changes them again |
| `AGENTS.md` of `smi_review`, `static/client`, `smi_runtime`, `smi_monitoring` | S22 to S24, S27 | one section each |
| ADR number | S27 plans 0028 | 0029 |

Order: S23, S24, S27, then S29. S29 before S23 or S24 would make each of them write a client item in place of an English label. The inbox tests of S23 and S24 (T10) then do not need a migration.

## 6. Fakes

- No SMTP fake is installed (read: no use of `smtplib` in `src` or `tests`). The contract specifies `ScriptedTransport` and `StubSmtpServer` in the new `tests/s29_support.py`.
- `StubSmtpServer` has no TLS. The tests of the reply table use the adapter with an injected connection factory. E66 and E67 test the TLS rule separately. A key pair for a TLS stub must be made by the test at run time, because a committed private key can stop a secret scan. If the standard library cannot make one, E67 uses the context settings and a plain server that fails the handshake.
- E75 and E76 use a real child process and stop it at a named point.

## 7. Order of work

1. Record the base renders, readiness and health values, with their digests.
2. Migration, codes and contracts of the new package. Then the event ports of the five owners.
3. `sync`, preferences, frontier and dispositions, with the concurrent rows.
4. Template, transport and the stub server.
5. `run_due`, crash rows, reissue and purge.
6. Configuration, readiness, composition and the runtime component.
7. Reads, commands and the damage rows.
8. Reducer and model checker before the DOM. Then the display, the screen, the inspector and freshness.
9. Parity rows; then remove `inbox_views.py` and migrate T1 to T10.
10. Documents, ADR, checklist, count tests.

## 8. Lessons applied

- IMPLEM-007: E161 and E167 run the documented steps one time in the real product.
- IMPLEM-010: E27 to E36 validate the configuration before any database access.
- IMPLEM-011, 017 and 019: rules, facts, end events, focus places and read kinds have one row each (AC17 to AC19).
- IMPLEM-014: AC21 and E159 to E162 cover the documents in the same change.
- IMPLEM-015: damage rows at the file, stored JSON, HTTP and server reply boundaries.
- IMPLEM-020: E6, E12, E19 and E108 put the wanted item behind each cap.
- IMPLEM-021 and 023: one projection for NR1 and NR2, one channel-state function, one reissue rule (E107, E121, E133).
- IMPLEM-022: literal expected texts and an independent Message-ID digest (E52, E55).

## 9. Limits of this plan

- The number of changed test lines is an estimate from `git grep`. S23, S24 and S27 are not installed, so their final names and lines can change.
- NR1 makes several owner reads for each task item. The installed page does this for 100 items; NR1 does it for 25. The implementation report must give the measured time of a page with 25 tasks.
- An accepted reply of the server does not prove receipt. Bounces are not visible in S29. S31 has the actual delivery validation.
- A person who can read the database file or a dump can read the two addresses.
- The import and package lists in `pyproject.toml` must change in the first commit, or the new package is not in the wheel and not in the import check.

## 10. Gap merge

Inputs: `reviews/S29-contract-gaps.md` (52 gaps, 10 questions, 10 ACs, 19 tests) and `reviews/S29-constraints.md` (S29-Q0 to Q21, S29-G-Q1 to Q10, S29-D1). No test and no database command ran for this merge. All code facts are read facts at `f1de998f` and `e768dc74` (coord).

### Constraint to contract

| Constraint | Contract |
| --- | --- |
| S29-Q0 to Q21 | already in the plan text; Q17 changed by G-Q8 (AC12); the two texts of Q3 and Q4 got keys (AC16) |
| G-Q1 (G1) | AC3 (one compare rule), AC21 (one sentence), E169, E170 |
| G-Q2 (G3) | AC5 (check order), AC14 (four more refusals), C10, E172, E173 |
| G-Q3 (G4, G5) | the AC8 result table and the expected replies, E174 to E181 |
| G-Q4 (G14) | AC12, E194 |
| G-Q5 (G18) | AC12 (`ITEM`, `COUNTS`, `ITEM`), E99, E101, E198 |
| G-Q6 (G27) | AC14, E208 |
| G-Q7 (G38) | AC13 (cursor), E219 |
| G-Q8 (G42, G47) | AC12, E104, E223, E224 |
| G-Q9 (G46) | AC10, E88, E228, E229 |
| G-Q10 (G48) | AC13 (`sender_configured`), AC16 (two texts), E230 |
| S29-D1 (G49) | T20 to T26, E231 |

### Gap to row

G1 E169, E170. G2 E171. G3 E172, E173. G4 E174. G5 E175 to E181. G6 E182, E183. G7 E184. G8 E185, E186. G9 E187. G10 E188, E189. G11 E190, E191. G12 E192. G13 E193. G14 E194. G15 E195. G16 E196. G17 E197. G18 E198. G19 E199. G20 E200. G21 E201. G22 E202. G23 E203. G24 E204. G25 E205, E206. G26 E207. G27 E208. G28 E209. G29 E210. G30 E211. G31 E212. G32 E213. G33 E214. G34 E215. G35 E216. G36 E217. G37 E218. G38 E219. G39 E220. G40 E221. G41 E222. G42 E223. G43 E225. G44 E226. G45 E227. G46 E228, E229. G47 E224. G48 E230. G49 E231. G50 E232. G51 E233. G52 E234.

Rows with no gap number: E235 (AC22), E236 (AC16), E237 (one UUID in two kinds), E238 (a turn without the tables).

Changed rows: E13, E19, E28, E47, E54, E61, E67, E70, E88, E99, E101, E104, E116, E117, E119, E121, E136, E140, E142, E147, E157, E159.

### The ten ACs that were not testable

| AC | Now |
| --- | --- |
| AC20 | the base commit has S23, S24 and S27; `make_legacy.py` runs there |
| AC8 (TLS) | `SmtpTransport(*, ssl_context=None)`; a weaker context is refused; the certificate is made at run time |
| AC8 (lookup) | `socket.getaddrinfo` through `smi_notifications.transport` |
| AC2 | statement capture with a table and column rule |
| AC21 (phrases) | a table of 16 texts with the file of each |
| AC21 (sentence) | two literal sentences in seven files |
| AC16 | six state texts and four forbidden letter groups |
| AC22 | a compare of named functions at the base and at the head |
| AC18 | a range and two recorded constants |
| AC17, S29-Q3 | the key `inbox.channel.unread` with its texts |

### Rules that the gap file left to the contract

- A position is one text form, and an owner refuses a position that names no event. A forged cursor thus gives 400 without a signature.
- `owner_unavailable` is the one reason for each owner exception. `smi_notifications` cannot read the code registry of an owner.
- A `cancelled` delivery with purged attempts cannot be sent again: the rows that show that no attempt was `dispatched` are gone.
- `reason` of NR3 also names a block reason in `not_activated`, `disabled` and `configuration_changed`. Without it the human sees a refused activation and no cause.
- `attention_needed` holds `uncertain` and `failed` only, as before. The control for a `cancelled` delivery is on `/inbox/{id}`.
- A `fixture` on `routes.email` is accepted at the base in the mode `simulated`. It stays accepted, because an installed file must keep its behaviour (AC22).
- A bad credential value stops the startup at the base (`missing_secret`, `invalid_secret`). The state `blocked` applies to an absent `credential_env` and to a `Delivery` that a Python caller builds.
- G19 applies to the component `notifications` only. `test_runtime_health.py:211-217` deletes a `volume` row that is not in the component list and expects `unrecognized`.

### Check against the code

- `_call` with `ITEM` catches each `Exception` and counts one failure; `COUNTS` counts and raises again. An `EvidenceError` then sets the block, an `OperationalError` or `OSError` the backoff.
- None of the 15 new stored reasons is in `STORED_REASONS` now (209 members here, 210 at coord).
- Import contracts: I1 to I11 in both trees; the new one is I12.
- ADR files end at 0028 here and at 0027 at coord, so 0029 is the next number.
- Installed tables: 101 here (with S27) and 101 at coord (with S23). S23, S24 and S27 together give 107, and S29 gives 114.
- Not in this tree: S23, S24. Their addresses, message rules and tests come from their contracts and from coord.

### Open for the implement ticket

- T27 (`tests/test_s23_engagement_docs.py`) and T28 (`tests/test_s27_docs.py:77`) pin the table count or the component list. They are not in S29-Q0 or S29-D1. S24 can add more tests of this kind. They need the approval of the product owner before the edit.
- Line numbers of the test table are measured again at the implement base.
