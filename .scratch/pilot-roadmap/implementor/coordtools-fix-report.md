# Coordinator tool fixes (work order coordtools-fix, owner decision D1, 2026-12-02)

## Summary

- Goal: the coordinator tools in `.scratch/pilot-roadmap/tools` stop the six repeated incidents of the backlog (lines 66-68, 97 and 108-114) before they cost a dispatch.
- Start: `git status` clean. `git merge --ff-only coord/pilot-roadmap` went from `a9fd4e5` to `cfe0b17`.
- Tools commit: `613d0ef`.
- Status: fixes 1, 2, 3, 5 and 6 are done and tested.
- Fix 4 is not done. Its input does not exist in a machine-readable form, so the work order's stop condition applies. See "Fix 4" and the QUESTION in the result.
- Nothing changed outside `.scratch/pilot-roadmap/tools`, except this report and its evidence folder. No change to `src/`, `tests/`, the root `tools/`, an AGENTS.md or CLAUDE.md file, `harness/lenses`, `harness/REVIEW.md` or `harness/templates`.
- The test runs touched no database, no running agent and no terminal key. No `orca` command ran.
- A full product recorder run is not needed: no file under `src/`, `tests/` or the root `tools/` changed.
- Lessons applied:
  - IMPLEM-002: the new `/status` parser was checked against each screen shape that the old one read (full card, newest of two cards, no card), plus the scrolled card.
  - IMPLEM-007: `agents.py postreboot` and a correction preflight ran for real (read-only, `--no-status`); the help outputs of both tools were compared before and after.
  - IMPLEM-008: the new correction check ran against every real `reviews/*/accepted.md`.
  - IMPLEM-010: the respawn follow-up changes only route files that are still open, and it does not run git.

## Fix 1. Waiter (`tools/wait_role.sh`)

- Changed: `tools/wait_role.sh`.
- New exits:
  - Exit 5 "ENDED WITHOUT RESULT": the herdr status is `idle`, `error` or `done` for `NORESULT_MIN` (new 4th argument, default 10), and the result file is missing.
  - Exit 6 "CONTENT NOTICE": the pane shows "This content can't be shown".
  - Exit 7 "USAGE LIMIT": the pane shows "hit your 5-hour limit", "weekly limit" or "usage limit".
- Exits 0 (result), 2 (blocked), 3 (timeout) and 4 (stalled) are unchanged. The first three arguments are unchanged.
- The log-growth rule:
  - Growth of another role's run log does not reset the exit-5 timer.
  - Only growth of a run log of the same generation (`<generation>/runs/*/stdout.log`, beside the dispatch's `result.md`) resets it.
  - Reason: a role that waits idle for its own background run is not finished. Example: my compliance-cleanup recorder ran in the background for 65 minutes while my turn was idle. The S11 incident (6 h idle, no run) still gives exit 5.
- The pane checks read only the last 15 non-empty lines, and only when herdr does not report `working`. So a working agent that quotes a limit phrase does not stop the waiter.
- Test hooks with unchanged defaults: `HERDR` (CLI path), `WAIT_ROLE_POLL`, `WAIT_ROLE_SETTLE`, `WAIT_ROLE_NORESULT_SEC`.
- Tests: `tools/tests/test_wait_role.py` runs the real script against a fake herdr CLI (11 tests):
  - `test_result_file_exits_0_as_before`
  - `test_idle_without_result_exits_5_with_a_clear_message`
  - `test_error_and_done_also_count_as_an_ended_turn`
  - `test_another_roles_growing_run_log_does_not_hide_an_ended_turn`
  - `test_own_generation_run_log_growth_delays_exit_5_until_it_stops`
  - `test_working_terminal_never_exits_5`
  - `test_openai_content_notice_exits_6`
  - `test_claude_usage_limit_texts_exit_7`
  - `test_limit_text_while_working_or_above_the_last_15_lines_is_ignored`
  - `test_blocked_still_exits_2`
  - `test_default_noresult_is_10_minutes`
- Sample (fake terminal, `WAIT_ROLE_NORESULT_SEC=3`):
  ```
  ENDED WITHOUT RESULT at 17:21:04: herdr status idle for 3 s and no result file /…/outputs/implementor/gen1/dispatches/t1/result.md
  ❯
  ```

## Fix 2. Preflight `codex_status` (`tools/preflight.py`)

- Changed: `tools/preflight.py`. Two new functions, `parse_status(text)` and `session_quota(root)`.
- `parse_status` reads `Permissions:`, `5h limit:` and `Weekly limit:` from the whole screen. The last match of each line wins, so the newest card counts even when the "OpenAI Codex" header scrolled off.
- When the screen has no limit lines, `codex_status` reads the quota from the last `rate_limits` record of the newest `~/.codex/sessions/**/*.jsonl` file:
  - It reads only `used_percent` and `window_minutes` (300 = 5h, 10080 = weekly), as 100 minus the used percent.
  - It prints nothing from the file.
  - The permission still comes only from the screen.
- The codex-quota line names the session file as its source when the fallback was used.
- `--no-status` is unchanged.
- A small robustness change: the quota check now uses a reading only when both the 5h and the weekly values exist. Before, a missing weekly line raised a TypeError.
- Tests in `tools/tests/test_preflight.py`:
  - `ParseStatus`: `test_full_card_with_header`, `test_header_scrolled_off_still_reads_the_card`, `test_newest_card_wins`, `test_screen_without_a_card_gives_none`.
  - `SessionQuota`: `test_newest_file_last_record`, `test_no_sessions_gives_none_and_prints_nothing`, `test_codex_status_uses_the_fallback_only_without_limit_lines`.
- Sample:
  - Recorded 33-line pane without the header: `{'5h': 64, 'weekly': 30, 'permissions': 'Full Access'}`.
  - Real fallback read on this machine: `session_quota {'5h': 100, 'weekly': 100}`.

## Fix 3. Respawn step (`tools/agents.py`)

- Changed: `tools/agents.py`. New `retarget_routes(old, new)` and `respawn_followup(role, old, new)`, called by `ensure_role` right after it writes `harness/roles.json`.
- (b) Routes: every route file `tools/tickets/*.route.json` that names the old terminal and has no result file yet gets the new terminal handle.
  - A new render with `render.py --route` cannot do this, because it refuses a used dispatch id.
  - Closed routes keep the old handle. They are the record of where a ticket ran, and `dispatch.sh` refuses a closed route anyway ("result file already exists").
  - This is a judgment against the literal "every route file". Change one line if the coordinator wants all of them.
- (a) The tool prints the exact `git -C '<repo>' add … && git -C '<repo>' commit -m '…'` command for `roles.json` and the changed routes. It never runs git.
- The preflight hold on an uncommitted `roles.json` stays as the backstop (unchanged).
- Tests in `tools/tests/test_agents.py`, class `Respawn`:
  - `test_only_open_routes_with_the_old_terminal_change`
  - `test_no_old_handle_changes_nothing`
  - `test_followup_prints_the_exact_commit_command_and_does_not_commit`
  - `test_ensure_role_prints_the_followup_after_writing_roles_json` (every herdr and Orca call is a fake)
  - `test_dry_run_changes_nothing`
- Sample (fake routes):
  ```
  implementor: 1 open route file(s) now name t50 instead of t3x: /tmp/…/tickets/T-fix.route.json
  implementor: commit now (the preflight holds on an uncommitted roles.json): git -C '/Users/…/tree' add '.scratch/pilot-roadmap/harness/roles.json' '/tmp/…/tickets/T-fix.route.json' && git -C '/Users/…/tree' commit -m 'chore(scratch): roles.json implementor handle t50 after respawn'
  ```

## Fix 4. Holdout self-check: not done (QUESTION)

- What I searched:
  - The tracked tools, tickets, harness files, `ORCHESTRATION.md` (section 6 step 7) and the gate decisions.
  - The holdout gate runs `env -u VIRTUAL_ENV P/tools/dbtest_lock.sh uv run --locked python -m pytest -q …`. The legacy `dbtest_lock.sh` mode writes no log file and no summary file. The only result is pytest's text line on the coordinator's terminal (for example `3 failed, 40 passed, 2 errors in 12.3s`).
  - No tracked file holds a JSON or JUnit summary of a holdout run.
- The gate notes (`GATE-ROUND1.md`) are inside `~/smi-h2-holdout-reserved/`. The Implementor must not read holdout material (ORCHESTRATION.md, roles table), and the read was refused. So I cannot say whether those notes have a fixed format.
- The stop condition of the work order applies. The options are in the result file.

## Fix 5. Post-reboot check (`tools/agents.py postreboot`)

- Changed: `tools/agents.py`. New `postreboot_checks(...)` with injectable command, terminal, roles and status readers, and the subcommand `postreboot`.
- Checks, one line each:
  - `docker info`
  - the health of `social-marketing-intelligence-postgres-1`
  - `git worktree list --porcelain`: no `prunable` entry
  - each `roles.json` terminal is `live` with its `where` label
  - `manage_role_worktrees.py status` is `ready` for implementor, review and validator. It uses the existing `route.status`, which preflight already uses.
- Exit 1 on any failure. It starts, stops, prunes and respawns nothing. A status read that raises is a failed line, not a crash.
- Tests in `tools/tests/test_agents.py`, class `PostReboot`:
  - `test_all_healthy` (also asserts that only read commands run)
  - `test_each_failure_is_reported`
  - `test_command_exit_code_and_lines`
  - `test_help_keeps_every_old_subcommand`
- Real run on this machine (read-only, `implementor/coordtools-fix-evidence/postreboot-real.txt`). The check found a real problem: two prunable holdout worktrees. The coordinator decides; I did not prune.
  ```
  PASS  docker                   server 28.5.2
  PASS  postgres                 social-marketing-intelligence-postgres-1 healthy
  FAIL  worktrees                prunable: ['/private/tmp/claude-501/s10-holdout-wt', '/private/tmp/claude-501/s11-holdout-wt'] (run git worktree prune)
  PASS  terminal:orchestrator    t1c smi / Orchestrator
  …
  PASS  managed:validator        ready gen=ee67531d
  POSTREBOOT FAIL (1)
  ```

## Fix 6. H4 preflight proposal (`tools/preflight.py`, `tools/dispatch.sh`)

- Changed:
  - `tools/dispatch.sh` now always passes `--ticket "$TICKET"` to preflight.
  - `tools/preflight.py` has the new option `--ticket` and the new function `accepted_rules_problems(ticket_text, pilot)`. For `--phase correction` it adds the check `accepted-rules`.
- The check (a HOLD with the reasons, and no bypass option):
  - A correction with no `--ticket`, or a ticket that names no `reviews/<round>/accepted.md`, holds.
  - Answerer decisions of the round: every `## <ROUND>-<ID>` block with a `RULE:` line, in two places:
    - each `answers/*decisions.md` file that `accepted.md` cites;
    - `answers/<round>[a-z]-ans-decisions.md` (for example `H5-r1c`; `H5-r10` does not count for `H5-r1`).
  - Format source: `answers/S11-r1-ans-decisions.md`, `H4-r1-ans-decisions.md` and `S10-r1-ans-decisions.md` (lines `## ID`, `DECISION:`, `RULE:`, `WHY:`).
  - Each RULE text must occur word for word in `accepted.md`. Only whitespace and `> ` quote marks are normalized, so a quote can wrap.
  - Each `**CORRECTION INSTRUCTION…**` block of a decided finding `C<n>` must mark every line with "superseded" or "consistent". The block belongs to the `C<n>` that its header names, otherwise to the `## C<n>` section it sits in. It ends at a blank line, a heading or a bold line, as in `reviews/S11-r1` and `reviews/H4-r1`.
- Applied to every real round (`implementor/coordtools-fix-evidence/accepted-rules-real-rounds.txt`):
  - H4-r1, H5-r1, S09-r1, S10-r2 and S11-r1 would hold. They paraphrase the RULE (S11-r1 C6, C12 and C14), or they mark the Validator's C8 lines only in a sentence above the block (H4-r1, the incident that started the proposal).
  - S10-r1 passes: it quotes both RULEs.
  - The H1 to H3 and S19 rounds use an older decisions format without `RULE:` lines, so the check has nothing to require there. This is a limit, not a pass on the merits.
- Tests in `tools/tests/test_preflight.py`:
  - `AcceptedRules`: `test_quoted_rules_and_marked_lines_pass`, `test_paraphrased_rule_holds`, `test_question_rule_must_also_be_quoted`, `test_unmarked_validator_line_of_a_decided_finding_holds`, `test_section_heading_gives_the_candidate_of_an_unnamed_instruction`, `test_ticket_without_accepted_path_holds`, `test_missing_accepted_file_and_missing_cited_decisions_hold`, `test_suffixed_same_round_file_counts_and_other_rounds_do_not`, `test_real_rounds`.
  - `MainCorrectionPhase` (main() with a fake subprocess layer): `test_correction_without_ticket_holds`, `test_correction_with_paraphrased_round_holds_with_the_reason`, `test_correction_with_compliant_round_passes_the_check`, `test_other_phases_do_not_run_the_check`, `test_help_lists_every_old_option_and_ticket`.
- Sample (real run, `--no-status`, the S11-r1 correction ticket; `implementor/coordtools-fix-evidence/preflight-correction-real.txt`):
  ```
  FAIL  accepted-rules               3 problem(s): S11-R1-C6: the RULE line of answers/S11-r1-ans-decisions.md is not quoted word for word; S11-R1-C14: …
  PREFLIGHT HOLD role=implementor phase=correction at 2026-12-02T17:32:31+09:00
  ```
  The `idle:implementor` and `clean-worktree` lines of that run also failed. That is correct: I was the busy target, and my tree had the uncommitted fixes.
- A gate fix ticket (`S11-gatefix1` and similar) names no `accepted.md`. If one were dispatched with `--phase correction`, it would now hold with "names no reviews/<round>/accepted.md". Dispatch gate fixes with `--phase implement`, or add the path.

## Preflight `--help` before and after

- Diffs: `implementor/coordtools-fix-evidence/preflight-help.diff` and `agents-help.diff`.
- Only lines are added. Every old option (`--role`, `--phase`, `--cost5h`, `--costweek`, `--login-hours`, `--no-status`) and every old subcommand (`status`, `tabs`, `titles`, `ensure`) is unchanged.
- Added lines:
  ```
  >                     [--ticket TICKET]
  >   7. Phase correction only: the ticket (--ticket; dispatch.sh passes it) names reviews/<round>/accepted.md. …
  >   --ticket TICKET       ticket file (repository-relative or absolute);
  ```

## Verification

- New tests: 41 run, 41 pass (`python3 -m unittest` in `tools/`):
  - `test_wait_role` 11 (about 45 s with a 1 s poll)
  - `test_preflight` 21
  - `test_agents` 9
- `-W error::ResourceWarning` also passes for the Python tests.
- Smoke checks:
  - `bash -n` on every `tools/*.sh` passes.
  - `python3 -m py_compile` on every `tools/*.py` and test passes.
  - `preflight.py --help` and `agents.py --help` run.
  - `agents.py postreboot` and one correction preflight ran for real (above).
  - `agents.py status` and `ensure --dry-run` were not run, because both call `orca`, which the work order forbids.
- `uv run --locked python tools/check.py --static`: exit 0 (ruff, mypy, import contracts, documentation links, ERD coverage, documentation freshness, client catalogs).
- No product recorder run, because no file under `src/`, `tests/` or the root `tools/` changed.

## Cases I could not test

- Live herdr status values while a real Claude or Codex turn ends, and the exact wording of a live Codex content notice and of a live Claude limit screen. The tests use the phrases from the backlog, not recorded screens of real incidents.
- `codex_status` typing `/status` into a real idle Codex tab. Sending keys was not allowed. Only the parser and the fallback were tested.
- A real respawn with `agents.py ensure`. It starts and stops roles, so the tests patch every herdr and Orca call.
- `postreboot` after a real reboot: Docker down, a dead terminal, or a missing layout. The fakes cover these failures; the real run covered the healthy case and one real prunable-worktree failure.
- The `dispatch.sh` path end to end. It would type into a live terminal. The new `--ticket` hand-off was tested through `preflight.main()` directly.
- Fix 4: not built (QUESTION).

## coordtools-fix2 (D1 fix 4, option a)

- Start: `git status` was clean. `git merge --ff-only coord/pilot-roadmap` went from `d7a2d8e` to `3e78476`.
- Tools commit: `d32e027`.
- Files:
  - New `.scratch/pilot-roadmap/tools/holdout_check.py` (standard library only).
  - New `.scratch/pilot-roadmap/tools/tests/test_holdout_check.py`.
  - The fix 4 heading above stays as a record of the QUESTION; this section replaces its outcome.
- Usage: `python3 .scratch/pilot-roadmap/tools/holdout_check.py JUNIT_XML [--ticket T]`. The help text names the saved path `~/smi-h2-holdout-reserved/<T>/gate-<round>.xml`.
- Behaviour:
  - The tool sums `tests`, `failures`, `errors` and `skipped` over every `testsuite` element. A root `testsuites` element is read through its suites, and a single root `testsuite` is read directly.
  - It prints one line for the ticket and the file, one line each for the four counts, the verdict, and one line for each error test case: the case name and the first line of its message. The message part has at most 200 characters, and any value of an environment variable is replaced by `<redacted>`.
  - Exit 0: at least one test and no error. Failures print "failures need a classification" and do not hold.
  - Exit 1 (HOLD): errors above 0, a missing or empty file, XML that cannot be parsed, or zero tests.
  - One judgement: an `error` element counts even when the `errors` attribute says 0. So a hand-edited or partial report cannot hide a setup error.
- Format source: real pytest 8 reports that I made in the scratchpad (one pass, one failure, one fixture setup error, one skip; and one collection error). In a collection error, pytest stops the run and records only that error (`tests="1"`, `classname=""`, `message="collection failure"`). The test fixtures copy that shape.
- Tests (`tools/tests/test_holdout_check.py`, 13):
  - `test_all_pass`
  - `test_failures_only_exit_0_and_need_a_classification`
  - `test_setup_error_in_a_fixture_holds`
  - `test_collection_error_holds`
  - `test_missing_file_holds`
  - `test_empty_file_holds`
  - `test_malformed_xml_holds`
  - `test_zero_tests_holds`
  - `test_root_testsuites_with_two_suites_only_the_second_has_errors`
  - `test_single_root_testsuite_is_read`
  - `test_error_element_counts_even_when_the_attribute_says_zero`
  - `test_message_is_one_line_at_most_200_characters_and_hides_environment_values`
  - `test_cli_exit_codes_and_help_names_the_saved_path`
- Samples (from the real pytest reports, `implementor/coordtools-fix-evidence/holdout-check-samples.txt`):
  ```
  holdout check: ticket DEMO, file <scratch>/junit/real-fail.xml
  tests    3
  failures 1
  errors   0
  skipped  1
  PASS: no setup, fixture or collection error; 1 failures need a classification.
  exit=0

  holdout check: ticket DEMO, file <scratch>/junit/real-a.xml
  tests    4
  failures 1
  errors   1
  skipped  1
  HOLD: 1 setup, fixture or collection error(s). Fix the holdout tests before the gate.
    error test_a.test_setup: failed on setup with "RuntimeError: fixture setup broke"
  exit=1

  holdout check: ticket DEMO, file <scratch>/junit/missing.xml
  HOLD: <scratch>/junit/missing.xml is missing. Run the holdout with --junitxml=<scratch>/junit/missing.xml.
  exit=1
  ```
  The collection-error sample (exit 1, `error test_b: collection failure`) is in the same evidence file.
- Verification:
  - `python3 -m unittest discover -s .scratch/pilot-roadmap/tools/tests`: 54 tests (41 earlier and 13 new), all pass. They also pass with `-W error::ResourceWarning`.
  - `uv run --locked python tools/check.py --static`: exit 0.
  - No product recorder run, because no file under `src/`, `tests/` or the root `tools/` changed.
- Not changed: `ORCHESTRATION.md`. The coordinator adds `--junitxml=<path>` and the check call to step 7.
- Lessons applied:
  - IMPLEM-007: the tool ran on real pytest reports.
  - IMPLEM-022: the fixtures copy the real report shape; the expected values are literals.
