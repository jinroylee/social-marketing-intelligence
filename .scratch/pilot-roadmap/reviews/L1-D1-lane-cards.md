# Lane cards for L1 and D1. Confirm or change the review lane. Short rules in ASD-STE100.
Rule (harness v2, section 6; v2.1, section 4.1): a ticket is in the FULL lane when it (1) adds a migration or DDL, (2) changes authorization, secrets, credentials or live-provider enablement, (3) changes a public `/api/v1` contract, (4) changes `tools/check.py`, CI, the test-integrity guard, agent configuration or a protected file, (5) has more than 2,000 changed product lines, or when its size is L. Each other ticket is in the STANDARD lane (three review lenses; holdout tests only for rows of the catalog classes C1, C2 or C3).

## L1-LANE — The live TikTok keyword route reads the creator handle from the correct field
Size S. No table, API route or credential changes. The mapper version becomes v2, the delay between two paid progress requests becomes 30 seconds, a `ready` reply does not read `Retry-After`, four screen texts change. Edits in 8 existing test files, one fixture and one `AGENTS.md` (agent configuration).
- (a) FULL. (b) STANDARD.
- Recommendation of the plan author: (a), because the path causes charges and a protected file changes.

## D1-LANE — Four defects of the local setup
Size S. `smi-ingest migrate` also calls the installed migration of two review tables (the SQL exists and does not change; no new DDL). One command works with a configuration file. Two labels and one repeated line on `/schedules` change. Documents change. No existing test changes. No API reply changes.
- (a) FULL. (b) STANDARD.
- Recommendation of the plan author: (b).
