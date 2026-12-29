QUESTION
head SHA: 9c0d6c4dba27704f8792a4e28cf5ba47c3fbafdc (branch integration/pilot-roadmap-b, equal to coord; no commit of this ticket yet, tree clean)
outcome: the inputs of two decisions (G12, G10) are not correct at the code, and G1 has one open case. All other decisions are correct at the code. No decision makes a change of SQL, an AGENTS.md file or another protected file necessary.
files modified: none. A complete draft with the recommended answers is ready outside the tree (5 AC, 41 rows). After the answer, one commit is sufficient.

## Question 1 — D1-G12: there is no route table for pages

Decision: "The test reads the route table and does not hold a closed list."
Evidence: only `/api/v1` has a route table (`ApiRouter`). A page address is accepted in `ReviewApp._get` (`src/smi_review/app.py:241`) by a chain of conditions. The sources are: literal paths and patterns in that method, `MONITORING_ADDRESS` (`app.py`), `INBOX_EVENT` and four `*_ADDRESSES` tables (`views.py:187,257,295,328`). This is equal on HEAD and on S28.

- **A (recommended)**: the test reads the addresses from these sources (the syntax tree of `_get`, the two patterns and the four tables). An address with an ID uses a saved record of the workspace when it has one, else an unknown UUID. An address that has no sample fails the test. No product code changes. A trial of this method found 39 addresses, 51 forms with the optional parts. With an unknown UUID, each form gave 200, 303 or 404 and no 503.
- **B**: the product code gets one route table for pages, and the test reads it. This is a refactor of `app.py` that D1 does not have now. The lane can change.
- **C**: a closed list of the screens that the guide names. The decision refuses this.

## Question 2 — D1-G10: the health panel does not show the text of the shown and total count

Decision: "the health panel keeps its installed text of the shown and total count".
Evidence: the key `discovery.health.truncated` ("Showing {shown} of {count} instances.") is in `catalogs.mjs`, but no code uses it on HEAD or on S28. With 20 of 25 instances, the installed health panel shows two fields: `Instance count: 25` and `More instances exist: Yes` (KO `인스턴스 수: 25`, `더 많은 인스턴스가 있음: 예`). (The monitoring screen M1 has its own text; D1 does not touch it.)

- **A (recommended)**: the row expects the installed fields. The health panel does not change.
- **B**: D1 adds the text to the health panel. This is new behavior. Q5 says that D1 changes only the activation panel.

## Question 3 — D1-G1: a "last recorded" time that cannot be read

Decision: the shared line shows the newest time of its instances. It does not say what occurs when one of the times cannot be read.
Evidence: the case is reachable. `tests/test_discovery_api.py:505-508` has a stopped instance whose `heartbeat_at` is unreadable. The installed text for one such instance is `last recorded at Stored value cannot be read`.

- **A (recommended)**: the line shows the newest time that can be read. When no time of the group can be read, the line shows the installed text of the first instance.
- **B**: an instance with a time that cannot be read keeps its own line, as an instance with an unreadable switch value does. The count then does not include it.

## Checked at the code

All checks used a scratch copy (S28 merged, with the D1 trial change).

| Decision | Result |
| --- | --- |
| G1 | start 12:00 with record 12:00, and start 09:00 with record 18:00: one line, 18:00 UTC, count 2 |
| G2 | `enabled = true` with no `mode` key: `accepted`, exit 0 |
| G3 | EN `Stored value cannot be read`, KO `저장된 값을 읽을 수 없음` |
| G4 | the two orders give two lines each; the first line has the count 2 |
| G5 | DR3 does not answer while the other reads continue: the running line shows "last recorded" |
| G6 | with the interpretations published: 17 candidates selected, LC3 gives 200 `exported`, the list has the packet. For this sample and brief, a publication of source support only also selected 17 |
| G7 | no file, then Config S with the same request ID: `task_request_conflict`, exit 1; a new request ID: `accepted` |
| G9 | exit 0, `waiting`, `live_operation_authorization_required`, `resumable` true, no HTTP request |
| G11 | the text is at the end of the line in EN and KO; one instance has no count text |
| E14, E25 | `accepted` for three request IDs; one post on 2026-10-04 and no post on 2026-12-29 with `daily_at` 09:00 |

`tests/client/discovery.test.mjs` passes with the trial change. 200 Python tests in 9 files that reach the change also pass: pilot configuration, discovery docs, publications, runtime CLI, S20 docs, task docs, operator commands, discovery parity and S22 docs. The full suite and `tools/check.py` did not run.
