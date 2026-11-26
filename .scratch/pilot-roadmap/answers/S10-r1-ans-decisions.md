## S10-R1-C2
DECISION: (a)
RULE: A revoked or expired member is retention loss: the candidate's saved summary is purged and a later restored policy does not bring it back; a member with only display denied hides the summary, which returns after the restore; in both cases the member counts as withdrawn and availability is partial.
WHY: A revoked or expired policy no longer allows keeping the material, so holding the summary for a possible restore would keep data the source no longer permits; this also matches the existing comparison read and S10-G5/S10-M3.

## S10-R1-C4
DECISION: (a)
RULE: The dataset checks run for every candidate before the member checks: a zero-post candidate of a synthetic dataset or of a dataset whose count differs from its manifest is withheld with the same outcome as a candidate with posts; the source-free response applies only when the dataset passes both checks.
WHY: Test data must never appear as real, and in a mismatched dataset "no posts" may itself be the missing data, so showing it would mislead; S10-G1 stays true for healthy datasets and S10-G8/S10-G27 stay consistent.
