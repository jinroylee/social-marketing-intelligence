# S14 round 1 implementation report

Ticket: S14-implement (harness v2.1 steps 6–7, full lane). Base `7cc96c9efbeb1ce9b158e8fead289be231c24490`. Contract `.scratch/pilot-roadmap/contracts/S14-contract.md` (AC1–AC15, rows E01–E73). Constraints `.scratch/pilot-roadmap/reviews/S14-constraints.md`. Owner approvals of existing-test edits: S14-Q5b and S14-Q5c (2026-12-13, record `answers/OWNER-2026-12-09-s12-signoff.md` in the control checkout).

Goal: the A1 scope review reads and commands with a separate human approval and a separate submission, the in-process agent tools, the A1 client screen, the retirement of the legacy proposal and journey forms, and the docs.

## Commits (test first)

| Commit | Kind | Content |
| --- | --- | --- |
| `dfe1df4` | test (failing) | A1 reads and commands, separate approve and submit: `tests/test_research_reads.py`, `tests/test_research_commands.py` |
| `15c8fb8` | code | `smi_tasks/proposals.py` (`proposal_page`, `proposal_view`), `smi_tasks/store.py`, `smi_tasks/assistant/__init__.py` (`approve` only approves, new `submit`, `find_journey`, saved synthetic choice), `smi_review/research_reads.py`, `smi_review/app.py` (route registration) |
| `09a41c7` | test (failing) | Agent tools AC10–AC13: `tests/test_agent_tools.py` |
| `3ec5412` | code | `src/smi_review/tools/__init__.py`, `tools/AGENTS.md` + `CLAUDE.md` symlink, `tests/test_research_reply_budget.py`, `tests/test_research_features.py` |
| `d24b9d1` | test | Parity of each retired proposal and journey page with the A1 reads: `tests/test_research_parity.py` (run against the legacy HTML before the retirement) |
| `52eef33` | test (failing) | Shell addresses, retired form routes, approved route moves: `tests/a1_support.py`, `tests/test_research_retirement.py`, parity reduced to the A1 side, route-literal test, and the approved existing-test edits |
| `f13f6bb` | code + docs | Client screen `research.mjs`, `catalogs.mjs` (`RESEARCH_DISPLAY`, `research.*` EN/KO), `entry.mjs`, `workspace.mjs` (`scope_review`), `tests/client/research.test.mjs`; `app.py` shell and retirement; `views.py` (`research_mount`, `research_shell`); `proposal_views.py`, `enrichment_views.py` (retired views removed); `http.py` (`research.mjs` bundled); `research_reads.py` route literals; `find_journey` table-absent rule; AC15 docs and AGENTS files; `tests/test_research_docs.py` |

| `e0aea81` | test | E48 test in `tests/test_research_retirement.py` (TR2 `proposal_approval`, the queued completion read, the T1 proposal link opens the shell); the E23–E34 refusal test names E50; `tests/test_research_reply_budget.py` uses `database=None, derandomize=True` (no `.hypothesis` directory) |

| `ac3be4b` | test | S14-Q6 approved edits: `tests/test_task_callers.py:569` and `tests/test_task_reads_http.py:485-487`; contract Risk flags list both |
| `238cc9c` and this commit | scratch | This report and the neutral summary |

`tests/client/research.test.mjs` and `tests/test_research_docs.py` are in the code commit with the code that they check. The client test came from the same work unit as the client module; the docs test checks the docs of the same commit.

## Files

44 files under `src`, `tests` and `docs` changed against the base (5,322 insertions, 428 deletions).

- New product code: `src/smi_review/research_reads.py`, `src/smi_review/tools/__init__.py`, `src/smi_review/static/client/research.mjs`.
- New tests: `tests/test_research_reads.py`, `tests/test_research_commands.py`, `tests/test_research_features.py`, `tests/test_research_parity.py`, `tests/test_research_reply_budget.py`, `tests/test_research_retirement.py`, `tests/test_research_docs.py`, `tests/test_agent_tools.py`, `tests/a1_support.py`, `tests/client/research.test.mjs`.
- Changed product code: `src/smi_tasks/proposals.py`, `src/smi_tasks/store.py`, `src/smi_tasks/assistant/__init__.py`, `src/smi_review/app.py`, `src/smi_review/views.py`, `src/smi_review/http.py`, `src/smi_review/proposal_views.py`, `src/smi_review/enrichment_views.py`, `src/smi_review/static/client/catalogs.mjs`, `entry.mjs`, `workspace.mjs`.
- Docs: `docs/local-review.md` (new section "Research proposals and the A1 screen" with A1 reads, commands, reasons, spending basis and uncertainty, screen, retired routes and "Internal agent tools"), `docs/tasks.md`, `docs/architecture.md`, `docs/client-review-checklist.md`.
- Instruction files (protected): `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_review/tools/AGENTS.md` + `CLAUDE.md` (new pair), `src/smi_tasks/AGENTS.md`, `src/smi_tasks/assistant/AGENTS.md`.

No change to `tools/check.py`, `conftest.py`, `pyproject.toml`, CI, `codes.py` or `registry.mjs`. No baseline widened.

## Per-AC evidence

| AC | Evidence (tests) |
| --- | --- |
| AC1 | `test_research_commands.py::test_ac1_owner_approve_records_only_the_approval_and_submit_admits_exactly_one_task`; `test_agent_tools.py::test_ac11_ac12_e63_e49_submit_needs_a_human_approval_and_one_approval_admits_one_task`; approved edits in `test_assistant_enrichment.py` and `test_tasks.py` |
| AC2 | `test_research_reads.py::test_ac2_e16_e71_e73_scope_review_shows_the_exact_scope_of_each_route`, `test_e28_e30_e72_e42_…`, `test_e15_…`, `test_e18_…`, `test_e11_e33_e19_…`; parity `test_parity_proposal_index_facts_are_in_ar1`, `test_parity_proposal_detail_facts_are_in_ar2` |
| AC3 | `test_e10_e12_…`, `test_e44_e60_…`, `test_e29_…`, `test_e52_e20_…`, `test_e73_…` (two tests); parity `test_parity_enrichment_form_facts_are_in_ar3`, `test_parity_journey_detail_facts_are_in_ar4` |
| AC4 | `test_ac4_e54_e62_governed_evidence_composes_owner_time_and_withholds_after_withdrawal`, `test_e21_…`; Node `research.test.mjs` E62 and `scope_review` inspector tests |
| AC5 | `test_ac5_journey_commands_return_receipts_and_exact_retries_are_duplicates`, `test_e07_e13_e32_…`, `test_e06_e07_e08_e09_…`, `test_e23_e24_e25_e34_ac5_…`, `test_e27_…`, `test_e42_…`; `test_research_reply_budget.py` (registration through `decisions.reply`, capped lists, Hypothesis budget property) |
| AC6 | `test_ac6_e57_approved_but_unsubmitted_recovers_after_restart_and_manifest_changes`, `test_e51_task_insert_fault_keeps_the_approval_and_writes_no_task` |
| AC7 | `test_ac7_e58_revisions_clear_approval_and_wrong_actors_or_targets_write_nothing` |
| AC8 | `test_ac8_e59_conversation_and_source_text_confer_no_authority` |
| AC9 | `test_e44_e60_gap_null_answers_list_no_gap_and_refuse_a_journey`, `test_e60_task_outside_scheduled_keywords_keeps_the_original_answer_pinned`, `test_e64_e65_e70_…` (saved synthetic choice) |
| AC10 | `test_agent_tools.py::test_ac10_descriptors_list_exactly_the_tools_with_closed_schemas`, `test_e66_…`, `test_e31_e61_…`, `test_e23_e24_e26_e34_ac10_…` |
| AC11 | `test_ac11_e69_…`, `test_e14_e67_…`, `test_e68_…`, `test_e69_e61_…` |
| AC12 | `test_e01_to_e05_ac12_…`, `test_e61_campaign_regenerate_is_human_only_even_with_a_completed_offer`, `test_e64_g4_…` |
| AC13 | `test_ac13_owner_codes_map_by_the_first_rule_that_applies`, `test_e43_…`, `test_e51_tool_faults_…`, `test_e22_…` |
| AC14 | `test_research_retirement.py` (2 tests: shell at the four addresses with unknown and malformed IDs and the synthetic attribute, `/static/client/research.mjs` 200; the three retired POSTs 404 with no row, `POST /proposals` redirect); `tests/client/research.test.mjs` (17 tests: E41, E45, E46, E62, commands, retry, not found, locale); approved moves in `test_task_retirement.py`, `test_keyword_discovery.py`, `test_live_discovery.py`, `test_supplementation.py`, `test_source_capability_docs.py` |
| AC15 | `test_research_docs.py` (E36: tool list, human-only names, tool errors, spending basis, uncertainty, allowed actions and the four reason groups equal the code constants); E37 grep run (below); E39 numbers checked; `tools/check_docs.py` passes |

E17 rows: `test_research_features.py` (5 tests). E48: `test_research_retirement.py::test_e48_task_reads_keep_the_proposal_approval_and_the_t1_proposal_link_opens_the_a1_shell`. E50: `test_research_commands.py::test_e23_e24_e25_e34_e50_ac5_parsers_refuse_bodies_before_any_owner_call` (byte-identical `snapshot` of every table) and the `Untouchable` owner stubs of the tool refusals. Every row E01–E73 except the docs and process rows (E35, E37–E40) is named by at least one test; E35–E39 are AC15 docs checks (above) and E40 is the approval process rule.

E37 grep (`approve.*and.*submit|one action approves|/assistant-enrichments/.*/approve|/proposals/.*/approve|no agent tool|agent tool.*(future|absent)` over `docs/`, `src/**/AGENTS.md`, `implementation-roadmap/traceability.md`): every hit is new S14 text or a correct statement. `implementation-roadmap/traceability.md` lines 24 and 26 (FR-B07, FR-B09) stay as the planning snapshot: they say that a marketer reviews and approves an exact revision, which stays true.

## Existing-test edits (approved, S14-Q5b, S14-Q5c and S14-Q6)

Exact lines that the guard reports against the base (T = TEST_CHANGE, A = ASSERTION_CHANGE, P = PARAMETER_CHANGE):

- `tests/test_assistant_enrichment.py`: 29(T) 45(A) 57(T) 69(A) 73(A) 79(A) 80(A) 83(A) 87(A) 88(A) 90(A) 93(T) 96(A) 97(A) 103(A) 109(T) 138(T) 155(A) 157(A) 161(T) 182(A) 183(A) 187(T) 212(A) 217(T) 243(A) 244(A) 247(A) 289(T) 301(A) 303(A) 304(A) 306(A)
- `tests/test_tasks.py`: 510(T) 529(A) 530(A) 534(A) 537(A) 538(A) 539(A) 539(T) 540(A) 544(A) 548(A) 549(A) 626(A) 637(T) 649(A) 651(A) 652(A) 656(A) 658(A) 660(A) 661(A) 662(A) 665(A) 670(A) 672(A) 674(A) 675(A) 681(A) 683(A) 685(A) 686(A) 753(T) 769(A) 772(A) 773(A)
- `tests/test_decisions_commands.py`: 399(T) 406(A) 407(A)
- `tests/test_keyword_discovery.py`: 82(T) 102(A) 103(A) 104(A) 107(A) 111(A) 113(T)
- `tests/test_live_discovery.py`: 221(T) 241(A) 242(A)
- `tests/test_source_capabilities.py`: 210(P) 212(T)
- `tests/test_source_capability_docs.py`: 175(T)
- `tests/test_supplementation.py`: 109(T) 129(A) 133(A) 134(T)
- `tests/test_task_retirement.py`: 60(T) 84(A)
- S14-Q6: `tests/test_task_callers.py`: 562(T) (the edit is line 569: the grep pathspec adds `':(exclude)src/smi_review/tools/__init__.py'`); `tests/test_task_reads_http.py`: 475(T) 485(A) 486(A) (count 4 to 5; `'smi_review/research_reads.py'` added to the path set)

S14-Q6 is the implementation question of this ticket, recorded as S14-Q6 in `answers/OWNER-2026-12-09-s12-signoff.md` (not the plan-gate S14-Q6 tool result budget). The coordinator approved it on 2026-12-13 under the owner's delegation, with one change: the grep excludes only the file `src/smi_review/tools/__init__.py`, not the directory. Each S14-Q5b/Q5c edit moves the same owner outcome from a retired form route to AC2/AC3/AR2/AR4 or to the catalog text. No check got weaker. No other existing test, helper or fixture changed.

## Protected paths

PROTECTED_CHANGE: `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_review/tools/AGENTS.md`, `src/smi_review/tools/CLAUDE.md` (new symlink), `src/smi_tasks/AGENTS.md`, `src/smi_tasks/assistant/AGENTS.md`. CLAUDE.md of each changed directory is the existing relative symlink to its AGENTS.md.

## Checks

- **Recorder (final code head).** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/ac3be4b679f9-1797205952539698000-e99e712d95fb4728ab31ee3178d7e76f.json` at `ac3be4b`, label `S14-r1`: exit 1 (CHECK_FAILED by the guard), `valid` true, `source_unchanged` true. Diagnostics: 7 PROTECTED_CHANGE; 24 TEST_CHANGE, 69 ASSERTION_CHANGE and 1 PARAMETER_CHANGE, all on the approved S14-Q5b, S14-Q5c and S14-Q6 lines. Stages `node` and `python`: `not_run`.
- **Recorder (second).** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/e0aea8159115-1797205685772824000-989314dfa1564f6ab834b3af13c9ce33.json` at `e0aea81`, label `S14-r1`: exit 1 (CHECK_FAILED by the guard), `valid` true, `source_unchanged` true. The same diagnostics as the first record. Stages `node` and `python`: `not_run`.
- **Recorder (first).** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/f13f6bb5870d-1797165592026582000-57d0e1c481154c49a29ff80ddb3179ed.json` at `f13f6bb`, label `S14-r1`: exit 1 (CHECK_FAILED by the guard), `valid` true, `source_unchanged` true. Diagnostics: 7 PROTECTED_CHANGE; 22 TEST_CHANGE, 67 ASSERTION_CHANGE and 1 PARAMETER_CHANGE, all on the approved lines above. Stages `node` and `python`: `not_run`.
- **Static stages by hand** (the guard stops `--static` before them): ruff passed; mypy on the 28 changed Python files passed; import contracts 11 kept, 0 broken; `tools/check_docs.py` passed (links, ERD, symlinks, freshness); client catalogs 1065 keys in EN/KO, 501 references.
- **Node stage** (`node --test tests/client/*.test.mjs`, as `check.py` runs it): 155 tests, 155 pass, 0 fail, 0 cancelled.
- **Full suite.** One serial managed run at `f13f6bb`, run ID `implementor-20261213214019-64505`: **6390 passed, 3 failed**. Pytest reports 6834.71 s; the wall time was 11 h 6 min (2026-12-13 21:40:20 to 2026-12-14 08:46:36), because the database VM was slow to accept connections under a host load of 5 to 8 (a process sample showed most time in `PQconnectPoll` and SCRAM). Exit 1. The failures:
  1. `tests/test_edge_cases_library.py::test_e31_import_creates_no_repository_directory`: a `.hypothesis` directory at the repository root. Cause: my new property test in `tests/test_research_reply_budget.py` used the default Hypothesis example database. Fixed in `e0aea81` (`database=None, derandomize=True`, as `tests/test_decisions_reply_budget.py`); the leftover directory is removed; the budget file then `test_edge_cases_library.py` under the lock: 19 passed and no directory.
  2. `tests/test_task_callers.py::test_e62_no_agent_task_tool_and_no_tool_registry_module` (S13): `git grep 'task\.status\|task\.events' -- src` now finds the S14 tool names in `src/smi_review/tools/__init__.py` (lines 38, 73, 74, 88, 89, 188). S14 AC10/AC11 require these tools; the S13 docstring says "S14 registers them over TR2 and TR3". Not changed: an existing-test edit needs owner approval (QUESTION).
  3. `tests/test_task_reads_http.py::test_r4_c1_every_governed_read_passes_the_owner_request_time` (S13): finds 5 `compose_governed` calls; the fifth is AR5 in `smi_review/research_reads.py`, and it passes `request_time` (the class rule holds). The test fixes the count at 4 and the path set at 4 files. Not changed: QUESTION.
- **Targeted runs after the full suite** (managed lock): `tests/test_research_reply_budget.py`, `tests/test_research_retirement.py`, `tests/test_research_commands.py`, `tests/test_edge_cases_library.py`: 29 passed and 1 failed (e31, the leftover directory was still present at that run); after its removal, `test_research_reply_budget.py` then `test_edge_cases_library.py`: 19 passed. After the S14-Q6 edits (`ac3be4b`), run `implementor-20261214085040-83233` under the lock: `tests/test_task_callers.py`, `tests/test_task_reads_http.py`, `tests/test_research_reply_budget.py`, `tests/test_edge_cases_library.py`: 95 passed, 0 failed, and no `.hypothesis` directory. So all three failures of the full suite now pass. The full suite was run one time; the coordinator decided that no second full run is needed for these test-only edits.

## S14-Q6 (decided)

Two S13 tests fixed facts that S14 changes on purpose. The question proposed these edits; the coordinator approved them with the one change above (the grep excludes only the file):

1. `tests/test_task_callers.py:569`, from
   `found = subprocess.run([shutil.which('git') or 'git', 'grep', '-n', r'task\.status\|task\.events', '--', 'src'], capture_output=True, text=True, cwd=root)`
   to (as applied)
   `found = subprocess.run([shutil.which('git') or 'git', 'grep', '-n', r'task\.status\|task\.events', '--', 'src', ':(exclude)src/smi_review/tools/__init__.py'], capture_output=True, text=True, cwd=root)`
   (lines 570 and 571 stay, so a task tool name in any other file of `src`, and a `tool_registry` or `tools.py` module, still fail).
2. `tests/test_task_reads_http.py:485-487`, from
   `assert len(calls) == 4, calls` and the set `{'smi_review/decisions/governed.py', 'smi_review/graph_routes.py', 'smi_review/workspace.py', 'smi_review/task_reads.py'}`
   to
   `assert len(calls) == 5, calls` and the same set plus `'smi_review/research_reads.py'`. Line 488 (every call passes `request_time`) stays.

## Known limits

- The agent tools are not composed in `ReviewApp` and have no HTTP or MCP transport (S14-Q1, out of scope). Trusted host code builds `AgentTools` and `ToolContext`.
- New owner code `invalid_enrichment_journey_limit` (AR3 `limit` outside 1–100) from `AssistantEnrichment.context`.
- `AssistantEnrichment.find_journey` returns None when `assistant_enrichment_requests` does not exist (a database with only the task owner migrated). Without this, AR2 of a supplied proposal gave 503 on such a database.
- `research_reads.py` holds the route codes `offline-keyword-json` and `brightdata-tiktok-keyword` as literals, so that the capability consumer imports no adapter module (S08 AC12). `test_research_reply_budget.py::test_a1_route_codes_equal_the_installed_adapter_routes` keeps them equal to the adapter constants.
- `check.py --static` exits 1 at the guard for the approved lines and the protected paths only; the later static stages were run one by one.
- The human browser checklist (S14 section of `docs/client-review-checklist.md`) is not executed (S25/S35).
