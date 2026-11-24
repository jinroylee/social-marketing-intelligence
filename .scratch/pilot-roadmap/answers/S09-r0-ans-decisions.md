## S09-G-Q1
DECISION: (a)
RULE: Give each maintenance stage its own bound of the configured size, counted in items changed, and document that one run may change up to 3 times the bound.
WHY: Every stage makes progress on every run, and the rule is the easiest for an operator to predict.

## S09-G-Q2
DECISION: (a)
RULE: On each tick, find saved windows that have a baseline but no volume result and run the volume step for them within the tick bound, with the exact request ID and no new table.
WHY: A restart must not leave a window unchecked without anyone knowing; the exact ID makes the repeat safe.

## S09-G-Q3
DECISION: (a)
RULE: Health lists each running instance with its own components, and the top-level next-due is the earliest next-due of all instances.
WHY: An operator must see what each instance does; a merged or newest-only view hides a wrong setup.
