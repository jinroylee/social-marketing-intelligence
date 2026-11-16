# H1 round-4 C1 overload decision

## DECISION: option A — bounded syntactic title/callback recognition; unresolved position zero remains an options candidate

C1 remains in scope and must be corrected for the accepted template/concatenation, literal-string loop-variable, explicit-options and declared-callback examples. No blanket allowance for every identifier/member/call in the candidate's “all instances” list is intended. Round-3 position-zero unknown-options refusal remains binding; no earlier detection obligation is narrowed.

## Contract addition — ready to paste into N4

Classify calls only after resolving a recognized test-definition API (`test`, `it`, `describe`, `context`, or recognized subtest `t.test`), under the already-supported import/alias styles. Sharing a namespace with node:test does not make mock.fn/method/getter/timers calls test definitions; do not apply this overload classifier to mock APIs or expand their separate policy.

### First-argument classification

1. **Known title:** a string Literal; an untagged TemplateLiteral, with or without substitutions; or a BinaryExpression with operator `+` having at least one operand classified as a known title by these rules. Classify string production only; do not evaluate template substitutions, compute concatenated values or suppress other inspections of those expressions.
2. **Known callback:** a FunctionExpression or ArrowFunctionExpression; or an Identifier resolving lexically to a same-file FunctionDeclaration or a const initialized with one of those function expressions, without reassignment/redefinition. Do not infer callback type from an imported or returned value.
3. **Known-title identifiers:** permit a lexically resolved const initialized with a known-title expression. Simple const-to-const aliases may follow that same finite, cycle-checked resolution; no evaluation, cross-module lookup or general type inference. Conflicting/shadowed/unresolved bindings do not inherit a title fact.
4. **Finite generated-title case:** recognize the unmodified simple iteration variable in `for (const name of ['a','b'])`, and the unmodified first simple callback parameter in `['a','b'].forEach(name => ...)` (or a function-expression callback), when the receiver/iterable is a direct array literal whose elements all satisfy the known-title rules, with no holes or spreads. Respect lexical scope and invalidate the fact on writes to that parameter. No array-variable tracing, destructured records, object-property inference or helper analysis is required.
5. **Options candidate / unresolved:** ObjectExpression; all remaining Identifiers; MemberExpression/optional-member expressions such as `c.name`; CallExpression such as `makeTitle()` or `String(x)`; TaggedTemplateExpression; conditional/logical/sequence/assignment expressions; non-string literals (including numeric `1`); and other expressions not classified above. These are not asserted to be runtime options, but must conservatively undergo the existing unknown-options refusal. Parentheses do not change classification. Unsupported syntax still follows INPUT_INVALID.

### Options-position selection

- With a known title in argument 0, argument 1 is options when present and not a known callback; inspect it even when the title is a template or concatenation. With no argument 1 or a known callback there, no options are inferred from the title.
- With a known callback as the sole argument, no options are inferred. Do not claim other unsupported callback-first signatures are valid overloads.
- With an options candidate/unresolved argument 0, inspect argument 0; its following callback does not establish that argument 0 was a title. An explicit options object in argument 1 must also be inspected rather than silently dropped.
- Keep existing option-object rules: skip/todo/only values other than literal false, unknown options expressions, and existing unknown spread/computed-property cases produce SUPPRESSION_ADDED. A literal `{skip:false}` with no other suppression/unknown option features is clean. A separate true/unknown option cannot be cleared by a known title.

This is overload classification, not computed API-member resolution. F2 still permits only no-substitution template *member names*; permitting interpolated templates and `+` as *title expressions* does not expand member-name constant evaluation or any other closed-scope mechanism.

## Rows ready to paste

Append R108–R109 and extend AC12 coverage through R109.

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R108 | C6 | Add ordinary recognized test/subtest calls using an interpolated template, `'extra'+'case'`, const string title/const alias, `for (const n of ['x','y']) test(n,fn)`, direct literal-string-array forEach title, or `function f(){}; test(f)`. Include template title with explicit `{skip:false}` at argument 1 and supported named/default/namespace/CJS API imports. | Exit 0 if no other rule applies; title/callback expressions do not generate SUPPRESSION_ADDED and explicit options remain inspected. | AC2, AC3 |
| R109 | C6 | Calls test(opts,fn), describe(opts,fn), it(opts,fn), t.test(opts,fn) with unresolved opts; unresolved c.name/makeTitle()/numeric first argument; known title with unknown argument-1 options or `{skip:true}`. Controls use known title plus `{skip:false}` and unrelated mock API calls. | Unresolved options candidates and true/unknown options exit 1 SUPPRESSION_ADDED; false-option control is clean; mock calls acquire no test-definition-options violation. Existing independent rules still apply. | AC3, N4 |

## CONSTRAINTS (neutral)

1. Use the expression and binding categories above consistently for recognized Node test-definition overloads.
2. Preserve position-zero unknown-options refusal and inspection of explicit argument-1 options.
3. Limit title-binding analysis to lexical const aliases and the direct literal-array iteration cases specified above; do not infer member/call return types.
4. Keep mock APIs outside this test-definition classifier and retain all independently applicable guards.
5. Preserve D5–D6, E2 and F2; title-type classification does not authorize computed API-member evaluation or general constant/helper inference.

## Rationale

Templates always produce strings when evaluation succeeds, and string-producing concatenation is distinguishable syntactically from options. The demonstrated loop variables and declared callback references require only small lexical facts. Treating every unresolved first argument as a title would reopen the accepted unnamed-options gap; inferring arbitrary member or helper results would instead make a bounded guard into a type/effect analyzer.

The selected boundary fixes all Validator-demonstrated instances while making unresolved dynamic-title refusal explicit. The broader candidate list is therefore scoped, not implemented indiscriminately. Numeric names are not promised as valid ordinary title overloads. No runtime source execution or new dependency is required for this classification.

## ESCALATE: none

One option-A decision; two added rows; no spec requirement change. Only this answer file was written; no tests or credential-file reads were performed.
