# S20 review round 1 cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S20: "Operate independent topics, activation and alert history" (the monitoring screen M1). Reviewers found three points that need a product decision. Already decided: the topic, capture and assessment pages and their five form routes are retired; the window page and the two alert pages stay until S22 with links to M1; assessment forms exist only in the topic view of M1 (the history views have no form); each reason code of M1 has one emitter and an EN and KO text; W02 is accepted.

## S20-R1-C3 — "Assess volume" link on the kept pages
The kept window page (and the window that the kept alert pages embed) has the link "Assess volume". Before S20 it opened a page with the volume assessment form. Now it opens the M1 volume history view, which has no form. To reach the form the user must open the topic view and find the topic. The page knows the topic key.
- (a) Change the link of the kept pages to open the topic view of the window's topic (`/monitoring/topics/{key}`), where the assessment form is; the label stays and means "go to the topic to assess".
- (b) Leave the link; accept as a known issue until S22 replaces these pages.
- Recommendation: (a). The kept pages are in S20 scope; a retirement must not drop a recovery step.

## S20-R1-C8 — "W02 is open" in test docstrings
Two test files that S19 wrote (tests/test_s19_live_volume.py, tests/test_s19_live_semantic.py) say in their module docstrings "W02 is open ... no product path does." That is false after S20 enabled the live-page versions. One of the two files was edited by S20. The Answerer and the owner must approve edits of existing tests; a docstring edit changes no assertion.
- (a) Correct the docstring sentences in both files (and in tests/test_s19_r1_proofs.py, which says the same) and list the three edits in the sign-off pack for the owner.
- (b) Leave them; known issue.
- Recommendation: (a).

## S20-R1-C12 — reason code `invalid_recent_x_policy`
The code is one of the 54 reasons of M1 with EN and KO text, but no M1 route can emit it: the MC1 parser checks the JSON type of each setting first and answers `invalid_monitoring_topic` for a non-string `source_policy_id`; the owner would give `invalid_recent_x_policy`. The contract row says each reason has one emitter.
- (a) Make the MC1 parser pass a non-string `source_policy_id` to the owner check so that `invalid_recent_x_policy` is emitted (400), and add a test.
- (b) Remove the code from the 54 reasons (53 reasons) and keep `invalid_monitoring_topic` for that input.
- (c) Known issue; keep the code.
- Recommendation: (a).
