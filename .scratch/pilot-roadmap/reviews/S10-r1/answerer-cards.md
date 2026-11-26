## S10-R1-C2 — Does a revoked or expired post destroy the saved candidate summary?
Situation: A candidate's saved summary (judgments, unknowns) is built from several posts. When one post's source policy is revoked or has expired, the page today deletes the saved summary for good ("purged"); restoring the policy does not bring it back. When only display is denied, the summary is hidden ("withheld") and comes back after the restore.
Requirement: "One member withdrawn (`can_display = false`, `revoked`, or expired), other members permitted: ... availability partial" and the summary absent as withheld; "Retention loss of a member ... purges the candidate's copied body ... A later restored policy does not bring it back."
Options:
  (a) Revoked or expired counts as retention loss: the summary is purged for good (today's code; the same as the existing comparison read and the existing purge rule). The contract and docs are corrected to say so.
  (b) Revoked or expired only hides the summary; only an explicit "may not retain" flag purges it. The summary comes back after a restore.
  (c) other: give the rule
Proposal: reviewers split; the Validator says either works and lists both corrections.
Earlier decision: S10-G5: an expired member counts as withdrawn with the source-policy-denied reason. S10-M3: the body purge uses every support row.
Checked facts:
  - evidence.py:97: a policy that is revoked or expired permits no purpose, also not "retain".
  - tests/test_current_comparisons.py:76-79 (before S10): revoking a post makes the existing comparison read return the body as null.
  - contract line 111 lists revoked and expired under "withdrawn"; line 120 says retention loss purges.

## S10-R1-C4 — A candidate with no posts in a synthetic or incomplete dataset
Situation: A candidate can have zero supporting posts (an account the marketer named, with no post found). If its dataset is synthetic (test data) or its post count does not match the dataset manifest, a candidate WITH posts is withheld. Today the zero-post candidate is shown (its account reference and the marketer's criteria; no source text).
Requirement: R94 "Frozen-dataset candidate of a synthetic dataset, `synthetic` absent → withheld restricted, synthetic_evidence_excluded"; R95 "Frozen dataset whose member count differs from its manifest → withheld unavailable"; S10-G1 "A candidate with no support members returns a successful source-free response".
Options:
  (a) The dataset checks come first: a zero-post candidate of a synthetic or mismatched dataset is withheld like the others (the same as the read before S10).
  (b) A zero-post candidate is always shown source-free (only member-level checks apply).
  (c) other: give the rule
Proposal: three voters call it a product decision; the reviewer proposed (a) as the contract rows read.
Earlier decision: S10-G1 (above); S10-G8: a selection that contains a synthetic member is withheld as a whole; S10-G27: a frozen dataset whose count differs from its manifest gives withheld unavailable.
Checked facts:
  - reads.py:262: the owner validity calls (which hold both dataset checks) run only when the candidate has members.
  - Before S10 the comparison read of such a candidate raised synthetic_evidence_excluded (review probe).
