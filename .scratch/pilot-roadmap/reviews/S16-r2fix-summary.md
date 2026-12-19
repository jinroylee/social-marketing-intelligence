# S16-r2fix summary

- C1: `stored.bounded_loads` is the one decoder of stored schedule jsonb. It changes each container that opens deeper than 64 levels into the unreadable value before it decodes the text. The five cursors of `__init__.py` and `allowance.py` and the two decodes of `tick` use it. A field nested 10,000 or 16,000 deep reads as only that field unreadable in DR1, DR2 and every owner read, on Python 3.12, 3.13 and 3.14.
- C2: The `resend` event sends the command of `uncertain` with its request ID and body and keeps the edits, for every command kind. A `save` event while a result is not known still resends only the same document.
- C3: The form state `edited_since_send` records an edit, an added row or a removed row made after the send of a command. While it is true, a DR1 read replaces the edits only when they equal the document of the read.
- The checker has the positive R3 and R7 oracles and one mutation for each that it fails on.
- Docs: `docs/local-review.md`, `src/smi_tasks/schedules/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` (protected files) and the contract row E24.
- Evidence:
  - Full managed pytest: 6,823 passed at `4fc773fc`.
  - Node: 350 passed.
  - Damage test: 15 passed on 3.12.12, 3.13.9 and 3.14.9.
  - Record at `4fc773fc`: exit 1 at the guard with PROTECTED_CHANGE 7, ASSERTION_CHANGE 24 and TEST_CHANGE 5.
- Report: `.scratch/pilot-roadmap/implementor/S16-r2fix-report.md`.
