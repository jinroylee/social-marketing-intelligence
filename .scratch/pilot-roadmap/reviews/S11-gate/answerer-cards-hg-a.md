## S11-HG1 — Must the run checkpoint store every omission reason?
Situation: the run checkpoint stores the ranked positions and only the "outside query scope" omissions. The task read works out the "run limit" and "run failed" omissions later from the ranked positions, the collected count and the run's issue codes. The task read shows the correct omissions in every tested case.
Requirement: "Positions and omission reasons go in the run's JSON checkpoint" (S11-Q4); checkpoint `omitted: [[position, reason], ...]` (contract AC8).
Options:
  (a) The checkpoint stores every omission with its reason, including run limit and run failed. — the reason is durable; a failing run must write its checkpoint at the end.
  (b) The checkpoint stores the omissions known when the order is computed; the task read derives run limit and run failed. — no code change; a later change of the derivation rule changes what old runs show.
Proposal: coordinator (a): S11-Q4 says the reasons go in the checkpoint, and a stored reason does not change when code changes.
Earlier decision: S11-Q4.
Checked facts: 4 hidden tests fail on the checkpoint only (R2, R85, R86); the task read passes them.

## S11-HG2 — Is a capability pin with a wrong but well-typed value "unreadable"?
Situation: the task read reports `unreadable` when the stored pin has the wrong shape or type. A pin whose members are strings but wrong values (for example a date as `entry_digest`, an unknown `registry_version`) reads as `not_started` and shows the wrong pin. Dispatch still fails with "task configuration changed", so no request is made.
Requirement: AC8: `unreadable` "when a stored pin, policy or checkpoint selection value cannot be read"; the pin is `{"registry_version": "source-capabilities-v1", "route": <route_id>, "entry_digest": <entry digest>}`.
Options:
  (a) Value check: `unreadable` also when the version is not a known version, the route differs from the task's route, or the digest is not 64 lowercase hex digits. — like the policy read, which already rejects bad values.
  (b) Shape check only (as built). — the read can show a pin that is not a real pin.
Proposal: coordinator (a): the stored policy already gets a value check, and the read should not show a broken pin as valid.
Earlier decision: S11-G16 (a hand-edited scope fails as "task configuration changed" at dispatch).
Checked facts: 9 hidden tests fail (string tamper values in each of the 3 pin members).

## S11-HG3 — Must the task read stay readable after a tampered rank input with a huge number?
Situation: when a stored observation's rank inputs are replaced by a 5,000-digit number, the S11 rank-inputs read does not raise, but the task read raises an error. The error comes from the older evidence read that the task read calls, which raised the same way before S11 for a huge number anywhere in the stored coverage.
Requirement: R34: "`IngestedEvidence.rank_inputs` returns for each ID ...; nothing raises".
Options:
  (a) In S11 scope: the task read must not raise for this tamper. — fix the older read's decoding in this ticket.
  (b) Out of S11 scope: R34 covers the rank-inputs read only; record the older read's behaviour as a known issue for a later ticket. — no change now.
Proposal: coordinator (b): R34 names the rank-inputs read, the input is a hand-edited database value, and the cause existed before S11.
Earlier decision: none.
Checked facts: 1 hidden test fails; the same tamper in other coverage fields raised before S11.
