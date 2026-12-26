# S24-g1b decisions (Answerer)

## S24-G23
DECISION: a, plus two sentences
RULE: The stored `baseline` check is `passed` for a pair with no AC4 limitation, `failed` for a pair with one (also for a window-only limitation of the detection window when a baseline exists) and `not_run` with no baseline, and the contract says that the language rule is a result limitation that meets S24-A02 through `language_mix_incomparable`.
WHY: The check keeps one meaning, and the language rule stays visible as a result limitation.

## S24-G26
DECISION: newest usable, except after a purge (keeps S21-G15)
RULE: The newest usable assessment gives the history point, but when a newer finished assessment of the window lost its support (purged) the point is `support_unavailable`, and one row covers an older snapshot with a newer purged pair.
WHY: No derived point survives a purge (S24-A03), and a failed or budget-blocked newer pair (S24-Q13) does not hide a valid older value.

## S24-G27
DECISION: b
RULE: The history filter matches both the definition and the method version.
WHY: A point from another version would carry a false label, as in S23-G21.

## S24-G28
DECISION: b
RULE: MR10 chooses an assessment with a damaged pinned definition and shows the point as `assessment_not_usable`, and an intact but different definition still gives `not_assessed`.
WHY: Damage must not look like "never assessed".

## S24-G30
DECISION: b
RULE: A read applies the coverage, membership and group checks of the validator's pure functions to the stored judgments, and a failing list gives the marker with `coding` null and `withheld`.
WHY: A stored list that the validator would refuse must not show as valid.

## S24-G31
DECISION: b
RULE: For damage, an unsupported version or an unreadable `synthetic` flag the inbox shows "Retained semantic shift X alert. Current derived finding cannot be read." in place of the "lost" sentence.
WHY: A damaged value is not a lost source, and "Synthetic" must not be a guess.
