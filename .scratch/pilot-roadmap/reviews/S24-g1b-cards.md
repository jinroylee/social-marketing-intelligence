# S24 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S24: "Detect provisional semantic shifts with a comparable baseline". Baseline-aware semantic coding with one model call, an independent deterministic validator and a provisional label. Decided already (do not reopen): S24-Q1 to S24-Q15 of reviews/S24-constraints.md (five codes; resolved posts only as the denominator; both directions; one blind call; offsets and exact quote, quote not stored; language mix; validator always runs; saturated window not assessable; no baseline gives a snapshot; no runtime component; kind semantic_shift in IR1, IR2, IC1; only definition_unconfigured as new M1 reason; history point only for the detection window). Answer each card with the letter and one line of reason; say if you want another option.

## S24-G23 — What does the `baseline` check mean?
Options: (a) as written: `passed` for a pair with no AC4 limitation, `failed` for one, `not_run` with no baseline; the result limitations stay outside the check; (b) the check also fails on `language_mix_incomparable` and `coded_sample_below_minimum`.
Recommendation: (a) for the stored check, plus one sentence: the language rule is a result limitation (S24-A02 is met by `language_mix_incomparable`). State that a window-only limitation of the detection window gives `failed` when a baseline exists.

## S24-G26 — Does an older usable snapshot give the history point while a newer pair is purged?
Options: (a) yes (installed "newest usable, else newest"); (b) the newest finished assessment decides, and a purge shows `support_unavailable`.
Recommendation: (b). A snapshot of W stays true for W alone, but the detection window is one point, and S24-A03 asks for "no surviving derived point". Add the row with both assessments.

## S24-G27 — Does the history filter include the method version?
Options: (a) definition only; (b) definition and version.
Recommendation: (b). The point is registered with one version, so a point from another version is a false label.

## S24-G28 — What does MR10 show for a damaged pinned definition?
Options: (a) the assessment is skipped (`not_assessed`); (b) it is chosen and the point is `assessment_not_usable`.
Recommendation: (b). Damage must not look like "never assessed". A stored definition that is intact but different still gives `not_assessed` (E84).

## S24-G30 — Does a read check coverage of the stored judgments?
Options: (a) item checks only; (b) the read applies the coverage, membership and group checks of the validator to the stored list.
Recommendation: (b), through the pure functions of `validator.py` that need no output (not the output decoder). A failing list is the marker, `coding` null, `withheld`.

## S24-G31 — What sentence does the inbox show for damage, an unsupported version or an unreadable `synthetic` flag?
Options: (a) the "lost" sentence of AC9; (b) a second sentence: "Retained semantic shift X alert. Current derived finding cannot be read."
Recommendation: (b), and the same sentence for an unreadable flag. A damaged value is not a lost source, and the label "Synthetic" must not be a guess.
