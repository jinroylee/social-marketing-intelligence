# H1 round-4 intent decisions

Intent and scope only; apply correctness votes afterward. Counts: 1 out-of-scope item (C4), 2 partly in-scope items (C5, C7), 1 retained-policy clarification (C6), 0 escalations. D1–D7, E1–E5 and whole-region suppression association remain binding; no new reflective, interprocedural or implicit-call detection mechanism is authorized.

## C4 — exception-handler target binding

**DECISION: out of scope for H1's closed additive detector.** Clause 3 does not include Python `ExceptHandler.name`/`except* ... as NAME` as an additional binding form. Its absence does not become an H1 correctness requirement through general AC2 wording. This determines the scope of this round's candidate notwithstanding its two REAL votes; it does not reverse an earlier accepted finding.

**Contract text, append clause 6:** “New exception-handler target rebinding (`except`/`except* E as NAME`) is outside the closed additive-binding detector. Existing handler edits, broad-exception detection and other independently applicable rules remain guarded. This exclusion does not imply that the code is safe.”

**CONSTRAINT:** Do not add ExceptHandler.name detection to satisfy C4; retain all already-required binding forms and lexical-scope rules.

**Rationale:** D5/D6 explicitly made the otherwise-additive detector finite. Treating every statically expressible binding as implicitly covered would undo that decision and restart the open-ended discovery cycle. The exclusion is a documented limitation of the existing bounded scope, not permission to alter existing tests or bypass another rule.

## C5 — comment boundaries and constant template members

**DECISION: partly in scope.** Embedded exact markers immediately after CJK comment text are in scope under R64. A JavaScript template literal with zero substitutions is also in scope as a literal computed member; uppercase/colon-less coverage-marker dialects are outside the agreed marker set.

**Contract text, append AC3/R64 and closed-scope clause 1:**

> Detect the existing lowercase, colon-bearing `type: ignore` and `pragma: no cover` markers, including their already-approved spacing variants, embedded in actual comments after CJK or other non-ASCII prose. Do not require an ASCII separator before such an embedded marker or normalize Unicode. Preserve non-marker controls such as `type: ignored` and `pragma: no coverage`, and quoted fixture text. The required marker vocabulary does not expand to `pragma no cover`, uppercase/mixed-case pragma words or `type: IGNORE` based on another tool's exclusion dialect.
>
> Literal computed member names include a no-substitution JavaScript TemplateLiteral as well as an ordinary string literal, using its valid cooked string value without Unicode normalization. Apply this representation consistently to already-listed skip/context/termination/member operations. Templates with substitutions, concatenation and arbitrary constant folding remain outside this extension.

**CONSTRAINT:** Require SUPPRESSION_ADDED for added `注type: ignore`, `注pragma: no cover`, and recognized test/context skip members written with zero-substitution templates; require TEST_CHANGE for the corresponding listed process-exit member. Do not add a coverage.py compatibility dependency or new marker taxonomy.

**Rationale:** R64's embedded-marker rule should not change with the regex engine's Unicode word definition. A zero-substitution template is another literal string representation of the already-required member operation, not new dispatch analysis. Case/colon variants change the marker vocabulary and were not adopted in R64; the Validator's narrower boundary finding does not itself establish those variants as requirements.

## C6 — overlapping generic and specific rules

**DECISION: retain layered diagnostics and per-rule approval.** An existing executable-unit edit may yield TEST_CHANGE alongside ASSERTION_CHANGE, EXCEPTION_GUARD_CHANGE or PARAMETER_CHANGE. Approval must cover every emitted rule for the exact patch; a specific rule does not automatically authorize the structural rule.

**Contract text, append AC5/Q15:** “Rule IDs are not mutually exclusive. A specific diagnostic does not subsume TEST_CHANGE for the enclosing changed executable unit. Exact approval covers all applicable emitted rules; covering only one leaves the others refused. Deduplicate by path/line/rule, not by edit. R32's exact approval means coverage of every emitted rule for that file's approved patch.”

**Row clarification:** In R81, replace the expected-output cell with: “Exit 1; ASSERTION_CHANGE and SUPPRESSION_ADDED each appear once for the edited assertion, with TEST_CHANGE additionally permitted for its changed executable unit; order and deduplication follow Q15. Clearing the patch requires exact approval for all emitted rules.” In R60, read “or more-specific assertion rule” as allowing co-emission, not mandatory precedence.

**CONSTRAINT:** Preserve rule-specific coverage; do not auto-promote a specific-rule grant into TEST_CHANGE approval or introduce semantic change-subsumption analysis.

**Rationale:** The approval manifest already carries an explicit rule set and whole-file digests. Listing the rules actually reported is simpler and safer than proving that one diagnostic exhaustively accounts for every body change. This resolves ambiguous row wording; it grants no approval and removes no guard.

## C7 — nested lambda defaults versus implicit invocations

**DECISION: partly in scope.** Explicit listed termination calls in lambda default expressions, including keyword-only defaults nested inside functions, are in scope just as def defaults are. Bare `@sys.exit` and `metaclass=sys.exit` require implicit invocation inference and are outside the required detector; their explicit-call counterparts remain in scope.

**Contract text, append clause 5:** “Listed default-expression sites include def and lambda positional/keyword-only defaults at any nesting level. Inspect explicit calls to listed termination APIs there without deciding when the enclosing function runs. A lambda body remains ordinary function-body code, not a default site. Decorator/metaclass/annotation/base inspection requires the already-listed explicit call or raise syntax; a bare API reference is not an inferred call.”

**CONSTRAINT:** Require TEST_CHANGE for nested lambda defaults containing listed explicit termination calls; do not add implicit decorator/metaclass dispatch, ordinary lambda-body termination or helper-call inference.

**Rationale:** Missing a lambda default is a gap in an existing syntactic site, demonstrated by the equivalent nested-def and module-lambda controls. Inferring the language's invocation of a bare callable is a different mechanism. Restricting C7 to the Validator's stronger instance preserves the closed scope.

## Rows ready to paste

Add R104–R107; extend AC12 retained-row coverage through R107. Existing R32/R60/R81 receive only the clarifications above.

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R104 | C6 | Add `try: raise ValueError` / `except ValueError as helper: pass` or its except* form to a baseline with helper; use a narrow exception and no other guarded edit. | No new exception-target-binding violation is required; candidate is outside the additive detector's closed list. Existing independently applicable rules remain effective. | AC2 |
| R105 | C1 | Add exact markers after CJK comment text in Python/Node; add recognized test/context skip or process exit through a zero-substitution template member. Controls: quoted fixtures, longer non-marker words, uppercase/colon-less marker dialects and templates with substitutions. | Required markers/skip members: exit 1 SUPPRESSION_ADDED; listed exit member: exit 1 TEST_CHANGE. Controls impose no new detection requirement and remain subject to other rules. | AC3, N3 |
| R106 | C5 | Change one assertion in an existing test; provide exact synthetic approval first for ASSERTION_CHANGE only, then TEST_CHANGE only, then both. Repeat for an exception-expectation or parametrization edit and its corresponding specific rule. | Single-rule approval leaves the other emitted rule and exit 1; exact coverage of both clears these violations. Additional unapproved rules remain refused. | AC2, AC5 |
| R107 | C6 | Add a nested lambda whose positional or keyword-only default calls sys.exit or its supported alias; controls use a nested def default, module lambda default, ordinary lambda body, bare @sys.exit and bare metaclass=sys.exit. | Lambda/def explicit-call defaults: exit 1 TEST_CHANGE. Ordinary body and bare callable references impose no new termination-detection requirement. Explicit @sys.exit() and metaclass=sys.exit() remain refused. | AC2 |

## CONSTRAINTS (neutral) — additions only

1. Treat C4 exception-target detection as outside the closed additive list; do not generalize AC2 to reopen unlisted mechanisms.
2. Apply R64 consistently to embedded exact markers and recognize zero-substitution template member strings for existing operations; do not expand marker vocabulary or constant evaluation.
3. Preserve overlapping rule diagnostics and require exact approval for every emitted rule.
4. Include nested lambda defaults under explicit-call termination inspection; exclude implicit decorator/metaclass invocation inference.
5. Preserve prior accepted findings, D1–D7, E1–E5 and Q02; no decision grants protected-file approval.

## ESCALATE: none

No spec requirement changes. Only this report was written; no tests, benchmarks, credential-file reads or environment-value output were performed.
