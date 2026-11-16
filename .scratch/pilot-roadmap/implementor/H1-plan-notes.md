# H1 plan notes

Planning only. The accompanying neutral contract is a proposal for the Answerer and edge-case gate, not permission to implement or to alter protected files.

## Grounding

Read H1 Requirements 1–6, harness v2 sections 3 and 5 and its risk/protected-file rules, the complete edge-case catalog, root/tools agent guidance, the interim recorder, the preflight cleanliness policy, `tools/check.py`, `tests/test_repository_checks.py`, pytest configuration, the CI entry point, and the implementation/correction templates that invoke the interim recorder. The implementor playbook is empty, with zero JSONL lessons.

H1 cites no specific POPOSAL or functional-requirements section. POPOSAL's Operations row names code-native checks. `docs/functional-requirements.md`, Evaluation and delivery boundaries, keeps software boundary tests distinct from actual human quality evaluation. The contract changes the verification harness, not marketer/runtime authority or human acceptance.

Entry HEAD is `7866b14` on `integration/pilot-roadmap`, with no tracked changes. Only the two requested planning files are written in this task. No tests, database suites, full shared check, product/tool edits, secret-file reads or environment-value prints are needed for this plan.

## Existing behavior and seams

- `tools/check.py` runs Ruff, docs, Node catalog/tests, database preflight, then pytest. It exits on prerequisite/stage failure and hardcodes `--maxfail=1`. Its current `--static` still runs Node and skips PostgreSQL/pytest.
- The interim recorder checks tracked changes only, runs one subprocess, streams a log, and stores SHA/exit/duration/log hash plus counts. It has no complete-stage guarantee or duplicate-run protection. Its Node parser recognizes TAP `# pass` but the shipped Node runner also emits `ℹ pass`. Its Python summary search misses all-skipped/all-xfailed runs. Its `head_still_matches` flag does not by itself prevent an exit-0 record after source mutation.
- The existing preflight already permits untracked implementor logs and check-record outputs but rejects other nonignored untracked files. The contract proposes matching that policy instead of importing the interim recorder's weaker tracked-only check.
- `tests/test_repository_checks.py` drives the real shared entry point with an unavailable test database and checks one sanitized failure without credentials/tracebacks. This caller must still work once the guard's H1 change is approved. Forward the resolved base and approval context to nested check invocations rather than special-casing this test or weakening its assertions.
- Tests contain Python and real Node `.mjs` files. Python-only AST checks would leave a current test family unguarded. The protected-path policy must also cover the guard and approval mechanism themselves.

## Design choices behind the proposal

Keep diff selection, violation detection and approval resolution in one tool owner with small pure inputs. The shared entry point delegates to that owner. The recorder owns subprocess execution, count extraction, raw-log hashing and artifact publication. It does not launch another recorder or recursively record the repository-check test's subprocess.

General semantic weakening is not decidable from arbitrary source changes. The proposed policy is conservative: changed existing executable test code requires review rather than guessing whether a rewritten assertion, fixture or helper became weaker. New ordinary tests and quoted negative fixtures must remain possible. Baseline comparison must distinguish executable suppressions/comments from strings used to test the guard. Formatting-only changes can compare parsed structure; unsupported syntax must fail closed, not silently disappear from inspection.

The contract makes the required path/line/rule diagnostics observable, and proposes local rule IDs rather than extending application registries. Its C1 cases compare exact test source/literal values; they do not add natural-language matching. C2 covers baseline/default precedence, the selected commit window before resource bounds, narrowing approvals and existing graph-test edits. The complete required rows of C1–C6 are present. The graph row exercises guard inspection only, not a new graph capability.

The approval file is evidence, not sufficient authority by itself. Loading an approval from the same untrusted candidate, or trusting `approved_by: human`, lets an agent self-grant. Exact changed-content fingerprints also avoid approving a future different edit accidentally. The mechanism authenticating the human/trusted source needs an explicit decision before implementation.

Stream the complete log and hash its stored bytes. Count states distinguish a known zero from a stage that never ran. Preserve prerequisite failure behavior unless the Answerer requests broader stage aggregation; a started pytest run must still enumerate all its failures. Never label a run successful merely because the child returned zero when its counts or source identity cannot be verified.

Record reuse and output ownership need to avoid a cycle where recording itself dirties the source identity. Validate source inputs before/after the child, treat the recorder's declared output artifacts as outputs, and retain the exact SHA actually executed. A subsequent report-only commit does not retroactively change that recorded SHA. Consumers must verify the referenced tested revision and its log, not silently relabel a record as another commit.

## Questions for the product owner

1. **What test edits may approval authorize, and how conservative should detection be?** Options: review all modifications to existing executable Python/Node test code, with exact human waivers for all rules; or allow only recognized AST weakening rules and make suppressions unwaivable. Recommendation: the first option, matching the Objective's “without approval” wording and avoiding a claim of general semantic proof. AC2–AC5 currently use that policy. Requirements 1b does not explicitly repeat the approval exception, so this intent needs confirmation.

2. **What authenticates a product-owner approval?** Options: signed approval commits verified against a human-controlled trust anchor outside the candidate; or an independently human-approved immutable reference whose authority the coordinator supplies, with explicit manual provenance verification. Recommendation: signed approval commits if the human already has usable signing infrastructure; otherwise the second option with a clearly documented trust boundary. A candidate-writable manifest or self-asserted author name alone is insufficient. The contract states the required provenance and exact scope, but does not choose a signing dependency, key or secret store. The bootstrap approval for H1's own protected changes also needs this mechanism. No real keys or credential files were opened.

3. **Does “clean” use the current preflight exceptions?** Options: reject tracked changes and nonignored untracked files except the existing two scratch output roots; or reject every nonignored untracked file, including those outputs. Recommendation: preserve the preflight exceptions, while rejecting untracked source/test/config inputs. AC7/R40–R42 use this policy. Ignored caches and credentials are not opened. The tested SHA stays the executed commit, even when a later metadata-only handoff commit cites it.

4. **How should incomplete stages and prerequisite failures be recorded?** Options: retain prerequisite short-circuiting with explicit `not_run`/null counts and invalid success when summaries are absent; or continue all independently runnable stages and aggregate every stage failure. Recommendation: retain the existing prerequisite behavior, remove pytest's first-failure limit, and use explicit null/stage states for work not performed. Record both Node summary formats; do not write empty count dictionaries or invented zeroes. AC9–AC11 use this policy. Inherited pytest early-exit/selection options must not turn a recorded full run into a subset.

5. **Approve the proposed tool surface and fail-closed bounds?** Options: the contract's `--base`/`--head`, `SMI_CHECK_BASE`, complete flags, 8 MiB/file, 32 MiB/scan, JSON depth 64, named H1 rule IDs and schema 1; or specify replacements. Recommendation: accept these as one documented interface, with no limit on streamed failure logs. Confirm the protected map includes all agent directories, the new guard/recorder/approval policy and pytest settings, rather than only the examples in H1. R12/R15–R21/R25/R31/R35 are the corresponding concrete tests.

6. **How should another request for the same SHA behave?** Options: reuse a matching valid record by default, with explicit `--rerun` creating a new immutable attempt; or always run once per invocation and append an attempt. Recommendation: reuse by default to make the harness's “cite, do not rerun” policy operational and prevent accidental concurrent duplicates. AC7–AC8/R49–R50 use this policy. Missing/corrupt records fail explicitly rather than silently overwriting evidence; the operator can request a deliberate new attempt after resolving the issue.

## Implementation and verification after the gates

No implementation starts from this plan dispatch. After the Answerer decisions and edge-case gate, implement the guard/approval policy and its isolated-repository tests, then the recorder/count/artifact tests and shared-check integration. Update the development and tools owner docs in the same unit. Keep each ordinary regression or controlled child fixture local; it must not skip/xfail its own assertions.

Run focused tool tests first. Then commit the approved source and use the new recorder for the one full shared run. Preserve every actual failure, log and child exit; do not manually write success records. Cite the script-written record in the neutral handoff. H1's protected-tool changes require product-owner sign-off at close even after a clean review and valid green record. No provider calls, application migrations or public API work is involved.

Expected changed product surface is two new tools, `tools/check.py`, ordinary tool tests and two owner documents, approximately 800–1,600 changed lines. CI already calls the shared command; a workflow edit is not currently needed. Replacing the interim entry point in harness templates is a coordinator-owned follow-up, not a reason to leave two active recorders or to change those templates in this planning task.

Planning artifact checks passed: 12 sequential ACs, 51 sequential rows, six numbered questions, all C1–C6 minimum row counts, existing local source links, valid five-column tables and no staged whitespace errors. No application tests or full shared check ran in this plan-only task.
