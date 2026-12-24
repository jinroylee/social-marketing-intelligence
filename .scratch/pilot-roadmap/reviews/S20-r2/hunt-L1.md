## S20-R2-L1-1 — Closed MR1/MR2 reads still change the retained form

- **Class:** spec-intent; C6.12 (freshness/navigation).
- **Severity:** MINOR — known-issue eligible.
- **Input:** REAL documented navigation/revalidation sequence, using the in-tree real-client harness and recorded MR1/MR2 envelopes. A second writer supplies revision 2 while the topic read is delayed; the MR1 counterpart uses a changed trusted topic default. No PostgreSQL tampering is needed for this finding.
- **Location:** `src/smi_review/static/client/monitoring.mjs:555-556` (the application of the response is at lines 532–536).
- **Expected:** Contract AC13, final bullet: “A late response for a closed or replaced key changes nothing.” This applies to each open read, including `monitoring-topics` and `monitoring-topic:<key>`; the same criterion explicitly lists both keys. Closing the view must fence its ordinary freshness read before it changes the reducer or `topicData`.
- **Actual:** `openRead` checks only whether the whole monitoring mount is closed. After navigation has removed this resource, it still calls `answerRead`, which dispatches `loaded` and changes the closed topic's `stored`, `edited`, `base_version` and `last_read`; MR2 also changes its retained `topicData`. The `current()` guard is applied only later in `show`/`withhold`, after these changes have happened. In the reproduced clean form, both its stored revision and its displayed-form value change after its key has closed.
- **Every instance found:** ordinary MR1 reads (`monitoring-topics`, reducer topic `NEW_TOPIC`) and ordinary MR2 reads (`monitoring-topic:<key>`). Other ordinary read kinds have no form sequence and do not enter `answerRead`. This finding concerns freshness-owned reads; the separately authorized command/recovery reads are not the reproduction.

**Reproduction:**

```sh
node /Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/l1-closed-key.mjs
```

Literal output:

```text
closed view: /monitoring/topics before version: 1 before query: cushion
closed view: /monitoring/topics after version: 2 after query: late after close
closed MR1 before: cushion
closed MR1 after: late defaults after close
```

The probe mounts the actual API, freshness, monitoring and workspace modules through `tests/client/monitoring-harness.mjs`; starts a timer revalidation; holds its answer; navigates to a view that closes the key; and only then releases the answer. Its second MR2 body has the new current revision, revision-list entry and count. Probe and literal log: `l1-closed-key.mjs`, `l1-closed-key.log` beside this report.

Relevant checks completed: `node --test tests/client/monitoring-form.test.mjs tests/client/monitoring.test.mjs` — 59 passed; `node --test tests/client/monitoring-display.test.mjs tests/client/monitoring-parity.test.mjs` — 16 passed. The existing late-key screen tests exercise governed window responses, so they do not catch the earlier source-free reducer application.
