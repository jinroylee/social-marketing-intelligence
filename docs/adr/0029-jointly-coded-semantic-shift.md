# Code both windows in one blind call and compute the shift outside the model

Status: accepted for the local pilot (S24). This ADR adds a method. [ADR 0020](0020-bounded-semantic-positions-full-input-policy.md) stays in force for the controversy method.

## Context

The installed controversy method codes the posts of one window and has no baseline, so it makes no claim about a change over time. A marketer also wants to see a possible semantic shift: a change in the attitude that posts express to a topic between a baseline window and a later detection window. (A semantic shift is a change over time in the meaning or the sentiment of posts about a topic.) A model can code each post. A model can also invent a change, prefer the newer window or report a number that the posts do not support. The posts of the two windows can be in different languages, and the source does not give a language field.

## Decision

The separate owner `SemanticShift` of `smi_monitoring.semantic.shift` gives the method `coded_negative_share_shift`. It has its own versions, tables and alerts. The controversy method does not change.

- **Joint blind coding.** One model call codes the posts of both windows together, or only the detection window when there is no baseline. The model input holds the literal topic and, for each capture, only the observation ID, the group of the post and the text. It holds no window ID, window role, time, native ID, metric or baseline value. Thus the model does not know which post belongs to which window, and it does not compare the posts or order them in time.
- **Model-coded language.** The model gives one language for each capture from a closed set (`ko`, `ja`, `en`, `other`, `undetermined`). The method uses the language only for one rule: when the language mix of the two windows differs by more than the configured maximum, the pair is not assessable. Each language is a provisional label, and the screen says so.
- **Deterministic validator.** A separate pure function, `validator.validate_coding`, with its own version, checks every output before the owner stores a judgment. It checks the bounds and types, the membership of each ID, the coverage of each input and group, and each quote against the exact text at its offsets. It always runs. An exception in it gives a refused output, and no other code path stores a judgment. A passed check says that the output is complete and that its quotes are exact. It does not say that a code is true or useful.
- **Computed numbers.** The model gives codes, not numbers. Each read computes the counts, the coded negative share of each window and the change in percentage points from the stored judgments and the pinned definition, with integer decisions. The tables store no text, quote, count, share or change value.

## Consequences

The result is a provisional coded sample signal, not verified public opinion, a statistical test or a cause. A pair that fails the configured sample, unresolved or language limits gives `not_assessable` and no alert. One assessment makes at most one paid call for each pair, method and configuration, in the name of the human operator, and no status gives a second call. A readable loss of one input of either window permanently clears every stored judgment of the pair, as [ADR 0020](0020-bounded-semantic-positions-full-input-policy.md) does for the controversy method. No human evaluation of the codes or the languages has run; [the evaluation case design](../evaluation.md#semantic-shift-evaluation-case-design) describes the cases that a later evaluation needs. See [the installed contract](../monitoring.md#provisional-semantic-shift-with-a-baseline).

## Alternatives

- Code each window in its own call: the model could see a window role through the call order, and a pair costs two calls.
- Let the model report the share or the change: a validator cannot check a number that the posts do not show.
- Detect the language with a library or a script rule: it adds a dependency, and it does not handle mixed posts better than a provisional model label.
- Add a baseline to the controversy method: this changes the installed results and history of that method.
