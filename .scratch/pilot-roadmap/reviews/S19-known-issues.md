# S19 known issues (review loop closed after round 3 by the product owner, 2026-11-20)

Review head `e1935e9` (code head `f36f192`). Votes: `reviews/S19-r1/tally.txt`, `S19-r2/tally.txt`, `S19-r3/tally.txt`. Rounds 1 and 2 found one residue each of one class (a hostile stored value makes a window read raise); every correction was small and verified. The owner closed the loop after round 3 with the items below.

| ID | Severity | Tag | Known issue |
| --- | --- | --- | --- |
| S19-R3-C1 | MINOR | hostile-input | ACCEPTED (3 REAL votes, all with own repro), deferred by the product owner on 2026-11-20 (no round 4). A stored `acquisition.elapsed_seconds` (or other window JSON value) nested about 10,000 levels deep makes `recent.read_window` raise `RecursionError` instead of reading as unrecorded (depth 5,000 reads; PostgreSQL itself rejects depth 19,000). Only direct SQL tampering can store such a value. Binding for `elapsed_seconds` only (S19-R1-C1 and S19-R2-C1 instructions, constraint 4, row R16); the same failure in `coverage.withdrawn_records` and in configuration values is hardening beyond the contract. Reproduction: `reviews/S19-r3/candidates.md` C1 and `validator-vote.md` C1. |
| S19-KI-DECODE | MINOR | hostile-input | PRE-EXISTING, outside S19 (constraint 30): the stored-value decode class. An oversized stored integer (more than 4300 digits) raises `ValueError` at the driver's JSON decode in readers that S19 does not change: the observation query, timeline and `read_observation` (`recent_x_observations` JSONB), `read_topic` (topic revision documents), `RecentPolling.read` (occurrence and activation JSONB), the assessment JSONB columns of the alerts and semantic owners, and `returned_records` and `coverage` integers outside the window read. S19 fixed the window read for `elapsed_seconds` only (round 2, cursor-scoped loader in `smi_monitoring/recent/store.py`). Source: `implementor/S19-r3-report.md` (code reading) and the round-2 and round-3 candidates. |

Rejected without a known issue: S19-R1-C5, C6; S19-R2 none; S19-R3-C2 (test proof gap: no control for a signed 4,300-digit integer; hardening only, no row or constraint requires it) and C3 to C6 (docs bullets that are scoped by position or true for both versions).

Decided: S19-R1-C3 (roadmap sentence changed, row R92, constraint 32). The round-2 docs finding C2 was narrowed to line 233 and fixed.

Open items for the owner at the S19 close: the three module `AGENTS.md` changes (protected paths: `src/smi_monitoring/{alerts,recent,semantic}/AGENTS.md`) need the owner's exact approval before a green record; W02 stays open (no enablement claimed).
