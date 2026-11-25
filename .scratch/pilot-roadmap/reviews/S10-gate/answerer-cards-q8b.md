## S10-Q8b — When the "Load your evidence first" guidance shows
Situation: your S10-Q8 rule says the screen keeps the guidance "when both are zero". Checked fact: the old home page shows it when EITHER the dataset list OR the catalog list is empty (src/smi_review/views.py:125: `if not catalogs or not datasets:`). A comparison needs both.
Requirement: "retire the legacy ... routes this screen replaces"
Options: (a) show the guidance when either count is zero (same as the old page); (b) show it only when both are zero (a user with only one of them gets no hint); (c) other: give the rule.
Proposal: orchestrator: (a), parity with the old page.
Earlier decision: S10-Q8 (a): the index returns source-free counts of datasets and catalogs.
