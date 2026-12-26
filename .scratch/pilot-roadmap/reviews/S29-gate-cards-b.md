# S29 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S29: "Deliver durable task and alert notifications through inbox and email". A new owner `smi_notifications` (recipient preferences, attention, channel delivery: inbox and email) with durable events, retries and an uncertain-state policy; task and alert owners keep the outcome events. S29 retires the two English pages `/inbox` and `/inbox/{id}` (the addresses stay). Already decided: the existing-test, pyproject.toml and AGENTS.md edits that the contract lists are allowed by the coordinator (S29-Q0). Answer each question with the letter and one line of reason; say if you want another option.

## S29-Q10 — Send again.**
- (a) Allowed for `uncertain` and `failed`, for the newest delivery only, with one action, at most `max_reissues` for each event. It pins the current active settings.
- (b) Allowed for `uncertain` only.
- (c) As (a), with a second confirmation.
- Recommendation: (a). The spec wants one attributable action. A failed message has the same need after the operator corrects the settings.

## S29-Q11 — The domain of the Message-ID.**
- (a) The domain of the configured sender.
- (b) A new key.
- (c) A fixed product domain. The product owns no domain.
- Recommendation: (a). It needs no new value.

## S29-Q12 — Text and language of the email.**
- (a) One fixed template with one language (`en` or `ko`) from a required key. It names the outcome or the alert method, the time and the link. It has no count and no failure code. It is sent also when the support was withdrawn before the send, because it holds no source value.
- (b) Both languages in each message.
- (c) As (a), without the method name.
- Recommendation: (a). Check the eight EN and KO texts in AC7. A person who knows the language must approve the KO wording (S25 or S35).

## S29-Q13 — The link in the email.**
- (a) `link_base` is `http` on a loopback host with a port, or `https` on a host. The link is `<link_base>/inbox/<event ID>`.
- (b) Loopback only.
- (c) Also `http` on a private network address.
- Recommendation: (a). The spec says that the link can need access to the review machine. (c) would send governed pages without encryption. `https` needs a proxy that the operator installs; S29 adds none.

## S29-Q14 — A changed configuration.** A retry must keep the original sender, recipient, language, link and bounds (S29-A04). A changed file must not change the recipient without a human action.
- (a) The delivery keeps its pinned content. The mail server and credential come from the current settings. When the file differs from the activated version, sending stops with a visible state until the operator activates again.
- (b) As (a), but sending continues with the last activated version.
- (c) The new file applies at once.
- Recommendation: (a). It is the only option in which each address and server in use was activated by a person. Consequence: each edit of the table, also of a number, needs one activation. A new recipient cancels the waiting messages of the old one and does not send them again.

## S29-Q15 — Who can activate, disable and send again.**
- (a) A new setting `[review].notification_operator` with a flag, off by default, through the screen and Python. Each local user can mark an item as read. No new command-line command.
- (b) The installed `monitoring_operator` setting.
- (c) As (a), and also commands of `smi-ingest`.
- Recommendation: (a). Each operator setting has one purpose now, and S26 has the same form.

## S29-Q16 — Read and unread.**
- (a) One state for each event in the workspace, changed only by an explicit control.
- (b) Opening the detail marks the item as read.
- (c) One state for each actor ID.
- Recommendation: (a). There is one configured recipient. With (b) a read address writes data, or the screen must send a hidden command. (c) belongs to S40.

## S29-Q17 — Retention.** The spec wants a finite retention.
- (a) After `retention_days` (required, no default), delete the attempt details and the request records of finished deliveries. Keep the event, attention and delivery identity.
- (b) Delete all rows of an old event. Then the sweep finds the event again, and a second email is possible unless another rule stops it.
- (c) Keep all rows.
- Recommendation: (a). The kept rows hold IDs, codes and times only.

## S29-Q18 — The runtime component.**
- (a) One component `notifications`, before `maintenance`, for sync, send and clean-up.
- (b) Two components, `inbox` and `delivery`.
- (c) A clean-up stage inside `maintenance`.
- Recommendation: (a). The existing tests use `delivery` and `inbox` as names that must be refused, and they stay unchanged with (a). The S27 change of the maintenance stages is also not touched.

## S29-Q19 — Cost of a send.** The spec says that a send belongs to the accounting if it costs money.
- (a) A mailbox send has no cost operation. A `scope_id` on `routes.email` says that it costs money; then the channel is blocked with a visible reason.
- (b) A metered cost scope for each send.
- Recommendation: (a). Tell us if the mailbox provider charges for each message; then (b) is necessary before S31.
