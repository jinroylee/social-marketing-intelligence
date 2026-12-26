# S24 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S24: "Detect provisional semantic shifts with a comparable baseline". A marketer inspects a provisional semantic/sentiment shift and a possible controversy without confusing either with verified public opinion. A baseline-aware semantic coding and change method is added next to the installed no-baseline controversy method; it uses a model call with an independent validator. Already decided: protected-file and existing-test edits that the contract lists are allowed by the coordinator. Answer each question with the letter and one line of reason; say if you want another option.

## S24-Q1 — Coding vocabulary
- A. Five codes for the attitude to the topic: `negative`, `positive`, `neutral`, `ambiguous`, `unresolved`.
- B. Three codes: `negative`, `other`, `unresolved`. It is simpler, but the marketer cannot see mixed cases.
- C. The installed quality positions. It needs no new vocabulary, but it measures product quality and not sentiment.

Recommendation: A. The spec asks M1 to show ambiguous and unresolved cases, and the declared series needs a negative code.

## S24-Q2 — Denominator of the share
- A. Resolved posts only, with a configured maximum of unresolved posts.
- B. All coded posts. An unclear text then lowers the share, and a change of clarity looks like a change of attitude.

Recommendation: A. The screen shows both counts.

## S24-Q3 — Change rule and direction
- A. Both directions, with one configured minimum in percentage points.
- B. Only an increase of the negative share gives an alert.

Recommendation: A. The requirement says "sentiment shift". The alert states the direction. Option B gives fewer alerts, and it hides a recovery.

## S24-Q4 — One call or two
- A. One call codes both windows. The model does not see which post belongs to which window.
- B. One call for each window, with the baseline coding reused in later pairs. It costs less over time. It needs a rule for a half-finished pair and for two charges, and the two windows can get different treatment.

Recommendation: A. One claim, one charge and one validation make S24-A03 simple. The cost is that a window in two pairs is coded two times.

## S24-Q5 — Prompt and output schema
- A. Each judgment has the offsets and the exact quote. The validator compares them. The quote is not stored.
- B. Offsets only, as the installed method. A wrong offset inside the text then passes.

Recommendation: A. Only A can reject an inaccurate span (S24-A02). A model often counts offsets wrong, so more outputs will be refused after a charge. How often is not known before a real call.

## S24-Q6 — Language mix
- A. The model gives a language for each capture from a closed set. The mix of the two windows is compared with a configured maximum difference.
- B. A deterministic script profile (Hangul, kana, Han, Latin). It costs nothing and refuses before the charge, but it does not identify a language. The monitoring guidance already refuses that inference.
- C. Ask X for its language field. It changes the live request, the record schema and stored windows of S19. Older windows would have no value.

Recommendation: A. Its weak point is that a mismatch is found only after the charge, and the label is as provisional as the codes.

## S24-Q7 — Independent validator
- A. A separate deterministic function with its own version. The owner has no way to run without it. "Validator absent" is therefore not a state; an exception of it is a refused output.
- B. A second model call as a judge. It doubles the cost, and it is still no proof of meaning.
- C. An injected validator with a "not configured" refusal. It adds a state that no real setup needs.

Recommendation: A. A human evaluation stays the only check of meaning.

## S24-Q8 — Saturated windows
- A. A saturated detection window is not assessable, as a saturated baseline is.
- B. A saturated detection window can give an alert with a lower-bound label, as the controversy method does.

Recommendation: A. A share of the newest page is not a lower bound of the share of the window. S23-Q5 decided the same for a median.
