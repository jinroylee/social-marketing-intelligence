## S10-GATE-P1b — One checked time when several owners give one each
Situation: A page can read from two or more data owners (for example the campaign owner and the evidence owner). Each now returns its own checked time and expiry list. The page shows one checked time and one deadline.
Requirement: "The envelope `display_valid_until` is `min(checked_at + display_max_age_seconds, every expiry)`."
Options:
  (a) Checked time = the earliest of the owners' times; the expiry list = all owners' expiries together. The page is never newer than its oldest input.
  (b) Checked time = the latest of the owners' times; expiries together.
  (c) other: give the rule
Proposal: Coordinator proposes (a): the deadline can only become earlier, never later.
Earlier decision: S10-GATE-P1 — the page uses and checks each owner's time and expiry list.
Checked facts:
  - contract line 19: the router's "now" is the database time of the same transaction as the owner read.
  - contracts.py:138-142 builds the deadline from one checked time and the expiry list.
