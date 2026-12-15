Gap count: 34. Questions of intent: 15.

# S15 contract gaps

"Spec" is `implementation-roadmap/specs/15-conversations.md`. "Q1" to "Q11" are the lines of `S15-constraints.md`. "AT" is the shared contract of the architecture target. A gap with "(question)" has no settled output. See "Questions of intent".

| Gap | Catalog class or 'new' | Concrete input | Expected output per spec (cite section) | Why reachable (≤15 words) |
|---|---|---|---|---|
| G1 (question) | C2.9, C6.11 | No `[conversations]` section. A saved legacy answer exists. Open `/knowledge/answers/{id}`. | Not settled. AC2 gives 503 on CR4. AC15 removes the old page. Spec §Data migration keeps legacy answers standalone. | The default configuration and `smi-review` without `--config` have no section. |
| G2 (question) | new: derived copy of deleted text | Send `Jiyeon rash after cushion`. Prepare. Delete (CC6). Open `/knowledge/results/{query_result_id}`. | Not settled. Q4 removes all conversation prose. The pinned scope keeps `logical_terms`, which are the question words. | CR3 shows the result ID. The saved-search page prints the scope. |
| G3 | C2.8 | 101 expired conversations. One CC1, or `expire-conversations` without `--limit`. Then run `expire` again. | All 101 are removed (Q5 "all expired rows"). AC10 `limit=100` removes 100 only. The second run returns zero counts. | A workspace that is idle for one retention period collects many rows. |
| G4 (question) | C6.9 | Delete, or let expire. Then: exact CC2 replay; CC3, CC4, CR3 with the old `turn_id`. | Not settled. Turn rows are gone, so CC3, CC4, CR3 can only give 404 `conversation_turn_not_found`. AC6 says 409. CC2 replay cannot be `duplicate` (Q4 "exact retry"). | An old tab or a `?turn=` link holds the turn ID. |
| G5 | C6.2, C2.11 | `expires_at` is past and no command ran. CR3, CR4 of its turn. CR1 with that conversation as `cursor`. | No human text (Q5 "Reads withhold"). CR3 `input` and member inputs null. CR4 `question` null. CR1: the named cursor error, not 503. E41 and E74 cover CR2 only. | Reads never remove rows. |
| G6 (question for CR4) | authority (AC1) | Actor B sends CR3, CR4, CC3, CC4, CC5, CC6 with the IDs of actor A. | 404 not found, no row (AC1, spec §Data migration "actor ownership"). CR4 of A's turn answer is not settled. E76 covers CR2 and send only. | A restart with another `--actor` keeps the same database. |
| G7 | C5.5, C6.6 | CR3 of a turn that is `accepted`, `cancelled`, `interrupted`, or whose answer is `empty`. | 200 with input, context and dates (spec §UI reads "Per-turn sources"). `compose_governed` with no owner returns withheld. | Each new turn has no support. |
| G8 (question) | C6.6 | Withdraw one input of a `complete` turn. CR3. | Not settled: full source-free data with `findings` [] (E64, E37), or the withheld body with only `selection` and `reason` (AC8). | Source withdrawal is the S15-A04 case. |
| G9 | C2.10 lease, AT | An unselected input has `expires_at` 5 s ahead. CR3 and CR4. | `display_valid_until` is at or before that time (AT §Shared contract "all actual inputs"; spec §Invariants "Any lost full input"). | A model selects only some inputs. |
| G10 | GATEEX-012 open views | (a) The standalone view `/knowledge/answers/{id}` is open. Revoke. (b) The log is open. Revoke. Read the turn state label. | (a) The findings go away on the next revalidation. (b) The label becomes `unavailable` (S15-A04, S15-A06). AC12 names turn CR3 and the inspector only. CR2 is not read again. | Both views show source values or a source-dependent state. |
| G11 | C6.11, C6.1 | (a) A turn in a conversation with `include_synthetic` true. (b) The S14 journey link `/knowledge/answers/{id}?include_synthetic=yes`. | AR3 and CR4 get `synthetic=true`. Enrichment links keep `?include_synthetic=yes` (spec §UI reads; AC15 parity). The AR3 default gives 400 `synthetic_evidence_excluded`. | `research.mjs` already makes this link. |
| G12 (question) | C5.5, C6.4 | CC3 sets `preparation_started_at`. No answer row yet (slow search, or `ask` raised). Reload at 30 s. Send CC3 again. | Q7: unknown state, no second prepare. AC definitions give `accepted`, and a second CC3 calls `ask`. | A reload or a second tab during a slow search. |
| G13 (question) | new: non-final state on an open screen | Provider route. The model answers after 12 s. The client stops CC3 at 10 s. | The turn shows `preparing`, then its final state, with no second model call (spec §UI reads). No rule reads CR2 again. | `api.mjs` caps at 10 s. A route timeout can be 30 s. |
| G14 | C6.9 | CC2 is accepted, the response is lost. The user presses Enter again. | The client sends the same `request_id` and body and gets `duplicate`, then prepares (spec §Invariants "Retried exact send"). `api.command` makes a new ID each time. | A network loss or a client timeout. |
| G15 | C6.10 | A draft save is in flight, or `draftDue` fires, when Enter sends with `draft_version` 2. | After `sendAccepted` the saved draft is empty and no conflict shows (AC4, spec §User outcome). Else the sent text returns after a restart. | A user types, pauses one second, then presses Enter. |
| G16 (question for typing) | C6.10 | (a) Enter two times before `sendAccepted`. (b) Type more text after Enter, then `sendAccepted` arrives. | (a) One CC2 only (S15-A02). (b) Not settled. AC14 sets the text to `""` and loses the new text. | Fast typing on a slow response. |
| G17 | C6.10 | Tab B sends at an old head and gets `conversation_head_conflict`. Then presses Enter again. | The screen reads CR2 again. The second send uses the new head. The draft stays (S15-A02). | Two tabs on one thread. |
| G18 (question) | C6.10 | `draftConflict`. Then one more key. | Not settled. With the server version the next save overwrites the other draft silently. With the old version each save fails. | Two tabs on one thread. |
| G19 | C2.9 with Q3 | Open thread A, type nothing, open thread B. Also with an expired draft in A. | No CC5 (Q3 "a read is not activity"; spec §Failure "Expired drafts disappear"). AC14 and E71 give one save on each `threadLeave`. | Each thread switch. |
| G20 (question for caret and scroll) | C6.11 | Type, then within 1 s click the `/tasks` navigation link. Come back. | The draft has the typed text (spec §UI reads "Keep scroll/draft/thread/selection across ... navigation"). The link loads a new document and drops the timer. | Navigation links are plain anchors. |
| G21 | C2.4, C5.3 | Paste 4,001 bytes in the composer, wait, then switch threads. | The text stays in memory, the screen shows a catalog message, no send and no save loop (AC9, AC14). E39 covers send only. | A paste of a long brief. |
| G22 | C1.7, GATEEX-018 | Input of only U+FEFF. Input of only U+0085 or U+001C. | Client and server agree. Empty or blank text never sends (AC14, spec §Acceptance S15-A04). JavaScript `trim` and Python `strip` differ on these. | A paste can hold these characters. |
| G23 (question) | C2.5 | Send (the draft becomes `""`), or never save. Come back after `draft_retention_days`. | Not settled. The definitions give both `empty` and `expired`. AC14 E72 would show "draft expired" for no text. | Each sent thread has an empty draft. |
| G24 (question) | C2.9 | Send turn 1, send turn 2, cancel turn 1, prepare turn 2. | Not settled. AC5 fixes "included" at acceptance, so the cancelled text goes to the model (Q2 omits cancelled turns). | Send does not wait for prepare. |
| G25 | C2.3, C2.7 | `max_context_turns` 0; `max_context_bytes` 0; total equal to the bound; item bytes 120, 400, 120 (newest first) with bound 300; a cancelled turn inside the window. | 0: no member rows, all turns counted. 0 bytes: all `context_byte_limit`. Equal: included. 400 is omitted and the older 120 is included. The cancelled turn does not pull in an older turn (AC5, Q2). E14 passes with "stop at first large item". | All values are valid configuration or normal use. |
| G26 (question) | C2.2 | 100 long caption facts near 131,072 bytes plus 16 KB of context. | Not settled. The follow-up is `blocked` with `answer_context_bound_exceeded` (or `model_request_bound_exceeded`), but the members say `included`. | Context adds bytes to the same input bound. |
| G27 | C2.9 | Send with `max_context_turns` 10. Set it to 2 and restart. CR3 of the old turn. | `max_turns` and `max_bytes` are the values at acceptance (S15-A03 "exact included/omitted prior context"). No column stores them. | An operator changes the configuration. |
| G28 (question) | C2.9, C6.5 | Save with `retention_days` 90. Set 7 and restart. Read at day 10. | Not settled. The stored `expires_at` stays at 90 days until new activity (Q3; spec §Configuration "finite ... retention"). | An operator shortens retention. |
| G29 | C3.5, C3.11 | CC2 `draft_version` `true`, -1, `"1"`, a 4,300-digit integer, or no key. CC1 `include_synthetic` `"false"`. | 400, no row, draft unchanged (AC4, AC16). `true` must not match version 1. No reason code is listed for these. | Any API client. |
| G30 | C6.9 | The `request_id` of a send on conversation A, used on conversation B. The same for draft and deletion. | 409 `conversation_request_conflict`, no row (AC4 "changed body"). A lookup per conversation hits the workspace unique key and gives 503. | E47 covers other commands only. |
| G31 | C6.9, C6.3 | CC6 with a new `request_id` on a deleted or expired conversation. | 409 `conversation_deleted` or `conversation_expired`, `removed_at` and state unchanged (AC1 state list, K1 reasons). AC10 gives no order. | Two tabs delete the same thread. |
| G32 (question) | GATEEX-012 open views | The log is open. Delete in tab B, or the draft expires. No user action in tab A. | Not settled for deletion. Spec §Failure: "Expired drafts disappear with clear UI feedback". No rule reads CR2 again. | A screen stays open for hours. |
| G33 | C5.2, C5.6 | A turn with answer `reason` `model_route_unavailable` or `answer_support_changed`, and `missing_information` codes. | Catalog text in EN and KO, or the fallback text, no code token (AC13). E38 and the Risk flags code list omit both fields. | A missing model route gives this reason. |
| G34 | C3.7, C3.11 | SQL on the new tables: `expires_at='infinity'`, `accepted_at` year 10000, `head=-1`, `version` 2,147,483,647 then CC5. | Reads return 200 with the unreadable value, commands give a named error, never 503 (AC definitions "K1 unreadable value"; catalog C3.7). E26 tampers `knowledge_answers` only. | Old or hand-edited data. The catalog requires this row. |

## Acceptance criteria that cannot be tested as written

1. AC5: "canonical JSON" of `context_digest` has no definition (separators, ASCII escape, key order). A test cannot state a literal digest. The order of `QuestionContext.items` is also not stated.
2. AC8 with E37 and E64: no rule says when CR3 or CR4 is withheld. A withheld body has no `state`, so E37 (CR2 state equals CR3 state) cannot pass for `unavailable` (G8).
3. AC10 with E19: the counts `conversations`, `drafts`, `answers` have no definition. It is not stated if a draft or answer of a removed conversation is counted. The result depends on the internal order. The valid range of `--limit` is also not stated.
4. AC13 with E62: caret and scroll "across navigation between ... screens of one page session" cannot pass. Each navigation link loads a new document, and browser storage is not permitted (G20).
5. AC14: "shows the conflict with the server version" can mean the version number or the server text. The error carries numbers only.
6. AC6 (CC3, CC4): the receipt `status` of a repeat is not stated (`prepared` or `duplicate`; `cancelled` or `duplicate`).
7. E42 against AC10: a command runs `expire` first, so a refused command changes rows when an expired row exists. E42 can pass only with no expired row. The contract does not say this.
8. AC6: the refusals `conversation_deleted` and `conversation_expired` at the start of `prepare` cannot be reached after turn removal (G4).
9. E43: the HTTP status and reason of CC3 when `ask` raises are not stated.

## Questions of intent

### G1. Saved answers when conversation storage is off
Facts: Storage is off unless the operator adds `[conversations]`. The old question page and answer page are removed. With storage off, a user cannot ask a question or open an old answer in the browser.
- (a) Keep the single saved answer (CR4) open when storage is off. Asking needs storage.
- (b) Keep all new reads and commands off, as the contract says.
- (c) Keep the old pages until the operator turns storage on.
Proposal: (a). CR4 stores no new data. Say in the user guide that asking now needs storage.

### G2. Question words that stay after deletion
Facts: Each answer keeps a saved search record. It holds up to 64 words of the question (lower case, common words and brand names removed). A user who has the record ID can open it. Deletion blanks the question but not these words.
- (a) Also blank these words at deletion and expiry. The record then shows less detail about how it searched.
- (b) Keep them, and say so in the delete confirmation and the documents.
Proposal: (a). Q4 says deletion removes all conversation text.

### G4. Retries and old links after deletion
Facts: Deletion removes each turn record. An old tab that sends the same message again is told "conversation deleted", not "already done". An old link to a turn says "not found".
- (a) Keep turn records without text. Retries say "already done" and old links say "deleted".
- (b) Remove the records. Change AC6 and E-rows to "not found".
Proposal: (b). It keeps less data. State that only the delete and create retries stay exact.

### G6. Another user's saved answer
Facts: The old answer page showed each answer of the workspace to the local user. The new single-answer page can show the question text of another user's private thread.
- (a) "Not found" for a thread answer of another user. Old standalone answers stay visible.
- (b) Show all answers, as before.
Proposal: (a).

### G8. A turn whose source was withdrawn
Facts: The source text must go. The user's own question, the list of earlier questions used and the dates are not source text.
- (a) Show the question, context, IDs and dates. Show no findings.
- (b) Show only "unavailable".
Proposal: (a). The spec asks for per-turn sources.

### G12. A preparation that started but has no answer record
Facts: For a short time, or after a failure, the system knows that preparation started but has no answer. The contract calls this "accepted", so the screen can offer "Prepare" again. No model call has occurred.
- (a) Show "preparing" for 120 s, then "interrupted". Refuse a second prepare.
- (b) Show "preparing", then "interrupted", but let a second request run if there is no answer record.
Proposal: (a). It agrees with Q7.

### G13. Who starts preparation, and how the screen learns the result
Facts: The contract does not say if the screen prepares automatically after send, or which buttons each state has. The browser stops a request after 10 s. A live model can take 30 s.
- (a) Prepare automatically. Read the log every few seconds while a turn is not final. A turn that did not start shows "Prepare" and "Cancel".
- (b) Prepare with a button. Refresh only by hand.
Proposal: (a).

### G16. Text that the user types while a send is in progress
- (a) Keep the new text in the box. Clear only the sent text.
- (b) Lock the box until the send ends.
Proposal: (b). It is simple and loses no text.

### G18. Two tabs edit one draft
Facts: The screen shows a conflict and keeps the local text.
- (a) Stop automatic saves until the user chooses "keep mine" or "load the saved text".
- (b) The next key overwrites the other draft.
Proposal: (a).

### G20. Scroll and cursor position after a page change
Facts: A click on a main menu item loads a new page. Without browser storage, the screen cannot keep the scroll or cursor position.
- (a) Keep drafts only (save at once when the user leaves the page). Keep scroll and cursor only between threads and on a language change.
- (b) Make menu changes without a page load. This is a larger change.
- (c) Permit browser storage for positions.
Proposal: (a).

### G23. The "draft expired" message for an empty draft
- (a) Show it only when the draft had text.
- (b) Show it for each old draft record.
Proposal: (a).

### G24. A question that the user cancels after the next question was sent
Facts: The next question already lists the first one as context. The first text goes to the model when the next one is prepared.
- (a) Keep the list as fixed at send time.
- (b) Omit a turn that is cancelled at preparation time.
Proposal: (b). A cancel then means "do not use this".

### G26. Context that makes the model request too large
- (a) The follow-up fails with a clear reason.
- (b) Drop the oldest context until the request fits, and record each drop.
Proposal: (a) for the pilot. Add the case to the table and the documents.

### G28. A shorter retention setting
Facts: Each thread stores its deletion date when the user last used it. A shorter setting does not move old dates.
- (a) Keep the stored date. Say so in the documents.
- (b) Use the earlier of the stored date and the new setting.
Proposal: (b). The operator expects the shorter limit to apply.

### G32. A thread deleted in another tab
- (a) Clear the old tab at its next read or command.
- (b) Also check at intervals and clear without user action.
Proposal: (b) if G13 (a) adds a periodic read. Else (a).
