# WRAP-4: ticket history removed from five documents

- BASE `344111aec07a3257ae64b019f45143656a4727aa`, document commit `b65a1677`.
- Lines with a history name (quoted test names after `Proof:` not counted), before and after: `local-review` 94 → 9, `client-review-checklist` 29 → 15, `tasks` 32 → 2, `monitoring` 17 → 6, `data-model` 24 → 3. Total 196 → 35.

**Checks.** `tools/check_docs.py` with the freshness check passes. Tests that read the five documents: 323 passed, 1 failed. As ordered, `check.py --static`, its Node stage and the full suite did not run.

**The failure** is `test_s29_docs.py::test_e162`, red since WRAP-2. It compares sentences with an old commit, and this ticket adds sentences in these documents to its difference. I recommend to remove it.

**Changed headings** in `local-review.md` (no link to them exists): "Retired planning routes", "Retired schedule routes", "Retired A1 routes", "Retired question and answer routes". In the checklist: "Campaign workspace and inspector", "Scope review (A1)".

**Places that stay because a test demands the text**
- `local-review`: headings "retired by S13", "S20" and "S22"; table rows S12, S15, S18, S21 and S29 with "Installed in"; "belongs to S31"; the probe dates 2026-12-29 and 2026-12-30.
- `client-review-checklist`: headings S12, S15, S16, S18, S20, S21, S22, S24, S29; "S25/S35" in the S12 and S22 sections; "belongs to S31"; the name list in the last line.
- `tasks`: "before L1", "S13 adds the event timeline", the probe dates. `data-model`: "S23 note", "S24 note", "S11-HG3".
- `monitoring`: "Decision W02 is accepted." (3 times), "receipt-time rules of W02", "(S24-D1)", "before S21".

**Places that stay for another reason**
- Checklist headings S26 and S30: other documents link to headings with these names. "Task routes retired by S13" also has a link from `src/smi_review/AGENTS.md`.
- Quoted test names after `Proof:` (`E109: …`, `AC14: …`): they name real tests.
- `monitoring`: the date 2026-10-28 says when the primary source was last checked. Data-set names and example dates.

**`schedule-form.test.mjs` (from WRAP-2):** still running, no result (see the result file).
