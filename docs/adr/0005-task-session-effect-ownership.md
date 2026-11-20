# Keep task ownership and its effects on one PostgreSQL session

Status: accepted

An acquisition task can live longer than a worker process. The task already owns stable identities for the attempt, the ingestion run and the publication. Competing workers must resume those committed effects. A worker that returns late from I/O must not mutate the task or the source support of its successor. A status transition of the task row alone cannot protect writes that the worker makes later on independent owner connections.

Use one task-specific PostgreSQL session advisory lock and a new execution ID. Check the execution ID under the task row lock. Check the terminal state again in the claim transaction. The ownership rules are as follows:

- Each task-dependent mutation joins a transaction that the caller owns, on that same ownership connection. The mutation uses public ingestion, canonical and publication operations.
- The session stays open across I/O. No database transaction or row lock spans the collection.
- Session loss releases the claim and aborts the pending owner writes. The old handle cannot reconnect.
- After a lost acknowledgment, recovery uses the committed progress and the original publication again.
- The link between the task and the publication is an ownership receipt. It commits atomically with the publication on that session.
- Recovery validates the receipt against the exact durable prepared support and against the attempt and run lineage that the source owns.
- The terminal outcome, the attempt completion and one source-free completion event join a later fenced transaction.
- A lost acknowledgment cannot hide a committed completion. The unique task reference of the completion makes delivery and reconciliation idempotent.
- Different tasks have different sessions. Thus, each task keeps independent progress.

A publication request string gives idempotency. It does not give task authority. Public callers can select the same string, and even identical support. Only the fenced worker can create the task receipt in the actual publication transaction. Thus, after a lost acknowledgment, the worker does not adopt unrelated publications or publications without a receipt, and it does not expose source values. Historical completion stays different from the current availability of support.

This decision trades timed failover for a small local protocol. A lease with tokens can enable automatic takeover. But it still needs transactional fences around the effects of each actual owner, and explicit semantics for renewal and expiry. A session lock together with write connections that open separately leaves a gap for a stale worker. A lock for the full workspace serializes independent tasks without need. A broker does not remove the need for effect ownership.

A worker that is connected but paused keeps ownership until the session closes. Failure detection follows the PostgreSQL and transport configuration. When a session closes, it cannot cancel an external operation that the worker already dispatched. Safe replay and ambiguous paid operations stay adapter contracts. This decision guarantees local effect ownership for each task. It does not guarantee exactly-once requests or charges on the provider side. It also does not guarantee novelty admission across different tasks that collect the same capture. Bounded source-free recovery summaries keep the total handoff count, the initial producer, the stable attempt and run, and the exact support. They do not keep unbounded arrays of actors or phases.
