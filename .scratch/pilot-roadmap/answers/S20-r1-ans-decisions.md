# S20-r1 decisions (Answerer)

## S20-R1-C3
DECISION: a
RULE: The "Assess volume" link on the kept window page and on the window that the kept alert pages embed opens the topic view of the window's topic (`/monitoring/topics/{key}`), and the label stays.
WHY: A retirement must not drop the user's path to the assessment form.

## S20-R1-C8
DECISION: a
RULE: Correct the false "W02 is open" docstring sentences in tests/test_s19_live_volume.py, tests/test_s19_live_semantic.py and tests/test_s19_r1_proofs.py with no assertion change, and list the three edits in the sign-off pack for the owner.
WHY: Docs in tests must not state a false product state; the Answerer approves, and the owner approves at sign-off.

## S20-R1-C12
DECISION: b
RULE: Remove `invalid_recent_x_policy` from the M1 reason list (53 reasons), and a non-string `source_policy_id` keeps `invalid_monitoring_topic` like every other setting type error.
WHY: No user can reach the code through M1, and one parser rule for all type errors is simpler than a special path for one setting.
