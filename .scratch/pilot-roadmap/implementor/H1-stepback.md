# H1 step-back before round 4

Correct the open H1 findings without losing earlier integrity checks or refusing independent ordinary additions.

Retain AST/tokenize and locked Acorn inspection, separate lexical ownership, recognized API identity, and existing-structure diagnostics in round 4, and reserve round 5 for stabilization. Do not revert the Answerer's intended baseline-owner policy or expand the closed scope.

This is a read-only assessment at `3d1e19782d34c0f42fddd4c823dd4b442c7f9fd4`. Only this note is changed. No tests, benchmarks, inspected-source execution, credential-file reads, trust-store writes, or helper agents were used. A Git path comparison shows no changes to tools, tests, durable docs, CI, or README between the round-2 handoff `bfa2fa8` and this entry HEAD. Runtime evidence below belongs to the accepted reviews, not a new reproduction by this task.

## Review counts and what remains open

The unique acceptance batches contain **13 findings in round 1, 7 in round 2, and 10 in round 3**. These are 30 historical acceptance entries, not 30 currently unresolved defects. Round-1 C11 was subsequently closed as intended whole-region association. The other earlier corrections remain obligations when fixing the ten open round-3 findings. Round-2 C5/C10 and round-3 C10 were rejected. Round-2 C8/C9/C12 and round-3 C7 remain intended behavior.

The following counts use the merged finding's class tags. Tags are nonexclusive, so a finding can occur in several rows. The table includes spec-intent and test-gap alongside the six catalog classes. Text-matching spellings normalize to text-unicode. Explicit parenthetical spec-intent on round-2 C6 is retained. Nested hunter tags are not added when the merged tag line omits them. Finding IDs in a cell belong to that round, not to the catalog's C-number.

| Class | Round 1 | Round 2 | Round 3 |
| --- | --- | --- | --- |
| C1 text-unicode | 1: C11 | 0 | 2: C2, C11 |
| C2 composition-order | 1: C4 | 0 | 2: C1, C6 |
| C3 hostile-input | 3: C5, C11, C12 | 3: C2, C4, C11 | 1: C1 |
| C4 doc-drift | 2: C8, C9 | 0 | 1: C6 |
| C5 registry-drift | 2: C2, C3 | 0 | 1: C4 |
| C6 behaviour-change | 5: C1, C3, C4, C6, C10 | 3: C3, C6, C7 | 3: C2, C5, C8 |
| spec-intent | 5: C1, C2, C6, C7, C14 | 4: C1, C2, C3, C6 | 4: C3, C4, C9, C12 |
| test-gap | 3: C1, C2, C7 | 1: C1 | 1: C3 |
| Unique findings across these rows | 13 | 7 | 10 |

The original round-1 batch includes C11 even though its final disposition is intended. Excluding that closed item would make the round-1 defect count 12 and reduce its text-unicode and hostile-input memberships by one. Neither convention changes the ten-item round-3 backlog. The [decided list](../reviews/H1-decided.md) determines dispositions; this table does not reopen them.

## What the findings have in common

The counts do not show convergence. The fall from 13 to 7 was followed by 10 accepted findings, including three MAJOR findings. Four round-3 findings, C1/C2/C5/C8, are regressions introduced by the round-2 correction. Another, C6, exposes overbroad advice added during that correction. C7's broader refusal was reviewed and retained as intended, so it is not a defect to eliminate.

Most unresolved work concerns distinctions the implementation already promises, rather than a demand for new dynamic analysis:

- The resolver confuses source spelling with internal identity. A regex accepts ordinary ctx-prefixed names as synthetic contexts in C2. A suffix regex accepts lookalike suite helpers in C11. These cause opposite errors from the same use of strings as identity.
- The new lexical resolver also controls existing expectation classification. Fixing false baseline-owner matches therefore removed specific assertion or exception diagnostics in C5. TEST_CHANGE alone is insufficient because human approval is rule-scoped.
- Supported syntax is handled through incomplete lists spread across traversals. C3 omits a supported Node argument layout, C8 omits three Python capture binders, C9 omits JavaScript loop writes, and C12 has different coverage for named imports, star imports, and known unittest bases.
- A shared helper change affects more consumers than its regression examples cover. C1 duplicates recursive name resolution and creates exponential work on small member chains. The accepted review reports roughly a minute for a 28-member chain. That is distinct from the rejected round-1 large-input performance finding.
- Validation order and operational claims diverge. C6 advertises rerun before establishing that the index can accept an attempt. C4's protected-name list omits two configuration files recognized by the locked runner.

Earlier rounds show the same boundaries. Round-1 C1/C7 led to more additive-binding and suppression analysis. Round-2 C1/C2/C4 extended those families, while C6/C7 repaired over-refusal. Round-3 again finds both missed forms and over-refusal. Passing regression examples did not establish that all consumers preserved their prior meaning.

The premise to stop relying on is that a single resolved-name string can safely answer lexical ownership, known runtime API identity, existing expectation spelling, and additive suite-region questions. The accepted C2/C5/C8 reproductions contradict that premise. This conclusion uses the already-voted evidence and the current helpers' consumers; no new runtime experiment was performed.

## Can the approach satisfy the contract?

**Yes for the approved bounded contract. No for a claim that additive code is generally safe.** Python AST/tokenize, Acorn, literal import tables, lexical scopes, and direct syntax facts can express all ten accepted corrections. None requires executing inspected modules, arbitrary export discovery, runtime import inference, general call graphs, or a new language grammar. The six closed clauses plus the finite round-3 decisions make the required mechanism set bounded.

The current implementation is not ready to meet that contract, and continuing to add unrelated string predicates is unlikely to establish it in two rounds. That is an implementation boundary problem, not evidence that static inspection itself must be abandoned. The guard remains a conservative review trigger. The closed scope bounds required mechanisms; it does not make every combination of syntax automatically covered or prove termination merely from a byte limit.

Retain the parts that are not implicated: direct Git-base selection, separate index and working-tree inspection, byte/mode approval binding, external human trust, suppression-region policy, runner framing, immutable artifacts, and matching execution identities. Replacing those systems would introduce new review work without resolving the main cluster.

### Narrow the faulty corrections, retain their obligations

| Round-3 finding | Recommended correction boundary | Behavior that must remain |
| --- | --- | --- |
| C1, MAJOR | Remove duplicate recursive object-name evaluation. Resolve the object once per member level. | Complete canonical names, supported chains, and existing INPUT_INVALID bounds. Do not reopen rejected round-1 C13 or introduce a general performance project. |
| C2, MINOR | Replace the source-impersonable ctx regex with tagged identities created only by recognized callbacks. | Context mutation and suppression refusal, lexical ownership, API replacement, and baseline-owner checks. |
| C5, MINOR | Restore prior structural assertion/exception diagnostics independently of additive API resolution. | Exact rule and base line, unchanged structures, and local-owner controls. An unresolved parameter or dynamic receiver is not proof of runtime API identity. |
| C8, MINOR | Complete lexical declarations for MatchAs.name, MatchStar.name, and MatchMapping.rest. | Global/nonlocal ownership and real baseline writes. Do not exempt all writes inside match or evaluate subjects. |
| C6, MINOR | Withdraw unconditional rerun advice. Validate index infrastructure before child launch and give cause-specific guidance. | R100 explicit recovery for intact source-change/launch-failure attempts, immutable corrupt history, and existing artifact verification. |
| C7, intended | No runtime rollback. Merge the approved clarification and align documentation and R102 coverage. | Listed baseline-owner writes inside added bodies refuse in both languages. Truly local/new owners and unlisted mutator calls retain their controls. |

The other five open findings also stay accepted. C3 needs both existing Node call layouts; C4 needs the two named root pytest configurations; C9 needs lexical loop-write ownership; C11 needs exact recognized suite identity at both consumers; C12 needs only the explicitly approved canonical base and star tables. There is no recommendation to narrow those accepted obligations.

A wholesale revert of round 2 would reintroduce accepted suppression, mutation, collection, termination, import-equivalence, lexical-scope, and numeric-canonicalization defects. It would also reverse intended C7 behavior. Revert the faulty coupling or overbroad advice, not the accepted protections.

## Different implementation strategy within the same architecture

This is a bounded internal repair proposed for the next correction dispatch, not code authorized or changed by this note.

### Design and files

1. **Separate ownership from recognized API identity.** In [python_names.py](../../../tools/h1/python_names.py) and [js_names.mjs](../../../tools/h1/js_names.mjs), keep lexical binding slots as scope-and-name identities. Represent recognized APIs, recognized callback contexts, ordinary bindings, and unresolved references as distinct internal variants. A context identity must carry its recognized callback provenance and cannot be constructed by spelling an ordinary identifier. Keep literal member paths separate from the owner. Do not use a serialized name or a regex as proof that a source object is a context. Keep internal scope-object identities within one parsed tree; preserve established structural identities in comparison output.
2. **Keep existing structural comparison independent.** In [syntax.py](../../../tools/h1/syntax.py) and [parser.mjs](../../../tools/h1/parser.mjs), classify old expectation spellings structurally for ASSERTION_CHANGE and EXCEPTION_GUARD_CHANGE. Use resolved ownership only for additive mutation/binding policy. An unresolved reference can retain its established structural diagnostic without becoming a recognized API for additive detection. Keep canonical units, exact literals, base lines, and rule-scoped approvals unchanged. Node non-finite-number handling stays intact.
3. **Consolidate finite syntax decisions.** Give parser.mjs one recognized-suite predicate used by both collect and executable, plus one interpretation of the supported test-call argument layouts. Reuse existing target decomposition for for-in/of writes. Complete the Python capture-binder pass rather than adding mutation-site exemptions. Keep the finite Python export/base registry in its name-resolution owner and make named/star imports and unittest-class classification consume the same entries where applicable. Add only C12's listed modules and exports. No new cross-language framework or dependency is needed.
4. **Keep resource handling local.** Fix the repeated name(n.object) call in js_names.mjs. Preserve existing cycle and invalid-input handling. Do not add a replacement timeout policy or claim general complexity guarantees from the isolated accepted chain regression.
5. **Repair operational classification at its owner.** In [recording.py](../../../tools/h1/recording.py), preflight index format under the index lock before launching, including explicit reruns. Retain publication-time validation under its lock because the index can change after preflight. Do not hold one global index lock across the full child execution or weaken per-identity serialization. Distinguish an appendable invalid attempt from invalid base/trust inputs or unusable index infrastructure through a small internal error reason or subtype. In [tools/check_record.py](../../../tools/check_record.py), map that cause to accurate sanitized advice while retaining the public exit/status contract. Generic exceptions must not automatically promise that rerun repairs them. Do not silently repair or discard historical evidence.
6. **Complete gate configuration and documentation.** Add pytest.toml and .pytest.toml to [git_inputs.py](../../../tools/h1/git_inputs.py)'s existing ASCII-case-insensitive protected-name registry. Keep exact paths for approval. Update [development.md](../../../docs/development.md) and [tools/h1/AGENTS.md](../../../tools/h1/AGENTS.md) with the implemented boundaries. Merge the binding R102/R103 contract text before implementation, without changing the product decision.

No changes are proposed to application modules, public product APIs, Git comparison semantics, approval authority, record schema, supported source grammar, or the dynamic-analysis exclusions. A whole compiler, general dataflow engine, or new parser library is not justified by the accepted inputs.

### Migration of existing behavior

The Syntax fact collections and parser JSON remain the boundary consumed by difference reporting. Replace internal identity checks behind that boundary and migrate every affected consumer in the same correction batch. Remove the old ctx-pattern identity and duplicate suite predicates rather than retaining competing compatibility paths.

Commit failing regressions for every accepted finding affected by a shared change before implementing that change. Preserve per-finding test/fix commits and logs. A refactor must not silently fix another accepted finding before its required failing evidence exists.

Carry forward all earlier tests and accepted controls. In particular, retain exact-approval controls; R96 whole-region association; R97 equivalent independently introduced imports; R98 baseline/new-owner distinctions; R99 unavailable-window refusal; R100 explicit rerun recovery; and the approved R102 body-site policy and R103 finite import entries. Do not use the R102 intended-behavior test as a failing-regression demand or treat it as permission to add unlisted mutations.

### Test plan for the correction dispatch

No part of this test plan was run during the step-back task.

- Add each round-3 correction instruction's regression and its controls before the fix. Preserve specific rules and base-file positions, not merely a nonzero result. Retain the isolated 30-member direct/computed/call chain timeout regression and its complete parsed unit check without executing inspected payloads.
- Cover ordinary ctx-like names versus actual callback contexts, exact imported/aliased suites versus lookalike helpers, and existing structural expectations versus additive API identity. Include Python non-name receivers and Node local require('assert'), with exception expectations and unchanged controls. Do not infer dynamic-import or parameter runtime identity.
- Cover each missing binder/write form across module, function-local, explicit global/nonlocal where supported, and same-name baseline ownership. Cover match capture variants and JavaScript declared versus outer for-in/of targets, including supported destructuring. Retain ordinary-addition controls.
- Cover both supported Node options slots with recognized test/describe/it/subtest calls, skip/todo/only, unknown or spread options, literal false, and ordinary unnamed callbacks. Cover only the approved C12 canonical modules/star exports and the existing named-import controls.
- Cover protected configuration addition/edit/deletion/rename/case variants with exact approvals and unrelated metadata controls. Use a controlled runner-discovery fixture for the accepted configuration effect.
- For the recorder, use controlled child-launch counts. A torn index must refuse default and explicit rerun with zero new children and unchanged historical bytes. Invalid base/trust inputs must get accurate advice. Intact invalid attempts must still append a fresh explicit rerun and then reuse it. Preserve concurrent default attempts, distinct reruns, artifact verification, failure reuse, and source/trust-change checks.
- Run all retained H1 suites and the repository preflight tests under the public host comparison environment, sequentially. Then run the required complete shared/full verification under the same whole-H1 base. Until human protected-change approval exists, record the real guard refusal through the authorized interim process rather than manufacturing green evidence or changing the base.

Use a finite coverage matrix of the already-listed operations, supported syntax layouts, ownership categories, and expected rules. It should expose missing consumers and distinguish safe additions from actual baseline writes. It is not a promise to enumerate arbitrary programs or add every new evasion mechanism. A test total alone is insufficient evidence of that coverage.

## Cost, convergence, and recommendation

My engineering estimate is **one bounded correction batch before round 4, followed by one stabilization opportunity before round 5**. Round 4 must contain the ten accepted corrections, the limited internal separation, finite coverage matrix, and the R102/R103 follow-ups. Round 5 should correct residual defects in those same mechanisms and produce a clean review. These are estimates, not observed outcomes or authorization for extra rounds.

Rounds 4–5 can plausibly converge within the closed scope, but the current evidence does not make that likely under continued example-by-example string patching. The strongest positive evidence is that every open item maps to an existing mechanism or an explicitly finite table entry. The strongest negative evidence is four regressions from the last correction and a rebound to ten accepted findings. Separating the shared meanings directly addresses that evidence while leaving the established Git/approval/record machinery intact.

A wholesale language-analysis rewrite would require a migration review, a compatibility review, and subsequent correction review. I would budget at least three further review rounds for that alternative, with low confidence in the estimate. It does not fit the two rounds remaining and is not recommended. A narrower patch-only strategy is cheaper initially but leaves the shared identity/classification premise unchanged.

Proceed with the bounded repair. Do not narrow the contract, drop accepted cases, revert C7's intended refusal, or count a standalone green suite as H1 completion. If accepted findings remain after round 5, follow [harness section 4.4](../harness/harness-v2.md): mark NEEDS ATTENTION and return the open IDs, severities, and claims to the human choice between extra rounds and known-issue closure. Do not authorize an extra round or close H1 automatically. Actual human protected-change sign-off and a valid green full record remain separate completion requirements even if the defect review converges.

Attack the Premise shaped the rejection of a shared string identity for unrelated policies. Model the Domain shaped the proposed separation of binding, API, context, and unresolved references. Laziness Protocol shaped the decision to repair existing owners instead of replacing the parser, trust, or record systems.

## Sources

- [Round-1 accepted findings](../reviews/H1-r1/accepted.md), including the original 13-item batch and conditional C11 instruction.
- [Round-2 accepted findings](../reviews/H1-r2/accepted.md), including the seven accepted items, equivalent-import policy, six closed clauses, and R97–R101.
- [Round-3 accepted findings](../reviews/H1-r3/accepted.md), including the ten corrections, intended C7 decision, and finite C12/R102–R103 follow-ups.
- [Decided findings](../reviews/H1-decided.md), [neutral constraints](../reviews/H1-constraints.md), [approved contract](../contracts/H1-contract.md), and [edge-case catalog](../harness/edge-case-catalog.md).
- [Harness review procedure](../harness/harness-v2.md), section 4.4, for the round limit and human decision gate.
