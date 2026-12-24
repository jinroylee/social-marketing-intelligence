# S30-g1a decisions (Answerer)

## S30-G4
DECISION: a
RULE: An optional plan text field that is empty or holds only white space (`""`, `"   "`, `"\u3000"`) gives 400 `invalid_learning_payload`, only `null` means unknown, and the form sends `null` for a blank area.
WHY: The API stays closed and equal to its stated bound, and the form already owns the blank-to-null step.

## S30-G6
DECISION: a (the owner read is in scope for S30)
RULE: A new planning-owner and quality-owner read `request_holder(request_id)` per workspace runs inside the campaign lock (LC1, LC2) or the workspace advisory lock (LC3), and the same request ID on another command or another campaign gives 409 `learning_request_conflict`.
WHY: One request ID must mean one request, as in S20-G7; a silent new request on another campaign breaks idempotency.

## S30-G16
DECISION: b
RULE: `export_packet` is offered only for a generated shortlist with a non-empty selection and a current-KB method (source-free fields), `add_note` stays coarse, and a support withdrawal stays a visible 409.
WHY: The user is not offered an action that a source-free field already shows will fail.

## S30-G23
DECISION: a
RULE: Lost permission gives governed data with null leaves, a withheld read is only for broken metadata or an expired lease, the client then shows a withheld notice and no attribution, and the docs state this.
WHY: It matches E27 and AC10 for the normal case and needs no second read.

## S30-G24
DECISION: a
RULE: A shortlist with zero support rows counts as available, with a synthetic LR3 owner entry (checked time from the transaction, empty expiries).
WHY: The base page showed the note, and the shortlist has no source to withdraw.

## S30-G27
DECISION: b
RULE: For a shortlist that has a packet, the export control shows the list of its existing packets beside it and asks for a confirmation before it makes another packet.
WHY: Packets count against 5,000, so a second packet must be a choice and not an accident.

## S30-G28
DECISION: a
RULE: LR4 does not list a packet exported with `--include-synthetic`, and `packet_count` and the cursor ignore it.
WHY: LR5 refuses it, so a listed link would be a dead end.
