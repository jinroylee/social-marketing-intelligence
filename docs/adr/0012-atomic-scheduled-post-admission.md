# Commit scheduled new-post admission with canonical evidence

Status: accepted

Scheduled queries overlap, and workers can execute concurrently. A count of fetched records charges evidence that is malformed or denied, and it charges duplicate identities. A count of publication membership after the canonical writes lets too many new posts into shared evidence. Durable reservations before the mapping need a separate recovery protocol after each failure.

Admit unique eligible new posts at the canonical application. Do this after the normalization checks, the checks of the current process policy and the deterministic locks on canonical identity. Do this before the system creates entities or derivations. The ownership rules are as follows:

- The schedule owner gets only the normalized identities and the locked known-identity result from the canonical owner.
- The row of the schedule owner for each workspace and day serializes the remaining capacity across disjoint post identities.
- The admission disposition, the canonical writes and the applied or skipped status of the source commit on the existing task ownership connection.
- A rollback removes both the debit and the effects. No separate reservation survives a crash.
- A committed debit survives a lost acknowledgment. It opens again through the same observation identity.
- Ingestion owns the canonical SQL. Schedule admission owns its own ledger SQL. Neither owner reads the tables of the other owner to approximate authority or novelty.

A post has one platform, namespace, native and synthetic identity. Exactly one stable content identity is required for each mapped record. An identity that was not known before consumes one successful new admission. Refreshes of known records, and identities that the system already admitted or refreshed that day, keep different dispositions without more debit. This permits legitimate new observations. Unknown identities above the cap, and records without a stable post identity, keep their evidence and checkpoints with a skipped canonical status. Thus, outcomes with fewer records are visible. Invalid normalization or denied processing keeps the existing failure and quarantine semantics, and it never gets to admission. This decision counts successful canonical admission, independently of later publication availability or policy withdrawal. The deletion of a keyword or the withdrawal of support cannot silently refund the load of a day.

The immutable occurrence fixes its accounting day and timezone. This also applies to delayed execution after midnight. These rules apply to configuration and caps:

- Configuration edits on the current day can increase or decrease the effective cap.
- Used identities survive each edit, restart, removal and re-registration.
- If the cap decreases below the used count, the history stays and the remaining count is zero.
- Older days keep their last applicable configuration.
- Configuration and the bootstrap of a missing day share the schedule lock.
- The bootstrap selects the latest configuration that the system recorded before the fixed end of that day.
- Cap versions increase monotonically. Old queued contexts cannot overwrite a newer cap.
- An upgrade initializes the day metadata. It does not invent retrospective debits for effects that the system committed before enforcement.
- Historical task scope stays immutable. The system reads current enforcement and usage separately.
- Before the first tick of a new day, reads project zero used and the applicable configured cap under the fixed timezone. They do not create a ledger row or a task.
- A missing day row cannot hide usage, because admissions require its foreign key.

This decision adds short contention on the day row at canonical commits. Source I/O stays outside transactions. Early collection can still spend independent request, record or cost allowance for a result that the system excludes. The system promises no daily fill and no yield for each keyword. Post identity is source identity, not semantic similarity. Alternate namespaces stay different. External provider execution, live schedules and monetary control keep their separate owners and limits.
