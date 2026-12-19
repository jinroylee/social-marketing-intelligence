# S16-gatefix report

Base: `3069f603` (fast-forward from `coord/pilot-roadmap`). Ticket base for the guard: `b1220cd785d158629ebc7ef236ce2ce43a1cfae5`.

## Commits

| Commit | Content |
|---|---|
| `b457d9ab` | chore(scratch): decisions 4a–4d in the contract (E29, E69, Risk flags, E34) and plan notes 7.1–7.2 |
| `26d65c22` | docs(roadmap): planning-snapshot note in `gap-analysis.md` and its template; `write_sequence.py:176` statement |
| `8cb16da3` | test: `tests/test_discovery_damage.py` (new, committed failing) |
| `ef5f2919` | test: `1e400`/`-1e400` in `route_authority` move to the controls (PostgreSQL stores them as ±10**400, an intact integer) |
| `cf67a4ab` | fix: `document_view` checks damage before the byte measure; `configuration_mode` needs `bounded`; `tick` loads `route_authority` with `marked_loads` and refuses damage; docs |
| `2f5058b9` | test: the E90 checker fact, the E90 reducer tests and two mutations (committed failing) |
| `13f0597f` | fix: the reducer keeps the save conflict after keep mine until an applied read allows the save; docs |
| `73b5699c` | test: decision 4a (E29 at 250,000 spaces) and 4b (E69 reachable facets) |
| (this commit) | report, plan notes 7.3, review summary section |

## Files

- Code: `src/smi_tasks/schedules/__init__.py`, `src/smi_review/static/client/schedule-form.mjs`.
- Tests (all new at the ticket base, so free): `tests/test_discovery_damage.py` (new), `tests/client/schedule-form-check.mjs`, `tests/client/schedule-form.test.mjs`, `tests/client/discovery.test.mjs`, `tests/test_discovery_rows.py`.
- Docs: `docs/local-review.md` (damage sentence; D1 keep-mine sentence), `src/smi_tasks/schedules/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `implementation-roadmap/gap-analysis.md`, `implementation-roadmap/source/gap-analysis.md.tmpl`, `implementation-roadmap/source/write_sequence.py`.
- Scratch: `.scratch/pilot-roadmap/contracts/S16-contract.md`, `.scratch/pilot-roadmap/implementor/S16-plan-notes.md`, this report, `.scratch/pilot-roadmap/reviews/S16-r1-summary.md`.
- No edit of a test, helper or fixture that existed at the ticket base. No protected file changed in this ticket.

## Item 1: E24/AC14, a damaged document field (DR1 and DR2 answered 503)

- Before the fix (`8cb16da3`): `test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable` failed in 10 of 77 cases (`BIG` and `-BIG`, 5,000 digits, in each of the 5 fields: `TypeError` `_Damaged` is not JSON serializable in `document_bytes`). `test_e24_dr1_and_dr2_answer_200_over_loopback_with_a_5000_digit_daily_allowance` got 503.
- Fix: `document_view` replaces each field that is not `bounded` with the unreadable value before `document_bytes`.
- Class: every field × huge integer (8 number forms, 4,300 digits is the control), wrong type per field, nesting 5,000, `MAX_DEPTH+1` and 10,000 (whole document). Every read (owner `read`, `read_configuration`, DR1, DR2 over loopback) and every command (DC1, DC2 offline, DC2 live, DC3 and the runtime tick: `schedule_state_unreadable`, tables unchanged). DR3 reads no schedule value.
- After: 8 of 8 in `test_discovery_damage.py`.

## Item 2: E24/E87/E98/AC14, `route_authority` nested 10,000 deep (tick answered 503)

- Before: `test_e98_a_damaged_route_authority_reads_mode_unreadable_and_every_tick_refuses_before_any_write` read mode `live` for a damaged authority; `test_e98_dc3_over_loopback_is_409_for_a_route_authority_nested_10000_deep` got 503; the structural scan found the plain `tick` load (line 454).
- Fix: `tick` selects `route_authority::text` and loads it with `marked_loads`; damage, or a depth above `MAX_DEPTH`, is refused with `schedule_state_unreadable` before any write; `configuration_mode` reads such a value as `unreadable`. The E87 rule (an intact authority that is not live keeps the pre-S16 refusal on the runtime tick) is unchanged.
- Class: `test_every_stored_jsonb_load_of_the_schedule_owner_is_damage_aware` reads the package with `ast`; `test_the_structural_scan_finds_the_plain_tick_load_of_the_code_before_this_fix` shows that the scan finds the defect at `3069f603` (IMPLEM-022). Site table: plan notes 7.2.

## Item 3: E90/R5/AC11, keep mine while live

- Checker first (IMPLEM-011, IMPLEM-017): `schedule-form-check.mjs` records the keep-mine choice as a model fact. While it holds, the form must keep the save conflict until an applied read allows the save. That read moves the base to its version, and the first save after the release carries that version.
- Before the fix (`2f5058b9`): the E90 reducer row failed; the depth-10 E90 budget found 978 states with "R5: the form dropped the conflict after keep mine before a read allowed the save". Each of the two mutations (drop the conflict; keep the old base at release) is found.
- Fix (`13f0597f`): see plan notes 7.3 for each branch that clears `conflict`, edits or `recent`. `command` now keeps a save conflict for activate, deactivate and tick.
- Checker change after the failing commit (own S16 file): the first fixed run found a stale keep-mine read (v2, live) that came back after a read at v3 was applied. The release rule now compares the base with the applied stored version, and the head rule applies only after a release. A save that the user sends while the conflict is kept carries the form base, and the owner answers a conflict again (no lost update). The R1 rule exempts only the release read.
- After: Node stage 311 of 311 (306 before plus 5 new); the default budget explored 1,573,488 states with no broken rule; the E90 budget explored 81,880 states with no broken rule.

## Decisions

- 4a: E29 cases 300,000 spaces → `schedule_document_too_large`, 250,000 → `invalid_keyword_schedule` (`tests/test_discovery_rows.py`). The stub owner fails on any call, so neither case writes.
- 4b: the E69 client test uses only reachable combinations and checks four separate labelled facets.
- 4c (Risk flag): `tests/test_schedule_allowance.py` base line 337 `    from test_review import request, running` became lines 340–341 `    from a1_support import loopback` and `    from test_review import running` (an import-only change, in S16-implement).
- 4d: the planning-snapshot note is in `implementation-roadmap/gap-analysis.md` (regenerated byte for byte from the template).

## Checks

| Check | Result |
|---|---|
| `test_discovery_damage.py`, `test_discovery_owner.py`, `test_discovery_api.py`, `test_schedules.py`, `test_live_schedules.py`, `test_runtime_tick.py`, `test_source_selection_live.py` (managed, after `ef5f2919`) | 8 + earlier 321 passed (the one failure before `ef5f2919` was the 1e400 expectation) |
| `test_discovery_rows.py`, `test_schedule_allowance.py`, `test_discovery_damage.py`, `test_discovery_display.py` (managed run `implementor-20261219204641-12420`) | 55 passed |
| Node stage `node --test tests/client/*.test.mjs` | 311 passed, 0 failed; `discovery.test.mjs` rerun after the E69 edit: 26 passed |
| ruff check (changed Python files) | pass |
| mypy `src/smi_tasks/schedules/__init__.py` | no issues |
| import contracts | 11 kept, 0 broken |
| `tools/check_docs.py` | pass |
| `node tools/check_client.mjs` | pass (1,946 keys) |
| Full suite | not run (the ticket says not now) |

## Lessons applied

IMPLEM-001 (the earlier reproductions rerun), IMPLEM-004 (no recursive helper; the depth checks are iterative), IMPLEM-011 (step-back notes 7.2 and 7.3; checker first), IMPLEM-014 (docs in the fix commits), IMPLEM-015 (each damaged form one above its bound: 4,301 digits and above, `MAX_DEPTH+1`), IMPLEM-017 (one failing mutation per new checker rule), IMPLEM-022 (literal expected values; the structural scan shown on the old code), IMPLEM-023 (one predicate: `configuration_mode` and `bounded`). Catalog rows C3.7 and C3 row 11.

## Known limits

- `ScheduledPostAllowance.admit` and `require_occurrence` keep plain jsonb loads (worker path, and a value that the same tick transaction wrote); the structural test names both.
- PostgreSQL stores `1e400` as an exact integer, so that form is intact, not damaged.
- A save that the user sends while a kept conflict waits for its release carries the form base; the owner answers 409 and the conflict shows again.
