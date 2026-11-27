## S10-R3-Q1
DECISION: a
RULE: A post's stored date text stays a date value: the review screens show it in full, never cut it, never mark it as cut and never replace it with null.
WHY: Under S10-R2-Q1 stored date text is the date, so it is exempt from the excerpt bound. Real importers normalize dates, and only synthetic or damaged rows can hold a long one. The 1 MiB limit (S10-M1) caps the size, and a fix belongs at ingestion, not on the screen.
