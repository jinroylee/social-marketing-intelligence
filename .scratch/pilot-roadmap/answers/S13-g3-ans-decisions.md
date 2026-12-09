## S13-G12
DECISION: (b).
RULE: `resumable` is false while a live worker holds the task, even when the stored status is "waiting" for a retryable reason, and it is true for a retryable reason only when no live worker holds the task.
WHY: Only one actor may run a task, so the read must not invite a second resume.
