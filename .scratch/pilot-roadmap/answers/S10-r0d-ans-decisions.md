## S10-M1
DECISION: (c) other: (a) for the detail and inspector reads, and the 500-character cut of (b) for the index.
RULE: Cut every source and human text value at 500 characters in the index and at 2,000 characters in the detail and inspector reads, give each object with a cut value a truncated-fields list of the cut keys, keep the existing too-large error for a response that is still over the bound, and document that case as a known limit.
WHY: The list must always open, so it gets the cut that is safe in the worst case; the inspector exists to read evidence, so it keeps enough text for a full caption.

## S10-M2
DECISION: (a)
RULE: The index returns no campaign total, and the docs state this next to the dropped dataset panel.
WHY: No new screen needs the total, and it is consistent with S10-G22; a count can be added later.

## S10-M3
DECISION: (a)
RULE: The body purge and the synthetic check use every support row of the candidate with no value read, so a retention loss or a synthetic member past the first 100 has the same effect as one inside the first 100.
WHY: Retention and the synthetic rule protect the source and the data, and they must not depend on which members a read returns.
