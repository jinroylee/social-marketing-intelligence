# S16 known issues (harness v2.1 sections 4.2 and 4.4: accepted MINOR findings, not corrected)

Round 2 findings that are MINOR (evidence in reviews/S16-r2/candidates.md and validator-vote.md):
- S16-R2-C4: an unrelated keyword edit hides the stored line-break note of another keyword row.
- S16-R2-C5: a DR1 `current` that is the unreadable marker crashes the form rendering (needs a hand-edited row; synthetic input).
- S16-R2-C6: the retained Python `configure` changes its first refusal order after the new save order.
- S16-R2-C7: the DR3 prose "newest 20 instances" misstates the running-first selection.
- S16-R2-C8: the DC3 retry sentence promises no new occurrence, but a retry can create work.

Round 3 findings that are MINOR (evidence in reviews/S16-r3/candidates.md and validator-vote.md):
- S16-R3-C2: each DR1 revalidation read rebuilds the form inputs while the operator types (focus and caret can jump).
- S16-R3-C3: the worker allowance gate treats an unreadable fallback allowance inconsistently (needs a hand-edited row; synthetic).
- S16-R3-C4: the time-zone membership check sits first in the time and time-zone group of the fixed save error order (the S16-G2 order is unchanged; product decision on a finer position).
- S16-R3-C7: the docstring of `scheduled_live_authority` and row E42 overclaim.
- S16-R3-C8: the keyword limit 10 is hard-coded in one place (synthetic).

Parity check (reviews/S16-parity-check-vote.md), both MINOR:
- S16-P1: with an unreadable mode (a hand-edited `route_authority`), the screen says both "Live activation is disabled." and "Settings cannot be saved while live activation is active" (EN and KO).
- S16-P2: the `/schedules` case of the base enforcement-guard assertion in `tests/test_schedule_allowance.py` lines 46-53 was removed (listed Risk flag lines); coverage stays in `tests/test_schedules.py:127`.

Round 4 findings that are MINOR (evidence in reviews/S16-r4/candidates.md and validator-vote.md):
- S16-R4-C1: the query control hides stored line breaks.
- S16-R4-C2: a retained legacy time zone name shows as blank in the settings form.
- S16-R4-C3: a damaged field of a linked task, which the screen does not display, makes DR1 answer 503 (needs hand-edited stored data; partly pre-existing).
- S16-R4-C5: the reason `timestamp_requires_timezone` from the route snapshot has no D1 catalog text.
