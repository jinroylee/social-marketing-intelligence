# H1 round-5 intent decision

## C1-suite

**DECISION: in scope; include the node:test export `suite` as a finite alias of the recognized `describe` API.** Apply the same supported overload, suppression, callback-context, title and structural comparison rules to both. The accepted ES default-spelling part of C1 remains independently required and is not reopened.

This explicitly revises the four-export vocabulary in the round-4 C1 decision/N4 and the closed-scope Node API list to include `suite`. It adds exactly one export alias, not a new resolution mechanism or permission to classify all node:test members as definitions. D1–D7, E1–E5 and F1–F5 otherwise remain unchanged.

### Contract changes — ready to paste

Replace the recognized API parenthesis in N4 with:

> (`test`, `it`, `describe`, `context`, `suite`, or recognized subtest `t.test`)

Append to N4 and closed-scope clause 2:

> Canonicalize the known node:test export `suite` to the same suite-definition category as `describe`. Recognize it through the already-supported named/aliased, namespace, default-export member, CJS/destructured and simple local-alias forms. Apply the same existing skip/todo/only member and option checks, supported callback-context inspection, duplicate-title rules and nested-definition comparison as for describe. Known literal computed member forms retain the established bounds. No unknown exports or arbitrary member chains are inferred from this addition. Hooks and mock APIs remain outside the test-definition overload classifier.
>
> An independent ordinary addition inside an existing suite follows exactly the same rules as inside describe: it is allowed when no other guard applies, while duplicate/shadowing changes, suppressions and changed existing executable structures require approval. Whole-region suppression association remains binding; a suppressed suite region receives no additive-body exemption.

Add R110 and extend AC12 retained-row coverage through R110:

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R110 | C6 behaviour-change | Parameterize existing describe fixtures with the known suite export via named import, import alias, namespace/default member, CJS/destructuring and supported local aliases. Exercise skip/todo/only members/options, position-zero unknown options, supported callback-context suppressions, duplicate titles and an independent ordinary nested test; retain mock/hook and suppressed-region controls. | Same results as the corresponding describe fixtures: unapproved suppressions exit 1 SUPPRESSION_ADDED; duplicate/shadowing changes exit 1 TEST_CHANGE; independent ordinary additions exit 0 when no other rule applies. Mock/hooks gain no definition-options violation; changed suppressed regions remain refused under Q02. | AC2, AC3, N4 |

### CONSTRAINTS (neutral)

1. Include only the explicit suite-to-describe alias in the finite export vocabulary; preserve existing resolution and overload bounds.
2. Use describe-equivalent detection and additive-test behavior consistently for suite, including recognized callback contexts and duplicate titles.
3. Keep the accepted default-import spelling correction and all earlier accepted findings binding.
4. Do not restore a catch-all node:test namespace classifier, add new reflective resolution, or exempt suppressed regions.
5. This decision grants neither protected-change approval nor another correction/review round; the existing NEEDS ATTENTION human decision remains required.

### Rationale

The requested operation is already represented by describe; treating its known exported alias differently creates inconsistent protection and inconsistent ordinary-addition behavior. A single explicit canonicalization entry closes that class while retaining a finite vocabulary. Prior detection of suite alone would not establish the requirement, so this report states the vocabulary revision explicitly rather than claiming the previous four-name list already contained it.

## ESCALATE: none

No H1 spec requirement must change. The coordinator still presents NEEDS ATTENTION and open accepted findings to the human under the existing round-limit procedure. Counts: 1 in-scope decision, 1 explicit finite vocabulary revision, 1 added row, 0 spec changes. Only this report was written; no tests or credential-file reads were performed.
