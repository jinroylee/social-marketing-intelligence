QUESTION

S29-plan: the contract and the plan notes are written and committed. 22 questions need a decision.

- Head: `ec91f302c94f9873cdadb53b627d4f1fbfea18ce` on `integration/pilot-roadmap` (writer worktree). Not pushed. Tree clean. Coord was not merged.
- Contract: `.scratch/pilot-roadmap/contracts/S29-contract.md`
- Notes: `.scratch/pilot-roadmap/implementor/S29-plan-notes.md`
- Counts: 22 acceptance criteria, 168 edge rows, 34 parity rows, 19 entries of existing tests that change, 22 questions (S29-Q0 to S29-Q21).
- Lane: full. Size estimate: 2,600 to 3,400 product lines without tests.
- Files modified: the two files above. No product code, test or tool changed.
- Checks: a script checked the row numbers, the columns, the references and that each criterion has a row. No test and no database command ran.

Points for the coordinator:
- S29 retires the two English pages `/inbox` and `/inbox/{id}`. The addresses stay. Parity rows are mandatory and are in the contract.
- S29 must follow S23, S24 and S27. They change the same files (`inbox_views.py`, runtime, settings, catalogs, table counts). Notes section 5 has the list.
- `pyproject.toml` must change for the new package (S29-Q0). It is a protected file.
- No SPEC CONFLICT was found.
- S24-gapmerge Q1 and Q2 and S27-Q0 to Q16 had no answer in this session.

The contract holds the recommended option of each question. If an answer differs, the contract needs a merge step before implementation.

## Questions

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
