# S29 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S29: "Deliver durable task and alert notifications through inbox and email". A new owner `smi_notifications` (recipient preferences, attention, channel delivery: inbox and email) with durable events, retries and an uncertain-state policy; task and alert owners keep the outcome events. S29 retires the two English pages `/inbox` and `/inbox/{id}` (the addresses stay). Already decided: the existing-test, pyproject.toml and AGENTS.md edits that the contract lists are allowed by the coordinator (S29-Q0). Answer each question with the letter and one line of reason; say if you want another option.

## S29-Q20 — The inspector kind.**
- (a) One kind `outcome_link` for tasks and alerts, filled by NR2, opened from the list. The address `/inbox/{id}` shows the same content and can be shared.
- (b) Use the installed kinds `task_lineage` and `monitoring_alert`. The second is registered by the monitoring screen only, and the inbox would need its reads.
- (c) As (a), with a URL parameter on the list address.
- Recommendation: (a). It has one read and one render function.

## S29-Q21 — Where the addresses are stored and shown.**
- (a) In the preference version only, and on the channel panel only, in full.
- (b) As (a), but the panel shows a shortened form.
- (c) Store a digest only. A retry after a changed file could then not use the pinned recipient.
- Recommendation: (a). The person must see the complete recipient before the activation. No other read, log, receipt or health value holds an address.
