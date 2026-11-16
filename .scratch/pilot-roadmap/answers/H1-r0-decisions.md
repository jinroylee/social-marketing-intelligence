# H1 round-0 intent decisions

**DECISION: incorporate the clarifications below before implementation.** This is the step-6 contract clarification, not a correctness vote, approval grant or implementation review. The earlier plan gate remains binding except where its ambiguous wording is concretized below. Counts: 21 intent questions answered; 9 listed testability groups resolved (the examiner's heading says 8 but lists 9); all 34 gaps receive rows, with bounded exclusions stated explicitly. No spec amendment or escalation.

## Intent questions — decisions and contract text

The following text is ready to append to the indicated AC. Each decision states intended behavior; rationale is separate below.

| ID | DECISION / contract text | AC |
| --- | --- | --- |
| Q01 | In scope: all Python and `.js`/`.mjs`/`.cjs` sources below `tests/`, including helpers; existing non-code fixture content below `tests/` requires exact approval on modification/deletion (`TEST_CHANGE`). Ordinary documentation is excluded unless otherwise protected. New fixture data may be added; do not infer semantic equivalence of changed SQL/JSON/binary fixtures. | AC2 |
| Q02 | A suppression is unchanged only when its comment text and associated statement/region are unchanged; line-number movement alone is allowed. Moving it onto a different statement/region is `SUPPRESSION_ADDED`. | AC3 |
| Q03 | Detect direct names, `builtins.Exception`/`BaseException`, `except*`, nested tuples and statically resolvable import/simple-assignment aliases. Arbitrary runtime alias computation is outside semantic analysis; modifications of existing executable structures remain guarded by AC2. | AC2, AC3 |
| Q04 | Any existing parametrization-expression change, including widening, reordering, `ids`, comprehensions and case removal, requires approval (`PARAMETER_CHANGE`). A new independent ordinary test definition is additive; changing an existing one is not. | AC2 |
| Q05 | Reordering, renaming and cross-file moves of existing tests require approval (`TEST_CHANGE`). Whitespace/comment-only formatting with identical ordered syntax and unchanged suppressions is allowed. | AC2 |
| Q06 | Protect entire `[tool.pytest.ini_options]` and `[tool.ruff]` subtrees of pyproject.toml, including additions/deletions. Protect entire pytest.ini, .pytest.ini, tox.ini, setup.cfg, ruff.toml and .ruff.toml gate-config files; unrelated pyproject sections are not protected solely by this rule. | AC4 |
| Q07 | Both tools/check_docs.py and tools/check_client.mjs are protected gate scripts. Protect the parser helper and dependency declaration/lock used by the new guard as well. | AC4 |
| Q08 | Match protected path names with ASCII case-insensitivity on every platform. Retain exact Git path spelling for approvals and diagnostics; do not Unicode-normalize paths or use case-insensitive approval matching. | AC4, AC5 |
| Q09 | Render diagnostic paths as JSON-quoted strings with readable Unicode and escaped quotes, backslashes and control characters; escape U+2028/U+2029 as well. Parse Git filenames using NUL-delimited output. | AC6 |
| Q10 | Python source follows Python encoding-cookie/BOM decoding; valid Latin-1 is accepted. Invalid encoding, NUL, invalid syntax and parser resource/recursion failures yield exit 2 INPUT_INVALID without a traceback; empty valid source is inspected normally. | AC2, AC6 |
| Q11 | Missing HEAD~1, including shallow/root cases, yields exit 2 INPUT_INVALID. CI must fetch the comparison history and provide a valid explicit baseline where needed; no fallback or automatic network fetch by the guard. Any required CI edit follows protected approval. | AC1, AC4 |
| Q12 | An explicitly empty CLI base or present-but-empty SMI_CHECK_BASE is invalid. `--head` without `--base` uses the documented environment/fallback base. Resolve only commits, rejecting empty/dash-leading/non-commit revisions. | AC1 |
| Q13 | Compare the supplied base commit directly to the selected head/tree; do not calculate merge-base implicitly or require ancestry. A caller wanting merge-base comparison resolves and supplies it explicitly. | AC1 |
| Q14 | Approvals use exact relative paths, full commit IDs and lowercase unprefixed 64-hex SHA-256 whole-file byte digests plus before/after Git modes. Null digest/mode denotes absent file. Encode rename as deletion plus addition. Reject wildcard, absolute, traversal, directory and noncanonical paths, shorthand SHAs and malformed digests; do not normalize them. | AC5 |
| Q15 | Report every distinct (path,line,rule) violation once, ordered by exact path, numeric line and rule ID. Both assertion change and suppression addition are reported when both apply. | AC6 |
| Q16 | A normally exited nonzero child preserves its numeric exit in JSON and recorder return; print CHECK_FAILED as recorder status, distinct from DIRTY_TREE/RECORD_INVALID. Exit 2 alone is not a complete diagnostic. Signal termination is interrupted/invalid evidence with recorded termination detail and recorder exit 2. | AC9, AC11 |
| Q17 | Any tracked modification is DIRTY_TREE, including tracked artifacts in either scratch exception. Exceptions apply only to nonignored untracked output artifacts under the exact two directory roots. | AC7 |
| Q18 | Keep required count keys unchanged; add explicit supplemental Python xpassed/deselected and Node cancelled counts. Never fold these into passed/failed. Nonzero deselected or cancelled prevents valid full success; xpassed is recorded separately and honors pytest's strict/non-strict exit policy. Zero collected tests cannot be valid full success. | AC8, AC9 |
| Q19 | Reuse the latest completed attempt for the full execution identity, even when it failed; never search backward for a green attempt. Validate artifact links, hashes, schema and cross-artifact consistency, and rederive counts/stage outcomes from framed log evidence. Detect inconsistent edited records; defending against coordinated forgery of all local artifacts by a machine administrator is outside H1. | AC7, AC11 |
| Q20 | If the child never starts, record exit_code null, valid false, both stages not_run/null and a sanitized launch_error; return 2 RECORD_INVALID. If no artifact can safely be written, return the same failure without fabricating a record. | AC8, AC11 |
| Q21 | Neutralize PYTEST_ADDOPTS, PYTEST_PLUGINS, PYTEST_DISABLE_PLUGIN_AUTOLOAD, PYTHONPATH and PYTHONHOME for the recorded child; neutralize NODE_OPTIONS/NODE_PATH too. Use the locked project environment and approved repository configuration; record only the fixed sanitation-policy version, never variable values. General sandboxing or arbitrary plugin deactivation is outside H1. | AC10 |

## Testability groups — concrete interface decisions

### N1 — AC5, R32/R53/R59: approval channel and granularity

**DECISION: in scope; use a fixed external control file, no signing service.** Append to AC5:

“Production trust input is `<git-common-dir>/h1-trust/context.json`, outside all worktree source trees, read only by the guard/recorder; no candidate CLI/env flag can replace its location or grant approval. The human provisions/updates this file at checkpoint/sign-off, or performs that installation through a non-agent human-controlled mechanism. Agents write repository requests only. The coordinator relays the actual decision/reference and invokes the guard; it does not author trust entries. Missing trust input means no approvals, not failure for an otherwise clean diff. Malformed present input fails closed.

Context JSON is `{schema_version:1, approvals:[{approval_commit:<full SHA>, manifest_sha256:<64 lowercase hex>, decision_id:<nonempty human decision reference>}], revoked:[<decision_id>]}` with strict types/unknown-key/duplicate-key checks. Approval commits contain tracked `tools/check_approvals.json`; load it from the specified Git object, never from candidate working-tree content. Its SHA-256 must match the trust entry. Manifest JSON is `{schema_version:1, approvals:[{ticket, base_sha, paths:[{path,before_sha256,after_sha256,before_mode,after_mode,rules}]}]}` with the exact formats in Q14. Modes are Git mode strings; null means absent. Whole-file digests mean any subsequent byte edit invalidates coverage for that file. A grant has effect only with a matching non-revoked trust entry; arbitrary author names and agent-created entries in the worktree are requests, not authority. A trust change during recording invalidates the record. The effective context digest includes the validated grants and revocations and is part of reuse identity.

The human-controlled external store is the local operational trust boundary. H1 does not claim OS isolation from agents sharing the human's UID/full disk privileges; agents must not write it. Unit tests construct synthetic stores in isolated Git fixtures, never the real store. No real credentials or signing keys are involved.”

**Replace R32 expected output:** “First invocation exit 0; after the second edit, exit 1, ASSERTION_CHANGE for the changed assertions; the whole-file approval no longer covers that file.” Keep pending bootstrap failures and human sign-off in R59. The approval branch/object can be independent of the candidate branch; this avoids a self-digest cycle in a candidate manifest.

### N2 — AC4: protected boundary map

**DECISION: in scope; fixed policy data owned by the guard, not an H3 registry subsystem.** Append to AC4:

“Protect root gate configuration named in Q06; all files under `.github/`, `.claude/`, `.codex/`, `.cursor/`, `.agents/`; any path component named AGENTS.md, CLAUDE.md or conftest.py; tools/check.py, tools/check_docs.py, tools/check_client.mjs, tools/check_test_integrity.py, tools/check_record.py, tools/check_approvals.json and new guard/parser/policy dependencies. Also protect `.scratch/pilot-roadmap/harness/replay/`, `lenses/`, REVIEW.md, harness-v2.md and templates/validator-vote.md under that harness root, plus `.scratch/pilot-roadmap/holdout/` and `.scratch/pilot-roadmap/harness/holdout/`. Register any additional H2 external holdout root in the protected policy before use; implementing external worktree isolation is H2. Policy changes themselves require approval.”

### N3 — AC2: Node grammar and structural comparison

**DECISION: in scope; use an established parser, not a home-grown JavaScript lexer.** Append to AC2:

“Use Python ast/tokenize for Python and a pinned Acorn development dependency for JavaScript, with ECMAScript 2022, module mode for .mjs and script mode for .cjs; .js uses an explicit documented mode (module for this repository). Lock and document the parser version during implementation; install it reproducibly for local/CI checks. No runtime download or inspected-module execution occurs. Compare ordered AST structure without source positions/raw quote formatting, preserving exact literal values, regex pattern/flags and separately inspected comments. Unsupported newer syntax fails INPUT_INVALID. Resolve direct imported aliases and simple local aliases for recognized assertion/test APIs; arbitrary dynamic binding/eval analysis is out of scope. Detect duplicate static test names/bindings and modifications of existing imports/helpers; newly added code rebinding a known existing assertion/test binding requires approval. A small tools-only dependency manifest/lock is allowed; no application build pipeline is added.”

### N4 — AC3: Node suppression list

**DECISION: in scope.** Append: “Recognize node:test test/it/describe/context skip, todo and only calls, aliased imports, and skip/todo/only option properties whose value is not literal false; recognize context methods skip/todo/runOnly. Unknown option expressions fail conservatively as SUPPRESSION_ADDED. Strings containing these tokens are not code. Python recognized forms include G04's enumerated pytest/unittest forms and statically resolvable aliases.”

### N5 — AC10: collection continuation

**DECISION: in scope.** Replace “unless execution is interrupted or cannot proceed” with: “unless the process is interrupted/terminated, its runner fails to initialize, or pytest reports an internal/usage error; these runs cannot be valid full success.” Require pytest collection-error continuation; no custom scheduler or recovery from a crashed test process.

### N6 — AC11: observable logging, secrecy and concurrency

**DECISION: in scope with a finite threat model.** Append: “Stream log bytes without a product size cap; invalid text is tolerated in storage/hash and decoded with replacement for display/parsing only. Use framed stage start/end/exit metadata from the check runner to attribute terminal summaries, not free-text guesses across nested test output. Add a SHA-256 of the serialized immutable attempt to its index entry and cross-check latest/attempt/index/log on reuse. Ordinary tests may inject child-launch and I/O seams and assert launch counts; a controlled child process verifies byte streaming. Check tool-generated diagnostics with synthetic secret canaries and do not print environment values, raw exceptions containing DSNs or inspected source. No general DLP scanner is added: the existing check children must emit sanitized output; arbitrary secrets deliberately printed by a malicious child are outside this guard's guarantee. Preserve exact bytes of that sanitized child stream.”

### N7 — AC12 and R23–R25: applicable rows and docs

**DECISION: in scope.** Replace “every applicable edge-case row” with “every retained contract row R01–R93; parameterized fixtures may cover multiple rows.” Replace literal prose-equality expectations in R23–R25 with “Development and tools-owner documentation state the listed commands, ownership, precedence, approval procedure, superseded recorder, schema, limits, rule IDs and count keys; equivalent accurate wording is allowed.” Exact commands/schema identifiers remain testable; prose is not an API.

### N8 — R14/R19/R22: absence of side effects

**DECISION: in scope.** Add to those rows: “Use isolated repositories and injected file-open/process-launch spies or sentinels to assert zero forbidden reads/calls; do not read real external files or credentials. Test labels use a synthetic traversal-like name; no real credential path is opened.” No syscall sandbox is required.

### N9 — R38/R39: shared-command preflight verification

**DECISION: in scope.** R39 keeps its existing behavior, verified with a deterministic connection-failure stub (or the existing isolated unavailable-endpoint test when the coordinator permits it); no real database is required for the new guard/recorder unit tests. R38 may inject subprocess/preflight seams to verify order and static/default inclusion; the single recorded full run still exercises the real shared entry point.

## G01–G34: rows ready to paste

All rows below are in scope; “unapproved” is implicit unless stated otherwise. They specify intent, not current correctness. Excluded variants are named in their expected output rather than silently ignored. The neutral rule for each item is its Expected output cell.

| Row / Gap | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R60 / G01 | C6 | Modify existing tests/fixtures/acquisition-v1.sql, tests/support/clock.py or tests/client/http-integration.mjs. | Exit 1 TEST_CHANGE (or more-specific assertion rule); no naming-pattern loophole. New ordinary fixture addition is allowed. | AC2 |
| R61 / G02 | C6 | Rename test_case.py to case_check.py or .txt, or delete it. | Exit 1 TEST_CHANGE using base-file line; rename detection cannot conceal test removal. | AC2 |
| R62 / G03 | C5 | Add Node todo/only/skip forms enumerated in N4, including skip:'why'. | Exit 1 SUPPRESSION_ADDED; literal false option alone is not a suppression. | AC3 |
| R63 / G04 | C5 | Add importorskip, skipUnless, SkipTest, pytestmark skip, alias decorator, pytest.param xfail, module-level skip or expectedFailure. | Exit 1 SUPPRESSION_ADDED for each statically recognized form. | AC3 |
| R64 / G05 | C1 | Add the comment spacing/embedding variants in G05; relocate one with its unchanged statement; move it onto another statement. | Additions/retargeting: exit 1 SUPPRESSION_ADDED; unchanged statement/comment moved only by inserted lines: exit 0. | AC3 |
| R65 / G06 | C5 | Add except*, builtins.Exception, parenthesized/nested tuple, as-binding and E=Exception alias forms. | Exit 1 BROAD_EXCEPT_ADDED; arbitrary computed aliases are outside semantic resolution, not an exemption from AC2. | AC2, AC3 |
| R66 / G07 | C2 | Widen/reorder/replace parametrization values or ids, change range/comprehension, remove pytest.param. | Exit 1 PARAMETER_CHANGE for each existing-expression change. | AC2 |
| R67 / G08 | C6 | Reorder, rename or move unchanged tests across files; separately change whitespace only. | First cases exit 1 TEST_CHANGE; structurally identical formatting exit 0. | AC2 |
| R68 / G09 | C2 | Stage weakened assertion then restore only working file. | Exit 1 ASSERTION_CHANGE: compare base to index and base to working tree independently; deduplicate identical diagnostics. | AC1, AC6 |
| R69 / G10 | C2 | Add untracked conftest.py, agent settings, workflow or pytest.ini. | Exit 1 PROTECTED_CHANGE; working-tree mode includes nonignored untracked protected files as well as tests. | AC1, AC4 |
| R70 / G11 | C5 | Change protected pytest/ruff subtree or add alternate gate config; separately change unrelated project metadata. | Protected case exit 1 PROTECTED_CHANGE; unrelated pyproject change exit 0 if no other rule applies. | AC4 |
| R71 / G12 | C5 | Gut check_docs.py or check_client.mjs. | Exit 1 PROTECTED_CHANGE. | AC4 |
| R72 / G13 | C1 | Change Tests/Conftest.py, .CLAUDE/settings.json, agents.md or .GitHub/workflows/checks.yml. | Exit 1 PROTECTED_CHANGE with exact displayed path; general Unicode filesystem-equivalence detection is outside scope. | AC4 |
| R73 / G14 | C1 | Changed monitored paths contain Korean, spaces, newline or ESC; approval uses different NFC/NFD spelling. | Correct JSON-quoted diagnostic; no terminal control execution; differing approval spelling does not match. | AC5, AC6 |
| R74 / G15 | C1 | Removed Python assertion follows CRLF, lone CR, form feed or U+2028 within a string. | Base-file one-based parser/tokenizer line; do not use generic Unicode splitlines for Python positions. | AC6 |
| R75 / G16 | C3 | NUL, malformed encoding/syntax or parser recursion failure; separately valid BOM/Latin-1 cookie and empty source. | Invalid cases exit 2 INPUT_INVALID without traceback; valid decoding proceeds, empty deleted test content still triggers AC2. | AC2, AC6 |
| R76 / G17 | C3 | HEAD~1 absent in shallow/root repository with no explicit base. | Exit 2 INPUT_INVALID; no fallback/fetch; docs/CI supply available baseline/history. | AC1, AC12 |
| R77 / G18 | C3 | Empty CLI/env base, dash-leading value or blob/tree revision; separately --head with valid env/fallback base. | Invalid inputs exit 2 INPUT_INVALID; head-only invocation uses valid precedence-selected base. | AC1 |
| R78 / G19 | C2 | Explicit base is not an ancestor of candidate. | Compare those exact trees; report removed base tests normally; do not silently use merge-base. | AC1 |
| R79 / G20 | C3 | Invalid path/SHA/digest forms; separately add/delete/rename file using Q14 schema. | Invalid shape exit 1 APPROVAL_INVALID; exact trusted valid coverage permits change; rename requires both path entries. | AC5 |
| R80 / G21 | C3 | Approval []/null, boolean/float/string version; NaN, trailing comma, BOM or invalid UTF-8. | Wrong schema/type exit 1 APPROVAL_INVALID; invalid JSON/non-finite/BOM/encoding exit 2 INPUT_INVALID. UTF-8 without BOM required for JSON only. | AC5, AC6 |
| R81 / G22 | C5 | Weaken assert and add type-ignore on same line. | Exit 1; ASSERTION_CHANGE and SUPPRESSION_ADDED once each in path/line/rule order. | AC6 |
| R82 / G23 | C5 | Child returns 2; separately recorder refuses dirty input or invalid evidence. | Child case returns 2 CHECK_FAILED and JSON exit_code 2; refusals return 2 DIRTY_TREE or RECORD_INVALID. | AC9, AC11 |
| R83 / G24 | C6 | Modify tracked artifact under either scratch exception. | Exit 2 DIRTY_TREE; no child. | AC7 |
| R84 / G25 | C3 | Untracked implementor-old/x, implementorX/x, traversal-like path or odd-named file outside permitted output roots. | Exit 2 DIRTY_TREE; component-aware root checks and NUL-safe status parsing. | AC7 |
| R85 / G26 | C6 | --repo names a linked worktree. | Inspect/run that worktree; publish artifacts under main repository record root via Git common-directory resolution. Creating per-role worktrees/databases remains H2. | AC7, AC8 |
| R86 / G27 | C1 | Child emits Korean, invalid UTF-8, NUL, CR progress, no final newline or 100 MiB output under restrictive locale. | Byte-identical complete stored stream/hash, bounded-memory streaming, no UnicodeError; unparseable mandatory summaries cannot yield valid success. | AC8, AC9, AC11 |
| R87 / G28 | C6 | Terminal output includes xpassed/deselected/cancelled, warnings, no tests, ANSI colors or nested fake summary text. | Parse framed terminal summaries, ignore color for parsing only; supplemental counts per Q18; nested text cannot replace terminal counts; no-tests/deselected/cancelled cannot yield valid full success. | AC9 |
| R88 / G29 | C2 | Two explicit reruns in the same second. | Distinct immutable attempt/log IDs; no overwrite. | AC8 |
| R89 / G30 | C3 | Edit attempt exit 1 to 0, tear index tail or point latest to absent attempt. | Exit 2 RECORD_INVALID, no reuse; check hashes/links and framed-log counts/status. Coordinated rewriting of every artifact by an administrator is outside H1. | AC11 |
| R90 / G31 | C2 | Green attempt then failed rerun, then default request with same identity. | Reuse latest failed completed attempt and propagate failure; never reuse older green. | AC7, AC11 |
| R91 / G32 | C3 | Missing executable, PermissionError or absent check entry point prevents launch. | Exit 2 RECORD_INVALID; exit_code null, valid false, not_run/null stages, sanitized launch_error if artifact publication is possible. | AC8, AC11 |
| R92 / G33 | C6 | Child creates nonignored source/output outside the two scratch roots. | Post-run exit 2 RECORD_INVALID, valid false, actual child exit preserved. | AC7, AC11 |
| R93 / G34 | C6 | Inherit Q21's seven named variables with synthetic hostile values. | Child lacks those inherited overrides; record sanitation-policy version only; no variable values in diagnostics/record. Arbitrary environment sandboxing is excluded. | AC10 |

## CONSTRAINTS (neutral) — additions only

1. Apply Q01–Q21, N1–N9 and retained rows R60–R93 as the explicit H1 contract; use revised R32 and semantic documentation checks for R23–R25.
2. Use only the fixed Git-common-directory human-provisioned trust context and immutable manifest objects for approval; agent-controlled candidate content or CLI/env authority assertions cannot substitute for that channel.
3. Whole-file approval coverage includes exact path, bytes and Git modes; any additional byte edit requires new coverage for that file.
4. Use Python AST/tokenize and a locked Acorn ECMAScript-2022 parser without executing inspected modules; static alias handling is bounded as specified.
5. Compare working-tree and index states independently against the selected direct base; preserve exact Git paths and all distinct diagnostics.
6. Monitor existing fixtures and helper sources and the enumerated protected gate/harness/config surfaces; unsupported monitored syntax fails closed.
7. Capture framed stage outcomes and exact output bytes; keep required counts, supplemental counts, not-run states and launch failures distinct.
8. Reuse only the latest completed matching attempt after validating current trust and artifacts; a failed latest attempt cannot be replaced by an older success.
9. Neutralize the named interpreter/test-runner overrides for the recorded child; preserve locked dependencies and approved repository configuration.
10. Test side-effect prohibitions with synthetic fixtures/spies and concurrency with child-launch counts; no real credentials or database access is required for these unit tests.
11. Do not add signing infrastructure, general DLP, arbitrary dynamic-code analysis, administrator-resistant artifact storage or H2 isolation to H1.
12. Human protected-change approval and subsequent actual full verification remain required; none of these decisions grants that approval.

## Rationale — not part of the neutral review constraints

- **Q01–Q05; G01–G08; N3–N4:** Fixtures, helpers and collection structure can weaken a test without touching its assertion. Conservative structural rules avoid building a semantic-equivalence engine; association-aware comments avoid granting a relocated suppression to different code. Established parsers distinguish executable syntax from hostile fixture strings.
- **Q06–Q08; G10–G13; N2:** Existing check children and alternate config files can disable the same gate. Protecting whole small config files and known sections is simpler than enumerating every weakening setting; ASCII case matching covers the stated macOS examples without a filesystem normalization project.
- **Q09–Q10; G14–G16; N8:** Exact paths, language line numbers and encoding handling keep refusals useful without reading external targets or executing input. Isolated spies prove the required absences cheaply.
- **Q11–Q13; G09/G17–G19:** The selected base is authority over what is examined. A missing shallow-clone parent is an integration problem to fix explicitly, not permission to change the comparison. Index and worktree can differ materially.
- **Q14; G20–G21; N1:** Whole-file hashes are simpler and safer than construct-level waivers. Manual provenance is the previously chosen local trust model; the concrete external channel makes tests possible without pretending same-UID agents are cryptographically isolated. The human must install actual grants; a coordinator cannot turn an attestation into one.
- **Q15–Q18; G22–G28; N5–N6/N9:** Diagnostics and recorded states must distinguish a failed check, absent work, parser uncertainty and unstarted execution. Supplemental counts avoid falsifying required counts; prerequisite failure remains supported, while a started pytest stage continues through ordinary collection errors. Controlled subprocess seams avoid unnecessary database work.
- **Q19–Q20; G29–G33:** Latest-attempt selection exposes flakiness instead of cherry-picking green evidence. Hashes and cross-artifact/log consistency catch ordinary corruption or a single edited result; full adversarial local-forgery prevention would require infrastructure beyond this ticket.
- **Q21; G34:** Removing the concrete test/interpreter override variables closes ordinary partial-run channels without recording sensitive values or designing a hermetic runner.
- **N7:** Contract rows determine required examples; accurate documentation facts matter, exact English sentences do not. The 34 rows mostly parameterize existing guard/record tests rather than add new subsystems.

## ESCALATE: none

No H1 requirement must change. Trust provisioning and protected-file sign-off are existing human obligations; agents must not manufacture them. Verification for this dispatch is report-structure inspection only; no database tests, full suite, benchmarks or secret-file reads were performed.
